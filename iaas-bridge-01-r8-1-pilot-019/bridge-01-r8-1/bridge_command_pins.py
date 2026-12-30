#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""REB-R1-E / REB1-N07 — candidate-level full command pin contract.

Binds, per candidate, the COMPLETE execution command to the approved pin:
  * Python: binary real path, exact version, isolated flags (-I -B -S)
  * script: exact path, sha256, bytes
  * argv: the FULL argv list must equal the approved argv exactly (no extra/missing args)
  * result slots: dedicated slot paths inside the approved output/temp boundary
  * work directory: exact approved candidate boundary
  * environment: the exact minimal approved environment map (no extra keys)
  * resource limits: cpu / memory / timeout / output caps / write policy (BOUNDED_FILE_WRITE cap)
The canonical digest of this pin (canonical_pin_digest) can be stored in the
approval record candidate entry (command_pin_sha256) and is cross-checked by
bridge_approval.evaluate_real_approval (CANDIDATE_COMMAND_PIN_MATCH).
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

PIN_SCHEMA = "reb.candidate-command-pin.1"
ISOLATED_FLAGS = ["-I", "-B", "-S"]
DEFAULT_ENV_KEYS = ("LC_ALL", "LANG", "TZ", "PYTHONDONTWRITEBYTECODE", "PYTHONNOUSERSITE", "HOME", "TMPDIR")


def _sha256_file(path: str | os.PathLike[str]) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _is_sha256(v: Any) -> bool:
    return isinstance(v, str) and len(v) == 64 and all(c in "0123456789abcdef" for c in v)


def default_child_env(work_dir: str) -> dict[str, str]:
    return {
        "LC_ALL": "C.UTF-8", "LANG": "C.UTF-8", "TZ": "UTC",
        "PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1",
        "HOME": str(work_dir), "TMPDIR": str(work_dir),
    }


def canonical_pin_digest(pin: dict[str, Any]) -> str:
    body = {k: v for k, v in pin.items() if k not in ("pin_digest",)}
    return hashlib.sha256(json.dumps(body, ensure_ascii=False, sort_keys=True,
                                      separators=(",", ":")).encode("utf-8")).hexdigest()


def build_candidate_command_pin(*, candidate_id: str, candidate_version: str,
                                script_path: str, work_dir: str, result_slot_path: str,
                                python_path: str | None = None, python_version: str | None = None,
                                child_args: list[str] | None = None,
                                cpu_limit_s: int = 10, mem_limit_bytes: int = 512 * 1024 * 1024,
                                timeout_seconds: float = 10.0,
                                max_stdout_bytes: int = 65536, max_stderr_bytes: int = 65536,
                                write_policy: dict[str, Any] | None = None) -> dict[str, Any]:
    py = os.path.realpath(python_path or sys.executable)
    ver = python_version or platform.python_version()
    script_abs = os.path.normpath(os.path.abspath(script_path))
    sp = Path(script_abs)
    if not sp.is_file() or sp.is_symlink():
        raise FileNotFoundError(f"PIN_SCRIPT_NOT_REGULAR_FILE:{script_abs}")
    wd = os.path.normpath(os.path.abspath(work_dir))
    slot = os.path.normpath(os.path.abspath(result_slot_path))
    args = list(child_args) if child_args is not None else ["--mode", "emit_result", "--file", slot]
    argv = [py] + list(ISOLATED_FLAGS) + [script_abs] + args
    pin: dict[str, Any] = {
        "schema": PIN_SCHEMA,
        "pin_id": f"CMD-PIN-{candidate_id}",
        "candidate_id": candidate_id,
        "candidate_version": candidate_version,
        "python": {"path": py, "version": ver, "isolated_flags": list(ISOLATED_FLAGS)},
        "script": {"path": script_abs, "sha256": _sha256_file(sp), "bytes": sp.stat().st_size},
        "argv": argv,
        "result_slots": {"result": slot},
        "work_dir": wd,
        "env": default_child_env(wd),
        "resource_limits": {
            "cpu_limit_s": int(cpu_limit_s), "mem_limit_bytes": int(mem_limit_bytes),
            "timeout_seconds": float(timeout_seconds),
            "max_stdout_bytes": int(max_stdout_bytes), "max_stderr_bytes": int(max_stderr_bytes),
        },
        "write_policy": dict(write_policy or {"mode": "BOUNDED_FILE_WRITE", "max_file_bytes": 65536}),
    }
    pin["pin_digest"] = canonical_pin_digest(pin)
    return pin


