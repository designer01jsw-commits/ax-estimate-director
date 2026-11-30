# -*- coding: utf-8 -*-
"""견적감독관 (Estimate Auditor) — 동일 시트명 자동 비교 및 전천후 실전 감리 엔진"""

import traceback
from pathlib import Path
import streamlit as st
import pandas as pd
import openpyxl

from auditor.projects import load_projects
from auditor.errors import ValidationError
from auditor.loader import (
    load_workbook_safe,
    resolve_sheet,
    read_estimate_sheet,
    read_labor_sheet,
    read_approval_sheet,
    get_common_sheet_names,
    find_best_estimate_sheet
)
from auditor.categorizer import (
    decompose_estimate_by_category,
    compare_decomposed_estimates,
    audit_all_new_items,
    generate_cross_project_audit_report
)
from auditor.matching import match_items
from auditor.analysis import (
    analyze_estimates,
    analyze_labor,
    build_review_items,
    calculate_summary
)
from auditor.export import export_to_csv_bytes, generate_csv_filename
from auditor.presentation_modules import (
    explain_cost_difference,
    get_traffic_light_status,
    check_labor_over_allocation,
    get_faq_question_templates,
    generate_automated_response
)
from auditor.diagnostics import (
    OFFICIAL_BENCHMARKS,
    get_all_benchmark_details,
    normalize_baseline,
    diagnose_estimate_item,
    diagnose_labor_item,
    generate_audit_judgment_report,
    generate_executive_supervisor_opinion
)
from auditor.vision_ui import render_vision_estimator_ui
from auditor.learning_ui import render_learning_studio_ui
from auditor.ai_cost_ui import render_ai_cost_analyzer_ui
from auditor.ax_agent_ui import (
    render_main_home_upload_hero,
    render_ax_workflow_guidance_banner,
    render_ax_upload_page,
    render_ax_analyze_page,
    render_ax_compare_page,
    render_ax_review_page,
    render_ax_report_page,
    render_ax_benchmark_db_page,
    render_ax_history_page,
)
from auditor.auth_ui import enforce_authentication_gate
from auditor.mogam_theme import (
    clean_html,
    get_mogam_global_css,
    render_top_portal_header,
    render_hero_status_section,
    render_middle_portal_sections,
    render_bottom_benchmark_and_notice,
    render_page_section_header,
    render_state_card,
    render_mogam_footer,
    navigate_to_feature,
    sync_pending_navigation_state,
    render_public_benchmarks_detail_page,
    FEATURE_PAGES,
)
from auditor.schema import (
    MATCH_CONFIRMED,
    MATCH_NEEDS_CONFIRM,
    APPROVAL_APPROVED,
    APPROVAL_REJECTED,
    APPROVAL_UNCONFIRMED
)

# 페이지 설정 (로그인 전에는 보안 인증 타이틀 및 사이드바 접힘)
_is_authed = bool(isinstance(st.session_state.get("authenticated_user"), dict) and st.session_state.get("authenticated_user", {}).get("status") == "approved")
st.set_page_config(
    page_title="CHEIL 지키미 · AI 견적감독관 — 정밀 견적감리 플랫폼" if _is_authed else "CHEIL 지키미 · AI 견적감독관 — 회원 전용 보안 포털",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded" if _is_authed else "collapsed"
)


# NICE지키미 레퍼런스 기반 통합 디자인 시스템 CSS
st.markdown(get_mogam_global_css(), unsafe_allow_html=True)


def format_currency(val: float, currency: str = "KRW") -> str:
    if val is None:
        return "-"
    if currency == "USD":
        return f"${val:,.2f}"
    return f"₩{val:,.0f}"

@st.cache_data(show_spinner=False)
def get_workbook_sheet_names(file_path: str):
    """엑셀 파일의 시트명 목록을 빠르게 추출합니다."""
    try:
        wb = openpyxl.load_workbook(file_path, read_only=True)
        names = list(wb.sheetnames)
        wb.close()
        return names
    except Exception:
        return []

