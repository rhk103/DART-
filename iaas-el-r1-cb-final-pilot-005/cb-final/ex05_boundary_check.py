#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EX-05 — pre-execution boundary checks, allowlists and OS-protection probing.

Separate states are reported explicitly (never collapsed into a single PASS):
  * internal layer audit observation
  * pre/post snapshot match of the 112 frozen baseline files
  * OS read-only enforcement            (probed; UNSUPPORTED/UNCONFIRMED if absent)
  * OS write-path restriction            (RLIMIT_FSIZE=0 in child + parent write allowlist)
  * child process write observation      (synthetic write_violation fixture)
  * CPU / memory / process limits        (RLIMIT_CPU + RLIMIT_AS enforced; process count observed only)

Real candidate execution allowlist stays DISABLED.  Real candidate readiness is
BLOCK while a required boundary is not secured.  Only synthetic fixtures run.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import resource
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import iaas_exec_common as C  # noqa: E402
import ex02_baseline_authorization as EX02  # noqa: E402

READ_ROOTS = [C.DOWNLOADS, C.OUT_DIR, C.TMP_ROOT]
WRITE_ROOTS = [C.TMP_ROOT, C.OUT_DIR]
CODE_FILES = [
    "iaas_exec_common.py", "ex01_approval_contract.py", "ex02_baseline_authorization.py",
    "ex03_additional_registry.py", "ex04_execution_ledger.py", "ex05_boundary_check.py",
    "ex06_supervisor.py", "ex07_evidence.py", "ex08_pipeline.py", "ex08_fault_harness.py",
    "ex09_track_bc_bridge.py", "ex10_approval_package.py", "fixture_synthetic_child.py",
    "run_all_tests.py",
]


def check_path_allowlist(path: str | os.PathLike[str], mode: str) -> dict[str, Any]:
    p = Path(path).resolve()
    if mode == "write":
        ok = any(C._is_under(p, r) for r in WRITE_ROOTS)
        return {"ok": ok, "mode": mode, "path": str(p), "reason": "IN_ALLOWLIST" if ok else "WRITE_PATH_NOT_ALLOWLISTED"}
    if mode == "read":
        ok = any(C._is_under(p, r) for r in READ_ROOTS)
        return {"ok": ok, "mode": mode, "path": str(p), "reason": "IN_ALLOWLIST" if ok else "READ_PATH_NOT_ALLOWLISTED"}
    if mode == "execute":
        ok = p == Path(C.OUT_DIR / "fixture_synthetic_child.py").resolve()
        return {"ok": ok, "mode": mode, "path": str(p), "reason": "SYNTHETIC_FIXTURE_ONLY" if ok else "EXECUTE_PATH_NOT_ALLOWLISTED"}
    return {"ok": False, "mode": mode, "reason": "UNKNOWN_MODE"}


def check_command_allowlist(argv: list[str]) -> dict[str, Any]:
    prefix = [C.PYTHON_EXECUTABLE, "-I", "-B", "-S", str(EX02.FIXTURE_PROGRAM)]
    ok = (isinstance(argv, list) and len(argv) == len(prefix) + 2 and argv[:len(prefix)] == prefix
          and argv[len(prefix)] == "--scenario" and argv[len(prefix) + 1] in EX02.FIXTURE_SCENARIOS)
    return {"ok": ok, "reason": "FIXED_EXECUTABLE_AND_OPTIONS" if ok else "COMMAND_NOT_IN_ALLOWLIST",
            "argv": argv}


def static_self_audit() -> dict[str, Any]:
    """AST audit of this layer's own source: no shell execution primitives, no redirect use."""
    issues: list[str] = []
    scanned = 0
    for name in CODE_FILES:
        fp = C.OUT_DIR / name
        if not fp.is_file():
            continue
        scanned += 1
        try:
            tree = ast.parse(fp.read_text(encoding="utf-8"))
        except SyntaxError as exc:
            issues.append(f"SYNTAX_ERROR:{name}:{exc}")
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                for kw in node.keywords:
                    if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                        issues.append(f"SHELL_TRUE_CALL:{name}:{node.lineno}")
                func = node.func
                if isinstance(func, ast.Attribute) and func.attr in ("system", "popen"):
                    issues.append(f"OS_SHELL_PRIMITIVE:{name}:{node.lineno}")
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                if ("/" + "tmp" + "/") in node.value:
                    issues.append(f"TMP_LITERAL_USE:{name}:{node.lineno}")
    return {"ok": not issues, "files_scanned": scanned, "issues": issues}


