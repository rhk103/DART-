#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Synthetic test child for bridge_supervisor / bridge_evidence synthetic tests.

NOT a product candidate.  It is executed only inside the synthetic sandbox under
/workspace/.tmp/iaas_bridge_01_r4/ by run_bridge_r4_tests.py / bridge_pipeline.py.

Modes:
  emit_ok      print a JSON receipt and exit --exit (default 0)
  write_file   attempt to write --bytes bytes to --file, then print a JSON result
                 (under RLIMIT_FSIZE=0 the write must fail -> SIGXFSZ or EFBIG)
  emit_result  write a small JSON result file (integrity_ok=true) to --file and
                 print a JSON receipt (used by the synthetic integrated pipeline)
  emit_bad_result  write an unparsable result file (R2-F incomplete-evidence path)
  sleep        sleep --sleep seconds then print a receipt
  exit_nonzero print a receipt and exit with code 3 (R4 general child failure branch test)
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", required=True, choices=("emit_ok", "write_file", "emit_result", "emit_bad_result", "sleep", "exit_nonzero"))
    ap.add_argument("--file", default=None)
    ap.add_argument("--bytes", type=int, default=0)
    ap.add_argument("--sleep", type=float, default=0.0)
    ap.add_argument("--exit", type=int, default=0)
    ap.add_argument("--claim-exit", type=int, default=None)
    ap.add_argument("--execution-id", default=None)
    args = ap.parse_args(argv)

    # zero-byte beacon (allowed even under RLIMIT_FSIZE=0)
    try:
        with open(f"entry_beacon_{os.getpid()}.beacon", "wb"):
            pass
    except OSError:
        pass

    if args.mode == "sleep":
        time.sleep(args.sleep)
        print(json.dumps({"receipt": "BRIDGE_TEST_CHILD_RECEIPT", "mode": "sleep", "pid": os.getpid(),
                          "claimed_exit_code": args.claim_exit if args.claim_exit is not None else args.exit}))
        return args.exit

    if args.mode == "write_file":
        wrote = 0
        err = None
        try:
            with open(args.file, "wb") as fh:
                fh.write(b"x" * args.bytes)
                fh.flush()
            wrote = args.bytes
        except OSError as exc:
            err = f"{type(exc).__name__}:{exc}"
        print(json.dumps({"receipt": "BRIDGE_TEST_CHILD_RECEIPT", "mode": "write_file", "pid": os.getpid(),
                          "requested_bytes": args.bytes, "wrote_bytes": wrote, "error": err,
                          "claimed_exit_code": args.claim_exit if args.claim_exit is not None else (0 if wrote == args.bytes else 3)}))
        if wrote != args.bytes:
            return 3
        return args.exit

    if args.mode == "emit_result":
        result_obj = {"schema": "reb.synthetic-child-result.1", "integrity_ok": True,
                      "mode": "emit_result", "pid": os.getpid(), "execution_id": args.execution_id}
        err = None
        try:
            with open(args.file, "w", encoding="utf-8") as fh:
                json.dump(result_obj, fh, ensure_ascii=False)
            rc = args.exit
        except OSError as exc:
            err = f"{type(exc).__name__}:{exc}"
            rc = 5
        print(json.dumps({"receipt": "BRIDGE_TEST_CHILD_RECEIPT", "mode": "emit_result", "pid": os.getpid(),
                          "result_path": args.file, "execution_id": args.execution_id,
                          "integrity_ok": err is None, "error": err,
                          "claimed_exit_code": args.claim_exit if args.claim_exit is not None else rc}))
        return rc

    if args.mode == "emit_bad_result":
        # writes a non-JSON result file then exits 0 (R2-F: result unreadable path)
        err = None
        try:
            with open(args.file, "w", encoding="utf-8") as fh:
                fh.write("{this is not valid json")
            rc = 0
        except OSError as exc:
            err = f"{type(exc).__name__}:{exc}"
            rc = 5
        print(json.dumps({"receipt": "BRIDGE_TEST_CHILD_RECEIPT", "mode": "emit_bad_result", "pid": os.getpid(),
                          "result_path": args.file, "execution_id": args.execution_id,
                          "error": err, "claimed_exit_code": rc}))
        return rc

    if args.mode == "exit_nonzero":
        print(json.dumps({"receipt": "BRIDGE_TEST_CHILD_RECEIPT", "mode": "exit_nonzero", "pid": os.getpid(),
                          "claimed_exit_code": args.claim_exit if args.claim_exit is not None else 3}))
        return 3

    # emit_ok
    print(json.dumps({"receipt": "BRIDGE_TEST_CHILD_RECEIPT", "mode": "emit_ok", "pid": os.getpid(),
                      "claimed_exit_code": args.claim_exit if args.claim_exit is not None else args.exit}))
    return args.exit


if __name__ == "__main__":
    raise SystemExit(main())
