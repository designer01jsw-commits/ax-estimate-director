# -*- coding: utf-8 -*-
"""
제일기획 AI 견적감독관 — NICE지키미(https://www.credit.co.kr/ib20/mnu/BZWMAN00001) 레퍼런스 기반
통합 디자인 시스템 · 인터랙티브 기능 라우팅 · 공통 UI 컴포넌트 모듈 (mogam_theme.py)
"""

import base64
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, Optional
import streamlit as st
import streamlit.components.v1 as components

ASSETS_DIR = Path(__file__).resolve().parent.parent / "static" / "mogam"
FALLBACK_ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets" / "mogam"


# 19대 통합 기능 페이지 라우팅 코드 정의 (AX Agent 2.0 8대 메뉴 + 기존 12대 전문 감리 기능 100% 통합)
FEATURE_PAGES: Dict[str, Dict[str, str]] = {
    "HOME": {"icon": "🏠", "title": "1. AI 견적감독관 홈"},
    "AX_UPLOAD": {"icon": "📤", "title": "2. 견적서 업로드 및 데이터 자동 인식 (STEP 01)"},
    "AX_ANALYZE": {"icon": "🧩", "title": "3. AI 견적서 10대 비용 분해 & 1식 세부분해 (STEP 02)"},
    "AX_COMPARE": {"icon": "⚖️", "title": "4. 공공기관 및 공인 단가 자료 비교 (STEP 03)"},
    "AX_REVIEW": {"icon": "🚦", "title": "5. AI 견적 적정성 5대 기준 검토 (STEP 04)"},
    "AX_REPORT": {"icon": "📑", "title": "6. 최종 검토 보고서 — PDF & Excel (STEP 05)"},
    "AX_BENCHMARK_DB": {"icon": "🏛️", "title": "7. 기준 데이터 관리 (공공단가 DB 등록·버전관리)"},
    "AX_HISTORY": {"icon": "🗂️", "title": "8. 프로젝트별 분석 이력 및 버전 비교 (STEP 08)"},
    "AUDIT_CROSS": {"icon": "🎯", "title": "7대 공종 양식초월 분해 & 기준대조 적정성 진단"},
    "AUDIT_DIAGNOSTICS": {"icon": "🏛️", "title": "견적감독관 종합진단실 & 과다청구 공문 진단서"},
    "AUDIT_TRAFFIC": {"icon": "🚦", "title": "3단계 신호등(🟢·🟡·🔴) 감리 리포트"},
    "AUDIT_DECOMPOSE": {"icon": "📊", "title": "제작비 수량·단가 효과 요인별 정밀 분해"},
    "AUDIT_LABOR": {"icon": "👷", "title": "설치·철거 인력 투입률 100% 초과 탐지"},
    "AUDIT_INQUIRY": {"icon": "💬", "title": "91건 클라이언트 FAQ 소명 답변서 자동생성"},
    "VISION_ESTIMATOR": {"icon": "📷", "title": "비전 AI 공간·키트 예상견적 산출기"},
    "VISION_LIBRARY": {"icon": "📚", "title": "25.6억 · 44종 실물 제작 키트 정산 라이브러리"},
    "LEARNING_STUDIO": {"icon": "🧠", "title": "과거 실적 자산화 & AI 학습 스튜디오"},
    "AI_COST_ANALYZER": {"icon": "⏱️", "title": "전시·BTL AI 활용 작업시간·비용 비교 분석기 (A~F)"},
    "PUBLIC_BENCHMARKS": {"icon": "🏛️", "title": "정부 공인 6대 물가·노임 단가 기준 및 법령 산출식"},
}


def apply_navigation_state_sync(page_code: str, auto_load_mock: bool = True) -> None:
    """위젯 생성 전에 사이드바 및 데이터 공급 세션 상태를 안전하게 동기화합니다."""
    st.session_state["active_feature_page"] = page_code
    if page_code == "HOME":
        st.session_state["app_main_mode"] = "⚖️ 기준 견적서 정밀 감리 & 진단"
        st.session_state["use_sample_change"] = False
        st.session_state["target_supply_mode_radio"] = "📁 신규 비교 견적서 직접 업로드 (1단계 기준과 대조)"
        st.session_state.pop("center_direct_rev_upload", None)
        st.session_state.pop("center_active_sample_fname", None)
    elif page_code in (
        "AUDIT_CROSS",
        "AUDIT_DIAGNOSTICS",
        "AUDIT_TRAFFIC",
        "AUDIT_DECOMPOSE",
        "AUDIT_LABOR",
        "AUDIT_INQUIRY",
    ):
        st.session_state["app_main_mode"] = "⚖️ 기준 견적서 정밀 감리 & 진단"
        if auto_load_mock:
            st.session_state["use_sample_change"] = True
            st.session_state["target_supply_mode_radio"] = "⚡ 준비된 실적 샘플로 빠른 체험"
            st.session_state["chosen_sample_selectbox"] = 0
    elif page_code in ("VISION_ESTIMATOR", "VISION_LIBRARY"):
        st.session_state["app_main_mode"] = "📷 비전 AI 이미지 예상견적 산출기"
    elif page_code == "LEARNING_STUDIO":
        st.session_state["app_main_mode"] = "🧠 과거 실적 자산화 & AI 학습 스튜디오"
    elif page_code == "AI_COST_ANALYZER":
        st.session_state["app_main_mode"] = "⏱️ 전시·BTL AI 활용 시간·비용 비교 분석기"
    elif page_code == "PUBLIC_BENCHMARKS" or page_code.startswith("AX_"):
        st.session_state["app_main_mode"] = "⚖️ 기준 견적서 정밀 감리 & 진단"


def set_nav_page_callback(
    page_code: str,
    auto_load_mock: bool = False,
    trigger_vision_upload: bool = False,
    is_authed: bool = True,
) -> None:
    """
    Streamlit 버튼의 on_click 콜백으로 실행되어 스크립트 재실행 최상단(모든 위젯 생성 전)에
    즉시 목표 페이지로 상태를 전환합니다 (이중 rerun 지연 및 위젯 충돌 원천 제거).
    """
    if not is_authed and page_code != "HOME":
        st.session_state["post_login_target_page"] = page_code
        if trigger_vision_upload:
            st.session_state["v_img_mode_trigger_upload"] = True
        st.session_state["unauth_view_mode"] = "MAIN_3_ONLY"
        st.session_state["login_required_notice"] = (
            f"🔒 [{FEATURE_PAGES.get(page_code, {}).get('title', page_code)}] 페이지로 이동하려면 먼저 로그인해 주세요. 로그인 즉시 해당 페이지로 이동합니다."
        )
        return

    st.session_state["unauth_view_mode"] = "MAIN_3_ONLY"
    if trigger_vision_upload:
        st.session_state["v_img_mode_trigger_upload"] = True
    apply_navigation_state_sync(page_code=page_code, auto_load_mock=auto_load_mock)


def sync_pending_navigation_state() -> None:
    """app.py 최상단(모든 위젯 렌더링 전)에서 호출되어 예약된 탭/페이지 전환 상태를 위젯 충돌 없이 반영합니다."""
    pending = st.session_state.pop("_pending_nav_request", None)
    if pending and isinstance(pending, dict):
        apply_navigation_state_sync(
            page_code=pending.get("page_code", "HOME"),
            auto_load_mock=pending.get("auto_load_mock", True),
        )


def navigate_to_feature(page_code: str, auto_load_mock: bool = True) -> None:
    """로그인된 승인 회원이 메인 페이지의 기능 제목/카드/아이콘 클릭 시 해당 세부 기능 페이지로 즉시 이동합니다. 미인증 상태에서는 로그인을 먼저 요구합니다."""
    if page_code not in FEATURE_PAGES:
        page_code = "AUDIT_CROSS"

    auth_u = st.session_state.get("authenticated_user")
    if not (isinstance(auth_u, dict) and auth_u.get("status") == "approved"):
        st.session_state["login_required_notice"] = (
            f"🔒 [{FEATURE_PAGES[page_code]['title']}] 기능을 이용하시려면 먼저 상단 로그인 창에서 승인된 회원 계정으로 로그인해 주세요."
        )
        st.rerun()
        return

    st.session_state["active_feature_page"] = page_code
    if page_code != "HOME" and auto_load_mock:
        st.session_state["use_sample_change"] = True
    elif page_code == "HOME":
        st.session_state["use_sample_change"] = False
    st.session_state["_pending_nav_request"] = {
        "page_code": page_code,
        "auto_load_mock": auto_load_mock,
    }
    st.rerun()


def clean_html(raw: str) -> str:
    """
    Markdown 파서가 4칸 이상 들여쓰기된 HTML 줄을 코드 블록(<pre><code>)으로
    오인하지 않도록 모든 줄의 앞뒤 공백을 제거하고 HTML 주석을 배제합니다.
    """
    lines = []
    for line in raw.splitlines():
        s = line.strip()
        if not s or s.startswith("<!--"):
            continue
        lines.append(s)
    return "\n".join(lines)


