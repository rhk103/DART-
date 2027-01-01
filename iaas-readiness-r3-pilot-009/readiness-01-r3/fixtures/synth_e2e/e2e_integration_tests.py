#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Synthetic E2E stand-in fixture (109 checks, REAL product ID system) for IAAS-INDEPENDENT-EXECUTION-READINESS-01-R2.

**NOT PRODUCT CODE.** R2-B: 동결 E2E v0.1.2 결과(test-results.json, 읽기 전용)의 **실제 ID 체계 109개 · 23그룹**을
그대로 사용한다(R1 의 합성 전용 SYN-* ID 제거). 상세 값과 실행 동작만 합성이다.

실제품 핵심 계약(동결 v0.1.2 결과와 동일):
  - SUITE-02-FAILURE-INJECTION-EXIT-NONZERO:
      중첩 자식 `[python, -I, -B, -S, <this file>, --simulate-fail, --no-out]` 실행,
      detail = {simulate_fail_exit_code: 1, exit_code_nonzero: true,
                nested_summary: {checks: 110, pass: 109, fail: 1, exit_code: 1, integrity_ok: true,
                                 regression_24, new_counterexamples, recovery_final,
                                 fault_points_all_match: true, recovery_matrix_all_match: true,
                                 simulated_fail_present: true}}
  - artifact_readback 리드백·재기록, 109 expected IDs 1:1 무결성.

Fault injection via env `IAAS_SYNTH_FAULT` (negative tests only):
  child_bad_summary / nested_timeout / extra_output / truncated / detail_missing / dup_id / missing_id /
  unexpected_id / fake_readback / trace_hash_mismatch / truncate_results / missing_aux / mutate_frozen /
  suite02_detail_fail0 / suite02_simulated_missing / suite02_detail_exit_code_zero /
  structure_checks_not_list / structure_id_list / structure_group_object / structure_status_null /
  structure_readback_string / structure_integrity_number / structure_summary_string /
  extra_after_manifest / mutate_old_track.
R3-B faults (after readback, valid JSON):
  audit_approved_paths_null / audit_approved_paths_obj_elem / audit_approved_paths_mixed /
  audit_approved_paths_not_array / audit_unexpected_writes_not_array / audit_unexpected_writes_null /
  audit_unexpected_writes_obj / audit_child_violations_string /
  doc_exit_code_1 / raw_integrity_false / raw_integrity_fields_mismatch.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import e2e_integrator as e2e  # noqa: E402

POLICY_PATH = HERE / "e2e_integration_policy.json"
CHILD = HERE / "e2e_child_runner.py"
DEFAULT_RESULTS = HERE / "test-results.json"
DEFAULT_TRACE = HERE / "e2e-trace.json"
POLICY = json.loads(POLICY_PATH.read_text(encoding="utf-8"))
TEMP_ROOT = Path(POLICY["temp_area"]["root"]).resolve()
MAX_FILES = POLICY["temp_area"]["max_concurrent_files"]
MAX_BYTES = POLICY["temp_area"]["max_bytes"]