def validate_pin_structure(pin: Any) -> list[str]:
    issues: list[str] = []
    if not isinstance(pin, dict):
        return ["PIN_NOT_OBJECT"]
    for key in ("candidate_id", "candidate_version", "python", "script", "argv",
                "result_slots", "work_dir", "env", "resource_limits", "write_policy"):
        if key not in pin:
            issues.append(f"PIN_MISSING_FIELD:{key}")
    if issues:
        return issues
    for key in ("candidate_id", "candidate_version"):
        if not isinstance(pin.get(key), str) or not pin.get(key).strip():
            issues.append(f"PIN_FIELD_INVALID:{key}")
    py = pin.get("python")
    if not isinstance(py, dict) or not all(isinstance(py.get(k), str) and py.get(k) for k in ("path", "version")) \
            or py.get("isolated_flags") != ISOLATED_FLAGS:
        issues.append("PIN_PYTHON_BLOCK_INVALID")
    sc = pin.get("script")
    if not isinstance(sc, dict) or not isinstance(sc.get("path"), str) or not _is_sha256(sc.get("sha256")) \
            or type(sc.get("bytes")) is not int:
        issues.append("PIN_SCRIPT_BLOCK_INVALID")
    argv = pin.get("argv")
    if not isinstance(argv, list) or len(argv) < 5 or any(not isinstance(a, str) for a in argv):
        issues.append("PIN_ARGV_INVALID")
    elif isinstance(py, dict) and isinstance(sc, dict):
        if argv[0] != py.get("path") or argv[1:4] != ISOLATED_FLAGS or argv[4] != sc.get("path"):
            issues.append("PIN_ARGV_HEAD_INCONSISTENT_WITH_PYTHON_OR_SCRIPT")
    slots = pin.get("result_slots")
    if not isinstance(slots, dict) or not slots or any(not isinstance(v, str) or not os.path.isabs(v)
                                                        for v in slots.values()):
        issues.append("PIN_RESULT_SLOTS_INVALID")
    if not isinstance(pin.get("work_dir"), str) or not os.path.isabs(pin.get("work_dir", "")):
        issues.append("PIN_WORK_DIR_INVALID")
    env = pin.get("env")
    if not isinstance(env, dict) or any(not isinstance(k, str) or not isinstance(v, str) for k, v in env.items()):
        issues.append("PIN_ENV_INVALID")
    else:
        allowed = set(DEFAULT_ENV_KEYS)
        if set(env.keys()) - allowed:
            issues.append(f"PIN_ENV_KEYS_OUTSIDE_ALLOWED:{sorted(set(env.keys()) - allowed)}")
    rl = pin.get("resource_limits")
    if not isinstance(rl, dict):
        issues.append("PIN_RESOURCE_LIMITS_INVALID")
    else:
        for k in ("cpu_limit_s", "mem_limit_bytes", "timeout_seconds", "max_stdout_bytes", "max_stderr_bytes"):
            if k not in rl:
                issues.append(f"PIN_RESOURCE_LIMIT_MISSING:{k}")
        if not isinstance(rl.get("cpu_limit_s"), int) or rl.get("cpu_limit_s", 0) <= 0:
            issues.append("PIN_CPU_LIMIT_INVALID")
        if not isinstance(rl.get("mem_limit_bytes"), int) or rl.get("mem_limit_bytes", 0) <= 0:
            issues.append("PIN_MEM_LIMIT_INVALID")
    wp = pin.get("write_policy")
    if not isinstance(wp, dict) or wp.get("mode") not in ("NO_FILE_WRITE", "BOUNDED_FILE_WRITE"):
        issues.append("PIN_WRITE_POLICY_INVALID")
    elif wp.get("mode") == "BOUNDED_FILE_WRITE":
        if type(wp.get("max_file_bytes")) is not int or wp.get("max_file_bytes", 0) <= 0:
            issues.append("PIN_WRITE_POLICY_CAP_INVALID")
    if pin.get("pin_digest") != canonical_pin_digest(pin):
        issues.append("PIN_DIGEST_MISMATCH_VS_CONTENT")
    return issues


