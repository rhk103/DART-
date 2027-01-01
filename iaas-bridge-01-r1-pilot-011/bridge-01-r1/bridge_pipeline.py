#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""REB-R1-G — synthetic-only EX-08-grade single-flow integrated pipeline.

Single flow (SYNTHETIC ONLY):
  synthetic execution request
    -> approval contract validation (evaluate_real_approval with the
       SyntheticOnlyAuthenticityPlugin -> SYNTHETIC_VALIDATION_PASS, never
       ALLOW_REAL_DISPATCH)
    -> PRE-A 28 / HK-D7 / PRE-B 2 phase order + evidence binding
    -> precheck guard C01(7)+C02(5)+C03(5) = 17 -> dispatch_allowed
    -> synthetic persistent ledger: REQUESTED -> VALIDATED -> AUTHORIZED
       -> consume_approval (approval_sha256 content binding)
       -> acquire_dispatch (ownership + approval binding re-check)
    -> supervisor gate contract (PRE_GO_GATES_VERIFIED ledger event before fork,
       on_spawn gate, GO -> mark_running + GO_SENT event)
    -> approved synthetic child only (bridge_test_child.py, pinned command,
       BOUNDED_FILE_WRITE into the approved result slot)
    -> result capture -> bridge evidence (SYNTHETIC_TEST_COLLECTOR)
       -> seal + independent comparison -> ledger VERIFIED -> COMPLETED

The REAL entry (`run_real_execution_request`) is permanently BLOCKED in this
task: REAL_EXECUTION_LAYER_READY = False, so even an ALLOW_REAL_DISPATCH report
can never start an execution here.  No approval record is issued.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

import bridge_approval as APPR          # noqa: E402
import bridge_boundary as BND           # noqa: E402
import bridge_evidence as EVD           # noqa: E402
import bridge_ledger as LEDGER          # noqa: E402
import bridge_precheck_guard as GUARD   # noqa: E402
import bridge_supervisor as SUP         # noqa: E402

R1_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r1")
PIPELINE_TMP_ROOT = "/workspace/.tmp/iaas_bridge_01_r1"
PIPELINE_CONTRACT = "IAAS-BRIDGE-R1-SYNTHETIC-PIPELINE-V1"

# Hard boundary: the real execution layer is NOT READY in this project.
REAL_EXECUTION_LAYER_READY = False

FAULT_PRE_DISPATCH_TRANSITION = "PRE_DISPATCH_TRANSITION_FAIL"
FAULT_PRE_GO_GATE_REJECT = "PRE_GO_GATE_REJECT"
FAULT_PRE_GO_EVENT_FAIL = "PRE_GO_EVENT_FAIL"
FAULT_GO_SENT_RECORD_FAIL = "GO_SENT_RECORD_FAIL"
KNOWN_FAULTS = (None, FAULT_PRE_DISPATCH_TRANSITION, FAULT_PRE_GO_GATE_REJECT,
                FAULT_PRE_GO_EVENT_FAIL, FAULT_GO_SENT_RECORD_FAIL)


class _FaultLedger:
    """Test-only ledger proxy injecting one failure at a chosen call."""

    def __init__(self, ledger: Any, fault: str | None):
        self._ledger = ledger
        self._fault = fault
        self.fired = False

    def __getattr__(self, name: str) -> Any:
        return getattr(self._ledger, name)

    def acquire_dispatch(self, *a: Any, **k: Any) -> Any:
        if self._fault == FAULT_PRE_DISPATCH_TRANSITION and not self.fired:
            self.fired = True
            raise RuntimeError("INJECTED_DISPATCH_TRANSITION_FAILURE")
        return self._ledger.acquire_dispatch(*a, **k)

    def record_event(self, *a: Any, **k: Any) -> Any:
        if self._fault == FAULT_PRE_GO_EVENT_FAIL and not self.fired:
            self.fired = True
            raise RuntimeError("INJECTED_PRE_GO_EVENT_FAILURE")
        return self._ledger.record_event(*a, **k)

    def mark_running(self, *a: Any, **k: Any) -> Any:
        if self._fault == FAULT_GO_SENT_RECORD_FAIL and not self.fired:
            self.fired = True
            raise RuntimeError("INJECTED_GO_SENT_RECORD_FAILURE")
        return self._ledger.mark_running(*a, **k)


