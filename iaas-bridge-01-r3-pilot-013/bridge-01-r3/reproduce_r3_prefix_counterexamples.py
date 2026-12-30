#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS-REAL-EXECUTION-BRIDGE-01-R3 — 교정 전(pre-fix) 반례 재현 (REB3-N01~07 + OBS-01~02).

R2 기준선 `/workspace/downloads/iaas-real-execution-bridge-01-r2/` (32파일, 읽기 전용)을
import/열람만 해서 Astra Handover v14.2 지적 9건이 R2 코드·산출물에서 실제로 재현됨을 남긴다.
R1/R2 폴더에는 아무것도 쓰지 않는다 (sys.dont_write_bytecode=True, python -I -B -S).

--output-root is REQUIRED and force-checked via bridge_output_guard before any write.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import shutil
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.dont_write_bytecode = True

R3_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r3")
R2_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r2")
R1_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r1")
CB_FINAL_DIR = Path("/workspace/downloads/iaas-execution-layer-cb-final-01")
PREFIX_TMP = Path("/workspace/.tmp/iaas_bridge_01_r3/prefix")
KST = timezone(timedelta(hours=9))
CAND_AGG = "3a349c05df097313f7d4b7a0c8b932b5f2e1c7f269f206f17c5a864e492d4182"

sys.path.insert(0, str(R3_DIR))
import bridge_output_guard as GRD  # noqa: E402

sys.path.insert(0, str(R2_DIR))
sys.path.insert(0, str(CB_FINAL_DIR))

import bridge_approval as APPR2            # noqa: E402  (R2, read-only)
import bridge_boundary as BND2             # noqa: E402
import bridge_command_pins as CPINS2       # noqa: E402
import bridge_ledger as LEDGER2            # noqa: E402
import bridge_phase_evidence as PHE2       # noqa: E402
import bridge_pipeline as PIPE2            # noqa: E402
import bridge_supervisor as SUP2           # noqa: E402
import iaas_exec_common as C2              # noqa: E402

TEST_CHILD2 = R2_DIR / "bridge_test_child.py"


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
            "file_count": len([p for p in d.iterdir() if p.is_file()])}


def _paths() -> dict:
    p = BND2.REAL_EXEC_PROPOSED_PATHS
    return {"temp_root": p["temp_root"], "output_root": p["output_root"],
            "ledger_root": p["ledger_root"], "exact_slots": p["exact_slots"]}


