# -*- coding: utf-8 -*-
"""
견적감독관 AI AX Agent 2.0 — 핵심 자동화 엔진 (ax_agent_engine.py)
"견적서를 올리면 AI가 분석하고, 비교하고, 검증한다."

[지원 파이프라인]
- STEP 01: 견적서 업로드 및 데이터 인식 (PDF, XLSX, XLS, CSV 자동 파싱, 시트 탐색, 불확실 항목 감지, 원본 보존)
- STEP 02: AI 견적서 자동 분해 (10대 비용 유형 분류 + '1식' 항목 세부 AI 추정 분해 및 사용자 승인/수정)
- STEP 03: 공공기관 및 공신력 있는 단가 자료 비교 (7대 다차원 비교 기준, 신뢰도 산출, 사용자 엑셀/CSV 단가 DB 등록)
- STEP 04: AI 견적 적정성 5대 기준 검토 (①단가 ②수량 ③중복 ④누락 ⑤산출구조 + GREEN/YELLOW/RED 판정 근거)
- STEP 05: AI 종합 검토 보고서 10대 섹션 생성 및 PDF / Excel 다운로드
- STEP 07: 사용자 중심 AI 업무 안내 메시지 생성
- STEP 08: 프로젝트별 분석 이력 영구 저장/복원 및 기준 단가 버전 비교
"""

import io
import os
import re
import json
import zlib
import math
from datetime import datetime
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import openpyxl
import pandas as pd
from PIL import Image, ImageDraw, ImageFont

from auditor.loader import load_workbook_safe, read_estimate_sheet, find_best_estimate_sheet
from auditor.diagnostics import OFFICIAL_BENCHMARKS

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
BENCHMARK_DB_PATH = DATA_DIR / "ax_public_price_db.json"
HISTORY_DB_PATH = DATA_DIR / "ax_analysis_history.json"
UPLOAD_ARCHIVE_DIR = DATA_DIR / "uploaded_estimates"

# 10대 표준 비용 유형 (STEP 02)
COST_TYPES_10: List[str] = [
    "1. 재료비",
    "2. 노무비",
    "3. 장비비",
    "4. 운송비",
    "5. 설치비",
    "6. 제작비",
    "7. 경비",
    "8. 일반관리비",
    "9. 기업이윤",
    "10. 기타 비용",
]

# 초기 시드 공공기관 및 공신력 있는 단가 데이터베이스 (STEP 03)
DEFAULT_PUBLIC_PRICE_RECORDS: List[Dict[str, Any]] = [
    {
        "record_id": "PUB-001",
        "source": "조달청 나라장터 종합쇼핑몰 (표준시장단가)",
        "item_name": "전시 가벽 및 목공 가설 구조물 제작",
        "spec": "방염 MDF 9T + 각재 프레임 + 친환경 수성도장",
        "unit": "㎡",
        "base_price": 145000.0,
        "base_year": "2026",
        "applied_date": "2026-01-01",
        "region": "전국 (수도권 기준)",
        "vat_included": False,
        "registered_at": "2026-01-15",
        "category_hint": "6. 제작비",
        "keywords": ["가설", "가벽", "목공", "월", "부스", "구조물", "벽체", "수장"],
    },
    {
        "record_id": "PUB-002",
        "source": "조달청 가격정보 및 중소기업중앙회(KBIZ) 제조노임",
        "item_name": "체험용 핸즈온 테이블 및 맞춤 쇼케이스 집기",
        "spec": "갈바 EGI 1.6T 절곡 + 분체도장 + 인조대리석/조광아크릴 상판",
        "unit": "EA",
        "base_price": 2400000.0,
        "base_year": "2026",
        "applied_date": "2026-01-01",
        "region": "전국",
        "vat_included": False,
        "registered_at": "2026-01-15",
        "category_hint": "6. 제작비",
        "keywords": ["테이블", "핸즈온", "집기", "쇼케이스", "거치대", "데스크", "카운터", "가구", "판매 테이블"],
    },
    {
        "record_id": "PUB-003",
        "source": "나라장터 종합쇼핑몰 디지털 사이니지 단가",
        "item_name": "43~55인치 UHD 상업용 디지털 사이니지 및 브라켓",
        "spec": "500nit 이상 상업용 패널 + 벽부/매립형 마운트",
        "unit": "EA",
        "base_price": 1350000.0,
        "base_year": "2026",
        "applied_date": "2026-01-01",
        "region": "전국",
        "vat_included": False,
        "registered_at": "2026-01-15",
        "category_hint": "3. 장비비",
        "keywords": ["사이니지", "디스플레이", "모니터", "LED", "DID", "영상", "미디어", "스크린", "키오스크"],
    },
    {
        "record_id": "PUB-004",
        "source": "대한건설협회 시중노임단가 및 표준품셈 (전기·조명)",
        "item_name": "전시 공간 전기 배선 및 라인 LED 간접조명 공사",
        "spec": "고연색성 LED 바 + 안정기 + 난연 CD관 배선",
        "unit": "식",
        "base_price": 4200000.0,
        "base_year": "2026",
        "applied_date": "2026-01-01",
        "region": "수도권",
        "vat_included": False,
        "registered_at": "2026-01-15",
        "category_hint": "5. 설치비",
        "keywords": ["전기", "조명", "배선", "라이팅", "분전반", "간접조명"],
    },
    {
        "record_id": "PUB-005",
        "source": "공신력 있는 물가정보 자료 (실사출력·사인물)",
        "item_name": "고해상도 그래픽 실사출력 및 아크릴 스카시 사인",
        "spec": "UV 실사출력 + 아크릴 5T~10T 레이저 커팅",
        "unit": "식",
        "base_price": 2800000.0,
        "base_year": "2026",
        "applied_date": "2026-01-01",
        "region": "전국",
        "vat_included": False,
        "registered_at": "2026-01-15",
        "category_hint": "1. 재료비",
        "keywords": ["그래픽", "사인", "출력", "시트", "스카시", "로고", "패널", "네온", "거울 월"],
    },
    {
        "record_id": "PUB-006",
        "source": "대한건설협회 공표 시중노임단가 (보통인부·내선전공·목공)",
        "item_name": "현장 설치·시공·철거 전문 기능공 노임",
        "spec": "1일 8시간 기준 (주간 표준 노임)",
        "unit": "M/D",
        "base_price": 265000.0,
        "base_year": "2026",
        "applied_date": "2026-01-01",
        "region": "전국",
        "vat_included": False,
        "registered_at": "2026-01-15",
        "category_hint": "2. 노무비",
        "keywords": ["인건비", "노무", "설치", "시공", "철거", "인력", "공수", "작업자"],
    },
    {
        "record_id": "PUB-007",
        "source": "한국디자인진흥원(KIDP) 산업디자인 개발 대가기준",
        "item_name": "전시 공간·경험(BX) 3D 공간설계 및 디자이너 인건비",
        "spec": "책임/선임 디자이너 1일(M/D) 기준",
        "unit": "M/D",
        "base_price": 386000.0,
        "base_year": "2026",
        "applied_date": "2026-01-01",
        "region": "전국",
        "vat_included": False,
        "registered_at": "2026-01-15",
        "category_hint": "2. 노무비",
        "keywords": ["디자인", "설계", "기획", "투시도", "도면", "감리", "디렉팅"],
    },
    {
        "record_id": "PUB-008",
        "source": "한국소프트웨어산업협회(KOSA) SW기술자 평균임금",
        "item_name": "인터랙티브 센서·체험 앱(APK) 응용SW 개발자 노임",
        "spec": "응용SW개발자 일평균 임금",
        "unit": "M/D",
        "base_price": 412000.0,
        "base_year": "2026",
        "applied_date": "2026-01-01",
        "region": "전국",
        "vat_included": False,
        "registered_at": "2026-01-15",
        "category_hint": "2. 노무비",
        "keywords": ["SW", "소프트웨어", "앱", "코딩", "프로그래밍", "센서", "인터랙티브", "콘텐츠", "Multi-tasking"],
    },
    {
        "record_id": "PUB-009",
        "source": "공공기관 표준 물류·화물자동차 운임 자료",
        "item_name": "전시 집기·구조물 5톤 무진동 탑차 왕복 운송 및 양중",
        "spec": "수도권 50km 이내 5톤 화물차 1대 기준",
        "unit": "회",
        "base_price": 650000.0,
        "base_year": "2026",
        "applied_date": "2026-01-01",
        "region": "수도권",
        "vat_included": False,
        "registered_at": "2026-01-15",
        "category_hint": "4. 운송비",
        "keywords": ["운송", "물류", "운반", "배차", "트럭", "양중", "용차"],
    },
    {
        "record_id": "PUB-010",
        "source": "조달청 공사원가계산 제비율 적용기준 (국가계약법 시행규칙)",
        "item_name": "일반관리비 (재료비+노무비+경비 합계의 5~6% 이내)",
        "spec": "국가계약법 표준 일반관리비율 5.5% 기준",
        "unit": "식",
        "base_price": 0.0,
        "base_year": "2026",
        "applied_date": "2026-01-01",
        "region": "전국",
        "vat_included": False,
        "registered_at": "2026-01-15",
        "category_hint": "8. 일반관리비",
        "keywords": ["일반관리비", "관리비", "행정비", "운영관리"],
    },
    {
        "record_id": "PUB-011",
        "source": "조달청 원가계산 제비율 및 엔지니어링 대가기준(KENCA)",
        "item_name": "기업이윤 (노무비+경비+일반관리비의 10~15% 이내)",
        "spec": "공공계약 적정 이윤율上限 10% 기준",
        "unit": "식",
        "base_price": 0.0,
        "base_year": "2026",
        "applied_date": "2026-01-01",
        "region": "전국",
        "vat_included": False,
        "registered_at": "2026-01-15",
        "category_hint": "9. 기업이윤",
        "keywords": ["이윤", "기업이윤", "수수료", "대행료", "마진", "프로핏"],
    },
]


