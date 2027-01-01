#!/usr/bin/env python3
"""EXEC-READY-01-R1.2 시험 실행기 — 오프라인 unittest + 실제 실행 로그 생성.

사용:  python3 tests/run_all.py
출력:  logs/test-results.json, logs/run-<timestamp>.log, 05-SENSITIVE-SCAN.json
종료코드: 실패 0건이면 0, 하나라도 있으면 1.

ER-M01 사전 방지:
  - 실행 로그 파일명을 시험 시작 전에 확정해 파일을 먼저 생성한다(문서 `02-REPORT.md`의
    로그 파일명과 실제 파일이 항상 일치하도록 사후 정합화 검증에 쓴다).
  - 시험 전에 예비 `05-SENSITIVE-SCAN.json`을 생성해 `SCAN-P03`이 SKIP 없이 판정된다.
    시험 종료 후 실제 로그·결과를 포함해 최종 매니페스트를 다시 생성한다.
"""
from __future__ import annotations

import io
import json
import os
import sys
import time
import unittest
from datetime import datetime

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(PKG, "src")
TESTS = os.path.join(PKG, "tests")
LOGS = os.path.join(PKG, "logs")
CASE_ID = "IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1.2"
for p in (PKG, SRC, TESTS):
    if p not in sys.path:
        sys.path.insert(0, p)


class RecordingResult(unittest.TextTestResult):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.records = []

    def _rec(self, test, status, detail=""):
        doc = (test._testMethodDoc or "").strip().splitlines()
        cid = doc[0].split()[0] if doc else ""
        self.records.append(
            {
                "id": test.id().split(".")[-2] + "." + test.id().split(".")[-1],
                "case_id": cid,
                "status": status,
                "detail": detail[:400],
            }
        )

    def addSuccess(self, test):
        super().addSuccess(test)
        self._rec(test, "pass")

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self._rec(test, "fail", self._exc_info_to_string(err, test))

    def addError(self, test, err):
        super().addError(test, err)
        self._rec(test, "error", self._exc_info_to_string(err, test))

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self._rec(test, "skip", reason)


def _prepare_scan(now_iso: str) -> None:
    try:
        import package_builder

        package_builder.write_scan_manifest(PKG, CASE_ID, now_iso)
    except Exception as exc:  # 예비 생성 실패는 시험 결과를 막지 않고 기록만 남긴다.
        print(f"warn: preliminary scan manifest failed: {exc}")


def _final_scan(now_iso: str) -> None:
    try:
        import package_builder

        package_builder.write_scan_manifest(PKG, CASE_ID, now_iso)
    except Exception as exc:
        print(f"warn: final scan manifest failed: {exc}")


def main() -> int:
    os.makedirs(LOGS, exist_ok=True)
    # 이전 실행 로그 제거(단일 실제 실행 로그 유지)
    for fn in os.listdir(LOGS):
        if fn.startswith("run-") and fn.endswith(".log"):
            try:
                os.remove(os.path.join(LOGS, fn))
            except OSError:
                pass

    started = datetime.now().astimezone()
    stamp = os.environ.get("IAAS_RUN_STAMP") or started.strftime("%Y%m%dT%H%M%S")
    log_name = f"run-{stamp}.log"
    log_path = os.path.join(LOGS, log_name)
    # 시험 실행 전에 로그 파일을 먼저 만든다(문서-로그 파일명 일치 시험이 실행 중 확인 가능).
    with open(log_path, "w", encoding="utf-8") as fh:
        fh.write(f"# EXEC-READY-01-R1.2 test run {started.isoformat(timespec='seconds')}\n")
        fh.write(f"# python={sys.version.split()[0]} scope=OFFLINE_SYNTHETIC_ONLY\n\n")

    _prepare_scan(started.isoformat(timespec="seconds"))

    t0 = time.time()
    suite = unittest.defaultTestLoader.discover(TESTS, pattern="test_*.py", top_level_dir=TESTS)

    stream = io.StringIO()
    runner = unittest.TextTestRunner(stream=stream, verbosity=2, resultclass=RecordingResult)
    result = runner.run(suite)
    elapsed = round(time.time() - t0, 3)

    recs = result.records
    passed = sum(1 for r in recs if r["status"] == "pass")
    failed = sum(1 for r in recs if r["status"] == "fail")
    errors = sum(1 for r in recs if r["status"] == "error")
    skipped = sum(1 for r in recs if r["status"] == "skip")
    ok = failed == 0 and errors == 0

    summary = {
        "schema": "iaas.exec_ready_test_results.2",
        "case_id": CASE_ID,
        "executed_at_kst": started.isoformat(timespec="seconds"),
        "python": sys.version.split()[0],
        "scope": "OFFLINE_SYNTHETIC_ONLY",
        "command": "python3 tests/run_all.py",
        "log_file": f"logs/{log_name}",
        "total": len(recs),
        "passed": passed,
        "failed": failed,
        "errors": errors,
        "skipped": skipped,
        "verdict": "SYNTHETIC_PASS" if ok else "FAIL",
        "elapsed_seconds": elapsed,
        "tests": recs,
    }
    with open(log_path, "a", encoding="utf-8") as fh:
        fh.write(stream.getvalue())
        fh.write(f"\n# SUMMARY total={len(recs)} passed={passed} failed={failed} errors={errors} skipped={skipped} verdict={summary['verdict']}\n")
    with open(os.path.join(LOGS, "test-results.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=2)
        fh.write("\n")

    _final_scan(datetime.now().astimezone().isoformat(timespec="seconds"))

    print(f"total={len(recs)} passed={passed} failed={failed} errors={errors} skipped={skipped} verdict={summary['verdict']} log=logs/{log_name}")
    if not ok:
        for r in recs:
            if r["status"] in ("fail", "error"):
                print("FAILED:", r["id"], r["case_id"], r["detail"].splitlines()[-1] if r["detail"] else "")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