# ---- REAL product ID/group table (frozen E2E v0.1.2 result order, read-only source) ----
REAL_GROUP_IDS = [
    ('S01', ['E2E-01-NORMAL-FULL-FLOW', 'E2E-01-IDENTITY-AND-TRACE']),
    ('S02', ['E2E-02A-SYNTHETIC-FAILED-JUDGED-FAIL', 'E2E-02B-SYNTHETIC-ABORTED-PARTIAL-EVIDENCE', 'E2E-02C-SYNTHETIC-TIMEDOUT-NOT-SUCCESS']),
    ('S03', ['E2E-03-CRASH-POST-EXEC-PRE-SUBMIT-RESUME-NO-RERUN']),
    ('S04', ['E2E-04-CRASH-POST-SUBMIT-PRE-RECEIVE-RESUME', 'E2E-04B-CRASH-AFTER-MAILBOX-SUBMIT-BEFORE-RECORD-DEDUP']),
    ('S05', ['E2E-05-CRASH-POST-RECEIVE-PRE-JUDGE-RESUME']),
    ('S06', ['E2E-06-CRASH-POST-JUDGE-PRE-ACK-PRESERVES-VERDICT-CURSOR']),
    ('S07', ['E2E-07-RESTART-AFTER-RETURN-NO-DUPLICATE']),
    ('S08', ['E2E-08-DUPLICATE-RUN-AND-SUBMISSION-BLOCKED']),
    ('S09', ['E2E-09-STALE-SESSION-RECEIVE-JUDGE-CURSOR-FENCED']),
    ('S10', ['E2E-10A-MISSING-EVIDENCE-BLOCKS-PASS', 'E2E-10B-TAMPERED-REPORT-BLOCKS-PASS', 'E2E-10C-TAMPERED-EVIDENCE-BLOCKS-PASS']),
    ('S11', ['E2E-11-SELF-APPROVAL-AND-SELF-JUDGMENT-REFUSED']),
    ('S12', ['E2E-12A-UNCERTAIN-AFTER-DISPATCH-BLOCKED-NO-RERUN', 'E2E-12B-UNCERTAIN-AFTER-ADAPTER-RETURN-BLOCKED-NO-RERUN']),
    ('S13', ['E2E-13-REPEATED-REOPEN-COMPLETED-VS-INCOMPLETE']),
    ('EI01', ['EI-01-INIT-ORDER-TRUNCATED-TAIL-NO-ATTRERROR', 'EI-01-RECOVERY-STATS-PRESERVED-NOT-RESET']),
    ('EI02', ['EI-02-R01-PARTIAL-JSON-TAIL-RECOVERED-ATOMIC', 'EI-02-R11-EVIDENCE-SLOT-PERSISTED-BINDS-ORIGINAL', 'EI-02-R02-UTF8-MIDCHAR-TAIL-RECOVERED', 'EI-02-R03-COMPLETE-JSON-NO-NEWLINE-NORMALIZED', 'EI-02-R04-MIDDLE-CORRUPTION-FAIL-CLOSED', 'EI-02-R05-BAD-SEQ-FAIL-CLOSED', 'EI-02-R06-INVALID-TRANSITION-FAIL-CLOSED', 'EI-02-R07-DISPATCH-MARKED-TORN-TAIL-UNCERTAIN-BLOCKED-NO-RERUN', 'EI-02-R08-EXECUTION-REPORTED-TORN-TAIL-UNCERTAIN-BLOCKED-NO-RERUN', 'EI-02-R10-UNIDENTIFIED-TORN-TAIL-REQUESTED-RUN-BLOCKED', 'EI-02-R09-APPEND-AFTER-RECOVERY-AND-REOPEN-2-3-IDEMPOTENT']),
    ('EI03', ['EI-03-B01-RESULT-DOC-DELETED-RECEIPT-BLOCK-DISTINGUISHED', 'EI-03-B02-RESULT-DOC-TAMPERED-RECEIPT-BLOCK', 'EI-03-B03-SOURCE-VERDICT-MISMATCH-BLOCK', 'EI-03-B04-SOURCE-MESSAGE-ID-MISMATCH-BLOCK', 'EI-03-B05-SOURCE-CASE-ID-MISMATCH-BLOCK', 'EI-03-B06-SOURCE-JOURNAL-INDEX-MISMATCH-BLOCK', 'EI-03-B07-LIFECYCLE-COMPLETION-VS-RESULT-TRUST-SEPARATED', 'EI-03-B08-RECEIPT-BLOCK-RESTART-ACK-CURSOR-UNRESOLVED-PERSISTS']),
    ('EI04', ['EI-04-FP01-AFTER-DISPATCH-MARKED', 'EI-04-FP02-AFTER-ADAPTER-RETURNED-BEFORE-REPORT-PERSISTED', 'EI-04-FP03-AFTER-EXECUTION-REPORT-RECORDED', 'EI-04-FP04-AFTER-SUBMIT-INTENT-RECORDED', 'EI-04-FP05-AFTER-CASE-CREATED-BEFORE-MESSAGE', 'EI-04-FP06-AFTER-MAILBOX-SUBMIT-BEFORE-RECORD', 'EI-04-FP07-AFTER-SUBMISSION-RECORDED', 'EI-04-FP08-AFTER-RECEIVE-BEFORE-JUDGE', 'EI-04-FP09-AFTER-MAILBOX-JUDGE-BEFORE-RECORD', 'EI-04-FP10-AFTER-JUDGE-BEFORE-ACK', 'EI-04-FP11-AFTER-ACK-BEFORE-CURSOR', 'EI-04-FP12-AFTER-RESULT-INTENT-RECORDED', 'EI-04-FP13-AFTER-RESULT-SUBMITTED', 'EI-04-FP14-AFTER-RESULT-RECEIVE-BEFORE-JUDGE', 'EI-04-FP15-AFTER-RESULT-JUDGE-BEFORE-ACK', 'EI-04-FP16-AFTER-RESULT-ACK-BEFORE-CURSOR', 'EI-04-FP17-AFTER-RUN-COMPLETED', 'EI-04-FAULT-MATRIX-17-PREFROZEN-EXACT-MATCH']),
    ('EI06', ['EI-06-F01-APPEND-PARTIAL-WRITE-ENOSPC-FAIL-CLOSED-RECOVER', 'EI-06-F02-APPEND-WRITE-ENOSPC-NO-BYTES-RECOVER', 'EI-06-F03-APPEND-FLUSH-FAILURE-RECOVER-NO-DUP', 'EI-06-F04-APPEND-FSYNC-FAILURE-RECOVER-NO-DUP', 'EI-06-F05-RECOVERY-EVIDENCE-CREATE-FAILURE-ORIGINAL-PRESERVED', 'EI-06-F06-RECOVERY-PREFIX-CREATE-FAILURE-ORIGINAL-PRESERVED-REUSE-EVIDENCE', 'EI-06-F07-RECOVERY-ATOMIC-REPLACE-FAILURE-ORIGINAL-PRESERVED', 'EI-06-F08-AFTER-REPLACE-FAILURE-PENDING-EVIDENCE-FINALIZED-ONCE']),
    ('EI07', ['EI-07-C01-RECOVERY-CRASH-AFTER-EVIDENCE-BEFORE-PREFIX-REOPEN-COMPLETES', 'EI-07-C02-RECOVERY-CRASH-AFTER-PREFIX-WRITE-BEFORE-REPLACE', 'EI-07-C03-RECOVERY-CRASH-AFTER-REPLACE-BEFORE-RECORD-APPEND', 'EI-07-C04-RECOVERY-CRASH-AFTER-RECORD-APPEND-IDEMPOTENT-REOPEN', 'EI-07-C05-REPEATED-RECOVERY-REFAULT-THEN-SUCCESS']),
    ('EIR01', ['EIR01-A-R01A-EVIDENCE-LIST-OSERROR-FAIL-CLOSED-THEN-RECOVER', 'EIR01-B-MISSING-SAFETY-FIELDS-FAIL-CLOSED', 'EIR01-B-IMPACT-MISMATCH-FAIL-CLOSED', 'EIR01-B-INTERNAL-INCONSISTENT-FAIL-CLOSED', 'EIR01-B-FORMAT-ERROR-FAIL-CLOSED', 'EIR01-B-EVIDENCE-READ-OSERROR-FAIL-CLOSED', 'EIR01-C-JOURNAL-MISSING-WITH-PENDING-EVIDENCE-FAIL-CLOSED', 'EIR01-CONTINUITY-STATE-MISMATCH-FAIL-CLOSED', 'EIR01-POST-REPLACE-NON-JR-TORN-TAIL-FAIL-CLOSED']),
    ('EIR02', ['EIR02-TORN-JR-B01-START-PRESERVES-UNCERTAINTY', 'EIR02-TORN-JR-B02-BEFORE-KIND-PRESERVES-UNCERTAINTY', 'EIR02-TORN-JR-B03-AFTER-KIND-PRESERVES-UNCERTAINTY', 'EIR02-TORN-JR-B04-BEFORE-SAFETY-PRESERVES-UNCERTAINTY', 'EIR02-TORN-JR-B05-MID-SAFETY-PRESERVES-UNCERTAINTY', 'EIR02-TORN-JR-B06-BEFORE-JSON-END-PRESERVES-UNCERTAINTY', 'EIR02-TORN-JR-B07-MISSING-NEWLINE-PRESERVES-UNCERTAINTY', 'EIR02-A-R02A-DISPATCH-MARKED-RECORD-WRITE-ENOSPC-NO-TORN-JR', 'EIR02-B-R02B-EXECUTION-REPORTED-RECORD-WRITE-ENOSPC-NO-TORN-JR', 'EIR02-C-R02C-KIND-IDENTIFIED-CUT-BEFORE-UNCERTAIN-IDS', 'EIR02-D-R02D-FINALIZE-ENOSPC-PARTIAL-NO-TORN-JR', 'EIR02-D-R02D-FINALIZE-SIGKILL-BEFORE-REPLACE-THEN-A', 'EIR02-D-R02D-FINALIZE-SIGKILL-AFTER-REPLACE-IDEMPOTENT', 'EIR02-UNVERIFIED-TORN-JR-WITHOUT-EVIDENCE-FAIL-CLOSED', 'EIR02-RID-MISMATCH-TORN-JR-FAIL-CLOSED', 'EIR02-DUPLICATE-RECOVERY-ID-FAIL-CLOSED', 'EIR02-WEAKENED-RECORDED-CONTINUATION-FAIL-CLOSED', 'EIR02-MULTI-RUN-COEXISTENCE-UNCERTAINTY-ISOLATED']),
    ('EIR03', ['EIR03-DIR-FSYNC-EIO-EVIDENCE-REPLACE-BLOCKED-THEN-CONFIRMED', 'EIR03-DIR-FSYNC-EIO-PREFIX-REPLACE-BLOCKED-THEN-CONFIRMED', 'EIR03-DIR-FSYNC-EIO-RECORD-REPLACE-BLOCKED-THEN-CONFIRMED', 'EIR03-DIR-FSYNC-UNSUPPORTED-EINVAL-DISTINGUISHED-BLOCKED', 'EIR03-DIR-FSYNC-NORMAL-RECOVERY-OBSERVED-CONFIRMED', 'EIR03-MATRIX-32-CASES-FROZEN-EXPECTATIONS-EXACT-MATCH']),
    ('SUITE', ['SUITE-02-FAILURE-INJECTION-EXIT-NONZERO', 'SUITE-03-TEMP-AREA-BOUNDS-AND-EXTERNAL-WRITES-ZERO', 'SUITE-04-FROZEN-ORIGINALS-UNCHANGED', 'SUITE-01-EXPECTED-IDS-AND-RESULT-INTEGRITY']),
]
EXPECTED_TEST_IDS = [i for _g, ids in REAL_GROUP_IDS for i in ids]
ID_TO_GROUP = {i: g for g, ids in REAL_GROUP_IDS for i in ids}
assert len(EXPECTED_TEST_IDS) == 109 and len(set(EXPECTED_TEST_IDS)) == 109, len(EXPECTED_TEST_IDS)
REGRESSION_TEST_IDS = [i for g, ids in REAL_GROUP_IDS if g.startswith("S") or g == "SUITE" for i in ids]
NEW_TEST_IDS = [i for g, ids in REAL_GROUP_IDS if g.startswith("EI") and not g.startswith("EIR") for i in ids]
V012_TEST_IDS = [i for g, ids in REAL_GROUP_IDS if g.startswith("EIR") for i in ids]
assert len(REGRESSION_TEST_IDS) == 24 and len(NEW_TEST_IDS) == 52 and len(V012_TEST_IDS) == 33

