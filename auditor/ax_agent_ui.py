# -*- coding: utf-8 -*-
"""
견적감독관 AI AX Agent 2.0 — 8대 메인 메뉴 통합 UI 모듈 (ax_agent_ui.py)

[메인 8대 메뉴 구조 (STEP 06)]
1. AI 견적감독관 홈 (HOME): 접속 즉시 대형 견적서 업로드 존 ("검토할 견적서를 업로드하세요.") + 최근 분석 이력 + 기존 포털 기능 연동
2. 견적서 업로드 (AX_UPLOAD): STEP 01 파일 업로드(PDF/XLSX/XLS/CSV), 메타데이터·원본 대조 및 사용자 직접 수정
3. 견적서 분석 (AX_ANALYZE): STEP 02 10대 비용 유형 자동 분류 + '1식' 항목 AI 추정 분해 및 사용자 수정/승인
4. 단가 비교 (AX_COMPARE): STEP 03 공공기관·물가 자료 7대 기준 비교, 차이율·신뢰도·AI 검토 의견
5. 적정성 검토 (AX_REVIEW): STEP 04 5대 기준(단가·수량·중복·누락·산출구조) GREEN/YELLOW/RED 판정 및 근거
6. 최종 검토 보고서 (AX_REPORT): STEP 05 10대 섹션 종합 보고서 + PDF 및 Excel 다운로드 + 조정 금액 승인
7. 기준 데이터 관리 (AX_BENCHMARK_DB): 공공 단가 DB 조회, Excel/CSV 단가 등록 및 버전 업데이트
8. 분석 이력 (AX_HISTORY): STEP 08 프로젝트별 분석 이력 복원, 수정 이력 및 새 기준 단가 재분석 비교
"""

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import pandas as pd
import streamlit as st

from auditor.mogam_theme import (
    clean_html,
    navigate_to_feature,
    render_page_section_header,
    render_state_card,
)
from auditor.ax_agent_engine import (
    COST_TYPES_10,
    DATA_DIR,
    build_ai_workflow_guidance,
    build_comprehensive_review_report,
    compare_items_with_public_benchmarks,
    decompose_all_estimate_items,
    ensure_default_history_seeded,
    evaluate_5_criteria_appropriateness,
    export_comprehensive_report_to_excel_bytes,
    export_comprehensive_report_to_pdf_bytes,
    load_analysis_history,
    load_public_price_db,
    run_full_ax_pipeline,
    save_analysis_to_history,
    save_public_price_records,
)


AX_MENU_STEPS: List[Tuple[str, str, str]] = [
    ("HOME", "1. AI 견적감독관 홈", "🏠"),
    ("AX_UPLOAD", "2. 견적서 업로드", "📤"),
    ("AX_ANALYZE", "3. 견적서 분석", "🧩"),
    ("AX_COMPARE", "4. 단가 비교", "⚖️"),
    ("AX_REVIEW", "5. 적정성 검토", "🚦"),
    ("AX_REPORT", "6. 최종 검토 보고서", "📑"),
    ("AX_BENCHMARK_DB", "7. 기준 데이터 관리", "🏛️"),
    ("AX_HISTORY", "8. 분석 이력", "🗂️"),
]


def ensure_active_ax_bundle() -> Optional[Dict[str, Any]]:
    """
    모든 페이지가 동일한 현재 분석 견적서 데이터를 공유하도록 보장합니다.
    세션에 활성 번들이 없으면 가장 최근 분석 이력(또는 시드된 모의견적서)을 자동 복원합니다 (STEP 06, STEP 08).
    """
    if "ax_active_bundle" in st.session_state and isinstance(st.session_state["ax_active_bundle"], dict):
        return st.session_state["ax_active_bundle"]

    history = ensure_default_history_seeded()
    if history:
        latest = history[0]
        bundle = {
            "parsed_meta": latest["parsed_meta"],
            "decomp_result": latest["decomp_result"],
            "comp_result": latest["comp_result"],
            "eval_result": latest["eval_result"],
            "report_data": latest["report_data"],
            "history_entry": latest,
        }
        st.session_state["ax_active_bundle"] = bundle
        return bundle
    return None


def recalculate_active_bundle_from_items(
    parsed_meta: Dict[str, Any],
    updated_items: List[Dict[str, Any]],
    modification_note: str = "사용자 데이터 수정 반영",
    user_approved_adjustment: Optional[float] = None,
) -> Dict[str, Any]:
    """사용자가 항목(단가·수량·규격)을 수정하거나 기준 단가 DB가 업데이트되었을 때 전 단계를 즉시 재계산합니다."""
    supply_amt = sum(float(x.get("금액", 0.0) or (float(x.get("수량", 1.0) or 1.0) * float(x.get("단가", 0.0) or 0.0))) for x in updated_items)
    vat_amt = round(supply_amt * 0.1, 0)
    parsed_meta = dict(parsed_meta)
    parsed_meta["items"] = updated_items
    parsed_meta["item_count"] = len(updated_items)
    parsed_meta["supply_amount"] = supply_amt
    parsed_meta["vat_amount"] = vat_amt
    parsed_meta["total_amount"] = supply_amt + vat_amt
    parsed_meta["uncertain_count"] = sum(1 for x in updated_items if x.get("확인필요여부"))

    decomp_res = decompose_all_estimate_items(updated_items)
    comp_res = compare_items_with_public_benchmarks(decomp_res["classified_items"])
    eval_res = evaluate_5_criteria_appropriateness(parsed_meta, decomp_res, comp_res)
    rep_data = build_comprehensive_review_report(
        parsed_meta, decomp_res, comp_res, eval_res, user_approved_adjustment=user_approved_adjustment
    )
    hist_entry = save_analysis_to_history(
        parsed_meta, decomp_res, comp_res, eval_res, rep_data, modification_note=modification_note
    )

    bundle = {
        "parsed_meta": parsed_meta,
        "decomp_result": decomp_res,
        "comp_result": comp_res,
        "eval_result": eval_res,
        "report_data": rep_data,
        "history_entry": hist_entry,
    }
    st.session_state["ax_active_bundle"] = bundle
    return bundle


