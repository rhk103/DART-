#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS-REAL-EXECUTION-BRIDGE-01-R6 — 교정 전(pre-fix) 반례 재현
(REB6-N01 · REB6-N02 · REB6-N03 · REB6-N04 + REB6-OBS-01).

R5 기준선 `/workspace/downloads/iaas-real-execution-bridge-01-r5/` (37파일, 1,908,761 B,
읽기 전용)을 import/열람만 해서 Astra Handover v14.5 (PILOT-015) Round 6 지적 4건(+비차단
관찰 1건)의 핵심이 R5 코드·산출물에서 실제로 재현됨을 남긴다. R5/R4/R3/R2/R1 폴더에는
아무것도 쓰지 않는다(sys.dont_write_bytecode=True). 합성 임시 경로는 R6 임시 루트
(/workspace/.tmp/iaas_bridge_01_r6/prefix)만 사용하고 종료 시 삭제한다.

--output-root is REQUIRED and force-checked via bridge_output_guard before any write.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shutil
import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.dont_write_bytecode = True

R6_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r6")
R5_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r5")
R4_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r4")
R3_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r3")
R2_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r2")
R1_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r1")
CB_FINAL_DIR = Path("/workspace/downloads/iaas-execution-layer-cb-final-01")
PREFIX_TMP = Path("/workspace/.tmp/iaas_bridge_01_r6/prefix")
KST = timezone(timedelta(hours=9))
CAND_AGG = "3a349c05df097313f7d4b7a0c8b932b5f2e1c7f269f206f17c5a864e492d4182"

sys.path.insert(0, str(R6_DIR))
import bridge_output_guard as GRD  # noqa: E402  (R6 guard — for the --output-root forced write)

# R5 baseline modules are imported read-only with R5 first on sys.path (R6 guard is already loaded).
sys.path.insert(0, str(R5_DIR))
sys.path.insert(0, str(CB_FINAL_DIR))
import bridge_approval as APPR5          # noqa: E402
import bridge_boundary as BND5           # noqa: E402
import bridge_command_pins as CPINS5     # noqa: E402
import bridge_ledger as LEDGER5          # noqa: E402
import bridge_phase_evidence as PHE5     # noqa: E402
import bridge_pipeline as PIPE5          # noqa: E402
import iaas_exec_common as C5            # noqa: E402

EXPECTED_R5_SUMS_SHA = "69b562599016c3fcd953d9b69a24a7a6f601d5fcda593ecdb896d94427edb7dd"


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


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


