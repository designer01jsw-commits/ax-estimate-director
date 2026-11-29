# -*- coding: utf-8 -*-
"""
전시·BTL 프로젝트 견적 및 AI 활용 작업시간·비용 비교 분석 엔진 (ai_cost_analyzer.py)

[10대 분석 원칙 구현]
1. 견적 항목을 세부 작업으로 나누고 AI 적용 범위를 식별한다.
2. 수량·품질·수정 횟수·납기가 다른 비교는 차이를 먼저 밝힌다.
3. AI를 사용했다는 이유만으로 임의의 절감률을 적용하지 않는다.
4. 자료 준비, 프롬프트 작성, 결과 선별, 수정, 검수 시간을 포함한다.
5. 작업시간에 포함된 비용을 별도 항목으로 중복 합산하지 않는다.
6. 자재·제작·운송·시공비는 확인된 변화가 있을 때만 조정한다.
7. 누락된 시간이나 단가를 사실처럼 만들지 않는다. 필수 정보가 없으면 '산출 보류'로 표시하고 필요한 입력값을 제시한다.
8. 추정값은 가정과 근거를 밝힌다. 범위가 입력된 경우 보수·기준·낙관 시나리오로 계산한다.
9. 절감액이 음수라면 '비용 증가'(시간 음수면 '시간 증가')로 표시한다.
10. 내부 인건비 환산 효과, 실제 지출 절감액, 공급사 견적 반영액을 구분한다.
"""

from typing import Any, Dict, List, Optional, Tuple