def render_ax_workflow_guidance_banner(current_step: str, key_suffix: str = "top") -> None:
    """
    STEP 07: 사용자 중심 AI 업무 안내 배너.
    현재 분석 상태 요약 메시지들과 이전 단계 / 다음 단계 이동 버튼을 모든 페이지 상단에 표시합니다.
    """
    bundle = ensure_active_ax_bundle()
    parsed_meta = bundle["parsed_meta"] if bundle else None
    decomp_res = bundle["decomp_result"] if bundle else None
    comp_res = bundle["comp_result"] if bundle else None
    eval_res = bundle["eval_result"] if bundle else None

    guide = build_ai_workflow_guidance(current_step, parsed_meta, decomp_res, comp_res, eval_res)
    bullets_html = "".join(
        f"<li style='margin-bottom: 4px;'>{m}</li>" for m in guide["messages"]
    )

    st.markdown(
        clean_html(
            f"""
            <div style="background: linear-gradient(135deg, #EEF4FF 0%, #F8FAFC 100%); border: 1.5px solid #BFDBFE; border-left: 5px solid #0066FF; border-radius: 20px; padding: 20px 24px; margin-bottom: 16px; box-shadow: 0 4px 14px rgba(0, 102, 255, 0.05);">
                <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; margin-bottom: 8px;">
                    <span style="font-size: 16px; font-weight: 800; color: #191F28;">{guide['headline']}</span>
                    <span style="background: #0066FF; color: #FFFFFF; font-size: 12px; font-weight: 800; padding: 4px 12px; border-radius: 999px;">AI 워크플로우 자동 안내</span>
                </div>
                <ul style="margin: 0; padding-left: 20px; font-size: 14px; color: #334155; line-height: 1.65;">
                    {bullets_html}
                </ul>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

    # 단계별 빠른 이동 버튼 바 (이전 단계 / 현재 안내된 다음 단계 / 전체 4대 핵심 액션)
    b1, b2, b3, b4, b5 = st.columns([1.25, 1.1, 1.1, 1.1, 1.15])
    with b1:
        if st.button(guide["next_button_label"], type="primary", use_container_width=True, key=f"ax_guide_next_{current_step}_{key_suffix}"):
            navigate_to_feature(guide["next_step_code"], auto_load_mock=True)
    with b2:
        if st.button("🧩 견적서 분석하기", use_container_width=True, key=f"ax_guide_s2_{current_step}_{key_suffix}"):
            navigate_to_feature("AX_ANALYZE", auto_load_mock=True)
    with b3:
        if st.button("⚖️ 단가 비교 시작하기", use_container_width=True, key=f"ax_guide_s3_{current_step}_{key_suffix}"):
            navigate_to_feature("AX_COMPARE", auto_load_mock=True)
    with b4:
        if st.button("🚦 적정성 검토하기", use_container_width=True, key=f"ax_guide_s4_{current_step}_{key_suffix}"):
            navigate_to_feature("AX_REVIEW", auto_load_mock=True)
    with b5:
        if st.button("📑 최종 보고서 생성하기", use_container_width=True, key=f"ax_guide_s5_{current_step}_{key_suffix}"):
            navigate_to_feature("AX_REPORT", auto_load_mock=True)


def render_main_home_upload_hero(key_prefix: str = "home_hero") -> None:
    """
    메인 페이지 최상단 양대 핵심 액션 히어로:
    1) [좌측 메인] 📤 내 견적 올려서 진단받기 (PDF, XLSX, XLS, CSV 업로드 즉시 AI 분해·공공단가 비교·적정성 진단)
    2) [우측 메인] 📷 이미지 올려서 예상 견적받기 (3D 투시도·현장 사진·도면 PNG, JPG, WEBP 업로드 즉시 비전 AI 예상견적 산출)
    """
    from auditor.vision_estimator import analyze_image_features, estimate_costs_from_vision

    st.markdown(
        clean_html(
            """
            <div style="text-align: center; margin: 6px 0 18px 0;">
                <div style="display: inline-flex; align-items: center; gap: 8px; background: #E8F1FF; color: #0066FF; font-size: 13px; font-weight: 800; padding: 6px 18px; border-radius: 999px; margin-bottom: 10px;">
                    <span>🚀 CHEIL AI 견적감독관 2.0</span>
                    <span>·</span>
                    <span>원하시는 메인 서비스를 선택해 파일을 올려주세요</span>
                </div>
                <h1 style="margin: 0 0 8px 0 !important; font-size: clamp(25px, 2.8vw, 33px) !important; font-weight: 900 !important; color: #191F28 !important; letter-spacing: -0.025em;">
                    내 견적 올려서 진단받기 &nbsp;vs&nbsp; 이미지 올려서 예상 견적받기
                </h1>
                <p style="margin: 0 auto; max-width: 760px; font-size: 15.5px; color: #667085; line-height: 1.55;">
                    이미 받은 견적서(PDF·엑셀)의 단가 적정성을 검증하거나, 3D 투시도·현장 사진 한 장으로 공인 기준 예상 견적서를 1초 만에 산출하세요.
                </p>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

    col_est, col_img = st.columns(2, gap="large")

    # ==========================================================================
    # [메인 기능 1] 내 견적 올려서 진단받기 (PDF, XLSX, XLS, CSV -> AI 견적 분석·단가 비교·적정성 진단)
    # ==========================================================================
    with col_est:
        st.markdown(
            clean_html(
                """
                <div style="background: linear-gradient(145deg, #0066FF 0%, #0052CC 100%); color: #FFFFFF; border: 2px solid #0047B3; border-radius: 22px; padding: 26px 26px 20px 26px; margin-bottom: 12px; box-shadow: 0 14px 32px rgba(0, 102, 255, 0.24);">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;">
                        <span style="background: rgba(255, 255, 255, 0.22); color: #FFFFFF; border: 1px solid rgba(255, 255, 255, 0.35); font-size: 12.5px; font-weight: 800; padding: 5px 14px; border-radius: 999px;">
                            메인 기능 1 · 견적 적정성 진단
                        </span>
                        <div style="width: 48px; height: 48px; border-radius: 14px; background: rgba(255, 255, 255, 0.18); border: 1px solid rgba(255, 255, 255, 0.32); display: flex; align-items: center; justify-content: center; font-size: 26px;">
                            📊
                        </div>
                    </div>
                    <h2 style="margin: 0 0 8px 0 !important; font-size: 25px !important; font-weight: 900 !important; color: #FFFFFF !important; letter-spacing: -0.02em;">
                        📤 내 견적 올려서 진단받기
                    </h2>
                    <p style="margin: 0 0 14px 0; font-size: 14px; color: rgba(255, 255, 255, 0.92); line-height: 1.55;">
                        검토할 견적서를 업로드하면 AI가 <strong style="color: #FFFFFF; text-decoration: underline;">10대 비용 분해 · '1식' 항목 세부 분해 · 공공기관 단가 비교 · 5대 적정성(GREEN/YELLOW/RED) 진단</strong> 및 종합 보고서까지 자동 완성합니다.
                    </p>
                    <div style="display: flex; gap: 6px; flex-wrap: wrap;">
                        <span style="background: rgba(255,255,255,0.2); color: #FFFFFF; padding: 4px 12px; border-radius: 999px; font-size: 12px; font-weight: 700;">📄 PDF</span>
                        <span style="background: rgba(255,255,255,0.2); color: #FFFFFF; padding: 4px 12px; border-radius: 999px; font-size: 12px; font-weight: 700;">📊 XLSX / XLS</span>
                        <span style="background: rgba(255,255,255,0.2); color: #FFFFFF; padding: 4px 12px; border-radius: 999px; font-size: 12px; font-weight: 700;">📑 CSV</span>
                        <span style="background: #FFFFFF; color: #0066FF; padding: 4px 12px; border-radius: 999px; font-size: 12px; font-weight: 800;">⚡ 업로드 즉시 진단 이동</span>
                    </div>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )

        uploaded_est = st.file_uploader(
            "📥 [내 견적 올려서 진단받기] 여기에 견적서 파일(PDF, XLSX, XLS, CSV)을 드래그 앤 드롭하거나 선택하세요",
            type=["pdf", "xlsx", "xls", "csv"],
            key=f"{key_prefix}_instant_uploader",
        )
        if uploaded_est is not None:
            file_sig = f"{uploaded_est.name}_{uploaded_est.size}"
            if st.session_state.get("_last_auto_analyzed_sig") != file_sig:
                with st.spinner(f"🤖 '{uploaded_est.name}' 견적서를 분해하고 공공기관 단가 DB와 대조 진단 중입니다..."):
                    bundle = run_full_ax_pipeline(
                        uploaded_est.getvalue(),
                        uploaded_est.name,
                        save_history=True,
                        modification_note="메인 홈 '내 견적 올려서 진단받기' 즉시 업로드 분석",
                    )
                    st.session_state["ax_active_bundle"] = bundle
                    st.session_state["_last_auto_analyzed_sig"] = file_sig
                st.success(f"✅ '{uploaded_est.name}' AI 진단 완료! 상세 진단 페이지로 이동합니다.")
                navigate_to_feature("AX_ANALYZE", auto_load_mock=True)

        e_b1, e_b2 = st.columns(2)
        with e_b1:
            if st.button("📤 내 견적 올려서 진단받기 (전용 화면) →", type="primary", use_container_width=True, key=f"{key_prefix}_btn_go_upload"):
                navigate_to_feature("AX_UPLOAD", auto_load_mock=False)
        with e_b2:
            if st.button("🧪 샘플 모의견적서로 1초 진단 체험 →", use_container_width=True, key=f"{key_prefix}_btn_mock_start"):
                mock_p = DATA_DIR / "samples" / "모의견적서_2026_갤럭시전시_테스트.xlsx"
                if mock_p.exists():
                    with st.spinner("🤖 모의견적서를 분석하고 공공단가와 비교 중입니다..."):
                        bundle = run_full_ax_pipeline(
                            mock_p.read_bytes(),
                            mock_p.name,
                            preferred_sheet="1. 수원 사업장",
                            save_history=True,
                            modification_note="메인 홈 모의견적서 원클릭 진단",
                        )
                        st.session_state["ax_active_bundle"] = bundle
                navigate_to_feature("AX_ANALYZE", auto_load_mock=True)

    # ==========================================================================
    # [메인 기능 2] 이미지 올려서 예상 견적받기 (PNG, JPG, WEBP -> 비전 AI 공간·키트 예상 견적서 산출)
    # ==========================================================================
    with col_img:
        st.markdown(
            clean_html(
                """
                <div style="background: #EFEAFF; border: 2.5px solid #C4B5FD; border-radius: 22px; padding: 26px 26px 20px 26px; margin-bottom: 12px; box-shadow: 0 14px 32px rgba(107, 33, 255, 0.12);">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;">
                        <span style="background: #6B21FF; color: #FFFFFF; font-size: 12.5px; font-weight: 800; padding: 5px 14px; border-radius: 999px;">
                            메인 기능 2 · 비전 AI 예상견적
                        </span>
                        <div style="width: 48px; height: 48px; border-radius: 14px; background: #FFFFFF; border: 1px solid #DDD6FE; display: flex; align-items: center; justify-content: center; font-size: 26px; box-shadow: 0 4px 12px rgba(107, 33, 255, 0.12);">
                            📷
                        </div>
                    </div>
                    <h2 style="margin: 0 0 8px 0 !important; font-size: 25px !important; font-weight: 900 !important; color: #191F28 !important; letter-spacing: -0.02em;">
                        📷 이미지 올려서 예상 견적받기
                    </h2>
                    <p style="margin: 0 0 14px 0; font-size: 14px; color: #4C1D95; line-height: 1.55;">
                        전시 부스 <strong style="color: #5B21B6;">3D 투시도 · 현장 사진 · 키트 렌더링 이미지</strong>를 올리면 AI가 자재·가공 복잡도를 인식하고 <strong style="color: #5B21B6;">25.6억 44종 실물 정산 DB 및 6대 공인단가 기반 예상 견적서(.xlsx)</strong>를 산출합니다.
                    </p>
                    <div style="display: flex; gap: 6px; flex-wrap: wrap;">
                        <span style="background: #FFFFFF; color: #6B21FF; border: 1px solid #DDD6FE; padding: 4px 12px; border-radius: 999px; font-size: 12px; font-weight: 800;">🖼️ PNG / JPG / WEBP</span>
                        <span style="background: #FFFFFF; color: #6B21FF; border: 1px solid #DDD6FE; padding: 4px 12px; border-radius: 999px; font-size: 12px; font-weight: 800;">📐 3D 투시도 · 현장사진</span>
                        <span style="background: #6B21FF; color: #FFFFFF; padding: 4px 12px; border-radius: 999px; font-size: 12px; font-weight: 800;">⚡ 업로드 즉시 예상견적 산출</span>
                    </div>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )

        uploaded_img = st.file_uploader(
            "📷 [이미지 올려서 예상 견적받기] 여기에 3D 투시도·현장 사진(PNG, JPG, WEBP)을 드래그 앤 드롭하거나 선택하세요",
            type=["png", "jpg", "jpeg", "webp"],
            key=f"{key_prefix}_instant_vision_uploader",
        )
        if uploaded_img is not None:
            img_sig = f"v_{uploaded_img.name}_{uploaded_img.size}"
            if st.session_state.get("_last_auto_vision_sig") != img_sig:
                with st.spinner(f"🤖 '{uploaded_img.name}' 이미지를 비전 AI로 분석하여 공종별 예상 견적서를 산출 중입니다..."):
                    img_bytes = uploaded_img.getvalue()
                    v_feats = analyze_image_features(img_bytes, hints="메인 홈 업로드 이미지 자동 비전 분석")
                    v_est = estimate_costs_from_vision(
                        features=v_feats,
                        project_type=v_feats.get("detected_type", "팝업스토어 / 전시 부스"),
                        scale="중형 (5~15평 / 키트 3~5대)",
                        tier="고급형 (Premium - 2색 도장/2축 서보/사이니지)",
                        options={
                            "야간할증_포함": False,
                            "예비버퍼_추가": True,
                            "SW개발_포함": True,
                            "무선시건_포함": True,
                        },
                        hints="메인 홈 이미지 직접 업로드",
                        preset_key=None,
                    )
                    st.session_state["home_uploaded_vision_bytes"] = img_bytes
                    st.session_state["home_uploaded_vision_name"] = uploaded_img.name
                    st.session_state["last_vision_estimate"] = v_est
                    st.session_state["last_vision_features"] = v_feats
                    st.session_state["_last_auto_vision_sig"] = img_sig
                    st.session_state["v_img_mode_ trigger_upload"] = True
                st.success(f"✅ '{uploaded_img.name}' 비전 AI 예상 견적 산출 완료! 결과 페이지로 이동합니다.")
                navigate_to_feature("VISION_ESTIMATOR", auto_load_mock=False)

        v_b1, v_b2 = st.columns(2)
        with v_b1:
            if st.button("📷 이미지 올려서 예상 견적받기 (전용 화면) →", type="primary", use_container_width=True, key=f"{key_prefix}_btn_go_vision"):
                st.session_state["v_img_mode_trigger_upload"] = True
                navigate_to_feature("VISION_ESTIMATOR", auto_load_mock=False)
        with v_b2:
            if st.button("🖼️ 44종 실물 제작 키트 사진으로 체험 →", use_container_width=True, key=f"{key_prefix}_btn_vision_sample"):
                st.session_state["auto_run_vision_once"] = True
                navigate_to_feature("VISION_ESTIMATOR", auto_load_mock=False)

    # 하단 최근 분석 이력 빠른 복원 바
    history = ensure_default_history_seeded()
    if history:
        st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)
        h_cols = st.columns([1.1, 1.3, 1.3, 1.3])
        with h_cols[0]:
            st.markdown(
                "<div style='padding: 8px 12px; font-size: 13.5px; font-weight: 800; color: #0066FF;'>🗂️ 최근 진단 이력 바로 열기:</div>",
                unsafe_allow_html=True,
            )
        for idx, h in enumerate(history[:3]):
            with h_cols[idx + 1]:
                lbl = f"📄 {h['estimate_title'][:16]} (₩{h['supply_amount']/1e8:.2f}억 · {h['item_count']}건)"
                if st.button(lbl, use_container_width=True, key=f"{key_prefix}_recent_hist_{idx}"):
                    st.session_state["ax_active_bundle"] = {
                        "parsed_meta": h["parsed_meta"],
                        "decomp_result": h["decomp_result"],
                        "comp_result": h["comp_result"],
                        "eval_result": h["eval_result"],
                        "report_data": h["report_data"],
                        "history_entry": h,
                    }
                    navigate_to_feature("AX_ANALYZE", auto_load_mock=False)


