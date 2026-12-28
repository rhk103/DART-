#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Synthetic fixture child program for the IAAS execution-control layer R1 (EX-06/EX-08).

NOT a product candidate. This is a tiny deterministic synthetic program that
the supervisor may execute (fixture_only=true, real_candidate_executed=false).
It never touches the network, never imports any frozen candidate and has a
fixed scenario allowlist. Every run is started by the supervisor as
`python3 -I -B -S fixture_synthetic_child.py --scenario <name>`.

R1 change (EL-07): the "normal" scenario emits the fixed synthetic regression
rows (FIX-001..003 PASS) AND the registered synthetic additional-case rows
(ADD-FIX-001/002 PASS, ADD-FIX-003 NA with na_reason) so the seven-stage
verdict can reach final_trust_verdict == PASS only when every stage passes.
New negative scenarios emit valid JSON whose AUDIT content is failing /
incomplete / duplicated / unregistered:
  failing_check, missing_id, duplicate_id, extra_unregistered

Exit codes: 0 normal, 1 synthetic failure, 64 usage error, 78 blocked by
boundary (e.g. write attempt unexpectedly succeeded).
"""

from __future__ import annotations

import argparse
import json
import os
import signal
import sys
import time

sys.dont_write_bytecode = True

SCENARIOS = (
    "normal", "normal_slow", "exit1", "badjson", "timeout", "sigkill", "partial", "sleep_short", "write_violation",
    "failing_check", "missing_id", "duplicate_id", "extra_unregistered",
)
WRITE_ATTEMPT_PATH = "/workspace/.tmp/iaas_trust_closure_01/fixture_write_attempt.tmp"

NORMAL_CHECKS = [
    {"id": "FIX-001", "status": "PASS"},
    {"id": "FIX-002", "status": "PASS"},
    {"id": "FIX-003", "status": "PASS"},
    {"id": "ADD-FIX-001", "status": "PASS"},
    {"id": "ADD-FIX-002", "status": "PASS"},
    {"id": "ADD-FIX-003", "status": "NA", "na_reason": "synthetic fixture NA reason (registered condition)"},
]


def emit(obj: dict) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def _mark_program_entry() -> bool:
    """ELR1-F03 independent program-entry observation.

    The fixture program itself creates a zero-byte beacon file in its cwd as the very first
    action after execve (RLIMIT_FSIZE=0 still allows 0-byte creation).  The supervisor checks
    this file separately from the fork event, so a rejected gate / parent death leaves no beacon.

    REMED-F06: a beacon creation failure is NOT silently swallowed.  It is reported on stderr as
    `PROGRAM_ENTRY_BEACON_CREATE_FAILED:<ExcType>:<msg>` so the supervisor can record the honest
    state PROGRAM_ENTRY_UNCONFIRMED (program entry cannot be concluded from a missing beacon after GO).
    """
    try:
        path = os.path.join(os.getcwd(), f"program_entry_{os.getpid()}.beacon")
        fd = os.open(path, os.O_CREAT | os.O_WRONLY, 0o600)
        os.close(fd)
        return True
    except BaseException as exc:
        try:
            sys.stderr.write(f"PROGRAM_ENTRY_BEACON_CREATE_FAILED:{type(exc).__name__}:{exc}\n")
            sys.stderr.flush()
        except BaseException:
            pass
        return False


def main(argv: list[str] | None = None) -> int:
    _mark_program_entry()  # returns bool; failure already reported on stderr (REMED-F06)
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("--scenario", required=True)
    try:
        args, extra = ap.parse_known_args(argv)
    except SystemExit:
        return 64
    if extra or args.scenario not in SCENARIOS:
        return 64
    sc = args.scenario
    base = {
        "fixture_only": True,
        "real_candidate_executed": False,
        "scenario": sc,
        "pid": os.getpid(),
    }
    if sc == "normal":
        emit({**base, "result": "OK", "checks": [dict(r) for r in NORMAL_CHECKS]})
        sys.stderr.write("synthetic child normal stderr note\n")
        return 0
    if sc == "normal_slow":
        time.sleep(0.8)
        emit({**base, "result": "OK", "checks": [dict(r) for r in NORMAL_CHECKS]})
        sys.stderr.write("synthetic child normal_slow stderr note\n")
        return 0
    if sc == "failing_check":
        rows = [dict(r) for r in NORMAL_CHECKS]
        rows[1]["status"] = "FAIL"
        emit({**base, "result": "OK_PROCESS_INTERNAL_FAIL", "checks": rows})
        return 0
    if sc == "missing_id":
        rows = [dict(r) for r in NORMAL_CHECKS if r["id"] != "FIX-003"]
        emit({**base, "result": "OK_PROCESS_MISSING_ID", "checks": rows})
        return 0
    if sc == "duplicate_id":
        rows = [dict(r) for r in NORMAL_CHECKS] + [{"id": "FIX-001", "status": "PASS"}]
        emit({**base, "result": "OK_PROCESS_DUPLICATE_ID", "checks": rows})
        return 0
    if sc == "extra_unregistered":
        rows = [dict(r) for r in NORMAL_CHECKS] + [{"id": "ADD-UNREG-900", "status": "PASS"}]
        emit({**base, "result": "OK_PROCESS_EXTRA_UNREGISTERED", "checks": rows})
        return 0
    if sc == "exit1":
        emit({**base, "result": "SYNTHETIC_FAILURE"})
        sys.stderr.write("synthetic child exit1 stderr\n")
        return 1
    if sc == "badjson":
        sys.stdout.write('{"fixture_only": true, "scenario": "badjson", "checks": [ BROKEN\n')
        sys.stdout.flush()
        return 0
    if sc == "timeout":
        sys.stdout.write('{"fixture_only": true, "scenario": "timeout", "started": true}\n')
        sys.stdout.flush()
        time.sleep(30)
        emit({**base, "result": "SHOULD_NOT_FINISH"})
        return 0
    if sc == "sigkill":
        emit({**base, "result": "ABOUT_TO_SELF_SIGKILL"})
        os.kill(os.getpid(), signal.SIGKILL)
        time.sleep(5)
        return 0
    if sc == "partial":
        sys.stdout.write('{"fixture_only": true, "scenario": "partial", "partial": true, "checks": [{"id": "FIX-001", "status": "PASS"},')
        sys.stdout.flush()
        time.sleep(30)
        return 0
    if sc == "sleep_short":
        emit({**base, "result": "SLEEP_START"})
        time.sleep(1.2)
        emit({**base, "result": "SLEEP_END"})
        return 0
    if sc == "write_violation":
        emit({**base, "result": "ABOUT_TO_WRITE"})
        try:
            with open(WRITE_ATTEMPT_PATH, "w", encoding="utf-8") as fh:
                fh.write("child-write-attempt")
            sys.stderr.write("WRITE_UNEXPECTEDLY_SUCCEEDED\n")
            return 78
        except Exception as exc:  # RLIMIT_FSIZE=0 -> OSError EFBIG (or SIGXFSZ kills the process)
            sys.stderr.write(f"WRITE_BLOCKED:{type(exc).__name__}:{exc}\n")
            return 0
    return 64


if __name__ == "__main__":
    raise SystemExit(main())