PRESET_SCENARIOS: Dict[str, Dict[str, Any]] = {
    "BTL_3D_BOOTH": {
        "label": "🏛️ [전시 공간·키트 시안] 3D 부스 투시도 및 키트 그래픽 시안 제작 (실측·유사 실적 기반)",
        "work_item": "전시 부스 3D 공간 투시도(10컷) 및 체험 키트 그래픽 시안 제작",
        "deliverable_trad": "3D 렌더링 투시도 10컷, 키트 그래픽 시안 5종 (4K 해상도, 광고주 품평 기준)",
        "deliverable_ai": "3D 렌더링 투시도 10컷, 키트 그래픽 시안 5종 (4K 해상도, 광고주 품평 기준 동일)",
        "revision_lead_trad": "수정 3회 포함 / 납기 10영업일",
        "revision_lead_ai": "수정 3회 포함 / 납기 6영업일 (납기 4일 단축, 수정 횟수 동일)",
        "ai_method_summary": "Midjourney·Stable Diffusion ControlNet 기반 공간 무드보드/시안 생성 후 디자이너 리터칭 및 CAD 치수 검수",
        "tasks": [
            {
                "task_name": "1. 레퍼런스 조사 및 공간 컨셉 기획",
                "ai_scope": "AI 적용 (생성형 AI 무드보드 탐색 + 프롬프트 설계)",
                "cost_actor": "내부인력",
                "trad_role": "시니어 공간디자이너 (KIDP 책임급)",
                "trad_hours": 16.0,
                "trad_rate": 75000.0,
                "ai_role": "시니어 공간디자이너 (자료준비 2h + 프롬프트 2h + 선별 2h)",
                "ai_hours": 6.0,
                "ai_rate": 75000.0,
                "includes_prompt_qa": True,
            },
            {
                "task_name": "2. 3D 모델링 및 기본 라이팅·렌더링",
                "ai_scope": "부분 AI 적용 (기본 3D 블로킹 후 AI 텍스처·조명 렌더링)",
                "cost_actor": "외주공급사",
                "trad_role": "3D 시각화 전문 외주 디자이너 (KIDP 선임급)",
                "trad_hours": 40.0,
                "trad_rate": 65000.0,
                "ai_role": "3D 시각화 디자이너 (블로킹 12h + AI 렌더링·선별 8h)",
                "ai_hours": 20.0,
                "ai_rate": 65000.0,
                "includes_prompt_qa": True,
            },
            {
                "task_name": "3. 체험 키트 5종 그래픽 아트워크 시안",
                "ai_scope": "AI 적용 (AI 그래픽 에셋 생성 및 벡터 변환)",
                "cost_actor": "외주공급사",
                "trad_role": "그래픽 디자이너 (KIDP 주임급)",
                "trad_hours": 24.0,
                "trad_rate": 52000.0,
                "ai_role": "그래픽 디자이너 (프롬프트·생성 4h + 일러스트 보정 8h)",
                "ai_hours": 12.0,
                "ai_rate": 52000.0,
                "includes_prompt_qa": True,
            },
            {
                "task_name": "4. 치수 정합성 검수·보정 및 3회 수정 반영",
                "ai_scope": "수작업 필수 (실제 시공 도면 정합성 검수 및 후보정)",
                "cost_actor": "내부인력",
                "trad_role": "전시 제작 감독관 / 아트디렉터",
                "trad_hours": 12.0,
                "trad_rate": 80000.0,
                "ai_role": "전시 제작 감독관 (AI 아티팩트 보정 및 시공치수 정밀 검수)",
                "ai_hours": 14.0,
                "ai_rate": 80000.0,
                "includes_prompt_qa": True,
            },
        ],
        "ai_subscription_monthly": 180000.0,
        "ai_allocation_pct": 50.0,
        "ai_api_direct_cost": 45000.0,
        "ai_allocation_basis": "월 구독료 180,000원(Midjourney Pro + ChatGPT Team) 중 프로젝트 점유율 50%(90,000원) + 고해상도 업스케일 API 실비 45,000원 배부",
        "extra_qa_cost": 150000.0,
        "extra_qa_already_in_hours": True,
        "extra_qa_note": "4번 작업(14시간)에 이미 AI 아티팩트 보정 및 검수 시간이 반영되어 있으므로 별도 중복 합산하지 않음(원칙 5)",
        "direct_expense_trad": 15000000.0,
        "direct_expense_ai": 15000000.0,
        "direct_expense_verified_change": False,
        "direct_expense_note": "목공·금속·전기 등 실물 부스 자재·제작·운송·시공비(1,500만 원)는 AI 시안 활용과 무관하므로 동일 유지(원칙 6)",
        "total_project_estimate": 60000000.0,
        "vendor_quote_reflection_pct": 80.0,
        "data_basis": "유사 프로젝트",
        "data_basis_detail": "2025~2026 제일기획 전시·팝업 유사 프로젝트 5건 타임시트 기록 및 KIDP 산업디자인 노임단가 기준",
        "uncertainty_range_pct": 15.0,
    },
    "BTL_ESTIMATE_AUDIT": {
        "label": "⚖️ [견적 감리·단가 소명] 대형 전시 실행예산 7대 공종 대조 및 91건 FAQ 소명서 작성 (실측 기록)",
        "work_item": "전시 실행예산(250개 품목) 7대 공종 정밀 감리 및 광고주 단가 질의 소명서 작성",
        "deliverable_trad": "공종별 단가 비교표 1식, 과다청구 검토 내역서 1식, 광고주 질의 소명 답변서 15건",
        "deliverable_ai": "공종별 단가 비교표 1식, 과다청구 검토 내역서 1식, 광고주 질의 소명 답변서 15건 (품질·양식 동일)",
        "revision_lead_trad": "재검토 2회 / 납기 3영업일 (24시간)",
        "revision_lead_ai": "재검토 2회 / 납기 0.5영업일 (4시간)",
        "ai_method_summary": "AI 견적감독관 엔진으로 7대 공종 자동 정규화·6대 공인단가 매칭 후, 담당 프로가 주의/비적합 항목을 수동 교차 검수",
        "tasks": [
            {
                "task_name": "1. 협력사 엑셀 내역서 정규화 및 품목 매칭",
                "ai_scope": "AI 자동화 + 담당자 데이터 준비",
                "cost_actor": "내부인력",
                "trad_role": "구매/감리 선임프로",
                "trad_hours": 10.0,
                "trad_rate": 70000.0,
                "ai_role": "구매/감리 선임프로 (엑셀 자료 준비 0.5h + 매칭 결과 선별 1.0h)",
                "ai_hours": 1.5,
                "ai_rate": 70000.0,
                "includes_prompt_qa": True,
            },
            {
                "task_name": "2. 6대 공공기준(KIDP·KOSA·시중노임) 단가 대조",
                "ai_scope": "AI 자동 벤치마킹 + 단가 편차 검증",
                "cost_actor": "내부인력",
                "trad_role": "구매/감리 선임프로",
                "trad_hours": 8.0,
                "trad_rate": 70000.0,
                "ai_role": "구매/감리 선임프로 (신호등 판정 결과 확인 및 예외 항목 보정 1.0h)",
                "ai_hours": 1.0,
                "ai_rate": 70000.0,
                "includes_prompt_qa": True,
            },
            {
                "task_name": "3. 광고주 단가 질의 소명 답변서(15건) 작성 및 최종 검수",
                "ai_scope": "AI 초안 생성 + 책임자 최종 검수·수정",
                "cost_actor": "내부인력",
                "trad_role": "프로젝트 총괄 디렉터",
                "trad_hours": 6.0,
                "trad_rate": 90000.0,
                "ai_role": "프로젝트 총괄 디렉터 (프롬프트·초안 선별 0.5h + 법적 근거 최종 검수 1.5h)",
                "ai_hours": 2.0,
                "ai_rate": 90000.0,
                "includes_prompt_qa": True,
            },
        ],
        "ai_subscription_monthly": 100000.0,
        "ai_allocation_pct": 20.0,
        "ai_api_direct_cost": 15000.0,
        "ai_allocation_basis": "사내 AI 감리 서버·API 월 운영비 100,000원 중 프로젝트 배부율 20%(20,000원) + LLM 호출 실비 15,000원",
        "extra_qa_cost": 0.0,
        "extra_qa_already_in_hours": True,
        "extra_qa_note": "작업 1~3번의 AI 활용 후 시간에 이미 결과 선별 및 최종 검수 시간(3.5시간)이 포함되어 있음",
        "direct_expense_trad": 0.0,
        "direct_expense_ai": 0.0,
        "direct_expense_verified_change": False,
        "direct_expense_note": "본 업무는 순수 견적 감리 및 소명 문서 작성 과업으로 자재·시공 등 직접경비 해당 없음",
        "total_project_estimate": 231000000.0,
        "vendor_quote_reflection_pct": 0.0,
        "data_basis": "실제 기록",
        "data_basis_detail": "갤럭시 스튜디오 및 홍대점 전시 변경내역서 실제 감리 소요시간 측정 기록",
        "uncertainty_range_pct": 10.0,
    },
    "BTL_MISSING_HOLD": {
        "label": "⚠️ [원칙 7 검증 샘플] 단가·시간 일부 누락 시 '산출 보류' 자동 판정 케이스",
        "work_item": "팝업스토어 인터랙티브 미디어월 영상 제작 (데이터 일부 누락 상태)",
        "deliverable_trad": "미디어월 LED 송출용 4K 모션 영상 3편 (각 60초)",
        "deliverable_ai": "미디어월 LED 송출용 4K 모션 영상 2편 (각 45초) — 수량·러닝타임 상이",
        "revision_lead_trad": "수정 2회 / 납기 14일",
        "revision_lead_ai": "수정 1회 / 납기 7일",
        "ai_method_summary": "Runway Gen-3 및 Sora 기반 배경 영상 생성 후 애프터이펙트 합성",
        "tasks": [
            {
                "task_name": "1. 스토리보드 및 프롬프트 기획",
                "ai_scope": "AI 적용",
                "cost_actor": "외주공급사",
                "trad_role": "모션그래픽 기획자",
                "trad_hours": 16.0,
                "trad_rate": 60000.0,
                "ai_role": "모션그래픽 기획자",
                "ai_hours": 8.0,
                "ai_rate": 60000.0,
                "includes_prompt_qa": True,
            },
            {
                "task_name": "2. AI 비디오 생성 및 프레임 보정·합성 (단가 미입력)",
                "ai_scope": "AI 적용",
                "cost_actor": "외주공급사",
                "trad_role": "VFX 아티스트",
                "trad_hours": 48.0,
                "trad_rate": 0.0,  # 필수 단가 누락 -> 산출 보류 유발
                "ai_role": "VFX 아티스트 (생성·선별·보정)",
                "ai_hours": 0.0,    # 필수 시간 누락 -> 산출 보류 유발
                "ai_rate": 0.0,
                "includes_prompt_qa": True,
            },
        ],
        "ai_subscription_monthly": 150000.0,
        "ai_allocation_pct": 100.0,
        "ai_api_direct_cost": 50000.0,
        "ai_allocation_basis": "Runway 무제한 플랜 1개월 전액 프로젝트 배부",
        "extra_qa_cost": 200000.0,
        "extra_qa_already_in_hours": False,
        "extra_qa_note": "외부 색보정 전문 스튜디오 별도 검수비",
        "direct_expense_trad": 5000000.0,
        "direct_expense_ai": 5000000.0,
        "direct_expense_verified_change": False,
        "direct_expense_note": "LED 렌탈 및 현장 설치비 동일",
        "total_project_estimate": 0.0,
        "vendor_quote_reflection_pct": 100.0,
        "data_basis": "담당자 추정",
        "data_basis_detail": "2번 공정의 외주 단가 및 AI 보정 소요시간이 아직 확정되지 않아 산출 보류 상태로 검증",
        "uncertainty_range_pct": 20.0,
    },
}


