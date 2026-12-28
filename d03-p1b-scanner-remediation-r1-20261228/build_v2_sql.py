#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
D-03 P1-B | build_v2_sql.py
v1(readonly-query-plan.sql, P0-B 원본)을 읽어 v2 공통 페이지 계약(EXT-P0B-01~05 교정)으로
재작성한 readonly-query-plan-v2.sql 과 query-inventory-v2.json 을 생성한다.

· v1 원본 파일은 읽기만 한다(수정·삭제 없음).
· 운영 DB 접속 0건. 이 스크립트는 순수 텍스트 변환·정적 검증만 수행한다.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
V1_SQL = Path("/workspace/downloads/d03-p0b-pollution-design-20261228/readonly-query-plan.sql")
V1_RULES = Path("/workspace/downloads/d03-p0b-pollution-design-20261228/pollution-rules.json")
V1_DESIGN = Path("/workspace/downloads/d03-p0b-pollution-design-20261228/00-P0B-POLLUTION-SURVEY-DESIGN.md")
PRODUCT_TYPES = Path("/workspace/dart/artifacts/api-server/src/dart-bot/types.ts")
OUT_SQL = HERE / "readonly-query-plan-v2.sql"
OUT_INV = HERE / "query-inventory-v2.json"

CONTRACT_VERSION = "d03-p0b-page-contract-v2"

# ExtractedDisclosure 최상위 키(제품 types.ts, PARSER_VERSION 2026-12-09.1) + D-03 후보 전용/레거시 키.
# 비객체·미지 객체 분류(EXT-P0B-05)의 "알려진 키" 집합이다. 규칙 조건이 아니다.
KNOWN_KEYS = [
    "category", "receiptNo", "fieldSources", "corpName", "stockCode", "corporateEntities",
    "corporateOwners", "subsidiaryContext", "exchangeTarget", "exchangeTargetPrice",
    "exchangeTargetName", "equityStockKind", "underlyingIssue", "hasPriceDeclineRefixing",
    "exactIssuanceName", "issueRound", "originalDisclosureDate", "gateIssues", "correctionReason",
    "receiptTime", "correctionItems", "fundingAmount", "marketCapRatio", "issuePrice",
    "referencePrice", "disclosedDiscountRate", "conversionPrice", "conversionPriceHistory",
    "lowestAdjustmentPrice", "premiumRate", "subscribers", "lockupPeriod", "bondRestriction",
    "maturityRate", "couponRate", "conversionPeriod", "conversionAmount",
    "conversionMarketCapRatio", "conversionExercise", "currentPrice", "currentPriceSource",
    "currentPriceAsOf", "discountPremiumRate", "originalDisclosurePrice",
    "originalDiscountPremiumRate", "newShares", "shareCancellation", "treasuryShare",
    "preferredStockTerms", "mergerCompletion", "withdrawalTarget", "treasuryShareAcquiredShares",
    "treasuryShareDisposedShares", "treasuryShareDate", "newShareListingDate", "bondListingDate",
    "mergerAdjustment", "postMergerAdjustment", "invariants", "corporateAction",
    "convertibleSharesBefore", "shareholderSubscriptionPeriod", "publicSubscriptionPeriod",
    "newShareAllotmentDate", "pricingDate", "issuanceMethod", "stockPledgeRisk", "existingShares",
    "dilutionRate", "dilutionRatePostIssuance", "disclosedDilutionRate",
    "disclosedDilutionRatePostIssuance", "paymentDate", "disposalDate", "disposalEndDate",
    "disposalPeriodText", "maturityDate", "interestPaymentMethod", "currency", "exchangeRate",
    "foreignAmount", "borrowingTerms", "useOfFundsItems", "convertibleBondRights",
    "useOfFundsTranches", "useOfFunds", "recipientDetails", "recipientTableRejected",
    "companyExecutives", "outstandingBonds", "outstandingBondsAsOf",
    "outstandingBondsInheritedFrom", "issuanceResult", "treasuryBondSale",
    "treasuryBondAcquisition", "callOption", "putOption", "refixing", "delayHistory",
    "totalOverhang", "isWithdrawal", "withdrawalReason", "priceAdjustment", "priceAdjustments",
    "priceAdjustmentNotice", "priceAdjustmentAppliedAt", "callOptionDesignation",
    "relatedDisclosures", "inheritedFromRceptNo",
    # D-03 후보(제품 미반영) 전용 키 — 반영 후 '미지 객체'로 오분류하지 않기 위해 포함
    "amountStatus", "amountCandidates", "recipientProjectionMarker", "extractedDocumentId",
    "extractedEventId", "extractedTemporalRole", "roundProvenance",
]

ARRAY_FIELDS = [
    "correctionItems", "conversionPriceHistory", "subscribers", "invariants", "useOfFundsItems",
    "useOfFundsTranches", "recipientDetails", "companyExecutives", "outstandingBonds",
    "priceAdjustments", "priceAdjustmentNotice", "relatedDisclosures", "gateIssues",
    "corporateOwners",
]
OBJECT_FIELDS = [
    "fieldSources", "corporateEntities", "underlyingIssue", "conversionExercise",
    "shareCancellation", "treasuryShare", "preferredStockTerms", "mergerCompletion",
    "withdrawalTarget", "mergerAdjustment", "postMergerAdjustment", "corporateAction",
    "borrowingTerms", "issuanceResult", "treasuryBondSale", "treasuryBondAcquisition",
    "callOption", "putOption", "refixing", "delayHistory", "totalOverhang", "priceAdjustment",
    "callOptionDesignation",
]
NUMBER_FIELDS = [
    "fundingAmount", "issuePrice", "referencePrice", "disclosedDiscountRate", "conversionPrice",
    "lowestAdjustmentPrice", "premiumRate", "conversionAmount", "conversionMarketCapRatio",
    "marketCapRatio", "newShares", "existingShares", "dilutionRate", "dilutionRatePostIssuance",
    "disclosedDilutionRate", "disclosedDilutionRatePostIssuance", "exchangeRate", "foreignAmount",
    "exchangeTargetPrice", "currentPrice", "originalDisclosurePrice", "originalDiscountPremiumRate",
    "discountPremiumRate", "treasuryShareAcquiredShares", "treasuryShareDisposedShares",
    "convertibleSharesBefore",
]
BOOLEAN_FIELDS = [
    "hasPriceDeclineRefixing", "convertibleBondRights", "recipientTableRejected", "isWithdrawal",
]
STRING_FIELDS = [
    "exactIssuanceName", "originalDisclosureDate", "issuanceMethod", "currency", "correctionReason",
    "outstandingBondsAsOf", "outstandingBondsInheritedFrom", "shareholderSubscriptionPeriod",
    "publicSubscriptionPeriod", "newShareAllotmentDate", "pricingDate", "newShareListingDate",
    "bondListingDate", "paymentDate", "maturityDate", "couponRate", "maturityRate",
    "conversionPeriod", "exchangeTarget", "exchangeTargetName",
]

