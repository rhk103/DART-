#!/usr/bin/env python3
"""IAAS-FV-PILOT-01 — 00-MANIFEST.json 및 SHA256SUMS.txt 생성."""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = "00-MANIFEST.json"
SUMS = "SHA256SUMS.txt"
SKIP_DIRS = {"__pycache__", ".pytest_cache", ".hypothesis", ".mypy_cache", ".ruff_cache"}


def sha256_file(p: str) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def list_files(root: str, exclude: set[str]) -> list[str]:
    out = []
    for dp, dn, fns in os.walk(root):
        dn[:] = sorted(d for d in dn if d not in SKIP_DIRS)
        for fn in sorted(fns):
            rel = os.path.relpath(os.path.join(dp, fn), root).replace(os.sep, "/")
            if rel in exclude:
                continue
            out.append(rel)
    return sorted(out)


def main() -> int:
    existing_dirs = [d for d in SKIP_DIRS if os.path.isdir(os.path.join(HERE, d))]
    if existing_dirs:
        print("WARNING: transient dirs present:", existing_dirs)

    required = [
        "REPORT.md",
        "metrics.json",
        "fv_models.py",
        "fv_spec.py",
        "fv_inputs.py",
        "fv_runtime.py",
        "fv_contracts.py",
        "test_baseline_unit.py",
        "test_hypothesis.py",
        "verify_z3.py",
        "run_mutations.py",
        "run_crosshair_icontract.py",
        "run_measure.py",
        "verify_all.sh",
        "ruff_mypy_r26_copy_summary.txt",
        "results/baseline_unit.json",
        "results/hypothesis.json",
        "results/z3_results.json",
        "results/mutations.json",
        "results/crosshair_icontract_results.json",
        "results/ruff_mypy_r26_copy.json",
        "results/frozen_pre.json",
        "results/frozen_post.json",
        "results/frozen_compare.json",
        "results/sensitive_scan.json",
    ]
    missing_required = [r for r in required if not os.path.isfile(os.path.join(HERE, r))]

    files = list_files(HERE, {MANIFEST, SUMS})
    inventory = []
    for rel in files:
        full = os.path.join(HERE, rel)
        inventory.append({"path": rel, "bytes": os.path.getsize(full), "sha256": sha256_file(full)})

    metrics = json.load(open(os.path.join(HERE, "metrics.json"), encoding="utf-8"))
    frozen = json.load(open(os.path.join(HERE, "results", "frozen_compare.json"), encoding="utf-8"))
    scan = json.load(open(os.path.join(HERE, "results", "sensitive_scan.json"), encoding="utf-8"))

    manifest = {
        "record_type": "IAAS_FV_PILOT_01_MANIFEST",
        "work_unit": "IAAS-FV-PILOT-01",
        "title": "IAAS-FV-PILOT-01 R2.6 격리 실증 — Python 정형 검증·자동 반례 탐색·변이 테스트 효과 비교",
        "generated_at_local": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "baseline": {
            "name": "IAAS C1 R2.6 (Pilot-028)",
            "commit": "409b10b1caedf75c0f6ace8aa94812b974f96b96",
            "package_dir": "downloads/iaas-c1-r2-6-output-measurement-integrity-20270101",
            "verify_r2_6_integrated_sha256": "bed3d8d5137eb3211e319f661eabe59c0cb4467922efb770c71522ba57b60f00",
            "proposal": "iaas-interop/inbox/IAAS-FV-PILOT-01-PROPOSAL-v14.20/reply-raw.txt (sha256 aa0fe008ba6e94e7b267d9c2bda750059d8bee459f28039a78a4724734183870)",
        },
        "boundary": {
            "approval_issued": False,
            "real_execution_layer_ready": False,
            "pre_a": "NOT_RUN",
            "hk_d7": "NOT_ISSUED",
            "real_663": "NOT_RUN",
            "d03_isolated": True,
            "d03_mixed": False,
            "iaas_only": True,
            "frozen_originals_modified": bool(frozen.get("frozen_originals_modified")),
            "frozen_verdict": frozen.get("verdict"),
            "frozen_pre_iaas_roots": frozen.get("pre_iaas_roots"),
            "frozen_new_roots_since_pre": frozen.get("new_roots_since_pre"),
            "sensitive_scan_verdict": scan.get("verdict"),
            "sensitive_scan_hits": scan.get("hit_count"),
            "external_network": "pip 설치(PyPI) 외 외부 API 호출 없음",
            "r2_6_original_executed": False,
            "r2_6_original_touched": False,
        },
        "deliverable_check": {
            "required": required,
            "missing": missing_required,
            "all_present": not missing_required,
        },
        "summary_metrics": {
            "A_unit_detected": f"{metrics['techniques']['A_unit_tests']['detected_count']}/10",
            "B_hypothesis_detected": f"{metrics['techniques']['B_hypothesis']['detected_count']}/10",
            "C_z3_counterexamples": f"{metrics['techniques']['C_z3']['defect_counterexamples']}/10",
            "D_mutants": metrics["techniques"]["D_mutations"]["selected_mutants"],
            "D_mutants_killed_A": metrics["techniques"]["D_mutations"]["A_killed"],
            "D_mutants_killed_B_plus_C": metrics["techniques"]["D_mutations"]["B_plus_C_killed"],
            "E_icontract_detected": f"{metrics['techniques']['E_icontract_crosshair']['icontract_defect_targets_with_violation']}/10",
            "E_crosshair_detected": f"{metrics['techniques']['E_icontract_crosshair']['crosshair_defect_counterexamples']}/10",
            "F_lean4_nagini": "NOT_RUN",
        },
        "file_count": len(inventory),
        "total_bytes": sum(x["bytes"] for x in inventory),
        "files": inventory,
    }
    with open(os.path.join(HERE, MANIFEST), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)

    sum_files = list_files(HERE, {SUMS})
    lines = [f"{sha256_file(os.path.join(HERE, rel))}  {rel}" for rel in sum_files]
    with open(os.path.join(HERE, SUMS), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"manifest files={len(inventory)} bytes={manifest['total_bytes']} sha256sums={len(lines)} missing_required={missing_required}")
    return 0 if not missing_required else 1


if __name__ == "__main__":
    sys.exit(main())
