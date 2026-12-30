#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Runs ONE synthetic integrated pipeline trial (EX-08-grade single flow, R8.1) and writes
the trial artifact (pipeline summary + synthetic evidence + sealed receipt).

Synthetic only: no approval issued, no real execution, no network.
--output-root is REQUIRED and force-checked via bridge_output_guard before any write.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

sys.dont_write_bytecode = True
R8_1_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r8-1")
sys.path.insert(0, str(R8_1_DIR))
sys.path.insert(0, "/workspace/downloads/iaas-execution-layer-cb-final-01")

import bridge_approval as APPR          # noqa: E402
import bridge_boundary as BND           # noqa: E402
import bridge_command_pins as CPINS     # noqa: E402
import bridge_phase_evidence as PHE     # noqa: E402
import bridge_pipeline as PIPE          # noqa: E402
import bridge_output_guard as GRD       # noqa: E402
import iaas_exec_common as C            # noqa: E402

KST = timezone(timedelta(hours=9))
TRIAL_TMP = "/workspace/.tmp/iaas_bridge_01_r8_1/trial"
CAND_AGG = "3a349c05df097313f7d4b7a0c8b932b5f2e1c7f269f206f17c5a864e492d4182"


def main(argv: list[str] | None = None) -> int:
    def extra(ap):
        ap.add_argument("--out", default=str(R8_1_DIR / "synthetic-pipeline-trial.json"))
    args, root = GRD.require_cli_output_root(argv, extra_parser=extra)
    tmp = Path(TRIAL_TMP)
    if tmp.exists():
        shutil.rmtree(tmp)
    try:
        exec_id = "EXEC-SYNTH-TRIAL-R8.1"
        now = datetime.now(timezone.utc)
        preview = BND.build_synthetic_boundary(exec_id, bridge_tmp_root=TRIAL_TMP, bridge_out_dir=str(R8_1_DIR))
        work_dir = preview.temp_root + "/work"
        result_slot = preview.output_root + "/results/result.json"
        pin = CPINS.build_candidate_command_pin(
            candidate_id="synthetic_candidate", candidate_version="0.0.1-synthetic",
            script_path=str(R8_1_DIR / "bridge_test_child.py"), work_dir=work_dir,
            result_slot_path=result_slot,
            child_args=["--mode", "emit_result", "--file", result_slot, "--execution-id", exec_id],
            write_policy={"mode": "BOUNDED_FILE_WRITE", "max_file_bytes": 65536})
        env_id = f"SYNTH_SANDBOX_ENV:{exec_id}"
        pre_a = PHE.build_pre_a_evidence(
            execution_id=exec_id, candidate_id="synthetic_candidate",
            candidate_aggregate_sha256=CAND_AGG, execution_environment=env_id,
            completed_at_utc=PHE.utc_iso(now - timedelta(seconds=150)))
        rec = {
            "record_type": "IAAS_APPROVAL_RECORD",
            "approval_unit_id": APPR.DEFAULT_APPROVAL_UNIT,
            "approval_record_id": "SYNTH-TRIAL-APPROVAL-R8.1",
            "execution_id": exec_id,
            "approval_status": "APPROVED", "approved_by": "HK",
            "approval_channel": "HK_APPROVAL_CHANNEL_PRIMARY",
            "approval_reference": "BRIDGE-01-R8.1 synthetic trial reference (not an issued approval)",
            "approved_at_kst": now.astimezone(KST).isoformat(timespec="seconds"),
            "expires_at_kst": (now + timedelta(hours=1)).astimezone(KST).isoformat(timespec="seconds"),
            "manifest_sha256": C.REF_MANIFEST_SHA256, "baseline_pins_sha256": C.REF_BASELINE_PINS_SHA256,
            "expected_ids_sha256": C.REF_EXPECTED_IDS_SHA256,
            "additional_registry_sha256": C.REF_EMPTY_ADDITIONAL_SHA256,
            "authorized_actions": ["INDEPENDENT_OFFLINE_EXECUTION"],
            "prohibited_actions": ["NETWORK_ACCESS", "ACTUAL_DEPLOYMENT", "AUTOMATIC_RETRY"],
            "authorized_candidates": [{"candidate_id": "synthetic_candidate", "version": "0.0.1-synthetic",
                                       "aggregate_sha256": CAND_AGG}],
            "authorized_command_pins": {"synthetic_candidate": pin["pin_digest"]},
            "pre_a_evidence_sha256": pre_a["pre_a_evidence_sha256"],
            "resource_limits": {"synthetic_seconds": 300, "job_seconds": 600, "cpu_millicores": 1000,
                                "memory_bytes": 536870912, "processes": 64, "automatic_retries": 0,
                                "additional_charge_microusd": 0, "temp_files_limit": 30,
                                "temp_bytes_limit": 50000000},
            "fixture_only": False,
            "authorized_paths": {"temp_root": BND.REAL_EXEC_PROPOSED_PATHS["temp_root"],
                                 "output_root": BND.REAL_EXEC_PROPOSED_PATHS["output_root"],
                                 "ledger_root": BND.REAL_EXEC_PROPOSED_PATHS["ledger_root"],
                                 "exact_slots": BND.REAL_EXEC_PROPOSED_PATHS["exact_slots"]},
        }
        raw = (json.dumps(rec, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
        sha = hashlib.sha256(raw).hexdigest()
        req = {"execution_id": exec_id, "candidate_id": "synthetic_candidate",
               "candidate_version": "0.0.1-synthetic", "candidate_aggregate_sha256": CAND_AGG,
               "requested_action": "INDEPENDENT_OFFLINE_EXECUTION",
               "command_pin_sha256": pin["pin_digest"],
               "paths": {"temp_root": rec["authorized_paths"]["temp_root"],
                         "output_root": rec["authorized_paths"]["output_root"],
                         "ledger_root": rec["authorized_paths"]["ledger_root"],
                         "exact_slots": rec["authorized_paths"]["exact_slots"]}}
        env = {"expected_approval_unit_id": APPR.DEFAULT_APPROVAL_UNIT,
               "manifest_sha256": C.REF_MANIFEST_SHA256,
               "baseline_pins_sha256": C.REF_BASELINE_PINS_SHA256,
               "expected_ids_sha256": C.REF_EXPECTED_IDS_SHA256,
               "additional_registry_sha256": C.REF_EMPTY_ADDITIONAL_SHA256}
        phase = PHE.build_phase_after_approval(pre_a, approval_record_id=rec["approval_record_id"],
                                               approval_sha256=sha)
        res = PIPE.run_synthetic_execution_pipeline(
            execution_id=exec_id, approval_record=rec, request=req, env_pins=env,
            phase_state=phase, command_pin=pin, candidate_id="synthetic_candidate",
            sandbox_tmp_root=TRIAL_TMP, environment_id=env_id)
        evidence_obj = sealed_obj = None
        if res.get("completed"):
            evidence_obj = json.loads(Path(res["evidence"]["path"]).read_text(encoding="utf-8"))
            sealed_obj = json.loads(Path(res["sealed_receipt"]["path"]).read_text(encoding="utf-8"))
        artifact = {
            "record_type": "IAAS_REAL_EXECUTION_BRIDGE_01_R8_1_SYNTHETIC_PIPELINE_TRIAL",
            "schema": "reb.r8_1.synthetic-trial.1",
            "generated_at_kst": datetime.now(KST).isoformat(timespec="seconds"),
            "mode": "SYNTHETIC_TEST",
            "synthetic_only": True, "real_execution": False, "approval_issued": False,
            "execution_id": exec_id,
            "pre_a_evidence": pre_a,
            "command_pin": pin,
            "approval_sha256": sha,
            "pipeline_summary": res,
            "synthetic_evidence": evidence_obj,
            "sealed_receipt": sealed_obj,
            "claim_boundary": ("합성 전용 EX-08급 단일 흐름 통합 파이프라인 1회 시험 산출물이다(R8.1). "
                               "PRE-A 원문(승인 발급 전 독립 생성)→승인 원문 해시 결합→합성 원장→Supervisor gate"
                               "(영속 RUNNING+GO_SENT 재조회)→합성 자식→디스크 재독해 증거 봉인→최종 사전검증→COMPLETED→"
                               "사후 재검증. 실제 HK 승인 레코드 발급 0, 실제 제품 663건 실행 0. 샌드박스는 종료 후 삭제."),
        }
        try:
            rec = GRD.guarded_create_text(args.out, json.dumps(artifact, ensure_ascii=False, indent=1) + "\n", root)
        except GRD.OutputRootGuardError as exc:
            print(json.dumps({"ok": False, "guard_refused": True, "code": exc.code, "detail": exc.detail},
                             ensure_ascii=False))
            return GRD.EXIT_POLICY_DENIED
        print(json.dumps({"out": rec["path"], "sha256": rec["sha256"], "completed": res.get("completed"),
                          "final_state": res.get("final_state"), "decision": res.get("decision"),
                          "evidence_verdict": (evidence_obj or {}).get("final_trust_verdict"),
                          "comparison_all_match": res.get("comparison", {}).get("all_match"),
                          "generated_equals_disk": res.get("evidence", {}).get("generated_bytes_equal_disk_bytes")},
                         ensure_ascii=False))
        return 0 if res.get("completed") else 1
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
        base_tmp = Path("/workspace/.tmp/iaas_bridge_01_r8_1")
        if os.path.lexists(TRIAL_TMP):
            print(json.dumps({"trial_temp_root_residue": TRIAL_TMP}, ensure_ascii=False))
        try:
            if base_tmp.is_dir() and not any(base_tmp.iterdir()):
                base_tmp.rmdir()
        except OSError:
            pass


if __name__ == "__main__":
    raise SystemExit(main())
