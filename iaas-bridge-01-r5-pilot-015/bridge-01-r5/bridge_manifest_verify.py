#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""REB-R1-F / REB-E — execution input manifest verifier and transplant classifier.

Read-only verification of the REB-01 four-set manifest
(`/workspace/downloads/iaas-real-execution-bridge-01/execution-input-manifest.json`):
  * four sets exact counts / bytes: PRESERVATION_SET 526, EXECUTION_INPUT_SET 50,
    VERIFICATION_SET 64, EVIDENCE_OUTPUT_SET 20 (planned, uncreated)
  * per-entry required fields, duplicates within/across sets, role/set consistency
  * disk re-measurement of every measured entry (path / bytes / sha256)
  * arithmetic correction (361+26=387 / 21,272,165B; managed 526 / 24,682,815B)
  * EVIDENCE_OUTPUT_SET entries remain uncreated (exists_now False, no literal file)
  * transplant classification: what must be copied into the isolated execution
    environment vs measured in place vs preserved in place vs created at execution
The module also works on an in-memory manifest object (mutation tests RE-03).
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

EXPECTED_SET_COUNTS = {
    "PRESERVATION_SET": {"entries": 526, "bytes": 24682815},
    "EXECUTION_INPUT_SET": {"entries": 50, "bytes": 6184283},
    "VERIFICATION_SET": {"entries": 64, "bytes": 3138325},
    "EVIDENCE_OUTPUT_SET": {"entries": 20, "bytes": None},
}
TRANSPLANT_CLASS = {
    "PRESERVATION_SET": "PRESERVE_IN_PLACE_REMEASURE_ONLY",
    "EXECUTION_INPUT_SET": "COPY_TO_ISOLATED_EXECUTION_ENV",
    "VERIFICATION_SET": "MEASURE_IN_PLACE_BY_INDEPENDENT_VERIFIER",
    "EVIDENCE_OUTPUT_SET": "CREATE_AT_REAL_EXECUTION_PENDING_HK",
}
REQUIRED_ENTRY_FIELDS = ("set", "subset", "path", "role", "required_for_execution", "bytes", "sha256")
REQUIRED_PLANNED_FIELDS = ("set", "subset", "path", "abs_path", "kind", "role", "planned",
                           "created_by_this_task", "exists_now", "bytes", "sha256", "status")
# Allowed cross-set dual classification pairs (same path, same bytes/sha256).
ALLOWED_DUAL_SET_PAIRS = {
    frozenset(("PRESERVATION_SET", "EXECUTION_INPUT_SET")),
    frozenset(("PRESERVATION_SET", "VERIFICATION_SET")),
    frozenset(("EXECUTION_INPUT_SET", "VERIFICATION_SET")),
}


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _is_sha256(v: Any) -> bool:
    return isinstance(v, str) and len(v) == 64 and all(c in "0123456789abcdef" for c in v)


