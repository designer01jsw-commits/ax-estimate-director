# -*- coding: utf-8 -*-
"""회원가입 · 관리자(feelingsoo@naver.com) 이메일 원클릭 승인 · 아이디 찾기(개인정보 마스킹) · 비밀번호 재설정 테스트"""

import urllib.parse
import pytest
import auditor.auth as auth_mod


@pytest.fixture()
def isolated_users_db(tmp_path, monkeypatch):
    """테스트용 임시 users_db.json 격리 환경"""
    temp_db = tmp_path / "users_db.json"
    monkeypatch.setattr(auth_mod, "USERS_DB_FILE", temp_db)
    monkeypatch.setattr(auth_mod, "_sync_pull_from_github", lambda: None)
    monkeypatch.setattr(auth_mod, "_sync_push_to_github", lambda db: False)
    return temp_db


def test_master_admin_seeded_and_can_login(isolated_users_db):
    ok, msg, user = auth_mod.authenticate_member(
        auth_mod.ADMIN_EMAIL,
        auth_mod.DEFAULT_ADMIN_PASSWORD,
        sync_remote=False,
    )
    assert ok is True
    assert user is not None
    assert user["email"] == "feelingsoo@naver.com"
    assert user["role"] == "admin"
    assert user["status"] == "approved"


def test_signup_pending_blocks_login_until_email_approved(isolated_users_db):
    ok_reg, msg_reg, user_rec, urls = auth_mod.register_member_application(
        email="applicant@cheil.com",
        name="김제일 프로",
        department="BX익스피리언스팀",
        position="선임프로",
        phone="010-1234-5678",
        password="SecurePass123!",
        password_confirm="SecurePass123!",
        reason="전시 실행예산 감리 업무",
        send_email=False,
        sync_remote=False,
    )
    assert ok_reg is True
    assert user_rec["status"] == "pending"

    ok_login1, msg_login1, _ = auth_mod.authenticate_member(
        "applicant@cheil.com",
        "SecurePass123!",
        sync_remote=False,
    )
    assert ok_login1 is False
    assert "승인 대기 중" in msg_login1

    payload_b64, sig = auth_mod.create_signed_action_token("approve", user_rec)

    ok_bad, _, _ = auth_mod.verify_and_process_email_action(
        action="approve",
        payload_b64=payload_b64,
        sig="0000" + sig[4:],
        sync_remote=False,
    )
    assert ok_bad is False

    ok_app, msg_app, rec = auth_mod.verify_and_process_email_action(
        action="approve",
        payload_b64=payload_b64,
        sig=sig,
        sync_remote=False,
    )
    assert ok_app is True
    assert rec["status"] == "approved"

    ok_login2, msg_login2, user2 = auth_mod.authenticate_member(
        "applicant@cheil.com",
        "SecurePass123!",
        sync_remote=False,
    )
    assert ok_login2 is True
    assert user2["status"] == "approved"


def test_stateless_email_approval_restores_after_container_reset(isolated_users_db):
    pw_hash, salt = auth_mod.hash_password("MyPass999!")
    virtual_user = {
        "email": "remote_user@cheil.com",
        "name": "박원격 프로",
        "department": "구매팀",
        "reason": "해외 전시 견적 대조",
        "password_hash": pw_hash,
        "salt": salt,
        "created_at": "2026-11-09 15:00:00 KST",
    }
    payload_b64, sig = auth_mod.create_signed_action_token("approve", virtual_user)

    ok_app, _, rec = auth_mod.verify_and_process_email_action(
        action="approve",
        payload_b64=payload_b64,
        sig=sig,
        sync_remote=False,
    )
    assert ok_app is True
    assert rec["status"] == "approved"

    ok_login, _, _ = auth_mod.authenticate_member(
        "remote_user@cheil.com",
        "MyPass999!",
        sync_remote=False,
    )
    assert ok_login is True


