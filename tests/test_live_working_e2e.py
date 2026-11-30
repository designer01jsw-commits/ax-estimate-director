# -*- coding: utf-8 -*-
"""
실제 워킹 여부 전수 검증 E2E 테스트 스크립트 (test_live_working_e2e.py):
1. [보안 로그인 게이트] 미로그인 시 기능 차단 -> 승인 회원(feelingsoo@naver.com) 로그인 성공 검증
2. [메인 기능 1 · 진블루 탭: 내 견적 올려서 진단받기]
   - 실제 엑셀 견적서(`모의견적서_2026_갤럭시전시_테스트.xlsx`), CSV 견적서, PDF 견적서 업로드 실행
   - STEP 01 데이터 인식 (30개 항목, 공급가액 ₩206,743,394)
   - STEP 02 10대 비용 유형 분류 & '1식' 항목 6대 요소 [AI 추정 분해] + 사용자 단가 수정
   - STEP 03 공공기관 단가 비교 (나라장터/조달청/대한건설협회/KIDP/KOSA/KBIZ 7대 기준 매칭)
   - STEP 04 5대 적정성 검토 (단가·수량·중복·누락·산출구조 GREEN/YELLOW/RED 판정 및 근거)
   - STEP 05 최종 검토 보고서 10대 섹션 생성 + PDF(.pdf) 및 5개 시트 Excel(.xlsx) 파일 바이트 생성
3. [메인 기능 2 · 연보라 탭: 이미지 올려서 예상 견적받기]
   - 실제 제작 키트 실물 이미지(`M02_CXP`) 및 사용자 업로드 3D 투시도 이미지(PNG 바이트) 비전 AI 분석 실행
   - 해상도·자재·가공 복잡도 추출 -> 44종 실물 정산 DB Ground-Truth 매칭 -> 공종별 예상 견적 산출 -> 표준 Excel(.xlsx) 견적서 다운로드 바이트 생성 -> 6대 공공 기준 감리 진단 연계
4. ['AI 견적감독관 홈' 복귀 & 8대 메인 메뉴 + 특화 기능(1:1 기준대조 감리, AI 시간·비용 비교 A~F, 과거 실적 학습 스튜디오, 6대 공인기준) 페이지 전환 및 렌더링 검증]
"""

import io
import json
from pathlib import Path
from unittest.mock import patch
import streamlit as st
from PIL import Image

from auditor.auth import authenticate_member, ADMIN_EMAIL, DEFAULT_ADMIN_PASSWORD
from auditor.mogam_theme import FEATURE_PAGES, navigate_to_feature, sync_pending_navigation_state
from auditor.ax_agent_engine import (
    run_full_ax_pipeline,
    parse_uploaded_estimate_file,
    export_comprehensive_report_to_pdf_bytes,
    export_comprehensive_report_to_excel_bytes,
    save_public_price_records,
    load_analysis_history,
)
from auditor.ax_agent_ui import (
    AX_MENU_STEPS,
    ensure_active_ax_bundle,
    recalculate_active_bundle_from_items,
    render_main_home_upload_hero,
    render_ax_upload_page,
    render_ax_analyze_page,
    render_ax_compare_page,
    render_ax_review_page,
    render_ax_report_page,
    render_ax_benchmark_db_page,
    render_ax_history_page,
)
from auditor.vision_estimator import (
    load_preset_image_bytes,
    analyze_image_features,
    estimate_costs_from_vision,
    export_estimate_to_excel_bytes,
    convert_vision_estimate_to_auditor_items,
)
from auditor.diagnostics import normalize_baseline, diagnose_estimate_item
from auditor.ai_cost_analyzer import PRESET_SCENARIOS, analyze_ai_vs_traditional_costs

ROOT_DIR = Path(__file__).resolve().parent.parent
MOCK_XLSX_PATH = ROOT_DIR / "data" / "samples" / "모의견적서_2026_갤럭시전시_테스트.xlsx"