def _load_r5_guard():
    spec = importlib.util.spec_from_file_location("bridge_output_guard_r5_readonly",
                                                  str(R5_DIR / "bridge_output_guard.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    # Redirect only the allowed roots in memory so the sandbox stays under the R6 prefix tmp;
    # the R5 ownership/cleanup code itself is used unchanged.
    mod.R5_ALLOWED_ROOTS = (str(PREFIX_TMP),)
    return mod


def _approval(now: datetime, *, exec_id: str, appr_id: str, with_pin: bool = False,
              pin=None) -> dict:
    rec = {
        "record_type": "IAAS_APPROVAL_RECORD",
        "approval_unit_id": APPR5.DEFAULT_APPROVAL_UNIT,
        "approval_record_id": appr_id,
        "execution_id": exec_id,
        "approval_status": "APPROVED", "approved_by": "HK",
        "approval_channel": "HK_APPROVAL_CHANNEL_PRIMARY",
        "approval_reference": "R6 prefix counterexample reference (not an issued approval)",
        "approved_at_kst": (now - timedelta(minutes=5)).astimezone(KST).isoformat(timespec="seconds"),
        "expires_at_kst": (now + timedelta(hours=1)).astimezone(KST).isoformat(timespec="seconds"),
        "manifest_sha256": C5.REF_MANIFEST_SHA256,
        "baseline_pins_sha256": C5.REF_BASELINE_PINS_SHA256,
        "expected_ids_sha256": C5.REF_EXPECTED_IDS_SHA256,
        "additional_registry_sha256": C5.REF_EMPTY_ADDITIONAL_SHA256,
        "authorized_actions": ["INDEPENDENT_OFFLINE_EXECUTION"],
        "prohibited_actions": ["NETWORK_ACCESS", "ACTUAL_DEPLOYMENT", "AUTOMATIC_RETRY"],
        "authorized_candidates": ([{"candidate_id": "synthetic_candidate", "version": "0.0.1-synthetic",
                                    "aggregate_sha256": CAND_AGG}] if with_pin else
                                  [{"candidate_id": "runtime_v0284", "version": "0.28.4",
                                    "aggregate_sha256": CAND_AGG}]),
        "resource_limits": {"synthetic_seconds": 300, "job_seconds": 600, "cpu_millicores": 1000,
                            "memory_bytes": 536870912, "processes": 64, "automatic_retries": 0,
                            "additional_charge_microusd": 0, "temp_files_limit": 30,
                            "temp_bytes_limit": 50000000},
        "fixture_only": False,
    }
    if with_pin:
        rec["authorized_command_pins"] = {"synthetic_candidate": pin["pin_digest"]}
        rec["authorized_paths"] = dict(BND5.REAL_EXEC_PROPOSED_PATHS)
    return rec


def _repro_n01() -> dict:
    """REB6-N01 (High): R5 guarded_replace_text accepts a caller-supplied (dev, ino) token as
    ownership evidence and replaces an existing object with no guard creation record."""
    GRD5 = _load_r5_guard()
    sandbox = PREFIX_TMP / "n01"
    sandbox.mkdir(parents=True, exist_ok=True)
    tok_file = sandbox / "token_file.json"
    tok_file.write_text("TOK1", encoding="utf-8")
    st = os.stat(str(tok_file))
    before_ino = int(st.st_ino)
    rep = None
    err = None
    try:
        rep = GRD5.guarded_replace_text(str(tok_file), "TOK2", str(PREFIX_TMP),
                                        owned_identity={"dev": int(st.st_dev), "ino": int(st.st_ino)})
    except BaseException as exc:  # noqa: BLE001
        err = f"{type(exc).__name__}:{exc}"
    after_txt = tok_file.read_text(encoding="utf-8")
    st_after = os.stat(str(tok_file))
    src = (R5_DIR / "bridge_output_guard.py").read_text(encoding="utf-8")
    reproduced = bool(err is None and rep is not None
                      and rep.get("ownership_source") == "CALLER_SUPPLIED_OWNED_IDENTITY"
                      and after_txt == "TOK2" and int(st_after.st_ino) == before_ino
                      and "CALLER_SUPPLIED_OWNED_IDENTITY" in src
                      and "work_unit_id" not in src)
    return {
        "reproduced": reproduced,
        "evidence_type": "EXECUTED_OBSERVATION (R5 guard read-only import; sandbox under R6 tmp only)",
        "observation": {
            "r5_existing_plain_file_no_guard_create_record": True,
            "r5_caller_supplied_identity_matches_current": True,
            "r5_replace_error": err,
            "r5_replace_succeeded": bool(rep and rep.get("ok") is True),
            "r5_ownership_source": rep.get("ownership_source") if rep else None,
            "r5_content_after": after_txt,
            "r5_same_inode_modified_in_place": (int(st_after.st_ino) == before_ino),
            "r5_guard_has_work_unit_registry": "work_unit_id" in src,
        },
        "r5_source_refs": [
            "bridge_output_guard.py:L563-572 (caller-supplied owned_identity becomes ownership)",
            "bridge_output_guard.py:L547-616 (guarded_replace_text accepts CALLER_SUPPLIED_OWNED_IDENTITY)",
        ],
    }


def _repro_n02() -> dict:
    """REB6-N02 (Medium): R5 cleanup compares lstat(path) then unlinks path later without a
    dirfd-pinned O_NOFOLLOW recheck; an object swapped into the path in that window is deleted."""
    GRD5 = _load_r5_guard()
    sandbox = PREFIX_TMP / "n02"
    sandbox.mkdir(parents=True, exist_ok=True)
    target = sandbox / "artifact.json"
    moved = sandbox / "our_object_moved.json"
    orig_write = GRD5._write_all
    orig_unlink = os.unlink
    swap_obs = {"swapped_between_compare_and_unlink": False}

    def fail_write(fd, data):
        raise OSError("INJECTED_PREFIX_R6_WRITE_FAILURE")

    def swapping_unlink(path, *a, **k):
        # R5 handled cleanup: lstat(path) already matched our inode; now at the unlink step we
        # swap the path to a DIFFERENT object before the real unlink(path) runs.
        if os.path.normpath(str(path)) == os.path.normpath(str(target)) and not swap_obs["swapped_between_compare_and_unlink"]:
            swap_obs["swapped_between_compare_and_unlink"] = True
            os.rename(str(target), str(moved))
            with open(str(target), "wb") as fh:
                fh.write(b"FOREIGN-OTHER-OBJECT")
        return orig_unlink(path, *a, **k)

    GRD5._write_all = fail_write
    os.unlink = swapping_unlink
    caught = None
    cleanup = None
    try:
        try:
            GRD5.guarded_create_text(str(target), "OUR-DATA", str(PREFIX_TMP))
        except BaseException as exc:  # noqa: BLE001
            caught = exc
            cleanup = getattr(exc, "cleanup_record", None) or getattr(exc, "cleanup", None)
    finally:
        GRD5._write_all = orig_write
        os.unlink = orig_unlink
    foreign_exists = target.is_file()
    foreign_content = target.read_bytes() if foreign_exists else None
    src = (R5_DIR / "bridge_output_guard.py").read_text(encoding="utf-8")
    reproduced = bool(swap_obs["swapped_between_compare_and_unlink"]
                      and isinstance(cleanup, dict)
                      and cleanup.get("outcome") == "REMOVED_OWN_CREATED_OBJECT"
                      and cleanup.get("removed") is True
                      and foreign_exists is False
                      and cleanup.get("residual_preserved") is False
                      and moved.is_file()
                      and "dir_fd=" not in src.split("def _cleanup_created_file")[1].split("def _create_guarded")[0]
                      and "quarantine" not in src.split("def _cleanup_created_file")[1].split("def _create_guarded")[0])
    return {
        "reproduced": reproduced,
        "evidence_type": "EXECUTED_OBSERVATION (R5 guard read-only import; hook swaps path at unlink step)",
        "observation": {
            "r5_cleanup_outcome": cleanup.get("outcome") if isinstance(cleanup, dict) else None,
            "r5_cleanup_removed": cleanup.get("removed") if isinstance(cleanup, dict) else None,
            "r5_cleanup_residual_preserved": cleanup.get("residual_preserved") if isinstance(cleanup, dict) else None,
            "r5_foreign_object_still_present_after_cleanup": foreign_exists,
            "r5_foreign_object_content_after": foreign_content.decode() if foreign_content else None,
            "r5_our_created_object_moved_aside_exists": moved.is_file(),
            "r5_cleanup_uses_dirfd_no_follow_or_quarantine": False,
        },
        "r5_source_refs": [
            "bridge_output_guard.py:L396-456 (cleanup closes fd, lstat(path), then os.unlink(path))",
        ],
    }


def _run_r5_pipeline_for_n03() -> dict:
    sandbox_tmp = PREFIX_TMP / "n03_tmp"
    exec_id = "EXEC-PREFIX-R6-N03"
    now = datetime.now(timezone.utc)
    preview = BND5.build_synthetic_boundary(exec_id, bridge_tmp_root=str(sandbox_tmp),
                                            bridge_out_dir=str(R5_DIR))
    work_dir = preview.temp_root + "/work"
    result_slot = preview.output_root + "/results/result.json"
    pin = CPINS5.build_candidate_command_pin(
        candidate_id="synthetic_candidate", candidate_version="0.0.1-synthetic",
        script_path=str(R5_DIR / "bridge_test_child.py"), work_dir=work_dir,
        result_slot_path=result_slot,
        child_args=["--mode", "emit_result", "--file", result_slot, "--execution-id", exec_id],
        write_policy={"mode": "BOUNDED_FILE_WRITE", "max_file_bytes": 65536})
    env_id = f"SYNTH_SANDBOX_ENV:{exec_id}"
    pre_a = PHE5.build_pre_a_evidence(
        execution_id=exec_id, candidate_id="synthetic_candidate",
        candidate_aggregate_sha256=CAND_AGG, execution_environment=env_id,
        completed_at_utc=PHE5.utc_iso(now - timedelta(seconds=150)))
    rec = _approval(now, exec_id=exec_id, appr_id="PREFIX-R6-APPR-N03", with_pin=True, pin=pin)
    rec["pre_a_evidence_sha256"] = pre_a["pre_a_evidence_sha256"]
    raw = (json.dumps(rec, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    sha = _sha(raw)
    req = {"execution_id": exec_id, "candidate_id": "synthetic_candidate",
           "candidate_version": "0.0.1-synthetic", "candidate_aggregate_sha256": CAND_AGG,
           "requested_action": "INDEPENDENT_OFFLINE_EXECUTION",
           "command_pin_sha256": pin["pin_digest"],
           "paths": {"temp_root": rec["authorized_paths"]["temp_root"],
                     "output_root": rec["authorized_paths"]["output_root"],
                     "ledger_root": rec["authorized_paths"]["ledger_root"],
                     "exact_slots": rec["authorized_paths"]["exact_slots"]}}
    env = {"expected_approval_unit_id": APPR5.DEFAULT_APPROVAL_UNIT,
           "manifest_sha256": C5.REF_MANIFEST_SHA256,
           "baseline_pins_sha256": C5.REF_BASELINE_PINS_SHA256,
           "expected_ids_sha256": C5.REF_EXPECTED_IDS_SHA256,
           "additional_registry_sha256": C5.REF_EMPTY_ADDITIONAL_SHA256}
    phase = PHE5.build_phase_after_approval(pre_a, approval_record_id=rec["approval_record_id"],
                                            approval_sha256=sha)
    # In-memory patch ONLY: R5 ledger returns a NORMAL final_acceptance_state result with
    # confirmed=False + content mismatch on the post-commit re-read (read itself succeeds).
    orig_real_fa = LEDGER5.BridgeLedger.final_acceptance_state

    def forged_final_acceptance_state(self, *a, **k):
        st = orig_real_fa(self, *a, **k)
        if isinstance(st, dict) and st.get("confirmed") is True:
            forged = dict(st)
            forged["confirmed"] = False
            forged["record_present"] = True
            forged["reason"] = "FINAL_ACCEPTANCE_RECORD_CONTENT_MISMATCH"
            forged["mismatch_reasons"] = ["INJECTED_R5_POST_COMMIT_CONTENT_MISMATCH"]
            chk = dict(st.get("checks") or {})
            chk["sealed_receipt_matches_completion_event"] = False
            forged["checks"] = chk
            return forged
        return st

    LEDGER5.BridgeLedger.final_acceptance_state = forged_final_acceptance_state
    try:
        res = PIPE5.run_synthetic_execution_pipeline(
            execution_id=exec_id, approval_record=rec, request=req, env_pins=env,
            phase_state=phase, command_pin=pin, candidate_id="synthetic_candidate",
            sandbox_tmp_root=str(sandbox_tmp), environment_id=env_id)
    finally:
        LEDGER5.BridgeLedger.final_acceptance_state = orig_real_fa
    return res


def _repro_n03() -> dict:
    """REB6-N03 (High): R5 pipeline marks POST_COMMIT_REREAD_VERIFIED and
    final_acceptance_confirmed=True although final_acceptance_state returned confirmed=False."""
    res = _run_r5_pipeline_for_n03()
    ps = res.get("final_acceptance_post_state") or {}
    reproduced = bool(res.get("completed") is True
                      and res.get("final_acceptance_transaction_committed") is True
                      and ps.get("confirmed") is False
                      and res.get("final_acceptance_post_commit_reread_verified") is True
                      and res.get("final_acceptance_post_read_state") == "POST_COMMIT_REREAD_VERIFIED"
                      and res.get("final_acceptance_confirmed") is True)
    return {
        "reproduced": reproduced,
        "evidence_type": "EXECUTED_OBSERVATION (R5 pipeline read-only import; in-memory forged post-read result)",
        "observation": {
            "r5_completed": res.get("completed"),
            "r5_transaction_committed": res.get("final_acceptance_transaction_committed"),
            "r5_post_state_confirmed": ps.get("confirmed"),
            "r5_post_state_reason": ps.get("reason"),
            "r5_post_state_mismatch_reasons": ps.get("mismatch_reasons"),
            "r5_post_commit_reread_verified": res.get("final_acceptance_post_commit_reread_verified"),
            "r5_post_read_state": res.get("final_acceptance_post_read_state"),
            "r5_final_acceptance_confirmed": res.get("final_acceptance_confirmed"),
        },
        "r5_source_refs": [
            "bridge_pipeline.py:L1191-1201 (read exception-free => VERIFIED=True unconditionally)",
            "bridge_pipeline.py:L1207-1208 (completed=True, final_acceptance_confirmed=True unconditionally)",
        ],
    }


def _repro_n04() -> dict:
    """REB6-N04 (Medium): R5 recover() relabels an existing content-mismatched confirmation
    record as final_acceptance_record_present=False / RECORD_ABSENT."""
    sandbox = PREFIX_TMP / "n04"
    led_root = sandbox / "ledger"
    temp_root = sandbox / "temp"
    led_root.mkdir(parents=True, exist_ok=True)
    temp_root.mkdir(parents=True, exist_ok=True)
    ex_id = "EXEC-PREFIX-R6-N04"
    appr_id = "PREFIX-R6-APPR-N04"
    sha = _sha(b"prefix-r6-approval-n04")
    pin = _sha(b"prefix-r6-pin-n04")
    rb, eb, sb = b'{"result": true}', b'{"evidence": true}', b'{"sealed": true}'
    rp, ep, sp = sandbox / "result.json", sandbox / "evidence.json", sandbox / "sealed.json"
    rp.write_bytes(rb); ep.write_bytes(eb); sp.write_bytes(sb)
    db = led_root / "ledger.db"
    led = LEDGER5.init_ledger(str(db), execution_temp_root=str(temp_root))
    try:
        led.create_execution(ex_id, appr_id, sha, candidate_id="c", command_pin_sha256=pin)
        led.mark_validated(ex_id); led.mark_authorized(ex_id)
        led.consume_approval(appr_id, ex_id, sha)
        led.acquire_dispatch(ex_id, "tok-n04", approval_record_id=appr_id, approval_sha256=sha,
                             command_pin_sha256=pin)
        led.mark_running(ex_id, os.getpid(), "tok-n04")
        led.capture_result(ex_id, str(rp), _sha(rb), "tok-n04")
        led.record_evidence(ex_id, str(ep), _sha(eb), "SYNTHETIC")
        led.mark_verified(ex_id, _sha(rb))
        led.complete(ex_id, result_path=str(rp), result_sha256=_sha(rb),
                     sealed_receipt_path=str(sp), sealed_receipt_sha256=_sha(sb))
        led.confirm_final_acceptance(ex_id, evidence_sha256=_sha(eb), result_sha256=_sha(rb),
                                     sealed_receipt_sha256=_sha(sb), command_pin_sha256=pin,
                                     approval_sha256=sha)
    finally:
        led.close()
    con = sqlite3.connect(str(db))
    con.execute("DROP TRIGGER final_acceptance_no_update")
    con.execute("UPDATE final_acceptance SET sealed_receipt_sha256=? WHERE execution_id=?",
                ("0" * 64, ex_id))
    con.execute("CREATE TRIGGER final_acceptance_no_update BEFORE UPDATE ON final_acceptance "
                "BEGIN SELECT RAISE(ABORT, 'FINAL_ACCEPTANCE_APPEND_ONLY'); END")
    con.commit(); con.close()
    led = LEDGER5.open_ledger(str(db))
    try:
        fas = led.final_acceptance_state(ex_id)
        rec = led.recover(ex_id)
    finally:
        led.close()
    reproduced = bool(fas.get("confirmed") is False and fas.get("record_present") is True
                      and fas.get("reason") == "FINAL_ACCEPTANCE_RECORD_CONTENT_MISMATCH"
                      and rec.get("final_acceptance_record_present") is False
                      and rec.get("reason_code") == "FINAL_ACCEPTANCE_CONFIRMED_RECORD_ABSENT"
                      and rec.get("action") == "COMPLETED_FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION")
    return {
        "reproduced": reproduced,
        "evidence_type": "EXECUTED_OBSERVATION (R5 ledger read-only import; tampered sandbox ledger)",
        "observation": {
            "r5_final_acceptance_state_confirmed": fas.get("confirmed"),
            "r5_final_acceptance_state_record_present": fas.get("record_present"),
            "r5_final_acceptance_state_reason": fas.get("reason"),
            "r5_final_acceptance_state_mismatch_reasons": fas.get("mismatch_reasons"),
            "r5_recover_action": rec.get("action"),
            "r5_recover_record_present": rec.get("final_acceptance_record_present"),
            "r5_recover_reason_code": rec.get("reason_code"),
            "r5_recover_mismatch_reasons": rec.get("final_acceptance_mismatch_reasons"),
            "r5_recover_checks": rec.get("final_acceptance_checks"),
        },
        "r5_source_refs": [
            "bridge_ledger.py:L1085-1093 (all non-confirmed cases return record_present=False + RECORD_ABSENT)",
        ],
    }


def _repro_obs01() -> dict:
    """REB6-OBS-01 (Low): R5 contract says tie-break requires an event SEQ but the implementation
    uses the stage_events array position and succeeds with NO explicit seq field at all."""
    now = datetime.now(timezone.utc)
    exec_id = "EXEC-PREFIX-R6-OBS01"
    rec = _approval(now, exec_id=exec_id, appr_id="PREFIX-R6-APPR-OBS01")
    pre_a = PHE5.build_pre_a_evidence(
        execution_id=exec_id, candidate_id="runtime_v0284",
        candidate_aggregate_sha256=CAND_AGG, execution_environment="SYNTH_ENV:PREFIX-OBS01",
        completed_at_utc=PHE5.utc_iso(now - timedelta(seconds=150)))
    raw = (json.dumps(rec, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    sha = _sha(raw)
    phase = PHE5.build_phase_after_approval(pre_a, approval_record_id=rec["approval_record_id"],
                                            approval_sha256=sha)
    # make link == PRE-B equal, remove explicit seq fields, recompute chain digests
    phase["pre_a_approval_link"]["linked_at_utc"] = phase["pre_b"]["performed_at_utc"]
    link = phase["pre_a_approval_link"]
    link["link_sha256"] = PHE5.sha256_canonical({k: v for k, v in link.items() if k != "link_sha256"})
    for ev in phase.get("stage_events", []):
        if ev.get("stage") == "PRE_A_APPROVAL_LINK":
            ev["at_utc"] = link["linked_at_utc"]
            ev["link_sha256"] = link["link_sha256"]
    for ev in phase.get("stage_events", []):
        ev.pop("seq", None)
    prev = "GENESIS"
    for ev in phase.get("stage_events", []):
        ev["prev_digest"] = prev
        ev["digest"] = PHE5.event_digest(ev)
        prev = ev["digest"]
    po = APPR5.check_phase_order(phase, expected_execution_id=exec_id,
                                 expected_approval_record_id=rec["approval_record_id"],
                                 expected_approval_sha256=sha)
    proofs = po.get("equal_timestamp_order_proofs") or []
    link_pb = next((p for p in proofs if p.get("left_stage") == "PRE_A_APPROVAL_LINK"
                    and p.get("right_stage") == "PRE_B"), {})
    contract = PHE5.STAGE_TIME_RELATION_CONTRACT
    src = (R5_DIR / "bridge_approval.py").read_text(encoding="utf-8")
    reproduced = bool(po.get("ok") is True and po.get("order_proven") is True
                      and link_pb.get("equal") is True and link_pb.get("proven") is True
                      and link_pb.get("method") == "STAGE_EVENT_SEQUENCE_ORDER"
                      and link_pb.get("left_seq") == 2 and link_pb.get("right_seq") == 3
                      and "sequence_source" not in link_pb
                      and contract.get("tie_break_requires_event_seq") is True
                      and "canonical_event_sequence_source" not in contract
                      and "seq" not in phase["stage_events"][2]
                      and 'if "seq" in ev and ev.get("seq") != idx' in src)
    return {
        "reproduced": reproduced,
        "evidence_type": "EXECUTED_OBSERVATION (R5 phase/approval read-only import; explicit seq removed)",
        "observation": {
            "r5_contract_tie_break_requires_event_seq": contract.get("tie_break_requires_event_seq"),
            "r5_contract_has_canonical_sequence_source": "canonical_event_sequence_source" in contract,
            "r5_events_have_explicit_seq_field": any("seq" in e for e in phase["stage_events"]),
            "r5_check_phase_order_ok_without_explicit_seq": po.get("ok"),
            "r5_order_proven_without_explicit_seq": po.get("order_proven"),
            "r5_link_pre_b_proof": link_pb,
            "r5_proof_has_sequence_source_field": "sequence_source" in link_pb,
            "r5_seq_field_only_checked_when_present": 'if "seq" in ev and ev.get("seq") != idx' in src,
        },
        "r5_source_refs": [
            "bridge_approval.py:L450-455 (seq field checked only when present)",
            "bridge_approval.py:L751-758 (tie proof uses event_seq map built from array index idx)",
            "bridge_phase_evidence.py:L89-97 (contract says tie_break_requires_event_seq True without defining array position)",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    def extra(ap):
        ap.add_argument("--out", default=str(R6_DIR / "pre-fix-counterexamples-r6.json"))
    args, root = GRD.require_cli_output_root(argv, extra_parser=extra)
    if os.path.lexists(str(PREFIX_TMP)):
        shutil.rmtree(PREFIX_TMP, ignore_errors=True)
    PREFIX_TMP.mkdir(parents=True, exist_ok=True)
    try:
        r5 = _sums_verify(R5_DIR)
        r4 = _sums_verify(R4_DIR)
        r3 = _sums_verify(R3_DIR)
        r2 = _sums_verify(R2_DIR)
        r1 = _sums_verify(R1_DIR)
        n01 = _repro_n01()
        n02 = _repro_n02()
        n03 = _repro_n03()
        n04 = _repro_n04()
        obs01 = _repro_obs01()
        items = [
            {"id": "REB6-N01", "severity": "High",
             "title": "교체 대상 파일 식별과 작업 소유권 혼동(호출자 dev/ino 소유권 인정)", **n01},
            {"id": "REB6-N02", "severity": "Medium",
             "title": "실패 정리의 마지막 객체 확인과 삭제 일관성 부족", **n02},
            {"id": "REB6-N03", "severity": "High",
             "title": "사후 조회 내용 불일치를 VERIFIED 및 최종 수용 성공으로 표시 가능", **n03},
            {"id": "REB6-N04", "severity": "Medium",
             "title": "회복 결과에서 기록 부재와 내용 불일치 재혼합", **n04},
            {"id": "REB6-OBS-01", "severity": "Low",
             "title": "명시적 seq와 검증된 사건 배열 위치의 계약 표현 불일치", **obs01},
        ]
        reproduced = sum(1 for i in items if i.get("reproduced") is True)
        out = {
            "record_type": "IAAS_REAL_EXECUTION_BRIDGE_01_R6_PRE_FIX_COUNTEREXAMPLES",
            "schema": "reb.r6.pre-fix-counterexamples.1",
            "generated_at_kst": datetime.now(KST).isoformat(timespec="seconds"),
            "baseline": "R5 /workspace/downloads/iaas-real-execution-bridge-01-r5 (read-only import + static read)",
            "formal_defect_ids": ["REB6-N01", "REB6-N02", "REB6-N03", "REB6-N04"],
            "observation_ids": ["REB6-OBS-01"],
            "counterexample_count": len(items),
            "defect_reproduced_count": reproduced,
            "all_defects_reproduced": reproduced == len(items),
            "r5_baseline_file_count": r5["file_count"],
            "r5_sha256sums_entries": r5["entries"],
            "r5_sha256_matched": r5["matched"],
            "r5_sha256_all_match": bool(r5["all_match"] and r5["entries"] == 36 and r5["file_count"] == 37),
            "r5_sha256sums_sha256": r5["sha256sums_sha256"],
            "r4_baseline_file_count": r4["file_count"],
            "r4_sha256sums_entries": r4["entries"],
            "r4_sha256_all_match": bool(r4["all_match"] and r4["entries"] == 34 and r4["file_count"] == 35),
            "r3_baseline_file_count": r3["file_count"],
            "r3_sha256sums_entries": r3["entries"],
            "r3_sha256_all_match": bool(r3["all_match"] and r3["entries"] == 34 and r3["file_count"] == 35),
            "r2_baseline_file_count": r2["file_count"],
            "r2_sha256sums_entries": r2["entries"],
            "r2_sha256_all_match": bool(r2["all_match"] and r2["entries"] == 31 and r2["file_count"] == 32),
            "r1_baseline_file_count": r1["file_count"],
            "r1_sha256sums_entries": r1["entries"],
            "r1_sha256_all_match": bool(r1["all_match"] and r1["entries"] == 27 and r1["file_count"] == 28),
            "r5_originals_untouched": True,
            "prefix_tmp_root": str(PREFIX_TMP),
            "counterexamples": items,
        }
    finally:
        shutil.rmtree(PREFIX_TMP, ignore_errors=True)
        try:
            base = Path("/workspace/.tmp/iaas_bridge_01_r6")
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
                      "r5_sha256_all_match": out["r5_sha256_all_match"],
                      "prefix_temp_root_residue": out["prefix_temp_root_residue"]}, ensure_ascii=False))
    return 0 if (out["all_defects_reproduced"] and out["r5_sha256_all_match"]
                 and out["r5_sha256sums_sha256"] == EXPECTED_R5_SUMS_SHA) else 1


if __name__ == "__main__":
    raise SystemExit(main())
