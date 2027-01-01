#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS-EXECUTION-LAYER-R1-TRUST-CLOSURE-01 — frozen 224-file protection snapshot.

The 224 frozen originals must stay byte-identical through this trust-closure work:
  * 112 frozen baseline files (product 68 + verification tools 44)
  *  30 execution-layer v1.0.0 files  (downloads/iaas-execution-layer-01/)
  *  35 execution-layer R1 files      (downloads/iaas-execution-layer-r1/)
  *   9 Track A early-interop files   (downloads/iaas-track-a-early-interop-20261228/)
  *  38 R1-REMED v1.2.0-remed files   (downloads/iaas-execution-layer-r1-remed/)

The first 186 files are the previously frozen set (aggregate pin
6902d04bd80a552c507b3906197f2f6acb56d14e6d738e4e6e1263b583158066); the 38
R1-REMED files are this track's read-only base copy (remediation is done on a
byte copy in downloads/iaas-execution-layer-trust-closure-01/).

Usage (python3 -I -B -S):
  frozen_224_snapshot.py --before   -> writes <TMP_ROOT>/frozen_224_before.json
  frozen_224_snapshot.py --after    -> compares with before, writes
                                       <OUT_DIR>/frozen-224-unchanged-proof.json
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

R1_DIR = C.DOWNLOADS / "iaas-execution-layer-r1"
TRACK_A_DIR = C.DOWNLOADS / "iaas-track-a-early-interop-20261228"
R1_REMED_DIR = C.DOWNLOADS / "iaas-execution-layer-r1-remed"
EXPECTED_R1 = 35
EXPECTED_TRACK_A = 9
EXPECTED_R1_REMED = 38
EXPECTED_FROZEN_186_AGGREGATE = "6902d04bd80a552c507b3906197f2f6acb56d14e6d738e4e6e1263b583158066"
BEFORE_PATH = C.TMP_ROOT / "frozen_224_before.json"
PROOF_PATH = C.OUT_DIR / "frozen-224-unchanged-proof.json"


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


def snapshot_224() -> dict[str, Any]:
    s112 = C.frozen_baseline_snapshot()
    s30 = C.layer_v100_snapshot()
    f112 = [dict(group="FROZEN_112", rel_to_downloads=f["rel_to_downloads"], bytes=f["bytes"], sha256=f["sha256"])
            for f in s112["files"]]
    f30 = [dict(group="V100_30", rel_to_downloads=f["rel_to_downloads"], bytes=f["bytes"], sha256=f["sha256"])
           for f in s30["files"]]
    fr1 = _dir_snapshot(R1_DIR, "R1_35")
    fta = _dir_snapshot(TRACK_A_DIR, "TRACK_A_9")
    frem = _dir_snapshot(R1_REMED_DIR, "R1_REMED_38")
    frozen_186 = f112 + f30 + fr1 + fta
    files = frozen_186 + frem
    agg_186 = _aggregate(frozen_186)
    groups = {
        "FROZEN_112": {"count": len(f112), "bytes": sum(x["bytes"] for x in f112), "aggregate_sha256": _aggregate(f112)},
        "V100_30": {"count": len(f30), "bytes": sum(x["bytes"] for x in f30), "aggregate_sha256": _aggregate(f30)},
        "R1_35": {"count": len(fr1), "bytes": sum(x["bytes"] for x in fr1), "aggregate_sha256": _aggregate(fr1)},
        "TRACK_A_9": {"count": len(fta), "bytes": sum(x["bytes"] for x in fta), "aggregate_sha256": _aggregate(fta)},
        "R1_REMED_38": {"count": len(frem), "bytes": sum(x["bytes"] for x in frem), "aggregate_sha256": _aggregate(frem)},
    }
    return {
        "record_type": "IAAS_EXECUTION_LAYER_TRUST_CLOSURE_FROZEN_224_SNAPSHOT",
        "captured_at_utc": C.iso_utc(),
        "total_files": len(files),
        "total_bytes": sum(x["bytes"] for x in files),
        "aggregate_sha256": _aggregate(files),
        "frozen_186_aggregate_sha256": agg_186,
        "frozen_186_matches_previous_pin": agg_186 == EXPECTED_FROZEN_186_AGGREGATE,
        "groups": groups,
        "group_count_checks": {
            "frozen_112_is_112": len(f112) == 112,
            "v100_30_is_30": len(f30) == 30,
            "r1_35_is_35": len(fr1) == EXPECTED_R1,
            "track_a_9_is_9": len(fta) == EXPECTED_TRACK_A,
            "r1_remed_38_is_38": len(frem) == EXPECTED_R1_REMED,
            "total_is_224": len(files) == 224,
            "frozen_186_aggregate_equals_prior_pin": agg_186 == EXPECTED_FROZEN_186_AGGREGATE,
        },
        "files": files,
    }


