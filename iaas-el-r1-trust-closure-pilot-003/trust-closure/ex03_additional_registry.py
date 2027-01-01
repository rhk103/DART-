#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EX-03 — per-execution independent additional-case registry (frozen, tamper-evident).

The frozen empty Track C-R1 independent-additional-cases.json is never
modified.  Every execution gets its own pre-registered registry record:

  pre-registered timestamp, registrar, target candidate+version, case id and
  purpose, allowed statuses, NA allowed condition, total SHA-256 and count.

Post-approval missing / replaced / shrunk / added registries are detected.
Classification rules:
  * unregistered additional result          -> BLOCK
  * registration failure (invalid entry)    -> FAIL
  * not executed (missing row / NOT_RUN)    -> NOT_RUN
  * unapproved NA or NA without a reason    -> BLOCK
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import iaas_exec_common as C  # noqa: E402
import ex01_approval_contract as EX01  # noqa: E402

SCHEMA_PATH = C.OUT_DIR / "additional-registry-v1.1.schema.json"
DIGEST_EXCLUDED_FIELDS = ("registry_sha256", "registry_file_sha256")
COMPARATOR_REQUIRED_CASE_FIELDS = ("case_id", "candidate_id", "frozen_candidate_id",
                                   "description", "registered_at_kst", "registered_by")


def registry_digest(reg: dict[str, Any]) -> str:
    core = {k: v for k, v in reg.items() if k not in DIGEST_EXCLUDED_FIELDS}
    return C.canonical_sha256(core)


def build_registry(
    *,
    registry_id: str,
    execution_id: str,
    approval_record_id: str,
    candidate: dict[str, str],
    cases: list[dict[str, Any]],
    registered_at_kst: str,
    registered_by: str = "INDEPENDENT_AUDITOR_ROLE_SYNTHETIC_FIXTURE",
) -> dict[str, Any]:
    normalized: list[dict[str, Any]] = []
    for c in cases:
        entry = {
            "case_id": c["case_id"],
            "candidate_id": candidate["candidate_id"],
            "frozen_candidate_id": candidate["frozen_candidate_id"],
            "description": c["description"],
            "purpose": c["purpose"],
            "registered_at_kst": c.get("registered_at_kst", registered_at_kst),
            "registered_by": c.get("registered_by", registered_by),
            "target_version": candidate["version"],
            "allowed_statuses": list(c.get("allowed_statuses", ["PASS", "FAIL", "BLOCK", "NOT_RUN", "NA"])),
            "na_allowed": bool(c.get("na_allowed", False)),
            "na_allowed_condition": c.get("na_allowed_condition"),
        }
        normalized.append(entry)
    reg: dict[str, Any] = {
        "schema_version": "1.1",
        "record_type": "IAAS_INDEPENDENT_ADDITIONAL_CASE_REGISTRY",
        "package": "IAAS-INDEPENDENT-EXECUTION-LAYER-BUILD-01",
        "registry_id": registry_id,
        "execution_id": execution_id,
        "approval_record_id": approval_record_id,
        "pre_registered_at_kst": registered_at_kst,
        "registered_by": registered_by,
        "target_candidate": dict(candidate),
        "case_count": len(normalized),
        "claim_boundary": (
            "합성 시험용 가상 후보의 합성 추가 반례 등록부다. 실제 운영 독립 반례 목록이 아니며 독립 감사자 판단으로 "
            "표시하지 않는다. 고정 회귀 시험 집합과 분리된 추가 반례 집합만 담는다."
        ),
        "cases": normalized,
    }
    reg["registry_sha256"] = registry_digest(reg)
    return reg