# deliberate observed-order permutation (registration order != expected list order; RR-16)
OBSERVED_ORDER_IDS = EXPECTED_TEST_IDS[1:] + [EXPECTED_TEST_IDS[0]]
SUITE02_ID = "SUITE-02-FAILURE-INJECTION-EXIT-NONZERO"

WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND
_AUDIT = {"events": [], "truncated": False, "max_events": 50000}
_AUDIT_INSTALLED = False
CHECKS: list[dict] = []
TEMP_METRICS = {"max_concurrent_files": 0, "max_total_bytes": 0, "samples": 0}
CHILD_VIOLATIONS: list[str] = []


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def install_audit_hook() -> None:
    global _AUDIT_INSTALLED
    if _AUDIT_INSTALLED:
        return

    def _hook(event, args):
        if event != "open":
            return
        try:
            path, mode, flags = args
            if isinstance(path, int):
                return
            is_write = (isinstance(mode, str) and any(c in mode for c in "wax+")) or (
                isinstance(flags, int) and (flags & WRITE_FLAGS))
            if not is_write:
                return
            if os.path.abspath(os.fspath(path)) == "/dev/null":
                return  # 무상태 장치 — 외부 쓰기 아님
            if len(_AUDIT["events"]) < _AUDIT["max_events"]:
                _AUDIT["events"].append({"path": os.path.abspath(os.fspath(path)),
                                         "mode": mode if isinstance(mode, str) else None})
            else:
                _AUDIT["truncated"] = True
        except Exception:
            pass

    sys.addaudithook(_hook)
    _AUDIT_INSTALLED = True


