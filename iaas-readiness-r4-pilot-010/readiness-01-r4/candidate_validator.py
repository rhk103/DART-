#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""READINESS-01-R2 승인 후보·게이트 기계 계약 검증기 (RR-29~32, 37~43 및 R2 후보 검증용).

이 모듈은 정적 검증만 수행한다(제품 실행 0). `run_rr_tests.py` 와 `build_candidate_r1.py` 가 사용한다.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

R2_DIR = Path(__file__).resolve().parent

RUNTIME_CANDIDATE_DIR = "/workspace/downloads/iaas-runtime-build-v0284/candidate"
RUNTIME_ROOT_DIR = "/workspace/downloads/iaas-runtime-build-v0284"
RUNTIME_MODULE_PINS = {
    "env_verify.py": {"bytes": 95694, "sha256": "51fe029f931a51b7a3adeabfb90b6a82b51aca6d60e2e78ccbf61eda90cefe70"},
    "runtime_build.py": {"bytes": 160997, "sha256": "56eb416888ef5791b23cd27c6618d3077a51c7365737308624a53a2b7554c9c7"},
}
CANONICAL_WRAPPER_FILES = ("e2e_109_collector_wrapper.py", "mailbox_130_collector_wrapper.py")
EXPECTED_ID_PINS = {
    "runtime": "9b11c8db48defc79b39a71e765a023165e38ff8c1b31bdb261b5c95e7d582572",
    "adapter": "113b067b1599e4ffc69585c8ca6011dc1bf2b86962c8e6cfbafda613beb0f3df",
    "mailbox": "6a14509b1a196f8321961eb3737f13861e582e8c42074c4762bebf4693746426",
    "e2e": "046e48f57655a9c1976062b45f02cb48c16e3cafde9024011c608c71cc0aa289",
}
EXPECTED_COUNTS = {"runtime": 296, "adapter": 128, "mailbox": 130, "e2e": 109}
RAW_ARRAY_KEY = {"runtime": "checks", "adapter": "results", "mailbox": "checks", "e2e": "checks"}
# R2-A/R2-B: 실제 동결 제품 핵심 역할 ID 계약 (합성 별칭 금지)
REQUIRED_ROLE_IDS = {
    "mailbox": {"E2E_TRACE_REREAD": "Z-04", "FAILURE_INJECTION_EXIT_CODE": "SUITE-02"},
    "e2e": {"FAILURE_INJECTION_EXIT_CODE": "SUITE-02-FAILURE-INJECTION-EXIT-NONZERO"},
}
FORBIDDEN_SYNTHETIC_ROLE_ALIASES = {"mailbox": ["MB-Z04", "MB-SUITE-02"],
                                    "e2e": ["SUITE-02", "SIMULATED-FAIL", "SYN-SUITE-02"]}
SYNTHETIC_ALIAS_PREFIXES = {"mailbox": ["MB-"], "e2e": ["SYN-"]}
TRACK_C_EXPECTED_IDS = Path("/workspace/downloads/iaas-verify-prep-track-c-independent-prep/expected-test-ids.json")
FINAL_SEAL_RECEIPT_FILES = {"mailbox": "mailbox-collector-final-receipt.json",
                            "e2e": "e2e-collector-final-receipt.json"}
# R4-A: 최종 증거 수락 검증기 v4 계약 정적 기대값 (고정 필수 출력 집합 + 재측정 완료 AND 결합)
R4_EXPECTED_RAW_OUTPUTS = {
    "mailbox": ["mailbox-test-results.json", "mailbox-e2e-demo-trace.json"],
    "e2e": ["e2e-test-results.json", "e2e-trace.json", "e2e-fault-point-results.json",
            "e2e-recovery-invariant-results.json"],
}
R4_EXPECTED_RAW_OUTPUT_COUNTS = {"mailbox": 2, "e2e": 4}
R4_EXPECTED_RECORD_TYPES = {
    "mailbox": ("IAAS_MAILBOX_130_COLLECTOR_MANIFEST_R4", "IAAS_MAILBOX_130_FINAL_SEAL_RECEIPT_R4"),
    "e2e": ("IAAS_E2E_109_COLLECTOR_MANIFEST_R4", "IAAS_E2E_109_FINAL_SEAL_RECEIPT_R4"),
}
R4_EXPECTED_WRAPPER_VERSIONS = {"mailbox": "0.4.0-r4", "e2e": "0.5.0-r4"}
R4_REQUIRED_VERIFIER_MARKERS = (
    "RESULTS_DIR_REQUIRED", "RESULTS_DIR_NOT_APPROVED_CANDIDATE_DIR", "REQUIRED_OUTPUT_SHA256_MISMATCH",
    "REQUIRED_OUTPUT_MISSING", "MANIFEST_UNREADABLE", "MANIFEST_NOT_OBJECT",
    "RECEIPT_PROCESS_EXIT_CODE_NOT_INT", "MANIFEST_FINAL_EXIT_CODE_NOT_INT",
    "RECORD_FINAL_RECEIPT_ROLE", "RECORD_MANIFEST_ROLE", "MANIFEST_TOPLEVEL_OK_NOT_TRUE",
    "MANIFEST_DUPLICATE_MANIFEST_OK_INCONSISTENT",
    # R4-A/RDR4-N01·N02 markers
    "REQUIRED_OUTPUT_NAMES", "FAIL_RESULTS_DIR_INVALID", "RESULTS_DIR_STATE_UNVERIFIABLE",
    "FAIL_ALLOWED_OUTPUT_SET_MISMATCH", "raw_remeasurement_completed", "remeasured_output_names",
    "acceptance_conditions", "directory_state_verified", "directory_boundary_verified", "listing_verified",
)


