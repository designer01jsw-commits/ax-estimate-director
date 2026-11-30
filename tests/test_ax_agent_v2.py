# -*- coding: utf-8 -*-
"""
STEP 09: 실제 기능 테스트 (TEST 1 ~ TEST 8 전 시나리오 E2E 검증)
- TEST 1: 메인 홈페이지 접속 → 견적서 업로드(XLSX, CSV, PDF) → 자동 분석
- TEST 2: 견적서 분석 → 10대 비용 유형 분류 & '1식' 세부 항목 AI 추정 분해 → 사용자 수정 반영
- TEST 3: 공공기관 단가 데이터 등록 → 견적서 항목과 7대 기준 매칭
- TEST 4: 단가 비교 → 차액, 차이율(%), 비교 신뢰도 및 AI 검토 의견 출력
- TEST 5: 적정성 검토 → 5대 기준(단가·수량·중복·누락·산출구조) GREEN/YELLOW/RED 분류 및 판단 근거
- TEST 6: 최종 보고서 생성 → 10대 섹션 검증 및 PDF / Excel 다운로드 바이트 검증
- TEST 7: 8대 메뉴 페이지 이동 → 현재 분석 중인 데이터(`ax_active_bundle`) 유지 검증
- TEST 8: 새로고침(세션 초기화) → 기존 분석 이력(`load_analysis_history` / `ensure_active_ax_bundle`) 복원 및 기준 단가 버전 구분 검증
"""

from pathlib import Path
from unittest.mock import patch
import streamlit as st

from auditor.mogam_theme import FEATURE_PAGES, navigate_to_feature, sync_pending_navigation_state
from auditor.ax_agent_engine import (
    COST_TYPES_10,
    build_ai_workflow_guidance,
    build_comprehensive_review_report,
    compare_items_with_public_benchmarks,
    decompose_all_estimate_items,
    evaluate_5_criteria_appropriateness,
    export_comprehensive_report_to_excel_bytes,
    export_comprehensive_report_to_pdf_bytes,
    load_analysis_history,
    load_public_price_db,
    parse_uploaded_estimate_file,
    run_full_ax_pipeline,
    save_public_price_records,
)
from auditor.ax_agent_ui import (
    AX_MENU_STEPS,
    ensure_active_ax_bundle,
    recalculate_active_bundle_from_items,
)


ROOT_DIR = Path(__file__).resolve().parent.parent
MOCK_XLSX_PATH = ROOT_DIR / "data" / "samples" / "모의견적서_2026_갤럭시전시_테스트.xlsx"


def test_1_main_home_upload_and_auto_extraction_xlsx_csv_pdf():
    """TEST 1: 메인 홈페이지 접속 → 견적서 업로드(XLSX, CSV, PDF) → 자동 분석"""
    assert MOCK_XLSX_PATH.exists()
    bundle = run_full_ax_pipeline(
        MOCK_XLSX_PATH.read_bytes(),
        MOCK_XLSX_PATH.name,
        preferred_sheet="1. 수원 사업장",
        save_history=True,
        modification_note="TEST 1 자동 분석 검증",
    )
    meta = bundle["parsed_meta"]
    assert meta["item_count"] == 30
    assert round(meta["supply_amount"]) == 206743394
    assert round(meta["vat_amount"]) == round(206743394 * 0.1)
    assert round(meta["total_amount"]) == round(206743394 * 1.1)

    # CSV 업로드 파싱 검증
    csv_text = "품목명,규격,단위,수량,단가,금액,비고\n전시 부스 목공 구조물 제작,방염 MDF 9T,식,1,12000000,12000000,1식 묶음\n55인치 디지털 사이니지,500nit UHD,EA,2,1400000,2800000,상업용\n"
    csv_meta = parse_uploaded_estimate_file(csv_text.encode("utf-8-sig"), "테스트_CSV견적서.csv")
    assert csv_meta["item_count"] == 2
    assert csv_meta["supply_amount"] == 14800000.0

    # PDF 업로드 파싱 검증
    sample_pdf_bytes = b"%PDF-1.4\n(1. Exhibition Booth Construction 15,000,000 15,000,000)\n%%EOF"
    pdf_meta = parse_uploaded_estimate_file(sample_pdf_bytes, "테스트_PDF견적서.pdf")
    assert pdf_meta["item_count"] >= 1
    assert pdf_meta["supply_amount"] >= 15000000.0


