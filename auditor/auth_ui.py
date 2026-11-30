# -*- coding: utf-8 -*-
"""
제일기획 AX 견적감독관 — NICE지키미(https://www.credit.co.kr/ib20/mnu/BZWMAN00001) 스타일
메인 포털 화면 & 회원가입·관리자 이메일 승인·아이디 찾기·비밀번호 재설정 UI (auth_ui.py)
"""

import urllib.parse
from typing import Any, Dict
import streamlit as st

from auditor.auth import (
    ADMIN_EMAIL,
    SITE_DOMAINS,
    authenticate_member,
    register_member_application,
    verify_and_process_email_action,
    get_user_status,
    list_all_members,
    admin_update_member_status,
    load_smtp_config,
    save_smtp_config,
    send_signup_approval_email,
    build_action_urls,
    find_member_id_secure,
    request_password_reset_secure,
    verify_otp_and_complete_password_reset,
    admin_approve_pending_password_reset,
)
from auditor.mogam_theme import (
    clean_html as _clean_html,
    render_top_portal_header,
    render_hero_status_section,
    render_middle_portal_sections,
    render_bottom_benchmark_and_notice,
    render_mogam_footer,
    render_state_card,
)


def _get_query_param(key: str) -> str:
    """Streamlit 버전에 관계없이 URL 쿼리 파라미터를 안전하게 추출합니다."""
    try:
        val = st.query_params.get(key, "")
        if isinstance(val, list):
            return str(val[0]) if val else ""
        return str(val or "")
    except Exception:
        try:
            qp = st.experimental_get_query_params()
            vals = qp.get(key, [""])
            return str(vals[0]) if vals else ""
        except Exception:
            return ""


def _clear_query_params() -> None:
    try:
        st.query_params.clear()
    except Exception:
        try:
            st.experimental_set_query_params()
        except Exception:
            pass