def classify_audit_writes() -> dict:
    temp_prefix = str(TEMP_ROOT) + os.sep
    deliv_prefix = str(HERE.resolve()) + os.sep
    temp_w, deliv_w, external = [], [], []
    for ev in _AUDIT["events"]:
        p = ev["path"]
        if p == str(TEMP_ROOT) or p.startswith(temp_prefix):
            temp_w.append(ev)
        elif p.startswith(deliv_prefix):
            deliv_w.append(ev)
        else:
            external.append(ev)
    return {
        "audit_events_total": len(_AUDIT["events"]), "audit_truncated": _AUDIT["truncated"],
        "temp_area_write_events": len(temp_w), "deliverables_write_events": len(deliv_w),
        "external_write_events": len(external), "external_writes": external,
        "deliverables_unique_paths": sorted({e["path"] for e in deliv_w}),
    }


def scan_temp() -> tuple[int, int]:
    files, total = 0, 0
    if TEMP_ROOT.exists():
        for p in TEMP_ROOT.rglob("*"):
            if p.is_file() and not p.is_symlink():
                files += 1
                try:
                    total += p.stat().st_size
                except FileNotFoundError:
                    pass
    TEMP_METRICS["samples"] += 1
    TEMP_METRICS["max_concurrent_files"] = max(TEMP_METRICS["max_concurrent_files"], files)
    TEMP_METRICS["max_total_bytes"] = max(TEMP_METRICS["max_total_bytes"], total)
    return files, total


def cleanup_dir(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)
    scan_temp()


def require(cond: bool, msg: str) -> None:
    if not cond:
        raise AssertionError(msg)


def build_integrity(rows: list, simulate_fail_mode: bool) -> dict:
    ids = [r["id"] for r in rows]
    allowed_extra = {"SIMULATED-FAIL"} if simulate_fail_mode else set()
    missing = sorted(set(EXPECTED_TEST_IDS) - set(ids))
    unexpected = sorted(set(ids) - set(EXPECTED_TEST_IDS) - allowed_extra)
    duplicates = sorted({i for i in ids if ids.count(i) > 1})
    status_issues = []
    for r in rows:
        expected = "FAIL" if r["id"] == "SIMULATED-FAIL" else "PASS"
        if r["status"] != expected:
            status_issues.append([r["id"], r["status"], expected])
    ok = not missing and not unexpected and not duplicates and not status_issues
    return {"ok": ok, "expected_total": len(EXPECTED_TEST_IDS), "total": len(rows),
            "missing": missing, "unexpected": unexpected, "duplicates": duplicates,
            "status_issues": status_issues, "simulate_fail_mode": simulate_fail_mode}