def validate_registry(reg: dict[str, Any]) -> dict[str, Any]:
    schema, err, _s, _b = C.load_json_strict(SCHEMA_PATH)
    issues: list[dict[str, Any]] = []
    if err or not isinstance(schema, dict):
        issues.append({"path": "$", "code": "SCHEMA_UNREADABLE"})
    else:
        issues.extend(EX01.validate_schema_subset(reg, schema))

    # semantic checks
    cases = reg.get("cases") if isinstance(reg.get("cases"), list) else []
    seen: set[str] = set()
    for i, c in enumerate(cases):
        if not isinstance(c, dict):
            issues.append({"path": f"$.cases[{i}]", "code": "CASE_NOT_OBJECT"})
            continue
        cid = c.get("case_id")
        if cid in seen:
            issues.append({"path": f"$.cases[{i}]", "code": "CASE_ID_DUPLICATE", "detail": cid})
        seen.add(cid)
        if not C.parse_iso_with_offset(c.get("registered_at_kst")):
            issues.append({"path": f"$.cases[{i}]", "code": "REGISTERED_AT_INVALID"})
        if c.get("na_allowed") is True and not (isinstance(c.get("na_allowed_condition"), str) and c["na_allowed_condition"].strip()):
            issues.append({"path": f"$.cases[{i}]", "code": "NA_ALLOWED_WITHOUT_CONDITION", "detail": cid})
        if c.get("na_allowed") is False and c.get("na_allowed_condition") not in (None, ""):
            issues.append({"path": f"$.cases[{i}]", "code": "NA_CONDITION_WITHOUT_ALLOWANCE", "detail": cid})
        tc = reg.get("target_candidate", {})
        if c.get("candidate_id") != tc.get("candidate_id") or c.get("frozen_candidate_id") != tc.get("frozen_candidate_id"):
            issues.append({"path": f"$.cases[{i}]", "code": "CASE_CANDIDATE_MISMATCH", "detail": cid})
        if c.get("target_version") != tc.get("version"):
            issues.append({"path": f"$.cases[{i}]", "code": "CASE_VERSION_MISMATCH", "detail": cid})
    if reg.get("case_count") != len(cases):
        issues.append({"path": "$.case_count", "code": "CASE_COUNT_MISMATCH",
                       "detail": {"declared": reg.get("case_count"), "actual": len(cases)}})
    if reg.get("registry_sha256") != registry_digest(reg):
        issues.append({"path": "$.registry_sha256", "code": "REGISTRY_DIGEST_MISMATCH"})
    if not C.parse_iso_with_offset(reg.get("pre_registered_at_kst")):
        issues.append({"path": "$.pre_registered_at_kst", "code": "PRE_REGISTERED_AT_INVALID"})
    return {"ok": not issues, "issues": issues}


def verify_registry_binding(reg_path: str | Path, approval_obj: dict[str, Any],
                            pinned_registry: dict[str, Any] | None = None, *,
                            preloaded_registry: dict[str, Any] | None = None,
                            preloaded_sha256: str | None = None,
                            preloaded_bytes: int | None = None) -> dict[str, Any]:
    """Checks the registry file against the approval pin and the post-approval snapshot.

    TRUST-CLOSURE (REMED-F02): `preloaded_*` binds the registry object parsed from ONE verified
    read (bytes -> sha -> object); existing path-only callers behave exactly as before.
    """
    blocking: list[str] = []
    if preloaded_registry is not None:
        reg, err, sha, nbytes = preloaded_registry, None, preloaded_sha256, preloaded_bytes
    else:
        reg, err, sha, nbytes = C.load_json_strict(reg_path)
    checks: list[dict[str, Any]] = []
    if err or not isinstance(reg, dict):
        return {"ok": False, "blocking_reasons": [f"REGISTRY_{err or 'NOT_OBJECT'}"], "checks": checks}
    val = validate_registry(reg)
    checks.append({"code": "REGISTRY_VALID", "ok": val["ok"], "issues": val["issues"][:20]})
    if not val["ok"]:
        blocking.append("REGISTRY_INVALID")
    sha_ok = sha == approval_obj.get("additional_registry_sha256")
    checks.append({"code": "REGISTRY_SHA_MATCHES_APPROVAL", "ok": sha_ok,
                   "actual": sha, "approval_pin": approval_obj.get("additional_registry_sha256")})
    if not sha_ok:
        blocking.append("REGISTRY_SHA_MISMATCH_APPROVAL_PIN")
    checks.append({"code": "REGISTRY_EXECUTION_MATCHES_APPROVAL",
                   "ok": reg.get("execution_id") == approval_obj.get("execution_id")
                         and reg.get("approval_record_id") == approval_obj.get("approval_record_id")})
    if reg.get("execution_id") != approval_obj.get("execution_id") or reg.get("approval_record_id") != approval_obj.get("approval_record_id"):
        blocking.append("REGISTRY_EXECUTION_MISMATCH")
    # pre-registration must precede approval time
    pre = C.parse_iso_with_offset(reg.get("pre_registered_at_kst"))
    appr = C.parse_iso_with_offset(approval_obj.get("approved_at_kst"))
    pre_ok = bool(pre and appr and pre <= appr)
    checks.append({"code": "REGISTRY_PRE_REGISTERED_BEFORE_APPROVAL", "ok": pre_ok,
                   "pre_registered_at_kst": reg.get("pre_registered_at_kst"), "approved_at_kst": approval_obj.get("approved_at_kst")})
    if not pre_ok:
        blocking.append("REGISTRY_NOT_PRE_REGISTERED")

    delta = None
    if pinned_registry is not None:
        delta = compare_registry_snapshot(pinned_registry, reg)
        checks.append({"code": "REGISTRY_UNCHANGED_SINCE_APPROVAL", "ok": delta["unchanged"], "delta": delta})
        if not delta["unchanged"]:
            for kind in ("missing", "replaced", "shrunk", "added"):
                if delta[kind]:
                    blocking.append(f"REGISTRY_TAMPER_{kind.upper()}")
    return {"ok": not blocking, "blocking_reasons": blocking, "checks": checks,
            "registry": reg, "registry_file_sha256": sha, "registry_bytes": nbytes, "delta": delta}


