# -*- coding: utf-8 -*-
"""
전시·BTL 프로젝트 AI 활용 작업시간 및 비용 비교 분석기 Streamlit UI (ai_cost_ui.py)

[입력 정보 11개 항목] -> [10대 분석 원칙 검증] -> [출력 A~F 표준 리포트 생성]
"""

import pandas as pd
import streamlit as st

from auditor.ai_cost_analyzer import (
    PRESET_SCENARIOS,
    analyze_ai_vs_traditional_costs,
    export_ai_cost_report_markdown,
)
from auditor.mogam_theme import (
    clean_html,
    render_page_section_header,
    render_state_card,
    navigate_to_feature,
)


def render_ai_cost_analyzer_ui() -> None:
    """전시·BTL 프로젝트의 기존 방식 vs AI 활용 방식 작업시간·비용 비교 분석 UI를 렌더링합니다."""
    render_page_section_header(
        eyebrow="전시·BTL 프로젝트 견적 및 AI 활용 비용 분석가",
        title="⏱️ 기존 방식 vs AI 활용 방식 작업시간·비용 정밀 비교 분석기",
        description=(
            "동일한 산출물과 품질을 기준으로 세부 작업별 시간(자료 준비·프롬프트 작성·결과 선별·수정·검수 포함), "
            "직무 단가, AI 구독료/API 배부액, 직접경비를 정밀 비교하고 10대 분석 원칙에 따른 [출력 A~F] 공식 보고서를 도출합니다."
        ),
        badge_text="10대 분석원칙 · A~F 표준출력",
    )
    ac_nav1, ac_nav2 = st.columns([1.2, 2.8])
    with ac_nav1:
        if st.button("🏠 ← 메인 포털 홈으로", use_container_width=True, key="btn_aicost_back_home"):
            navigate_to_feature("HOME", auto_load_mock=False)
    with ac_nav2:
        st.success("● [SUCCESS] 10대 분석 원칙 검증 및 출력 A~F 실시간 산출 엔진 가동 중 (하단 표나CSV/엑셀 업로드로 작업 데이터를 즉시 업데이트할 수 있습니다)")

    with st.expander("📂 [작업 데이터 CSV/XLSX 업로드] 외부 세부 작업별 시간·단가표 업로드하여 업데이트하기", expanded=False):
        st.caption("필수 컬럼(`task_name`, `trad_hours`, `trad_rate`, `ai_hours`, `ai_rate`)이 포함된 CSV 또는 XLSX 파일을 업로드하면 아래 작업 비교표에 즉시 반영됩니다.")
        u_ac_file = st.file_uploader("세부 작업 시간·단가 파일 업로드 (.csv, .xlsx)", type=["csv", "xlsx"], key="u_aicost_tasks_file")
        if u_ac_file is not None:
            try:
                if u_ac_file.name.lower().endswith(".csv"):
                    df_up_tasks = pd.read_csv(u_ac_file)
                else:
                    df_up_tasks = pd.read_excel(u_ac_file)
                st.session_state["uploaded_aicost_tasks_df"] = df_up_tasks
                st.success(f"✅ 업로드 성공: {u_ac_file.name} ({len(df_up_tasks)}개 세부 작업 반영됨)")
            except Exception as ex_ac:
                st.error(f"파일 파싱 오류: {str(ex_ac)}")

    # 1. 프리셋 시나리오 선택 바
    preset_keys = list(PRESET_SCENARIOS.keys())
    selected_preset_key = st.selectbox(
        "📋 실전 BTL·전시 분석 템플릿 선택 (선택 후 아래 입력값을 자유롭게 수정할 수 있습니다)",
        preset_keys,
        format_func=lambda k: PRESET_SCENARIOS[k]["label"],
        key="ai_cost_preset_selector",
    )
    preset = PRESET_SCENARIOS[selected_preset_key]

    # 2. [입력 정보] 11대 필수 항목 구성
    with st.expander("📝 [입력 정보] 과업 조건 · AI 배부 기준 · 직접경비 · 데이터 근거 상세 설정", expanded=True):
        c1, c2 = st.columns(2)
        with c1:
            work_item = st.text_input(
                "1. 업무 및 견적 항목",
                value=preset["work_item"],
                key=f"ac_work_{selected_preset_key}",
            )
            deliverable_trad = st.text_input(
                "2-A. [기존 방식] 산출물 종류·수량·품질 기준",
                value=preset["deliverable_trad"],
                key=f"ac_deliv_t_{selected_preset_key}",
            )
            revision_lead_trad = st.text_input(
                "3-A. [기존 방식] 수정 횟수 및 납기",
                value=preset["revision_lead_trad"],
                key=f"ac_rev_t_{selected_preset_key}",
            )
            ai_method_summary = st.text_input(
                "5. AI 적용 작업 및 활용 방식 요약",
                value=preset["ai_method_summary"],
                key=f"ac_method_{selected_preset_key}",
            )
        with c2:
            data_basis_options = ["실제 기록", "유사 프로젝트", "담당자 추정"]
            default_basis_idx = (
                data_basis_options.index(preset["data_basis"])
                if preset["data_basis"] in data_basis_options
                else 1
            )
            data_basis = st.selectbox(
                "11-A. 데이터 근거 분류 (실제 기록 / 유사 프로젝트 / 담당자 추정)",
                data_basis_options,
                index=default_basis_idx,
                key=f"ac_basis_{selected_preset_key}",
            )
            deliverable_ai = st.text_input(
                "2-B. [AI 활용 방식] 산출물 종류·수량·품질 기준 (차이 존재 시 원칙 2에 따라 자동 고지)",
                value=preset["deliverable_ai"],
                key=f"ac_deliv_a_{selected_preset_key}",
            )
            revision_lead_ai = st.text_input(
                "3-B. [AI 활용 방식] 수정 횟수 및 납기",
                value=preset["revision_lead_ai"],
                key=f"ac_rev_a_{selected_preset_key}",
            )
            data_basis_detail = st.text_input(
                "11-B. 데이터 세부 출처 및 가정 근거",
                value=preset["data_basis_detail"],
                key=f"ac_basis_det_{selected_preset_key}",
            )

        st.markdown("---")
        st.markdown("##### **4 & 6. 작업별 기존 시간·담당 직무·단가 vs AI 활용 후 시간(자료준비·프롬프트·선별·보정·검수 포함)·단가**")
        st.caption(
            "💡 **원칙 3·4·7 안내**: 임의의 일괄 절감률을 적용하지 않으며, 각 세부 작업의 시간과 단가로만 계산합니다. "
            "시간 또는 단가를 `0`으로 비워두면 사실처럼 꾸미지 않고 **'산출 보류'**로 판정하여 필요한 입력값을 안내합니다."
        )

        df_init_tasks = st.session_state.get("uploaded_aicost_tasks_df", pd.DataFrame(preset["tasks"]))
        edited_tasks_df = st.data_editor(
            df_init_tasks,
            num_rows="dynamic",
            use_container_width=True,
            key=f"ac_tasks_editor_{selected_preset_key}",
            column_config={
                "task_name": st.column_config.TextColumn("세부 작업명", width="medium"),
                "ai_scope": st.column_config.TextColumn("AI 적용 범위 및 방식", width="medium"),
                "cost_actor": st.column_config.SelectboxColumn(
                    "비용 주체(원칙10)", options=["내부인력", "외주공급사"], width="small"
                ),
                "trad_role": st.column_config.TextColumn("기존 담당 직무", width="medium"),
                "trad_hours": st.column_config.NumberColumn("기존 시간(h)", min_value=0.0, step=0.5, format="%.1f"),
                "trad_rate": st.column_config.NumberColumn("기존 단가(원/h)", min_value=0.0, step=1000.0, format="%d"),
                "ai_role": st.column_config.TextColumn("AI후 담당 직무(준비·검수 명시)", width="medium"),
                "ai_hours": st.column_config.NumberColumn("AI후 시간(h)", min_value=0.0, step=0.5, format="%.1f"),
                "ai_rate": st.column_config.NumberColumn("AI후 단가(원/h)", min_value=0.0, step=1000.0, format="%d"),
                "includes_prompt_qa": st.column_config.CheckboxColumn("준비·검수시간 포함(원칙4)"),
            },
        )

        st.markdown("---")
        c3, c4, c5 = st.columns(3)
        with c3:
            st.markdown("**7. AI 구독료·API 비용 및 배부 기준**")
            ai_sub_monthly = st.number_input(
                "AI 툴 월 구독료 합계 (원)",
                min_value=0.0,
                value=float(preset["ai_subscription_monthly"]),
                step=10000.0,
                key=f"ac_sub_{selected_preset_key}",
            )
            ai_alloc_pct = st.number_input(
                "본 프로젝트 배부율 (%)",
                min_value=0.0,
                max_value=100.0,
                value=float(preset["ai_allocation_pct"]),
                step=5.0,
                key=f"ac_alloc_{selected_preset_key}",
            )
            ai_api_direct = st.number_input(
                "프로젝트 전용 API·렌더링 호출 실비 (원)",
                min_value=0.0,
                value=float(preset["ai_api_direct_cost"]),
                step=5000.0,
                key=f"ac_api_{selected_preset_key}",
            )
            ai_alloc_basis = st.text_input(
                "AI 비용 배부 기준 설명",
                value=preset["ai_allocation_basis"],
                key=f"ac_alloc_b_{selected_preset_key}",
            )

        with c4:
            st.markdown("**8 & 9. 추가 검수비(원칙5) 및 직접경비(원칙6)**")
            extra_qa_cost = st.number_input(
                "8-A. 추가 검수·보정·재작업 비용 (원)",
                min_value=0.0,
                value=float(preset["extra_qa_cost"]),
                step=10000.0,
                key=f"ac_qa_c_{selected_preset_key}",
            )
            extra_qa_in_hours = st.checkbox(
                "8-B. 위 검수·보정 시간이 이미 작업시간 표에 포함됨 (체크 시 중복 합산 자동 제외 — 원칙 5)",
                value=bool(preset["extra_qa_already_in_hours"]),
                key=f"ac_qa_in_{selected_preset_key}",
            )
            direct_trad = st.number_input(
                "9-A. 기존 직접경비 (자재·제작·운송·시공비, 원)",
                min_value=0.0,
                value=float(preset["direct_expense_trad"]),
                step=100000.0,
                key=f"ac_dir_t_{selected_preset_key}",
            )
            direct_ai = st.number_input(
                "9-B. AI 활용 후 직접경비 (원)",
                min_value=0.0,
                value=float(preset["direct_expense_ai"]),
                step=100000.0,
                key=f"ac_dir_a_{selected_preset_key}",
            )
            direct_verified = st.checkbox(
                "9-C. 자재·시공 등 직접경비 변화가 실제 확인됨 (미체크 시 기존 직접경비 유지 — 원칙 6)",
                value=bool(preset["direct_expense_verified_change"]),
                key=f"ac_dir_v_{selected_preset_key}",
            )

        with c5:
            st.markdown("**10 & 시나리오. 전체 프로젝트 견적 및 범위(원칙8·10)**")
            total_proj_est = st.number_input(
                "10. 기존 전체 프로젝트 총견적 (원, 0 입력 시 전체 절감률 미계산)",
                min_value=0.0,
                value=float(preset["total_project_estimate"]),
                step=1000000.0,
                key=f"ac_tot_p_{selected_preset_key}",
            )
            vendor_reflect_pct = st.slider(
                "공급사/외주 절감분의 실제 제출 견적 감액 반영률 (%) — 원칙 10",
                min_value=0,
                max_value=100,
                value=int(preset["vendor_quote_reflection_pct"]),
                step=5,
                key=f"ac_vref_{selected_preset_key}",
            )
            uncertainty_pct = st.slider(
                "추정 불확실성 범위 (±%) — 보수·기준·낙관 시나리오 산출 (원칙 8)",
                min_value=0,
                max_value=50,
                value=int(preset["uncertainty_range_pct"]),
                step=5,
                key=f"ac_unc_{selected_preset_key}",
            )

    # 페이로드 조립 및 분석 실행
    tasks_list = edited_tasks_df.to_dict(orient="records")
    payload = {
        "work_item": work_item,
        "deliverable_trad": deliverable_trad,
        "deliverable_ai": deliverable_ai,
        "revision_lead_trad": revision_lead_trad,
        "revision_lead_ai": revision_lead_ai,
        "ai_method_summary": ai_method_summary,
        "tasks": tasks_list,
        "ai_subscription_monthly": ai_sub_monthly,
        "ai_allocation_pct": ai_alloc_pct,
        "ai_api_direct_cost": ai_api_direct,
        "ai_allocation_basis": ai_alloc_basis,
        "extra_qa_cost": extra_qa_cost,
        "extra_qa_already_in_hours": extra_qa_in_hours,
        "direct_expense_trad": direct_trad,
        "direct_expense_ai": direct_ai,
        "direct_expense_verified_change": direct_verified,
        "total_project_estimate": total_proj_est,
        "vendor_quote_reflection_pct": float(vendor_reflect_pct),
        "data_basis": data_basis,
        "data_basis_detail": data_basis_detail,
        "uncertainty_range_pct": float(uncertainty_pct),
    }

    res = analyze_ai_vs_traditional_costs(payload)

    # =========================================================================
    # [출력 A] 비교 조건 및 데이터 누락 사항
    # =========================================================================
    st.markdown("### **A. 비교 조건 및 데이터 누락 사항**")
    if res["condition_differences"]:
        diff_items_html = "".join(f"<li>{d}</li>" for d in res["condition_differences"])
        st.markdown(
            clean_html(
                f"""
                <div style="background: #FFFBEB; border: 1.5px solid #FDE68A; border-left: 5px solid #D97706; border-radius: 16px; padding: 18px 22px; margin-bottom: 16px;">
                    <div style="font-size: 15px; font-weight: 800; color: #B45309; margin-bottom: 6px;">
                        ⚠️ 비교 조건(수량·품질·수정 횟수·납기) 차이 우선 고지 (분석 원칙 2)
                    </div>
                    <ul style="margin: 0; padding-left: 18px; font-size: 14px; color: #78350F; line-height: 1.65;">
                        {diff_items_html}
                    </ul>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            clean_html(
                f"""
                <div style="background: #FFFFFF; border: 1px solid #E5E7EB; border-left: 4px solid #059669; border-radius: 16px; padding: 16px 22px; margin-bottom: 16px;">
                    <div style="font-size: 14.5px; font-weight: 700; color: #059669;">
                        ✅ 산출물 종류·수량·품질 기준 동일성 확인 완료
                    </div>
                    <div style="font-size: 13.5px; color: #667085; margin-top: 4px;">
                        • 산출물 기준: <strong style="color: #191F28;">{deliverable_trad}</strong> &nbsp;|&nbsp;
                        수정·납기: 기존({revision_lead_trad}) → AI 활용({revision_lead_ai})
                    </div>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )

    # 원칙 7: 필수값 누락 시 '산출 보류' 표시 및 필요한 입력값 제시
    if res["is_on_hold"]:
        render_state_card(
            kind="error",
            title="⏸️ 산출 보류 (필수 시간 또는 단가 정보 누락 — 분석 원칙 7)",
            message=res["hold_reason"],
            sub_hint="필요한 입력값: " + ", ".join(res["missing_fields"]),
        )
        st.markdown("### **B. 작업별 기존 시간·AI 활용 후 시간·비용 비교표 (산출 보류 항목 포함)**")
        st.dataframe(pd.DataFrame(res["analyzed_tasks"]), use_container_width=True)

        st.markdown("### **F. 광고주 보고용 요약 3문장**")
        summary_html = "<br/>".join(res["client_summary_3_sentences"])
        st.markdown(
            clean_html(
                f"""
                <div style="background: #FFFFFF; border: 1.5px solid #0066FF; border-radius: 20px; padding: 24px 28px; font-size: 15px; color: #191F28; line-height: 1.8;">
                    {summary_html}
                </div>
                """
            ),
            unsafe_allow_html=True,
        )
        return

    # =========================================================================
    # [출력 B] 작업별 기존 시간·AI 활용 후 시간·비용 비교표
    # =========================================================================
    st.markdown("### **B. 작업별 기존 시간·AI 활용 후 시간·비용 비교표**")
    st.caption("자료 준비, 프롬프트 작성, 결과 선별, 수정, 검수 시간을 모두 포함한 세부 작업 단위 비교표입니다 (분석 원칙 1·4).")
    st.dataframe(pd.DataFrame(res["analyzed_tasks"]), use_container_width=True)

    # =========================================================================
    # [출력 C] 시간 절감률 / 업무 비용 절감률 / 전체 견적 절감률 (+ 보수·기준·낙관 시나리오)
    # =========================================================================
    st.markdown("### **C. 시간 절감률 / 업무 비용 절감률 / 전체 견적 절감률**")

    t_rate = res["time_saving_rate"]
    c_rate = res["task_cost_saving_rate"]
    p_rate = res["project_cost_saving_rate"]

    time_label = "시간 증가" if res["is_time_increase"] else "시간 절감률"
    time_val_str = (
        f"+{abs(t_rate):.1f}% 증가" if (t_rate is not None and res["is_time_increase"])
        else (f"{t_rate:.1f}% 절감" if t_rate is not None else "산출 제외(분모 0)")
    )

    cost_label = "업무 비용 증가 (원칙9)" if res["is_cost_increase"] else "업무 비용 절감률"
    cost_val_str = (
        f"+{abs(c_rate):.1f}% 비용 증가" if (c_rate is not None and res["is_cost_increase"])
        else (f"{c_rate:.1f}% 절감" if c_rate is not None else "산출 제외(분모 0)")
    )

    proj_val_str = (
        f"+{abs(p_rate):.2f}% 비용 증가" if (p_rate is not None and res["is_cost_increase"])
        else (f"{p_rate:.2f}% 절감" if p_rate is not None else "미계산 (전체견적 0/누락)")
    )

    mc1, mc2, mc3, mc4 = st.columns(4)
    mc1.metric(
        "순절감액 (기존 - AI)",
        f"비용 증가 +₩{abs(res['net_cost_saving']):,.0f}" if res["is_cost_increase"] else f"₩{res['net_cost_saving']:,.0f}",
        delta=f"기존 ₩{res['trad_total_cost']:,.0f} → AI ₩{res['ai_total_cost']:,.0f}",
    )
    mc2.metric(
        f"1) {time_label}",
        time_val_str,
        delta=f"{res['trad_hours_total']:.1f}h → {res['ai_hours_total']:.1f}h ({res['net_hours_saving']:+.1f}h)",
    )
    mc3.metric(
        f"2) {cost_label}",
        cost_val_str,
        delta=f"AI 배부액 ₩{res['ai_usage_allocated']:,.0f} 반영",
    )
    mc4.metric(
        "3) 전체 견적 절감률",
        proj_val_str,
        delta=f"총견적 ₩{res['total_project_est']:,.0f} 기준" if res["total_project_est"] > 0 else "분모 0/누락으로 비율 미계산",
    )

    # 원칙 8: 보수·기준·낙관 3단계 시나리오 비교 카드
    sc = res["scenarios"]
    st.markdown(
        clean_html(
            f"""
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 16px; margin: 16px 0 28px 0;">
                <div style="background: #FFFFFF; border: 1px solid #E5E7EB; border-radius: 16px; padding: 20px 22px;">
                    <div style="font-size: 12.5px; font-weight: 800; color: #D97706; margin-bottom: 6px;">🛡️ {sc['conservative']['label']}</div>
                    <div style="font-size: 20px; font-weight: 800; color: #191F28;">
                        {'비용 증가 +₩' + format(abs(sc['conservative']['net_saving']), ',.0f') if sc['conservative']['net_saving'] < 0 else '순절감 ₩' + format(sc['conservative']['net_saving'], ',.0f')}
                    </div>
                    <div style="font-size: 13px; color: #667085; margin-top: 4px;">
                        AI 활용 총비용: ₩{sc['conservative']['ai_cost']:,.0f} ({f"{sc['conservative']['saving_rate']:.1f}%" if sc['conservative']['saving_rate'] is not None else '-'})
                    </div>
                </div>
                <div style="background: #E8F1FF; border: 1.5px solid #0066FF; border-radius: 16px; padding: 20px 22px;">
                    <div style="font-size: 12.5px; font-weight: 800; color: #0066FF; margin-bottom: 6px;">🎯 {sc['baseline']['label']}</div>
                    <div style="font-size: 20px; font-weight: 800; color: #191F28;">
                        {'비용 증가 +₩' + format(abs(sc['baseline']['net_saving']), ',.0f') if sc['baseline']['net_saving'] < 0 else '순절감 ₩' + format(sc['baseline']['net_saving'], ',.0f')}
                    </div>
                    <div style="font-size: 13px; color: #1E40AF; margin-top: 4px;">
                        AI 활용 총비용: ₩{sc['baseline']['ai_cost']:,.0f} ({f"{sc['baseline']['saving_rate']:.1f}%" if sc['baseline']['saving_rate'] is not None else '-'})
                    </div>
                </div>
                <div style="background: #FFFFFF; border: 1px solid #E5E7EB; border-radius: 16px; padding: 20px 22px;">
                    <div style="font-size: 12.5px; font-weight: 800; color: #059669; margin-bottom: 6px;">🚀 {sc['optimistic']['label']}</div>
                    <div style="font-size: 20px; font-weight: 800; color: #191F28;">
                        {'비용 증가 +₩' + format(abs(sc['optimistic']['net_saving']), ',.0f') if sc['optimistic']['net_saving'] < 0 else '순절감 ₩' + format(sc['optimistic']['net_saving'], ',.0f')}
                    </div>
                    <div style="font-size: 13px; color: #667085; margin-top: 4px;">
                        AI 활용 총비용: ₩{sc['optimistic']['ai_cost']:,.0f} ({f"{sc['optimistic']['saving_rate']:.1f}%" if sc['optimistic']['saving_rate'] is not None else '-'})
                    </div>
                </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

    # =========================================================================
    # [출력 D] 인건비 환산 효과 / 실제 지출 절감 / 견적 반영액 구분 (원칙 10)
    # =========================================================================
    st.markdown("### **D. 인건비 환산 효과 / 실제 지출 절감 / 견적 반영액 구분 (분석 원칙 10)**")
    st.markdown(
        clean_html(
            f"""
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 18px; margin-bottom: 28px;">
                <div style="background: #FFFFFF; border: 1px solid #E5E7EB; border-radius: 20px; padding: 24px 26px; box-shadow: 0 4px 16px rgba(25, 31, 40, 0.04);">
                    <div style="font-size: 13px; font-weight: 800; color: #667085; margin-bottom: 6px;">1) 내부 인건비 환산 효과</div>
                    <div style="font-size: 26px; font-weight: 900; color: #191F28; margin-bottom: 8px;">
                        ₩{res['internal_labor_saving']:,.0f}
                    </div>
                    <div style="font-size: 13.5px; color: #667085; line-height: 1.55;">
                        사내 디자이너·감독관의 투입 시간 단축을 직무 단가로 환산한 내부 리소스 절감 가치입니다 (당장 현금 지출이 줄어드는 금액과 구분).
                    </div>
                </div>
                <div style="background: #FFFFFF; border: 1px solid #E5E7EB; border-radius: 20px; padding: 24px 26px; box-shadow: 0 4px 16px rgba(25, 31, 40, 0.04);">
                    <div style="font-size: 13px; font-weight: 800; color: #0066FF; margin-bottom: 6px;">2) 실제 지출 절감액 (Net Cash Saving)</div>
                    <div style="font-size: 26px; font-weight: 900; color: #0066FF; margin-bottom: 8px;">
                        ₩{res['actual_cash_outflow_saving']:,.0f}
                    </div>
                    <div style="font-size: 13.5px; color: #667085; line-height: 1.55;">
                        외주 공급사 용역비 절감(₩{res['external_vendor_labor_saving']:,.0f}) 및 직접경비 절감에서 실제 지출되는 AI 배부액(₩{res['ai_usage_allocated']:,.0f})과 추가 검수비를 차감한 순 현금 절감액입니다.
                    </div>
                </div>
                <div style="background: #FFFFFF; border: 1px solid #E5E7EB; border-radius: 20px; padding: 24px 26px; box-shadow: 0 4px 16px rgba(25, 31, 40, 0.04);">
                    <div style="font-size: 13px; font-weight: 800; color: #059669; margin-bottom: 6px;">3) 공급사/광고주 견적 반영액</div>
                    <div style="font-size: 26px; font-weight: 900; color: #059669; margin-bottom: 8px;">
                        ₩{res['vendor_quote_reflection_amount']:,.0f}
                    </div>
                    <div style="font-size: 13.5px; color: #667085; line-height: 1.55;">
                        외주 공급사 및 직접비 절감분 중 협의를 통해 실제 제출 견적서 단가 감액으로 반영 가능한 금액(반영률 {res['vendor_reflect_pct']:.0f}% 기준)입니다.
                    </div>
                </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

    # =========================================================================
    # [출력 E] 실측·추정 여부와 계산 근거
    # =========================================================================
    st.markdown("### **E. 실측·추정 여부와 계산 근거**")
    st.markdown(
        clean_html(
            f"""
            <div style="background: #FFFFFF; border: 1px solid #E5E7EB; border-radius: 20px; padding: 24px 28px; margin-bottom: 28px; box-shadow: 0 4px 16px rgba(25, 31, 40, 0.04);">
                <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 16px; font-size: 14px; color: #191F28; line-height: 1.7;">
                    <div>
                        <strong style="color: #0066FF;">• 데이터 근거 분류:</strong> <span class="mc-pill-chip mc-chip-blue">{res['data_basis']}</span><br/>
                        <span style="color: #667085;">{res.get('data_basis_detail', '-')}</span>
                    </div>
                    <div>
                        <strong style="color: #0066FF;">• 계산 공식 검증:</strong><br/>
                        <span style="color: #667085;">
                            기존 비용(₩{res['trad_total_cost']:,.0f}) = 기존 인건비(₩{res['trad_labor_total']:,.0f}) + 직접경비(₩{res['direct_trad']:,.0f})<br/>
                            AI 비용(₩{res['ai_total_cost']:,.0f}) = AI후 인건비(₩{res['ai_labor_total']:,.0f}) + AI배부액(₩{res['ai_usage_allocated']:,.0f}) + 추가검수(₩{res['effective_extra_qa']:,.0f}) + 직접경비(₩{res['effective_direct_ai']:,.0f})
                        </span>
                    </div>
                </div>
                <div style="border-top: 1px solid #F2F4F7; margin-top: 14px; padding-top: 14px; font-size: 13.5px; color: #667085; line-height: 1.65;">
                    • <strong>AI 비용 배부 산식:</strong> {res.get('ai_allocation_basis', '-')}<br/>
                    • <strong>중복 합산 방지 (원칙 5):</strong> {res.get('qa_dedup_message', '-')}<br/>
                    • <strong>직접경비 조정 검증 (원칙 6):</strong> {res.get('direct_expense_message', '-')}
                </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

    # =========================================================================
    # [출력 F] 광고주 보고용 요약 3문장
    # =========================================================================
    st.markdown("### **F. 광고주 보고용 요약 3문장**")
    s_html = "<br/><br/>".join(res["client_summary_3_sentences"])
    st.markdown(
        clean_html(
            f"""
            <div style="background: #E8F1FF; border: 1.5px solid #0066FF; border-radius: 20px; padding: 26px 30px; margin-bottom: 20px; font-size: 15.5px; font-weight: 600; color: #191F28; line-height: 1.75;">
                {s_html}
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

    md_report = export_ai_cost_report_markdown(payload, res)
    st.download_button(
        "📥 전시·BTL AI 활용 작업시간·비용 비교 분석서(A~F 전체) 마크다운 다운로드",
        data=md_report.encode("utf-8"),
        file_name=f"AI비용비교분석서_{work_item[:15].replace(' ', '_')}.md",
        mime="text/markdown",
        type="primary",
        use_container_width=True,
    )
