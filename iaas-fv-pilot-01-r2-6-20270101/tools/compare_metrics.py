#!/usr/bin/env python3
"""IAAS-FV-PILOT-01 — 배포 metrics.json 과 재실행 metrics.json 의 결정적 지표 대조."""
from __future__ import annotations

import json
import sys

KEYS = [
    ("techniques", "A_unit_tests", "detected_count"),
    ("techniques", "A_unit_tests", "normal_false_positives"),
    ("techniques", "A_unit_tests", "defect_failing_tests"),
    ("techniques", "B_hypothesis", "detected_count"),
    ("techniques", "B_hypothesis", "normal_false_positives"),
    ("techniques", "B_hypothesis", "defect_failing_tests"),
    ("techniques", "B_hypothesis", "collapsed_counterexamples"),
    ("techniques", "B_hypothesis", "reproducibility"),
    ("techniques", "C_z3", "normal_proved"),
    ("techniques", "C_z3", "defect_counterexamples"),
    ("techniques", "C_z3", "replay_confirmed"),
    ("techniques", "C_z3", "faithfulness_samples"),
    ("techniques", "C_z3", "faithfulness_mismatches"),
    ("techniques", "C_z3", "reproducibility_cross_process_identical"),
    ("techniques", "D_mutations", "selected_mutants"),
    ("techniques", "D_mutations", "operators_injected"),
    ("techniques", "D_mutations", "equivalent_bounded"),
    ("techniques", "D_mutations", "non_equivalent"),
    ("techniques", "D_mutations", "A_killed"),
    ("techniques", "D_mutations", "B_killed"),
    ("techniques", "D_mutations", "B_plus_C_killed"),
    ("techniques", "E_icontract_crosshair", "icontract_normal_violations"),
    ("techniques", "E_icontract_crosshair", "icontract_defect_targets_with_violation"),
    ("techniques", "E_icontract_crosshair", "crosshair_defect_counterexamples"),
    ("techniques", "E_icontract_crosshair", "crosshair_normal_errors"),
    ("techniques", "E_icontract_crosshair", "crosshair_normal_confirmed"),
    ("techniques", "E_icontract_crosshair", "crosshair_verdict"),
    ("techniques", "E_icontract_crosshair", "ruff_isolated_findings"),
    ("techniques", "E_icontract_crosshair", "ruff_default_findings"),
    ("techniques", "E_icontract_crosshair", "mypy_errors"),
    ("techniques", "E_icontract_crosshair", "r26_original_unchanged"),
    ("code_size", "total_lines"),
    ("frozen_originals", "verdict"),
    ("frozen_originals", "baseline_905_identical"),
    ("frozen_originals", "frozen_originals_modified"),
]


def get(d: dict, path: tuple[str, ...]):
    cur = d
    for k in path:
        if not isinstance(cur, dict) or k not in cur:
            return "<missing>"
        cur = cur[k]
    return cur


def main() -> int:
    shipped = json.load(open(sys.argv[1], encoding="utf-8"))
    fresh = json.load(open(sys.argv[2], encoding="utf-8"))
    diffs = []
    for path in KEYS:
        a = get(shipped, path)
        b = get(fresh, path)
        if a != b:
            diffs.append({"field": ".".join(path), "shipped": a, "fresh": b})
    print(f"compare_metrics: fields={len(KEYS)} diffs={len(diffs)}")
    for d in diffs:
        print("  DIFF", d)
    print("COMPARE_METRICS:", "PASS" if not diffs else "FAIL")
    return 0 if not diffs else 1


if __name__ == "__main__":
    sys.exit(main())