def compare_registry_snapshot(pinned: dict[str, Any], current: dict[str, Any]) -> dict[str, Any]:
    p_cases = {c.get("case_id"): c for c in pinned.get("cases", []) if isinstance(c, dict)}
    c_cases = {c.get("case_id"): c for c in current.get("cases", []) if isinstance(c, dict)}
    missing = sorted(k for k in p_cases if k not in c_cases)
    added = sorted(k for k in c_cases if k not in p_cases)
    replaced = sorted(k for k in p_cases if k in c_cases and C.canonical_sha256(p_cases[k]) != C.canonical_sha256(c_cases[k]))
    shrunk = []
    if isinstance(pinned.get("case_count"), int) and isinstance(current.get("case_count"), int):
        if current["case_count"] < pinned["case_count"]:
            shrunk.append(f"case_count:{pinned['case_count']}->{current['case_count']}")
    if len(c_cases) < len(p_cases):
        shrunk.append(f"cases:{len(p_cases)}->{len(c_cases)}")
    # target candidate / execution identity change counts as replacement
    if pinned.get("target_candidate") != current.get("target_candidate"):
        replaced.append("target_candidate")
    unchanged = not (missing or added or replaced or shrunk) and pinned.get("registry_sha256") == registry_digest(current)
    return {"unchanged": unchanged, "missing": missing, "added": added,
            "replaced": replaced, "shrunk": shrunk,
            "pinned_count": len(p_cases), "current_count": len(c_cases)}