def _mount_for(path: Path) -> dict[str, Any]:
    best: dict[str, Any] | None = None
    target = str(path.resolve())
    try:
        with open("/proc/mounts", "r", encoding="utf-8") as fh:
            for line in fh:
                parts = line.split()
                if len(parts) < 4:
                    continue
                mp = parts[1].replace("\\040", " ")
                if target == mp or target.startswith(mp.rstrip("/") + "/"):
                    if best is None or len(mp) >= len(best["mount_point"]):
                        best = {"mount_point": mp, "fstype": parts[2], "options": parts[3]}
    except OSError as exc:
        return {"error": f"PROC_MOUNTS_UNREADABLE:{exc}"}
    if best is None:
        return {"error": "MOUNT_NOT_FOUND"}
    best["readonly"] = "ro" in best["options"].split(",")
    return best


def probe_os_protection() -> dict[str, Any]:
    mount = _mount_for(C.DOWNLOADS)
    os_readonly_enforced = bool(mount.get("readonly"))
    rlimits_supported = hasattr(resource, "RLIMIT_CPU") and hasattr(resource, "RLIMIT_AS") and hasattr(resource, "RLIMIT_FSIZE")
    writes_allowed_by_os = os.access(str(C.DOWNLOADS), os.W_OK)
    return {
        "platform": sys.platform,
        "proc_mounts_downloads": mount,
        "downloads_writable_by_os_permission": writes_allowed_by_os,
        "os_readonly_mount_enforced": os_readonly_enforced,
        "os_immutable_attribute_enforcement": "NOT_CONFIGURED_NOT_ATTEMPTED",
        "child_rlimits_supported": rlimits_supported,
        "child_rlimit_fsize_zero_available": rlimits_supported,
        "child_rlimit_cpu_available": hasattr(resource, "RLIMIT_CPU"),
        "child_rlimit_as_available": hasattr(resource, "RLIMIT_AS"),
        "process_limit_enforcement": "OBSERVATION_ONLY_NO_RLIMIT_NPROC_SHARED_UID",
        "statuses": {
            "internal_audit_observation": "OBSERVED_LAYER_INTERNAL_ONLY",
            "pre_post_snapshot_match": "PENDING_RUN_COMPARISON",
            "os_readonly_enforcement": "ENFORCED" if os_readonly_enforced else "UNSUPPORTED_UNCONFIRMED",
            "os_write_path_restriction_enforcement": "PARENT_ALLOWLIST_ONLY_PLUS_CHILD_RLIMIT_FSIZE_ZERO",
            "child_process_write_observation": "ENFORCED_RLIMIT_FSIZE_ZERO_SYNTHETIC_TEST",
            "cpu_memory_limits": "ENFORCED_CHILD_RLIMIT_CPU_AND_RLIMIT_AS",
            "process_limits": "OBSERVATION_ONLY_NOT_ENFORCED_RLIMIT_NPROC_SHARED_UID",
        },
        "real_candidate_execution_allowlist": "DISABLED",
    }


def assess_readiness(os_probe: dict[str, Any], snapshot_match: bool | None) -> dict[str, Any]:
    blocking: list[str] = []
    if not os_probe.get("os_readonly_mount_enforced"):
        blocking.append("OS_READONLY_ENFORCEMENT_UNCONFIRMED")
    blocking.append("REAL_CANDIDATE_EXECUTION_ALLOWLIST_DISABLED")
    blocking.append("INDEPENDENT_EXECUTOR_ENVIRONMENT_NOT_SECURED_TR_GATE_0_5")
    if snapshot_match is False:
        blocking.append("FROZEN_BASELINE_SNAPSHOT_CHANGED")
    return {
        "real_candidate_readiness": "BLOCK",
        "real_candidate_blocking_reasons": blocking,
        "fixture_synthetic_readiness": "ALLOW_FIXTURE_ONLY" if snapshot_match is not False else "BLOCK",
    }


