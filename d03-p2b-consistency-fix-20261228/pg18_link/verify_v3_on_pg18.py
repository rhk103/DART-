#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
D-03 P2-B | pg18_link/verify_v3_on_pg18.py
격리 PostgreSQL 18.7 (127.0.0.1:55433, 일회성 합성 DB d03_p2b_verify)에서
v3 실행기·SQL·판정 계약을 실제로 검증한다.

안전 경계:
  · DSN 호스트는 127.0.0.1/localhost/::1 만 허용, DB 이름은 d03_p2b_ 로 시작.
  · 운영 DB 접속·운영 데이터 없음. 합성 fixture(pg18_fixture_v3.sql)만 적재.
  · 쓰기(UPDATE/DELETE/INSERT)는 시나리오 재현을 위한 격리 임시 DB 내부에서만 수행.

시나리오:
  S01 bounded 다중 독립 조회 기준선 → BOUNDED_SCAN_NO_DRIFT_DETECTED (COMPLETE 아님)
  S02 단일 스냅샷(REPEATABLE READ READ ONLY 1트랜잭션) → POINT_IN_TIME_COMPLETE
  S03 단일 스냅샷 + 스캔 중 외부 커밋 → 스냅샷 일관성 유지(COMPLETE), 사후 조회는 변경 확인
  S04 bounded + 스캔 중 기존 행 변경(마커 갱신) → 재확인 후 BOUNDED (COMPLETE 아님)
  S05 bounded + 조사 시작 전 시작된 tx 가 조사 중 커밋 → 마커 미검출·내용 버전 대조로 RESIDUAL_DRIFT
  S06 전체 중 마커 1행만 존재 → POINT_IN_TIME_UNVERIFIED
  S07 마커 컬럼만 존재·트리거 없음 → POINT_IN_TIME_UNVERIFIED
  S08 is_fixture 변경 → RECONCILIATION_MISMATCH
  S09 행 수·최소·최대 동일, 중간 ID 집합 변경 → IDENTITY_HASH_MISMATCH·RECONCILIATION_MISMATCH
  S09b 동일 페이지 규칙별 원본 내용 변경 → PAGE_CONTENT_MISMATCH·INCOMPLETE
  S10a 결과 보존 실패 1회 → 재시도 성공·중복 0·BOUNDED
  S10b 결과 보존 실패 반복 → RESULT_PERSISTENCE_FAILED·INCOMPLETE
  S11 필수 규칙 누락 → INCOMPLETE