PAGE_QUERY_IDS = [
    "Q-K01-01", "Q-K01-02", "Q-K01-03", "Q-K01-04", "Q-K01-05", "Q-K01-06", "Q-K01-07",
    "Q-K02-01", "Q-K02-02", "Q-K02-03", "Q-K02-04",
    "Q-K03-01", "Q-K03-02",
    "Q-K04-01", "Q-K04-02", "Q-K04-03", "Q-K04-04",
    "Q-K05-01", "Q-K05-02", "Q-K05-03", "Q-K05-04", "Q-K05-05",
    "Q-K06-01", "Q-K06-02", "Q-K06-03", "Q-K06-04", "Q-K06-05", "Q-K06-06", "Q-K06-07",
    "Q-K06-08",
    "Q-K07-01", "Q-K07-02", "Q-K07-03", "Q-K07-04", "Q-K07-05", "Q-K07-06",
    "Q-K08-01", "Q-K08-02", "Q-K08-03", "Q-K08-04", "Q-K08-05", "Q-K08-06",
    "Q-K09-01", "Q-K09-02",
]
NEW_PAGE_QUERY_IDS = ["Q-K00-01", "Q-K00-02"]
ALL_PAGE_LOOP_IDS = NEW_PAGE_QUERY_IDS + PAGE_QUERY_IDS
DETAIL_CAPPED_IDS = ["Q-K09-03", "Q-K09-04", "Q-X01", "Q-X02", "Q-X03"]
PREFLIGHT_KEEP_IDS = ["Q00", "Q01", "Q02", "Q03", "Q04", "Q06"]
CONTROL_SINGLE_SHOT_IDS = ["Q-X04"]


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def match_paren(s: str, open_idx: int) -> int:
    """SQL 문자열에서 open_idx의 '(' 와 짝이 맞는 ')' 위치. 문자열 리터럴·주석 고려."""
    depth = 0
    i = open_idx
    n = len(s)
    in_str = False
    while i < n:
        c = s[i]
        if in_str:
            if c == "'":
                if i + 1 < n and s[i + 1] == "'":
                    i += 2
                    continue
                in_str = False
        else:
            if c == "'":
                in_str = True
            elif c == "-" and i + 1 < n and s[i + 1] == "-":
                j = s.find("\n", i)
                i = n if j < 0 else j
                continue
            elif c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
                if depth == 0:
                    return i
        i += 1
    raise ValueError("unbalanced parentheses")


def split_v1_blocks(sql: str):
    header_re = re.compile(r"^-- (Q[0-9A-Za-z\-]+) \|.*$", re.M)
    matches = list(header_re.finditer(sql))
    blocks = []
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(sql)
        blocks.append((m.group(1), sql[m.start():end]))
    return blocks


def extract_sql_statements(block: str):
    """블록 선두의 -- 주석 헤더를 건너뛰고 ; 로 끝나는 SQL 문장들을 모은다."""
    raw_lines = block.splitlines()
    started = False
    statements = []
    cur = []
    for line in raw_lines:
        stripped = line.strip()
        if not started:
            if not stripped or stripped.startswith("--"):
                continue
            started = True
        if started:
            if stripped.startswith("--"):
                # SQL 본문 뒤의 주석 구분선이면 종료
                if cur:
                    break
                continue
            cur.append(line)
            if stripped.endswith(";"):
                stmt = "\n".join(cur).strip()
                stmt = stmt[:-1].rstrip() if stmt.endswith(";") else stmt
                statements.append(stmt)
                cur = []
    return statements