# ==============================================================================
# 공공기관 및 공신력 있는 단가 데이터베이스 관리 (STEP 03 & STEP 08)
# ==============================================================================
def load_public_price_db() -> Dict[str, Any]:
    """등록된 공공기관/물가 단가 데이터베이스를 로드합니다."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not BENCHMARK_DB_PATH.exists():
        init_db = {
            "version": "2026.11-v1",
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "records": DEFAULT_PUBLIC_PRICE_RECORDS,
        }
        BENCHMARK_DB_PATH.write_text(json.dumps(init_db, ensure_ascii=False, indent=2), encoding="utf-8")
        return init_db
    try:
        data = json.loads(BENCHMARK_DB_PATH.read_text(encoding="utf-8"))
        if not data.get("records"):
            data["records"] = DEFAULT_PUBLIC_PRICE_RECORDS
        return data
    except Exception:
        return {
            "version": "2026.11-v1",
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "records": DEFAULT_PUBLIC_PRICE_RECORDS,
        }


def save_public_price_records(new_records: List[Dict[str, Any]], replace_all: bool = False) -> Dict[str, Any]:
    """사용자 업로드(Excel/CSV) 또는 개별 입력으로 기준 단가 DB를 업데이트하고 버전을 갱신합니다."""
    db = load_public_price_db()
    existing = [] if replace_all else db.get("records", [])
    today_str = datetime.now().strftime("%Y-%m-%d")

    for idx, rec in enumerate(new_records):
        item_name = str(rec.get("item_name") or rec.get("품목명") or "").strip()
        if not item_name:
            continue
        base_price_raw = rec.get("base_price") if "base_price" in rec else rec.get("기준가격", rec.get("기준단가", 0))
        try:
            base_price = float(str(base_price_raw).replace(",", "").replace("₩", "").strip() or 0)
        except Exception:
            base_price = 0.0

        kw_raw = rec.get("keywords")
        if isinstance(kw_raw, str):
            kws = [k.strip() for k in kw_raw.split(",") if k.strip()]
        elif isinstance(kw_raw, list):
            kws = kw_raw
        else:
            kws = [w for w in re.split(r"[\s\-_/()]+", item_name) if len(w) >= 2]

        normalized = {
            "record_id": str(rec.get("record_id") or f"USR-{len(existing) + idx + 1:03d}"),
            "source": str(rec.get("source") or rec.get("자료출처") or "사용자 등록 공인단가 DB"),
            "item_name": item_name,
            "spec": str(rec.get("spec") or rec.get("규격") or "표준 규격"),
            "unit": str(rec.get("unit") or rec.get("단위") or "EA"),
            "base_price": base_price,
            "base_year": str(rec.get("base_year") or rec.get("기준연도") or "2026"),
            "applied_date": str(rec.get("applied_date") or rec.get("적용날짜") or today_str),
            "region": str(rec.get("region") or rec.get("지역") or "전국"),
            "vat_included": bool(rec.get("vat_included") or str(rec.get("부가세포함여부", "N")).upper() in ("Y", "TRUE", "포함")),
            "registered_at": today_str,
            "category_hint": str(rec.get("category_hint") or rec.get("비용유형") or "6. 제작비"),
            "keywords": kws,
        }
        existing.append(normalized)

    ver_num = len(existing)
    db["version"] = f"2026.11-v{ver_num}"
    db["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    db["records"] = existing
    BENCHMARK_DB_PATH.write_text(json.dumps(db, ensure_ascii=False, indent=2), encoding="utf-8")
    return db


# ==============================================================================
# STEP 01: 견적서 업로드 및 데이터 자동 인식 (PDF / XLSX / XLS / CSV)
# ==============================================================================
def _extract_text_lines_from_pdf_bytes(pdf_bytes: bytes) -> List[str]:
    """외부 바이너리 의존성 없이 PDF 바이트 스트림(FlateDecode 및 텍스트 블록)에서 텍스트 라인을 추출합니다."""
    raw_texts: List[str] = []

    # 1. 압축된 FlateDecode 스트림 해제 후 텍스트 추출
    for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", pdf_bytes, re.DOTALL):
        stream_data = match.group(1)
        for wbits in (zlib.MAX_WBITS, -zlib.MAX_WBITS):
            try:
                decompressed = zlib.decompress(stream_data, wbits)
                txt = decompressed.decode("utf-8", errors="ignore")
                for paren in re.findall(r"\(([^()]{2,200})\)", txt):
                    cleaned = paren.strip()
                    if len(cleaned) >= 2:
                        raw_texts.append(cleaned)
                break
            except Exception:
                continue

    # 2. 비압축 텍스트 블록 폴백
    plain_utf8 = pdf_bytes.decode("utf-8", errors="ignore")
    for line in plain_utf8.splitlines():
        s = line.strip()
        if any(ch.isdigit() for ch in s) and len(s) >= 4 and not s.startswith(("%PDF", "obj", "endobj", "xref")):
            raw_texts.append(s)

    return raw_texts


def parse_uploaded_estimate_file(
    file_bytes: bytes,
    file_name: str,
    preferred_sheet: Optional[str] = None,
) -> Dict[str, Any]:
    """
    업로드된 견적서(PDF, XLSX, XLS, CSV)를 자동 인식하여 기본 메타데이터와 세부 항목,
    확인 필요(불확실) 항목, 시트 목록을 추출합니다. 원본 파일은 디스크에 보존합니다.
    """
    UPLOAD_ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    safe_fname = re.sub(r"[^\w.\-가-힣 ()]", "_", file_name)
    saved_path = UPLOAD_ARCHIVE_DIR / f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{safe_fname}"
    try:
        saved_path.write_bytes(file_bytes)
    except Exception:
        pass

    ext = Path(file_name).suffix.lower()
    sheets: List[str] = []
    selected_sheet: str = "기본시트"
    raw_items: List[Dict[str, Any]] = []
    uncertain_notices: List[str] = []
    vendor_name = "협력사 미기재 (확인 요청)"
    estimate_title = Path(file_name).stem.replace("_", " ")
    estimate_date = datetime.now().strftime("%Y-%m-%d")

    if ext in (".xlsx", ".xls"):
        wb = load_workbook_safe(io.BytesIO(file_bytes), file_name)
        sheets = list(wb.sheetnames)
        best_s, _ = find_best_estimate_sheet(wb, preferred_sheet)
        selected_sheet = preferred_sheet if (preferred_sheet and preferred_sheet in sheets) else (best_s or sheets[0])

        # 상단 1~8행에서 견적서 제목, 업체명, 작성일 메타데이터 탐색
        ws = wb[selected_sheet]
        for r_idx in range(1, min(10, ws.max_row + 1)):
            row_vals = [str(ws.cell(row=r_idx, column=c).value or "").strip() for c in range(1, min(12, ws.max_column + 1))]
            joined = " ".join([v for v in row_vals if v])
            if any(k in joined for k in ["업체", "공급자", "상호", "협력사", "(주)"]):
                vendor_name = joined[:60]
            if re.search(r"202\d[-./]\d{1,2}[-./]\d{1,2}", joined):
                m_dt = re.search(r"202\d[-./]\d{1,2}[-./]\d{1,2}", joined)
                if m_dt:
                    estimate_date = m_dt.group(0).replace(".", "-").replace("/", "-")

        # 시트 파싱 (선택 시트에 항목이 없으면 다른 시트 자동 폴백)
        parsed_est = []
        parse_warnings = []
        try:
            parsed_est, _, _, parse_warnings = read_estimate_sheet(ws, file_name, selected_sheet)
        except Exception as e_first:
            for alt_s in sheets:
                if alt_s == selected_sheet:
                    continue
                try:
                    alt_items, _, _, alt_w = read_estimate_sheet(wb[alt_s], file_name, alt_s)
                    if alt_items:
                        parsed_est = alt_items
                        parse_warnings = alt_w
                        selected_sheet = alt_s
                        uncertain_notices.append(f"자동 시트 탐색을 통해 견적 데이터가 위치한 '{alt_s}' 시트를 선택했습니다.")
                        break
                except Exception:
                    continue
            if not parsed_est:
                uncertain_notices.append(f"표준 헤더 자동 인식에 주의가 필요합니다: {str(e_first)}")

        uncertain_notices.extend(parse_warnings)
        for idx, it in enumerate(parsed_est):
            qty = float(it.get("수량", 1.0) or 1.0)
            unit_price = float(it.get("단가", 0.0) or 0.0)
            amount = float(it.get("금액", 0.0) or (qty * unit_price))
            if unit_price == 0.0 and amount > 0 and qty > 0:
                unit_price = round(amount / qty, 0)
            unit_str = str(it.get("단위") or ("식" if qty == 1 else "EA")).strip()
            spec_str = str(it.get("규격") or it.get("세부내용") or it.get("비고") or "").strip()
            note_str = str(it.get("비고") or "").strip()
            basis_str = str(it.get("산출근거") or ("단가×수량 산출" if unit_price > 0 else "산출근거 미기재")).strip()

            is_uncertain = (unit_price <= 0) or (unit_str in ("식", "1식", "SET", "set", "Lot")) or not spec_str
            if is_uncertain and len(uncertain_notices) < 8:
                uncertain_notices.append(
                    f"항목 #{idx+1} '{it.get('항목명')}': 규격 또는 세부 산출근거('1식' 묶음 여부) 확인이 권장됩니다."
                )

            raw_items.append({
                "순번": idx + 1,
                "원본항목명": str(it.get("항목명", f"항목 {idx+1}")),
                "규격": spec_str or "규격 미기재",
                "단위": unit_str,
                "수량": qty,
                "단가": unit_price,
                "금액": amount,
                "비고": note_str,
                "산출근거": basis_str,
                "확인필요여부": is_uncertain,
            })

    elif ext == ".csv":
        sheets = ["CSV_데이터"]
        selected_sheet = "CSV_데이터"
        try:
            df_csv = pd.read_csv(io.BytesIO(file_bytes), encoding="utf-8-sig")
        except Exception:
            df_csv = pd.read_csv(io.BytesIO(file_bytes), encoding="cp949")

        col_map: Dict[str, str] = {}
        for col in df_csv.columns:
            c_clean = str(col).strip()
            if any(k in c_clean for k in ["품목", "항목", "내역", "명칭", "name", "item"]):
                col_map.setdefault("name", col)
            elif any(k in c_clean for k in ["규격", "사양", "스펙", "spec"]):
                col_map.setdefault("spec", col)
            elif any(k in c_clean for k in ["단위", "unit"]):
                col_map.setdefault("unit", col)
            elif any(k in c_clean for k in ["수량", "qty", "quantity"]):
                col_map.setdefault("qty", col)
            elif any(k in c_clean for k in ["단가", "price", "rate"]):
                col_map.setdefault("price", col)
            elif any(k in c_clean for k in ["금액", "합계", "총액", "amount", "total"]):
                col_map.setdefault("amount", col)
            elif any(k in c_clean for k in ["비고", "note", "remark"]):
                col_map.setdefault("note", col)

        name_col = col_map.get("name", df_csv.columns[0])
        for idx, row in df_csv.iterrows():
            nm = str(row.get(name_col, "")).strip()
            if not nm or nm.lower() in ("nan", "합계", "총계", "소계"):
                continue
            try:
                qty = float(str(row.get(col_map.get("qty", ""), 1) or 1).replace(",", ""))
            except Exception:
                qty = 1.0
            try:
                price = float(str(row.get(col_map.get("price", ""), 0) or 0).replace(",", ""))
            except Exception:
                price = 0.0
            try:
                amt = float(str(row.get(col_map.get("amount", ""), qty * price) or (qty * price)).replace(",", ""))
            except Exception:
                amt = qty * price
            if price == 0.0 and amt > 0 and qty > 0:
                price = round(amt / qty, 0)

            unit_v = str(row.get(col_map.get("unit", ""), "식") or "식").strip()
            spec_v = str(row.get(col_map.get("spec", ""), "규격 미기재") or "규격 미기재").strip()
            note_v = str(row.get(col_map.get("note", ""), "") or "").strip()
            is_unc = (unit_v in ("식", "1식")) or (spec_v == "규격 미기재")

            raw_items.append({
                "순번": len(raw_items) + 1,
                "원본항목명": nm,
                "규격": spec_v,
                "단위": unit_v,
                "수량": qty,
                "단가": price,
                "금액": amt,
                "비고": note_v,
                "산출근거": "CSV 원본 추출",
                "확인필요여부": is_unc,
            })

    elif ext == ".pdf":
        sheets = ["PDF_문서추출"]
        selected_sheet = "PDF_문서추출"
        lines = _extract_text_lines_from_pdf_bytes(file_bytes)
        for line in lines:
            nums = re.findall(r"\d{1,3}(?:,\d{3})+|\d{5,10}", line)
            if nums:
                amt_val = float(nums[-1].replace(",", ""))
                price_val = float(nums[-2].replace(",", "")) if len(nums) >= 2 else amt_val
                qty_val = round(amt_val / price_val, 1) if (price_val > 0 and amt_val >= price_val) else 1.0
                title_part = re.sub(r"[\d,]+", " ", line).strip()
                if len(title_part) >= 2 and amt_val >= 10000:
                    raw_items.append({
                        "순번": len(raw_items) + 1,
                        "원본항목명": title_part[:50],
                        "규격": "PDF 표 추출 (사용자 확인 권장)",
                        "단위": "식" if qty_val == 1.0 else "EA",
                        "수량": qty_val,
                        "단가": price_val,
                        "금액": amt_val,
                        "비고": "PDF 자동인식",
                        "산출근거": "PDF 텍스트/표 파싱",
                        "확인필요여부": True,
                    })
        if not raw_items:
            uncertain_notices.append(
                "스캔 이미지형 PDF이거나 암호화된 표 구조입니다. 아래 편집 표에서 항목을 직접 입력하거나 확인해 주세요."
            )
            raw_items.append({
                "순번": 1,
                "원본항목명": f"{estimate_title} - 메인 구조물 제작 1식 (PDF 인식 확인 요망)",
                "규격": "스캔 PDF 수동 확인 필요",
                "단위": "식",
                "수량": 1.0,
                "단가": 15000000.0,
                "금액": 15000000.0,
                "비고": "PDF 인식 확인 요청",
                "산출근거": "원본 PDF 대조 필요",
                "확인필요여부": True,
            })

    supply_amount = sum(float(it.get("금액", 0.0) or 0.0) for it in raw_items)
    vat_amount = round(supply_amount * 0.1, 0)
    total_amount = supply_amount + vat_amount

    return {
        "file_name": file_name,
        "saved_path": str(saved_path),
        "file_ext": ext.upper().replace(".", ""),
        "estimate_title": estimate_title,
        "vendor_name": vendor_name,
        "estimate_date": estimate_date,
        "sheets": sheets,
        "selected_sheet": selected_sheet,
        "supply_amount": supply_amount,
        "vat_amount": vat_amount,
        "total_amount": total_amount,
        "item_count": len(raw_items),
        "uncertain_count": sum(1 for it in raw_items if it.get("확인필요여부")),
        "uncertain_notices": uncertain_notices,
        "items": raw_items,
    }


# ==============================================================================
# STEP 02: AI 견적서 10대 비용 유형 자동 분해 & '1식' 항목 AI 추정 분해
# ==============================================================================
def classify_item_cost_type_10(item_name: str, spec: str = "", unit: str = "") -> Tuple[str, str, str]:
    """품목명·규격·단위를 분석하여 10대 비용 유형, 표준화된 항목명, AI 분류 의견을 반환합니다."""
    text = f"{item_name} {spec} {unit}".lower()

    if any(k in text for k in ["이윤", "마진", "대행료", "수수료", "profit", "fee"]):
        return "9. 기업이윤", "기업이윤 및 대행수수료", "공공계약 원가계산 기준 이윤율(10% 이내) 적정성 검토 대상"
    if any(k in text for k in ["일반관리비", "관리비", "행정", "운영관리", "overhead"]):
        return "8. 일반관리비", "일반관리비 (간접운영비)", "직접비 합계 대비 법정 일반관리비율(5~6%) 준수 확인 대상"
    if any(k in text for k in ["운송", "물류", "운반", "배차", "트럭", "양중", "용차", "화물"]):
        return "4. 운송비", f"물류·운송 ({item_name})", "차량 톤수·이동 거리 및 왕복 배차 횟수 기준 검토"
    if any(k in text for k in ["설치", "시공", "철거", "조립", "해체", "셋업", "현장시공"]):
        return "5. 설치비", f"현장 설치·철거 ({item_name})", "현장 투입 인원(M/D) 및 야간/휴일 작업 여부에 따른 설치비 검증"
    if any(k in text for k in ["인건비", "노무", "인력", "공수", "디자이너", "개발자", "매니저", "감독", "요원", "m/d"]):
        return "2. 노무비", f"전문 인력 노무비 ({item_name})", "대한건설협회·KIDP·KOSA 공인 노임단가 및 투입 M/D 대조"
    if any(k in text for k in ["사이니지", "모니터", "디스플레이", "프로젝터", "장비", "렌탈", "임대", "음향", "중계", "키오스크", "조명기구", "전기"]):
        return "3. 장비비", f"디지털·전기 장비 ({item_name})", "조달청 나라장터 장비 단가 또는 렌탈 일수 기준 대조"
    if any(k in text for k in ["보험", "안전", "청소", "폐기물", "소모품", "경비", "복리후생", "산재", "식대", "숙박"]):
        return "7. 경비", f"현장 경비·안전관리 ({item_name})", "실비 정산 증빙 및 법정 경비 요율 확인"
    if any(k in text for k in ["자재", "원자재", "목재", "합판", "mdf", "아크릴", "시트", "페인트", "철재", "각재", "출력", "사인", "그래픽"]):
        return "1. 재료비", f"전시 자재·그래픽 ({item_name})", "규격·두께(T)·방염 여부 및 면적(㎡)당 자재 시세 비교"
    if any(k in text for k in ["제작", "가공", "구조물", "테이블", "부스", "집기", "쇼케이스", "가벽", "가설", "수장", "월", "키트", "모뉴먼트"]):
        return "6. 제작비", f"맞춤 구조물·집기 제작 ({item_name})", "자재비+가공비+제작인건비+마감비가 결합된 복합 제작비 항목"
    return "10. 기타 비용", f"기타 항목 ({item_name})", "세부 산출 내역서 및 단가 근거 확인 필요"


def decompose_lump_sum_item_ai(item: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    '1식(식/SET/Lot)'으로 묶여 있는 복합 항목을 세부 구성요소(주요 자재, 가공비, 제작 인건비,
    도장 및 마감비, 운송비, 설치비)로 'AI 추정 분해'합니다.
    원본에 없는 정보는 임의로 확정하지 않고 반드시 '[AI 추정 분해]'로 표기합니다.
    """
    total_amt = float(item.get("금액", 0.0) or 0.0)
    orig_name = str(item.get("원본항목명", "항목"))

    # 항목 성격에 따른 표준 원가 구성비 가이드 (전시/구조물 제작 표준품셈 기반 추정치)
    breakdown_ratios = [
        ("주요 자재 (MDF/스틸/아크릴 등 원자재)", "1. 재료비", 0.32, "면적·체적 대비 표준 자재 소요량 추정"),
        ("가공비 (CNC/레이저/절곡 정밀 가공)", "6. 제작비", 0.18, "외주 가공 공정 표준 단가 비율 추정"),
        ("제작 인건비 (공장 목공·금속 제작 노임)", "2. 노무비", 0.22, "KBIZ 제조 부문 시중노임단가 기준 공수 추정"),
        ("도장 및 마감비 (방염/퍼티/우레탄 도장)", "6. 제작비", 0.12, "표면 마감 등급 기준 추정"),
        ("운송비 (공장 → 현장 상하차 및 화물 운송)", "4. 운송비", 0.06, "수도권 화물 운송 표준 요율 추정"),
        ("설치비 (현장 조립·시공 및 레벨링)", "5. 설치비", 0.10, "현장 설치 인력 투입 비율 추정"),
    ]

    sub_rows: List[Dict[str, Any]] = []
    allocated_sum = 0.0
    for idx, (sub_label, c_type, ratio, basis_note) in enumerate(breakdown_ratios):
        if idx == len(breakdown_ratios) - 1:
            est_amt = max(0.0, round(total_amt - allocated_sum, 0))
        else:
            est_amt = round(total_amt * ratio, 0)
            allocated_sum += est_amt

        sub_rows.append({
            "부모항목명": orig_name,
            "세부항목명": f"[AI 추정 분해] {orig_name} — {sub_label}",
            "비용유형": c_type,
            "구분표시": "AI 추정 분해 (원본 미기재)",
            "추정비중(%)": round(ratio * 100, 1),
            "실제확인금액": 0.0,
            "AI추정금액": est_amt,
            "산출근거": f"{basis_note} (원본 '1식' 총액 ₩{total_amt:,.0f}의 {ratio*100:.0f}% 추정)",
            "사용자승인": "승인 대기 (수정 가능)",
        })
    return sub_rows


