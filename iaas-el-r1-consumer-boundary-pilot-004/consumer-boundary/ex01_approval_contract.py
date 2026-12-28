#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EX-01 — unified approval record contract (approval-record-v1.1) + strict validator.

Resolves the frozen-schema vs R1-guard interface conflict WITHOUT modifying
any frozen file:
  * existing independent-verification-result.schema.json #/$defs/approval_record
    is untouched (it rejects manifest_sha256 via additionalProperties=false);
  * this layer ships approval-record-v1.1.schema.json and this validator;
  * one approval JSON passes (a) this v1.1 validator, (b) the frozen R1
    execution_guard.py (subprocess, read-only) and (c) this layer's supervisor
    contract.

Plan permission and execution permission are strictly separated:
  * PLAN_ONLY actions never authorize execution;
  * only fixture_only=true approvals reach the synthetic supervisor;
  * fixture_only=false (real) approvals are ALWAYS rejected by this layer
    (no real independent executor / environment: TR-GATE-01..05 0/5).

Exit: 0 allowed (fixture exec or plan), 78 BLOCKED, 64 usage/input error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

sys.path.insert(0, str(Path(__file__).resolve().parent))
import iaas_exec_common as C  # noqa: E402

SCHEMA_PATH = C.OUT_DIR / "approval-record-v1.1.schema.json"
EXIT_ALLOWED = 0
EXIT_BLOCKED = 78
EXIT_USAGE = 64
AUTH_BOUNDARY = "STRUCTURAL_ONLY_NOT_CRYPTOGRAPHIC"


def _type_ok(value: Any, tname: str) -> bool:
    if tname == "object":
        return isinstance(value, dict)
    if tname == "array":
        return isinstance(value, list)
    if tname == "string":
        return isinstance(value, str)
    if tname == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if tname == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if tname == "boolean":
        return isinstance(value, bool)
    if tname == "null":
        return value is None
    return False


def _resolve_ref(ref: str, root: dict[str, Any]) -> dict[str, Any]:
    if not ref.startswith("#/"):
        raise ValueError(f"unsupported ref: {ref}")
    node: Any = root
    for token in ref[2:].split("/"):
        node = node[token.replace("~1", "/").replace("~0", "~")]
    return node