def test_2_ai_10_cost_types_and_lump_sum_decomposition_and_user_edit():
    """TEST 2: 견적서 분석 → 10대 비용 분류 & '1식' 세부 항목 분해 → 사용자 수정"""
    st.session_state.clear()
    bundle = run_full_ax_pipeline(
        MOCK_XLSX_PATH.read_bytes(),
        MOCK_XLSX_PATH.name,
        preferred_sheet="1. 수원 사업장",
    )
    decomp = bundle["decomp_result"]
    assert len(decomp["cost_type_summary"]) == len(COST_TYPES_10)
    assert decomp["lump_sum_item_count"] > 0
    assert len(decomp["lump_sum_breakdowns"]) >= 6
    # 모든 1식 추정 분해 항목은 반드시 '[AI 추정 분해]' 표시와 실제확인금액(0) vs AI추정금액 구분을 포함해야 함
    first_sub = decomp["lump_sum_breakdowns"][0]
    assert "[AI 추정 분해]" in first_sub["세부항목명"]
    assert first_sub["실제확인금액"] == 0.0
    assert first_sub["AI추정금액"] > 0.0

    # 사용자 항목 수정 후 재계산 반영 검증
    items = list(bundle["parsed_meta"]["items"])
    orig_supply = bundle["parsed_meta"]["supply_amount"]
    items[0] = dict(items[0])
    items[0]["단가"] = float(items[0]["단가"]) + 500000.0
    items[0]["금액"] = float(items[0]["금액"]) + 500000.0
    updated_bundle = recalculate_active_bundle_from_items(
        bundle["parsed_meta"], items, modification_note="TEST 2 사용자 단가 수정"
    )
    assert round(updated_bundle["parsed_meta"]["supply_amount"] - orig_supply) == 500000


def test_3_and_4_public_benchmark_registration_and_price_comparison():
    """TEST 3 & TEST 4: 공공기관 단가 데이터 등록 → 견적서 항목 매칭 → 차이율·신뢰도·검토 의견 출력"""
    db_before = load_public_price_db()
    new_db = save_public_price_records([
        {
            "source": "조달청 나라장터 종합쇼핑몰 (테스트 등록)",
            "item_name": "삼성 판매 테이블 및 체험 데스크",
            "spec": "갈바 프레임 + 인조대리석 상판",
            "unit": "EA",
            "base_price": 2300000.0,
            "base_year": "2026",
            "applied_date": "2026-03-01",
            "region": "전국",
            "vat_included": False,
            "keywords": "삼성 판매 테이블, 판매 테이블, 핸즈온 테이블",
        }
    ])
    assert len(new_db["records"]) >= len(db_before["records"])

    bundle = run_full_ax_pipeline(
        MOCK_XLSX_PATH.read_bytes(),
        MOCK_XLSX_PATH.name,
        preferred_sheet="1. 수원 사업장",
    )
    comp = bundle["comp_result"]
    assert comp["matched_count"] > 0
    matched_rows = [r for r in comp["comparison_rows"] if r["기준단가"] is not None]
    assert len(matched_rows) > 0
    sample_row = matched_rows[0]
    for required_key in [
        "견적단가",
        "기준단가",
        "차액",
        "차이율(%)",
        "비교데이터출처",
        "기준시점",
        "규격일치여부",
        "비교신뢰도",
        "AI검토의견",
    ]:
        assert required_key in sample_row


