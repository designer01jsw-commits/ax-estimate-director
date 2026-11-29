# -*- coding: utf-8 -*-
"""메인페이지 기능 네비게이션 라우팅 및 모의견적서(모의견적서_2026_갤럭시전시_테스트.xlsx) 적정성 진단 통합 테스트"""

from pathlib import Path
from auditor.mogam_theme import FEATURE_PAGES
from auditor.loader import load_workbook_safe, read_estimate_sheet
from auditor.matching import match_items
from auditor.analysis import analyze_estimates, build_review_items, calculate_summary
from auditor.diagnostics import normalize_baseline, diagnose_estimate_item, generate_executive_supervisor_opinion
from auditor.categorizer import decompose_estimate_by_category, audit_all_new_items


def test_all_12_feature_pages_defined():
    expected_codes = {
        "HOME",
        "AUDIT_CROSS",
        "AUDIT_DIAGNOSTICS",
        "AUDIT_TRAFFIC",
        "AUDIT_DECOMPOSE",
        "AUDIT_LABOR",
        "AUDIT_INQUIRY",
        "VISION_ESTIMATOR",
        "VISION_LIBRARY",
        "LEARNING_STUDIO",
        "AI_COST_ANALYZER",
        "PUBLIC_BENCHMARKS",
    }
    assert expected_codes.issubset(set(FEATURE_PAGES.keys()))


def test_mock_estimate_end_to_end_adequacy_diagnosis():
    root_dir = Path(__file__).resolve().parent.parent
    base_path = root_dir / "data" / "기준견적서4_전시_광고주컨펌.xlsx"
    mock_path = root_dir / "data" / "samples" / "모의견적서_2026_갤럭시전시_테스트.xlsx"

    assert base_path.exists(), "기준 견적서 파일이 존재해야 합니다."
    assert mock_path.exists(), "테스트용 모의견적서 파일이 존재해야 합니다."

    wb_orig = load_workbook_safe(str(base_path), base_path.name)
    wb_rev = load_workbook_safe(str(mock_path), mock_path.name)

    sheet_name = "1. 수원 사업장"
    orig_items, mismatches_orig, orig_dup, _ = read_estimate_sheet(wb_orig[sheet_name], base_path.name, sheet_name)
    rev_items, mismatches_rev, rev_dup, _ = read_estimate_sheet(wb_rev[sheet_name], mock_path.name, sheet_name)

    assert len(orig_items) == 30
    assert len(rev_items) == 30

    matches = match_items(orig_items, rev_items, orig_dup, rev_dup, {})
    analyzed_est, orphan_apprs = analyze_estimates(matches, orig_items, rev_items, [])
    review_items = build_review_items(analyzed_est, [], orphan_apprs, mismatches_orig + mismatches_rev, [])
    summary = calculate_summary(orig_items, rev_items, analyzed_est, [], review_items)

    # 총액 및 증감액 검증 (기준 177,603,168원 vs 모의견적 206,743,394원 -> +29,140,226원)
    assert round(summary["orig_total"]) == 177603168
    assert round(summary["rev_total"]) == 206743394
    assert round(summary["diff_total"]) == 29140226

    # 공공 기준 대조 적정성 진단 검증
    baseline_norms = normalize_baseline(orig_items, [])
    diag_est = [diagnose_estimate_item(it, baseline_norms) for it in analyzed_est]
    opinion = generate_executive_supervisor_opinion(
        diag_est, [], summary, "2026 갤럭시 전시 모의견적 테스트", baseline_norms
    )

    assert opinion["unfit_count"] == 7
    assert round(opinion["total_cut_demand"]) == 21879900

    # 7대 표준 공종 양식초월 적정성 진단 검증
    base_decomp = decompose_estimate_by_category(orig_items)
    audited_items, total_excess_cost, fair_cnt, caution_cnt, excess_cnt = audit_all_new_items(
        rev_items, orig_items, base_decomp, currency="KRW"
    )
    assert len(audited_items) == 30
    assert excess_cnt + caution_cnt > 0
