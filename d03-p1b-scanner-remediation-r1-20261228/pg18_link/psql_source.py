#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
D-03 P1-B | pg18_link/psql_source.py
격리 PostgreSQL 18 (P1-C 샌드박스, 127.0.0.1:55432) 전용 PageSource 어댑터.
psql 서브프로세스로 SELECT 만 실행한다(쓰기 0; read-only 세션 옵션을 호출자가 건다).

populaion_scanner.py 의 PageSource 프로토콜(execute_page_query / change_check / recon_* / preflight)을
readonly-query-plan-v2.sql 의 실제 PostgreSQL 문장으로 구현한다.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from dataclasses import replace
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
import population_scanner as PS  # noqa: E402

DEFAULT_SQL = ROOT / "readonly-query-plan-v2.sql"
ALLOWED_HOSTS = {"127.0.0.1", "localhost", "::1"}


def split_query_blocks(sql_text: str) -> Dict[str, List[str]]:
    """`-- Q<id> |` 헤더 블록을 {qid: [statements]} 로 분해."""
    header_re = re.compile(r"^-- (Q[0-9A-Za-z\-]+) \|.*$", re.M)
    ms = list(header_re.finditer(sql_text))
    blocks: Dict[str, List[str]] = {}
    for i, m in enumerate(ms):
        end = ms[i + 1].start() if i + 1 < len(ms) else len(sql_text)
        chunk = sql_text[m.start():end]
        stmts: List[str] = []
        cur: List[str] = []
        started = False
        for line in chunk.splitlines():
            st = line.strip()
            if not started:
                if not st or st.startswith("--"):
                    continue
                started = True
            if st.startswith("--"):
                if cur:
                    break
                continue
            cur.append(line)
            if st.endswith(";"):
                s = "\n".join(cur).strip()
                s = s[:-1].rstrip() if s.endswith(";") else s
                stmts.append(s)
                cur = []
        blocks[m.group(1)] = stmts
    return blocks


def _sql_literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