def verify_manifest_object(manifest: Any, *, root: str | Path = "/workspace",
                           check_disk: bool = True) -> dict[str, Any]:
    issues: list[str] = []
    if not isinstance(manifest, dict):
        return {"ok": False, "issues": ["MANIFEST_NOT_OBJECT"], "checks": {}}
    sets = manifest.get("sets")
    if not isinstance(sets, dict):
        return {"ok": False, "issues": ["MANIFEST_SETS_MISSING"], "checks": {}}
    checks: dict[str, Any] = {}
    set_paths: dict[str, set[str]] = {}
    set_pins: dict[str, dict[str, tuple[int | None, str | None]]] = {}
    dual_role_entries: list[dict[str, Any]] = []
    role_conflicts: list[dict[str, Any]] = []
    role_counts: dict[str, dict[str, int]] = {}
    disk = {"measured": 0, "mismatched": [], "missing": []}

    for set_name in EXPECTED_SET_COUNTS:
        entries = sets.get(set_name)
        if not isinstance(entries, list):
            issues.append(f"SET_MISSING_OR_NOT_LIST:{set_name}")
            continue
        seen: dict[str, int] = {}
        first_pin: dict[str, tuple[int | None, str | None, str]] = {}
        dup: list[str] = []
        bad_dup_count = 0
        entry_errors: list[str] = []
        total_bytes = 0
        measured = 0
        for idx, e in enumerate(entries):
            if not isinstance(e, dict):
                entry_errors.append(f"{set_name}[{idx}]:NOT_OBJECT")
                continue
            fields = REQUIRED_PLANNED_FIELDS if set_name == "EVIDENCE_OUTPUT_SET" else REQUIRED_ENTRY_FIELDS
            for fld in fields:
                if fld not in e:
                    entry_errors.append(f"{set_name}[{idx}]:MISSING_FIELD:{fld}")
            if e.get("set") != set_name:
                entry_errors.append(f"{set_name}[{idx}]:SET_FIELD_MISMATCH:{e.get('set')}")
            p = e.get("path")
            if not isinstance(p, str) or not p:
                entry_errors.append(f"{set_name}[{idx}]:PATH_INVALID")
            else:
                if p in seen:
                    dup.append(p)
                    prev_pin = first_pin.get(p)
                    cur_pin = (e.get("bytes"), e.get("sha256"))
                    if prev_pin is not None and prev_pin[:2] == cur_pin and prev_pin[2] != str(e.get("role")):
                        dual_role_entries.append({"set": set_name, "path": p,
                                                  "roles": [prev_pin[2], e.get("role")]})
                    else:
                        bad_dup_count += 1
                        role_conflicts.append({"set": set_name, "path": p,
                                               "conflict": "WITHIN_SET_DUPLICATE_SAME_ROLE"
                                                           if prev_pin is not None and prev_pin[:2] == cur_pin
                                                           else "WITHIN_SET_DIFFERING_PIN"})
                else:
                    seen[p] = idx
                    first_pin[p] = (e.get("bytes"), e.get("sha256"), str(e.get("role")))
            if not isinstance(e.get("subset"), str) or not e.get("subset"):
                entry_errors.append(f"{set_name}[{idx}]:SUBSET_INVALID")
            if not isinstance(e.get("role"), str) or not e.get("role"):
                entry_errors.append(f"{set_name}[{idx}]:ROLE_INVALID")
            if set_name != "EVIDENCE_OUTPUT_SET" and type(e.get("required_for_execution")) is not bool:
                entry_errors.append(f"{set_name}[{idx}]:REQUIRED_FLAG_NOT_BOOL")
            role_counts.setdefault(set_name, {})
            role_counts[set_name][str(e.get("role"))] = role_counts[set_name].get(str(e.get("role")), 0) + 1
            b = e.get("bytes")
            s = e.get("sha256")
            if set_name == "EVIDENCE_OUTPUT_SET":
                if b is not None or s is not None:
                    entry_errors.append(f"{set_name}[{idx}]:PLANNED_ENTRY_HAS_BYTES_OR_SHA")
                if e.get("planned") is not True or e.get("created_by_this_task") is not False:
                    entry_errors.append(f"{set_name}[{idx}]:PLANNED_FLAGS_INVALID")
                if e.get("exists_now") is not False:
                    entry_errors.append(f"{set_name}[{idx}]:EXISTS_NOW_NOT_FALSE")
                if e.get("status") != "NOT_CREATED_PLANNED_PENDING_HK":
                    entry_errors.append(f"{set_name}[{idx}]:STATUS_UNEXPECTED:{e.get('status')}")
                if check_disk:
                    abs_p = e.get("abs_path")
                    if isinstance(abs_p, str):
                        probe = abs_p.replace("<EXECUTION_ID>", "PENDING_HK_EXECUTION_ID")
                        if os.path.lexists(probe):
                            entry_errors.append(f"{set_name}[{idx}]:OUTPUT_PATH_EXISTS_NOW:{probe}")
                continue
            if type(b) is not int:
                entry_errors.append(f"{set_name}[{idx}]:BYTES_NOT_INT")
                continue
            if not _is_sha256(s):
                entry_errors.append(f"{set_name}[{idx}]:SHA256_INVALID")
                continue
            total_bytes += b
            measured += 1
            if check_disk:
                disk["measured"] += 1
                fp = Path(root) / p
                if not fp.is_file():
                    disk["missing"].append(p)
                else:
                    try:
                        if fp.stat().st_size != b or _sha256_file(fp) != s:
                            disk["mismatched"].append(p)
                    except OSError as exc:
                        disk["mismatched"].append(f"{p}:{type(exc).__name__}")
        set_paths[set_name] = set(seen)
        set_pins[set_name] = {p: (first_pin[p][0], first_pin[p][1]) for p in first_pin}
        exp = EXPECTED_SET_COUNTS[set_name]
        count_ok = len(entries) == exp["entries"]
        bytes_ok = (exp["bytes"] is None) or (total_bytes == exp["bytes"])
        checks[set_name] = {
            "entries": len(entries), "expected_entries": exp["entries"], "count_matches": count_ok,
            "bytes": total_bytes if set_name != "EVIDENCE_OUTPUT_SET" else None,
            "expected_bytes": exp["bytes"], "bytes_match": bytes_ok,
            "measured_entries": measured, "duplicates": dup[:10], "entry_errors": entry_errors[:20],
            "role_counts": role_counts.get(set_name, {}),
        }
        if not count_ok:
            issues.append(f"SET_COUNT_MISMATCH:{set_name}:{len(entries)}!={exp['entries']}")
        if not bytes_ok:
            issues.append(f"SET_BYTES_MISMATCH:{set_name}:{total_bytes}!={exp['bytes']}")
        if bad_dup_count > 0:
            issues.append(f"SET_DUPLICATE_PATH:{set_name}:{bad_dup_count}")
        if entry_errors:
            issues.append(f"SET_ENTRY_ERRORS:{set_name}:{len(entry_errors)}")

    # cross-set dual classification vs role conflict
    cross_dual: list[dict[str, str]] = []
    names = list(set_paths)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            inter = set_paths[names[i]] & set_paths[names[j]]
            pair = frozenset((names[i], names[j]))
            for p in sorted(inter):
                same_pin = set_pins[names[i]].get(p) == set_pins[names[j]].get(p)
                if pair in ALLOWED_DUAL_SET_PAIRS and same_pin:
                    cross_dual.append({"path": p, "set_a": names[i], "set_b": names[j]})
                else:
                    role_conflicts.append({"path": p, "set_a": names[i], "set_b": names[j],
                                           "conflict": "DISALLOWED_SET_PAIR" if pair not in ALLOWED_DUAL_SET_PAIRS
                                                         else "DIFFERING_PINS_ACROSS_SETS"})
    checks["cross_set_dual_entries_count"] = len(cross_dual)
    checks["cross_set_dual_sample"] = cross_dual[:10]
    checks["within_set_dual_role_entries"] = dual_role_entries
    checks["role_conflicts"] = role_conflicts[:20]
    if role_conflicts:
        issues.append(f"ROLE_CONFLICTS:{len(role_conflicts)}")

    # flag consistency: PRESERVATION_SET not required for execution; EXEC always required
    pres_req = [e.get("path") for e in sets.get("PRESERVATION_SET", []) if isinstance(e, dict)
                and e.get("required_for_execution") is not False]
    exec_req = [e.get("path") for e in sets.get("EXECUTION_INPUT_SET", []) if isinstance(e, dict)
                and e.get("required_for_execution") is not True]
    checks["preservation_required_all_false"] = not pres_req
    checks["execution_required_all_true"] = not exec_req
    if pres_req:
        issues.append(f"PRESERVATION_REQUIRED_FLAG_TRUE:{len(pres_req)}")
    if exec_req:
        issues.append(f"EXECUTION_REQUIRED_FLAG_FALSE:{len(exec_req)}")

    # disk results
    checks["disk"] = {"measured": disk["measured"], "mismatched_count": len(disk["mismatched"]),
                      "missing_count": len(disk["missing"]),
                      "mismatched_sample": disk["mismatched"][:10],
                      "missing_sample": disk["missing"][:10]}
    if disk["mismatched"]:
        issues.append(f"DISK_SHA_OR_BYTES_MISMATCH:{len(disk['mismatched'])}")
    if disk["missing"]:
        issues.append(f"DISK_FILE_MISSING:{len(disk['missing'])}")

    # arithmetic correction
    corr = manifest.get("correction") if isinstance(manifest.get("correction"), dict) else {}
    arith_ok = (corr.get("arithmetic_ok") is True
                and corr.get("corrected_361_plus_26") == {"entries": 387, "bytes": 21272165})
    checks["arithmetic_correction_ok"] = arith_ok
    if not arith_ok:
        issues.append("ARITHMETIC_CORRECTION_INVALID")

    # sets_summary consistency
    ss = manifest.get("sets_summary") if isinstance(manifest.get("sets_summary"), dict) else {}
    summary_ok = True
    for set_name in EXPECTED_SET_COUNTS:
        entries = sets.get(set_name, []) if isinstance(sets.get(set_name), list) else []
        exp_n = EXPECTED_SET_COUNTS[set_name]["entries"]
        s = ss.get(set_name, {}) if isinstance(ss.get(set_name), dict) else {}
        if s.get("entries") != len(entries) or s.get("entries") != exp_n:
            summary_ok = False
    checks["sets_summary_consistent"] = summary_ok
    if not summary_ok:
        issues.append("SETS_SUMMARY_INCONSISTENT")

    return {"ok": not issues, "issues": issues, "checks": checks,
            "transplant_policy": build_transplant_policy(manifest)}