def validate_schema_subset(instance: Any, schema: dict[str, Any], root: dict[str, Any] | None = None,
                           path: str = "$") -> list[dict[str, Any]]:
    """Strict validator for the JSON-Schema subset used by approval-record-v1.1."""
    root = root or schema
    issues: list[dict[str, Any]] = []
    if "$ref" in schema:
        return validate_schema_subset(instance, _resolve_ref(schema["$ref"], root), root, path)
    if "type" in schema:
        types = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(_type_ok(instance, t) for t in types):
            issues.append({"path": path, "code": "SCHEMA_TYPE", "detail": f"expected {types}"})
            return issues
    if "const" in schema:
        if type(instance) is not type(schema["const"]) or instance != schema["const"]:
            issues.append({"path": path, "code": "SCHEMA_CONST", "detail": f"expected {schema['const']!r}"})
    if "enum" in schema:
        if not any(type(instance) is type(e) and instance == e for e in schema["enum"]):
            issues.append({"path": path, "code": "SCHEMA_ENUM", "detail": f"allowed {schema['enum']}"})
    if isinstance(instance, str):
        if "minLength" in schema and len(instance) < schema["minLength"]:
            issues.append({"path": path, "code": "SCHEMA_MIN_LENGTH", "detail": f"<{schema['minLength']}"})
        if "maxLength" in schema and len(instance) > schema["maxLength"]:
            issues.append({"path": path, "code": "SCHEMA_MAX_LENGTH", "detail": f">{schema['maxLength']}"})
        if "pattern" in schema and re.search(schema["pattern"], instance) is None:
            issues.append({"path": path, "code": "SCHEMA_PATTERN", "detail": f"pattern {schema['pattern']} not matched"})
    if isinstance(instance, int) and not isinstance(instance, bool):
        if "minimum" in schema and instance < schema["minimum"]:
            issues.append({"path": path, "code": "SCHEMA_MINIMUM", "detail": f"<{schema['minimum']}"})
        if "maximum" in schema and instance > schema["maximum"]:
            issues.append({"path": path, "code": "SCHEMA_MAXIMUM", "detail": f">{schema['maximum']}"})
    if isinstance(instance, list):
        if "minItems" in schema and len(instance) < schema["minItems"]:
            issues.append({"path": path, "code": "SCHEMA_MIN_ITEMS", "detail": f"<{schema['minItems']}"})
        if schema.get("uniqueItems") is True:
            seen: list[Any] = []
            for item in instance:
                key = json.dumps(item, sort_keys=True, ensure_ascii=False)
                if key in seen:
                    issues.append({"path": path, "code": "SCHEMA_UNIQUE_ITEMS", "detail": "duplicate item"})
                    break
                seen.append(key)
        if "items" in schema:
            for idx, item in enumerate(instance):
                issues.extend(validate_schema_subset(item, schema["items"], root, f"{path}[{idx}]"))
    if isinstance(instance, dict):
        for req in schema.get("required", []):
            if req not in instance:
                issues.append({"path": path, "code": "SCHEMA_REQUIRED", "detail": f"missing {req}"})
        props = schema.get("properties", {})
        for key, value in instance.items():
            if key in props:
                issues.extend(validate_schema_subset(value, props[key], root, f"{path}.{key}"))
            elif schema.get("additionalProperties") is False:
                issues.append({"path": path, "code": "SCHEMA_ADDITIONAL_PROPERTY", "detail": f"unexpected {key}"})
    return issues


def load_schema() -> dict[str, Any]:
    schema, err, _sha, _bytes = C.load_json_strict(SCHEMA_PATH)
    if err or not isinstance(schema, dict):
        raise RuntimeError(f"APPROVAL_SCHEMA_UNREADABLE:{err}")
    return schema


def _action_classes(schema: dict[str, Any]) -> dict[str, set[str]]:
    raw = schema.get("x-action-classes", {})
    return {k: set(v) for k, v in raw.items()}