def evaluate_additional_cases(
    registry: dict[str, Any],
    observation: dict[str, Any] | None,
    fixed_expected_ids: list[str],
) -> dict[str, Any]:
    """EX-03 classification over registered additional cases + unregistered results."""
    reg_val = validate_registry(registry)
    cases = registry.get("cases", []) if isinstance(registry.get("cases"), list) else []
    reg_by_id = {c.get("case_id"): c for c in cases if isinstance(c, dict)}
    fixed_set = set(fixed_expected_ids)

    obs_state = None
    rows_by_id: dict[str, dict[str, Any]] = {}
    if isinstance(observation, dict):
        obs_state = observation.get("observation_state")
        rows = observation.get("observations")
        if isinstance(rows, list):
            for r in rows:
                if isinstance(r, dict) and isinstance(r.get("id"), str):
                    rows_by_id[r["id"]] = r

    results: list[dict[str, Any]] = []
    counts = {"PASS": 0, "FAIL": 0, "BLOCK": 0, "NOT_RUN": 0, "NA": 0}
    unregistered: list[str] = []

    # unregistered additional observation ids (not fixed, not registered) -> BLOCK
    if obs_state == "COMPLETE":
        for tid in rows_by_id:
            if tid not in fixed_set and tid not in reg_by_id:
                unregistered.append(tid)

    for cid, c in reg_by_id.items():
        classification: str
        rule: str
        entry_ok = (
            isinstance(c.get("description"), str) and c["description"].strip()
            and isinstance(c.get("purpose"), str) and c["purpose"].strip()
            and isinstance(c.get("registered_by"), str) and c["registered_by"].strip()
            and C.parse_iso_with_offset(c.get("registered_at_kst")) is not None
            and isinstance(c.get("allowed_statuses"), list) and bool(c["allowed_statuses"])
        )
        row = rows_by_id.get(cid)
        if not entry_ok or not reg_val["ok"]:
            classification, rule = "FAIL", "ADDITIONAL_CASE_REGISTRATION_FAILURE"
        elif obs_state is None or obs_state == "NOT_RUN":
            classification, rule = "NOT_RUN", "ADDITIONAL_CASE_NOT_EXECUTED"
        elif obs_state == "BLOCKED":
            classification, rule = "BLOCK", "ADDITIONAL_CASE_OBSERVATION_BLOCKED"
        elif row is None:
            classification, rule = "NOT_RUN", "ADDITIONAL_CASE_ROW_MISSING"
        else:
            st = row.get("status")
            if st == "PASS":
                classification, rule = "PASS", "ADDITIONAL_CASE_PASS"
            elif st == "FAIL":
                classification, rule = "FAIL", "ADDITIONAL_CASE_FAIL"
            elif st == "BLOCK":
                classification, rule = "BLOCK", "ADDITIONAL_CASE_BLOCK"
            elif st == "NOT_RUN":
                classification, rule = "NOT_RUN", "ADDITIONAL_CASE_NOT_RUN"
            elif st == "NA":
                reason = row.get("na_reason") or row.get("reason")
                if c.get("na_allowed") is True and isinstance(c.get("na_allowed_condition"), str) \
                        and c["na_allowed_condition"].strip() and isinstance(reason, str) and reason.strip():
                    classification, rule = "NA", "ADDITIONAL_CASE_NA_APPROVED_WITH_REASON"
                elif c.get("na_allowed") is True and isinstance(c.get("na_allowed_condition"), str) \
                        and c["na_allowed_condition"].strip() and not (isinstance(reason, str) and reason.strip()):
                    classification, rule = "BLOCK", "ADDITIONAL_CASE_NA_WITHOUT_REASON"
                else:
                    classification, rule = "BLOCK", "ADDITIONAL_CASE_NA_NOT_APPROVED"
            else:
                classification, rule = "BLOCK", "ADDITIONAL_CASE_STATUS_INVALID"
        counts[classification] += 1
        results.append({"id": cid, "set": "REGISTERED_ADDITIONAL_CASE",
                        "classification": classification, "rule": rule})

    for tid in sorted(unregistered):
        counts["BLOCK"] += 1
        results.append({"id": tid, "set": "UNREGISTERED_ADDITIONAL_RESULT",
                        "classification": "BLOCK", "rule": "UNREGISTERED_ADDITIONAL_RESULT_BLOCK"})

    return {
        "registry_valid": reg_val["ok"],
        "registry_issues": reg_val["issues"][:20],
        "registered_count": len(reg_by_id),
        "counts": counts,
        "results": results,
        "unregistered_ids": sorted(unregistered),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="EX-03 additional-case registry validator")
    ap.add_argument("--registry", required=True)
    ap.add_argument("--approval", default=None)
    args = ap.parse_args(argv)
    reg, err, _s, _b = C.load_json_strict(args.registry)
    if err or not isinstance(reg, dict):
        sys.stderr.write(f"registry unreadable: {err}\n")
        return 64
    if args.approval:
        appr, aerr, _s2, _b2 = C.load_json_strict(args.approval)
        if aerr or not isinstance(appr, dict):
            sys.stderr.write(f"approval unreadable: {aerr}\n")
            return 64
        rep = verify_registry_binding(args.registry, appr)
    else:
        rep = validate_registry(reg)
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    return 0 if rep.get("ok") else 78


if __name__ == "__main__":
    raise SystemExit(main())