# ==============================================================================
# 페이지 2: 견적서 업로드 & 데이터 인식 (STEP 01)
# ==============================================================================
def render_ax_upload_page() -> None:
    render_page_section_header(
        eyebrow="STEP 01 · ESTIMATE UPLOAD & DATA EXTRACTION",
        title="📤 견적서 업로드 및 AI 데이터 자동 인식",
        description="PDF, XLSX, XLS, CSV 형식의 견적서를 업로드하면 AI가 제목·업체명·작성일·공급가액·부가세 및 품목별 규격·수량·단가·금액·산출근거를 자동 추출합니다. 추출된 데이터는 원본과 대조하며 직접 수정할 수 있습니다.",
        badge_text="PDF · XLSX · XLS · CSV 지원",
    )
    render_ax_workflow_guidance_banner("AX_UPLOAD", key_suffix="upload_page")

    col_up, col_sample = st.columns([1.8, 1.2], gap="large")
    with col_up:
        u_file = st.file_uploader(
            "검토할 견적서 파일 업로드 (PDF, XLSX, XLS, CSV)",
            type=["pdf", "xlsx", "xls", "csv"],
            key="ax_step1_file_uploader",
        )
        if u_file is not None:
            sig = f"step1_{u_file.name}_{u_file.size}"
            if st.session_state.get("_step1_analyzed_sig") != sig:
                with st.spinner(f"⏳ [RUNNING] '{u_file.name}' 데이터 구조를 인식 중입니다..."):
                    bundle = run_full_ax_pipeline(
                        u_file.getvalue(),
                        u_file.name,
                        save_history=True,
                        modification_note="STEP 01 견적서 업로드 및 자동 인식",
                    )
                    st.session_state["ax_active_bundle"] = bundle
                    st.session_state["_step1_analyzed_sig"] = sig
                st.success(f"● [SUCCESS] '{u_file.name}' 데이터 추출 완료! 아래에서 추출 결과를 확인하거나 [견적서 분석하기]로 이동하세요.")

    with col_sample:
        st.markdown("**⚡ 내장 테스트 견적서로 즉시 불러오기**")
        sample_files = [
            ("모의견적서_2026_갤럭시전시_테스트.xlsx", "🧪 2026 갤럭시 전시 모의견적서 (30건)"),
            ("전시_홍대점_변경내역.xlsx", "🏢 홍대점 전시 공사 견적서"),
            ("P001_변경내역.xlsx", "🔬 국립과학관 체험전시 키트 견적서"),
        ]
        for s_i, (s_fn, s_title) in enumerate(sample_files):
            if st.button(s_title, use_container_width=True, key=f"ax_up_sample_btn_{s_i}"):
                sp = next((p for p in [DATA_DIR / "samples" / s_fn, DATA_DIR / s_fn] if p.exists()), None)
                if sp:
                    bundle = run_full_ax_pipeline(
                        sp.read_bytes(),
                        sp.name,
                        save_history=True,
                        modification_note=f"샘플 견적서({s_fn}) 로드",
                    )
                    st.session_state["ax_active_bundle"] = bundle
                    st.rerun()

    bundle = ensure_active_ax_bundle()
    if not bundle:
        render_state_card(kind="empty", title="업로드된 견적서가 없습니다.", message="위 업로더에 파일을 올려주세요.")
        return

    meta = bundle["parsed_meta"]

    # 다중 시트가 있는 경우 시트 변경 지원
    if len(meta.get("sheets", [])) > 1:
        st.markdown("##### 📑 다중 시트 감지됨 — 분석 대상 시트 선택")
        curr_s = meta.get("selected_sheet", meta["sheets"][0])
        s_idx = meta["sheets"].index(curr_s) if curr_s in meta["sheets"] else 0
        chosen_sheet = st.selectbox(
            "분석할 엑셀 시트를 변경하면 즉시 해당 시트를 재인식합니다.",
            meta["sheets"],
            index=s_idx,
            key="ax_step1_sheet_selector",
        )
        if chosen_sheet != curr_s:
            saved_p = Path(meta.get("saved_path", ""))
            if not saved_p.exists():
                saved_p = DATA_DIR / "samples" / meta["file_name"]
            if saved_p.exists():
                bundle = run_full_ax_pipeline(
                    saved_p.read_bytes(),
                    meta["file_name"],
                    preferred_sheet=chosen_sheet,
                    save_history=True,
                    modification_note=f"시트 변경 ({chosen_sheet})",
                )
                st.session_state["ax_active_bundle"] = bundle
                st.rerun()

    # 불확실 항목 사용자 확인 요청 알림
    if meta.get("uncertain_notices"):
        with st.expander(f"⚠️ AI 데이터 인식 확인 요청 ({len(meta['uncertain_notices'])}건) — 클릭하여 확인", expanded=True):
            for notice in meta["uncertain_notices"]:
                st.warning(notice)

    st.markdown("##### 📋 1. 추출된 견적서 기본 정보 (수정 가능)")
    m_c1, m_c2, m_c3, m_c4 = st.columns(4)
    new_title = m_c1.text_input("견적서 제목", value=meta.get("estimate_title", ""), key="ax_meta_title")
    new_vendor = m_c2.text_input("제출 업체명", value=meta.get("vendor_name", ""), key="ax_meta_vendor")
    new_date = m_c3.text_input("견적 작성일", value=meta.get("estimate_date", ""), key="ax_meta_date")
    m_c4.metric("전체 견적 금액 (VAT포함)", f"₩{meta.get('total_amount', 0):,.0f}", f"공급가액 ₩{meta.get('supply_amount', 0):,.0f} + 부가세 ₩{meta.get('vat_amount', 0):,.0f}")

    st.markdown("##### ✏️ 2. 추출된 세부 항목 및 원본 비교·수정 테이블")
    st.caption("표의 품목명, 규격, 단위, 수량, 단가, 금액, 비고, 산출근거를 직접 클릭하여 수정한 뒤 [수정 데이터 반영 및 재분석]을 누르면 전 단계에 즉시 반영됩니다.")

    df_items = pd.DataFrame(meta["items"])
    edited_df = st.data_editor(
        df_items,
        num_rows="dynamic",
        use_container_width=True,
        key="ax_step1_items_editor",
    )

    c_save, c_next = st.columns([1.2, 1.2])
    with c_save:
        if st.button("💾 수정한 견적 데이터 저장 및 전체 단계 재분석", type="secondary", use_container_width=True, key="btn_step1_save_edits"):
            meta["estimate_title"] = new_title
            meta["vendor_name"] = new_vendor
            meta["estimate_date"] = new_date
            recalculate_active_bundle_from_items(meta, edited_df.to_dict(orient="records"), modification_note="STEP 01 사용자 항목 직접 수정")
            st.success("✅ 수정된 데이터가 원본과 분리되어 안전하게 반영되었으며 모든 분석 결과가 갱신되었습니다.")
    with c_next:
        if st.button("🧩 [다음 단계] STEP 02. AI 견적서 자동 분해로 이동 →", type="primary", use_container_width=True, key="btn_step1_go_step2"):
            meta["estimate_title"] = new_title
            meta["vendor_name"] = new_vendor
            meta["estimate_date"] = new_date
            recalculate_active_bundle_from_items(meta, edited_df.to_dict(orient="records"), modification_note="STEP 01 확인 완료")
            navigate_to_feature("AX_ANALYZE", auto_load_mock=False)