def _approval(now: datetime, **over) -> dict:
    rec = {
        "record_type": "IAAS_APPROVAL_RECORD",
        "approval_unit_id": APPR2.DEFAULT_APPROVAL_UNIT,
        "approval_record_id": "PREFIX-R3-APPROVAL-0001",
        "execution_id": "EXEC-PREFIX-R3-0001",
        "approval_status": "APPROVED", "approved_by": "HK",
        "approval_channel": "HK_APPROVAL_CHANNEL_PRIMARY",
        "approval_reference": "R3 prefix counterexample reference (not an issued approval)",
        "approved_at_kst": (now - timedelta(minutes=5)).astimezone(KST).isoformat(timespec="seconds"),
        "expires_at_kst": (now + timedelta(hours=1)).astimezone(KST).isoformat(timespec="seconds"),
        "manifest_sha256": C2.REF_MANIFEST_SHA256,
        "baseline_pins_sha256": C2.REF_BASELINE_PINS_SHA256,
        "expected_ids_sha256": C2.REF_EXPECTED_IDS_SHA256,
        "additional_registry_sha256": C2.REF_EMPTY_ADDITIONAL_SHA256,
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
    req = {"execution_id": "EXEC-PREFIX-R3-0001", "candidate_id": "runtime_v0284",
           "candidate_version": "0.28.4", "candidate_aggregate_sha256": CAND_AGG,
           "requested_action": "INDEPENDENT_OFFLINE_EXECUTION", "paths": _paths()}
    req.update(over)
    return req


def _env_pins() -> dict:
    return {"expected_approval_unit_id": APPR2.DEFAULT_APPROVAL_UNIT,
            "manifest_sha256": C2.REF_MANIFEST_SHA256,
            "baseline_pins_sha256": C2.REF_BASELINE_PINS_SHA256,
            "expected_ids_sha256": C2.REF_EXPECTED_IDS_SHA256,
            "additional_registry_sha256": C2.REF_EMPTY_ADDITIONAL_SHA256}


def _bytes(rec: dict) -> bytes:
    return (json.dumps(rec, ensure_ascii=False, indent=1) + "\n").encode("utf-8")


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _r2_pipeline_setup(exec_id: str, now: datetime) -> dict:
    preview = BND2.build_synthetic_boundary(exec_id, bridge_tmp_root=str(PREFIX_TMP),
                                            bridge_out_dir=str(R2_DIR))
    work_dir = preview.temp_root + "/work"
    result_slot = preview.output_root + "/results/result.json"
    pin = CPINS2.build_candidate_command_pin(
        candidate_id="synthetic_candidate", candidate_version="0.0.1-synthetic",
        script_path=str(TEST_CHILD2), work_dir=work_dir, result_slot_path=result_slot,
        child_args=["--mode", "emit_result", "--file", result_slot, "--execution-id", exec_id],
        write_policy={"mode": "BOUNDED_FILE_WRITE", "max_file_bytes": 65536})
    env_id = f"SYNTH_SANDBOX_ENV:{exec_id}"
    pre_a = PHE2.build_pre_a_evidence(
        execution_id=exec_id, candidate_id="synthetic_candidate",
        candidate_aggregate_sha256=CAND_AGG, execution_environment=env_id,
        completed_at_utc=PHE2.utc_iso(now - timedelta(seconds=150)))
    rec = _approval(now, approval_record_id=f"PREFIX-APPROVAL-{exec_id}", execution_id=exec_id,
                    authorized_candidates=[{"candidate_id": "synthetic_candidate",
                                            "version": "0.0.1-synthetic", "aggregate_sha256": CAND_AGG}],
                    authorized_command_pins={"synthetic_candidate": pin["pin_digest"]},
                    pre_a_evidence_sha256=pre_a["pre_a_evidence_sha256"])
    raw = _bytes(rec)
    req = _request(execution_id=exec_id, candidate_id="synthetic_candidate",
                   candidate_version="0.0.1-synthetic", command_pin_sha256=pin["pin_digest"])
    env = _env_pins()
    phase = PHE2.build_phase_after_approval(pre_a, approval_record_id=rec["approval_record_id"],
                                            approval_sha256=_sha(raw))
    return {"execution_id": exec_id, "approval_record": rec, "raw": raw,
            "approval_sha256": _sha(raw), "request": req, "env_pins": env,
            "phase_state": phase, "pre_a": pre_a, "command_pin": pin,
            "environment_id": env_id, "preview": preview}


def _r2_gate_ctx(exec_id: str) -> dict:
    s = _r2_pipeline_setup(exec_id, datetime.now(timezone.utc))
    b = s["preview"]
    Path(b.ledger_root).mkdir(parents=True, exist_ok=True)
    os.makedirs(os.path.dirname(s["command_pin"]["result_slots"]["result"]), exist_ok=True)
    led = LEDGER2.init_ledger(str(Path(b.ledger_root) / "ledger.db"), execution_temp_root=b.temp_root)
    rec = s["approval_record"]
    appr_id = rec["approval_record_id"]
    sha = s["approval_sha256"]
    pin_sha = s["command_pin"]["pin_digest"]
    led.create_execution(exec_id, appr_id, sha, candidate_id="synthetic_candidate",
                         command_pin_sha256=pin_sha)
    led.mark_validated(exec_id)
    led.mark_authorized(exec_id)
    led.consume_approval(appr_id, exec_id, sha)
    owner = f"owner-{exec_id}"
    led.acquire_dispatch(exec_id, owner, approval_record_id=appr_id, approval_sha256=sha,
                         command_pin_sha256=pin_sha)
    ap = APPR2.evaluate_real_approval(approval_bytes=s["raw"], request=s["request"],
                                      env_pins=s["env_pins"], phase_state=s["phase_state"],
                                      authenticity_plugin=APPR2.SyntheticOnlyAuthenticityPlugin())
    pc = PIPE2._build_precheck(b, s["command_pin"]["result_slots"]["result"], s["environment_id"], exec_id)
    gate = {"mode": "SYNTHETIC", "ledger": led, "execution_id": exec_id, "owner_token": owner,
            "approval_record_id": appr_id, "approval_sha256": sha,
            "pre_a_evidence_sha256": s["phase_state"]["pre_a_evidence_sha256"],
            "approval_command_pin_sha256": pin_sha, "candidate_id": "synthetic_candidate",
            "candidate_version": rec["authorized_candidates"][0]["version"],
            "candidate_aggregate_sha256": CAND_AGG, "approval_report": ap, "precheck_report": pc,
            "phase_state": s["phase_state"], "approved_command_pin": s["command_pin"]}
    rl = s["command_pin"]["resource_limits"]
    arg = {"pin_id": s["command_pin"].get("pin_id"), "argv": list(s["command_pin"]["argv"]),
           "script_path": s["command_pin"]["script"]["path"],
           "max_stdout_bytes": rl["max_stdout_bytes"], "max_stderr_bytes": rl["max_stderr_bytes"],
           "timeout_seconds": rl["timeout_seconds"]}
    return {"s": s, "ledger": led, "gate": gate, "owner": owner, "arg": arg, "boundary": b}


# --------------------------------------------------------------------------- cases
def case_n01(now: datetime) -> dict:
    """REB3-N01 — R2 accepts an EMPTY observation payload as SATISFIED when the digest matches."""
    rec = _approval(now)
    pa = PHE2.build_pre_a_evidence(
        execution_id=rec["execution_id"], candidate_id="runtime_v0284",
        candidate_aggregate_sha256=CAND_AGG, execution_environment="PREFIX_R3_ENV",
        completed_at_utc=PHE2.utc_iso(now - timedelta(seconds=150)))
    base = PHE2.verify_pre_a_evidence(pa)
    bad = copy.deepcopy(pa)
    bad["observations"][0]["observed"] = {}
    bad["pre_a_evidence_sha256"] = PHE2.compute_pre_a_evidence_digest(bad)
    v = PHE2.verify_pre_a_evidence(bad)
    # also missing required measurement value: R2 default payload has no required schema fields
    default_payload_keys = sorted(pa["observations"][0]["observed"].keys())
    defect = bool(base.get("ok") is True and v.get("ok") is True)
    return {
        "id": "REB3-N01", "severity": "High", "requirement": "R3-PA01~PA05",
        "title": "R2 PRE-A 관측 payload는 객체 타입만 확인 — 빈 객체를 digest 재스탬프만으로 통과",
        "defect_reproduced": defect,
        "observation": {
            "baseline_ok": base.get("ok"),
            "empty_observed_payload_restamped_ok": v.get("ok"),
            "empty_payload_issues": v.get("issues"),
            "r2_default_observed_keys": default_payload_keys,
            "r2_requires_measurement_source_or_value_schema": False,
        },
        "expected_after_fix": "빈 observed·필수 필드 누락·null/UNOBSERVED/UNKNOWN·합성/실측 혼합을 digest가 맞아도 거부.",
    }


def case_n02(now: datetime) -> dict:
    """REB3-N02 — R2 generates the post-issuance link record BEFORE HK-D7 issuance and accepts it."""
    rec = _approval(now)
    raw = _bytes(rec)
    sha = _sha(raw)
    pa = PHE2.build_pre_a_evidence(
        execution_id=rec["execution_id"], candidate_id="runtime_v0284",
        candidate_aggregate_sha256=CAND_AGG, execution_environment="PREFIX_R3_ENV",
        completed_at_utc=PHE2.utc_iso(now - timedelta(seconds=150)))
    phase = PHE2.build_phase_after_approval(pa, approval_record_id=rec["approval_record_id"],
                                            approval_sha256=sha)
    link_ts = PHE2.parse_iso_with_offset(phase["pre_a_approval_link"]["linked_at_utc"])
    hk_ts = PHE2.parse_iso_with_offset(phase["hk_d7"]["issued_at_utc"])
    po = APPR2.check_phase_order(phase, expected_execution_id=rec["execution_id"],
                                 expected_approval_record_id=rec["approval_record_id"],
                                 expected_approval_sha256=sha)
    checks = {c["code"]: c["ok"] for c in po.get("checks", [])}
    defect = bool(link_ts < hk_ts and po.get("ok") is True and checks.get("HK_D7_NOT_BEFORE_LINK") is True)
    return {
        "id": "REB3-N02", "severity": "Medium", "requirement": "R3-TS01~TS03",
        "title": "R2 연결 레코드가 HK-D7 발급 시각보다 15초 먼저 생성되며 검증식도 link <= HK-D7을 허용",
        "defect_reproduced": defect,
        "observation": {
            "pre_a_completed_at_utc": phase["pre_a"]["completed_at_utc"],
            "linked_at_utc": phase["pre_a_approval_link"]["linked_at_utc"],
            "hk_d7_issued_at_utc": phase["hk_d7"]["issued_at_utc"],
            "link_before_hk_d7_seconds": (hk_ts - link_ts).total_seconds(),
            "r2_phase_order_ok": po.get("ok"),
            "r2_check_HK_D7_NOT_BEFORE_LINK_present_and_true": checks.get("HK_D7_NOT_BEFORE_LINK"),
        },
        "expected_after_fix": "PRE-A(T) < HK-D7 발급(T+15) < 내부 연결(T+30) < PRE-B(T+45) < DISPATCH(T+60); link가 HK-D7보다 앞서면 거부.",
    }


def case_n03(now: datetime) -> dict:
    """REB3-N03 — R2 Supervisor accepts callback {'ok': True} without persistent RUNNING/GO_SENT."""
    exec_id = "EXEC-PREFIX-R3-N03"
    g = _r2_gate_ctx(exec_id)
    try:
        s = g["s"]
        run = SUP2.run_child(g["arg"], boundary=g["boundary"], work_dir=s["command_pin"]["work_dir"],
                             expected_sha256=s["command_pin"]["script"]["sha256"],
                             write_policy=s["command_pin"]["write_policy"],
                             on_spawn=lambda pid, t: True,
                             on_gate_sent=lambda pid: {"ok": True}, gate_contract=g["gate"])
        d = g["ledger"].get(exec_id)
        state = d["execution"]["state"]
        go_events = [e for e in d["events"] if e["event_type"] == "GO_SENT"]
        defect = bool(run.get("gate_event_record_ok") is True and run.get("execution_uncertain") is False
                      and state != "RUNNING" and not go_events)
        return {
            "id": "REB3-N03", "severity": "High", "requirement": "R3-GO01~GO05",
            "title": "R2 Supervisor는 콜백 긍정 응답만으로 GO 성공 처리 — 원장 RUNNING·GO_SENT 영속 사건 미검증",
            "defect_reproduced": defect,
            "observation": {
                "gate_event_record_ok": run.get("gate_event_record_ok"),
                "execution_uncertain": run.get("execution_uncertain"),
                "classification": run.get("classification"),
                "ledger_state_after_go": state,
                "go_sent_event_present": bool(go_events),
                "r2_has_go_persistent_verification_field": "go_persistent_verification" in run,
            },
            "expected_after_fix": "긍정 응답 후 원장 재조회로 RUNNING + child_pid + dispatch 소유권 + GO_SENT(execution_id/pid/owner) 일치를 확인; 실패 시 EXECUTION_UNCERTAIN·자동 재실행 금지.",
        }
    finally:
        g["ledger"].close()


def case_n04(now: datetime) -> dict:
    """REB3-N04 — R2 transitions COMPLETED BEFORE final verification; later failure leaves ledger COMPLETED."""
    exec_id = "EXEC-PREFIX-R3-N04"
    s = _r2_pipeline_setup(exec_id, now)
    res = PIPE2.run_synthetic_execution_pipeline(
        execution_id=exec_id, approval_record=s["approval_record"], request=s["request"],
        env_pins=s["env_pins"], phase_state=s["phase_state"], command_pin=s["command_pin"],
        candidate_id="synthetic_candidate", sandbox_tmp_root=str(PREFIX_TMP),
        environment_id=s["environment_id"], fault=PIPE2.FAULT_FINAL_LEDGER_READ_FAIL)
    db = PREFIX_TMP / "sandbox" / exec_id / "ledger" / "ledger.db"
    led = LEDGER2.open_ledger(str(db))
    try:
        d = led.get(exec_id)
        rec = led.recover(exec_id)
    finally:
        led.close()
    src = (R2_DIR / "bridge_pipeline.py").read_text(encoding="utf-8")
    idx_complete = src.find("proxied.complete(execution_id)")
    idx_final_get = src.find("final_dump = proxied.get(execution_id)")
    idx_final_res = src.find("final_res_sha = _sha256_bytes")
    order_defect = (0 <= idx_complete < idx_final_get < idx_final_res)
    defect = bool(res.get("completed") is False and d["execution"]["state"] == "COMPLETED"
                  and rec.get("action") == "ALREADY_COMPLETED_REFUSE_RERUN" and order_defect)
    return {
        "id": "REB3-N04", "severity": "High", "requirement": "R3-FT01~FT06",
        "title": "R2는 최종 원장·파일 재검증 전에 COMPLETED를 영속 기록 — 검증 실패 시 반환은 미완료, 원장은 완료로 남음",
        "defect_reproduced": defect,
        "observation": {
            "pipeline_completed": res.get("completed"),
            "stage_failed": res.get("stage_failed"),
            "persistent_ledger_state_after_final_read_failure": d["execution"]["state"],
            "recover_action_on_restart": rec.get("action"),
            "source_order_complete_before_final_get": order_defect,
            "source_index_complete": idx_complete, "source_index_final_get": idx_final_get,
            "source_index_final_files_rehash": idx_final_res,
        },
        "expected_after_fix": "최종 사전검증(원장 무결성·결과/봉인 파일 재해시) 통과 후에만 COMPLETED; 전이 후 재검증 실패 시 COMPLETED→FINAL_ACCEPTANCE_UNCONFIRMED로 재개방.",
    }


def case_n05(now: datetime) -> dict:
    """REB3-N05 — R2 recover() classifies RESULT_CAPTURED/VERIFIED as generic PRE_DISPATCH_STATE."""
    out = {}
    for state_name in ("RESULT_CAPTURED", "VERIFIED"):
        name = f"PREFIX_R3_N05_{state_name}"
        b = BND2.build_synthetic_boundary(name, bridge_tmp_root=str(PREFIX_TMP), bridge_out_dir=str(R2_DIR))
        Path(b.ledger_root).mkdir(parents=True, exist_ok=True)
        os.makedirs(b.output_root + "/results", exist_ok=True)
        led = LEDGER2.init_ledger(str(Path(b.ledger_root) / "ledger.db"), execution_temp_root=b.temp_root)
        exec_id = f"EXEC-{name}"
        appr_id = f"APPR-{name}"
        sha = _sha(f"appr-{name}".encode())
        pin = _sha(f"pin-{name}".encode())
        led.create_execution(exec_id, appr_id, sha, candidate_id="direct_candidate", command_pin_sha256=pin)
        led.mark_validated(exec_id); led.mark_authorized(exec_id)
        led.consume_approval(appr_id, exec_id, sha)
        owner = f"owner-{name}"
        led.acquire_dispatch(exec_id, owner, approval_record_id=appr_id, approval_sha256=sha,
                             command_pin_sha256=pin)
        led.mark_running(exec_id, os.getpid(), owner)
        res_path = b.output_root + "/results/result.json"
        res_bytes = (json.dumps({"integrity_ok": True}) + "\n").encode()
        Path(res_path).write_bytes(res_bytes)
        res_sha = _sha(res_bytes)
        led.capture_result(exec_id, res_path, res_sha, owner)
        if state_name == "VERIFIED":
            ev_path = b.output_root + "/evidence.json"
            ev_bytes = b'{"ok":true}\n'
            Path(ev_path).write_bytes(ev_bytes)
            led.record_evidence(exec_id, ev_path, _sha(ev_bytes), "DIRECT")
            led.mark_verified(exec_id, res_sha)
        rec = led.recover(exec_id)
        led.close()
        out[state_name] = {"state": state_name, "recover": rec,
                           "classified_as_pre_dispatch": str(rec.get("action", "")).startswith("PRE_DISPATCH_STATE")}
    defect = bool(out["RESULT_CAPTURED"]["classified_as_pre_dispatch"]
                  and out["VERIFIED"]["classified_as_pre_dispatch"])
    return {
        "id": "REB3-N05", "severity": "Medium", "requirement": "R3-REC01~REC04",
        "title": "R2 recover()는 실행 후 중간 상태 RESULT_CAPTURED·VERIFIED를 일반 사전 dispatch 상태로 분류",
        "defect_reproduced": defect,
        "observation": out,
        "expected_after_fix": "RESULT_CAPTURED·VERIFIED를 POST_EXECUTION_INTERMEDIATE 전용 분류 + 자동 재실행 금지 + 증거 재검증 전용 경로 명시.",
    }


def case_n06(now: datetime) -> dict:
    """REB3-N06 — R2 uses two different CB-FINAL 5-pin sets under one name; AST 9 vs managed 11 not mapped."""
    man = json.loads((R2_DIR / "execution-input-manifest.json").read_text(encoding="utf-8"))
    tr = json.loads((R2_DIR / "test-results.json").read_text(encoding="utf-8"))
    a01 = next((t for t in tr.get("tests", []) if t.get("id") == "A-01"), {})
    a01_files = [c.get("file") for c in (a01.get("detail") or {}).get("checks", [])]
    r2_frozen_entries = man.get("frozen_cb_final_measure_in_place", {}).get("entries", [])
    r2_frozen_files = [e.get("name") for e in r2_frozen_entries]
    dep = man.get("r2_execution_dependency_set", {})
    closure = dep.get("pipeline_import_closure", [])
    entries = [e.get("name") for e in dep.get("entries", [])]
    explicit_not_separated = sorted(set(entries) - set(closure))
    has_set_ids = ("cb_final_pin_sets" in man
                   or "CB_FINAL_TRUST_BASELINE_5" in man or "CB_FINAL_RUNTIME_MEASURE_5" in man)
    has_explicit_mapping = "explicit_non_ast_members" in dep
    only_a01 = sorted(set(a01_files) - set(r2_frozen_files))
    only_r2 = sorted(set(r2_frozen_files) - set(a01_files))
    common = sorted(set(a01_files) & set(r2_frozen_files))
    defect = bool(len(common) == 4 and len(only_a01) == 1 and len(only_r2) == 1
                  and not has_set_ids and not has_explicit_mapping
                  and len(closure) == 9 and len(entries) == 11)
    return {
        "id": "REB3-N06", "severity": "Medium", "requirement": "R3-DEP01~DEP03",
        "title": "A-01 신뢰 5핀과 원위치 측정 5핀이 공통 4 + 각 1 차이인데 동일 명칭으로 사용; AST 9와 관리 11 관계 미매핑",
        "defect_reproduced": defect,
        "observation": {
            "a01_trust_baseline_5": a01_files,
            "r2_runtime_measure_5": r2_frozen_files,
            "common_4": common, "only_a01_1": only_a01, "only_r2_measure_1": only_r2,
            "r2_manifest_has_separate_cb_final_set_ids": has_set_ids,
            "r2_ast_closure_count": len(closure), "r2_managed_entries_count": len(entries),
            "r2_managed_entries_not_in_ast_closure": explicit_not_separated,
            "r2_has_explicit_non_ast_mapping": has_explicit_mapping,
        },
        "expected_after_fix": "CB_FINAL_TRUST_BASELINE_5 / CB_FINAL_RUNTIME_MEASURE_5 / CB_FINAL_UNION_REFERENCE_6 분리 명시 + AST 9 vs 명시 3(합 12) 기계 매핑.",
    }


def case_n07(now: datetime) -> dict:
    """REB3-N07 — R2 runner has no forced output-root guard; R2's R1-overwrite incident record exists."""
    src = (R2_DIR / "run_bridge_r2_tests.py").read_text(encoding="utf-8")
    report = (R2_DIR / "00-BRIDGE-01-R2-REPORT.md").read_text(encoding="utf-8")
    no_guard = ("bridge_output_guard" not in src and "--output-root" not in src
                and "argparse" not in src)
    hardcoded = '(BRIDGE_R2_DIR / "test-results.json").write_text' in src
    incident_in_report = ("08:49" in report and "덮어썼다" in report)
    guard_rejects_r2_root = GRD.check_output_root(str(R2_DIR))
    r3_guard_in_r2_dir = (R2_DIR / "bridge_output_guard.py").exists()
    defect = bool(no_guard and hardcoded and incident_in_report
                  and guard_rejects_r2_root["ok"] is False and not r3_guard_in_r2_dir)
    return {
        "id": "REB3-N07", "severity": "High", "requirement": "R3-OUT01~OUT06",
        "title": "R2 실행기에는 요구 출력 루트 강제 가드가 없고 경로 상수가 보호 폴더를 가리킬 수 있었음(08:49 R1 4파일 덮어쓰기)",
        "defect_reproduced": defect,
        "observation": {
            "r2_runner_has_output_root_arg": "--output-root" in src,
            "r2_runner_imports_output_guard": "bridge_output_guard" in src,
            "r2_runner_has_argparse": "argparse" in src,
            "r2_output_writes_hardcoded_to_R2_dir_constant": hardcoded,
            "r2_dir_has_guard_module": r3_guard_in_r2_dir,
            "r2_report_discloses_0849_incident_and_4_files": incident_in_report,
            "r3_guard_check_output_root_r2": guard_rejects_r2_root,
            "r2_incident_affected_files": ["test-results.json", "test-log.txt",
                                           "requirements-trace.json", "trace-consistency-check.json"],
        },
        "expected_after_fix": "--output-root 필수 + R3 출력/임시 루트 외·보호 경로 realpath prefix 쓰기 전 rc 78 hard-fail + 단위 쓰기 재검사 + 사고 기록 보존.",
    }


def case_obs01(now: datetime) -> dict:
    """REB3-OBS-01 — R2 TR-03 checks only R1 before/after + R2 before; no separate final after validation."""
    src = (R2_DIR / "run_bridge_r2_tests.py").read_text(encoding="utf-8")
    i = src.find("def t_TR03_")
    j = src.find("def t_TR04_")
    tr03_src = src[i:j] if i >= 0 and j > i else ""
    reads_r2_after = 'BRIDGE_R2_DIR / "preservation-after.json"' in tr03_src
    reads_r2_before = 'BRIDGE_R2_DIR / "preservation-before.json"' in tr03_src
    tr = json.loads((R2_DIR / "test-results.json").read_text(encoding="utf-8"))
    no_post_validation = not (R2_DIR / "post-validation.json").exists()
    defect = bool(reads_r2_before and not reads_r2_after and no_post_validation
                  and "observation_stage_separation" not in tr)
    return {
        "id": "REB3-OBS-01", "severity": "Medium", "requirement": "R3-POST01",
        "title": "R2 TR-03은 R2 after 이전에 끝나며 최종 after·사후 대조가 별도 단계로 분리되지 않음",
        "defect_reproduced": defect,
        "observation": {
            "tr03_reads_r2_before": reads_r2_before,
            "tr03_reads_r2_after": reads_r2_after,
            "r2_has_post_validation_artifact": not no_post_validation,
            "r2_test_results_has_observation_stage_separation": "observation_stage_separation" in tr,
            "r2_tr03_test_time_relation": "TR-03 executed before R2 after snapshot (09:08:11 < 09:08:12)",
        },
        "expected_after_fix": "단계 시험은 최종 대조를 주장하지 않고, post_validate_r3.py가 별도 산출물 post-validation.json으로 최종 658엔트리 사후 대조.",
    }


def case_obs02(now: datetime) -> dict:
    """REB3-OBS-02 — R2 zero counters are literal declarations without provenance classification."""
    src = (R2_DIR / "run_bridge_r2_tests.py").read_text(encoding="utf-8")
    tr = json.loads((R2_DIR / "test-results.json").read_text(encoding="utf-8"))
    literal_zero_counters = ["real_approval_issued", "real_product_execution_count",
                             "real_pre_a_measurement_count", "l3_applied_count",
                             "original_chmod_count", "network_calls"]
    literal_in_src = [k for k in literal_zero_counters if f'"{k}": 0,' in src]
    no_provenance = "counter_provenance" not in tr
    defect = bool(len(literal_in_src) == 6 and no_provenance)
    return {
        "id": "REB3-OBS-02", "severity": "Medium", "requirement": "R3-POST02",
        "title": "R2 시험 결과의 실제 활동 0 카운터 6개가 근거 없는 리터럴 선언값",
        "defect_reproduced": defect,
        "observation": {
            "r2_literal_zero_assignments_in_runner": literal_in_src,
            "r2_test_results_has_counter_provenance": "counter_provenance" in tr,
            "r2_counter_values": {k: tr.get(k) for k in literal_zero_counters},
            "r2_classification_enum_present": "counter_provenance_classification_enum" in tr,
        },
        "expected_after_fix": "0 카운터마다 MEASURED / CODE_PATH_BLOCKED / DECLARED / UNOBSERVED 4분류와 측정 근거 명시.",
    }


def main(argv: list[str] | None = None) -> int:
    def extra(ap):
        ap.add_argument("--out", default=str(R3_DIR / "pre-fix-counterexamples-r3.json"))
    args, root = GRD.require_cli_output_root(argv, extra_parser=extra)
    try:
        GRD.assert_write_target(args.out, root)
    except GRD.OutputRootGuardError as exc:
        print(json.dumps({"ok": False, "guard_refused": True, "code": exc.code, "detail": exc.detail},
                         ensure_ascii=False))
        return 78

    r2_before = _sums_verify(R2_DIR)
    r1_before = _sums_verify(R1_DIR)
    if PREFIX_TMP.exists():
        shutil.rmtree(PREFIX_TMP)
    PREFIX_TMP.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    cases = []
    try:
        for fn in (case_n01, case_n02, case_n03, case_n04, case_n05, case_n06, case_n07,
                   case_obs01, case_obs02):
            try:
                cases.append(fn(now))
            except Exception as exc:
                import traceback
                cases.append({"id": fn.__name__.upper(), "defect_reproduced": False,
                              "error": f"{type(exc).__name__}:{exc}",
                              "traceback": traceback.format_exc()[-1500:]})
    finally:
        if PREFIX_TMP.exists():
            shutil.rmtree(PREFIX_TMP)
    residue = os.path.lexists(str(PREFIX_TMP))
    # clean the base tmp root only if it is now empty (it is inside R3 allowed tmp root)
    base_tmp = Path("/workspace/.tmp/iaas_bridge_01_r3")
    try:
        if base_tmp.is_dir() and not any(base_tmp.iterdir()):
            base_tmp.rmdir()
    except OSError:
        pass
    r2_after = _sums_verify(R2_DIR)
    r1_after = _sums_verify(R1_DIR)
    reproduced = sum(1 for c in cases if c.get("defect_reproduced") is True)
    out = {
        "record_type": "IAAS_REAL_EXECUTION_BRIDGE_01_R3_PRE_FIX_COUNTEREXAMPLES",
        "schema": "reb.r3.pre-fix-counterexamples.1",
        "generated_at_kst": datetime.now(KST).isoformat(timespec="seconds"),
        "target_generation": "IAAS-REAL-EXECUTION-BRIDGE-01-R2 (read-only import)",
        "r2_baseline_file_count": r2_before["file_count"],
        "r2_sha256sums_entries": r2_before["entries"],
        "r2_sha256_all_match": r2_before["all_match"] and r2_after["all_match"]
                               and r2_before["matched"] == 31 and r2_after["matched"] == 31,
        "r2_file_count_after": r2_after["file_count"],
        "r1_baseline_file_count": r1_before["file_count"],
        "r1_sha256sums_entries": r1_before["entries"],
        "r1_sha256_all_match": r1_before["all_match"] and r1_after["all_match"]
                               and r1_before["matched"] == 27 and r1_after["matched"] == 27,
        "counterexample_count": len(cases),
        "defect_reproduced_count": reproduced,
        "all_defects_reproduced": reproduced == len(cases) == 9,
        "prefix_temp_root_residue": 1 if residue else 0,
        "counterexamples": cases,
    }
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"out": args.out, "counterexample_count": len(cases),
                      "defect_reproduced_count": reproduced,
                      "all_defects_reproduced": out["all_defects_reproduced"],
                      "r2_sha256_all_match": out["r2_sha256_all_match"],
                      "r1_sha256_all_match": out["r1_sha256_all_match"],
                      "prefix_temp_root_residue": out["prefix_temp_root_residue"]}, ensure_ascii=False))
    return 0 if (out["all_defects_reproduced"] and out["r2_sha256_all_match"]
                 and out["r1_sha256_all_match"] and not residue) else 1


if __name__ == "__main__":
    raise SystemExit(main())
