#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
D-03 P2-R1-C | pg18_link/psql_source_v4.py
격리 PostgreSQL 18 (127.0.0.1:55437) 전용 PageSource 어댑터 (v4).

  · PsqlSource                 : 쿼리마다 psql 서브프로세스(다중 독립 조회 = bounded 모드)
  · PsqlSingleSessionSource    : psql 프로세스 1개 + REPEATABLE READ READ ONLY 트랜잭션 1개
                                 (단일 스냅샷 모드 — Q-SNAP-01 스냅샷 토큰 + xact_start + 모든 필수 SQL 토큰 입증)

읽기 전용 SELECT 만 실행한다(쓰기 0). 호스트는 127.0.0.1/localhost/::1 만 허용.
v3 대비:
  - v4 SQL(readonly-query-plan-v4.sql)·v4 인벤토리 사용
  - 모든 필수 SQL 결과에서 txn_* 실행 트랜잭션 토큰 파싱(PS.build_transaction_token)
  - preflight / recon_summary / recon_post_upper 결과에도 transaction_token 첨부
  - Q-SNAP-01.xact_start 포함
  - 시험용 exec_raw(sql) — 같은 세션에서 COMMIT/BEGIN/ROLLBACK 재시작 주입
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

DEFAULT_SQL = ROOT / "readonly-query-plan-v4.sql"
DEFAULT_INVENTORY = ROOT / "query-inventory-v4.json"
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


def _check_local_dsn(dsn: str) -> str:
    host = re.search(r"@([^/:?]+)", dsn)
    h = host.group(1) if host else dsn
    if h not in ALLOWED_HOSTS:
        raise SystemExit(f"refusing non-local DSN host: {h}")
    return h


def _substitute(sql: str, variables: Optional[Mapping[str, Any]]) -> str:
    """`:name` 자리표시자를 psql 변수 대신 직접 치환(::cast 는 건드리지 않음)."""
    if not variables:
        return sql
    out = sql
    for k, v in variables.items():
        pat = re.compile(r"(?<!:):" + re.escape(k) + r"\b")
        out = pat.sub(lambda _m, val=str(v): val, out)
    return out