# ==============================================================================
# 페이지 3: AI 견적서 자동 분해 (STEP 02)
# ==============================================================================
def render_ax_analyze_page() -> None:
    render_page_section_header(
        eyebrow="STEP 02 · AI COST TYPE CLASSIFICATION & LUMP-SUM DECOMPOSITION",
        title="🧩 AI 견적서 10대 비용 유형 분류 & '1식' 항목 정밀 분해",
        description="AI가 모든 견적 항목을 10대 비용 유형(재료비·노무비·장비비·운송비·설치비·제작비·경비·일반관리비·기업이윤·기타)으로 자동 분류하고, '1식'으로 묶인 복합 항목을 주요 자재·가공비·제작인건비·도장마감·운송·설치비로 'AI 추정 분해'합니다.",
        badge_text="실제 확인 금액 vs AI 추정 분해 구분",
    )
    render_ax_workflow_guidance_banner("AX_ANALYZE", key_suffix="analyze_page")

    bundle = ensure_active_ax_bundle()
    if not bundle:
        return
    meta = bundle["parsed_meta"]
    decomp = bundle["decomp_result"]

    # 상단 요약 지표 (실제 확인된 금액 vs 1식 추정 분해 대상 금액 명확히 구분)
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("총 공급가액 (VAT 별도)", f"₩{meta['supply_amount']:,.0f}", f"총 {meta['item_count']}개 항목")
    k2.metric("✅ 개별 단가·물량 확인 금액", f"₩{decomp['confirmed_amount_total']:,.0f}", "원본 단가×수량 확인됨")
    k3.metric("🔍 '1식' 복합 묶음 금액", f"₩{decomp['lump_sum_amount_total']:,.0f}", f"{decomp['lump_sum_item_count']}개 항목 (세부분해 대상)")
    k4.metric("10대 비용 유형 분류 완료", f"{sum(1 for x in decomp['cost_type_summary'] if x['항목수'] > 0)}개 분야", "100% 자동 매핑")

    st.markdown("##### 📊 1. 10대 비용 유형별 구성비 분석")
    df_ct = pd.DataFrame([
        {
            "비용 유형 (10대 분류)": r["비용유형"],
            "항목 수": f"{r['항목수']}건",
            "합계 금액": f"₩{r['합계금액']:,.0f}",
            "구성 비중(%)": f"{r['구성비(%)']:.1f}%",
        }
        for r in decomp["cost_type_summary"]
    ])
    st.dataframe(df_ct, use_container_width=True, hide_index=True)

    st.markdown("---")
    st.markdown("##### 🗂️ 2. 전체 항목별 비용 유형 분류 및 AI 분석 의견 (수정 가능)")
    df_cls = pd.DataFrame(decomp["classified_items"])
    edited_cls_df = st.data_editor(
        df_cls,
        use_container_width=True,
        hide_index=True,
        key="ax_step2_classified_editor",
        column_config={
            "비용유형": st.column_config.SelectboxColumn("비용유형 (수정 가능)", options=COST_TYPES_10),
        },
    )

    st.markdown("---")
    st.markdown("##### 🔬 3. '1식' 통합 항목 AI 추정 세부 분해 (주요 자재 / 가공비 / 제작 인건비 / 도장·마감 / 운송비 / 설치비)")
    st.info(
        "💡 **원칙 준수 안내:** 원본 견적서에 세부 내역이 없는 '1식' 항목은 임의로 확정하지 않고 반드시 **`[AI 추정 분해]`**로 표시하며, "
        "**실제 확인 금액(`₩0`)**과 **AI 추정 금액**을 명확히 구분합니다. 사용자는 아래 표에서 추정 금액을 검토·수정하고 **승인**할 수 있습니다."
    )

    if decomp["lump_sum_breakdowns"]:
        df_lump = pd.DataFrame(decomp["lump_sum_breakdowns"])
        edited_lump_df = st.data_editor(
            df_lump,
            use_container_width=True,
            hide_index=True,
            key="ax_step2_lump_editor",
            column_config={
                "사용자승인": st.column_config.SelectboxColumn(
                    "사용자 승인 상태",
                    options=["승인 대기 (수정 가능)", "✅ 사용자 검토·승인 완료", "⚠️ 협력사 산출서 재요청"],
                )
            },
        )
        if st.button("✅ '1식' 항목 세부 분해 수정내역 및 사용자 승인 저장", use_container_width=True, key="btn_step2_approve_lump"):
            bundle["decomp_result"]["lump_sum_breakdowns"] = edited_lump_df.to_dict(orient="records")
            bundle["decomp_result"]["classified_items"] = edited_cls_df.to_dict(orient="records")
            st.session_state["ax_active_bundle"] = bundle
            st.success("● [SUCCESS] '1식' 항목 세부 분해 승인 상태가 저장되었습니다.")
    else:
        st.success("모든 항목이 개별 수량과 단가로 명확히 기재되어 있어 '1식' 추정 분해 대상이 없습니다.")

    nav_prev, nav_next = st.columns(2)
    with nav_prev:
        if st.button("← [이전 단계] STEP 01. 견적서 업로드 및 원본 수정으로", use_container_width=True, key="btn_step2_back_step1"):
            navigate_to_feature("AX_UPLOAD", auto_load_mock=False)
    with nav_next:
        if st.button("⚖️ [다음 단계] STEP 03. 공공기관 단가 비교 시작하기 →", type="primary", use_container_width=True, key="btn_step2_go_step3"):
            navigate_to_feature("AX_COMPARE", auto_load_mock=False)