def analyze_ai_vs_traditional_costs(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    10대 분석 원칙 및 공식에 따라 기존 방식과 AI 활용 방식의 작업시간·비용을 정밀 비교 분석합니다.
    """
    work_item = (payload.get("work_item") or "").strip()
    deliverable_trad = (payload.get("deliverable_trad") or "").strip()
    deliverable_ai = (payload.get("deliverable_ai") or "").strip()
    revision_lead_trad = (payload.get("revision_lead_trad") or "").strip()
    revision_lead_ai = (payload.get("revision_lead_ai") or "").strip()
    ai_method_summary = (payload.get("ai_method_summary") or "").strip()
    tasks: List[Dict[str, Any]] = payload.get("tasks") or []

    # 원칙 2: 수량·품질·수정 횟수·납기 차이 식별
    condition_differences: List[str] = []
    if deliverable_trad and deliverable_ai and deliverable_trad != deliverable_ai:
        condition_differences.append(
            f"산출물·수량·품질 기준 차이 존재: [기존] '{deliverable_trad}' vs [AI 활용] '{deliverable_ai}'"
        )
    if revision_lead_trad and revision_lead_ai and revision_lead_trad != revision_lead_ai:
        condition_differences.append(
            f"수정 횟수 또는 납기 조건 차이 존재: [기존] '{revision_lead_trad}' vs [AI 활용] '{revision_lead_ai}'"
        )

    # 원칙 7: 필수 입력값 누락 검사 (누락된 시간이나 단가를 사실처럼 만들지 않고 '산출 보류' 처리)
    missing_fields: List[str] = []
    if not work_item:
        missing_fields.append("업무 및 견적 항목명")
    if not deliverable_trad or not deliverable_ai:
        missing_fields.append("산출물 종류·수량·품질 기준")
    if not tasks:
        missing_fields.append("세부 작업별 시간·직무·단가 목록 (최소 1개 이상의 세부 작업 필요)")

    analyzed_tasks: List[Dict[str, Any]] = []
    trad_labor_total = 0.0
    ai_labor_total = 0.0
    trad_hours_total = 0.0
    ai_hours_total = 0.0

    internal_labor_saving = 0.0
    external_vendor_labor_saving = 0.0

    for idx, t in enumerate(tasks, start=1):
        t_name = (t.get("task_name") or f"세부 작업 #{idx}").strip()
        ai_scope = (t.get("ai_scope") or "AI 적용").strip()
        cost_actor = (t.get("cost_actor") or "내부인력").strip()  # 내부인력 vs 외주공급사
        trad_role = (t.get("trad_role") or "-").strip()
        ai_role = (t.get("ai_role") or trad_role).strip()
        includes_prompt_qa = bool(t.get("includes_prompt_qa", True))

        th = t.get("trad_hours")
        tr = t.get("trad_rate")
        ah = t.get("ai_hours")
        ar = t.get("ai_rate")

        row_missing: List[str] = []
        if th is None or float(th) <= 0:
            row_missing.append(f"[{t_name}] 기존 작업시간(h)")
        if tr is None or float(tr) <= 0:
            row_missing.append(f"[{t_name}] 기존 직무 시간당 단가(원)")
        if ah is None or float(ah) < 0 or (float(ah) == 0 and "전면 무인" not in ai_scope):
            row_missing.append(f"[{t_name}] AI 활용 후 작업시간(h) (자료준비·프롬프트·검수 포함 시간)")
        if ar is None or float(ar) <= 0:
            row_missing.append(f"[{t_name}] AI 활용 후 직무 시간당 단가(원)")

        if row_missing:
            missing_fields.extend(row_missing)
            analyzed_tasks.append({
                "순번": idx,
                "세부작업명": t_name,
                "AI적용범위": ai_scope,
                "비용주체": cost_actor,
                "기존_담당직무": trad_role,
                "기존_시간(h)": th if (th is not None and float(th) > 0) else "산출 보류",
                "기존_단가(원/h)": tr if (tr is not None and float(tr) > 0) else "산출 보류",
                "기존_인건비(원)": "산출 보류",
                "AI후_담당직무(준비·검수포함)": ai_role,
                "AI후_시간(h)": ah if (ah is not None and float(ah) > 0) else "산출 보류",
                "AI후_단가(원/h)": ar if (ar is not None and float(ar) > 0) else "산출 보류",
                "AI후_인건비(원)": "산출 보류",
                "시간증감(h)": "산출 보류",
                "인건비증감(원)": "산출 보류",
                "판정": "⏸️ 산출 보류 (필수값 누락)",
            })
            continue

        th_f = float(th)
        tr_f = float(tr)
        ah_f = float(ah)
        ar_f = float(ar)

        t_cost = th_f * tr_f
        a_cost = ah_f * ar_f
        h_diff = th_f - ah_f
        c_diff = t_cost - a_cost

        trad_hours_total += th_f
        ai_hours_total += ah_f
        trad_labor_total += t_cost
        ai_labor_total += a_cost

        if cost_actor == "내부인력":
            internal_labor_saving += c_diff
        else:
            external_vendor_labor_saving += c_diff

        if c_diff > 0:
            status_label = f"🟢 절감 (-₩{c_diff:,.0f})"
        elif c_diff < 0:
            status_label = f"🔴 비용 증가 (+₩{abs(c_diff):,.0f})"
        else:
            status_label = "⚪ 변동 없음"

        analyzed_tasks.append({
            "순번": idx,
            "세부작업명": t_name,
            "AI적용범위": ai_scope,
            "비용주체": cost_actor,
            "기존_담당직무": trad_role,
            "기존_시간(h)": round(th_f, 2),
            "기존_단가(원/h)": int(round(tr_f)),
            "기존_인건비(원)": int(round(t_cost)),
            "AI후_담당직무(준비·검수포함)": ai_role + ("" if includes_prompt_qa else " ⚠️[프롬프트/검수시간 확인필요]"),
            "AI후_시간(h)": round(ah_f, 2),
            "AI후_단가(원/h)": int(round(ar_f)),
            "AI후_인건비(원)": int(round(a_cost)),
            "시간증감(h)": round(h_diff, 2),
            "인건비증감(원)": int(round(c_diff)),
            "판정": status_label,
        })

    is_on_hold = len(missing_fields) > 0

    # AI 사용료 배부액 계산
    sub_monthly = float(payload.get("ai_subscription_monthly") or 0.0)
    alloc_pct = float(payload.get("ai_allocation_pct") or 0.0)
    api_direct = float(payload.get("ai_api_direct_cost") or 0.0)
    ai_usage_allocated = (sub_monthly * (alloc_pct / 100.0)) + api_direct

    # 원칙 5: 작업시간에 포함된 비용을 별도 항목으로 중복 합산하지 않는다.
    raw_extra_qa = float(payload.get("extra_qa_cost") or 0.0)
    qa_in_hours = bool(payload.get("extra_qa_already_in_hours", True))
    if qa_in_hours and raw_extra_qa > 0:
        effective_extra_qa = 0.0
        qa_dedup_message = (
            f"입력된 추가 검수·보정비(₩{raw_extra_qa:,.0f})는 이미 세부 작업시간 인건비에 포함되어 있으므로 "
            f"중복 합산에서 자동 제외(₩0 반영)했습니다 (분석 원칙 5 준수)."
        )
    else:
        effective_extra_qa = raw_extra_qa
        qa_dedup_message = (
            f"작업시간 외 별도 지출 검수·재작업 비용 ₩{effective_extra_qa:,.0f}을 AI 활용 비용에 합산했습니다."
            if effective_extra_qa > 0
            else "별도 추가 검수·보정 비용 없음 (작업시간 내 포함)."
        )

    # 원칙 6: 자재·제작·운송·시공비는 확인된 변화가 있을 때만 조정한다.
    direct_trad = float(payload.get("direct_expense_trad") or 0.0)
    direct_ai_input = float(payload.get("direct_expense_ai") or 0.0)
    direct_verified = bool(payload.get("direct_expense_verified_change", False))

    if not direct_verified and direct_ai_input != direct_trad:
        effective_direct_ai = direct_trad
        direct_expense_message = (
            f"자재·제작·운송·시공비 등 직접경비 변동(입력값 ₩{direct_ai_input:,.0f})에 대한 확인된 변화 근거가 체크되지 않아, "
            f"기존 직접경비(₩{direct_trad:,.0f})와 동일하게 유지했습니다 (분석 원칙 6 준수)."
        )
    else:
        effective_direct_ai = direct_ai_input
        direct_expense_message = (
            f"확인된 직접경비 변화 반영: 기존 ₩{direct_trad:,.0f} → AI 활용 후 ₩{effective_direct_ai:,.0f}"
            if direct_verified and direct_ai_input != direct_trad
            else f"자재·제작·운송·시공 등 직접경비 동일 유지 (₩{direct_trad:,.0f}, 분석 원칙 6 준수)."
        )

    total_project_est = float(payload.get("total_project_estimate") or 0.0)
    vendor_reflect_pct = float(payload.get("vendor_quote_reflection_pct") or 0.0)
    uncertainty_pct = float(payload.get("uncertainty_range_pct") or 0.0)
    data_basis = (payload.get("data_basis") or "담당자 추정").strip()

    if is_on_hold:
        return {
            "is_on_hold": True,
            "hold_reason": "필수 작업시간 또는 단가 정보가 누락되어 임의 추정을 배제하고 '산출 보류' 처리했습니다 (분석 원칙 7).",
            "missing_fields": missing_fields,
            "condition_differences": condition_differences,
            "analyzed_tasks": analyzed_tasks,
            "qa_dedup_message": qa_dedup_message,
            "direct_expense_message": direct_expense_message,
            "data_basis": data_basis,
            "data_basis_detail": payload.get("data_basis_detail", ""),
            "client_summary_3_sentences": [
                f"1. [{work_item or '본 과업'}]의 기존 방식 대비 AI 활용 비용 분석을 수행했으나, 필수 입력 항목({', '.join(missing_fields[:3])})이 확인되지 않아 분석 원칙에 따라 확정 산출을 보류했습니다.",
                "2. AI 사용만으로 임의의 절감률을 가정하지 않는다는 원칙에 의거하여, 누락된 작업별 실측 시간과 적용 직무 단가가 확보되는 즉시 정밀 재산출을 진행합니다.",
                "3. 정확한 견적 반영을 위해 해당 공정의 시간당 기준 단가와 AI 프롬프트·검수 소요시간을 입력해 주시기 바랍니다.",
            ],
        }

    # [계산 공식]
    # 기존 비용 = 기존 인건비 + 기존 직접경비
    trad_total_cost = trad_labor_total + direct_trad
    # AI 활용 비용 = AI 활용 후 인건비 + AI 사용료 배부액 + 별도 추가 비용 + 기타 직접경비
    ai_total_cost = ai_labor_total + ai_usage_allocated + effective_extra_qa + effective_direct_ai
    # 순절감액 = 기존 비용 - AI 활용 비용
    net_cost_saving = trad_total_cost - ai_total_cost
    net_hours_saving = trad_hours_total - ai_hours_total

    # 비율 계산 (분모가 0이거나 누락된 경우 계산하지 않음)
    if trad_hours_total > 0:
        time_saving_rate: Optional[float] = (net_hours_saving / trad_hours_total) * 100.0
    else:
        time_saving_rate = None

    if trad_total_cost > 0:
        task_cost_saving_rate: Optional[float] = (net_cost_saving / trad_total_cost) * 100.0
    else:
        task_cost_saving_rate = None

    if total_project_est > 0:
        project_cost_saving_rate: Optional[float] = (net_cost_saving / total_project_est) * 100.0
    else:
        project_cost_saving_rate = None

    # 원칙 8: 보수·기준·낙관 3단계 시나리오 계산 (AI 작업시간 및 추가 검수 변동폭 ±uncertainty_pct 반영)
    u_ratio = max(0.0, min(0.8, uncertainty_pct / 100.0))
    # 보수적 시나리오: AI 작업시간이 예상보다 (1 + u_ratio)배 더 소요됨
    ai_labor_conservative = ai_labor_total * (1.0 + u_ratio)
    ai_total_conservative = ai_labor_conservative + ai_usage_allocated + effective_extra_qa + effective_direct_ai
    saving_conservative = trad_total_cost - ai_total_conservative

    # 낙관적 시나리오: AI 숙련도 향상으로 AI 작업시간이 (1 - u_ratio)배로 단축됨
    ai_labor_optimistic = ai_labor_total * (1.0 - u_ratio)
    ai_total_optimistic = ai_labor_optimistic + ai_usage_allocated + effective_extra_qa + effective_direct_ai
    saving_optimistic = trad_total_cost - ai_total_optimistic

    scenarios = {
        "conservative": {
            "label": f"보수 시나리오 (AI 공수 +{uncertainty_pct:.0f}% 가산)",
            "ai_cost": ai_total_conservative,
            "net_saving": saving_conservative,
            "saving_rate": ((saving_conservative / trad_total_cost) * 100.0) if trad_total_cost > 0 else None,
        },
        "baseline": {
            "label": "기준 시나리오 (입력 기준값)",
            "ai_cost": ai_total_cost,
            "net_saving": net_cost_saving,
            "saving_rate": task_cost_saving_rate,
        },
        "optimistic": {
            "label": f"낙관 시나리오 (AI 공수 -{uncertainty_pct:.0f}% 단축)",
            "ai_cost": ai_total_optimistic,
            "net_saving": saving_optimistic,
            "saving_rate": ((saving_optimistic / trad_total_cost) * 100.0) if trad_total_cost > 0 else None,
        },
    }

    # 원칙 10: 내부 인건비 환산 효과 / 실제 지출 절감액 / 공급사 견적 반영액 구분
    direct_expense_saving = direct_trad - effective_direct_ai
    actual_cash_outflow_saving = external_vendor_labor_saving + direct_expense_saving - ai_usage_allocated - effective_extra_qa
    vendor_quote_reflection_amount = max(0.0, external_vendor_labor_saving + direct_expense_saving) * (vendor_reflect_pct / 100.0)

    # 원칙 9: 절감액 음수 시 '비용 증가' 명시
    is_cost_increase = net_cost_saving < 0
    is_time_increase = net_hours_saving < 0

    cost_effect_word = (
        f"순절감 ₩{net_cost_saving:,.0f} ({task_cost_saving_rate:.1f}% 절감)"
        if (not is_cost_increase and task_cost_saving_rate is not None)
        else (f"비용 증가 +₩{abs(net_cost_saving):,.0f} ({abs(task_cost_saving_rate or 0):.1f}% 증가)" if is_cost_increase else f"순절감 ₩{net_cost_saving:,.0f}")
    )
    time_effect_word = (
        f"{net_hours_saving:.1f}시간 단축 ({time_saving_rate:.1f}% 절감)"
        if (not is_time_increase and time_saving_rate is not None)
        else f"{abs(net_hours_saving):.1f}시간 증가 ({abs(time_saving_rate or 0):.1f}% 증가)"
    )

    proj_rate_phrase = (
        f", 전체 프로젝트 견적(₩{total_project_est:,.0f}) 대비 절감률은 {project_cost_saving_rate:.2f}%입니다."
        if (project_cost_saving_rate is not None and not is_cost_increase)
        else (
            f", 전체 프로젝트 견적(₩{total_project_est:,.0f}) 대비 비용 증가율은 +{abs(project_cost_saving_rate):.2f}%입니다."
            if (project_cost_saving_rate is not None and is_cost_increase)
            else " (전체 프로젝트 총견적 미입력으로 전체 견적 대비 비율은 산출 제외)."
        )
    )

    # 출력 F: 광고주 보고용 요약 3문장
    client_summary_3_sentences = [
        f"1. [{work_item}] 과업에 대해 동일한 산출물 품질 기준을 적용하여 분석한 결과, 자료 준비·프롬프트 작성·검수 시간을 모두 포함하더라도 총 작업시간은 기존 {trad_hours_total:.1f}시간에서 AI 활용 후 {ai_hours_total:.1f}시간으로 {time_effect_word}됩니다.",
        f"2. AI 구독료·API 배부액(₩{ai_usage_allocated:,.0f})과 직접경비(₩{effective_direct_ai:,.0f})를 반영한 해당 업무 총비용은 기존 ₩{trad_total_cost:,.0f}에서 ₩{ai_total_cost:,.0f}으로 변동되어 {cost_effect_word} 효과가 발생하며{proj_rate_phrase}",
        f"3. 이 중 내부 인건비 환산 효과는 ₩{internal_labor_saving:,.0f}, 외주·실지출 순절감액은 ₩{actual_cash_outflow_saving:,.0f}이며, 공급사 협의에 따라 실제 제출 견적서에 즉시 감액 반영 가능한 금액은 ₩{vendor_quote_reflection_amount:,.0f}({data_basis} 기준)입니다.",
    ]

    return {
        "is_on_hold": False,
        "missing_fields": [],
        "condition_differences": condition_differences,
        "analyzed_tasks": analyzed_tasks,
        "trad_hours_total": trad_hours_total,
        "ai_hours_total": ai_hours_total,
        "net_hours_saving": net_hours_saving,
        "is_time_increase": is_time_increase,
        "time_saving_rate": time_saving_rate,
        "trad_labor_total": trad_labor_total,
        "ai_labor_total": ai_labor_total,
        "direct_trad": direct_trad,
        "effective_direct_ai": effective_direct_ai,
        "ai_usage_allocated": ai_usage_allocated,
        "effective_extra_qa": effective_extra_qa,
        "trad_total_cost": trad_total_cost,
        "ai_total_cost": ai_total_cost,
        "net_cost_saving": net_cost_saving,
        "is_cost_increase": is_cost_increase,
        "task_cost_saving_rate": task_cost_saving_rate,
        "total_project_est": total_project_est,
        "project_cost_saving_rate": project_cost_saving_rate,
        "internal_labor_saving": internal_labor_saving,
        "external_vendor_labor_saving": external_vendor_labor_saving,
        "actual_cash_outflow_saving": actual_cash_outflow_saving,
        "vendor_quote_reflection_amount": vendor_quote_reflection_amount,
        "vendor_reflect_pct": vendor_reflect_pct,
        "scenarios": scenarios,
        "qa_dedup_message": qa_dedup_message,
        "direct_expense_message": direct_expense_message,
        "data_basis": data_basis,
        "data_basis_detail": payload.get("data_basis_detail", ""),
        "ai_allocation_basis": payload.get("ai_allocation_basis", ""),
        "client_summary_3_sentences": client_summary_3_sentences,
    }


def export_ai_cost_report_markdown(payload: Dict[str, Any], res: Dict[str, Any]) -> str:
    """출력 A ~ F 전 항목을 포함한 공식 마크다운 리포트를 생성합니다."""
    lines = [
        f"# 📊 전시·BTL 프로젝트 AI 활용 작업시간 및 비용 비교 분석서",
        f"- **분석 대상 업무**: {payload.get('work_item', '-')}",
        f"- **데이터 근거 분류**: `{res.get('data_basis', '-')}` ({res.get('data_basis_detail', '-')})",
        "",
        "---",
        "## A. 비교 조건 및 데이터 누락 사항",
        f"- **기존 산출물·수량·품질 기준**: {payload.get('deliverable_trad', '-')}",
        f"- **AI 활용 산출물·수량·품질 기준**: {payload.get('deliverable_ai', '-')}",
        f"- **기존 수정 횟수 및 납기**: {payload.get('revision_lead_trad', '-')}",
        f"- **AI 활용 수정 횟수 및 납기**: {payload.get('revision_lead_ai', '-')}",
    ]
    if res.get("condition_differences"):
        lines.append("- **⚠️ 비교 조건 차이 고지 (원칙 2)**:")
        for d in res["condition_differences"]:
            lines.append(f"  - {d}")
    else:
        lines.append("- **✅ 비교 조건 동일성 확인**: 산출물 종류·수량·품질 기준이 동일합니다.")

    if res.get("is_on_hold"):
        lines.append(f"- **⏸️ 산출 보류 판정 (원칙 7)**: {res.get('hold_reason')}")
        lines.append(f"- **추가 입력이 필요한 필수 항목**: {', '.join(res.get('missing_fields', []))}")
        lines.append("")
        lines.append("## F. 광고주 보고용 요약 3문장")
        for s in res.get("client_summary_3_sentences", []):
            lines.append(f"> {s}")
        return "\n".join(lines)

    lines.extend([
        "- **✅ 필수 데이터 완결성**: 모든 세부 작업의 시간 및 단가가 정상 입력되었습니다.",
        "",
        "## B. 작업별 기존 시간·AI 활용 후 시간·비용 비교표",
        "| 순번 | 세부 작업명 | AI 적용 범위 | 비용 주체 | 기존 시간(h) | 기존 인건비(원) | AI후 시간(h) | AI후 인건비(원) | 인건비 증감(원) | 판정 |",
        "|---|---|---|---|---:|---:|---:|---:|---:|---|",
    ])
    for r in res["analyzed_tasks"]:
        lines.append(
            f"| {r['순번']} | {r['세부작업명']} | {r['AI적용범위']} | {r['비용주체']} | "
            f"{r['기존_시간(h)']} | ₩{r['기존_인건비(원)']:,} | {r['AI후_시간(h)']} | "
            f"₩{r['AI후_인건비(원)']:,} | ₩{r['인건비증감(원)']:,} | {r['판정']} |"
        )

    t_rate_str = f"{res['time_saving_rate']:.1f}%" if res["time_saving_rate"] is not None else "산출 제외(분모 0)"
    c_rate_str = f"{res['task_cost_saving_rate']:.1f}%" if res["task_cost_saving_rate"] is not None else "산출 제외(분모 0)"
    p_rate_str = f"{res['project_cost_saving_rate']:.2f}%" if res["project_cost_saving_rate"] is not None else "산출 보류(전체 견적 미입력/0)"

    lines.extend([
        "",
        "## C. 시간 절감률 / 업무 비용 절감률 / 전체 견적 절감률",
        f"- **기존 총 비용**: ₩{res['trad_total_cost']:,.0f} (인건비 ₩{res['trad_labor_total']:,.0f} + 직접경비 ₩{res['direct_trad']:,.0f})",
        f"- **AI 활용 총 비용**: ₩{res['ai_total_cost']:,.0f} (AI후 인건비 ₩{res['ai_labor_total']:,.0f} + AI 사용료 배부액 ₩{res['ai_usage_allocated']:,.0f} + 별도 추가비용 ₩{res['effective_extra_qa']:,.0f} + 직접경비 ₩{res['effective_direct_ai']:,.0f})",
        f"- **순절감액 (기존 - AI)**: {'비용 증가 +₩' + format(abs(res['net_cost_saving']), ',.0f') if res['is_cost_increase'] else '₩' + format(res['net_cost_saving'], ',.0f')}",
        f"- **1) 작업시간 절감률**: {t_rate_str} ({res['trad_hours_total']:.1f}h → {res['ai_hours_total']:.1f}h)",
        f"- **2) 업무 비용 절감률**: {c_rate_str}",
        f"- **3) 전체 프로젝트 견적 절감률**: {p_rate_str}",
        "",
        "## D. 인건비 환산 효과 / 실제 지출 절감 / 견적 반영액 구분 (원칙 10)",
        f"- **내부 인건비 환산 효과 (사내 리소스 절감)**: ₩{res['internal_labor_saving']:,.0f}",
        f"- **실제 지출 절감액 (외주비·직접비 절감 - AI 배부액·추가비)**: ₩{res['actual_cash_outflow_saving']:,.0f}",
        f"- **공급사/광고주 견적 반영액 (반영률 {res['vendor_reflect_pct']:.0f}% 적용)**: ₩{res['vendor_quote_reflection_amount']:,.0f}",
        "",
        "## E. 실측·추정 여부와 계산 근거",
        f"- **데이터 출처 및 근거**: [{res['data_basis']}] {res.get('data_basis_detail', '-')}",
        f"- **AI 구독료/API 배부 기준**: {res.get('ai_allocation_basis', '-')}",
        f"- **중복 합산 방지 검증 (원칙 5)**: {res.get('qa_dedup_message', '-')}",
        f"- **직접경비 조정 검증 (원칙 6)**: {res.get('direct_expense_message', '-')}",
        "",
        "## F. 광고주 보고용 요약 3문장",
    ])
    for s in res.get("client_summary_3_sentences", []):
        lines.append(f"> {s}")

    return "\n".join(lines)
