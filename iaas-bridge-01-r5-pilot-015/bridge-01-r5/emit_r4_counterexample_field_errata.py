#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""REB5-OBS-02 (R5-D) — separate errata record for the R4 pre-fix counterexample N06 field meaning.

Writes `r4-counterexample-field-errata.json` (NEW record).  The R4 original
`pre-fix-counterexamples-r4.json` is NEVER modified; its SHA-256 is recorded for verification.

The R4 counterexample field `observation.uncertainty_transition_failed` (= false) measured whether the
failure string was EXPOSED in the returned summary — not whether the transition failure was injected.
This record separates: transition failure injected / attempts / directly observed / failure-string
exposure in returned summary / re-read persistent state.

--output-root is REQUIRED and forced through bridge_output_guard; the artifact is EXCLUSIVELY CREATED.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

sys.dont_write_bytecode = True
R5_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r5")
R4_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r4")
KST = timezone(timedelta(hours=9))
sys.path.insert(0, str(R5_DIR))

import bridge_output_guard as GRD  # noqa: E402


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main(argv: list[str] | None = None) -> int:
    def extra(ap):
        ap.add_argument("--out", default=str(R5_DIR / "r4-counterexample-field-errata.json"))
    args, root = GRD.require_cli_output_root(argv, extra_parser=extra)
    r4_pf_path = R4_DIR / "pre-fix-counterexamples-r4.json"
    r4_pf_sha = sha256_file(r4_pf_path)
    r4_pf = json.loads(r4_pf_path.read_text(encoding="utf-8"))
    n06 = next((c for c in r4_pf.get("counterexamples", []) if c.get("id") == "REB4-N06"), {})
    obs = n06.get("observation", {})
    # R4 SHA256SUMS pin for the unchanged-original check
    sums = {}
    for line in (R4_DIR / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        if line.strip():
            sha, name = line.split(None, 1)
            sums[name.strip()] = sha
    out = {
        "record_type": "IAAS_REAL_EXECUTION_BRIDGE_01_R5_R4_COUNTEREXAMPLE_FIELD_ERRATA",
        "schema": "reb.r5.r4-counterexample-field-errata.1",
        "finding": "REB5-OBS-02",
        "generated_at_kst": datetime.now(KST).isoformat(timespec="seconds"),
        "subject": "R4 pre-fix counterexample REB4-N06 field `uncertainty_transition_failed`",
        "r4_record_file": str(r4_pf_path),
        "r4_record_sha256": r4_pf_sha,
        "r4_original_sha256": r4_pf_sha,
        "r4_sha256sums_pin": sums.get("pre-fix-counterexamples-r4.json"),
        "r4_original_unchanged_vs_sha256sums": sums.get("pre-fix-counterexamples-r4.json") == r4_pf_sha,
        "r4_original_modified": False,
        "r4_record_field": "observation.uncertainty_transition_failed",
        "r4_record_value": obs.get("uncertainty_transition_failed"),
        "what_the_r4_field_actually_measured": "FAILURE_STRING_EXPOSED_IN_RETURNED_SUMMARY",
        "r4_record_n06_observation": obs,
        "separated_observations": dict(GRD.R4_N06_COUNTEREXAMPLE_FIELD_ERRATA["separated_observations"]),
        "validity_note": GRD.R4_N06_COUNTEREXAMPLE_FIELD_ERRATA["validity_note"],
        "recording_method": "NEW_SEPARATE_RECORD; R4 original JSON not modified",
        "errata_scope": "FIELD_MEANING_SEPARATION_ONLY (R4 record validity retained)",
    }
    try:
        rec = GRD.guarded_create_text(args.out, json.dumps(out, ensure_ascii=False, indent=1) + "\n", root)
    except GRD.OutputRootGuardError as exc:
        print(json.dumps({"ok": False, "guard_refused": True, "code": exc.code, "detail": exc.detail},
                         ensure_ascii=False))
        return GRD.EXIT_POLICY_DENIED
    ok = (out["r4_record_value"] is False and out["r4_original_unchanged_vs_sha256sums"] is True
          and out["r4_original_modified"] is False
          and out["separated_observations"].get("transition_failure_injected") is True)
    print(json.dumps({"out": rec["path"], "sha256": rec["sha256"], "ok": ok,
                      "r4_original_sha256": r4_pf_sha}, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