class PsqlSource:
    """psql -X -A -t 로 단일 SELECT 를 실행해 JSON 행을 반환하는 PageSource (다중 독립 조회)."""

    def __init__(self, dsn: str, sql_path: Path = DEFAULT_SQL, *,
                 finding_cap: int = PS.DEFAULT_FINDING_CAP, psql_bin: str = "psql",
                 statement_timeout_sec: int = 30, inventory_path: Path = DEFAULT_INVENTORY):
        self.dsn = dsn
        _check_local_dsn(dsn)
        self.finding_cap = finding_cap
        self.psql_bin = psql_bin
        self.statement_timeout_sec = statement_timeout_sec
        self.sql_path = Path(sql_path)
        self.inventory_path = Path(inventory_path)
        self.blocks = split_query_blocks(self.sql_path.read_text(encoding="utf-8"))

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
                             AND column_name = 'created_at') AS has_created_at,
                   pg_backend_pid() AS txn_backend_pid,
                   (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
                   pg_current_snapshot()::text AS txn_snapshot,
                   txid_current_snapshot()::text AS txn_txid_snapshot,
                   current_setting('transaction_isolation') AS txn_isolation,
                   current_setting('transaction_read_only') AS txn_read_only
            """
        )
        r = rows[0]
        trig_rows = self._run_json(self.blocks["Q-TRIGGER-01"][0])
        tp = PS.build_trigger_proof_from_catalog(trig_rows)
        return PS.PreflightInfo(
            db_now=str(r["db_now"]),
            has_extracted_updated_at=bool(r["has_extracted_updated_at"]),
            has_extracted_at=bool(r["has_extracted_at"]),
            has_created_at=bool(r["has_created_at"]),
            fixed_upper_id=int(r["fixed_upper_id"]) if r["fixed_upper_id"] is not None else 0,
            total_rows=int(r["total_rows"]),
            scan_universe_rows=int(r["scan_universe_rows"]),
            trigger_proof=tp,
            transaction_token=PS.build_transaction_token(r),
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
        return self._recon_from_row(r)

    @staticmethod
    def _recon_from_row(r: Mapping[str, Any]) -> PS.ReconSummary:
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
            identity_hash=PS._to_hash_int(r.get("identity_hash")),
            content_hash=PS._to_hash_int(r.get("content_hash")),
            transaction_token=PS.build_transaction_token(r),
        )

    def recon_post_upper(self, fixed_upper_id: int) -> PS.PostUpperInfo:
        r = self._run_json(self.blocks["Q-RECON-02"][0], {"fixed_upper_id": int(fixed_upper_id)})[0]
        return PS.PostUpperInfo(
            post_upper_rows=int(r["post_upper_rows"]),
            post_upper_scan_universe_rows=int(r["post_upper_scan_universe_rows"]),
            post_upper_min_id=r.get("post_upper_min_id"),
            post_upper_max_id=r.get("post_upper_max_id"),
            queried_at=r.get("recon_queried_at"),
            transaction_token=PS.build_transaction_token(r),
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

    def catalog_trigger_rows(self) -> List[Dict[str, Any]]:
        return self._run_json(self.blocks["Q-TRIGGER-01"][0])

    def fresh_recon_digest(self) -> Dict[str, Any]:
        r = self._run_json(self.blocks["Q-RECON-01"][0], {"fixed_upper_id": 1000000000})[0]
        return {"identityHash": PS._to_hash_int(r.get("identity_hash")),
                "contentHash": PS._to_hash_int(r.get("content_hash")),
                "scanUniverseRows": int(r["scan_universe_rows"])}


class PsqlSingleSessionSource(PsqlSource):
    """psql 프로세스 1개에서 REPEATABLE READ READ ONLY 트랜잭션 1개로 모든 쿼리를 실행한다.

    begin_snapshot() → (preflight·모든 페이지 질의·change_check·recon) → snapshot_proof() → end_snapshot()
    스냅샷 토큰(Q-SNAP-01: pg_current_snapshot/txid_current_snapshot)이 전후 동일할 때만
    scanner 가 shared_snapshot_proven=True 를 기록한다.
    """

    def __init__(self, dsn: str, sql_path: Path = DEFAULT_SQL, *,
                 finding_cap: int = PS.DEFAULT_FINDING_CAP, psql_bin: str = "psql",
                 inventory_path: Path = DEFAULT_INVENTORY):
        super().__init__(dsn, sql_path, finding_cap=finding_cap, psql_bin=psql_bin,
                         inventory_path=inventory_path)
        self._proc: Optional[subprocess.Popen] = None
        self._seq = 0
        self._in_snapshot_tx = False

    def _ensure_proc(self) -> None:
        if self._proc is None or self._proc.poll() is not None:
            self._proc = subprocess.Popen(
                [self.psql_bin, "-X", "-q", "-A", "-t", "-v", "ON_ERROR_STOP=1", self.dsn],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            )

    def _exec(self, sql_script: str) -> str:
        self._ensure_proc()
        assert self._proc is not None and self._proc.stdin and self._proc.stdout
        self._seq += 1
        sentinel = f"__D03_END_{self._seq}__"
        self._proc.stdin.write(sql_script.rstrip().rstrip(";") + ";\n")
        self._proc.stdin.write(f"\\echo {sentinel}\n")
        self._proc.stdin.flush()
        lines: List[str] = []
        while True:
            line = self._proc.stdout.readline()
            if line == "":
                err = self._proc.stderr.read() if self._proc.stderr else ""
                raise RuntimeError(f"psql session ended prematurely: {err[:800]}")
            if line.rstrip("\n") == sentinel:
                break
            lines.append(line)
        return "".join(lines)

    def _query_json(self, query: str, variables: Optional[Mapping[str, Any]] = None) -> List[Dict[str, Any]]:
        q = _substitute(query.strip().rstrip(";").strip(), variables)
        wrapped = f"SELECT coalesce(json_agg(row_to_json(t)), '[]'::json) FROM ({q}) t"
        out = self._exec(wrapped).strip()
        if not out:
            return []
        return json.loads(out)

    # ---- 단일 스냅샷 트랜잭션 -----------------------------------------
    def begin_snapshot(self) -> None:
        self._exec("BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY")
        self._in_snapshot_tx = True

    def snapshot_proof(self) -> Dict[str, Any]:
        r = self._query_json(self.blocks["Q-SNAP-01"][0])[0]
        return {
            "snapshot": r.get("snapshot"),
            "txid_snapshot": r.get("txid_snapshot"),
            "backend_pid": int(r["backend_pid"]) if r.get("backend_pid") is not None else None,
            "xact_start": r.get("xact_start"),
            "isolation_level": r.get("isolation_level"),
            "read_only": str(r.get("transaction_read_only") or "").lower() in ("on", "true", "t"),
            "in_transaction": bool(self._in_snapshot_tx),
            "current_xact_id": r.get("current_xact_id"),
            "queried_at": r.get("queried_at"),
        }

    def end_snapshot(self) -> None:
        self._exec("COMMIT")
        self._in_snapshot_tx = False

    def exec_raw(self, sql_script: str) -> str:
        """시험용 — 같은 psql 세션에 임의 제어문(COMMIT/BEGIN/ROLLBACK)을 보낸다(격리 합성 DB 전용)."""
        return self._exec(sql_script)

    def force_reconnect(self) -> None:
        """시험용 — 현재 세션을 끊는다. 다음 질의는 새 psql 프로세스(=새 backend pid)로 실행된다."""
        self.close()

    def close(self) -> None:
        if self._proc is not None and self._proc.poll() is None:
            try:
                assert self._proc.stdin is not None
                self._proc.stdin.write("\\q\n")
                self._proc.stdin.flush()
            except Exception:  # noqa: BLE001
                pass
            try:
                self._proc.wait(timeout=5)
            except Exception:  # noqa: BLE001
                self._proc.kill()
        self._proc = None

    # ---- PsqlSource 메서드를 단일 세션 파이프로 오버라이드 ------------
    def _run_json(self, query: str, variables: Optional[Mapping[str, Any]] = None) -> List[Dict[str, Any]]:
        return self._query_json(query, variables)

    def db_now(self) -> str:
        return str(self._query_json("SELECT now()::text AS db_now")[0]["db_now"])


def make_page_specs(sql_path: Path = DEFAULT_SQL,
                    inventory_path: Path = DEFAULT_INVENTORY) -> List[PS.PageQuerySpec]:
    inv = json.loads(Path(inventory_path).read_text(encoding="utf-8"))
    blocks = split_query_blocks(Path(sql_path).read_text(encoding="utf-8"))
    specs: List[PS.PageQuerySpec] = []
    for qid in inv["pageLoopQueryIds"]:
        specs.append(PS.PageQuerySpec(query_id=qid, kind="page_contract", sql=blocks[qid][0]))
    return specs