def _sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _build_precheck(boundary: Any, result_slot: str, environment_id: str, execution_id: str) -> dict[str, Any]:
    c01_items = [
        GUARD.c01_01_output_slot_absent(boundary, result_slot),
        GUARD.c01_02_probe_dir_new(boundary, boundary.temp_root + "/pre-a/probe"),
        GUARD.c01_03_parent_paths(inside_approved_root=True, symlink_components=[]),
        GUARD.c01_04_concurrent_access(concurrent_access_observed=False,
                                       exclusive_permission_verified=True,
                                       observation_method="SYNTHETIC_SANDBOX_EXCLUSIVE_DIRECTORY"),
        GUARD.c01_05_existing_content(existing_content_found=False),
        GUARD.c01_06_cleanup(remaining_count=0, remaining_paths=[]),
        GUARD.c01_07_chmod_scope(chmod_targets=[], probe_dummy_paths=[], c03_chmod_crosscheck_ok=True),
    ]
    c02 = GUARD.c02_l3_state(
        support_possibility="SUPPORTED_MEASURED", actual_enforcement="ENFORCEMENT_CONFIRMED",
        risk_acceptance="NOT_DECIDED", l0_l1_l2_conditions_satisfied=True,
        measurement_environment_id=environment_id, expected_environment_id=environment_id)
    c02["execution_id"] = execution_id
    c03 = GUARD.c03_pre_a_and_l1(l1_adopted=False, chmod_targets=[], probe_dummy_paths=[],
                                 probe_dummy_restored=True)
    return GUARD.evaluate_precheck(c01_items, c02, c03, expected_execution_id=execution_id,
                                   expected_environment_id=environment_id)