# ==============================================================================
# 페이지 4: 공공기관 및 공신력 있는 단가 자료 비교 (STEP 03)
# ==============================================================================
def render_ax_compare_page() -> None:
    render_page_section_header(
        eyebrow="STEP 03 · PUBLIC & AUTHORITATIVE BENCHMARK PRICE COMPARISON",
        title="⚖️ 공공기관 및 공신력 있는 단가 자료 정밀 비교",
        description="나라장터 종합쇼핑몰, 조달청 가격정보, 표준품셈, 표준시장단가, 대한건설협회 시중노임단가, KIDP·KOSA·KBIZ 및 사용자 등록 단가 DB와 7대 기준(품목명·규격·단위·재질·수량·기준시점·지역)으로 비교합니다.",
        badge_text="7대 다차원 비교 · 신뢰도 표기",
    )
    render_ax_workflow_guidance_banner("AX_COMPARE", key_suffix="compare_page")

    bundle = ensure_active_ax_bundle()
    if not bundle:
        return
    comp = bundle["comp_result"]
    rows = comp["comparison_rows"]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("적용 기준단가 DB 버전", comp.get("db_version", "-"), f"갱신: {comp.get('db_updated_at', '-')}")
    c2.metric("공공·표준단가 매칭 완료", f"{comp['matched_count']}건", f"전체 {len(rows)}건 중")
    c3.metric("단가 차이 +25% 초과 항목", f"{comp['high_diff_count']}건", "사양 및 산출근거 확인 대상", delta_color="inverse")
    c4.metric("비교 자료 없음", f"{comp['unmatched_count']}건", "기준 데이터 관리에서 추가 가능")

    st.info(
        "💡 **데이터 소스 투명성 원칙:** 외부 실시간 인증이 필요한 비공개 API는 임의로 연결된 것처럼 표시하지 않으며, "
        "공표된 공공 고시 기준(조달청·대한건설협회·KIDP·KOSA·KBIZ·표준시장단가) 내장 DB와 사용자가 **[7. 기준 데이터 관리]**에서 업로드한 실제 엑셀/CSV 단가 데이터를 기반으로 비교합니다."
    )

    flt_col, srch_col = st.columns([1.3, 1.5])
    with flt_col:
        comp_filter = st.radio(
            "비교 결과 필터",
            ["전체 항목", "단가 차이 +15% 이상", "유사 항목 비교", "비교 자료 없음"],
            horizontal=True,
            key="ax_step3_filter",
        )
    with srch_col:
        comp_kw = st.text_input("품목명·출처 검색", placeholder="예: 테이블, 가설, 수장, 사이니지, 조달청...", key="ax_step3_kw")

    filtered = rows
    if comp_filter == "단가 차이 +15% 이상":
        filtered = [r for r in filtered if (r["차이율(%)"] or 0.0) >= 15.0]
    elif comp_filter == "유사 항목 비교":
        filtered = [r for r in filtered if "유사" in str(r["규격일치여부"])]
    elif comp_filter == "비교 자료 없음":
        filtered = [r for r in filtered if r["기준단가"] is None]

    if comp_kw:
        kw_l = comp_kw.lower()
        filtered = [
            r for r in filtered
            if kw_l in str(r["원본항목명"]).lower() or kw_l in str(r["비교데이터출처"]).lower()
        ]

    display_rows = []
    for r in filtered:
        display_rows.append({
            "순번": r["순번"],
            "품목명": r["원본항목명"],
            "규격": r["규격"],
            "단위": r["단위"],
            "견적 단가": f"₩{r['견적단가']:,.0f}",
            "기준 단가": f"₩{r['기준단가']:,.0f}" if r["기준단가"] is not None else "비교 자료 없음",
            "차액": f"{r['차액']:+,.0f}원" if r["차액"] is not None else "-",
            "차이율": f"{r['차이율(%)']:+.1f}%" if r["차이율(%)"] is not None else "-",
            "비교 데이터 출처": r["비교데이터출처"],
            "기준 시점": r["기준시점"],
            "규격 일치 여부": r["규격일치여부"],
            "비교 신뢰도": r["비교신뢰도"],
            "AI 검토 의견": r["AI검토의견"],
        })
    st.dataframe(pd.DataFrame(display_rows), use_container_width=True, hide_index=True)

    b_prev, b_db, b_next = st.columns([1, 1.1, 1.2])
    with b_prev:
        if st.button("← [이전 단계] STEP 02. 견적서 분해로", use_container_width=True, key="btn_step3_back_step2"):
            navigate_to_feature("AX_ANALYZE", auto_load_mock=False)
    with b_db:
        if st.button("🏛️ 신규 공공·표준 단가 엑셀/CSV 등록하기", use_container_width=True, key="btn_step3_go_db"):
            navigate_to_feature("AX_BENCHMARK_DB", auto_load_mock=False)
    with b_next:
        if st.button("🚦 [다음 단계] STEP 04. AI 적정성 검토하기 →", type="primary", use_container_width=True, key="btn_step3_go_step4"):
            navigate_to_feature("AX_REVIEW", auto_load_mock=False)


