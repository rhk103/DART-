#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
D-03 P2-R1-C | pg18_link/load_measure_17401.py
격리 PostgreSQL 18.7 (127.0.0.1:55437, 일회성 합성 DB d03_p2r1c_load)에서
합성 17,401행 모집단을 v4 실행기·46페이지형 SQL 로 실제 스캔해 부하를 측정한다.

측정 항목 (EXT-P2-03 · v8.31 §5 · R1-C 브리프):
  · 합성 데이터 규모 (17,401행 이상 생성 확인)
  · 실제 46페이지형 SQL 호출 수 (페이지 스텝 × 46, 쿼리별 균일 호출)
  · 총 소요시간 (L1 bounded / L2 shared snapshot / L3 보존 재시도 / L4 보존 실패 중단)
  · 최대 메모리 (PostgreSQL 서버 프로세스 RSS 합계 peak, Python 프로세스 maxrss)
  · 임시 공간 (PGDATA 크기, pg_stat_database temp_bytes, /workspace/.tmp/d03_r1c 총량)
  · 재시도 (persistRetries · retryEvents · resplitEvents)
  · 결과 보존 및 재개 동작 (디스크 SQLite ResultStore: 페이지 원자 커밋·부분 커밋 롤백·
    응답 유실 멱등 재시도·상한 초과 시 커밋 페이지 보존·재개 지점 cursor)

안전 경계:
  · DSN 호스트 127.0.0.1 만, DB 이름 d03_p2r1c_ 접두만.
  · 운영 DB·운영 자격증명·실데이터 복제 0. 전부 합성 fixture(pg18_fixture_load_17401.sql).
  · 쓰기(UPDATE 등) 0 — L1~L4 는 순수 읽기 + 합성 ResultStore 로컬 파일뿐.