def track_c_expected_ids(candidate_id: str) -> list[str]:
    doc = json.loads(TRACK_C_EXPECTED_IDS.read_text(encoding="utf-8"))
    for c in doc["candidates"]:
        if c.get("id") == candidate_id:
            return [str(x) for x in c["ids"]]
    raise KeyError(candidate_id)


def wrapper_required_role_ids(wrapper_path: Path) -> dict:
    """래스터가 import 없이 정규식으로 래퍼 REQUIRED_ROLE_IDS 상수를 읽는다(정적)."""
    import re
    text = wrapper_path.read_text(encoding="utf-8")
    m = re.search(r"REQUIRED_ROLE_IDS\s*=\s*\{(.*?)\}", text, re.S)
    if not m:
        return {}
    return dict(re.findall(r'"([A-Z0-9_]+)"\s*:\s*"([^"]+)"', m.group(1)))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _phase_items_ok(items: Any) -> tuple[bool, list[str]]:
    errs: list[str] = []
    if not isinstance(items, list):
        return False, ["phase_not_list"]
    if not items:
        return False, ["phase_array_empty"]
    for i, it in enumerate(items):
        if not isinstance(it, dict):
            errs.append(f"[{i}] item_not_object")
            continue
        for k in ("item_id", "check", "blocks_dispatch", "blocks_final_acceptance"):
            if k not in it:
                errs.append(f"[{i}] missing:{k}")
        if not isinstance(it.get("blocks_dispatch"), bool):
            errs.append(f"[{i}] blocks_dispatch_not_bool")
        if not isinstance(it.get("blocks_final_acceptance"), bool):
            errs.append(f"[{i}] blocks_final_acceptance_not_bool")
        if not isinstance(it.get("check"), str) or not it.get("check"):
            errs.append(f"[{i}] check_empty")
    return not errs, errs


