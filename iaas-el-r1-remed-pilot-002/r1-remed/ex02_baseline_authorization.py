#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EX-02 (R1) — immutable frozen baseline vs. separate execution-authorization link.

R1: same contract as v1.0.0; fixture program/scenario list points to the R1
layer (fixture_only=true synthetic approvals only).  Frozen pins are
never modified (approved_execution_ids stays []).

The frozen Track C-R1 track-c-r1-baseline-pins.json is NEVER modified; its
approved_execution_ids stays [].  A separate execution-authorization link
record binds: approval record SHA-256, baseline pins file SHA-256, manifest /
expected-test-ids SHA-256, additional registry SHA-256, execution id,
candidate pins, the synthetic fixture program pin and fixed command pins.

If an execution-time derived pin file is needed it is created ONLY in the
approved temp space, differs from the original in the allowed field
approved_execution_ids only, and records its causal authorization hash.
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import iaas_exec_common as C  # noqa: E402
import ex01_approval_contract as EX01  # noqa: E402

AUTH_SCHEMA_PATH = C.OUT_DIR / "execution-authorization-v1.schema.json"
FIXTURE_PROGRAM = C.OUT_DIR / "fixture_synthetic_child.py"
FIXTURE_SCENARIOS = (
    "normal",
    "normal_slow",
    "exit1",
    "badjson",
    "timeout",
    "sigkill",
    "partial",
    "sleep_short",
    "write_violation",
    "failing_check",
    "missing_id",
    "duplicate_id",
    "extra_unregistered",
)
DERIVED_ALLOWED_FIELDS = ["approved_execution_ids"]

FIXTURE_CANDIDATE = {
    "candidate_id": "fixture_candidate_alpha",
    "frozen_candidate_id": "fixture_frozen_alpha",
    "version": "0.0.0-fixture",
    "role": "SYNTHETIC_FIXTURE_TARGET",
}


def verify_frozen_references() -> dict[str, Any]:
    """Read-only re-measurement of the frozen reference pins used by this layer."""
    checks: list[dict[str, Any]] = []
    references = [
        ("manifest", C.REF_MANIFEST, C.REF_MANIFEST_SHA256, C.REF_MANIFEST_BYTES),
        ("expected_test_ids", C.REF_EXPECTED_IDS, C.REF_EXPECTED_IDS_SHA256, C.REF_EXPECTED_IDS_BYTES),
        ("baseline_pins", C.REF_BASELINE_PINS, C.REF_BASELINE_PINS_SHA256, None),
        ("empty_additional_registry", C.REF_EMPTY_ADDITIONAL, C.REF_EMPTY_ADDITIONAL_SHA256, None),
    ]
    for name, path, expected_sha, expected_bytes in references:
        actual_sha = C.sha256_file(path) if path.is_file() else None
        actual_bytes = path.stat().st_size if path.is_file() else None
        ok = actual_sha == expected_sha and (expected_bytes is None or actual_bytes == expected_bytes)
        checks.append({"check": f"REF_{name.upper()}_PIN", "ok": ok,
                       "expected_sha256": expected_sha, "actual_sha256": actual_sha,
                       "expected_bytes": expected_bytes, "actual_bytes": actual_bytes})

    pins = C.load_baseline_pins()
    pins_ok_empty = pins.get("approved_execution_ids") == []
    checks.append({"check": "BASELINE_PINS_APPROVED_EXECUTION_IDS_EMPTY", "ok": pins_ok_empty,
                   "actual": pins.get("approved_execution_ids")})

    manifest = C.load_manifest()
    manifest_by_id = {c["id"]: c for c in manifest.get("candidates", [])}
    for fc in pins.get("frozen_candidates", []):
        cid = fc["candidate_id"]
        measured = C.measure_candidate_aggregate(fc["relative_root"])
        mc = manifest_by_id.get(cid, {})
        ok = (measured["aggregate_sha256"] == fc["aggregate_sha256"]
              and measured["file_count"] == fc["file_count"]
              and measured["total_bytes"] == fc["total_bytes"]
              and mc.get("aggregate_sha256") == fc["aggregate_sha256"]
              and mc.get("file_count") == fc["file_count"]
              and mc.get("total_bytes") == fc["total_bytes"])
        checks.append({"check": f"CANDIDATE_AGGREGATE_{cid}", "ok": ok, "measured": measured,
                       "pin": {k: fc.get(k) for k in ("aggregate_sha256", "file_count", "total_bytes")}})

    expected = C.load_expected_ids()
    checks.append({
        "check": "EXPECTED_IDS_TOTAL_663",
        "ok": expected.get("totals", {}).get("expected_ids") == 663
              and len(expected.get("candidates", [])) == 4,
        "actual": expected.get("totals"),
    })

    # baseline pins reference consistency with measured manifest/expected
    checks.append({
        "check": "PINS_REFERENCE_CONSISTENCY",
        "ok": pins.get("manifest", {}).get("sha256") == C.REF_MANIFEST_SHA256
              and pins.get("expected_test_ids", {}).get("sha256") == C.REF_EXPECTED_IDS_SHA256,
        "manifest_pin": pins.get("manifest", {}).get("sha256"),
        "expected_pin": pins.get("expected_test_ids", {}).get("sha256"),
    })
    failures = [c["check"] for c in checks if not c["ok"]]
    return {"ok": not failures, "failure_count": len(failures), "failures": failures, "checks": checks}


