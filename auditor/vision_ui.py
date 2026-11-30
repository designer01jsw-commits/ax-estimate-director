# -*- coding: utf-8 -*-
"""
AI 비전 예상 견적 산출기 Streamlit UI 컴포넌트 (vision_ui.py)
'검토할 견적서 올리기' 페이지와 100% 동일한 시각적 위계·레이아웃:
1) 최상단 대형 파란색 히어로 박스 ([📷 견적 산출할 이미지 올리기])
2) 하단 화이트 업로드 & 1초 샘플 이미지 불러오기 카드 + 현재 기준 이미지 요약 바 + 옵션 조정 익스팬더
3) 3대 핵심 비교·산출 카드 (① AI 예상 견적서 & 사양별 비교 / ② 기존 실물 키트 정산 견적과 비교 / ③ 공공기관 기준으로 적정성 비교)
"""

from pathlib import Path
from typing import Any, Dict, List
import pandas as pd
import streamlit as st

from auditor.learning_engine import load_learned_cases
from auditor.vision_estimator import (
    SAMPLE_PRESETS,
    analyze_image_features,
    convert_vision_estimate_to_auditor_items,
    estimate_costs_from_vision,
    export_estimate_to_excel_bytes,
    load_preset_image_bytes,
)
from auditor.diagnostics import (
    diagnose_estimate_item,
    normalize_baseline,
)
from auditor.mogam_theme import (
    clean_html,
    navigate_to_feature,
    render_page_section_header,
)

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
IMAGES_DIR = DATA_DIR / "learned_images"

PRESET_OPTIONS: Dict[str, str] = {
    "M02_CXP": "📱 [S26 미라클] 퍼포먼스 비교 체험 키트 (CXP - 43인치 디스플레이 & CNC)",
    "KES_2025": "🏆 [300평 메가 엑스포] 2025 KES 한국전자전 코엑스 메인관 (공인실적 ₩572,898,438)",
    "GALAXY_POPUP": "🏢 [전시 부스] 갤럭시 스튜디오 홍대점 팝업스토어 (MDF 목공/가벽)",
    "WIS_2026": "🏆 [200평 초대형 전시] 2026 WIS 월드IT쇼 전시관 제작 (공인실적 ₩359,989,875)",
    "GALAXY_AUG": "🏆 [100평 복합 팝업] 2026 8월 갤럭시 스튜디오 멀티 베뉴 (공인실적 ₩231,000,000)",
    "M03_200MP": "📸 [S26 미라클] 2억화소 암실 체험 키트 (조도센서 & 암실 하우징)",
    "M04_STUDIO": "🖨️ [S26 미라클] 크리에이티브 스튜디오 & 포토 프린터 키트",
    "M01_SPATIAL": "🌐 [S26 미라클] 스페이셜 사이니지 (AI 공간 센싱 인터랙티브)",
    "M12_STEADY": "🔄 [S26 미라클] 수평 고정 슈퍼스테디 키트 v1 (2축 서보 턴테이블)",
    "F03_FLIP": "🪵 [폴더블] B8 교자상 플립샷 키트 (한국 전통 맞춤 목공)",
    "F04_MIRROR": "🪞 [폴더블] B8 경대 미러뷰 키트 (매직미러 & LED 링라이팅)",
    "F01_MONUMENT": "🏛️ [폴더블] H8 모뉴먼트 대형 구조물 키트 (갈바 프레임)",
    "KBO_BASEBALL": "🏟️ [대형 행사] 프로야구 KBO 올스타 베뉴 체험존 부스 (야외 트러스)",
    "DS_CAMPUS": "🛍️ [상설 쇼케이스] 삼성 사업장 상설 쇼케이스 & 체험 테이블",
    "S26_KIT": "💡 [원형개발 데모] S26 Miracle 턴테이블 회전 키트 (3D안)",
}


def _compute_and_store_vision_estimate(
    image_bytes: bytes,
    image_label: str,
    preset_key: str | None,
    project_type: str,
    scale: str,
    tier: str,
    options: Dict[str, bool],
    hints: str,
) -> Dict[str, Any]:
    features = analyze_image_features(image_bytes, hints=hints)
    est_result = estimate_costs_from_vision(
        features=features,
        project_type=project_type,
        scale=scale,
        tier=tier,
        options=options,
        hints=hints,
        preset_key=preset_key,
    )
    st.session_state["last_vision_estimate"] = est_result
    st.session_state["last_vision_features"] = features
    st.session_state["active_vision_image_bytes"] = image_bytes
    st.session_state["active_vision_image_label"] = image_label
    st.session_state["active_vision_preset_key"] = preset_key
    return est_result