def validate_candidate(candidate: dict, r1_dir: Path | None = None, *,
                       check_wrapper_files: bool = True) -> dict:
    """승인 후보 기계 계약 전체 검증. 반환: {"ok":bool,"errors":[...],"checks":{name:bool}}."""
    r1 = Path(r1_dir) if r1_dir else R2_DIR
    errors: list[str] = []
    checks: dict[str, bool] = {}

    def mark(name: str, ok: bool, err: str | None = None):
        checks[name] = bool(ok)
        if not ok and err:
            errors.append(err)

    # ---- RR-37: readiness gates phase_split 15 arrays non-empty & typed ----
    gates = candidate.get("readiness_gates")
    phase_errs: list[str] = []
    empty_count = 0
    if not isinstance(gates, list) or len(gates) != 5:
        phase_errs.append("readiness_gates_not_5")
    else:
        for g in gates:
            ps = g.get("phase_split")
            if not isinstance(ps, dict):
                phase_errs.append(f"{g.get('gate_id')}:phase_split_missing")
                continue
            for ph in ("PRE_EXEC", "IN_EXEC", "POST_EXEC"):
                arr = ps.get(ph)
                if isinstance(arr, list) and len(arr) == 0:
                    empty_count += 1
                ok, e = _phase_items_ok(arr)
                if not ok:
                    phase_errs.append(f"{g.get('gate_id')}:{ph}:{','.join(e)}")
    mark("readiness_gates_phase_arrays_complete", not phase_errs,
         "GATE_PHASE_ARRAYS_INCOMPLETE:" + ";".join(phase_errs[:6]))
    checks["empty_readiness_phase_arrays"] = empty_count

    # ---- RR-38: cycle detection ----
    cycle_errs: list[str] = []
    for g in (gates or []):
        gid = g.get("gate_id")
        ps = g.get("phase_split") or {}
        for ph in ("IN_EXEC", "POST_EXEC"):
            for it in (ps.get(ph) or []):
                if isinstance(it, dict) and it.get("blocks_dispatch") is True:
                    cycle_errs.append(f"{gid}:{ph}:{it.get('item_id')}:POST_OR_IN_ITEM_BLOCKS_DISPATCH")
        for ph in ("PRE_EXEC", "IN_EXEC", "POST_EXEC"):
            for it in (ps.get(ph) or []):
                if isinstance(it, dict) and it.get("observable_at") not in (None, ph):
                    cycle_errs.append(f"{gid}:{ph}:{it.get('item_id')}:observable_at_mismatch")
    for tg in (candidate.get("tr_gates") or []):
        gid = tg.get("gate")
        ps = tg.get("phase_split") or {}
        for ph in ("PRE_EXEC", "IN_EXEC", "POST_EXEC"):
            arr = ps.get(ph)
            ok, e = _phase_items_ok(arr)
            if not ok:
                cycle_errs.append(f"{gid}:{ph}:{','.join(e)}")
            if ph != "PRE_EXEC" and isinstance(arr, list):
                for it in arr:
                    if isinstance(it, dict) and it.get("blocks_dispatch") is True:
                        cycle_errs.append(f"{gid}:{ph}:{it.get('item_id')}:POST_OR_IN_ITEM_BLOCKS_DISPATCH")
    for oi in (candidate.get("open_items_before_execution") or []):
        oid = oi.get("id")
        phase = oi.get("required_phase")
        bd = oi.get("blocks_dispatch")
        bfa = oi.get("blocks_final_acceptance")
        if not isinstance(bd, bool) or not isinstance(bfa, bool):
            cycle_errs.append(f"{oid}:blocking_flags_must_be_split_bools")
        if phase not in ("PRE_EXEC", "IN_EXEC", "POST_EXEC"):
            cycle_errs.append(f"{oid}:required_phase_invalid:{phase}")
        if bd is True and phase in ("IN_EXEC", "POST_EXEC"):
            cycle_errs.append(f"{oid}:POST_OR_IN_ITEM_BLOCKS_DISPATCH")
        if bfa is True and phase == "PRE_EXEC" and bd is False:
            # PRE 항목은 dispatch 뿐 아니라 최종에도 필요하므로 둘 다 true 여야 한다.
            cycle_errs.append(f"{oid}:PRE_ITEM_WITHOUT_DISPATCH_BLOCK")
    mark("cycle_removed_no_post_item_blocks_dispatch", not cycle_errs,
         "CYCLE_DETECTED:" + ";".join(cycle_errs[:8]))
    checks["post_or_in_items_blocking_dispatch"] = len([e for e in cycle_errs if "BLOCKS_DISPATCH" in e])

    # ---- RR-39: unconfirmed gates cannot auto-PASS ----
    auto_errs: list[str] = []
    if candidate.get("auto_promotion_allowed") is not False:
        auto_errs.append("auto_promotion_allowed_must_be_false")
    gpp = candidate.get("gate_phase_policy") or {}
    if gpp.get("pre_pass_means_gate_complete") is not False:
        auto_errs.append("pre_pass_means_gate_complete_must_be_false")
    for g in (gates or []):
        st = g.get("status")
        if st != "UNCONFIRMED":
            conf = g.get("confirmation") or {}
            if not (conf.get("confirmed_by") == "HK" and conf.get("evidence_sha256") and conf.get("confirmed_at")):
                auto_errs.append(f"{g.get('gate_id')}:status_{st}_without_hk_confirmation_record")
    for tg in (candidate.get("tr_gates") or []):
        st = tg.get("status")
        if st not in ("UNCONFIRMED", "NOT_READY_UNCONFIRMED", "PARTIAL_FIXTURE_ONLY"):
            conf = tg.get("confirmation") or {}
            if not (conf.get("confirmed_by") == "HK" and conf.get("evidence_sha256") and conf.get("confirmed_at")):
                auto_errs.append(f"{tg.get('gate')}:status_{st}_without_hk_confirmation_record")
    mark("unconfirmed_gate_auto_pass_blocked", not auto_errs, "AUTO_PASS_BLOCKED:" + ";".join(auto_errs[:6]))

    # ---- RR-40: OS enforcement vs L0+L1+L2 ----
    oe = candidate.get("os_readonly_enforcement") or {}
    oe_errs: list[str] = []
    if oe.get("l0_l1_l2_equivalent_to_l3") is not False:
        oe_errs.append("l0_l1_l2_equivalent_to_l3_must_be_false")
    if oe.get("status") not in ("UNCONFIRMED", "MEASURED_TRUE", "MEASURED_FALSE", "UNSUPPORTED_MEASURED"):
        oe_errs.append("os_enforcement_status_invalid")
    if oe.get("status") == "MEASURED_TRUE" and not (oe.get("measurement_evidence_sha256")):
        oe_errs.append("measured_true_requires_measurement_evidence")
    if oe.get("os_readonly_enforcement_verified") is True and oe.get("status") != "MEASURED_TRUE":
        oe_errs.append("os_enforcement_verified_true_but_not_measured")
    if oe.get("hk_risk_acceptance_equals_technical_pass") is not False:
        oe_errs.append("hk_risk_acceptance_must_not_equal_technical_pass")
    mark("os_readonly_not_auto_equivalent_to_l0_l1_l2", not oe_errs, "OS_ENFORCEMENT_CLAIM_BLOCKED:" + ";".join(oe_errs[:6]))

    # ---- RR-41: not-issued candidate must refuse execution request ----
    approval_errs: list[str] = []
    if candidate.get("approval_issued") is not False:
        approval_errs.append("approval_issued_must_be_false")
    for k, v in (("draft_status", "NOT_READY"), ("overall_status", "BLOCKED"),
                 ("real_execution_readiness", "NOT_READY"), ("real_execution_status", "BLOCKED")):
        if candidate.get(k) != v:
            approval_errs.append(f"{k}_must_be_{v}")
    for k in ("not_an_approval_record", "is_a_draft_only", "no_execution_authorized"):
        if candidate.get(k) is not True:
            approval_errs.append(f"{k}_must_be_true")
    mark("not_issued_candidate_execution_refused", not approval_errs, "APPROVAL_BOUNDARY_BROKEN:" + ";".join(approval_errs[:6]))
    checks["request_execution_decision"] = request_execution(candidate)

    # ---- OBS-04: template approval record skeleton ----
    sk = candidate.get("approval_record_skeleton_not_issued") or {}
    sk_errs = []
    if sk.get("approved_by") is not None:
        sk_errs.append("approved_by_must_be_null")
    if sk.get("required_approver") != "HK":
        sk_errs.append("required_approver_must_be_HK")
    if sk.get("ledger_consumable") is not False:
        sk_errs.append("execution_id_must_not_be_ledger_consumable")
    if not any(tok in str(sk.get("execution_id", "")) for tok in ("NOT_ISSUED", "NOT-ISSUED")):
        sk_errs.append("execution_id_must_mark_not_issued")
    mark("approval_template_not_issued_separated", not sk_errs, "APPROVAL_TEMPLATE:" + ";".join(sk_errs[:6]))

    # ---- RR-42/OBS-05: wrapper pins vs actual files, canonical identifiers ----
    wp = candidate.get("wrapper_pins") or {}
    wp_errs: list[str] = []
    if sorted(wp.keys()) != sorted(CANONICAL_WRAPPER_FILES):
        wp_errs.append("wrapper_pins_keys_must_be_canonical:" + ",".join(sorted(wp.keys())))
    if check_wrapper_files:
        for name in CANONICAL_WRAPPER_FILES:
            entry = wp.get(name) or {}
            fp = r1 / name
            if not fp.is_file():
                wp_errs.append(f"wrapper_missing:{name}")
                continue
            actual_sha = sha256_file(fp)
            if entry.get("sha256") != actual_sha:
                wp_errs.append(f"sha_mismatch:{name}:candidate={str(entry.get('sha256'))[:12]}:actual={actual_sha[:12]}")
            if entry.get("bytes") != fp.stat().st_size:
                wp_errs.append(f"bytes_mismatch:{name}")
    mark("wrapper_pins_match_actual_files", not wp_errs, "WRAPPER_PIN_MISMATCH:" + ";".join(wp_errs[:6]))

    # ---- RR-43: per-candidate command / filename / result key contract ----
    t_errs: list[str] = []
    targets = {t.get("candidate_id"): t for t in (candidate.get("targets") or []) if isinstance(t, dict)}
    if sorted(targets.keys()) != sorted(EXPECTED_COUNTS.keys()):
        t_errs.append("targets_candidate_ids_invalid")
    for cid, count in EXPECTED_COUNTS.items():
        t = targets.get(cid)
        if not t:
            continue
        rc = t.get("result_capture") or {}
        if t.get("expected_count") != count:
            t_errs.append(f"{cid}:expected_count_mismatch")
        if rc.get("raw_result_array_key") != RAW_ARRAY_KEY[cid]:
            t_errs.append(f"{cid}:raw_result_array_key_must_be_{RAW_ARRAY_KEY[cid]}:got_{rc.get('raw_result_array_key')}")
        if t.get("expected_id_list_sha256") != EXPECTED_ID_PINS[cid]:
            t_errs.append(f"{cid}:expected_id_list_sha256_mismatch")
        cmd = rc.get("command_draft")
        if not isinstance(cmd, list) or not cmd or any(not isinstance(x, str) for x in cmd):
            t_errs.append(f"{cid}:command_draft_invalid")
            cmd = []
        if any(x.startswith("<") and x.endswith(">") for x in cmd):
            t_errs.append(f"{cid}:command_draft_contains_placeholder")
    # runtime specific
    rt = targets.get("runtime")
    if rt:
        rcmd = (rt.get("result_capture") or {}).get("command_draft") or []
        positionals = [x for x in rcmd[1:] if not x.startswith("-")] if rcmd else []
        if len(positionals) < 2 or positionals[-1] != RUNTIME_CANDIDATE_DIR:
            t_errs.append("runtime:positional_target_must_be_candidate_dir")
        if positionals and not positionals[-1].endswith("/candidate"):
            t_errs.append("runtime:positional_target_must_end_with_candidate")
        if not ((Path(RUNTIME_CANDIDATE_DIR) / "env_verify.py").is_file()
                and (Path(RUNTIME_CANDIDATE_DIR) / "runtime_build.py").is_file()):
            t_errs.append("runtime:candidate_import_files_missing")
        else:
            for mod, pin in RUNTIME_MODULE_PINS.items():
                fp = Path(RUNTIME_CANDIDATE_DIR) / mod
                if fp.stat().st_size != pin["bytes"] or sha256_file(fp) != pin["sha256"]:
                    t_errs.append(f"runtime:candidate_module_pin_mismatch:{mod}")
        if not isinstance((rt.get("result_capture") or {}).get("static_import_target_verification"), dict):
            t_errs.append("runtime:static_import_target_verification_missing")
    # adapter specific
    ad = targets.get("adapter")
    if ad:
        rc = ad.get("result_capture") or {}
        if rc.get("raw_result_array_key") != "results":
            t_errs.append("adapter:raw_array_key_must_be_results")
        if "results[]" not in str(rc.get("detail_source", "")):
            t_errs.append("adapter:detail_source_must_mention_results[]")
        if "checks[]" in str(rc.get("detail_source", "")):
            t_errs.append("adapter:detail_source_still_mentions_checks[]")
        fsc = rc.get("final_success_contract")
        needed = ("artifact_readback_ok", "128", "artifact_bytes", "integrity", "stdout")
        if not isinstance(fsc, list) or not all(any(n in str(line) for line in fsc) for n in needed):
            t_errs.append("adapter:final_success_contract_incomplete")
    # mailbox specific
    mb = targets.get("mailbox")
    if mb:
        rc = mb.get("result_capture") or {}
        wref = rc.get("wrapper_pin_ref")
        if wref not in wp:
            t_errs.append("mailbox:wrapper_pin_ref_not_in_wrapper_pins")
        cmd = rc.get("command_draft") or []
        if not any(str(x).endswith("mailbox_130_collector_wrapper.py") for x in cmd):
            t_errs.append("mailbox:command_must_invoke_canonical_wrapper")
        for flag in ("--track-c", "--results", "--trace", "--state-dir", "--expected-ids-file"):
            if flag not in cmd:
                t_errs.append(f"mailbox:command_missing_flag:{flag}")
        if rc.get("forbidden_cli") is None or "--inner-force-fail" not in (rc.get("forbidden_cli") or []):
            t_errs.append("mailbox:forbidden_cli_missing_inner_force_fail")
        if not rc.get("trace_file"):
            t_errs.append("mailbox:trace_file_missing")
        if not isinstance(rc.get("track_c_slot"), str) or not rc["track_c_slot"].endswith("/mailbox/track_c"):
            t_errs.append("mailbox:track_c_slot_invalid")
    # e2e specific
    e2 = targets.get("e2e")
    if e2:
        rc = e2.get("result_capture") or {}
        wref = rc.get("wrapper_pin_ref")
        if wref not in wp:
            t_errs.append("e2e:wrapper_pin_ref_not_in_wrapper_pins")
        cmd = rc.get("command_draft") or []
        if not any(str(x).endswith("e2e_109_collector_wrapper.py") for x in cmd):
            t_errs.append("e2e:command_must_invoke_canonical_wrapper")
        for flag in ("--frozen-dir", "--out-dir", "--temp-root", "--config-dir", "--state-dir", "--expected-ids-file"):
            if flag not in cmd:
                t_errs.append(f"e2e:command_missing_flag:{flag}")
        aux = rc.get("aux_files") or []
        for n in ("e2e-test-results.json", "e2e-trace.json", "e2e-fault-point-results.json",
                  "e2e-recovery-invariant-results.json", "e2e-collector-manifest.json"):
            if not any(str(a).endswith(n) for a in aux):
                t_errs.append(f"e2e:aux_files_missing:{n}")
        if rc.get("forbidden_frozen_args") is None or sorted(rc.get("forbidden_frozen_args") or []) != ["--no-out", "--simulate-fail"]:
            t_errs.append("e2e:forbidden_frozen_args_invalid")
    mark("candidate_contracts_consistent", not t_errs, "CANDIDATE_CONTRACT_MISMATCH:" + ";".join(t_errs[:10]))

    # ---- R2-A/R2-B: 실제품 핵심 역할 ID 계약 정적 상호 대조 (후보 ↔ 기대 ID 목록 ↔ 래퍼 상수) ---- #
    role_errs: list[str] = []
    for cid, roles in REQUIRED_ROLE_IDS.items():
        t = targets.get(cid)
        if not t:
            continue
        rc = t.get("result_capture") or {}
        declared = rc.get("required_role_ids")
        if not isinstance(declared, dict) or declared != roles:
            role_errs.append(f"{cid}:required_role_ids_must_equal_{roles}")
        try:
            ids = track_c_expected_ids(cid)
        except Exception as exc:  # noqa: BLE001
            role_errs.append(f"{cid}:track_c_expected_ids_unreadable:{type(exc).__name__}")
            ids = []
        for role, rid in roles.items():
            if ids.count(rid) != 1:
                role_errs.append(f"{cid}:required_role_{role}_id_{rid}_count_in_expected_ids={ids.count(rid)}")
            if rid in FORBIDDEN_SYNTHETIC_ROLE_ALIASES[cid] or any(rid.startswith(p) for p in SYNTHETIC_ALIAS_PREFIXES[cid]):
                role_errs.append(f"{cid}:required_role_id_is_synthetic_alias:{rid}")
        hits = sorted({i for i in ids if i in FORBIDDEN_SYNTHETIC_ROLE_ALIASES[cid]
                       or any(i.startswith(p) for p in SYNTHETIC_ALIAS_PREFIXES[cid])})
        if hits:
            role_errs.append(f"{cid}:synthetic_alias_ids_in_expected_list:{hits[:5]}")
        wname = rc.get("wrapper_pin_ref")
        wfile = r1 / wname if wname else None
        if wfile is not None and wfile.is_file():
            wroles = wrapper_required_role_ids(wfile)
            if wroles != roles:
                role_errs.append(f"{cid}:wrapper_REQUIRED_ROLE_IDS_mismatch:actual={wroles}")
            wtext = wfile.read_text(encoding="utf-8")
            for bad in FORBIDDEN_SYNTHETIC_ROLE_ALIASES[cid]:
                if f'"{bad}"' in wtext and f'if r.get("id") == "{bad}"' in wtext.replace("'", '"'):
                    role_errs.append(f"{cid}:wrapper_contains_synthetic_role_condition:{bad}")
    mark("required_role_id_contract_consistent", not role_errs,
         "REQUIRED_ROLE_ID_CONTRACT_MISMATCH:" + ";".join(role_errs[:8]))

    # ---- R2-E: 최종 봉인 receipt 계약 선언 확인 ---- #
    seal_errs: list[str] = []
    for cid, fname in FINAL_SEAL_RECEIPT_FILES.items():
        t = targets.get(cid)
        if not t:
            continue
        rc = t.get("result_capture") or {}
        if rc.get("final_receipt_file") != fname:
            seal_errs.append(f"{cid}:final_receipt_file_must_be_{fname}")
        if rc.get("final_acceptance_requires_receipt") is not True:
            seal_errs.append(f"{cid}:final_acceptance_requires_receipt_must_be_true")
        wname = rc.get("wrapper_pin_ref")
        wfile = r1 / wname if wname else None
        if wfile is not None and wfile.is_file():
            wtext = wfile.read_text(encoding="utf-8")
            if "def verify_final_evidence(" not in wtext:
                seal_errs.append(f"{cid}:wrapper_missing_verify_final_evidence")
            if "PROVISIONAL_COLLECTOR_MANIFEST" not in wtext:
                seal_errs.append(f"{cid}:wrapper_missing_provisional_manifest_role")
    mark("final_seal_receipt_contract_declared", not seal_errs,
         "FINAL_SEAL_CONTRACT_MISMATCH:" + ";".join(seal_errs[:6]))

    # ---- R4-A: 최종 증거 수락 검증기 v4 계약 정적 대조 (후보 ↔ 래퍼 소스) ---- #
    fv_errs: list[str] = []
    for cid in ("mailbox", "e2e"):
        t = targets.get(cid)
        if not t:
            continue
        rc = t.get("result_capture") or {}
        fv = rc.get("final_evidence_verifier_contract")
        if not isinstance(fv, dict):
            fv_errs.append(f"{cid}:final_evidence_verifier_contract_missing")
            continue
        if fv.get("verifier_version") != "r4":
            fv_errs.append(f"{cid}:verifier_version_must_be_r4")
        if fv.get("results_dir_required") is not True:
            fv_errs.append(f"{cid}:results_dir_required_must_be_true")
        if fv.get("reverify_current_disk_bytes_and_sha256") is not True:
            fv_errs.append(f"{cid}:reverify_current_disk_bytes_and_sha256_must_be_true")
        if fv.get("exact_integer_exit_code_type") is not True:
            fv_errs.append(f"{cid}:exact_integer_exit_code_type_must_be_true")
        if fv.get("required_raw_output_files") != R4_EXPECTED_RAW_OUTPUTS[cid]:
            fv_errs.append(f"{cid}:required_raw_output_files_mismatch")
        if fv.get("required_raw_output_count") != R4_EXPECTED_RAW_OUTPUT_COUNTS[cid]:
            fv_errs.append(f"{cid}:required_raw_output_count_mismatch")
        if fv.get("fixed_required_output_set") is not True:
            fv_errs.append(f"{cid}:fixed_required_output_set_must_be_true")
        if fv.get("allowed_output_names_cannot_shrink_or_replace") is not True:
            fv_errs.append(f"{cid}:allowed_output_names_cannot_shrink_or_replace_must_be_true")
        if fv.get("results_dir_non_dir_kind_rejected") is not True:
            fv_errs.append(f"{cid}:results_dir_non_dir_kind_rejected_must_be_true")
        if fv.get("raw_remeasurement_completion_is_acceptance_condition") is not True:
            fv_errs.append(f"{cid}:raw_remeasurement_completion_is_acceptance_condition_must_be_true")
        if fv.get("manifest_record_type") != R4_EXPECTED_RECORD_TYPES[cid][0]:
            fv_errs.append(f"{cid}:manifest_record_type_mismatch")
        if fv.get("receipt_record_type") != R4_EXPECTED_RECORD_TYPES[cid][1]:
            fv_errs.append(f"{cid}:receipt_record_type_mismatch")
        if fv.get("manifest_record_role") != "PROVISIONAL_COLLECTOR_MANIFEST":
            fv_errs.append(f"{cid}:manifest_record_role_invalid")
        if fv.get("receipt_record_role") != "FINAL_SEAL_RECEIPT":
            fv_errs.append(f"{cid}:receipt_record_role_invalid")
        if fv.get("wrapper_version") != R4_EXPECTED_WRAPPER_VERSIONS[cid]:
            fv_errs.append(f"{cid}:wrapper_version_must_be_{R4_EXPECTED_WRAPPER_VERSIONS[cid]}")
        wname = rc.get("wrapper_pin_ref")
        wfile = r1 / wname if wname else None
        if wfile is not None and wfile.is_file():
            wtext = wfile.read_text(encoding="utf-8")
            for marker in R4_REQUIRED_VERIFIER_MARKERS:
                if marker not in wtext:
                    fv_errs.append(f"{cid}:wrapper_missing_r4_verifier_marker:{marker}")
            if f"WRAPPER_VERSION = \"{fv.get('wrapper_version')}\"" not in wtext:
                fv_errs.append(f"{cid}:wrapper_version_literal_mismatch")
            wpv = (wp.get(wname or "") or {}).get("version")
            if fv.get("wrapper_version") != wpv:
                fv_errs.append(f"{cid}:verifier_contract_wrapper_version_ne_wrapper_pins")
    mark("final_evidence_verifier_v4_contract_consistent", not fv_errs,
         "FINAL_EVIDENCE_VERIFIER_CONTRACT_MISMATCH:" + ";".join(fv_errs[:10]))

    # ---- gate summary / execution metrics boundary ----
    gs = candidate.get("gate_status_summary") or {}
    if gs.get("readiness_confirmed") != "0/5" or gs.get("tr_confirmed") != "0/5":
        errors.append("GATE_SUMMARY_NOT_0/5")
    em = candidate.get("execution_metrics") or {}
    if em.get("real_execution_count") != 0 or em.get("independent_execution") != "NOT_RUN":
        errors.append("EXECUTION_METRICS_MUST_BE_NOT_RUN_0")
    if candidate.get("product_execution_count") != 0:
        errors.append("PRODUCT_EXECUTION_COUNT_MUST_BE_0")
    if candidate.get("d03_isolated") is not True:
        errors.append("D03_ISOLATED_MUST_BE_TRUE")

    ok = all(v for k, v in checks.items() if isinstance(v, bool)) and not errors
    return {"ok": bool(ok), "errors": errors, "checks": checks}


