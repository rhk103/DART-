#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Synthetic E2E stand-in fixture (109 checks) for IAAS-INDEPENDENT-EXECUTION-READINESS-01-R1.

**NOT PRODUCT CODE.** This fixture mirrors the frozen E2E v0.1.2 structure that the R1 wrapper
control logic depends on:
  HERE / DEFAULT_RESULTS / DEFAULT_TRACE / POLICY_PATH / POLICY / TEMP_ROOT,
  audit hook + classify_audit_writes (TEMP_ROOT / HERE / external),
  HERE writes for fault-point-results.json and recovery-invariant-results.json,
  SUITE-02 nested `[python, -I, -B, -S, <this file>, --simulate-fail, --no-out]` subprocess call,
  artifact_readback block + rewrite + final readback,
  109 expected test IDs (SYN-001..SYN-107 + SUITE-01 + SUITE-02).

Fault injection is controlled ONLY by env `IAAS_SYNTH_FAULT` for negative tests
(child_bad_summary / nested_timeout / extra_output / truncated / detail_missing / dup_id /
 missing_id / unexpected_id / fake_readback / trace_hash_mismatch / truncate_results /
 missing_aux / mutate_frozen / no_trace_write).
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

REGRESSION_TEST_IDS = [f"SYN-{i:03d}" for i in range(1, 41)]
NEW_TEST_IDS = [f"SYN-{i:03d}" for i in range(41, 91)]
V012_TEST_IDS = [f"SYN-{i:03d}" for i in range(91, 108)] + [
    "SUITE-01-EXPECTED-IDS-AND-RESULT-INTEGRITY",
    "SUITE-02-FAILURE-INJECTION-EXIT-NONZERO",
]
EXPECTED_TEST_IDS = REGRESSION_TEST_IDS + NEW_TEST_IDS + V012_TEST_IDS
assert len(EXPECTED_TEST_IDS) == 109, len(EXPECTED_TEST_IDS)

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

    # ---- observed-order rows: SYN-002..SYN-107 first (deliberately differs from the expected list order) ----
    for i in range(2, 108):
        check(f"SYN-{i:03d}", "S%02d" % ((i % 8) + 1), f"synthetic check {i:03d}", lambda i=i: {"observed": i, "fixture": True})
    scan_temp()
    if TEMP_ROOT.exists() and (TEMP_ROOT / "synth_tmp_probe.dat").exists():
        (TEMP_ROOT / "synth_tmp_probe.dat").unlink()
    leftover_files, leftover_bytes = scan_temp()
    if TEMP_ROOT.exists():
        shutil.rmtree(TEMP_ROOT)
    after_cleanup_files, after_cleanup_bytes = scan_temp()
    audit_before_outputs = classify_audit_writes()

    # ---- SUITE-02 nested failure-injection child ----
    if not args.no_out and not args.simulate_fail:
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

        check("SUITE-02-FAILURE-INJECTION-EXIT-NONZERO", "SUITE",
              "실패 주입(--simulate-fail --no-out) 자식 실행의 exit_code != 0 실측", suite_failure_injection)
    else:
        check("SUITE-02-FAILURE-INJECTION-EXIT-NONZERO", "SUITE",
              "실패 주입 exit_code 실측(중첩 실행 생략 모드)",
              lambda: {"skipped_nested_measurement_in_no_out_or_simulate_fail_mode": True,
                       "simulate_fail_mode": bool(args.simulate_fail), "no_out": bool(args.no_out)})

    check("SYN-001", "S01", "synthetic check 001 (registered after SUITE-02)", lambda: {"observed": 1, "fixture": True})

    # ---- SUITE-03 resources ----
    def suite_resources():
        require(TEMP_METRICS["max_concurrent_files"] <= MAX_FILES,
                f"max concurrent temp files {TEMP_METRICS['max_concurrent_files']} > {MAX_FILES}")
        require(TEMP_METRICS["max_total_bytes"] <= MAX_BYTES,
                f"max temp bytes {TEMP_METRICS['max_total_bytes']} > {MAX_BYTES}")
        require(audit_before_outputs["external_write_events"] == 0,
                f"parent external write events: {audit_before_outputs['external_writes']}")
        require(leftover_files == 0 and after_cleanup_files == 0 and not TEMP_ROOT.exists(),
                f"temp area not cleaned: leftover={leftover_files} after={after_cleanup_files}")
        return {"temp_area": str(TEMP_ROOT), "max_concurrent_files": TEMP_METRICS["max_concurrent_files"],
                "max_total_bytes": TEMP_METRICS["max_total_bytes"],
                "parent_external_write_events": audit_before_outputs["external_write_events"],
                "temp_root_exists_after": TEMP_ROOT.exists()}

    try:
        suite_resources()
    except AssertionError as exc:
        CHECKS.append({"group": "SUITE", "id": "SUITE-03-RESOURCES-FAILED", "description": "합성 resources check failure",
                       "status": "FAIL", "error": str(exc), "elapsed_ms": 0.0, "truncated": False})

    if args.simulate_fail:
        CHECKS.append({"group": "SUITE", "id": "SIMULATED-FAIL", "description": "injected failure row (--simulate-fail)",
                       "status": "FAIL", "detail": {"injected": True}, "elapsed_ms": 0.0, "truncated": False})

    # ---- SUITE-01 provisional row (registered last → observed order differs from expected) ----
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
            if r["id"] == "SYN-002":
                r["id"] = "SYN-001"
                break
    if fault == "missing_id":
        CHECKS[:] = [r for r in CHECKS if r["id"] != "SYN-107"]
    if fault == "unexpected_id":
        for r in CHECKS:
            if r["id"] == "SYN-107":
                r["id"] = "SYN-999"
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
        # 허위 readback: artifact_readback.ok=true 인데 문서 summary 가 checks 재계산과 불일치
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

    print(json.dumps({"checks": summary["total"], "pass": summary["pass"], "fail": summary["fail"],
                      "exit_code": overall_exit, "integrity_ok": integrity["ok"],
                      "results_bytes": len(res_bytes), "trace_bytes": len(tr_bytes),
                      "readback_ok": readback_ok}, ensure_ascii=False))
    return overall_exit


if __name__ == "__main__":
    raise SystemExit(main())