@lru_cache(maxsize=16)
def get_asset_data_uri(filename: str) -> str:
    """프로젝트 내부 이미지 자산을 Base64 Data URI로 로드합니다."""
    img_path = ASSETS_DIR / filename
    if not img_path.exists():
        img_path = FALLBACK_ASSETS_DIR / filename
    if not img_path.exists():
        return ""
    mime = "image/jpeg" if filename.lower().endswith((".jpg", ".jpeg")) else "image/png"
    b64 = base64.b64encode(img_path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def get_mogam_global_css() -> str:
    """
    참고 사이트(NICE지키미)의 정보 위계·카드 구성·메뉴 체계 및 사용자 지정 디자인 기준값
    (1200px, #F6F7F9, #FFFFFF, #191F28, #667085, #E5E7EB, #0066FF, radius 16~20px, padding 24~32px)을
    적용하는 전역 CSS입니다.
    """
    return clean_html(
        """
        <style>
        @import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard/dist/web/static/pretendard.css');
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');

        :root {
            --bg-page: #F6F7F9;
            --bg-card: #FFFFFF;
            --bg-subtle: #EEF2F6;
            --text-primary: #191F28;
            --text-secondary: #667085;
            --text-muted: #8B95A1;
            --border-color: #E5E7EB;
            --brand-primary: #0066FF;
            --brand-primary-hover: #0052CC;
            --brand-primary-soft: #E8F1FF;
            --brand-purple: #6B21FF;
            --brand-purple-soft: #EFEAFF;
            --tooltip-dark: #333D4B;
            --semantic-success: #059669;
            --semantic-warning: #D97706;
            --semantic-danger: #E11D48;

            --radius-card: 20px;
            --radius-md: 16px;
            --radius-sm: 12px;
            --radius-pill: 999px;

            --shadow-subtle: 0 4px 16px rgba(25, 31, 40, 0.04);
            --shadow-hover: 0 8px 24px rgba(25, 31, 40, 0.09);
            --shadow-blue: 0 10px 28px rgba(0, 102, 255, 0.22);

            --canvas-cream: #F6F7F9;
            --canvas-stone: #EEF2F6;
            --lifted-cream: #FFFFFF;
            --surface-lifted: #FFFFFF;
            --white: #FFFFFF;
            --soft-bone: #F6F7F9;
            --ink-black: #191F28;
            --charcoal: #191F28;
            --slate-gray: #667085;
            --granite: #4E5968;
            --border-stone: #E5E7EB;
            --imweb-blue: #0066FF;
            --signal-orange: #0066FF;
            --link-blue: #0066FF;
        }

        *, *::before, *::after {
            box-sizing: border-box;
        }

        #MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"] {
            display: none !important;
        }
        header[data-testid="stHeader"] {
            background: transparent !important;
            height: 2.2rem !important;
        }

        html, body, [data-testid="stAppViewContainer"], .stApp {
            background-color: var(--bg-page) !important;
            color: var(--text-primary) !important;
            font-family: 'Pretendard', -apple-system, BlinkMacSystemFont, 'Apple SD Gothic Neo', 'Malgun Gothic', sans-serif !important;
            font-size: 16px !important;
            font-weight: 400 !important;
            line-height: 1.6 !important;
            letter-spacing: -0.015em !important;
            word-break: keep-all !important;
            overflow-wrap: break-word !important;
            overflow-x: hidden !important;
            -webkit-font-smoothing: antialiased !important;
        }

        .block-container {
            max-width: 1200px !important;
            padding-top: 0.75rem !important;
            padding-left: clamp(16px, 3vw, 32px) !important;
            padding-right: clamp(16px, 3vw, 32px) !important;
            padding-bottom: 4rem !important;
            margin: 0 auto !important;
        }

        h1, h2, h3, h4, h5, h6 {
            font-family: 'Pretendard', 'Inter', sans-serif !important;
            color: var(--text-primary) !important;
            font-weight: 800 !important;
            letter-spacing: -0.025em !important;
            line-height: 1.3 !important;
        }
        h1 { font-size: clamp(24px, 2.6vw, 30px) !important; }
        h2 { font-size: clamp(22px, 2.2vw, 26px) !important; margin-top: 24px !important; margin-bottom: 12px !important; }
        h3 { font-size: clamp(18px, 1.8vw, 21px) !important; }

        a:focus-visible, button:focus-visible, input:focus-visible, select:focus-visible, textarea:focus-visible {
            outline: 2.5px solid var(--brand-primary) !important;
            outline-offset: 2px !important;
        }

        [data-nav-btn] {
            cursor: pointer !important;
        }

        /* 1. 상단 헤더 */
        .nice-header-wrap {
            background: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: var(--radius-card);
            padding: 14px 28px 18px 28px;
            margin-bottom: 18px;
            box-shadow: var(--shadow-subtle);
        }
        .nice-util-bar {
            display: flex;
            justify-content: flex-end;
            align-items: center;
            gap: 16px;
            font-size: 12.5px;
            color: var(--text-secondary);
            padding-bottom: 10px;
            border-bottom: 1px solid #F2F4F7;
            margin-bottom: 14px;
            flex-wrap: wrap;
        }
        .nice-util-link {
            color: var(--text-secondary) !important;
            text-decoration: none !important;
            font-weight: 500;
            cursor: pointer;
        }
        .nice-util-link:hover {
            color: var(--brand-primary) !important;
        }
        .nice-gnb-row {
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 16px;
            flex-wrap: wrap;
        }
        .nice-logo-box {
            display: inline-flex;
            align-items: center;
            gap: 10px;
            text-decoration: none !important;
            cursor: pointer;
        }
        .nice-logo-badge {
            background: var(--brand-primary);
            color: #FFFFFF;
            font-family: 'Inter', 'Pretendard', sans-serif;
            font-size: 13px;
            font-weight: 900;
            letter-spacing: 0.04em;
            padding: 5px 10px;
            border-radius: 6px;
            line-height: 1;
        }
        .nice-logo-text {
            font-size: 22px;
            font-weight: 900;
            color: var(--brand-primary);
            letter-spacing: -0.04em;
        }
        .nice-logo-sub {
            font-size: 14px;
            font-weight: 700;
            color: var(--text-primary);
            margin-left: 4px;
        }
        .nice-nav-menu {
            display: flex;
            align-items: center;
            gap: 22px;
            flex-wrap: wrap;
        }
        .nice-nav-item {
            font-size: 15px;
            font-weight: 700;
            color: var(--text-primary) !important;
            text-decoration: none !important;
            padding: 6px 2px;
            border-bottom: 2.5px solid transparent;
            cursor: pointer;
            transition: color 0.18s ease, border-color 0.18s ease;
        }
        .nice-nav-item:hover, .nice-nav-item.active {
            color: var(--brand-primary) !important;
            border-bottom-color: var(--brand-primary);
        }
        .nice-menu-right {
            display: flex;
            align-items: center;
            gap: 12px;
        }
        .nice-allmenu-pill {
            display: inline-flex;
            align-items: center;
            gap: 8px;
            background: var(--bg-page);
            border: 1px solid var(--border-color);
            color: var(--text-primary);
            font-size: 13.5px;
            font-weight: 700;
            padding: 8px 16px;
            border-radius: var(--radius-pill);
            cursor: pointer;
        }

        /* 2. 본문 상단: 3열 히어로 진단 카드 */
        .nice-hero-grid {
            display: grid;
            grid-template-columns: 1fr 1.28fr 1fr;
            gap: 20px;
            margin-bottom: 14px;
            align-items: stretch;
        }
        .nice-hero-card-white {
            background: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: var(--radius-card);
            padding: 26px 26px 22px 26px;
            box-shadow: var(--shadow-subtle);
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            min-height: 256px;
            position: relative;
            overflow: hidden;
            cursor: pointer;
            transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
        }
        .nice-hero-card-white:hover {
            transform: translateY(-3px);
            box-shadow: var(--shadow-hover);
            border-color: var(--brand-primary);
        }
        .nice-hero-card-blue {
            background: linear-gradient(145deg, #0066FF 0%, #0052CC 100%);
            border: none;
            border-radius: var(--radius-card);
            padding: 26px 28px 0 28px;
            box-shadow: var(--shadow-blue);
            color: #FFFFFF;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            min-height: 256px;
            position: relative;
            overflow: hidden;
            cursor: pointer;
            transition: transform 0.2s ease, box-shadow 0.2s ease;
        }
        .nice-hero-card-blue:hover {
            transform: translateY(-3px);
        }
        .nice-hero-bottom-tabs {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            border-top: 1px solid rgba(255, 255, 255, 0.22);
            margin: 18px -28px 0 -28px;
            background: rgba(0, 44, 120, 0.18);
        }
        .nice-hero-tab-cell {
            text-align: center;
            padding: 12px 6px;
            font-size: 13.5px;
            font-weight: 700;
            color: rgba(255, 255, 255, 0.95);
            border-right: 1px solid rgba(255, 255, 255, 0.18);
            cursor: pointer;
        }
        .nice-hero-tab-cell:hover {
            background: rgba(255, 255, 255, 0.15);
        }
        .nice-hero-tab-cell:last-child {
            border-right: none;
        }

        /* 3. 본문 상단 2열: 말풍선 툴팁 상태 카드 2개 + 우측 파스텔 배너 2단 스택 */
        .nice-status-bento {
            display: grid;
            grid-template-columns: 0.55fr 0.55fr 1.1fr;
            gap: 20px;
            margin-bottom: 14px;
            padding-top: 14px;
            align-items: stretch;
        }
        .nice-status-card {
            background: #F2F4F7;
            border: 1px solid var(--border-color);
            border-radius: var(--radius-card);
            padding: 26px 24px 20px 24px;
            position: relative;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            min-height: 188px;
            cursor: pointer;
            transition: transform 0.2s ease, background 0.2s ease, border-color 0.2s ease;
        }
        .nice-status-card:hover {
            background: var(--bg-card);
            transform: translateY(-2px);
            box-shadow: var(--shadow-subtle);
            border-color: var(--brand-primary);
        }
        .nice-floating-tooltip {
            position: absolute;
            top: -14px;
            left: 20px;
            background: var(--tooltip-dark);
            color: #FFFFFF;
            font-size: 12px;
            font-weight: 800;
            padding: 5px 13px;
            border-radius: 10px;
            box-shadow: 0 4px 10px rgba(0, 0, 0, 0.12);
        }
        .nice-floating-tooltip::after {
            content: '';
            position: absolute;
            bottom: -5px;
            left: 18px;
            border-width: 5px 5px 0;
            border-style: solid;
            border-color: var(--tooltip-dark) transparent;
        }
        .nice-banner-stack {
            display: flex;
            flex-direction: column;
            gap: 14px;
            justify-content: space-between;
        }
        .nice-wide-banner {
            border-radius: var(--radius-card);
            padding: 18px 24px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            min-height: 86px;
            text-decoration: none !important;
            cursor: pointer;
            transition: transform 0.2s ease, box-shadow 0.2s ease;
        }
        .nice-wide-banner:hover {
            transform: translateY(-2px);
            box-shadow: var(--shadow-subtle);
        }

        /* 4. 본문 중단: 8열 스쿼클 아이콘 바 */
        .nice-section-title {
            font-size: clamp(20px, 2vw, 24px);
            font-weight: 800;
            color: var(--text-primary);
            letter-spacing: -0.025em;
            margin: 18px 0 14px 0;
        }
        .nice-icon-bar {
            background: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: var(--radius-card);
            padding: 24px 20px 18px 20px;
            margin-bottom: 14px;
            box-shadow: var(--shadow-subtle);
            display: grid;
            grid-template-columns: repeat(8, 1fr);
            gap: 10px;
        }
        .nice-icon-item {
            display: flex;
            flex-direction: column;
            align-items: center;
            text-align: center;
            gap: 8px;
            text-decoration: none !important;
            position: relative;
            padding: 8px 4px;
            border-radius: 14px;
            cursor: pointer;
            transition: transform 0.18s ease, background 0.18s ease;
        }
        .nice-icon-item:hover {
            transform: translateY(-3px);
            background: var(--brand-primary-soft);
        }
        .nice-squircle {
            width: 56px;
            height: 56px;
            border-radius: 18px;
            background: #F4F7FC;
            border: 1px solid #E6EDF8;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 24px;
            position: relative;
        }
        .nice-badge-n {
            position: absolute;
            top: -5px;
            right: -5px;
            background: #F59E0B;
            color: #FFFFFF;
            font-family: 'Inter', sans-serif;
            font-size: 10px;
            font-weight: 900;
            width: 18px;
            height: 18px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .nice-badge-hot {
            position: absolute;
            top: -6px;
            right: -10px;
            background: #FF6B00;
            color: #FFFFFF;
            font-family: 'Inter', sans-serif;
            font-size: 9.5px;
            font-weight: 900;
            padding: 2px 6px;
            border-radius: 999px;
            line-height: 1.1;
        }
        .nice-icon-label {
            font-size: 13px;
            font-weight: 700;
            color: var(--text-primary);
            line-height: 1.3;
        }

        /* 5. 중단 슬림 프로모션 바 */
        .nice-promo-row {
            display: grid;
            grid-template-columns: 0.72fr 1.28fr;
            gap: 20px;
            margin-bottom: 24px;
            align-items: stretch;
        }
        .nice-promo-left {
            background: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: var(--radius-card);
            padding: 20px 24px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            box-shadow: var(--shadow-subtle);
            cursor: pointer;
            transition: border-color 0.2s ease, transform 0.2s ease;
        }
        .nice-promo-left:hover {
            border-color: var(--brand-primary);
            transform: translateY(-2px);
        }
        .nice-promo-right {
            background: linear-gradient(90deg, #F1F4F9 0%, #E8EFFA 100%);
            border: 1px solid #DCE6F5;
            border-radius: var(--radius-card);
            padding: 20px 26px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            cursor: pointer;
            transition: border-color 0.2s ease, transform 0.2s ease;
        }
        .nice-promo-right:hover {
            border-color: var(--brand-primary);
            transform: translateY(-2px);
        }

        /* 6. 본문 중단: 3x2 파스텔 & 퍼플 그리드 */
        .nice-benefit-grid {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 20px;
            margin-bottom: 14px;
        }
        .nice-benefit-card {
            border-radius: var(--radius-card);
            padding: 24px 24px 20px 24px;
            min-height: 180px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            position: relative;
            overflow: hidden;
            cursor: pointer;
            transition: transform 0.2s ease, box-shadow 0.2s ease;
        }
        .nice-benefit-card:hover {
            transform: translateY(-3px);
            box-shadow: var(--shadow-hover);
        }

        /* 7. 본문 하단: 5열 로열 블루 카드 + 공지 바 + 푸터 */
        .nice-blue5-grid {
            display: grid;
            grid-template-columns: repeat(5, 1fr);
            gap: 14px;
            margin-bottom: 14px;
        }
        .nice-blue5-card {
            background: linear-gradient(160deg, #0066FF 0%, #0052CC 100%);
            color: #FFFFFF;
            border-radius: 18px;
            padding: 26px 16px;
            min-height: 158px;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            text-align: center;
            position: relative;
            overflow: hidden;
            cursor: pointer;
            box-shadow: 0 6px 18px rgba(0, 102, 255, 0.16);
            transition: transform 0.2s ease;
        }
        .nice-blue5-card:hover {
            transform: translateY(-3px);
        }
        .nice-blue5-watermark {
            position: absolute;
            right: -16px;
            bottom: -18px;
            width: 88px;
            height: 88px;
            border-radius: 50%;
            border: 10px solid rgba(255, 255, 255, 0.1);
            pointer-events: none;
        }
        .nice-notice-bar {
            background: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: var(--radius-md);
            padding: 16px 24px;
            margin-bottom: 32px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 16px;
            flex-wrap: wrap;
            box-shadow: var(--shadow-subtle);
            cursor: pointer;
        }
        .nice-footer-wrap {
            background: var(--bg-card);
            border-top: 1px solid var(--border-color);
            border-radius: var(--radius-card);
            padding: 34px 32px;
            margin-top: 40px;
            box-shadow: var(--shadow-subtle);
        }

        /* 8. 공통 버튼·입력·탭·표 스타일 */
        [data-testid="stSidebar"] {
            background-color: var(--bg-card) !important;
            border-right: 1px solid var(--border-color) !important;
        }
        /* [명도 대비 원칙] 흰색 배경 버튼 = 진한 텍스트(#191F28) / 어두운 배경 버튼 = 밝은 흰색 텍스트(#FFFFFF) */
        button[kind="secondary"],
        .stButton > button[kind="secondary"],
        [data-testid="stBaseButton-secondary"],
        .stDownloadButton > button,
        [data-testid="stFileUploader"] button {
            background-color: #FFFFFF !important;
            color: #191F28 !important;
            border-radius: 12px !important;
            padding: 9px 16px !important;
            min-height: 42px !important;
            font-size: 13.5px !important;
            font-weight: 800 !important;
            border: 1.5px solid #D0D5DD !important;
            box-shadow: var(--shadow-subtle) !important;
            transition: all 0.18s ease !important;
        }
        button[kind="secondary"] *,
        .stButton > button[kind="secondary"] *,
        [data-testid="stBaseButton-secondary"] *,
        .stDownloadButton > button *,
        [data-testid="stFileUploader"] button * {
            color: #191F28 !important;
            font-weight: 800 !important;
        }
        button[kind="secondary"]:hover,
        .stButton > button[kind="secondary"]:hover,
        [data-testid="stBaseButton-secondary"]:hover,
        .stDownloadButton > button:hover,
        [data-testid="stFileUploader"] button:hover {
            border-color: #0052CC !important;
            color: #191F28 !important;
            background-color: #EEF4FF !important;
        }
        button[kind="secondary"]:hover *,
        .stButton > button[kind="secondary"]:hover *,
        [data-testid="stBaseButton-secondary"]:hover *,
        .stDownloadButton > button:hover *,
        [data-testid="stFileUploader"] button:hover * {
            color: #191F28 !important;
        }

        button[kind="primary"],
        .stButton > button[kind="primary"],
        [data-testid="stBaseButton-primary"],
        [data-testid="stFormSubmitButton"] > button {
            background: #0052CC !important;
            color: #FFFFFF !important;
            border-radius: 12px !important;
            padding: 10px 18px !important;
            min-height: 44px !important;
            font-size: 14px !important;
            font-weight: 800 !important;
            border: 1.5px solid #003D99 !important;
            box-shadow: 0 4px 12px rgba(0, 82, 204, 0.22) !important;
            transition: all 0.18s ease !important;
        }
        button[kind="primary"] *,
        .stButton > button[kind="primary"] *,
        [data-testid="stBaseButton-primary"] *,
        [data-testid="stFormSubmitButton"] > button * {
            color: #FFFFFF !important;
            font-weight: 800 !important;
        }
        button[kind="primary"]:hover,
        .stButton > button[kind="primary"]:hover,
        [data-testid="stBaseButton-primary"]:hover,
        [data-testid="stFormSubmitButton"] > button:hover {
            background: #003D99 !important;
            border-color: #002966 !important;
            color: #FFFFFF !important;
            transform: translateY(-1px) !important;
        }
        button[kind="primary"]:hover *,
        .stButton > button[kind="primary"]:hover *,
        [data-testid="stBaseButton-primary"]:hover *,
        [data-testid="stFormSubmitButton"] > button:hover * {
            color: #FFFFFF !important;
        }

        [data-testid="stWidgetLabel"] p {
            font-size: 14px !important;
            font-weight: 700 !important;
            color: var(--text-primary) !important;
            margin-bottom: 4px !important;
        }
        div[data-baseweb="select"] > div,
        div[data-baseweb="input"] > div,
        div[data-baseweb="textarea"] > div,
        input, textarea {
            background-color: var(--bg-card) !important;
            border: 1.5px solid var(--border-color) !important;
            border-radius: 12px !important;
            color: var(--text-primary) !important;
            font-size: 15px !important;
        }
        div[data-baseweb="select"] > div:focus-within,
        div[data-baseweb="input"] > div:focus-within,
        div[data-baseweb="textarea"] > div:focus-within,
        input:focus, textarea:focus {
            border-color: var(--brand-primary) !important;
            box-shadow: 0 0 0 3px rgba(0, 102, 255, 0.14) !important;
        }

        .stTabs [data-baseweb="tab-list"] {
            background-color: var(--bg-card) !important;
            border: 1px solid var(--border-color) !important;
            border-radius: 16px !important;
            padding: 6px !important;
            gap: 6px !important;
            box-shadow: var(--shadow-subtle) !important;
            overflow-x: auto !important;
        }
        .stTabs [data-baseweb="tab"] {
            border-radius: 12px !important;
            padding: 10px 18px !important;
            font-size: 14.5px !important;
            font-weight: 800 !important;
            color: #191F28 !important;
            background: #FFFFFF !important;
            border: none !important;
            white-space: nowrap !important;
        }
        .stTabs [data-baseweb="tab"] * {
            color: #191F28 !important;
            font-weight: 800 !important;
        }
        .stTabs [aria-selected="true"] {
            background: #0052CC !important;
            color: #FFFFFF !important;
            font-weight: 900 !important;
            box-shadow: 0 4px 12px rgba(0, 82, 204, 0.22) !important;
        }
        .stTabs [aria-selected="true"] * {
            color: #FFFFFF !important;
            font-weight: 900 !important;
        }
        .stTabs [data-baseweb="tab-border"], .stTabs [data-baseweb="tab-highlight"] {
            display: none !important;
        }

        div[data-testid="stMetric"] {
            background-color: var(--bg-card) !important;
            border: 1px solid var(--border-color) !important;
            border-radius: var(--radius-card) !important;
            padding: 22px 24px !important;
            box-shadow: var(--shadow-subtle) !important;
        }
        div[data-testid="stMetricLabel"] {
            font-size: 13px !important;
            font-weight: 700 !important;
            color: var(--text-secondary) !important;
        }
        div[data-testid="stMetricValue"] {
            font-size: 26px !important;
            font-weight: 800 !important;
            color: var(--text-primary) !important;
        }
        [data-testid="stDataFrame"] {
            border: 1px solid var(--border-color) !important;
            border-radius: var(--radius-md) !important;
            background-color: var(--bg-card) !important;
            box-shadow: var(--shadow-subtle) !important;
            overflow: hidden !important;
        }
        div[data-testid="stExpander"] {
            background-color: var(--bg-card) !important;
            border: 1px solid var(--border-color) !important;
            border-radius: var(--radius-md) !important;
            box-shadow: var(--shadow-subtle) !important;
            margin-bottom: 14px !important;
        }

        .mc-stadium-card, .mc-hero-stadium {
            background: var(--bg-card) !important;
            border: 1px solid var(--border-color) !important;
            border-radius: var(--radius-card) !important;
            padding: 28px 32px !important;
            margin-bottom: 24px !important;
            box-shadow: var(--shadow-subtle) !important;
        }
        .mc-card-20 {
            background: var(--bg-card) !important;
            border: 1px solid var(--border-color) !important;
            border-radius: var(--radius-card) !important;
            padding: 24px 26px !important;
            box-shadow: var(--shadow-subtle) !important;
        }
        .mc-pill-chip {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            padding: 4px 12px;
            font-size: 12px;
            font-weight: 700;
            border-radius: var(--radius-pill);
        }
        .mc-chip-blue, .mc-chip-ink, .mc-chip-black { background: var(--brand-primary-soft); color: var(--brand-primary); }
        .mc-chip-green { background: #ECFDF5; color: #059669; }
        .mc-chip-orange { background: #FFF7ED; color: #EA580C; }
        .mc-chip-violet { background: var(--brand-purple-soft); color: var(--brand-purple); }
        .mc-chip-gray { background: var(--bg-subtle); color: var(--text-secondary); }
        /* 2번째 페이지: 대형 '검토할 견적서 올리기' 히어로 박스 & 3대 비교 기능 카드 완벽 정렬 */
        .ax-p2-upload-hero {
            background: linear-gradient(145deg, #0052CC 0%, #003D99 100%) !important;
            border: 2.5px solid #002966 !important;
            border-radius: 26px !important;
            padding: 34px 36px 28px 36px !important;
            color: #FFFFFF !important;
            box-shadow: 0 18px 40px rgba(0, 82, 204, 0.22) !important;
            margin-bottom: 16px !important;
        }
        .ax-p2-upload-hero * {
            color: #FFFFFF !important;
        }
        .ax-p2-upload-hero .ax-p2-white-badge {
            background: #FFFFFF !important;
            color: #191F28 !important;
            font-weight: 900 !important;
        }
        .ax-p2-compare-card {
            height: 224px !important;
            min-height: 224px !important;
            max-height: 224px !important;
            box-sizing: border-box !important;
            border-radius: 22px !important;
            padding: 24px 24px 20px 24px !important;
            display: flex !important;
            flex-direction: column !important;
            justify-content: space-between !important;
            margin: 0 0 12px 0 !important;
            transition: transform 0.18s ease, box-shadow 0.18s ease !important;
        }
        .ax-p2-compare-card:hover {
            transform: translateY(-2px) !important;
        }
        .ax-p2-card-blue {
            background: linear-gradient(145deg, #0052CC 0%, #003D99 100%) !important;
            border: 2.5px solid #002966 !important;
            color: #FFFFFF !important;
            box-shadow: 0 12px 28px rgba(0, 82, 204, 0.2) !important;
        }
        .ax-p2-card-blue * {
            color: #FFFFFF !important;
        }
        .ax-p2-card-blue .ax-p2-pill-white,
        .ax-p2-card-blue .ax-p2-pill-white * {
            background: #FFFFFF !important;
            color: #191F28 !important;
            font-weight: 900 !important;
        }
        .ax-p2-card-lavender {
            background: #EFEAFF !important;
            border: 2.5px solid #C4B5FD !important;
            color: #191F28 !important;
            box-shadow: 0 12px 28px rgba(107, 33, 255, 0.12) !important;
        }
        .ax-p2-card-lavender * {
            color: #191F28 !important;
        }
        .ax-p2-card-lavender .ax-p2-pill-dark,
        .ax-p2-card-lavender .ax-p2-pill-dark * {
            background: #4C1D95 !important;
            color: #FFFFFF !important;
            font-weight: 800 !important;
        }
        .ax-p2-card-white {
            background: #FFFFFF !important;
            border: 2.5px solid #191F28 !important;
            color: #191F28 !important;
            box-shadow: 0 12px 28px rgba(25, 31, 40, 0.08) !important;
        }
        .ax-p2-card-white * {
            color: #191F28 !important;
        }
        .ax-p2-card-white .ax-p2-pill-charcoal,
        .ax-p2-card-white .ax-p2-pill-charcoal * {
            background: #191F28 !important;
            color: #FFFFFF !important;
            font-weight: 800 !important;
        }
        .st-key-ax_p2_btn_cmp_baseline button,
        .st-key-ax_p2_btn_cmp_same button,
        .st-key-ax_p2_btn_cmp_public button,
        .st-key-vis_p3_btn_mode_1 button,
        .st-key-vis_p3_btn_mode_2 button,
        .st-key-vis_p3_btn_mode_3 button {
            height: 52px !important;
            min-height: 52px !important;
            max-height: 52px !important;
            border-radius: 14px !important;
            font-size: 14.5px !important;
            font-weight: 800 !important;
            margin: 0 !important;
        }

        /* 메인 홈 2대 핵심 카드(파랑/연보라) 수평·수직 완벽 정렬 및 동일 크기·높이 보장 */
        .ax-main-equal-card {
            height: 316px !important;
            min-height: 316px !important;
            max-height: 316px !important;
            box-sizing: border-box !important;
            border-radius: 26px !important;
            padding: 32px 32px 26px 32px !important;
            display: flex !important;
            flex-direction: column !important;
            justify-content: space-between !important;
            margin: 0 0 14px 0 !important;
            cursor: pointer !important;
            transition: transform 0.2s ease, box-shadow 0.2s ease !important;
        }
        .ax-main-equal-card:hover {
            transform: translateY(-2px) !important;
        }
        .ax-main-card-blue {
            background: linear-gradient(145deg, #0066FF 0%, #0052CC 100%) !important;
            border: 2.5px solid #0047B3 !important;
            color: #FFFFFF !important;
            box-shadow: 0 18px 38px rgba(0, 102, 255, 0.24) !important;
        }
        .ax-main-card-blue .ax-card-title,
        .ax-main-card-blue .ax-card-title *,
        .ax-main-card-blue .ax-card-desc,
        .ax-main-card-blue .ax-card-badge,
        .ax-main-card-blue .ax-card-chip {
            color: #FFFFFF !important;
        }
        /* 파랑 카드 우하단 흰색 알약 버튼: 흰색 배경(#FFFFFF) + 진한 차콜 글자(#191F28) */
        .ax-main-card-blue .ax-blue-cta-pill,
        .ax-main-card-blue .ax-blue-cta-pill *,
        .ax-blue-cta-pill,
        .ax-blue-cta-pill * {
            background-color: #FFFFFF !important;
            color: #191F28 !important;
            font-weight: 900 !important;
        }
        .ax-main-card-lavender {
            background: #EFEAFF !important;
            border: 2.5px solid #C4B5FD !important;
            color: #191F28 !important;
            box-shadow: 0 18px 38px rgba(107, 33, 255, 0.14) !important;
        }
        .ax-main-card-lavender .ax-lav-title,
        .ax-main-card-lavender .ax-lav-title *,
        .ax-main-card-lavender .ax-lav-desc {
            color: #191F28 !important;
        }
        /* 연보라 카드 내 어두운 보라색 알약(MAIN TAB 02 뱃지 및 우하단 다음 페이지 이동 버튼): 어두운 보라 배경(#4C1D95) + 밝은 흰색 글자(#FFFFFF) */
        .ax-main-card-lavender .ax-lav-badge-dark,
        .ax-main-card-lavender .ax-lav-badge-dark *,
        .ax-main-card-lavender .ax-lav-cta-dark,
        .ax-main-card-lavender .ax-lav-cta-dark *,
        .ax-lav-badge-dark,
        .ax-lav-cta-dark {
            background-color: #4C1D95 !important;
            color: #FFFFFF !important;
            font-weight: 800 !important;
        }
        /* 연보라 카드 내 좌하단 흰색 알약(PNG·JPG·WEBP, 44종 실물 키트 DB): 흰색 배경(#FFFFFF) + 진한 차콜 글자(#191F28) */
        .ax-main-card-lavender .ax-lav-chip-white,
        .ax-main-card-lavender .ax-lav-chip-white *,
        .ax-lav-chip-white {
            background-color: #FFFFFF !important;
            color: #191F28 !important;
            font-weight: 800 !important;
        }
        /* 하부 각 탭 버튼 높이 52px 완벽 통일 및 파랑 탭 안 글자 흰색 강제 */
        button[kind="primary"], .stButton > button[kind="primary"],
        [data-testid="stFormSubmitButton"] > button {
            color: #FFFFFF !important;
        }
        button[kind="primary"] p, button[kind="primary"] span,
        .stButton > button[kind="primary"] p, .stButton > button[kind="primary"] span,
        [data-testid="stFormSubmitButton"] > button p, [data-testid="stFormSubmitButton"] > button span {
            color: #FFFFFF !important;
        }
        .st-key-authed_home_hero_btn_go_upload button,
        .st-key-authed_home_hero_btn_go_vision button,
        .st-key-home_hero_btn_go_upload button,
        .st-key-home_hero_btn_go_vision button,
        .st-key-unauth_btn_tab1 button,
        .st-key-unauth_btn_tab2 button {
            height: 54px !important;
            min-height: 54px !important;
            max-height: 54px !important;
            border-radius: 16px !important;
            font-size: 15px !important;
            font-weight: 800 !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            box-sizing: border-box !important;
            margin: 0 !important;
            background: #0066FF !important;
            border: 1.5px solid #0052CC !important;
            color: #FFFFFF !important;
            box-shadow: 0 8px 20px rgba(0, 102, 255, 0.22) !important;
        }
        .st-key-authed_home_hero_btn_go_upload button *,
        .st-key-authed_home_hero_btn_go_vision button *,
        .st-key-home_hero_btn_go_upload button *,
        .st-key-home_hero_btn_go_vision button *,
        .st-key-unauth_btn_tab1 button *,
        .st-key-unauth_btn_tab2 button * {
            color: #FFFFFF !important;
            font-weight: 800 !important;
        }

        /* 상단 네이티브 GNB 헤더 카드: 흰색 배경에는 진한 텍스트(#191F28), 활성화된 어두운 탭에는 흰색 텍스트(#FFFFFF) */
        .st-key-nice_top_gnb_card {
            background: #FFFFFF !important;
            border: 1.5px solid #E5E7EB !important;
            border-radius: 20px !important;
            padding: 10px 22px !important;
            margin-bottom: 18px !important;
            box-shadow: 0 4px 14px rgba(25, 31, 40, 0.05) !important;
        }
        .st-key-gnb_native_logo_btn button {
            background: #FFFFFF !important;
            color: #191F28 !important;
            border: none !important;
            box-shadow: none !important;
            font-size: 17.5px !important;
            font-weight: 900 !important;
            letter-spacing: -0.03em !important;
            padding: 8px 10px !important;
            border-radius: 10px !important;
            text-align: left !important;
            justify-content: flex-start !important;
        }
        .st-key-gnb_native_logo_btn button * {
            color: #191F28 !important;
            font-weight: 900 !important;
        }
        .st-key-gnb_native_logo_btn button:hover {
            background: #F2F4F7 !important;
            color: #191F28 !important;
            transform: none !important;
        }
        .st-key-gnb_native_logo_btn button:hover * {
            color: #191F28 !important;
        }
        .st-key-gnb_native_tab_home button,
        .st-key-gnb_native_tab_upload button,
        .st-key-gnb_native_tab_vision button {
            border-radius: 12px !important;
            padding: 8px 12px !important;
            min-height: 42px !important;
            font-size: 14.5px !important;
            box-shadow: none !important;
            transition: all 0.15s ease !important;
        }
        /* 비활성 상단 탭: 흰색 배경(#FFFFFF) + 진한 차콜 텍스트(#191F28) */
        .st-key-gnb_native_tab_home button[kind="secondary"],
        .st-key-gnb_native_tab_upload button[kind="secondary"],
        .st-key-gnb_native_tab_vision button[kind="secondary"] {
            background: #FFFFFF !important;
            color: #191F28 !important;
            border: 1.5px solid #E5E7EB !important;
            font-weight: 800 !important;
        }
        .st-key-gnb_native_tab_home button[kind="secondary"] *,
        .st-key-gnb_native_tab_upload button[kind="secondary"] *,
        .st-key-gnb_native_tab_vision button[kind="secondary"] * {
            color: #191F28 !important;
            font-weight: 800 !important;
        }
        .st-key-gnb_native_tab_home button[kind="secondary"]:hover,
        .st-key-gnb_native_tab_upload button[kind="secondary"]:hover,
        .st-key-gnb_native_tab_vision button[kind="secondary"]:hover {
            background: #EEF4FF !important;
            color: #191F28 !important;
            border: 1.5px solid #0052CC !important;
            transform: none !important;
        }
        .st-key-gnb_native_tab_home button[kind="secondary"]:hover *,
        .st-key-gnb_native_tab_upload button[kind="secondary"]:hover *,
        .st-key-gnb_native_tab_vision button[kind="secondary"]:hover * {
            color: #191F28 !important;
        }
        /* 활성 상단 탭: 어두운 진블루 배경(#0052CC) + 밝은 흰색 텍스트(#FFFFFF) */
        .st-key-gnb_native_tab_home button[kind="primary"],
        .st-key-gnb_native_tab_upload button[kind="primary"],
        .st-key-gnb_native_tab_vision button[kind="primary"] {
            background: #0052CC !important;
            color: #FFFFFF !important;
            border: 1.5px solid #003D99 !important;
            font-weight: 900 !important;
            box-shadow: 0 4px 12px rgba(0, 82, 204, 0.22) !important;
        }
        .st-key-gnb_native_tab_home button[kind="primary"] *,
        .st-key-gnb_native_tab_upload button[kind="primary"] *,
        .st-key-gnb_native_tab_vision button[kind="primary"] * {
            color: #FFFFFF !important;
            font-weight: 900 !important;
        }
        .st-key-gnb_native_tab_home button[kind="primary"]:hover,
        .st-key-gnb_native_tab_upload button[kind="primary"]:hover,
        .st-key-gnb_native_tab_vision button[kind="primary"]:hover {
            background: #003D99 !important;
            color: #FFFFFF !important;
            border: 1.5px solid #002966 !important;
            transform: none !important;
        }
        .st-key-gnb_native_tab_home button[kind="primary"]:hover *,
        .st-key-gnb_native_tab_upload button[kind="primary"]:hover *,
        .st-key-gnb_native_tab_vision button[kind="primary"]:hover * {
            color: #FFFFFF !important;
        }

        @media (max-width: 1024px) {
            .nice-hero-grid { grid-template-columns: 1fr; }
            .nice-status-bento { grid-template-columns: 1fr 1fr; }
            .nice-banner-stack { grid-column: span 2; }
            .nice-icon-bar { grid-template-columns: repeat(4, 1fr); row-gap: 18px; }
            .nice-promo-row { grid-template-columns: 1fr; }
            .nice-benefit-grid { grid-template-columns: repeat(2, 1fr); }
            .nice-blue5-grid { grid-template-columns: repeat(3, 1fr); }
        }
        @media (max-width: 640px) {
            .nice-header-wrap { padding: 12px 16px; }
            .nice-logo-sub { display: none; }
            .nice-nav-menu { gap: 12px; width: 100%; overflow-x: auto; padding-bottom: 4px; }
            .nice-status-bento { grid-template-columns: 1fr; }
            .nice-banner-stack { grid-column: span 1; }
            .nice-icon-bar { grid-template-columns: repeat(4, 1fr); padding: 18px 12px; gap: 8px; }
            .nice-squircle { width: 48px; height: 48px; font-size: 20px; }
            .nice-icon-label { font-size: 11.5px; }
            .nice-benefit-grid { grid-template-columns: 1fr; }
            .nice-blue5-grid { grid-template-columns: repeat(2, 1fr); }
        }
        </style>
        """
    )


def inject_portal_click_bridge() -> None:
    """
    메인 화면의 HTML 카드(`[data-nav-btn="..."]`)를 클릭했을 때
    해당 기능의 Streamlit 네이티브 버튼을 즉시 자동 트리거하는 JavaScript 브릿지입니다.
    """
    curr_p = st.session_state.get("active_feature_page", "HOME")
    js_code = f"""
    <!-- nav-bridge-{curr_p} -->
    <script>
    (function() {{
        try {{
            const pDoc = window.parent.document;
            if (!pDoc) return;
            if (pDoc._niceNavHandler) {{
                pDoc.removeEventListener('click', pDoc._niceNavHandler, true);
            }}
            pDoc._niceNavHandler = function(e) {{
                const target = e.target.closest('[data-nav-btn]');
                if (!target) return;
                const btnText = (target.getAttribute('data-nav-btn') || '').trim();
                if (!btnText) return;

                const buttons = Array.from(pDoc.querySelectorAll('button'));
                let matchedBtn = buttons.find(b => ((b.textContent || b.innerText || '').trim()).includes(btnText));
                if (!matchedBtn) {{
                    const kw = btnText.slice(0, 6);
                    matchedBtn = buttons.find(b => ((b.textContent || b.innerText || '').trim()).includes(kw));
                }}
                if (matchedBtn) {{
                    e.preventDefault();
                    e.stopPropagation();
                    matchedBtn.click();
                }}
            }};
            pDoc.addEventListener('click', pDoc._niceNavHandler, true);
        }} catch (err) {{
            console.warn('Portal Nav Bridge:', err);
        }}
    }})();
    </script>
    """
    components.html(js_code, height=1)


def render_top_portal_header(
    admin_email: str = "feelingsoo@naver.com",
    user: Optional[Dict[str, Any]] = None,
    active_section: str = "audit",
) -> None:
    """
    100% Streamlit 네이티브 버튼 + on_click 즉시 콜백으로 구현된 상단 글로벌 헤더 바:
    - 상단 우측 3대 탭([AI 견적감독관 홈], [견적올리기 (적정성 진단)], [이미지로 견적받기 (비전 AI)])과
      좌측 로고([CHEIL 지키미 · AI 견적감독관])가 on_click 콜백으로 동작하여
      어느 페이지에서든 클릭 즉시 단일 패스로 해당 페이지로 전환됩니다.
    """
    is_authed = bool(user and user.get("status") == "approved")
    curr_page = st.session_state.get("active_feature_page", "HOME")

    if is_authed:
        u_name = user.get("name", "정회원")
        u_dept = user.get("department", "제일기획")
        status_pill = f'<div style="text-align:right;"><span style="display:inline-block; background:#FFFFFF; color:#191F28; border:1.5px solid #10B981; padding:6px 14px; border-radius:999px; font-size:12.5px; font-weight:800;">🟢 {u_name} ({u_dept}) 로그인됨</span></div>'
    else:
        status_pill = '<div style="text-align:right;"><a href="#nice-auth-section" style="display:inline-block; background:#191F28; color:#FFFFFF; border:1.5px solid #191F28; padding:6px 14px; border-radius:999px; font-size:12.5px; font-weight:800; text-decoration:none;">🔒 로그인 필수</a></div>'

    is_home = curr_page == "HOME"
    is_est = curr_page.startswith(("AX_", "AUDIT_"))
    is_img = curr_page.startswith("VISION_")

    with st.container(border=True, key="nice_top_gnb_card"):
        col_brand, col_tab_home, col_tab_est, col_tab_img, col_status = st.columns(
            [1.35, 0.9, 1.15, 1.2, 1.05],
            vertical_alignment="center",
        )
        with col_brand:
            st.button(
                "🟦 CHEIL 지키미 · AI 견적감독관",
                key="gnb_native_logo_btn",
                use_container_width=True,
                on_click=set_nav_page_callback,
                kwargs={"page_code": "HOME", "auto_load_mock": False, "is_authed": is_authed},
            )
        with col_tab_home:
            st.button(
                "AI 견적감독관 홈",
                key="gnb_native_tab_home",
                type="primary" if is_home else "secondary",
                use_container_width=True,
                on_click=set_nav_page_callback,
                kwargs={"page_code": "HOME", "auto_load_mock": False, "is_authed": is_authed},
            )
        with col_tab_est:
            st.button(
                "견적올리기 (적정성 진단)",
                key="gnb_native_tab_upload",
                type="primary" if is_est else "secondary",
                use_container_width=True,
                on_click=set_nav_page_callback,
                kwargs={"page_code": "AX_UPLOAD", "auto_load_mock": False, "is_authed": is_authed},
            )
        with col_tab_img:
            st.button(
                "이미지로 견적받기 (비전 AI)",
                key="gnb_native_tab_vision",
                type="primary" if is_img else "secondary",
                use_container_width=True,
                on_click=set_nav_page_callback,
                kwargs={
                    "page_code": "VISION_ESTIMATOR",
                    "auto_load_mock": False,
                    "trigger_vision_upload": True,
                    "is_authed": is_authed,
                },
            )
        with col_status:
            st.markdown(clean_html(status_pill), unsafe_allow_html=True)

    inject_portal_click_bridge()




def render_hero_status_section(
    is_authenticated: bool = False,
    score_val: str = "53",
    sub_metrics: Optional[Dict[str, str]] = None,
    baseline_title: str = "25.6억 · 44종 키트",
    baseline_sub: str = "광고주 컨펌 기준 가이드 및 6대 공인단가 연동",
    target_title: str = "내 견적 올려서 진단받기",
    target_sub: str = "클릭 시 모의견적서 자동 진단 또는 신규 엑셀(.xlsx) 업로드",
    key_prefix: str = "hero",
) -> None:
    """
    2. 본문 상단: 3열 히어로 진단 카드 + 2단 말풍선 상태 카드 + 우측 2단 파스텔 배너
    (각 카드와 타이틀 클릭 시 해당 기능 페이지로 즉시 이동!)
    """
    sm = sub_metrics or {"col1": "수량편차 분석", "col2": "단가편차 분석", "col3": "노임투입률 점검"}

    html = f"""
    <section id="sec-hero-cards">
        <div class="nice-hero-grid">
            <div class="nice-hero-card-white" style="background: linear-gradient(145deg, #0066FF 0%, #0052CC 100%); border: 2px solid #0047B3; color: #FFFFFF; box-shadow: 0 12px 28px rgba(0, 102, 255, 0.22);" data-nav-btn="내 견적 올려서 진단받기">
                <div>
                    <div style="display: inline-block; background: rgba(255,255,255,0.22); color: #FFFFFF; font-size: 12px; font-weight: 800; padding: 4px 12px; border-radius: 999px; margin-bottom: 10px;">메인 기능 1 · 양식초월 7대 공종 자동분해</div>
                    <div style="font-size: 22px; font-weight: 900; color: #FFFFFF; line-height: 1.3; margin-bottom: 8px;">
                        📤 {target_title} &gt;
                    </div>
                    <div style="font-size: 13.5px; color: rgba(255,255,255,0.9); line-height: 1.5;">
                        {target_sub}
                    </div>
                </div>
                <div style="display: flex; justify-content: space-between; align-items: flex-end; margin-top: 18px;">
                    <div style="display: flex; align-items: center; gap: 6px;">
                        <span style="width: 22px; height: 6px; border-radius: 99px; background: #FFFFFF; display: inline-block;"></span>
                        <span style="width: 6px; height: 6px; border-radius: 50%; background: rgba(255,255,255,0.5); display: inline-block;"></span>
                        <span style="font-size: 12px; color: #FFFFFF; font-weight: 800; margin-left: 2px;">바로 실행 →</span>
                    </div>
                    <div style="width: 68px; height: 68px; border-radius: 20px; background: rgba(255,255,255,0.18); border: 1px solid rgba(255,255,255,0.35); display: flex; align-items: center; justify-content: center; font-size: 32px;">
                        📊
                    </div>
                </div>
            </div>

            <div class="nice-hero-card-blue" data-nav-btn="종합진단실 열기">
                <div style="display: flex; justify-content: space-between; align-items: flex-start; gap: 12px;">
                    <div>
                        <div style="font-size: 16px; font-weight: 700; color: rgba(255,255,255,0.92); margin-bottom: 10px;">
                            내 견적 적정성 점수는?
                        </div>
                        <div style="display: flex; align-items: baseline; gap: 8px;">
                            <span style="font-family: 'Inter', 'Pretendard', sans-serif; font-size: 54px; font-weight: 900; color: #FFFFFF; line-height: 1;">{score_val}</span>
                            <span style="font-size: 22px; font-weight: 800; color: #FFFFFF;">점</span>
                            <span style="color: rgba(255,255,255,0.9); font-size: 22px; font-weight: 700; margin-left: 4px;">&gt;</span>
                        </div>
                        <div style="font-size: 12.5px; color: rgba(255,255,255,0.85); margin-top: 8px; font-weight: 600;">
                            👉 클릭 시 종합진단실 &amp; 과다청구 삭감 리포트로 이동
                        </div>
                    </div>
                    <div style="display: flex; flex-direction: column; align-items: flex-end;">
                        <div style="background: #FFFFFF; color: #191F28; font-size: 12px; font-weight: 800; padding: 6px 12px; border-radius: 12px; margin-bottom: 8px; box-shadow: 0 4px 12px rgba(0,0,0,0.12);">
                            적정성 진단하기!
                        </div>
                        <div style="width: 68px; height: 68px; border-radius: 50%; background: rgba(255,255,255,0.18); border: 2px solid rgba(255,255,255,0.35); display: flex; align-items: center; justify-content: center; font-size: 34px;">
                            🦉
                        </div>
                    </div>
                </div>
                <div class="nice-hero-bottom-tabs">
                    <div class="nice-hero-tab-cell" data-nav-btn="수량·단가분해">{sm['col1']}</div>
                    <div class="nice-hero-tab-cell" data-nav-btn="수량·단가분해">{sm['col2']}</div>
                    <div class="nice-hero-tab-cell" data-nav-btn="노임초과탐지">{sm['col3']}</div>
                </div>
            </div>

            <div class="nice-hero-card-white" style="background: #EFEAFF; border: 2px solid #C4B5FD; box-shadow: 0 12px 28px rgba(107, 33, 255, 0.12);" data-nav-btn="이미지 올려서 예상 견적받기">
                <div>
                    <div style="display: inline-block; background: #6B21FF; color: #FFFFFF; font-size: 12px; font-weight: 800; padding: 4px 12px; border-radius: 999px; margin-bottom: 10px;">
                        메인 기능 2 · 비전 AI 공간·키트 산출
                    </div>
                    <div style="display: flex; align-items: baseline; gap: 8px; margin-bottom: 8px;">
                        <span style="font-family: 'Inter', 'Pretendard', sans-serif; font-size: 22px; font-weight: 900; color: #191F28; line-height: 1.25;">📷 이미지 올려서 예상 견적받기 &gt;</span>
                    </div>
                    <div style="font-size: 13.5px; color: #4C1D95; font-weight: 500; line-height: 1.45;">
                        3D 투시도·현장 사진 한 장으로 44종 키트 DB({baseline_title}) 기반 예상 견적서(.xlsx) 즉시 산출
                    </div>
                </div>
                <div style="display: flex; justify-content: space-between; align-items: flex-end; margin-top: 14px;">
                    <span style="font-size: 12px; color: #6B21FF; font-weight: 800;">바로 실행 →</span>
                    <div style="width: 68px; height: 68px; border-radius: 20px; background: #FFFFFF; border: 1.5px solid #DDD6FE; color: #6B21FF; display: flex; align-items: center; justify-content: center; font-size: 32px; box-shadow: 0 4px 12px rgba(107, 33, 255, 0.12);">
                        📷
                    </div>
                </div>
            </div>
        </div>
    </section>
    """
    st.markdown(clean_html(html), unsafe_allow_html=True)

    # 로그인 시 상단 3열 히어로 카드 바로 아래에 각 카드를 즉시 여는 직결 버튼 배치
    if is_authenticated:
        hc1, hc2, hc3 = st.columns([1, 1.28, 1])
        with hc1:
            if st.button("📤 내 견적 올려서 진단받기 →", type="primary", use_container_width=True, key=f"{key_prefix}_btn_left"):
                navigate_to_feature("AX_UPLOAD", auto_load_mock=False)
        with hc2:
            if st.button(f"🦉 내 견적 적정성 점수({score_val}점) 종합진단실 바로가기 →", type="primary", use_container_width=True, key=f"{key_prefix}_btn_center"):
                navigate_to_feature("AUDIT_DIAGNOSTICS", auto_load_mock=True)
        with hc3:
            if st.button("📷 이미지 올려서 예상 견적받기 →", type="primary", use_container_width=True, key=f"{key_prefix}_btn_right"):
                st.session_state["v_img_mode_trigger_upload"] = True
                navigate_to_feature("VISION_ESTIMATOR", auto_load_mock=False)

    bento_html = """
    <div class="nice-status-bento">
        <div class="nice-status-card" data-nav-btn="종합진단실 열기">
            <div class="nice-floating-tooltip">예산을 보호해주세요!</div>
            <div>
                <div style="font-size: 13.5px; color: #667085; font-weight: 600; margin-bottom: 4px;">과다청구 실시간 차단</div>
                <div style="font-size: 21px; font-weight: 800; color: #191F28;">
                    감시 가동 중 <span style="font-size: 17px; color: #0066FF;">&gt;</span>
                </div>
                <div style="font-size: 12px; color: #0066FF; font-weight: 700; margin-top: 6px;">클릭하여 과다청구 항목 진단 →</div>
            </div>
            <div style="display: flex; justify-content: flex-end;">
                <div style="width: 52px; height: 52px; border-radius: 16px; background: #EDE9FE; color: #6D28D9; display: flex; align-items: center; justify-content: center; font-size: 26px;">
                    🛡️
                </div>
            </div>
        </div>

        <div class="nice-status-card" data-nav-btn="노임초과탐지">
            <div class="nice-floating-tooltip">노임을 검증해주세요!</div>
            <div>
                <div style="font-size: 13.5px; color: #667085; font-weight: 600; margin-bottom: 4px;">설치·철거 100% 초과탐지</div>
                <div style="font-size: 21px; font-weight: 800; color: #191F28;">
                    자동 검증 중 <span style="font-size: 17px; color: #0066FF;">&gt;</span>
                </div>
                <div style="font-size: 12px; color: #0066FF; font-weight: 700; margin-top: 6px;">클릭하여 인력 투입률 점검 →</div>
            </div>
            <div style="display: flex; justify-content: flex-end;">
                <div style="width: 52px; height: 52px; border-radius: 16px; background: #DBEAFE; color: #1D4ED8; display: flex; align-items: center; justify-content: center; font-size: 26px;">
                    👷
                </div>
            </div>
        </div>

        <div class="nice-banner-stack">
            <div class="nice-wide-banner" style="background: #E8F1FF; border: 1px solid #D1E3FF;" data-nav-btn="비전 AI 예상견적">
                <div>
                    <div style="font-size: 13px; color: #3B5998; font-weight: 600; margin-bottom: 3px;">비전 AI 공간 예상견적 서비스</div>
                    <div style="font-size: 18px; font-weight: 800; color: #191F28;">3D 투시도·현장 사진으로 견적 산출하기 &gt;</div>
                </div>
                <div style="width: 50px; height: 50px; border-radius: 14px; background: #FFFFFF; display: flex; align-items: center; justify-content: center; font-size: 24px; box-shadow: 0 4px 10px rgba(0, 102, 255, 0.1);">
                    📷
                </div>
            </div>
            <div class="nice-wide-banner" style="background: #EFEAFF; border: 1px solid #DFD5FF;" data-nav-btn="과거 실적 DB 학습">
                <div>
                    <div style="font-size: 13px; color: #5B21B6; font-weight: 600; margin-bottom: 3px;">기존 기준 데이터 손실 없이</div>
                    <div style="font-size: 18px; font-weight: 800; color: #191F28;">광고주 컨펌 확정견적서 DB 자산화하기 &gt;</div>
                </div>
                <div style="width: 50px; height: 50px; border-radius: 14px; background: #FFFFFF; display: flex; align-items: center; justify-content: center; font-size: 24px; box-shadow: 0 4px 10px rgba(107, 33, 255, 0.1);">
                    🧠
                </div>
            </div>
        </div>
    </div>
    """
    st.markdown(clean_html(bento_html), unsafe_allow_html=True)

    if is_authenticated:
        bc1, bc2, bc3, bc4 = st.columns(4)
        with bc1:
            if st.button("🛡️ 과다청구 차단 진단실", use_container_width=True, key=f"{key_prefix}_bento_btn_1"):
                navigate_to_feature("AUDIT_DIAGNOSTICS", auto_load_mock=True)
        with bc2:
            if st.button("👷 설치·철거 100% 초과탐지", use_container_width=True, key=f"{key_prefix}_bento_btn_2"):
                navigate_to_feature("AUDIT_LABOR", auto_load_mock=True)
        with bc3:
            if st.button("📷 3D 투시도·사진 견적 산출", use_container_width=True, key=f"{key_prefix}_bento_btn_3"):
                navigate_to_feature("VISION_ESTIMATOR", auto_load_mock=False)
        with bc4:
            if st.button("🧠 과거 실적 DB 학습 스튜디오", use_container_width=True, key=f"{key_prefix}_bento_btn_4"):
                navigate_to_feature("LEARNING_STUDIO", auto_load_mock=False)


def render_middle_portal_sections(is_authenticated: bool = False) -> None:
    """
    3. 본문 중단:
    - "이런 감리 서비스는 어떠세요?" 8열 스쿼클 아이콘 퀵 메뉴 + 직결 실행 버튼
    - 중단 슬림 프로모션 바 (모의견적서 1초 감리 체험 + 6대 공인기준)
    - "모르면 손해, 놓치면 안되는 `핵심 감리 인사이트`" 3x2 파스텔 & 퍼플 카드 + 직결 실행 버튼
    """
    html_icons = """
    <section id="sec-quick-icons">
        <h2 class="nice-section-title">이런 감리 서비스는 어떠세요? <span style="font-size: 14px; font-weight: 600; color: #0066FF;">(아이콘 또는 버튼을 클릭하면 해당 기능으로 이동합니다)</span></h2>
        <div class="nice-icon-bar">
            <div class="nice-icon-item" data-nav-btn="7대공종분해">
                <div class="nice-squircle">🧩</div>
                <span class="nice-icon-label">7대공종분해</span>
            </div>
            <div class="nice-icon-item" data-nav-btn="신호등판정">
                <div class="nice-squircle">🚦</div>
                <span class="nice-icon-label">신호등판정</span>
            </div>
            <div class="nice-icon-item" data-nav-btn="수량·단가분해">
                <div class="nice-squircle">📊</div>
                <span class="nice-icon-label">수량·단가분해</span>
            </div>
            <div class="nice-icon-item" data-nav-btn="노임초과탐지">
                <div class="nice-squircle">👷</div>
                <span class="nice-icon-label">노임초과탐지</span>
            </div>
            <div class="nice-icon-item" data-nav-btn="비전AI견적">
                <div class="nice-squircle">
                    📷
                    <span class="nice-badge-n">N</span>
                </div>
                <span class="nice-icon-label">비전AI견적</span>
            </div>
            <div class="nice-icon-item" data-nav-btn="44종키트DB">
                <div class="nice-squircle">📚</div>
                <span class="nice-icon-label">44종키트DB</span>
            </div>
            <div class="nice-icon-item" data-nav-btn="91건FAQ소명">
                <div class="nice-squircle">💬</div>
                <span class="nice-icon-label">91건FAQ소명</span>
            </div>
            <div class="nice-icon-item" data-nav-btn="공문진단서">
                <div class="nice-squircle">
                    🏛️
                    <span class="nice-badge-hot">HOT</span>
                </div>
                <span class="nice-icon-label">공문진단서</span>
            </div>
        </div>
    </section>
    """
    st.markdown(clean_html(html_icons), unsafe_allow_html=True)

    if is_authenticated:
        ic1, ic2, ic3, ic4, ic5, ic6, ic7, ic8 = st.columns(8)
        with ic1:
            if st.button("🧩 7대공종분해", use_container_width=True, key="ic_btn_1"):
                navigate_to_feature("AUDIT_CROSS", auto_load_mock=True)
        with ic2:
            if st.button("🚦 신호등판정", use_container_width=True, key="ic_btn_2"):
                navigate_to_feature("AUDIT_TRAFFIC", auto_load_mock=True)
        with ic3:
            if st.button("📊 수량·단가분해", use_container_width=True, key="ic_btn_3"):
                navigate_to_feature("AUDIT_DECOMPOSE", auto_load_mock=True)
        with ic4:
            if st.button("👷 노임초과탐지", use_container_width=True, key="ic_btn_4"):
                navigate_to_feature("AUDIT_LABOR", auto_load_mock=True)
        with ic5:
            if st.button("📷 비전AI견적", use_container_width=True, key="ic_btn_5"):
                navigate_to_feature("VISION_ESTIMATOR", auto_load_mock=False)
        with ic6:
            if st.button("📚 44종키트DB", use_container_width=True, key="ic_btn_6"):
                navigate_to_feature("VISION_LIBRARY", auto_load_mock=False)
        with ic7:
            if st.button("💬 91건FAQ소명", use_container_width=True, key="ic_btn_7"):
                navigate_to_feature("AUDIT_INQUIRY", auto_load_mock=True)
        with ic8:
            if st.button("🏛️ 공문진단서", use_container_width=True, key="ic_btn_8"):
                navigate_to_feature("AUDIT_DIAGNOSTICS", auto_load_mock=True)

    html_promo_and_insights = """
    <div class="nice-promo-row" style="margin-top: 14px;">
        <div class="nice-promo-left" data-nav-btn="7대공종분해">
            <div>
                <div style="font-size: 16px; font-weight: 800; color: #191F28;">2026 갤럭시 전시 모의견적서 샘플</div>
                <div style="font-size: 13.5px; color: #667085; margin-top: 2px;">누락된 내역서 없이 <strong style="color: #0066FF;">1초 만에 적정성 진단(53점·과다청구 7건) 확인하기 &gt;</strong></div>
            </div>
            <div style="font-size: 34px;">⚡</div>
        </div>
        <div class="nice-promo-right" data-nav-btn="6대 공인단가 기준">
            <div>
                <div style="font-size: 13px; color: #667085; font-weight: 600;">이번 프로젝트 협상 필수</div>
                <div style="font-size: 19px; font-weight: 800; color: #191F28; margin-top: 2px;">소명력 높은 6대 공인 단가 기준은? &gt;</div>
            </div>
            <div style="display: flex; align-items: center; gap: 8px;">
                <span style="background: #0066FF; color: #FFFFFF; font-size: 12px; font-weight: 800; padding: 6px 14px; border-radius: 10px;">KIDP · KOSA</span>
                <span style="background: #6B21FF; color: #FFFFFF; font-size: 12px; font-weight: 800; padding: 6px 14px; border-radius: 10px;">KBIZ · 조달청</span>
            </div>
        </div>
    </div>

    <section id="sec-insights">
        <h2 class="nice-section-title">
            모르면 손해, 놓치면 안되는 <span style="color: #0066FF;">핵심 감리 인사이트</span>
        </h2>
        <div class="nice-benefit-grid">
            <div class="nice-benefit-card" style="background: #EEF2F6; border: 1px solid #E2E8F0;" data-nav-btn="7대 공종 자동 비교리포트">
                <div>
                    <div style="font-size: 12.5px; color: #667085; font-weight: 600; margin-bottom: 8px;">목공/금속/전기/사인/집기/경비</div>
                    <div style="font-size: 19px; font-weight: 800; color: #191F28; line-height: 1.35;">
                        협력사 견적서 제출할 때<br/>7대 공종 자동 비교리포트 &gt;
                    </div>
                </div>
                <div style="display: flex; justify-content: space-between; align-items: flex-end;">
                    <span style="font-size: 12px; font-weight: 700; color: #0066FF;">클릭하여 기능 이동 →</span>
                    <span style="font-size: 36px;">📋</span>
                </div>
            </div>

            <div class="nice-benefit-card" style="background: #EEF4F6; border: 1px solid #E0ECEF;" data-nav-btn="실제 정산 단가는 얼마">
                <div>
                    <div style="font-size: 12.5px; color: #667085; font-weight: 600; margin-bottom: 8px;">#키트단가 #전시부스 #실적비교</div>
                    <div style="font-size: 19px; font-weight: 800; color: #191F28; line-height: 1.35;">
                        우리 부스와 똑같은 키트<br/>실제 정산 단가는 얼마? &gt;
                    </div>
                </div>
                <div style="display: flex; justify-content: space-between; align-items: flex-end;">
                    <span style="font-size: 12px; font-weight: 700; color: #0066FF;">클릭하여 기능 이동 →</span>
                    <span style="font-size: 36px;">🏆</span>
                </div>
            </div>

            <div class="nice-benefit-card" style="background: linear-gradient(135deg, #6B21FF 0%, #5815E0 100%); color: #FFFFFF; box-shadow: 0 8px 24px rgba(107, 33, 255, 0.22);" data-nav-btn="내 예상 실행예산은">
                <div>
                    <div style="font-size: 12.5px; color: rgba(255,255,255,0.82); font-weight: 600; margin-bottom: 8px;">비전 AI 예상견적 예측하기</div>
                    <div style="font-size: 19px; font-weight: 800; color: #FFFFFF; line-height: 1.35;">
                        3D 투시도 신규로 넣으면<br/>내 예상 실행예산은? &gt;
                    </div>
                </div>
                <div style="display: flex; justify-content: space-between; align-items: flex-end;">
                    <span style="font-size: 12px; font-weight: 700; color: #E0E7FF;">클릭하여 기능 이동 →</span>
                    <span style="font-size: 36px;">📈</span>
                </div>
            </div>

            <div class="nice-benefit-card" style="background: #EDF2F8; border: 1px solid #DCE5F2;" data-nav-btn="신호등으로 조회해보세요">
                <div>
                    <div style="font-size: 12.5px; color: #667085; font-weight: 600; margin-bottom: 8px;">무료 공공단가 적정성 조회</div>
                    <div style="font-size: 19px; font-weight: 800; color: #191F28; line-height: 1.35;">
                        나의 견적서 단가 적정성<br/>신호등으로 조회해보세요 &gt;
                    </div>
                </div>
                <div style="display: flex; justify-content: space-between; align-items: flex-end;">
                    <span style="font-size: 12px; font-weight: 700; color: #0066FF;">클릭하여 기능 이동 →</span>
                    <span style="font-size: 36px;">🧭</span>
                </div>
            </div>

            <div class="nice-benefit-card" style="background: #FDF0EA; border: 1px solid #F7DFD4;" data-nav-btn="소명 답변서가 3초 만에">
                <div>
                    <div style="font-size: 12.5px; color: #667085; font-weight: 600; margin-bottom: 8px;">91건 클라이언트 FAQ 자동대응</div>
                    <div style="font-size: 19px; font-weight: 800; color: #191F28; line-height: 1.35;">
                        광고주 단가 소명 답변서가<br/>3초 만에 도착했습니다! &gt;
                    </div>
                </div>
                <div style="display: flex; justify-content: space-between; align-items: flex-end;">
                    <span style="font-size: 12px; font-weight: 700; color: #EA580C;">클릭하여 기능 이동 →</span>
                    <span style="font-size: 36px;">🔔</span>
                </div>
            </div>

            <div class="nice-benefit-card" style="background: #FDF4E3; border: 1px solid #F5E5C6;" data-nav-btn="항목별 삭감액 정밀 진단">
                <div>
                    <div style="font-size: 12.5px; color: #667085; font-weight: 600; margin-bottom: 8px;">맞춤 단가 조정(공문형 감리 진단서)</div>
                    <div style="font-size: 19px; font-weight: 800; color: #191F28; line-height: 1.35;">
                        해결되지 않는 과다 청구<br/>항목별 삭감액 정밀 진단 &gt;
                    </div>
                </div>
                <div style="display: flex; justify-content: space-between; align-items: flex-end;">
                    <span style="font-size: 12px; font-weight: 700; color: #B45309;">클릭하여 기능 이동 →</span>
                    <span style="font-size: 36px;">🏛️</span>
                </div>
            </div>
        </div>
    </section>
    """
    st.markdown(clean_html(html_promo_and_insights), unsafe_allow_html=True)

    if is_authenticated:
        r1c1, r1c2, r1c3 = st.columns(3)
        with r1c1:
            if st.button("📋 7대 공종 자동 비교리포트 열기 →", use_container_width=True, key="ins_btn_1"):
                navigate_to_feature("AUDIT_CROSS", auto_load_mock=True)
        with r1c2:
            if st.button("🏆 44종 키트 실제 정산 단가 조회 →", use_container_width=True, key="ins_btn_2"):
                navigate_to_feature("VISION_LIBRARY", auto_load_mock=False)
        with r1c3:
            if st.button("📈 3D 투시도 내 예상 실행예산은? →", type="primary", use_container_width=True, key="ins_btn_3"):
                navigate_to_feature("VISION_ESTIMATOR", auto_load_mock=False)

        r2c1, r2c2, r2c3 = st.columns(3)
        with r2c1:
            if st.button("🧭 단가 적정성 신호등으로 조회해보세요 →", use_container_width=True, key="ins_btn_4"):
                navigate_to_feature("AUDIT_TRAFFIC", auto_load_mock=True)
        with r2c2:
            if st.button("🔔 광고주 단가 소명 답변서 3초 만에 생성 →", use_container_width=True, key="ins_btn_5"):
                navigate_to_feature("AUDIT_INQUIRY", auto_load_mock=True)
        with r2c3:
            if st.button("🏛️ 과다 청구 항목별 삭감액 정밀 진단 →", use_container_width=True, key="ins_btn_6"):
                navigate_to_feature("AUDIT_DIAGNOSTICS", auto_load_mock=True)


def render_bottom_benchmark_and_notice(admin_email: str = "feelingsoo@naver.com", is_authenticated: bool = False, key_prefix: str = "btm") -> None:
    """
    4. 본문 하단: 5열 로열 블루 공인 벤치마크 카드(클릭 시 6대 공인기준 상세 페이지 이동) + 공지 바
    """
    html = f"""
    <section id="sec-benchmarks" style="margin-top: 24px;">
        <h2 class="nice-section-title">제일기획 표준 공인 벤치마크 <span style="font-size: 14px; font-weight: 600; color: #0066FF;">(클릭 시 6대 공인 단가표 및 법령 산출식 상세 페이지로 이동)</span></h2>
        <div class="nice-blue5-grid">
            <div class="nice-blue5-card" data-nav-btn="6대 공인단가 기준">
                <div class="nice-blue5-watermark"></div>
                <div style="font-size: 11.5px; color: rgba(255,255,255,0.78); font-weight: 700; margin-bottom: 6px;">PUBLIC 01</div>
                <div style="font-size: 16.5px; font-weight: 800; line-height: 1.35;">KIDP 공인<br/>산업디자인 대가기준 &gt;</div>
            </div>
            <div class="nice-blue5-card" data-nav-btn="6대 공인단가 기준">
                <div class="nice-blue5-watermark"></div>
                <div style="font-size: 11.5px; color: rgba(255,255,255,0.78); font-weight: 700; margin-bottom: 6px;">PUBLIC 02</div>
                <div style="font-size: 16.5px; font-weight: 800; line-height: 1.35;">KOSA 공인<br/>SW기술자 평균임금 &gt;</div>
            </div>
            <div class="nice-blue5-card" data-nav-btn="6대 공인단가 기준">
                <div class="nice-blue5-watermark"></div>
                <div style="font-size: 11.5px; color: rgba(255,255,255,0.78); font-weight: 700; margin-bottom: 6px;">PUBLIC 03</div>
                <div style="font-size: 16.5px; font-weight: 800; line-height: 1.35;">KBIZ 중소제조<br/>시중노임단가 기준 &gt;</div>
            </div>
            <div class="nice-blue5-card" data-nav-btn="6대 공인단가 기준">
                <div class="nice-blue5-watermark"></div>
                <div style="font-size: 11.5px; color: rgba(255,255,255,0.78); font-weight: 700; margin-bottom: 6px;">PUBLIC 04</div>
                <div style="font-size: 16.5px; font-weight: 800; line-height: 1.35;">KENCA 엔지니어링<br/>기술자 노임단가 &gt;</div>
            </div>
            <div class="nice-blue5-card" data-nav-btn="6대 공인단가 기준">
                <div class="nice-blue5-watermark"></div>
                <div style="font-size: 11.5px; color: rgba(255,255,255,0.78); font-weight: 700; margin-bottom: 6px;">PUBLIC 05·06</div>
                <div style="font-size: 16.5px; font-weight: 800; line-height: 1.35;">조달청 나라장터 및<br/>근로기준법 할증 &gt;</div>
            </div>
        </div>

        <div class="nice-notice-bar" data-nav-btn="6대 공인단가 기준">
            <div style="display: flex; align-items: center; gap: 16px; flex-wrap: wrap;">
                <span style="font-size: 15px; font-weight: 800; color: #191F28; display: inline-flex; align-items: center; gap: 6px;">
                    <span>📢</span> <span>알려드려요 &gt;</span>
                </span>
                <span style="font-size: 14.5px; color: #667085;">
                    2026년 정부 공인 노임단가 및 44종 실물 키트 정산 백데이터 연동·모의견적서 적정성 진단 테스트 완료
                </span>
            </div>
            <span style="font-family: 'Inter', sans-serif; font-size: 13px; color: #8B95A1; font-weight: 600;">2026.11.29</span>
        </div>
    </section>
    """
    st.markdown(clean_html(html), unsafe_allow_html=True)

    if is_authenticated:
        pb1, pb2, pb3, pb4, pb5 = st.columns(5)
        with pb1:
            if st.button("🏛️ KIDP 디자인 대가기준", use_container_width=True, key=f"{key_prefix}_pb_btn_1"):
                navigate_to_feature("PUBLIC_BENCHMARKS", auto_load_mock=False)
        with pb2:
            if st.button("💻 KOSA SW기술자 임금", use_container_width=True, key=f"{key_prefix}_pb_btn_2"):
                navigate_to_feature("PUBLIC_BENCHMARKS", auto_load_mock=False)
        with pb3:
            if st.button("🏭 KBIZ 시중노임단가", use_container_width=True, key=f"{key_prefix}_pb_btn_3"):
                navigate_to_feature("PUBLIC_BENCHMARKS", auto_load_mock=False)
        with pb4:
            if st.button("⚙️ KENCA 엔지니어링 단가", use_container_width=True, key=f"{key_prefix}_pb_btn_4"):
                navigate_to_feature("PUBLIC_BENCHMARKS", auto_load_mock=False)
        with pb5:
            if st.button("⚖️ 조달청·근로기준법 기준", use_container_width=True, key=f"{key_prefix}_pb_btn_5"):
                navigate_to_feature("PUBLIC_BENCHMARKS", auto_load_mock=False)

    inject_portal_click_bridge()


def render_public_benchmarks_detail_page() -> None:
    """
    '6대 공인기준' 또는 하단 5열 로열 블루 벤치마크 카드 클릭 시 열리는
    정부 공인 6대 물가·노임 단가 기준 상세 및 산출 공식 전용 페이지입니다.
    """
    from auditor.diagnostics import OFFICIAL_BENCHMARKS

    render_page_section_header(
        eyebrow="PUBLIC STANDARD BENCHMARK KNOWLEDGE BASE",
        title="🏛️ 제일기획 표준 6대 정부 공인 물가·노임 단가 기준 및 산출 공식",
        description="견적감독관이 항목별 적정성 판정(적합 / 조건부 적합 / 비적합) 및 과다청구 삭감액 산출에 실시간으로 적용하는 6대 정부·공공기관 고시 기준과 정밀 산출 공식입니다.",
        badge_text="2025~2026 최신 공표 기준",
    )

    cols = st.columns(2)
    for idx, (key, b_info) in enumerate(OFFICIAL_BENCHMARKS.items()):
        with cols[idx % 2]:
            st.markdown(
                clean_html(
                    f"""
                    <div style="background: #FFFFFF; border: 1px solid #E5E7EB; border-top: 4px solid #0066FF; border-radius: 20px; padding: 24px 26px; margin-bottom: 18px; box-shadow: 0 4px 16px rgba(25, 31, 40, 0.04);">
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; flex-wrap: wrap; gap: 8px;">
                            <span style="background: #E8F1FF; color: #0066FF; font-size: 12px; font-weight: 800; padding: 4px 12px; border-radius: 999px;">{key}</span>
                            <a href="{b_info.get('url', '#')}" target="_blank" style="font-size: 12.5px; font-weight: 700; color: #0066FF;">공식 기관 고시 확인 ↗</a>
                        </div>
                        <div style="font-size: 19px; font-weight: 800; color: #191F28; margin-bottom: 6px;">{b_info['기관명']}</div>
                        <div style="font-size: 13px; color: #667085; font-weight: 600; margin-bottom: 12px;">📜 근거 법령: {b_info['법령근거']}</div>
                        <div style="background: #F6F7F9; border: 1px solid #E5E7EB; border-radius: 12px; padding: 12px 16px; font-size: 13.5px; color: #191F28; margin-bottom: 10px;">
                            <strong style="color: #0066FF;">• 적용 단가 기준:</strong><br/>{b_info['적용기준']}
                        </div>
                        <div style="background: #EFF6FF; border: 1px solid #DBEAFE; border-radius: 12px; padding: 10px 14px; font-size: 13px; color: #1E3A8A; margin-bottom: 10px;">
                            <strong>📐 정밀 산출 공식:</strong> <code>{b_info['산출공식']}</code>
                        </div>
                        <div style="font-size: 13.5px; color: #4E5968; line-height: 1.6;">
                            {b_info['내용']}
                        </div>
                    </div>
                    """
                ),
                unsafe_allow_html=True,
            )

    c_b1, c_b2 = st.columns(2)
    with c_b1:
        if st.button("🧪 이 6대 공인기준으로 모의견적서(갤럭시전시) 즉시 진단하기 →", type="primary", use_container_width=True, key="bench_go_audit"):
            navigate_to_feature("AUDIT_DIAGNOSTICS", auto_load_mock=True)
    with c_b2:
        if st.button("🏠 메인 포털 홈 화면으로 돌아가기", use_container_width=True, key="bench_go_home"):
            navigate_to_feature("HOME", auto_load_mock=False)


def render_page_section_header(
    eyebrow: str,
    title: str,
    description: str,
    badge_text: str = "실시간 연동",
) -> None:
    """상세 화면의 공통 헤더 카드입니다."""
    html = f"""
    <div style="background: #FFFFFF; border: 1px solid #E5E7EB; border-radius: 20px; padding: 26px 30px; margin-bottom: 22px; box-shadow: 0 4px 16px rgba(25, 31, 40, 0.04);">
        <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; margin-bottom: 8px;">
            <span style="font-size: 12.5px; font-weight: 800; color: #0066FF; letter-spacing: 0.04em;">{eyebrow}</span>
            <span style="background: #E8F1FF; color: #0066FF; font-size: 12px; font-weight: 700; padding: 4px 12px; border-radius: 999px;">● {badge_text}</span>
        </div>
        <h2 style="margin: 0 0 8px 0; font-size: clamp(22px, 2.2vw, 26px); font-weight: 800; color: #191F28;">
            {title}
        </h2>
        <p style="margin: 0; font-size: 15px; color: #667085; line-height: 1.6;">
            {description}
        </p>
    </div>
    """
    st.markdown(clean_html(html), unsafe_allow_html=True)


def render_state_card(
    kind: str = "empty",
    title: str = "데이터 대기 중",
    message: str = "",
    sub_hint: str = "",
) -> None:
    """로딩(loading), 빈 데이터(empty), 오류(error), 완료(success) 상태를 일관되게 표현하는 공통 상태 컴포넌트입니다."""
    palette = {
        "empty": ("#F8FAFC", "#E5E7EB", "#0066FF", "📂"),
        "loading": ("#EFF6FF", "#BFDBFE", "#0066FF", "⏳"),
        "error": ("#FEF2F2", "#FECACA", "#E11D48", "🚨"),
        "success": ("#ECFDF5", "#A7F3D0", "#059669", "✅"),
    }
    bg, border, accent, icon = palette.get(kind, palette["empty"])
    hint_html = f'<div style="margin-top: 10px; font-size: 13.5px; color: {accent}; font-weight: 700;">{sub_hint}</div>' if sub_hint else ""
    html = f"""
    <div style="background: {bg}; border: 1.5px solid {border}; border-radius: 20px; padding: 28px 30px; margin: 16px 0 24px 0; display: flex; align-items: flex-start; gap: 18px;">
        <div style="width: 48px; height: 48px; border-radius: 14px; background: #FFFFFF; border: 1px solid {border}; display: flex; align-items: center; justify-content: center; font-size: 24px; flex-shrink: 0;">
            {icon}
        </div>
        <div>
            <div style="font-size: 18px; font-weight: 800; color: #191F28; margin-bottom: 4px;">{title}</div>
            <div style="font-size: 14.5px; color: #667085; line-height: 1.6;">{message}</div>
            {hint_html}
        </div>
    </div>
    """
    st.markdown(clean_html(html), unsafe_allow_html=True)


def render_mogam_full_landing_sections(admin_email: str, is_authenticated: bool = False) -> None:
    render_top_portal_header(admin_email=admin_email, user=None, active_section="audit")
    render_hero_status_section(is_authenticated=is_authenticated)
    render_middle_portal_sections(is_authenticated=is_authenticated)
    render_bottom_benchmark_and_notice(admin_email=admin_email, is_authenticated=is_authenticated)


def render_mogam_footer(admin_email: str = "feelingsoo@naver.com") -> None:
    """참고 사이트(NICE지키미) 하단과 동일한 클린 화이트 코퍼레이트 푸터입니다."""
    html = f"""
    <footer class="nice-footer-wrap">
        <div style="display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 24px;">
            <div>
                <div style="display: flex; gap: 18px; flex-wrap: wrap; font-size: 13.5px; font-weight: 700; color: #191F28; margin-bottom: 16px;">
                    <span data-nav-btn="AI 견적감독관 홈" style="cursor: pointer;">서비스소개</span>
                    <span style="color: #0066FF;">대외비보안처리방침</span>
                    <span>이용약관</span>
                    <span data-nav-btn="6대 공인단가 기준" style="cursor: pointer;">6대공인단가기준고시</span>
                    <span>저작권정책</span>
                    <span>사이트맵</span>
                </div>
                <div style="font-size: 12.5px; color: #667085; line-height: 1.7;">
                    제일기획 AX 견적감독관 &nbsp;|&nbsp; 6대 공공기준(KIDP · KOSA · KENCA · KBIZ · 조달청 나라장터 · 근로기준법) 및 25.6억 44종 실물 키트 정산 아카이브 연동<br/>
                    공식 서비스 도메인: <a href="https://ax-estimate-director.onrender.com" target="_blank" style="color: #667085; text-decoration: underline;">ax-estimate-director.onrender.com</a> &nbsp;|&nbsp;
                    <a href="https://ax-estimate-supervisor.onrender.com" target="_blank" style="color: #667085; text-decoration: underline;">ax-estimate-supervisor.onrender.com</a><br/>
                    COPYRIGHT(C) 2026 CHEIL WORLDWIDE AX ESTIMATE GOVERNANCE. ALL RIGHTS RESERVED.
                </div>
            </div>
            <div style="text-align: right;">
                <div style="font-size: 13px; font-weight: 700; color: #667085; margin-bottom: 4px;">감리 보안 승인센터</div>
                <div style="font-family: 'Inter', 'Pretendard', sans-serif; font-size: 22px; font-weight: 900; color: #191F28; letter-spacing: -0.02em;">
                    24/7 AI GOVERNANCE
                </div>
                <div style="font-size: 13px; color: #0066FF; font-weight: 700; margin-top: 2px;">{admin_email}</div>
            </div>
        </div>
    </footer>
    """
    st.markdown(clean_html(html), unsafe_allow_html=True)