def fixture_program_pin() -> dict[str, Any]:
    if not FIXTURE_PROGRAM.is_file():
        raise RuntimeError(f"FIXTURE_PROGRAM_MISSING:{FIXTURE_PROGRAM}")
    return {
        "path": str(FIXTURE_PROGRAM),
        "sha256": C.sha256_file(FIXTURE_PROGRAM),
        "bytes": FIXTURE_PROGRAM.stat().st_size,
        "executable_allowlist": [C.PYTHON_EXECUTABLE],
        "argv_prefix": [C.PYTHON_EXECUTABLE, "-I", "-B", "-S", str(FIXTURE_PROGRAM)],
    }


def fixture_candidate_pin() -> dict[str, Any]:
    return {
        "candidate_id": FIXTURE_CANDIDATE["candidate_id"],
        "frozen_candidate_id": FIXTURE_CANDIDATE["frozen_candidate_id"],
        "version": FIXTURE_CANDIDATE["version"],
        "aggregate_sha256": fixture_program_pin()["sha256"],
        "role": FIXTURE_CANDIDATE["role"],
    }


def make_fixture_approval(
    *,
    approval_record_id: str,
    execution_id: str,
    actions: list[str],
    fixture_only: bool = True,
    now_dt: datetime | None = None,
    ttl_minutes: int = 60,
    candidates: list[dict[str, Any]] | None = None,
    additional_registry_sha256: str = C.REF_EMPTY_ADDITIONAL_SHA256,
    approval_unit_id: str = "IAAS-EXECUTION-LAYER-INTEGRATED-R1-FIXTURE",
    approval_reference: str = "#175424 IAAS-EXECUTION-LAYER-INTEGRATED-R1 synthetic fixture approval (NOT a real execution approval)",
) -> tuple[dict[str, Any], datetime]:
    now_dt = now_dt or C.utc_now()
    approved_at = now_dt.astimezone(C.KST).isoformat(timespec="seconds")
    expires_at = (now_dt + timedelta(minutes=ttl_minutes)).astimezone(C.KST).isoformat(timespec="seconds")
    if candidates is None:
        candidates = [{
            "candidate_id": FIXTURE_CANDIDATE["candidate_id"],
            "version": FIXTURE_CANDIDATE["version"],
            "aggregate_sha256": fixture_program_pin()["sha256"],
        }]
    approval = {
        "record_type": "IAAS_APPROVAL_RECORD",
        "approval_unit_id": approval_unit_id,
        "approval_record_id": approval_record_id,
        "execution_id": execution_id,
        "approval_status": "APPROVED",
        "approved_by": "HK",
        "approval_channel": "FIXTURE_ONLY_SYNTHETIC_TEST_HARNESS",
        "approval_reference": approval_reference,
        "approved_at_kst": approved_at,
        "expires_at_kst": expires_at,
        "manifest_sha256": C.REF_MANIFEST_SHA256,
        "baseline_pins_sha256": C.REF_BASELINE_PINS_SHA256,
        "expected_ids_sha256": C.REF_EXPECTED_IDS_SHA256,
        "additional_registry_sha256": additional_registry_sha256,
        "authorized_actions": list(actions),
        "prohibited_actions": [
            "FROZEN_ORIGINAL_MODIFICATION",
            "NETWORK_ACCESS",
            "REAL_CANDIDATE_EXECUTION",
            "ACTUAL_DEPLOYMENT",
            "AUTOMATIC_RETRY",
        ],
        "authorized_candidates": candidates,
        "resource_limits": copy.deepcopy(C.RESOURCE_LIMITS),
        "fixture_only": bool(fixture_only),
    }
    return approval, now_dt