def validate_runtime_against_pin(pin: dict[str, Any], *, boundary: Any,
                                 observed_argv: list[str], observed_python_path: str,
                                 observed_python_version: str, observed_script_path: str,
                                 observed_script_sha256: str, observed_work_dir: str,
                                 observed_env: dict[str, str], observed_cpu_limit_s: int,
                                 observed_mem_limit_bytes: int, observed_timeout_seconds: float,
                                 observed_max_stdout_bytes: int, observed_max_stderr_bytes: int,
                                 observed_write_policy: dict[str, Any]) -> dict[str, Any]:
    """Exact match of the observed command/runtime against the approved candidate pin."""
    checks: dict[str, Any] = {}
    mismatches: list[str] = []

    def cmp(name: str, actual: Any, expected: Any) -> None:
        ok = (actual == expected)
        checks[name] = {"ok": ok, "actual": actual, "expected": expected}
        if not ok:
            mismatches.append(name)

    struct_issues = validate_pin_structure(pin)
    checks["pin_structure_valid"] = {"ok": not struct_issues, "issues": struct_issues}
    if struct_issues:
        mismatches.append("PIN_STRUCTURE_INVALID")
        return {"ok": False, "mismatches": mismatches, "checks": checks,
                "pin_digest": pin.get("pin_digest") if isinstance(pin, dict) else None}

    cmp("argv_full_match", list(observed_argv), list(pin["argv"]))
    cmp("python_path_match", os.path.realpath(observed_python_path), pin["python"]["path"])
    cmp("python_version_match", observed_python_version, pin["python"]["version"])
    cmp("isolated_flags_match", list(observed_argv[1:4]), list(pin["python"]["isolated_flags"]))
    cmp("script_path_match", os.path.normpath(observed_script_path), pin["script"]["path"])
    cmp("script_sha256_match", observed_script_sha256, pin["script"]["sha256"])
    try:
        script_bytes = os.path.getsize(pin["script"]["path"])
    except OSError:
        script_bytes = None
    cmp("script_bytes_match", script_bytes, pin["script"]["bytes"])
    cmp("work_dir_match", os.path.normpath(observed_work_dir), pin["work_dir"])
    cmp("env_exact_match", dict(observed_env), dict(pin["env"]))
    rl = pin["resource_limits"]
    cmp("cpu_limit_match", int(observed_cpu_limit_s), int(rl["cpu_limit_s"]))
    cmp("mem_limit_match", int(observed_mem_limit_bytes), int(rl["mem_limit_bytes"]))
    cmp("timeout_seconds_match", float(observed_timeout_seconds), float(rl["timeout_seconds"]))
    cmp("max_stdout_bytes_match", int(observed_max_stdout_bytes), int(rl["max_stdout_bytes"]))
    cmp("max_stderr_bytes_match", int(observed_max_stderr_bytes), int(rl["max_stderr_bytes"]))
    cmp("write_policy_match", dict(observed_write_policy), dict(pin["write_policy"]))

    # boundary containment checks
    b_checks: dict[str, Any] = {}
    ok_script, why_script = boundary.script_allowed(pin["script"]["path"])
    b_checks["script_allowed"] = {"ok": bool(ok_script), "reason": why_script}
    ok_work, why_work = boundary.write_path_allowed(os.path.join(pin["work_dir"], "child_probe.tmp"))
    b_checks["work_dir_inside_approved_temp_root"] = {"ok": bool(ok_work), "reason": why_work}
    slot_checks = {}
    for k, slot in pin["result_slots"].items():
        ok_slot, why_slot = boundary.write_path_allowed(slot)
        slot_checks[k] = {"ok": bool(ok_slot), "reason": why_slot, "slot": slot}
    b_checks["result_slots_inside_approved_roots"] = slot_checks
    checks["boundary"] = b_checks
    if not ok_script:
        mismatches.append("SCRIPT_OUTSIDE_APPROVED_ROOTS")
    if not ok_work:
        mismatches.append("WORK_DIR_OUTSIDE_APPROVED_TEMP_ROOT")
    for k, v in slot_checks.items():
        if not v["ok"]:
            mismatches.append(f"RESULT_SLOT_OUTSIDE_APPROVED_ROOTS:{k}")

    return {"ok": not mismatches, "mismatches": mismatches, "checks": checks,
            "pin_digest": pin.get("pin_digest"),
            "candidate_id": pin.get("candidate_id")}


