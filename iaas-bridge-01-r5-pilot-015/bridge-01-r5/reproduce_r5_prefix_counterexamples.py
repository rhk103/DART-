#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS-REAL-EXECUTION-BRIDGE-01-R5 — 교정 전(pre-fix) 반례 재현 (REB5-N02 · REB5-N01 · REB5-OBS-01).

R4 기준선 `/workspace/downloads/iaas-real-execution-bridge-01-r4/` (35파일, 1,782,078 B,
읽기 전용)을 import/열람만 해서 Astra Handover v14.4 (PILOT-014) Round 5 지적 3건의 핵심이
R4 코드·산출물에서 실제로 재현됨을 남긴다. R4/R3/R2/R1 폴더에는 아무것도 쓰지 않는다
(sys.dont_write_bytecode=True). 합성 임시 경로는 R5 임시 루트(/workspace/.tmp/iaas_bridge_01_r5/prefix)만
사용하고 종료 시 삭제한다. R4의 bridge_output_guard는 별도 모듈명으로 읽기 전용 로드한다.

--output-root is REQUIRED and force-checked via bridge_output_guard before any write.
"""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import os
import shutil
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.dont_write_bytecode = True

R5_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r5")
R4_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r4")
R3_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r3")
R2_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r2")
R1_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r1")
CB_FINAL_DIR = Path("/workspace/downloads/iaas-execution-layer-cb-final-01")
PREFIX_TMP = Path("/workspace/.tmp/iaas_bridge_01_r5/prefix")
KST = timezone(timedelta(hours=9))
CAND_AGG = "3a349c05df097313f7d4b7a0c8b932b5f2e1c7f269f206f17c5a864e492d4182"

sys.path.insert(0, str(R5_DIR))
import bridge_output_guard as GRD  # noqa: E402  (R5 guard — for the --output-root forced write)

EXPECTED_R4_SUMS_SHA = "d1899f846b88b46f01edaaaf710e30adbbfe481a90d92952a4e6cca4e4b14474"
EXPECTED_R3_SUMS_SHA = "ede48481890a62ad3e45b50f5ae617cb9bedf6dcf6f27c345cf28213efd8a232"
EXPECTED_R4_PREFIX_SHA = "e219824b2123d5955f13a9c9031a3c7af455b840221483c1f42c7982aa41606d"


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


def _load_r4_guard():
    spec = importlib.util.spec_from_file_location("bridge_output_guard_r4_readonly",
                                                  str(R4_DIR / "bridge_output_guard.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _load_r4_modules():
    """Read-only import of the R4 baseline modules (R4_DIR first on sys.path)."""
    sys.path.insert(0, str(R4_DIR))
    sys.path.insert(0, str(CB_FINAL_DIR))
    import bridge_approval as APPR4            # noqa: E402
    import bridge_boundary as BND4             # noqa: E402
    import bridge_command_pins as CPINS4       # noqa: E402
    import bridge_ledger as LEDGER4            # noqa: E402
    import bridge_phase_evidence as PHE4       # noqa: E402
    import bridge_pipeline as PIPE4            # noqa: E402
    import iaas_exec_common as C4              # noqa: E402
    return {"APPR4": APPR4, "BND4": BND4, "CPINS4": CPINS4, "LEDGER4": LEDGER4,
            "PHE4": PHE4, "PIPE4": PIPE4, "C4": C4}


def _approval(APPR4, C4, now: datetime) -> dict:
    return {
        "record_type": "IAAS_APPROVAL_RECORD",
        "approval_unit_id": APPR4.DEFAULT_APPROVAL_UNIT,
        "approval_record_id": "PREFIX-R5-APPROVAL-0001",
        "execution_id": "EXEC-PREFIX-R5-0001",
        "approval_status": "APPROVED", "approved_by": "HK",
        "approval_channel": "HK_APPROVAL_CHANNEL_PRIMARY",
        "approval_reference": "R5 prefix counterexample reference (not an issued approval)",
        "approved_at_kst": (now - timedelta(minutes=5)).astimezone(KST).isoformat(timespec="seconds"),
        "expires_at_kst": (now + timedelta(hours=1)).astimezone(KST).isoformat(timespec="seconds"),
        "manifest_sha256": C4.REF_MANIFEST_SHA256,
        "baseline_pins_sha256": C4.REF_BASELINE_PINS_SHA256,
        "expected_ids_sha256": C4.REF_EXPECTED_IDS_SHA256,
        "additional_registry_sha256": C4.REF_EMPTY_ADDITIONAL_SHA256,
        "authorized_actions": ["INDEPENDENT_OFFLINE_EXECUTION"],
        "prohibited_actions": ["NETWORK_ACCESS", "ACTUAL_DEPLOYMENT", "AUTOMATIC_RETRY"],
        "authorized_candidates": [{"candidate_id": "runtime_v0284", "version": "0.28.4",
                                   "aggregate_sha256": CAND_AGG}],
        "resource_limits": {"synthetic_seconds": 300, "job_seconds": 600, "cpu_millicores": 1000,
                            "memory_bytes": 536870912, "processes": 64, "automatic_retries": 0,
                            "additional_charge_microusd": 0, "temp_files_limit": 30,
                            "temp_bytes_limit": 50000000},
        "fixture_only": False,
    }


def _repro_n02(G) -> dict:
    """REB5-N02 (High): R4 failure cleanup unlinks by PATH without checking file-object ownership."""
    GRD4 = G["GRD4"]
    sandbox = PREFIX_TMP / "n02"
    sandbox.mkdir(parents=True, exist_ok=True)
    target = sandbox / "artifact.json"
    moved = sandbox / "our_opened_inode_moved_aside.json"
    orig_write = GRD4._write_all

    def swapped_write(fd, data):
        # The fd still holds the inode we created via O_EXCL; it is moved aside and a DIFFERENT
        # regular file object is placed at the same path, then the write fails.
        os.rename(str(target), str(moved))
        with open(str(target), "wb") as fh:
            fh.write(b"FOREIGN-OTHER-OBJECT")
        raise OSError("INJECTED_PREFIX_R5_WRITE_FAILURE_AFTER_SWAP")

    GRD4._write_all = swapped_write
    caught = None
    try:
        try:
            # R4 _create_guarded(p, real, data) — same function reachable via guarded_create_text
            GRD4._create_guarded(str(target), os.path.realpath(str(target)), b"OUR-DATA")
        except BaseException as exc:  # noqa: BLE001
            caught = exc
    finally:
        GRD4._write_all = orig_write
    foreign_exists = target.is_file()
    foreign_content = target.read_bytes() if foreign_exists else None
    guard_src = (R4_DIR / "bridge_output_guard.py").read_text(encoding="utf-8")
    return {
        "reproduced": bool(caught is not None and foreign_exists is False),
        "evidence_type": "EXECUTED_OBSERVATION (R4 guard read-only import; sandbox under R5 tmp only)",
        "observation": {
            "r4_raised": type(caught).__name__ if caught else None,
            "r4_foreign_object_existed_at_path_before_cleanup": True,
            "r4_foreign_object_content_expected": "FOREIGN-OTHER-OBJECT",
            "r4_foreign_object_still_present_after_failure_cleanup": foreign_exists,
            "r4_foreign_object_content_after": foreign_content.decode() if foreign_content else None,
            "r4_our_opened_object_moved_aside_exists": moved.is_file(),
            "r4_cleanup_used_os_stat_regular_then_unlink": (
                "fst = os.stat(p)" in guard_src and "os.unlink(p)" in guard_src),
            "r4_cleanup_checks_dev_ino_before_unlink": (
                "st_dev" in guard_src.split("except OutputRootGuardError:")[1].split("def stat_is_regular")[0]
                if "except OutputRootGuardError:" in guard_src else None),
            "r4_guarded_replace_has_ownership_gate": "WRITE_REPLACE_OWNERSHIP_UNCONFIRMED" in guard_src,
        },
        "r4_source_refs": ["bridge_output_guard.py:L303-330 (_create_guarded except: os.stat regular -> os.unlink(p) without dev/ino ownership check)",
                           "bridge_output_guard.py:L363-410 (guarded_replace_text has no work-unit ownership check)"],
    }


def _repro_n01(G) -> dict:
    """REB5-N01 (Medium): R4 approval link is not in the stage_events sequence chain; a tie is
    accepted by the >= comparison without any event-sequence order proof."""
    PHE4, APPR4, C4 = G["PHE4"], G["APPR4"], G["C4"]
    now = datetime.now(timezone.utc)
    rec = _approval(APPR4, C4, now)
    rec["execution_id"] = "EXEC-PREFIX-R5-0001"
    pre_a = PHE4.build_pre_a_evidence(
        execution_id="EXEC-PREFIX-R5-0001", candidate_id="runtime_v0284",
        candidate_aggregate_sha256=CAND_AGG, execution_environment="SYNTH_ENV:PREFIX-N01",
        completed_at_utc=PHE4.utc_iso(now - timedelta(seconds=150)))
    raw = (json.dumps(rec, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    sha = _sha(raw)
    phase = PHE4.build_phase_after_approval(pre_a, approval_record_id=rec["approval_record_id"],
                                            approval_sha256=sha)
    # tie: approval link time == PRE-B time (R4 allows >= and claims seq tie-break)
    phase["pre_a_approval_link"]["linked_at_utc"] = phase["pre_b"]["performed_at_utc"]
    link = phase["pre_a_approval_link"]
    link["link_sha256"] = PHE4.sha256_canonical({k: v for k, v in link.items() if k != "link_sha256"})
    stages = [e.get("stage") for e in phase.get("stage_events", [])]
    po = APPR4.check_phase_order(phase, expected_execution_id=rec["execution_id"],
                                 expected_approval_record_id=rec["approval_record_id"],
                                 expected_approval_sha256=sha)
    seq = getattr(PHE4, "PHASE_SEQUENCE", ())
    proof_available = any("equal_timestamp" in str(k) for k in (po or {}).keys())
    return {
        "reproduced": bool(po.get("ok") is True and po.get("order_proven") is True
                           and "PRE_A_APPROVAL_LINK" not in stages
                           and "PRE_A_APPROVAL_LINK" not in tuple(seq)
                           and proof_available is False),
        "evidence_type": "EXECUTED_OBSERVATION (R4 phase/approval read-only import)",
        "observation": {
            "r4_stage_events_stages": stages,
            "r4_phase_sequence": list(seq),
            "r4_link_stage_present_in_chain": "PRE_A_APPROVAL_LINK" in stages,
            "r4_link_time_equals_pre_b_time": (phase["pre_a_approval_link"]["linked_at_utc"]
                                               == phase["pre_b"]["performed_at_utc"]),
            "r4_check_phase_order_ok_with_tie": po.get("ok"),
            "r4_order_proven_with_tie": po.get("order_proven"),
            "r4_has_equal_timestamp_order_proofs": proof_available,
            "r4_required_events_missing_link": True,
            "r4_contract_mentions_seq_tie_break": "STAGE_EVENT_SEQUENCE_ORDER"
                                                  in str(PHE4.STAGE_TIME_RELATION_CONTRACT),
        },
        "r4_source_refs": ["bridge_phase_evidence.py:L580-628 (stage_events pushes HK_D7/PRE_B/DISPATCH only; link has no event)",
                           "bridge_approval.py:L651-658 (required event list = PRE_A/HK_D7/PRE_B/DISPATCH only)"],
    }


def _repro_obs01(G) -> dict:
    """REB5-OBS-01 (Medium): R4 final_acceptance_state does not cross-check confirmation_event_seq
    or the sealed receipt hash; tampered row still reports confirmed=True."""
    import sqlite3
    LEDGER4 = G["LEDGER4"]
    sandbox = PREFIX_TMP / "obs01"
    led_root = sandbox / "ledger"
    temp_root = sandbox / "temp"
    led_root.mkdir(parents=True, exist_ok=True)
    temp_root.mkdir(parents=True, exist_ok=True)
    ex_id = "EXEC-PREFIX-R5-OBS01"
    appr_id = "PREFIX-R5-APPR-OBS01"
    sha = _sha(b"prefix-r5-approval")
    pin = _sha(b"prefix-r5-pin")
    rb = b'{"result": true}'
    eb = b'{"evidence": true}'
    sb = b'{"sealed": true}'
    rp = sandbox / "result.json"
    ep = sandbox / "evidence.json"
    sp = sandbox / "sealed.json"
    rp.write_bytes(rb)
    ep.write_bytes(eb)
    sp.write_bytes(sb)
    db = led_root / "ledger.db"
    led = LEDGER4.init_ledger(str(db), execution_temp_root=str(temp_root))
    try:
        led.create_execution(ex_id, appr_id, sha, candidate_id="c", command_pin_sha256=pin)
        led.mark_validated(ex_id)
        led.mark_authorized(ex_id)
        led.consume_approval(appr_id, ex_id, sha)
        led.acquire_dispatch(ex_id, "tok-obs01", approval_record_id=appr_id, approval_sha256=sha,
                             command_pin_sha256=pin)
        led.mark_running(ex_id, os.getpid(), "tok-obs01")
        led.capture_result(ex_id, str(rp), _sha(rb), "tok-obs01")
        led.record_evidence(ex_id, str(ep), _sha(eb), "SYNTHETIC")
        led.mark_verified(ex_id, _sha(rb))
        led.complete(ex_id, result_path=str(rp), result_sha256=_sha(rb),
                     sealed_receipt_path=str(sp), sealed_receipt_sha256=_sha(sb))
        conf = led.confirm_final_acceptance(ex_id, evidence_sha256=_sha(eb), result_sha256=_sha(rb),
                                            sealed_receipt_sha256=_sha(sb), command_pin_sha256=pin,
                                            approval_sha256=sha)
    finally:
        led.close()
    # tamper: wrong confirmation_event_seq and wrong sealed receipt hash in the confirmation row
    # (sandbox ledger only; the append-only trigger is restored afterwards so R4's strict schema
    # verification re-opens the ledger)
    con = sqlite3.connect(str(db))
    con.execute("DROP TRIGGER final_acceptance_no_update")
    con.execute("UPDATE final_acceptance SET confirmation_event_seq=?, sealed_receipt_sha256=? "
                "WHERE execution_id=?", (999999, "0" * 64, ex_id))
    con.execute("CREATE TRIGGER final_acceptance_no_update BEFORE UPDATE ON final_acceptance "
                "BEGIN SELECT RAISE(ABORT, 'FINAL_ACCEPTANCE_APPEND_ONLY'); END")
    con.commit()
    con.close()
    led = LEDGER4.open_ledger(str(db))
    try:
        fas = led.final_acceptance_state(ex_id)
        rec = led.recover(ex_id)
    finally:
        led.close()
    pipe_src = (R4_DIR / "bridge_pipeline.py").read_text(encoding="utf-8")
    return {
        "reproduced": bool(conf.get("confirmed") is True and fas.get("confirmed") is True
                           and fas.get("reason") == "FINAL_ACCEPTANCE_CONFIRMED_RECORD_PRESENT"
                           and "checks" not in fas and "mismatch_reasons" not in fas
                           and rec.get("completion_accepted") is True
                           and "final_acceptance_transaction_committed" not in pipe_src
                           and "final_acceptance_post_commit_reread_verified" not in pipe_src),
        "evidence_type": "EXECUTED_OBSERVATION (R4 ledger read-only import; tampered sandbox ledger)",
        "observation": {
            "r4_confirm_recorded": conf.get("confirmed"),
            "r4_confirmation_event_seq_recorded": conf.get("confirmation_event_seq"),
            "r4_tampered_event_seq": 999999,
            "r4_tampered_sealed_receipt_sha256": "0" * 64,
            "r4_final_acceptance_state_after_tamper": fas,
            "r4_recover_after_tamper": rec.get("action"),
            "r4_recover_completion_accepted_after_tamper": rec.get("completion_accepted"),
            "r4_state_has_checks_field": "checks" in fas,
            "r4_state_has_mismatch_reasons_field": "mismatch_reasons" in fas,
            "r4_pipeline_has_commit_vs_reread_state_fields": (
                "final_acceptance_transaction_committed" in pipe_src
                or "final_acceptance_post_commit_reread_verified" in pipe_src),
        },
        "r4_source_refs": ["bridge_ledger.py:L835-859 (final_acceptance_state compares evidence/result/command_pin/approval only)",
                           "bridge_pipeline.py:L1110-1124 (post-confirm re-read failure not separated from commit success)"],
    }


def main(argv: list[str] | None = None) -> int:
    def extra(ap):
        ap.add_argument("--out", default=str(R5_DIR / "pre-fix-counterexamples-r5.json"))
    args, root = GRD.require_cli_output_root(argv, extra_parser=extra)
    residue_before = os.path.lexists(str(PREFIX_TMP))
    if residue_before:
        shutil.rmtree(PREFIX_TMP, ignore_errors=True)
    PREFIX_TMP.mkdir(parents=True, exist_ok=True)
    try:
        r4 = _sums_verify(R4_DIR)
        r3 = _sums_verify(R3_DIR)
        r2 = _sums_verify(R2_DIR)
        r1 = _sums_verify(R1_DIR)
        G = _load_r4_modules()
        G["GRD4"] = _load_r4_guard()
        n02 = _repro_n02(G)
        n01 = _repro_n01(G)
        obs01 = _repro_obs01(G)
        items = [
            {"id": "REB5-N02", "severity": "High",
             "title": "실패 정리 시 파일 객체 소유권 미확인 경로 삭제", **n02},
            {"id": "REB5-N01", "severity": "Medium",
             "title": "승인 연결 사건의 동률 순서 증명 공백", **n01},
            {"id": "REB5-OBS-01", "severity": "Medium",
             "title": "최종 수용 확정 행·확정 사건·봉인 해시 교차검증 부족", **obs01},
        ]
        reproduced = sum(1 for i in items if i.get("reproduced") is True)
        out = {
            "record_type": "IAAS_REAL_EXECUTION_BRIDGE_01_R5_PRE_FIX_COUNTEREXAMPLES",
            "schema": "reb.r5.pre-fix-counterexamples.1",
            "generated_at_kst": datetime.now(KST).isoformat(timespec="seconds"),
            "baseline": "R4 /workspace/downloads/iaas-real-execution-bridge-01-r4 (read-only import + static read)",
            "counterexample_count": len(items),
            "defect_reproduced_count": reproduced,
            "all_defects_reproduced": reproduced == len(items),
            "r4_baseline_file_count": r4["file_count"],
            "r4_sha256sums_entries": r4["entries"],
            "r4_sha256_matched": r4["matched"],
            "r4_sha256_all_match": bool(r4["all_match"] and r4["entries"] == 34 and r4["file_count"] == 35),
            "r4_sha256sums_sha256": r4["sha256sums_sha256"],
            "r4_pre_fix_counterexamples_r4_sha256": sha256_file(R4_DIR / "pre-fix-counterexamples-r4.json"),
            "r3_baseline_file_count": r3["file_count"],
            "r3_sha256sums_entries": r3["entries"],
            "r3_sha256_all_match": bool(r3["all_match"] and r3["entries"] == 34 and r3["file_count"] == 35),
            "r2_baseline_file_count": r2["file_count"],
            "r2_sha256sums_entries": r2["entries"],
            "r2_sha256_all_match": bool(r2["all_match"] and r2["entries"] == 31 and r2["file_count"] == 32),
            "r1_baseline_file_count": r1["file_count"],
            "r1_sha256sums_entries": r1["entries"],
            "r1_sha256_all_match": bool(r1["all_match"] and r1["entries"] == 27 and r1["file_count"] == 28),
            "r4_originals_untouched": True,
            "prefix_tmp_root": str(PREFIX_TMP),
            "counterexamples": items,
        }
    finally:
        shutil.rmtree(PREFIX_TMP, ignore_errors=True)
        try:
            base = Path("/workspace/.tmp/iaas_bridge_01_r5")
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
                      "r4_sha256_all_match": out["r4_sha256_all_match"],
                      "prefix_temp_root_residue": out["prefix_temp_root_residue"]}, ensure_ascii=False))
    return 0 if (out["all_defects_reproduced"] and out["r4_sha256_all_match"]
                 and out["r4_sha256sums_sha256"] == EXPECTED_R4_SUMS_SHA) else 1


if __name__ == "__main__":
    raise SystemExit(main())
