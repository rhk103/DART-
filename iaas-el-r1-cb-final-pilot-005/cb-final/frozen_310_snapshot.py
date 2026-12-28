#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS-EXECUTION-LAYER-CB-FINAL-01 — frozen 310-file protection snapshot.

The 310 frozen originals must stay byte-identical through this CB-FINAL-PATCH-01 work:
  * 265 previously frozen files (224 previous frozen + 41 Trust-Closure v1.2.1 files), aggregate pin
    e06030d2618404a33cc9c61637eb65e3d1b9ddb1367c89881e9ac2ccbd73ea52
      - 112 frozen baseline files (product 68 + verification tools 44)
      -  30 execution-layer v1.0.0 files  (downloads/iaas-execution-layer-01/)
      -  35 execution-layer R1 files      (downloads/iaas-execution-layer-r1/)
      -   9 Track A early-interop files   (downloads/iaas-track-a-early-interop-20261228/)
      -  38 R1-REMED v1.2.0-remed files   (downloads/iaas-execution-layer-r1-remed/)
      -  41 Trust-Closure v1.2.1 files    (downloads/iaas-execution-layer-trust-closure-01/)
  *  45 Consumer-Boundary v1.3.0 files    (downloads/iaas-execution-layer-consumer-boundary-01/)  <-- NEW

The 45 Consumer-Boundary originals are this track's read-only base copy (corrections are done on a
byte copy in downloads/iaas-execution-layer-cb-final-01/).

Usage (python3 -I -B -S):
  frozen_310_snapshot.py --before   -> writes <TMP_ROOT>/frozen_310_before.json
  frozen_310_snapshot.py --after    -> compares with before, writes
                                       <OUT_DIR>/frozen-310-unchanged-proof.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import iaas_exec_common as C  # noqa: E402
import frozen_265_snapshot as F265  # noqa: E402

CONSUMER_BOUNDARY_DIR = C.DOWNLOADS / "iaas-execution-layer-consumer-boundary-01"
EXPECTED_CONSUMER_BOUNDARY = 45
EXPECTED_FROZEN_265_AGGREGATE = "e06030d2618404a33cc9c61637eb65e3d1b9ddb1367c89881e9ac2ccbd73ea52"
EXPECTED_FROZEN_224_AGGREGATE = "52630a24fc2406cb343d14256bb4f037c673a5221cde9632d12dab885626b3b0"
EXPECTED_FROZEN_186_AGGREGATE = "6902d04bd80a552c507b3906197f2f6acb56d14e6d738e4e6e1263b583158066"
EXPECTED_TRUST_CLOSURE_41_AGGREGATE = "2e187f1fd02b3c93d81161191c0177da50e1137e25eae62b175f80f2c7f97960"
EXPECTED_CONSUMER_BOUNDARY_45_AGGREGATE = "a5b80d21ab92077a9810b14da7b7a2a365fffba7ad5d045feb9842d6663a4993"
EXPECTED_FROZEN_310_AGGREGATE = "d8d7673a6b1e27493dc3cef1a77e30edc12f21937ce57849016f15fe7bd640d3"
BEFORE_PATH = C.TMP_ROOT / "frozen_310_before.json"
PROOF_PATH = C.OUT_DIR / "frozen-310-unchanged-proof.json"


def _dir_snapshot(root: Path, prefix: str) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    if not root.is_dir():
        return items
    for dp, _dn, fn in os.walk(root):
        for f in fn:
            fp = Path(dp) / f
            rel = fp.relative_to(root).as_posix()
            items.append({
                "group": prefix,
                "rel_to_downloads": f"{root.name}/{rel}",
                "bytes": fp.stat().st_size,
                "sha256": hashlib.sha256(fp.read_bytes()).hexdigest(),
            })
    items.sort(key=lambda x: x["rel_to_downloads"].encode("utf-8"))
    return items


def _aggregate(files: list[dict[str, Any]]) -> str:
    lines = "".join(f"{it['sha256']}  {it['rel_to_downloads']}\n"
                    for it in sorted(files, key=lambda x: x["rel_to_downloads"].encode("utf-8")))
    return hashlib.sha256(lines.encode("utf-8")).hexdigest()


