#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS-REAL-EXECUTION-BRIDGE-01-R4 — 교정 전(pre-fix) 반례 재현 (REB4-N01~06 + OBS-01~02).

R3 기준선 `/workspace/downloads/iaas-real-execution-bridge-01-r3/` (35파일, 읽기 전용)을
import/열람만 해서 Astra Handover v14.3 (PILOT-013) 지적 8건이 R3 코드·산출물에서 실제로
재현됨을 남긴다. R3/R2/R1 폴더에는 아무것도 쓰지 않는다 (sys.dont_write_bytecode=True,
python -I -B -S). 합성 임시 경로는 R4 임시 루트(/workspace/.tmp/iaas_bridge_01_r4/prefix)만 사용.

--output-root is REQUIRED and force-checked via bridge_output_guard before any write.
"""
from __future__ import annotations

import copy
import hashlib
import importlib
import json
import os
import shutil
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.dont_write_bytecode = True

R4_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r4")
R3_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r3")
R2_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r2")
R1_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r1")
CB_FINAL_DIR = Path("/workspace/downloads/iaas-execution-layer-cb-final-01")
PREFIX_TMP = Path("/workspace/.tmp/iaas_bridge_01_r4/prefix")
KST = timezone(timedelta(hours=9))
CAND_AGG = "3a349c05df097313f7d4b7a0c8b932b5f2e1c7f269f206f17c5a864e492d4182"

sys.path.insert(0, str(R4_DIR))
import bridge_output_guard as GRD  # noqa: E402

# R3 baseline modules (read-only import, loaded AFTER the R4 guard so the guard module name
# is already taken; R3 modules only import each other + CB-FINAL common modules).
sys.path.insert(0, str(R3_DIR))
sys.path.insert(0, str(CB_FINAL_DIR))
import bridge_approval as APPR3            # noqa: E402
import bridge_boundary as BND3             # noqa: E402
import bridge_command_pins as CPINS3       # noqa: E402
import bridge_ledger as LEDGER3            # noqa: E402
import bridge_phase_evidence as PHE3       # noqa: E402
import bridge_pipeline as PIPE3            # noqa: E402
import iaas_exec_common as C3              # noqa: E402

TEST_CHILD3 = R3_DIR / "bridge_test_child.py"

EXPECTED_R3_SUMS_SHA = "ede48481890a62ad3e45b50f5ae617cb9bedf6dcf6f27c345cf28213efd8a232"


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _sums_verify(d: Path) -> dict:
    sums = {}
    for line in (d / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        if line.strip():
            sha, name = line.split(None, 1)
            sums[name.strip()] = sha
    matched = sum(1 for name, sha in sums.items() if (d / name).is_file() and sha256_file(d / name) == sha)
    return {"entries": len(sums), "matched": matched, "all_match": matched == len(sums),
            "file_count": len([p for p in d.iterdir() if p.is_file()]),
            "sha256sums_sha256": sha256_file(d / "SHA256SUMS.txt")}


def _paths() -> dict:
    p = BND3.REAL_EXEC_PROPOSED_PATHS
    return {"temp_root": p["temp_root"], "output_root": p["output_root"],
            "ledger_root": p["ledger_root"], "exact_slots": p["exact_slots"]}


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _approval(now: datetime, **over) -> dict:
    rec = {
        "record_type": "IAAS_APPROVAL_RECORD",
        "approval_unit_id": APPR3.DEFAULT_APPROVAL_UNIT,
        "approval_record_id": "PREFIX-R4-APPROVAL-0001",
        "execution_id": "EXEC-PREFIX-R4-0001",
        "approval_status": "APPROVED", "approved_by": "HK",
        "approval_channel": "HK_APPROVAL_CHANNEL_PRIMARY",
        "approval_reference": "R4 prefix counterexample reference (not an issued approval)",
        "approved_at_kst": (now - timedelta(minutes=5)).astimezone(KST).isoformat(timespec="seconds"),
        "expires_at_kst": (now + timedelta(hours=1)).astimezone(KST).isoformat(timespec="seconds"),
        "manifest_sha256": C3.REF_MANIFEST_SHA256,
        "baseline_pins_sha256": C3.REF_BASELINE_PINS_SHA256,
        "expected_ids_sha256": C3.REF_EXPECTED_IDS_SHA256,
        "additional_registry_sha256": C3.REF_EMPTY_ADDITIONAL_SHA256,
        "authorized_actions": ["INDEPENDENT_OFFLINE_EXECUTION"],
        "prohibited_actions": ["NETWORK_ACCESS", "ACTUAL_DEPLOYMENT", "AUTOMATIC_RETRY"],
        "authorized_candidates": [{"candidate_id": "runtime_v0284", "version": "0.28.4",
                                   "aggregate_sha256": CAND_AGG}],
        "resource_limits": {"synthetic_seconds": 300, "job_seconds": 600, "cpu_millicores": 1000,
                            "memory_bytes": 536870912, "processes": 64, "automatic_retries": 0,
                            "additional_charge_microusd": 0, "temp_files_limit": 30,
                            "temp_bytes_limit": 50000000},
        "fixture_only": False,
        "authorized_paths": _paths(),
    }
    rec.update(over)
    return rec


def _request(**over) -> dict:
    req = {"execution_id": "EXEC-PREFIX-R4-0001", "candidate_id": "runtime_v0284",
           "candidate_version": "0.28.4", "candidate_aggregate_sha256": CAND_AGG,
           "requested_action": "INDEPENDENT_OFFLINE_EXECUTION", "paths": _paths()}
    req.update(over)
    return req


def _env_pins() -> dict:
    return {"expected_approval_unit_id": APPR3.DEFAULT_APPROVAL_UNIT,
            "manifest_sha256": C3.REF_MANIFEST_SHA256,
            "baseline_pins_sha256": C3.REF_BASELINE_PINS_SHA256,
            "expected_ids_sha256": C3.REF_EXPECTED_IDS_SHA256,
            "additional_registry_sha256": C3.REF_EMPTY_ADDITIONAL_SHA256}


def _r3_pipeline_setup(exec_id: str, now: datetime, *, child_mode: str = "emit_result") -> dict:
    preview = BND3.build_synthetic_boundary(exec_id, bridge_tmp_root=str(PREFIX_TMP),
                                            bridge_out_dir=str(R3_DIR))
    work_dir = preview.temp_root + "/work"
    result_slot = preview.output_root + "/results/result.json"
    pin = CPINS3.build_candidate_command_pin(
        candidate_id="synthetic_candidate", candidate_version="0.0.1-synthetic",
        script_path=str(TEST_CHILD3), work_dir=work_dir, result_slot_path=result_slot,
        child_args=["--mode", child_mode, "--file", result_slot, "--execution-id", exec_id],
        write_policy={"mode": "BOUNDED_FILE_WRITE", "max_file_bytes": 65536})
    env_id = f"SYNTH_SANDBOX_ENV:{exec_id}"
    pre_a = PHE3.build_pre_a_evidence(
        execution_id=exec_id, candidate_id="synthetic_candidate", candidate_aggregate_sha256=CAND_AGG,
        execution_environment=env_id, completed_at_utc=PHE3.utc_iso(now - timedelta(seconds=150)))
    rec = _approval(now, approval_record_id=f"PREFIX-APPROVAL-{exec_id}", execution_id=exec_id,
                    authorized_candidates=[{"candidate_id": "synthetic_candidate",
                                            "version": "0.0.1-synthetic", "aggregate_sha256": CAND_AGG}],
                    authorized_command_pins={"synthetic_candidate": pin["pin_digest"]},
                    pre_a_evidence_sha256=pre_a["pre_a_evidence_sha256"])
    raw = (json.dumps(rec, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    req = _request(execution_id=exec_id, candidate_id="synthetic_candidate",
                   candidate_version="0.0.1-synthetic", command_pin_sha256=pin["pin_digest"])
    phase = PHE3.build_phase_after_approval(pre_a, approval_record_id=rec["approval_record_id"],
                                            approval_sha256=_sha(raw))
    return {"execution_id": exec_id, "approval_record": rec, "request": req, "env_pins": _env_pins(),
            "phase_state": phase, "command_pin": pin, "pre_a": pre_a, "environment_id": env_id,
            "preview": preview, "approval_sha256": _sha(raw)}


def _r3_pipeline_kwargs(s: dict, **over) -> dict:
    kw = dict(execution_id=s["execution_id"], approval_record=copy.deepcopy(s["approval_record"]),
              request=copy.deepcopy(s["request"]), env_pins=copy.deepcopy(s["env_pins"]),
              phase_state=copy.deepcopy(s["phase_state"]), command_pin=copy.deepcopy(s["command_pin"]),
              candidate_id="synthetic_candidate", sandbox_tmp_root=str(PREFIX_TMP),
              environment_id=s["environment_id"])
    kw.update(over)
    return kw


def _repro_n01() -> dict:
    """R3 verify_pre_a_evidence accepts ANOTHER item's observation payload (no item contract)."""
    now = datetime.now(timezone.utc)
    rec = _approval(now)
    pa = PHE3.build_pre_a_evidence(
        execution_id="EXEC-PREFIX-R4-0001", candidate_id="runtime_v0284",
        candidate_aggregate_sha256=CAND_AGG, execution_environment="SYNTH_ENV:PREFIX-N01",
        completed_at_utc=PHE3.utc_iso(now - timedelta(seconds=150)))
    bad = copy.deepcopy(pa)
    bad["observations"][0]["observed"] = copy.deepcopy(bad["observations"][1]["observed"])
    bad["pre_a_evidence_sha256"] = PHE3.compute_pre_a_evidence_digest(bad)
    v = PHE3.verify_pre_a_evidence(bad)
    return {
        "reproduced": bool(v["ok"] is True and v["digest"] == v["recomputed_digest"]),
        "observation": {
            "r3_verify_ok_with_swapped_item_evidence": v["ok"],
            "r3_issues": v["issues"],
            "digest_matches": v["digest"] == v["recomputed_digest"],
            "swapped_item_id": bad["observations"][0]["item_id"],
            "swapped_payload_metric": bad["observations"][0]["observed"].get("metric"),
            "swapped_payload_measured_value": bad["observations"][0]["observed"].get("measured_value"),
            "r3_has_item_contract": hasattr(PHE3, "PRE_A_ITEM_OBSERVATION_CONTRACTS"),
        },
        "r3_source_refs": ["bridge_phase_evidence.py:L160-203 (validate_observation_payload: payload only)",
                           "bridge_phase_evidence.py:L300-310 (payload validated without item contract)"],
    }