def main():
    # 0-0. 모든 위젯 생성 전 예약된 네비게이션 및 위젯 상태를 안전하게 동기화 (StreamlitAPIException 원천 차단)
    sync_pending_navigation_state()

    # 0. 최상단 보안 접근통제 게이트 (비로그인 시 NICE지키미 스타일 메인 포털 + 로그인/가입승인 게이트 노출)
    if not enforce_authentication_gate():
        return

    curr_user = st.session_state.get("authenticated_user", {})
    if "active_feature_page" not in st.session_state:
        st.session_state["active_feature_page"] = "HOME"

    # 1. 프로젝트 목록 로드
    projects, prj_warnings = load_projects()
    for w in prj_warnings:
        st.warning(w)

    # 모드 선택 (사이드바에서도 페이지 전환 지원)
    st.sidebar.header("🚀 메인 실행 모드")
    if st.sidebar.button("🏠 메인 포털 홈으로 돌아가기", use_container_width=True, key="sb_btn_go_home"):
        navigate_to_feature("HOME", auto_load_mock=False)

    def _on_sidebar_mode_change():
        m = st.session_state.get("app_main_mode", "")
        if "AI 활용 시간·비용" in m:
            st.session_state["active_feature_page"] = "AI_COST_ANALYZER"
        elif "비전 AI" in m:
            st.session_state["active_feature_page"] = "VISION_ESTIMATOR"
        elif "자산화" in m:
            st.session_state["active_feature_page"] = "LEARNING_STUDIO"
        else:
            if st.session_state.get("active_feature_page") in (
                "AI_COST_ANALYZER",
                "VISION_ESTIMATOR",
                "VISION_LIBRARY",
                "LEARNING_STUDIO",
                "PUBLIC_BENCHMARKS",
            ):
                st.session_state["active_feature_page"] = "AUDIT_CROSS"

    app_mode = st.sidebar.radio(
        "기능 모드 선택",
        [
            "⚖️ 기준 견적서 정밀 감리 & 진단",
            "⏱️ 전시·BTL AI 활용 시간·비용 비교 분석기",
            "📷 비전 AI 이미지 예상견적 산출기",
            "🧠 과거 실적 자산화 & AI 학습 스튜디오"
        ],
        index=0,
        key="app_main_mode",
        on_change=_on_sidebar_mode_change
    )

    active_page = st.session_state.get("active_feature_page", "HOME")
    active_sec = (
        "vision" if active_page in ("VISION_ESTIMATOR", "VISION_LIBRARY")
        else ("learning" if active_page == "LEARNING_STUDIO" else "audit")
    )

    # 1. 상단 공통 헤더 (브랜드 로고, 주요 메뉴, 계정 및 보조 메뉴 - 클릭 시 해당 기능 페이지로 즉시 이동)
    render_top_portal_header(user=curr_user, active_section=active_sec)

    # AX Agent 2.0 8대 메인 메뉴 및 전용 독립 기능 페이지 라우팅
    if active_page == "AX_UPLOAD":
        render_ax_upload_page()
        render_mogam_footer()
        return
    elif active_page == "AX_ANALYZE":
        render_ax_analyze_page()
        render_mogam_footer()
        return
    elif active_page == "AX_COMPARE":
        render_ax_compare_page()
        render_mogam_footer()
        return
    elif active_page == "AX_REVIEW":
        render_ax_review_page()
        render_mogam_footer()
        return
    elif active_page == "AX_REPORT":
        render_ax_report_page()
        render_mogam_footer()
        return
    elif active_page == "AX_BENCHMARK_DB":
        render_ax_benchmark_db_page()
        render_mogam_footer()
        return
    elif active_page == "AX_HISTORY":
        render_ax_history_page()
        render_mogam_footer()
        return
    elif active_page == "PUBLIC_BENCHMARKS":
        render_public_benchmarks_detail_page()
        render_mogam_footer()
        return
    elif active_page == "AI_COST_ANALYZER" or (active_page != "HOME" and app_mode == "⏱️ 전시·BTL AI 활용 시간·비용 비교 분석기"):
        render_ai_cost_analyzer_ui()
        render_mogam_footer()
        return
    elif active_page == "VISION_LIBRARY":
        render_vision_estimator_ui(currency="KRW", default_view="library")
        render_mogam_footer()
        return
    elif active_page == "VISION_ESTIMATOR" or (active_page != "HOME" and app_mode == "📷 비전 AI 이미지 예상견적 산출기"):
        render_vision_estimator_ui(currency="KRW", default_view="estimator")
        render_mogam_footer()
        return
    elif active_page == "LEARNING_STUDIO" or (active_page != "HOME" and app_mode == "🧠 과거 실적 자산화 & AI 학습 스튜디오"):
        render_learning_studio_ui(currency="KRW")
        render_mogam_footer()
        return

    # 2. 사이드바 - [1단계] 기준 견적서 데이터셋 (에이전트 DB 또는 직접 업로드)
    root_dir = Path(__file__).resolve().parent

    is_dual_mode = (st.session_state.get("target_supply_mode_radio") == "📂 [듀얼 직접 업로드] 기준 견적서 & 비교 견적서 2개 모두 직접 업로드")

    st.sidebar.markdown("---")
    st.sidebar.header("📁 [1단계] 기준견적서 데이터셋")

    orig_file_input = None
    orig_file_name = ""
    selected_proj = None
    currency = "KRW"
    proj_id = "PROJ"

    if is_dual_mode:
        st.sidebar.info("💡 **[듀얼 직접 업로드] 모드 활성화됨**\n\n아래 **[2단계]**에서 기준 견적서와 비교 견적서 2개 파일을 모두 직접 업로드합니다.")
    else:
        sb_source_options = ["📚 에이전트 DB에서 선택", "📁 기준 견적서 직접 업로드 (.xlsx)"]
        baseline_source_mode = st.sidebar.radio(
            "기준 견적 공급 출처",
            sb_source_options,
            index=0,
            key="sb_baseline_source_mode"
        )

        if baseline_source_mode == "📚 에이전트 DB에서 선택":
            if not projects:
                st.sidebar.error("등록된 프로젝트가 없습니다.")
                return

            target_idx = 0
            if "selected_proj_id" in st.session_state:
                for idx, p in enumerate(projects):
                    if p.get("project_id") == st.session_state["selected_proj_id"]:
                        target_idx = idx
                        break
            else:
                has_studied = any(p.get("is_studied_asset") for p in projects)
                target_idx = 0 if has_studied else (3 if len(projects) > 3 else 0)

            target_idx = max(0, min(target_idx, len(projects) - 1))

            proj_labels = [f"[{p['project_id']}] {p['name']}" for p in projects]
            selected_idx = st.sidebar.selectbox(
                "기준 견적 데이터셋 선택 (광고주 컨펌 완료)",
                range(len(proj_labels)),
                format_func=lambda x: proj_labels[x],
                index=target_idx,
                key=f"sb_baseline_proj_select_{len(proj_labels)}"
            )
            selected_proj = projects[selected_idx]
            st.session_state["selected_proj_id"] = selected_proj.get("project_id")

            currency = selected_proj.get("currency", "KRW")
            proj_id = selected_proj.get("project_id", "PROJ")

            sample_est_str = selected_proj.get("sample_estimate") or ""
            candidate_orig = []
            if sample_est_str:
                if Path(sample_est_str).is_absolute():
                    candidate_orig.append(Path(sample_est_str))
                candidate_orig.append(root_dir / "data" / sample_est_str)
                candidate_orig.append(root_dir / "data" / "samples" / sample_est_str)
            candidate_orig.extend([
                root_dir / "data" / "기준견적서4_전시_광고주컨펌.xlsx",
                root_dir / "data" / "samples" / "기준견적서4_전시_광고주컨펌.xlsx",
                root_dir / "data" / "samples" / "전시 광고주컨펌완료 견적서 (1).xlsx",
                root_dir / "data" / "samples" / "전시_광고주컨펌완료_기준견적서.xlsx",
                root_dir / "data" / "samples" / "P001_최초견적.xlsx"
            ])
            orig_path = next((p for p in candidate_orig if p and p.exists()), None)
            orig_file_input = str(orig_path) if orig_path and orig_path.exists() else None
            orig_file_name = orig_path.name if orig_path and orig_path.exists() else ""

            with st.sidebar.expander("📌 에이전트 기준 메타데이터", expanded=False):
                st.write(f"**프로젝트 ID:** {proj_id}")
                st.write(f"**기준 파일명:** `{orig_file_name}`")
                st.write(f"**발주처:** {selected_proj.get('client', '-')}")
                st.write(f"**현장/베뉴:** {selected_proj.get('site', '-')}")
                st.write(f"**통화:** {currency}")
                st.write(f"**상태:** {selected_proj.get('status', '광고주 컨펌 완료')} ✅")
                if selected_proj.get("total_budget"):
                    st.write(f"**확정 예산:** ₩{selected_proj['total_budget']:,d}")
                if selected_proj.get("item_count"):
                    st.write(f"**스터디 품목수:** {selected_proj['item_count']}건")

            st.sidebar.caption("💡 새 기준견적서를 에이전트 DB에 영구 등록하려면 상단 모드에서 **[과거 실적 자산화]**를 이용하세요.")
        else:
            u_step1_orig = st.sidebar.file_uploader(
                "기준(확정) 견적서 파일 (.xlsx) *",
                type=["xlsx"],
                key="u_step1_direct_baseline",
                help="비교의 기준(확정/공인)으로 삼을 엑셀 견적서를 업로드하세요."
            )
            if u_step1_orig:
                orig_file_input = u_step1_orig
                orig_file_name = u_step1_orig.name
                clean_title = orig_file_name.replace(".xlsx", "").replace(".xls", "").replace("_", " ")
                proj_id = "P_CUSTOM_BASELINE"
                currency = "KRW"
                selected_proj = {
                    "project_id": proj_id,
                    "name": f"직접 업로드 기준: {clean_title}",
                    "client": "사용자 직접 공급",
                    "site": "현장 미정",
                    "currency": currency,
                    "status": "사용자 확정 기준",
                    "default_sheet": None
                }
                st.sidebar.success(f"기준 견적서 장착: {orig_file_name}")

    # 3. 사이드바 - [2단계] 대조·진단받을 견적서 공급 (사용자 업로드)
    st.sidebar.markdown("---")
    st.sidebar.header("📤 [2단계] 진단받을 견적서 공급")

    if "use_sample_change" not in st.session_state:
        st.session_state["use_sample_change"] = False

    target_mode_options = [
        "📁 신규 비교 견적서 직접 업로드 (1단계 기준과 대조)",
        "📂 [듀얼 직접 업로드] 기준 견적서 & 비교 견적서 2개 모두 직접 업로드",
        "⚡ 준비된 실적 샘플로 빠른 체험"
    ]
    default_target_mode_idx = 2 if st.session_state.get("use_sample_change", False) else 0

    target_supply_mode = st.sidebar.radio(
        "견적서 공급 방식",
        target_mode_options,
        index=default_target_mode_idx,
        key="target_supply_mode_radio"
    )

    rev_file_input = None
    rev_file_name = ""

    if target_supply_mode == "📂 [듀얼 직접 업로드] 기준 견적서 & 비교 견적서 2개 모두 직접 업로드":
        st.sidebar.markdown("##### 1️⃣ 기준(확정) 견적서")
        u_dual_baseline = st.sidebar.file_uploader(
            "기준 견적서 파일 (.xlsx) *",
            type=["xlsx"],
            key="u_dual_baseline_file",
            help="비교의 기준(확정/공인)이 될 엑셀 견적서 파일을 업로드하세요."
        )
        if u_dual_baseline:
            orig_file_input = u_dual_baseline
            orig_file_name = u_dual_baseline.name
            clean_b_name = orig_file_name.replace(".xlsx", "").replace(".xls", "").replace("_", " ")
            proj_id = "P_CUSTOM_DUAL_BASE"
            currency = "KRW"
            selected_proj = {
                "project_id": proj_id,
                "name": f"직접 업로드 기준: {clean_b_name}",
                "client": "사용자 직접 공급",
                "site": "사용자 지정 현장",
                "currency": currency,
                "status": "사용자 확정 기준",
                "default_sheet": None
            }
            st.sidebar.success(f"1️⃣ 기준 견적서 공급됨: `{orig_file_name}`")

        st.sidebar.markdown("##### 2️⃣ 비교(진단받을) 견적서")
        u_dual_target = st.sidebar.file_uploader(
            "비교 견적서 파일 (.xlsx) *",
            type=["xlsx"],
            key="u_dual_target_file",
            help="기준 견적서와 대조하여 감리·진단받을 신규 견적서 파일입니다."
        )
        if u_dual_target:
            rev_file_input = u_dual_target
            rev_file_name = u_dual_target.name
            if st.session_state.get("active_feature_page") == "HOME":
                st.session_state["active_feature_page"] = "AUDIT_CROSS"
            st.sidebar.success(f"2️⃣ 비교 견적서 공급됨: `{rev_file_name}`")

    elif target_supply_mode == "📁 신규 비교 견적서 직접 업로드 (1단계 기준과 대조)":
        rev_uploaded = st.sidebar.file_uploader(
            "진단받을 신규 견적서 파일 (.xlsx) *",
            type=["xlsx"],
            key="u_target_rev_file",
            help="선택된 광고주 컨펌 기준가이드와 비교 감리할 견적서 엑셀 파일을 업로드하세요."
        )
        if rev_uploaded:
            rev_file_input = rev_uploaded
            rev_file_name = rev_uploaded.name
            if st.session_state.get("active_feature_page") == "HOME":
                st.session_state["active_feature_page"] = "AUDIT_CROSS"
            st.sidebar.success(f"신규 파일 공급됨: {rev_file_name}")
    else:
        sample_options = [
            ("모의견적서_2026_갤럭시전시_테스트.xlsx", "🧪 2026 갤럭시 전시 공사 모의견적서 (적정성 진단 테스트)"),
            ("전시_홍대점_변경내역.xlsx", "홍대점 전시 공사 변경 내역서 (전시 샘플)"),
            ("P001_변경내역.xlsx", "국립과학관 체험전시 변경 내역서 (키트 샘플)"),
            ("P002_변경내역.xlsx", "글로벌 과학 엑스포 변경 내역서 (USD 샘플)")
        ]
        if selected_proj and selected_proj.get("sample_change"):
            sc_name = selected_proj.get("sample_change")
            if not any(s[0] == sc_name for s in sample_options):
                sample_options.append((sc_name, f"{selected_proj.get('name')} 전용 변경내역서"))

        chosen_sample_idx = st.sidebar.selectbox(
            "체험할 실적 샘플 내역서 선택",
            range(len(sample_options)),
            format_func=lambda i: sample_options[i][1],
            key="chosen_sample_selectbox"
        )
        chosen_sample_fname = sample_options[chosen_sample_idx][0]
        candidate_sample = [
            root_dir / "data" / chosen_sample_fname,
            root_dir / "data" / "samples" / chosen_sample_fname,
            root_dir / "data" / "samples" / "모의견적서_2026_갤럭시전시_테스트.xlsx",
            root_dir / "data" / "samples" / "전시_홍대점_변경내역.xlsx",
            root_dir / "data" / "samples" / "P001_변경내역.xlsx"
        ]
        sample_path = next((p for p in candidate_sample if p and p.exists()), None)
        if sample_path and sample_path.exists():
            rev_file_input = str(sample_path)
            rev_file_name = sample_path.name

    # 본문 내 '데이터 업로드 & 업데이트 센터'에서 직접 업로드한 기준 견적서가 있으면 우선 적용
    if st.session_state.get("center_direct_orig_upload") is not None:
        u_orig_center = st.session_state["center_direct_orig_upload"]
        orig_file_input = u_orig_center
        orig_file_name = u_orig_center.name
        clean_c_base = orig_file_name.replace(".xlsx", "").replace(".xls", "").replace("_", " ")
        proj_id = "P_CENTER_BASELINE"
        selected_proj = {
            "project_id": proj_id,
            "name": f"직접 업로드 기준: {clean_c_base}",
            "client": "사용자 직접 업로드 기준",
            "site": "현장 직접 지정",
            "currency": currency,
            "status": "사용자 업데이트 기준",
            "default_sheet": None,
        }

    # 본문 내 '데이터 업로드 & 업데이트 센터'에서 직접 업로드한 비교 견적서가 있으면 우선 적용
    if st.session_state.get("center_direct_rev_upload") is not None:
        rev_file_input = st.session_state["center_direct_rev_upload"]
        rev_file_name = rev_file_input.name
        if st.session_state.get("active_feature_page") == "HOME":
            st.session_state["active_feature_page"] = "AUDIT_CROSS"
    elif st.session_state.get("center_active_sample_fname"):
        c_sfname = st.session_state["center_active_sample_fname"]
        c_spath = next(
            (p for p in [root_dir / "data" / c_sfname, root_dir / "data" / "samples" / c_sfname] if p.exists()),
            None,
        )
        if c_spath:
            rev_file_input = str(c_spath)
            rev_file_name = c_spath.name

    # 메인 페이지에서 감리 기능을 클릭해 진입한 경우, 파일 미업로드 시 모의견적서를 자동 장착하여 즉시 기능 이용 가능하도록 처리
    if active_page.startswith("AUDIT_") and not rev_file_input:
        mock_fallback = root_dir / "data" / "samples" / "모의견적서_2026_갤럭시전시_테스트.xlsx"
        if not mock_fallback.exists():
            mock_fallback = root_dir / "data" / "samples" / "전시_홍대점_변경내역.xlsx"
        if mock_fallback.exists():
            rev_file_input = str(mock_fallback)
            rev_file_name = mock_fallback.name

    # 기준 파일 검증 (빈 데이터 상태 디자인 적용)
    if not orig_file_input:
        render_hero_status_section(
            is_authenticated=True,
            score_val="?",
            baseline_title="기준 파일 대기",
            baseline_sub="좌측 사이드바 [1단계]에서 기준 견적서를 선택하거나 업로드해 주세요.",
            target_title="듀얼 업로드 모드" if target_supply_mode == "📂 [듀얼 직접 업로드] 기준 견적서 & 비교 견적서 2개 모두 직접 업로드" else "기준 견적서 선택",
            target_sub="1️⃣ 기준 견적서와 2️⃣ 비교 견적서 파일(.xlsx) 공급 대기 중",
        )
        render_state_card(
            kind="empty",
            title="기준 견적서 및 비교 견적서 파일 공급 대기 중",
            message="좌측 사이드바에서 기준 견적서와 비교할 신규 견적서(.xlsx)를 업로드하시거나, 아래 버튼을 눌러 준비된 모의견적서로 즉시 체험해 보세요.",
            sub_hint="💡 모의견적서로 체험하면 엑셀 파일 없이도 적정성 진단(53점, 7건 과다청구 적발) 리포트를 1초 만에 확인할 수 있습니다.",
        )
        if st.button("🧪 2026 갤럭시 전시 모의견적서로 지금 즉시 적정성 진단 실행", type="primary", use_container_width=True, key="btn_quick_sample_dual"):
            navigate_to_feature("AUDIT_CROSS", auto_load_mock=True)
        render_middle_portal_sections(is_authenticated=True)
        render_bottom_benchmark_and_notice(is_authenticated=True)
        render_mogam_footer()
        return

    # 메인 포털 홈 화면 (active_page == "HOME"일 때 항상 메인 포털 홈 렌더링)
    active_page = st.session_state.get("active_feature_page", "HOME")
    if active_page == "HOME":
        # [핵심 UX 변경] 메인 접속 즉시 견적서 업로드 유도 영역 + AI 업무 안내 배너
        render_main_home_upload_hero(key_prefix="authed_home_hero")
        render_ax_workflow_guidance_banner("AX_HOME", key_suffix="authed_home")

        b_budget_str = f"₩{selected_proj['total_budget']/1e8:.1f}억 확정" if (selected_proj and selected_proj.get("total_budget")) else selected_proj.get("name", "공인 기준가이드")[:12]
        render_hero_status_section(
            is_authenticated=True,
            score_val="53",
            sub_metrics={"col1": f"기준: {proj_id}", "col2": "모의견적 대기", "col3": "6대 공인단가"},
            baseline_title=b_budget_str,
            baseline_sub=f"기준 장착 완료: {orig_file_name} ({selected_proj.get('client', '제일기획')})",
            target_title="내 견적 올려서 진단받기",
            target_sub="클릭 시 견적서(PDF·XLSX·CSV) 업로드 및 AI 적정성 진단 페이지로 즉시 이동",
        )

        # 첫 화면 핵심 상태 요약 및 모의견적서 직접 업로드/즉시 실행 바
        st.markdown(
            clean_html(
                f"""
                <div id="workspace-main" style="background: #FFFFFF; border: 1px solid #E5E7EB; border-radius: 20px; padding: 24px 28px; margin-bottom: 18px; box-shadow: 0 4px 16px rgba(25, 31, 40, 0.04);">
                    <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; margin-bottom: 14px;">
                        <div>
                            <span style="font-size: 12.5px; font-weight: 800; color: #0066FF;">현재 장착된 기준 가이드 (STEP 01 완료) · 모든 기능 카드 클릭 시 해당 페이지로 즉시 이동</span>
                            <div style="font-size: 20px; font-weight: 800; color: #191F28; margin-top: 2px;">{selected_proj.get('name', '기준 견적서')}</div>
                        </div>
                        <span class="mc-pill-chip mc-chip-green">● 기준가이드 장착 완료 ({orig_file_name})</span>
                    </div>
                    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 12px; background: #F6F7F9; padding: 14px 18px; border-radius: 14px; font-size: 14px; color: #667085;">
                        <div>발주처 / 베뉴: <strong style="color: #191F28;">{selected_proj.get('client', '-')} / {selected_proj.get('site', '-')}</strong></div>
                        <div>통화 / 승인상태: <strong style="color: #191F28;">{currency} · {selected_proj.get('status', '광고주 컨펌 완료')}</strong></div>
                        <div>기능 실행 방법: <strong style="color: #0066FF;">화면의 모든 기능 제목·카드·아이콘 클릭 또는 아래 모의견적서 업로드</strong></div>
                    </div>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )

        col_act1, col_act2, col_act3, col_act4 = st.columns([1.35, 1.1, 1, 1])
        with col_act1:
            if st.button("🧪 갤럭시 전시 모의견적서로 적정성 진단(53점) 즉시 실행", type="primary", use_container_width=True, key="btn_quick_sample_experience"):
                navigate_to_feature("AUDIT_CROSS", auto_load_mock=True)
        with col_act2:
            if st.button("⏱️ AI 활용 작업시간·비용 비교 분석기", use_container_width=True, key="btn_jump_ai_cost"):
                navigate_to_feature("AI_COST_ANALYZER", auto_load_mock=False)
        with col_act3:
            if st.button("📷 비전 AI 투시도 예상견적 산출기", use_container_width=True, key="btn_jump_vision"):
                navigate_to_feature("VISION_ESTIMATOR", auto_load_mock=False)
        with col_act4:
            if st.button("🧠 과거 확정 실적 DB 학습 스튜디오", use_container_width=True, key="btn_jump_learning"):
                navigate_to_feature("LEARNING_STUDIO", auto_load_mock=False)

        # 메인 화면에서 바로 모의견적서/신규 견적서(.xlsx) 업로드하거나 테스트용 모의견적서 다운로드
        with st.expander("📂 내 모의견적서 / 신규 비교 견적서(.xlsx) 직접 업로드하여 적정성 진단하기", expanded=False):
            up_c1, up_c2 = st.columns([2.2, 1])
            with up_c1:
                st.file_uploader(
                    "기준 견적서와 대조할 모의견적서 또는 신규 견적서(.xlsx) 파일을 업로드하면 즉시 적정성 진단 페이지로 이동합니다.",
                    type=["xlsx"],
                    key="center_direct_rev_upload",
                )
            with up_c2:
                mock_dl_path = root_dir / "data" / "samples" / "모의견적서_2026_갤럭시전시_테스트.xlsx"
                if mock_dl_path.exists():
                    st.markdown("<div style='height: 22px;'></div>", unsafe_allow_html=True)
                    st.download_button(
                        "📥 테스트용 모의견적서(.xlsx) 다운로드",
                        data=mock_dl_path.read_bytes(),
                        file_name="모의견적서_2026_갤럭시전시_테스트.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True,
                        key="btn_dl_mock_xlsx_home"
                    )

        st.markdown("<div style='height: 24px;'></div>", unsafe_allow_html=True)

        # 3. 본문 중단: 자주 사용하는 8열 아이콘 메뉴 + 3x2 핵심 감리 인사이트 카드 (모두 클릭 시 해당 기능 페이지 이동)
        render_middle_portal_sections(is_authenticated=True)

        # 4. 본문 하단: 5열 공인 벤치마크 + 알려드려요 공지 바 + 화이트 푸터 (모두 클릭 시 해당 기능 페이지 이동)
        render_bottom_benchmark_and_notice(is_authenticated=True)
        render_mogam_footer()
        return

    # 워크북 안전 로드
    try:
        wb_orig = load_workbook_safe(orig_file_input, orig_file_name)
        wb_rev = load_workbook_safe(rev_file_input, rev_file_name)
    except Exception as e:
        render_state_card(
            kind="error",
            title="엑셀 파일 로드 실패",
            message=f"업로드된 견적서 파일을 읽는 중 오류가 발생했습니다: {str(e)}",
            sub_hint="파일이 손상되었거나 암호가 걸려 있는지 확인 후 표준 .xlsx 형식으로 다시 업로드해 주세요.",
        )
        return

    # 4. 동일 시트명 자동 감지 및 시트 매칭 UI (핵심 해결책)
    st.sidebar.markdown("---")
    st.sidebar.header("📑 비교 시트 매칭 (동일 시트명 자동 대조)")

    orig_sheets = list(wb_orig.sheetnames)
    rev_sheets = list(wb_rev.sheetnames)
    common_sheets = [s for s in orig_sheets if s in rev_sheets]

    sheet_orig_selected = None
    sheet_rev_selected = None

    if common_sheets:
        st.sidebar.success(f"양쪽 파일에서 공통 시트 {len(common_sheets)}개 자동 감지됨")
        
        # 기본 시트 우선 추천 (예: 수원 사업장, 원형 개발, 홍대점, 또는 공통시트 1번)
        default_idx = 0
        preferred_default = selected_proj.get("default_sheet")
        if preferred_default and preferred_default in common_sheets:
            default_idx = common_sheets.index(preferred_default)
        else:
            for idx, s in enumerate(common_sheets):
                if any(k in s for k in ["수원", "홍대", "원형", "견적", "1."]):
                    default_idx = idx
                    break

        match_mode = st.sidebar.radio(
            "시트 매칭 방식",
            ["동일 시트명 1:1 자동 대조", "서로 다른 시트 수동 매칭"],
            index=0,
            key=f"radio_match_mode_{rev_file_name}"
        )

        safe_default_idx = max(0, min(default_idx, len(common_sheets) - 1))
        if match_mode == "동일 시트명 1:1 자동 대조":
            selected_common = st.sidebar.selectbox(
                "대조할 동일 시트 선택",
                common_sheets,
                index=safe_default_idx,
                key=f"sb_common_sheet_{rev_file_name}"
            )
            sheet_orig_selected = selected_common
            sheet_rev_selected = selected_common
            st.sidebar.caption(f"기준: `{sheet_orig_selected}` ⟷ 변경: `{sheet_rev_selected}`")
        else:
            sheet_orig_selected = st.sidebar.selectbox("최초 견적서 시트 선택", orig_sheets, index=0, key=f"sb_orig_m_{proj_id}")
            sheet_rev_selected = st.sidebar.selectbox("변경 내역서 시트 선택", rev_sheets, index=0, key=f"sb_rev_m_{rev_file_name}")
    else:
        best_orig_sheet, best_orig_idx = find_best_estimate_sheet(wb_orig, selected_proj.get("default_sheet"))
        best_rev_sheet, best_rev_idx = find_best_estimate_sheet(wb_rev)
        
        safe_orig_idx = max(0, min(best_orig_idx, len(orig_sheets) - 1))
        safe_rev_idx = max(0, min(best_rev_idx, len(rev_sheets) - 1))
        
        st.sidebar.info(f"💡 양쪽 파일의 시트명이 다릅니다.\n추천 견적 시트: 기준 [{best_orig_sheet}] ⟷ 대조 [{best_rev_sheet}]")
        sheet_orig_selected = st.sidebar.selectbox("기준 견적서 시트 선택", orig_sheets, index=safe_orig_idx, key=f"sb_orig_diff_{proj_id}")
        sheet_rev_selected = st.sidebar.selectbox("대조 견적서 시트 선택", rev_sheets, index=safe_rev_idx, key=f"sb_rev_diff_{rev_file_name}")

    # 세션 상태 사용자 매칭 결정 맵
    decision_key = f"decisions_{proj_id}_{sheet_orig_selected}_{sheet_rev_selected}"
    if decision_key not in st.session_state:
        st.session_state[decision_key] = {}

    # 1. 기준 견적 시트 로드 & 검증
    try:
        ws_orig_est = wb_orig[sheet_orig_selected]
        orig_items, mismatches_orig, orig_dup, orig_warn = read_estimate_sheet(ws_orig_est, orig_file_name, sheet_orig_selected)
    except Exception as e:
        st.error(f"❌ 기준 견적서 시트(‘{sheet_orig_selected}’) 로드 실패: {str(e)}")
        st.info("💡 좌측 사이드바 [1단계]에서 다른 기준 프로젝트를 선택해 주세요.")
        return

    # 2. 신규 견적 시트 로드 & 자동 폴백 검증
    try:
        ws_rev_est = wb_rev[sheet_rev_selected]
        rev_items, mismatches_rev, rev_dup, rev_warn = read_estimate_sheet(ws_rev_est, rev_file_name, sheet_rev_selected)
    except Exception as e:
        found_working_sheet = False
        for alt_s in rev_sheets:
            if alt_s != sheet_rev_selected:
                try:
                    alt_items, alt_mismatches, alt_dup, alt_warn = read_estimate_sheet(wb_rev[alt_s], rev_file_name, alt_s)
                    if alt_items:
                        rev_items = alt_items
                        mismatches_rev = alt_mismatches
                        rev_dup = alt_dup
                        rev_warn = alt_warn + [f"선택된 ‘{sheet_rev_selected}’ 시트에 견적 항목이 없어, 데이터가 확인된 ‘{alt_s}’ 시트로 자동 전환했습니다."]
                        sheet_rev_selected = alt_s
                        found_working_sheet = True
                        st.sidebar.info(f"💡 견적 데이터가 감지된 ‘{alt_s}’ 시트로 자동 전환되었습니다.")
                        break
                except Exception:
                    continue
        if not found_working_sheet:
            st.error(f"❌ 업로드하신 신규 견적서 파일({rev_file_name})의 ‘{sheet_rev_selected}’ 시트에서 유효한 견적 데이터를 읽지 못했습니다.")
            st.warning(f"상세 사유: {str(e)}")
            st.info(f"💡 업로드 파일 내 전체 시트 목록: **{', '.join(rev_sheets)}**\n\n좌측 사이드바의 **[대조 견적서 시트 선택]**에서 실제 견적 내역(품목명, 단가/금액)이 포함된 시트를 직접 선택해 주세요.")
            return

    # 실제 파싱된 시트명으로 동기화
    if rev_items and rev_items[0].get("원본시트"):
        sheet_rev_selected = rev_items[0]["원본시트"]
    if orig_items and orig_items[0].get("원본시트"):
        sheet_orig_selected = orig_items[0]["원본시트"]

    try:

        # 인력 시트 스마트 탐색
        orig_labor, orig_lab_warn = [], []
        rev_labor, rev_lab_warn = [], []
        
        labor_sheet_candidates_orig = [s for s in orig_sheets if any(k in s for k in ["인력", "투입률", "공통"])]
        labor_sheet_candidates_rev = [s for s in rev_sheets if any(k in s for k in ["인력", "투입률", "공통"])]

        if labor_sheet_candidates_orig and labor_sheet_candidates_rev:
            l_orig_sname = labor_sheet_candidates_orig[0]
            l_rev_sname = labor_sheet_candidates_rev[0]
            try:
                orig_labor, _, orig_lab_warn = read_labor_sheet(wb_orig[l_orig_sname], orig_file_name, l_orig_sname)
                rev_labor, _, rev_lab_warn = read_labor_sheet(wb_rev[l_rev_sname], rev_file_name, l_rev_sname)
            except Exception:
                orig_labor, rev_labor = [], []

        # 변경 승인 시트 스마트 탐색
        approval_records, appr_warn = [], []
        appr_sheet_candidates = [s for s in rev_sheets if any(k in s for k in ["승인", "CR", "변경승인"])]
        if appr_sheet_candidates:
            appr_sname = appr_sheet_candidates[0]
            try:
                approval_records, appr_warn = read_approval_sheet(wb_rev[appr_sname], rev_file_name, appr_sname)
            except Exception:
                approval_records = []
        elif "변경승인" in wb_rev.sheetnames:
            try:
                approval_records, appr_warn = read_approval_sheet(wb_rev["변경승인"], rev_file_name, "변경승인")
            except Exception:
                approval_records = []

        # 매칭 및 분석 실행
        user_decisions = st.session_state[decision_key]
        matches = match_items(orig_items, rev_items, orig_dup, rev_dup, user_decisions)
        
        labor_matches = match_items(orig_labor, rev_labor) if (orig_labor or rev_labor) else []
        analyzed_estimates, orphan_approvals = analyze_estimates(matches, orig_items, rev_items, approval_records)
        analyzed_labor, used_lab_apprs = analyze_labor(labor_matches, approval_records)
        orphan_approvals = [a for a in orphan_approvals if a["row_key"] not in used_lab_apprs]

        all_warnings = orig_warn + rev_warn + orig_lab_warn + rev_lab_warn + appr_warn
        formula_mismatches = mismatches_orig + mismatches_rev
        review_items = build_review_items(
            analyzed_estimates, analyzed_labor, orphan_approvals, formula_mismatches, all_warnings
        )
        summary = calculate_summary(
            orig_items, rev_items, analyzed_estimates, analyzed_labor, review_items
        )

        # 신호등 태그 및 설명 주입
        for it in analyzed_estimates:
            tl_status, tl_desc = get_traffic_light_status(it)
            it["신호등"] = tl_status
            it["판정근거"] = tl_desc
            it["비싼이유_설명"] = explain_cost_difference(it, currency)

        # 실시간 견적 적정성 점수 산출 (NICE지키미 상단 3열 진단 카드 연동)
        total_cnt = max(1, len(analyzed_estimates))
        ok_cnt = sum(1 for it in analyzed_estimates if "🟢" in it.get("신호등", ""))
        warn_cnt = sum(1 for it in analyzed_estimates if "🟡" in it.get("신호등", ""))
        live_score = max(45, min(99, int(round(((ok_cnt * 1.0 + warn_cnt * 0.65) / total_cnt) * 100))))

        render_hero_status_section(
            is_authenticated=True,
            score_val=str(live_score),
            sub_metrics={
                "col1": f"적정 {ok_cnt}건",
                "col2": f"검토 {summary.get('total_review_count', len(review_items))}건",
                "col3": f"차이 {format_currency(summary.get('diff_total', 0.0), currency)}",
            },
            baseline_title=format_currency(summary.get("orig_total", 0.0), currency),
            baseline_sub=f"기준 시트: {orig_file_name} ({sheet_orig_selected})",
            target_title=f"비교: {format_currency(summary.get('rev_total', 0.0), currency)}",
            target_sub=f"진단 시트: {rev_file_name} ({sheet_rev_selected})",
            key_prefix="audit_detail_hero",
        )

        # 현재 대조 중인 시트 안내
        st.markdown(f"""<div style="display: flex; align-items: center; justify-content: space-between; background: var(--surface-lifted); border: 1.5px solid var(--border-stone); border-radius: 20px; padding: 14px 24px; margin-bottom: 24px; box-shadow: var(--shadow-card); flex-wrap: wrap; gap: 12px;">
<div style="display: flex; align-items: center; gap: 10px; flex-wrap: wrap;">
<span style="font-size: 18px;">⚖️</span>
<span style="font-size: 14px; font-weight: 700; color: var(--ink-black);">대조 감리 매칭</span>
<span class="mc-pill-chip mc-chip-black" style="font-size: 12px;">기준 가이드: {orig_file_name} ❯ <strong>{sheet_orig_selected}</strong></span>
<span style="color: var(--signal-orange); font-weight: 700; font-size: 14px;">⟷</span>
<span class="mc-pill-chip mc-chip-orange" style="font-size: 12px;">대조 대상: {rev_file_name} ❯ <strong>{sheet_rev_selected}</strong></span>
</div>
<div style="display: flex; align-items: center; gap: 8px;">
<span class="mc-pill-chip mc-chip-green" style="font-size: 12px;">● 7대 공종 양식초월 정규화 감리 가동 중</span>
</div>
</div>""", unsafe_allow_html=True)

        # 메트릭 카드
        st.subheader("📊 핵심 감리 지표 요약")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("최초(기준) 시트 합계", format_currency(summary["orig_total"], currency))
        diff_label = f"{summary['diff_rate']:+.1f}%" if summary["orig_total"] > 0 else "-"
        c2.metric("변경 시트 합계", format_currency(summary["rev_total"], currency), f"{format_currency(summary['diff_total'], currency)} ({diff_label})")
        c3.metric("승인 확인된 증감액", format_currency(summary["approved_diff_sum"], currency))
        c4.metric("🚨 미승인·반려 증감액", format_currency(summary["unapproved_diff_sum"], currency), delta_color="inverse")

        c5, c6, c7, c8 = st.columns(4)
        c5.metric("🚨 고위험 소명 필요", f"{summary['high_count']}건")
        c6.metric("⚠️ 중·저위험 검토", f"{summary['med_count'] + summary['low_count']}건")
        c7.metric("🔗 항목 연결 확인 필요", f"{summary['needs_confirm_count']}건")
        c8.metric("👷 인력 M/D 변동", f"{summary['diff_md_sum']:+.1f} M/D", format_currency(summary["diff_labor_cost"], currency))

        st.markdown("---")

        # 정밀 감리 진단 (자체 기준 정규화 및 적합/비적합 공공기준 소명)
        baseline_norms = normalize_baseline(orig_items, orig_labor)
        diagnosed_estimates = [diagnose_estimate_item(it, baseline_norms) for it in analyzed_estimates]
        diagnosed_labor = [diagnose_labor_item(it, baseline_norms) for it in analyzed_labor]
        all_diagnosed = diagnosed_estimates + diagnosed_labor

        unfit_count = len([d for d in all_diagnosed if d["판정"] == "비적합"])
        cond_count = len([d for d in all_diagnosed if d["판정"] == "조건부 적합"])
        fit_count = len([d for d in all_diagnosed if d["판정"] == "적합"])

        # 견적감독관 총체적 종합 진단 소견 생성
        supervisor_opinion = generate_executive_supervisor_opinion(
            diagnosed_estimates=diagnosed_estimates,
            diagnosed_labor=diagnosed_labor,
            summary=summary,
            project_name=selected_proj.get("name", "프로젝트"),
            baseline_norms=baseline_norms
        )

        
        # 프로젝트간 견적 분해 및 7대 공종 적정성 진단 (양식이 다른 프로젝트 간 비교)
        base_decomp = decompose_estimate_by_category(orig_items)
        rev_decomp = decompose_estimate_by_category(rev_items)
        category_comparison = compare_decomposed_estimates(base_decomp, rev_decomp)
        audited_new_items, total_excess_cost, fair_count, caution_count, excess_count = audit_all_new_items(
            rev_items, orig_items, base_decomp, currency=currency
        )
        cross_audit_opinion = generate_cross_project_audit_report(
            selected_proj.get("name", "기준 프로젝트"), orig_file_name, rev_file_name,
            base_decomp, rev_decomp, category_comparison,
            total_excess_cost, fair_count, caution_count, excess_count, currency=currency
        )

        # 상단 기능 페이지 네비게이션 바 & 5단계 실행 상태 배지 + 통합 데이터 업로드/업데이트 센터
        curr_feat_info = FEATURE_PAGES.get(active_page, FEATURE_PAGES["AUDIT_CROSS"])
        nav_top_c1, nav_top_c2, nav_top_c3 = st.columns([1.05, 2.65, 1.2])
        with nav_top_c1:
            if st.button("🏠 ← 메인 포털 홈으로", use_container_width=True, key="btn_audit_back_home"):
                navigate_to_feature("HOME", auto_load_mock=False)
        with nav_top_c2:
            st.markdown(
                f"<div style='padding: 9px 16px; background: #ECFDF5; border: 1.5px solid #A7F3D0; border-radius: 12px; font-size: 13.5px; font-weight: 800; color: #059669; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px;'>"
                f"<span>📍 {curr_feat_info['icon']} {curr_feat_info['title']}</span>"
                f"<span style='background:#FFFFFF; color:#0066FF; padding:2px 10px; border-radius:999px; font-size:12px; border:1px solid #BFDBFE;'>● [SUCCESS] AI 감리 완료 ({len(orig_items)}건 ⟷ {len(rev_items)}건)</span>"
                f"</div>",
                unsafe_allow_html=True,
            )
        with nav_top_c3:
            mock_dl_p = root_dir / "data" / "samples" / "모의견적서_2026_갤럭시전시_테스트.xlsx"
            if mock_dl_p.exists():
                st.download_button(
                    "📥 테스트 모의견적서(.xlsx) 받기",
                    data=mock_dl_p.read_bytes(),
                    file_name="모의견적서_2026_갤럭시전시_테스트.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True,
                    key="btn_dl_mock_xlsx_audit_top"
                )

        with st.expander("📂 [데이터 업로드 & 실시간 업데이트 센터] 기준 견적서 · 비교(모의) 견적서 직접 업로드 또는 샘플 교체", expanded=False):
            st.caption("현재 페이지에서 기준 견적서와 진단받을 비교 견적서(.xlsx)를 즉시 새로 업로드하거나 다른 샘플로 교체하여 재진단(RETRY/UPDATE)할 수 있습니다.")
            up_col_base, up_col_rev, up_col_sample = st.columns([1.2, 1.2, 1.1])
            with up_col_base:
                st.markdown("**1️⃣ 기준(확정) 견적서 업데이트 (.xlsx)**")
                st.file_uploader(
                    f"현재 기준: {orig_file_name}",
                    type=["xlsx"],
                    key="center_direct_orig_upload",
                    help="새 기준 견적서를 업로드하면 현재 기준 가이드를 즉시 대체합니다."
                )
            with up_col_rev:
                st.markdown("**2️⃣ 진단받을 비교·모의 견적서 업로드 (.xlsx)**")
                st.file_uploader(
                    f"현재 비교: {rev_file_name}",
                    type=["xlsx"],
                    key="center_direct_rev_upload",
                    help="진단받을 신규 비교 견적서 또는 모의견적서(.xlsx)를 업로드하면 즉시 재분석합니다."
                )
            with up_col_sample:
                st.markdown("**3️⃣ 내장 모의견적서·실적 샘플 즉시 전환**")
                quick_samples = [
                    ("모의견적서_2026_갤럭시전시_테스트.xlsx", "🧪 2026 갤럭시 전시 모의견적서 (53점/과다7건)"),
                    ("전시_홍대점_변경내역.xlsx", "🏢 홍대점 전시 공사 변경내역서"),
                    ("P001_변경내역.xlsx", "🔬 국립과학관 체험전시 변경내역서"),
                ]
                for s_idx, (s_fn, s_lbl) in enumerate(quick_samples):
                    if st.button(s_lbl, use_container_width=True, key=f"btn_center_swap_sample_{s_idx}"):
                        st.session_state["center_active_sample_fname"] = s_fn
                        st.session_state.pop("center_direct_rev_upload", None)
                        st.rerun()

        # 메인 페이지에서 클릭한 기능 탭이 가장 첫 번째(기본 활성 탭)로 열리도록 동적 정렬
        tab_defs = [
            ("AUDIT_CROSS", f"🎯 양식초월 견적 분해 & 적정성 진단 (과다 {excess_count} / 적정 {fair_count})"),
            ("AUDIT_DIAGNOSTICS", f"⚖️ 견적감독관 종합진단실 (적합 {fit_count} / 비적합 {unfit_count})"),
            ("AUDIT_TRAFFIC", f"🚦 신호등 감리 리포트 ({len(review_items)})"),
            ("AUDIT_DECOMPOSE", "🧩 제작비 요인 분해 (비싼 이유)"),
            ("AUDIT_LABOR", "👷 설치/철거 투입률 100% 검토"),
            ("AUDIT_INQUIRY", "💬 광고주 질의 대응 (소명서 생성)"),
            ("AI_COST_TAB", "⏱️ AI 활용 작업시간·비용 비교 (A~F)"),
            ("VISION_TAB", "📷 비전 AI 이미지 예상견적"),
            ("LEARNING_TAB", "🧠 과거 실적 학습 스튜디오"),
            ("CONFIRM_TAB", f"🔗 연결 확인 ({summary['needs_confirm_count']})"),
            ("RAW_TAB", "📄 원본 대조 & CSV 내보내기"),
        ]
        if any(k == active_page for k, _ in tab_defs):
            tab_defs = sorted(tab_defs, key=lambda item: 0 if item[0] == active_page else 1)

        rendered_tabs = st.tabs([label for _, label in tab_defs])
        tab_map = {key: rendered_tabs[idx] for idx, (key, _) in enumerate(tab_defs)}
        tab_cross_audit = tab_map["AUDIT_CROSS"]
        tab_diagnostics = tab_map["AUDIT_DIAGNOSTICS"]
        tab_ai_cost = tab_map["AI_COST_TAB"]
        tab_vision = tab_map["VISION_TAB"]
        tab_learning = tab_map["LEARNING_TAB"]
        tab_traffic = tab_map["AUDIT_TRAFFIC"]
        tab_decompose = tab_map["AUDIT_DECOMPOSE"]
        tab_labor = tab_map["AUDIT_LABOR"]
        tab_inquiry = tab_map["AUDIT_INQUIRY"]
        tab_confirm = tab_map["CONFIRM_TAB"]
        tab_raw = tab_map["RAW_TAB"]

        # [신규 핵심] 양식초월 견적 분해 & 다차원 적정성 진단실
        with tab_cross_audit:
            st.subheader("🎯 프로젝트간 견적 분해 & 적정성 진단 (Cross-Project Reasonableness)")
            st.caption("프로젝트마다 견적 양식과 품목이 달라도, 7대 표준 공종 분해 및 시맨틱 단가 벤치마킹을 통해 예산 적정성을 정밀 감리합니다.")

            # 총괄 적정성 판정 카드
            if excess_count > 5 or total_excess_cost > 50000000:
                v_badge = "mc-chip-orange"
                v_title = "🚨 단가 재협상 및 소명 요구 권고 (과다 청구 다수 감지)"
                v_desc = f"기준 견적 대비 단가가 25% 이상 높게 책정된 항목이 총 {excess_count}건 발견되었습니다. 총 <b>{format_currency(total_excess_cost, currency)}</b> 상당의 단가 삭감 또는 거래명세표 증빙이 요구됩니다."
            elif caution_count > 5:
                v_badge = "mc-chip-orange"
                v_title = "⚠️ 조건부 승인 검토 (주요 인상 항목 스펙 확인 필요)"
                v_desc = f"물가변동 범위를 초과하는 인상 항목({caution_count}건)이 감지되었습니다. 사양 상향 여부 확인 후 승인을 권고합니다."
            else:
                v_badge = "mc-chip-black"
                v_title = "🟢 적합 승인 권고 (기준 견적 및 공공 표준 범위 내)"
                v_desc = "신규 견적의 공종별 비중 및 세부 단가가 광고주 컨펌 기준 및 공공 표준시장단가 범위 내에서 안정적으로 편성되었습니다."

            st.markdown(f"""
            <div class="mc-card" style="padding: 24px 28px; margin-bottom: 24px; border: 1.5px solid var(--border-stone); background: var(--surface-lifted); box-shadow: 0 4px 16px rgba(0,0,0,0.02);">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; flex-wrap: wrap; gap: 10px;">
                    <div style="display: flex; align-items: center; gap: 10px;">
                        <span style="font-size: 20px;">⚖️</span>
                        <span style="font-size: 16px; font-weight: 700; color: var(--ink-black);">{v_title}</span>
                    </div>
                    <span class="mc-pill-chip {v_badge}" style="font-size: 12px;">적정성 총괄 판정</span>
                </div>
                <div style="font-size: 13.5px; color: var(--slate-gray); line-height: 1.6; margin-bottom: 16px;">
                    {v_desc}
                </div>
                <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 12px; padding-top: 14px; border-top: 1px solid var(--border-stone); font-size: 13px;">
                    <div><span style="color: var(--slate-gray);">기준 총액:</span> <strong style="color: var(--ink-black);">{format_currency(base_decomp['total_amount'], currency)}</strong> ({base_decomp['item_count']}건)</div>
                    <div><span style="color: var(--slate-gray);">신규 총액:</span> <strong style="color: var(--ink-black);">{format_currency(rev_decomp['total_amount'], currency)}</strong> ({rev_decomp['item_count']}건)</div>
                    <div><span style="color: var(--slate-gray);">총액 증감:</span> <strong style="color: var(--signal-orange);">{format_currency(rev_decomp['total_amount'] - base_decomp['total_amount'], currency)}</strong></div>
                    <div><span style="color: var(--slate-gray);">과다 의심액:</span> <strong style="color: #D32F2F;">{format_currency(total_excess_cost, currency)}</strong></div>
                </div>
            </div>
            """, unsafe_allow_html=True)

            # 1. 7대 표준 공종(비목)별 분해 및 비중(%) 대조표
            st.markdown("#### 📊 1. 7대 공종(비목)별 원가 분해 & 구성비(%) 대조")
            st.caption("양식과 항목 개수가 달라도 모든 제작 견적은 7대 표준 공종으로 분해되어 비중 이상을 감지할 수 있습니다.")

            df_comp = pd.DataFrame([
                {
                    "표준 공종명": c["공종명"],
                    "기준 금액": format_currency(c["기준금액"], currency),
                    "기준 비중": f"{c['기준비중']:.1f}%",
                    "신규 금액": format_currency(c["신규금액"], currency),
                    "신규 비중": f"{c['신규비중']:.1f}%",
                    "비용 증감": format_currency(c["비용증감액"], currency),
                    "비중 변화": f"{c['비중변화']:+.1f}%p",
                    "적정성 판정": c["판정"],
                    "감리 소견": c["소견"],
                    "벤치마크 고시": c["공공기준"]
                }
                for c in category_comparison
            ])
            st.dataframe(df_comp, use_container_width=True, hide_index=True)

            st.markdown("---")

            # 2. 전 항목 단가 적정성 대조표 (기준 단가 풀 + 공공 고시 연계)
            st.markdown("#### 🔍 2. 전 항목 단가 적정성 벤치마크 진단표")
            st.caption("신규 견적의 모든 품목을 기준 견적의 동종 품목 또는 공종별 대표 단가와 1:1 대조하여 과다 여부를 판정합니다.")

            col_flt, col_srch = st.columns([1, 1.5])
            with col_flt:
                status_filter = st.radio(
                    "판정 결과 필터",
                    ["전체 보기", "🔴 과다 의심만", "🟡 주의/확인만", "🟢 적정만"],
                    horizontal=True,
                    key="filter_cross_audit_status"
                )
            with col_srch:
                search_kw = st.text_input("품목명 검색", "", placeholder="예: MDF, 아크릴, 조명, 인건비...", key="search_cross_audit_kw")

            filtered_items = audited_new_items
            if status_filter == "🔴 과다 의심만":
                filtered_items = [it for it in filtered_items if "과다" in it["판정"]]
            elif status_filter == "🟡 주의/확인만":
                filtered_items = [it for it in filtered_items if "주의" in it["판정"] or "검토" in it["판정"]]
            elif status_filter == "🟢 적정만":
                filtered_items = [it for it in filtered_items if "적정" in it["판정"]]

            if search_kw:
                filtered_items = [it for it in filtered_items if search_kw.lower() in it["항목명"].lower() or search_kw.lower() in it.get("규격", "").lower()]

            if filtered_items:
                df_items = pd.DataFrame([
                    {
                        "항목명": it["항목명"],
                        "표준 공종": it["표준공종"],
                        "수량": f"{it['수량']:,.1f} {it['단위']}",
                        "신규 단가": format_currency(it["신규단가"], currency),
                        "기준 대응단가": format_currency(it["기준대응단가"], currency),
                        "단가 변동률": f"{it['단가변동률']:+.1f}%" if it["기준대응단가"] > 0 else "-",
                        "신규 총액": format_currency(it["신규금액"], currency),
                        "과다 의심액": format_currency(it["과다의심액"], currency) if it["과다의심액"] > 0 else "-",
                        "판정": it["판정"],
                        "벤치마크 기준": it["벤치마크기준"],
                        "권고 조치": it["권고조치"]
                    }
                    for it in filtered_items
                ])
                st.dataframe(df_items, use_container_width=True, hide_index=True)
            else:
                st.info("선택한 필터 조건에 부합하는 항목이 없습니다.")

            st.markdown("---")

            # 3. 광고주·감독관 총괄 감리 소견서 및 다운로드
            st.markdown("#### 📝 3. 광고주/발주처 보고용 총괄 감리 소견서")
            st.markdown(cross_audit_opinion)

            st.download_button(
                "📥 견적 적정성 총괄 소견서 다운로드 (.md)",
                cross_audit_opinion,
                file_name=f"견적적정성_총괄감리소견서_{selected_proj.get('project_id', 'PROJ')}.md",
                mime="text/markdown",
                key="btn_download_cross_audit_md"
            )

        # 0. 견적 진단·감리실 (적합/비적합 & 공공기준 소명)
        with tab_diagnostics:
            st.subheader("⚖️ 견적감독관 종합진단실 — 총체적 종합의견")

            # [견적감독관 총체적 종합 진단 소견 란 (Mastercard Stadium Card)]
            st.markdown(f"""
            <div class="mc-stadium-card">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 18px; flex-wrap: wrap; gap: 12px;">
                    <div>
                        <div class="mc-eyebrow" style="margin-bottom: 6px;">
                            <span class="mc-eyebrow-dot"></span>
                            <span>EXECUTIVE DIAGNOSTIC VERDICT</span>
                        </div>
                        <div style="font-size: 22px; font-weight: 700; letter-spacing: -0.01em; color: var(--ink-black);">
                            🏛️ 견적감독관 총체적 종합 진단 소견
                        </div>
                    </div>
                    <div class="mc-satellite-badge">
                        <span>{supervisor_opinion["risk_badge"]}</span>
                        <span class="mc-satellite-arrow">→</span>
                    </div>
                </div>
                <div style="font-size: 15px; font-weight: 400; color: var(--ink-black); line-height: 1.5; background: var(--white); border: 1.5px solid rgba(20, 20, 19, 0.08); border-radius: 20px; padding: 20px 24px; box-shadow: var(--shadow-card);">
                    <strong style="color: var(--signal-orange);">👉 감독관 핵심 권고:</strong> {supervisor_opinion["recommendation"]}
                </div>
            </div>
            """, unsafe_allow_html=True)

            # 4대 핵심 감리 지표 카드
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("🚨 종합 리스크 판정", supervisor_opinion["risk_grade"])
            m2.metric("💰 부적정 삭감 타겟액", format_currency(supervisor_opinion["total_cut_demand"], currency), delta="즉시 감액 청구", delta_color="inverse")
            m3.metric("🎯 최종 권고 합의선", format_currency(supervisor_opinion["target_budget"], currency), delta="승인 마지노선")
            m4.metric("🛡️ 공공기준 적합률", f"{supervisor_opinion['fit_rate']:.1f}%", f"적합 {supervisor_opinion['fit_count']}건 / 비적합 {supervisor_opinion['unfit_count']}건")

            st.markdown("##### 🏛️ 4대 공종별 정밀 총체적 감리 소견")
            p_col1, p_col2 = st.columns(2)
            with p_col1:
                p1 = supervisor_opinion["pillars"][0]
                p2 = supervisor_opinion["pillars"][1]
                chip1 = "mc-chip-orange" if "비적합" in p1['status'] else ("mc-chip-orange" if any(k in p1['status'] for k in ["검토", "주의", "조건부"]) else "mc-chip-green")
                chip2 = "mc-chip-orange" if "비적합" in p2['status'] else ("mc-chip-orange" if any(k in p2['status'] for k in ["검토", "주의", "조건부"]) else "mc-chip-green")
                st.markdown(f"""
                <div class="mc-card-20" style="margin-bottom: 16px;">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
                        <div style="font-size: 16px; font-weight: 600; color: var(--ink-black); letter-spacing: -0.01em;">{p1['title']}</div>
                        <span class="mc-pill-chip {chip1}">{p1['status']}</span>
                    </div>
                    <div style="font-size: 14px; color: var(--slate-gray); line-height: 1.5;">{p1['desc']}</div>
                </div>
                """, unsafe_allow_html=True)
                st.markdown(f"""
                <div class="mc-card-20" style="margin-bottom: 16px;">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
                        <div style="font-size: 16px; font-weight: 600; color: var(--ink-black); letter-spacing: -0.01em;">{p2['title']}</div>
                        <span class="mc-pill-chip {chip2}">{p2['status']}</span>
                    </div>
                    <div style="font-size: 14px; color: var(--slate-gray); line-height: 1.5;">{p2['desc']}</div>
                </div>
                """, unsafe_allow_html=True)
            with p_col2:
                p3 = supervisor_opinion["pillars"][2]
                p4 = supervisor_opinion["pillars"][3]
                chip3 = "mc-chip-orange" if "비적합" in p3['status'] else ("mc-chip-orange" if any(k in p3['status'] for k in ["검토", "주의", "조건부"]) else "mc-chip-green")
                chip4 = "mc-chip-orange" if "비적합" in p4['status'] else ("mc-chip-orange" if any(k in p4['status'] for k in ["검토", "주의", "조건부"]) else "mc-chip-green")
                st.markdown(f"""
                <div class="mc-card-20" style="margin-bottom: 16px;">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
                        <div style="font-size: 16px; font-weight: 600; color: var(--ink-black); letter-spacing: -0.01em;">{p3['title']}</div>
                        <span class="mc-pill-chip {chip3}">{p3['status']}</span>
                    </div>
                    <div style="font-size: 14px; color: var(--slate-gray); line-height: 1.5;">{p3['desc']}</div>
                </div>
                """, unsafe_allow_html=True)
                st.markdown(f"""
                <div class="mc-card-20" style="margin-bottom: 16px;">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
                        <div style="font-size: 16px; font-weight: 600; color: var(--ink-black); letter-spacing: -0.01em;">{p4['title']}</div>
                        <span class="mc-pill-chip {chip4}">{p4['status']}</span>
                    </div>
                    <div style="font-size: 14px; color: var(--slate-gray); line-height: 1.5;">{p4['desc']}</div>
                </div>
                """, unsafe_allow_html=True)

            st.markdown("##### 🎯 감독관 3대 핵심 실행 조치 (Action Plan)")
            act_cols = st.columns(3)
            for idx, act in enumerate(supervisor_opinion["action_items"]):
                with act_cols[idx]:
                    st.markdown(f"""
                    <div class="mc-card-20" style="min-height: 155px; background: var(--white);">
                        <div class="mc-eyebrow" style="margin-bottom: 4px;">
                            <span class="mc-eyebrow-dot"></span>
                            <span>{act['order']}</span>
                        </div>
                        <div style="font-size: 15px; font-weight: 600; color: var(--ink-black); margin-bottom: 6px; letter-spacing: -0.01em;">{act['title']}</div>
                        <div style="font-size: 15px; font-weight: 700; color: var(--signal-orange); margin-bottom: 6px;">{act['amount']}</div>
                        <div style="font-size: 13px; color: var(--slate-gray); line-height: 1.45;">{act['detail']}</div>
                    </div>
                    """, unsafe_allow_html=True)

            with st.expander("📋 결재용 견적감독관 종합소견서 전문 (원클릭 복사 & 다운로드)", expanded=False):
                st.text_area("결재용 소견서 텍스트 전문", value=supervisor_opinion["verdict_text"], height=220)
                st.download_button(
                    "📥 견적감독관 종합소견서(.md) 다운로드",
                    data=supervisor_opinion["verdict_md"].encode("utf-8"),
                    file_name=f"견적감독관_종합소견서_{selected_proj.get('id', 'PROJ')}.md",
                    mime="text/markdown"
                )

            st.markdown("---")
            st.markdown("##### 🔍 세부 항목별 정밀 감리 진단표")

            # 6대 공공 기준 상세 요강 해설 표
            with st.expander("📚 적용 공공·정부 기준 상세 요강 및 법정 품셈 해설 (KIDP, KOSA, KENCA, KBIZ, 근로기준법, 나라장터)", expanded=False):
                st.markdown("본 감독관 에이전트는 국가 법령 및 공공기관 공시 기준에 기반하여 견적의 타당성을 진단합니다.")
                benchmarks_df = pd.DataFrame(get_all_benchmark_details())
                st.dataframe(benchmarks_df, use_container_width=True)

            unfit_list = [d for d in all_diagnosed if d["판정"] == "비적합"]
            cond_list = [d for d in all_diagnosed if d["판정"] == "조건부 적합"]
            fit_list = [d for d in all_diagnosed if d["판정"] == "적합"]
            total_cut_demand = sum(abs(d.get("변동금액", 0.0)) for d in unfit_list)

            dm1, dm2, dm3, dm4 = st.columns(4)
            dm1.metric("🟢 적합 (Pass)", f"{len(fit_list)}건")
            dm2.metric("🟡 조건부 적합 (Review)", f"{len(cond_list)}건")
            dm3.metric("🔴 비적합 (Fail/Cut)", f"{len(unfit_list)}건", delta_color="inverse")
            dm4.metric("🚨 시정/삭감 요구 규모", format_currency(total_cut_demand, currency), delta_color="inverse")

            st.markdown("---")
            diag_filter = st.radio("판정 필터", ["전체", "🔴 비적합만 보기", "🟡 조건부 적합만 보기", "🟢 적합만 보기"], horizontal=True)
            
            target_diag = all_diagnosed
            if diag_filter == "🔴 비적합만 보기":
                target_diag = unfit_list
            elif diag_filter == "🟡 조건부 적합만 보기":
                target_diag = cond_list
            elif diag_filter == "🟢 적합만 보기":
                target_diag = fit_list

            if target_diag:
                diag_table_data = []
                for d in target_diag:
                    cites_text = ", ".join([f"{c['기관']} ({c.get('법령', '')})" for c in d.get("공공기준_근거", [])])
                    diag_table_data.append({
                        "판정": d["판정"],
                        "분해축": d["분해축"],
                        "항목명": d["항목명"],
                        "변동금액": format_currency(d["변동금액"], currency),
                        "진단 사유": d["상세사유"],
                        "공공/정부 기준 근거": cites_text or "공인 기준 부합",
                        "감독관 시정조치 요구": d["조치사항"]
                    })
                st.dataframe(pd.DataFrame(diag_table_data), use_container_width=True)

                problem_items = [d for d in target_diag if d["판정"] in ["비적합", "조건부 적합"]]
                if problem_items:
                    st.markdown("##### 🔍 비적합 / 조건부 적합 항목별 공공 기준 상세 분석 및 산출식")
                    for p_idx, it in enumerate(problem_items):
                        b_cls = "mc-chip-orange" if it["판정"] == "비적합" else "mc-chip-gray"
                        cites_html = ""
                        if it.get("공공기준_근거"):
                            cites_html = '<div style="margin-top: 10px; padding: 12px 16px; background: var(--soft-bone); border-radius: 16px; border: 1px solid rgba(20, 20, 19, 0.06);">'
                            cites_html += '<div class="mc-eyebrow" style="margin-bottom: 4px;"><span class="mc-eyebrow-dot"></span><span>공신력 있는 정부/공공 기준 적용 상세</span></div>'
                            for cite in it["공공기준_근거"]:
                                url_str = f' &nbsp;·&nbsp; <a href="{cite["URL"]}" target="_blank" style="color: var(--link-blue); font-size: 12px;">공식 고시 링크 ↗</a>' if cite.get("URL") else ""
                                cites_html += f'<div style="font-size: 14px; color: var(--ink-black); font-weight: 500; margin-top: 4px;">🏛️ {cite["기관"]} &nbsp;·&nbsp; <code style="color: var(--slate-gray); background: var(--white); padding: 2px 6px; border-radius: 4px;">{cite.get("법령", "")}</code>{url_str}</div>'
                                if "적용기준" in cite:
                                    cites_html += f'<div style="font-size: 12px; color: var(--slate-gray); margin-left: 18px; margin-top: 2px;">• <strong>적용 고시 기준:</strong> {cite["적용기준"]}</div>'
                                if "산출공식" in cite:
                                    cites_html += f'<div style="font-size: 12px; color: var(--slate-gray); margin-left: 18px; margin-top: 2px;">• <strong>정밀 산출 공식:</strong> <code style="color: var(--signal-orange); background: var(--white); padding: 1px 4px; border-radius: 4px;">{cite["산출공식"]}</code></div>'
                                cites_html += f'<div style="font-size: 12px; color: #555555; margin-left: 18px; margin-top: 2px;">{cite["내용"]}</div>'
                            cites_html += '</div>'

                        st.markdown(f"""
                        <div class="mc-card-20" style="margin-bottom: 16px;">
                            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; flex-wrap: wrap; gap: 8px;">
                                <div style="font-size: 16px; font-weight: 600; color: var(--ink-black); letter-spacing: -0.01em;">{it['항목명']}</div>
                                <div style="display: flex; gap: 6px; align-items: center;">
                                    <span class="mc-pill-chip mc-chip-gray">분해축: {it['분해축']}</span>
                                    <span class="mc-pill-chip mc-chip-gray">변동액: {format_currency(it['변동금액'], currency)}</span>
                                    <span class="mc-pill-chip {b_cls}">{it['판정']}</span>
                                </div>
                            </div>
                            <div style="font-size: 14px; color: var(--ink-black); line-height: 1.5; margin-bottom: 8px;">
                                <strong>진단 사유:</strong> {it['상세사유']}
                            </div>
                            {cites_html}
                            <div style="margin-top: 12px; padding: 12px 18px; background: rgba(207, 69, 0, 0.08); border-radius: 20px; border-left: 4px solid var(--signal-orange); font-size: 13px; color: var(--signal-orange); line-height: 1.45;">
                                <strong>👉 감독관 시정 조치:</strong> {it['조치사항']}
                            </div>
                        </div>
                        """, unsafe_allow_html=True)
            else:
                st.success("해당 조건의 항목이 없습니다.")

            st.markdown("---")
            st.subheader("📑 공식 감리 진단서 및 시정 요구서 발행")
            gen_rep_c1, gen_rep_c2 = st.columns([2, 1])
            with gen_rep_c1:
                btn_gen_official = st.button(
                    "🏛️ 공문형 정식 감리 진단서 생성 / 재생성하기 (AI 감독관 직인 포함)",
                    type="primary",
                    use_container_width=True,
                    key="btn_gen_audit_report",
                )
            with gen_rep_c2:
                if st.session_state.get("generated_official_audit_doc"):
                    st.success("● [SUCCESS] 공문 진단서 발행 완료")
                else:
                    st.info("● [READY] 클릭 시 즉시 공문 생성")

            if btn_gen_official:
                with st.spinner("⏳ [RUNNING] 6대 공공 기준 및 항목별 판정 근거를 종합하여 공문형 정식 감리 진단서를 작성 중입니다..."):
                    st.session_state["generated_official_audit_doc"] = generate_audit_judgment_report(
                        diagnosed_estimates, diagnosed_labor, summary, selected_proj.get("name", "프로젝트")
                    )

            if st.session_state.get("generated_official_audit_doc"):
                audit_report_doc = st.session_state["generated_official_audit_doc"]
                st.markdown(audit_report_doc)
                st.download_button(
                    "📥 공식 감리 진단서 마크다운(.md) 다운로드",
                    data=audit_report_doc.encode("utf-8"),
                    file_name=f"견적감리진단서_{proj_id}_{sheet_orig_selected}.md",
                    mime="text/markdown",
                    use_container_width=True,
                    key="btn_dl_generated_official_audit_doc",
                )

        # 0.4 전시·BTL AI 활용 작업시간 및 비용 비교 분석기 전용 화면 이동
        with tab_ai_cost:
            st.subheader("⏱️ 전시·BTL AI 활용 작업시간 및 비용 비교 분석기 (출력 A~F)")
            st.info("AI 활용 작업시간·비용 비교 분석기는 전용 독립 워크스페이스에서 전체 11개 입력 항목과 A~F 표준 리포트를 제공합니다.")
            if st.button("⏱️ AI 활용 작업시간·비용 비교 분석기 전용 페이지 즉시 열기 →", type="primary", use_container_width=True, key="btn_tab_go_aicost"):
                navigate_to_feature("AI_COST_ANALYZER", auto_load_mock=False)

        # 0.5 비전 AI 이미지 예상 견적 산출기 전용 화면 이동
        with tab_vision:
            st.subheader("📷 비전 AI 이미지 기반 예상 견적 산출기 & 44종 키트 DB")
            st.info("3D 투시도·현장 사진 비전 분석 및 44종 실물 제작 키트 라이브러리는 전용 워크스페이스에서 즉시 실행됩니다.")
            vc_b1, vc_b2 = st.columns(2)
            with vc_b1:
                if st.button("📷 비전 AI 투시도 예상견적 산출기 열기 →", type="primary", use_container_width=True, key="btn_tab_go_vision_est"):
                    navigate_to_feature("VISION_ESTIMATOR", auto_load_mock=False)
            with vc_b2:
                if st.button("📚 25.6억 · 44종 실물 키트 정산 DB 열람하기 →", use_container_width=True, key="btn_tab_go_vision_lib"):
                    navigate_to_feature("VISION_LIBRARY", auto_load_mock=False)

        # 0.6 과거 실적 자산화 & AI 학습 스튜디오 전용 화면 이동
        with tab_learning:
            st.subheader("🧠 과거 실적 자산화 & AI 학습 스튜디오")
            st.info("클라이언트 확정 견적서(XLSX) 및 현장 사진 영구 학습·자산화 스튜디오 전용 페이지로 이동합니다.")
            if st.button("🧠 과거 실적 자산화 & AI 학습 스튜디오 전용 페이지 열기 →", type="primary", use_container_width=True, key="btn_tab_go_learning"):
                navigate_to_feature("LEARNING_STUDIO", auto_load_mock=False)

        # 1. 신호등 감리 리포트
        with tab_traffic:
            st.subheader("신호등 판정 및 감리 결과표")
            tl_filter = st.radio("신호등 필터", ["전체", "🔴 반려 반영", "🔴 승인 미확인", "🟡 확인 필요", "🟢 적정"], horizontal=True)
            filtered_tl = [it for it in analyzed_estimates if tl_filter == "전체" or tl_filter in it.get("신호등", "")]

            if filtered_tl:
                df_tl = pd.DataFrame(filtered_tl)[[
                    "신호등", "판정근거", "항목명", "수량_최초", "단가_최초", "수량_변경", "단가_변경",
                    "차이금액", "승인상태", "승인근거", "원본_최초", "원본_변경"
                ]]
                st.dataframe(df_tl, use_container_width=True)
            else:
                st.success("해당 신호등 조건의 항목이 없습니다.")

            st.markdown("##### 🚨 주요 검토 사유 목록")
            if review_items:
                st.dataframe(pd.DataFrame(review_items), use_container_width=True)

        # 2. 제작비 요인 분해
        with tab_decompose:
            st.subheader("모듈 ①: 제작비 차이 요인별(수량/단가) 분해")
            changed_items = [it for it in analyzed_estimates if it["변경유형"] != "변동없음"]
            if changed_items:
                for it in changed_items:
                    with st.container():
                        st.markdown(f"**📌 {it['항목명']}** (`{it['변경유형']}` | 총 차이: `{format_currency(it['차이금액'], currency)}`)")
                        st.info(f"💡 **AI 자동 소명 분석:** {it['비싼이유_설명']}")
                        col_a, col_b, col_c = st.columns(3)
                        col_a.metric("수량 효과", format_currency(it["수량효과"], currency))
                        col_b.metric("단가 효과", format_currency(it["단가효과"], currency))
                        col_c.metric("합계 검산", f"{format_currency(it['수량효과'] + it['단가효과'], currency)} (일치)")
                        st.divider()
            else:
                st.success("대조된 두 시트 간에 변동된 항목이 없거나 동일합니다.")

        # 3. 설치/철거 투입률 검토
        with tab_labor:
            st.subheader("모듈 ②: 설치/철거 투입률 100% 초과 자동 탐지")
            labor_alerts = check_labor_over_allocation(analyzed_labor)
            if labor_alerts:
                st.warning(f"⚠️ 투입률 100% 초과 공정 {len(labor_alerts)}건 탐지됨")
                st.dataframe(pd.DataFrame(labor_alerts), use_container_width=True)
            else:
                st.success("🎉 투입률 100% 초과 공정이 없으며 전원 적정 일수 내 배정되었습니다.")

            if analyzed_labor:
                st.markdown("##### 전체 인력 M/D 및 인건비 대조표")
                st.dataframe(pd.DataFrame(analyzed_labor), use_container_width=True)

        # 4. 광고주 질의 대응 (91건 FAQ 소명서 자동완성)
        with tab_inquiry:
            st.subheader("모듈 ③ & ④: 클라이언트 질의 대응 (소명 답변서 자동 생성)")
            faq_templates = get_faq_question_templates()
            faq_choice = st.selectbox("자주 묻는 질의 유형(FAQ) 선택", list(faq_templates.keys()))
            selected_faq_data = faq_templates[faq_choice]
            
            st.text_area("광고주 질의서 원문", value=selected_faq_data["query"], height=70)
            
            item_names = [it["항목명"] for it in analyzed_estimates]
            target_item_selected = st.selectbox("질의 대상 항목 선택", item_names if item_names else ["전체"])
            target_obj = next((it for it in analyzed_estimates if it["항목명"] == target_item_selected), None)

            inq_c1, inq_c2 = st.columns([2, 1])
            with inq_c1:
                btn_gen_faq = st.button("🚀 정식 소명 답변서 생성 / 업데이트하기", type="primary", use_container_width=True, key="btn_gen_faq_response")
            with inq_c2:
                if st.session_state.get("generated_faq_response_doc"):
                    st.success("● [SUCCESS] 소명 답변서 생성 완료")
                else:
                    st.info("● [READY] 클릭 시 소명 답변서 즉시 생성")

            if btn_gen_faq:
                with st.spinner("⏳ [RUNNING] 선택한 질의 유형과 품목의 수량·단가 변동 데이터를 결합하여 소명 답변서를 생성 중입니다..."):
                    st.session_state["generated_faq_response_doc"] = generate_automated_response(faq_choice, target_obj, currency)
                    st.session_state["generated_faq_item_name"] = target_item_selected

            if st.session_state.get("generated_faq_response_doc"):
                response_doc = st.session_state["generated_faq_response_doc"]
                saved_item_name = st.session_state.get("generated_faq_item_name", target_item_selected)
                st.markdown("---")
                st.markdown(response_doc)
                st.download_button(
                    "📥 소명 답변서 마크다운(.md) 저장",
                    data=response_doc.encode("utf-8"),
                    file_name=f"소명서_{saved_item_name}.md",
                    mime="text/markdown",
                    use_container_width=True,
                    key="btn_dl_faq_response_md",
                )

        # 5. 연결 확인
        with tab_confirm:
            st.subheader("항목 연결 수동 확인 및 확정")
            needs_confirm_items = [it for it in analyzed_estimates if it["연결상태"] == MATCH_NEEDS_CONFIRM]
            if needs_confirm_items:
                for idx, it in enumerate(needs_confirm_items):
                    pair_key = (it["orig_row_key"], it["rev_row_key"])
                    curr_val = st.session_state[decision_key].get(pair_key, "확인 대기")
                    with st.container():
                        st.markdown(f"**후보 #{idx+1}: {it['항목명']}** (유사도: `{it['유사도']:.2f}`)")
                        col_o, col_r, col_act = st.columns([2.5, 2.5, 2])
                        col_o.caption(f"기준 견적: {it['원본_최초']}")
                        col_r.caption(f"변경 견적: {it['원본_변경']}")
                        choice = col_act.radio(
                            f"판정 #{idx+1}",
                            ["확인 대기", "같은 항목", "다른 항목"],
                            index=["확인 대기", "같은 항목", "다른 항목"].index(curr_val),
                            key=f"r_{proj_id}_{idx}"
                        )
                        if choice != curr_val:
                            st.session_state[decision_key][pair_key] = choice
                            st.rerun()
                        st.divider()
            else:
                st.success("모든 항목이 확정 연결되었습니다.")

        # 6. 원본 데이터 및 CSV
        with tab_raw:
            st.subheader("원본 데이터 대조 및 증빙 CSV 내보내기")
            csv_review = export_to_csv_bytes(review_items)
            csv_est = export_to_csv_bytes(analyzed_estimates)
            
            c_d1, c_d2 = st.columns(2)
            c_d1.download_button("📥 검토 필요 목록 CSV 다운로드", data=csv_review, file_name=generate_csv_filename(proj_id, f"{sheet_orig_selected}_검토목록"), mime="text/csv")
            c_d2.download_button("📥 전체 비교표 CSV 다운로드", data=csv_est, file_name=generate_csv_filename(proj_id, f"{sheet_orig_selected}_전체비교"), mime="text/csv")

            st.markdown(f"##### 기준 견적 데이터 (`{sheet_orig_selected}` 시트 - {len(orig_items)}건)")
            st.dataframe(pd.DataFrame(orig_items), use_container_width=True)

    except ValidationError as ve:
        st.error(f"❌ {ve.message}")
    except Exception as e:
        st.error("🚨 분석 중 예상하지 못한 문제가 생겼습니다.")
        with st.expander("오류 상세 내용"):
            st.code(traceback.format_exc())


    # 4. 본문 하단: 공인 벤치마크 요약 · 공지사항 · 클린 화이트 푸터
    st.markdown('<div style="height: 32px;"></div>', unsafe_allow_html=True)
    render_bottom_benchmark_and_notice(is_authenticated=True, key_prefix="audit_detail_btm")
    render_mogam_footer()

if __name__ == "__main__":
    main()