def build_command_pin(scenario: str, *, timeout_seconds: float = 5.0,
                      max_stdout_bytes: int = 65536, max_stderr_bytes: int = 65536) -> dict[str, Any]:
    pin = fixture_program_pin()
    argv = pin["argv_prefix"] + ["--scenario", scenario]
    return {
        "pin_id": f"FIXTURE_CMD_{scenario.upper()}",
        "argv": argv,
        "timeout_seconds": float(timeout_seconds),
        "max_stdout_bytes": int(max_stdout_bytes),
        "max_stderr_bytes": int(max_stderr_bytes),
    }


def authorization_core(auth: dict[str, Any]) -> dict[str, Any]:
    core = {k: v for k, v in auth.items() if k != "derived_pins"}
    return core


def build_authorization(
    *,
    approval_path: str | Path,
    execution_id: str,
    additional_registry_sha256: str,
    scenario: str = "normal",
    timeout_seconds: float = 5.0,
    manifest_sha256: str | None = None,
    approval_record_sha256: str | None = None,
    approval_obj: dict[str, Any] | None = None,
) -> dict[str, Any]:
    raw = Path(approval_path).read_bytes()
    approval_sha = approval_record_sha256 or C.sha256_bytes(raw)
    approval = approval_obj
    if approval is None:
        approval, err, _s, _b = C.load_json_strict(approval_path)
        if err or not isinstance(approval, dict):
            raise RuntimeError(f"APPROVAL_UNREADABLE:{err}")
    fc = fixture_candidate_pin()
    auth = {
        "record_type": "IAAS_EXECUTION_AUTHORIZATION_LINK",
        "schema_version": "1.0",
        "authorization_id": f"AUTH-LINK-{execution_id}",
        "execution_id": execution_id,
        "approval_record_id": approval["approval_record_id"],
        "approval_record_sha256": approval_sha,
        "approval_unit_id": approval["approval_unit_id"],
        "fixture_only": bool(approval.get("fixture_only")),
        "baseline_pins": {
            "path": str(C.REF_BASELINE_PINS),
            "sha256": approval["baseline_pins_sha256"],
            "bytes": C.REF_BASELINE_PINS.stat().st_size,
            "approved_execution_ids_in_original": [],
        },
        "manifest": {
            "path": str(C.REF_MANIFEST),
            "sha256": manifest_sha256 or approval["manifest_sha256"],
            "bytes": C.REF_MANIFEST.stat().st_size,
        },
        "expected_test_ids": {
            "path": str(C.REF_EXPECTED_IDS),
            "sha256": approval["expected_ids_sha256"],
            "bytes": C.REF_EXPECTED_IDS.stat().st_size,
            "expected_count": 663,
        },
        "additional_registry_sha256": additional_registry_sha256,
        "target_candidates": [fc],
        "fixture_program": fixture_program_pin(),
        "command_pins": [build_command_pin(scenario, timeout_seconds=timeout_seconds)],
        "derived_pins": None,
        "created_at_utc": C.iso_utc(),
        "status": "DRAFT_FIXTURE_ONLY",
        "scope_statement": (
            "Synthetic fixture execution ONLY (fixture_only=true). No frozen product candidate is imported, "
            "called or executed. Not a real independent execution approval. decision/report only; no real authority."
        ),
    }
    return auth


