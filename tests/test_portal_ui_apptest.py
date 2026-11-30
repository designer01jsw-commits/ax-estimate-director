# -*- coding: utf-8 -*-
"""
Fast E2E verification for all 12 Main Portal feature tabs/pages and the mock estimate diagnosis flow:
- Verifies FEATURE_PAGES dictionary structure (icon, title) so app.py never raises TypeError.
- Verifies calculate_summary() returns both English keys ('total_review_count', 'orig_total', 'rev_total', 'diff_total') and Korean alias keys ('검토필요건수', '최초총액', '변경총액', '차이총액') so app.py never raises KeyError.
- Verifies navigate_to_feature() + sync_pending_navigation_state() cleanly transition all 12 feature pages without modifying widget-bound session state keys after widget instantiation.
"""
from unittest.mock import patch
import streamlit as st
from auditor.mogam_theme import FEATURE_PAGES, navigate_to_feature, sync_pending_navigation_state
from auditor.analysis import calculate_summary


def test_feature_pages_dict_has_icon_and_title():
    for code, info in FEATURE_PAGES.items():
        assert isinstance(info, dict), f"FEATURE_PAGES[{code}] must be a dict"
        assert "icon" in info and "title" in info, f"FEATURE_PAGES[{code}] missing icon or title"


def test_calculate_summary_includes_korean_and_english_keys():
    orig_items = [{"금액": 1000000.0}]
    rev_items = [{"금액": 1250000.0}]
    summary = calculate_summary(orig_items, rev_items, [], [], [{"심각도": "높음"}])

    assert summary["검토필요건수"] == 1
    assert summary["total_review_count"] == 1
    assert summary["최초총액"] == 1000000.0
    assert summary["orig_total"] == 1000000.0
    assert summary["변경총액"] == 1250000.0
    assert summary["rev_total"] == 1250000.0
    assert summary["차이총액"] == 250000.0
    assert summary["diff_total"] == 250000.0


def test_navigate_to_feature_and_sync_pending_for_all_12_pages():
    with patch.object(st, "rerun", return_value=None):
        st.session_state.clear()

        # 1. Unauthenticated click must block navigation and set login_required_notice
        navigate_to_feature("AX_UPLOAD", auto_load_mock=False)
        assert "login_required_notice" in st.session_state
        assert st.session_state.get("active_feature_page") != "AX_UPLOAD"

        # 2. Authenticated user can navigate to all feature pages cleanly
        st.session_state["authenticated_user"] = {
            "email": "feelingsoo@naver.com",
            "name": "총괄 관리자",
            "status": "approved",
            "role": "admin",
        }
        for page_code in FEATURE_PAGES.keys():
            navigate_to_feature(page_code, auto_load_mock=True)
            assert st.session_state["active_feature_page"] == page_code
            sync_pending_navigation_state()
            if page_code.startswith("AUDIT_"):
                assert st.session_state["use_sample_change"] is True
                assert st.session_state["target_supply_mode_radio"] == "⚡ 준비된 실적 샘플로 빠른 체험"
            elif page_code == "HOME":
                assert st.session_state["use_sample_change"] is False
