#!/usr/bin/env python3
"""EXEC-READY-01 시험 실행기 — 오프라인 unittest + 실제 실행 로그 생성.

사용:  python3 tests/run_all.py
출력:  logs/test-results.json, logs/run-<timestamp>.log
종료코드: 실패 0건이면 0, 하나라도 있으면 1.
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


def main() -> int:
    os.makedirs(LOGS, exist_ok=True)
    started = datetime.now().astimezone()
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
        "schema": "iaas.exec_ready_test_results.1",
        "case_id": "IAAS-CORE-FIELD-PILOT-01-EXEC-READY-20270101",
        "executed_at_kst": started.isoformat(timespec="seconds"),
        "python": sys.version.split()[0],
        "scope": "OFFLINE_SYNTHETIC_ONLY",
        "total": len(recs),
        "passed": passed,
        "failed": failed,
        "errors": errors,
        "skipped": skipped,
        "verdict": "SYNTHETIC_PASS" if ok else "FAIL",
        "elapsed_seconds": elapsed,
        "tests": recs,
    }
    stamp = started.strftime("%Y%m%dT%H%M%S")
    with open(os.path.join(LOGS, f"run-{stamp}.log"), "w", encoding="utf-8") as fh:
        fh.write(f"# EXEC-READY-01 test run {started.isoformat(timespec='seconds')}\n")
        fh.write(f"# python={sys.version.split()[0]} scope=OFFLINE_SYNTHETIC_ONLY\n\n")
        fh.write(stream.getvalue())
        fh.write(f"\n# SUMMARY total={len(recs)} passed={passed} failed={failed} errors={errors} skipped={skipped} verdict={summary['verdict']}\n")
    with open(os.path.join(LOGS, "test-results.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=2)
        fh.write("\n")

    print(f"total={len(recs)} passed={passed} failed={failed} errors={errors} skipped={skipped} verdict={summary['verdict']}")
    if not ok:
        for r in recs:
            if r["status"] in ("fail", "error"):
                print("FAILED:", r["id"], r["case_id"], r["detail"].splitlines()[-1] if r["detail"] else "")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