def create_derived_pins(execution_id: str, auth: dict[str, Any], out_path: str | Path) -> dict[str, Any]:
    """Creates a derived pins artifact in the approved temp space (approved_execution_ids only)."""
    if not (C.write_path_allowed(out_path) and str(Path(out_path).resolve()).startswith(str(C.TMP_ROOT.resolve()))):
        raise C.WriteBoundaryError(f"DERIVED_PINS_OUTSIDE_APPROVED_TEMP_SPACE:{out_path}")
    original_raw = C.REF_BASELINE_PINS.read_bytes()
    original_sha = C.sha256_bytes(original_raw)
    if original_sha != C.REF_BASELINE_PINS_SHA256:
        raise RuntimeError("ORIGINAL_PINS_CHANGED_BEFORE_DERIVATION")
    pins = json.loads(original_raw.decode("utf-8"))
    derived = copy.deepcopy(pins)
    derived["approved_execution_ids"] = [execution_id]
    derived["derived_from_sha256"] = original_sha
    derived["derivation_note"] = (
        "EX-02 derived execution pins in approved temp space. Only approved_execution_ids differs from the "
        "immutable original; causal authorization hash binds it to the execution-authorization link."
    )
    # allowed difference check against original (before writing)
    diff_fields = sorted(k for k in set(pins) | set(derived) if pins.get(k) != derived.get(k))
    unexpected = [k for k in diff_fields if k not in DERIVED_ALLOWED_FIELDS + ["derived_from_sha256", "derivation_note"]]
    if unexpected:
        raise RuntimeError(f"DERIVED_PINS_UNEXPECTED_FIELDS:{unexpected}")
    causal = C.canonical_sha256(authorization_core(auth))
    derived["causal_authorization_sha256"] = causal
    C.safe_write_json(out_path, derived)
    return {
        "path": str(out_path),
        "sha256": C.sha256_bytes(Path(out_path).read_bytes()),
        "derived_from_sha256": original_sha,
        "changed_fields": DERIVED_ALLOWED_FIELDS,
        "causal_authorization_sha256": causal,
    }


def verify_derived_pins(original_obj: dict[str, Any], derived_obj: dict[str, Any]) -> list[str]:
    issues: list[str] = []
    keys = set(original_obj) | set(derived_obj)
    allowed = set(DERIVED_ALLOWED_FIELDS) | {"derived_from_sha256", "derivation_note", "causal_authorization_sha256"}
    for k in sorted(keys):
        if original_obj.get(k) != derived_obj.get(k) and k not in allowed:
            issues.append(f"DERIVED_PINS_DISALLOWED_CHANGE:{k}")
    if original_obj.get("approved_execution_ids") != []:
        issues.append("ORIGINAL_APPROVED_EXECUTION_IDS_NOT_EMPTY")
    if not (isinstance(derived_obj.get("approved_execution_ids"), list) and len(derived_obj["approved_execution_ids"]) == 1):
        issues.append("DERIVED_APPROVED_EXECUTION_IDS_INVALID")
    if derived_obj.get("derived_from_sha256") != C.REF_BASELINE_PINS_SHA256:
        issues.append("DERIVED_FROM_SHA_MISMATCH")
    return issues


def validate_authorization_schema(auth: dict[str, Any]) -> list[dict[str, Any]]:
    schema, err, _s, _b = C.load_json_strict(AUTH_SCHEMA_PATH)
    if err or not isinstance(schema, dict):
        raise RuntimeError(f"AUTH_SCHEMA_UNREADABLE:{err}")
    return EX01.validate_schema_subset(auth, schema)