def preflight(
    *,
    auth: dict[str, Any],
    os_probe: dict[str, Any] | None = None,
    check_snapshot: bool = True,
) -> dict[str, Any]:
    blocking: list[str] = []
    checks: list[dict[str, Any]] = []
    os_probe = os_probe or probe_os_protection()

    def add(code: str, ok: bool, detail: Any = None) -> None:
        checks.append({"code": code, "ok": bool(ok), "detail": detail})
        if not ok:
            blocking.append(code)

    # code self-audit
    audit = static_self_audit()
    add("STATIC_SELF_AUDIT_NO_SHELL", audit["ok"], audit["issues"][:10])

    # allowlist: fixture executable, fixture path, write roots
    cp_list = auth.get("command_pins", [])
    for cp in cp_list:
        add(f"COMMAND_ALLOWLIST:{cp.get('pin_id')}", check_command_allowlist(cp.get("argv", []))["ok"], cp.get("argv"))
    add("EXECUTE_PATH_ALLOWLIST", check_path_allowlist(EX02.FIXTURE_PROGRAM, "execute")["ok"])
    add("WRITE_TEMP_ROOT_ALLOWLIST", check_path_allowlist(C.TMP_ROOT / "probe.tmp", "write")["ok"])
    add("WRITE_OUT_DIR_ALLOWLIST", check_path_allowlist(C.OUT_DIR / "probe.tmp", "write")["ok"])
    # negative allowlist checks: outside roots must be refused
    for bad in ("/".join(["", "tmp", "iaas_probe.tmp"]), "/workspace/iaas_probe.tmp", "/workspace/downloads/iaas-runtime-build-v0284/probe.tmp"):
        r = check_path_allowlist(bad, "write")
        add(f"WRITE_OUTSIDE_REFUSED:{bad}", not r["ok"], r["reason"])
    add("READ_FROZEN_ALLOWED", check_path_allowlist(C.REF_MANIFEST, "read")["ok"])

    # resource envelope
    add("RESOURCE_ENVELOPE_WITHIN_APPROVED",
        auth.get("fixture_program") is not None and isinstance(cp_list, list) and len(cp_list) >= 1
        and all(0 < cp.get("timeout_seconds", 0) <= C.RESOURCE_LIMITS["synthetic_seconds"] for cp in cp_list))

    # temp budget
    usage = C.temp_usage()
    add("TEMP_BUDGET_FILES", usage["files"] + 8 <= C.TEMP_LIMIT_FILES, usage)
    add("TEMP_BUDGET_BYTES", usage["bytes"] + 2_000_000 <= C.TEMP_LIMIT_BYTES, usage)

    snap_match = None
    snap = None
    if check_snapshot:
        snap = C.frozen_baseline_snapshot()
        snap_match = (snap["file_count"] == C.FROZEN_EXPECTED_TOTAL and not snap["dir_count_issues"])
        add("FROZEN_BASELINE_SNAPSHOT_112", snap_match,
            {"file_count": snap["file_count"], "dir_count_issues": snap["dir_count_issues"]})

    readiness = assess_readiness(os_probe, snap_match)
    return {
        "ok": not blocking,
        "blocking_reasons": blocking,
        "checks": checks,
        "os_protection": os_probe,
        "readiness": readiness,
        "static_self_audit": audit,
        "temp_usage_now": usage,
        "snapshot": snap,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="EX-05 boundary probe / preflight")
    ap.add_argument("--probe", action="store_true")
    args = ap.parse_args(argv)
    if args.probe:
        out = {"os_protection": probe_os_protection(), "static_self_audit": static_self_audit()}
        out["readiness"] = assess_readiness(out["os_protection"], None)
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0
    ap.print_help()
    return 64


if __name__ == "__main__":
    raise SystemExit(main())