# ==============================================================================
# 페이지 5: AI 견적 적정성 검토 (STEP 04)
# ==============================================================================
def render_ax_review_page() -> None:
    render_page_section_header(
        eyebrow="STEP 04 · 5-PILLAR APPROPRIATENESS AUDIT",
        title="🚦 AI 견적 적정성 5대 기준 검토 (GREEN · YELLOW · RED)",
        description="① 단가 적정성 ② 수량 적정성 ③ 중복 비용 ④ 누락 비용 ⑤ 산출 구조의 5대 기준으로 견적서를 입체 검증하고, 각 항목을 검토 대상으로 분류한 구체적인 판단 근거를 제시합니다.",
        badge_text="5대 기준 · 판단 근거 명시",
    )
    render_ax_workflow_guidance_banner("AX_REVIEW", key_suffix="review_page")

    bundle = ensure_active_ax_bundle()
    if not bundle:
        return
    ev = bundle["eval_result"]

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("🟢 GREEN (적정)", f"{ev['green_count']}건", "기준 단가 및 산출구조 부합")
    m2.metric("🟡 YELLOW (확인 필요)", f"{ev['yellow_count']}건", "규격·1식 물량·사양 확인 권장")
    m3.metric("🔴 RED (검토 필요)", f"{ev['red_count']}건", "단가 차이 소명 또는 조정 협의", delta_color="inverse")
    m4.metric("'1식' 묶음 금액 비중", f"{ev['lump_sum_ratio_pct']:.1f}%", "40% 이하 권장")

    st.markdown("##### 🏛️ 1. 5대 적정성 기준별 AI 판정 및 판단 근거")
    cols_5 = st.columns(2)
    for idx, card in enumerate(ev["criteria_5_cards"]):
        color_map = {
            "GREEN": ("#ECFDF5", "#10B981", "#047857"),
            "YELLOW": ("#FFFBEB", "#F59E0B", "#B45309"),
            "RED": ("#FEF2F2", "#EF4444", "#B91C1C"),
        }
        bg, border_c, text_c = color_map.get(card["color"], color_map["GREEN"])
        with cols_5[idx % 2]:
            st.markdown(
                clean_html(
                    f"""
                    <div style="background: #FFFFFF; border: 1.5px solid #E5E7EB; border-left: 6px solid {border_c}; border-radius: 18px; padding: 20px 22px; margin-bottom: 14px; box-shadow: 0 4px 12px rgba(25,31,40,0.03);">
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                            <span style="font-size: 17px; font-weight: 800; color: #191F28;">{card['criterion']}</span>
                            <span style="background: {bg}; color: {text_c}; font-size: 12px; font-weight: 800; padding: 4px 12px; border-radius: 999px;">{card['status']}</span>
                        </div>
                        <div style="font-size: 14px; font-weight: 700; color: #191F28; margin-bottom: 6px;">{card['summary']}</div>
                        <div style="font-size: 13.5px; color: #667085; line-height: 1.55;"><strong>판단 근거:</strong> {card['reason']}</div>
                    </div>
                    """
                ),
                unsafe_allow_html=True,
            )

    st.markdown("---")
    c_dup, c_mis = st.columns(2)
    with c_dup:
        st.markdown("##### 🔍 2. 중복 비용 점검 결과 (기준 ③)")
        if ev["duplicate_suspects"]:
            st.dataframe(pd.DataFrame(ev["duplicate_suspects"]), use_container_width=True, hide_index=True)
        else:
            st.success("동일/유사 품목의 중복 반영 의심 항목이 없습니다.")
    with c_mis:
        st.markdown("##### 🛡️ 3. 누락 비용 점검 결과 (기준 ④)")
        st.dataframe(pd.DataFrame(ev["missing_checks"]), use_container_width=True, hide_index=True)

    st.markdown("---")
    st.markdown("##### 📋 4. 세부 항목별 적정성 등급(GREEN / YELLOW / RED) 및 판단 근거")
    lvl_filter = st.radio(
        "등급 필터",
        ["전체 보기", "🔴 RED (검토 필요)", "🟡 YELLOW (확인 필요)", "🟢 GREEN (적정)"],
        horizontal=True,
        key="ax_step4_lvl_filter",
    )
    rev_list = ev["item_reviews"]
    if "RED" in lvl_filter:
        rev_list = [x for x in rev_list if "RED" in x["적정성등급"]]
    elif "YELLOW" in lvl_filter:
        rev_list = [x for x in rev_list if "YELLOW" in x["적정성등급"]]
    elif "GREEN" in lvl_filter:
        rev_list = [x for x in rev_list if "GREEN" in x["적정성등급"]]

    st.dataframe(pd.DataFrame(rev_list), use_container_width=True, hide_index=True)

    n_p, n_n = st.columns(2)
    with n_p:
        if st.button("← [이전 단계] STEP 03. 단가 비교로", use_container_width=True, key="btn_step4_back_step3"):
            navigate_to_feature("AX_COMPARE", auto_load_mock=False)
    with n_n:
        if st.button("📑 [다음 단계] STEP 05. AI 종합 검토 보고서 생성하기 →", type="primary", use_container_width=True, key="btn_step4_go_step5"):
            navigate_to_feature("AX_REPORT", auto_load_mock=False)