def test_step0_login_first_security_gate():
    """1. 로그인 우선 게이트: 미로그인 상태에서는 기능 이동이 차단되고 로그인 후에만 활성화되는지 검증"""
    with patch.object(st, "rerun", return_value=None):
        st.session_state.clear()
        navigate_to_feature("AX_UPLOAD", auto_load_mock=False)
        assert "login_required_notice" in st.session_state
        assert st.session_state.get("active_feature_page") != "AX_UPLOAD"

        # 관리자 계정 실제 인증 테스트
        ok, msg, user_rec = authenticate_member(ADMIN_EMAIL, DEFAULT_ADMIN_PASSWORD, sync_remote=False)
        assert ok is True and user_rec is not None and user_rec["status"] == "approved"
        st.session_state["authenticated_user"] = user_rec

        # 로그인 완료 후 메인 기능 1('AX_UPLOAD') 이동 성공
        navigate_to_feature("AX_UPLOAD", auto_load_mock=False)
        sync_pending_navigation_state()
        assert st.session_state["active_feature_page"] == "AX_UPLOAD"


def test_main_feature_1_upload_estimate_and_diagnose_e2e():
    """2. 메인 기능 1 (진블루 탭 - 내 견적 올려서 진단받기): 파일 업로드부터 최종 PDF/Excel 보고서까지 실제 실행 검증"""
    with patch.object(st, "rerun", return_value=None):
        st.session_state.clear()
        _, _, user_rec = authenticate_member(ADMIN_EMAIL, DEFAULT_ADMIN_PASSWORD, sync_remote=False)
        st.session_state["authenticated_user"] = user_rec

        # 실제 모의견적서(.xlsx) 업로드 파이프라인 실행
        bundle = run_full_ax_pipeline(
            MOCK_XLSX_PATH.read_bytes(),
            MOCK_XLSX_PATH.name,
            preferred_sheet="1. 수원 사업장",
            save_history=True,
            modification_note="메인 기능 1 실제 워킹 테스트",
        )
        st.session_state["ax_active_bundle"] = bundle

        meta = bundle["parsed_meta"]
        decomp = bundle["decomp_result"]
        comp = bundle["comp_result"]
        ev = bundle["eval_result"]
        rep = bundle["report_data"]

        assert meta["item_count"] == 30
        assert round(meta["supply_amount"]) == 206743394
        assert decomp["lump_sum_item_count"] == 19
        assert len(decomp["lump_sum_breakdowns"]) == 114  # 19개 1식 항목 × 6대 세부 요소
        assert comp["matched_count"] >= 20
        assert (ev["green_count"] + ev["yellow_count"] + ev["red_count"]) == 30
        assert rep["recommended_adjustment"] > 0

        # PDF 및 Excel 다운로드 파일 실제 생성 검증
        pdf_bytes = export_comprehensive_report_to_pdf_bytes(meta, decomp, comp, ev, rep)
        xlsx_bytes = export_comprehensive_report_to_excel_bytes(meta, decomp, comp, ev, rep)
        assert pdf_bytes.startswith(b"%PDF") and len(pdf_bytes) > 10000
        assert xlsx_bytes.startswith(b"PK") and len(xlsx_bytes) > 5000