def verify_authorization_link(
    auth: dict[str, Any],
    *,
    approval_path: str | Path | None,
    approval_obj: dict[str, Any] | None = None,
    approval_sha256: str | None = None,
) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []
    blocking: list[str] = []

    def check(code: str, ok: bool, detail: Any = None) -> None:
        checks.append({"code": code, "ok": bool(ok), "detail": detail})
        if not ok:
            blocking.append(code)

    schema_issues = validate_authorization_schema(auth)
    check("AUTH_SCHEMA_VALID", not schema_issues, [f"{i['path']}:{i['code']}" for i in schema_issues[:20]])

    if approval_obj is None and approval_path is not None:
        obj, err, sha, _b = C.load_json_strict(approval_path)
        if err or not isinstance(obj, dict):
            check("APPROVAL_READABLE", False, err)
            return {"ok": False, "blocking_reasons": blocking, "checks": checks}
        approval_obj = obj
        approval_sha256 = sha
    elif approval_obj is not None and approval_sha256 is None and approval_path is not None:
        approval_sha256 = C.sha256_file(approval_path)
    check("APPROVAL_PROVIDED", isinstance(approval_obj, dict), None)
    if not isinstance(approval_obj, dict):
        return {"ok": False, "blocking_reasons": blocking, "checks": checks}

    check("AUTH_APPROVAL_SHA_MATCH", auth.get("approval_record_sha256") == approval_sha256,
          {"auth": auth.get("approval_record_sha256"), "measured": approval_sha256})
    for field in ("execution_id", "approval_record_id", "approval_unit_id"):
        check(f"AUTH_{field.upper()}_MATCH", auth.get(field) == approval_obj.get(field),
              {"auth": auth.get(field), "approval": approval_obj.get(field)})
    check("AUTH_FIXTURE_ONLY_MATCH", auth.get("fixture_only") == approval_obj.get("fixture_only"),
          {"auth": auth.get("fixture_only"), "approval": approval_obj.get("fixture_only")})

    # pins vs. actual measured files and approval record
    bp = auth.get("baseline_pins", {})
    actual_pins_sha = C.sha256_file(C.REF_BASELINE_PINS)
    pins_obj = C.load_baseline_pins()
    check("AUTH_PINS_SHA_MATCHES_APPROVAL", bp.get("sha256") == approval_obj.get("baseline_pins_sha256"),
          {"auth": bp.get("sha256"), "approval": approval_obj.get("baseline_pins_sha256")})
    check("AUTH_PINS_SHA_MATCHES_ACTUAL", bp.get("sha256") == actual_pins_sha,
          {"auth": bp.get("sha256"), "actual": actual_pins_sha})
    check("AUTH_PINS_BYTES_MATCH_ACTUAL", bp.get("bytes") == C.REF_BASELINE_PINS.stat().st_size)
    check("AUTH_ORIGINAL_APPROVED_EXECUTION_IDS_EMPTY",
          pins_obj.get("approved_execution_ids") == [] and bp.get("approved_execution_ids_in_original") == [])

    man = auth.get("manifest", {})
    actual_man = C.sha256_file(C.REF_MANIFEST)
    check("AUTH_MANIFEST_SHA_MATCHES_APPROVAL", man.get("sha256") == approval_obj.get("manifest_sha256"))
    check("AUTH_MANIFEST_SHA_MATCHES_ACTUAL", man.get("sha256") == actual_man)

    exp = auth.get("expected_test_ids", {})
    actual_exp = C.sha256_file(C.REF_EXPECTED_IDS)
    check("AUTH_EXPECTED_SHA_MATCHES_APPROVAL", exp.get("sha256") == approval_obj.get("expected_ids_sha256"))
    check("AUTH_EXPECTED_SHA_MATCHES_ACTUAL", exp.get("sha256") == actual_exp)
    check("AUTH_EXPECTED_COUNT_663", exp.get("expected_count") == 663
          and C.load_expected_ids().get("totals", {}).get("expected_ids") == 663)

    check("AUTH_ADDITIONAL_REGISTRY_SHA_MATCHES_APPROVAL",
          auth.get("additional_registry_sha256") == approval_obj.get("additional_registry_sha256"),
          {"auth": auth.get("additional_registry_sha256"), "approval": approval_obj.get("additional_registry_sha256")})

    # candidates: approval authorized_candidates must cover every target candidate with exact pins
    appr_cands = {c.get("candidate_id"): c for c in approval_obj.get("authorized_candidates", []) if isinstance(c, dict)}
    for tc in auth.get("target_candidates", []):
        cid = tc.get("candidate_id")
        ac = appr_cands.get(cid)
        ok = ac is not None and ac.get("version") == tc.get("version") and ac.get("aggregate_sha256") == tc.get("aggregate_sha256")
        check(f"AUTH_CANDIDATE_AUTHORIZED:{cid}", ok, {"auth": tc, "approval": ac})
        if tc.get("role") == "SYNTHETIC_FIXTURE_TARGET":
            fp = auth.get("fixture_program", {})
            check(f"AUTH_SYNTHETIC_AGGREGATE_IS_FIXTURE_HASH:{cid}", tc.get("aggregate_sha256") == fp.get("sha256"))
            check(f"AUTH_SYNTHETIC_NOT_IN_FROZEN_MANIFEST:{cid}",
                  all(c.get("candidate_id") != cid for c in pins_obj.get("frozen_candidates", [])))
        else:
            # real candidate must match frozen pins + measured aggregate
            fc = [c for c in pins_obj.get("frozen_candidates", []) if c.get("candidate_id") == tc.get("frozen_candidate_id")]
            if fc:
                measured = C.measure_candidate_aggregate(fc[0]["relative_root"])
                ok2 = (fc[0]["aggregate_sha256"] == tc.get("aggregate_sha256") == measured["aggregate_sha256"]
                       and fc[0]["version"] == tc.get("version"))
                check(f"AUTH_REAL_CANDIDATE_PIN:{cid}", ok2)
            else:
                check(f"AUTH_REAL_CANDIDATE_PIN:{cid}", False, "frozen candidate missing")

    # fixture program pin vs actual bytes
    fp = auth.get("fixture_program", {})
    if FIXTURE_PROGRAM.is_file():
        actual_fp_sha = C.sha256_file(FIXTURE_PROGRAM)
        check("AUTH_FIXTURE_PROGRAM_SHA_MATCH", fp.get("sha256") == actual_fp_sha,
              {"auth": fp.get("sha256"), "actual": actual_fp_sha})
        check("AUTH_FIXTURE_PROGRAM_BYTES_MATCH", fp.get("bytes") == FIXTURE_PROGRAM.stat().st_size)
        check("AUTH_FIXTURE_PROGRAM_PATH_MATCH", fp.get("path") == str(FIXTURE_PROGRAM))
    else:
        check("AUTH_FIXTURE_PROGRAM_SHA_MATCH", False, "fixture program missing")
    check("AUTH_EXECUTABLE_ALLOWLIST_FIXED",
          fp.get("executable_allowlist") == [C.PYTHON_EXECUTABLE]
          and fp.get("argv_prefix") == [C.PYTHON_EXECUTABLE, "-I", "-B", "-S", str(FIXTURE_PROGRAM)])

    # command pins: fixed prefix + allowlisted scenario only
    allowed_prefix = [C.PYTHON_EXECUTABLE, "-I", "-B", "-S", str(FIXTURE_PROGRAM)]
    for cp in auth.get("command_pins", []):
        argv = cp.get("argv")
        ok = (isinstance(argv, list) and len(argv) == len(allowed_prefix) + 2
              and argv[:len(allowed_prefix)] == allowed_prefix
              and argv[len(allowed_prefix)] == "--scenario"
              and argv[len(allowed_prefix) + 1] in FIXTURE_SCENARIOS)
        check(f"AUTH_COMMAND_PIN_FIXED:{cp.get('pin_id')}", ok, argv)
        check(f"AUTH_COMMAND_PIN_TIMEOUT_IN_ENVELOPE:{cp.get('pin_id')}",
              isinstance(cp.get("timeout_seconds"), (int, float)) and 0 < cp["timeout_seconds"] <= 300)

    # derived pins
    derived = auth.get("derived_pins")
    if derived is not None:
        dp = Path(derived["path"])
        ok_exists = dp.is_file()
        check("AUTH_DERIVED_PINS_EXISTS", ok_exists, str(dp))
        if ok_exists:
            actual_d_sha = C.sha256_file(dp)
            check("AUTH_DERIVED_PINS_SHA_MATCH", actual_d_sha == derived.get("sha256"))
            # derived pins must live in the approved temp space only
            check("AUTH_DERIVED_PINS_IN_TEMP_SPACE", C.write_path_allowed(dp) and str(dp).startswith(str(C.TMP_ROOT)))
            d_obj, err, _s, _b = C.load_json_strict(dp)
            if err or not isinstance(d_obj, dict):
                check("AUTH_DERIVED_PINS_READABLE", False, err)
            else:
                issues = verify_derived_pins(pins_obj, d_obj)
                check("AUTH_DERIVED_PINS_ALLOWED_DIFF_ONLY", not issues, issues)
                check("AUTH_DERIVED_PINS_CAUSAL_LINK",
                      d_obj.get("causal_authorization_sha256") == C.canonical_sha256(authorization_core(auth)))
                check("AUTH_DERIVED_PINS_FROM_ORIGINAL", derived.get("derived_from_sha256") == C.REF_BASELINE_PINS_SHA256)
                check("AUTH_DERIVED_PINS_APPROVED_ID",
                      d_obj.get("approved_execution_ids") == [auth.get("execution_id")])
    else:
        check("AUTH_DERIVED_PINS_NOT_REQUIRED", True, None)

    return {"ok": not blocking, "blocking_reasons": blocking, "checks": checks}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="EX-02 frozen baseline / authorization link verification")
    ap.add_argument("--verify-references", action="store_true")
    ap.add_argument("--authorization", default=None)
    ap.add_argument("--approval", default=None)
    args = ap.parse_args(argv)
    if args.verify_references:
        print(json.dumps(verify_frozen_references(), ensure_ascii=False, indent=2))
        return 0
    if args.authorization:
        auth, err, _s, _b = C.load_json_strict(args.authorization)
        if err or not isinstance(auth, dict):
            sys.stderr.write(f"authorization unreadable: {err}\n")
            return 64
        rep = verify_authorization_link(auth, approval_path=args.approval)
        print(json.dumps(rep, ensure_ascii=False, indent=2))
        return 0 if rep["ok"] else 78
    ap.print_help()
    return 64


if __name__ == "__main__":
    raise SystemExit(main())