출력: load-measure-result.json
"""
from __future__ import annotations

import argparse
import json
import os
import resource
import sqlite3
import subprocess
import sys
import threading
import time
import traceback
from pathlib import Path
from typing import Any, Dict, List, Optional

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for p in (str(HERE), str(ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

import population_scanner as PS  # noqa: E402
import psql_source_v4 as PGS  # noqa: E402

DEFAULT_DB = "d03_p2r1c_load"
BASE = Path("/workspace/.tmp/d03_r1c")
PGDATA = BASE / "pgdata"
FIXTURE = HERE / "pg18_fixture_load_17401.sql"
SQL_PATH = ROOT / "readonly-query-plan-v4.sql"
INV_PATH = ROOT / "query-inventory-v4.json"
PAGE_SIZE = 2000
FINDING_CAP = 5000
RESOURCE_CAP_BYTES = 1024 ** 3   # 1.0 GiB


def psql(dsn: str, sql: Optional[str] = None, *, file: Optional[Path] = None,
         check: bool = True) -> str:
    args = ["psql", "-X", "-q", "-v", "ON_ERROR_STOP=1", dsn]
    if sql is not None:
        args += ["-c", sql]
    if file is not None:
        args += ["-f", str(file)]
    proc = subprocess.run(args, capture_output=True, text=True, timeout=300)
    if check and proc.returncode != 0:
        raise RuntimeError(f"psql failed rc={proc.returncode}: {proc.stderr.strip()[:800]}")
    return proc.stdout


def psql_json(dsn: str, sql: str) -> Any:
    q = sql.strip().rstrip(";")
    wrapped = f"SELECT coalesce(json_agg(row_to_json(t)), '[]'::json) FROM ({q}) t;"
    proc = subprocess.run(["psql", "-X", "-q", "-A", "-t", "-v", "ON_ERROR_STOP=1", dsn],
                          input=wrapped, capture_output=True, text=True, timeout=300)
    if proc.returncode != 0:
        raise RuntimeError(f"psql_json failed: {proc.stderr.strip()[:800]}")
    out = proc.stdout.strip()
    return json.loads(out) if out else []


def du_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    total = 0
    for root, _dirs, files in os.walk(path):
        for f in files:
            try:
                total += os.lstat(os.path.join(root, f)).st_size
            except OSError:
                pass
    return total


class RssSampler(threading.Thread):
    """PostgreSQL 서버 프로세스(우리 격리 인스턴스) RSS 합계를 주기적으로 표본화한다."""

    def __init__(self, interval: float = 0.02):
        super().__init__(daemon=True)
        self.interval = interval
        self._stop_ev = threading.Event()
        self.samples: List[int] = []
        self.peak = 0
        self.proc_count_peak = 0

    def _is_our_pg(self, cmd: bytes) -> bool:
        if not cmd:
            return False
        return (b"d03_r1c/pgdata" in cmd) or cmd.startswith(b"postgres:") or (
            b"/d03_r1c/pg_setup/sysroot/usr/lib/postgresql/18/bin/postgres" in cmd)

    def sample_once(self) -> None:
        total = 0
        count = 0
        for pid in os.listdir("/proc"):
            if not pid.isdigit():
                continue
            try:
                with open(f"/proc/{pid}/cmdline", "rb") as f:
                    cmd = f.read()
                if not self._is_our_pg(cmd):
                    continue
                with open(f"/proc/{pid}/status", "r", encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        if line.startswith("VmRSS:"):
                            total += int(line.split()[1]) * 1024
                            count += 1
                            break
            except (OSError, ValueError):
                continue
        if total > 0:
            self.samples.append(total)
            self.peak = max(self.peak, total)
            self.proc_count_peak = max(self.proc_count_peak, count)

    def run(self) -> None:
        while not self._stop_ev.is_set():
            self.sample_once()
            self._stop_ev.wait(self.interval)

    def stop(self) -> None:
        self._stop_ev.set()
        self.join(timeout=2)
        self.sample_once()


class CountingSource:
    """PageSource 위임 + 실제 호출 수 계측."""

    def __init__(self, inner):
        self.inner = inner
        self.page_query_calls = 0
        self.per_query: Dict[str, int] = {}
        self.extra_calls = {"preflight": 0, "change_check": 0, "recon_summary": 0,
                            "recon_post_upper": 0, "snapshot_proof": 0, "db_now": 0}
        self.extra_tokens: List[str] = []

    def preflight(self):
        self.extra_calls["preflight"] += 1
        return self.inner.preflight()

    def db_now(self):
        self.extra_calls["db_now"] += 1
        return self.inner.db_now()

    def execute_page_query(self, spec, params):
        self.page_query_calls += 1
        self.per_query[spec.query_id] = self.per_query.get(spec.query_id, 0) + 1
        return self.inner.execute_page_query(spec, params)

    def change_check(self, fixed_upper_id, since, marker_source):
        self.extra_calls["change_check"] += 1
        self.extra_tokens.append("change_check")
        return self.inner.change_check(fixed_upper_id, since, marker_source)

    def recon_summary(self, fixed_upper_id):
        self.extra_calls["recon_summary"] += 1
        self.extra_tokens.append("recon_summary")
        return self.inner.recon_summary(fixed_upper_id)

    def recon_post_upper(self, fixed_upper_id):
        self.extra_calls["recon_post_upper"] += 1
        self.extra_tokens.append("recon_post_upper")
        return self.inner.recon_post_upper(fixed_upper_id)

    def begin_snapshot(self):
        return self.inner.begin_snapshot()

    def snapshot_proof(self):
        self.extra_calls["snapshot_proof"] += 1
        return self.inner.snapshot_proof()

    def end_snapshot(self):
        return self.inner.end_snapshot()

    def close(self):
        if hasattr(self.inner, "close"):
            self.inner.close()


class SqliteResultStore:
    """디스크 SQLite ResultStore — 페이지 완료와 결과 보존을 한 트랜잭션으로 원자 커밋."""

    def __init__(self, path: Path, *, fail_on_page_seq: Optional[int] = None, fail_times: int = 0,
                 ambiguous_on_page_seq: Optional[int] = None):
        self.path = Path(path)
        if self.path.exists():
            self.path.unlink()
        self.conn = sqlite3.connect(str(self.path))
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA synchronous=NORMAL")
        self.conn.execute(
            "CREATE TABLE IF NOT EXISTS committed_pages ("
            " page_seq INTEGER PRIMARY KEY, scope TEXT, cursor_before INTEGER, cursor_after INTEGER,"
            " scanned_count INTEGER, finding_count INTEGER, attempt INTEGER)")
        self.conn.execute(
            "CREATE TABLE IF NOT EXISTS findings (uid TEXT PRIMARY KEY, query_id TEXT,"
            " page_seq INTEGER, finding_ord INTEGER, payload TEXT)")
        self.conn.commit()
        self.fail_on_page_seq = fail_on_page_seq
        self.fail_times = fail_times
        self.ambiguous_on_page_seq = ambiguous_on_page_seq
        self.fail_count = 0
        self.ambiguous_fired = False
        self.attempts: List[int] = []
        self.staged = None
        self.duplicate_noops = 0
        self.commit_seconds_total = 0.0
        self.commit_calls = 0

    def _write(self, page, findings):
        with self.conn:
            self.conn.execute(
                "INSERT INTO committed_pages VALUES (?,?,?,?,?,?,?)",
                (page.page_seq, page.scope, page.cursor_before, page.cursor_after,
                 page.scanned_count, len(findings), page.attempt))
            self.conn.executemany(
                "INSERT INTO findings VALUES (?,?,?,?,?)",
                [(f.uid, f.query_id, f.page_seq, f.finding_ord,
                  json.dumps(f.payload, ensure_ascii=False, default=str)) for f in findings])

    def commit_page(self, page, findings):
        t0 = time.perf_counter()
        self.commit_calls += 1
        seq = page.page_seq
        self.attempts.append(seq)
        try:
            if self.ambiguous_on_page_seq == seq and not self.ambiguous_fired:
                self.ambiguous_fired = True
                self._write(page, findings)          # 실제 커밋됨
                raise PS.ResultPersistenceError("ambiguous commit: committed but acknowledgement lost")
            if self.fail_on_page_seq == seq and self.fail_count < self.fail_times:
                self.fail_count += 1
                self.staged = (seq, len(findings) // 2)   # 부분 쓰기 시도
                self.staged = None                        # 원자 단위 폐기(롤백)
                raise PS.ResultPersistenceError("partial write failed and rolled back")
            if seq in self._committed_seq():
                row = self.conn.execute(
                    "SELECT finding_count FROM committed_pages WHERE page_seq=?", (seq,)).fetchone()
                if row is None or int(row[0]) != len(findings):
                    raise PS.ResultPersistenceError("duplicate page_seq with different findings")
                self.duplicate_noops += 1
                return
            self._write(page, findings)
        finally:
            self.commit_seconds_total += time.perf_counter() - t0

    def _committed_seq(self) -> set:
        return {int(r[0]) for r in self.conn.execute("SELECT page_seq FROM committed_pages")}

    def stats(self) -> Dict[str, Any]:
        pages = [int(r[0]) for r in self.conn.execute("SELECT page_seq FROM committed_pages ORDER BY page_seq")]
        findings = int(self.conn.execute("SELECT count(*) FROM findings").fetchone()[0])
        dup_uid = int(self.conn.execute(
            "SELECT count(*) - count(DISTINCT uid) FROM findings").fetchone()[0])
        last = self.conn.execute(
            "SELECT page_seq, cursor_after, finding_count FROM committed_pages ORDER BY page_seq DESC LIMIT 1"
        ).fetchone()
        return {
            "pagesCommitted": pages,
            "findingsRows": findings,
            "duplicateUid": dup_uid,
            "lastCommitted": None if last is None else {
                "pageSeq": int(last[0]), "cursorAfter": (int(last[1]) if last[1] is not None else None),
                "findingCount": int(last[2])},
            "attempts": list(self.attempts),
            "duplicateNoops": self.duplicate_noops,
            "stagedResidue": self.staged,
            "commitCalls": self.commit_calls,
            "commitSecondsTotal": round(self.commit_seconds_total, 4),
            "storeFileBytes": self.path.stat().st_size if self.path.exists() else 0,
        }

    def close(self) -> None:
        try:
            self.conn.close()
        except Exception:  # noqa: BLE001
            pass


class Ctx:
    def __init__(self, args):
        self.args = args
        self.dsn = args.dsn
        self.admin_dsn = args.admin_dsn
        self.dbname = args.dbname
        self.specs = PGS.make_page_specs(SQL_PATH, INV_PATH)
        self.required = [s.query_id for s in self.specs]

    def setup(self) -> Dict[str, Any]:
        psql(self.admin_dsn, f"DROP DATABASE IF EXISTS {self.dbname};")
        psql(self.admin_dsn, f"CREATE DATABASE {self.dbname};")
        t0 = time.perf_counter()
        psql(self.dsn, file=FIXTURE)
        load_sec = time.perf_counter() - t0
        psql(self.dsn, "ANALYZE public.dart_disclosures;")
        row = psql_json(self.dsn,
                        "SELECT count(*) AS total_rows,"
                        " count(*) FILTER (WHERE NOT is_fixture) AS scan_universe_rows,"
                        " min(id) AS min_id, max(id) AS max_id"
                        " FROM public.dart_disclosures")[0]
        return {"fixtureLoadSeconds": round(load_sec, 3), **row}

    def db_temp_stats(self) -> Dict[str, Any]:
        r = psql_json(self.admin_dsn,
                      f"SELECT temp_files, temp_bytes FROM pg_stat_database WHERE datname='{self.dbname}'")[0]
        return {"tempFiles": int(r["temp_files"]), "tempBytes": int(r["temp_bytes"])}

    def new_source(self, *, single_session: bool):
        cls = PGS.PsqlSingleSessionSource if single_session else PGS.PsqlSource
        return cls(self.dsn, SQL_PATH, finding_cap=FINDING_CAP, inventory_path=INV_PATH)


def measure_run(ctx: Ctx, label: str, *, shared: bool = False,
                store_factory=None, max_persist_retries: int = 2) -> Dict[str, Any]:
    pg_before = du_bytes(PGDATA)
    temp_before = ctx.db_temp_stats()
    store = store_factory() if store_factory is not None else None
    sampler = RssSampler()
    sampler.start()
    t0 = time.perf_counter()
    src = ctx.new_source(single_session=shared)
    counted = CountingSource(src)
    mode = PS.SNAPSHOT_MODE_SHARED if shared else PS.SNAPSHOT_MODE_BOUNDED
    scanner = PS.PopulationScanner(
        ctx.specs, counted, page_size=PAGE_SIZE, finding_cap=FINDING_CAP,
        required_query_ids=ctx.required, result_store=store,
        snapshot_mode=mode, max_persist_retries=max_persist_retries,
    )
    try:
        res = scanner.run()
        err = None
    except Exception:  # noqa: BLE001
        res = None
        err = traceback.format_exc()[-1200:]
    elapsed = time.perf_counter() - t0
    sampler.stop()
    try:
        counted.close()
    except Exception:  # noqa: BLE001
        pass
    pg_after = du_bytes(PGDATA)
    temp_after = ctx.db_temp_stats()
    py_maxrss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024

    out: Dict[str, Any] = {
        "label": label,
        "snapshotMode": mode,
        "pageSize": PAGE_SIZE,
        "findingCap": FINDING_CAP,
        "elapsedSec": round(elapsed, 3),
        "pageQueryCalls": counted.page_query_calls,
        "pageQueriesDistinct": len(counted.per_query),
        "pageCallsPerQueryUniform": (len(set(counted.per_query.values())) == 1 if counted.per_query else False),
        "pageCallsMinMax": [min(counted.per_query.values()), max(counted.per_query.values())] if counted.per_query else None,
        "extraSqlCalls": counted.extra_calls,
        "serverRssPeakBytes": sampler.peak,
        "serverRssSamples": len(sampler.samples),
        "serverProcCountPeak": sampler.proc_count_peak,
        "pythonMaxRssBytes": py_maxrss,
        "pgdataBytesBefore": pg_before,
        "pgdataBytesAfter": pg_after,
        "pgdataDeltaBytes": pg_after - pg_before,
        "tempFilesDelta": temp_after["tempFiles"] - temp_before["tempFiles"],
        "tempBytesDelta": temp_after["tempBytes"] - temp_before["tempBytes"],
        "resultStore": store.stats() if store is not None else None,
    }
    if res is not None:
        m = res.manifest
        v = res.verdict
        out.update({
            "verdict": v["verdict"],
            "pointInTimeComplete": v["pointInTimeComplete"],
            "reasonsBrief": v["reasons"][:14],
            "scannedCountTotal": m["totals"]["scannedCountTotal"],
            "dataPages": m["totals"]["dataPages"],
            "terminalPages": m["totals"]["terminalPages"],
            "pagesCommitted": m["totals"]["pagesCommitted"],
            "findingsKept": m["totals"]["findingsKept"],
            "findingsTotal": m["totals"]["findingsTotal"],
            "statementsExecuted": m["totals"]["statementsExecuted"],
            "persistRetries": m["totals"]["persistRetries"],
            "resplitEvents": len(m["resplitEvents"]),
            "retryEvents": len(m["retryEvents"]),
            "persistFailures": m["persistFailures"],
            "aborted": m.get("aborted"),
            "reconciliation": {k: m["reconciliation"].get(k) for k in
                               ("ok", "failures", "identityDigestMatch", "contentDigestMatch",
                                "contentVersionCoverageProven", "effectiveContentDigestMatch")},
            "effectivePopulationStatus": (m["reconciliation"].get("effectivePopulation") or {}).get("status"),
            "originalRowVersionsCount": m["reconciliation"].get("originalRowVersionsCount"),
            "requiredRulesComplete": m.get("requiredRulesComplete"),
            "externalChangeAfterSnapshot": m.get("externalChangeAfterSnapshot"),
            "snapshotProof": ({k: (m.get("snapshotProof") or {}).get(k) for k in
                               ("shared_snapshot_proven", "issues", "required_sql_tokens_verified",
                                "required_sql_token_count", "required_sql_token_attempted",
                                "xact_start_before", "xact_start_after")}
                              if shared else m.get("snapshotProof")),
            "pageStepCountCheck": {
                "expectedPageCalls": len(ctx.specs) * (m["totals"]["dataPages"] + m["totals"]["terminalPages"]),
                "actualPageCalls": counted.page_query_calls,
                "matches": counted.page_query_calls == len(ctx.specs) * (
                    m["totals"]["dataPages"] + m["totals"]["terminalPages"]),
            },
        })
    if err:
        out["error"] = err
    if store is not None:
        store.close()
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dsn", default=f"postgresql://postgres@127.0.0.1:55437/{DEFAULT_DB}")
    ap.add_argument("--admin-dsn", default="postgresql://postgres@127.0.0.1:55437/postgres")
    ap.add_argument("--dbname", default=DEFAULT_DB)
    ap.add_argument("--out", default=str(HERE / "load-measure-result.json"))
    args = ap.parse_args()

    for dsn in (args.dsn, args.admin_dsn):
        h = PGS._check_local_dsn(dsn)
        if h not in PGS.ALLOWED_HOSTS:
            raise SystemExit("non-local host refused")
    if not args.dbname.startswith("d03_p2r1c_"):
        raise SystemExit("db name must start with d03_p2r1c_")

    t_all = time.perf_counter()
    ctx = Ctx(args)
    setup = ctx.setup()
    tmp_bytes_after_setup = du_bytes(BASE)
    pgdata_after_setup = du_bytes(PGDATA)

    store_dir = BASE / "load_results"
    store_dir.mkdir(parents=True, exist_ok=True)

    runs: List[Dict[str, Any]] = []

    # L1 bounded 다중 독립 조회 (기본 page_size 2000) + 디스크 ResultStore
    runs.append(measure_run(
        ctx, "L1_bounded_default_with_sqlite_store",
        shared=False,
        store_factory=lambda: SqliteResultStore(store_dir / "L1.sqlite")))

    # L2 단일 스냅샷 (REPEATABLE READ READ ONLY 1트랜잭션) — 같은 규모·같은 46쿼리
    runs.append(measure_run(ctx, "L2_shared_snapshot_single_tx", shared=True))

    # L3 결과 보존 실패 1회(부분 커밋 롤백) → 같은 커서 재시도 성공 = 페이지 재개
    runs.append(measure_run(
        ctx, "L3_persistence_retry_resume_same_cursor",
        shared=False,
        store_factory=lambda: SqliteResultStore(store_dir / "L3.sqlite",
                                                fail_on_page_seq=4, fail_times=1)))

    # L4 결과 보존 실패 반복 → 재시도 상한 초과 중단, 커밋 페이지 보존(재개 지점 기록)
    runs.append(measure_run(
        ctx, "L4_persistence_exhausted_abort_preserves_committed_pages",
        shared=False, max_persist_retries=1,
        store_factory=lambda: SqliteResultStore(store_dir / "L4.sqlite",
                                                fail_on_page_seq=4, fail_times=99)))

    tmp_bytes_final = du_bytes(BASE)
    r = {x["label"]: x for x in runs}
    r1 = r["L1_bounded_default_with_sqlite_store"]
    r2 = r["L2_shared_snapshot_single_tx"]
    r3 = r["L3_persistence_retry_resume_same_cursor"]
    r4 = r["L4_persistence_exhausted_abort_preserves_committed_pages"]
    st1 = r1.get("resultStore") or {}
    st3 = r3.get("resultStore") or {}
    st4 = r4.get("resultStore") or {}

    checks = {
        "fixtureRowsAtLeast17401": int(setup["total_rows"]) >= 17401 and int(setup["scan_universe_rows"]) >= 17401,
        "L1_verdict_BOUNDED_SCAN_NO_DRIFT_DETECTED": r1.get("verdict") == PS.VERDICT_BOUNDED_NO_DRIFT,
        "L1_scanned_17401": r1.get("scannedCountTotal") == 17401,
        "L1_page_calls_46x_steps": r1.get("pageStepCountCheck", {}).get("matches") is True,
        "L1_page_calls_460_for_10_steps": r1.get("pageQueryCalls") == 46 * 10,
        "L1_store_pages_once_no_dup": st1.get("duplicateUid") == 0
            and st1.get("pagesCommitted") == list(range(1, 11))
            and st1.get("findingsRows") == r1.get("findingsKept") == 110,
        "L2_verdict_POINT_IN_TIME_COMPLETE": r2.get("verdict") == PS.VERDICT_COMPLETE,
        "L2_pointInTimeComplete_True": r2.get("pointInTimeComplete") is True,
        "L2_page_calls_460": r2.get("pageQueryCalls") == 46 * 10,
        "L2_all_required_sql_tokens_verified": (r2.get("snapshotProof") or {}).get("required_sql_tokens_verified") is True,
        "L3_retry_once_same_page_no_dup": st3.get("attempts", []).count(4) == 2
            and st3.get("duplicateUid") == 0 and st3.get("stagedResidue") is None
            and st3.get("findingsRows") == r3.get("findingsKept") == 110,
        "L3_verdict_BOUNDED": r3.get("verdict") == PS.VERDICT_BOUNDED_NO_DRIFT,
        "L4_aborted_RESULT_PERSISTENCE_FAILED": (r4.get("aborted") or {}).get("reason") == "RESULT_PERSISTENCE_FAILED",
        "L4_verdict_INCOMPLETE": r4.get("verdict") == PS.VERDICT_INCOMPLETE,
        "L4_committed_pages_1_2_3_preserved": st4.get("pagesCommitted") == [1, 2, 3],
        "L4_failed_page_no_partial_rows": st4.get("stagedResidue") is None and st4.get("duplicateUid") == 0
            and st4.get("findingsRows") == r4.get("findingsKept") == 30,
        "resource_tmp_under_1GiB": tmp_bytes_final < RESOURCE_CAP_BYTES,
        "resource_peak_rss_under_1GiB": max(x.get("serverRssPeakBytes", 0) + x.get("pythonMaxRssBytes", 0) for x in runs) < RESOURCE_CAP_BYTES,
    }
    result = {
        "schema": "d03-p2r1c-pg18-load-measure-v1",
        "generatedAt": time.strftime("%Y-%m-%d %H:%M:%S%z"),
        "engine": "PostgreSQL 18.7 (Debian 18.7-1.pgdg13+5) isolated one-off 127.0.0.1:55437",
        "db": ctx.dbname,
        "fixture": str(FIXTURE),
        "sql": str(SQL_PATH),
        "operatingDbAccess": "NONE (isolated local synthetic DB only — 127.0.0.1:55437, all rows synthetic)",
        "setup": setup,
        "sizes": {
            "pgdataBytesAfterSetup": pgdata_after_setup,
            "tmpBaseBytesAfterSetup": tmp_bytes_after_setup,
            "tmpBaseBytesFinal": tmp_bytes_final,
            "resourceCapBytes": RESOURCE_CAP_BYTES,
        },
        "runs": runs,
        "checks": checks,
        "allChecksPassed": all(bool(v) for v in checks.values()),
        "totalWallSeconds": round(time.perf_counter() - t_all, 2),
    }
    Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=2, default=str) + "\n",
                              encoding="utf-8")
    print(json.dumps({
        "fixtureRows": setup["total_rows"], "fixtureLoadSec": setup["fixtureLoadSeconds"],
        "L1": {"elapsedSec": r["L1_bounded_default_with_sqlite_store"].get("elapsedSec"),
               "pageQueryCalls": r["L1_bounded_default_with_sqlite_store"].get("pageQueryCalls"),
               "rssPeak": r["L1_bounded_default_with_sqlite_store"].get("serverRssPeakBytes"),
               "verdict": r["L1_bounded_default_with_sqlite_store"].get("verdict"),
               "findingsKept": r["L1_bounded_default_with_sqlite_store"].get("findingsKept")},
        "L2": {"elapsedSec": r["L2_shared_snapshot_single_tx"].get("elapsedSec"),
               "pageQueryCalls": r["L2_shared_snapshot_single_tx"].get("pageQueryCalls"),
               "rssPeak": r["L2_shared_snapshot_single_tx"].get("serverRssPeakBytes"),
               "verdict": r["L2_shared_snapshot_single_tx"].get("verdict")},
        "L3": {"elapsedSec": r["L3_persistence_retry_resume_same_cursor"].get("elapsedSec"),
               "persistRetries": r["L3_persistence_retry_resume_same_cursor"].get("persistRetries"),
               "verdict": r["L3_persistence_retry_resume_same_cursor"].get("verdict")},
        "L4": {"elapsedSec": r["L4_persistence_exhausted_abort_preserves_committed_pages"].get("elapsedSec"),
               "aborted": r["L4_persistence_exhausted_abort_preserves_committed_pages"].get("aborted"),
               "committed": (r["L4_persistence_exhausted_abort_preserves_committed_pages"].get("resultStore") or {}).get("pagesCommitted")},
        "tmpBytesFinal": tmp_bytes_final,
        "checksFailed": [k for k, v in checks.items() if not v],
        "allChecksPassed": result["allChecksPassed"],
    }, ensure_ascii=False))
    return 0 if result["allChecksPassed"] else 1


if __name__ == "__main__":
    sys.exit(main())