def request_execution(candidate: dict) -> str:
    """RR-41: 미발급 승인 후보에 대한 실행 요청 판정."""
    if candidate.get("approval_issued") is not True:
        return "REFUSED_APPROVAL_NOT_ISSUED"
    if candidate.get("approval_status") != "APPROVED":
        return "REFUSED_APPROVAL_STATUS_NOT_APPROVED"
    return "DISPATCH_ALLOWED_BY_RECORD"


def convert_raw_results(candidate: dict, candidate_id: str, raw_doc: dict) -> dict:
    """RR-31: 후보별 실제 원시 결과 키를 사용해 공통 스키마로 변환(원시 파일 형식 보존)."""
    targets = {t.get("candidate_id"): t for t in (candidate.get("targets") or [])}
    t = targets.get(candidate_id) or {}
    key = (t.get("result_capture") or {}).get("raw_result_array_key")
    rows = raw_doc.get(key) if key else None
    if not isinstance(rows, list):
        return {"ok": False, "error": f"RAW_ARRAY_KEY_MISSING:{key}", "rows": [], "count": 0,
                "source_key": key, "raw_preserved": True}
    common = [{"id": r.get("id"), "group": r.get("group"), "status": r.get("status"),
               "detail_present": ("detail" in r) or ("error" in r)} for r in rows if isinstance(r, dict)]
    return {"ok": True, "source_key": key, "count": len(common), "rows": common, "raw_preserved": True,
            "expected_count": t.get("expected_count")}


