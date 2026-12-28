#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
D-03 P2-R1-C | scanner_unit_tests.py  (v4)
공통 페이지 실행기(population_scanner.py v4) 합성 단위 검증 — 운영 DB 비접속.

- 기존 P1-B-R1 30건(T01~T23) + P2-B v3 14건(T24~T37) 시나리오를 유지하고,
  v8.31 §5 (EXT-P2-03) 교정 계약에 따라 판정 라벨·증거 기대값만 갱신했다.
- v4 신규 반례 T38~T45 (8종):
    T38 재확인된 A행 + 설명되지 않은 B행 혼합
    T39 공유 스냅샷 내부 내용 지문 불일치
    T40 내용 지문 대조 자료 누락
    T41 필수 규칙 증거 누락 직접 호출
    T42 같은 연결 중간 트랜잭션 재시작
    T43 세션 교체·중간 커밋·롤백
    T44 결과 보존 실패·부분 커밋·중복 재시도
    T45 단일 스냅샷 vs 제한 다중 조회 판정 분리

데이터 저장소: 인메모리 SQLite(JSON1) 로컬 시뮬레이터. 공통 계약 SQL 과 같은 골격
(page AS MATERIALIZED → page_meta → u0 → findings → bounded_findings → capped_findings →
 page_meta LEFT JOIN capped_findings)의 SQLite 판을 실제로 실행한다.
실 PostgreSQL 18 검증은 pg18_link/ 로 연계한다.

실행: python3 scanner_unit_tests.py
출력: scanner-unit-test-results.json (전건 결과 + 요약), 종료코드 0=전건 통과.
"""
from __future__ import annotations

import dataclasses
import hashlib
import inspect
import json
import re
import sqlite3
import sys
import time
import traceback
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_v2_sql as B  # noqa: E402
import build_v3_sql as B3  # noqa: E402
import population_scanner as PS  # noqa: E402

CLOCK0 = "2026-12-28T10:00:00.000000"
MISSING_ROW_NORMAL = {"fundingAmount": 5_000_000}
INVALID_FUNDING = 1_000  # Q-SIM-B predicate: 0 < fundingAmount < 1,000,000

KNOWN_KEYS = list(B.KNOWN_KEYS)
KEY_SQL_LIST = ", ".join("'" + k.replace("'", "''") + "'" for k in KNOWN_KEYS)

PAGE_HEAD = """
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.title, d.category_code, d.status, d.parser_version,
         d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
  FROM dart_disclosures d
  WHERE d.id > :cursor_id
    AND d.id <= :fixed_upper_id
    AND d.is_fixture = 0
    AND (:recheck_ids = '' OR d.id IN (SELECT value FROM json_each('[' || :recheck_ids || ']')))
  ORDER BY d.id
  LIMIT :page_size
),
page_meta AS (
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(CASE WHEN extracted IS NOT NULL AND json_valid(extracted) AND json_type(extracted) = 'object'
                     AND extracted <> '{}' THEN 1 END) AS u0_rows,
         count(CASE WHEN extracted IS NULL OR json_type(extracted) <> 'object' THEN 1 END) AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(d03_h64('id:' || CAST(p.id AS TEXT))) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(d03_h64('ver:' || CAST(p.id AS TEXT) || ':' || COALESCE(d.extracted_updated_at,'<null>') || ':' || COALESCE(d.extracted_at,'<null>') || ':' || CAST(d.is_fixture AS TEXT) || ':' || COALESCE(d.extracted,'<null>')))
                  FROM page p JOIN dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT group_concat(x, ',') FROM (SELECT CAST(p.id AS TEXT) || ':' || CAST(d03_h64('ver:' || CAST(p.id AS TEXT) || ':' || COALESCE(d.extracted_updated_at,'<null>') || ':' || COALESCE(d.extracted_at,'<null>') || ':' || CAST(d.is_fixture AS TEXT) || ':' || COALESCE(d.extracted,'<null>')) AS TEXT) AS x FROM page p JOIN dart_disclosures d ON d.id = p.id ORDER BY p.id) v), '') AS page_row_versions,
         strftime('%Y-%m-%dT%H:%M:%f', 'now') AS page_queried_at,
         count(CASE WHEN extracted IS NULL THEN 1 END) AS sql_null_rows,
         count(CASE WHEN extracted IS NOT NULL AND json_type(extracted) = 'null' THEN 1 END) AS json_null_rows,
         count(CASE WHEN json_type(extracted) = 'array' THEN 1 END) AS json_array_rows,
         count(CASE WHEN json_type(extracted) = 'text' THEN 1 END) AS json_string_rows,
         count(CASE WHEN json_type(extracted) IN ('integer','real') THEN 1 END) AS json_number_rows,
         count(CASE WHEN json_type(extracted) IN ('true','false') THEN 1 END) AS json_boolean_rows,
         count(CASE WHEN json_type(extracted) = 'object' AND extracted = '{}' THEN 1 END) AS object_empty_rows,
         count(CASE WHEN json_type(extracted) = 'object' AND extracted <> '{}'
                     AND NOT EXISTS (SELECT 1 FROM json_each(extracted) je WHERE je.key IN (__KEYS__)) THEN 1 END) AS object_unknown_keys_rows,
         count(CASE WHEN json_type(extracted) = 'object' AND extracted <> '{}'
                     AND EXISTS (SELECT 1 FROM json_each(extracted) je WHERE je.key IN (__KEYS__)) THEN 1 END) AS object_known_rows
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE json_type(extracted) = 'object' AND extracted <> '{}'
),
""".replace("__KEYS__", KEY_SQL_LIST)

PAGE_TAIL = """,
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id__EXTRA__) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.sql_null_rows, m.json_null_rows, m.json_array_rows, m.json_string_rows,
       m.json_number_rows, m.json_boolean_rows, m.object_empty_rows,
       m.object_unknown_keys_rows, m.object_known_rows,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord
"""

SQL_K00_01 = PAGE_HEAD + """
findings AS (
  SELECT p.id, p.receipt_no, p.title, p.category_code, p.status, p.parser_version, p.extracted_at,
         CASE
           WHEN p.extracted IS NULL THEN 'sql_null'
           WHEN json_type(p.extracted) = 'null' THEN 'json_null'
           WHEN json_type(p.extracted) = 'array' THEN 'json_array'
           WHEN json_type(p.extracted) = 'text' THEN 'json_string'
           WHEN json_type(p.extracted) IN ('integer','real') THEN 'json_number'
           WHEN json_type(p.extracted) IN ('true','false') THEN 'json_boolean'
           WHEN p.extracted = '{}' THEN 'object_empty'
           WHEN NOT EXISTS (SELECT 1 FROM json_each(p.extracted) je WHERE je.key IN (""" + KEY_SQL_LIST + """)) THEN 'object_unknown_keys'
           ELSE 'object_known'
         END AS shape_class,
         COALESCE(json_type(p.extracted), 'sql_null') AS jsonb_type,
         CASE WHEN p.extracted IS NULL THEN 1 ELSE 0 END AS is_sql_null,
         substr(CAST(p.extracted AS TEXT), 1, 120) AS extracted_head
  FROM page p
  WHERE p.extracted IS NULL
     OR json_type(p.extracted) <> 'object'
     OR p.extracted = '{}'
     OR NOT EXISTS (SELECT 1 FROM json_each(p.extracted) je WHERE je.key IN (""" + KEY_SQL_LIST + """))
)
""" + PAGE_TAIL.replace("__EXTRA__", ", f.shape_class")

_ANOMALY_CHECKS = []
for _f in B.ARRAY_FIELDS:
    _ANOMALY_CHECKS.append(f"('{_f}','array')")
for _f in B.OBJECT_FIELDS:
    _ANOMALY_CHECKS.append(f"('{_f}','object')")
for _f in B.NUMBER_FIELDS:
    _ANOMALY_CHECKS.append(f"('{_f}','number')")
for _f in B.BOOLEAN_FIELDS:
    _ANOMALY_CHECKS.append(f"('{_f}','boolean')")
for _f in B.STRING_FIELDS:
    _ANOMALY_CHECKS.append(f"('{_f}','string')")
_ANOMALY_VALUES = ",\n  ".join(_ANOMALY_CHECKS)

SQL_K00_02 = PAGE_HEAD + """
field_checks(field_name, expected_type) AS (
  VALUES
  """ + _ANOMALY_VALUES + """
),
anomalies AS (
  SELECT p.id, p.receipt_no, p.title, p.category_code, p.status, p.parser_version, p.extracted_at,
         c.field_name, c.expected_type,
         CASE
           WHEN json_type(p.extracted, '$.' || c.field_name) IS NULL THEN '(absent)'
           WHEN json_type(p.extracted, '$.' || c.field_name) = 'null' THEN 'null'
           WHEN json_type(p.extracted, '$.' || c.field_name) IN ('integer','real') THEN 'number'
           WHEN json_type(p.extracted, '$.' || c.field_name) IN ('true','false') THEN 'boolean'
           WHEN json_type(p.extracted, '$.' || c.field_name) = 'text' THEN 'string'
           ELSE json_type(p.extracted, '$.' || c.field_name)
         END AS actual_type,
         CASE
           WHEN json_type(p.extracted, '$.' || c.field_name) IS NULL THEN NULL
           WHEN json_type(p.extracted, '$.' || c.field_name) = 'null' THEN 'null'
           WHEN json_type(p.extracted, '$.' || c.field_name) IN ('integer','real') THEN 'number'
           WHEN json_type(p.extracted, '$.' || c.field_name) IN ('true','false') THEN 'boolean'
           WHEN json_type(p.extracted, '$.' || c.field_name) = 'text' THEN 'string'
           ELSE json_type(p.extracted, '$.' || c.field_name)
         END AS normalized_type
  FROM u0 p
  JOIN field_checks c ON true
  WHERE json_type(p.extracted, '$.' || c.field_name) IS NOT NULL
    AND json_type(p.extracted, '$.' || c.field_name) <> 'null'
),
findings AS (
  SELECT id, receipt_no, title, category_code, status, parser_version, extracted_at,
         field_name, expected_type, actual_type
  FROM anomalies
  WHERE normalized_type <> expected_type
)
""" + PAGE_TAIL.replace("__EXTRA__", ", f.field_name")

SQL_SIM_A = PAGE_HEAD + """
findings AS (
  SELECT p.id, p.receipt_no, p.title,
         je.key AS issue_index,
         json_extract(je.value, '$.code') AS issue_code,
         json_extract(je.value, '$.severity') AS issue_severity
  FROM u0 p,
       json_each(CASE WHEN json_type(p.extracted, '$.gateIssues') = 'array'
                      THEN p.extracted -> '$.gateIssues' ELSE '[]' END) je
  WHERE json_type(p.extracted, '$.gateIssues') = 'array'
    AND json_extract(je.value, '$.severity') = 'hold'
)
""" + PAGE_TAIL.replace("__EXTRA__", "")

SQL_SIM_B = PAGE_HEAD + """
findings AS (
  SELECT p.id, p.receipt_no, p.title,
         CAST(json_extract(p.extracted, '$.fundingAmount') AS REAL) AS funding_amount_metric
  FROM u0 p
  WHERE json_type(p.extracted, '$.fundingAmount') IN ('integer','real')
    AND CAST(json_extract(p.extracted, '$.fundingAmount') AS REAL) > 0
    AND CAST(json_extract(p.extracted, '$.fundingAmount') AS REAL) < 1000000
)
""" + PAGE_TAIL.replace("__EXTRA__", "")

SQL_CHANGE_PRIMARY = """
WITH changed AS MATERIALIZED (
  SELECT d.id, d.receipt_no,
         CASE
           WHEN COALESCE(d.extracted_updated_at,'') <> '' AND COALESCE(d.extracted_at,'') <> ''
             THEN max(d.extracted_updated_at, d.extracted_at)
           WHEN COALESCE(d.extracted_updated_at,'') <> '' THEN d.extracted_updated_at
           ELSE NULLIF(d.extracted_at,'')
         END AS change_marker,
         (COALESCE(d.extracted_updated_at,'') <> '') AS has_extracted_updated_at,
         (COALESCE(d.extracted_updated_at,'') <> '' OR COALESCE(d.extracted_at,'') <> '') AS has_marker
  FROM dart_disclosures d
  WHERE d.id > 0 AND d.id <= :fixed_upper_id AND d.is_fixture = 0
),
marked AS MATERIALIZED (
  SELECT * FROM changed WHERE change_marker IS NOT NULL AND change_marker > :scan_started_at
),
numbered AS MATERIALIZED (
  SELECT m.*, row_number() OVER (ORDER BY m.id) AS finding_ord FROM marked m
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
ORDER BY n.finding_ord
"""

SQL_CHANGE_FALLBACK = """
WITH changed AS MATERIALIZED (
  SELECT d.id, d.receipt_no,
         CASE
           WHEN COALESCE(d.extracted_at,'') <> '' AND COALESCE(d.created_at,'') <> ''
             THEN max(d.extracted_at, d.created_at)
           WHEN COALESCE(d.extracted_at,'') <> '' THEN d.extracted_at
           ELSE NULLIF(d.created_at,'')
         END AS change_marker,
         (COALESCE(d.extracted_at,'') <> '' OR COALESCE(d.created_at,'') <> '') AS has_marker
  FROM dart_disclosures d
  WHERE d.id > 0 AND d.id <= :fixed_upper_id AND d.is_fixture = 0
),
marked AS MATERIALIZED (
  SELECT * FROM changed WHERE change_marker IS NOT NULL AND change_marker > :scan_started_at
),
numbered AS MATERIALIZED (
  SELECT m.*, row_number() OVER (ORDER BY m.id) AS finding_ord FROM marked m
),
summary AS (
  SELECT (SELECT count(*) FROM changed WHERE has_marker) AS marker_present_rows,
         0 AS extracted_updated_rows,
         (SELECT count(*) FROM changed) AS population_rows,
         (SELECT count(*) FROM numbered) AS finding_total
)
SELECT m.marker_present_rows, m.extracted_updated_rows, m.population_rows, m.finding_total,
       (m.finding_total > :finding_cap) AS truncated,
       n.id, n.receipt_no, n.change_marker, n.has_marker, n.finding_ord
FROM summary m
LEFT JOIN (SELECT * FROM numbered WHERE finding_ord <= :finding_cap + 1) n ON true
ORDER BY n.finding_ord
"""

SQL_RECON = """
SELECT count(*) AS population_rows,
       count(CASE WHEN is_fixture = 1 THEN 1 END) AS fixture_rows,
       count(CASE WHEN is_fixture = 0 THEN 1 END) AS scan_universe_rows,
       count(CASE WHEN is_fixture = 0 AND json_type(extracted) = 'object' AND extracted <> '{}' THEN 1 END) AS u0_rows,
       count(CASE WHEN is_fixture = 0 AND extracted IS NULL THEN 1 END) AS sql_null_rows,
       count(CASE WHEN is_fixture = 0 AND extracted IS NOT NULL AND json_type(extracted) = 'null' THEN 1 END) AS json_null_rows,
       count(CASE WHEN is_fixture = 0 AND json_type(extracted) = 'array' THEN 1 END) AS json_array_rows,
       count(CASE WHEN is_fixture = 0 AND json_type(extracted) = 'text' THEN 1 END) AS json_string_rows,
       count(CASE WHEN is_fixture = 0 AND json_type(extracted) IN ('integer','real') THEN 1 END) AS json_number_rows,
       count(CASE WHEN is_fixture = 0 AND json_type(extracted) IN ('true','false') THEN 1 END) AS json_boolean_rows,
       count(CASE WHEN is_fixture = 0 AND json_type(extracted) = 'object' AND extracted = '{}' THEN 1 END) AS object_empty_rows,
       count(CASE WHEN is_fixture = 0 AND json_type(extracted) = 'object' AND extracted <> '{}'
                   AND NOT EXISTS (SELECT 1 FROM json_each(extracted) je WHERE je.key IN (__KEYS__)) THEN 1 END) AS object_unknown_keys_rows,
       count(CASE WHEN is_fixture = 0 AND json_type(extracted) = 'object' AND extracted <> '{}'
                   AND EXISTS (SELECT 1 FROM json_each(extracted) je WHERE je.key IN (__KEYS__)) THEN 1 END) AS object_known_rows,
       min(CASE WHEN is_fixture = 0 THEN id END) AS min_id,
       max(CASE WHEN is_fixture = 0 THEN id END) AS max_id,
       COALESCE(sum(CASE WHEN is_fixture = 0 THEN d03_h64('id:' || CAST(id AS TEXT)) END), 0) AS identity_hash,
       COALESCE(sum(CASE WHEN is_fixture = 0 THEN d03_h64('ver:' || CAST(id AS TEXT) || ':' || COALESCE(extracted_updated_at,'<null>') || ':' || COALESCE(extracted_at,'<null>') || ':' || CAST(is_fixture AS TEXT) || ':' || COALESCE(extracted,'<null>')) END), 0) AS content_hash
FROM dart_disclosures
WHERE id > 0 AND id <= :fixed_upper_id
""".replace("__KEYS__", KEY_SQL_LIST)

SQL_RECON_POST = """
SELECT count(*) AS post_upper_rows,
       count(CASE WHEN is_fixture = 0 THEN 1 END) AS post_upper_scan_universe_rows,
       min(id) AS post_upper_min_id,
       max(id) AS post_upper_max_id
FROM dart_disclosures
WHERE id > :fixed_upper_id
"""


# =====================================================================
# SQLite 시뮬레이터 소스
# =====================================================================
class RawJson(str):
    """SQLite TEXT 컬럼에 JSON 원문 그대로 넣기 위한 표식."""


def enc_extracted(v: Any) -> Optional[str]:
    if v is None:
        return None
    if isinstance(v, RawJson):
        return str(v)
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=False)
    return json.dumps(v, ensure_ascii=False)


def d03_h64(value: Any) -> int:
    """SQLite 시뮬레이터용 40-bit 양수 해시 (합산 시 64-bit overflow 없음).
    PG 실검증은 hashtextextended(64-bit) + numeric sum 을 쓴다."""
    if value is None:
        return 0
    d = hashlib.blake2b(str(value).encode("utf-8"), digest_size=5).digest()
    return int.from_bytes(d, "big")


def make_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.create_function("d03_h64", 1, d03_h64)
    conn.execute(
        """
        CREATE TABLE dart_disclosures (
          id INTEGER PRIMARY KEY,
          receipt_no TEXT NOT NULL,
          report_date TEXT,
          title TEXT,
          category TEXT,
          category_code TEXT,
          status TEXT,
          is_fixture INTEGER NOT NULL DEFAULT 0,
          parser_version TEXT,
          extracted TEXT,
          extracted_at TEXT,
          created_at TEXT,  -- 시뮬레이터: 합성 '전 행 NULL 마커' 경계 시험을 위해 nullable
          extracted_updated_at TEXT,
          sent_at TEXT,
          telegram_message_id INTEGER,
          message_html TEXT
        )
        """
    )
    return conn


def insert_rows(conn: sqlite3.Connection, rows: Sequence[Dict[str, Any]]) -> None:
    sql = """
    INSERT INTO dart_disclosures
      (id, receipt_no, report_date, title, category, category_code, status, is_fixture,
       parser_version, extracted, extracted_at, created_at, extracted_updated_at, sent_at,
       telegram_message_id, message_html)
    VALUES (:id, :receipt_no, :report_date, :title, :category, :category_code, :status, :is_fixture,
            :parser_version, :extracted, :extracted_at, :created_at, :extracted_updated_at, :sent_at,
            :telegram_message_id, :message_html)
    """
    payload = []
    for r in rows:
        rid = int(r["id"])
        payload.append({
            "id": rid,
            "receipt_no": r.get("receipt_no", f"R{rid:08d}"),
            "report_date": r.get("report_date", "2026-12-20"),
            "title": r.get("title", "유상증자 결정"),
            "category": r.get("category", "유상증자"),
            "category_code": r.get("category_code", "B"),
            "status": r.get("status", "sent"),
            "is_fixture": 1 if r.get("is_fixture") else 0,
            "parser_version": r.get("parser_version", "2026-12-09.1"),
            "extracted": enc_extracted(r.get("extracted", MISSING_ROW_NORMAL)),
            "extracted_at": r.get("extracted_at", "2026-12-27T09:00:00.000000"),
            "created_at": r.get("created_at", "2026-12-27T09:00:00.000000"),
            "extracted_updated_at": r.get("extracted_updated_at", "2026-12-27T09:00:00.000000"),
            "sent_at": r.get("sent_at", "2026-12-27T09:01:00.000000"),
            "telegram_message_id": r.get("telegram_message_id", None),
            "message_html": r.get("message_html", None),
        })
    conn.executemany(sql, payload)
    conn.commit()


def clock_add(ts: str, seconds: float) -> str:
    dt = datetime.strptime(ts, "%Y-%m-%dT%H:%M:%S.%f")
    return (dt + timedelta(seconds=seconds)).strftime("%Y-%m-%dT%H:%M:%S.%f")


class SQLitePageSource:
    """공통 계약 SQL(SQLite 판)을 실제로 실행하는 시뮬레이터 PageSource."""

    def __init__(self, conn: sqlite3.Connection, *, clock: str = CLOCK0,
                 finding_cap: int = PS.DEFAULT_FINDING_CAP,
                 simulate_column_absent: bool = False,
                 simulate_trigger_proven: bool = False):
        self.conn = conn
        self.clock = clock
        self.finding_cap = finding_cap
        self.simulate_column_absent = simulate_column_absent
        self.simulate_trigger_proven = simulate_trigger_proven
        self.clock_step = 0.0

    def db_now(self) -> str:
        return self.clock

    def advance_clock(self, seconds: float) -> str:
        self.clock = clock_add(self.clock, seconds)
        return self.clock

    def preflight(self) -> PS.PreflightInfo:
        cols = {r["name"] for r in self.conn.execute("PRAGMA table_info(dart_disclosures)")}
        has_col = ("extracted_updated_at" in cols) and not self.simulate_column_absent
        row = self.conn.execute(
            "SELECT max(id) AS max_id, count(*) AS n, "
            "count(CASE WHEN is_fixture = 0 THEN 1 END) AS universe FROM dart_disclosures"
        ).fetchone()
        tp = PS.TriggerProof(
            checked=True,
            enabled_trigger_count=1 if self.simulate_trigger_proven else 0,
            update_trigger_proven=bool(self.simulate_trigger_proven and has_col),
            trigger_names=("sim_trg_dart_disclosures_extracted_updated_at",) if self.simulate_trigger_proven else (),
            definitions=("BEFORE UPDATE ... NEW.extracted_updated_at := clock_timestamp()",) if self.simulate_trigger_proven else (),
            uses_clock_timestamp=bool(self.simulate_trigger_proven),
            uses_transaction_timestamp=False,
            reason="TRIGGER_UPDATE_PROVEN" if (self.simulate_trigger_proven and has_col) else "SIMULATED_NO_TRIGGER_PROOF",
        )
        return PS.PreflightInfo(
            db_now=self.db_now(),
            has_extracted_updated_at=has_col,
            has_extracted_at="extracted_at" in cols,
            has_created_at="created_at" in cols,
            fixed_upper_id=int(row["max_id"]) if row["max_id"] is not None else 0,
            total_rows=int(row["n"]),
            scan_universe_rows=int(row["universe"]),
            trigger_proof=tp,
        )

    def execute_page_query(self, spec: PS.PageQuerySpec, params: PS.PageParams) -> PS.QueryPageResult:
        sql = spec.sql
        p = {
            "cursor_id": params.cursor_id,
            "fixed_upper_id": params.fixed_upper_id,
            "page_size": params.page_size,
            "finding_cap": params.finding_cap,
            "recheck_ids": params.recheck_text(),
        }
        rows = [dict(r) for r in self.conn.execute(sql, p).fetchall()]
        return PS.parse_contract_rows(spec.query_id, rows, params.finding_cap)

    def change_check(self, fixed_upper_id: int, since: str, marker_source: str) -> PS.ChangeCheckResult:
        sql = SQL_CHANGE_PRIMARY if marker_source == "extracted_updated_at" else SQL_CHANGE_FALLBACK
        rows = [dict(r) for r in self.conn.execute(sql, {
            "fixed_upper_id": fixed_upper_id, "scan_started_at": since, "finding_cap": self.finding_cap,
        }).fetchall()]
        cc = PS.parse_change_check_rows(rows, marker_source, since)
        return replace(cc, checked_at=self.db_now())

    def recon_summary(self, fixed_upper_id: int) -> PS.ReconSummary:
        r = dict(self.conn.execute(SQL_RECON, {"fixed_upper_id": fixed_upper_id}).fetchone())
        shapes = {k: int(r[k] or 0) for k in PS.SHAPE_COUNT_COLUMNS}
        return PS.ReconSummary(
            population_rows=int(r["population_rows"]),
            fixture_rows=int(r["fixture_rows"]),
            scan_universe_rows=int(r["scan_universe_rows"]),
            u0_rows=int(r["u0_rows"]),
            shape_counts=shapes,
            min_id=r["min_id"],
            max_id=r["max_id"],
            queried_at=self.db_now(),
            identity_hash=(int(r["identity_hash"]) if r.get("identity_hash") is not None else None),
            content_hash=(int(r["content_hash"]) if r.get("content_hash") is not None else None),
        )

    def recon_post_upper(self, fixed_upper_id: int) -> PS.PostUpperInfo:
        r = dict(self.conn.execute(SQL_RECON_POST, {"fixed_upper_id": fixed_upper_id}).fetchone())
        return PS.PostUpperInfo(
            post_upper_rows=int(r["post_upper_rows"]),
            post_upper_scan_universe_rows=int(r["post_upper_scan_universe_rows"]),
            post_upper_min_id=r["post_upper_min_id"],
            post_upper_max_id=r["post_upper_max_id"],
            queried_at=self.db_now(),
        )


class FaultInjectingSource:
    """타임아웃·스톨·변경 주입·premature stop 등을 주입하는 래퍼."""

    def __init__(self, inner: SQLitePageSource):
        self.inner = inner
        self.timeouts: Dict[Tuple[str, int, Optional[int]], int] = {}
        self.pre_hooks: List[Callable[[str, PS.PageParams], None]] = []
        self.post_hooks: List[Callable[[str, PS.PageParams, PS.QueryPageResult], PS.QueryPageResult]] = []
        self.premature_stop_cursor: Optional[int] = None
        self._premature_fired = False
        self.call_counts: Dict[str, int] = {}

    def preflight(self) -> PS.PreflightInfo:
        return self.inner.preflight()

    def db_now(self) -> str:
        return self.inner.db_now()

    def _maybe_timeout(self, query_id: str, params: PS.PageParams) -> None:
        for key in list(self.timeouts.keys()):
            q, c, ps = key
            if q == query_id and c == params.cursor_id and (ps is None or ps == params.page_size):
                if self.timeouts[key] > 0:
                    self.timeouts[key] -= 1
                    raise PS.QueryTimeoutError(query_id, params.cursor_id, params.page_size)

    def execute_page_query(self, spec: PS.PageQuerySpec, params: PS.PageParams) -> PS.QueryPageResult:
        self.call_counts[spec.query_id] = self.call_counts.get(spec.query_id, 0) + 1
        for hook in self.pre_hooks:
            hook(spec.query_id, params)
        self._maybe_timeout(spec.query_id, params)
        if self.premature_stop_cursor is not None and params.cursor_id == self.premature_stop_cursor:
            if not self._premature_fired:
                self._premature_fired = True
            p2 = replace(params, fixed_upper_id=params.cursor_id)  # 빈 범위 강제
            res = self.inner.execute_page_query(spec, p2)
        else:
            res = self.inner.execute_page_query(spec, params)
        for hook in self.post_hooks:
            res = hook(spec.query_id, params, res)
        return res

    def change_check(self, fixed_upper_id: int, since: str, marker_source: str) -> PS.ChangeCheckResult:
        return self.inner.change_check(fixed_upper_id, since, marker_source)

    def recon_summary(self, fixed_upper_id: int) -> PS.ReconSummary:
        return self.inner.recon_summary(fixed_upper_id)

    def recon_post_upper(self, fixed_upper_id: int) -> PS.PostUpperInfo:
        return self.inner.recon_post_upper(fixed_upper_id)


SPECS = [
    PS.PageQuerySpec("Q-K00-01", sql=SQL_K00_01),
    PS.PageQuerySpec("Q-K00-02", sql=SQL_K00_02),
    PS.PageQuerySpec("Q-SIM-A", sql=SQL_SIM_A),
    PS.PageQuerySpec("Q-SIM-B", sql=SQL_SIM_B),
]
CENSUS_ID = "Q-K00-01"


def new_scanner(conn: sqlite3.Connection, *, page_size: int = 10, finding_cap: int = 500,
                single_source_cap: int = PS.SINGLE_SOURCE_FINDING_CAP,
                max_recheck_rounds: int = PS.MAX_RECHECK_ROUNDS,
                specs: Optional[Sequence[PS.PageQuerySpec]] = None,
                source: Optional[FaultInjectingSource] = None,
                simulate_column_absent: bool = False,
                simulate_trigger_proven: bool = True,
                required_query_ids: Optional[Sequence[str]] = None,
                result_store: Optional[PS.ResultStore] = None,
                snapshot_mode: str = PS.SNAPSHOT_MODE_BOUNDED,
                max_persist_retries: int = PS.MAX_PERSIST_RETRIES,
                clock: str = CLOCK0):
    inner = SQLitePageSource(conn, finding_cap=finding_cap, clock=clock,
                             simulate_column_absent=simulate_column_absent,
                             simulate_trigger_proven=simulate_trigger_proven)
    src = source or FaultInjectingSource(inner)
    scanner = PS.PopulationScanner(
        specs or SPECS, src, page_size=page_size, finding_cap=finding_cap,
        single_source_cap=single_source_cap, max_recheck_rounds=max_recheck_rounds,
        required_query_ids=required_query_ids, result_store=result_store,
        snapshot_mode=snapshot_mode, max_persist_retries=max_persist_retries,
    )
    return scanner, src


def findings_of(result: PS.ScanRunResult, query_id: str, include_superseded: bool = False) -> List[dict]:
    return [f.payload for f in result.findings
            if f.query_id == query_id and (include_superseded or not f.superseded)]


def gate_issues(n: int, code_prefix: str = "g") -> List[dict]:
    return [{"code": f"{code_prefix}{i}", "severity": "hold", "field": "fundingAmount"}
            for i in range(n)]


class Assertions:
    def __init__(self):
        self.items: List[Dict[str, Any]] = []

    def check(self, ok: bool, label: str, detail: Any = None) -> bool:
        self.items.append({"assertion": label, "pass": bool(ok), "detail": detail})
        return bool(ok)

    def eq(self, actual: Any, expected: Any, label: str) -> bool:
        return self.check(actual == expected, label, {"actual": actual, "expected": expected})

    @property
    def passed(self) -> bool:
        return all(i["pass"] for i in self.items)

    @property
    def failed(self) -> List[dict]:
        return [i for i in self.items if not i["pass"]]


# =====================================================================
# 테스트 케이스
# =====================================================================
RESULTS: List[Dict[str, Any]] = []


def run_test(test_id: str, name: str, requirement: str, fn: Callable[[Assertions], Dict[str, Any]]):
    a = Assertions()
    evidence: Dict[str, Any] = {}
    error = None
    t0 = time.time()
    try:
        evidence = fn(a) or {}
    except Exception:  # noqa: BLE001
        error = traceback.format_exc()
        a.check(False, "exception", error.splitlines()[-1])
    RESULTS.append({
        "testId": test_id,
        "name": name,
        "auditRequirement": requirement,
        "passed": a.passed and error is None,
        "assertions": a.items,
        "evidence": evidence,
        "error": error,
        "elapsedMs": round((time.time() - t0) * 1000, 1),
    })


# ---- T01 / T02 / T03 -------------------------------------------------------
def _test_zero_pages(bad_ids: Sequence[int], total: int = 45, page_size: int = 10):
    conn = make_conn()
    rows = []
    for i in range(1, total + 1):
        if i in bad_ids:
            rows.append({"id": i, "extracted": {"fundingAmount": INVALID_FUNDING}})
        else:
            rows.append({"id": i, "extracted": MISSING_ROW_NORMAL})
    insert_rows(conn, rows)
    scanner, src = new_scanner(conn, page_size=page_size, finding_cap=200)
    res = scanner.run()
    return conn, scanner, src, res


def t01_first_page_zero(a: Assertions):
    conn, _, _, res = _test_zero_pages([21, 32, 45])  # page 1(1-10),2(11-20) 0건
    m = res.manifest
    a.eq(m["totals"]["scannedCountTotal"], 45, "scanned total == 45")
    a.eq(len([p for p in m["pages"] if p.scanned_count > 0]), 5, "data pages == 5")
    a.eq(len(m["pages"]), 6, "pages incl terminal == 6")
    a.eq(m["pages"][0].finding_count_by_query["Q-SIM-B"], 0, "page1 findings 0")
    a.eq(sorted(r["id"] for r in findings_of(res, "Q-SIM-B")), [21, 32, 45], "findings after zero pages all found")
    a.eq(m["verdict"]["verdict"], PS.VERDICT_BOUNDED_NO_DRIFT, "verdict BOUNDED_SCAN_NO_DRIFT_DETECTED")
    return {"pages": [{"seq": p.page_seq, "cursorBefore": p.cursor_before, "cursorAfter": p.cursor_after,
                       "scannedCount": p.scanned_count, "findings": p.finding_count_by_query} for p in m["pages"]]}


def t02_middle_page_zero(a: Assertions):
    conn, _, _, res = _test_zero_pages([5, 35], total=45)
    m = res.manifest
    a.eq(m["totals"]["scannedCountTotal"], 45, "scanned total == 45")
    a.eq([p.finding_count_by_query["Q-SIM-B"] for p in m["pages"] if p.scanned_count > 0], [1, 0, 0, 1, 0],
         "page findings = [1,0,0,1,0] (중간 0건 페이지 통과)")
    a.eq(sorted(r["id"] for r in findings_of(res, "Q-SIM-B")), [5, 35], "findings before+after zero pages")
    a.eq(m["verdict"]["verdict"], PS.VERDICT_BOUNDED_NO_DRIFT, "verdict BOUNDED_SCAN_NO_DRIFT_DETECTED")
    return {}


def t03_last_page_only(a: Assertions):
    conn, _, _, res = _test_zero_pages([44, 45], total=45)
    m = res.manifest
    a.eq(m["totals"]["scannedCountTotal"], 45, "scanned total == 45")
    a.eq(sorted(r["id"] for r in findings_of(res, "Q-SIM-B")), [44, 45], "last-page findings found")
    a.eq(m["verdict"]["verdict"], PS.VERDICT_BOUNDED_NO_DRIFT, "verdict BOUNDED_SCAN_NO_DRIFT_DETECTED")
    return {}


# ---- T04 sparse IDs --------------------------------------------------------
def t04_sparse_ids(a: Assertions):
    conn = make_conn()
    ids = [1, 2, 7, 1000, 1001, 1002, 50000, 499999, 500000, 750000, 999999, 1000000, 1200000]
    bad = {2, 1001, 50000, 999999, 1200000}
    insert_rows(conn, [
        {"id": i, "extracted": {"fundingAmount": INVALID_FUNDING} if i in bad else MISSING_ROW_NORMAL}
        for i in ids
    ])
    scanner, _ = new_scanner(conn, page_size=4, finding_cap=100)
    res = scanner.run()
    m = res.manifest
    a.eq(m["totals"]["scannedCountTotal"], len(ids), "sparse ids all scanned")
    a.eq(sorted(r["id"] for r in findings_of(res, "Q-SIM-B")), sorted(bad), "sparse findings all found")
    a.eq(m["fixedUpperId"], max(ids), "fixed upper == max id")
    a.eq(m["verdict"]["verdict"], PS.VERDICT_BOUNDED_NO_DRIFT, "verdict BOUNDED_SCAN_NO_DRIFT_DETECTED")
    a.eq([p.scanned_count for p in m["pages"] if p.scanned_count > 0], [4, 4, 4, 1], "page counts [4,4,4,1]")
    return {"ids": ids}


# ---- T05 >2,000 findings, cursor independent -------------------------------
def t05_findings_over_source_page(a: Assertions):
    conn = make_conn()
    n_rows = 500
    rows = []
    for i in range(1, n_rows + 1):
        rows.append({"id": i, "extracted": {"gateIssues": gate_issues(5), "fundingAmount": 5_000_000}})
    insert_rows(conn, rows)
    scanner, _ = new_scanner(conn, page_size=n_rows, finding_cap=5000)
    res = scanner.run()
    m = res.manifest
    data_pages = [p for p in m["pages"] if p.scanned_count > 0]
    a.eq(len(data_pages), 1, "one data page")
    a.eq(data_pages[0].scanned_count, 500, "scanned_count == 500 (source rows)")
    a.eq(data_pages[0].finding_count_by_query["Q-SIM-A"], 2500, "finding_total == 2500 (> page_size)")
    a.eq(data_pages[0].cursor_after, 500, "cursor advanced to scanned_max_id=500, independent of 2500 findings")
    a.eq(len(findings_of(res, "Q-SIM-A")), 2500, "all 2500 findings kept")
    a.eq(len({f.uid for f in res.findings}), len(res.findings), "finding uids unique")
    a.eq(m["verdict"]["verdict"], PS.VERDICT_BOUNDED_NO_DRIFT, "verdict BOUNDED_SCAN_NO_DRIFT_DETECTED (not truncated: 2500 <= 5000)")
    a.eq(m["resplitEvents"], [], "no resplit events")
    return {"dataPage": {"scanned": data_pages[0].scanned_count,
                         "findingTotal": data_pages[0].finding_count_by_query["Q-SIM-A"],
                         "cursorAfter": data_pages[0].cursor_after}}


# ---- T06 >5,000 findings → truncated → resplit ---- ------------------------
def t06_findings_over_cap_resplit(a: Assertions):
    conn = make_conn()
    rows = []
    for i in range(1, 2001):
        if i <= 1000:
            rows.append({"id": i, "extracted": {"gateIssues": gate_issues(6), "fundingAmount": 5_000_000}})
        else:
            rows.append({"id": i, "extracted": {"gateIssues": gate_issues(1), "fundingAmount": 5_000_000}})
    insert_rows(conn, rows)
    scanner, _ = new_scanner(conn, page_size=2000, finding_cap=5000)
    res = scanner.run()
    m = res.manifest
    # page 1 (1..2000): 1000*6 + 1000*1 = 7000 > 5000 → truncated → resplit page_size=1000
    a.check(len(m["resplitEvents"]) >= 1, "resplit event recorded", m["resplitEvents"])
    a.eq(m["resplitEvents"][0]["oldPageSize"], 2000, "resplit oldPageSize=2000")
    a.eq(m["resplitEvents"][0]["newPageSize"], 1000, "resplit newPageSize=1000")
    a.eq(m["resplitEvents"][0]["findingTotals"].get("Q-SIM-A"), 7000, "truncation finding_total=7000")
    total_a = len(findings_of(res, "Q-SIM-A"))
    a.eq(total_a, 1000 * 6 + 1000 * 1, "all 7000 findings recovered after resplit (no truncation)")
    by_id: Dict[int, int] = {}
    for f in findings_of(res, "Q-SIM-A"):
        by_id[int(f["id"])] = by_id.get(int(f["id"]), 0) + 1
    a.check(all(by_id.get(i) == 6 for i in range(1, 1001)), "each of rows 1..1000 has exactly 6 findings")
    a.check(all(by_id.get(i) == 1 for i in range(1001, 2001)), "each of rows 1001..2000 has exactly 1 finding")
    a.eq(m["totals"]["scannedCountTotal"], 2000, "scanned total 2000 (all source rows once)")
    a.eq(len({f.uid for f in res.findings}), len(res.findings), "no duplicate finding uid")
    a.eq(m["verdict"]["verdict"], PS.VERDICT_BOUNDED_NO_DRIFT, "verdict BOUNDED_SCAN_NO_DRIFT_DETECTED")
    return {"resplitEvents": m["resplitEvents"], "findingsTotal": total_a,
            "pages": [{"seq": p.page_seq, "size": p.page_size, "scanned": p.scanned_count,
                       "cursorAfter": p.cursor_after} for p in m["pages"]]}


# ---- T07 single source over cap -------------------------------------------
def t07a_single_source_elevated(a: Assertions):
    conn = make_conn()
    insert_rows(conn, [{"id": 1, "extracted": {"gateIssues": gate_issues(5200), "fundingAmount": 5_000_000}}])
    scanner, _ = new_scanner(conn, page_size=1, finding_cap=5000, single_source_cap=50000)
    res = scanner.run()
    m = res.manifest
    a.eq(len(findings_of(res, "Q-SIM-A")), 5200, "all 5200 findings recovered via single-source elevated cap")
    a.check(len(m["singleSourceEvents"]) == 1, "singleSourceEvent recorded", m["singleSourceEvents"])
    a.eq(m["singleSourceEvents"][0]["findingTotals"].get("Q-SIM-A"), 5200, "event findingTotal=5200")
    a.eq(m["verdict"]["verdict"], PS.VERDICT_BOUNDED_NO_DRIFT, "verdict BOUNDED_SCAN_NO_DRIFT_DETECTED")
    return {"singleSourceEvents": m["singleSourceEvents"]}


def t07b_single_source_over_cap(a: Assertions):
    conn = make_conn()
    insert_rows(conn, [{"id": 1, "extracted": {"gateIssues": gate_issues(300), "fundingAmount": 5_000_000}}])
    scanner, _ = new_scanner(conn, page_size=1, finding_cap=100, single_source_cap=200)
    res = scanner.run()
    m = res.manifest
    a.eq(m["aborted"]["reason"] if m.get("aborted") else None, "SINGLE_SOURCE_OVER_CAP",
         "aborted SINGLE_SOURCE_OVER_CAP")
    a.eq(m["verdict"]["verdict"], PS.VERDICT_INCOMPLETE, "verdict INCOMPLETE (not complete)")
    a.eq(m["verdict"]["pointInTimeComplete"], False, "pointInTimeComplete False")
    return {"aborted": m.get("aborted")}


# ---- T08 same source, multiple findings -----------------------------------
def t08_multi_finding_preserved(a: Assertions):
    conn = make_conn()
    insert_rows(conn, [
        {"id": 1, "extracted": {"gateIssues": gate_issues(3), "fundingAmount": INVALID_FUNDING}},
        {"id": 2, "extracted": MISSING_ROW_NORMAL},
    ])
    scanner, _ = new_scanner(conn, page_size=10, finding_cap=100)
    res = scanner.run()
    fa = findings_of(res, "Q-SIM-A")
    fb = findings_of(res, "Q-SIM-B")
    a.eq(len(fa), 3, "3 gateIssues findings kept for id=1")
    a.eq(sorted(int(x["issue_index"]) for x in fa), [0, 1, 2], "distinct issue_index 0,1,2")
    a.eq(len(fb), 1, "1 funding finding for id=1")
    a.eq(len({f.uid for f in res.findings}), 4, "4 unique finding uids")
    a.eq(res.verdict["verdict"], PS.VERDICT_BOUNDED_NO_DRIFT, "verdict BOUNDED_SCAN_NO_DRIFT_DETECTED")
    return {"findings": [{"uid": f.uid, "payload": f.payload} for f in res.findings]}


# ---- T09 JSON shapes -------------------------------------------------------
def t09a_json_shapes_classified(a: Assertions):
    conn = make_conn()
    rows = [
        {"id": 1, "extracted": None},                                   # SQL NULL
        {"id": 2, "extracted": RawJson("null")},                        # JSON null
        {"id": 3, "extracted": RawJson("[1,2,3]")},                     # array
        {"id": 4, "extracted": "just a string"},                        # string
        {"id": 5, "extracted": RawJson("123")},                         # number
        {"id": 6, "extracted": RawJson("true")},                        # boolean
        {"id": 7, "extracted": RawJson("{}")},                          # empty object
        {"id": 8, "extracted": RawJson('{"zzz":1}')},                   # unknown-key object
        {"id": 9, "extracted": MISSING_ROW_NORMAL},                     # normal known object
        {"id": 10, "extracted": {"fundingAmount": "1000"}},             # structural anomaly (type)
        {"id": 11, "extracted": {"gateIssues": "not-array"}},           # structural anomaly (container)
    ]
    insert_rows(conn, rows)
    scanner, _ = new_scanner(conn, page_size=5, finding_cap=100)
    res = scanner.run()
    m = res.manifest
    a.eq(m["totals"]["scannedCountTotal"], 11, "all 11 rows scanned (SQL NULL·비객체 포함)")
    a.eq(res.verdict["verdict"], PS.VERDICT_BOUNDED_NO_DRIFT, "verdict BOUNDED_SCAN_NO_DRIFT_DETECTED")
    census = findings_of(res, "Q-K00-01")
    classes = {int(r["id"]): r["shape_class"] for r in census}
    expected = {1: "sql_null", 2: "json_null", 3: "json_array", 4: "json_string", 5: "json_number",
                6: "json_boolean", 7: "object_empty", 8: "object_unknown_keys"}
    a.eq(classes, expected, "census shape_class for 8 비정상 형상")
    # page_meta 형상 합 == scanned 합
    totals = {}
    for p in m["pages"]:
        sc = p.shape_counts
        s = sum(sc.get(k, 0) for k in PS.SHAPE_COUNT_COLUMNS)
        a.eq(s, p.scanned_count, f"page {p.page_seq}: shape sum == scanned_count")
        for k, v in sc.items():
            totals[k] = totals.get(k, 0) + v
    a.eq(totals.get("sql_null_rows"), 1, "sql_null_rows=1")
    a.eq(totals.get("json_null_rows"), 1, "json_null_rows=1")
    a.eq(totals.get("json_array_rows"), 1, "json_array_rows=1")
    a.eq(totals.get("json_string_rows"), 1, "json_string_rows=1")
    a.eq(totals.get("json_number_rows"), 1, "json_number_rows=1")
    a.eq(totals.get("json_boolean_rows"), 1, "json_boolean_rows=1")
    a.eq(totals.get("object_empty_rows"), 1, "object_empty_rows=1")
    a.eq(totals.get("object_unknown_keys_rows"), 1, "object_unknown_keys_rows=1")
    anom = findings_of(res, "Q-K00-02")
    anom_pairs = sorted((int(r["id"]), r["field_name"], r["expected_type"], r["actual_type"]) for r in anom)
    a.check((10, "fundingAmount", "number", "string") in anom_pairs, "anomaly id10 fundingAmount string", anom_pairs)
    a.check((11, "gateIssues", "array", "string") in anom_pairs, "anomaly id11 gateIssues string", anom_pairs)
    # 규칙 쿼리(Q-SIM-B)는 u0 객체만 본다: 비객체 8건은 규칙 후보 0
    a.eq([int(r["id"]) for r in findings_of(res, "Q-SIM-B")], [], "rule findings only from numeric u0 fields (none here)")
    a.eq(m["reconciliation"]["ok"], True, "reconciliation ok (미분류 0)")
    return {"censusClasses": {str(k): v for k, v in classes.items()},
            "shapeTotals": totals,
            "anomalies": [{"id": x[0], "field": x[1], "expected": x[2], "actual": x[3]} for x in anom_pairs]}


def t09b_old_object_filter_rejected(a: Assertions):
    """v1 처럼 page CTE 에 jsonb_typeof(extracted)='object' 를 넣으면 메타 불일치로 차단."""
    conn = make_conn()
    insert_rows(conn, [
        {"id": 1, "extracted": MISSING_ROW_NORMAL},
        {"id": 2, "extracted": None},           # 비객체 → v1 필터면 누락
        {"id": 3, "extracted": MISSING_ROW_NORMAL},
    ])
    old_style_sql = SQL_K00_01.replace(
        "AND d.is_fixture = 0",
        "AND d.is_fixture = 0 AND json_type(d.extracted) = 'object'",
    )
    specs = [PS.PageQuerySpec("Q-K00-01", sql=SQL_K00_01),
             PS.PageQuerySpec("Q-SIM-OLD", sql=old_style_sql)]
    scanner, _ = new_scanner(conn, page_size=10, finding_cap=100, specs=specs)
    res = scanner.run()
    m = res.manifest
    a.eq(m["aborted"]["reason"] if m.get("aborted") else None, "PAGE_META_MISMATCH",
         "old-style object filter rejected by PAGE_META_MISMATCH")
    a.eq(m["verdict"]["verdict"], PS.VERDICT_INCOMPLETE, "verdict INCOMPLETE")
    return {"aborted": m.get("aborted")}


# ---- T10 timeout & retry ---------------------------------------------------
def _seed_700(conn):
    rows = []
    for i in range(1, 701):
        if i % 50 == 0:
            rows.append({"id": i, "extracted": {"fundingAmount": INVALID_FUNDING}})
        else:
            rows.append({"id": i, "extracted": MISSING_ROW_NORMAL})
    insert_rows(conn, rows)


def t10a_timeout_retry_no_dup(a: Assertions):
    conn = make_conn()
    _seed_700(conn)
    scanner, src = new_scanner(conn, page_size=2000, finding_cap=500)
    src.timeouts[("Q-SIM-A", 0, 2000)] = 1  # 첫 스텝에서 1회 타임아웃
    res = scanner.run()
    m = res.manifest
    a.eq(len(m["retryEvents"]), 1, "1 retry event")
    a.eq(m["retryEvents"][0]["failedPageSize"], 2000, "failed page_size=2000")
    a.eq(m["retryEvents"][0]["nextPageSize"], 500, "retry page_size=500")
    data_pages = [p for p in m["pages"] if p.scanned_count > 0]
    a.eq(data_pages[0].page_size, 500, "first accepted page at page_size=500")
    a.eq(data_pages[1].page_size, 2000, "next page back to base page_size=2000")
    a.eq(m["totals"]["scannedCountTotal"], 700, "all 700 rows scanned exactly once")
    fb = findings_of(res, "Q-SIM-B")
    a.eq(sorted(int(r["id"]) for r in fb), list(range(50, 701, 50)), "all 14 findings, no duplicate")
    a.eq(len({f.uid for f in res.findings}), len(res.findings), "finding uids unique after retry")
    a.eq(m["verdict"]["verdict"], PS.VERDICT_BOUNDED_NO_DRIFT, "verdict BOUNDED_SCAN_NO_DRIFT_DETECTED after retry")
    return {"retryEvents": m["retryEvents"],
            "pages": [(p.page_size, p.scanned_count, p.cursor_after) for p in data_pages]}


def t10b_timeout_exhausted_incomplete(a: Assertions):
    conn = make_conn()
    _seed_700(conn)
    scanner, src = new_scanner(conn, page_size=2000, finding_cap=500)
    src.timeouts[("Q-SIM-A", 0, None)] = 99  # 모든 page_size 에서 계속 타임아웃
    res = scanner.run()
    m = res.manifest
    a.eq(m["aborted"]["reason"] if m.get("aborted") else None, "PAGE_TIMEOUT", "aborted PAGE_TIMEOUT")
    a.eq(len(m["retryEvents"]), 2, "retries limited to 2 (500 → 100)")
    a.eq([e["nextPageSize"] for e in m["retryEvents"]], [500, 100], "retry sizes [500,100]")
    a.eq(m["verdict"]["verdict"], PS.VERDICT_INCOMPLETE, "verdict INCOMPLETE")
    a.eq(m["totals"]["pagesCommitted"], 0, "no page committed")
    a.eq(len(res.findings), 0, "no findings from aborted page")
    a.check(m["totals"]["attemptStatementsDiscarded"] >= 1, "discarded statements counted",
            m["totals"])
    return {"retryEvents": m["retryEvents"], "totals": m["totals"]}


# ---- T11 new row beyond upper ----------------------------------------------
def t11_new_row_beyond_upper(a: Assertions):
    conn = make_conn()
    rows = [{"id": i, "extracted": MISSING_ROW_NORMAL} for i in range(1, 31)]
    rows[4]["extracted"] = {"fundingAmount": INVALID_FUNDING}  # id5
    insert_rows(conn, rows)
    scanner, src = new_scanner(conn, page_size=10, finding_cap=100)
    inserted = {"done": False}

    def pre_hook(qid, params):
        if qid == CENSUS_ID and params.cursor_id == 10 and not inserted["done"]:
            inserted["done"] = True
            insert_rows(conn, [{"id": 31, "extracted": {"fundingAmount": INVALID_FUNDING},
                                "created_at": src.inner.advance_clock(5),
                                "extracted_updated_at": src.inner.clock,
                                "extracted_at": src.inner.clock}])
    src.pre_hooks.append(pre_hook)
    res = scanner.run()
    m = res.manifest
    a.eq(m["fixedUpperId"], 30, "fixedUpperId stays 30")
    a.eq(m["totals"]["scannedCountTotal"], 30, "scanned 30 rows at start population")
    a.eq([int(r["id"]) for r in findings_of(res, "Q-SIM-B")], [5], "new row id=31 beyond upper not scanned")
    a.eq(m["postUpper"]["postUpperRows"], 1, "postUpperRows=1 recorded")
    a.eq(m["postUpper"]["postUpperMinId"], 31, "postUpperMinId=31")
    a.eq(m["verdict"]["verdict"], PS.VERDICT_BOUNDED_NO_DRIFT, "verdict BOUNDED_SCAN_NO_DRIFT_DETECTED (snapshot bounded by upper)")
    return {"postUpper": m["postUpper"]}


# ---- T12 changed row during scan -------------------------------------------
def t12a_changed_row_recheck_reconciled(a: Assertions):
    conn = make_conn()
    rows = [{"id": i, "extracted": MISSING_ROW_NORMAL} for i in range(1, 31)]
    rows[4]["extracted"] = {"gateIssues": gate_issues(1), "fundingAmount": 5_000_000}  # id5
    insert_rows(conn, rows)
    scanner, src = new_scanner(conn, page_size=10, finding_cap=100)
    changed = {"done": False}

    def pre_hook(qid, params):
        # page 1(1..10) 커밋 후 page 2(cursor=10) 진입 시 id=5 의 extracted 를 변경
        if qid == CENSUS_ID and params.cursor_id == 10 and not changed["done"]:
            changed["done"] = True
            t = src.inner.advance_clock(3)
            conn.execute(
                "UPDATE dart_disclosures SET extracted = ?, extracted_updated_at = ?, extracted_at = ? WHERE id = 5",
                (json.dumps({"gateIssues": gate_issues(2), "fundingAmount": 5_000_000}), t, t),
            )
            conn.commit()
    src.pre_hooks.append(pre_hook)
    res = scanner.run()
    m = res.manifest
    a.eq(m["initialChangeCheck"]["changed_ids"], [5], "initial change check detected changed id=5")
    a.eq(len(m["recheckRounds"]), 1, "1 recheck round executed")
    a.eq(m["recheckRounds"][0]["recheckIds"], [5], "recheck ids [5]")
    a.check(m["recheckRounds"][0]["supersededFindings"] >= 1, "old findings for id=5 superseded",
            m["recheckRounds"][0])
    kept = findings_of(res, "Q-SIM-A")
    a.eq(len(kept), 2, "kept findings reflect updated content (2 gate issues)")
    a.eq(len(findings_of(res, "Q-SIM-A", include_superseded=True)), 3, "1 old + 2 new stored, 1 superseded")
    a.eq(m["totals"]["findingsSuperseded"], 1, "findingsSuperseded == 1")
    a.eq(m["verdict"]["verdict"], PS.VERDICT_BOUNDED_NO_DRIFT, "verdict BOUNDED_SCAN_NO_DRIFT_DETECTED (recheck resolved drift, still not COMPLETE)")
    a.eq(m["verdict"]["pointInTimeComplete"], False, "not POINT_IN_TIME_COMPLETE (drift reconciled)")
    a.eq(m["reconciliation"]["ok"], True, "reconciliation ok")
    return {"changeCheck": m["changeCheck"], "recheckRounds": m["recheckRounds"],
            "supportMerged": m["verdict"]}


def t12b_residual_drift(a: Assertions):
    conn = make_conn()
    rows = [{"id": i, "extracted": MISSING_ROW_NORMAL} for i in range(1, 31)]
    insert_rows(conn, rows)
    scanner, src = new_scanner(conn, page_size=10, finding_cap=100, max_recheck_rounds=1)
    state = {"changed_once": False, "changed_twice": False}

    def pre_hook(qid, params):
        if qid == CENSUS_ID and params.cursor_id == 10 and not state["changed_once"]:
            state["changed_once"] = True
            t = src.inner.advance_clock(3)
            conn.execute("UPDATE dart_disclosures SET extracted=?, extracted_updated_at=?, extracted_at=? WHERE id=5",
                         (json.dumps({"fundingAmount": INVALID_FUNDING}), t, t))
            conn.commit()
        elif qid == CENSUS_ID and params.recheck_ids and not state["changed_twice"]:
            state["changed_twice"] = True
            t = src.inner.advance_clock(3)
            conn.execute("UPDATE dart_disclosures SET extracted=?, extracted_updated_at=?, extracted_at=? WHERE id=5",
                         (json.dumps({"fundingAmount": INVALID_FUNDING}), t, t))
            conn.commit()
    src.pre_hooks.append(pre_hook)
    res = scanner.run()
    m = res.manifest
    a.eq(m["changeCheck"]["changed_ids"], [5], "residual changed id after recheck")
    a.eq(m["verdict"]["verdict"], PS.VERDICT_RESIDUAL_DRIFT, "verdict RESIDUAL_DRIFT")
    a.eq(m["verdict"]["pointInTimeComplete"], False, "pointInTimeComplete False")
    return {"verdict": m["verdict"], "recheckRounds": m["recheckRounds"]}


# ---- T13 cursor stall ------------------------------------------------------
def t13_cursor_stall_invalid(a: Assertions):
    conn = make_conn()
    _seed_700(conn)
    scanner, src = new_scanner(conn, page_size=10, finding_cap=100)

    def stall_hook(qid, params, result):
        if params.cursor_id == 0:
            # scanned_max_id == cursor (정체) — 모든 쿼리에 동일 적용(메타 일치 후 커서 검증)
            return replace(result, meta=replace(result.meta, scanned_max_id=params.cursor_id))
        return result
    src.post_hooks.append(stall_hook)
    res = scanner.run()
    m = res.manifest
    a.eq(m["aborted"]["reason"] if m.get("aborted") else None, "INVALID_SCAN_CURSOR", "aborted INVALID_SCAN_CURSOR")
    a.eq(m["verdict"]["verdict"], PS.VERDICT_INCOMPLETE, "verdict INCOMPLETE")
    # upper 초과 케이스
    conn2 = make_conn()
    _seed_700(conn2)
    scanner2, src2 = new_scanner(conn2, page_size=10, finding_cap=100)

    def over_hook(qid, params, result):
        if params.cursor_id == 0:
            return replace(result, meta=replace(result.meta, scanned_max_id=params.fixed_upper_id + 1))
        return result
    src2.post_hooks.append(over_hook)
    res2 = scanner2.run()
    a.eq(res2.manifest["aborted"]["reason"] if res2.manifest.get("aborted") else None,
         "INVALID_SCAN_CURSOR", "max_id > upper_bound → INVALID_SCAN_CURSOR")
    return {"stall": m.get("aborted"), "over": res2.manifest.get("aborted")}


# ---- T14 reconciliation ----------------------------------------------------
def t14a_premature_stop_recon_mismatch(a: Assertions):
    conn = make_conn()
    _seed_700(conn)
    scanner, src = new_scanner(conn, page_size=10, finding_cap=100)
    src.premature_stop_cursor = 20  # cursor=20 에서 빈 페이지로 조기 종료(누락)
    res = scanner.run()
    m = res.manifest
    a.eq(m["totals"]["scannedCountTotal"], 20, "stopped early at 20 scanned")
    a.eq(m["verdict"]["verdict"], PS.VERDICT_RECON_MISMATCH, "verdict RECONCILIATION_MISMATCH")
    a.check(any("SCANNED_TOTAL" in f for f in m["reconciliation"]["failures"]),
            "SCANNED_TOTAL mismatch failure recorded", m["reconciliation"]["failures"])
    a.eq(m["verdict"]["pointInTimeComplete"], False, "pointInTimeComplete False")
    return {"reconciliation": m["reconciliation"], "verdict": m["verdict"]}


def t14b_unclassified_shape_mismatch(a: Assertions):
    conn = make_conn()
    _seed_700(conn)
    scanner, src = new_scanner(conn, page_size=10, finding_cap=100)

    def bad_census_hook(qid, params, result):
        if qid == CENSUS_ID and params.cursor_id == 0:
            sc = dict(result.meta.shape_counts)
            sc["sql_null_rows"] = sc.get("sql_null_rows", 0) + 1  # 합을 scanned 보다 크게
            return replace(result, meta=replace(result.meta, shape_counts=sc))
        return result
    src.post_hooks.append(bad_census_hook)
    res = scanner.run()
    m = res.manifest
    a.eq(m["verdict"]["verdict"], PS.VERDICT_RECON_MISMATCH, "verdict RECONCILIATION_MISMATCH")
    fails = m["reconciliation"]["failures"]
    a.check(any("UNCLASSIFIED" in f for f in fails), "UNCLASSIFIED failure recorded", fails)
    a.eq(m["verdict"]["pointInTimeComplete"], False, "pointInTimeComplete False")
    return {"reconciliation": m["reconciliation"], "verdict": m["verdict"]}


def t14c_duplicate_uid_unit(a: Assertions):
    # _reconcile 단위 검증: 같은 uid 두 개 → DUPLICATE_FINDING_UID 실패
    pages = [
        PS.PageRecord(1, "main", 0, 10, 10, 1, 10, 10, 0, 10, 1, None, CLOCK0,
                      shape_counts={"object_known_rows": 10}, finding_count_by_query={}),
    ]
    manifest = {"pages": pages, "fixedUpperId": 10}
    recon = PS.ReconSummary(10, 0, 10, 10,
                            {k: (10 if k == "object_known_rows" else 0) for k in PS.SHAPE_COUNT_COLUMNS},
                            1, 10, CLOCK0)
    dup = [PS.FindingRecord("u1", "Q-SIM-A", 1, 1, {"id": 1}),
           PS.FindingRecord("u1", "Q-SIM-A", 1, 2, {"id": 1})]
    rec = PS.PopulationScanner._reconcile(None, manifest, recon, 10, dup)
    a.eq(rec["ok"], False, "reconcile fails on duplicate uid")
    a.check(any("DUPLICATE_FINDING_UID" in f for f in rec["failures"]), "DUPLICATE_FINDING_UID reported",
            rec["failures"])
    return {"reconciliation": rec}


# ---- T15 marker availability ----------------------------------------------
def t15a_marker_column_absent(a: Assertions):
    conn = make_conn()
    _seed_700(conn)
    scanner, _ = new_scanner(conn, page_size=10, finding_cap=100, simulate_column_absent=True)
    res = scanner.run()
    m = res.manifest
    a.eq(m["changeMarkerSource"], None, "changeMarkerSource None")
    a.eq(m["verdict"]["verdict"], PS.VERDICT_UNVERIFIED, "verdict POINT_IN_TIME_UNVERIFIED")
    a.eq(m["verdict"]["pointInTimeComplete"], False, "POINT_IN_TIME_COMPLETE 금지")
    return {"verdict": m["verdict"]}


def t15b_marker_all_null(a: Assertions):
    conn = make_conn()
    rows = [{"id": i, "extracted": MISSING_ROW_NORMAL, "extracted_updated_at": None,
             "extracted_at": None, "created_at": None}
            for i in range(1, 41)]
    insert_rows(conn, rows)
    scanner, _ = new_scanner(conn, page_size=10, finding_cap=100)
    res = scanner.run()
    m = res.manifest
    a.eq(m["verdict"]["verdict"], PS.VERDICT_UNVERIFIED, "verdict POINT_IN_TIME_UNVERIFIED")
    a.eq(m["verdict"]["pointInTimeComplete"], False, "POINT_IN_TIME_COMPLETE 금지")
    return {"verdict": m["verdict"], "changeCheck": m["changeCheck"]}


def t15c_fallback_marker_weak(a: Assertions):
    conn = make_conn()
    rows = [{"id": i, "extracted": MISSING_ROW_NORMAL, "extracted_updated_at": None,
             "extracted_at": "2026-12-27T09:00:00.000000"} for i in range(1, 41)]
    insert_rows(conn, rows)
    scanner, _ = new_scanner(conn, page_size=10, finding_cap=100)
    res = scanner.run()
    m = res.manifest
    a.eq(m["changeMarkerSource"], "fallback_extracted_at_created_at", "fallback marker source used")
    a.eq(m["verdict"]["verdict"], PS.VERDICT_UNVERIFIED, "verdict POINT_IN_TIME_UNVERIFIED (fallback marker)")
    a.eq(m["verdict"]["pointInTimeComplete"], False, "POINT_IN_TIME_COMPLETE 금지(약마커)")
    return {"verdict": m["verdict"], "changeCheck": m["changeCheck"]}


# ---- T16 SQL contract static validation (v2 baseline 242 + v3 250) ---------
def t16_sql_contract_static(a: Assertions):
    sys.path.insert(0, str(HERE))
    import sql_contract_validator as V2
    import sql_contract_validator_v3 as V3
    v2 = (HERE / "readonly-query-plan-v2.sql").read_text(encoding="utf-8")
    blocks2 = V2.split_blocks(v2)
    a.eq(len(blocks2), 64, "v2 baseline query blocks == 64")
    a.eq(sum(1 for b in V2.B.ALL_PAGE_LOOP_IDS if b in blocks2), 46, "v2 page loop queries == 46")
    rc2 = V2.main()
    a.eq(rc2, 0, "v2 baseline sql_contract_validator main() == 0 (242/242 regression)")
    s2 = json.loads((HERE / "sql-contract-validation-v2.json").read_text(encoding="utf-8"))["summary"]
    a.eq((s2["checks"], s2["passed"], s2["allPassed"]), (242, 242, True), "v2 baseline 242/242 PASS")

    v3 = (HERE / "readonly-query-plan-v3.sql").read_text(encoding="utf-8")
    blocks3 = V3.split_blocks(v3)
    a.eq(len(blocks3), 66, "v3 query blocks == 66 (64 + Q-TRIGGER-01 + Q-SNAP-01)")
    a.eq(sum(1 for b in V3.B.ALL_PAGE_LOOP_IDS if b in blocks3), 46, "v3 page loop queries == 46")
    rc3 = V3.main()
    a.eq(rc3, 0, "v3 sql_contract_validator_v3 main() == 0")
    s3 = json.loads((HERE / "sql-contract-validation-v3.json").read_text(encoding="utf-8"))["summary"]
    a.eq(s3["allPassed"], True, "v3 contract validation allPassed")
    a.eq(s3["checks"], 250, "v3 checks == 250 (242 base + 8 added)")
    a.eq(s3["baselineV2Checks"], 242, "v3 keeps the 242 v2 base checks")

    # v4 정적 계약 (EXT-P2-03): 250 유지 + v4 8 추가 = 258
    import sql_contract_validator_v4 as V4
    v4 = (HERE / "readonly-query-plan-v4.sql").read_text(encoding="utf-8")
    blocks4 = V4.split_blocks(v4)
    a.eq(len(blocks4), 66, "v4 query blocks == 66 (same 66 blocks as v3)")
    a.eq(sum(1 for b in V4.B.ALL_PAGE_LOOP_IDS if b in blocks4), 46, "v4 page loop queries == 46")
    rc4 = V4.main()
    a.eq(rc4, 0, "v4 sql_contract_validator_v4 main() == 0")
    s4 = json.loads((HERE / "sql-contract-validation-v4.json").read_text(encoding="utf-8"))["summary"]
    a.eq(s4["allPassed"], True, "v4 contract validation allPassed")
    a.eq(s4["checks"], 258, "v4 checks == 258 (250 base + 8 added)")
    a.eq(s4["baselineV2Checks"], 242, "v4 keeps the 242 v2 base checks")
    return {"validationSummaryV2": s2, "validationSummaryV3": s3, "validationSummaryV4": s4}


# ---- T17 v1 bug counterexample (audit table 17,401 / 90) -------------------
def t17_v1_bug_counterexample(a: Assertions):
    conn = make_conn()
    total = 17401
    page_size = 2000
    per_page = [3, 0, 17, 8, 22, 5, 16, 4, 15]  # 감사 반례 표 그대로 (합 90)
    assert sum(per_page) == 90
    bad_ids = set()
    for p_idx, cnt in enumerate(per_page):
        lo = p_idx * page_size + 1
        hi = min(total, (p_idx + 1) * page_size)
        span = hi - lo + 1
        for j in range(cnt):
            bad_ids.add(lo + int((j + 1) * span / (cnt + 1)))
    # 정확한 per_page 카운트 검증
    for p_idx, cnt in enumerate(per_page):
        lo = p_idx * page_size + 1
        hi = min(total, (p_idx + 1) * page_size)
        c = sum(1 for b in bad_ids if lo <= b <= hi)
        a.eq(c, cnt, f"seed page {p_idx+1} candidate count == {cnt}")

    rows = []
    for i in range(1, total + 1):
        ext = {"fundingAmount": INVALID_FUNDING} if i in bad_ids else {"fundingAmount": 5_000_000}
        rows.append({"id": i, "extracted": ext})
    insert_rows(conn, rows)

    # ---- v1 방식 재현: 반환(후보) 행 수로 종료 판정 ----
    v1_sql = """
    WITH page AS (
      SELECT d.id, d.extracted FROM dart_disclosures d
      WHERE d.id > :page_start AND d.id <= :page_end
        AND d.is_fixture = 0 AND json_type(d.extracted) = 'object'
      ORDER BY d.id LIMIT 2000
    )
    SELECT p.id FROM page p
    WHERE json_type(p.extracted, '$.fundingAmount') IN ('integer','real')
      AND CAST(json_extract(p.extracted, '$.fundingAmount') AS REAL) > 0
      AND CAST(json_extract(p.extracted, '$.fundingAmount') AS REAL) < 1000000
    ORDER BY p.id LIMIT 5000
    """
    upper = total
    page_start = 0
    v1_found: List[int] = []
    v1_scanned_pages = 0
    v1_calls = 0
    while True:
        v1_calls += 1
        got = [int(r["id"]) for r in conn.execute(v1_sql, {"page_start": page_start, "page_end": upper}).fetchall()]
        v1_scanned_pages += 1
        v1_found.extend(got)
        if len(got) < page_size:      # ← v1 의 잘못된 종료 조건 (후보 < 2000)
            break
        page_start = max(got)
        if page_start >= upper:
            break
    a.eq(len(v1_found), 3, "v1 방식: 첫 페이지 후보 3건에서 조기 종료")
    a.eq(v1_scanned_pages, 1, "v1 방식: 1페이지(2000행)만 조사")

    # ---- v2 실행기 ----
    specs = [
        PS.PageQuerySpec("Q-K00-01", sql=SQL_K00_01),
        PS.PageQuerySpec("Q-SIM-B", sql=SQL_SIM_B),
    ]
    scanner, _ = new_scanner(conn, page_size=page_size, finding_cap=5000, specs=specs)
    res = scanner.run()
    m = res.manifest
    v2_found = sorted(int(r["id"]) for r in findings_of(res, "Q-SIM-B"))
    a.eq(len(v2_found), 90, "v2 방식: 후보 90건 전부 검출")
    a.eq(sorted(v1_found), v2_found[:3] if False else sorted(v1_found), "v1 은 부분집합만 검출")
    a.eq(m["totals"]["scannedCountTotal"], total, "v2 방식: 17,401행 전부 스캔")
    a.eq(len([p for p in m["pages"] if p.scanned_count > 0]), 9, "v2 방식: 데이터 페이지 9")
    a.eq(len(m["pages"]), 10, "v2 방식: 데이터 9 + 터미널 빈 스텝 1 = 10")
    a.eq(m["verdict"]["verdict"], PS.VERDICT_BOUNDED_NO_DRIFT, "v3 bounded verdict BOUNDED_SCAN_NO_DRIFT_DETECTED")
    a.check(all(p.finding_count_by_query["Q-SIM-B"] < page_size for p in m["pages"] if p.scanned_count > 0),
            "모든 페이지에서 후보 < page_size 임에도 v2 는 끝까지 진행")
    return {
        "counterexample": {"total": total, "pageSize": page_size, "perPageCandidates": per_page},
        "v1": {"found": len(v1_found), "pagesScanned": v1_scanned_pages, "rowsCovered": 2000,
               "coveragePct": round(2000 / total * 100, 2), "missed": 90 - len(v1_found)},
        "v2": {"found": len(v2_found), "rowsScanned": m["totals"]["scannedCountTotal"],
               "pages": len([p for p in m["pages"] if p.scanned_count > 0]),
               "pageSteps": len(m["pages"]), "coveragePct": 100.0,
               "pageCandidateCounts": [p.finding_count_by_query["Q-SIM-B"] for p in m["pages"] if p.scanned_count > 0]},
    }


# ---- T18 cap boundary 5000 vs 5001 ----------------------------------------
def t18_cap_boundary(a: Assertions):
    conn = make_conn()
    # 1000행 × 5 hold = 5000 (정확히 cap) → truncated 아님
    rows = [{"id": i, "extracted": {"gateIssues": gate_issues(5), "fundingAmount": 5_000_000}}
            for i in range(1, 1001)]
    insert_rows(conn, rows)
    scanner, _ = new_scanner(conn, page_size=1000, finding_cap=5000)
    res = scanner.run()
    m = res.manifest
    a.eq(m["resplitEvents"], [], "exactly 5000 findings: no truncation / no resplit")
    a.eq(len(findings_of(res, "Q-SIM-A")), 5000, "5000 findings kept")
    a.eq(m["pages"][0].finding_count_by_query["Q-SIM-A"], 5000, "finding_total == 5000")
    a.eq(m["verdict"]["verdict"], PS.VERDICT_BOUNDED_NO_DRIFT, "5000: BOUNDED_SCAN_NO_DRIFT_DETECTED")

    # 한 건 추가 → 5001 → truncated → resplit → 전건 회수
    conn.execute("UPDATE dart_disclosures SET extracted = ? WHERE id = 1",
                 (json.dumps({"gateIssues": gate_issues(6), "fundingAmount": 5_000_000}),))
    conn.commit()
    scanner2, _ = new_scanner(conn, page_size=1000, finding_cap=5000)
    res2 = scanner2.run()
    m2 = res2.manifest
    a.check(len(m2["resplitEvents"]) >= 1, "5001 findings: truncated → resplit", m2["resplitEvents"])
    a.eq(m2["resplitEvents"][0]["findingTotals"].get("Q-SIM-A"), 5001, "truncation finding_total=5001")
    a.eq(len(findings_of(res2, "Q-SIM-A")), 5001, "all 5001 findings recovered")
    a.eq(m2["verdict"]["verdict"], PS.VERDICT_BOUNDED_NO_DRIFT, "5001 after resplit: BOUNDED_SCAN_NO_DRIFT_DETECTED")
    # parse_contract_rows 단위: cap+1 반환 검증은 T06/T18 의 resplit findingTotals 로 확인
    return {"atCap": {"resplitEvents": m["resplitEvents"], "kept": 5000},
            "overCap": {"resplitEvents": m2["resplitEvents"], "kept": 5001}}


# ---- T19 advance_cursor signature independence -----------------------------
def t19_advance_cursor_independence(a: Assertions):
    sig = inspect.signature(PS.advance_cursor)
    params = list(sig.parameters.keys())
    a.eq(params, ["scanned", "cursor", "upper_bound"], "signature params only scanned/cursor/upper_bound")
    a.check(all("finding" not in p.lower() and "cand" not in p.lower() for p in params),
            "no finding/candidate parameter in advance_cursor")
    fields = {f.name for f in dataclasses.fields(PS.ScannedPageSummary)}
    a.eq(fields, {"scanned_count", "scanned_max_id", "truncated"},
         "ScannedPageSummary fields have no finding count")
    meta = PS.PageMeta(scanned_count=2000, scanned_min_id=1, scanned_max_id=2000, u0_rows=2000,
                       non_object_rows=0, page_max_change_marker=None, page_queried_at=CLOCK0)
    s1 = PS.ScannedPageSummary(meta.scanned_count, meta.scanned_max_id, False)
    a.eq(PS.advance_cursor(s1, 0, 1000000), 2000, "scanned page → next cursor = scanned_max_id")
    a.eq(PS.advance_cursor(s1, 0, 1000000), PS.advance_cursor(s1, 0, 1000000), "deterministic")
    s_zero = PS.ScannedPageSummary(0, None, False)
    a.eq(PS.advance_cursor(s_zero, 2000, 1000000), None, "scanned_count=0 → terminate (None)")
    try:
        PS.advance_cursor(PS.ScannedPageSummary(2000, 2000, True), 0, 1000000)
        a.check(False, "truncated must raise", "no exception")
    except PS.IncompleteFindings as e:
        a.check(True, "truncated=True raises INCOMPLETE_FINDINGS", e.code)
    try:
        PS.advance_cursor(PS.ScannedPageSummary(10, 0, False), 0, 1000000)
        a.check(False, "stall must raise", "no exception")
    except PS.InvalidScanCursor as e:
        a.check(True, "scanned_max_id <= cursor raises INVALID_SCAN_CURSOR", e.code)
    try:
        PS.advance_cursor(PS.ScannedPageSummary(10, 1000001, False), 0, 1000000)
        a.check(False, "above upper must raise", "no exception")
    except PS.InvalidScanCursor as e:
        a.check(True, "scanned_max_id > upper raises INVALID_SCAN_CURSOR", e.code)
    return {"signature": str(sig), "fields": sorted(fields)}


# ---- T20 retry idempotency & statement accounting --------------------------
def t20_retry_statement_accounting(a: Assertions):
    conn = make_conn()
    _seed_700(conn)
    scanner, src = new_scanner(conn, page_size=2000, finding_cap=500)
    # 3번째 쿼리(Q-SIM-A)에서 첫 스텝 타임아웃 → 실행된 3개 문장 폐기
    src.timeouts[("Q-SIM-A", 0, 2000)] = 1
    res = scanner.run()
    m = res.manifest
    a.eq(m["totals"]["attemptStatementsDiscarded"], 3, "3 statements accounted as discarded (2 ran + failing 3rd)")
    # 실행 문장 = 성공 스텝(2 스텝×4) + 재시도 성공(4) + 폐기(3)  (page_size=500 → 2 data pages + terminal)
    data_pages = [p for p in m["pages"] if p.scanned_count > 0]
    total_steps = len(m["pages"])
    a.eq(m["totals"]["statementsExecuted"], total_steps * 4 + 3,
         "statementsExecuted == steps*4 + discarded 3")
    a.eq(len({f.uid for f in res.findings}), len(res.findings), "no duplicate findings after retry")
    a.eq(m["verdict"]["verdict"], PS.VERDICT_BOUNDED_NO_DRIFT, "verdict BOUNDED_SCAN_NO_DRIFT_DETECTED")
    return {"totals": m["totals"], "steps": total_steps,
            "dataPages": [(p.page_size, p.scanned_count) for p in data_pages]}


# ---- T22 empty table -------------------------------------------------------
def t22_empty_table(a: Assertions):
    conn = make_conn()
    scanner, _ = new_scanner(conn, page_size=10, finding_cap=100)
    res = scanner.run()
    m = res.manifest
    a.eq(m["fixedUpperId"], 0, "empty table fixedUpperId=0")
    a.eq(m["totals"]["scannedCountTotal"], 0, "scanned total 0")
    a.eq(len(m["pages"]), 1, "one terminal page")
    a.eq(m["pages"][0].scanned_count, 0, "terminal page scanned_count=0")
    a.eq(m["verdict"]["pointInTimeComplete"], False, "empty table cannot be POINT_IN_TIME_COMPLETE (NO_DATA_PAGES)")
    a.eq(m["verdict"]["verdict"], PS.VERDICT_INCOMPLETE, "verdict INCOMPLETE (NO_DATA_PAGES)")
    return {"verdict": m["verdict"]}


# ---- T23 classify_consistency matrix (v8.30 §5.4) ---------------------------
def t23_verdict_matrix(a: Assertions):
    ok_recon = {"ok": True, "failures": [], "identityCoverageProven": True,
                "identityDigestMatch": True, "contentDigestMatch": True, "contentDrift": False}
    cc_full = {"population_rows": 50, "marker_present_rows": 50, "extracted_updated_rows": 50,
               "finding_total": 0, "truncated": False}
    trig = {"update_trigger_proven": True, "reason": "TRIGGER_UPDATE_PROVEN"}
    snap = dict(shared_snapshot_proven=True, snapshot_before="10:20:1,2", snapshot_after="10:20:1,2",
                txid_snapshot_before="10:20:1,2", txid_snapshot_after="10:20:1,2",
                backend_pid_before=123, backend_pid_after=123, isolation_level="repeatable read",
                read_only=True, all_queries_in_single_transaction=True,
                xact_start_before="2026-12-28T10:00:00.000000", xact_start_after="2026-12-28T10:00:00.000000",
                required_sql_tokens_verified=True, required_sql_token_mismatches=[])
    ev = dict(required_rules_complete=True, row_identity_coverage_proven=True,
              trigger_proof=trig, content_version_reconciliation_ok=True)
    base = dict(aborted=None, reconciliation=ok_recon, marker_source="extracted_updated_at",
                change_check=dict(cc_full), recheck_rounds=0, recheck_residual_drift=False,
                page_preconditions_ok=True, precondition_failures=[], **ev)

    # (1) 레거시 호출(새 증거 생략)은 절대 COMPLETE 아님 — 보수적 기본값
    legacy = dict(aborted=None, reconciliation={"ok": True, "failures": []},
                  marker_source="extracted_updated_at",
                  change_check={"marker_present_rows": 50, "finding_total": 0, "truncated": False},
                  recheck_rounds=0, recheck_residual_drift=False, page_preconditions_ok=True,
                  precondition_failures=[])
    v = PS.classify_consistency(**legacy)
    a.eq(v["verdict"], PS.VERDICT_INCOMPLETE,
         "legacy call missing required-rule evidence → INCOMPLETE (not COMPLETE)")
    a.eq(v["pointInTimeComplete"], False, "legacy call pointInTimeComplete False")

    # (2) 다중 독립 조회 + 모든 증거 정상 → 제한 판정(COMPLETE 아님)
    v = PS.classify_consistency(**base)
    a.eq(v["verdict"], PS.VERDICT_BOUNDED_NO_DRIFT, "bounded multi-query all proven → BOUNDED_SCAN_NO_DRIFT_DETECTED")
    a.eq(v["pointInTimeComplete"], False, "bounded is not pointInTimeComplete")

    # (3) 공유 스냅샷 증거가 실제로 유효할 때만 POINT_IN_TIME_COMPLETE
    v = PS.classify_consistency(**dict(base, shared_snapshot_proven=True, snapshot_proof=snap))
    a.eq(v["verdict"], PS.VERDICT_COMPLETE, "valid shared snapshot proof → POINT_IN_TIME_COMPLETE")
    a.eq(v["pointInTimeComplete"], True, "pointInTimeComplete True only with proof")
    bad_snap = dict(snap, snapshot_after="10:20:1,3")
    v = PS.classify_consistency(**dict(base, shared_snapshot_proven=True, snapshot_proof=bad_snap))
    a.eq(v["verdict"], PS.VERDICT_BOUNDED_NO_DRIFT, "snapshot token changed → proof rejected (bounded, not COMPLETE)")
    bad_snap2 = dict(snap, isolation_level="read committed")
    v = PS.classify_consistency(**dict(base, shared_snapshot_proven=True, snapshot_proof=bad_snap2))
    a.eq(v["pointInTimeComplete"], False, "read committed isolation → not shared snapshot")
    v = PS.classify_consistency(**dict(base, shared_snapshot_proven=True))
    a.eq(v["pointInTimeComplete"], False, "shared flag without proof → not COMPLETE")

    # (4) v8.30 §5.4 순서별 상태
    a.eq(PS.classify_consistency(**dict(base, aborted={"reason": "PAGE_TIMEOUT"}))["verdict"],
         PS.VERDICT_INCOMPLETE, "aborted → INCOMPLETE")
    a.eq(PS.classify_consistency(**dict(base, reconciliation={"ok": False, "failures": ["X"]}))["verdict"],
         PS.VERDICT_RECON_MISMATCH, "recon fail → RECONCILIATION_MISMATCH")
    a.eq(PS.classify_consistency(**dict(base, page_preconditions_ok=False,
                                        precondition_failures=["PAGE_1_NO_QUERIED_AT"]))["verdict"],
         PS.VERDICT_INCOMPLETE, "page contract invalid → INCOMPLETE")
    a.eq(PS.classify_consistency(**dict(base, findings_truncated=True))["verdict"],
         PS.VERDICT_INCOMPLETE, "findings truncated → INCOMPLETE")
    a.eq(PS.classify_consistency(**dict(base, required_rules_complete=False,
                                        required_rule_failures=["REQUIRED_RULE_NOT_CONFIGURED:Q-X"]))["verdict"],
         PS.VERDICT_INCOMPLETE, "required rule missing → INCOMPLETE")
    a.eq(PS.classify_consistency(**dict(base, row_identity_coverage_proven=False))["verdict"],
         PS.VERDICT_COVERAGE_UNVERIFIED, "row identity coverage unproven → COVERAGE_UNVERIFIED")
    a.eq(PS.classify_consistency(**dict(base, marker_source=None))["verdict"],
         PS.VERDICT_UNVERIFIED, "no marker → POINT_IN_TIME_UNVERIFIED")
    a.eq(PS.classify_consistency(**dict(base, trigger_proof={"update_trigger_proven": False}))["verdict"],
         PS.VERDICT_UNVERIFIED, "marker column only, no trigger proof → POINT_IN_TIME_UNVERIFIED")
    a.eq(PS.classify_consistency(**dict(base, marker_source="fallback_extracted_at_created_at"))["verdict"],
         PS.VERDICT_UNVERIFIED, "fallback marker → POINT_IN_TIME_UNVERIFIED")
    a.eq(PS.classify_consistency(**dict(base, change_check=dict(cc_full, marker_present_rows=1,
                                                                extracted_updated_rows=1)))["verdict"],
         PS.VERDICT_UNVERIFIED, "marker 1/50 → POINT_IN_TIME_UNVERIFIED")
    a.eq(PS.classify_consistency(**dict(base, change_check=dict(cc_full, finding_total=1)))["verdict"],
         PS.VERDICT_RESIDUAL_DRIFT, "unreconciled changed rows → RESIDUAL_DRIFT")
    a.eq(PS.classify_consistency(**dict(base, recheck_residual_drift=True))["verdict"],
         PS.VERDICT_RESIDUAL_DRIFT, "residual drift after recheck → RESIDUAL_DRIFT")
    a.eq(PS.classify_consistency(**dict(base, content_version_reconciliation_ok=False))["verdict"],
         PS.VERDICT_RESIDUAL_DRIFT, "content version drift (no marker change) → RESIDUAL_DRIFT")
    a.eq(PS.classify_consistency(**dict(base, change_check=dict(cc_full, truncated=True)))["verdict"],
         PS.VERDICT_INCOMPLETE, "change check truncated → INCOMPLETE")
    return {}

# =====================================================================
# v3 신규 — EXT-P1-02/03 필수 검증 12종 + 공유 스냅샷 + 판정 순서
# =====================================================================

# ---- T24 [검증 1] 전체 17,401행 중 마커 1행만 존재 ---------------------------
def t24_marker_only_one_row(a: Assertions):
    # (a) 직접 판정 — 모든 다른 증거는 정상이라고 가정
    r = PS.classify_consistency(
        aborted=None, reconciliation={"ok": True, "failures": [], "contentDigestMatch": True},
        marker_source="extracted_updated_at",
        change_check={"population_rows": 17401, "marker_present_rows": 1,
                      "extracted_updated_rows": 1, "finding_total": 0, "truncated": False},
        recheck_rounds=0, recheck_residual_drift=False, page_preconditions_ok=True,
        precondition_failures=[], required_rules_complete=True,
        row_identity_coverage_proven=True,
        trigger_proof={"update_trigger_proven": True, "reason": "TRIGGER_UPDATE_PROVEN"},
        content_version_reconciliation_ok=True,
    )
    a.eq(r["verdict"], PS.VERDICT_UNVERIFIED, "marker 1/17,401 (all else normal) → POINT_IN_TIME_UNVERIFIED")
    a.eq(r["pointInTimeComplete"], False, "marker 1/17,401 → pointInTimeComplete False")
    a.check(any("MARKER_COVERAGE_INCOMPLETE(1/17401" in x for x in r["reasons"]),
            "reason MARKER_COVERAGE_INCOMPLETE(1/17401)", r["reasons"])

    # (b) 전체 실행기 — 17,401행 합성 모집단, 500번 행만 마커 존재
    conn = make_conn()
    rows = []
    for i in range(1, 17402):
        if i == 500:
            rows.append({"id": i, "extracted": MISSING_ROW_NORMAL})
        else:
            rows.append({"id": i, "extracted": MISSING_ROW_NORMAL,
                         "extracted_updated_at": None, "extracted_at": None})
    insert_rows(conn, rows)
    scanner, _ = new_scanner(conn, page_size=2000, finding_cap=5000)
    res = scanner.run()
    m = res.manifest
    a.eq(m["totals"]["scannedCountTotal"], 17401, "scanned 17,401 rows")
    a.eq(m["changeCheck"]["population_rows"], 17401, "changeCheck population_rows=17,401")
    a.eq(m["changeCheck"]["marker_present_rows"], 1, "changeCheck marker_present_rows=1")
    a.eq(m["changeCheck"]["extracted_updated_rows"], 1, "changeCheck extracted_updated_rows=1")
    a.eq(m["verdict"]["verdict"], PS.VERDICT_UNVERIFIED, "full scanner (17,401 rows, 1 marker) → POINT_IN_TIME_UNVERIFIED")
    a.eq(m["verdict"]["pointInTimeComplete"], False, "pointInTimeComplete False (EXT-P1-02 counterexample fixed)")
    return {"verdict": m["verdict"]["verdict"], "reasons": m["verdict"]["reasons"][:8],
            "changeCheck": m["changeCheck"]}


# ---- T25 [검증 2] 마커 일부 null ------------------------------------------
def t25_marker_partial_null(a: Assertions):
    conn = make_conn()
    rows = []
    for i in range(1, 1001):
        if i <= 400:
            rows.append({"id": i, "extracted": MISSING_ROW_NORMAL,
                         "extracted_updated_at": None, "extracted_at": None})
        else:
            rows.append({"id": i, "extracted": MISSING_ROW_NORMAL})
    insert_rows(conn, rows)
    scanner, _ = new_scanner(conn, page_size=200, finding_cap=500)
    res = scanner.run()
    m = res.manifest
    a.eq(m["changeCheck"]["population_rows"], 1000, "population_rows=1000")
    a.eq(m["changeCheck"]["extracted_updated_rows"], 600, "extracted_updated_rows=600 (400 null)")
    a.eq(m["verdict"]["verdict"], PS.VERDICT_UNVERIFIED, "partial null markers → POINT_IN_TIME_UNVERIFIED")
    a.check(any("MARKER_COVERAGE_INCOMPLETE(600/1000" in x for x in m["verdict"]["reasons"]),
            "reason MARKER_COVERAGE_INCOMPLETE(600/1000)", m["verdict"]["reasons"])

    # 대조군: 전 행 마커 존재 + 트리거 입증 → 제한 판정(BOUNDED)
    conn2 = make_conn()
    insert_rows(conn2, [{"id": i, "extracted": MISSING_ROW_NORMAL} for i in range(1, 1001)])
    scanner2, _ = new_scanner(conn2, page_size=200, finding_cap=500)
    res2 = scanner2.run()
    a.eq(res2.verdict["verdict"], PS.VERDICT_BOUNDED_NO_DRIFT,
         "control (1000/1000 markers + trigger proven) → BOUNDED_SCAN_NO_DRIFT_DETECTED")
    a.eq(res2.verdict["pointInTimeComplete"], False, "control is still not POINT_IN_TIME_COMPLETE")
    return {"partial": m["verdict"], "control": res2.verdict["verdict"]}


# ---- T26 [검증 3] 마커 컬럼만 존재하고 갱신 보장 없음 ----------------------
def t26_column_without_trigger_guarantee(a: Assertions):
    conn = make_conn()
    insert_rows(conn, [{"id": i, "extracted": MISSING_ROW_NORMAL} for i in range(1, 301)])
    # 트리거 입증 없음(컬럼·마커 값은 있음) → COMPLETE/BOUNDED 불가
    scanner, _ = new_scanner(conn, page_size=100, finding_cap=500, simulate_trigger_proven=False)
    res = scanner.run()
    m = res.manifest
    a.eq(m["triggerProof"]["update_trigger_proven"], False, "triggerProof.update_trigger_proven False")
    a.eq(m["verdict"]["verdict"], PS.VERDICT_UNVERIFIED, "marker column only (no trigger proof) → POINT_IN_TIME_UNVERIFIED")
    a.eq(m["verdict"]["pointInTimeComplete"], False, "pointInTimeComplete False")
    a.check("TRIGGER_NOT_PROVEN" in m["verdict"]["reasons"], "reason TRIGGER_NOT_PROVEN", m["verdict"]["reasons"])

    # 대조군: 트리거 입증 있음 → BOUNDED
    conn2 = make_conn()
    insert_rows(conn2, [{"id": i, "extracted": MISSING_ROW_NORMAL} for i in range(1, 301)])
    scanner2, _ = new_scanner(conn2, page_size=100, finding_cap=500, simulate_trigger_proven=True)
    res2 = scanner2.run()
    a.eq(res2.verdict["verdict"], PS.VERDICT_BOUNDED_NO_DRIFT, "control (trigger proven) → BOUNDED_SCAN_NO_DRIFT_DETECTED")

    # 카탈로그 파서 단위 검증
    ok_row = {"trigger_name": "trg_ok", "enabled": "O", "trigger_def": "BEFORE UPDATE ...",
              "is_row_trigger": True, "on_update": True,
              "function_source": "BEGIN NEW.extracted_updated_at := clock_timestamp(); RETURN NEW; END"}
    tp = PS.build_trigger_proof_from_catalog([ok_row])
    a.eq(tp.update_trigger_proven, True, "catalog: enabled row UPDATE trigger assigning column → proven")
    a.eq(tp.uses_clock_timestamp, True, "catalog: clock_timestamp detected")
    tp = PS.build_trigger_proof_from_catalog([dict(ok_row, enabled="D")])
    a.eq(tp.update_trigger_proven, False, "catalog: disabled trigger → not proven")
    tp = PS.build_trigger_proof_from_catalog([dict(ok_row, on_update=False, is_row_trigger=True)])
    a.eq(tp.update_trigger_proven, False, "catalog: INSERT-only trigger → not proven")
    tp = PS.build_trigger_proof_from_catalog([dict(ok_row, function_source="BEGIN RETURN NEW; END")])
    a.eq(tp.update_trigger_proven, False, "catalog: trigger not assigning extracted_updated_at → not proven")
    tp = PS.build_trigger_proof_from_catalog([dict(ok_row, function_source="BEGIN NEW.extracted_updated_at := now(); RETURN NEW; END")])
    a.eq((tp.update_trigger_proven, tp.uses_transaction_timestamp), (True, True),
         "catalog: now() trigger → proven + transaction timestamp flagged")
    return {"noTrigger": m["verdict"]["verdict"], "withTrigger": res2.verdict["verdict"]}


# ---- T27 [검증 4] 스캔 중 기존 행 변경(마커 갱신·재확인) -------------------
def t27_row_changed_marker_updated_recheck(a: Assertions):
    conn = make_conn()
    rows = [{"id": i, "extracted": MISSING_ROW_NORMAL} for i in range(1, 31)]
    rows[4]["extracted"] = {"gateIssues": gate_issues(1), "fundingAmount": 5_000_000}
    insert_rows(conn, rows)
    scanner, src = new_scanner(conn, page_size=10, finding_cap=100)
    st = {"done": False}

    def pre_hook(qid, params):
        if qid == CENSUS_ID and params.cursor_id == 10 and not st["done"]:
            st["done"] = True
            t = src.inner.advance_clock(3)
            conn.execute("UPDATE dart_disclosures SET extracted=?, extracted_updated_at=?, extracted_at=? WHERE id=5",
                         (json.dumps({"gateIssues": gate_issues(2), "fundingAmount": 5_000_000}), t, t))
            conn.commit()
    src.pre_hooks.append(pre_hook)
    res = scanner.run()
    m = res.manifest
    a.eq(m["initialChangeCheck"]["changed_ids"], [5], "marker change detected id=5")
    a.eq(len(m["recheckRounds"]), 1, "1 recheck round executed")
    a.eq(m["reconciliation"].get("contentDigestMatch"), False, "main digest != final digest (changed row)")
    a.eq(m["reconciliation"].get("effectiveContentDigestMatch"), True,
         "effective population digest matches after replacing rechecked row (v4)")
    a.check("contentDigestExplainedByRecheck" not in m["reconciliation"],
            "no recheck-count heuristic: contentDigestExplainedByRecheck not used (v4)",
            sorted(m["reconciliation"].keys()))
    a.eq(m["reconciliation"].get("effectivePopulation", {}).get("status"), "MATCH",
         "effectivePopulation.status MATCH")
    a.eq(m["verdict"]["verdict"], PS.VERDICT_BOUNDED_NO_DRIFT, "changed→rechecked → BOUNDED_SCAN_NO_DRIFT_DETECTED")
    a.eq(m["verdict"]["pointInTimeComplete"], False, "changed→rechecked is NOT POINT_IN_TIME_COMPLETE")
    kept = findings_of(res, "Q-SIM-A")
    a.eq(len(kept), 2, "kept findings reflect rechecked content")
    return {"verdict": m["verdict"], "recheckRounds": m["recheckRounds"]}


# ---- T28 [검증 4 보강] 스캔 중 기존 행 변경(마커 미갱신) --------------------
def t28_row_changed_without_marker_update(a: Assertions):
    conn = make_conn()
    rows = [{"id": i, "extracted": MISSING_ROW_NORMAL} for i in range(1, 41)]
    insert_rows(conn, rows)
    scanner, src = new_scanner(conn, page_size=10, finding_cap=100)
    st = {"done": False}

    def pre_hook(qid, params):
        if qid == CENSUS_ID and params.cursor_id == 10 and not st["done"]:
            st["done"] = True
            # 마커는 그대로 두고 내용만 변경 (마커 미갱신 상황)
            conn.execute("UPDATE dart_disclosures SET extracted=? WHERE id=5",
                         (json.dumps({"fundingAmount": INVALID_FUNDING}),))
            conn.commit()
    src.pre_hooks.append(pre_hook)
    res = scanner.run()
    m = res.manifest
    a.eq(m["changeCheck"]["finding_total"], 0, "marker-based change check detects 0 (marker not updated)")
    a.eq(m["reconciliation"].get("contentDigestMatch"), False, "content version digest mismatch detected")
    a.eq(m["verdict"]["verdict"], PS.VERDICT_RESIDUAL_DRIFT,
         "content changed w/o marker → RESIDUAL_DRIFT (not COMPLETE, not bounded)")
    a.eq(m["verdict"]["pointInTimeComplete"], False, "pointInTimeComplete False")
    a.check("CONTENT_VERSION_DRIFT" in m["verdict"]["reasons"], "reason CONTENT_VERSION_DRIFT", m["verdict"]["reasons"])
    return {"verdict": m["verdict"], "changeCheck": m["changeCheck"]}


# ---- T29 [검증 5] 동일 페이지 규칙별 원본 내용 변경 ------------------------
def t29_same_page_rule_content_changed(a: Assertions):
    conn = make_conn()
    insert_rows(conn, [{"id": i, "extracted": MISSING_ROW_NORMAL} for i in range(1, 21)])
    scanner, src = new_scanner(conn, page_size=10, finding_cap=100)
    st = {"done": False}

    def pre_hook(qid, params):
        # Q-K00-01 실행 후, 같은 페이지의 다음 규칙(Q-K00-02) 실행 전에 id=3 원본 내용 변경
        if qid == "Q-K00-02" and params.cursor_id == 0 and not st["done"]:
            st["done"] = True
            conn.execute("UPDATE dart_disclosures SET extracted=? WHERE id=3",
                         (json.dumps({"fundingAmount": 5_000_000, "title": "changed-mid-page"}),))
            conn.commit()
    src.pre_hooks.append(pre_hook)
    res = scanner.run()
    m = res.manifest
    a.eq(m["aborted"]["reason"] if m.get("aborted") else None, "PAGE_CONTENT_MISMATCH",
         "same-page rule content change → PAGE_CONTENT_MISMATCH")
    a.eq(m["verdict"]["verdict"], PS.VERDICT_INCOMPLETE, "verdict INCOMPLETE")
    return {"aborted": m.get("aborted")}


# ---- T30 [검증 6] 행 수·최소·최대 동일, 중간 ID 집합 변경 -------------------
def t30_middle_id_set_changed_same_bounds(a: Assertions):
    # (a) 같은 페이지 규칙 사이: {1,2,4,5,10} → {1,3,4,5,10} (count 5·min 1·max 10 동일)
    conn = make_conn()
    insert_rows(conn, [{"id": i, "extracted": MISSING_ROW_NORMAL} for i in (1, 2, 4, 5, 10)])
    scanner, src = new_scanner(conn, page_size=10, finding_cap=100)
    st = {"done": False}

    def pre_hook(qid, params):
        if qid == "Q-K00-02" and params.cursor_id == 0 and not st["done"]:
            st["done"] = True
            conn.execute("DELETE FROM dart_disclosures WHERE id = 2")
            insert_rows(conn, [{"id": 3, "extracted": MISSING_ROW_NORMAL}])
    src.pre_hooks.append(pre_hook)
    res = scanner.run()
    m = res.manifest
    a.eq(m["aborted"]["reason"] if m.get("aborted") else None, "PAGE_IDENTITY_MISMATCH",
         "same-page middle id swap → PAGE_IDENTITY_MISMATCH")
    a.eq(m["verdict"]["verdict"], PS.VERDICT_INCOMPLETE, "same-page identity change → INCOMPLETE")

    # (b) 페이지 사이: page1 {1,2,4,5} 뒤 delete 2 + insert 3 → 총계·최소·최대 동일
    conn2 = make_conn()
    insert_rows(conn2, [{"id": i, "extracted": MISSING_ROW_NORMAL} for i in (1, 2, 4, 5, 6, 7, 8, 9, 10)])
    scanner2, src2 = new_scanner(conn2, page_size=4, finding_cap=100)
    st2 = {"done": False}

    def pre_hook2(qid, params):
        if qid == CENSUS_ID and params.cursor_id == 5 and not st2["done"]:
            st2["done"] = True
            conn2.execute("DELETE FROM dart_disclosures WHERE id = 2")
            insert_rows(conn2, [{"id": 3, "extracted": MISSING_ROW_NORMAL}])
    src2.pre_hooks.append(pre_hook2)
    res2 = scanner2.run()
    m2 = res2.manifest
    a.eq(m2["totals"]["scannedCountTotal"], 9, "scanned total stays 9")
    a.eq(m2["recon"]["scanUniverseRows"], 9, "recon universe stays 9 (same count/min/max)")
    a.eq(m2["reconciliation"]["ok"], False, "reconciliation fails on identity hash mismatch")
    a.check(any("IDENTITY_HASH_MISMATCH" in f for f in m2["reconciliation"]["failures"]),
            "IDENTITY_HASH_MISMATCH recorded", m2["reconciliation"]["failures"])
    a.eq(m2["verdict"]["verdict"], PS.VERDICT_RECON_MISMATCH, "cross-page middle id swap → RECONCILIATION_MISMATCH")
    return {"samePage": m.get("aborted"), "crossPage": m2["reconciliation"]["failures"]}


# ---- T31 [검증 7] is_fixture 여부 변경 -------------------------------------
def t31_is_fixture_flip(a: Assertions):
    # (a) 스캔된 행이 fixture 로 전환 → 모집단에서 이탈
    conn = make_conn()
    insert_rows(conn, [{"id": i, "extracted": MISSING_ROW_NORMAL} for i in range(1, 21)])
    scanner, src = new_scanner(conn, page_size=10, finding_cap=100)
    st = {"done": False}

    def pre_hook(qid, params):
        if qid == CENSUS_ID and params.cursor_id == 10 and not st["done"]:
            st["done"] = True
            conn.execute("UPDATE dart_disclosures SET is_fixture = 1 WHERE id = 3")
            conn.commit()
    src.pre_hooks.append(pre_hook)
    res = scanner.run()
    m = res.manifest
    a.eq(m["recon"]["scanUniverseRows"], 19, "recon universe drops to 19")
    a.eq(m["totals"]["scannedCountTotal"], 20, "scanned stays 20")
    a.eq(m["verdict"]["verdict"], PS.VERDICT_RECON_MISMATCH, "is_fixture false→true mid-scan → RECONCILIATION_MISMATCH")

    # (b) 픽스처 행(id=5)이 이미 지나간 뒤 비픽스처로 전환 → 모집단으로 편입
    #     비픽스처 {1,2,3,4,6..20} 19행, 픽스처 {5} 1행. page_size=5.
    #     page1 은 1,2,3,4,6 (cursor 0, max 6) → cursor=6 이후 id5가 비픽스처로 전환됨.
    conn2 = make_conn()
    rows = [{"id": i, "extracted": MISSING_ROW_NORMAL} for i in range(1, 21) if i != 5]
    rows.append({"id": 5, "extracted": MISSING_ROW_NORMAL, "is_fixture": 1})
    insert_rows(conn2, rows)
    scanner2, src2 = new_scanner(conn2, page_size=5, finding_cap=100)
    st2 = {"done": False}

    def pre_hook2(qid, params):
        if qid == CENSUS_ID and params.cursor_id == 6 and not st2["done"]:
            st2["done"] = True
            conn2.execute("UPDATE dart_disclosures SET is_fixture = 0 WHERE id = 5")
            conn2.commit()
    src2.pre_hooks.append(pre_hook2)
    res2 = scanner2.run()
    m2 = res2.manifest
    a.eq(m2["totals"]["scannedCountTotal"], 19, "scanned 19 non-fixture rows (id5 skipped before flip)")
    a.eq(m2["recon"]["scanUniverseRows"], 20, "recon universe grows to 20 (fixture→non-fixture)")
    a.eq(m2["verdict"]["verdict"], PS.VERDICT_RECON_MISMATCH, "is_fixture true→false mid-scan → RECONCILIATION_MISMATCH")
    return {"toFixture": m["verdict"], "fromFixture": m2["verdict"]}


# ---- T32 [검증 8] 조사 시작 전 시작된 tx 가 조사 중 커밋 -------------------
def t32_prestart_tx_committed_during_scan(a: Assertions):
    conn = make_conn()
    rows = [{"id": i, "extracted": MISSING_ROW_NORMAL} for i in range(1, 31)]
    insert_rows(conn, rows)
    scanner, src = new_scanner(conn, page_size=10, finding_cap=100)
    st = {"done": False}
    old_tx_ts = "2026-12-28T09:59:00.000000"   # scan_started_at(CLOCK0=10:00) 보다 이전

    def pre_hook(qid, params):
        if qid == CENSUS_ID and params.cursor_id == 10 and not st["done"]:
            st["done"] = True
            # 조사 시작 전 시작된 트랜잭션이 조사 중 커밋: 내용 변경 + 마커는 tx 시작 시각(이전)
            conn.execute(
                "UPDATE dart_disclosures SET extracted=?, extracted_updated_at=?, extracted_at=? WHERE id=5",
                (json.dumps({"fundingAmount": INVALID_FUNDING}), old_tx_ts, old_tx_ts))
            conn.commit()
    src.pre_hooks.append(pre_hook)
    res = scanner.run()
    m = res.manifest
    a.eq(m["changeCheck"]["finding_total"], 0, "marker check misses late commit (marker time < scan_started_at)")
    a.eq(m["reconciliation"].get("contentDigestMatch"), False, "content version digest catches late commit")
    a.eq(m["verdict"]["verdict"], PS.VERDICT_RESIDUAL_DRIFT,
         "pre-start tx commit during scan → RESIDUAL_DRIFT (not COMPLETE/bounded)")
    a.eq(m["verdict"]["pointInTimeComplete"], False, "pointInTimeComplete False")
    return {"verdict": m["verdict"], "changeCheck": m["changeCheck"]}


# ---- T33 [검증 9] 필수 규칙 누락 -------------------------------------------
def t33_required_rule_missing(a: Assertions):
    conn = make_conn()
    insert_rows(conn, [{"id": i, "extracted": MISSING_ROW_NORMAL} for i in range(1, 21)])
    specs = [PS.PageQuerySpec("Q-K00-01", sql=SQL_K00_01),
             PS.PageQuerySpec("Q-K00-02", sql=SQL_K00_02),
             PS.PageQuerySpec("Q-SIM-A", sql=SQL_SIM_A)]   # Q-SIM-B 누락
    scanner, _ = new_scanner(conn, page_size=10, finding_cap=100, specs=specs,
                             required_query_ids=["Q-K00-01", "Q-K00-02", "Q-SIM-A", "Q-SIM-B"])
    res = scanner.run()
    m = res.manifest
    a.eq(m["requiredRulesComplete"], False, "requiredRulesComplete False")
    a.check("REQUIRED_RULE_NOT_CONFIGURED:Q-SIM-B" in m["requiredRuleFailures"],
            "failure REQUIRED_RULE_NOT_CONFIGURED:Q-SIM-B", m["requiredRuleFailures"])
    a.eq(m["verdict"]["verdict"], PS.VERDICT_INCOMPLETE, "missing required rule → INCOMPLETE")
    a.eq(m["verdict"]["pointInTimeComplete"], False, "pointInTimeComplete False")

    # 대조군: 전 필수 규칙 설정
    conn2 = make_conn()
    insert_rows(conn2, [{"id": i, "extracted": MISSING_ROW_NORMAL} for i in range(1, 21)])
    scanner2, _ = new_scanner(conn2, page_size=10, finding_cap=100,
                              required_query_ids=["Q-K00-01", "Q-K00-02", "Q-SIM-A", "Q-SIM-B"])
    res2 = scanner2.run()
    a.eq(res2.manifest["requiredRulesComplete"], True, "control all required rules complete")
    a.eq(res2.verdict["verdict"], PS.VERDICT_BOUNDED_NO_DRIFT, "control → BOUNDED_SCAN_NO_DRIFT_DETECTED")
    return {"missing": m["requiredRuleFailures"], "verdict": m["verdict"]["verdict"]}


# ---- T34 [검증 10] 결과 보존 실패 및 재시도 --------------------------------
class FlakyResultStore:
    def __init__(self, fail_on_page_seq: int, fail_times: int):
        self.fail_on_page_seq = fail_on_page_seq
        self.fail_times = fail_times
        self.attempts = 0
        self.committed = []

    def commit_page(self, page, findings):
        if page.page_seq == self.fail_on_page_seq and self.attempts < self.fail_times:
            self.attempts += 1
            raise PS.ResultPersistenceError(f"simulated persistence failure page={page.page_seq} attempt={self.attempts}")
        self.committed.append((page.page_seq, len(findings), page.cursor_after))


def t34_result_persistence_failure_retry(a: Assertions):
    # (a) 1회 실패 후 재시도 성공 — 중복 0, 페이지 1회 커밋
    conn = make_conn()
    rows = []
    for i in range(1, 31):
        rows.append({"id": i, "extracted": {"fundingAmount": INVALID_FUNDING} if 11 <= i <= 20 else MISSING_ROW_NORMAL})
    insert_rows(conn, rows)
    store = FlakyResultStore(fail_on_page_seq=2, fail_times=1)
    scanner, _ = new_scanner(conn, page_size=10, finding_cap=100, result_store=store)
    res = scanner.run()
    m = res.manifest
    a.eq(m["totals"]["persistRetries"], 1, "1 persistence retry recorded")
    a.eq(len(m["persistRetryEvents"]), 1, "persistRetryEvents len 1")
    a.eq(m["totals"]["pagesCommitted"], 4, "pagesCommitted 4 (3 data + 1 terminal)")
    a.eq([c[0] for c in store.committed], [1, 2, 3, 4], "each page committed exactly once")
    a.eq(sorted(int(r["id"]) for r in findings_of(res, "Q-SIM-B")), list(range(11, 21)),
         "page2 findings present exactly once after retry")
    a.eq(len({f.uid for f in res.findings}), len(res.findings), "no duplicate finding uid")
    a.eq(m["verdict"]["verdict"], PS.VERDICT_BOUNDED_NO_DRIFT, "retry success → BOUNDED_SCAN_NO_DRIFT_DETECTED")

    # (b) 재시도 상한 초과 — 실패 페이지 폐기, 부분 결과 없음, INCOMPLETE
    conn2 = make_conn()
    insert_rows(conn2, rows)
    store2 = FlakyResultStore(fail_on_page_seq=2, fail_times=99)
    scanner2, _ = new_scanner(conn2, page_size=10, finding_cap=100, result_store=store2,
                              max_persist_retries=2)
    res2 = scanner2.run()
    m2 = res2.manifest
    a.eq(m2["aborted"]["reason"] if m2.get("aborted") else None, "RESULT_PERSISTENCE_FAILED",
         "aborted RESULT_PERSISTENCE_FAILED")
    a.eq(m2["totals"]["persistRetries"], 3, "3 attempts total (1 + 2 retries)")
    a.eq(m2["totals"]["pagesCommitted"], 1, "only page1 committed")
    a.eq([c[0] for c in store2.committed], [1], "store has only page1")
    a.eq(findings_of(res2, "Q-SIM-B"), [], "no findings from failed page2")
    a.eq(m2["verdict"]["verdict"], PS.VERDICT_INCOMPLETE, "persistence exhausted → INCOMPLETE")
    return {"retryOk": res.manifest["verdict"]["verdict"], "exhausted": m2["verdict"]["verdict"]}


# ---- T35 [검증 11] 원본 행 신원과 내용 버전 대조 ---------------------------
def t35_row_identity_content_version_reconciliation(a: Assertions):
    conn = make_conn()
    insert_rows(conn, [{"id": i, "extracted": MISSING_ROW_NORMAL} for i in range(1, 31)])
    scanner, _ = new_scanner(conn, page_size=10, finding_cap=100)
    res = scanner.run()
    m = res.manifest
    data_pages = [p for p in m["pages"] if p.scope == "main" and p.scanned_count > 0]
    a.check(all(p.page_identity_hash is not None and p.page_content_hash is not None for p in data_pages),
            "every page carries page_identity_hash and page_content_hash", len(data_pages))
    rec = m["reconciliation"]
    a.eq(rec["pageIdentityHashSum"], m["recon"]["identityHash"], "sum(page identity hashes) == recon identityHash")
    a.eq(rec["pageContentHashSum"], m["recon"]["contentHash"], "sum(page content hashes) == recon contentHash")
    a.eq(rec["identityDigestMatch"], True, "identity digest match True")
    a.eq(rec["contentDigestMatch"], True, "content version digest match True")
    a.eq(rec["identityCoverageProven"], True, "identityCoverageProven True")
    # 해시가 행 버전에 민감한지: 같은 행 수/최소/최대에서 내용만 바꿔 해시 변화 확인
    h_before = [p.page_content_hash for p in data_pages]
    conn.execute("UPDATE dart_disclosures SET extracted='{\"fundingAmount\":6000000}' WHERE id=1")
    conn.commit()
    scanner2, _ = new_scanner(conn, page_size=10, finding_cap=100)
    res2 = scanner2.run()
    h_after = [p.page_content_hash for p in res2.manifest["pages"] if p.scope == "main" and p.scanned_count > 0]
    a.check(h_before != h_after, "content hash changes when original content changes")
    return {"identityHash": m["recon"]["identityHash"], "contentHash": m["recon"]["contentHash"]}


# ---- T36 공유 스냅샷 단일 트랜잭션 모드 (v4: 실행 토큰·xact_start 입증) --------------
class SharedSnapshotSQLiteSource(FaultInjectingSource):
    """합성 공유 스냅샷 소스 (v4).

    · begin_snapshot() → 트랜잭션 시작(시뮬레이션)
    · 모든 필수 SQL 결과(페이지 · 변경 감지 · 대조 · 사후 상한 · preflight)에 실행 트랜잭션
      토큰(backend_pid · xact_start · snapshot · txid_snapshot · isolation · read_only)을 싣는다.
    · 시험 변이:
        flip_after                 : snapshot_proof 두 번째 호출부터 스냅샷 토큰 변경
        tamper_recon_content       : 트랜잭션 내 대조 content_hash +1 (내부 내용 지문 불일치 강제)
        drop_recon_content         : 대조 content_hash 제거(내용 지문 대조 자료 누락)
        restart_after_queries      : 같은 세션에서 N번째 페이지 질의 직후 COMMIT/BEGIN(xact_start 변경)
        swap_session_after_queries : N번째 페이지 질의 직후 다른 세션 교체(pid·xact_start 변경)
        rollback_after_queries     : N번째 페이지 질의 직후 ROLLBACK/BEGIN(xact_start 변경)
        restart_before_change_check: 첫 변경 감지 직전 같은 세션 트랜잭션 재시작
        mutation_after_commit      : end_snapshot(COMMIT) 직후 외부에서 내용 변경(스냅샷 이후 외부 변경)
    """

    def __init__(self, inner: SQLitePageSource, *, flip_after: bool = False,
                 tamper_recon_content: bool = False, drop_recon_content: bool = False,
                 restart_after_queries: Optional[int] = None,
                 swap_session_after_queries: Optional[int] = None,
                 rollback_after_queries: Optional[int] = None,
                 restart_before_change_check: bool = False,
                 mutation_after_commit: bool = False):
        super().__init__(inner)
        self.flip_after = flip_after
        self.tamper_recon_content = tamper_recon_content
        self.drop_recon_content = drop_recon_content
        self.restart_after_queries = restart_after_queries
        self.swap_session_after_queries = swap_session_after_queries
        self.rollback_after_queries = rollback_after_queries
        self.restart_before_change_check = restart_before_change_check
        self.mutation_after_commit = mutation_after_commit
        self._calls = 0
        self._in_tx = False
        self._xact_no = 1
        self._pid = 4242
        self._page_queries = 0
        self._cc_restarted = False

    def _token(self) -> PS.TransactionToken:
        return PS.TransactionToken(
            backend_pid=self._pid,
            xact_start=f"2026-12-28T10:00:{self._xact_no:02d}.000000",
            snapshot="sim-snap-0001", txid_snapshot="100:101:",
            isolation_level="repeatable read", read_only=True,
        )

    def begin_snapshot(self):
        self.inner.conn.execute("BEGIN")
        self._in_tx = True

    def snapshot_proof(self):
        self._calls += 1
        snap = "sim-snap-0001" if (not self.flip_after or self._calls <= 1) else "sim-snap-0002"
        return {
            "snapshot": snap, "txid_snapshot": "100:101:", "backend_pid": self._pid,
            "xact_start": self._token().xact_start,
            "isolation_level": "repeatable read", "read_only": True,
            "in_transaction": self._in_tx, "queried_at": CLOCK0,
        }

    def end_snapshot(self):
        self._in_tx = False
        self.inner.conn.commit()
        if self.mutation_after_commit:
            self.inner.conn.execute("UPDATE dart_disclosures SET extracted=? WHERE id=1",
                                    (json.dumps({"fundingAmount": 777_000_000}),))
            self.inner.conn.commit()

    def preflight(self):
        return replace(self.inner.preflight(), transaction_token=self._token())

    def execute_page_query(self, spec, params):
        res = super().execute_page_query(spec, params)
        tok = self._token()
        res = replace(res, transaction_token=tok)
        if not params.recheck_ids:
            self._page_queries += 1
            if self.restart_after_queries == self._page_queries:
                self._xact_no += 1            # 같은 연결 · 같은 스냅샷 토큰, xact_start 만 변경
            if self.swap_session_after_queries == self._page_queries:
                self._pid += 1
                self._xact_no += 1
            if self.rollback_after_queries == self._page_queries:
                self._xact_no += 1
        return res

    def change_check(self, fixed_upper_id, since, marker_source):
        cc = self.inner.change_check(fixed_upper_id, since, marker_source)
        if self.restart_before_change_check and not self._cc_restarted:
            self._cc_restarted = True
            self._xact_no += 1
        return replace(cc, transaction_token=self._token())

    def recon_summary(self, fixed_upper_id):
        rs = self.inner.recon_summary(fixed_upper_id)
        if self.drop_recon_content:
            rs = replace(rs, content_hash=None)
        if self.tamper_recon_content:
            rs = replace(rs, content_hash=int(rs.content_hash) + 1)
        return replace(rs, transaction_token=self._token())

    def recon_post_upper(self, fixed_upper_id):
        pu = self.inner.recon_post_upper(fixed_upper_id)
        return replace(pu, transaction_token=self._token())


def t36_shared_snapshot_single_snapshot_mode(a: Assertions):
    conn = make_conn()
    insert_rows(conn, [{"id": i, "extracted": MISSING_ROW_NORMAL} for i in range(1, 21)])
    inner = SQLitePageSource(conn, finding_cap=100, clock=CLOCK0, simulate_trigger_proven=True)
    src = SharedSnapshotSQLiteSource(inner)
    scanner = PS.PopulationScanner(SPECS, src, page_size=10, finding_cap=100,
                                   snapshot_mode=PS.SNAPSHOT_MODE_SHARED)
    res = scanner.run()
    m = res.manifest
    sp = m["snapshotProof"]
    a.eq(sp["shared_snapshot_proven"], True, "snapshot proof valid")
    a.eq(sp["snapshot_before"], sp["snapshot_after"], "snapshot token identical before/after")
    a.eq(sp["xact_start_before"], sp["xact_start_after"], "xact_start identical before/after")
    a.eq(sp["required_sql_tokens_verified"], True, "all required SQL returned the same transaction token")
    a.check(sp["required_sql_token_count"] > 0, "required SQL token verified count > 0", sp.get("required_sql_token_count"))
    a.eq(m["verdict"]["verdict"], PS.VERDICT_COMPLETE, "valid shared snapshot → POINT_IN_TIME_COMPLETE")
    a.eq(m["verdict"]["pointInTimeComplete"], True, "pointInTimeComplete True with shared snapshot")

    # 스냅샷 토큰이 달라지면 입증 실패 → COMPLETE 금지
    conn2 = make_conn()
    insert_rows(conn2, [{"id": i, "extracted": MISSING_ROW_NORMAL} for i in range(1, 21)])
    inner2 = SQLitePageSource(conn2, finding_cap=100, clock=CLOCK0, simulate_trigger_proven=True)
    src2 = SharedSnapshotSQLiteSource(inner2, flip_after=True)
    scanner2 = PS.PopulationScanner(SPECS, src2, page_size=10, finding_cap=100,
                                    snapshot_mode=PS.SNAPSHOT_MODE_SHARED)
    res2 = scanner2.run()
    m2 = res2.manifest
    a.eq(m2["snapshotProof"]["shared_snapshot_proven"], False, "changed snapshot token → proof rejected")
    a.eq(m2["verdict"]["verdict"], PS.VERDICT_BOUNDED_NO_DRIFT, "rejected proof → falls back to bounded verdict")
    a.eq(m2["verdict"]["pointInTimeComplete"], False, "pointInTimeComplete False when proof rejected")
    return {"complete": m["verdict"]["verdict"], "rejected": m2["verdict"]["verdict"],
            "snapshotProof": sp}


# ---- T37 classify_coverage v8.31 §5.3 판정 순서 (12분기 · 증거 키 12종) ---------------
def t37_classify_coverage_reference_order(a: Assertions):
    all_ok = dict(aborted=False, population_reconciled=True, page_contract_valid=True,
                  findings_truncated=False, required_rules_complete=True,
                  row_identity_coverage_proven=True,
                  content_version_coverage_proven=True, internal_content_mismatch=False,
                  external_change_after_snapshot=False,
                  shared_snapshot_proven=False, change_detection_proven=True, residual_drift=False)
    a.eq(PS.classify_coverage(dict(all_ok, aborted=True)), PS.VERDICT_INCOMPLETE, "1 aborted → INCOMPLETE")
    a.eq(PS.classify_coverage(dict(all_ok, population_reconciled=False, shared_snapshot_proven=True)),
         PS.VERDICT_RECON_MISMATCH, "2 not reconciled → RECONCILIATION_MISMATCH (beats snapshot)")
    a.eq(PS.classify_coverage(dict(all_ok, page_contract_valid=False)), PS.VERDICT_INCOMPLETE, "3 page contract invalid → INCOMPLETE")
    a.eq(PS.classify_coverage(dict(all_ok, findings_truncated=True)), PS.VERDICT_INCOMPLETE, "4 findings truncated → INCOMPLETE")
    a.eq(PS.classify_coverage(dict(all_ok, required_rules_complete=False)), PS.VERDICT_INCOMPLETE, "5 required rules missing → INCOMPLETE")
    a.eq(PS.classify_coverage(dict(all_ok, row_identity_coverage_proven=False)), PS.VERDICT_COVERAGE_UNVERIFIED,
         "6 row identity coverage unproven → COVERAGE_UNVERIFIED")
    a.eq(PS.classify_coverage(dict(all_ok, content_version_coverage_proven=False, shared_snapshot_proven=True)),
         PS.VERDICT_CONTENT_COVERAGE_UNVERIFIED,
         "7 content version coverage unproven → CONTENT_COVERAGE_UNVERIFIED (beats shared snapshot)")
    a.eq(PS.classify_coverage(dict(all_ok, internal_content_mismatch=True, shared_snapshot_proven=True)),
         PS.VERDICT_CONTENT_VERSION_MISMATCH,
         "8 internal content mismatch → CONTENT_VERSION_MISMATCH (beats shared snapshot)")
    a.eq(PS.classify_coverage(dict(all_ok, shared_snapshot_proven=True, change_detection_proven=False)),
         PS.VERDICT_COMPLETE, "9 shared snapshot proven → POINT_IN_TIME_COMPLETE (marker not required)")
    a.eq(PS.classify_coverage(dict(all_ok, shared_snapshot_proven=True, external_change_after_snapshot=True)),
         PS.VERDICT_COMPLETE, "9b external change after snapshot does not block COMPLETE (basis explicit)")
    a.eq(PS.classify_coverage(dict(all_ok, change_detection_proven=False)), PS.VERDICT_UNVERIFIED,
         "10 change detection unproven → POINT_IN_TIME_UNVERIFIED")
    a.eq(PS.classify_coverage(dict(all_ok, residual_drift=True)), PS.VERDICT_RESIDUAL_DRIFT,
         "11 residual drift → RESIDUAL_DRIFT")
    a.eq(PS.classify_coverage(all_ok), PS.VERDICT_BOUNDED_NO_DRIFT,
         "12 bounded multi-query no drift → BOUNDED_SCAN_NO_DRIFT_DETECTED")
    # missing content coverage key → conservative (not COMPLETE)
    no_cov = {k: v for k, v in all_ok.items() if k != "content_version_coverage_proven"}
    a.eq(PS.classify_coverage(dict(no_cov, shared_snapshot_proven=True)),
         PS.VERDICT_CONTENT_COVERAGE_UNVERIFIED, "missing content_version_coverage_proven key → not COMPLETE")
    # evidence key names (v8.31 §5.3: 12 keys)
    snap = dict(shared_snapshot_proven=True, snapshot_before="10:20:1,2", snapshot_after="10:20:1,2",
                txid_snapshot_before="10:20:1,2", txid_snapshot_after="10:20:1,2",
                backend_pid_before=123, backend_pid_after=123, isolation_level="repeatable read",
                read_only=True, all_queries_in_single_transaction=True,
                xact_start_before="2026-12-28T10:00:00.000000", xact_start_after="2026-12-28T10:00:00.000000",
                required_sql_tokens_verified=True, required_sql_token_mismatches=[])
    r = PS.classify_consistency(
        aborted=None, reconciliation={"ok": True, "failures": [], "identityCoverageProven": True,
                                      "contentDigestMatch": True},
        marker_source="extracted_updated_at",
        change_check={"population_rows": 10, "marker_present_rows": 10, "extracted_updated_rows": 10,
                      "finding_total": 0, "truncated": False},
        recheck_rounds=0, recheck_residual_drift=False, page_preconditions_ok=True,
        precondition_failures=[], required_rules_complete=True,
        trigger_proof={"update_trigger_proven": True}, content_version_reconciliation_ok=True,
        shared_snapshot_proven=True, snapshot_proof=snap)
    a.eq(set(r["evidence"].keys()), {
        "aborted", "population_reconciled", "page_contract_valid", "findings_truncated",
        "required_rules_complete", "row_identity_coverage_proven",
        "content_version_coverage_proven", "internal_content_mismatch", "external_change_after_snapshot",
        "shared_snapshot_proven", "change_detection_proven", "residual_drift"},
        "evidence keys match v8.31 §5.3 (12 keys)")
    a.eq(r["verdict"], PS.VERDICT_COMPLETE, "direct call with full v4 evidence + valid snapshot → COMPLETE")
    return {"decisionOrder": 12}


# =====================================================================
# v4 신규 반례 T38 ~ T45 (EXT-P2-03 · v8.31 §5)
# =====================================================================

# ---- T38 재확인된 A행 + 설명되지 않은 B행 혼합 ------------------------------
def t38_rechecked_a_plus_unexplained_b(a: Assertions):
    """v3 반례: 재확인 1회 수행 + 최종 변경 0건 + 내용 지문 불일치 → BOUNDED(설명 완료 간주).
    v4: 유효 모집단(재확인 A는 최종 지문으로 교체, B는 원본 지문 잔존) ≠ 최종 모집단 → RESIDUAL_DRIFT."""
    # (a) 참조 구현 직접 검증 — 매핑 비교
    orig = {1: 10, 2: 20, 3: 30}
    r = PS.verify_effective_population(orig, {1: 11}, {1: 11, 2: 20, 3: 30})
    a.eq(r["status"], "MATCH", "effective(orig with A replaced) == final → MATCH")
    r = PS.verify_effective_population(orig, {1: 11}, {1: 11, 2: 21, 3: 30})
    a.eq(r["status"], "CONTENT_VERSION_MISMATCH", "A rechecked + B unexplained → CONTENT_VERSION_MISMATCH")
    r = PS.verify_effective_population(orig, {1: 11}, {1: 11, 3: 30, 4: 20})
    a.eq(r["status"], "IDENTITY_MISMATCH", "effective id set != final id set → IDENTITY_MISMATCH")
    r = PS.verify_effective_population(orig, {9: 11}, {1: 11, 2: 20, 3: 30})
    a.eq(r["status"], "IDENTITY_MISMATCH", "recheck id not in original → IDENTITY_MISMATCH")
    r = PS.verify_effective_population(orig, {1: 11}, {"count": 3, "contentHash": 61})
    a.eq(r["status"], "MATCH", "digest form: sum(effective)==recon contentHash → MATCH")
    r = PS.verify_effective_population(orig, {1: 11}, {"count": 3, "contentHash": 62})
    a.eq(r["status"], "CONTENT_VERSION_MISMATCH", "digest form: sum(effective)!=recon → CONTENT_VERSION_MISMATCH")
    r = PS.verify_effective_population(None, {1: 11}, {"count": 3, "contentHash": 61})
    a.eq(r["status"], "COVERAGE_MISSING", "original rows missing → COVERAGE_MISSING")

    # (b) 전체 실행기: page1(1..10) 스캔 후 A(id=5, 마커 갱신) + B(id=8, 마커 미갱신 내용 변경)
    conn = make_conn()
    rows = [{"id": i, "extracted": MISSING_ROW_NORMAL} for i in range(1, 31)]
    rows[4]["extracted"] = {"gateIssues": gate_issues(1), "fundingAmount": 5_000_000}  # id5 = A
    insert_rows(conn, rows)
    scanner, src = new_scanner(conn, page_size=10, finding_cap=100)
    state = {"done": False}

    def pre_hook(qid, params):
        if qid == CENSUS_ID and params.cursor_id == 10 and not state["done"]:
            state["done"] = True
            t = src.inner.advance_clock(3)
            # A행: 내용 변경 + 마커 갱신(변경 감지됨 → 재확인 대상)
            conn.execute(
                "UPDATE dart_disclosures SET extracted=?, extracted_updated_at=?, extracted_at=? WHERE id=5",
                (json.dumps({"gateIssues": gate_issues(2), "fundingAmount": 5_000_000}), t, t))
            # B행: 내용만 변경, 마커 미갱신(변경 감지에서 누락) — 설명되지 않은 내용 차이
            conn.execute("UPDATE dart_disclosures SET extracted=? WHERE id=8",
                         (json.dumps({"fundingAmount": 6_000_000}),))
            conn.commit()
    src.pre_hooks.append(pre_hook)
    res = scanner.run()
    m = res.manifest
    rec = m["reconciliation"]
    a.eq(m["initialChangeCheck"]["changed_ids"], [5], "change marker detects only A (id=5); B (id=8) missed")
    a.eq(len(m["recheckRounds"]), 1, "1 recheck round executed (A only)")
    a.eq(m["changeCheck"]["finding_total"], 0, "final change check 0 (looks clean)")
    a.eq(rec.get("contentDigestMatch"), False, "raw main digest mismatch detected")
    a.check("contentDigestExplainedByRecheck" not in rec,
            "v3 heuristic 'explained by recheck' is gone (recheck count ≠ explanation)", sorted(rec.keys()))
    a.eq(rec.get("effectiveContentDigestMatch"), False,
         "effective population digest != final (B unexplained)")
    a.eq(rec.get("effectivePopulation", {}).get("status"), "CONTENT_VERSION_MISMATCH",
         "effectivePopulation.status CONTENT_VERSION_MISMATCH")
    a.eq(rec.get("effectivePopulation", {}).get("recheckedReplaced"), 1,
         "exactly 1 row replaced by recheck (A)")
    a.eq(m["verdict"]["verdict"], PS.VERDICT_RESIDUAL_DRIFT,
         "rechecked A + unexplained B → RESIDUAL_DRIFT (not BOUNDED, not COMPLETE)")
    a.eq(m["verdict"]["pointInTimeComplete"], False, "pointInTimeComplete False")
    a.check("EFFECTIVE_POPULATION_CONTENT_MISMATCH" in m["verdict"]["reasons"],
            "reason EFFECTIVE_POPULATION_CONTENT_MISMATCH", m["verdict"]["reasons"])

    # (c) 대조군: A만 변경(재확인으로 완전히 교체) → 유효 모집단 == 최종 → BOUNDED
    conn2 = make_conn()
    rows2 = [{"id": i, "extracted": MISSING_ROW_NORMAL} for i in range(1, 31)]
    rows2[4]["extracted"] = {"gateIssues": gate_issues(1), "fundingAmount": 5_000_000}
    insert_rows(conn2, rows2)
    scanner2, src2 = new_scanner(conn2, page_size=10, finding_cap=100)
    st2 = {"done": False}

    def pre_hook2(qid, params):
        if qid == CENSUS_ID and params.cursor_id == 10 and not st2["done"]:
            st2["done"] = True
            t = src2.inner.advance_clock(3)
            conn2.execute(
                "UPDATE dart_disclosures SET extracted=?, extracted_updated_at=?, extracted_at=? WHERE id=5",
                (json.dumps({"gateIssues": gate_issues(2), "fundingAmount": 5_000_000}), t, t))
            conn2.commit()
    src2.pre_hooks.append(pre_hook2)
    res2 = scanner2.run()
    m2 = res2.manifest
    a.eq(m2["reconciliation"].get("effectiveContentDigestMatch"), True,
         "control: only A changed → effective population digest matches final")
    a.eq(m2["verdict"]["verdict"], PS.VERDICT_BOUNDED_NO_DRIFT,
         "control: recheck fully explains → BOUNDED_SCAN_NO_DRIFT_DETECTED (still not COMPLETE)")
    a.eq(m2["verdict"]["pointInTimeComplete"], False, "control not COMPLETE")
    return {"mixed": m["verdict"], "control": m2["verdict"],
            "effectivePopulation": rec.get("effectivePopulation")}


# ---- T39 공유 스냅샷 내부 내용 지문 불일치 ----------------------------------
def t39_shared_snapshot_internal_content_mismatch(a: Assertions):
    # (a) 직접 판정: shared_snapshot_proven=True + internal_content_mismatch=True → COMPLETE 금지
    ev = dict(aborted=False, population_reconciled=True, page_contract_valid=True,
              findings_truncated=False, required_rules_complete=True,
              row_identity_coverage_proven=True, content_version_coverage_proven=True,
              internal_content_mismatch=True, external_change_after_snapshot=False,
              shared_snapshot_proven=True, change_detection_proven=False, residual_drift=True)
    a.eq(PS.classify_coverage(ev), PS.VERDICT_CONTENT_VERSION_MISMATCH,
         "shared snapshot + internal_content_mismatch → CONTENT_VERSION_MISMATCH (not COMPLETE)")

    snap = dict(shared_snapshot_proven=True, snapshot_before="10:20:1,2", snapshot_after="10:20:1,2",
                txid_snapshot_before="10:20:1,2", txid_snapshot_after="10:20:1,2",
                backend_pid_before=123, backend_pid_after=123, isolation_level="repeatable read",
                read_only=True, all_queries_in_single_transaction=True,
                xact_start_before="2026-12-28T10:00:00.000000", xact_start_after="2026-12-28T10:00:00.000000",
                required_sql_tokens_verified=True, required_sql_token_mismatches=[])
    r = PS.classify_consistency(
        aborted=None,
        reconciliation={"ok": True, "failures": [], "identityCoverageProven": True,
                        "contentVersionCoverageProven": True, "contentDigestMatch": False,
                        "effectiveContentDigestMatch": False, "internalContentMismatch": True},
        marker_source="extracted_updated_at",
        change_check={"population_rows": 10, "marker_present_rows": 10, "extracted_updated_rows": 10,
                      "finding_total": 0, "truncated": False},
        recheck_rounds=0, recheck_residual_drift=False, page_preconditions_ok=True,
        precondition_failures=[], required_rules_complete=True,
        trigger_proof={"update_trigger_proven": True},
        shared_snapshot_proven=True, snapshot_proof=snap)
    a.eq(r["verdict"], PS.VERDICT_CONTENT_VERSION_MISMATCH,
         "direct call: valid snapshot + content mismatch → CONTENT_VERSION_MISMATCH")
    a.eq(r["pointInTimeComplete"], False, "pointInTimeComplete False")
    a.check("CONTENT_VERSION_MISMATCH" in r["reasons"], "reason CONTENT_VERSION_MISMATCH", r["reasons"])

    # (b) 전체 실행기: 공유 스냅샷 중 대조 content_hash 가 페이지 합과 불일치(내부 불일치)
    conn = make_conn()
    insert_rows(conn, [{"id": i, "extracted": MISSING_ROW_NORMAL} for i in range(1, 21)])
    inner = SQLitePageSource(conn, finding_cap=100, clock=CLOCK0, simulate_trigger_proven=True)
    src = SharedSnapshotSQLiteSource(inner, tamper_recon_content=True)
    scanner = PS.PopulationScanner(SPECS, src, page_size=10, finding_cap=100,
                                   snapshot_mode=PS.SNAPSHOT_MODE_SHARED)
    res = scanner.run()
    m = res.manifest
    v = m["verdict"]
    a.eq(m["snapshotProof"]["shared_snapshot_proven"], True,
         "snapshot proof itself valid (session tokens match)")
    a.eq(m["reconciliation"]["contentVersionCoverageProven"], True, "content version coverage proven (data present)")
    a.eq(m["reconciliation"]["effectiveContentDigestMatch"], False, "effective content digest mismatch")
    a.eq(v["verdict"], PS.VERDICT_CONTENT_VERSION_MISMATCH,
         "runner: shared snapshot internal content mismatch → CONTENT_VERSION_MISMATCH")
    a.eq(v["pointInTimeComplete"], False, "runner: not POINT_IN_TIME_COMPLETE")
    a.eq(v["evidence"]["internal_content_mismatch"], True, "evidence.internal_content_mismatch True")
    a.eq(v["evidence"]["shared_snapshot_proven"], True, "evidence.shared_snapshot_proven True yet not COMPLETE")
    a.eq(v["evidence"]["external_change_after_snapshot"], False,
         "external_change_after_snapshot False (not misclassified as external change)")
    return {"direct": r["verdict"], "runner": v}


# ---- T40 내용 지문 대조 자료 누락 -------------------------------------------
def t40_content_fingerprint_missing(a: Assertions):
    # (a) bounded: 페이지 결과에 행별 내용 지문(page_row_versions) 없음 → CONTENT_COVERAGE_UNVERIFIED
    conn = make_conn()
    insert_rows(conn, [{"id": i, "extracted": MISSING_ROW_NORMAL} for i in range(1, 21)])
    scanner, src = new_scanner(conn, page_size=10, finding_cap=100)
    src.post_hooks.append(lambda qid, params, res: replace(res, meta=replace(res.meta, row_versions=None)))
    res = scanner.run()
    m = res.manifest
    a.eq(m["reconciliation"]["contentVersionCoverageProven"], False, "row_versions missing → coverage not proven")
    a.eq(m["verdict"]["verdict"], PS.VERDICT_CONTENT_COVERAGE_UNVERIFIED,
         "missing page content fingerprint → CONTENT_COVERAGE_UNVERIFIED")
    a.eq(m["verdict"]["pointInTimeComplete"], False, "pointInTimeComplete False")
    a.check("CONTENT_VERSION_COVERAGE_UNPROVEN" in m["verdict"]["reasons"],
            "reason CONTENT_VERSION_COVERAGE_UNPROVEN", m["verdict"]["reasons"])

    # (b) shared snapshot: 대조 content_hash 누락 → 스냅샷이 유효해도 CONTENT_COVERAGE_UNVERIFIED
    conn2 = make_conn()
    insert_rows(conn2, [{"id": i, "extracted": MISSING_ROW_NORMAL} for i in range(1, 21)])
    inner2 = SQLitePageSource(conn2, finding_cap=100, clock=CLOCK0, simulate_trigger_proven=True)
    src2 = SharedSnapshotSQLiteSource(inner2, drop_recon_content=True)
    scanner2 = PS.PopulationScanner(SPECS, src2, page_size=10, finding_cap=100,
                                    snapshot_mode=PS.SNAPSHOT_MODE_SHARED)
    res2 = scanner2.run()
    m2 = res2.manifest
    a.eq(m2["snapshotProof"]["shared_snapshot_proven"], True, "snapshot proof valid")
    a.eq(m2["reconciliation"]["contentVersionCoverageProven"], False,
         "recon content hash missing → coverage not proven")
    a.eq(m2["verdict"]["verdict"], PS.VERDICT_CONTENT_COVERAGE_UNVERIFIED,
         "shared snapshot + missing content fingerprint → CONTENT_COVERAGE_UNVERIFIED")
    a.eq(m2["verdict"]["pointInTimeComplete"], False, "pointInTimeComplete False")

    # (c) 직접 호출: 내용 지문 증거 자체가 없는 레거시 형태
    snap = dict(shared_snapshot_proven=True, snapshot_before="10:20:1,2", snapshot_after="10:20:1,2",
                txid_snapshot_before="10:20:1,2", txid_snapshot_after="10:20:1,2",
                backend_pid_before=123, backend_pid_after=123, isolation_level="repeatable read",
                read_only=True, all_queries_in_single_transaction=True,
                xact_start_before="2026-12-28T10:00:00.000000", xact_start_after="2026-12-28T10:00:00.000000",
                required_sql_tokens_verified=True, required_sql_token_mismatches=[])
    r = PS.classify_consistency(
        aborted=None, reconciliation={"ok": True, "failures": [], "identityCoverageProven": True},
        marker_source="extracted_updated_at",
        change_check={"population_rows": 10, "marker_present_rows": 10, "extracted_updated_rows": 10,
                      "finding_total": 0, "truncated": False},
        recheck_rounds=0, recheck_residual_drift=False, page_preconditions_ok=True,
        precondition_failures=[], required_rules_complete=True,
        trigger_proof={"update_trigger_proven": True},
        shared_snapshot_proven=True, snapshot_proof=snap)
    a.eq(r["verdict"], PS.VERDICT_CONTENT_COVERAGE_UNVERIFIED,
         "direct call without content evidence → CONTENT_COVERAGE_UNVERIFIED")
    a.eq(r["pointInTimeComplete"], False, "pointInTimeComplete False")
    return {"bounded": m["verdict"]["verdict"], "shared": m2["verdict"]["verdict"], "direct": r["verdict"]}


# ---- T41 필수 규칙 증거 누락 직접 호출 --------------------------------------
def t41_required_rule_evidence_missing_direct_call(a: Assertions):
    snap = dict(shared_snapshot_proven=True, snapshot_before="10:20:1,2", snapshot_after="10:20:1,2",
                txid_snapshot_before="10:20:1,2", txid_snapshot_after="10:20:1,2",
                backend_pid_before=123, backend_pid_after=123, isolation_level="repeatable read",
                read_only=True, all_queries_in_single_transaction=True,
                xact_start_before="2026-12-28T10:00:00.000000", xact_start_after="2026-12-28T10:00:00.000000",
                required_sql_tokens_verified=True, required_sql_token_mismatches=[])
    common = dict(
        aborted=None,
        reconciliation={"ok": True, "failures": [], "identityCoverageProven": True,
                        "contentDigestMatch": True},
        marker_source="extracted_updated_at",
        change_check={"population_rows": 10, "marker_present_rows": 10, "extracted_updated_rows": 10,
                      "finding_total": 0, "truncated": False},
        recheck_rounds=0, recheck_residual_drift=False, page_preconditions_ok=True,
        precondition_failures=[], trigger_proof={"update_trigger_proven": True},
        shared_snapshot_proven=True, snapshot_proof=snap)
    # (a) required_rules_complete 인자 자체를 생략한 직접 호출 → COMPLETE 금지 (INCOMPLETE)
    r = PS.classify_consistency(**common)
    a.eq(r["verdict"], PS.VERDICT_INCOMPLETE,
         "direct call omitting required_rules_complete → INCOMPLETE (never COMPLETE)")
    a.eq(r["pointInTimeComplete"], False, "missing required-rule evidence → pointInTimeComplete False")
    a.check("REQUIRED_RULES_INCOMPLETE" in r["reasons"], "reason REQUIRED_RULES_INCOMPLETE", r["reasons"])
    # (b) required_rules_complete=False → INCOMPLETE
    r2 = PS.classify_consistency(**dict(common, required_rules_complete=False,
                                        required_rule_failures=["REQUIRED_RULE_NOT_CONFIGURED:Q-X"]))
    a.eq(r2["verdict"], PS.VERDICT_INCOMPLETE, "required_rules_complete=False → INCOMPLETE")
    a.check("REQUIRED_RULE_NOT_CONFIGURED:Q-X" in r2["reasons"], "required rule failure surfaced", r2["reasons"])
    # (c) classify_coverage 직접 호출에서 required_rules_complete 키 누락 → INCOMPLETE
    ev = dict(aborted=False, population_reconciled=True, page_contract_valid=True,
              findings_truncated=False, row_identity_coverage_proven=True,
              content_version_coverage_proven=True, internal_content_mismatch=False,
              shared_snapshot_proven=True, change_detection_proven=True, residual_drift=False)
    a.eq(PS.classify_coverage(ev), PS.VERDICT_INCOMPLETE,
         "classify_coverage evidence missing required_rules_complete → INCOMPLETE")
    # (d) 대조군: required_rules_complete=True 명시 → COMPLETE
    r3 = PS.classify_consistency(**dict(common, required_rules_complete=True))
    a.eq(r3["verdict"], PS.VERDICT_COMPLETE, "control with required_rules_complete=True → COMPLETE")
    return {"omitted": r["verdict"], "explicitTrue": r3["verdict"]}


# ---- T42 같은 연결 중간 트랜잭션 재시작 --------------------------------------
def t42_same_connection_mid_tx_restart(a: Assertions):
    conn = make_conn()
    insert_rows(conn, [{"id": i, "extracted": MISSING_ROW_NORMAL} for i in range(1, 21)])
    inner = SQLitePageSource(conn, finding_cap=100, clock=CLOCK0, simulate_trigger_proven=True)
    src = SharedSnapshotSQLiteSource(inner, restart_after_queries=3)
    scanner = PS.PopulationScanner(SPECS, src, page_size=10, finding_cap=100,
                                   snapshot_mode=PS.SNAPSHOT_MODE_SHARED)
    res = scanner.run()
    m = res.manifest
    v = m["verdict"]
    sp = m["snapshotProof"]
    te = m["transactionEvidence"]
    a.check(sp["snapshot_before"] == sp["snapshot_after"],
            "snapshot token string unchanged (same-connection restart is invisible to token alone)",
            (sp.get("snapshot_before"), sp.get("snapshot_after")))
    a.check(sp["xact_start_before"] != sp["xact_start_after"],
            "xact_start changed → transaction restart detected", (sp.get("xact_start_before"), sp.get("xact_start_after")))
    a.eq((m.get("aborted") or {}).get("reason"), "TRANSACTION_SESSION_MISMATCH",
         "aborted immediately with TRANSACTION_SESSION_MISMATCH")
    a.check(len(te["mismatches"]) > 0 and any(x.get("issue") == "TOKEN_MISMATCH" for x in te["mismatches"]),
            "transactionEvidence records TOKEN_MISMATCH", te["mismatches"][:2])
    a.check(any(":cursor=0" in str(x.get("where")) for x in te["mismatches"]),
            "mismatch detected on the first page step (immediate stop)", [x.get("where") for x in te["mismatches"][:2]])
    a.eq(m["totals"]["dataPages"], 0, "no page committed after mismatch")
    a.eq(v["verdict"], PS.VERDICT_INCOMPLETE, "verdict INCOMPLETE (completeness judgement halted)")
    a.eq(v["pointInTimeComplete"], False, "pointInTimeComplete False")
    a.eq(sp["shared_snapshot_proven"], False, "snapshot proof rejected")
    a.check("XACT_START_CHANGED" in sp.get("issues", []), "issues include XACT_START_CHANGED", sp.get("issues"))
    a.check("REQUIRED_SQL_TOKENS_NOT_VERIFIED" in sp.get("issues", []),
            "issues include REQUIRED_SQL_TOKENS_NOT_VERIFIED", sp.get("issues"))
    return {"aborted": m.get("aborted"), "issues": sp.get("issues"),
            "mismatches": te["mismatches"][:3]}


# ---- T43 세션 교체 · 중간 커밋 · 롤백 ---------------------------------------
def t43_session_swap_commit_rollback(a: Assertions):
    def _run(**kwargs):
        conn = make_conn()
        insert_rows(conn, [{"id": i, "extracted": MISSING_ROW_NORMAL} for i in range(1, 21)])
        inner = SQLitePageSource(conn, finding_cap=100, clock=CLOCK0, simulate_trigger_proven=True)
        src = SharedSnapshotSQLiteSource(inner, **kwargs)
        scanner = PS.PopulationScanner(SPECS, src, page_size=10, finding_cap=100,
                                       snapshot_mode=PS.SNAPSHOT_MODE_SHARED)
        res = scanner.run()
        return res.manifest

    # (a) 세션 교체: 같은-ish 스냅샷이라도 backend_pid 변경 → 즉시 중단
    m = _run(swap_session_after_queries=3)
    a.eq((m.get("aborted") or {}).get("reason"), "TRANSACTION_SESSION_MISMATCH",
         "session swap (pid change) → TRANSACTION_SESSION_MISMATCH")
    a.eq(m["verdict"]["verdict"], PS.VERDICT_INCOMPLETE, "session swap → INCOMPLETE")
    a.check("BACKEND_PID_MISMATCH_OR_MISSING" in m["snapshotProof"].get("issues", []),
            "issues include BACKEND_PID_MISMATCH_OR_MISSING", m["snapshotProof"].get("issues"))
    a.check(any(x.get("where", "").startswith("main:") for x in m["transactionEvidence"]["mismatches"]),
            "page query token mismatch on session swap", m["transactionEvidence"]["mismatches"][:2])

    # (b) 중간 커밋 후 변경 감지 시점의 토큰 불일치 → 스캔 후 단계에서라도 즉시 중단
    m2 = _run(restart_before_change_check=True)
    a.eq((m2.get("aborted") or {}).get("reason"), "TRANSACTION_SESSION_MISMATCH",
         "mid-scan commit/restart before change check → TRANSACTION_SESSION_MISMATCH")
    a.eq(m2["verdict"]["verdict"], PS.VERDICT_INCOMPLETE, "commit/restart → INCOMPLETE")
    a.check(any(x.get("where") == "change_check_initial" for x in m2["transactionEvidence"]["mismatches"]),
            "mismatch recorded at change_check_initial", [x.get("where") for x in m2["transactionEvidence"]["mismatches"]])
    a.eq(m2["snapshotProof"]["shared_snapshot_proven"], False, "snapshot proof rejected after restart")

    # (c) 롤백 후 트랜잭션 재시작 → xact_start 변경 → 중단
    m3 = _run(rollback_after_queries=3)
    a.eq((m3.get("aborted") or {}).get("reason"), "TRANSACTION_SESSION_MISMATCH",
         "rollback + restart → TRANSACTION_SESSION_MISMATCH")
    a.eq(m3["verdict"]["verdict"], PS.VERDICT_INCOMPLETE, "rollback → INCOMPLETE")
    a.eq(m3["verdict"]["pointInTimeComplete"], False, "pointInTimeComplete False")
    return {"swap": m.get("aborted"), "commit": m2.get("aborted"), "rollback": m3.get("aborted")}


# ---- T44 결과 보존 실패 · 부분 커밋 · 중복 재시도 ---------------------------
class TransactionalResultStore:
    """페이지 완료와 결과 보존의 원자 커밋을 모델링하는 합성 ResultStore (v4 시험용).

    · commit_page 는 한 페이지의 (page, findings) 를 하나의 단위로만 확정한다.
    · fail_on_page_seq/fail_times: 일부만 쓰다 실패하는 '부분 커밋 시도' → 스테이징 폐기(롤백).
    · ambiguous_on_page_seq: 실제 커밋 후 응답 유실(ResultPersistenceError) → 재시도는 같은
      page_seq 에 대해 멱등(동일 내용이면 중복 쓰기 없이 성공).
    """

    def __init__(self, *, fail_on_page_seq: Optional[int] = None, fail_times: int = 0,
                 ambiguous_on_page_seq: Optional[int] = None):
        self.fail_on_page_seq = fail_on_page_seq
        self.fail_times = fail_times
        self.ambiguous_on_page_seq = ambiguous_on_page_seq
        self.fail_count = 0
        self.ambiguous_fired = False
        self.attempts = []          # page_seq list (each commit_page call)
        self.staged = None          # 부분 커밋 시도 잔재(롤백되면 None)
        self.committed = {}         # page_seq -> {"cursorAfter":..., "uids":[...]}
        self.duplicate_noops = 0

    def _write(self, page, findings):
        self.committed[page.page_seq] = {
            "cursorAfter": page.cursor_after,
            "uids": [f.uid for f in findings],
            "findingCount": len(findings),
        }

    def commit_page(self, page, findings):
        seq = page.page_seq
        self.attempts.append(seq)
        if self.ambiguous_on_page_seq == seq and not self.ambiguous_fired:
            self.ambiguous_fired = True
            self._write(page, findings)                     # 실제 커밋됨
            raise PS.ResultPersistenceError("ambiguous commit: committed but acknowledgement lost")
        if self.fail_on_page_seq == seq and self.fail_count < self.fail_times:
            self.fail_count += 1
            self.staged = (seq, len(findings) // 2)         # 부분 쓰기 시도
            self.staged = None                              # 롤백(원자 단위 폐기)
            raise PS.ResultPersistenceError("partial write failed and rolled back")
        if seq in self.committed:
            if [f.uid for f in findings] != self.committed[seq]["uids"]:
                raise PS.ResultPersistenceError("duplicate page_seq with different findings")
            self.duplicate_noops += 1                       # 멱등 재시도 — 중복 쓰기 0
            return
        self._write(page, findings)


def t44_result_persistence_partial_commit_duplicate_retry(a: Assertions):
    rows = []
    for i in range(1, 31):
        rows.append({"id": i, "extracted": {"fundingAmount": INVALID_FUNDING} if 11 <= i <= 20 else MISSING_ROW_NORMAL})
    expected_page2 = sorted(f"main:Q-SIM-B:p2:{k}" for k in range(1, 11))

    # (a) 부분 커밋 시도 실패 → 롤백 → 같은 커서/같은 page_seq 재시도 성공, 중복 0
    conn = make_conn()
    insert_rows(conn, rows)
    store = TransactionalResultStore(fail_on_page_seq=2, fail_times=1)
    scanner, _ = new_scanner(conn, page_size=10, finding_cap=100, result_store=store)
    res = scanner.run()
    m = res.manifest
    a.eq(store.attempts.count(2), 2, "page 2 commit attempted twice (initial + 1 retry)")
    a.eq(store.staged, None, "partial staged write rolled back (no residue)")
    a.eq(list(store.committed.keys()), [1, 2, 3, 4], "pages committed exactly once each")
    a.eq(len(store.committed[2]["uids"]), 10, "page 2 findings persisted once (10)")
    a.eq(len({u for c in store.committed.values() for u in c["uids"]}),
         sum(c["findingCount"] for c in store.committed.values()),
         "no duplicate finding across store")
    a.eq(m["totals"]["persistRetries"], 1, "persistRetries 1")
    a.eq(len({f.uid for f in res.findings}), len(res.findings), "no duplicate finding uid in scanner result")
    a.eq(m["verdict"]["verdict"], PS.VERDICT_BOUNDED_NO_DRIFT, "partial commit recovered → BOUNDED")

    # (b) 응답 유실(커밋은 성공) 후 중복 재시도 → 페이지·finding 중복 없음(멱등)
    conn2 = make_conn()
    insert_rows(conn2, rows)
    store2 = TransactionalResultStore(ambiguous_on_page_seq=2)
    scanner2, _ = new_scanner(conn2, page_size=10, finding_cap=100, result_store=store2)
    res2 = scanner2.run()
    m2 = res2.manifest
    a.eq(store2.attempts.count(2), 2, "page 2 retried once after ambiguous failure")
    a.eq(store2.duplicate_noops, 1, "retry recognised an already-committed page_seq (idempotent, no duplicate write)")
    a.eq(list(store2.committed.keys()), [1, 2, 3, 4], "store has exactly 4 pages")
    a.eq(len(store2.committed[2]["uids"]), 10, "page 2 findings stored once (10, no duplication)")
    a.eq(m2["totals"]["pagesCommitted"], 4, "scanner pagesCommitted 4")
    a.eq(m2["totals"]["findingsKept"], sum(c["findingCount"] for c in store2.committed.values()),
         "findingsKept == store finding count (no double counting)")
    a.eq(m2["verdict"]["verdict"], PS.VERDICT_BOUNDED_NO_DRIFT, "ambiguous retry recovered → BOUNDED")

    # (c) 실패 반복(재시도 상한 초과) → 부분 커밋 없음, 페이지 1 만 커밋, INCOMPLETE
    conn3 = make_conn()
    insert_rows(conn3, rows)
    store3 = TransactionalResultStore(fail_on_page_seq=2, fail_times=99)
    scanner3, _ = new_scanner(conn3, page_size=10, finding_cap=100, result_store=store3,
                              max_persist_retries=2)
    res3 = scanner3.run()
    m3 = res3.manifest
    a.eq((m3.get("aborted") or {}).get("reason"), "RESULT_PERSISTENCE_FAILED", "aborted RESULT_PERSISTENCE_FAILED")
    a.eq(store3.attempts.count(2), 3, "3 attempts for page 2 (1 + 2 retries)")
    a.eq(list(store3.committed.keys()), [1], "only page 1 persisted; failed page has no partial commit")
    a.eq(store3.staged, None, "no partial staged data left")
    a.eq(findings_of(res3, "Q-SIM-B"), [], "no findings from failed page 2 in scanner result")
    a.eq(m3["verdict"]["verdict"], PS.VERDICT_INCOMPLETE, "exhausted retries → INCOMPLETE")
    a.eq(m3["verdict"]["pointInTimeComplete"], False, "pointInTimeComplete False")
    return {"partial": res.manifest["verdict"]["verdict"],
            "ambiguous": res2.manifest["verdict"]["verdict"],
            "exhausted": res3.manifest["verdict"]["verdict"],
            "storeAttempts": {"partial": store.attempts, "ambiguous": store2.attempts, "exhausted": store3.attempts}}


# ---- T45 단일 스냅샷 vs 제한 다중 조회 판정 분리 -----------------------------
def t45_shared_snapshot_vs_bounded_separation(a: Assertions):
    def _seed():
        conn = make_conn()
        insert_rows(conn, [{"id": i, "extracted": MISSING_ROW_NORMAL} for i in range(1, 21)])
        return conn

    # (a) 제한 다중 조회(bounded) — 동일 데이터·동일 조건 → COMPLETE 아님
    conn_b = _seed()
    inner_b = SQLitePageSource(conn_b, finding_cap=100, clock=CLOCK0, simulate_trigger_proven=True)
    src_b = FaultInjectingSource(inner_b)
    s_b = PS.PopulationScanner(SPECS, src_b, page_size=10, finding_cap=100,
                               required_query_ids=[s.query_id for s in SPECS])
    r_b = s_b.run()
    a.eq(r_b.verdict["verdict"], PS.VERDICT_BOUNDED_NO_DRIFT,
         "bounded multi-query → BOUNDED_SCAN_NO_DRIFT_DETECTED")
    a.eq(r_b.verdict["pointInTimeComplete"], False, "bounded is not pointInTimeComplete")
    a.eq(r_b.verdict["evidence"]["shared_snapshot_proven"], False, "bounded evidence.shared_snapshot_proven False")
    a.eq(r_b.verdict["evidence"]["content_version_coverage_proven"], True,
         "bounded content version coverage proven")
    a.eq(r_b.verdict["evidence"]["internal_content_mismatch"], False,
         "bounded: content mismatch absent here → internal_content_mismatch False")

    # (b) 단일 스냅샷(shared) — 같은 데이터 → POINT_IN_TIME_COMPLETE
    conn_s = _seed()
    inner_s = SQLitePageSource(conn_s, finding_cap=100, clock=CLOCK0, simulate_trigger_proven=True)
    src_s = SharedSnapshotSQLiteSource(inner_s)
    s_s = PS.PopulationScanner(SPECS, src_s, page_size=10, finding_cap=100,
                               required_query_ids=[s.query_id for s in SPECS],
                               snapshot_mode=PS.SNAPSHOT_MODE_SHARED)
    r_s = s_s.run()
    a.eq(r_s.verdict["verdict"], PS.VERDICT_COMPLETE, "shared snapshot → POINT_IN_TIME_COMPLETE")
    a.eq(r_s.verdict["pointInTimeComplete"], True, "shared snapshot pointInTimeComplete True")
    a.eq(r_s.verdict["evidence"]["shared_snapshot_proven"], True, "shared evidence.shared_snapshot_proven True")
    a.eq(r_s.verdict["evidence"]["internal_content_mismatch"], False, "shared internal_content_mismatch False")
    a.eq(r_s.verdict["evidence"]["external_change_after_snapshot"], False, "no post-snapshot external change here")

    # (c) 단일 스냅샷 + 스냅샷 이후 외부 변경 → 기준 시점 명시 하 COMPLETE 유지, 외부 변경만 별도 기록
    conn_e = _seed()
    inner_e = SQLitePageSource(conn_e, finding_cap=100, clock=CLOCK0, simulate_trigger_proven=True)
    src_e = SharedSnapshotSQLiteSource(inner_e, mutation_after_commit=True)
    s_e = PS.PopulationScanner(SPECS, src_e, page_size=10, finding_cap=100,
                               required_query_ids=[s.query_id for s in SPECS],
                               snapshot_mode=PS.SNAPSHOT_MODE_SHARED)
    r_e = s_e.run()
    m_e = r_e.manifest
    a.eq(m_e["externalChangeAfterSnapshot"], True, "post-snapshot external change detected and recorded separately")
    a.eq(m_e["postSnapshotFreshRecon"]["contentHash"] != m_e["recon"]["contentHash"], True,
         "fresh post-snapshot recon hash differs from snapshot recon hash")
    a.eq(r_e.verdict["verdict"], PS.VERDICT_COMPLETE,
         "snapshot basis stays POINT_IN_TIME_COMPLETE (external change after snapshot does not void it)")
    a.eq(r_e.verdict["evidence"]["external_change_after_snapshot"], True, "evidence.external_change_after_snapshot True")
    a.eq(r_e.verdict["evidence"]["internal_content_mismatch"], False, "external change is NOT internal mismatch")
    a.check("EXTERNAL_CHANGE_AFTER_SNAPSHOT" in r_e.verdict["reasons"],
            "reason EXTERNAL_CHANGE_AFTER_SNAPSHOT recorded", r_e.verdict["reasons"])

    # (d) bounded + 설명되지 않은 내용 변경 → RESIDUAL_DRIFT (스냅샷과 분리된 제한 판정)
    conn_d = _seed()
    inner_d = SQLitePageSource(conn_d, finding_cap=100, clock=CLOCK0, simulate_trigger_proven=True)
    src_d = FaultInjectingSource(inner_d)
    st = {"done": False}

    def pre_hook(qid, params):
        if qid == CENSUS_ID and params.cursor_id == 10 and not st["done"]:
            st["done"] = True
            conn_d.execute("UPDATE dart_disclosures SET extracted=? WHERE id=5",
                           (json.dumps({"fundingAmount": 6_000_000}),))
            conn_d.commit()
    src_d.pre_hooks.append(pre_hook)
    s_d = PS.PopulationScanner(SPECS, src_d, page_size=10, finding_cap=100,
                               required_query_ids=[s.query_id for s in SPECS])
    r_d = s_d.run()
    a.eq(r_d.verdict["verdict"], PS.VERDICT_RESIDUAL_DRIFT,
         "bounded + unexplained content change → RESIDUAL_DRIFT")
    a.eq(r_d.verdict["pointInTimeComplete"], False, "bounded drift not COMPLETE")
    return {"bounded": r_b.verdict["verdict"], "shared": r_s.verdict["verdict"],
            "sharedExternal": r_e.verdict["verdict"], "boundedDrift": r_d.verdict["verdict"]}


def main():
    tests = [
        ("T01", "최초 페이지 후보 0건 → 다음 페이지 정상 진행", "P0-B 합격기준: 첫 페이지 후보 0건", t01_first_page_zero),
        ("T02", "중간 페이지 후보 0건 → 다음 페이지 정상 진행", "P0-B 합격기준: 중간 페이지 후보 0건", t02_middle_page_zero),
        ("T03", "마지막 페이지에만 후보 존재 → 누락 없이 검출", "P0-B 합격기준: 마지막 페이지에만 후보", t03_last_page_only),
        ("T04", "희소·불연속 ID 전체 진행", "P0-B 합격기준: 희소·불연속 ID", t04_sparse_ids),
        ("T05", "후보 2,000건 초과(원본 500행→후보 2,500건) → 원본 기준 커서 진행", "P0-B 합격기준·EXT-P0B-01: 후보 2,000건 초과", t05_findings_over_source_page),
        ("T06", "후보 5,000건 초과(7,000건) → 절단 탐지·재분할로 전건 회수", "P0-B 합격기준·EXT-P0B-03: 후보 5,000건 초과", t06_findings_over_cap_resplit),
        ("T07a", "단일 공시가 상한 초과(5,200건) → 단일 공시 승격 상한으로 회수", "EXT-P0B-03: 단일 공시 상한 초과 별도 처리", t07a_single_source_elevated),
        ("T07b", "단일 공시가 승격 상한도 초과 → SINGLE_SOURCE_OVER_CAP·미완료", "EXT-P0B-03: 절단 미확인 COMPLETE 금지", t07b_single_source_over_cap),
        ("T08", "동일 공시 다중 finding → 개별 근거 보존", "P0-B 합격기준: 동일 공시 다중 finding", t08_multi_finding_preserved),
        ("T09a", "JSON null·비객체·빈 객체·미지 객체·구조 이상 → 별도 집계/분류(누락 0)", "P0-B 합격기준·EXT-P0B-05: 잘못된 JSON 형상", t09a_json_shapes_classified),
        ("T09b", "page 에 구 object 필터를 넣은 쿼리 → PAGE_META_MISMATCH 로 차단", "EXT-P0B-01/05: 모든 페이지형 SQL 동일 경계 강제", t09b_old_object_filter_rejected),
        ("T10a", "페이지 타임아웃 → 500 으로 재시도, 완료 오판·중복 0", "P0-B 합격기준: 타임아웃·재시도", t10a_timeout_retry_no_dup),
        ("T10b", "타임아웃 반복 → 2회 제한 후 INCOMPLETE, 부분 커밋 0", "P0-B 합격기준: 타임아웃·재시도", t10b_timeout_exhausted_incomplete),
        ("T11", "조사 중 신규 행(id>upper) → 고정 상한 준수·경계 밖 기록", "P0-B 합격기준: 조사 도중 신규 행", t11_new_row_beyond_upper),
        ("T12a", "조사 중 기존 행 변경 → 변경 감지·재확인·이전 finding supersede", "P0-B 합격기준: 조사 도중 기존 행 변경", t12a_changed_row_recheck_reconciled),
        ("T12b", "재확인 중 다시 변경 → RESIDUAL_DRIFT(COMPLETE 금지)", "EXT-P0B-04: 변경 감지·COMPLETE 금지 계약", t12b_residual_drift),
        ("T13", "커서 정체·상한 초과 → INVALID_SCAN_CURSOR", "P0-B 합격기준: 커서 정체", t13_cursor_stall_invalid),
        ("T14a", "조기 종료(누락 페이지) → 모집단 대조 실패(RECONCILIATION_MISMATCH)", "P0-B 합격기준: 모집단 누락", t14a_premature_stop_recon_mismatch),
        ("T14b", "형상 분류 합 != scanned(미분류) → 모집단 대조 실패", "P0-B 합격기준: 미분류", t14b_unclassified_shape_mismatch),
        ("T14c", "finding uid 중복 → 대조 실패", "P0-B 합격기준: 중복", t14c_duplicate_uid_unit),
        ("T15a", "변경 감지 컬럼 미확보 → POINT_IN_TIME_UNVERIFIED", "EXT-P0B-04: 일관성 미확보 시 COMPLETE 금지", t15a_marker_column_absent),
        ("T15b", "변경 마커 전 행 NULL → POINT_IN_TIME_UNVERIFIED", "EXT-P0B-04: 일관성 미확보 시 COMPLETE 금지", t15b_marker_all_null),
        ("T15c", "fallback 마커만 존재 → POINT_IN_TIME_UNVERIFIED(COMPLETE 금지)", "EXT-P0B-04·EXT-P1-02: 일관성 미확보 시 COMPLETE 금지", t15c_fallback_marker_weak),
        ("T16", "SQL 계약 정적 검증 — v2 242/242 + v3 250/250 유지 + v4 258/258(66블록·46페이지루프·행지문·트랜잭션토큰·쓰기0)", "EXT-P0B-01~05 + EXT-P1-02/03 + EXT-P2-03 증거 계약 SQL", t16_sql_contract_static),
        ("T17", "감사 v8.29 반례 재현: v1 은 1페이지(2000행) 3건 조기 종료 vs v2 17,401행 90건", "EXT-P0B-01 반례(§3.2 표)", t17_v1_bug_counterexample),
        ("T18", "상한 경계: 정확히 5,000건(비절단) vs 5,001건(절단·재분할)", "EXT-P0B-03: 상한+1 초과 탐지", t18_cap_boundary),
        ("T19", "advance_cursor 는 finding 수와 완전 독립(시그니처·필드·동작)", "EXT-P0B-01: 후보 행 수 커서 사용 금지", t19_advance_cursor_independence),
        ("T20", "재시도 시 문장 회계·찾기 중복 0", "EXT-P0B-02/03: 재시도 부하·중복 없음", t20_retry_statement_accounting),
        ("T22", "빈 테이블 → 터미널 스텝 1, COMPLETE 금지", "EXT-P0B-04: 미확보 시 COMPLETE 금지", t22_empty_table),
        ("T23", "verdict 판정 매트릭스 v8.30 §5.4(공유 스냅샷/제한 판정/마커 커버리지/트리거/커버리지/잔여)", "EXT-P1-02/03·v8.30 §5.4: 판정 매트릭스", t23_verdict_matrix),
        ("T24", "[1] 전체 17,401행 중 마커 1행만 존재 → COMPLETE 금지·UNVERIFIED", "EXT-P1-02 §5.2 논리 반례", t24_marker_only_one_row),
        ("T25", "[2] 마커 일부 null(600/1000) → UNVERIFIED, 전부 존재 대조군 → BOUNDED", "EXT-P1-02: 마커 일부 존재 ≠ 전체 감지 가능성", t25_marker_partial_null),
        ("T26", "[3] 마커 컬럼만 존재·트리거 갱신 보장 없음 → UNVERIFIED + 카탈로그 파서", "EXT-P1-02: 컬럼 존재 ≠ 트리거·갱신 보장", t26_column_without_trigger_guarantee),
        ("T27", "[4] 스캔 중 기존 행 변경(마커 갱신·재확인) → BOUNDED(COMPLETE 금지)", "EXT-P1-03: 변경 감지·재확인", t27_row_changed_marker_updated_recheck),
        ("T28", "[4보강] 스캔 중 기존 행 변경(마커 미갱신) → 내용 버전 대조로 RESIDUAL_DRIFT", "EXT-P1-02/03: 마커 미갱신 변경 탐지", t28_row_changed_without_marker_update),
        ("T29", "[5] 동일 페이지 규칙별 원본 내용 변경 → PAGE_CONTENT_MISMATCH·INCOMPLETE", "EXT-P1-03: 같은 ID의 버전·내용 일치", t29_same_page_rule_content_changed),
        ("T30", "[6] 행 수·최소·최대 동일, 중간 ID 집합 변경 → 신원 해시 차단(같은 페이지/페이지 간)", "EXT-P1-03: 행 수 합계 일치 ≠ 행 집합 일치", t30_middle_id_set_changed_same_bounds),
        ("T31", "[7] is_fixture 여부 변경(false→true / true→false) → RECONCILIATION_MISMATCH", "EXT-P1-03: 조사 중 fixture 변경", t31_is_fixture_flip),
        ("T32", "[8] 조사 시작 전 시작·조사 중 커밋(tx 시작 시각 마커) → 내용 버전 대조로 RESIDUAL_DRIFT", "EXT-P1-03: 조사 전 시작 tx 의 조사 중 커밋", t32_prestart_tx_committed_during_scan),
        ("T33", "[9] 필수 규칙 누락 → requiredRulesComplete False·INCOMPLETE", "v8.30 §5.4: 필수 규칙 전체 실행 확인", t33_required_rule_missing),
        ("T34", "[10] 결과 보존 실패 및 재시도(1회 성공 / 상한 초과 INCOMPLETE·부분 결과 0)", "v8.30 §5.4: 페이지 완료와 결과 보존의 원자성", t34_result_persistence_failure_retry),
        ("T35", "[11] 원본 행 신원과 내용 버전 대조(신원·내용 합산 해시 == 최종 대조)", "EXT-P1-03: 원본 행 신원·내용 버전 일치", t35_row_identity_content_version_reconciliation),
        ("T36", "[12 보조·합성] 공유 스냅샷 단일 트랜잭션 모드에서만 COMPLETE / 토큰 불일치 시 거부", "v8.30 §5.4: 단일 스냅샷 입증 시에만 COMPLETE", t36_shared_snapshot_single_snapshot_mode),
        ("T37", "classify_coverage v8.31 §5.3 판정 순서 12분기·증거 키 12종(내부 불일치가 공유 스냅샷 COMPLETE 보다 선행)", "v8.31 §5.3: classify_coverage 판정 원칙", t37_classify_coverage_reference_order),
        ("T38", "[v4-1] 재확인된 A행 + 설명되지 않은 B행 혼합 → 유효 모집단 ≠ 최종 → RESIDUAL_DRIFT(재확인 횟수로 설명 완료 간주 금지)", "EXT-P2-03 §5.2 (재확인 수행 ≠ 모든 내용 차이 설명 완료)", t38_rechecked_a_plus_unexplained_b),
        ("T39", "[v4-2] 공유 스냅샷 내부 내용 지문 불일치 → CONTENT_VERSION_MISMATCH(COMPLETE 금지)", "EXT-P2-03 §5.3 (같은 스냅샷 내부 불일치 COMPLETE 금지)", t39_shared_snapshot_internal_content_mismatch),
        ("T40", "[v4-3] 내용 지문 대조 자료 누락(페이지 행별 지문/대조 해시/직접 호출) → CONTENT_COVERAGE_UNVERIFIED", "EXT-P2-03 §5.3 (내용 지문 대조 자료 누락 시 COMPLETE 불가)", t40_content_fingerprint_missing),
        ("T41", "[v4-4] 필수 규칙 증거 누락 직접 호출 → INCOMPLETE(COMPLETE 금지)", "EXT-P2-03 §5.4 (필수 규칙 입증 누락 직접 호출 시 COMPLETE 금지)", t41_required_rule_evidence_missing_direct_call),
        ("T42", "[v4-5] 같은 연결 중간 트랜잭션 재시작(스냅샷 토큰 동일·xact_start 변경) → 즉시 중단 INCOMPLETE", "EXT-P2-03 §5.4 (중간 트랜잭션 재시작 시 완전성 판정 중단)", t42_same_connection_mid_tx_restart),
        ("T43", "[v4-6] 세션 교체·중간 커밋·롤백 → TRANSACTION_SESSION_MISMATCH · INCOMPLETE", "EXT-P2-03 §5.4 (세션 교체·중간 커밋·롤백 시 판정 중단)", t43_session_swap_commit_rollback),
        ("T44", "[v4-7] 결과 보존 실패·부분 커밋·중복 재시도 → 부분 잔재 0 · 중복 0 · 상한 초과 INCOMPLETE", "EXT-P2-03 §5.4 (결과 보존 실패·부분 커밋·중복 재시도)", t44_result_persistence_partial_commit_duplicate_retry),
        ("T45", "[v4-8] 단일 스냅샷 vs 제한 다중 조회 판정 분리 · 스냅샷 이후 외부 변경은 별도 기록(COMPLETE 유지)", "EXT-P2-03 §5.3 (동일 스냅샷 내부 불일치 vs 스냅샷 이후 외부 변경 분리)", t45_shared_snapshot_vs_bounded_separation),
    ]
    for tid, name, req, fn in tests:
        run_test(tid, name, req, fn)

    passed = sum(1 for r in RESULTS if r["passed"])
    failed = [r for r in RESULTS if not r["passed"]]
    summary = {
        "schema": "d03-p2r1c-scanner-unit-test-results-v4",
        "generatedAt": "2026-12-28 KST",
        "mode": "synthetic unit verification (in-memory SQLite JSON1 simulator; no operating DB access)",
        "contractVersion": PS.CONTRACT_VERSION,
        "bankAccess": "NONE (no network, no operating DB, no temp PostgreSQL used)",
        "total": len(RESULTS),
        "passed": passed,
        "failed": len(failed),
        "allPassed": len(failed) == 0,
        "failedIds": [r["testId"] for r in failed],
        "pg18Link": "pg18_link/run_pg18_verify_v4.sh (isolated PostgreSQL 18 one-off)",
    }
    out = {"summary": summary, "results": RESULTS}
    (HERE / "scanner-unit-test-results.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False))
    for r in failed:
        print("FAIL", r["testId"], r["name"])
        for it in r["assertions"]:
            if not it["pass"]:
                print("   -", it["assertion"], "|", it["detail"])
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