def decompose_all_estimate_items(items: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    STEP 02 전체 실행:
    1) 모든 항목을 10대 비용 유형으로 분류
    2) '1식' 묶음 항목(단위가 '식', '1식', 'SET', 'LOT'이거나 금액 300만 원 이상 단일 묶음)을 자동 식별하여
       'AI 추정 분해' 세부 테이블 생성 (실제 확인 금액 vs AI 추정 금액 명확히 분리)
    """
    classified_items: List[Dict[str, Any]] = []
    lump_sum_breakdowns: List[Dict[str, Any]] = []
    cost_type_totals: Dict[str, float] = {ct: 0.0 for ct in COST_TYPES_10}

    for it in items:
        nm = str(it.get("원본항목명", ""))
        sp = str(it.get("규격", ""))
        un = str(it.get("단위", "EA")).strip()
        qty = float(it.get("수량", 1.0) or 1.0)
        up = float(it.get("단가", 0.0) or 0.0)
        amt = float(it.get("금액", 0.0) or (qty * up))

        c_type, std_name, ai_comment = classify_item_cost_type_10(nm, sp, un)
        cost_type_totals[c_type] = cost_type_totals.get(c_type, 0.0) + amt

        is_lump_sum = (
            un.upper() in ("식", "1식", "SET", "LOT", "건", "구간")
            or ("1식" in nm)
            or (qty == 1.0 and amt >= 2500000 and c_type in ("6. 제작비", "5. 설치비", "10. 기타 비용"))
        )

        row_dict = {
            "순번": it.get("순번", len(classified_items) + 1),
            "원본항목명": nm,
            "표준화항목명": std_name,
            "규격": sp,
            "수량": qty,
            "단위": un,
            "단가": up,
            "총금액": amt,
            "비용유형": c_type,
            "1식묶음여부": "1식 복합항목 (세부분해 대상)" if is_lump_sum else "개별 단가 확인됨",
            "데이터구분": "원본 확인 금액" if not is_lump_sum else "1식 총액만 확인 (세부내역 미기재)",
            "산출근거": str(it.get("산출근거") or "원본 내역서 기준"),
            "AI분석의견": (
                f"{ai_comment} · '1식' 통합 표기 항목이므로 세부 원가(자재/가공/인건비/마감/운송/설치) 산출서 요청 권장"
                if is_lump_sum
                else ai_comment
            ),
        }
        classified_items.append(row_dict)

        if is_lump_sum and amt > 0:
            lump_sum_breakdowns.extend(decompose_lump_sum_item_ai(it))

    total_est = sum(cost_type_totals.values())
    cost_type_summary = []
    for ct in COST_TYPES_10:
        val = cost_type_totals.get(ct, 0.0)
        share = (val / total_est * 100.0) if total_est > 0 else 0.0
        cost_type_summary.append({
            "비용유형": ct,
            "합계금액": val,
            "구성비(%)": round(share, 1),
            "항목수": sum(1 for x in classified_items if x["비용유형"] == ct),
        })

    confirmed_sum = sum(x["총금액"] for x in classified_items if x["1식묶음여부"] == "개별 단가 확인됨")
    lump_sum_total = sum(x["총금액"] for x in classified_items if x["1식묶음여부"] != "개별 단가 확인됨")

    return {
        "classified_items": classified_items,
        "cost_type_summary": cost_type_summary,
        "lump_sum_breakdowns": lump_sum_breakdowns,
        "lump_sum_item_count": sum(1 for x in classified_items if x["1식묶음여부"] != "개별 단가 확인됨"),
        "confirmed_amount_total": confirmed_sum,
        "lump_sum_amount_total": lump_sum_total,
    }


# ==============================================================================
# STEP 03: 공공기관 및 공신력 있는 단가 자료 비교 (7대 기준 매칭)
# ==============================================================================
def compare_items_with_public_benchmarks(
    classified_items: List[Dict[str, Any]],
    public_records: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    7대 비교 기준(①품목명 ②규격 ③단위 ④성능·재질 ⑤수량 조건 ⑥기준 시점 ⑦지역·적용 조건)을
    기반으로 각 견적 항목을 공공기관 및 공신력 있는 단가 DB와 대조합니다.
    가격 차이만으로 부당 견적으로 단정하지 않고 차이 사유와 확인 포인트를 제시합니다.
    """
    db_data = load_public_price_db()
    records = public_records if public_records is not None else db_data.get("records", DEFAULT_PUBLIC_PRICE_RECORDS)
    comparison_rows: List[Dict[str, Any]] = []

    for it in classified_items:
        nm = str(it.get("원본항목명", ""))
        sp = str(it.get("규격", ""))
        un = str(it.get("단위", "")).strip()
        qty = float(it.get("수량", 1.0) or 1.0)
        est_price = float(it.get("단가", 0.0) or 0.0)
        est_amt = float(it.get("총금액", 0.0) or 0.0)
        c_type = str(it.get("비용유형", ""))

        best_rec = None
        best_score = 0.0

        for rec in records:
            if float(rec.get("base_price", 0.0) or 0.0) <= 0:
                continue
            r_name = str(rec.get("item_name", ""))
            r_spec = str(rec.get("spec", ""))
            r_unit = str(rec.get("unit", "")).strip()
            r_kws = rec.get("keywords", [])

            # 1) 품목명 및 키워드 유사도
            name_sim = SequenceMatcher(None, nm.lower(), r_name.lower()).ratio()
            kw_hits = sum(1 for kw in r_kws if kw.lower() in f"{nm} {sp}".lower())
            kw_score = min(1.0, kw_hits * 0.45)

            # 2) 규격·재질 유사도
            spec_sim = SequenceMatcher(None, sp.lower(), r_spec.lower()).ratio() if sp and sp != "규격 미기재" else 0.25

            # 3) 단위 일치 여부
            unit_match = 1.0 if (un.lower() == r_unit.lower()) else (0.5 if un in ("식", "1식", "EA", "SET") else 0.2)

            # 4) 비용 유형 정합성
            cat_match = 1.0 if c_type == rec.get("category_hint") else 0.4

            total_sim = (max(name_sim, kw_score) * 0.50) + (spec_sim * 0.15) + (unit_match * 0.20) + (cat_match * 0.15)
            if kw_hits > 0 and total_sim > best_score:
                best_score = total_sim
                best_rec = rec
            elif total_sim >= 0.48 and total_sim > best_score:
                best_score = total_sim
                best_rec = rec

        if not best_rec or best_score < 0.35:
            comparison_rows.append({
                "순번": it.get("순번"),
                "원본항목명": nm,
                "규격": sp,
                "단위": un,
                "수량": qty,
                "견적단가": est_price,
                "기준단가": None,
                "차액": None,
                "차이율(%)": None,
                "비교데이터출처": "비교 자료 없음 (사용자 기준 단가 등록 가능)",
                "기준품목명": "-",
                "기준시점": "-",
                "규격일치여부": "비교 기준 미존재",
                "비교신뢰도": "비교 불가 (0%)",
                "AI검토의견": "공공 단가 DB 내 직접 대응되는 표준 품목이 없습니다. 특수 맞춤 제작물인 경우 거래명세서 또는 원가산출서를 확인하거나 [기준 데이터 관리]에서 단가를 등록하세요.",
            })
            continue

        ref_price = float(best_rec["base_price"])
        r_unit = str(best_rec.get("unit", "")).strip()
        is_exact_unit = (un.lower() == r_unit.lower())
        is_spec_present = (sp and sp != "규격 미기재" and "확인" not in sp)

        if is_exact_unit and is_spec_present and best_score >= 0.62:
            spec_match_label = "동일 조건·규격 일치"
            confidence_label = f"높음 ({min(98, int(round(best_score * 115)))}%)"
        else:
            spec_match_label = f"유사 항목 비교 (견적단위:{un} ⟷ 기준단위:{r_unit})"
            confidence_label = f"보통·유사항목 ({max(45, min(78, int(round(best_score * 95))))}%)"

        diff_price = est_price - ref_price
        diff_rate = ((est_price - ref_price) / ref_price * 100.0) if ref_price > 0 else 0.0

        if not is_exact_unit and un in ("식", "1식"):
            ai_op = (
                f"견적 항목이 '{un}' 단위로 묶여 있어 기준 단가({r_unit}당 ₩{ref_price:,.0f})와 1:1 단순 단가 비교 시 왜곡될 수 있습니다. "
                f"총액(₩{est_amt:,.0f}) 기준 환산 물량이 약 {est_amt/ref_price:.1f} {r_unit} 이상인지 확인해 주세요."
            )
        elif diff_rate > 25.0:
            ai_op = (
                f"기준 단가 대비 {diff_rate:+.1f}% 높으나, 특수 마감 사양·야간/긴급 제작·소량 다품종 여부에 따른 차이일 수 있으므로 "
                f"사양서 및 세부 산출 근거를 먼저 확인하시기 바랍니다."
            )
        elif diff_rate > 10.0:
            ai_op = f"기준 단가 대비 {diff_rate:+.1f}% 차이입니다. 자재 등급 또는 현장 시공 조건 차이를 확인하세요."
        elif diff_rate < -20.0:
            ai_op = f"기준 단가 대비 {diff_rate:.1f}% 낮게 책정되었습니다. 자재 두께·마감 품질 저하 또는 필수 공정 누락 여부를 점검하세요."
        else:
            ai_op = f"공공·표준 기준 단가({best_rec['source']}) 범위 내에 부합하는 적정 단가 수준입니다."

        comparison_rows.append({
            "순번": it.get("순번"),
            "원본항목명": nm,
            "규격": sp,
            "단위": un,
            "수량": qty,
            "견적단가": est_price,
            "기준단가": ref_price,
            "차액": diff_price,
            "차이율(%)": round(diff_rate, 1),
            "비교데이터출처": f"{best_rec['source']} ({best_rec.get('region', '전국')})",
            "기준품목명": f"{best_rec['item_name']} [{best_rec.get('spec', '')}]",
            "기준시점": f"{best_rec.get('base_year', '2026')}년 ({best_rec.get('applied_date', '-')})",
            "규격일치여부": spec_match_label,
            "비교신뢰도": confidence_label,
            "AI검토의견": ai_op,
        })

    matched_cnt = sum(1 for r in comparison_rows if r["기준단가"] is not None)
    unmatched_cnt = len(comparison_rows) - matched_cnt
    high_diff_cnt = sum(1 for r in comparison_rows if (r["차이율(%)"] or 0.0) > 25.0)

    return {
        "db_version": db_data.get("version", "2026.11-v1"),
        "db_updated_at": db_data.get("updated_at", "-"),
        "comparison_rows": comparison_rows,
        "matched_count": matched_cnt,
        "unmatched_count": unmatched_cnt,
        "high_diff_count": high_diff_cnt,
    }