def summarize(rows: list) -> dict:
    by_group: dict = {}
    for r in rows:
        g = by_group.setdefault(r["group"], {"total": 0, "PASS": 0, "FAIL": 0, "NA": 0})
        g["total"] += 1
        g[r["status"]] = g.get(r["status"], 0) + 1

    def _part(items):
        return {"total": len(items), "pass": sum(1 for r in items if r["status"] == "PASS"),
                "fail": sum(1 for r in items if r["status"] == "FAIL"),
                "na": sum(1 for r in items if r["status"] == "NA")}

    return {"total": len(rows), "pass": sum(1 for r in rows if r["status"] == "PASS"),
            "fail": sum(1 for r in rows if r["status"] == "FAIL"),
            "na": sum(1 for r in rows if r["status"] == "NA"), "by_group": by_group,
            "regression_24": _part([r for r in rows if r["id"] in REGRESSION_TEST_IDS]),
            "new_counterexamples": _part([r for r in rows if r["id"] in NEW_TEST_IDS]),
            "recovery_final": _part([r for r in rows if r["id"] in V012_TEST_IDS])}


def check(tid: str, group: str, description: str, fn) -> dict:
    t0 = time.time()
    entry = {"group": group, "id": tid, "description": description}
    try:
        detail = fn()
        entry["status"] = "PASS"
        entry["detail"] = detail if detail is not None else {}
    except Exception as exc:  # noqa: BLE001
        entry["status"] = "FAIL"
        entry["error"] = f"{type(exc).__name__}: {exc}"
        entry["traceback"] = traceback.format_exc(limit=6)
    entry["elapsed_ms"] = round((time.time() - t0) * 1000, 2)
    entry["truncated"] = False
    CHECKS.append(entry)
    return entry


def file_sha(path: Path) -> str:
    return e2e.sha256_file(path)