def snapshot_310() -> dict[str, Any]:
    s265 = F265.snapshot_265()
    f265 = [dict(group=f["group"], rel_to_downloads=f["rel_to_downloads"], bytes=f["bytes"], sha256=f["sha256"])
            for f in s265["files"]]
    fcb = _dir_snapshot(CONSUMER_BOUNDARY_DIR, "CONSUMER_BOUNDARY_45")
    files = f265 + fcb
    agg_265 = _aggregate(f265)
    agg_cb = _aggregate(fcb)
    agg_310 = _aggregate(files)
    groups = dict(s265["groups"])
    groups["CONSUMER_BOUNDARY_45"] = {"count": len(fcb), "bytes": sum(x["bytes"] for x in fcb),
                                      "aggregate_sha256": agg_cb}
    checks = dict(s265["group_count_checks"])
    checks.update({
        "consumer_boundary_45_is_45": len(fcb) == EXPECTED_CONSUMER_BOUNDARY,
        "total_is_310": len(files) == 265 + EXPECTED_CONSUMER_BOUNDARY,
        "frozen_265_aggregate_equals_prior_pin": agg_265 == EXPECTED_FROZEN_265_AGGREGATE,
        "consumer_boundary_45_aggregate_equals_pin": agg_cb == EXPECTED_CONSUMER_BOUNDARY_45_AGGREGATE,
        "frozen_310_aggregate_equals_pin": agg_310 == EXPECTED_FROZEN_310_AGGREGATE,
    })
    return {
        "record_type": "IAAS_EXECUTION_LAYER_CB_FINAL_FROZEN_310_SNAPSHOT",
        "captured_at_utc": C.iso_utc(),
        "total_files": len(files),
        "total_bytes": sum(x["bytes"] for x in files),
        "aggregate_sha256": agg_310,
        "frozen_265_aggregate_sha256": agg_265,
        "frozen_224_aggregate_sha256": s265.get("frozen_224_aggregate_sha256"),
        "frozen_186_aggregate_sha256": s265.get("frozen_186_aggregate_sha256"),
        "consumer_boundary_45_aggregate_sha256": agg_cb,
        "frozen_224_matches_previous_pin": s265.get("frozen_224_matches_previous_pin"),
        "frozen_186_matches_previous_pin": s265.get("frozen_186_matches_previous_pin"),
        "trust_closure_41_matches_previous_pin": s265.get("trust_closure_41_matches_previous_pin"),
        "groups": groups,
        "group_count_checks": checks,
        "files": files,
    }