# ==============================================================================
# STEP 04: AI 견적 적정성 5대 기준 검토 (GREEN / YELLOW / RED + 구체적 판단 근거)
# ==============================================================================
def evaluate_5_criteria_appropriateness(
    parsed_meta: Dict[str, Any],
    decomp_result: Dict[str, Any],
    comp_result: Dict[str, Any],
) -> Dict[str, Any]:
    """
    전체 견적을 5가지 기준으로 분석하고 항목별 및 기준별 GREEN(적정) / YELLOW(확인 필요) / RED(검토 필요)와
    명확한 판단 근거를 제시합니다.
    ① 단가 적정성 ② 수량 적정성 ③ 중복 비용 ④ 누락 비용 ⑤ 산출 구조
    """
    classified = decomp_result["classified_items"]
    comp_rows = comp_result["comparison_rows"]
    comp_map = {r["순번"]: r for r in comp_rows}

    # 3) 중복 비용 탐지 (동일/유사 품목명이나 중복 반영 의심 항목 탐색)
    duplicate_suspects: List[Dict[str, Any]] = []
    seen_names: List[Tuple[int, str, str]] = []
    for it in classified:
        idx = it["순번"]
        nm = it["원본항목명"]
        ct = it["비용유형"]
        for prev_idx, prev_nm, prev_ct in seen_names:
            sim = SequenceMatcher(None, nm.lower(), prev_nm.lower()).ratio()
            if sim >= 0.76:
                duplicate_suspects.append({
                    "항목A": f"#{prev_idx} {prev_nm}",
                    "항목B": f"#{idx} {nm}",
                    "유사도": f"{sim*100:.0f}%",
                    "판정": "YELLOW (확인 필요)",
                    "판단근거": f"두 항목의 명칭 유사도가 {sim*100:.0f}%로 높습니다. 설치 구역(존) 분리인지 동일 공정 중복 계상인지 내역서 확인이 필요합니다.",
                })
        seen_names.append((idx, nm, ct))

    # '1식' 제작비에 이미 설치/운송이 포함되었는데 별도 설치/운송 항목이 또 있는지 점검
    has_lump_fab = any(x["비용유형"] == "6. 제작비" and "1식" in x["1식묶음여부"] for x in classified)
    has_sep_install = any(x["비용유형"] in ("4. 운송비", "5. 설치비", "2. 노무비") for x in classified)
    if has_lump_fab and has_sep_install:
        duplicate_suspects.append({
            "항목A": "6. 제작비 ('1식' 통합 표기 항목)",
            "항목B": "별도 계상된 노무비 / 설치비 / 운송비 항목",
            "유사도": "구조적 중복 가능성",
            "판정": "YELLOW (확인 필요)",
            "판단근거": "제작비 '1식' 단가 안에 현장 설치·운송 인건비가 이미 포함되어 있는지, 별도 청구된 노무비/설치비와 이중 합산되지 않았는지 구분 확인이 필요합니다.",
        })

    # 4) 누락 비용 탐지 (전시/공사 필수 비용 중 누락 가능성이 있는 항목 점검)
    present_types = {x["비용유형"] for x in classified if x["총금액"] > 0}
    all_names_joined = " ".join(x["원본항목명"] for x in classified)
    missing_checks: List[Dict[str, Any]] = []

    if "4. 운송비" not in present_types and "운송" not in all_names_joined and "물류" not in all_names_joined:
        missing_checks.append({
            "점검항목": "물류 및 현장 반입·반출 운송비",
            "상태": "YELLOW (확인 필요)",
            "판단근거": "별도 운송비 항목이 보이지 않습니다. 제작 단가에 운송비가 포함(녹여짐)되어 있는지, 추후 추가 청구 가능성이 있는지 사전 확인이 필요합니다.",
        })
    if not any(k in all_names_joined for k in ["철거", "폐기", "원상복구"]):
        missing_checks.append({
            "점검항목": "행사 종료 후 철거 및 폐기물 처리비",
            "상태": "YELLOW (확인 필요)",
            "판단근거": "전시·BTL 프로젝트에서 사후 추가 비용 분쟁이 가장 잦은 '철거 및 폐기물 반출비' 명시 여부를 확인하세요.",
        })
    if not any(k in all_names_joined for k in ["방염", "안전", "보험"]):
        missing_checks.append({
            "점검항목": "실내 베뉴 방염 필증 및 영업배상책임/안전관리비",
            "상태": "GREEN (참고 안내)" if len(classified) < 5 else "YELLOW (확인 필요)",
            "판단근거": "다중이용시설·백화점·코엑스 등 실내 전시의 경우 소방 방염 처리 비용 포함 여부를 반드시 확인해야 합니다.",
        })
    if not missing_checks:
        missing_checks.append({
            "점검항목": "필수 공정(제작·설치·철거·인건비) 반영 여부",
            "상태": "GREEN (적정)",
            "판단근거": "가설/제작부터 전기/설치, 철거 공사까지 주요 필수 공정이 누락 없이 반영되어 있습니다.",
        })

    # 5) 산출 구조 분석 (직접비 vs 간접비/일반관리비/이윤 비중)
    total_supply = max(1.0, float(parsed_meta.get("supply_amount", 0.0) or 1.0))
    admin_amt = sum(x["총금액"] for x in classified if x["비용유형"] == "8. 일반관리비")
    profit_amt = sum(x["총금액"] for x in classified if x["비용유형"] == "9. 기업이윤")
    lump_ratio = (decomp_result["lump_sum_amount_total"] / total_supply * 100.0) if total_supply > 0 else 0.0

    # 항목별 종합 적정성 판정 (단가 적정성 + 수량/산출근거 적정성)
    item_reviews: List[Dict[str, Any]] = []
    green_cnt, yellow_cnt, red_cnt = 0, 0, 0

    for it in classified:
        idx = it["순번"]
        c_row = comp_map.get(idx, {})
        diff_rate = c_row.get("차이율(%)")
        is_lump = "1식" in it["1식묶음여부"]
        spec_str = it["규격"]

        reasons: List[str] = []
        level = "GREEN"

        # ① 단가 적정성 검토
        if diff_rate is not None and diff_rate > 30.0 and "동일" in str(c_row.get("규격일치여부", "")):
            level = "RED"
            reasons.append(f"[단가 적정성] 공공 기준단가(₩{c_row['기준단가']:,.0f}) 대비 {diff_rate:+.1f}% 초과되어 단가 산출 근거 소명이 필요합니다.")
        elif diff_rate is not None and diff_rate > 15.0:
            level = "YELLOW" if level == "GREEN" else level
            reasons.append(f"[단가 적정성] 기준단가 대비 {diff_rate:+.1f}% 차이가 존재합니다(사양/단위 차이 확인 필요).")

        # ② 수량 및 '1식' 산출근거 적정성 검토
        if is_lump and it["총금액"] >= 10000000:
            level = "RED" if (diff_rate and diff_rate > 20.0) else ("YELLOW" if level == "GREEN" else level)
            reasons.append(f"[수량·산출구조] 고액 항목(₩{it['총금액']:,.0f})이 세부 물량 없이 '{it['단위']}'(1식)으로 일괄 계상되어 세부 물량 내역서 확인이 필요합니다.")
        elif is_lump or spec_str == "규격 미기재":
            level = "YELLOW" if level == "GREEN" else level
            reasons.append("[수량·규격 적정성] 세부 규격 또는 물량 산출 근거가 요약 표기되어 있습니다.")

        if not reasons:
            reasons.append("[단가·수량 적정] 기준 단가 및 물량 산출 구조가 합리적인 범위 내에 있습니다.")

        if level == "RED":
            red_cnt += 1
            badge = "🔴 RED (검토 필요)"
        elif level == "YELLOW":
            yellow_cnt += 1
            badge = "🟡 YELLOW (확인 필요)"
        else:
            green_cnt += 1
            badge = "🟢 GREEN (적정)"

        item_reviews.append({
            "순번": idx,
            "항목명": it["원본항목명"],
            "비용유형": it["비용유형"],
            "수량_단위": f"{it['수량']:,.1f} {it['단위']}",
            "견적단가": it["단가"],
            "기준단가": c_row.get("기준단가"),
            "차이율(%)": diff_rate,
            "총금액": it["총금액"],
            "적정성등급": badge,
            "판단근거": " / ".join(reasons),
        })

    # 5대 기준 요약 카드
    criteria_5_cards = [
        {
            "criterion": "① 단가 적정성",
            "status": "RED (검토 필요)" if red_cnt >= 3 else ("YELLOW (확인 필요)" if comp_result["high_diff_count"] > 0 else "GREEN (적정)"),
            "color": "RED" if red_cnt >= 3 else ("YELLOW" if comp_result["high_diff_count"] > 0 else "GREEN"),
            "summary": f"전체 {len(classified)}개 항목 중 공공 단가 매칭 {comp_result['matched_count']}건, 단가 차이 25% 초과 {comp_result['high_diff_count']}건 감지",
            "reason": "기준 단가 대비 25% 이상 높은 항목은 특수 제작 사양 여부를 먼저 확인하고, 단순 단가 과다 시 조정을 권장합니다.",
        },
        {
            "criterion": "② 수량 적정성",
            "status": "YELLOW (확인 필요)" if decomp_result["lump_sum_item_count"] > 0 else "GREEN (적정)",
            "color": "YELLOW" if decomp_result["lump_sum_item_count"] > 0 else "GREEN",
            "summary": f"개별 물량 확인 {len(classified) - decomp_result['lump_sum_item_count']}건 / '1식' 묶음 표기 {decomp_result['lump_sum_item_count']}건 (비중 {lump_ratio:.1f}%)",
            "reason": "'1식'으로 표기된 항목은 도면 면적(㎡) 또는 실제 투입 개소(EA)·인원(M/D) 산출 근거를 제출받아 수량 합리성을 검증해야 합니다.",
        },
        {
            "criterion": "③ 중복 비용",
            "status": "YELLOW (확인 필요)" if duplicate_suspects else "GREEN (적정)",
            "color": "YELLOW" if duplicate_suspects else "GREEN",
            "summary": f"중복·이중 계상 확인 필요 항목 {len(duplicate_suspects)}건 탐지",
            "reason": duplicate_suspects[0]["판단근거"] if duplicate_suspects else "동일 품목의 중복 반영이나 이중 청구가 탐지되지 않았습니다.",
        },
        {
            "criterion": "④ 누락 비용",
            "status": "YELLOW (확인 필요)" if any("YELLOW" in m["상태"] for m in missing_checks) else "GREEN (적정)",
            "color": "YELLOW" if any("YELLOW" in m["상태"] for m in missing_checks) else "GREEN",
            "summary": f"필수 공정 누락 점검 {len(missing_checks)}개 항목 확인",
            "reason": missing_checks[0]["판단근거"],
        },
        {
            "criterion": "⑤ 산출 구조",
            "status": "YELLOW (확인 필요)" if lump_ratio > 40.0 else "GREEN (적정)",
            "color": "YELLOW" if lump_ratio > 40.0 else "GREEN",
            "summary": f"직접 확인 금액 ₩{decomp_result['confirmed_amount_total']:,.0f} / 1식 묶음 금액 ₩{decomp_result['lump_sum_amount_total']:,.0f} (간접비·이윤 ₩{admin_amt+profit_amt:,.0f})",
            "reason": (
                f"전체 금액 중 '1식' 묶음 비중이 {lump_ratio:.1f}%입니다. 투명한 원가 산출 구조를 위해 재료비·노무비·경비·일반관리비·이윤 분리 표기를 권장합니다."
                if lump_ratio > 40.0
                else "재료비·노무비·제작비·설치비의 원가 산출 구조가 균형 있게 편성되어 있습니다."
            ),
        },
    ]

    return {
        "criteria_5_cards": criteria_5_cards,
        "item_reviews": item_reviews,
        "duplicate_suspects": duplicate_suspects,
        "missing_checks": missing_checks,
        "green_count": green_cnt,
        "yellow_count": yellow_cnt,
        "red_count": red_cnt,
        "lump_sum_ratio_pct": round(lump_ratio, 1),
    }