def evaluate_approval(
    approval_path: str | None,
    *,
    now_utc: datetime | None = None,
    fixture_eval: bool = True,
    request_action: str | None = None,
    request_candidate_ids: list[str] | None = None,
    expected_pins: dict[str, str] | None = None,
    preloaded_obj: dict[str, Any] | None = None,
    preloaded_sha256: str | None = None,
    preloaded_bytes: int | None = None,
) -> dict[str, Any]:
    """TRUST-CLOSURE (REMED-F02): `preloaded_*` lets a caller pass the approval object parsed from
    ONE verified read (bytes -> sha -> object) instead of re-reading the file a second time.
    Existing path-only callers behave exactly as before."""
    schema = load_schema()
    classes = _action_classes(schema)
    blocking: list[str] = []
    checks: list[dict[str, Any]] = []

    def check(code: str, ok: bool, detail: Any = None, block_code: str | None = None) -> None:
        checks.append({"code": code, "ok": bool(ok), "detail": detail})
        if not ok:
            blocking.append(block_code or code)

    report: dict[str, Any] = {
        "tool": "ex01_approval_contract.py",
        "contract": "approval-record-v1.1",
        "contract_required_16": list(schema.get("x-contract-required-16", [])),
        "r1_guard_compat_required": list(schema.get("x-r1-guard-compat-required", [])),
        "schema_valid": False,
        "schema_issues": [],
        "approval_authenticity": AUTH_BOUNDARY,
        "synthetic_approval_proves_real_authenticity": False,
        "fixture_evaluation_time": fixture_eval,
        "plan_allowed": False,
        "execution_allowed_by_approval": False,
        "execution_permitted_by_layer": False,
        "decision": "BLOCKED",
        "exit_code": EXIT_BLOCKED,
        "approval": {"provided": False},
        "checks": checks,
        "blocking_reasons": blocking,
    }

    now_dt = now_utc or C.utc_now()
    report["evaluation_now_utc"] = C.iso_utc(now_dt)

    if preloaded_obj is not None:
        approval, err, sha, nbytes = preloaded_obj, None, preloaded_sha256, preloaded_bytes
    else:
        approval, err, sha, nbytes = C.load_json_strict(approval_path or "")
    if err or not isinstance(approval, dict):
        blocking.append(f"APPROVAL_{err or 'NOT_OBJECT'}")
        report["approval"] = {"provided": False, "error": err}
        report["blocking_reasons"] = list(dict.fromkeys(blocking))
        return report

    report["approval"] = {
        "provided": True,
        "path": str(Path(approval_path).resolve()),
        "sha256": sha,
        "bytes": nbytes,
        "record_type": approval.get("record_type"),
        "approval_unit_id": approval.get("approval_unit_id"),
        "approval_record_id": approval.get("approval_record_id"),
        "execution_id": approval.get("execution_id"),
        "approval_status": approval.get("approval_status"),
        "approved_by": approval.get("approved_by"),
        "fixture_only": approval.get("fixture_only"),
        "authorized_actions": approval.get("authorized_actions"),
    }

    # --- 1. schema v1.1 structural validation ---
    schema_issues = validate_schema_subset(approval, schema)
    report["schema_issues"] = schema_issues
    report["schema_valid"] = not schema_issues
    check("SCHEMA_V1_1_VALID", not schema_issues, [f"{i['path']}:{i['code']}" for i in schema_issues[:20]],
          "APPROVAL_SCHEMA_V1_1_INVALID")

    # --- 2. semantics beyond JSON Schema ---
    fixture_only = approval.get("fixture_only")
    status = approval.get("approval_status")
    check("APPROVAL_STATUS_APPROVED", status == "APPROVED", status,
          f"APPROVAL_NOT_APPROVED:{status}")

    approved_dt = C.parse_iso_with_offset(approval.get("approved_at_kst"))
    expires_dt = C.parse_iso_with_offset(approval.get("expires_at_kst"))
    if approved_dt is None:
        check("APPROVED_AT_VALID", False, approval.get("approved_at_kst"), "APPROVAL_APPROVED_AT_INVALID")
    else:
        check("APPROVED_AT_NOT_FUTURE", approved_dt <= now_dt, None, "APPROVAL_APPROVED_AT_IN_FUTURE")
    if expires_dt is None:
        check("EXPIRES_AT_VALID", False, approval.get("expires_at_kst"), "APPROVAL_EXPIRY_INVALID")
    else:
        check("NOT_EXPIRED", expires_dt > now_dt, C.iso_utc(expires_dt), "APPROVAL_EXPIRED")
        if approved_dt is not None:
            check("WINDOW_ORDER", expires_dt > approved_dt, None, "APPROVAL_WINDOW_INVERTED")

    actions = approval.get("authorized_actions") if isinstance(approval.get("authorized_actions"), list) else []
    prohibited = approval.get("prohibited_actions") if isinstance(approval.get("prohibited_actions"), list) else []
    overlap = sorted(set(actions) & set(prohibited))
    check("PROHIBITED_WINS_NO_CONFLICT", not overlap, overlap, "APPROVAL_ACTION_CONFLICT_PROHIBITED_WINS")
    check("ACTIONS_KNOWN_VOCABULARY", all(a in C.APPROVAL_ACTIONS_KNOWN for a in actions), list(actions),
          "APPROVAL_ACTION_UNKNOWN")

    candidates = approval.get("authorized_candidates") if isinstance(approval.get("authorized_candidates"), list) else []
    cand_ids: list[str] = []
    for entry in candidates:
        if isinstance(entry, dict) and isinstance(entry.get("candidate_id"), str):
            cand_ids.append(entry["candidate_id"])
    check("CANDIDATES_UNIQUE", len(cand_ids) == len(set(cand_ids)) and bool(cand_ids), cand_ids,
          "APPROVAL_CANDIDATE_DUPLICATE_OR_MISSING")

    rl = approval.get("resource_limits") if isinstance(approval.get("resource_limits"), dict) else {}
    check("RESOURCE_LIMITS_WITHIN_LAYER_ENVELOPE", all(
        isinstance(rl.get(k), int) and rl.get(k) <= v and rl.get(k) >= 0
        for k, v in C.RESOURCE_LIMITS.items() if k in ("synthetic_seconds", "job_seconds", "memory_bytes",
                                                       "processes", "temp_files_limit", "temp_bytes_limit")
    ) and rl.get("automatic_retries") == 0 and rl.get("additional_charge_microusd") == 0,
          rl, "APPROVAL_RESOURCE_LIMITS_EXCEED_ENVELOPE")

    # --- 3. pin binding (against measured/external values when given) ---
    for key, expected_val in (expected_pins or {}).items():
        actual = approval.get(key)
        check(f"PIN_{key.upper()}", actual == expected_val, {"expected": expected_val, "actual": actual},
              f"APPROVAL_{key.upper()}_MISMATCH")

    # --- 4. plan vs execution permission separation ---
    structural_ok = not blocking
    plan_actions = classes.get("PLAN_ONLY", set())
    fixture_exec_actions = classes.get("FIXTURE_EXECUTION", set())
    real_exec_actions = classes.get("REAL_EXECUTION", set())

    plan_allowed = structural_ok and bool(set(actions) & plan_actions)
    exec_by_approval = bool(structural_ok and (set(actions) & (fixture_exec_actions | real_exec_actions))
                            and (set(actions) - plan_actions - set(prohibited)))
    # real execution can never be permitted by this layer
    layer_exec = False
    if fixture_only is True:
        if structural_ok and (set(actions) & fixture_exec_actions) and "FIXTURE_SYNTHETIC_EXECUTION" not in prohibited:
            layer_exec = True
    elif fixture_only is False:
        # real (non-synthetic) approvals are ALWAYS rejected by this layer
        blocking.append("NON_FIXTURE_APPROVAL_ALWAYS_REJECTED_IN_FIXTURE_LAYER")
    else:
        blocking.append("APPROVAL_FIXTURE_ONLY_INVALID")

    if request_action is not None:
        if request_action in prohibited:
            check("REQUESTED_ACTION_NOT_PROHIBITED", False, request_action, "REQUESTED_ACTION_PROHIBITED")
        elif request_action not in actions:
            check("REQUESTED_ACTION_AUTHORIZED", False, request_action, "REQUESTED_ACTION_NOT_AUTHORIZED")
        else:
            check("REQUESTED_ACTION_AUTHORIZED", True, request_action)
        if request_action in plan_actions and set(actions) & (fixture_exec_actions | real_exec_actions) == set():
            # plan-only approval: allowed to plan, never to execute
            pass
        if request_action in (fixture_exec_actions | real_exec_actions):
            if not (set(actions) & (fixture_exec_actions | real_exec_actions)):
                blocking.append("EXECUTION_NOT_AUTHORIZED_PLAN_ONLY")
            if request_action in real_exec_actions:
                blocking.append("REAL_EXECUTION_DISABLED_NO_INDEPENDENT_EXECUTOR")
            if request_action in fixture_exec_actions and fixture_only is not True:
                blocking.append("FIXTURE_EXECUTION_REQUIRES_FIXTURE_ONLY_TRUE")
        if request_action in real_exec_actions:
            layer_exec = False

    if request_candidate_ids is not None:
        missing = [cid for cid in request_candidate_ids if cid not in cand_ids]
        check("REQUESTED_CANDIDATES_AUTHORIZED", not missing, missing, "REQUESTED_CANDIDATE_NOT_AUTHORIZED")

    # credential unused / wrong scope for fixture mode
    if fixture_eval is False and fixture_only is True:
        blocking.append("FIXTURE_ONLY_APPROVAL_IN_REAL_MODE")

    final_blocking = list(dict.fromkeys(blocking))
    report["blocking_reasons"] = final_blocking
    allowed = not final_blocking
    report["plan_allowed"] = bool(allowed and plan_allowed)
    report["execution_allowed_by_approval"] = bool(allowed and exec_by_approval)
    report["execution_permitted_by_layer"] = bool(allowed and layer_exec and request_action in fixture_exec_actions)
    if allowed and request_action is None:
        report["decision"] = "ALLOW_PLAN_ONLY"
        report["exit_code"] = EXIT_ALLOWED
    elif allowed and request_action in plan_actions:
        report["decision"] = "ALLOW_PLAN_ONLY"
        report["exit_code"] = EXIT_ALLOWED
    elif allowed and report["execution_permitted_by_layer"]:
        report["decision"] = "ALLOW_FIXTURE_SYNTHETIC_EXECUTION"
        report["exit_code"] = EXIT_ALLOWED
    else:
        report["decision"] = "BLOCKED"
        report["exit_code"] = EXIT_BLOCKED
        if allowed:
            report["blocking_reasons"] = ["REQUESTED_ACTION_NOT_PERMITTED_BY_LAYER"]
    return report