def test_5_appropriateness_5_criteria_review():
    """TEST 5: 적정성 검토 → 5대 기준 분석 및 GREEN/YELLOW/RED 이상 항목 분류 + 판단 근거"""
    bundle = run_full_ax_pipeline(
        MOCK_XLSX_PATH.read_bytes(),
        MOCK_XLSX_PATH.name,
        preferred_sheet="1. 수원 사업장",
    )
    ev = bundle["eval_result"]
    assert len(ev["criteria_5_cards"]) == 5
    assert (ev["green_count"] + ev["yellow_count"] + ev["red_count"]) == 30
    assert ev["red_count"] + ev["yellow_count"] > 0
    for rev in ev["item_reviews"]:
        assert any(g in rev["적정성등급"] for g in ("GREEN", "YELLOW", "RED"))
        assert len(rev["판단근거"]) > 10


def test_6_comprehensive_report_and_pdf_excel_export():
    """TEST 6: 최종 보고서 생성(10대 섹션) → PDF 및 Excel 다운로드 검증"""
    bundle = run_full_ax_pipeline(
        MOCK_XLSX_PATH.read_bytes(),
        MOCK_XLSX_PATH.name,
        preferred_sheet="1. 수원 사업장",
    )
    rep = bundle["report_data"]
    md = rep["markdown_report"]
    for sec_num in range(1, 11):
        assert f"## {sec_num}." in md

    pdf_bytes = export_comprehensive_report_to_pdf_bytes(
        bundle["parsed_meta"],
        bundle["decomp_result"],
        bundle["comp_result"],
        bundle["eval_result"],
        rep,
    )
    assert pdf_bytes.startswith(b"%PDF") and len(pdf_bytes) > 5000

    xlsx_bytes = export_comprehensive_report_to_excel_bytes(
        bundle["parsed_meta"],
        bundle["decomp_result"],
        bundle["comp_result"],
        bundle["eval_result"],
        rep,
    )
    assert xlsx_bytes.startswith(b"PK") and len(xlsx_bytes) > 3000


def test_7_and_8_page_navigation_data_persistence_and_refresh_restore():
    """TEST 7 & TEST 8: 로그인 우선 검증 + 8대 메뉴 페이지 이동 시 분석 데이터 유지 & 새로고침 후 기존 분석 이력 복원"""
    with patch.object(st, "rerun", return_value=None):
        st.session_state.clear()
        # 미로그인 상태에서는 기능 이동 차단 및 로그인 안내 표시 검증
        navigate_to_feature("AX_ANALYZE", auto_load_mock=False)
        assert "login_required_notice" in st.session_state

        # 승인 회원 로그인 세션 부여 후 8대 메뉴 순회 검증
        st.session_state["authenticated_user"] = {
            "email": "feelingsoo@naver.com",
            "name": "총괄 관리자",
            "status": "approved",
            "role": "admin",
        }
        bundle = run_full_ax_pipeline(
            MOCK_XLSX_PATH.read_bytes(),
            MOCK_XLSX_PATH.name,
            preferred_sheet="1. 수원 사업장",
        )
        st.session_state["ax_active_bundle"] = bundle
        active_title = bundle["parsed_meta"]["estimate_title"]

        # TEST 7: 8대 메뉴 전체 순회 시 동일 분석 데이터 유지
        for step_code, step_label, _ in AX_MENU_STEPS:
            navigate_to_feature(step_code, auto_load_mock=False)
            sync_pending_navigation_state()
            assert st.session_state["active_feature_page"] == step_code
            curr_b = ensure_active_ax_bundle()
            assert curr_b is not None
            assert curr_b["parsed_meta"]["estimate_title"] == active_title
            guide = build_ai_workflow_guidance(
                step_code,
                curr_b["parsed_meta"],
                curr_b["decomp_result"],
                curr_b["comp_result"],
                curr_b["eval_result"],
            )
            assert len(guide["messages"]) >= 4

        # TEST 8: 브라우저 새로고침(세션 초기화) 후 디스크 분석 이력에서 자동 복원
        st.session_state.clear()
        restored = ensure_active_ax_bundle()
        assert restored is not None
        assert restored["parsed_meta"]["item_count"] == 30
        hist_list = load_analysis_history()
        assert len(hist_list) >= 1
        assert len(hist_list[0].get("revisions", [])) >= 1