# ==============================================================================
# STEP 05: AI 종합 검토 보고서 (10대 필수 섹션 + PDF & Excel 다운로드)
# ==============================================================================
def build_comprehensive_review_report(
    parsed_meta: Dict[str, Any],
    decomp_result: Dict[str, Any],
    comp_result: Dict[str, Any],
    eval_result: Dict[str, Any],
    user_approved_adjustment: Optional[float] = None,
) -> Dict[str, Any]:
    """
    10대 구성요소(1.기본정보 2.총견적금액 3.분야별비용구성 4.세부항목별분석 5.공공기관단가비교결과
    6.이상항목및검토필요사항 7.중복및누락비용분석 8.AI종합검토의견 9.권장조정사항 10.최종검토결과)를
    모두 포함한 종합 검토 보고서를 생성합니다.
    """
    supply_amt = float(parsed_meta.get("supply_amount", 0.0) or 0.0)
    vat_amt = float(parsed_meta.get("vat_amount", 0.0) or 0.0)
    total_amt = float(parsed_meta.get("total_amount", 0.0) or 0.0)

    # 권장 조정 금액 계산 (단가 비교에서 동일단위 기준 초과액 합산 — 단, 근거 불충분 항목은 소명 요청으로 분류)
    potential_adjustment = 0.0
    for r in comp_result["comparison_rows"]:
        if r["기준단가"] and r["차액"] and r["차액"] > 0 and "동일" in str(r["규격일치여부"]):
            potential_adjustment += r["차액"] * float(r["수량"] or 1.0)
        elif r["기준단가"] and r["차이율(%)"] and r["차이율(%)"] > 25.0:
            # 유사 단위인 경우 초과 비율만큼 보수적 검토 대상액 산출
            est_item_total = float(r["견적단가"] or 0.0) * float(r["수량"] or 1.0)
            potential_adjustment += round(est_item_total * 0.15, 0)

    final_adj = user_approved_adjustment if user_approved_adjustment is not None else round(potential_adjustment, 0)
    recommended_supply = max(0.0, supply_amt - final_adj)

    red_items = [x for x in eval_result["item_reviews"] if "RED" in x["적정성등급"]]
    yellow_items = [x for x in eval_result["item_reviews"] if "YELLOW" in x["적정성등급"]]

    if eval_result["red_count"] >= 3 or eval_result["lump_sum_ratio_pct"] >= 50.0:
        final_verdict = "조건부 재검토 권고 (세부 산출근거 소명 및 단가 조정 협의 필요)"
    elif eval_result["yellow_count"] > 0:
        final_verdict = "일부 항목 확인 후 승인 가능 (규격 및 1식 내역 확인 권장)"
    else:
        final_verdict = "적정 승인 가능 (공공 단가 및 산출 구조 부합)"

    md_lines = [
        f"# 🏛️ AI 견적감독관 종합 검토 보고서 — {parsed_meta.get('estimate_title')}",
        "",
        "## 1. 견적서 기본 정보",
        f"- **견적서 제목:** {parsed_meta.get('estimate_title')}",
        f"- **제출 업체명:** {parsed_meta.get('vendor_name')}",
        f"- **견적 작성일:** {parsed_meta.get('estimate_date')}",
        f"- **원본 파일명 / 분석 시트:** `{parsed_meta.get('file_name')}` (`{parsed_meta.get('selected_sheet')}`)",
        f"- **적용 공공단가 DB 버전:** `{comp_result.get('db_version')}` (갱신일: {comp_result.get('db_updated_at')})",
        "",
        "## 2. 총 견적 금액",
        f"- **공급가액:** ₩{supply_amt:,.0f}",
        f"- **부가세 (10%):** ₩{vat_amt:,.0f}",
        f"- **전체 견적 금액 (VAT 포함):** **₩{total_amt:,.0f}** (총 {parsed_meta.get('item_count')}개 항목)",
        "",
        "## 3. 분야별 비용 구성 (10대 표준 비용 유형)",
    ]
    for ct_row in decomp_result["cost_type_summary"]:
        if ct_row["합계금액"] > 0:
            md_lines.append(
                f"- **{ct_row['비용유형']}:** ₩{ct_row['합계금액']:,.0f} ({ct_row['구성비(%)']:.1f}%, {ct_row['항목수']}건)"
            )

    md_lines.extend([
        "",
        "## 4. 세부 항목별 분석 및 '1식' 항목 분해 요약",
        f"- **개별 단가·물량 확인 금액:** ₩{decomp_result['confirmed_amount_total']:,.0f}",
        f"- **'1식' 묶음 표기 금액 (세부 산출근거 미기재):** ₩{decomp_result['lump_sum_amount_total']:,.0f} ({decomp_result['lump_sum_item_count']}건, 전체의 {eval_result['lump_sum_ratio_pct']:.1f}%)",
        "  - *참고: '1식' 항목에 대한 세부 자재·가공·노무·운송·설치비 분해 내역은 'AI 추정 분해' 수치이며 원본 확정값이 아니므로 협력사 원가산출서 대조가 필요합니다.*",
        "",
        "## 5. 공공기관 및 공신력 있는 단가 비교 결과",
        f"- **단가 비교 매칭 완료:** {comp_result['matched_count']}건 / **비교 자료 없음:** {comp_result['unmatched_count']}건",
        f"- **기준 단가 대비 25% 초과 차이 항목:** {comp_result['high_diff_count']}건",
        "",
        "## 6. 이상 항목 및 검토 필요 사항 (RED / YELLOW)",
        f"- **🔴 RED (검토 필요):** {eval_result['red_count']}건 &nbsp;|&nbsp; **🟡 YELLOW (확인 필요):** {eval_result['yellow_count']}건 &nbsp;|&nbsp; **🟢 GREEN (적정):** {eval_result['green_count']}건",
    ])
    for r_it in (red_items + yellow_items)[:10]:
        md_lines.append(
            f"  - **#{r_it['순번']} {r_it['항목명']}** (`{r_it['적정성등급']}`, 총액 ₩{r_it['총금액']:,.0f}): {r_it['판단근거']}"
        )

    md_lines.extend([
        "",
        "## 7. 중복 및 누락 비용 분석",
        f"- **중복 비용 점검 결과:** {len(eval_result['duplicate_suspects'])}건 확인 필요",
    ])
    for d_it in eval_result["duplicate_suspects"]:
        md_lines.append(f"  - {d_it['항목A']} ⟷ {d_it['항목B']}: {d_it['판단근거']}")
    for m_it in eval_result["missing_checks"]:
        md_lines.append(f"- **누락 비용 점검 ({m_it['점검항목']} - {m_it['상태']}):** {m_it['판단근거']}")

    md_lines.extend([
        "",
        "## 8. AI 종합 검토 의견",
        f"본 견적서(공급가액 ₩{supply_amt:,.0f})는 총 {parsed_meta.get('item_count')}개 항목으로 구성되어 있으며, "
        f"공공기관 및 공인 물가·노임 단가 DB와 대조한 결과 {eval_result['green_count']}개 항목은 적정 범위이나, "
        f"{eval_result['red_count'] + eval_result['yellow_count']}개 항목에서 단가 차이 또는 '1식' 일괄 표기로 인한 산출 근거 확인이 요구됩니다. "
        f"단순 가격 차이만으로 부당 견적으로 단정하지 않으며, 사양 상향이나 현장 특수 조건이 없는 항목에 한하여 아래 권장 조정안을 제시합니다.",
        "",
        "## 9. 권장 조정 사항",
        f"- **단가 차이 및 소명 대상 검토 금액:** **₩{final_adj:,.0f}** (공급가액 대비 {(final_adj/supply_amt*100.0) if supply_amt > 0 else 0.0:.1f}%)",
        f"- **조정 협의 후 권장 공급가액:** **₩{recommended_supply:,.0f}** (VAT 별도)",
        "- **세부 조치 권고:** ① '1식' 표기 항목의 세부 물량·단가 산출서 징구 ② 공공 기준단가 대비 25% 이상 차이 항목의 사양 및 거래명세서 확인 ③ 중복 의심 공정의 과업 범위 명확화",
        "",
        "## 10. 최종 검토 결과",
        f"- **종합 판정:** **{final_verdict}**",
        f"- **검토 완료 일시:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
    ]
    )

    return {
        "final_verdict": final_verdict,
        "supply_amount": supply_amt,
        "vat_amount": vat_amt,
        "total_amount": total_amt,
        "recommended_adjustment": final_adj,
        "recommended_supply_amount": recommended_supply,
        "markdown_report": "\n".join(md_lines),
    }