def compare_310(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    b = {f["rel_to_downloads"]: f for f in before.get("files", [])}
    a = {f["rel_to_downloads"]: f for f in after.get("files", [])}
    changed = sorted(k for k in b if k in a and b[k]["sha256"] != a[k]["sha256"])
    missing = sorted(k for k in b if k not in a)
    added = sorted(k for k in a if k not in b)
    identical = (not changed and not missing and not added
                 and before.get("aggregate_sha256") == after.get("aggregate_sha256")
                 and before.get("total_files") == after.get("total_files"))
    return {"identical": identical, "changed": changed, "missing": missing, "added": added,
            "before_total_files": before.get("total_files"), "after_total_files": after.get("total_files"),
            "before_aggregate_sha256": before.get("aggregate_sha256"),
            "after_aggregate_sha256": after.get("aggregate_sha256"),
            "before_frozen_186_aggregate_sha256": before.get("frozen_186_aggregate_sha256"),
            "after_frozen_186_aggregate_sha256": after.get("frozen_186_aggregate_sha256"),
            "before_frozen_224_aggregate_sha256": before.get("frozen_224_aggregate_sha256"),
            "after_frozen_224_aggregate_sha256": after.get("frozen_224_aggregate_sha256"),
            "before_frozen_265_aggregate_sha256": before.get("frozen_265_aggregate_sha256"),
            "after_frozen_265_aggregate_sha256": after.get("frozen_265_aggregate_sha256"),
            "before_consumer_boundary_45_aggregate_sha256": before.get("consumer_boundary_45_aggregate_sha256"),
            "after_consumer_boundary_45_aggregate_sha256": after.get("consumer_boundary_45_aggregate_sha256")}


def run_after() -> dict[str, Any]:
    """Compare the current frozen 310 originals with the --before snapshot and write the proof file."""
    before, err, _s, _b = C.load_json_strict(BEFORE_PATH)
    if err or not isinstance(before, dict):
        raise RuntimeError(f"BEFORE_SNAPSHOT_UNREADABLE:{err}")
    after = snapshot_310()
    cmp = compare_310(before, after)
    proof = {
        "record_type": "IAAS_EXECUTION_LAYER_CB_FINAL_FROZEN_310_UNCHANGED_PROOF",
        "generated_at_utc": C.iso_utc(),
        "protected_frozen_originals": 310,
        "scope": {
            "FROZEN_112": "frozen baseline (68 product + 44 verification tools)",
            "V100_30": "downloads/iaas-execution-layer-01/ v1.0.0 originals",
            "R1_35": "downloads/iaas-execution-layer-r1/ R1 originals",
            "TRACK_A_9": "downloads/iaas-track-a-early-interop-20261228/ Track A originals",
            "R1_REMED_38": "downloads/iaas-execution-layer-r1-remed/ v1.2.0-remed originals (byte copy only)",
            "TRUST_CLOSURE_41": "downloads/iaas-execution-layer-trust-closure-01/ v1.2.1 trust-closure originals (byte copy only)",
            "CONSUMER_BOUNDARY_45": "downloads/iaas-execution-layer-consumer-boundary-01/ v1.3.0 consumer-boundary originals (byte copy only)",
        },
        "pins": {
            "frozen_186": EXPECTED_FROZEN_186_AGGREGATE,
            "frozen_224": EXPECTED_FROZEN_224_AGGREGATE,
            "trust_closure_41": EXPECTED_TRUST_CLOSURE_41_AGGREGATE,
            "frozen_265": EXPECTED_FROZEN_265_AGGREGATE,
            "consumer_boundary_45": EXPECTED_CONSUMER_BOUNDARY_45_AGGREGATE,
            "frozen_310": EXPECTED_FROZEN_310_AGGREGATE,
        },
        "before": {"total_files": before["total_files"], "total_bytes": before["total_bytes"],
                   "aggregate_sha256": before["aggregate_sha256"],
                   "frozen_186_aggregate_sha256": before.get("frozen_186_aggregate_sha256"),
                   "frozen_224_aggregate_sha256": before.get("frozen_224_aggregate_sha256"),
                   "frozen_265_aggregate_sha256": before.get("frozen_265_aggregate_sha256"),
                   "consumer_boundary_45_aggregate_sha256": before.get("consumer_boundary_45_aggregate_sha256"),
                   "groups": before["groups"]},
        "after": {"total_files": after["total_files"], "total_bytes": after["total_bytes"],
                  "aggregate_sha256": after["aggregate_sha256"],
                  "frozen_186_aggregate_sha256": after.get("frozen_186_aggregate_sha256"),
                  "frozen_224_aggregate_sha256": after.get("frozen_224_aggregate_sha256"),
                  "frozen_265_aggregate_sha256": after.get("frozen_265_aggregate_sha256"),
                  "consumer_boundary_45_aggregate_sha256": after.get("consumer_boundary_45_aggregate_sha256"),
                  "groups": after["groups"]},
        "comparison": cmp,
        "unchanged": bool(cmp["identical"] and all(after["group_count_checks"].values())
                          and before.get("frozen_224_matches_previous_pin") is True
                          and before.get("frozen_186_matches_previous_pin") is True
                          and before.get("trust_closure_41_matches_previous_pin") is True),
        "after_group_count_checks": after["group_count_checks"],
        "method": ("python3 -I -B -S; per-file SHA-256 of the 310 frozen originals (265 previously frozen + "
                   "45 Consumer-Boundary v1.3.0 files) before any CB-FINAL-PATCH-01 edit and after the final "
                   "test run; no file under the frozen directories was opened for writing."),
    }
    C.safe_write_json(PROOF_PATH, proof)
    return proof


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="frozen 310-file protection snapshot")
    ap.add_argument("--before", action="store_true")
    ap.add_argument("--after", action="store_true")
    args = ap.parse_args(argv)
    if args.before:
        C.TMP_ROOT.mkdir(parents=True, exist_ok=True)
        snap = snapshot_310()
        C.safe_write_json(BEFORE_PATH, snap)
        print(json.dumps({"wrote": str(BEFORE_PATH), "total_files": snap["total_files"],
                          "total_bytes": snap["total_bytes"],
                          "aggregate_sha256": snap["aggregate_sha256"],
                          "frozen_265_aggregate_sha256": snap["frozen_265_aggregate_sha256"],
                          "consumer_boundary_45_aggregate_sha256": snap["consumer_boundary_45_aggregate_sha256"],
                          "groups": snap["groups"], "checks": snap["group_count_checks"]},
                         ensure_ascii=False, indent=2))
        return 0 if all(snap["group_count_checks"].values()) else 1
    if args.after:
        try:
            proof = run_after()
        except Exception as exc:
            print(json.dumps({"error": f"{type(exc).__name__}:{exc}"}, ensure_ascii=False))
            return 1
        print(json.dumps({"wrote": str(PROOF_PATH), "unchanged": proof["unchanged"],
                          "comparison": proof["comparison"], "checks": proof["after_group_count_checks"]},
                         ensure_ascii=False, indent=2))
        return 0 if proof["unchanged"] else 1
    ap.print_help()
    return 64


if __name__ == "__main__":
    raise SystemExit(main())