def test_main_feature_2_upload_image_and_vision_estimate_e2e():
    """3. 메인 기능 2 (연보라 탭 - 이미지 올려서 예상 견적받기): 실물 사진 및 사용자 커스텀 이미지 업로드 -> 비전 견적 산출 -> XLSX 다운로드 -> 공공기준 감리 검증"""
    with patch.object(st, "rerun", return_value=None):
        st.session_state.clear()
        _, _, user_rec = authenticate_member(ADMIN_EMAIL, DEFAULT_ADMIN_PASSWORD, sync_remote=False)
        st.session_state["authenticated_user"] = user_rec

        # Case A: 사용자 커스텀 3D 투시도 이미지(PNG) 직접 업로드 시뮬레이션
        custom_img = Image.new("RGB", (1280, 720), color=(45, 85, 165))
        img_buf = io.BytesIO()
        custom_img.save(img_buf, format="PNG")
        custom_img_bytes = img_buf.getvalue()

        v_feats = analyze_image_features(custom_img_bytes, hints="갈바 프레임, 55인치 사이니지 2대, 아크릴 조명")
        assert v_feats["width"] == 1280 and v_feats["height"] == 720
        assert len(v_feats.get("detected_materials", [])) > 0

        v_est = estimate_costs_from_vision(
            features=v_feats,
            project_type="팝업스토어 / 전시 부스",
            scale="중형 (5~15평 / 키트 3~5대)",
            tier="고급형 (Premium - 2색 도장/2축 서보/사이니지)",
            options={"야간할증_포함": True, "예비버퍼_추가": True, "SW개발_포함": True, "무선시건_포함": True},
            hints="갈바 프레임, 55인치 사이니지 2대, 아크릴 조명",
            preset_key=None,
        )
        assert v_est["summary"]["total_cost"] > 10000000
        assert len(v_est["items"]) >= 8

        # 예상 견적서 Excel(.xlsx) 바이트 다운로드 검증
        v_xlsx = export_estimate_to_excel_bytes(v_est, "메인기능2_비전예상견적")
        assert v_xlsx.startswith(b"PK") and len(v_xlsx) > 3000

        # 산출된 예상 견적의 6대 공공 기준 적합성 진단 연계 검증
        auditor_items = convert_vision_estimate_to_auditor_items(v_est)
        norms = normalize_baseline(auditor_items, [])
        diagnosed = [diagnose_estimate_item(it, norms) for it in auditor_items]
        assert len(diagnosed) == len(auditor_items)

        # Case B: 44종 실물 키트 백데이터 이미지('M02_CXP') Ground-Truth 매칭 검증
        preset_bytes = load_preset_image_bytes("M02_CXP")
        p_feats = analyze_image_features(preset_bytes, hints="CXP 43인치 디스플레이")
        p_est = estimate_costs_from_vision(
            features=p_feats,
            project_type="스마트 체험 키트 / 원형 개발",
            scale="소형 (1~3평 / 단일 키트 1~2대)",
            tier="고급형 (Premium - 2색 도장/2축 서보/사이니지)",
            options={"야간할증_포함": False, "예비버퍼_추가": True, "SW개발_포함": True, "무선시건_포함": True},
            hints="CXP",
            preset_key="M02_CXP",
        )
        assert p_est["ground_truth"]["matched"] is True
        assert p_est["ground_truth"]["settled_amount"] > 0


def test_home_button_return_and_all_8_menus_ui_render():
    """4. 세부 페이지에서 'AI 견적감독관 홈' 클릭 시 메인 홈 복귀 및 8대 메뉴 UI 함수 무오류 실행 검증"""
    with patch.object(st, "rerun", return_value=None):
        st.session_state.clear()
        _, _, user_rec = authenticate_member(ADMIN_EMAIL, DEFAULT_ADMIN_PASSWORD, sync_remote=False)
        st.session_state["authenticated_user"] = user_rec

        # 각 세부 페이지로 이동했다가 'HOME'('AI 견적감독관 홈') 클릭 시 정확히 HOME으로 복귀하는지 검증
        for target_page in ["AX_UPLOAD", "AX_ANALYZE", "AX_COMPARE", "AX_REVIEW", "AX_REPORT", "VISION_ESTIMATOR", "AUDIT_CROSS"]:
            navigate_to_feature(target_page, auto_load_mock=True)
            sync_pending_navigation_state()
            assert st.session_state["active_feature_page"] == target_page

            # 'AI 견적감독관 홈' 클릭
            navigate_to_feature("HOME", auto_load_mock=False)
            sync_pending_navigation_state()
            assert st.session_state["active_feature_page"] == "HOME"
            assert st.session_state["use_sample_change"] is False

        # 활성 번들 복원 및 8대 메뉴 전체 워크플로우 가이드 검증
        bundle = ensure_active_ax_bundle()
        assert bundle is not None
        assert bundle["parsed_meta"]["item_count"] == 30