def compare_224(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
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
            "after_aggregate_sha256": after.get("aggregate_sha256")}


def run_after() -> dict[str, Any]:
    """Compare the current frozen 224 originals with the --before snapshot and write the proof file."""
    before, err, _s, _b = C.load_json_strict(BEFORE_PATH)
    if err or not isinstance(before, dict):
        raise RuntimeError(f"BEFORE_SNAPSHOT_UNREADABLE:{err}")
    after = snapshot_224()
    cmp = compare_224(before, after)
    proof = {
        "record_type": "IAAS_EXECUTION_LAYER_TRUST_CLOSURE_FROZEN_224_UNCHANGED_PROOF",
        "generated_at_utc": C.iso_utc(),
        "protected_frozen_originals": 224,
        "scope": {
            "FROZEN_112": "frozen baseline (68 product + 44 verification tools)",
            "V100_30": "downloads/iaas-execution-layer-01/ v1.0.0 originals",
            "R1_35": "downloads/iaas-execution-layer-r1/ R1 originals",
            "TRACK_A_9": "downloads/iaas-track-a-early-interop-20261228/ Track A originals",
            "R1_REMED_38": "downloads/iaas-execution-layer-r1-remed/ v1.2.0-remed originals (byte copy only)",
        },
        "previous_frozen_186_pin": EXPECTED_FROZEN_186_AGGREGATE,
        "before": {"total_files": before["total_files"], "total_bytes": before["total_bytes"],
                   "aggregate_sha256": before["aggregate_sha256"],
                   "frozen_186_aggregate_sha256": before.get("frozen_186_aggregate_sha256"),
                   "groups": before["groups"]},
        "after": {"total_files": after["total_files"], "total_bytes": after["total_bytes"],
                  "aggregate_sha256": after["aggregate_sha256"],
                  "frozen_186_aggregate_sha256": after.get("frozen_186_aggregate_sha256"),
                  "groups": after["groups"]},
        "comparison": cmp,
        "unchanged": bool(cmp["identical"] and all(after["group_count_checks"].values())
                          and before.get("frozen_186_matches_previous_pin") is True),
        "after_group_count_checks": after["group_count_checks"],
        "method": ("python3 -I -B -S; per-file SHA-256 of the 224 frozen originals before any trust-closure "
                   "edit and after the final test run; no file under the frozen directories (186 original "
                   "set + 38 R1-REMED base copy) was opened for writing."),
    }
    C.safe_write_json(PROOF_PATH, proof)
    return proof


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="frozen 224-file protection snapshot")
    ap.add_argument("--before", action="store_true")
    ap.add_argument("--after", action="store_true")
    args = ap.parse_args(argv)
    if args.before:
        snap = snapshot_224()
        C.safe_write_json(BEFORE_PATH, snap)
        print(json.dumps({"wrote": str(BEFORE_PATH), "total_files": snap["total_files"],
                          "aggregate_sha256": snap["aggregate_sha256"],
                          "frozen_186_aggregate_sha256": snap["frozen_186_aggregate_sha256"],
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