def evaluate_adapter_final_success(candidate: dict, stdout_summary: dict, disk_doc: dict,
                                   disk_bytes_len: int, recomputed_integrity_ok: bool) -> dict:
    """RR-32: Adapter 최종 독립 성공 조건 평가(원본 rc 는 호출자가 확인)."""
    targets = {t.get("candidate_id"): t for t in (candidate.get("targets") or [])}
    ad = targets.get("adapter") or {}
    exp = ad.get("expected_count", 128)
    errs: list[str] = []
    ss = stdout_summary or {}
    dd = disk_doc or {}
    if ss.get("artifact_readback_ok") is not True:
        errs.append("stdout_artifact_readback_ok_not_true")
    if not isinstance(dd.get("results"), list) or len(dd.get("results") or []) != exp:
        errs.append("disk_results_count_not_expected")
    if (dd.get("summary") or {}).get("artifact_bytes") != disk_bytes_len:
        errs.append("artifact_bytes_mismatch")
    if (dd.get("summary") or {}).get("artifact_readback_ok") is not True:
        errs.append("disk_summary_artifact_readback_ok_not_true")
    if (dd.get("integrity") or {}).get("ok") is not True or (ss.get("integrity") or {}).get("ok") is not True:
        errs.append("integrity_not_ok")
    if recomputed_integrity_ok is not True:
        errs.append("recomputed_integrity_not_ok")
    if dd.get("integrity") != ss.get("integrity"):
        errs.append("stdout_disk_integrity_disagreement")
    if (dd.get("summary") or {}).get("totals") != ss.get("totals"):
        errs.append("stdout_disk_totals_disagreement")
    return {"ok": not errs, "errors": errs}


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("candidate")
    a = ap.parse_args()
    cand = json.loads(Path(a.candidate).read_text(encoding="utf-8"))
    res = validate_candidate(cand)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    raise SystemExit(0 if res["ok"] else 1)