def run_synthetic_execution_pipeline(
    *, execution_id: str, approval_record: dict[str, Any], request: dict[str, Any],
    env_pins: dict[str, Any], phase_state: dict[str, Any], command_pin: dict[str, Any],
    candidate_id: str, collector_source: str = "SYNTHETIC_TEST_COLLECTOR",
    fault: str | None = None, sandbox_tmp_root: str = PIPELINE_TMP_ROOT,
    environment_id: str | None = None, on_spawn_override: Any = None,
    ledger_override: Any = None,
) -> dict[str, Any]:
    if collector_source != "SYNTHETIC_TEST_COLLECTOR":
        return {"pipeline": PIPELINE_CONTRACT, "mode": "SYNTHETIC_TEST", "completed": False,
                "stage_failed": "collector_source",
                "blocking_reasons": ["SYNTHETIC_PIPELINE_ONLY_SYNTHETIC_COLLECTOR"],
                "synthetic_only": True, "real_execution": False, "approval_issued": False}
    if fault not in KNOWN_FAULTS:
        return {"pipeline": PIPELINE_CONTRACT, "mode": "SYNTHETIC_TEST", "completed": False,
                "stage_failed": "fault_argument", "blocking_reasons": [f"UNKNOWN_FAULT:{fault}"],
                "synthetic_only": True, "real_execution": False, "approval_issued": False}

    env_id = environment_id or f"SYNTH_SANDBOX_ENV:{execution_id}"
    boundary = BND.build_synthetic_boundary(execution_id, bridge_tmp_root=sandbox_tmp_root,
                                            bridge_out_dir=str(R1_DIR))
    result_slot = command_pin["result_slots"]["result"]
    approval_record_id = approval_record.get("approval_record_id")
    raw_approval = (json.dumps(approval_record, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    approval_sha256 = _sha256_bytes(raw_approval)

    summary: dict[str, Any] = {
        "pipeline": PIPELINE_CONTRACT, "mode": "SYNTHETIC_TEST", "execution_id": execution_id,
        "synthetic_only": True, "real_execution": False, "approval_issued": False,
        "decision": None, "completed": False, "stage_failed": None,
        "blocking_reasons": [], "fault": fault,
        "boundary_roles": boundary.validate_report()["roles"],
        "child_spawned": False, "go_sent": False, "ledger_states": [],
    }

    # ---- 1. approval contract validation (synthetic-only authenticity) ----
    ap = APPR.evaluate_real_approval(approval_bytes=raw_approval, request=request, env_pins=env_pins,
                                     phase_state=phase_state,
                                     authenticity_plugin=APPR.SyntheticOnlyAuthenticityPlugin())
    summary["approval_report"] = {k: ap.get(k) for k in (
        "decision", "exit_code", "blocking_reasons", "synthetic_validation_pass",
        "real_dispatch_allowed", "test_only_authenticity", "production_ready_authenticity",
        "dispatch_requested", "real_dispatch_blocking_reasons")}
    summary["decision"] = ap.get("decision")
    if ap.get("decision") != APPR.DECISION_SYNTHETIC_VALIDATION_PASS or ap.get("exit_code") != APPR.EXIT_SYNTHETIC_VALIDATION_PASS:
        summary["stage_failed"] = "approval_validation"
        summary["blocking_reasons"] = list(ap.get("blocking_reasons") or [f"APPROVAL_DECISION:{ap.get('decision')}"])
        return summary
    if ap.get("real_dispatch_allowed") is not False:
        summary["stage_failed"] = "approval_validation"
        summary["blocking_reasons"] = ["SYNTHETIC_PATH_RETURNED_REAL_DISPATCH_ALLOW"]
        return summary

    # ---- 2. precheck guard (17 mandatory IDs, protection recomputed) ----
    pc = _build_precheck(boundary, result_slot, env_id, execution_id)
    summary["precheck"] = {k: pc.get(k) for k in (
        "dispatch_allowed", "protection_ready", "protection_ready_flag_matches_recomputation",
        "mandatory_complete", "expected_mandatory_count", "blocking_reasons", "missing_ids",
        "duplicate_ids", "unknown_ids", "recompute_issues")}
    if pc.get("dispatch_allowed") is not True or pc.get("protection_ready") is not True:
        summary["stage_failed"] = "precheck"
        summary["blocking_reasons"] = list(pc.get("blocking_reasons") or ["PRECHECK_NOT_ALLOWED"])
        return summary

    # ---- 3. synthetic persistent ledger ----
    ledger_dir = Path(boundary.ledger_root)
    ledger_dir.mkdir(parents=True, exist_ok=True)
    if ledger_override is not None:
        ledger = ledger_override
    else:
        ledger = LEDGER.init_ledger(str(ledger_dir / "ledger.db"), execution_temp_root=boundary.temp_root)
    proxied = _FaultLedger(ledger, fault)

    def ledger_dump() -> list[str]:
        try:
            d = ledger.get(execution_id)
            return [t["to_state"] for t in d["transitions"]] if d else []
        except Exception:
            return []

    try:
        cr = ledger.create_execution(execution_id, approval_record_id, approval_sha256, candidate_id=candidate_id)
        if not cr.get("created"):
            summary["stage_failed"] = "ledger_create"
            summary["blocking_reasons"] = [str(cr)]
            return summary
        ledger.mark_validated(execution_id)
        ledger.mark_authorized(execution_id)
        cons = ledger.consume_approval(approval_record_id, execution_id, approval_sha256)
        if not cons.get("consumed"):
            ledger.block(execution_id, f"CONSUME_FAILED:{cons.get('reason')}")
            summary["stage_failed"] = "ledger_consume"
            summary["blocking_reasons"] = [str(cons.get("reason"))]
            summary["ledger_states"] = ledger_dump()
            return summary
        owner_token = f"owner-{execution_id}-{os.getpid()}"
        try:
            acq = proxied.acquire_dispatch(execution_id, owner_token,
                                           approval_record_id=approval_record_id,
                                           approval_sha256=approval_sha256)
        except BaseException as exc:
            summary["stage_failed"] = "ledger_dispatch_acquire"
            summary["blocking_reasons"] = [f"DISPATCH_TRANSITION_FAILED:{type(exc).__name__}:{exc}"]
            summary["ledger_states"] = ledger_dump()
            return summary
        if not acq.get("acquired"):
            summary["stage_failed"] = "ledger_dispatch_acquire"
            summary["blocking_reasons"] = [str(acq.get("reason"))]
            summary["ledger_states"] = ledger_dump()
            return summary
        summary["ledger_states"] = ledger_dump()

        # ---- 4. supervisor gate contract + synthetic child ----
        gate_contract = {
            "mode": "SYNTHETIC", "ledger": proxied, "execution_id": execution_id,
            "owner_token": owner_token, "approval_record_id": approval_record_id,
            "approval_sha256": approval_sha256, "approval_report": ap,
            "precheck_report": pc, "phase_state": phase_state,
            "approved_command_pin": command_pin,
        }
        spawn_gate = {"calls": 0}

        def on_spawn(pid: int, started_utc: str) -> bool:
            spawn_gate["calls"] += 1
            if fault == FAULT_PRE_GO_GATE_REJECT or on_spawn_override is False:
                return False
            try:
                chk = SUP.validate_gate_contract(gate_contract)
                if not chk.get("ok"):
                    return False
                r = proxied.record_event(execution_id, "SPAWN_GATE_CONFIRMED",
                                         {"child_pid": pid, "pin_digest": command_pin.get("pin_digest")})
                return isinstance(r, dict) and r.get("recorded") is True
            except BaseException:
                return False

        def on_gate_sent(pid: int) -> dict[str, Any]:
            mr = proxied.mark_running(execution_id, pid, owner_token)
            if not (isinstance(mr, dict) and mr.get("ok") is True):
                return {"ok": False, "reason": f"MARK_RUNNING_FAILED:{mr}"}
            er = proxied.record_event(execution_id, "GO_SENT",
                                      {"child_pid": pid, "owner_token": owner_token})
            if not (isinstance(er, dict) and er.get("recorded") is True):
                return {"ok": False, "reason": "GO_SENT_EVENT_NOT_RECORDED"}
            return {"ok": True}

        rl = command_pin["resource_limits"]
        # parent prepares the approved result slot's parent directory (inside output_root only)
        ok_slot_dir, why_slot_dir = boundary.write_path_allowed(result_slot)
        if not ok_slot_dir:
            summary["stage_failed"] = "result_slot_boundary"
            summary["blocking_reasons"] = [f"RESULT_SLOT_NOT_ALLOWED:{why_slot_dir}"]
            summary["ledger_states"] = ledger_dump()
            return summary
        os.makedirs(os.path.dirname(result_slot), exist_ok=True)
        argv_pin = {"pin_id": command_pin.get("pin_id"), "argv": list(command_pin["argv"]),
                    "script_path": command_pin["script"]["path"],
                    "max_stdout_bytes": rl["max_stdout_bytes"],
                    "max_stderr_bytes": rl["max_stderr_bytes"],
                    "timeout_seconds": rl["timeout_seconds"]}
        run = SUP.run_child(argv_pin, boundary=boundary, work_dir=command_pin["work_dir"],
                            expected_sha256=command_pin["script"]["sha256"],
                            write_policy=command_pin["write_policy"],
                            cpu_limit_s=rl["cpu_limit_s"], mem_limit_bytes=rl["mem_limit_bytes"],
                            timeout_seconds=rl["timeout_seconds"],
                            max_stdout_bytes=rl["max_stdout_bytes"],
                            max_stderr_bytes=rl["max_stderr_bytes"],
                            on_spawn=on_spawn, on_gate_sent=on_gate_sent,
                            approved_command_pin=command_pin, gate_contract=gate_contract)
        summary["supervisor_result"] = SUP.strip_raw(run)
        summary["spawn_gate_calls"] = spawn_gate["calls"]
        summary["child_spawned"] = bool(run.get("spawned"))
        summary["go_sent"] = bool(run.get("gate_signal_sent"))

        if not run.get("spawned"):
            summary["stage_failed"] = "supervisor"
            summary["blocking_reasons"] = [str(run.get("classification"))]
            summary["ledger_states"] = ledger_dump()
            summary["pre_go_aborted_event_recorded"] = run.get("pre_go_aborted_event_recorded")
            try:
                d = ledger.get(execution_id)
                summary["final_state"] = d["execution"]["state"]
                summary["ledger_events"] = [e["event_type"] for e in d["events"]]
            except Exception:
                pass
            return summary

        if run.get("execution_uncertain") is True:
            rec = ledger.recover(execution_id)
            summary["stage_failed"] = "go_sent_record_fail_uncertain"
            summary["execution_uncertain"] = True
            summary["auto_rerun_allowed"] = False
            summary["gate_event_record_ok"] = run.get("gate_event_record_ok")
            summary["gate_event_record_error"] = run.get("gate_event_record_error")
            summary["uncertainty_recorded"] = run.get("uncertainty_recorded")
            summary["recover_result"] = rec
            summary["ledger_states"] = ledger_dump()
            try:
                d = ledger.get(execution_id)
                summary["final_state"] = d["execution"]["state"]
                summary["ledger_events"] = [e["event_type"] for e in d["events"]]
            except Exception:
                pass
            return summary

        if run.get("classification") != "NORMAL_EXIT_0":
            summary["stage_failed"] = "child_execution"
            summary["blocking_reasons"] = [str(run.get("classification"))]
            summary["ledger_states"] = ledger_dump()
            return summary

        # ---- 5. result capture ----
        result_path = Path(result_slot)
        if not result_path.is_file():
            summary["stage_failed"] = "result_capture"
            summary["blocking_reasons"] = ["RESULT_SLOT_FILE_MISSING"]
            summary["ledger_states"] = ledger_dump()
            return summary
        result_bytes = result_path.read_bytes()
        result_sha = _sha256_bytes(result_bytes)
        result_obj = json.loads(result_bytes.decode("utf-8"))
        receipt = run.get("_parsed_json")
        cap = ledger.capture_result(execution_id, result_slot, result_sha, owner_token)
        if not cap.get("ok"):
            summary["stage_failed"] = "result_capture"
            summary["blocking_reasons"] = [str(cap.get("reason"))]
            summary["ledger_states"] = ledger_dump()
            return summary
        summary["result"] = {"path": result_slot, "sha256": result_sha, "bytes": len(result_bytes)}

        # ---- 6. evidence assembly + strict validation ----
        ev = EVD.build_bridge_evidence(
            execution_id=execution_id, approval_record_id=approval_record_id,
            approval_sha256=approval_sha256, candidate_id=candidate_id,
            child_run=run, receipt=receipt, result_obj=result_obj,
            collector_source="SYNTHETIC_TEST_COLLECTOR",
            boundary_report=boundary.validate_report(),
            observed_at_kst=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ"))
        val = EVD.validate_bridge_evidence(ev)
        if not (val["valid"] and ev.get("final_trust_verdict") == "PASS"):
            summary["stage_failed"] = "evidence_validation"
            summary["blocking_reasons"] = list(val.get("issues") or [f"VERDICT:{ev.get('final_trust_verdict')}"])
            summary["ledger_states"] = ledger_dump()
            return summary
        ev_path = boundary.output_root + "/evidence/bridge-evidence.json"
        ev_bytes = (json.dumps(ev, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
        boundary.safe_write_bytes(ev_path, ev_bytes) if not os.path.lexists(ev_path) else None
        ev_sha = _sha256_bytes(Path(ev_path).read_bytes())
        rec_ev = ledger.record_evidence(execution_id, ev_path, ev_sha, "SEALED_SYNTHETIC_EVIDENCE")
        if not rec_ev.get("recorded"):
            summary["stage_failed"] = "evidence_record"
            summary["blocking_reasons"] = [str(rec_ev.get("reason"))]
            summary["ledger_states"] = ledger_dump()
            return summary
        summary["evidence"] = {"path": ev_path, "sha256": ev_sha, "final_trust_verdict": ev.get("final_trust_verdict"),
                               "collector_source": ev.get("collector_source"),
                               "synthetic_test_only": ev.get("synthetic_test_only")}

        # ---- 7. independent comparison + seal ----
        dump = ledger.get(execution_id)
        ex_row = dump["execution"]
        re_ev_sha = _sha256_bytes(Path(ev_path).read_bytes())
        re_res_sha = _sha256_bytes(Path(result_slot).read_bytes())
        comparison = {
            "evidence_file_sha_matches_recorded": re_ev_sha == ex_row.get("evidence_sha256"),
            "result_file_sha_matches_recorded": re_res_sha == ex_row.get("result_sha256"),
            "receipt_exit_matches_child_exit": (isinstance(receipt, dict) and receipt.get("claimed_exit_code") == run.get("exit_code")),
            "evidence_execution_id_matches": ev.get("execution_id") == execution_id,
            "evidence_approval_sha256_matches": ev.get("approval_sha256") == approval_sha256,
            "evidence_result_sha_consistent": ev.get("result", {}).get("integrity_ok") is True,
            "collector_source": ev.get("collector_source"),
        }
        comparison["all_match"] = all(v is True for k, v in comparison.items() if k != "collector_source")
        if not comparison["all_match"]:
            summary["stage_failed"] = "independent_comparison"
            summary["blocking_reasons"] = ["INDEPENDENT_COMPARISON_FAILED"]
            summary["comparison"] = comparison
            summary["ledger_states"] = ledger_dump()
            return summary
        sealed_path = boundary.output_root + "/evidence/sealed-receipt.json"
        sealed_obj = {"record_type": "IAAS_BRIDGE_R1_SYNTHETIC_SEALED_RECEIPT", "execution_id": execution_id,
                      "evidence_sha256": ev_sha, "result_sha256": result_sha,
                      "independent_comparison": comparison, "synthetic_only": True,
                      "real_execution": False, "approval_issued": False}
        boundary.safe_write_bytes(sealed_path, (json.dumps(sealed_obj, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
        ledger.record_event(execution_id, "EVIDENCE_SEALED", comparison)
        ledger.mark_verified(execution_id, result_sha)
        ledger.complete(execution_id)
        integ = ledger.verify_integrity()
        final_dump = ledger.get(execution_id)
        summary["comparison"] = comparison
        summary["sealed_receipt"] = {"path": sealed_path}
        summary["ledger_integrity"] = integ
        summary["ledger_states"] = [t["to_state"] for t in final_dump["transitions"]]
        summary["final_state"] = final_dump["execution"]["state"]
        summary["ledger_events"] = [e["event_type"] for e in final_dump["events"]]
        summary["ledger_transitions"] = [{"from": t["from_state"], "to": t["to_state"], "reason": t["reason"]}
                                         for t in final_dump["transitions"]]
        summary["completed"] = (final_dump["execution"]["state"] == "COMPLETED" and integ.get("ok") is True)
        return summary
    finally:
        try:
            if ledger_override is None:
                ledger.close()
        except Exception:
            pass


def run_real_execution_request(*, request: dict[str, Any], env_pins: dict[str, Any],
                               approval_bytes: bytes | None = None, approval_path: str | None = None,
                               phase_state: dict[str, Any] | None = None,
                               authenticity_plugin: Any = None) -> dict[str, Any]:
    """REAL entry — permanently BLOCKED in this project (REAL_EXECUTION_LAYER_READY=False).

    It still evaluates the approval contract to record WHY it is blocked, but it
    never creates a ledger, never forks and never executes anything.
    """
    ap = APPR.evaluate_real_approval(approval_path, approval_bytes=approval_bytes, request=request,
                                     env_pins=env_pins, phase_state=phase_state,
                                     authenticity_plugin=authenticity_plugin)
    reasons: list[str] = []
    if not REAL_EXECUTION_LAYER_READY:
        reasons.append("REAL_EXECUTION_LAYER_NOT_READY")
    if ap.get("decision") != APPR.DECISION_ALLOW_REAL_DISPATCH:
        reasons.append(f"APPROVAL_DECISION:{ap.get('decision')}")
        reasons.extend(list(ap.get("blocking_reasons") or [])[:10])
    return {
        "pipeline": PIPELINE_CONTRACT, "mode": "REAL", "execution_started": False,
        "child_spawned": False, "ledger_created": False, "execution_count": 0,
        "approval_report": {k: ap.get(k) for k in ("decision", "exit_code", "blocking_reasons",
                                                   "real_dispatch_allowed", "synthetic_validation_pass",
                                                   "test_only_authenticity", "production_ready_authenticity",
                                                   "real_dispatch_blocking_reasons")},
        "blocking_reasons": list(dict.fromkeys(reasons)),
        "real_execution_performed": False, "synthetic_only": False, "approval_issued": False,
        "real_execution_layer_ready": REAL_EXECUTION_LAYER_READY,
    }