def test_find_member_id_secure_masks_email_and_requires_multi_factor(isolated_users_db):
    """개인정보 보호형 아이디 찾기: 다중 정보(성명·소속·연락처) 일치 시에만 마스킹된 이메일 반환"""
    auth_mod.register_member_application(
        email="jeil.kim@cheil.com",
        name="김제일 프로",
        department="제일기획 BX익스피리언스팀",
        position="선임프로",
        phone="010-2026-7788",
        password="OldPassword123!",
        password_confirm="OldPassword123!",
        reason="전시 감리",
        send_email=False,
        sync_remote=False,
    )

    # 연락처 불일치 시 조회 거부 (계정 열거 공격 차단)
    ok_fail, _, empty_list = auth_mod.find_member_id_secure(
        name="김제일",
        department="BX익스피리언스팀",
        phone_or_last4="9999",
        sync_remote=False,
    )
    assert ok_fail is False
    assert empty_list == []

    # 성명 + 소속 + 연락처 뒤 4자리 일치 시 마스킹된 아이디 반환
    ok_find, _, matched = auth_mod.find_member_id_secure(
        name="김제일",
        department="BX익스피리언스팀",
        phone_or_last4="7788",
        sync_remote=False,
    )
    assert ok_find is True
    assert len(matched) == 1
    assert matched[0]["masked_email"] == "je*****m@cheil.com"
    assert matched[0]["masked_email"] != "jeil.kim@cheil.com"
    assert matched[0]["masked_phone"] == "010-****-7788"


def test_password_reset_via_otp_and_signed_email_link(isolated_users_db):
    """다중 본인 확인 기반 비밀번호 재설정: OTP 인증코드 및 이메일 원클릭 서명 링크 모두 검증"""
    _, _, user_rec, _ = auth_mod.register_member_application(
        email="jeil.kim@cheil.com",
        name="김제일 프로",
        department="제일기획 BX익스피리언스팀",
        position="선임프로",
        phone="010-2026-7788",
        password="OldPassword123!",
        password_confirm="OldPassword123!",
        reason="전시 감리",
        send_email=False,
        sync_remote=False,
    )
    auth_mod.admin_set_user_status("jeil.kim@cheil.com", "approved", sync_remote=False)

    # 1. 잘못된 연락처로 비밀번호 재설정 시도 -> 차단
    ok_bad, _, _ = auth_mod.request_password_reset_secure(
        email="jeil.kim@cheil.com",
        name="김제일",
        department="BX익스피리언스팀",
        phone_or_last4="0000",
        new_password="NewPassword999!",
        new_password_confirm="NewPassword999!",
        send_email=False,
        sync_remote=False,
    )
    assert ok_bad is False

    # 2. 정상 본인 확인 정보로 비밀번호 재설정 요청 -> 성공
    ok_req, _, rst_info = auth_mod.request_password_reset_secure(
        email="jeil.kim@cheil.com",
        name="김제일",
        department="BX익스피리언스팀",
        phone_or_last4="7788",
        new_password="NewPassword999!",
        new_password_confirm="NewPassword999!",
        send_email=False,
        sync_remote=False,
    )
    assert ok_req is True
    assert rst_info is not None

    # 3. 이메일 내 원클릭 서명 링크(?auth_action=reset_pw) 검증 및 적용
    parsed = urllib.parse.urlparse(rst_info["reset_url_primary"])
    qs = urllib.parse.parse_qs(parsed.query)
    ok_link, msg_link, _ = auth_mod.verify_and_process_email_action(
        action=qs["auth_action"][0],
        payload_b64=qs["payload"][0],
        sig=qs["sig"][0],
        sync_remote=False,
    )
    assert ok_link is True
    assert "비밀번호" in msg_link

    # 이전 비밀번호는 차단되고 새 비밀번호로 로그인 성공해야 함
    ok_old, _, _ = auth_mod.authenticate_member("jeil.kim@cheil.com", "OldPassword123!", sync_remote=False)
    assert ok_old is False
    ok_new, _, _ = auth_mod.authenticate_member("jeil.kim@cheil.com", "NewPassword999!", sync_remote=False)
    assert ok_new is True