def _repro_n02() -> dict:
    """R3 check_phase_order accepts PRE-B earlier than the approval link record."""
    now = datetime.now(timezone.utc)
    rec = _approval(now)
    pre_a = PHE3.build_pre_a_evidence(
        execution_id="EXEC-PREFIX-R4-0001", candidate_id="runtime_v0284",
        candidate_aggregate_sha256=CAND_AGG, execution_environment="SYNTH_ENV:PREFIX-N02",
        completed_at_utc=PHE3.utc_iso(now - timedelta(seconds=150)))
    raw = (json.dumps(rec, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    sha = _sha(raw)
    phase = PHE3.build_phase_after_approval(pre_a, approval_record_id=rec["approval_record_id"],
                                            approval_sha256=sha)
    # move ONLY the post-issuance link record AFTER PRE-B (between PRE-B and DISPATCH):
    # the stage_events journal (PRE_A/HK_D7/PRE_B/DISPATCH) stays internally consistent, so
    # R3's checks (link>=HK_D7, PRE_B>=HK_D7, DISPATCH>=PRE_B) all pass -> R3 accepts the
    # inverted order link > PRE-B (the REB4-N02 missing relation).
    t_pb = PHE3.parse_iso_with_offset(phase["pre_b"]["performed_at_utc"])
    t_disp = PHE3.parse_iso_with_offset(phase["dispatch"]["requested_at_utc"])
    link = phase["pre_a_approval_link"]
    link["linked_at_utc"] = PHE3.utc_iso(t_pb + (t_disp - t_pb) / 2)
    link["link_sha256"] = PHE3.sha256_canonical({k: v for k, v in link.items() if k != "link_sha256"})
    po = APPR3.check_phase_order(phase, expected_execution_id=rec["execution_id"],
                                 expected_approval_record_id=rec["approval_record_id"],
                                 expected_approval_sha256=sha)
    return {
        "reproduced": bool(po["ok"] is True and po["order_proven"] is True
                           and "PRE_B_NOT_BEFORE_PRE_A_LINK" not in po["blocking_reasons"]
                           and PHE3.parse_iso_with_offset(link["linked_at_utc"]) > t_pb),
        "observation": {
            "link_after_pre_b": True,
            "hk_d7_issued_at": phase["hk_d7"]["issued_at_utc"],
            "pre_b_performed_at": phase["pre_b"]["performed_at_utc"],
            "link_linked_at": phase["pre_a_approval_link"]["linked_at_utc"],
            "dispatch_requested_at": phase["dispatch"]["requested_at_utc"],
            "r3_phase_order_ok": po["ok"], "r3_order_proven": po["order_proven"],
            "r3_blocking": po["blocking_reasons"],
            "r3_has_link_preb_check": any(c.get("code") == "PRE_B_NOT_BEFORE_PRE_A_LINK" for c in po["checks"]),
        },
        "r3_source_refs": ["bridge_approval.py:L614-617 (PRE-B compared with HK-D7 only)",
                           "bridge_approval.py:L646-658 (order_proven lacks link<=PRE-B)"],
    }


def _repro_n03_n05_n06() -> tuple[dict, dict, dict]:
    """Run the R3 synthetic pipeline (read-only import, sandbox under R4 tmp) for N03/N05/N06."""
    now = datetime.now(timezone.utc)
    # ---- normal run (R3) ----
    s_norm = _r3_pipeline_setup("EXEC-PREFIX-R4-N03-NORM", now)
    res_norm = PIPE3.run_synthetic_execution_pipeline(**_r3_pipeline_kwargs(s_norm))
    ledger_db = Path(s_norm["preview"].ledger_root) / "ledger.db"
    led = LEDGER3.open_ledger(str(ledger_db))
    try:
        d_norm = led.get("EXEC-PREFIX-R4-N03-NORM")
        rec_norm = led.recover("EXEC-PREFIX-R4-N03-NORM")
    finally:
        led.close()
    events_norm = [e["event_type"] for e in d_norm["events"]]
    sup_norm = res_norm.get("supervisor_result") or {}

    # N03: (a) normal completion has NO durable FINAL_ACCEPTANCE_CONFIRMED record;
    #      (b) a COMPLETED row with no final verification at all is classified as completed-accepted.
    pa_no_final = copy.deepcopy(s_norm["pre_a"])
    s_direct = _r3_pipeline_setup("EXEC-PREFIX-R4-N03-DIRECT", now)
    blind_db = Path(s_direct["preview"].ledger_root) / "ledger.db"
    os.makedirs(str(blind_db.parent), exist_ok=True)
    led2 = LEDGER3.init_ledger(str(blind_db), execution_temp_root=s_direct["preview"].temp_root)
    try:
        ex_id = "EXEC-PREFIX-R4-N03-CRASH"
        sha = _sha(b"prefix-r3-blind-approval")
        pin = _sha(b"prefix-r3-pin")
        led2.create_execution(ex_id, "PREFIX-APPR-CRASH", sha, candidate_id="c", command_pin_sha256=pin)
        led2.mark_validated(ex_id)
        led2.mark_authorized(ex_id)
        led2.consume_approval("PREFIX-APPR-CRASH", ex_id, sha)
        led2.acquire_dispatch(ex_id, "tok-n03", approval_record_id="PREFIX-APPR-CRASH", approval_sha256=sha,
                              command_pin_sha256=pin)
        led2.mark_running(ex_id, os.getpid(), "tok-n03")
        res_dir = Path(s_direct["preview"].output_root) / "results"
        res_dir.mkdir(parents=True, exist_ok=True)
        rp = res_dir / "result.json"
        rb = b'{"integrity_ok": true}'
        rp.write_bytes(rb)
        led2.capture_result(ex_id, str(rp), _sha(rb), "tok-n03")
        ep = Path(s_direct["preview"].output_root) / "evidence.json"
        eb = b'{"evidence": true}'
        ep.write_bytes(eb)
        led2.record_evidence(ex_id, str(ep), _sha(eb), "SYNTHETIC")
        led2.mark_verified(ex_id, _sha(rb))
        led2.complete(ex_id)   # COMPLETED committed, final verification never happened
        blind_rec = led2.recover(ex_id)
    finally:
        led2.close()
    n03 = {
        "reproduced": bool("FINAL_ACCEPTANCE_CONFIRMED" not in events_norm
                           and d_norm["execution"]["state"] == "COMPLETED"
                           and isinstance(d_norm.get("final_acceptance"), type(None))
                           and res_norm.get("final_acceptance_confirmed") is True
                           and blind_rec.get("action") == "ALREADY_COMPLETED_REFUSE_RERUN"
                           and blind_rec.get("state_class") == "TERMINAL_COMPLETED"
                           and "completion_accepted" not in blind_rec),
        "observation": {
            "normal_run_final_state": d_norm["execution"]["state"],
            "normal_run_events": events_norm,
            "FINAL_ACCEPTANCE_CONFIRMED_event_present": "FINAL_ACCEPTANCE_CONFIRMED" in events_norm,
            "normal_run_summary_final_acceptance_confirmed": res_norm.get("final_acceptance_confirmed"),
            "r3_ledger_has_final_acceptance_table": "final_acceptance" in d_norm,
            "completed_without_final_verification_recover": blind_rec,
            "r3_reopen_fault_injectable": any("REOPEN" in str(f)
                                              for f in getattr(PIPE3, "KNOWN_FAULTS", ()) or ()),
            "r3_guard_source_has_FINAL_ACCEPTANCE_CONFIRMED": "FINAL_ACCEPTANCE_CONFIRMED"
                                                              in (R3_DIR / "bridge_ledger.py").read_text(encoding="utf-8"),
        },
        "r3_source_refs": ["bridge_pipeline.py:L993-995 (final acceptance only in return summary)",
                           "bridge_ledger.py:L819-821 (COMPLETED -> ALREADY_COMPLETED_REFUSE_RERUN regardless of confirmation)",
                           "bridge_ledger.py (no final_acceptance record/table)"],
    }

    # N05: normal supervisor result auto_rerun_allowed=true while ledger COMPLETED policy forbids rerun
    n05 = {
        "reproduced": bool(sup_norm.get("classification") == "NORMAL_EXIT_0"
                           and sup_norm.get("execution_uncertain") is False
                           and sup_norm.get("auto_rerun_allowed") is True
                           and rec_norm.get("action") == "ALREADY_COMPLETED_REFUSE_RERUN"
                           and rec_norm.get("auto_rerun_allowed") is False),
        "observation": {
            "r3_supervisor_classification": sup_norm.get("classification"),
            "r3_supervisor_execution_uncertain": sup_norm.get("execution_uncertain"),
            "r3_supervisor_auto_rerun_allowed": sup_norm.get("auto_rerun_allowed"),
            "r3_ledger_completed_recover_action": rec_norm.get("action"),
            "r3_ledger_completed_auto_rerun_allowed": rec_norm.get("auto_rerun_allowed"),
            "contradiction": bool(sup_norm.get("auto_rerun_allowed") is True
                                  and rec_norm.get("auto_rerun_allowed") is False),
        },
        "r3_source_refs": ["bridge_supervisor.py:L863 (auto_rerun_allowed = not execution_uncertain)",
                           "bridge_ledger.py:L819-821 (COMPLETED auto_rerun_allowed = False)"],
    }

    # N06: R3 general child-failure branch sets explicitly_terminated=true even when the
    #      uncertainty transition fails (record_event/mark_uncertain exceptions swallowed).
    s_cf = _r3_pipeline_setup("EXEC-PREFIX-R4-N06", now, child_mode="exit_nonzero")
    b_cf = s_cf["preview"]
    os.makedirs(b_cf.ledger_root, exist_ok=True)
    cf_db = Path(b_cf.ledger_root) / "ledger.db"
    real_led = LEDGER3.init_ledger(str(cf_db), execution_temp_root=b_cf.temp_root)

    class _UncertainFailWrapper:
        def __init__(self, inner):
            self._inner = inner

        def __getattr__(self, name):
            return getattr(self._inner, name)

        def mark_uncertain(self, *a, **k):
            raise RuntimeError("INJECTED_PREFIX_R4_UNCERTAIN_RECORD_FAILURE")

    wrapper = _UncertainFailWrapper(real_led)
    res_cf = PIPE3.run_synthetic_execution_pipeline(**_r3_pipeline_kwargs(s_cf, ledger_override=wrapper))
    d_cf = real_led.get("EXEC-PREFIX-R4-N06")
    real_led.close()
    n06 = {
        "reproduced": bool(res_cf.get("stage_failed") == "child_execution"
                           and res_cf.get("explicitly_terminated") is True
                           and d_cf["execution"]["state"] != "EXECUTION_UNCERTAIN"
                           and "EXECUTION_UNCERTAIN" not in res_cf.get("ledger_states", [])),
        "observation": {
            "r3_stage_failed": res_cf.get("stage_failed"),
            "r3_child_classification": (res_cf.get("supervisor_result") or {}).get("classification"),
            "r3_explicitly_terminated": res_cf.get("explicitly_terminated"),
            "r3_ledger_state_after": d_cf["execution"]["state"],
            "r3_ledger_states": res_cf.get("ledger_states"),
            "r3_events": [e["event_type"] for e in d_cf["events"]],
            "uncertainty_transition_failed": "INJECTED_PREFIX_R4_UNCERTAIN_RECORD_FAILURE" in json.dumps(
                res_cf, ensure_ascii=False, default=str),
        },
        "r3_source_refs": ["bridge_pipeline.py:L519-541 (record_event/mark_uncertain exceptions ignored; "
                           "explicitly_terminated=true unconditional)"],
    }
    return n03, n05, n06, {"normal_pipeline": res_norm, "cf_pipeline": res_cf}


def _repro_n04() -> dict:
    guard_src = (R3_DIR / "bridge_output_guard.py").read_text(encoding="utf-8")
    post_src = (R3_DIR / "post_validate_r3.py").read_text(encoding="utf-8")
    capture_src = (R3_DIR / "capture_r3_preservation_snapshot.py").read_text(encoding="utf-8")
    open_w = 'open(p, "w", encoding="utf-8")' in guard_src
    no_excl = "O_EXCL" not in guard_src
    post_check_then_write = ("GRD.assert_write_target(args.out, root)" in post_src
                             and "Path(args.out).write_text(" in post_src
                             and "guarded_create_text" not in post_src)
    capture_check_then_write = ("GRD.assert_write_target(out_path, root)" in capture_src
                                and "Path(out_path).write_text(" in capture_src
                                and "guarded_create_text" not in capture_src)
    return {
        "reproduced": bool(open_w and no_excl and post_check_then_write and capture_check_then_write),
        "evidence_type": "STATIC_SOURCE_ANALYSIS (no write attempted on any protected path)",
        "observation": {
            "r3_guarded_write_text_plain_open_w": open_w,
            "r3_guard_has_O_EXCL": not no_excl,
            "r3_guard_has_guarded_create_text": "guarded_create_text" in guard_src,
            "r3_guard_has_verify_open_file_object": "verify_open_file_object" in guard_src,
            "r3_post_validate_check_then_plain_write": post_check_then_write,
            "r3_capture_check_then_plain_write": capture_check_then_write,
        },
        "r3_source_refs": ["bridge_output_guard.py:L211-219 (open(p,'w') after path check; no O_EXCL / file object)",
                           "post_validate_r3.py:L55 assert_write_target -> L118 Path.write_text",
                           "capture_r3_preservation_snapshot.py:L211-215 assert_write_target -> Path.write_text"],
    }


def _repro_obs01() -> dict:
    tr3 = json.loads((R3_DIR / "test-results.json").read_text(encoding="utf-8"))
    out05 = next((t for t in tr3.get("tests", []) if t.get("id") == "OUT-05"), {})
    detail = out05.get("detail") or {}
    missing_rc = detail.get("missing_arg_rc")
    guard_src = (R3_DIR / "bridge_output_guard.py").read_text(encoding="utf-8")
    report_src = (R3_DIR / "00-BRIDGE-01-R3-REPORT.md").read_text(encoding="utf-8")
    return {
        "reproduced": bool(missing_rc == 2 and "EXIT_CODE_CONTRACT" not in guard_src
                           and "rc 78" in report_src),
        "observation": {
            "r3_out05_missing_arg_rc": missing_rc,
            "r3_out05_ok": out05.get("ok"),
            "r3_guard_has_exit_code_contract": "EXIT_CODE_CONTRACT" in guard_src,
            "r3_guard_constants": [n for n in ("EXIT_CLI_USAGE_ERROR", "EXIT_POLICY_DENIED") if n in guard_src],
            "r3_report_claims_rc78": "rc 78" in report_src,
        },
        "r3_source_refs": ["test-results.json OUT-05 missing_arg_rc=2",
                           "bridge_output_guard.py:L193-207 (no exit-code contract distinction)"],
    }


def _repro_obs02() -> dict:
    r3_report = (R3_DIR / "00-BRIDGE-01-R3-REPORT.md").read_text(encoding="utf-8")
    r3_results = json.loads((R3_DIR / "test-results.json").read_text(encoding="utf-8"))
    r3_log_first = (R3_DIR / "test-log.txt").read_text(encoding="utf-8").splitlines()[0]
    return {
        "reproduced": bool("13:01:15" in r3_report
                           and str(r3_results.get("started_at_kst", "")).endswith("13:01:11+09:00")
                           and r3_log_first.startswith("[2026-12-30T13:01:11.408+09:00]")),
        "evidence_type": "RAW_TIME_CROSS_CHECK (R3 originals unmodified)",
        "observation": {
            "r3_report_contains_130115": "13:01:15" in r3_report,
            "r3_test_results_started_at_kst": r3_results.get("started_at_kst"),
            "r3_test_log_first_line": r3_log_first,
            "r3_finished_at_kst": r3_results.get("finished_at_kst"),
            "corrected_value_kst": "13:01:11",
        },
        "r3_source_refs": ["00-BRIDGE-01-R3-REPORT.md L124 (13:01:15)",
                           "test-results.json L3 (started_at_kst 13:01:11)", "test-log.txt L0 (13:01:11.408)"],
    }


def main(argv: list[str] | None = None) -> int:
    def extra(ap):
        ap.add_argument("--out", default=str(R4_DIR / "pre-fix-counterexamples-r4.json"))
    args, root = GRD.require_cli_output_root(argv, extra_parser=extra)
    residue_before = os.path.lexists(str(PREFIX_TMP))
    if residue_before:
        shutil.rmtree(PREFIX_TMP, ignore_errors=True)
    PREFIX_TMP.mkdir(parents=True, exist_ok=True)
    try:
        r3 = _sums_verify(R3_DIR)
        r2 = _sums_verify(R2_DIR)
        r1 = _sums_verify(R1_DIR)
        n01 = _repro_n01()
        n02 = _repro_n02()
        n03, n05, n06, _raw = _repro_n03_n05_n06()
        n04 = _repro_n04()
        obs01 = _repro_obs01()
        obs02 = _repro_obs02()
        items = [
            {"id": "REB4-N01", "severity": "High", "title": "PRE-A 항목별 관측 의미·원시 증거 결합 부족", **n01},
            {"id": "REB4-N02", "severity": "Medium", "title": "승인 연결과 PRE-B 시간 관계 누락", **n02},
            {"id": "REB4-N03", "severity": "High", "title": "최종 수용 확인의 영속성 공백", **n03},
            {"id": "REB4-N04", "severity": "Medium", "title": "경로 검사와 실제 파일 기록의 객체 보호 분리", **n04},
            {"id": "REB4-N05", "severity": "Medium", "title": "정상 합성 자식의 자동 재실행 허용 표현", **n05},
            {"id": "REB4-N06", "severity": "High", "title": "일반 자식 실패 시 영속 종결 확인 누락", **n06},
            {"id": "REB4-OBS-01", "severity": "Low", "title": "CLI 필수 인자 누락 rc 2와 정책 거부 rc 78 구분 부재",
             "evidence_type": "R3 RESULT/CONTRACT CHECK", **obs01},
            {"id": "REB4-OBS-02", "severity": "Low", "title": "R3 보고서 시작 시각 13:01:15 vs 원시 기록 13:01:11",
             **obs02},
        ]
        reproduced = sum(1 for i in items if i.get("reproduced") is True)
        out = {
            "record_type": "IAAS_REAL_EXECUTION_BRIDGE_01_R4_PRE_FIX_COUNTEREXAMPLES",
            "schema": "reb.r4.pre-fix-counterexamples.1",
            "generated_at_kst": datetime.now(KST).isoformat(timespec="seconds"),
            "baseline": "R3 /workspace/downloads/iaas-real-execution-bridge-01-r3 (read-only import + static read)",
            "counterexample_count": len(items),
            "defect_reproduced_count": reproduced,
            "all_defects_reproduced": reproduced == len(items),
            "r3_baseline_file_count": r3["file_count"],
            "r3_sha256sums_entries": r3["entries"],
            "r3_sha256_matched": r3["matched"],
            "r3_sha256_all_match": bool(r3["all_match"] and r3["entries"] == 34 and r3["file_count"] == 35),
            "r3_sha256sums_sha256": r3["sha256sums_sha256"],
            "r2_baseline_file_count": r2["file_count"],
            "r2_sha256sums_entries": r2["entries"],
            "r2_sha256_all_match": bool(r2["all_match"] and r2["entries"] == 31 and r2["file_count"] == 32),
            "r1_baseline_file_count": r1["file_count"],
            "r1_sha256sums_entries": r1["entries"],
            "r1_sha256_all_match": bool(r1["all_match"] and r1["entries"] == 27 and r1["file_count"] == 28),
            "r3_originals_untouched": True,
            "prefix_tmp_root": str(PREFIX_TMP),
            "counterexamples": items,
        }
    finally:
        shutil.rmtree(PREFIX_TMP, ignore_errors=True)
        try:
            base = Path("/workspace/.tmp/iaas_bridge_01_r4")
            if base.is_dir() and not any(base.iterdir()):
                base.rmdir()
        except OSError:
            pass
    out["prefix_temp_root_residue"] = 0 if not os.path.lexists(str(PREFIX_TMP)) else -1
    try:
        rec = GRD.guarded_create_text(args.out, json.dumps(out, ensure_ascii=False, indent=1) + "\n", root)
    except GRD.OutputRootGuardError as exc:
        print(json.dumps({"ok": False, "guard_refused": True, "code": exc.code, "detail": exc.detail},
                         ensure_ascii=False))
        return GRD.EXIT_POLICY_DENIED
    print(json.dumps({"out": rec["path"], "sha256": rec["sha256"],
                      "counterexample_count": out["counterexample_count"],
                      "defect_reproduced_count": out["defect_reproduced_count"],
                      "all_defects_reproduced": out["all_defects_reproduced"],
                      "reproduced_ids": [i["id"] for i in out["counterexamples"] if i["reproduced"]],
                      "failed_ids": [i["id"] for i in out["counterexamples"] if not i["reproduced"]],
                      "r3_sha256_all_match": out["r3_sha256_all_match"],
                      "prefix_temp_root_residue": out["prefix_temp_root_residue"]}, ensure_ascii=False))
    return 0 if out["all_defects_reproduced"] and out["r3_sha256_all_match"] and out["r3_sha256sums_sha256"] == EXPECTED_R3_SUMS_SHA else 1


if __name__ == "__main__":
    raise SystemExit(main())
