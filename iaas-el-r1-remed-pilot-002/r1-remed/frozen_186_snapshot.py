#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS-EXECUTION-LAYER-R1-REMED — frozen 186-file protection snapshot (142 + R1 35 + Track A 9).

The 186 frozen originals must stay byte-identical through this remediation:
  * 112 frozen baseline files (product 68 + verification tools 44)
  *  30 execution-layer v1.0.0 files  (downloads/iaas-execution-layer-01/)
  *  35 execution-layer R1 files      (downloads/iaas-execution-layer-r1/)
  *   9 Track A early-interop files   (downloads/iaas-track-a-early-interop-20261228/)

Usage (python3 -I -B -S):
  frozen_186_snapshot.py --before   -> writes <TMP_ROOT>/frozen_186_before.json
  frozen_186_snapshot.py --after    -> compares with before, writes
                                       <OUT_DIR>/frozen-186-unchanged-proof.json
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
EXPECTED_R1 = 35
EXPECTED_TRACK_A = 9
BEFORE_PATH = C.TMP_ROOT / "frozen_186_before.json"
PROOF_PATH = C.OUT_DIR / "frozen-186-unchanged-proof.json"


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


def snapshot_186() -> dict[str, Any]:
    s112 = C.frozen_baseline_snapshot()
    s30 = C.layer_v100_snapshot()
    f112 = [dict(group="FROZEN_112", rel_to_downloads=f["rel_to_downloads"], bytes=f["bytes"], sha256=f["sha256"])
            for f in s112["files"]]
    f30 = [dict(group="V100_30", rel_to_downloads=f["rel_to_downloads"], bytes=f["bytes"], sha256=f["sha256"])
           for f in s30["files"]]
    fr1 = _dir_snapshot(R1_DIR, "R1_35")
    fta = _dir_snapshot(TRACK_A_DIR, "TRACK_A_9")
    files = f112 + f30 + fr1 + fta
    groups = {
        "FROZEN_112": {"count": len(f112), "bytes": sum(x["bytes"] for x in f112), "aggregate_sha256": _aggregate(f112)},
        "V100_30": {"count": len(f30), "bytes": sum(x["bytes"] for x in f30), "aggregate_sha256": _aggregate(f30)},
        "R1_35": {"count": len(fr1), "bytes": sum(x["bytes"] for x in fr1), "aggregate_sha256": _aggregate(fr1)},
        "TRACK_A_9": {"count": len(fta), "bytes": sum(x["bytes"] for x in fta), "aggregate_sha256": _aggregate(fta)},
    }
    return {
        "record_type": "IAAS_EXECUTION_LAYER_R1_REMED_FROZEN_186_SNAPSHOT",
        "captured_at_utc": C.iso_utc(),
        "total_files": len(files),
        "total_bytes": sum(x["bytes"] for x in files),
        "aggregate_sha256": _aggregate(files),
        "groups": groups,
        "group_count_checks": {
            "frozen_112_is_112": len(f112) == 112,
            "v100_30_is_30": len(f30) == 30,
            "r1_35_is_35": len(fr1) == EXPECTED_R1,
            "track_a_9_is_9": len(fta) == EXPECTED_TRACK_A,
            "total_is_186": len(files) == 186,
        },
        "files": files,
    }


def compare_186(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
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
    """Compare the current frozen 186 originals with the --before snapshot and write the proof file."""
    before, err, _s, _b = C.load_json_strict(BEFORE_PATH)
    if err or not isinstance(before, dict):
        raise RuntimeError(f"BEFORE_SNAPSHOT_UNREADABLE:{err}")
    after = snapshot_186()
    cmp = compare_186(before, after)
    proof = {
        "record_type": "IAAS_EXECUTION_LAYER_R1_REMED_FROZEN_186_UNCHANGED_PROOF",
        "generated_at_utc": C.iso_utc(),
        "protected_frozen_originals": 186,
        "scope": {"FROZEN_112": "frozen baseline (68 product + 44 verification tools)",
                  "V100_30": "downloads/iaas-execution-layer-01/ v1.0.0 originals",
                  "R1_35": "downloads/iaas-execution-layer-r1/ R1 originals",
                  "TRACK_A_9": "downloads/iaas-track-a-early-interop-20261228/ Track A originals"},
        "before": {"total_files": before["total_files"], "total_bytes": before["total_bytes"],
                   "aggregate_sha256": before["aggregate_sha256"], "groups": before["groups"]},
        "after": {"total_files": after["total_files"], "total_bytes": after["total_bytes"],
                  "aggregate_sha256": after["aggregate_sha256"], "groups": after["groups"]},
        "comparison": cmp,
        "unchanged": cmp["identical"] and all(after["group_count_checks"].values()),
        "after_group_count_checks": after["group_count_checks"],
        "method": ("python3 -I -B -S; per-file SHA-256 of the 186 frozen originals before any remediation write "
                   "and after the final test run; no file under the frozen directories was opened for writing."),
    }
    C.safe_write_json(PROOF_PATH, proof)
    return proof


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="frozen 186-file protection snapshot")
    ap.add_argument("--before", action="store_true")
    ap.add_argument("--after", action="store_true")
    args = ap.parse_args(argv)
    if args.before:
        snap = snapshot_186()
        C.safe_write_json(BEFORE_PATH, snap)
        print(json.dumps({"wrote": str(BEFORE_PATH), "total_files": snap["total_files"],
                          "aggregate_sha256": snap["aggregate_sha256"],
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