# ==============================================================================
# 페이지 6: AI 종합 검토 보고서 (STEP 05)
# ==============================================================================
def render_ax_report_page() -> None:
    render_page_section_header(
        eyebrow="STEP 05 · AI COMPREHENSIVE REVIEW REPORT (PDF & EXCEL)",
        title="📑 AI 종합 검토 보고서 (10대 섹션 · PDF & Excel 다운로드)",
        description="추출 데이터와 공공기관 단가 비교 결과에 근거하여 10대 필수 항목이 포함된 최종 검토 보고서를 생성합니다. 최종 조정 금액 확정은 사용자의 승인을 거쳐 반영됩니다.",
        badge_text="PDF · XLSX 공식 보고서",
    )
    render_ax_workflow_guidance_banner("AX_REPORT", key_suffix="report_page")

    bundle = ensure_active_ax_bundle()
    if not bundle:
        return
    meta = bundle["parsed_meta"]
    decomp = bundle["decomp_result"]
    comp = bundle["comp_result"]
    ev = bundle["eval_result"]
    rep = bundle["report_data"]

    # 사용자 승인 기반 최종 조정 금액 확정 패널 (STEP 07 원칙)
    st.markdown("##### ✍️ 감독관 최종 조정 검토 금액 확인 및 사용자 승인")
    adj_c1, adj_c2, adj_c3 = st.columns([1.4, 1.2, 1.2])
    with adj_c1:
        user_adj_val = st.number_input(
            "권장 조정(감액/소명) 협의 금액 (원, 사용자 직접 조정 가능)",
            min_value=0.0,
            max_value=float(meta["supply_amount"]),
            value=float(rep.get("recommended_adjustment", 0.0)),
            step=100000.0,
            key="ax_step5_user_adj_input",
        )
    with adj_c2:
        st.metric("조정 후 권장 공급가액 (VAT 별도)", f"₩{max(0.0, meta['supply_amount'] - user_adj_val):,.0f}")
    with adj_c3:
        st.markdown("<div style='height: 22px;'></div>", unsafe_allow_html=True)
        if st.button("✅ 최종 조정 금액 승인 및 보고서 반영", type="secondary", use_container_width=True, key="btn_step5_approve_adj"):
            recalculate_active_bundle_from_items(
                meta,
                meta["items"],
                modification_note=f"감독관 최종 조정금액(₩{user_adj_val:,.0f}) 승인 반영",
                user_approved_adjustment=user_adj_val,
            )
            st.success("● [SUCCESS] 승인하신 조정 금액이 최종 보고서와 분석 이력에 반영되었습니다.")
            st.rerun()

    bundle = ensure_active_ax_bundle()
    rep = bundle["report_data"]

    # PDF 및 Excel 다운로드 버튼 바
    pdf_bytes = export_comprehensive_report_to_pdf_bytes(meta, decomp, comp, ev, rep)
    xlsx_bytes = export_comprehensive_report_to_excel_bytes(meta, decomp, comp, ev, rep)
    md_bytes = rep["markdown_report"].encode("utf-8")

    dl1, dl2, dl3 = st.columns(3)
    with dl1:
        st.download_button(
            "📕 최종 검토 보고서 PDF 다운로드 (.pdf)",
            data=pdf_bytes,
            file_name=f"AI견적종합검토보고서_{meta['estimate_title']}.pdf",
            mime="application/pdf",
            type="primary",
            use_container_width=True,
            key="btn_step5_dl_pdf",
        )
    with dl2:
        st.download_button(
            "📗 최종 검토 보고서 Excel 다운로드 (.xlsx, 5개 시트)",
            data=xlsx_bytes,
            file_name=f"AI견적종합검토보고서_{meta['estimate_title']}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            type="primary",
            use_container_width=True,
            key="btn_step5_dl_xlsx",
        )
    with dl3:
        st.download_button(
            "📝 최종 검토 보고서 마크다운 다운로드 (.md)",
            data=md_bytes,
            file_name=f"AI견적종합검토보고서_{meta['estimate_title']}.md",
            mime="text/markdown",
            use_container_width=True,
            key="btn_step5_dl_md",
        )

    st.markdown("---")
    st.markdown(
        clean_html(
            """
            <div style="background: #FFFFFF; border: 1.5px solid #E5E7EB; border-top: 5px solid #0066FF; border-radius: 20px; padding: 28px 32px; box-shadow: 0 6px 20px rgba(25,31,40,0.04);">
            """
        ),
        unsafe_allow_html=True,
    )
    st.markdown(rep["markdown_report"])
    st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# 페이지 7: 기준 데이터 관리 (STEP 03 & STEP 08 공공기관 단가 DB 등록/버전 관리)