def build_transplant_policy(manifest: dict[str, Any]) -> dict[str, Any]:
    sets = manifest.get("sets", {}) if isinstance(manifest, dict) else {}
    out: dict[str, Any] = {}
    for set_name, cls in TRANSPLANT_CLASS.items():
        entries = sets.get(set_name, []) if isinstance(sets.get(set_name), list) else []
        measured = [e for e in entries if isinstance(e, dict) and e.get("bytes") is not None]
        out[set_name] = {
            "transplant_class": cls,
            "entries": len(entries),
            "measured_bytes": sum(int(e.get("bytes") or 0) for e in measured),
            "required_for_execution_values": sorted({str(e.get("required_for_execution")) for e in entries
                                                     if isinstance(e, dict)}),
        }
    out["PRESERVATION_SET"]["pre_a_remeasure_obligation"] = {
        "subset_361": 361, "subset_legacy_26": 26, "total": 387, "bytes": 21272165,
        "note": "526 보존 집합을 실행 입력으로 해석하지 않으며 361+26=387 원본의 PRE-A 재측정 의무는 유지된다.",
    }
    out["EXECUTION_INPUT_SET"]["note"] = "실행환경으로 반입(복사)해야 하는 파일 50개(후보 4종 42 + 래퍼 2 + 브릿지 제어 6)."
    out["VERIFICATION_SET"]["note"] = "이전하지 않고 독립 검증 주체가 원위치에서 측정하는 검증 입력 64개."
    out["EVIDENCE_OUTPUT_SET"]["note"] = "실제 실행 시에만 생성될 산출 슬롯 20개(현재 미생성, PENDING_HK)."
    return out


def verify_manifest_file(path: str | Path, *, root: str | Path = "/workspace",
                         check_disk: bool = True) -> dict[str, Any]:
    try:
        manifest = json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception as exc:
        return {"ok": False, "issues": [f"MANIFEST_READ_FAILED:{type(exc).__name__}:{exc}"], "checks": {}}
    return verify_manifest_object(manifest, root=root, check_disk=check_disk)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--no-disk", action="store_true")
    args = ap.parse_args()
    rep = verify_manifest_file(args.manifest, check_disk=not args.no_disk)
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    raise SystemExit(0 if rep["ok"] else 1)
