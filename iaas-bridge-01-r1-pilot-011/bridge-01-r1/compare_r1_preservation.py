#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""REB-H (R1) — before/after preserved-asset comparison (read-only).

Compares preservation-before.json and preservation-after.json:
  * managed preservation 526 (6 subsets)
  * historical extras 51 (R4 39 + EXEC-PRE R1 9 + C1 3)
  * original REB-01 21 files
all must be identical before == after (changed/missing/added = 0/0/0).
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

sys.dont_write_bytecode = True
KST = timezone(timedelta(hours=9))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--before", required=True)
    ap.add_argument("--after", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    before = json.loads(Path(args.before).read_text(encoding="utf-8"))
    after = json.loads(Path(args.after).read_text(encoding="utf-8"))
    sets_out = {}
    total_changed = total_missing = total_added = 0
    for name in before["sets"]:
        b_map = {f["path"]: (f["bytes"], f["sha256"]) for f in before["sets"][name]["files"]}
        a_map = {f["path"]: (f["bytes"], f["sha256"]) for f in after["sets"].get(name, {}).get("files", [])}
        changed = sorted(p for p in b_map if p in a_map and b_map[p] != a_map[p])
        missing = sorted(p for p in b_map if p not in a_map)
        added = sorted(p for p in a_map if p not in b_map)
        total_changed += len(changed)
        total_missing += len(missing)
        total_added += len(added)
        sets_out[name] = {
            "before_entries": len(b_map), "after_entries": len(a_map),
            "before_bytes": sum(v[0] or 0 for v in b_map.values()),
            "after_bytes": sum(v[0] or 0 for v in a_map.values()),
            "before_aggregate_sha256": before["sets"][name].get("aggregate_sha256"),
            "after_aggregate_sha256": after["sets"].get(name, {}).get("aggregate_sha256"),
            "identical": (not changed and not missing and not added and len(b_map) > 0
                          and before["sets"][name].get("aggregate_sha256")
                          == after["sets"].get(name, {}).get("aggregate_sha256")),
            "changed_count": len(changed), "missing_count": len(missing), "added_count": len(added),
            "changed_sample": changed[:5], "missing_sample": missing[:5], "added_sample": added[:5],
        }
    managed_sets = ("preserved_361", "legacy_26", "readiness01_19", "r1_36", "r2_41", "r3_43")
    hist_sets = ("readiness_r4_39", "exec_pre_r1_9", "c1_feasibility_3")
    managed_b = {"entries": sum(sets_out[s]["before_entries"] for s in managed_sets),
                 "bytes": sum(sets_out[s]["before_bytes"] for s in managed_sets)}
    managed_a = {"entries": sum(sets_out[s]["after_entries"] for s in managed_sets),
                 "bytes": sum(sets_out[s]["after_bytes"] for s in managed_sets)}
    hist_b = {"entries": sum(sets_out[s]["before_entries"] for s in hist_sets),
              "bytes": sum(sets_out[s]["before_bytes"] for s in hist_sets)}
    hist_a = {"entries": sum(sets_out[s]["after_entries"] for s in hist_sets),
              "bytes": sum(sets_out[s]["after_bytes"] for s in hist_sets)}
    all_identical = (total_changed == 0 and total_missing == 0 and total_added == 0
                     and all(v["identical"] for v in sets_out.values()))
    out = {
        "record_type": "IAAS_REAL_EXECUTION_BRIDGE_01_R1_PRESERVATION_COMPARISON",
        "schema": "reb.r1.preservation-comparison.1",
        "generated_at_kst": datetime.now(KST).isoformat(timespec="seconds"),
        "before_captured_at_kst": before.get("captured_at_kst"),
        "after_captured_at_kst": after.get("captured_at_kst"),
        "comparison_rule": "FULL_VS_FULL_PER_FILE_SHA256",
        "all_identical": all_identical,
        "total_changed": total_changed, "total_missing": total_missing, "total_added": total_added,
        "managed_526_before": managed_b, "managed_526_after": managed_a,
        "managed_526_identical": managed_b == managed_a == {"entries": 526, "bytes": 24682815},
        "historical_51_before": hist_b, "historical_51_after": hist_a,
        "historical_51_identical": hist_b == hist_a and hist_b["entries"] == 51,
        "bridge01_21_before": {"entries": sets_out["bridge01_21"]["before_entries"],
                               "bytes": sets_out["bridge01_21"]["before_bytes"]},
        "bridge01_21_identical": sets_out["bridge01_21"]["identical"],
        "total_compared_entries": sum(v["before_entries"] for v in sets_out.values()),
        "sets": sets_out,
    }
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"all_identical": all_identical, "managed_526_identical": out["managed_526_identical"],
                      "historical_51_identical": out["historical_51_identical"],
                      "bridge01_21_identical": out["bridge01_21_identical"],
                      "total_changed": total_changed, "total_missing": total_missing, "total_added": total_added,
                      "total_compared_entries": out["total_compared_entries"]}, ensure_ascii=False))
    return 0 if all_identical else 1


if __name__ == "__main__":
    raise SystemExit(main())
