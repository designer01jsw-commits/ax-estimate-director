# -*- coding: utf-8 -*-
"""
제일기획 AI 견적감독관 — NICE지키미(https://www.credit.co.kr/ib20/mnu/BZWMAN00001) 레퍼런스 기반
통합 디자인 시스템 및 공통 UI 컴포넌트 모듈 (mogam_theme.py)

[디자인 기준 토큰]
- 본문 최대 너비: 1200px
- 페이지 배경: #F6F7F9
- 카드 배경: #FFFFFF
- 주요 텍스트: #191F28
- 보조 텍스트: #667085
- 테두리: #E5E7EB
- 강조색(Brand Primary): #0066FF (Royal Blue) / 보조 포인트: #6B21FF (Vivid Purple)
- 카드 모서리: 16~20px
- 카드 내부 여백: 24~32px
- 본문 글자: 16px 전후 / 섹션 제목: 24~28px (Pretendard 한글 가독성 최적화)
"""

import base64
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, Optional
import streamlit as st

ASSETS_DIR = Path(__file__).resolve().parent.parent / "static" / "mogam"
FALLBACK_ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets" / "mogam"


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
    메인 화면과 모든 상세 페이지·팝업·탭·표·상태 화면에 일관되게 적용하는 전역 CSS입니다.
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
            --shadow-hover: 0 8px 24px rgba(25, 31, 40, 0.08);
            --shadow-blue: 0 10px 28px rgba(0, 102, 255, 0.22);

            /* 기존 템플릿 호환 변수 */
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

        /* Streamlit 기본 크롬 정리 */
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

        /* 본문 최대 너비 약 1200px */
        .block-container {
            max-width: 1200px !important;
            padding-top: 0.75rem !important;
            padding-left: clamp(16px, 3vw, 32px) !important;
            padding-right: clamp(16px, 3vw, 32px) !important;
            padding-bottom: 4rem !important;
            margin: 0 auto !important;
        }

        /* 타이포그래피 위계 (섹션 제목 24~28px, 본문 16px 전후) */
        h1, h2, h3, h4, h5, h6 {
            font-family: 'Pretendard', 'Inter', sans-serif !important;
            color: var(--text-primary) !important;
            font-weight: 800 !important;
            letter-spacing: -0.025em !important;
            line-height: 1.3 !important;
        }
        h1 {
            font-size: clamp(24px, 2.6vw, 30px) !important;
        }
        h2 {
            font-size: clamp(22px, 2.2vw, 26px) !important;
            margin-top: 28px !important;
            margin-bottom: 14px !important;
        }
        h3 {
            font-size: clamp(18px, 1.8vw, 21px) !important;
        }

        /* 키보드 접근성 포커스 링 (Focus-Visible) */
        a:focus-visible, button:focus-visible, input:focus-visible, select:focus-visible, textarea:focus-visible {
            outline: 2.5px solid var(--brand-primary) !important;
            outline-offset: 2px !important;
        }

        /* 1. 상단 헤더 (Top Utility + Main Brand GNB) */
        .nice-header-wrap {
            background: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: var(--radius-card);
            padding: 14px 28px 18px 28px;
            margin-bottom: 24px;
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
            transition: color 0.15s ease;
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
            gap: 24px;
            flex-wrap: wrap;
        }
        .nice-nav-item {
            font-size: 15px;
            font-weight: 700;
            color: var(--text-primary) !important;
            text-decoration: none !important;
            padding: 6px 2px;
            border-bottom: 2.5px solid transparent;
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
            font-size: 14px;
            font-weight: 700;
            padding: 8px 16px;
            border-radius: var(--radius-pill);
        }

        /* 2. 본문 상단: 3열 히어로 진단 카드 그리드 */
        .nice-hero-grid {
            display: grid;
            grid-template-columns: 1fr 1.28fr 1fr;
            gap: 20px;
            margin-bottom: 26px;
            align-items: stretch;
        }
        .nice-hero-card-white {
            background: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: var(--radius-card);
            padding: 28px 26px 24px 26px;
            box-shadow: var(--shadow-subtle);
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            min-height: 270px;
            position: relative;
            overflow: hidden;
            transition: transform 0.2s ease, box-shadow 0.2s ease;
        }
        .nice-hero-card-white:hover {
            transform: translateY(-3px);
            box-shadow: var(--shadow-hover);
        }
        .nice-hero-card-blue {
            background: linear-gradient(145deg, #0066FF 0%, #0052CC 100%);
            border: none;
            border-radius: var(--radius-card);
            padding: 28px 28px 0 28px;
            box-shadow: var(--shadow-blue);
            color: #FFFFFF;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            min-height: 270px;
            position: relative;
            overflow: hidden;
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
            padding: 13px 6px;
            font-size: 13.5px;
            font-weight: 700;
            color: rgba(255, 255, 255, 0.95);
            border-right: 1px solid rgba(255, 255, 255, 0.18);
        }
        .nice-hero-tab-cell:last-child {
            border-right: none;
        }

        /* 3. 본문 상단 2열: 말풍선 툴팁 상태 카드 2개 + 우측 파스텔 배너 2단 스택 */
        .nice-status-bento {
            display: grid;
            grid-template-columns: 0.55fr 0.55fr 1.1fr;
            gap: 20px;
            margin-bottom: 36px;
            padding-top: 12px;
            align-items: stretch;
        }
        .nice-status-card {
            background: #F2F4F7;
            border: 1px solid var(--border-color);
            border-radius: var(--radius-card);
            padding: 28px 24px 22px 24px;
            position: relative;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            min-height: 196px;
            transition: transform 0.2s ease, background 0.2s ease;
        }
        .nice-status-card:hover {
            background: var(--bg-card);
            transform: translateY(-2px);
            box-shadow: var(--shadow-subtle);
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
            gap: 16px;
            justify-content: space-between;
        }
        .nice-wide-banner {
            border-radius: var(--radius-card);
            padding: 20px 26px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            min-height: 90px;
            text-decoration: none !important;
            transition: transform 0.2s ease, box-shadow 0.2s ease;
        }
        .nice-wide-banner:hover {
            transform: translateY(-2px);
            box-shadow: var(--shadow-subtle);
        }

        /* 4. 본문 중단: "이런 감리 서비스는 어떠세요?" 8열 스쿼클 아이콘 바 */
        .nice-section-title {
            font-size: clamp(20px, 2vw, 24px);
            font-weight: 800;
            color: var(--text-primary);
            letter-spacing: -0.025em;
            margin: 0 0 18px 0;
        }
        .nice-icon-bar {
            background: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: var(--radius-card);
            padding: 26px 24px;
            margin-bottom: 24px;
            box-shadow: var(--shadow-subtle);
            display: grid;
            grid-template-columns: repeat(8, 1fr);
            gap: 12px;
        }
        .nice-icon-item {
            display: flex;
            flex-direction: column;
            align-items: center;
            text-align: center;
            gap: 10px;
            text-decoration: none !important;
            position: relative;
            padding: 6px 4px;
            border-radius: 14px;
            transition: transform 0.18s ease, background 0.18s ease;
        }
        .nice-icon-item:hover {
            transform: translateY(-3px);
            background: var(--bg-page);
        }
        .nice-squircle {
            width: 58px;
            height: 58px;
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
            font-weight: 600;
            color: var(--text-primary);
            line-height: 1.3;
        }

        /* 5. 중단 슬림 프로모션 바 (좌측 텍스트 안내 + 우측 소프트 배너) */
        .nice-promo-row {
            display: grid;
            grid-template-columns: 0.72fr 1.28fr;
            gap: 20px;
            margin-bottom: 36px;
            align-items: stretch;
        }
        .nice-promo-left {
            background: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: var(--radius-card);
            padding: 22px 26px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            box-shadow: var(--shadow-subtle);
        }
        .nice-promo-right {
            background: linear-gradient(90deg, #F1F4F9 0%, #E8EFFA 100%);
            border: 1px solid #DCE6F5;
            border-radius: var(--radius-card);
            padding: 22px 28px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        /* 6. 본문 중단: "모르면 손해, 놓치면 안되는 핵심 감리 인사이트" 3x2 파스텔 & 퍼플 그리드 */
        .nice-benefit-grid {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 20px;
            margin-bottom: 40px;
        }
        .nice-benefit-card {
            border-radius: var(--radius-card);
            padding: 26px 26px 22px 26px;
            min-height: 188px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            position: relative;
            overflow: hidden;
            transition: transform 0.2s ease, box-shadow 0.2s ease;
        }
        .nice-benefit-card:hover {
            transform: translateY(-3px);
            box-shadow: var(--shadow-hover);
        }

        /* 7. 본문 하단: 5열 로열 블루 솔리드 카드 + 알려드려요 공지 바 + 화이트 푸터 */
        .nice-blue5-grid {
            display: grid;
            grid-template-columns: repeat(5, 1fr);
            gap: 14px;
            margin-bottom: 24px;
        }
        .nice-blue5-card {
            background: linear-gradient(160deg, #0066FF 0%, #0052CC 100%);
            color: #FFFFFF;
            border-radius: 18px;
            padding: 28px 18px;
            min-height: 168px;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            text-align: center;
            position: relative;
            overflow: hidden;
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
            margin-bottom: 36px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 16px;
            flex-wrap: wrap;
            box-shadow: var(--shadow-subtle);
        }
        .nice-footer-wrap {
            background: var(--bg-card);
            border-top: 1px solid var(--border-color);
            border-radius: var(--radius-card);
            padding: 36px 32px;
            margin-top: 48px;
            box-shadow: var(--shadow-subtle);
        }

        /* 8. 공통 서브페이지/팝업/탭/입력/표/버튼 컴포넌트 통일 */
        [data-testid="stSidebar"] {
            background-color: var(--bg-card) !important;
            border-right: 1px solid var(--border-color) !important;
        }
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h2,
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h3 {
            color: var(--brand-primary) !important;
            font-size: 13.5px !important;
            font-weight: 800 !important;
            margin-top: 14px !important;
            margin-bottom: 6px !important;
        }

        /* 공통 버튼 (Primary = #0066FF Royal Blue, Secondary = #FFFFFF with #E5E7EB border) */
        button[kind="primary"], .stButton > button[kind="primary"],
        [data-testid="stFormSubmitButton"] > button {
            background: var(--brand-primary) !important;
            color: #FFFFFF !important;
            border-radius: 14px !important;
            padding: 12px 24px !important;
            min-height: 46px !important;
            font-size: 15px !important;
            font-weight: 700 !important;
            border: 1px solid var(--brand-primary) !important;
            box-shadow: 0 4px 12px rgba(0, 102, 255, 0.2) !important;
            transition: all 0.18s ease !important;
        }
        button[kind="primary"]:hover, .stButton > button[kind="primary"]:hover,
        [data-testid="stFormSubmitButton"] > button:hover {
            background: var(--brand-primary-hover) !important;
            border-color: var(--brand-primary-hover) !important;
            transform: translateY(-1px) !important;
        }
        button[kind="secondary"], .stButton > button, .stDownloadButton > button {
            background-color: var(--bg-card) !important;
            color: var(--text-primary) !important;
            border-radius: 14px !important;
            padding: 11px 22px !important;
            min-height: 44px !important;
            font-size: 14.5px !important;
            font-weight: 700 !important;
            border: 1px solid var(--border-color) !important;
            box-shadow: var(--shadow-subtle) !important;
            transition: all 0.18s ease !important;
        }
        button[kind="secondary"]:hover, .stButton > button:hover, .stDownloadButton > button:hover {
            border-color: var(--brand-primary) !important;
            color: var(--brand-primary) !important;
            background-color: var(--brand-primary-soft) !important;
        }

        /* 공통 입력창 & 라벨 가독성 강화 */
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

        /* 공통 탭 네비게이션 (라운드 카드형 탭 바) */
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
            font-weight: 700 !important;
            color: var(--text-secondary) !important;
            background: transparent !important;
            border: none !important;
            white-space: nowrap !important;
        }
        .stTabs [aria-selected="true"] {
            background: var(--brand-primary) !important;
            color: #FFFFFF !important;
            font-weight: 800 !important;
            box-shadow: 0 4px 12px rgba(0, 102, 255, 0.22) !important;
        }
        .stTabs [data-baseweb="tab-border"], .stTabs [data-baseweb="tab-highlight"] {
            display: none !important;
        }

        /* 공통 메트릭, 표(DataFrame), 팝업/아코디언(Expander), 알림(Alert) */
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
        div[data-testid="stExpander"] summary {
            font-size: 15px !important;
            font-weight: 700 !important;
            color: var(--text-primary) !important;
            padding: 16px 20px !important;
        }
        div[data-testid="stAlert"] {
            background-color: var(--bg-card) !important;
            border: 1px solid var(--border-color) !important;
            border-left: 4px solid var(--brand-primary) !important;
            border-radius: var(--radius-md) !important;
            color: var(--text-primary) !important;
            box-shadow: var(--shadow-subtle) !important;
        }

        /* 기존 클래스 호환 (모서리 20px, 여백 24~32px 통일) */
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
        .mc-chip-blue, .mc-chip-ink, .mc-chip-black {
            background: var(--brand-primary-soft);
            color: var(--brand-primary);
        }
        .mc-chip-green {
            background: #ECFDF5;
            color: #059669;
        }
        .mc-chip-orange {
            background: #FFF7ED;
            color: #EA580C;
        }
        .mc-chip-violet {
            background: var(--brand-purple-soft);
            color: var(--brand-purple);
        }
        .mc-chip-gray {
            background: var(--bg-subtle);
            color: var(--text-secondary);
        }

        /* 반응형 브레이크포인트 (PC 1440px / 태블릿 768px / 모바일 390px) */
        @media (max-width: 1024px) {
            .nice-hero-grid {
                grid-template-columns: 1fr;
            }
            .nice-status-bento {
                grid-template-columns: 1fr 1fr;
            }
            .nice-banner-stack {
                grid-column: span 2;
            }
            .nice-icon-bar {
                grid-template-columns: repeat(4, 1fr);
                row-gap: 18px;
            }
            .nice-promo-row {
                grid-template-columns: 1fr;
            }
            .nice-benefit-grid {
                grid-template-columns: repeat(2, 1fr);
            }
            .nice-blue5-grid {
                grid-template-columns: repeat(3, 1fr);
            }
        }
        @media (max-width: 640px) {
            .nice-header-wrap {
                padding: 12px 16px;
            }
            .nice-logo-sub {
                display: none;
            }
            .nice-nav-menu {
                gap: 12px;
                width: 100%;
                overflow-x: auto;
                padding-bottom: 4px;
            }
            .nice-status-bento {
                grid-template-columns: 1fr;
            }
            .nice-banner-stack {
                grid-column: span 1;
            }
            .nice-icon-bar {
                grid-template-columns: repeat(4, 1fr);
                padding: 18px 12px;
                gap: 8px;
            }
            .nice-squircle {
                width: 48px;
                height: 48px;
                font-size: 20px;
            }
            .nice-icon-label {
                font-size: 11.5px;
            }
            .nice-benefit-grid {
                grid-template-columns: 1fr;
            }
            .nice-blue5-grid {
                grid-template-columns: repeat(2, 1fr);
            }
        }
        </style>
        """
    )


def render_top_portal_header(
    admin_email: str = "feelingsoo@naver.com",
    user: Optional[Dict[str, Any]] = None,
    active_section: str = "audit",
) -> None:
    """
    1. 상단: 브랜드 로고(CHEIL 지키미 · AI 견적감독관), 주요 메뉴, 계정 및 보조 메뉴를 렌더링합니다.
    """
    is_authed = bool(user and user.get("status") == "approved")
    if is_authed:
        u_name = user.get("name", "정회원")
        u_dept = user.get("department", "제일기획")
        util_html = f"""
        <span style="color: #059669; font-weight: 700;">● {u_name} ({u_dept}) 보안인증됨</span>
        <span style="color: #D0D5DD;">|</span>
        <span class="nice-util-link">승인관리자: {admin_email}</span>
        <span style="color: #D0D5DD;">|</span>
        <a href="https://ax-estimate-supervisor.onrender.com" target="_blank" class="nice-util-link">공식도메인 ↗</a>
        """
    else:
        util_html = f"""
        <a href="#nice-auth-section" class="nice-util-link" style="font-weight: 700; color: #191F28 !important;">로그인</a>
        <span style="color: #D0D5DD;">|</span>
        <a href="#nice-auth-section" class="nice-util-link">회원가입 신청</a>
        <span style="color: #D0D5DD;">|</span>
        <span class="nice-util-link">관리자 승인센터 ({admin_email})</span>
        """

    c_audit = "nice-nav-item active" if active_section == "audit" else "nice-nav-item"
    c_vision = "nice-nav-item active" if active_section == "vision" else "nice-nav-item"
    c_learn = "nice-nav-item active" if active_section == "learning" else "nice-nav-item"

    html = f"""
    <header class="nice-header-wrap">
        <div class="nice-util-bar">
            {util_html}
        </div>
        <div class="nice-gnb-row">
            <a href="#top" class="nice-logo-box">
                <span class="nice-logo-badge">CHEIL</span>
                <span class="nice-logo-text">지키미</span>
                <span class="nice-logo-sub">AI 견적감독관</span>
            </a>
            <nav class="nice-nav-menu" aria-label="주요 서비스 메뉴">
                <a href="#sec-hero-cards" class="{c_audit}">정밀 견적감리</a>
                <a href="#sec-quick-icons" class="{c_vision}">비전 AI 예상견적</a>
                <a href="#sec-insights" class="{c_learn}">실적 DB 자산화</a>
                <a href="#sec-benchmarks" class="nice-nav-item">6대 공인기준</a>
            </nav>
            <div class="nice-menu-right">
                <span class="nice-allmenu-pill">
                    <span>{'전체메뉴 ☰' if is_authed else '보안인증 게이트 🔒'}</span>
                    <span style="color: #0066FF; font-weight: 900;">🔍</span>
                </span>
            </div>
        </div>
    </header>
    """
    st.markdown(clean_html(html), unsafe_allow_html=True)


def render_hero_status_section(
    is_authenticated: bool = False,
    score_val: str = "?",
    sub_metrics: Optional[Dict[str, str]] = None,
    baseline_title: str = "25.6억 · 44종 키트",
    baseline_sub: str = "광고주 컨펌 기준 가이드 및 6대 공인단가 연동",
    target_title: str = "신규 견적서 등록하기",
    target_sub: str = "비교할 엑셀(.xlsx) 내역서 또는 샘플 선택",
) -> None:
    """
    2. 본문 상단: 참고 사이트(NICE지키미)의 3열 히어로 진단 카드(`내 견적 적정성 점수는? ? 점 >`) 및
    2단 말풍선 상태 요약 카드 + 우측 2단 파스텔 배너를 렌더링합니다.
    """
    sm = sub_metrics or {"col1": "수량편차", "col2": "단가편차", "col3": "노임투입률"}
    anchor_href = "#workspace-main" if is_authenticated else "#nice-auth-section"

    html = f"""
    <section id="sec-hero-cards">
        <div class="nice-hero-grid">
            <div class="nice-hero-card-white">
                <div>
                    <div style="font-size: 13.5px; font-weight: 600; color: #667085; margin-bottom: 6px;">양식초월 7대 공종 자동분해</div>
                    <div style="font-size: 22px; font-weight: 800; color: #191F28; line-height: 1.3; margin-bottom: 8px;">
                        {target_title}
                    </div>
                    <div style="font-size: 13.5px; color: #667085; line-height: 1.5;">
                        {target_sub}
                    </div>
                </div>
                <div style="display: flex; justify-content: space-between; align-items: flex-end; margin-top: 18px;">
                    <div style="display: flex; align-items: center; gap: 6px;">
                        <span style="width: 22px; height: 6px; border-radius: 99px; background: #191F28; display: inline-block;"></span>
                        <span style="width: 6px; height: 6px; border-radius: 50%; background: #D0D5DD; display: inline-block;"></span>
                        <span style="font-size: 11px; color: #667085; font-weight: 700; margin-left: 2px;">STEP 1·2</span>
                    </div>
                    <div style="width: 76px; height: 76px; border-radius: 20px; background: #EFF6FF; border: 1px solid #DBEAFE; display: flex; align-items: center; justify-content: center; font-size: 36px;">
                        🔐
                    </div>
                </div>
            </div>

            <div class="nice-hero-card-blue">
                <div style="display: flex; justify-content: space-between; align-items: flex-start; gap: 12px;">
                    <div>
                        <div style="font-size: 16px; font-weight: 700; color: rgba(255,255,255,0.92); margin-bottom: 10px;">
                            내 견적 적정성 점수는?
                        </div>
                        <div style="display: flex; align-items: baseline; gap: 8px;">
                            <span style="font-family: 'Inter', 'Pretendard', sans-serif; font-size: 54px; font-weight: 900; color: #FFFFFF; line-height: 1;">{score_val}</span>
                            <span style="font-size: 22px; font-weight: 800; color: #FFFFFF;">점</span>
                            <a href="{anchor_href}" style="color: rgba(255,255,255,0.85) !important; font-size: 22px; font-weight: 700; text-decoration: none !important; margin-left: 4px;">&gt;</a>
                        </div>
                    </div>
                    <div style="display: flex; flex-direction: column; align-items: flex-end;">
                        <div style="background: #FFFFFF; color: #191F28; font-size: 12px; font-weight: 800; padding: 6px 12px; border-radius: 12px; margin-bottom: 8px; box-shadow: 0 4px 12px rgba(0,0,0,0.12);">
                            적정성 진단하기!
                        </div>
                        <div style="width: 72px; height: 72px; border-radius: 50%; background: rgba(255,255,255,0.18); border: 2px solid rgba(255,255,255,0.35); display: flex; align-items: center; justify-content: center; font-size: 36px;">
                            🦉
                        </div>
                    </div>
                </div>
                <div class="nice-hero-bottom-tabs">
                    <div class="nice-hero-tab-cell">{sm['col1']}</div>
                    <div class="nice-hero-tab-cell">{sm['col2']}</div>
                    <div class="nice-hero-tab-cell">{sm['col3']}</div>
                </div>
            </div>

            <div class="nice-hero-card-white">
                <div>
                    <div style="font-size: 15px; font-weight: 700; color: #191F28; margin-bottom: 8px;">
                        내 기준 예산 그룹은?
                    </div>
                    <div style="display: flex; align-items: baseline; gap: 8px; margin-bottom: 12px;">
                        <span style="font-family: 'Inter', 'Pretendard', sans-serif; font-size: 30px; font-weight: 900; color: #191F28; line-height: 1.15;">{baseline_title}</span>
                        <a href="{anchor_href}" style="color: #667085 !important; font-size: 20px; font-weight: 700; text-decoration: none !important;">&gt;</a>
                    </div>
                </div>
                <div style="display: flex; justify-content: flex-end; margin-bottom: 12px;">
                    <div style="width: 68px; height: 68px; border-radius: 50%; background: linear-gradient(135deg, #3B82F6 0%, #1D4ED8 100%); color: #FFFFFF; display: flex; align-items: center; justify-content: center; font-family: 'Inter', sans-serif; font-size: 28px; font-weight: 900; box-shadow: 0 6px 16px rgba(29, 78, 216, 0.25);">
                        ₩
                    </div>
                </div>
                <div style="border-top: 1px solid #F2F4F7; padding-top: 12px; text-align: center; font-size: 13px; color: #667085; font-weight: 500;">
                    {baseline_sub}
                </div>
            </div>
        </div>

        <div class="nice-status-bento">
            <div class="nice-status-card">
                <div class="nice-floating-tooltip">예산을 보호해주세요!</div>
                <div>
                    <div style="font-size: 13.5px; color: #667085; font-weight: 600; margin-bottom: 4px;">과다청구 실시간 차단</div>
                    <div style="font-size: 21px; font-weight: 800; color: #191F28;">
                        감시 가동 중 <span style="font-size: 17px; color: #667085;">&gt;</span>
                    </div>
                </div>
                <div style="display: flex; justify-content: flex-end;">
                    <div style="width: 56px; height: 56px; border-radius: 16px; background: #EDE9FE; color: #6D28D9; display: flex; align-items: center; justify-content: center; font-size: 28px;">
                        🛡️
                    </div>
                </div>
            </div>

            <div class="nice-status-card">
                <div class="nice-floating-tooltip">노임을 검증해주세요!</div>
                <div>
                    <div style="font-size: 13.5px; color: #667085; font-weight: 600; margin-bottom: 4px;">설치·철거 100% 초과탐지</div>
                    <div style="font-size: 21px; font-weight: 800; color: #191F28;">
                        자동 검증 중 <span style="font-size: 17px; color: #667085;">&gt;</span>
                    </div>
                </div>
                <div style="display: flex; justify-content: flex-end;">
                    <div style="width: 56px; height: 56px; border-radius: 16px; background: #DBEAFE; color: #1D4ED8; display: flex; align-items: center; justify-content: center; font-size: 28px;">
                        👷
                    </div>
                </div>
            </div>

            <div class="nice-banner-stack">
                <a href="{anchor_href}" class="nice-wide-banner" style="background: #E8F1FF; border: 1px solid #D1E3FF;">
                    <div>
                        <div style="font-size: 13px; color: #3B5998; font-weight: 600; margin-bottom: 3px;">비전 AI 공간 예상견적 서비스</div>
                        <div style="font-size: 18px; font-weight: 800; color: #191F28;">3D 투시도·현장 사진으로 견적 산출하기</div>
                    </div>
                    <div style="width: 52px; height: 52px; border-radius: 14px; background: #FFFFFF; display: flex; align-items: center; justify-content: center; font-size: 26px; box-shadow: 0 4px 10px rgba(0, 102, 255, 0.1);">
                        📷
                    </div>
                </a>
                <a href="{anchor_href}" class="nice-wide-banner" style="background: #EFEAFF; border: 1px solid #DFD5FF;">
                    <div>
                        <div style="font-size: 13px; color: #5B21B6; font-weight: 600; margin-bottom: 3px;">기존 기준 데이터 손실 없이</div>
                        <div style="font-size: 18px; font-weight: 800; color: #191F28;">광고주 컨펌 확정견적서 DB 자산화하기</div>
                    </div>
                    <div style="width: 52px; height: 52px; border-radius: 14px; background: #FFFFFF; display: flex; align-items: center; justify-content: center; font-size: 26px; box-shadow: 0 4px 10px rgba(107, 33, 255, 0.1);">
                        🧠
                    </div>
                </a>
            </div>
        </div>
    </section>
    """
    st.markdown(clean_html(html), unsafe_allow_html=True)


def render_middle_portal_sections(is_authenticated: bool = False) -> None:
    """
    3. 본문 중단:
    - "이런 감리 서비스는 어떠세요?" 8열 스쿼클 아이콘 퀵 메뉴 (`N`, `HOT` 배지)
    - 중단 슬림 프로모션 바 (샘플 1분 체험 안내 + 6대 공인기준 배너)
    - "모르면 손해, 놓치면 안되는 `핵심 감리 인사이트`" 3x2 파스텔 & 비비드 퍼플 카드 그리드
    """
    anchor_href = "#workspace-main" if is_authenticated else "#nice-auth-section"

    html = f"""
    <section id="sec-quick-icons">
        <h2 class="nice-section-title">이런 감리 서비스는 어떠세요?</h2>
        <div class="nice-icon-bar">
            <a href="{anchor_href}" class="nice-icon-item">
                <div class="nice-squircle">🧩</div>
                <span class="nice-icon-label">7대공종분해</span>
            </a>
            <a href="{anchor_href}" class="nice-icon-item">
                <div class="nice-squircle">🚦</div>
                <span class="nice-icon-label">신호등판정</span>
            </a>
            <a href="{anchor_href}" class="nice-icon-item">
                <div class="nice-squircle">📊</div>
                <span class="nice-icon-label">수량·단가분해</span>
            </a>
            <a href="{anchor_href}" class="nice-icon-item">
                <div class="nice-squircle">👷</div>
                <span class="nice-icon-label">노임초과탐지</span>
            </a>
            <a href="{anchor_href}" class="nice-icon-item">
                <div class="nice-squircle">
                    📷
                    <span class="nice-badge-n">N</span>
                </div>
                <span class="nice-icon-label">비전AI견적</span>
            </a>
            <a href="{anchor_href}" class="nice-icon-item">
                <div class="nice-squircle">📚</div>
                <span class="nice-icon-label">44종키트DB</span>
            </a>
            <a href="{anchor_href}" class="nice-icon-item">
                <div class="nice-squircle">💬</div>
                <span class="nice-icon-label">91건FAQ소명</span>
            </a>
            <a href="{anchor_href}" class="nice-icon-item">
                <div class="nice-squircle">
                    🏛️
                    <span class="nice-badge-hot">HOT</span>
                </div>
                <span class="nice-icon-label">공문진단서</span>
            </a>
        </div>

        <div class="nice-promo-row">
            <div class="nice-promo-left">
                <div>
                    <div style="font-size: 16px; font-weight: 800; color: #191F28;">홍대점 전시 변경내역서 샘플</div>
                    <div style="font-size: 13.5px; color: #667085; margin-top: 2px;">누락된 내역서 없이 <strong style="color: #0066FF;">1초 만에 감리 확인하기 &gt;</strong></div>
                </div>
                <div style="font-size: 34px;">⚡</div>
            </div>
            <div class="nice-promo-right">
                <div>
                    <div style="font-size: 13px; color: #667085; font-weight: 600;">이번 프로젝트 협상 필수</div>
                    <div style="font-size: 19px; font-weight: 800; color: #191F28; margin-top: 2px;">소명력 높은 6대 공인 단가 기준은?</div>
                </div>
                <div style="display: flex; align-items: center; gap: 8px;">
                    <span style="background: #0066FF; color: #FFFFFF; font-size: 12px; font-weight: 800; padding: 6px 14px; border-radius: 10px;">KIDP · KOSA</span>
                    <span style="background: #6B21FF; color: #FFFFFF; font-size: 12px; font-weight: 800; padding: 6px 14px; border-radius: 10px;">KBIZ · 조달청</span>
                </div>
            </div>
        </div>
    </section>

    <section id="sec-insights">
        <h2 class="nice-section-title">
            모르면 손해, 놓치면 안되는 <span style="color: #0066FF;">핵심 감리 인사이트</span>
        </h2>
        <div class="nice-benefit-grid">
            <div class="nice-benefit-card" style="background: #EEF2F6; border: 1px solid #E2E8F0;">
                <div>
                    <div style="font-size: 12.5px; color: #667085; font-weight: 600; margin-bottom: 8px;">목공/금속/전기/사인/집기/경비</div>
                    <div style="font-size: 19px; font-weight: 800; color: #191F28; line-height: 1.35;">
                        협력사 견적서 제출할 때<br/>7대 공종 자동 비교리포트
                    </div>
                </div>
                <div style="display: flex; justify-content: flex-end; font-size: 38px;">📋</div>
            </div>

            <div class="nice-benefit-card" style="background: #EEF4F6; border: 1px solid #E0ECEF;">
                <div>
                    <div style="font-size: 12.5px; color: #667085; font-weight: 600; margin-bottom: 8px;">#키트단가 #전시부스 #실적비교</div>
                    <div style="font-size: 19px; font-weight: 800; color: #191F28; line-height: 1.35;">
                        우리 부스와 똑같은 키트<br/>실제 정산 단가는 얼마?
                    </div>
                </div>
                <div style="display: flex; justify-content: flex-end; font-size: 38px;">🏆</div>
            </div>

            <div class="nice-benefit-card" style="background: linear-gradient(135deg, #6B21FF 0%, #5815E0 100%); color: #FFFFFF; box-shadow: 0 8px 24px rgba(107, 33, 255, 0.22);">
                <div>
                    <div style="font-size: 12.5px; color: rgba(255,255,255,0.82); font-weight: 600; margin-bottom: 8px;">비전 AI 예상견적 예측하기</div>
                    <div style="font-size: 19px; font-weight: 800; color: #FFFFFF; line-height: 1.35;">
                        3D 투시도 신규로 넣으면<br/>내 예상 실행예산은?
                    </div>
                </div>
                <div style="display: flex; justify-content: flex-end; font-size: 38px;">📈</div>
            </div>

            <div class="nice-benefit-card" style="background: #EDF2F8; border: 1px solid #DCE5F2;">
                <div>
                    <div style="font-size: 12.5px; color: #667085; font-weight: 600; margin-bottom: 8px;">무료 공공단가 적정성 조회</div>
                    <div style="font-size: 19px; font-weight: 800; color: #191F28; line-height: 1.35;">
                        나의 견적서 단가 적정성<br/>신호등으로 조회해보세요
                    </div>
                </div>
                <div style="display: flex; justify-content: flex-end; font-size: 38px;">🧭</div>
            </div>

            <div class="nice-benefit-card" style="background: #FDF0EA; border: 1px solid #F7DFD4;">
                <div>
                    <div style="font-size: 12.5px; color: #667085; font-weight: 600; margin-bottom: 8px;">91건 클라이언트 FAQ 자동대응</div>
                    <div style="font-size: 19px; font-weight: 800; color: #191F28; line-height: 1.35;">
                        광고주 단가 소명 답변서가<br/>3초 만에 도착했습니다!
                    </div>
                </div>
                <div style="display: flex; justify-content: flex-end; font-size: 38px;">🔔</div>
            </div>

            <div class="nice-benefit-card" style="background: #FDF4E3; border: 1px solid #F5E5C6;">
                <div>
                    <div style="font-size: 12.5px; color: #667085; font-weight: 600; margin-bottom: 8px;">맞춤 단가 조정(공문형 감리 진단서)</div>
                    <div style="font-size: 19px; font-weight: 800; color: #191F28; line-height: 1.35;">
                        해결되지 않는 과다 청구<br/>항목별 삭감액 정밀 진단
                    </div>
                </div>
                <div style="display: flex; justify-content: flex-end; font-size: 38px;">🏛️</div>
            </div>
        </div>
    </section>
    """
    st.markdown(clean_html(html), unsafe_allow_html=True)


def render_bottom_benchmark_and_notice(admin_email: str = "feelingsoo@naver.com") -> None:
    """
    4. 본문 하단:
    - "제일기획 표준 6대 공인 벤치마크" 5열 로열 블루 솔리드 카드
    - `📢 알려드려요 >` 한 줄 공지사항 바
    """
    html = f"""
    <section id="sec-benchmarks">
        <h2 class="nice-section-title">제일기획 표준 공인 벤치마크</h2>
        <div class="nice-blue5-grid">
            <div class="nice-blue5-card">
                <div class="nice-blue5-watermark"></div>
                <div style="font-size: 11.5px; color: rgba(255,255,255,0.78); font-weight: 700; margin-bottom: 6px;">PUBLIC 01</div>
                <div style="font-size: 16.5px; font-weight: 800; line-height: 1.35;">KIDP 공인<br/>산업디자인 대가기준</div>
            </div>
            <div class="nice-blue5-card">
                <div class="nice-blue5-watermark"></div>
                <div style="font-size: 11.5px; color: rgba(255,255,255,0.78); font-weight: 700; margin-bottom: 6px;">PUBLIC 02</div>
                <div style="font-size: 16.5px; font-weight: 800; line-height: 1.35;">KOSA 공인<br/>SW기술자 평균임금</div>
            </div>
            <div class="nice-blue5-card">
                <div class="nice-blue5-watermark"></div>
                <div style="font-size: 11.5px; color: rgba(255,255,255,0.78); font-weight: 700; margin-bottom: 6px;">PUBLIC 03</div>
                <div style="font-size: 16.5px; font-weight: 800; line-height: 1.35;">KBIZ 중소제조<br/>시중노임단가 기준</div>
            </div>
            <div class="nice-blue5-card">
                <div class="nice-blue5-watermark"></div>
                <div style="font-size: 11.5px; color: rgba(255,255,255,0.78); font-weight: 700; margin-bottom: 6px;">PUBLIC 04</div>
                <div style="font-size: 16.5px; font-weight: 800; line-height: 1.35;">KENCA 엔지니어링<br/>기술자 노임단가</div>
            </div>
            <div class="nice-blue5-card">
                <div class="nice-blue5-watermark"></div>
                <div style="font-size: 11.5px; color: rgba(255,255,255,0.78); font-weight: 700; margin-bottom: 6px;">PUBLIC 05·06</div>
                <div style="font-size: 16.5px; font-weight: 800; line-height: 1.35;">조달청 나라장터 및<br/>근로기준법 할증</div>
            </div>
        </div>

        <div class="nice-notice-bar">
            <div style="display: flex; align-items: center; gap: 16px; flex-wrap: wrap;">
                <span style="font-size: 15px; font-weight: 800; color: #191F28; display: inline-flex; align-items: center; gap: 6px;">
                    <span>📢</span> <span>알려드려요 &gt;</span>
                </span>
                <span style="font-size: 14.5px; color: #667085;">
                    2026년 정부 공인 노임단가 및 44종 실물 키트 정산 백데이터 연동·회원제 보안승인(`{admin_email}`) 적용 완료
                </span>
            </div>
            <span style="font-family: 'Inter', sans-serif; font-size: 13px; color: #8B95A1; font-weight: 600;">2026.11.26</span>
        </div>
    </section>
    """
    st.markdown(clean_html(html), unsafe_allow_html=True)


def render_page_section_header(
    eyebrow: str,
    title: str,
    description: str,
    badge_text: str = "실시간 연동",
) -> None:
    """상세 화면(비전 AI, 실적 학습 스튜디오, 9대 감리 탭)의 공통 헤더 카드입니다."""
    html = f"""
    <div style="background: #FFFFFF; border: 1px solid #E5E7EB; border-radius: 20px; padding: 26px 30px; margin-bottom: 22px; box-shadow: 0 4px 16px rgba(25, 31, 40, 0.04);">
        <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; margin-bottom: 8px;">
            <span style="font-size: 12.5px; font-weight: 800; color: #0066FF; letter-spacing: 0.04em;">{eyebrow}</span>
            <span style="background: #E8F1FF; color: #0066FF; font-size: 12px; font-weight: 700; padding: 4px 12px; border-radius: 999px;">● {badge_text}</span>
        </div>
        <h2 style="margin: 0 0 8px 0 !important; font-size: clamp(22px, 2.2vw, 26px) !important; font-weight: 800 !important; color: #191F28 !important;">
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
    """
    로딩(loading), 빈 데이터(empty), 오류(error), 완료(success) 상태를 일관되게 표현하는 공통 상태 컴포넌트입니다.
    """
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
    """
    비로그인 및 메인 포털 진입 시 상단 헤더 + 본문 상단(3열 진단 카드 & 2단 상태 카드) +
    본문 중단(8열 아이콘 바 & 3x2 인사이트 그리드) + 본문 하단(5열 공인 벤치마크 & 알려드려요 공지 바)을 렌더링합니다.
    """
    render_top_portal_header(admin_email=admin_email, user=None, active_section="audit")
    render_hero_status_section(is_authenticated=is_authenticated)
    render_middle_portal_sections(is_authenticated=is_authenticated)
    render_bottom_benchmark_and_notice(admin_email=admin_email)


def render_mogam_footer(admin_email: str = "feelingsoo@naver.com") -> None:
    """참고 사이트(NICE지키미) 하단과 동일한 클린 화이트 코퍼레이트 푸터입니다."""
    html = f"""
    <footer class="nice-footer-wrap">
        <div style="display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 24px;">
            <div>
                <div style="display: flex; gap: 18px; flex-wrap: wrap; font-size: 13.5px; font-weight: 700; color: #191F28; margin-bottom: 16px;">
                    <span>서비스소개</span>
                    <span style="color: #0066FF;">대외비보안처리방침</span>
                    <span>이용약관</span>
                    <span>6대공인단가기준고시</span>
                    <span>저작권정책</span>
                    <span>사이트맵</span>
                </div>
                <div style="font-size: 12.5px; color: #667085; line-height: 1.7;">
                    제일기획 AX 견적감독관 &nbsp;|&nbsp; 6대 공공기준(KIDP · KOSA · KENCA · KBIZ · 조달청 나라장터 · 근로기준법) 및 25.6억 44종 실물 키트 정산 아카이브 연동<br/>
                    공식 서비스 도메인: <a href="https://ax-estimate-director.onrender.com" target="_blank" style="color: #667085 !important; text-decoration: underline !important;">ax-estimate-director.onrender.com</a> &nbsp;|&nbsp;
                    <a href="https://ax-estimate-supervisor.onrender.com" target="_blank" style="color: #667085 !important; text-decoration: underline !important;">ax-estimate-supervisor.onrender.com</a><br/>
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