실행(예):
  python3 verify_v3_on_pg18.py --dsn postgresql://postgres@127.0.0.1:55433/d03_p2b_verify \
      --admin-dsn postgresql://postgres@127.0.0.1:55433/postgres \
      --fixture pg18_fixture_v3.sql --out pg18-verify-result.json --scenarios all
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import traceback
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for p in (str(HERE), str(ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

import population_scanner as PS  # noqa: E402
import psql_source_v3 as PGS  # noqa: E402

DEFAULT_DB = "d03_p2b_verify"


def psql(dsn: str, sql: Optional[str] = None, *, file: Optional[Path] = None,
         check: bool = True) -> str:
    args = ["psql", "-X", "-q", "-v", "ON_ERROR_STOP=1", dsn]
    if sql is not None:
        args += ["-c", sql]
    if file is not None:
        args += ["-f", str(file)]
    proc = subprocess.run(args, capture_output=True, text=True, timeout=120)
    if check and proc.returncode != 0:
        raise RuntimeError(f"psql failed rc={proc.returncode}: {proc.stderr.strip()[:800]}")
    return proc.stdout


def psql_json(dsn: str, sql: str) -> Any:
    q = sql.strip().rstrip(";")
    wrapped = f"SELECT coalesce(json_agg(row_to_json(t)), '[]'::json) FROM ({q}) t;"
    proc = subprocess.run(["psql", "-X", "-q", "-A", "-t", "-v", "ON_ERROR_STOP=1", dsn],
                          input=wrapped, capture_output=True, text=True, timeout=120)
    if proc.returncode != 0:
        raise RuntimeError(f"psql_json failed: {proc.stderr.strip()[:800]}")
    out = proc.stdout.strip()
    return json.loads(out) if out else []


class PersistentPsql:
    """시나리오용 보조 psql 세션(예: 조사 중 커밋할 긴 트랜잭션)."""

    def __init__(self, dsn: str):
        self.proc = subprocess.Popen(
            ["psql", "-X", "-q", "-A", "-t", "-v", "ON_ERROR_STOP=1", dsn],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        self.seq = 0

    def exec(self, sql: str) -> str:
        assert self.proc.stdin and self.proc.stdout
        self.seq += 1
        sentinel = f"__AUX_{self.seq}__"
        self.proc.stdin.write(sql.rstrip().rstrip(";") + ";\n")
        self.proc.stdin.write(f"\\echo {sentinel}\n")
        self.proc.stdin.flush()
        lines: List[str] = []
        while True:
            line = self.proc.stdout.readline()
            if line == "":
                err = self.proc.stderr.read() if self.proc.stderr else ""
                raise RuntimeError(f"aux psql ended: {err[:800]}")
            if line.rstrip("\n") == sentinel:
                break
            lines.append(line)
        return "".join(lines)

    def close(self) -> None:
        if self.proc.poll() is None:
            try:
                assert self.proc.stdin
                self.proc.stdin.write("\\q\n")
                self.proc.stdin.flush()
                self.proc.wait(timeout=5)
            except Exception:  # noqa: BLE001
                self.proc.kill()


class HookedSource:
    """PsqlSource/PsqlSingleSessionSource 래퍼 — 쿼리 실행 전/후 훅."""

    def __init__(self, inner, *, on_after_query=None, on_after_step=None,
                 first_spec_id: Optional[str] = None, last_spec_id: Optional[str] = None):
        self.inner = inner
        self.on_after_query = on_after_query
        self.on_after_step = on_after_step
        self.first_spec_id = first_spec_id
        self.last_spec_id = last_spec_id

    # ---- 위임 + 훅 ----
    def preflight(self):
        return self.inner.preflight()

    def db_now(self):
        return self.inner.db_now()

    def execute_page_query(self, spec, params):
        res = self.inner.execute_page_query(spec, params)
        if self.on_after_query is not None:
            self.on_after_query(spec.query_id, params)
        if (self.on_after_step is not None and self.last_spec_id == spec.query_id
                and not params.recheck_ids):
            self.on_after_step(params.cursor_id, params.page_size)
        return res

    def change_check(self, fixed_upper_id, since, marker_source):
        return self.inner.change_check(fixed_upper_id, since, marker_source)

    def recon_summary(self, fixed_upper_id):
        return self.inner.recon_summary(fixed_upper_id)

    def recon_post_upper(self, fixed_upper_id):
        return self.inner.recon_post_upper(fixed_upper_id)

    # ---- 단일 스냅샷 위임 ----
    def begin_snapshot(self):
        return self.inner.begin_snapshot()

    def snapshot_proof(self):
        return self.inner.snapshot_proof()

    def end_snapshot(self):
        return self.inner.end_snapshot()

    def close(self):
        if hasattr(self.inner, "close"):
            self.inner.close()


class FlakyPgStore:
    def __init__(self, fail_on_page_seq: int, fail_times: int):
        self.fail_on_page_seq = fail_on_page_seq
        self.fail_times = fail_times
        self.attempts = 0
        self.committed: List[Dict[str, Any]] = []

    def commit_page(self, page, findings):
        if page.page_seq == self.fail_on_page_seq and self.attempts < self.fail_times:
            self.attempts += 1
            raise PS.ResultPersistenceError(
                f"simulated persistence failure page={page.page_seq} attempt={self.attempts}")
        self.committed.append({"pageSeq": page.page_seq, "scope": page.scope,
                               "findings": len(findings), "cursorAfter": page.cursor_after})


class Ctx:
    def __init__(self, args):
        self.args = args
        self.dsn = args.dsn
        self.admin_dsn = args.admin_dsn
        self.fixture = Path(args.fixture)
        self.sql = Path(args.sql)
        self.dbname = args.dbname

    def setup(self) -> None:
        psql(self.admin_dsn, f"DROP DATABASE IF EXISTS {self.dbname};")
        psql(self.admin_dsn, f"CREATE DATABASE {self.dbname};")
        psql(self.dsn, file=self.fixture)

    def source(self, *, single_session: bool = False) -> PGS.PsqlSource:
        cls = PGS.PsqlSingleSessionSource if single_session else PGS.PsqlSource
        return cls(self.dsn, self.sql, finding_cap=5000)

    def specs(self) -> List[PS.PageQuerySpec]:
        return PGS.make_page_specs(self.sql)


def make_checks():
    checks: List[Dict[str, Any]] = []

    def rec(name: str, ok: bool, detail: Any = "") -> bool:
        checks.append({"check": name, "pass": bool(ok), "detail": detail})
        return bool(ok)

    return checks, rec


# =====================================================================
# 시나리오
# =====================================================================
def s01_bounded_baseline(ctx: Ctx):
    checks, rec = make_checks()
    ctx.setup()
    specs = ctx.specs()
    required = [s.query_id for s in specs]
    src = ctx.source()
    scanner = PS.PopulationScanner(specs, src, page_size=500, finding_cap=5000,
                                   required_query_ids=required)
    t0 = time.time()
    res = scanner.run()
    m = res.manifest
    v = res.verdict
    k0706 = [f for f in res.findings if f.query_id == "Q-K07-06"]
    k0001 = [f for f in res.findings if f.query_id == "Q-K00-01"]
    k0002 = [f for f in res.findings if f.query_id == "Q-K00-02"]
    checks_map = {
        "verdict": v["verdict"], "pointInTimeComplete": v["pointInTimeComplete"],
        "reasons": v["reasons"],
        "triggerProven": m["triggerProof"].get("update_trigger_proven"),
        "triggerUsesClockTimestamp": m["triggerProof"].get("uses_clock_timestamp"),
        "requiredRulesComplete": m["requiredRulesComplete"],
        "scannedCountTotal": m["totals"]["scannedCountTotal"],
        "dataPages": m["totals"]["dataPages"], "pagesCommitted": m["totals"]["pagesCommitted"],
        "findingsKept": m["totals"]["findingsKept"],
        "k0706": len(k0706), "k0001": len(k0001), "k0002": len(k0002),
        "reconciliation": {k: m["reconciliation"].get(k) for k in
                           ("ok", "failures", "identityDigestMatch", "contentDigestMatch",
                            "identityCoverageProven")},
        "changeCheck": m["changeCheck"],
        "snapshotProof": m["snapshotProof"],
        "elapsedSec": round(time.time() - t0, 2),
    }
    rec("S01 verdict == BOUNDED_SCAN_NO_DRIFT_DETECTED", v["verdict"] == PS.VERDICT_BOUNDED_NO_DRIFT, v["verdict"])
    rec("S01 not POINT_IN_TIME_COMPLETE", v["pointInTimeComplete"] is False, v["pointInTimeComplete"])
    rec("S01 trigger proof true (uses clock_timestamp)",
        m["triggerProof"].get("update_trigger_proven") is True
        and m["triggerProof"].get("uses_clock_timestamp") is True, m["triggerProof"])
    rec("S01 required rules complete (46/46)", m["requiredRulesComplete"] is True, m["requiredRuleFailures"])
    rec("S01 scanned 1,209 rows in 3 data pages", m["totals"]["scannedCountTotal"] == 1209 and m["totals"]["dataPages"] == 3,
        (m["totals"]["scannedCountTotal"], m["totals"]["dataPages"]))
    rec("S01 recon ok + identity/content digest match",
        m["reconciliation"].get("ok") is True and m["reconciliation"].get("identityDigestMatch") is True
        and m["reconciliation"].get("contentDigestMatch") is True, checks_map["reconciliation"])
    rec("S01 marker coverage full 1209/1209",
        m["changeCheck"]["population_rows"] == 1209 and m["changeCheck"]["marker_present_rows"] == 1209
        and m["changeCheck"]["extracted_updated_rows"] == 1209, m["changeCheck"])
    rec("S01 Q-K07-06 findings 7200 / Q-K00-01 8 / Q-K00-02 2",
        len(k0706) == 7200 and len(k0001) == 8 and len(k0002) == 2,
        (len(k0706), len(k0001), len(k0002)))
    rec("S01 findingsKept == 10830", m["totals"]["findingsKept"] == 10830, m["totals"]["findingsKept"])
    rec("S01 every data page has identity/content hash",
        all(p.page_identity_hash is not None and p.page_content_hash is not None
            for p in m["pages"] if p.scope == "main" and p.scanned_count > 0), len(m["pages"]))
    return {"checks": checks, "summary": checks_map}


def s02_shared_snapshot_complete(ctx: Ctx):
    checks, rec = make_checks()
    ctx.setup()
    specs = ctx.specs()
    required = [s.query_id for s in specs]
    src = ctx.source(single_session=True)
    scanner = PS.PopulationScanner(specs, src, page_size=500, finding_cap=5000,
                                   required_query_ids=required,
                                   snapshot_mode=PS.SNAPSHOT_MODE_SHARED)
    t0 = time.time()
    res = scanner.run()
    src.close()
    m = res.manifest
    v = res.verdict
    sp = m["snapshotProof"]
    summary = {
        "verdict": v["verdict"], "pointInTimeComplete": v["pointInTimeComplete"], "reasons": v["reasons"],
        "snapshotProof": sp, "scannedCountTotal": m["totals"]["scannedCountTotal"],
        "findingsKept": m["totals"]["findingsKept"], "reconciliation": {
            k: m["reconciliation"].get(k) for k in ("ok", "identityDigestMatch", "contentDigestMatch")},
        "triggerProven": m["triggerProof"].get("update_trigger_proven"),
        "elapsedSec": round(time.time() - t0, 2),
    }
    rec("S02 verdict == POINT_IN_TIME_COMPLETE", v["verdict"] == PS.VERDICT_COMPLETE, v["verdict"])
    rec("S02 pointInTimeComplete True", v["pointInTimeComplete"] is True, v["pointInTimeComplete"])
    rec("S02 snapshot proof valid",
        sp.get("shared_snapshot_proven") is True and sp.get("snapshot_before") == sp.get("snapshot_after")
        and sp.get("txid_snapshot_before") == sp.get("txid_snapshot_after"), sp)
    rec("S02 isolation repeatable read + read_only + same backend pid",
        "repeatable read" in str(sp.get("isolation_level", "")).lower() and sp.get("read_only") is True
        and sp.get("backend_pid_before") == sp.get("backend_pid_after"), sp)
    rec("S02 scanned 1209 / findingsKept 10830", m["totals"]["scannedCountTotal"] == 1209
        and m["totals"]["findingsKept"] == 10830, (m["totals"]["scannedCountTotal"], m["totals"]["findingsKept"]))
    rec("S02 recon ok + digests match", m["reconciliation"].get("ok") is True
        and m["reconciliation"].get("identityDigestMatch") is True
        and m["reconciliation"].get("contentDigestMatch") is True, summary["reconciliation"])
    return {"checks": checks, "summary": summary}


def s03_shared_snapshot_with_concurrent_commit(ctx: Ctx):
    checks, rec = make_checks()
    ctx.setup()
    specs = ctx.specs()
    required = [s.query_id for s in specs]
    src = ctx.source(single_session=True)
    mutation = {"done": False, "sql": None, "out": None}

    def after_step(cursor_id, page_size):
        if cursor_id == 0 and not mutation["done"]:
            mutation["done"] = True
            mutation["sql"] = ("UPDATE public.dart_disclosures SET extracted = "
                               "jsonb_set(extracted, '{fundingAmount}', '7000000') WHERE id = 5")
            mutation["out"] = psql(ctx.dsn, mutation["sql"])
    hooked = HookedSource(src, on_after_step=after_step, last_spec_id=specs[-1].query_id)
    scanner = PS.PopulationScanner(specs, hooked, page_size=500, finding_cap=5000,
                                   required_query_ids=required,
                                   snapshot_mode=PS.SNAPSHOT_MODE_SHARED)
    res = scanner.run()
    hooked.close()
    m = res.manifest
    v = res.verdict
    fresh = ctx.source().fresh_recon_digest()
    row_after = psql_json(ctx.dsn, "SELECT id, extracted->>'fundingAmount' AS funding FROM public.dart_disclosures WHERE id=5")[0]
    summary = {
        "verdict": v["verdict"], "pointInTimeComplete": v["pointInTimeComplete"],
        "mutationDone": mutation["done"], "rowAfter": row_after,
        "scanReconContentHash": m["recon"]["contentHash"], "freshReconContentHash": fresh["contentHash"],
        "changeCheck": m["changeCheck"], "snapshotProof": m["snapshotProof"],
        "elapsedSec": None,
    }
    rec("S03 concurrent commit executed mid-scan", mutation["done"] is True, mutation)
    rec("S03 fresh post-scan read sees fundingAmount 7000000 (commit persisted)", row_after["funding"] == "7000000", row_after)
    rec("S03 scan snapshot content hash differs from fresh post-commit hash",
        m["recon"]["contentHash"] != fresh["contentHash"],
        (m["recon"]["contentHash"], fresh["contentHash"]))
    rec("S03 verdict still POINT_IN_TIME_COMPLETE (snapshot did not see commit)",
        v["verdict"] == PS.VERDICT_COMPLETE and v["pointInTimeComplete"] is True, v["verdict"])
    rec("S03 snapshot proof valid", m["snapshotProof"].get("shared_snapshot_proven") is True, m["snapshotProof"])
    return {"checks": checks, "summary": summary}


def s04_bounded_mid_scan_change_detected(ctx: Ctx):
    checks, rec = make_checks()
    ctx.setup()
    specs = ctx.specs()
    required = [s.query_id for s in specs]
    src = ctx.source()
    mutation = {"done": False}

    def after_step(cursor_id, page_size):
        if cursor_id == 0 and not mutation["done"]:
            mutation["done"] = True
            psql(ctx.dsn, "UPDATE public.dart_disclosures SET extracted = "
                          "jsonb_set(extracted, '{fundingAmount}', '7000000') WHERE id = 5")
    hooked = HookedSource(src, on_after_step=after_step, last_spec_id=specs[-1].query_id)
    scanner = PS.PopulationScanner(specs, hooked, page_size=500, finding_cap=5000,
                                   required_query_ids=required)
    res = scanner.run()
    m = res.manifest
    v = res.verdict
    summary = {
        "verdict": v["verdict"], "pointInTimeComplete": v["pointInTimeComplete"], "reasons": v["reasons"],
        "initialChangedIds": m["initialChangeCheck"]["changed_ids"],
        "recheckRounds": len(m["recheckRounds"]),
        "contentDigestMatch": m["reconciliation"].get("contentDigestMatch"),
        "contentDigestExplainedByRecheck": m["reconciliation"].get("contentDigestExplainedByRecheck"),
        "finalChangeCheckFindingTotal": m["changeCheck"].get("finding_total"),
    }
    rec("S04 mutation executed", mutation["done"] is True, mutation)
    rec("S04 change marker detected id=5", m["initialChangeCheck"]["changed_ids"] == [5], m["initialChangeCheck"])
    rec("S04 1 recheck round executed", len(m["recheckRounds"]) == 1, len(m["recheckRounds"]))
    rec("S04 verdict BOUNDED_SCAN_NO_DRIFT_DETECTED (not COMPLETE)",
        v["verdict"] == PS.VERDICT_BOUNDED_NO_DRIFT and v["pointInTimeComplete"] is False, v["verdict"])
    rec("S04 digest mismatch explained by clean recheck",
        m["reconciliation"].get("contentDigestMatch") is False
        and m["reconciliation"].get("contentDigestExplainedByRecheck") is True,
        {k: m["reconciliation"].get(k) for k in ("contentDigestMatch", "contentDigestExplainedByRecheck")})
    return {"checks": checks, "summary": summary}


def s05_bounded_prestart_tx_commit(ctx: Ctx):
    checks, rec = make_checks()
    ctx.setup()
    specs = ctx.specs()
    required = [s.query_id for s in specs]
    aux = PersistentPsql(ctx.dsn)
    # 조사 시작 전에 시작된 트랜잭션: UPDATE 실행 시점에 trigger 가 clock_timestamp() 로
    # 마커를 찍는다(조사 시작 시각보다 이전). 아직 커밋하지 않는다.
    aux.exec("BEGIN")
    aux.exec("UPDATE public.dart_disclosures SET extracted = "
             "jsonb_set(extracted, '{fundingAmount}', '7000000') WHERE id = 5")
    time.sleep(0.05)   # 조사 시작 시각이 마커보다 뒤가 되도록
    marker_row = psql_json(ctx.dsn, "SELECT extracted_updated_at::text AS m FROM public.dart_disclosures WHERE id=5")
    # 위 조회는 다른 세션이라 커밋 전 값(옛 마커)을 본다 — 마커 시각 자체는 aux 세션에서 확인
    aux_marker = aux.exec("SELECT extracted_updated_at::text, clock_timestamp()::text FROM public.dart_disclosures WHERE id=5").strip()
    src = ctx.source()
    mutation = {"done": False, "marker": aux_marker}

    def after_step(cursor_id, page_size):
        if cursor_id == 0 and not mutation["done"]:
            mutation["done"] = True
            aux.exec("COMMIT")
    hooked = HookedSource(src, on_after_step=after_step, last_spec_id=specs[-1].query_id)
    scanner = PS.PopulationScanner(specs, hooked, page_size=500, finding_cap=5000,
                                   required_query_ids=required)
    res = scanner.run()
    aux.close()
    m = res.manifest
    v = res.verdict
    summary = {
        "verdict": v["verdict"], "pointInTimeComplete": v["pointInTimeComplete"], "reasons": v["reasons"],
        "auxMarker": aux_marker, "commitDone": mutation["done"],
        "initialChangeCheck": m["initialChangeCheck"],
        "finalChangeCheck": m["changeCheck"],
        "contentDigestMatch": m["reconciliation"].get("contentDigestMatch"),
        "contentDrift": m["reconciliation"].get("contentDrift"),
    }
    rec("S05 pre-start tx updated & committed mid-scan", mutation["done"] is True, mutation["marker"])
    rec("S05 marker-based change check missed late commit (finding_total == 0)",
        m["initialChangeCheck"]["finding_total"] == 0, m["initialChangeCheck"])
    rec("S05 content version digest caught drift", m["reconciliation"].get("contentDigestMatch") is False,
        m["reconciliation"].get("contentDigestMatch"))
    rec("S05 verdict RESIDUAL_DRIFT (not COMPLETE, not bounded)",
        v["verdict"] == PS.VERDICT_RESIDUAL_DRIFT and v["pointInTimeComplete"] is False, v["verdict"])
    rec("S05 reason CONTENT_VERSION_DRIFT present", "CONTENT_VERSION_DRIFT" in v["reasons"], v["reasons"])
    return {"checks": checks, "summary": summary}


def s06_marker_one_row_only(ctx: Ctx):
    checks, rec = make_checks()
    ctx.setup()
    psql(ctx.dsn,
         "ALTER TABLE public.dart_disclosures DISABLE TRIGGER trg_dart_disclosures_extracted_updated_at;"
         "UPDATE public.dart_disclosures SET extracted_updated_at = CASE WHEN id=1 THEN extracted_updated_at ELSE NULL END,"
         " extracted_at = CASE WHEN id=1 THEN extracted_at ELSE NULL END;"
         "ALTER TABLE public.dart_disclosures ENABLE TRIGGER trg_dart_disclosures_extracted_updated_at;")
    specs = ctx.specs()
    required = [s.query_id for s in specs]
    scanner = PS.PopulationScanner(specs, ctx.source(), page_size=500, finding_cap=5000,
                                   required_query_ids=required)
    res = scanner.run()
    m = res.manifest
    v = res.verdict
    summary = {"verdict": v["verdict"], "pointInTimeComplete": v["pointInTimeComplete"],
               "reasons": v["reasons"], "changeCheck": m["changeCheck"],
               "triggerProven": m["triggerProof"].get("update_trigger_proven")}
    rec("S06 marker 1/1209 detected (marker_present=1, extracted_updated=1)",
        m["changeCheck"]["population_rows"] == 1209 and m["changeCheck"]["marker_present_rows"] == 1
        and m["changeCheck"]["extracted_updated_rows"] == 1, m["changeCheck"])
    rec("S06 trigger still proven (isolates marker coverage rule)",
        m["triggerProof"].get("update_trigger_proven") is True, m["triggerProof"])
    rec("S06 verdict POINT_IN_TIME_UNVERIFIED (not COMPLETE)",
        v["verdict"] == PS.VERDICT_UNVERIFIED and v["pointInTimeComplete"] is False, v["verdict"])
    rec("S06 reason MARKER_COVERAGE_INCOMPLETE present",
        any("MARKER_COVERAGE_INCOMPLETE(1/1209" in x for x in v["reasons"]), v["reasons"])
    return {"checks": checks, "summary": summary}


def s06b_marker_partial_null(ctx: Ctx):
    checks, rec = make_checks()
    ctx.setup()
    psql(ctx.dsn,
         "ALTER TABLE public.dart_disclosures DISABLE TRIGGER trg_dart_disclosures_extracted_updated_at;"
         "UPDATE public.dart_disclosures SET extracted_updated_at = NULL, extracted_at = NULL WHERE id <= 400;"
         "ALTER TABLE public.dart_disclosures ENABLE TRIGGER trg_dart_disclosures_extracted_updated_at;")
    specs = ctx.specs()
    scanner = PS.PopulationScanner(specs, ctx.source(), page_size=500, finding_cap=5000,
                                   required_query_ids=[s.query_id for s in specs])
    res = scanner.run()
    m = res.manifest
    v = res.verdict
    summary = {"verdict": v["verdict"], "pointInTimeComplete": v["pointInTimeComplete"],
               "reasons": v["reasons"], "changeCheck": m["changeCheck"]}
    rec("S06b partial null markers (809/1209 present, 400 null)",
        m["changeCheck"]["population_rows"] == 1209 and m["changeCheck"]["marker_present_rows"] == 809
        and m["changeCheck"]["extracted_updated_rows"] == 809, m["changeCheck"])
    rec("S06b verdict POINT_IN_TIME_UNVERIFIED (not COMPLETE)",
        v["verdict"] == PS.VERDICT_UNVERIFIED and v["pointInTimeComplete"] is False, v["verdict"])
    rec("S06b reason MARKER_COVERAGE_INCOMPLETE(809/1209) present",
        any("MARKER_COVERAGE_INCOMPLETE(809/1209" in x for x in v["reasons"]), v["reasons"])
    return {"checks": checks, "summary": summary}


def s07_no_trigger_guarantee(ctx: Ctx):
    checks, rec = make_checks()
    ctx.setup()
    psql(ctx.dsn, "DROP TRIGGER trg_dart_disclosures_extracted_updated_at ON public.dart_disclosures;")
    specs = ctx.specs()
    required = [s.query_id for s in specs]
    scanner = PS.PopulationScanner(specs, ctx.source(), page_size=500, finding_cap=5000,
                                   required_query_ids=required)
    res = scanner.run()
    m = res.manifest
    v = res.verdict
    summary = {"verdict": v["verdict"], "pointInTimeComplete": v["pointInTimeComplete"],
               "reasons": v["reasons"], "triggerProof": m["triggerProof"],
               "changeCheck": m["changeCheck"]}
    rec("S07 trigger proof false (column & markers exist, no trigger)",
        m["triggerProof"].get("update_trigger_proven") is False
        and m["changeCheck"]["extracted_updated_rows"] == 1209, m["triggerProof"])
    rec("S07 verdict POINT_IN_TIME_UNVERIFIED", v["verdict"] == PS.VERDICT_UNVERIFIED, v["verdict"])
    rec("S07 reason TRIGGER_NOT_PROVEN", "TRIGGER_NOT_PROVEN" in v["reasons"], v["reasons"])
    return {"checks": checks, "summary": summary}


def s08_is_fixture_flip(ctx: Ctx):
    checks, rec = make_checks()
    ctx.setup()
    specs = ctx.specs()
    required = [s.query_id for s in specs]
    src = ctx.source()
    mutation = {"done": False}

    def after_step(cursor_id, page_size):
        if cursor_id == 0 and not mutation["done"]:
            mutation["done"] = True
            psql(ctx.dsn, "UPDATE public.dart_disclosures SET is_fixture = true WHERE id = 3")
    hooked = HookedSource(src, on_after_step=after_step, last_spec_id=specs[-1].query_id)
    scanner = PS.PopulationScanner(specs, hooked, page_size=500, finding_cap=5000,
                                   required_query_ids=required)
    res = scanner.run()
    m = res.manifest
    v = res.verdict
    summary = {"verdict": v["verdict"], "scanned": m["totals"]["scannedCountTotal"],
               "reconUniverse": m["recon"]["scanUniverseRows"],
               "failures": m["reconciliation"]["failures"]}
    rec("S08 scanned 1209 vs recon universe 1208", m["totals"]["scannedCountTotal"] == 1209
        and m["recon"]["scanUniverseRows"] == 1208, summary)
    rec("S08 verdict RECONCILIATION_MISMATCH", v["verdict"] == PS.VERDICT_RECON_MISMATCH, v["verdict"])
    rec("S08 SCANNED_TOTAL failure recorded",
        any("SCANNED_TOTAL" in f for f in m["reconciliation"]["failures"]), m["reconciliation"]["failures"])
    return {"checks": checks, "summary": summary}


def s09_middle_id_swap_same_bounds(ctx: Ctx):
    checks, rec = make_checks()
    ctx.setup()
    # 사전: id 299 결번(비픽스처 1208행, min1 max1209)
    psql(ctx.dsn, "DELETE FROM public.dart_disclosures WHERE id = 299")
    specs = ctx.specs()
    required = [s.query_id for s in specs]
    src = ctx.source()
    mutation = {"done": False}

    def after_step(cursor_id, page_size):
        # page1(cursor 0, page_size 300) 은 id 1..298,300,301 을 읽고 커서 301.
        # 이후 id 250 삭제 + id 299 삽입 → 총계·최소·최대 동일, 중간 ID 집합만 변경.
        if cursor_id == 0 and not mutation["done"]:
            mutation["done"] = True
            psql(ctx.dsn,
                 "DELETE FROM public.dart_disclosures WHERE id = 250;"
                 "INSERT INTO public.dart_disclosures "
                 "(id, receipt_no, report_date, title, category, corp_name, category_code, is_fixture, extracted,"
                 " summary, dart_url, status, parser_version, extracted_at, extracted_updated_at, created_at) "
                 "VALUES (299, 'FIX000299', DATE '2026-12-20', '전환사채권 발행결정', '유상증자', '픽스처회사299', 'B', false,"
                 " '{\"fundingAmount\":5000000000,\"category\":\"유상증자\"}'::jsonb, '', 'https://example.invalid/299',"
                 " 'sent', '2026-12-09.1', TIMESTAMPTZ '2026-12-27 09:00:00+09', TIMESTAMPTZ '2026-12-27 09:00:00+09',"
                 " TIMESTAMPTZ '2026-12-27 09:00:00+09')")
    hooked = HookedSource(src, on_after_step=after_step, last_spec_id=specs[-1].query_id)
    scanner = PS.PopulationScanner(specs, hooked, page_size=300, finding_cap=5000,
                                   required_query_ids=required)
    res = scanner.run()
    m = res.manifest
    v = res.verdict
    fails = m["reconciliation"]["failures"]
    summary = {"verdict": v["verdict"], "mutationDone": mutation["done"],
               "scanned": m["totals"]["scannedCountTotal"],
               "reconUniverse": m["recon"]["scanUniverseRows"],
               "reconMin": m["recon"]["minId"], "reconMax": m["recon"]["maxId"],
               "failures": fails, "identityDigestMatch": m["reconciliation"].get("identityDigestMatch")}
    rec("S09 mutation done (delete id250 + insert id299)", mutation["done"] is True, mutation)
    rec("S09 count/min/max identical (scanned 1208, recon 1208, min1 max1209)",
        m["totals"]["scannedCountTotal"] == 1208 and m["recon"]["scanUniverseRows"] == 1208
        and m["recon"]["minId"] == 1 and m["recon"]["maxId"] == 1209, summary)
    rec("S09 IDENTITY_HASH_MISMATCH recorded (no count/shape failure)",
        any("IDENTITY_HASH_MISMATCH" in f for f in fails)
        and not any("SCANNED_TOTAL" in f or f.startswith("SHAPE_TOTAL") for f in fails), fails)
    rec("S09 verdict RECONCILIATION_MISMATCH", v["verdict"] == PS.VERDICT_RECON_MISMATCH, v["verdict"])
    return {"checks": checks, "summary": summary}


def s09b_same_page_content_change(ctx: Ctx):
    checks, rec = make_checks()
    ctx.setup()
    specs = ctx.specs()
    src = ctx.source()
    mutation = {"done": False}

    def after_query(qid, params):
        if qid == specs[0].query_id and params.cursor_id == 0 and not params.recheck_ids and not mutation["done"]:
            mutation["done"] = True
            psql(ctx.dsn, "UPDATE public.dart_disclosures SET extracted = "
                          "jsonb_set(extracted, '{fundingAmount}', '6000000000') WHERE id = 3")

    hooked = HookedSource(src, on_after_query=after_query)
    scanner = PS.PopulationScanner(specs, hooked, page_size=500, finding_cap=5000,
                                   required_query_ids=[s.query_id for s in specs])
    res = scanner.run()
    m = res.manifest
    v = res.verdict
    summary = {"verdict": v["verdict"], "aborted": m.get("aborted"),
               "mutationDone": mutation["done"]}
    rec("S09b content changed between rule queries on same page", mutation["done"] is True, mutation)
    rec("S09b aborted PAGE_CONTENT_MISMATCH", (m.get("aborted") or {}).get("reason") == "PAGE_CONTENT_MISMATCH",
        m.get("aborted"))
    rec("S09b verdict INCOMPLETE", v["verdict"] == PS.VERDICT_INCOMPLETE, v["verdict"])
    return {"checks": checks, "summary": summary}


def s10a_persistence_retry(ctx: Ctx):
    checks, rec = make_checks()
    ctx.setup()
    specs = ctx.specs()
    store = FlakyPgStore(fail_on_page_seq=2, fail_times=1)
    scanner = PS.PopulationScanner(specs, ctx.source(), page_size=500, finding_cap=5000,
                                   required_query_ids=[s.query_id for s in specs],
                                   result_store=store)
    res = scanner.run()
    m = res.manifest
    v = res.verdict
    summary = {"verdict": v["verdict"], "persistRetries": m["totals"]["persistRetries"],
               "pagesCommitted": m["totals"]["pagesCommitted"], "findingsKept": m["totals"]["findingsKept"],
               "committed": store.committed, "persistRetryEvents": m["persistRetryEvents"],
               "uniqueUid": len({f.uid for f in res.findings}) == len(res.findings)}
    rec("S10a 1 persistence retry", m["totals"]["persistRetries"] == 1
        and len(m["persistRetryEvents"]) == 1, m["persistRetryEvents"])
    rec("S10a 4 pages committed once (3 data + 1 terminal)",
        m["totals"]["pagesCommitted"] == 4 and [c["pageSeq"] for c in store.committed] == [1, 2, 3, 4],
        store.committed)
    rec("S10a findings 10830, no duplicate uid",
        m["totals"]["findingsKept"] == 10830 and len({f.uid for f in res.findings}) == len(res.findings),
        m["totals"]["findingsKept"])
    rec("S10a verdict BOUNDED_SCAN_NO_DRIFT_DETECTED",
        v["verdict"] == PS.VERDICT_BOUNDED_NO_DRIFT, v["verdict"])
    return {"checks": checks, "summary": summary}


def s10b_persistence_exhausted(ctx: Ctx):
    checks, rec = make_checks()
    ctx.setup()
    specs = ctx.specs()
    store = FlakyPgStore(fail_on_page_seq=2, fail_times=99)
    scanner = PS.PopulationScanner(specs, ctx.source(), page_size=500, finding_cap=5000,
                                   required_query_ids=[s.query_id for s in specs],
                                   result_store=store, max_persist_retries=1)
    res = scanner.run()
    m = res.manifest
    v = res.verdict
    summary = {"verdict": v["verdict"], "aborted": m.get("aborted"),
               "persistRetries": m["totals"]["persistRetries"],
               "pagesCommitted": m["totals"]["pagesCommitted"],
               "findingsKept": m["totals"]["findingsKept"],
               "committed": store.committed, "persistFailures": m["persistFailures"]}
    rec("S10b aborted RESULT_PERSISTENCE_FAILED",
        (m.get("aborted") or {}).get("reason") == "RESULT_PERSISTENCE_FAILED", m.get("aborted"))
    rec("S10b 2 attempts (1 + 1 retry), only page1 committed",
        m["totals"]["persistRetries"] == 2 and m["totals"]["pagesCommitted"] == 1
        and [c["pageSeq"] for c in store.committed] == [1], (m["totals"]["persistRetries"], store.committed))
    rec("S10b no findings from failed page2 (findingsKept < 10830)", 0 < m["totals"]["findingsKept"] < 10830,
        m["totals"]["findingsKept"])
    rec("S10b verdict INCOMPLETE", v["verdict"] == PS.VERDICT_INCOMPLETE, v["verdict"])
    return {"checks": checks, "summary": summary}


def s11_required_rule_missing(ctx: Ctx):
    checks, rec = make_checks()
    ctx.setup()
    all_specs = ctx.specs()
    required = [s.query_id for s in all_specs]
    omitted = "Q-K08-06"
    specs = [s for s in all_specs if s.query_id != omitted]
    scanner = PS.PopulationScanner(specs, ctx.source(), page_size=500, finding_cap=5000,
                                   required_query_ids=required)
    res = scanner.run()
    m = res.manifest
    v = res.verdict
    summary = {"verdict": v["verdict"], "requiredRulesComplete": m["requiredRulesComplete"],
               "requiredRuleFailures": m["requiredRuleFailures"], "reasons": v["reasons"]}
    rec("S11 requiredRulesComplete False", m["requiredRulesComplete"] is False, m["requiredRuleFailures"])
    rec("S11 REQUIRED_RULE_NOT_CONFIGURED:Q-K08-06",
        f"REQUIRED_RULE_NOT_CONFIGURED:{omitted}" in m["requiredRuleFailures"], m["requiredRuleFailures"])
    rec("S11 verdict INCOMPLETE", v["verdict"] == PS.VERDICT_INCOMPLETE, v["verdict"])
    return {"checks": checks, "summary": summary}


SCENARIOS: Dict[str, Callable[[Ctx], Dict[str, Any]]] = {
    "S01": s01_bounded_baseline,
    "S02": s02_shared_snapshot_complete,
    "S03": s03_shared_snapshot_with_concurrent_commit,
    "S04": s04_bounded_mid_scan_change_detected,
    "S05": s05_bounded_prestart_tx_commit,
    "S06": s06_marker_one_row_only,
    "S06b": s06b_marker_partial_null,
    "S07": s07_no_trigger_guarantee,
    "S08": s08_is_fixture_flip,
    "S09": s09_middle_id_swap_same_bounds,
    "S09b": s09b_same_page_content_change,
    "S10a": s10a_persistence_retry,
    "S10b": s10b_persistence_exhausted,
    "S11": s11_required_rule_missing,
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dsn", default=f"postgresql://postgres@127.0.0.1:55433/{DEFAULT_DB}")
    ap.add_argument("--admin-dsn", default="postgresql://postgres@127.0.0.1:55433/postgres")
    ap.add_argument("--dbname", default=DEFAULT_DB)
    ap.add_argument("--fixture", default=str(HERE / "pg18_fixture_v3.sql"))
    ap.add_argument("--sql", default=str(ROOT / "readonly-query-plan-v3.sql"))
    ap.add_argument("--out", default=str(HERE / "pg18-verify-result.json"))
    ap.add_argument("--scenarios", default="all")
    args = ap.parse_args()

    for dsn in (args.dsn, args.admin_dsn):
        h = PGS._check_local_dsn(dsn)
        if h not in PGS.ALLOWED_HOSTS:
            raise SystemExit("non-local host refused")
    if not args.dbname.startswith("d03_p2b_"):
        raise SystemExit("db name must start with d03_p2b_")

    out_path = Path(args.out)
    existing: Dict[str, Any] = {}
    if out_path.exists():
        try:
            existing = json.loads(out_path.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            existing = {}

    names = list(SCENARIOS.keys()) if args.scenarios == "all" else [s.strip() for s in args.scenarios.split(",") if s.strip()]
    ctx = Ctx(args)
    results = dict(existing.get("scenarios") or {})
    t_all = time.time()
    for name in names:
        fn = SCENARIOS.get(name)
        if fn is None:
            print("UNKNOWN scenario", name)
            continue
        t0 = time.time()
        try:
            res = fn(ctx)
            res["scenario"] = name
            res["elapsedSec"] = round(time.time() - t0, 2)
            results[name] = res
            passed = sum(1 for c in res["checks"] if c["pass"])
            failed = [c for c in res["checks"] if not c["pass"]]
            print(json.dumps({"scenario": name, "passed": passed, "failed": len(failed),
                              "elapsedSec": res["elapsedSec"],
                              "failedChecks": [c["check"] for c in failed]}, ensure_ascii=False),
                  flush=True)
            for c in failed:
                print("   FAIL", c["check"], str(c["detail"])[:500], flush=True)
        except Exception:  # noqa: BLE001
            results[name] = {"scenario": name, "error": traceback.format_exc()[-1500:], "checks": []}
            print(json.dumps({"scenario": name, "error": True}, ensure_ascii=False), flush=True)
            print(traceback.format_exc()[-1000:], flush=True)

        all_checks = [c for r in results.values() for c in r.get("checks", [])]
        out = {
            "schema": "d03-p2b-pg18-verify-result-v1",
            "generatedAt": time.strftime("%Y-%m-%d %H:%M:%S%z"),
            "engine": "PostgreSQL 18.7 (Debian 18.7-1.pgdg13+5) isolated one-off 127.0.0.1:55433",
            "sqlPath": args.sql,
            "fixture": args.fixture,
            "operatingDbAccess": "NONE (local isolated synthetic DB only)",
            "scenariosExecuted": sorted(results.keys()),
            "checksTotal": len(all_checks),
            "checksPassed": sum(1 for c in all_checks if c["pass"]),
            "checksFailed": sum(1 for c in all_checks if not c["pass"]),
            "allPassed": bool(all_checks) and all(c["pass"] for c in all_checks)
                         and not any(r.get("error") for r in results.values()),
            "elapsedTotalSec": round(time.time() - t_all, 2),
            "scenarios": results,
        }
        out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2, default=str) + "\n",
                            encoding="utf-8")

    print(json.dumps({"checksTotal": out["checksTotal"], "checksPassed": out["checksPassed"],
                      "checksFailed": out["checksFailed"], "allPassed": out["allPassed"]}, ensure_ascii=False))
    return 0 if out["allPassed"] else 1


if __name__ == "__main__":
    sys.exit(main())