def _render_email_action_screen(action: str, payload: str, sig: str) -> None:
    """
    관리자(feelingsoo@naver.com)가 가입신청 또는 비밀번호 재설정 이메일 내
    원클릭 링크(approve / reject / reset_pw)를 클릭하여 접속했을 때 실행되는 처리 화면입니다.
    """
    cache_key = f"email_action_done_{sig[:16]}_{action}"
    if cache_key not in st.session_state:
        ok, msg, record = verify_and_process_email_action(action=action, payload_b64=payload, sig=sig)
        st.session_state[cache_key] = (ok, msg, record)
    else:
        ok, msg, record = st.session_state[cache_key]

    is_positive = action in ("approve", "reset_pw")
    badge_color = "#0066FF" if (ok and is_positive) else ("#E11D48" if not ok else "#D97706")
    badge_bg = "#E8F1FF" if (ok and is_positive) else "#FEF2F2"
    icon_str = "🔑" if (ok and action == "reset_pw") else ("✅" if (ok and is_positive) else ("🚫" if ok else "⚠️"))

    if action == "reset_pw":
        title_str = "원클릭 [비밀번호 재설정 승인] 완료" if ok else "비밀번호 재설정 링크 검증 실패"
        status_pill = "비밀번호 변경 완료 (PASSWORD RESET)" if ok else "검증 오류"
    elif action == "approve":
        title_str = "관리자 이메일 원클릭 [가입 승인] 완료" if ok else "이메일 승인 링크 검증 실패"
        status_pill = "승인 완료 (APPROVED)" if ok else "검증 오류"
    else:
        title_str = "관리자 이메일 원클릭 [가입 반려] 완료" if ok else "이메일 반려 링크 검증 실패"
        status_pill = "반려 처리됨 (REJECTED)" if ok else "검증 오류"

    detail_html = ""
    if record:
        detail_html = f"""
        <div style="background: #F6F7F9; border: 1px solid #E5E7EB; border-radius: 16px; padding: 24px 26px; margin-bottom: 24px;">
            <div style="font-size: 13px; font-weight: 800; color: #0066FF; margin-bottom: 12px;">
                신청인 상세 정보 및 보안 처리 내역
            </div>
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 12px; font-size: 14.5px;">
                <div><span style="color: #667085;">성명 / 직급:</span> <strong style="color: #191F28; margin-left: 6px;">{record.get('name', '-')} ({record.get('position', '프로')})</strong></div>
                <div><span style="color: #667085;">소속 부서/팀:</span> <strong style="color: #191F28; margin-left: 6px;">{record.get('department', '-')}</strong></div>
                <div><span style="color: #667085;">연락처:</span> <strong style="color: #191F28; margin-left: 6px;">{record.get('phone', '-')}</strong></div>
                <div><span style="color: #667085;">이메일(ID):</span> <strong style="color: #0066FF; margin-left: 6px;">{record.get('email', '-')}</strong></div>
                <div><span style="color: #667085;">최종 상태:</span> <strong style="color: {badge_color}; margin-left: 6px;">{record.get('status', '').upper()}</strong></div>
            </div>
            <div style="margin-top: 14px; font-size: 13px; color: #667085; line-height: 1.6;">
                • 처리 시각: {record.get('password_reset_at') or record.get('approved_at') or '-'}<br/>
                • 이제 두 공식 사이트(<strong>ax-estimate-director</strong> 및 <strong>ax-estimate-supervisor</strong>)에서 모두 로그인하여 시스템을 이용할 수 있습니다.
            </div>
        </div>
        """

    st.markdown(
        _clean_html(
            f"""
            <div style="max-width: 780px; margin: 36px auto; padding: 36px 40px; border: 1px solid #E5E7EB; border-radius: 20px; background: #FFFFFF; box-shadow: 0 4px 16px rgba(25, 31, 40, 0.04);">
                <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 16px; flex-wrap: wrap; gap: 12px;">
                    <span style="font-size: 12.5px; font-weight: 800; color: #0066FF;">
                        관리자 이메일 원클릭 인증센터
                    </span>
                    <span style="background: {badge_bg}; color: {badge_color}; padding: 5px 14px; border-radius: 999px; font-size: 12.5px; font-weight: 800;">
                        {icon_str} {status_pill}
                    </span>
                </div>
                <h2 style="margin: 0 0 12px 0 !important; font-size: 26px !important; font-weight: 800 !important; color: #191F28 !important;">
                    {title_str}
                </h2>
                <p style="font-size: 15.5px; color: #667085; line-height: 1.65; margin-bottom: 24px;">
                    {msg}
                </p>
                {detail_html}
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        if st.button("로그인 및 메인 화면으로 이동", type="primary", use_container_width=True):
            _clear_query_params()
            st.rerun()


def render_sidebar_auth_Widget(user: Dict[str, Any]) -> None:
    """로그인 완료 후 좌측 사이드바 상단에 표시되는 인증 회원 정보 및 관리자 승인 콘솔입니다."""
    is_admin = (user.get("role") == "admin") or (user.get("email", "").lower() == ADMIN_EMAIL.lower())
    role_badge = "🛡️ 총괄 관리자" if is_admin else "✅ 승인 정회원"

    st.sidebar.markdown(
        _clean_html(
            f"""
            <div style="background: #FFFFFF; border: 1px solid #E5E7EB; border-radius: 16px; padding: 16px 18px; margin-bottom: 12px; box-shadow: 0 4px 12px rgba(25, 31, 40, 0.03);">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                    <span style="font-size: 11.5px; font-weight: 800; color: #0066FF; background: #E8F1FF; padding: 3px 10px; border-radius: 999px;">{role_badge}</span>
                    <span style="font-size: 11.5px; font-weight: 700; color: #059669;">● 접속 중</span>
                </div>
                <div style="font-size: 15.5px; font-weight: 800; color: #191F28;">{user.get('name', '회원')} <span style="font-size: 12.5px; font-weight: 500; color: #667085;">({user.get('department', '-')})</span></div>
                <div style="font-size: 12.5px; color: #667085; margin-top: 2px;">{user.get('email', '')}</div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

    if st.sidebar.button("로그아웃 (보안 세션 종료)", use_container_width=True, key="btn_sidebar_logout"):
        st.session_state.pop("authenticated_user", None)
        st.rerun()

    if is_admin:
        all_members = list_all_members()
        pending_list = [m for m in all_members if m.get("status") == "pending"]
        pw_reset_list = [m for m in all_members if m.get("pending_pw_reset")]
        total_alerts = len(pending_list) + len(pw_reset_list)
        pending_badge = f" ({total_alerts}건 대기)" if total_alerts else ""

        with st.sidebar.expander(f"🛡️ 관리자 회원 승인·메일 센터{pending_badge}", expanded=bool(total_alerts)):
            st.caption(f"수신 관리자 메일: `{ADMIN_EMAIL}`")
            if pending_list:
                st.markdown(f"**⏳ 가입 승인 대기 회원 ({len(pending_list)}명)**")
                for pm in pending_list:
                    em = pm.get("email", "")
                    st.markdown(
                        _clean_html(
                            f"""
                            <div style="background:#F6F7F9; border:1px solid #E5E7EB; border-radius: 12px; padding:12px 14px; margin-bottom:8px; font-size:13px;">
                                <strong style="color:#191F28;">{pm.get('name')}</strong> <span style="color:#667085;">({pm.get('department')} / {pm.get('position', '프로')})</span><br/>
                                <span style="color:#0066FF; font-weight:700;">{em}</span> · {pm.get('phone', '-')}<br/>
                                <span style="color:#4E5968;">사유: {pm.get('reason', '-')}</span><br/>
                                <span style="color:#8B95A1; font-size:11.5px;">신청: {pm.get('created_at', '-')}</span>
                            </div>
                            """
                        ),
                        unsafe_allow_html=True,
                    )
                    c_app, c_rej = st.columns(2)
                    with c_app:
                        if st.button("승인", key=f"adm_app_{em}", type="primary", use_container_width=True):
                            ok, msg = admin_update_member_status(em, "approve")
                            if ok:
                                st.success(msg)
                                st.rerun()
                    with c_rej:
                        if st.button("반려", key=f"adm_rej_{em}", use_container_width=True):
                            ok, msg = admin_update_member_status(em, "reject")
                            if ok:
                                st.warning(msg)
                                st.rerun()
            else:
                st.info("현재 승인 대기 중인 신규 가입신청이 없습니다.")

            if pw_reset_list:
                st.markdown("---")
                st.markdown(f"**🔑 비밀번호 재설정 승인 대기 ({len(pw_reset_list)}명)**")
                for rm in pw_reset_list:
                    rem = rm.get("email", "")
                    req_info = rm.get("pending_pw_reset", {})
                    st.caption(f"🔑 **{rm.get('name')}** (`{rem}`) · 요청: {req_info.get('requested_at', '-')}")
                    if st.button(f"새 비밀번호 변경 승인 ({rm.get('name')})", key=f"adm_pw_app_{rem}", type="primary", use_container_width=True):
                        ok_pw, msg_pw = admin_approve_pending_password_reset(rem)
                        if ok_pw:
                            st.success(msg_pw)
                            st.rerun()

            st.markdown("---")
            st.markdown("**📋 전체 회원 현황**")
            for m in all_members:
                em = m.get("email", "")
                st_code = m.get("status", "pending")
                st_icon = "✅" if st_code == "approved" else ("⏳" if st_code == "pending" else "❌")
                st.caption(f"{st_icon} **{m.get('name')}** ({m.get('department')}) · `{em}` [{st_code}]")
                if em.lower() != ADMIN_EMAIL.lower():
                    if st_code == "approved":
                        if st.button(f"권한 회수 ({m.get('name')})", key=f"adm_revoke_{em}", use_container_width=True):
                            admin_update_member_status(em, "reject")
                            st.rerun()
                    elif st_code == "rejected":
                        if st.button(f"재승인 ({m.get('name')})", key=f"adm_reapp_{em}", use_container_width=True):
                            admin_update_member_status(em, "approve")
                            st.rerun()

            st.markdown("---")
            st.markdown("**📧 자동 메일 발송 설정 (네이버 SMTP)**")
            st.caption(
                f"기본값으로 HTTPS 메일 릴레이(`{ADMIN_EMAIL}`)가 작동하며, "
                "네이버 메일 앱 비밀번호(또는 로그인 비밀번호)를 등록하면 네이버 공식 SMTP(`smtp.naver.com`)로 즉시 발송됩니다."
            )
            smtp_cfg = load_smtp_config()
            smtp_pw_input = st.text_input(
                "feelingsoo@naver.com SMTP 비밀번호",
                value=smtp_cfg.get("smtp_password", ""),
                type="password",
                help="네이버 메일 > 환경설정 > POP3/IMAP 설정에서 'POP3/SMTP 사용함' 활성화 후 비밀번호를 입력하면 100% 실시간 직발송됩니다.",
                key="adm_smtp_pw_input",
            )
            col_s1, col_s2 = st.columns(2)
            with col_s1:
                if st.button("설정 저장", use_container_width=True, key="btn_save_smtp"):
                    save_smtp_config(
                        smtp_host="smtp.naver.com",
                        smtp_port=465,
                        smtp_user=ADMIN_EMAIL,
                        smtp_password=smtp_pw_input.strip(),
                    )
                    st.success("SMTP 설정이 저장되었습니다.")
            with col_s2:
                if st.button("테스트 메일 발송", use_container_width=True, key="btn_test_email"):
                    test_rec = {
                        "email": "test_applicant@cheil.com",
                        "name": "홍길동 (테스트 신청자)",
                        "department": "제일기획 BX익스피리언스팀",
                        "position": "선임프로",
                        "phone": "010-1234-5678",
                        "reason": "관리자 승인 메일 발송 연동 테스트",
                        "password_hash": "test",
                        "salt": "test",
                        "created_at": "방금 전",
                    }
                    ok_mail, msg_mail, _ = send_signup_approval_email(test_rec)
                    if ok_mail:
                        st.success(f"발송 성공: {msg_mail}")
                    else:
                        st.warning(msg_mail)


def enforce_authentication_gate() -> bool:
    """
    사이트 최상단 보안 게이트 및 NICE지키미 레퍼런스 기반 메인 포털 화면.
    """
    # 1. 이메일 내 원클릭 [승인 / 반려 / 비밀번호 재설정] 링크 접속 여부 확인
    auth_action = _get_query_param("auth_action")
    payload = _get_query_param("payload")
    sig = _get_query_param("sig")

    if auth_action in ("approve", "reject", "reset_pw") and payload and sig:
        _render_email_action_screen(auth_action, payload, sig)
        return False

    # 2. 이미 로그인된 세션 확인
    auth_user = st.session_state.get("authenticated_user")
    if auth_user and isinstance(auth_user, dict) and auth_user.get("status") == "approved":
        render_sidebar_auth_Widget(auth_user)
        return True

    # 3. 미인증 사용자: 좌측 사이드바를 숨기고 1200px 메인 포털 레이아웃 노출
    st.markdown(
        _clean_html(
            """
            <style>
                [data-testid="stSidebar"],
                [data-testid="collapsedControl"],
                [data-testid="stSidebarCollapseButton"] {
                    display: none !important;
                }
            </style>
            """
        ),
        unsafe_allow_html=True,
    )

    # [1. 상단] 심플 헤더
    render_top_portal_header(admin_email=ADMIN_EMAIL, user=None, active_section="audit")

    if "unauth_view_mode" not in st.session_state:
        st.session_state["unauth_view_mode"] = "MAIN_3_ONLY"

    login_notice = st.session_state.pop("login_required_notice", None)
    if login_notice:
        st.warning(login_notice)

    # ==========================================================================
    # [A] 메인 홈 첫 장 (오직 1.로그인 · 2.견적올리기 · 3.이미지로 견적받기 3가지만 노출!)
    # ==========================================================================
    if st.session_state["unauth_view_mode"] == "MAIN_3_ONLY":
        st.markdown(
            _clean_html(
                """
                <div style="max-width: 1100px; margin: 4px auto 20px auto; text-align: center;">
                    <h1 style="margin: 0 0 8px 0 !important; font-size: clamp(26px, 3vw, 34px) !important; font-weight: 900 !important; color: #191F28 !important; letter-spacing: -0.025em;">
                        CHEIL 지키미 · AI 견적감독관
                    </h1>
                    <p style="margin: 0 auto; font-size: 15.5px; font-weight: 600; color: #191F28;">
                        먼저 로그인하신 후 원하시는 메인 기능 탭을 클릭해 다음 페이지에서 기능을 이용해 주세요.
                    </p>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )

        # 1) 상단 2대 핵심 기능 탭 카드 (진블루 / 연보라 박스 크기 316px 완벽 통일 + 하부 탭 높이 54px 통일 + 파랑 카드 내 흰색 텍스트)
        c_tab1, c_tab2 = st.columns(2, gap="large", vertical_alignment="top")
        with c_tab1:
            st.markdown(
                _clean_html(
                    """
                    <div class="ax-main-equal-card ax-main-card-blue" data-nav-btn="내 견적 올려서 진단받기 (로그인 후 다음 페이지 이동)">
                        <div>
                            <div style="display: flex; justify-content: space-between; align-items: center; height: 54px; margin-bottom: 18px;">
                                <span class="ax-card-badge" style="display: inline-flex; align-items: center; height: 34px; background: rgba(255, 255, 255, 0.22); color: #FFFFFF !important; border: 1px solid rgba(255, 255, 255, 0.38); font-size: 13px; font-weight: 800; padding: 0 16px; border-radius: 999px;">
                                    MAIN TAB 01 · 견적올리기
                                </span>
                                <div style="width: 54px; height: 54px; border-radius: 16px; background: rgba(255, 255, 255, 0.18); border: 1px solid rgba(255, 255, 255, 0.35); display: flex; align-items: center; justify-content: center; font-size: 28px; flex-shrink: 0;">
                                    📤
                                </div>
                            </div>
                            <div class="ax-card-title" style="height: 36px; display: flex; align-items: center; margin: 0 0 12px 0; font-size: 27px; font-weight: 900; color: #FFFFFF !important; letter-spacing: -0.025em; line-height: 1.2;">
                                <span style="color: #FFFFFF !important;">내 견적 올려서 진단받기 &gt;</span>
                            </div>
                            <div class="ax-card-desc" style="height: 76px; margin: 0; font-size: 15px; color: #FFFFFF !important; opacity: 0.95; line-height: 1.62; overflow: hidden;">
                                검토할 견적서(PDF · XLSX · XLS · CSV)를 올리면 AI가 세부 항목을 분해하고, 공공기관 단가와 비교하여 적정성 검토 보고서까지 자동으로 작성합니다.
                            </div>
                        </div>
                        <div style="display: flex; justify-content: space-between; align-items: center; height: 50px; padding-top: 14px; border-top: 1px solid rgba(255, 255, 255, 0.24); box-sizing: border-box;">
                            <div style="display: flex; gap: 8px; align-items: center;">
                                <span class="ax-card-chip" style="display: inline-flex; align-items: center; height: 30px; background: rgba(255,255,255,0.22); color: #FFFFFF !important; padding: 0 12px; border-radius: 999px; font-size: 12px; font-weight: 800;">PDF · XLSX · CSV</span>
                                <span class="ax-card-chip" style="display: inline-flex; align-items: center; height: 30px; background: rgba(255,255,255,0.22); color: #FFFFFF !important; padding: 0 12px; border-radius: 999px; font-size: 12px; font-weight: 800;">공공단가 비교</span>
                            </div>
                            <span class="ax-blue-cta-pill" style="display: inline-flex; align-items: center; height: 34px; background: #FFFFFF; color: #191F28 !important; padding: 0 16px; border-radius: 999px; font-size: 13px; font-weight: 900;">다음 페이지로 이동 →</span>
                        </div>
                    </div>
                    """
                ),
                unsafe_allow_html=True,
            )
            if st.button("📤 견적올리기 — 내 견적 올려서 진단받기 시작 →", type="primary", use_container_width=True, key="unauth_btn_tab1"):
                st.session_state["post_login_target_page"] = "AX_UPLOAD"
                st.warning("🔒 아래 로그인 창에서 먼저 로그인하시면 [내 견적 올려서 진단받기] 페이지로 즉시 이동합니다.")

        with c_tab2:
            st.markdown(
                _clean_html(
                    """
                    <div class="ax-main-equal-card ax-main-card-lavender" data-nav-btn="이미지 올려서 예상 견적받기 (로그인 후 다음 페이지 이동)">
                        <div>
                            <div style="display: flex; justify-content: space-between; align-items: center; height: 54px; margin-bottom: 18px;">
                                <span style="display: inline-flex; align-items: center; height: 34px; background: #4C1D95; color: #FFFFFF !important; font-size: 13px; font-weight: 800; padding: 0 16px; border-radius: 999px;">
                                    MAIN TAB 02 · 이미지로 견적받기
                                </span>
                                <div style="width: 54px; height: 54px; border-radius: 16px; background: #FFFFFF; border: 1.5px solid #DDD6FE; display: flex; align-items: center; justify-content: center; font-size: 28px; box-shadow: 0 4px 12px rgba(107, 33, 255, 0.12); flex-shrink: 0;">
                                    📷
                                </div>
                            </div>
                            <div style="height: 36px; display: flex; align-items: center; margin: 0 0 12px 0; font-size: 27px; font-weight: 900; color: #191F28 !important; letter-spacing: -0.025em; line-height: 1.2;">
                                <span style="color: #191F28 !important;">이미지 올려서 예상 견적받기 &gt;</span>
                            </div>
                            <div style="height: 76px; margin: 0; font-size: 15px; color: #191F28 !important; font-weight: 600; line-height: 1.62; overflow: hidden;">
                                전시 부스 3D 투시도 · 현장 사진 · 키트 이미지를 올리면 비전 AI가 공간·자재 사양을 인식하여 44종 실물 정산 DB 및 공인 단가 기반 예상 견적서(.xlsx)를 산출합니다.
                            </div>
                        </div>
                        <div style="display: flex; justify-content: space-between; align-items: center; height: 50px; padding-top: 14px; border-top: 1px solid #DDD6FE; box-sizing: border-box;">
                            <div style="display: flex; gap: 8px; align-items: center;">
                                <span style="display: inline-flex; align-items: center; height: 30px; background: #FFFFFF; color: #191F28 !important; border: 1.5px solid #C4B5FD; padding: 0 12px; border-radius: 999px; font-size: 12px; font-weight: 800;">PNG · JPG · WEBP</span>
                                <span style="display: inline-flex; align-items: center; height: 30px; background: #FFFFFF; color: #191F28 !important; border: 1.5px solid #C4B5FD; padding: 0 12px; border-radius: 999px; font-size: 12px; font-weight: 800;">44종 실물 키트 DB</span>
                            </div>
                            <span style="display: inline-flex; align-items: center; height: 34px; background: #4C1D95; color: #FFFFFF !important; padding: 0 16px; border-radius: 999px; font-size: 13px; font-weight: 900;">다음 페이지로 이동 →</span>
                        </div>
                    </div>
                    """
                ),
                unsafe_allow_html=True,
            )
            if st.button("📷 이미지로 견적받기 — 이미지 올려서 예상 견적받기 시작 →", type="primary", use_container_width=True, key="unauth_btn_tab2"):
                st.session_state["post_login_target_page"] = "VISION_ESTIMATOR"
                st.session_state["v_img_mode_trigger_upload"] = True
                st.warning("🔒 아래 로그인 창에서 먼저 로그인하시면 [이미지 올려서 예상 견적받기] 페이지로 즉시 이동합니다.")

        st.markdown("<div style='height: 18px;'></div>", unsafe_allow_html=True)

        # 2) 메인 기능 3: 깔끔한 단일 로그인 카드 (하단 가입신청/계정찾기는 다음 페이지로 분리)
        _, login_center_col, _ = st.columns([0.35, 1.3, 0.35])
        with login_center_col:
            st.markdown(
                _clean_html(
                    """
                    <div id="nice-auth-section" style="background: #FFFFFF; border: 2px solid #0066FF; border-radius: 22px; padding: 22px 26px 8px 26px; margin-bottom: 10px; box-shadow: 0 10px 28px rgba(0, 102, 255, 0.08);">
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
                            <span style="background: #0052CC; color: #FFFFFF !important; font-size: 12px; font-weight: 800; padding: 4px 12px; border-radius: 999px;">🔐 메인 기능 3 · 회원 로그인</span>
                            <span style="font-size: 12.5px; color: #191F28; font-weight: 800;">승인 회원 전용</span>
                        </div>
                        <div style="font-size: 20px; font-weight: 900; color: #191F28;">보안 로그인</div>
                    </div>
                    """
                ),
                unsafe_allow_html=True,
            )
            with st.form("form_member_login_minimal", clear_on_submit=False):
                login_email = st.text_input(
                    "이메일 아이디 (Email ID)",
                    placeholder="예: name@cheil.com 또는 feelingsoo@naver.com",
                )
                login_pw = st.text_input(
                    "비밀번호 (Password)",
                    type="password",
                    placeholder="비밀번호를 입력하세요",
                )
                submitted_login = st.form_submit_button("🔐 로그인하여 서비스 시작하기", type="primary", use_container_width=True)

            if submitted_login:
                ok_auth, msg_auth, user_rec = authenticate_member(login_email, login_pw)
                if ok_auth and user_rec:
                    st.session_state["authenticated_user"] = user_rec
                    target_after = st.session_state.pop("post_login_target_page", "HOME")
                    st.session_state["active_feature_page"] = target_after
                    st.success(msg_auth)
                    st.rerun()
                else:
                    st.error(msg_auth)

            if st.button("📝 회원가입 신청 · 🔑 아이디/비밀번호 찾기 (다음 페이지로 이동) →", use_container_width=True, key="btn_go_account_subpage"):
                st.session_state["unauth_view_mode"] = "ACCOUNT_SUBPAGE"
                st.rerun()

        st.markdown("<div style='height: 24px;'></div>", unsafe_allow_html=True)
        render_mogam_footer(admin_email=ADMIN_EMAIL)
        return False

    # ==========================================================================
    # [B] 다음 페이지: 회원가입 신청 · 아이디/비밀번호 찾기 · 승인 상태 조회 전용 서브 페이지
    # ==========================================================================
    if st.button("🏠 ← 메인 홈 첫 페이지(로그인 · 견적올리기 · 이미지로 견적받기)로 돌아가기", type="secondary", use_container_width=True, key="btn_back_to_main_3"):
        st.session_state["unauth_view_mode"] = "MAIN_3_ONLY"
        st.rerun()

    tab_signup, tab_recovery, tab_status = st.tabs([
        "📝 신규 회원신청 · 가입신청",
        "🔑 아이디 찾기 · 비밀번호 재설정",
        "🔎 가입 승인 상태 조회",
    ])

    with tab_signup:
        st.markdown("#### **신규 회원신청 및 관리자 승인 요청서 제출**")
        st.caption(
            f"작성하신 8개 항목과 관리자 전용 [원클릭 가입 승인] 링크가 `{ADMIN_EMAIL}` 주소로 즉시 자동 발송됩니다."
        )

        with st.form("form_member_signup", clear_on_submit=False):
            c1, c2 = st.columns(2)
            with c1:
                su_name = st.text_input("1. 신청자 성명 *", placeholder="예: 김제일 프로")
                su_pos = st.text_input("3. 직급 / 직책 *", placeholder="예: 선임프로 / 팀장 / 매니저")
                su_email = st.text_input("5. 이메일 주소 (로그인 ID) *", placeholder="예: gildong.hong@cheil.com")
                su_pw = st.text_input("7. 사용할 비밀번호 (6자 이상) *", type="password", placeholder="6자 이상 비밀번호 입력")
            with c2:
                su_dept = st.text_input("2. 소속 회사 / 부서(팀) *", placeholder="예: 제일기획 BX익스피리언스팀 / 구매팀")
                su_phone = st.text_input("4. 연락처 (휴대폰 / 내선번호) *", placeholder="예: 010-1234-5678")
                su_reason = st.text_input("6. 가입 신청 사유 및 담당 프로젝트 *", placeholder="예: 2026 갤럭시 언팩 전시 실행예산 감리 및 단가 검증")
                su_pw_confirm = st.text_input("8. 비밀번호 재확인 *", type="password", placeholder="비밀번호를 한 번 더 입력하세요")

            su_agree = st.checkbox(
                "[필수 보안서약] 본 플랫폼 내 모든 프로젝트 실행예산, 협력사 단가 및 감리 리포트를 외부에 유출하지 않을 것을 서약합니다.",
                value=False,
            )

            submitted_signup = st.form_submit_button(
                f"회원신청 제출 및 관리자({ADMIN_EMAIL}) 승인 요청 메일 발송",
                type="primary",
                use_container_width=True,
            )

        if submitted_signup:
            if not su_agree:
                st.error("필수 보안서약 동의 체크박스를 선택해 주세요.")
            else:
                ok_reg, msg_reg, user_rec_out, urls_out = register_member_application(
                    email=su_email,
                    name=su_name,
                    department=su_dept,
                    position=su_pos,
                    phone=su_phone,
                    password=su_pw,
                    password_confirm=su_pw_confirm,
                    reason=su_reason,
                    send_email=True,
                    sync_remote=True,
                )
                if ok_reg and user_rec_out:
                    st.session_state["last_signup_info"] = {
                        "user": user_rec_out,
                        "urls": urls_out or build_action_urls(user_rec_out),
                        "email_status": msg_reg,
                    }
                    st.success(msg_reg)
                else:
                    st.error(msg_reg)

        last_su = st.session_state.get("last_signup_info")
        if last_su and isinstance(last_su, dict):
            user_rec = last_su.get("user", {})
            action_urls = last_su.get("urls") or build_action_urls(user_rec)
            approve_url_dir = action_urls["approve_primary"]
            approve_url_sup = action_urls["approve_secondary"]

            mail_subj = urllib.parse.quote(
                f"[AX 견적감독관] 신규 회원가입 승인 요청 — {user_rec.get('name')} ({user_rec.get('department')} / {user_rec.get('position', '프로')})"
            )
            mail_body = urllib.parse.quote(
                f"관리자님 ({ADMIN_EMAIL}),\n\n"
                f"제일기획 AX 견적감독관 신규 회원가입 승인 요청입니다.\n\n"
                f"[가입 신청인이 작성한 정보]\n"
                f"1. 신청자 성명: {user_rec.get('name')}\n"
                f"2. 소속 회사/부서: {user_rec.get('department')}\n"
                f"3. 직급/직책: {user_rec.get('position', '-')}\n"
                f"4. 연락처(휴대폰/내선): {user_rec.get('phone', '-')}\n"
                f"5. 이메일(로그인 ID): {user_rec.get('email')}\n"
                f"6. 가입 신청 사유 및 담당 프로젝트: {user_rec.get('reason')}\n"
                f"7. 보안서약 동의: 동의 완료\n"
                f"8. 신청 일시: {user_rec.get('created_at')}\n\n"
                f"아래 [원클릭 가입 승인 링크]를 클릭하시면 즉시 가입이 승인되어 사이트 이용이 가능해집니다:\n\n"
                f"▶ 승인 링크 (견적감독관): {approve_url_sup}\n"
                f"▶ 승인 링크 (견적감리관): {approve_url_dir}\n"
            )
            mailto_href = f"mailto:{ADMIN_EMAIL}?subject={mail_subj}&body={mail_body}"

            st.markdown(
                _clean_html(
                    f"""
                    <div style="background: #FFFFFF; border: 1.5px solid #0066FF; border-radius: 20px; padding: 24px 28px; margin-top: 16px;">
                        <div style="font-size: 17px; font-weight: 800; color: #0066FF; margin-bottom: 10px;">
                            ✅ 가입신청 접수 및 메일 발송 완료 — 관리자({ADMIN_EMAIL}) 승인 대기 중
                        </div>
                        <div style="font-size: 14px; color: #191F28; line-height: 1.75; margin-bottom: 16px; background: #F6F7F9; padding: 16px 20px; border-radius: 14px; border: 1px solid #E5E7EB;">
                            <strong>[관리자 메일(<code>{ADMIN_EMAIL}</code>)로 전송된 신청인 작성 정보]</strong><br/>
                            • <strong>성명 / 직급:</strong> {user_rec.get('name')} ({user_rec.get('position', '-')})<br/>
                            • <strong>소속 부서/팀:</strong> {user_rec.get('department')}<br/>
                            • <strong>연락처:</strong> {user_rec.get('phone', '-')}<br/>
                            • <strong>이메일(로그인 ID):</strong> <code>{user_rec.get('email')}</code><br/>
                            • <strong>가입 신청 사유:</strong> {user_rec.get('reason')}<br/>
                            • <strong>신청 일시:</strong> {user_rec.get('created_at')}
                        </div>
                        <div style="display: flex; gap: 12px; flex-wrap: wrap;">
                            <a href="{mailto_href}" style="display: inline-block; background: #0066FF; color: #FFFFFF !important; text-decoration: none; padding: 12px 24px; border-radius: 12px; font-size: 14px; font-weight: 700;">
                                📧 내 메일앱으로 관리자({ADMIN_EMAIL})에게 승인링크 직접 발송 (즉시도달 보조)
                            </a>
                        </div>
                    </div>
                    """
                ),
                unsafe_allow_html=True,
            )

    with tab_recovery:
        # 무차별 대입(Brute-force) 방어를 위한 세션 시도 횟수 제한
        if "recovery_fail_count" not in st.session_state:
            st.session_state["recovery_fail_count"] = 0

        if st.session_state["recovery_fail_count"] >= 5:
            render_state_card(
                kind="error",
                title="보안 보호를 위해 계정 찾기 시도가 일시 제한되었습니다 (5회 연속 불일치)",
                message=f"무차별 대입 공격 및 개인정보 유출 방지를 위해 현재 세션에서의 추가 조회가 차단되었습니다. 총괄 관리자({ADMIN_EMAIL})에게 문의하거나 페이지를 새로고침 후 정확한 정보로 다시 시도해 주세요.",
            )
        else:
            col_id, col_pw = st.columns(2, gap="large")

            # [좌측] 개인정보 보호형 아이디(이메일) 찾기
            with col_id:
                st.markdown("#### **🆔 아이디(이메일) 찾기**")
                st.caption(
                    "개인정보 보호 및 계정 열거 공격 방지를 위해 **성명 · 소속 부서 · 등록 연락처(또는 뒤 4자리)** 3가지가 모두 일치할 때만 **일부 마스킹된 이메일(`je*****m@cheil.com`)**로 안전하게 안내합니다."
                )
                with st.form("form_find_member_id", clear_on_submit=False):
                    f_name = st.text_input("1. 가입자 성명 *", placeholder="예: 김제일")
                    f_dept = st.text_input("2. 소속 회사 / 부서(팀) *", placeholder="예: BX익스피리언스팀")
                    f_phone = st.text_input("3. 등록 연락처 (전체 또는 뒤 4자리) *", placeholder="예: 7788 또는 010-2026-7788")
                    btn_find_id = st.form_submit_button("🔎 본인 확인 후 내 아이디(이메일) 조회", type="primary", use_container_width=True)

                if btn_find_id:
                    ok_find, msg_find, matched_list = find_member_id_secure(
                        name=f_name,
                        department=f_dept,
                        phone_or_last4=f_phone,
                    )
                    if ok_find and matched_list:
                        st.session_state["recovery_fail_count"] = 0
                        st.success(msg_find)
                        for m_item in matched_list:
                            st_badge = "승인 완료 (로그인 가능)" if m_item["status"] == "approved" else "승인 대기 중"
                            st.markdown(
                                _clean_html(
                                    f"""
                                    <div style="background: #F6F7F9; border: 1.5px solid #0066FF; border-radius: 16px; padding: 18px 20px; margin-top: 10px;">
                                        <div style="font-size: 12px; font-weight: 800; color: #0066FF; margin-bottom: 6px;">🔒 개인정보 마스킹 보호 조회 결과</div>
                                        <div style="font-size: 20px; font-weight: 900; color: #191F28; letter-spacing: 0.02em; margin-bottom: 8px;">
                                            {m_item['masked_email']}
                                        </div>
                                        <div style="font-size: 13.5px; color: #667085; line-height: 1.6;">
                                            • <strong>성명 / 소속:</strong> {m_item['name']} ({m_item['department']})<br/>
                                            • <strong>본인확인 연락처:</strong> {m_item['masked_phone']}<br/>
                                            • <strong>계정 상태:</strong> <strong style="color: #059669;">{st_badge}</strong>
                                        </div>
                                    </div>
                                    """
                                ),
                                unsafe_allow_html=True,
                            )
                    else:
                        st.session_state["recovery_fail_count"] += 1
                        rem_tries = max(0, 5 - st.session_state["recovery_fail_count"])
                        st.error(f"{msg_find} (남은 시도 횟수: {rem_tries}회)")

            # [우측] 다중 본인 확인 + 이중 보안 인증 기반 비밀번호 재설정
            with col_pw:
                st.markdown("#### **🔑 비밀번호 재설정 (보안 인증)**")
                st.caption(
                    "비밀번호는 단방향 암호화(`PBKDF2-HMAC-SHA256`)되어 누구도 기존 비밀번호를 열람할 수 없습니다. "
                    "**다중 본인 확인 후 새 비밀번호를 신청**하시면 **6자리 보안 인증코드(OTP, 15분 유효)** 또는 **관리자 메일 원클릭 승인(24시간 유효)**으로 안전하게 변경됩니다."
                )
                with st.form("form_reset_member_pw", clear_on_submit=False):
                    r_email = st.text_input("1. 이메일 아이디 (로그인 ID) *", placeholder="예: jeil.kim@cheil.com")
                    rc1, rc2 = st.columns(2)
                    with rc1:
                        r_name = st.text_input("2. 가입자 성명 *", placeholder="예: 김제일")
                        r_new_pw = st.text_input("5. 새 비밀번호 (6자 이상) *", type="password", placeholder="새 비밀번호 입력")
                    with rc2:
                        r_dept = st.text_input("3. 소속 부서/팀 *", placeholder="예: BX익스피리언스팀")
                        r_new_pw_cf = st.text_input("6. 새 비밀번호 재확인 *", type="password", placeholder="새 비밀번호 재입력")
                    r_phone = st.text_input("4. 등록 연락처 (전체 또는 뒤 4자리) *", placeholder="예: 7788 또는 010-2026-7788")
                    btn_req_reset = st.form_submit_button("🔑 본인 확인 및 비밀번호 재설정 승인 요청", type="primary", use_container_width=True)

                if btn_req_reset:
                    ok_rst, msg_rst, rst_info = request_password_reset_secure(
                        email=r_email,
                        name=r_name,
                        department=r_dept,
                        phone_or_last4=r_phone,
                        new_password=r_new_pw,
                        new_password_confirm=r_new_pw_cf,
                        send_email=True,
                        sync_remote=True,
                    )
                    if ok_rst and rst_info:
                        st.session_state["recovery_fail_count"] = 0
                        st.session_state["last_pw_reset_email"] = rst_info["email"]
                        st.session_state["last_pw_reset_info"] = rst_info
                        st.success(msg_rst)
                    else:
                        st.session_state["recovery_fail_count"] += 1
                        rem_tries = max(0, 5 - st.session_state["recovery_fail_count"])
                        st.error(f"{msg_rst} (남은 시도 횟수: {rem_tries}회)")

                # 6자리 보안 인증코드(OTP) 즉시 입력 또는 보조 메일 발송 패널
                st.markdown("---")
                st.markdown("##### **⚡ 6자리 보안 인증코드(OTP)로 즉시 변경 확정**")
                default_otp_email = st.session_state.get("last_pw_reset_email", "")
                oc1, oc2, oc3 = st.columns([1.3, 1, 0.9])
                with oc1:
                    otp_email_in = st.text_input("신청한 이메일 ID", value=default_otp_email, placeholder="예: jeil.kim@cheil.com", key="otp_email_input")
                with oc2:
                    otp_code_in = st.text_input("6자리 인증코드 (15분 유효)", placeholder="예: 482910", max_chars=6, key="otp_code_input")
                with oc3:
                    st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
                    btn_verify_otp = st.button("✅ 인증코드 확인", use_container_width=True, key="btn_verify_otp_now")

                if btn_verify_otp:
                    ok_otp, msg_otp = verify_otp_and_complete_password_reset(otp_email_in, otp_code_in)
                    if ok_otp:
                        st.session_state.pop("last_pw_reset_info", None)
                        st.success(msg_otp)
                    else:
                        st.error(msg_otp)

                last_rst = st.session_state.get("last_pw_reset_info")
                if last_rst and isinstance(last_rst, dict):
                    r_subj = urllib.parse.quote(f"[AX 견적감독관] 비밀번호 재설정 승인 요청 — {last_rst.get('name')} ({last_rst.get('email')})")
                    r_body = urllib.parse.quote(
                        f"관리자님 ({ADMIN_EMAIL}),\n\n"
                        f"본인 확인을 완료한 비밀번호 재설정 승인 요청입니다.\n"
                        f"- 성명/부서: {last_rst.get('name')} ({last_rst.get('department')})\n"
                        f"- 이메일(ID): {last_rst.get('email')}\n\n"
                        f"아래 원클릭 승인 링크를 클릭하시면 새 비밀번호가 즉시 반영됩니다:\n"
                        f"▶ {last_rst.get('reset_url_secondary')}\n"
                        f"▶ {last_rst.get('reset_url_primary')}\n"
                    )
                    r_mailto = f"mailto:{ADMIN_EMAIL}?subject={r_subj}&body={r_body}"
                    st.markdown(
                        _clean_html(
                            f"""
                            <div style="margin-top: 10px;">
                                <a href="{r_mailto}" style="display: inline-block; background: #EEF2F6; color: #0066FF !important; border: 1px solid #D1E3FF; text-decoration: none; padding: 9px 16px; border-radius: 10px; font-size: 13px; font-weight: 700;">
                                    📧 내 메일앱으로 관리자({ADMIN_EMAIL})에게 비밀번호 변경 승인링크 직접 발송
                                </a>
                            </div>
                            """
                        ),
                        unsafe_allow_html=True,
                    )

    with tab_status:
        st.markdown("#### **가입신청 승인 상태 실시간 조회**")
        st.caption("가입신청 시 입력한 이메일 주소를 입력하면 관리자 승인 여부를 즉시 확인할 수 있습니다.")
        chk_col1, chk_col2 = st.columns([3, 1])
        with chk_col1:
            chk_email = st.text_input("조회할 이메일 주소 입력", placeholder="예: gildong.hong@cheil.com", key="chk_status_email")
        with chk_col2:
            st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
            btn_chk = st.button("승인 상태 조회", type="primary", use_container_width=True)

        if btn_chk and chk_email:
            found = get_user_status(chk_email)
            if not found:
                render_state_card(
                    kind="empty",
                    title="접수된 회원신청 내역이 없습니다.",
                    message="입력하신 이메일로 등록된 신청서를 찾을 수 없습니다. [신규 회원신청 · 가입신청] 탭에서 먼저 신청서를 제출해 주세요.",
                )
            else:
                st_val = found.get("status", "pending")
                if st_val == "approved":
                    render_state_card(
                        kind="success",
                        title=f"{found.get('name')} ({found.get('email')}) — 관리자 승인 완료 (APPROVED)",
                        message="상단 [🔐 승인 회원 로그인] 탭에서 이메일과 비밀번호를 입력해 바로 접속하실 수 있습니다.",
                    )
                elif st_val == "pending":
                    render_state_card(
                        kind="loading",
                        title=f"{found.get('name')} ({found.get('email')}) — 관리자 승인 대기 중 (PENDING)",
                        message=f"관리자({ADMIN_EMAIL})에게 승인 요청 메일이 발송된 상태입니다. 신청 시각: {found.get('created_at', '-')}",
                    )
                else:
                    render_state_card(
                        kind="error",
                        title=f"{found.get('name')} ({found.get('email')}) — 가입 신청 반려 (REJECTED)",
                        message=f"관리자에 의해 접근이 제한되었습니다. 문의: {ADMIN_EMAIL}",
                    )

    st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
    render_mogam_footer(admin_email=ADMIN_EMAIL)

    return False
