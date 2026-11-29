# -*- coding: utf-8 -*-
"""전시·BTL 프로젝트 AI 활용 작업시간 및 비용 비교 분석 엔진 10대 원칙 유닛 테스트"""

import copy
import pytest

from auditor.ai_cost_analyzer import (
    PRESET_SCENARIOS,
    analyze_ai_vs_traditional_costs,
    export_ai_cost_report_markdown,
)


def test_btl_3d_booth_equations_and_deduplication():
    payload = copy.deepcopy(PRESET_SCENARIOS["BTL_3D_BOOTH"])
    # 일부러 AI 직접경비를 다르게 넣되 verified_change=False 로 두어 원칙 6 동작 검증
    payload["direct_expense_ai"] = 12000000.0
    payload["direct_expense_verified_change"] = False

    res = analyze_ai_vs_traditional_costs(payload)
    assert res["is_on_hold"] is False

    # 기존 인건비: 16*75000 + 40*65000 + 24*52000 + 12*80000 = 1,200,000 + 2,600,000 + 1,248,000 + 960,000 = 6,008,000
    assert res["trad_labor_total"] == pytest.approx(6008000.0)
    # AI후 인건비: 6*75000 + 20*65000 + 12*52000 + 14*80000 = 450,000 + 1,300,000 + 624,000 + 1,120,000 = 3,494,000
    assert res["ai_labor_total"] == pytest.approx(3494000.0)

    # 원칙 5: extra_qa_already_in_hours=True 이므로 150,000원 중복 합산 제외 -> 0
    assert res["effective_extra_qa"] == 0.0

    # 원칙 6: direct_expense_verified_change=False 이므로 기존 직접경비 15,000,000 유지
    assert res["effective_direct_ai"] == pytest.approx(15000000.0)

    # AI 사용료 배부액: 180,000 * 50% + 45,000 = 135,000
    assert res["ai_usage_allocated"] == pytest.approx(135000.0)

    # 기존 비용 = 6,008,000 + 15,000,000 = 21,008,000
    assert res["trad_total_cost"] == pytest.approx(21008000.0)
    # AI 활용 비용 = 3,494,000 + 135,000 + 0 + 15,000,000 = 18,629,000
    assert res["ai_total_cost"] == pytest.approx(18629000.0)
    # 순절감액 = 21,008,000 - 18,629,000 = 2,379,000
    assert res["net_cost_saving"] == pytest.approx(2379000.0)

    # 업무 비용 절감률 = 2,379,000 / 21,008,000 * 100
    assert res["task_cost_saving_rate"] == pytest.approx((2379000.0 / 21008000.0) * 100.0)
    # 전체 견적 절감률 = 2,379,000 / 60,000,000 * 100
    assert res["project_cost_saving_rate"] == pytest.approx((2379000.0 / 60000000.0) * 100.0)

    # 원칙 8: 보수 < 기준 < 낙관 순절감액
    sc = res["scenarios"]
    assert sc["conservative"]["net_saving"] < sc["baseline"]["net_saving"] < sc["optimistic"]["net_saving"]

    # 원칙 10: 내부 인건비 환산 효과 vs 실제 지출 절감액 vs 견적 반영액 분리
    assert res["internal_labor_saving"] == pytest.approx((1200000.0 - 450000.0) + (960000.0 - 1120000.0))
    assert res["external_vendor_labor_saving"] == pytest.approx((2600000.0 - 1300000.0) + (1248000.0 - 624000.0))

    # 출력 F: 광고주 보고용 요약 3문장
    assert len(res["client_summary_3_sentences"]) == 3


def test_missing_data_puts_calculation_on_hold():
    """원칙 7: 필수 시간 또는 단가가 누락된 경우 임의 추정 없이 '산출 보류'로 표시하고 필요 입력값을 제시"""
    payload = copy.deepcopy(PRESET_SCENARIOS["BTL_MISSING_HOLD"])
    res = analyze_ai_vs_traditional_costs(payload)
    assert res["is_on_hold"] is True
    assert len(res["missing_fields"]) >= 2
    assert len(res["client_summary_3_sentences"]) == 3
    md = export_ai_cost_report_markdown(payload, res)
    assert "산출 보류" in md


def test_negative_saving_marked_as_cost_increase_and_zero_denominator():
    """원칙 9 & 분모 0 처리: AI 비용이 더 크면 '비용 증가'로 표시하고 전체 견적이 0이면 비율 미계산"""
    payload = copy.deepcopy(PRESET_SCENARIOS["BTL_ESTIMATE_AUDIT"])
    payload["ai_api_direct_cost"] = 5000000.0  # 과도한 API 비용으로 비용 증가 유도
    payload["total_project_estimate"] = 0.0    # 분모 0

    res = analyze_ai_vs_traditional_costs(payload)
    assert res["is_on_hold"] is False
    assert res["net_cost_saving"] < 0
    assert res["is_cost_increase"] is True
    assert res["project_cost_saving_rate"] is None
    md = export_ai_cost_report_markdown(payload, res)
    assert "비용 증가" in md