class PsqlSource:
    """psql -X -A -t 로 단일 SELECT 를 실행해 JSON 행을 반환하는 PageSource."""

    def __init__(self, dsn: str, sql_path: Path = DEFAULT_SQL, *,
                 finding_cap: int = PS.DEFAULT_FINDING_CAP, psql_bin: str = "psql",
                 statement_timeout_sec: int = 30):
        host = re.search(r"@([^/:?]+)", dsn)
        h = host.group(1) if host else dsn
        if h not in ALLOWED_HOSTS:
            raise SystemExit(f"refusing non-local DSN host: {h}")
        self.dsn = dsn
        self.finding_cap = finding_cap
        self.psql_bin = psql_bin
        self.statement_timeout_sec = statement_timeout_sec
        self.blocks = split_query_blocks(Path(sql_path).read_text(encoding="utf-8"))

    # ------------------------------------------------------------------
    def _run_json(self, query: str, variables: Optional[Mapping[str, Any]] = None) -> List[Dict[str, Any]]:
        q = query.strip().rstrip(";").strip()
        wrapped = f"SELECT coalesce(json_agg(row_to_json(t)), '[]'::json) FROM ({q}) t;"
        args = [self.psql_bin, "-X", "-q", "-A", "-t", "-v", "ON_ERROR_STOP=1", self.dsn]
        for k, v in (variables or {}).items():
            args += ["-v", f"{k}={v}"]
        proc = subprocess.run(args, input=wrapped, capture_output=True, text=True, timeout=120)
        if proc.returncode != 0:
            raise RuntimeError(f"psql failed: {proc.stderr.strip()[:800]}")
        out = proc.stdout.strip()
        if not out:
            return []
        return json.loads(out)

    def _page_params(self, params: PS.PageParams) -> Dict[str, Any]:
        return {
            "cursor_id": int(params.cursor_id),
            "fixed_upper_id": int(params.fixed_upper_id),
            "page_size": int(params.page_size),
            "finding_cap": int(params.finding_cap),
            "recheck_ids": _sql_literal(params.recheck_text()),
        }

    # ---- PageSource 프로토콜 ------------------------------------------
    def preflight(self) -> PS.PreflightInfo:
        rows = self._run_json(
            """
            SELECT now()::text AS db_now,
                   (SELECT max(id) FROM public.dart_disclosures) AS fixed_upper_id,
                   (SELECT count(*) FROM public.dart_disclosures) AS total_rows,
                   (SELECT count(*) FROM public.dart_disclosures WHERE is_fixture = false) AS scan_universe_rows,
                   EXISTS (SELECT 1 FROM information_schema.columns
                           WHERE table_schema = 'public' AND table_name = 'dart_disclosures'
                             AND column_name = 'extracted_updated_at') AS has_extracted_updated_at,
                   EXISTS (SELECT 1 FROM information_schema.columns
                           WHERE table_schema = 'public' AND table_name = 'dart_disclosures'
                             AND column_name = 'extracted_at') AS has_extracted_at,
                   EXISTS (SELECT 1 FROM information_schema.columns
                           WHERE table_schema = 'public' AND table_name = 'dart_disclosures'
                             AND column_name = 'created_at') AS has_created_at
            """
        )
        r = rows[0]
        return PS.PreflightInfo(
            db_now=str(r["db_now"]),
            has_extracted_updated_at=bool(r["has_extracted_updated_at"]),
            has_extracted_at=bool(r["has_extracted_at"]),
            has_created_at=bool(r["has_created_at"]),
            fixed_upper_id=int(r["fixed_upper_id"]) if r["fixed_upper_id"] is not None else 0,
            total_rows=int(r["total_rows"]),
            scan_universe_rows=int(r["scan_universe_rows"]),
        )

    def db_now(self) -> str:
        return str(self._run_json("SELECT now()::text AS db_now")[0]["db_now"])

    def execute_page_query(self, spec: PS.PageQuerySpec, params: PS.PageParams) -> PS.QueryPageResult:
        sql = spec.sql
        if not sql:
            stmts = self.blocks[spec.query_id]
            if len(stmts) != 1:
                raise RuntimeError(f"{spec.query_id}: expected 1 statement, got {len(stmts)}")
            sql = stmts[0]
        rows = self._run_json(sql, self._page_params(params))
        return PS.parse_contract_rows(spec.query_id, rows, params.finding_cap)

    def change_check(self, fixed_upper_id: int, since: str, marker_source: str) -> PS.ChangeCheckResult:
        qid = "Q-CHANGE-01" if marker_source == "extracted_updated_at" else "Q-CHANGE-01-FALLBACK"
        rows = self._run_json(self.blocks[qid][0], {
            "fixed_upper_id": int(fixed_upper_id),
            "scan_started_at": _sql_literal(since),
            "finding_cap": int(self.finding_cap),
        })
        cc = PS.parse_change_check_rows(rows, marker_source, since)
        return replace(cc, checked_at=self.db_now())

    def recon_summary(self, fixed_upper_id: int) -> PS.ReconSummary:
        r = self._run_json(self.blocks["Q-RECON-01"][0], {"fixed_upper_id": int(fixed_upper_id)})[0]
        shapes = {k: int(r.get(k) or 0) for k in PS.SHAPE_COUNT_COLUMNS}
        return PS.ReconSummary(
            population_rows=int(r["population_rows"]),
            fixture_rows=int(r["fixture_rows"]),
            scan_universe_rows=int(r["scan_universe_rows"]),
            u0_rows=int(r["u0_rows"]),
            shape_counts=shapes,
            min_id=int(r["min_id"]) if r.get("min_id") is not None else None,
            max_id=int(r["max_id"]) if r.get("max_id") is not None else None,
            queried_at=r.get("recon_queried_at"),
        )

    def recon_post_upper(self, fixed_upper_id: int) -> PS.PostUpperInfo:
        r = self._run_json(self.blocks["Q-RECON-02"][0], {"fixed_upper_id": int(fixed_upper_id)})[0]
        return PS.PostUpperInfo(
            post_upper_rows=int(r["post_upper_rows"]),
            post_upper_scan_universe_rows=int(r["post_upper_scan_universe_rows"]),
            post_upper_min_id=r.get("post_upper_min_id"),
            post_upper_max_id=r.get("post_upper_max_id"),
            queried_at=r.get("recon_queried_at"),
        )

    # ---- 보조(검증용 실행) -------------------------------------------
    def run_detail_query(self, qid: str, *, candidate_receipts: str = "", control_cap: int = 500,
                         finding_cap: Optional[int] = None) -> List[Dict[str, Any]]:
        stmts = self.blocks[qid]
        out: List[Dict[str, Any]] = []
        for s in stmts:
            out.extend(self._run_json(s, {
                "candidate_receipts": _sql_literal(candidate_receipts),
                "control_cap": int(control_cap),
                "finding_cap": int(finding_cap if finding_cap is not None else self.finding_cap),
                "cursor_id": 0,
                "fixed_upper_id": 1000000000,
                "page_size": 2000,
                "recheck_ids": "''",
            }))
        return out


def make_page_specs(sql_path: Path = DEFAULT_SQL) -> List[PS.PageQuerySpec]:
    inv = json.loads((ROOT / "query-inventory-v2.json").read_text(encoding="utf-8"))
    blocks = split_query_blocks(Path(sql_path).read_text(encoding="utf-8"))
    specs: List[PS.PageQuerySpec] = []
    for qid in inv["pageLoopQueryIds"]:
        specs.append(PS.PageQuerySpec(query_id=qid, kind="page_contract", sql=blocks[qid][0]))
    return specs