def render_vision_estimator_ui(currency: str = "KRW", default_view: str = "estimator") -> None:
    """
    '검토할 견적서 올리기' 페이지와 동일한 디자인 레이아웃으로 구성된
    [📷 이미지로 견적받기 (견적 산출할 이미지 올리기)] 메인 화면.
    """
    st.session_state.pop("v_img_mode_trigger_upload", None)
    st.session_state.pop("v_img_mode_ trigger_upload", None)

    if default_view == "library" and "vis_p3_compare_mode" not in st.session_state:
        st.session_state["vis_p3_compare_mode"] = "BENCHMARK_COMPARE"

    # ==========================================================================
    # 1. 최상단 대형 파란색 히어로 박스: [📷 견적 산출할 이미지 올리기]
    #    ('검토할 견적서 올리기' 페이지의 파란색 히어로 박스와 100% 동일한 구조·크기·스타일)
    # ==========================================================================
    st.markdown(
        clean_html(
            """
            <div class="ax-p2-upload-hero">
                <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; margin-bottom: 14px;">
                    <span class="ax-p2-white-badge" style="display: inline-flex; align-items: center; height: 32px; background: #FFFFFF; color: #191F28; font-size: 13px; font-weight: 900; padding: 0 16px; border-radius: 999px;">
                        MAIN STEP 02 · 내 이미지 업로드
                    </span>
                    <span style="display: inline-flex; align-items: center; height: 32px; background: rgba(255, 255, 255, 0.2); color: #FFFFFF; border: 1px solid rgba(255, 255, 255, 0.35); font-size: 12.5px; font-weight: 800; padding: 0 14px; border-radius: 999px;">
                        PNG · JPG · WEBP 비전 AI 자동 인식
                    </span>
                </div>
                <div style="font-size: clamp(30px, 3.4vw, 40px); font-weight: 900; color: #FFFFFF; letter-spacing: -0.03em; line-height: 1.2; margin-bottom: 10px;">
                    📷 견적 산출할 이미지 올리기
                </div>
                <div style="font-size: 16px; color: #FFFFFF; font-weight: 600; line-height: 1.6; max-width: 880px;">
                    전시 부스 3D 투시도 · 현장 사진 · 키트 이미지를 아래에 업로드하세요. 업로드된 내 이미지를 기준으로 ① AI 예상 견적서 &amp; 사양별 비교, ② 기존 실물 키트 정산 견적과 비교, ③ 공공기관 기준으로 적정성 비교를 한 화면에서 즉시 실행합니다.
                </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

    # 초기 기본 프리셋 보장
    if "active_vision_preset_key" not in st.session_state and "active_vision_image_bytes" not in st.session_state:
        init_key = st.session_state.get("selected_library_preset", "M02_CXP")
        if init_key not in PRESET_OPTIONS:
            init_key = "M02_CXP"
        init_info = SAMPLE_PRESETS.get(init_key, SAMPLE_PRESETS["M02_CXP"])
        init_bytes = load_preset_image_bytes(init_key)
        _compute_and_store_vision_estimate(
            image_bytes=init_bytes,
            image_label=f"{init_info.get('name', init_key)} (실물 키트 프리셋)",
            preset_key=init_key,
            project_type=init_info.get("project_type", "스마트 체험 키트 / 원형 개발"),
            scale=init_info.get("scale", "소형 (1~3평 / 단일 키트 1~2대)"),
            tier=init_info.get("tier", "고급형 (Premium - 2색 도장/2축 서보/사이니지)"),
            options={"야간할증_포함": False, "예비버퍼_추가": True, "SW개발_포함": True, "무선시건_포함": True},
            hints=init_info.get("hints", ""),
        )

    # ==========================================================================
    # 2. 화이트 업로드 & 1초 샘플 이미지 불러오기 컨테이너
    #    ('검토할 견적서 올리기' 페이지의 파일 업로드 컨테이너와 1:1 대칭 구조)
    # ==========================================================================
    with st.container(border=True):
        col_up, col_sample = st.columns([1.65, 1.15], gap="large", vertical_alignment="top")

        with col_up:
            st.markdown("#### **📂 내 컴퓨터에서 견적 산출할 이미지 파일 올리기**")
            uploaded_file = st.file_uploader(
                "전시 부스·3D 투시도·키트 이미지 파일을 드래그하거나 선택하세요 (PNG, JPG, WEBP)",
                type=["png", "jpg", "jpeg", "webp"],
                key="v_file_uploader",
            )
            if uploaded_file is not None:
                v_sig = f"vis_up_{uploaded_file.name}_{uploaded_file.size}"
                if st.session_state.get("_vis_analyzed_sig") != v_sig:
                    with st.spinner(f"⏳ '{uploaded_file.name}' 이미지의 공간·자재 사양을 비전 AI로 분석하고 있습니다..."):
                        u_bytes = uploaded_file.getvalue()
                        st.session_state["home_uploaded_vision_bytes"] = u_bytes
                        st.session_state["home_uploaded_vision_name"] = uploaded_file.name
                        _compute_and_store_vision_estimate(
                            image_bytes=u_bytes,
                            image_label=uploaded_file.name,
                            preset_key=None,
                            project_type=st.session_state.get("v_sel_type", "팝업스토어 / 전시 부스"),
                            scale=st.session_state.get("v_sel_scale", "중형 (5~15평 / 키트 3~5대)"),
                            tier=st.session_state.get("v_sel_tier", "고급형 (Premium - 2색 도장/2축 서보/사이니지)"),
                            options={
                                "야간할증_포함": st.session_state.get("v_opt_night", False),
                                "예비버퍼_추가": st.session_state.get("v_opt_buffer", True),
                                "SW개발_포함": st.session_state.get("v_opt_sw", True),
                                "무선시건_포함": st.session_state.get("v_opt_security", True),
                            },
                            hints=st.session_state.get("v_input_hints", ""),
                        )
                        st.session_state["_vis_analyzed_sig"] = v_sig
                    st.success(f"✅ '{uploaded_file.name}' 이미지 인식 및 예상 견적 산출 완료! 아래 3가지 비교 탭에서 결과를 확인하세요.")

        with col_sample:
            st.markdown("#### **⚡ 샘플 실물 이미지로 1초 만에 불러오기**")
            quick_samples = [
                ("M02_CXP", "📱 S26 미라클 퍼포먼스 체험 키트 (43인치 & CNC)"),
                ("KES_2025", "🏆 2025 KES 한국전자전 코엑스 메인관 (300평 전시)"),
                ("GALAXY_POPUP", "🏢 갤럭시 스튜디오 홍대점 팝업스토어 전시 부스"),
            ]
            for q_i, (q_key, q_title) in enumerate(quick_samples):
                if st.button(q_title, use_container_width=True, key=f"vis_quick_sample_btn_{q_i}"):
                    q_info = SAMPLE_PRESETS.get(q_key, SAMPLE_PRESETS["M02_CXP"])
                    q_bytes = load_preset_image_bytes(q_key)
                    st.session_state["v_preset_sel"] = q_key
                    _compute_and_store_vision_estimate(
                        image_bytes=q_bytes,
                        image_label=f"{q_info.get('name', q_key)} ({q_key})",
                        preset_key=q_key,
                        project_type=q_info.get("project_type", "스마트 체험 키트 / 원형 개발"),
                        scale=q_info.get("scale", "소형 (1~3평 / 단일 키트 1~2대)"),
                        tier=q_info.get("tier", "고급형 (Premium - 2색 도장/2축 서보/사이니지)"),
                        options={"야간할증_포함": False, "예비버퍼_추가": True, "SW개발_포함": True, "무선시건_포함": True},
                        hints=q_info.get("hints", ""),
                    )
                    st.rerun()

        est_result = st.session_state.get("last_vision_estimate")
        features = st.session_state.get("last_vision_features", {})
        active_img_bytes = st.session_state.get("active_vision_image_bytes")
        active_img_label = st.session_state.get("active_vision_image_label", "S26 미라클 퍼포먼스 키트")
        active_preset_key = st.session_state.get("active_vision_preset_key", "M02_CXP")

        if not est_result:
            return

        summary = est_result["summary"]
        items = est_result["items"]

        # 현재 기준 이미지 요약 바 ('검토할 견적서 올리기'의 '✅ 현재 기준 내 견적서' 바와 100% 동일한 디자인)
        st.markdown(
            clean_html(
                f"""
                <div style="background: #F8FAFC; border: 1.5px solid #CBD5E1; border-radius: 16px; padding: 14px 20px; margin-top: 8px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px;">
                    <div style="display: flex; align-items: center; gap: 10px; flex-wrap: wrap;">
                        <span style="background: #065F46; color: #FFFFFF; font-size: 12px; font-weight: 800; padding: 4px 12px; border-radius: 999px;">✅ 현재 기준 내 이미지</span>
                        <span style="font-size: 15px; font-weight: 900; color: #191F28;">{active_img_label}</span>
                        <span style="font-size: 13.5px; font-weight: 700; color: #191F28;">({features.get('detected_type', '전시/키트')} · 총 {len(items)}개 산출 공정 · {summary.get('total_md', 0)} M/D)</span>
                    </div>
                    <div style="font-size: 15px; font-weight: 900; color: #191F28;">
                        AI 예상 공급가액 ₩{summary.get('total_cost', 0):,.0f} <span style="font-size: 13px; font-weight: 700; color: #4E5968;">(VAT 포함 ₩{round(summary.get('total_cost', 0) * 1.1):,.0f})</span>
                    </div>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )

        # 15종 전체 실물 키트·전시관 프리셋 선택 드롭다운 ('내 견적서 분석 시트 선택'과 동일한 위치·스타일)
        curr_p_key = active_preset_key if active_preset_key in PRESET_OPTIONS else "M02_CXP"
        p_keys = list(PRESET_OPTIONS.keys())
        chosen_p_key = st.selectbox(
            "🖼️ 실물 제작 키트 및 대형 전시관 백데이터 프리셋 변경 (선택 즉시 해당 이미지로 예상 견적 재산출)",
            p_keys,
            index=p_keys.index(curr_p_key),
            format_func=lambda k: PRESET_OPTIONS[k],
            key="v_preset_sel",
        )
        if chosen_p_key != active_preset_key and uploaded_file is None:
            p_info = SAMPLE_PRESETS.get(chosen_p_key, SAMPLE_PRESETS["M02_CXP"])
            p_bytes = load_preset_image_bytes(chosen_p_key)
            _compute_and_store_vision_estimate(
                image_bytes=p_bytes,
                image_label=f"{p_info.get('name', chosen_p_key)} ({chosen_p_key})",
                preset_key=chosen_p_key,
                project_type=p_info.get("project_type", "스마트 체험 키트 / 원형 개발"),
                scale=p_info.get("scale", "소형 (1~3평 / 단일 키트 1~2대)"),
                tier=p_info.get("tier", "고급형 (Premium - 2색 도장/2축 서보/사이니지)"),
                options={"야간할증_포함": False, "예비버퍼_추가": True, "SW개발_포함": True, "무선시건_포함": True},
                hints=p_info.get("hints", ""),
            )
            st.rerun()

        # 이미지 미리보기 및 공간 규모·사양 등급 직접 조정 익스팬더 ('업로드된 내 견적서 세부 항목 확인 및 직접 수정'과 동일한 위치·스타일)
        with st.expander("✏️ 업로드된 이미지 미리보기 및 규모·사양·할증 조건 직접 조정 (클릭 시 열기)", expanded=False):
            p_info_curr = SAMPLE_PRESETS.get(curr_p_key, SAMPLE_PRESETS["M02_CXP"])
            default_type = p_info_curr.get("project_type", "스마트 체험 키트 / 원형 개발")
            default_scale = p_info_curr.get("scale", "소형 (1~3평 / 단일 키트 1~2대)")
            default_tier = p_info_curr.get("tier", "고급형 (Premium - 2색 도장/2축 서보/사이니지)")
            default_hints = p_info_curr.get("hints", "")

            ex_c1, ex_c2 = st.columns([1.05, 1.45], gap="large")
            with ex_c1:
                if active_img_bytes:
                    st.image(active_img_bytes, caption=f"현재 분석 이미지: {active_img_label}", use_container_width=True)
            with ex_c2:
                type_list = [
                    "스마트 체험 키트 / 원형 개발",
                    "디지털 사이니지",
                    "팝업스토어 / 전시 부스",
                    "상설 쇼케이스 / 체험 테이블",
                    "대형 행사 / 베뉴 전시",
                ]
                sel_type = st.selectbox(
                    "프로젝트 유형",
                    type_list,
                    index=type_list.index(default_type) if default_type in type_list else 0,
                    key="v_sel_type",
                )
                scale_list = [
                    "소형 (1~3평 / 단일 키트 1~2대)",
                    "중형 (5~15평 / 키트 3~5대)",
                    "대형 (20평 이상 / 다중 키트 8대 이상)",
                    "대형 전시 (50~100평 / 메인 부스·단독관)",
                    "초대형 메가 전시 (200평 이상 / WIS급 코엑스 베뉴)",
                    "초대형 엑스포 전시 (300평 이상 / KES급 메가 전시관)",
                ]
                sel_scale = st.selectbox(
                    "규모 및 수량 설정",
                    scale_list,
                    index=scale_list.index(default_scale) if default_scale in scale_list else 0,
                    key="v_sel_scale",
                )
                tier_list = [
                    "고급형 (Premium - 2색 도장/2축 서보/사이니지)",
                    "표준형 (Standard)",
                    "실속형 (Budget - 솔루션 재활용)",
                ]
                sel_tier = st.selectbox(
                    "사양 등급",
                    tier_list,
                    index=tier_list.index(default_tier) if default_tier in tier_list else 0,
                    key="v_sel_tier",
                )
                c_op1, c_op2 = st.columns(2)
                opt_night = c_op1.checkbox("🌙 야간/휴일 설치 할증 (50%)", value=False, key="v_opt_night")
                opt_buffer = c_op2.checkbox("📦 예비 버퍼(Buffer) 1대 포함", value=True, key="v_opt_buffer")
                c_op3, c_op4 = st.columns(2)
                opt_sw = c_op3.checkbox("💻 전용 인터랙티브 SW 개발", value=True, key="v_opt_sw")
                opt_security = c_op4.checkbox("🔒 도난방지 무선 시건장치", value=True, key="v_opt_security")
                input_hints = st.text_input(
                    "추가 시각적 힌트 / 자재 특이사항",
                    value=default_hints,
                    key="v_input_hints",
                )
                if st.button("🔍 변경한 사양·옵션으로 AI 예상 견적서 재산출", type="primary", use_container_width=True, key="v_btn_run"):
                    if active_img_bytes:
                        _compute_and_store_vision_estimate(
                            image_bytes=active_img_bytes,
                            image_label=active_img_label,
                            preset_key=active_preset_key,
                            project_type=sel_type,
                            scale=sel_scale,
                            tier=sel_tier,
                            options={
                                "야간할증_포함": opt_night,
                                "예비버퍼_추가": opt_buffer,
                                "SW개발_포함": opt_sw,
                                "무선시건_포함": opt_security,
                            },
                            hints=input_hints,
                        )
                        st.success("✅ 변경된 사양 조건으로 AI 예상 견적서가 갱신되었습니다.")
                        st.rerun()

    st.markdown("<div style='height: 18px;'></div>", unsafe_allow_html=True)

    # ==========================================================================
    # 3. 내 이미지 기준 — 3대 핵심 비교·산출 기능 선택 ('검토할 견적서 올리기'와 100% 동일한 3열 카드)
    #    ① AI 예상 견적서 & 사양별 비교 / ② 기존 실물 키트 정산 견적과 비교 / ③ 공공기관 기준으로 적정성 비교
    # ==========================================================================
    if "vis_p3_compare_mode" not in st.session_state:
        st.session_state["vis_p3_compare_mode"] = "ESTIMATE_DETAIL"
    active_v_mode = st.session_state["vis_p3_compare_mode"]

    st.markdown(
        clean_html(
            """
            <div style="margin: 4px 0 16px 0;">
                <div style="font-size: 24px; font-weight: 900; color: #191F28; letter-spacing: -0.025em;">
                    ⚖️ 내 이미지 기준 — 3대 핵심 견적 산출 및 비교 기능 선택
                </div>
                <div style="font-size: 14.5px; font-weight: 600; color: #191F28; margin-top: 4px;">
                    위에서 업로드한 내 이미지를 기준으로 원하시는 견적 산출·비교 방식을 클릭하면 아래에 상세 결과가 표시됩니다.
                </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

    vc1, vc2, vc3 = st.columns(3, gap="medium", vertical_alignment="top")

    with vc1:
        st.markdown(
            clean_html(
                """
                <div class="ax-p2-compare-card ax-p2-card-blue" data-nav-btn="1. AI 예상 견적서 및 사양별 비교">
                    <div>
                        <div style="display: flex; justify-content: space-between; align-items: center; height: 38px; margin-bottom: 12px;">
                            <span class="ax-p2-pill-white" style="display: inline-flex; align-items: center; height: 28px; background: #FFFFFF; color: #191F28; font-size: 12px; font-weight: 900; padding: 0 12px; border-radius: 999px;">
                                MAIN VISION 01
                            </span>
                            <span style="font-size: 24px;">📊</span>
                        </div>
                        <div style="font-size: 21px; font-weight: 900; color: #FFFFFF; letter-spacing: -0.02em; margin-bottom: 8px; line-height: 1.25;">
                            AI 예상 견적서 &amp; 사양 비교 &gt;
                        </div>
                        <div style="font-size: 13.5px; color: #FFFFFF; line-height: 1.55; height: 64px; overflow: hidden;">
                            이미지에서 인식한 구조·자재·디스플레이 사양을 기반으로 세부 공종별 예상 견적서와 3대 사양 시나리오를 산출합니다.
                        </div>
                    </div>
                    <div style="padding-top: 10px; border-top: 1px solid rgba(255,255,255,0.25); display: flex; justify-content: space-between; align-items: center;">
                        <span style="font-size: 12px; font-weight: 800; color: #FFFFFF;">공종별 예상내역 · XLSX 다운로드</span>
                        <span class="ax-p2-pill-white" style="display: inline-flex; align-items: center; height: 26px; background: #FFFFFF; color: #191F28; font-size: 11.5px; font-weight: 900; padding: 0 10px; border-radius: 999px;">견적 보기 →</span>
                    </div>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )
        if st.button(
            "📊 1. AI 예상 견적서 및 사양별 비교",
            type="primary" if active_v_mode == "ESTIMATE_DETAIL" else "secondary",
            use_container_width=True,
            key="vis_p3_btn_mode_1",
        ):
            st.session_state["vis_p3_compare_mode"] = "ESTIMATE_DETAIL"
            st.rerun()

    with vc2:
        st.markdown(
            clean_html(
                """
                <div class="ax-p2-compare-card ax-p2-card-lavender" data-nav-btn="2. 기존 실물 키트 정산 견적과 비교">
                    <div>
                        <div style="display: flex; justify-content: space-between; align-items: center; height: 38px; margin-bottom: 12px;">
                            <span class="ax-p2-pill-dark" style="display: inline-flex; align-items: center; height: 28px; background: #4C1D95; color: #FFFFFF; font-size: 12px; font-weight: 800; padding: 0 12px; border-radius: 999px;">
                                MAIN VISION 02
                            </span>
                            <span style="font-size: 24px;">🏆</span>
                        </div>
                        <div style="font-size: 21px; font-weight: 900; color: #191F28; letter-spacing: -0.02em; margin-bottom: 8px; line-height: 1.25;">
                            기존 실물 키트 견적과 비교 &gt;
                        </div>
                        <div style="font-size: 13.5px; color: #191F28; font-weight: 600; line-height: 1.55; height: 64px; overflow: hidden;">
                            제일기획에서 실제 제작·정산 완료된 44종 실물 키트 및 대형 전시관 백데이터(Ground-Truth)와 1:1로 비교합니다.
                        </div>
                    </div>
                    <div style="padding-top: 10px; border-top: 1px solid #C4B5FD; display: flex; justify-content: space-between; align-items: center;">
                        <span style="font-size: 12px; font-weight: 800; color: #191F28;">44종 실물 키트 정산 DB 대조</span>
                        <span class="ax-p2-pill-dark" style="display: inline-flex; align-items: center; height: 26px; background: #4C1D95; color: #FFFFFF; font-size: 11.5px; font-weight: 800; padding: 0 10px; border-radius: 999px;">비교 보기 →</span>
                    </div>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )
        if st.button(
            "🏆 2. 기존 실물 키트 정산 견적과 비교",
            type="primary" if active_v_mode == "BENCHMARK_COMPARE" else "secondary",
            use_container_width=True,
            key="vis_p3_btn_mode_2",
        ):
            st.session_state["vis_p3_compare_mode"] = "BENCHMARK_COMPARE"
            st.rerun()

    with vc3:
        st.markdown(
            clean_html(
                """
                <div class="ax-p2-compare-card ax-p2-card-white" data-nav-btn="3. 공공기관 기준으로 비교">
                    <div>
                        <div style="display: flex; justify-content: space-between; align-items: center; height: 38px; margin-bottom: 12px;">
                            <span class="ax-p2-pill-charcoal" style="display: inline-flex; align-items: center; height: 28px; background: #191F28; color: #FFFFFF; font-size: 12px; font-weight: 800; padding: 0 12px; border-radius: 999px;">
                                MAIN VISION 03
                            </span>
                            <span style="font-size: 24px;">🏛️</span>
                        </div>
                        <div style="font-size: 21px; font-weight: 900; color: #191F28; letter-spacing: -0.02em; margin-bottom: 8px; line-height: 1.25;">
                            공공기관 기준으로 비교 &gt;
                        </div>
                        <div style="font-size: 13.5px; color: #191F28; font-weight: 600; line-height: 1.55; height: 64px; overflow: hidden;">
                            산출된 예상 견적 항목들을 조달청 · 중소기업중앙회 · KIDP · KOSA · KENCA 등 6대 공공기관 단가 기준으로 검증합니다.
                        </div>
                    </div>
                    <div style="padding-top: 10px; border-top: 1px solid #E5E7EB; display: flex; justify-content: space-between; align-items: center;">
                        <span style="font-size: 12px; font-weight: 800; color: #191F28;">6대 공공기관 표준단가 적정성 검증</span>
                        <span class="ax-p2-pill-charcoal" style="display: inline-flex; align-items: center; height: 26px; background: #191F28; color: #FFFFFF; font-size: 11.5px; font-weight: 800; padding: 0 10px; border-radius: 999px;">비교 보기 →</span>
                    </div>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )
        if st.button(
            "🏛️ 3. 공공기관 기준으로 비교",
            type="primary" if active_v_mode == "PUBLIC_COMPARE" else "secondary",
            use_container_width=True,
            key="vis_p3_btn_mode_3",
        ):
            st.session_state["vis_p3_compare_mode"] = "PUBLIC_COMPARE"
            st.rerun()

    st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)

    # ==========================================================================
    # 4. 선택된 비전 산출·비교 기능의 상세 결과 워크스페이스
    # ==========================================================================
    with st.container(border=True):
        # ----------------------------------------------------------------------
        # [모드 1] 📊 AI 예상 견적서 & 사양별 비교
        # ----------------------------------------------------------------------
        if active_v_mode == "ESTIMATE_DETAIL":
            st.markdown("### **📊 1. 비전 AI 예상 견적서 및 3대 사양 시나리오 비교**")
            st.caption("업로드한 이미지에서 자동 인식한 공간·구조·자재·디스플레이 사양을 기반으로 산출된 세부 공종별 예상 견적서입니다.")

            m1, m2, m3, m4 = st.columns(4)
            m1.metric("총 예상 견적 합계 (VAT 별도)", f"₩{summary['total_cost']:,d}", f"총 {len(items)}개 산출 공정")
            m2.metric("직접인건비 (기획/SW/시공)", f"₩{summary['direct_labor_cost']:,d}", f"총 {summary['total_md']} M/D")
            m3.metric("직접재료비 및 기구제작", f"₩{summary['direct_material_cost']:,d}", ", ".join(features.get("detected_materials", [])[:2]) or "스틸·목재")
            m4.metric("법정 제경비 및 기술료", f"₩{summary['indirect_cost']:,d}", "KENCA 공식 준수")

            st.markdown("##### **🎯 사양 등급별 3대 예상 견적 시나리오 비교**")
            sc = summary["scenario_comparison"]
            sc_c1, sc_c2, sc_c3 = st.columns(3)
            sc_c1.info(f"🟢 **실속형 (Budget):** ₩{sc['budget']:,d} (솔루션 재활용·표준 마감)")
            sc_c2.success(f"🔵 **표준형 (Standard):** ₩{sc['standard']:,d} (정부 고시 단가 준용)")
            sc_c3.warning(f"🟣 **고급형 (Premium):** ₩{sc['premium']:,d} (2색 도장·구동부·고급 사이니지)")

            df_display = [
                {
                    "공종 구분": it["구분"],
                    "항목명": it["항목명"],
                    "규격 및 사양": it["규격사양"],
                    "수량": f"{it['수량']:.1f}" if isinstance(it["수량"], float) else it["수량"],
                    "단위": it["단위"],
                    "예상 단가(원)": f"₩{it['단가']:,d}",
                    "예상 금액(원)": f"₩{it['금액']:,d}",
                    "공공 산출근거": it.get("공공기준_근거", ""),
                    "비고": it.get("비고", ""),
                }
                for it in items
            ]
            st.dataframe(pd.DataFrame(df_display), use_container_width=True, hide_index=True)

            xlsx_bytes = export_estimate_to_excel_bytes(est_result, f"AI비전_{active_img_label}")
            st.download_button(
                "📥 제일기획 표준 서식 AI 예상 견적서 (.xlsx) 다운로드",
                data=xlsx_bytes,
                file_name=f"AI비전_예상견적서_{active_img_label}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                type="primary",
                use_container_width=True,
                key="btn_vis_dl_xlsx_mode1",
            )

        # ----------------------------------------------------------------------
        # [모드 2] 🏆 기존 실물 키트 정산 견적과 비교 (44종 실적 백데이터 대조)
        # ----------------------------------------------------------------------
        elif active_v_mode == "BENCHMARK_COMPARE":
            st.markdown("### **🏆 2. 기존 실물 키트 및 전시관 정산 견적과 1:1 비교 (44종 실적 DB)**")
            st.caption("내 이미지의 AI 예상 견적서를 제일기획에서 실제 제작·정산 완료된 44종 실물 키트 및 대형 전시관 확정 정산 백데이터(Ground-Truth)와 비교합니다.")

            gt = est_result.get("ground_truth")
            if gt and gt.get("matched"):
                st.success(
                    f"🎯 **가장 유사한 실물 정산 실적 매칭 완료:** **[{gt['kit_id']}] {gt['name']}** "
                    f"(사양 유사도 **{gt.get('similarity_score', 95.0)}%**)"
                )
                gt_c1, gt_c2, gt_c3, gt_c4 = st.columns(4)
                gt_c1.metric(
                    "내 이미지 AI 예상 총액",
                    f"₩{summary['total_cost']:,d}",
                    f"투입 공수 {summary['total_md']} M/D",
                )
                gt_c2.metric(
                    "기존 실물 정산 확정 총액",
                    f"₩{gt['settled_amount']:,d}",
                    f"차이 {((summary['total_cost'] - gt['settled_amount']) / gt['settled_amount'] * 100):+.1f}%",
                )
                gt_c3.metric(
                    "실물 원형개발비 / 1개소 제작비",
                    f"₩{gt.get('prototype_cost', 0):,d}",
                    f"1개소 제작 ₩{gt.get('unit_fabrication_cost', 0):,d}",
                )
                gt_c4.metric(
                    "실물 확정 투입 공수",
                    f"{gt.get('labor_md', 0)} M/D",
                    f"AI 추정: {summary['total_md']} M/D",
                )

                if gt.get("image_file"):
                    img_file_path = IMAGES_DIR / gt["image_file"]
                    if img_file_path.exists():
                        with st.expander(f"🔎 매칭된 실물 키트 사진 및 확정 사양 상세 보기: [{gt['kit_id']}] {gt['name']}", expanded=True):
                            ic1, ic2 = st.columns([1.0, 1.6])
                            with ic1:
                                st.image(str(img_file_path), caption=f"실물 제작 사진 ({gt['kit_id']})", use_container_width=True)
                            with ic2:
                                st.markdown(f"- **프로젝트/키트명:** `[{gt['kit_id']}] {gt['name']}`")
                                st.markdown(f"- **확정 정산 금액:** `₩{gt['settled_amount']:,d}`")
                                st.markdown(f"- **설계 및 제작 사양:** {gt.get('key_specs', '-')}")
                                st.markdown(f"- **주요 적용 자재/공정:** {', '.join(gt.get('materials', []))}")

            st.markdown("##### **📚 전체 44종 실물 제작 키트 정산 백데이터 비교 목록**")
            cases = load_learned_cases()
            real_kits = [c for c in cases if c.get("kit_id") and not str(c.get("kit_id")).startswith("SEED")]
            kit_rows = []
            for k in real_kits:
                settled = int(k.get("settled_amount", 0) or 0)
                diff_vs_my = summary["total_cost"] - settled
                kit_rows.append({
                    "키트 ID": k.get("kit_id", ""),
                    "프로젝트 구분": k.get("project_name", ""),
                    "실물 키트명": k.get("kit_name", k.get("name", "")),
                    "실제 확정 정산총액(원)": f"₩{settled:,d}",
                    "원형개발비(원)": f"₩{int(k.get('prototype_cost', 0) or 0):,d}",
                    "1개소당 제작비(원)": f"₩{int(k.get('unit_fabrication_cost', 0) or 0):,d}",
                    "투입공수(M/D)": k.get("labor_md", 0),
                    "내 이미지 예상견적 대비 차이": f"{diff_vs_my:+,.0f}원",
                    "핵심 사양": k.get("key_specs", "-"),
                })
            st.dataframe(pd.DataFrame(kit_rows), use_container_width=True, hide_index=True)

        # ----------------------------------------------------------------------
        # [모드 3] 🏛️ 공공기관 기준으로 적정성 비교 (6대 공인 단가 기준 검증)
        # ----------------------------------------------------------------------
        else:
            st.markdown("### **🏛️ 3. 공공기관 기준으로 예상 견적 적정성 비교 (정부 공인 6대 기준)**")
            st.caption("비전 AI가 산출한 공종별 예상 견적 항목을 조달청 나라장터 · 중소기업중앙회(KBIZ) · 한국디자인진흥원(KIDP) · 한국SW산업협회(KOSA) · 엔지니어링협회(KENCA) · 근로기준법 기준으로 검증합니다.")

            auditor_items = convert_vision_estimate_to_auditor_items(est_result)
            baseline_norms = normalize_baseline(auditor_items, [])
            diagnosed = [diagnose_estimate_item(it, baseline_norms) for it in auditor_items]

            fit_cnt = len([d for d in diagnosed if d["판정"] == "적합"])
            cond_cnt = len([d for d in diagnosed if d["판정"] == "조건부 적합"])
            unfit_cnt = len([d for d in diagnosed if d["판정"] == "비적합"])

            p1, p2, p3, p4 = st.columns(4)
            p1.metric("AI 예상 공급가액 합계", f"₩{summary['total_cost']:,d}", f"총 {len(items)}개 공정")
            p2.metric("🟢 공공기준 적합 항목", f"{fit_cnt}건", "표준 단가 및 품셈 부합")
            p3.metric("🟡 조건부 적합 (사양확인)", f"{cond_cnt}건", "특수 마감·할증 확인")
            p4.metric("🔴 기준 초과 (조정검토)", f"{unfit_cnt}건", "6대 공공기관 기준 대조")

            diag_rows = []
            for idx, (it, d) in enumerate(zip(items, diagnosed), 1):
                badge = "🟢 적합" if d["판정"] == "적합" else ("🟡 조건부 적합" if d["판정"] == "조건부 적합" else "🔴 비적합")
                orgs = ", ".join([c["기관"] for c in d.get("공공기준_근거", [])]) or it.get("공공기준_근거", "6대 공인 기준")
                diag_rows.append({
                    "순번": idx,
                    "공종 구분": it["구분"],
                    "항목명": it["항목명"],
                    "규격 및 사양": it["규격사양"],
                    "수량": f"{it['수량']:.1f}" if isinstance(it["수량"], float) else it["수량"],
                    "단위": it["단위"],
                    "AI 산출 단가(원)": f"₩{it['단가']:,d}",
                    "AI 산출 금액(원)": f"₩{it['금액']:,d}",
                    "적용 공공기관 기준": orgs,
                    "적정성 판정": badge,
                    "검토 의견 및 산출 근거": d["상세사유"],
                })
            st.dataframe(pd.DataFrame(diag_rows), use_container_width=True, hide_index=True)

            xlsx_bytes = export_estimate_to_excel_bytes(est_result, f"공공기준검증_{active_img_label}")
            st.download_button(
                "📥 공공기관 기준 검증 포함 AI 예상 견적서 (.xlsx) 다운로드",
                data=xlsx_bytes,
                file_name=f"공공기준검증_예상견적서_{active_img_label}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                type="primary",
                use_container_width=True,
                key="btn_vis_dl_xlsx_mode3",
            )