def export_comprehensive_report_to_excel_bytes(
    parsed_meta: Dict[str, Any],
    decomp_result: Dict[str, Any],
    comp_result: Dict[str, Any],
    eval_result: Dict[str, Any],
    report_data: Dict[str, Any],
) -> bytes:
    """STEP 05: 10대 종합 검토 보고서 전체 데이터를 다중 시트 Excel(.xlsx) 바이트로 생성합니다."""
    wb = openpyxl.Workbook()

    # 시트 1: 종합검토보고서 요약
    ws_sum = wb.active
    ws_sum.title = "1_종합검토보고서"
    summary_rows = [
        ["[AI 견적감독관 종합 검토 보고서]", ""],
        ["1. 견적서 제목", parsed_meta.get("estimate_title", "")],
        ["2. 제출 업체명", parsed_meta.get("vendor_name", "")],
        ["3. 견적 작성일", parsed_meta.get("estimate_date", "")],
        ["4. 원본 파일명 / 시트", f"{parsed_meta.get('file_name')} ({parsed_meta.get('selected_sheet')})"],
        ["5. 공급가액 (원)", report_data.get("supply_amount", 0)],
        ["6. 부가세 (원)", report_data.get("vat_amount", 0)],
        ["7. 총 견적 금액 (VAT포함)", report_data.get("total_amount", 0)],
        ["8. 권장 조정 검토액 (원)", report_data.get("recommended_adjustment", 0)],
        ["9. 조정 후 권장 공급가액 (원)", report_data.get("recommended_supply_amount", 0)],
        ["10. 최종 검토 판정", report_data.get("final_verdict", "")],
        ["11. GREEN / YELLOW / RED 건수", f"GREEN {eval_result['green_count']}건 / YELLOW {eval_result['yellow_count']}건 / RED {eval_result['red_count']}건"],
    ]
    for r in summary_rows:
        ws_sum.append(r)

    # 시트 2: 10대 비용유형 및 항목 분해
    ws_dec = wb.create_sheet("2_AI견적분해_10대비용")
    dec_df = pd.DataFrame(decomp_result["classified_items"])
    if not dec_df.empty:
        ws_dec.append(list(dec_df.columns))
        for row in dec_df.itertuples(index=False):
            ws_dec.append(list(row))

    # 시트 3: 1식 항목 AI 추정 분해
    ws_lump = wb.create_sheet("3_1식항목_AI추정분해")
    lump_df = pd.DataFrame(decomp_result["lump_sum_breakdowns"])
    if not lump_df.empty:
        ws_lump.append(list(lump_df.columns))
        for row in lump_df.itertuples(index=False):
            ws_lump.append(list(row))
    else:
        ws_lump.append(["1식 분해 대상 항목이 없습니다."])

    # 시트 4: 공공기관 단가 비교 결과
    ws_comp = wb.create_sheet("4_공공단가비교결과")
    comp_df = pd.DataFrame(comp_result["comparison_rows"])
    if not comp_df.empty:
        ws_comp.append(list(comp_df.columns))
        for row in comp_df.itertuples(index=False):
            ws_comp.append(list(row))

    # 시트 5: 5대 적정성 검토 결과
    ws_eval = wb.create_sheet("5_적정성검토_판단근거")
    eval_df = pd.DataFrame(eval_result["item_reviews"])
    if not eval_df.empty:
        ws_eval.append(list(eval_df.columns))
        for row in eval_df.itertuples(index=False):
            ws_eval.append(list(row))

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def export_comprehensive_report_to_pdf_bytes(
    parsed_meta: Dict[str, Any],
    decomp_result: Dict[str, Any],
    comp_result: Dict[str, Any],
    eval_result: Dict[str, Any],
    report_data: Dict[str, Any],
) -> bytes:
    """
    STEP 05: 외부 OS 바이너리 없이 Pillow 한글 폰트 렌더링을 이용해
    10대 섹션이 모두 담긴 고해상도 A4 PDF 문서를 생성합니다.
    """
    width, height = 1240, 1754  # A4 @ 150 DPI
    img = Image.new("RGB", (width, height), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)

    font_candidates = [
        r"C:\Windows\Fonts\malgunbd.ttf",
        r"C:\Windows\Fonts\malgun.ttf",
        "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf",
        "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
    ]
    font_path = next((p for p in font_candidates if os.path.exists(p)), None)
    try:
        f_title = ImageFont.truetype(font_path, 32) if font_path else ImageFont.load_default()
        f_h2 = ImageFont.truetype(font_path, 22) if font_path else ImageFont.load_default()
        f_body = ImageFont.truetype(font_path, 17) if font_path else ImageFont.load_default()
    except Exception:
        f_title = ImageFont.load_default()
        f_h2 = ImageFont.load_default()
        f_body = ImageFont.load_default()

    # 상단 헤더 바
    draw.rectangle([(0, 0), (width, 115)], fill=(0, 102, 255))
    draw.text((50, 26), "CHEIL 지키미 · AI 견적감독관 종합 검토 보고서", fill=(255, 255, 255), font=f_title)
    draw.text(
        (50, 72),
        f"생성일시: {datetime.now().strftime('%Y-%m-%d %H:%M')}  |  공공단가 DB 버전: {comp_result.get('db_version')}",
        fill=(225, 238, 255),
        font=f_body,
    )

    y = 145
    lines = report_data.get("markdown_report", "").splitlines()
    for raw_line in lines:
        line = raw_line.replace("**", "").replace("`", "").replace("&nbsp;", " ").strip()
        if not line:
            y += 10
            continue
        if y > height - 90:
            break
        if line.startswith("# "):
            continue
        elif line.startswith("## "):
            y += 8
            draw.rectangle([(45, y - 2), (width - 45, y + 30)], fill=(238, 244, 255))
            draw.text((55, y + 2), line.replace("## ", ""), fill=(0, 102, 255), font=f_h2)
            y += 38
        else:
            # 긴 줄 줄바꿈 처리
            chunk_size = 62
            for i in range(0, len(line), chunk_size):
                sub = line[i : i + chunk_size]
                draw.text((55 if i == 0 else 72, y), sub, fill=(25, 31, 40), font=f_body)
                y += 24
                if y > height - 90:
                    break

    draw.line([(45, height - 65), (width - 45, height - 65)], fill=(229, 231, 235), width=2)
    draw.text(
        (50, height - 50),
        "COPYRIGHT (C) 2026 CHEIL WORLDWIDE AX ESTIMATE GOVERNANCE · 실제 추출 데이터 및 공공단가 비교 기반 보고서",
        fill=(102, 112, 133),
        font=f_body,
    )

    pdf_buf = io.BytesIO()
    img.save(pdf_buf, format="PDF", resolution=150.0)
    return pdf_buf.getvalue()