def single_trust_anchor_check(*, approval_command_pin_sha256: Any, request_command_pin_sha256: Any,
                              pin_obj: Any, candidate_id: Any, candidate_version: Any,
                              ledger_command_pin_sha256: Any = None,
                              gate_command_pin_sha256: Any = None) -> dict[str, Any]:
    """REB2-N04 — ONE trust anchor from approval through request, ledger, gate and runtime.

    Every source must agree with the approval-pinned digest AND with the canonical digest
    recomputed from the full command pin object that the supervisor will actually enforce:

        approval.authorized_command_pins[candidate_id]
          = request.command_pin_sha256
          = canonical_pin_digest(pin_obj)
          = ledger.executions.command_pin_sha256 (when recorded)
          = gate.approval_command_pin_sha256 (when supplied)
          = pin_obj.pin_digest
    """
    issues: list[str] = []
    checks: dict[str, Any] = {}

    def cmp(name: str, actual: Any, expected: Any) -> None:
        ok = (actual == expected and _is_sha256(actual))
        checks[name] = {"ok": bool(ok), "actual": actual, "expected": expected}
        if not ok:
            issues.append(name)

    recomputed = canonical_pin_digest(pin_obj) if isinstance(pin_obj, dict) else None
    checks["pin_obj_digest_recomputed"] = {"ok": _is_sha256(recomputed), "recomputed": recomputed}
    if not _is_sha256(recomputed):
        issues.append("PIN_OBJECT_INVALID")
    if isinstance(pin_obj, dict) and pin_obj.get("pin_digest") != recomputed:
        issues.append("PIN_OBJECT_DIGEST_FIELD_MISMATCH")
    cmp("approval_pin_vs_request_pin", approval_command_pin_sha256, request_command_pin_sha256)
    cmp("approval_pin_vs_pin_digest", approval_command_pin_sha256, recomputed)
    if ledger_command_pin_sha256 is not None:
        cmp("approval_pin_vs_ledger_pin", approval_command_pin_sha256, ledger_command_pin_sha256)
    if gate_command_pin_sha256 is not None:
        cmp("approval_pin_vs_gate_pin", approval_command_pin_sha256, gate_command_pin_sha256)
    if isinstance(pin_obj, dict):
        cand_ok = (pin_obj.get("candidate_id") == candidate_id
                   and pin_obj.get("candidate_version") == candidate_version)
        checks["pin_candidate_binding"] = {"ok": bool(cand_ok), "pin_candidate_id": pin_obj.get("candidate_id"),
                                           "pin_candidate_version": pin_obj.get("candidate_version"),
                                           "expected_candidate_id": candidate_id,
                                           "expected_candidate_version": candidate_version}
        if not cand_ok:
            issues.append("PIN_CANDIDATE_BINDING_MISMATCH")
    return {"ok": not issues, "issues": issues, "checks": checks,
            "anchor_pin_sha256": approval_command_pin_sha256 if _is_sha256(approval_command_pin_sha256) else None}