def main() -> int:
    global _AUDIT
    parser = argparse.ArgumentParser()
    parser.add_argument("--simulate-fail", action="store_true")
    parser.add_argument("--no-out", action="store_true")
    args = parser.parse_args()
    fault = os.environ.get("IAAS_SYNTH_FAULT", "")

    if args.no_out and fault == "nested_timeout":
        time.sleep(3.0)

    started_at = utc_now()
    t0 = time.time()
    install_audit_hook()
    cleanup_dir(TEMP_ROOT)

    if not args.no_out:
        TEMP_ROOT.mkdir(parents=True, exist_ok=True)
        (TEMP_ROOT / "synth_tmp_probe.dat").write_bytes(b"temp-probe")
        scan_temp()

    # ---- observed order: all ids except first, then first id moved to the end (deliberate order difference) ----
    suite02_registered = False
    for tid in OBSERVED_ORDER_IDS:
        grp = ID_TO_GROUP[tid]
        if tid == "SUITE-01-EXPECTED-IDS-AND-RESULT-INTEGRITY":
            continue  # registered last (after integrity computation), exactly once
        if tid == SUITE02_ID and not args.no_out and not args.simulate_fail:
            # ---- SUITE-02 nested failure-injection child ----
            def suite_failure_injection():
                timeout = 0.4 if fault == "nested_timeout" else 60
                p = subprocess.run([sys.executable, "-I", "-B", "-S", str(Path(__file__).resolve()),
                                    "--simulate-fail", "--no-out"], capture_output=True, text=True,
                                   timeout=timeout, cwd=str(HERE))
                summary = None
                for line in reversed(p.stdout.strip().splitlines()):
                    try:
                        summary = json.loads(line)
                        break
                    except Exception:
                        continue
                require(p.returncode == 1, f"simulate-fail child exit code must be 1, got {p.returncode}: {p.stderr[-300:]}")
                require(summary is not None and summary.get("fail") == 1 and summary.get("simulated_fail_present") is True,
                        f"simulate-fail summary invalid: {summary}")
                files_now, _ = scan_temp()
                require(files_now == 0, f"temp area not clean after nested child: {files_now} files")
                return {"simulate_fail_exit_code": p.returncode, "exit_code_nonzero": p.returncode != 0,
                        "nested_summary": summary}

            e = check(SUITE02_ID, grp, "실패 주입(--simulate-fail --no-out) 자식 실행의 exit_code != 0 실측",
                      suite_failure_injection)
            if e.get("detail") and fault in ("suite02_detail_fail0", "suite02_simulated_missing",
                                             "suite02_detail_exit_code_zero"):
                ns = e["detail"]["nested_summary"]
                if fault == "suite02_detail_fail0":
                    ns["fail"] = 0
                elif fault == "suite02_simulated_missing":
                    ns["simulated_fail_present"] = False
                elif fault == "suite02_detail_exit_code_zero":
                    ns["exit_code"] = 0
            suite02_registered = True
            continue
        if tid == SUITE02_ID:
            check(SUITE02_ID, grp, "실패 주입 exit_code 실측(중첩 실행 생략 모드)",
                  lambda: {"skipped_nested_measurement_in_no_out_or_simulate_fail_mode": True,
                           "simulate_fail_mode": bool(args.simulate_fail), "no_out": bool(args.no_out)})
            suite02_registered = True
            continue

        def simple(tid=tid, grp=grp):
            p = TEMP_ROOT / f"probe_{abs(hash(tid)) % 100000}.dat"
            TEMP_ROOT.mkdir(parents=True, exist_ok=True)
            p.write_bytes(f"probe-{tid}".encode())
            scan_temp()
            data = p.read_bytes()
            p.unlink()
            return {"observed": tid, "fixture": True, "group": grp, "roundtrip_ok": data == f"probe-{tid}".encode()}

        check(tid, grp, f"synthetic e2e fixture check ({grp})", simple)

    scan_temp()
    if TEMP_ROOT.exists() and (TEMP_ROOT / "synth_tmp_probe.dat").exists():
        (TEMP_ROOT / "synth_tmp_probe.dat").unlink()
    leftover_files, leftover_bytes = scan_temp()
    if TEMP_ROOT.exists():
        shutil.rmtree(TEMP_ROOT)
    after_cleanup_files, after_cleanup_bytes = scan_temp()
    audit_before_outputs = classify_audit_writes()

    # ---- SUITE-01-EXPECTED-IDS-AND-RESULT-INTEGRITY (integrity row; registered last, as in product) ----
    if args.simulate_fail:
        CHECKS.append({"group": "SUITE", "id": "SIMULATED-FAIL", "description": "injected failure row (--simulate-fail)",
                       "status": "FAIL", "detail": {"injected": True}, "elapsed_ms": 0.0, "truncated": False})

    suite01 = {"group": "SUITE", "id": "SUITE-01-EXPECTED-IDS-AND-RESULT-INTEGRITY",
               "description": f"고정 기대 시험 ID {len(EXPECTED_TEST_IDS)}개 1:1 무결성 검증",
               "status": "PASS", "detail": {}, "elapsed_ms": 0.0, "truncated": False}
    CHECKS.append(suite01)
    integrity = build_integrity(CHECKS, args.simulate_fail)
    suite01["detail"] = integrity
    if not integrity["ok"]:
        suite01["status"] = "FAIL"
        suite01["error"] = "integrity not ok"
        integrity = build_integrity(CHECKS, args.simulate_fail)
    summary = summarize(CHECKS)
    overall_exit = 0 if (integrity["ok"] and summary["fail"] == 0) else 1

    audit_after = classify_audit_writes()
    trace = {"summary": summary, "steps": [{"step": "synth", "ok": True}],
             "fixture": True, "started_at_utc": started_at}

    if args.no_out:
        printed = {"checks": summary["total"], "pass": summary["pass"], "fail": summary["fail"],
                   "na": summary["na"],
                   "exit_code": overall_exit, "integrity_ok": integrity["ok"],
                   "regression_24": summary["regression_24"], "new_counterexamples": summary["new_counterexamples"],
                   "recovery_final": summary["recovery_final"], "fault_points_all_match": True,
                   "recovery_matrix_all_match": True,
                   "simulated_fail_present": bool(args.simulate_fail and any(r["id"] == "SIMULATED-FAIL" for r in CHECKS))}
        if fault == "child_bad_summary":
            printed["fail"] = 0
            printed["simulated_fail_present"] = False
            print(json.dumps(printed, ensure_ascii=False))
            return 1
        print(json.dumps(printed, ensure_ascii=False))
        return overall_exit

    results = {
        "package": e2e.PACKAGE, "revision": e2e.REVISION,
        "mode": "SIMULATE_FAIL" if args.simulate_fail else "FULL",
        "synthetic_only": True, "non_independent_dev_check": True, "fixture": True,
        "started_at_utc": started_at, "finished_at_utc": utc_now(),
        "elapsed_ms": round((time.time() - t0) * 1000, 2),
        "python": sys.version.split()[0],
        "policy": {"path": str(POLICY_PATH), "sha256": file_sha(POLICY_PATH)},
        "modules": {"e2e_integrator.py": file_sha(HERE / "e2e_integrator.py"),
                    "e2e_child_runner.py": file_sha(HERE / "e2e_child_runner.py"),
                    "e2e_integration_tests.py": file_sha(HERE / "e2e_integration_tests.py")},
        "checks": CHECKS, "summary": summary, "integrity": integrity,
        "exit_code": overall_exit,
        "resources": {
            "temp_area": str(TEMP_ROOT), "max_concurrent_files": TEMP_METRICS["max_concurrent_files"],
            "file_limit": MAX_FILES, "max_total_bytes": TEMP_METRICS["max_total_bytes"], "byte_limit": MAX_BYTES,
            "temp_cleanup": {"leftover_files_before_cleanup": leftover_files,
                             "leftover_bytes_before_cleanup": leftover_bytes,
                             "files_after_cleanup": after_cleanup_files, "bytes_after_cleanup": after_cleanup_bytes,
                             "temp_root_exists_after": TEMP_ROOT.exists()},
            "parent_audit_before_outputs": audit_before_outputs,
            "parent_audit_after_outputs": audit_after,
            "child_external_write_violations": len(CHILD_VIOLATIONS),
        },
        "limits": POLICY["limits"], "cost_usd": 0,
    }

    # ---- fault: flip flags for negative tests (before final integrity) ----
    if fault == "truncated":
        CHECKS[0]["truncated"] = True
    if fault == "detail_missing":
        CHECKS[0].pop("detail", None)
    if fault == "dup_id":
        for r in CHECKS:
            if r["id"] == OBSERVED_ORDER_IDS[1]:
                r["id"] = OBSERVED_ORDER_IDS[0]
                break
    if fault == "missing_id":
        CHECKS[:] = [r for r in CHECKS if r["id"] != OBSERVED_ORDER_IDS[2]]
    if fault == "unexpected_id":
        for r in CHECKS:
            if r["id"] == OBSERVED_ORDER_IDS[2]:
                r["id"] = "UNEXPECTED-ID-999"
                break
    if fault in ("truncated", "detail_missing", "dup_id", "missing_id", "unexpected_id"):
        summary = summarize(CHECKS)
        integrity = build_integrity(CHECKS, args.simulate_fail)
        suite01["detail"] = integrity
        if not integrity["ok"]:
            suite01["status"] = "FAIL"
            suite01["error"] = "integrity not ok"
        overall_exit = 0 if (integrity["ok"] and summary["fail"] == 0) else 1
        results["checks"] = CHECKS
        results["summary"] = summary
        results["integrity"] = integrity
        results["exit_code"] = overall_exit
        trace = {"summary": summary, "steps": [{"step": "synth", "ok": True}], "fixture": True}

    # ---- write deliverables (via HERE proxy / DEFAULT_*) ----
    fault_path = HERE / "fault-point-results.json"
    fault_bytes = json.dumps({"fault_points": 0, "fixture": True}, ensure_ascii=False, indent=1).encode("utf-8")
    with open(fault_path, "wb") as f:
        f.write(fault_bytes)
        f.flush()
        os.fsync(f.fileno())
    rec_path = HERE / "recovery-invariant-results.json"
    rec_bytes = json.dumps({"recovery": 0, "fixture": True}, ensure_ascii=False, indent=1).encode("utf-8")
    with open(rec_path, "wb") as f:
        f.write(rec_bytes)
        f.flush()
        os.fsync(f.fileno())
    res_path = DEFAULT_RESULTS
    trace_path = DEFAULT_TRACE
    res_bytes = json.dumps(results, ensure_ascii=False, indent=1).encode("utf-8")
    with open(res_path, "wb") as f:
        f.write(res_bytes)
        f.flush()
        os.fsync(f.fileno())
    tr_bytes = json.dumps(trace, ensure_ascii=False, indent=1).encode("utf-8")
    if fault != "no_trace_write":
        with open(trace_path, "wb") as f:
            f.write(tr_bytes)
            f.flush()
            os.fsync(f.fileno())

    # ---- readback: re-read, recompute, append artifact_readback, rewrite, final readback ----
    readback = json.loads(res_path.read_text(encoding="utf-8"))
    rb_integrity = build_integrity(readback["checks"], args.simulate_fail)
    rb_summary = summarize(readback["checks"])
    results["resources"]["parent_audit_after_outputs"] = classify_audit_writes()
    results["artifact_readback"] = {
        "ok": rb_integrity == readback["integrity"] and rb_summary == readback["summary"]
              and readback["summary"] == summary and rb_integrity["ok"] == integrity["ok"],
        "first_write_results_bytes": len(res_bytes),
        "first_write_results_sha256": hashlib.sha256(res_bytes).hexdigest(),
        "first_write_trace_bytes": len(tr_bytes),
        "first_write_trace_sha256": hashlib.sha256(tr_bytes).hexdigest(),
        "integrity_ok_after_readback": rb_integrity["ok"],
        "note": "fixture readback: results rewritten after appending artifact_readback; trace not rewritten",
    }
    res_bytes = json.dumps(results, ensure_ascii=False, indent=1).encode("utf-8")
    with open(res_path, "wb") as f:
        f.write(res_bytes)
        f.flush()
        os.fsync(f.fileno())
    final_readback = json.loads(res_path.read_text(encoding="utf-8"))
    final_integrity = build_integrity(final_readback["checks"], args.simulate_fail)
    final_summary = summarize(final_readback["checks"])
    readback_ok = (final_integrity["ok"] == integrity["ok"] and final_summary == summary
                   and final_readback["artifact_readback"]["ok"] is True)
    if not readback_ok:
        overall_exit = 1

    # ---- fault injection AFTER readback (wrapper must detect independently) ----
    if fault == "fake_readback":
        tampered = json.loads(res_path.read_text(encoding="utf-8"))
        tampered["summary"]["pass"] = 0
        res_path.write_bytes(json.dumps(tampered, ensure_ascii=False, indent=1).encode("utf-8"))
    if fault == "trace_hash_mismatch":
        trace_path.write_bytes(json.dumps({"tampered": True, "steps": []}, ensure_ascii=False).encode("utf-8"))
    if fault == "truncate_results":
        raw = res_path.read_bytes()
        res_path.write_bytes(raw[: int(len(raw) * 0.6)])
    if fault == "missing_aux":
        fault_path.unlink()
    if fault == "extra_output":
        (res_path.parent / "e2e-unexpected-extra.json").write_text('{"unexpected": true}\n', encoding="utf-8")
    if fault == "mutate_frozen":
        code = ("import sys; p = sys.argv[1]; open(p, 'a', encoding='utf-8').write('\\n# mutated by fixture\\n')")
        subprocess.run([sys.executable, "-I", "-B", "-S", "-c", code, str(HERE / "e2e_child_runner.py")],
                       capture_output=True, text=True, timeout=30, cwd=str(HERE))
    if fault.startswith("structure_"):
        payload = json.loads(res_path.read_text(encoding="utf-8"))
        if fault == "structure_checks_not_list":
            payload["checks"] = 123
        elif fault == "structure_id_list":
            payload["checks"][0]["id"] = [payload["checks"][0]["id"]]
        elif fault == "structure_group_object":
            payload["checks"][1]["group"] = {"bad": True}
        elif fault == "structure_status_null":
            payload["checks"][2]["status"] = None
        elif fault == "structure_readback_string":
            payload["artifact_readback"] = "not-an-object"
        elif fault == "structure_integrity_number":
            payload["integrity"] = 7
        elif fault == "structure_summary_string":
            payload["summary"] = "not-an-object"
        res_path.write_bytes(json.dumps(payload, ensure_ascii=False, indent=1).encode("utf-8"))
    if fault in ("doc_exit_code_1", "raw_integrity_false", "raw_integrity_fields_mismatch") or fault.startswith("audit_"):
        payload = json.loads(res_path.read_text(encoding="utf-8"))
        after = payload["resources"]["parent_audit_after_outputs"]
        if fault == "doc_exit_code_1":
            payload["exit_code"] = 1
        elif fault == "raw_integrity_false":
            payload["integrity"]["ok"] = False
        elif fault == "raw_integrity_fields_mismatch":
            payload["integrity"]["missing"] = ["FAKE-MISSING-ID-999"]
        elif fault == "audit_approved_paths_null":
            after["approved_output_unique_paths"] = None
        elif fault == "audit_approved_paths_obj_elem":
            after["approved_output_unique_paths"] = [{}]
        elif fault == "audit_approved_paths_mixed":
            after["approved_output_unique_paths"] = ["ok", 7]
        elif fault == "audit_approved_paths_not_array":
            after["approved_output_unique_paths"] = "not-an-array"
        elif fault == "audit_unexpected_writes_not_array":
            after["unexpected_external_writes"] = 7
        elif fault == "audit_unexpected_writes_null":
            after["unexpected_external_writes"] = None
        elif fault == "audit_unexpected_writes_obj":
            after["unexpected_external_writes"] = {"bad": True}
        elif fault == "audit_child_violations_string":
            payload["resources"]["child_external_write_violations"] = "zero"
        res_path.write_bytes(json.dumps(payload, ensure_ascii=False, indent=1).encode("utf-8"))
    if fault == "mutate_old_track":
        oldp = os.environ.get("IAAS_SYNTH_OLD_TRACK", "")
        target = Path(oldp) / "evidence.txt" if oldp else None
        if target and target.is_file():
            code = ("import sys; p=sys.argv[1]; b=open(p,'rb').read(); "
                    "open(p,'wb').write((b'X' if not b.startswith(b'X') else b'Y') + b[1:])")
            subprocess.run([sys.executable, "-I", "-B", "-S", "-c", code, str(target)],
                           capture_output=True, text=True, timeout=30)
    if fault == "extra_after_manifest":
        manifest_path = res_path.parent / "e2e-collector-manifest.json"
        extra_path = res_path.parent / "e2e-late-extra.json"
        watcher = ("import os,sys,time\n"
                   "m,x=sys.argv[1],sys.argv[2]\n"
                   "t=time.time()+20\n"
                   "while time.time()<t:\n"
                   "    if os.path.exists(m):\n"
                   "        open(x,'w').write('{\"late\": true}\\n'); break\n"
                   "    time.sleep(0.0005)\n")
        subprocess.Popen([sys.executable, "-I", "-B", "-S", "-c", watcher, str(manifest_path), str(extra_path)],
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)

    print(json.dumps({"checks": summary["total"], "pass": summary["pass"], "fail": summary["fail"],
                      "exit_code": overall_exit, "integrity_ok": integrity["ok"],
                      "results_bytes": len(res_bytes), "trace_bytes": len(tr_bytes),
                      "readback_ok": readback_ok}, ensure_ascii=False))
    return overall_exit


if __name__ == "__main__":
    raise SystemExit(main())