# ==============================================================================
# STEP 07: 사용자 중심 AI 업무 안내 메시지 생성기
# ==============================================================================
def build_ai_workflow_guidance(
    current_step: str,
    parsed_meta: Optional[Dict[str, Any]],
    decomp_result: Optional[Dict[str, Any]],
    comp_result: Optional[Dict[str, Any]],
    eval_result: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    사용자가 메뉴를 찾아다니지 않아도 현재 분석 상태와 다음 할 일을 대화형으로 안내합니다.
    """
    if not parsed_meta:
        return {
            "headline": "검토할 견적서를 업로드하세요.",
            "messages": [
                "아직 업로드된 견적서가 없습니다.",
                "PDF, XLSX, XLS, CSV 형식의 견적서를 올려주시면 AI가 즉시 항목을 인식하고 공공기관 단가와 비교합니다.",
                "아래 최근 분석 이력을 선택하거나 테스트용 모의견적서로 바로 시작할 수도 있습니다.",
            ],
            "next_step_code": "AX_UPLOAD",
            "next_button_label": "📤 견적서 업로드하기",
        }

    item_cnt = parsed_meta.get("item_count", 0)
    unc_cnt = parsed_meta.get("uncertain_count", 0)
    lump_cnt = decomp_result.get("lump_sum_item_count", 0) if decomp_result else 0
    need_comp_cnt = (
        (comp_result.get("high_diff_count", 0) + comp_result.get("unmatched_count", 0))
        if comp_result
        else item_cnt
    )
    red_cnt = eval_result.get("red_count", 0) if eval_result else 0
    yellow_cnt = eval_result.get("yellow_count", 0) if eval_result else 0

    messages = [
        f"견적서 업로드가 완료되었습니다. (`{parsed_meta.get('file_name')}` · 시트 `{parsed_meta.get('selected_sheet')}`)",
        f"총 **{item_cnt}개 항목** (공급가액 **₩{parsed_meta.get('supply_amount', 0):,.0f}**)을 확인했습니다.",
        f"이 중 **{max(1, need_comp_cnt)}개 항목**은 공공기관 단가 비교 확인이 필요합니다.",
        f"**{max(unc_cnt, lump_cnt)}개 항목**은 '1식' 묶음 또는 세부 산출 근거가 확인되지 않아 AI 추정 분해를 준비했습니다.",
    ]

    step_flow = {
        "AX_HOME": ("AX_ANALYZE", "🔍 [STEP 02] 견적서 분석하기 →", "이제 10대 비용 유형 분류와 '1식' 항목 세부 분해를 확인해 보겠습니다."),
        "AX_UPLOAD": ("AX_ANALYZE", "🔍 [STEP 02] 견적서 분석하기 →", "데이터 인식이 완료되었습니다. 이제 견적서 세부 분해를 시작해 보겠습니다."),
        "AX_ANALYZE": ("AX_COMPARE", "⚖️ [STEP 03] 단가 비교 시작하기 →", "비용 유형 분해가 완료되었습니다. 이제 공공기관 가격 자료와 비교해 보겠습니다."),
        "AX_COMPARE": ("AX_REVIEW", "🚦 [STEP 04] 적정성 검토하기 →", f"단가 비교가 완료되었습니다. 이상 항목(RED {red_cnt}건 / YELLOW {yellow_cnt}건) 적정성을 검토해 보겠습니다."),
        "AX_REVIEW": ("AX_REPORT", "📑 [STEP 05] 최종 보고서 생성하기 →", "5대 적정성 검토가 완료되었습니다. 이제 PDF 및 Excel 최종 검토 보고서를 생성해 보겠습니다."),
        "AX_REPORT": ("AX_HISTORY", "🗂️ [STEP 08] 분석 이력 및 프로젝트 저장 확인 →", "최종 보고서가 생성되었습니다. PDF와 Excel로 다운로드하거나 분석 이력에서 언제든 다시 열람할 수 있습니다."),
    }
    next_code, next_label, tail_msg = step_flow.get(
        current_step,
        ("AX_ANALYZE", "🔍 견적서 분석하기 →", "다음 단계를 진행해 주세요."),
    )
    messages.append(tail_msg)

    return {
        "headline": f"🤖 AI 견적감독 워크플로우 가이드 — {parsed_meta.get('estimate_title')}",
        "messages": messages,
        "next_step_code": next_code,
        "next_button_label": next_label,
    }


# ==============================================================================
# STEP 08: 프로젝트별 분석 이력 영구 저장 / 복원 / 기준 단가 버전 비교
# ==============================================================================
def load_analysis_history() -> List[Dict[str, Any]]:
    """저장된 프로젝트별 견적 분석 이력을 로드합니다."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not HISTORY_DB_PATH.exists():
        return []
    try:
        items = json.loads(HISTORY_DB_PATH.read_text(encoding="utf-8"))
        return items if isinstance(items, list) else []
    except Exception:
        return []


def save_analysis_to_history(
    parsed_meta: Dict[str, Any],
    decomp_result: Dict[str, Any],
    comp_result: Dict[str, Any],
    eval_result: Dict[str, Any],
    report_data: Dict[str, Any],
    modification_note: str = "최초 AI 자동 분석",
) -> Dict[str, Any]:
    """업로드된 견적서와 분석 결과, 단가 비교 버전, 검토 보고서, 수정 이력을 영구 저장합니다."""
    history = load_analysis_history()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    file_name = parsed_meta.get("file_name", "견적서.xlsx")

    # 동일 파일명의 기존 이력이 있으면 수정 이력을 누적하고, 기준 DB 버전 변경 시 이전 결과와 구분 저장
    existing_idx = next((i for i, h in enumerate(history) if h.get("file_name") == file_name), None)
    record_id = history[existing_idx]["history_id"] if existing_idx is not None else f"AXH-{len(history) + 1:04d}"
    prev_revisions = history[existing_idx].get("revisions", []) if existing_idx is not None else []

    snapshot_summary = {
        "analyzed_at": now_str,
        "db_version": comp_result.get("db_version", "2026.11-v1"),
        "supply_amount": parsed_meta.get("supply_amount", 0.0),
        "recommended_adjustment": report_data.get("recommended_adjustment", 0.0),
        "red_count": eval_result.get("red_count", 0),
        "yellow_count": eval_result.get("yellow_count", 0),
        "green_count": eval_result.get("green_count", 0),
        "note": modification_note,
    }
    prev_revisions.append(snapshot_summary)

    new_entry = {
        "history_id": record_id,
        "file_name": file_name,
        "saved_path": parsed_meta.get("saved_path", ""),
        "estimate_title": parsed_meta.get("estimate_title", ""),
        "vendor_name": parsed_meta.get("vendor_name", ""),
        "estimate_date": parsed_meta.get("estimate_date", ""),
        "analyzed_at": now_str,
        "db_version": comp_result.get("db_version", "2026.11-v1"),
        "supply_amount": parsed_meta.get("supply_amount", 0.0),
        "total_amount": parsed_meta.get("total_amount", 0.0),
        "item_count": parsed_meta.get("item_count", 0),
        "final_verdict": report_data.get("final_verdict", ""),
        "recommended_adjustment": report_data.get("recommended_adjustment", 0.0),
        "green_count": eval_result.get("green_count", 0),
        "yellow_count": eval_result.get("yellow_count", 0),
        "red_count": eval_result.get("red_count", 0),
        "parsed_meta": parsed_meta,
        "decomp_result": decomp_result,
        "comp_result": comp_result,
        "eval_result": eval_result,
        "report_data": report_data,
        "revisions": prev_revisions,
    }

    if existing_idx is not None:
        history[existing_idx] = new_entry
    else:
        history.insert(0, new_entry)

    HISTORY_DB_PATH.write_text(json.dumps(history[:30], ensure_ascii=False, indent=2), encoding="utf-8")
    return new_entry


def run_full_ax_pipeline(
    file_bytes: bytes,
    file_name: str,
    preferred_sheet: Optional[str] = None,
    save_history: bool = True,
    modification_note: str = "AI 자동 분석 실행",
) -> Dict[str, Any]:
    """
    파일 바이트와 파일명을 받아 STEP 01 → STEP 02 → STEP 03 → STEP 04 → STEP 05 → STEP 08을
    원스톱으로 실행하고 전체 분석 번들을 반환합니다.
    """
    parsed_meta = parse_uploaded_estimate_file(file_bytes, file_name, preferred_sheet=preferred_sheet)
    decomp_result = decompose_all_estimate_items(parsed_meta["items"])
    comp_result = compare_items_with_public_benchmarks(decomp_result["classified_items"])
    eval_result = evaluate_5_criteria_appropriateness(parsed_meta, decomp_result, comp_result)
    report_data = build_comprehensive_review_report(parsed_meta, decomp_result, comp_result, eval_result)

    history_entry = None
    if save_history:
        history_entry = save_analysis_to_history(
            parsed_meta, decomp_result, comp_result, eval_result, report_data, modification_note=modification_note
        )

    return {
        "parsed_meta": parsed_meta,
        "decomp_result": decomp_result,
        "comp_result": comp_result,
        "eval_result": eval_result,
        "report_data": report_data,
        "history_entry": history_entry,
    }


def ensure_default_history_seeded() -> List[Dict[str, Any]]:
    """최초 접속 시 최근 분석 이력이 비어 있으면 테스트용 모의견적서 1건을 자동 시드하여 즉시 열람 가능하게 합니다."""
    hist = load_analysis_history()
    if hist:
        return hist
    mock_p = DATA_DIR / "samples" / "모의견적서_2026_갤럭시전시_테스트.xlsx"
    if not mock_p.exists():
        mock_p = DATA_DIR / "기준견적서4_전시_광고주컨펌.xlsx"
    if mock_p.exists():
        run_full_ax_pipeline(
            mock_p.read_bytes(),
            mock_p.name,
            preferred_sheet="1. 수원 사업장",
            save_history=True,
            modification_note="초기 시스템 모의견적서 자동 시드 분석",
        )
    return load_analysis_history()