def norm_ws(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def build_page_cte_prefix(extra_select: str, with_recheck: bool = True) -> str:
    recheck_clause = ""
    if with_recheck:
        recheck_clause = (
            "\n    AND (CASE WHEN NULLIF(:recheck_ids, '') IS NULL THEN true\n"
            "              ELSE d.id = ANY(string_to_array(:recheck_ids, ',')::bigint[]) END)"
        )
    return (
        "WITH page AS MATERIALIZED (\n"
        f"  SELECT {extra_select}\n"
        "  FROM public.dart_disclosures d\n"
        "  WHERE d.id > :cursor_id\n"
        "    AND d.id <= :fixed_upper_id\n"
        "    AND d.is_fixture = false"
        f"{recheck_clause}\n"
        "  ORDER BY d.id\n"
        "  LIMIT :page_size\n"
        "),\n"
        "page_meta AS (\n"
        "  SELECT count(*) AS scanned_count,\n"
        "         min(id) AS scanned_min_id,\n"
        "         max(id) AS scanned_max_id,\n"
        "         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,\n"
        "         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,\n"
        "         max(extracted_updated_at) AS page_max_change_marker,\n"
        "         now() AS page_queried_at\n"
        "  FROM page\n"
        "),\n"
        "u0 AS (\n"
        "  SELECT * FROM page\n"
        "  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb\n"
        "),\n"
    )


CONTRACT_WRAPPER_TAIL = (
    "bounded_findings AS (\n"
    "  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord\n"
    "  FROM findings f\n"
    "),\n"
    "capped_findings AS (\n"
    "  SELECT * FROM bounded_findings\n"
    "  WHERE finding_ord <= :finding_cap + 1\n"
    ")\n"
    "SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,\n"
    "       m.page_max_change_marker, m.page_queried_at,\n"
    "       (SELECT count(*) FROM bounded_findings) AS finding_total,\n"
    "       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,\n"
    "       cf.*\n"
    "FROM page_meta m\n"
    "LEFT JOIN capped_findings cf ON true\n"
    "ORDER BY cf.finding_ord;"
)


def strip_page_header_from_v1(stmt: str):
    """v1 페이지형 문장을 (page_select, cte_tail, final_select) 로 분해."""
    m = re.match(r"\s*WITH\s+page\s+AS\s*\(", stmt, flags=re.I)
    if not m:
        raise ValueError("not a page query: " + stmt[:80])
    open_idx = stmt.index("(", m.start())
    close_idx = match_paren(stmt, open_idx)
    page_body = stmt[open_idx + 1:close_idx]

    sel_m = re.search(r"\bSELECT\b", page_body, flags=re.I)
    from_m = re.search(r"\bFROM\b\s+public\.dart_disclosures\s+d\b", page_body, flags=re.I)
    if not sel_m or not from_m:
        raise ValueError("unexpected page CTE shape")
    page_select = norm_ws(page_body[sel_m.end():from_m.start()])

    tail = stmt[close_idx + 1:].lstrip()
    if tail.startswith(","):
        tail = tail[1:].lstrip("\n")
        # 최상위(열 0) SELECT 찾기: v1 형식은 CTE 본문이 모두 들여쓰기되어 있다.
        lines = tail.splitlines()
        top_sel_idx = None
        for i, line in enumerate(lines):
            if re.match(r"^SELECT\b", line):
                top_sel_idx = i
                break
        if top_sel_idx is None:
            raise ValueError("final SELECT not found")
        cte_part = "\n".join(lines[:top_sel_idx]).rstrip()
        final_select = "\n".join(lines[top_sel_idx:]).strip()
        # cte_part 끝의 쉼표 제거
        cte_part = re.sub(r",\s*$", "", cte_part).rstrip()
        # v1 원문 일부 쿼리(Q-K01-02/03/04/05/06, Q-K06-07)에 CTE 구분 쉼표가 누락(")" 다음 줄이
        # "xxx AS (" )되어 있다. v2 생성 시 `),` 로 정규화한다 (P1-C 실 PG18 진단 R1).
        cte_part = re.sub(r"(?m)^\)\n(?=[A-Za-z_][A-Za-z0-9_]*\s+AS\s*\()", "),\n", cte_part)
    else:
        # 페이지 CTE 뒤에 곧바로 최종 SELECT (Q-K07-05/06): CTE 체인 없음
        cte_part = ""
        final_select = tail.strip()

    # trailing ORDER BY ... LIMIT N 제거
    final_no_limit = re.sub(
        r"\n\s*ORDER\s+BY\s+[^\n;]+\s*\n\s*LIMIT\s+\d+\s*;?\s*$",
        "",
        final_select,
        flags=re.I,
    ).strip()
    if final_no_limit == final_select.strip():
        raise ValueError("trailing ORDER BY/LIMIT not stripped")
    return page_select, cte_part, final_no_limit


def rebuild_page_query(qid: str, stmt: str) -> str:
    page_select, cte_part, final_no_limit = strip_page_header_from_v1(stmt)

    # page select 에 변경 감지용 컬럼 추가
    sel_items = [norm_ws(x) for x in page_select.split(",")]
    for extra in ("d.extracted_updated_at", "d.created_at"):
        if extra not in sel_items:
            sel_items.append(extra)
    new_select = ", ".join(sel_items)

    # CTE 체인·최종 SELECT 안의 'FROM page p' → 'FROM u0 p'
    new_cte = re.sub(r"\bFROM\s+page\s+p\b", "FROM u0 p", cte_part, flags=re.I)
    final_no_limit = re.sub(r"\bFROM\s+page\s+p\b", "FROM u0 p", final_no_limit, flags=re.I)
    leftover = re.findall(r"\bpage\b", new_cte, flags=re.I) + re.findall(r"\bpage\b", final_no_limit, flags=re.I)
    if leftover:
        raise ValueError(f"{qid}: unresolved page reference: {leftover}")

    out = build_page_cte_prefix(new_select, with_recheck=True)
    if new_cte:
        out += new_cte + ",\n"
    out += "findings AS (\n" + final_no_limit + "\n),\n" + CONTRACT_WRAPPER_TAIL
    return out


def wrap_detail_statement(stmt: str) -> str:
    """상한+1 절단 탐지로 감싼다(비페이지형 상세 조회)."""
    body = re.sub(
        r"\n\s*ORDER\s+BY\s+[^\n;]+\s*\n\s*LIMIT\s+\d+\s*;?\s*$", "", stmt.strip(), flags=re.I
    ).strip()
    body = re.sub(r";\s*$", "", body).strip()
    return (
        "WITH detail AS (\n"
        + body
        + "\n),\nnumbered AS (\n"
        "  SELECT d.*, row_number() OVER () AS finding_ord\n"
        "  FROM detail d\n"
        "),\nsummary AS (\n"
        "  SELECT (SELECT count(*) FROM numbered) AS finding_total\n"
        ")\n"
        "SELECT s.finding_total,\n"
        "       (s.finding_total > :finding_cap) AS truncated,\n"
        "       n.*\n"
        "FROM summary s\n"
        "LEFT JOIN (SELECT * FROM numbered WHERE finding_ord <= :finding_cap + 1) n ON true\n"
        "ORDER BY n.finding_ord"
    )


def q_array(keys):
    return "ARRAY[" + ", ".join("'" + k + "'" for k in keys) + "]::text[]"


SHAPE_CENSUS_SQL = """-- Q-K00-01 | [v2 신규 · 공통 계약] extracted JSON 형상 전수 분류 (EXT-P0B-05)
--            page_meta 에 형상별 카운트를 항상 반환한다(후보 0건 페이지에서도 메타 반환).
--            findings: 비정상 형상(SQL NULL·JSON null·array·string·number·boolean·빈 객체·미지 키 객체)만.
--            ※ v1 Q05(페이지 범위 프로파일)를 대체한다.
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.title, d.category_code, d.status,
         d.parser_version, d.extracted_at, d.sent_at, d.extracted,
         d.extracted_updated_at, d.created_at
  FROM public.dart_disclosures d
  WHERE d.id > :cursor_id
    AND d.id <= :fixed_upper_id
    AND d.is_fixture = false
    AND (CASE WHEN NULLIF(:recheck_ids, '') IS NULL THEN true
              ELSE d.id = ANY(string_to_array(:recheck_ids, ',')::bigint[]) END)
  ORDER BY d.id
  LIMIT :page_size
),
page_meta AS (
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE extracted IS NOT NULL AND jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         now() AS page_queried_at,
         count(*) FILTER (WHERE extracted IS NULL) AS sql_null_rows,
         count(*) FILTER (WHERE extracted IS NOT NULL AND jsonb_typeof(extracted) = 'null') AS json_null_rows,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'array') AS json_array_rows,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'string') AS json_string_rows,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'number') AS json_number_rows,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'boolean') AS json_boolean_rows,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted = '{}'::jsonb) AS object_empty_rows,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
                            AND NOT (extracted ?| __KEYS__)) AS object_unknown_keys_rows,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
                            AND (extracted ?| __KEYS__)) AS object_known_rows
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
findings AS (
  SELECT p.id, p.receipt_no, p.title, p.category_code, p.status, p.parser_version, p.extracted_at,
         CASE
           WHEN p.extracted IS NULL THEN 'sql_null'
           WHEN jsonb_typeof(p.extracted) = 'null' THEN 'json_null'
           WHEN jsonb_typeof(p.extracted) = 'array' THEN 'json_array'
           WHEN jsonb_typeof(p.extracted) = 'string' THEN 'json_string'
           WHEN jsonb_typeof(p.extracted) = 'number' THEN 'json_number'
           WHEN jsonb_typeof(p.extracted) = 'boolean' THEN 'json_boolean'
           WHEN p.extracted = '{}'::jsonb THEN 'object_empty'
           WHEN NOT (p.extracted ?| __KEYS__) THEN 'object_unknown_keys'
           ELSE 'object_known'
         END AS shape_class,
         COALESCE(jsonb_typeof(p.extracted), 'sql_null') AS jsonb_type,
         (p.extracted IS NULL) AS is_sql_null,
         left(p.extracted::text, 120) AS extracted_head
  FROM page p
  WHERE p.extracted IS NULL
     OR jsonb_typeof(p.extracted) <> 'object'
     OR p.extracted = '{}'::jsonb
     OR NOT (p.extracted ?| __KEYS__)
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id, f.shape_class) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.sql_null_rows, m.json_null_rows, m.json_array_rows, m.json_string_rows,
       m.json_number_rows, m.json_boolean_rows, m.object_empty_rows,
       m.object_unknown_keys_rows, m.object_known_rows,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;"""


def build_shape_census_sql() -> str:
    return SHAPE_CENSUS_SQL.replace("__KEYS__", q_array(KNOWN_KEYS))


def build_structure_anomaly_sql() -> str:
    checks = []
    for f in ARRAY_FIELDS:
        checks.append(f"  ('{f}', 'array')")
    for f in OBJECT_FIELDS:
        checks.append(f"  ('{f}', 'object')")
    for f in NUMBER_FIELDS:
        checks.append(f"  ('{f}', 'number')")
    for f in BOOLEAN_FIELDS:
        checks.append(f"  ('{f}', 'boolean')")
    for f in STRING_FIELDS:
        checks.append(f"  ('{f}', 'string')")
    checks_sql = ",\n".join(checks)
    return f"""-- Q-K00-02 | [v2 신규 · 공통 계약] 알려진 필드의 구조 이상(JSON 타입 불일치) 분류 (EXT-P0B-05)
--            객체(extracted) 이면서 known 키가 있는 행(u0)에 한해, 선언된 타입과 다른 필드를 finding 으로.
--            page_meta 는 공통 계약과 동일하게 항상 반환한다(후보 0건 포함).
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.title, d.category_code, d.status,
         d.parser_version, d.extracted_at, d.sent_at, d.extracted,
         d.extracted_updated_at, d.created_at
  FROM public.dart_disclosures d
  WHERE d.id > :cursor_id
    AND d.id <= :fixed_upper_id
    AND d.is_fixture = false
    AND (CASE WHEN NULLIF(:recheck_ids, '') IS NULL THEN true
              ELSE d.id = ANY(string_to_array(:recheck_ids, ',')::bigint[]) END)
  ORDER BY d.id
  LIMIT :page_size
),
page_meta AS (
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{{}}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{{}}'::jsonb
),
field_checks(field_name, expected_type) AS (
  VALUES
{checks_sql}
),
findings AS (
  SELECT p.id, p.receipt_no, p.title, p.category_code, p.status, p.parser_version, p.extracted_at,
         c.field_name,
         c.expected_type,
         COALESCE(jsonb_typeof(p.extracted->c.field_name), '(absent)') AS actual_type
  FROM u0 p
  JOIN field_checks c ON true
  WHERE p.extracted ? c.field_name
    AND jsonb_typeof(p.extracted->c.field_name) <> 'null'
    AND jsonb_typeof(p.extracted->c.field_name) <> c.expected_type
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id, f.field_name) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;"""


CHANGE_CHECK_SQL = """-- Q-CHANGE-01 | [v2 신규] 조사 중 변경 행 감지 — 고정 상한(:fixed_upper_id) 이내에서 시작 시각 이후 변경된 행
--            change_marker = GREATEST(extracted_updated_at, extracted_at)  (트리거 컬럼 존재 시)
--            변경 0건이어도 summary 1행(marker_present_rows·population_rows·finding_total=0)이 반환된다.
--            ※ 실행자가 finding_total=0 + marker_present_rows>0 을 확인해야만 POINT_IN_TIME_COMPLETE 를 선언한다.
-- ---------------------------------------------------------------------
WITH changed AS MATERIALIZED (
  SELECT d.id, d.receipt_no,
         GREATEST(
           COALESCE(d.extracted_updated_at, '-infinity'::timestamptz),
           COALESCE(d.extracted_at, '-infinity'::timestamptz)
         ) AS change_marker,
         (d.extracted_updated_at IS NOT NULL) AS has_extracted_updated_at,
         (d.extracted_updated_at IS NOT NULL OR d.extracted_at IS NOT NULL) AS has_marker
  FROM public.dart_disclosures d
  WHERE d.id > 0 AND d.id <= :fixed_upper_id
    AND d.is_fixture = false
),
marked AS MATERIALIZED (
  SELECT * FROM changed
  WHERE change_marker > :scan_started_at::timestamptz
),
numbered AS MATERIALIZED (
  SELECT m.*, row_number() OVER (ORDER BY m.id) AS finding_ord
  FROM marked m
),
summary AS (
  SELECT (SELECT count(*) FROM changed WHERE has_marker) AS marker_present_rows,
         (SELECT count(*) FROM changed WHERE has_extracted_updated_at) AS extracted_updated_rows,
         (SELECT count(*) FROM changed) AS population_rows,
         (SELECT count(*) FROM numbered) AS finding_total
)
SELECT m.marker_present_rows, m.extracted_updated_rows, m.population_rows, m.finding_total,
       (m.finding_total > :finding_cap) AS truncated,
       n.id, n.receipt_no, n.change_marker, n.has_marker, n.finding_ord
FROM summary m
LEFT JOIN (SELECT * FROM numbered WHERE finding_ord <= :finding_cap + 1) n ON true
ORDER BY n.finding_ord;"""

CHANGE_CHECK_FALLBACK_SQL = """-- Q-CHANGE-01-FALLBACK | [v2 신규] extracted_updated_at 컬럼은 있으나 전 행 NULL(트리거 미가동)일 때 대체안
--            change_marker = GREATEST(extracted_at, created_at) — extracted_at 마지막 쓰기 시각 기준.
--            ※ Q-CHANGE-01.extracted_updated_rows=0 이고 extracted_at/created_at 마커가 있을 때만 사용한다. 결과 verdict 는
--              change_marker_source='fallback' 로 기록(트리거 기준보다 약한 증거임을 명시).
-- ---------------------------------------------------------------------
WITH changed AS MATERIALIZED (
  SELECT d.id, d.receipt_no,
         GREATEST(
           COALESCE(d.extracted_at, '-infinity'::timestamptz),
           COALESCE(d.created_at, '-infinity'::timestamptz)
         ) AS change_marker,
         (d.extracted_at IS NOT NULL OR d.created_at IS NOT NULL) AS has_marker
  FROM public.dart_disclosures d
  WHERE d.id > 0 AND d.id <= :fixed_upper_id
    AND d.is_fixture = false
),
marked AS MATERIALIZED (
  SELECT * FROM changed
  WHERE change_marker > :scan_started_at::timestamptz
),
numbered AS MATERIALIZED (
  SELECT m.*, row_number() OVER (ORDER BY m.id) AS finding_ord
  FROM marked m
),
summary AS (
  SELECT (SELECT count(*) FROM changed WHERE has_marker) AS marker_present_rows,
         0::bigint AS extracted_updated_rows,
         (SELECT count(*) FROM changed) AS population_rows,
         (SELECT count(*) FROM numbered) AS finding_total
)
SELECT m.marker_present_rows, m.extracted_updated_rows, m.population_rows, m.finding_total,
       (m.finding_total > :finding_cap) AS truncated,
       n.id, n.receipt_no, n.change_marker, n.has_marker, n.finding_ord
FROM summary m
LEFT JOIN (SELECT * FROM numbered WHERE finding_ord <= :finding_cap + 1) n ON true
ORDER BY n.finding_ord;"""

# fallback placeholder 제거(위 템플릿 실수 방지용으로 명시적으로 정리)
CHANGE_CHECK_FALLBACK_SQL = CHANGE_CHECK_FALLBACK_SQL.replace(
    "\n    AND (dummy_placeholder IS NULL) -- never used; replaced below", ""
)

MISSING_ROWS_SQL = """-- Q-RECON-04 | [v2 신규] 누락·경계 검증용 — 스캔한 페이지가 덮지 못한 행(원리상 0이어야 함)
--            실행자가 manifest 의 cursor 경계(cursor_before, scanned_max_id)로 계산한 '빠진 구간'만 확인.
--            ※ 대량 전송 방지: 결과 상한 :finding_cap + 1, truncated 동반.
--            (psql 변수 :gap_ranges = 'min1:max1,min2:max2' — 실행자가 계산한 빈 구간만)
-- ---------------------------------------------------------------------
WITH ranges AS (
  SELECT (split_part(g, ':', 1))::bigint AS lo,
         (split_part(g, ':', 2))::bigint AS hi
  FROM unnest(string_to_array(NULLIF(:gap_ranges, ''), ',')) AS g
),
missing AS (
  SELECT d.id, d.receipt_no
  FROM public.dart_disclosures d
  JOIN ranges r ON d.id >= r.lo AND d.id <= r.hi
  WHERE d.id > 0 AND d.id <= :fixed_upper_id
    AND d.is_fixture = false
),
numbered AS (
  SELECT m.*, row_number() OVER (ORDER BY m.id) AS finding_ord
  FROM missing m
)
SELECT n.id, n.receipt_no,
       (SELECT count(*) FROM numbered) AS finding_total,
       ((SELECT count(*) FROM numbered) > :finding_cap) AS truncated
FROM numbered n
WHERE n.finding_ord <= :finding_cap + 1
ORDER BY n.finding_ord;"""

RECON_SUMMARY_SQL = """-- Q-RECON-01 | [v2 신규] 모집단 대조 — 고정 상한 이내 실측(스캔 합계와 비교용; 승인 후 1회)
--            ※ scan_universe_rows = is_fixture=false 전부. U0(객체)과 비객체 형상 분류를 함께 반환.
--            ※ 실행자는 sum(page_meta.scanned_count) == scan_universe_rows 를 반드시 검증한다.
-- ---------------------------------------------------------------------
SELECT count(*) AS population_rows,
       count(*) FILTER (WHERE is_fixture) AS fixture_rows,
       count(*) FILTER (WHERE NOT is_fixture) AS scan_universe_rows,
       count(*) FILTER (WHERE NOT is_fixture AND jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
       count(*) FILTER (WHERE NOT is_fixture AND extracted IS NULL) AS sql_null_rows,
       count(*) FILTER (WHERE NOT is_fixture AND extracted IS NOT NULL AND jsonb_typeof(extracted) = 'null') AS json_null_rows,
       count(*) FILTER (WHERE NOT is_fixture AND jsonb_typeof(extracted) = 'array') AS json_array_rows,
       count(*) FILTER (WHERE NOT is_fixture AND jsonb_typeof(extracted) = 'string') AS json_string_rows,
       count(*) FILTER (WHERE NOT is_fixture AND jsonb_typeof(extracted) = 'number') AS json_number_rows,
       count(*) FILTER (WHERE NOT is_fixture AND jsonb_typeof(extracted) = 'boolean') AS json_boolean_rows,
       count(*) FILTER (WHERE NOT is_fixture AND jsonb_typeof(extracted) = 'object' AND extracted = '{}'::jsonb) AS object_empty_rows,
       count(*) FILTER (WHERE NOT is_fixture AND jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
                          AND NOT (extracted ?| __KEYS__)) AS object_unknown_keys_rows,
       count(*) FILTER (WHERE NOT is_fixture AND jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
                          AND (extracted ?| __KEYS__)) AS object_known_rows,
       min(id) AS min_id, max(id) AS max_id,
       now() AS recon_queried_at
FROM public.dart_disclosures
WHERE id > 0 AND id <= :fixed_upper_id;"""

RECON_POST_UPPER_SQL = """-- Q-RECON-02 | [v2 신규] 고정 상한 이후 신규 행(스냅샷 경계 밖 — 스캔 대상 아님, 기록용)
-- ---------------------------------------------------------------------
SELECT count(*) AS post_upper_rows,
       count(*) FILTER (WHERE is_fixture = false) AS post_upper_scan_universe_rows,
       min(id) AS post_upper_min_id,
       max(id) AS post_upper_max_id,
       max(created_at) AS post_upper_latest_created_at,
       now() AS recon_queried_at
FROM public.dart_disclosures
WHERE id > :fixed_upper_id;"""


def control_sample_sql(v1_stmt: str) -> str:
    """v1 Q-X04(정상 대조군 표본) 를 단건 표본 형태로: :cursor_id/:fixed_upper_id, LIMIT :control_cap + 1."""
    s = v1_stmt.strip().rstrip(";")
    # page CTE 를 단순화: WHERE 조건 교체 및 상한+1
    s = re.sub(
        r"WHERE d\.id > :page_start AND d\.id <= :page_end\s*\n\s*AND d\.is_fixture = false AND jsonb_typeof\(d\.extracted\) = 'object'",
        "WHERE d.id > :cursor_id AND d.id <= :fixed_upper_id\n    AND d.is_fixture = false AND jsonb_typeof(d.extracted) = 'object'",
        s,
    )
    s = s.replace("LIMIT 2000\n)", "LIMIT :control_cap + 1\n)")
    s = re.sub(r"\nLIMIT\s+500\s*$", "\nLIMIT :control_cap + 1", s)
    # truncated 표시 추가: 최종 SELECT 의 첫 컬럼 앞에 count(*) OVER () 추가하지 않고, 바깥을 감싼다
    return (
        "WITH sample AS (\n"
        + s
        + "\n)\n"
        "SELECT s.*, (count(*) OVER () > :control_cap) AS truncated\n"
        "FROM sample s\n"
        "ORDER BY s.id;"
    )


def main():
    v1_sql = V1_SQL.read_text(encoding="utf-8")
    v1_rules = json.loads(V1_RULES.read_text(encoding="utf-8"))
    blocks = split_v1_blocks(v1_sql)
    v1_ids = [b[0] for b in blocks]
    missing = [q for q in PAGE_QUERY_IDS + DETAIL_CAPPED_IDS + PREFLIGHT_KEEP_IDS + CONTROL_SINGLE_SHOT_IDS + ["Q05", "Q-X04"] if q not in v1_ids]
    if missing:
        raise SystemExit(f"v1 에서 누락된 쿼리: {missing}")

    # 규칙 매핑(sqlRef → ruleId 목록)
    rules_by_query = {}
    for t in v1_rules["types"]:
        for r in t["detectionRules"]:
            rules_by_query.setdefault(r.get("sqlRef"), []).append(r["ruleId"])

    out_parts = []
    inventory = []

    # ---------------- 헤더 ----------------
    header = f"""-- =====================================================================
-- D-03 P1-B | readonly-query-plan-v2.sql
-- 상태: 【실행하지 않은 계획안 — NOT EXECUTED / PLAN ONLY】
--   이 파일은 운영 DB에 접속·조회·실행·쓰기 하지 않은 '교정 설계·참조 구현'이다.
--   2026-12-28 P1-B 작업에서 운영 DB 접속·조회·실행 0건, 기존 오염 교정⑥ 0건.
--   실제 실행은 별도 승인 후 승인된 읽기 전용 role/세션에서만 한다.
--
-- 승인 근거: DART 외부 독립 기술감사 v8.29 §3 · §11 [2] (2026-12-28 10:35 KST, hk 승인 완료)
-- 교정 대상: EXT-P0B-01(BLOCKER) · EXT-P0B-02 · EXT-P0B-03 · EXT-P0B-04 · EXT-P0B-05
-- 계약 버전: {CONTRACT_VERSION}
--
-- [v1 → v2 핵심 변경]
--   1) EXT-P0B-01: 커서 진행/종료는 오직 page_meta.scanned_count / scanned_max_id / :fixed_upper_id 로만
--      결정한다. 후보(finding) 행 수는 커서에 어떤 영향도 주지 않는다.
--      모든 페이지형 쿼리는  `WITH page AS MATERIALIZED (...) , page_meta AS (...), u0 AS (...),
--      <규칙 CTE 체인>, findings AS (...), bounded_findings AS (...), capped_findings AS (...)
--      SELECT ... FROM page_meta m LEFT JOIN capped_findings cf ON true`
--      구조로 통일한다. 후보 0건이어도 page_meta 1행이 반드시 반환된다.
--      모든 페이지형 쿼리의 page_meta(scanned_count/min/max)는 서로 동일해야 하며 실행기가 대조한다.
--   2) EXT-P0B-02: 부하를 '실제 페이지형 SQL 수 × 실제 페이지 스텝 + 사전점검 + 상세조회 + 변경감지 +
--      대조 + 재시도/재분할' 로 재산정한다(load-estimate-v2.json).
--   3) EXT-P0B-03: 결과 상한은 `finding_cap + 1` 로 반환하고 `finding_total`, `truncated` 를 함께
--      반환한다. truncated=true 인 페이지는 '미완료'이며 커서를 진행하지 않고 같은 범위를 재분할한다.
--      (v1 의 `LIMIT 5000` 절단은 전면 제거; Q-X04 만 의도된 단건 표본으로 :control_cap + 1 사용)
--   4) EXT-P0B-04: :fixed_upper_id 를 조사 시작 시 Q04.max_id 로 고정한다. 시작 시각(:scan_started_at,
--      Q00.checked_at) · 페이지별 now()(page_queried_at) · change_marker(max(extracted_updated_at)) 를
--      기록하고, Q-CHANGE-01 · Q-RECON-01/02 로 변경·누락을 검증한다. 미확보·변경감지 불가 시
--      POINT_IN_TIME_COMPLETE 금지(실행기 classify_consistency).
--   5) EXT-P0B-05: 페이지 모집단은 `is_fixture=false` 전체(비객체·SQL NULL 포함)로 넓히고,
--      규칙 평가는 u0(객체 & 비어있지 않음)에만 적용한다. Q-K00-01(형상 분류) · Q-K00-02(구조 이상) ·
--      Q-RECON-01(전 구간 형상 집계) 로 비객체 JSON 을 별도 집계한다(사라지지 않음).
--
-- 기준선
--   - v1 원본: downloads/d03-p0b-pollution-design-20261228/readonly-query-plan.sql
--     sha256 {sha256_text(v1_sql)}
--   - 제품 /workspace/dart HEAD 2d06f5234018261301610ca72474a69fda299223
--   - PARSER_VERSION 2026-12-09.1 · dart_disclosures 최근 공개 실측 17,401행(2026-12-23 21:51 KST)
--   - PK 시퀀스(422,339~426,659)는 행 수가 아니다 → 페이지는 id keyset + 고정 상한.
--   - D-03 격리 최종 후보(amountStatus·amountCandidates·roundProvenance)는 제품 미반영.
--
-- 금지(이 파일 전체)
--   INSERT / UPDATE / DELETE / MERGE / TRUNCATE / CREATE / ALTER / DROP / CREATE TEMP / SELECT INTO
--   EXPLAIN ANALYZE(실행됨) / 함수 부작용 / dblink / COPY TO / 다중 세션 동시 조회 / \\i 일괄 실행
--   → 이 파일에는 SELECT(읽기)만 있다.
--
-- 안전장치(모든 세션 공통; '0. 세션 안전 설정' 참고)
--   - BEGIN TRANSACTION READ ONLY ... ROLLBACK
--   - SET LOCAL statement_timeout='30s' / lock_timeout='2s' / idle_in_transaction_session_timeout='60s'
--   - SET LOCAL work_mem='32MB' / max_parallel_workers_per_gather=0
--   - application_name='d03_p0b_readonly_survey_v2'
--   - 모든 페이지 스텝은 (cursor_id, fixed_upper_id, page_size) 로 동일 경계를 사용한다.
--     한 스텝의 모든 페이지형 쿼리가 성공하고 어느 것도 truncated=false 일 때만 커서를 전진시킨다.
--     종료는 `scanned_count = 0` 인 빈 스텝(터미널 스텝)으로만 판정한다.
--   - 타임아웃: 해당 페이지 스텝을 버리고 같은 cursor 에서 page_size=500(또는 100) 으로 1~2회만 재시도,
--     재실패 시 중단·보고(INCOMPLETE). 반복 재시도 금지.
--   - 절단(truncated): 해당 페이지 스텝을 버리고 같은 cursor 에서 page_size 절반으로 재분할.
--     page_size=1 에서도 초과하면 단일 공시 승격 상한(기본 50,000)으로 1회, 그래도 초과면 중단·보고.
--   - 사전 점검 Q00~Q06·Q01b 통과 후에만 페이지 루프 실행. 필수 컬럼/테이블 누락 시 실행 금지·보고.
--   - L2 원문(dart_raw_documents.body)은 이 파일에서 조회하지 않는다(메타만 Q-X01).
--
-- psql 변수(승인 후 실행자만 설정)
--   :cursor_id       bigint (첫 스텝 0, 이후 직전 스텝 page_meta.scanned_max_id)
--   :fixed_upper_id  bigint (Q04.max_id — 조사 시작 시 1회 고정, 스캔 중 변경 금지)
--   :page_size       integer (기본 2000; 타임아웃 재시도 500/100, 절단 재분할 1000/500/250/…/1)
--   :finding_cap     integer (기본 5000; 결과는 finding_cap+1 까지 + finding_total/truncated)
--   :recheck_ids     text (기본 ''; 변경 재확인 시 쉼표 구분 id 목록. '' 이면 전체 모집단)
--   :scan_started_at timestamptz (Q00.checked_at — 조사 시작 DB 시각)
--   :candidate_receipts text (쉼표 구분 접수번호, 상세조회 Q-X01~03용; ≤500건/배치)
--   :control_cap     integer (Q-X04 표본 상한, 기본 500)
--   :gap_ranges      text (Q-RECON-04 용 'lo1:hi1,lo2:hi2' 빈 구간; 없으면 '')
--   ※ 숫자 변수는 숫자 그대로, 문자열/시각 변수는 SQL 리터럴(따옴표 포함)로 전달한다.
--   예) \\set cursor_id 0
--       \\set fixed_upper_id 1000000000
--       \\set page_size 2000
--       \\set finding_cap 5000
--       \\set recheck_ids ''''
--       \\set scan_started_at '2026-12-28 00:00:00+09'
--       (psql -v recheck_ids="''"  -v scan_started_at="'2026-12-28 00:00:00+09'" 와 동일)
--   ※ 이 파일 전체를 psql로 일괄 실행하지 않는다. 승인된 실행기가 쿼리를 하나씩 실행한다.
-- =====================================================================


-- =====================================================================
-- 0. 세션 안전 설정 (예시 — 승인 후 실행자가 같은 세션에서 먼저 적용)
-- =====================================================================
-- BEGIN TRANSACTION READ ONLY;
-- SET LOCAL statement_timeout = '30s';
-- SET LOCAL lock_timeout = '2s';
-- SET LOCAL idle_in_transaction_session_timeout = '60s';
-- SET LOCAL work_mem = '32MB';
-- SET LOCAL max_parallel_workers_per_gather = 0;
-- SET LOCAL application_name = 'd03_p0b_readonly_survey_v2';
-- ... (쿼리 1개 실행) ...
-- ROLLBACK;


-- =====================================================================
-- 1. Preflight v2 (스캔 없음·소량) — 통과 후에만 페이지 루프 실행
-- =====================================================================
"""
    out_parts.append(header)

    # v1 preflight 복사 (Q00,Q01,Q02,Q03,Q04,Q06)
    v1_by_id = dict(blocks)
    for qid in PREFLIGHT_KEEP_IDS:
        block = v1_by_id[qid].rstrip()
        # 블록 끝의 주석 구분선 제거 후 재부착
        block = re.sub(r"\n-- -{5,}\s*$", "", block).rstrip()
        out_parts.append("\n" + block + "\n")
        inventory.append({
            "queryId": qid, "kind": "preflight", "statements": 2 if qid == "Q06" else 1,
            "linkedRules": [], "note": "v1 유지" + (" · max_id → fixed_upper_id" if qid == "Q04" else ""),
        })

    # Q01b
    out_parts.append("""
-- Q01b | [v2 신규] 변경 감지 컬럼 존재 판정 (1행) — has_extracted_updated_at=false 면 실행 중단·보고(필수 컬럼)
-- ---------------------------------------------------------------------
SELECT bool_or(column_name = 'extracted_updated_at') AS has_extracted_updated_at,
       bool_or(column_name = 'extracted_at')         AS has_extracted_at,
       bool_or(column_name = 'created_at')           AS has_created_at
FROM information_schema.columns
WHERE table_schema = 'public' AND table_name = 'dart_disclosures';
""")
    inventory.append({"queryId": "Q01b", "kind": "preflight", "statements": 1, "linkedRules": [],
                      "note": "v2 신규 · 변경 감지 컬럼 존재 판정"})

    # ---------------- 2. 계약 템플릿 주석 ----------------
    out_parts.append("""
-- =====================================================================
-- 2. 공통 페이지 계약 v2 (모든 페이지형 SQL 에 동일 적용)
-- =====================================================================
-- 계약 불변식(C-01 ~ C-08):
--   C-01 page CTE 는 `AS MATERIALIZED` 이고 `is_fixture = false` 전체(비객체 포함)를 `:page_size` 로 자른다.
--   C-02 page_meta 는 항상 정확히 1행을 반환하고 scanned_count / scanned_min_id / scanned_max_id /
--        u0_rows / non_object_rows / page_max_change_marker / page_queried_at 를 포함한다.
--   C-03 규칙 평가는 u0(객체 & '{}' 아님)에만 적용한다. 비객체·빈 객체는 Q-K00-01 이 분류한다.
--   C-04 findings 는 상한 없이 정의하고, capped_findings 가 `finding_ord <= :finding_cap + 1` 로 자른다.
--   C-05 최종 SELECT 는 `FROM page_meta m LEFT JOIN capped_findings cf ON true` 로 page_meta 를 보존한다.
--        (findings 0건 → finding_ord IS NULL 인 1행. finding_total=0, truncated=false.)
--   C-06 finding_total(정확 수)과 truncated(finding_total > :finding_cap)를 반환한다.
--        truncated=true 페이지는 '미완료'다: 커서를 진행하지 않고 같은 범위를 재분할한다.
--   C-07 커서 진행·종료는 오직 scanned_count / scanned_max_id / :fixed_upper_id 만 사용한다.
--        finding_count 는 절대 커서/종료 조건이 아니다(실행기 advance_cursor).
--   C-08 한 페이지 스텝의 모든 페이지형 SQL 은 동일한 (cursor_id, fixed_upper_id, page_size) 를 쓰고
--        서로 같은 scanned_count / scanned_min_id / scanned_max_id 를 반환해야 한다(다르면 META_MISMATCH).
--
-- 템플릿(참조 — 이 파일의 모든 페이지형 쿼리가 같은 골격):
--   WITH page AS MATERIALIZED (
--     SELECT d.id, d.receipt_no, ..., d.extracted, d.extracted_updated_at, d.created_at
--     FROM public.dart_disclosures d
--     WHERE d.id > :cursor_id AND d.id <= :fixed_upper_id AND d.is_fixture = false
--       AND (CASE WHEN NULLIF(:recheck_ids,'') IS NULL THEN true
--                 ELSE d.id = ANY(string_to_array(:recheck_ids, ',')::bigint[]) END)
--     ORDER BY d.id LIMIT :page_size
--   ),
--   page_meta AS (SELECT count(*) AS scanned_count, min(id) AS scanned_min_id,
--                        max(id) AS scanned_max_id, ... FROM page),
--   u0 AS (SELECT * FROM page WHERE jsonb_typeof(extracted)='object' AND extracted <> '{}'::jsonb),
--   <규칙 CTE 체인: f, r, s, g ... (page → u0)>
--   findings AS (<규칙 최종 SELECT — ORDER BY/LIMIT 없음>),
--   bounded_findings AS (SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord FROM findings f),
--   capped_findings AS (SELECT * FROM bounded_findings WHERE finding_ord <= :finding_cap + 1)
--   SELECT m.scanned_count, ..., (SELECT count(*) FROM bounded_findings) AS finding_total,
--          ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated, cf.*
--   FROM page_meta m LEFT JOIN capped_findings cf ON true ORDER BY cf.finding_ord;
--
-- 실행기(참조 구현: population_scanner.py)의 페이지 스텝:
--   1. 모든 페이지형 쿼리를 같은 (:cursor_id, :fixed_upper_id, :page_size, :recheck_ids) 로 실행
--   2. 각 결과의 page_meta 동일성 검증(META_MISMATCH 시 중단)
--   3. 어느 하나라도 truncated=true → 페이지 스텝 폐기, page_size 절반으로 같은 cursor 재분할
--   4. 타임아웃 → 페이지 스텝 폐기, page_size=500→100 1~2회 재시도, 재실패 시 INCOMPLETE 중단
--   5. 전부 성공 → findings 저장(페이지 시각·cursor 기록), cursor = scanned_max_id 로 전진
--   6. scanned_count == 0 인 터미널 스텝을 받으면 스캔 종료
--   7. Q-CHANGE-01·Q-RECON-01/02 로 변경·누락 검증 → classify_consistency 로 verdict 결정
-- =====================================================================


-- =====================================================================
-- 3. L1 페이지형 쿼리 v2 (공통 계약 적용 — 페이지 루프 전용)
-- =====================================================================
""")

    # ---------------- Q-K00-01 / Q-K00-02 ----------------
    out_parts.append("\n" + build_shape_census_sql() + "\n")
    inventory.append({
        "queryId": "Q-K00-01", "kind": "page_contract", "statements": 1, "linkedRules": [],
        "note": "v2 신규 · EXT-P0B-05 형상 전수 분류(v1 Q05 대체) · page_meta 에 형상별 카운트",
    })
    out_parts.append("\n" + build_structure_anomaly_sql() + "\n")
    inventory.append({
        "queryId": "Q-K00-02", "kind": "page_contract", "statements": 1, "linkedRules": [],
        "note": "v2 신규 · EXT-P0B-05 알려진 필드 구조 이상(JSON 타입 불일치)",
    })

    # ---------------- 44 규칙 쿼리 ----------------
    rewrites = {}
    for qid in PAGE_QUERY_IDS:
        stmts = extract_sql_statements(v1_by_id[qid])
        if len(stmts) != 1:
            raise SystemExit(f"{qid}: expected 1 statement, got {len(stmts)}")
        stmt_v1 = stmts[0]
        stmt_v2 = rebuild_page_query(qid, stmt_v1)
        rewrites[qid] = (stmt_v1, stmt_v2)

        # 헤더 주석 재구성
        header_lines = []
        for ln in v1_by_id[qid].splitlines():
            if ln.startswith("--"):
                header_lines.append(ln)
            else:
                break
        # 마지막 '-- ----' 구분선 제거
        while header_lines and re.match(r"^-- -{5,}", header_lines[-1].strip()):
            header_lines.pop()
        # v1 헤더의 'LIMIT 5000' 문구를 v2 계약 문구로 교체
        clean_header = []
        for ln in header_lines:
            ln = re.sub(r"\|\s*LIMIT\s+\d+\s*$", "| finding_cap+1 · truncated", ln)
            ln = ln.replace("|  PK keyset + gateIssues  |  ", "|  v2 공통 계약(page_meta LEFT JOIN)")
            ln = ln.replace("|  PK keyset + gateIssues  |", "|  v2 공통 계약(page_meta LEFT JOIN) |")
            ln = re.sub(r"LIMIT\s+\d+", "finding_cap+1", ln)
            clean_header.append(ln)
        clean_header.append("--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated")
        clean_header.append("-- ---------------------------------------------------------------------")
        out_parts.append("\n" + "\n".join(clean_header) + "\n" + stmt_v2.rstrip(";") + ";\n")
        inventory.append({
            "queryId": qid, "kind": "page_contract", "statements": 1,
            "linkedRules": sorted(set(rules_by_query.get(qid, []))),
            "note": "v2 공통 계약 재작성(규칙 술어 원문 보존)",
        })

    # ---------------- 4. 변경 감지·대조 ----------------
    out_parts.append("""
-- =====================================================================
-- 4. 시점 일관성 계약 — 변경 감지·모집단 대조 (EXT-P0B-04)
-- =====================================================================
-- 판정 규칙(실행기 classify_consistency):
--   - INCOMPLETE: 타임아웃·절단 미해소·단일공시 초과·META_MISMATCH·커서 이상·대조 불일치
--   - POINT_IN_TIME_UNVERIFIED: 변경 감지 마커 컬럼/값 미확보(has_marker 행 0 등)
--   - POINT_IN_TIME_RECONCILED: 변경 행 발견 → 재확인(recheck_ids) 완료, 재확인 후 추가 변경 0
--   - RESIDUAL_DRIFT: 재확인 후에도 변경 행 잔존(COMPLETE 금지)
--   - POINT_IN_TIME_COMPLETE: 위 어느 것도 아니고
--       (a) fixed_upper_id 고정·스캔 중 불변, (b) 모든 페이지 메타 완비(페이지별 시각·cursor),
--       (c) sum(scanned_count) == Q-RECON-01.scan_universe_rows,
--       (d) Q-CHANGE-01 finding_total == 0, (e) 형상 분류 합 == scanned 합, (f) findings 중복 0,
--       일 때만 선언한다. 하나라도 미확보면 COMPLETE 금지.
--   - 고정 상한 밖 신규 행(Q-RECON-02.post_upper_* > 0)은 스냅샷 경계 밖으로 기록만 하며,
--     스냅샷 자체의 POINT_IN_TIME_COMPLETE 를 막지 않는다(스냅샷 우주 = id <= fixed_upper_id).
-- ---------------------------------------------------------------------
""")
    out_parts.append("\n" + CHANGE_CHECK_SQL + "\n")
    inventory.append({"queryId": "Q-CHANGE-01", "kind": "change_check", "statements": 1, "linkedRules": [],
                      "note": "v2 신규 · EXT-P0B-04 변경 행 감지(extracted_updated_at 기준)"})
    out_parts.append("\n" + CHANGE_CHECK_FALLBACK_SQL + "\n")
    inventory.append({"queryId": "Q-CHANGE-01-FALLBACK", "kind": "change_check", "statements": 1,
                      "linkedRules": [], "note": "v2 신규 · 트리거 컬럼 부재 시 대체(extracted_at·created_at)"})
    out_parts.append("\n" + RECON_SUMMARY_SQL.replace("__KEYS__", q_array(KNOWN_KEYS)) + "\n")
    inventory.append({"queryId": "Q-RECON-01", "kind": "reconciliation", "statements": 1, "linkedRules": [],
                      "note": "v2 신규 · EXT-P0B-04/05 모집단·형상 대조"})
    out_parts.append("\n" + RECON_POST_UPPER_SQL + "\n")
    inventory.append({"queryId": "Q-RECON-02", "kind": "reconciliation", "statements": 1, "linkedRules": [],
                      "note": "v2 신규 · 고정 상한 밖 신규 행 기록"})
    out_parts.append("\n" + MISSING_ROWS_SQL + "\n")
    inventory.append({"queryId": "Q-RECON-04", "kind": "reconciliation", "statements": 1, "linkedRules": [],
                      "note": "v2 신규 · 빈 구간(누락) 확인(조건부)"})

    # ---------------- 5. 상세 조회(상한+1) ----------------
    out_parts.append("""
-- =====================================================================
-- 5. 상세·후보 한정 조회 (비페이지형 — :finding_cap + 1 절단 탐지 적용, EXT-P0B-03)
-- =====================================================================
""")
    for qid in DETAIL_CAPPED_IDS:
        stmts = extract_sql_statements(v1_by_id[qid])
        header_lines = []
        for ln in v1_by_id[qid].splitlines():
            if ln.startswith("--"):
                header_lines.append(ln)
            else:
                break
        while header_lines and re.match(r"^-- -{5,}", header_lines[-1].strip()):
            header_lines.pop()
        header_lines = [re.sub(r"LIMIT\s+\d+", "finding_cap+1", h) for h in header_lines]
        header_lines.append("--   [v2] 비페이지형 상한+1: finding_total/truncated 반환 — truncated=true 면 미완료(배치 분할)")
        header_lines.append("-- ---------------------------------------------------------------------")
        wrapped = [wrap_detail_statement(s) for s in stmts]
        out_parts.append("\n" + "\n".join(header_lines) + "\n" + ";\n\n".join(wrapped) + ";\n")
        inventory.append({"queryId": qid, "kind": "detail_capped", "statements": len(stmts),
                          "linkedRules": sorted(set(rules_by_query.get(qid, []))),
                          "note": "v2 상한+1 절단 탐지 래핑(본문 보존)"})

    # ---------------- 6. 정상 대조군 표본 ----------------
    out_parts.append("""
-- =====================================================================
-- 6. 정상 대조군 표본 (단건 · 의도된 :control_cap + 1 상한 — 페이지 루프 아님)
-- =====================================================================
""")
    x04_stmts = extract_sql_statements(v1_by_id["Q-X04"])
    if len(x04_stmts) != 1:
        raise SystemExit("Q-X04 expected 1 statement")
    out_parts.append(
        "-- Q-X04 | 정상 대조군 표본 NC-09 (gateIssues 없음·대표 서식·id 순 :control_cap) — 단건 표본\n"
        "--         ※ 무작위 아님 — id 순 대표 표본. 오탐률 측정의 기준.\n"
        "--         ※ v2: v1 의 page_start/page_end → :cursor_id/:fixed_upper_id, LIMIT → :control_cap + 1,\n"
        "--           truncated 반환. 페이지 루프(커서 계약) 대상이 아닌 의도된 유한 표본.\n"
        "-- ---------------------------------------------------------------------\n"
        + control_sample_sql(x04_stmts[0]) + "\n"
    )
    inventory.append({"queryId": "Q-X04", "kind": "control_sample_single_shot", "statements": 1,
                      "linkedRules": [], "note": "v2 단건 표본(:control_cap+1)"})

    # ---------------- 7. 안전 종료 ----------------
    out_parts.append("""
-- =====================================================================
-- 7. 안전 종료 (개별 트랜잭션마다)
-- =====================================================================
-- ROLLBACK;
--
-- [실행 후 보고 항목]
--   - 스캔 manifest: fixed_upper_id · started_at · ended_at · 페이지 수 · 스텝별 (cursor_before,
--     cursor_after, scanned_count, page_size, attempts, resplits, page_queried_at)
--   - Q04 실제 행수(17,401과의 차이) · Q-RECON-01 대조 결과 · Q-RECON-02 상한 밖 신규 행
--   - Q-CHANGE-01 변경 행 수·재확인 결과 · consistency verdict
--   - 쿼리별 호출 수·truncated/재분할·타임아웃·재시도 횟수
--   - 후보 finding 목록 파일 경로·sha256 (원문 body 미포함) · finding_key 중복 0
--   - 형상 분류(Q-K00-01) 합계 == scanned 합계 (비객체·SQL NULL 포함)
-- =====================================================================
-- END OF PLAN v2 (NOT EXECUTED)
""")

    v2_text = "\n".join(out_parts)
    OUT_SQL.write_text(v2_text, encoding="utf-8")

    # ---------------- 인벤토리 ----------------
    inv = {
        "schema": "d03-p1b-query-inventory-v2",
        "contractVersion": CONTRACT_VERSION,
        "generatedAt": "2026-12-28 KST",
        "sourceV1Sql": str(V1_SQL),
        "sourceV1SqlSha256": sha256_text(v1_sql),
        "outputSql": str(OUT_SQL),
        "outputSqlSha256": sha256_text(v2_text),
        "knownKeysCount": len(KNOWN_KEYS),
        "knownKeysSource": "product types.ts ExtractedDisclosure 최상위 키(109) + D-03 후보/레거시 키",
        "pageLoopQueryIds": ALL_PAGE_LOOP_IDS,
        "pageLoopQueryCount": len(ALL_PAGE_LOOP_IDS),
        "queries": inventory,
    }
    OUT_INV.write_text(json.dumps(inv, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # ---------------- 기준 정보 출력 ----------------
    print(f"wrote {OUT_SQL} ({len(v2_text.splitlines())} lines, sha256={inv['outputSqlSha256'][:16]}…)")
    print(f"wrote {OUT_INV} · queries={len(inventory)} · pageLoop={len(ALL_PAGE_LOOP_IDS)}")
    print("v1 sha256:", inv["sourceV1SqlSha256"])
    if PRODUCT_TYPES.exists():
        print("types.ts sha256:", sha256_text(PRODUCT_TYPES.read_text(encoding="utf-8")))


if __name__ == "__main__":
    main()