def run_r1_guard_compat(approval_path: str, request_path: str, now_kst: str | None = None) -> dict[str, Any]:
    """Runs the frozen Track C-R1 execution_guard.py read-only in fixture-only mode."""
    guard = C.REF_TRACK_C_R1 / "execution_guard.py"
    argv = [str(guard), "--approval", str(approval_path), "--request", str(request_path),
            "--manifest", str(C.REF_MANIFEST), "--root", str(C.DOWNLOADS), "--fixture-only"]
    if now_kst:
        argv += ["--now-kst", now_kst]
    res = C.run_tool(argv, timeout=60)
    parsed = None
    try:
        parsed = json.loads(res["stdout"])
    except Exception:
        parsed = None
    return {
        "tool": "frozen Track C-R1 execution_guard.py (read-only subprocess)",
        "returncode": res["returncode"],
        "stdout_sha256": res["stdout_sha256"],
        "stderr": res["stderr"][:500],
        "guard_decision": parsed.get("guard_decision") if isinstance(parsed, dict) else None,
        "exit_code": parsed.get("exit_code") if isinstance(parsed, dict) else None,
        "blocking_reasons": parsed.get("blocking_reasons") if isinstance(parsed, dict) else None,
        "candidate_checks": parsed.get("candidate_checks") if isinstance(parsed, dict) else None,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="EX-01 approval-record-v1.1 strict validator")
    ap.add_argument("--approval", required=True)
    ap.add_argument("--request-action", default=None)
    ap.add_argument("--request-candidate", action="append", default=None)
    ap.add_argument("--fixture-eval-now", default=None, help="ISO time override for fixture evaluation only")
    ap.add_argument("--real-mode", action="store_true")
    args = ap.parse_args(argv)

    now_dt = C.utc_now()
    if args.fixture_eval_now:
        parsed = C.parse_iso_with_offset(args.fixture_eval_now)
        if parsed is None:
            sys.stderr.write("invalid --fixture-eval-now\n")
            return EXIT_USAGE
        now_dt = parsed
    report = evaluate_approval(
        args.approval,
        now_utc=now_dt,
        fixture_eval=not args.real_mode,
        request_action=args.request_action,
        request_candidate_ids=args.request_candidate,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return int(report["exit_code"])


if __name__ == "__main__":
    raise SystemExit(main())