# ==============================================================================
def render_ax_benchmark_db_page() -> None:
    render_page_section_header(
        eyebrow="STEP 06 & 08 · PUBLIC & STANDARD BENCHMARK PRICE DATABASE",
        title="🏛️ 기준 데이터 관리 (공공기관·물가 단가 DB 조회 및 Excel/CSV 등록)",
        description="나라장터, 조달청, 표준품셈, 표준시장단가, 대한건설협회 노임단가 및 사내 표준 단가를 관리합니다. API가 제공되지 않는 단가 자료는 Excel(.xlsx) 또는 CSV로 업로드하여 기준 데이터베이스에 등록할 수 있으며, 업데이트 시 현재 견적서를 새 기준으로 즉시 재분석합니다.",
        badge_text="출처 · 적용시점 · 버전 관리",
    )

    db = load_public_price_db()
    records = db.get("records", [])

    c1, c2, c3 = st.columns(3)
    c1.metric("현재 기준 단가 DB 버전", db.get("version", "2026.11-v1"))
    c2.metric("등록된 공인·표준 단가 품목 수", f"{len(records)}개 품목")
    c3.metric("최근 업데이트 일시", db.get("updated_at", "-"))

    tab_list, tab_upload, tab_manual = st.tabs([
        f"📚 등록된 기준 단가 데이터베이스 ({len(records)}건)",
        "📤 엑셀(XLSX) / CSV로 기준 단가 일괄 업로드",
        "➕ 개별 기준 단가 직접 등록",
    ])

    with tab_list:
        df_db = pd.DataFrame([
            {
                "ID": r.get("record_id"),
                "자료 출처": r.get("source"),
                "품목명": r.get("item_name"),
                "규격": r.get("spec"),
                "단위": r.get("unit"),
                "기준 가격": f"₩{float(r.get('base_price', 0)):,.0f}",
                "기준 연도": r.get("base_year"),
                "적용 날짜": r.get("applied_date"),
                "지역": r.get("region"),
                "부가세 포함 여부": "포함" if r.get("vat_included") else "별도",
                "데이터 등록일": r.get("registered_at"),
            }
            for r in records
        ])
        st.dataframe(df_db, use_container_width=True, hide_index=True)

    with tab_upload:
        st.markdown("##### 📤 공공기관/물가정보 단가표 엑셀(.xlsx) 또는 CSV 업로드")
        st.caption("필수/권장 컬럼: `자료출처`(source), `품목명`(item_name), `규격`(spec), `단위`(unit), `기준가격`(base_price), `기준연도`(base_year), `적용날짜`(applied_date), `지역`(region), `부가세포함여부`(vat_included)")
        u_db_file = st.file_uploader("단가 자료 파일 선택 (.xlsx, .csv)", type=["xlsx", "csv"], key="ax_db_file_uploader")
        if u_db_file is not None:
            try:
                if u_db_file.name.lower().endswith(".csv"):
                    df_new_db = pd.read_csv(u_db_file)
                else:
                    df_new_db = pd.read_excel(u_db_file)
                st.dataframe(df_new_db.head(10), use_container_width=True)
                if st.button("🚀 업로드한 단가 자료를 기준 DB에 영구 등록 및 현재 견적 재분석", type="primary", use_container_width=True, key="btn_db_bulk_register"):
                    new_db = save_public_price_records(df_new_db.to_dict(orient="records"), replace_all=False)
                    bundle = ensure_active_ax_bundle()
                    if bundle:
                        recalculate_active_bundle_from_items(
                            bundle["parsed_meta"],
                            bundle["parsed_meta"]["items"],
                            modification_note=f"신규 기준단가 DB({new_db['version']}) 업데이트 재분석",
                        )
                    st.success(f"● [SUCCESS] {len(df_new_db)}건의 단가 자료가 등록되어 버전 `{new_db['version']}`으로 업데이트되었으며, 현재 견적서가 새 기준으로 재분석되었습니다!")
                    st.rerun()
            except Exception as ex_db:
                st.error(f"단가 파일 읽기 오류: {str(ex_db)}")

    with tab_manual:
        st.markdown("##### ➕ 신규 기준 단가 1건 직접 등록")
        with st.form("form_add_single_benchmark", clear_on_submit=True):
            fc1, fc2, fc3 = st.columns(3)
            with fc1:
                in_src = st.text_input("자료 출처 *", value="조달청 나라장터 종합쇼핑몰")
                in_name = st.text_input("품목명 *", placeholder="예: LED 전광판 모듈 P2.5")
                in_spec = st.text_input("규격 *", value="실내용 P2.5 고해상도 캐비닛")
            with fc2:
                in_unit = st.text_input("단위 *", value="EA")
                in_price = st.number_input("기준 가격 (원) *", min_value=0.0, value=850000.0, step=10000.0)
                in_year = st.text_input("기준 연도", value="2026")
            with fc3:
                in_date = st.text_input("적용 날짜", value="2026-01-01")
                in_region = st.text_input("지역", value="전국")
                in_vat = st.checkbox("부가세 포함 여부", value=False)
            in_kws = st.text_input("매칭 키워드 (쉼표 구분)", value="전광판, LED, 모듈, 스크린")
            sub_manual = st.form_submit_button("🏛️ 기준 단가 DB에 추가 및 현재 견적 재분석", type="primary", use_container_width=True)

        if sub_manual:
            if not in_name.strip():
                st.error("품목명을 입력해 주세요.")
            else:
                new_db = save_public_price_records([{
                    "source": in_src,
                    "item_name": in_name,
                    "spec": in_spec,
                    "unit": in_unit,
                    "base_price": in_price,
                    "base_year": in_year,
                    "applied_date": in_date,
                    "region": in_region,
                    "vat_included": in_vat,
                    "keywords": in_kws,
                }])
                bundle = ensure_active_ax_bundle()
                if bundle:
                    recalculate_active_bundle_from_items(
                        bundle["parsed_meta"],
                        bundle["parsed_meta"]["items"],
                        modification_note=f"기준 단가('{in_name}') 추가 후 재분석 ({new_db['version']})",
                    )
                st.success(f"✅ '{in_name}' 기준 단가가 등록되었으며 현재 견적서에 즉시 반영되었습니다!")
                st.rerun()


# ==============================================================================
# 페이지 8: 분석 이력 및 프로젝트별 버전 비교 (STEP 08)
# ==============================================================================
def render_ax_history_page() -> None:
    render_page_section_header(
        eyebrow="STEP 08 · PROJECT ANALYSIS HISTORY & REVISION COMPARISON",
        title="🗂️ 프로젝트별 견적 분석 이력 및 기준 단가 버전 비교",
        description="업로드한 견적서 파일, 분석 결과, 단가 비교 결과, 검토 보고서, 최종 수정 이력을 프로젝트별로 보존합니다. 과거 분석 결과를 언제든 다시 열거나 최신 기준 단가 DB로 재분석하여 이전 결과와 비교할 수 있습니다.",
        badge_text="영구 이력 복원 · 재분석 비교",
    )

    history = ensure_default_history_seeded()
    curr_db = load_public_price_db()
    curr_db_ver = curr_db.get("version", "2026.11-v1")

    if not history:
        render_state_card(kind="empty", title="저장된 분석 이력이 없습니다.", message="견적서를 업로드하면 자동으로 이력이 저장됩니다.")
        return

    for idx, h in enumerate(history):
        is_latest_ver = (h.get("db_version") == curr_db_ver)
        ver_badge = f"최신 기준DB ({h.get('db_version')})" if is_latest_ver else f"이전 기준DB ({h.get('db_version')} → 현재 {curr_db_ver})"

        with st.expander(
            f"📁 [{h['history_id']}] {h['estimate_title']} — 공급가액 ₩{h['supply_amount']:,.0f} | {h['final_verdict']} ({h['analyzed_at']})",
            expanded=(idx == 0),
        ):
            hc1, hc2, hc3, hc4 = st.columns(4)
            hc1.metric("원본 파일 / 업체명", h["file_name"], h.get("vendor_name", "-"))
            hc2.metric("공급가액 (VAT 별도)", f"₩{h['supply_amount']:,.0f}", f"총 {h['item_count']}개 항목")
            hc3.metric("권장 조정 검토액", f"₩{h.get('recommended_adjustment', 0):,.0f}", ver_badge)
            hc4.metric("적정성 등급 분포", f"🔴{h.get('red_count',0)} · 🟡{h.get('yellow_count',0)} · 🟢{h.get('green_count',0)}")

            revs = h.get("revisions", [])
            if revs:
                st.markdown("**🕓 수정 및 기준 단가 버전별 분석 이력 (기존 결과 vs 재분석 결과 구분)**")
                st.dataframe(pd.DataFrame(revs), use_container_width=True, hide_index=True)

            b_open, b_re, b_rep = st.columns(3)
            with b_open:
                if st.button("📂 이 분석 결과 불러와 이어서 작업하기", type="primary", use_container_width=True, key=f"btn_hist_load_{idx}"):
                    st.session_state["ax_active_bundle"] = {
                        "parsed_meta": h["parsed_meta"],
                        "decomp_result": h["decomp_result"],
                        "comp_result": h["comp_result"],
                        "eval_result": h["eval_result"],
                        "report_data": h["report_data"],
                        "history_entry": h,
                    }
                    navigate_to_feature("AX_ANALYZE", auto_load_mock=False)
            with b_re:
                if st.button(f"🔄 최신 기준단가 DB({curr_db_ver})로 재분석 및 버전 비교", use_container_width=True, key=f"btn_hist_reanalyze_{idx}"):
                    recalculate_active_bundle_from_items(
                        h["parsed_meta"],
                        h["parsed_meta"]["items"],
                        modification_note=f"기준단가 DB({curr_db_ver}) 기반 재분석 실행",
                    )
                    st.success(f"✅ 최신 기준 단가 DB({curr_db_ver})로 재분석 완료! 위 이력 표에 기존 결과와 새 결과가 구분되어 기록되었습니다.")
                    st.rerun()
            with b_rep:
                if st.button("📑 이 프로젝트의 최종 검토 보고서(PDF/Excel) 열기", use_container_width=True, key=f"btn_hist_report_{idx}"):
                    st.session_state["ax_active_bundle"] = {
                        "parsed_meta": h["parsed_meta"],
                        "decomp_result": h["decomp_result"],
                        "comp_result": h["comp_result"],
                        "eval_result": h["eval_result"],
                        "report_data": h["report_data"],
                        "history_entry": h,
                    }
                    navigate_to_feature("AX_REPORT", auto_load_mock=False)
