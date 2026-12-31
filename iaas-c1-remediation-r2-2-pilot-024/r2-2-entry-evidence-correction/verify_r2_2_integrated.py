#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
IAAS-C1-REMEDIATION-DESIGN-01-R2.2 — 통합 교차 정합성 상태 기반 검사기 (단일).

R2 원본 3폴더·R2.1 산출물(읽기 전용, 무변경)·R2.2 계약/패치/픽스처를 읽어 계산한다.
  · R2.2 패치는 R2.1 적용 뷰 위에 누적 적용된다(완전 교체 아님).
  · 상태 기반 평가: 계약의 state_evaluation_rules를 입력 상태에 적용해 판정을 계산한다.
  · 정적 구조 검사와 정상 상태 충족 가능성(reachability)을 분리 산출하고 gate는 둘 다 참일 때만 PASS.
  · R4-CE-01~12 정상 모델 수락 + 결함 모델 거부를 각각 기록한다.
  · R2.1 48검사·음성 대조 9/9·기존 반례 15건은 R2.1 검사기 재실행(임시 사본)으로 회귀 확인한다.

사용: python3 verify_r2_2_integrated.py [--out evidence/verification-result.json]
"""
import argparse
import copy
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
KST = timezone(timedelta(hours=9))


def find_workspace():
    cand = os.path.abspath(os.path.join(HERE, "..", ".."))
    if os.path.isdir(os.path.join(cand, "downloads")):
        return cand
    return "/workspace"


WS = find_workspace()
R2A = os.path.join(WS, "downloads", "iaas-c1-r2-a-sequence-ledger-20261231")
R2B = os.path.join(WS, "downloads", "iaas-c1-r2-b-auth-binding-20261231")
R2C = os.path.join(WS, "downloads", "iaas-c1-r2-c-manifest-prea-20261231")
R21 = os.path.join(WS, "downloads", "iaas-c1-r2-1-integrated-correction-20261231")

R22_CONTRACTS = [
    "c1-r2-2-first-entry-and-ledger-rollback-contract.json",
    "c1-r2-2-anchor-a2-reason-payload-contract.json",
    "c1-r2-2-credential-lifecycle-and-single-execution-sequence-order-contract.json",
    "c1-r2-2-state-verifier-contract.json",
]
R21_CONTRACTS = [
    "c1-r2-1-go-release-and-dispatch-contract.json",
    "c1-r2-1-ledger-common-rollback-boundary-contract.json",
    "c1-r2-1-anchor-seq-and-checkpoint-contract.json",
    "c1-r2-1-credential-scope-group-contract.json",
    "c1-r2-1-credential-lifecycle-and-pre-a-27-contract.json",
    "c1-r2-1-s08-timing-unification-contract.json",
    "c1-r2-1-measurement-phase-mapping-contract.json",
]
R21_PATCHES = ["PATCH-01", "PATCH-02", "PATCH-03", "PATCH-04", "PATCH-05", "PATCH-06", "PATCH-07"]
R22_PATCHES = ["PATCH-R2-2-01", "PATCH-R2-2-02", "PATCH-R2-2-03"]


# ----------------------------------------------------------------- util
def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest()


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), sort_keys=False)


def canonical_sha(obj):
    return sha256_bytes(canonical(obj).encode("utf-8"))


def pretty_bytes(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=1) + "\n").encode("utf-8")


def pointer_get(obj, ptr):
    cur = obj
    for part in ptr.lstrip("/").split("/"):
        part = part.replace("~1", "/").replace("~0", "~")
        cur = cur[int(part)] if isinstance(cur, list) else cur[part]
    return cur


def pointer_set(obj, ptr, value):
    parts = [p.replace("~1", "/").replace("~0", "~") for p in ptr.lstrip("/").split("/")]
    cur = obj
    for part in parts[:-1]:
        cur = cur[int(part)] if isinstance(cur, list) else cur[part]
    last = parts[-1]
    if isinstance(cur, list):
        cur[int(last)] = value
    else:
        cur[last] = value


def pointer_exists(obj, ptr):
    try:
        pointer_get(obj, ptr)
        return True
    except Exception:
        return False


def apply_ops(obj, ops):
    obj = copy.deepcopy(obj)
    for op in ops:
        kind = op["op"]
        if kind == "json_replace_pointer":
            old = pointer_get(obj, op["pointer"])
            if canonical_sha(old) != op["expected_old_canonical_sha256"]:
                raise ValueError("old digest mismatch " + op["pointer"])
            pointer_set(obj, op["pointer"], copy.deepcopy(op["value"]))
        elif kind == "json_add_pointer":
            if pointer_exists(obj, op["pointer"]):
                raise ValueError("pointer exists " + op["pointer"])
            pointer_set(obj, op["pointer"], copy.deepcopy(op["value"]))
        elif kind == "json_replace_all_field":
            lst = pointer_get(obj, op["pointer"])
            n = 0
            for el in lst:
                if el.get(op["field"]) == op["expected_old"]:
                    el[op["field"]] = op["new"]
                    n += 1
            if n != op["expected_count"]:
                raise ValueError("replace count %d != %d" % (n, op["expected_count"]))
        else:
            raise ValueError("unknown op " + kind)
    return obj


# ----------------------------------------------------------------- state evaluator (N01)
def eval_condition(cond, preds):
    if isinstance(cond, str):
        return bool(preds.get(cond, False))
    if isinstance(cond, dict):
        if "always" in cond:
            return bool(cond["always"])
        if "pred" in cond:
            return bool(preds.get(cond["pred"], False))
        if "not" in cond:
            return not eval_condition(cond["not"], preds)
        if "all" in cond:
            return all(eval_condition(c, preds) for c in cond["all"])
        if "any" in cond:
            return any(eval_condition(c, preds) for c in cond["any"])
    raise ValueError("bad condition: %r" % (cond,))


def compute_predicates(state, contract):
    point = state.get("evaluation_point")
    phase = "P1" if point == "S04_ENTRY" else "P2"
    run = state.get("current_run") or {}
    ctx = state.get("context") or {}
    common = state.get("common_repo") or {}
    reg = state.get("hsa_registry") or {}
    anc = state.get("anchors") or {}
    eff = state.get("effects") or {}
    hsa = state.get("hsa_record")
    present = isinstance(hsa, dict)
    preds = {}
    preds["HSA_PRESENT"] = bool(present)

    preds["RECOVERY_STATUS_NOT_NORMAL"] = state.get("recovery_status", "NORMAL") != "NORMAL"

    errors = []
    if not common.get("readable", False):
        errors.append("COMMON_REPO_UNREADABLE")
    if not present:
        errors.append("HSA_RECORD_ABSENT")
    if not reg.get("readable", False):
        errors.append("HSA_REGISTRY_UNREADABLE")
    if not anc.get("readable", False):
        errors.append("ANCHORS_UNREADABLE")
    if present:
        req = ["execution_id", "execution_plan_sha256", "bound_run_identity",
               "start_authorization_seq", "prestart_common_repo_ref_snapshot"]
        req += ["approval_record_id", "pre_assigned_consumption_request_id", "request_seq"] if phase == "P1" else ["bound_a1_ref", "ownership_epoch"]
        missing = [k for k in req if k not in hsa]
        if missing:
            errors.append("HSA_RECORD_INCOMPLETE:" + ",".join(missing))
        bri = hsa.get("bound_run_identity")
        if not isinstance(bri, dict) or "run_id" not in bri or "run_attempt" not in bri:
            errors.append("HSA_RUN_IDENTITY_INCOMPLETE")
        snap = hsa.get("prestart_common_repo_ref_snapshot")
        snap_keys = ["ledger_v1_head_oid", "consumption_requests_v1_head_oid", "execution_ownership_v1_head_oid"]
        absent_flag = "crr_absent_for_approval" if phase == "P1" else "eol_absent_for_execution"
        if (not isinstance(snap, dict) or not all(k in snap for k in snap_keys) or absent_flag not in snap
                or (phase == "P2" and "dispatch_record_absent_for_execution" not in snap)):
            errors.append("PRESTART_SNAPSHOT_INCOMPLETE")
        flag_key = "single_consumption_attempt" if phase == "P1" else "single_start_authorization"
        if hsa.get(flag_key) is not True:
            errors.append("SINGLE_FLAG_NOT_TRUE")
    a1_anchors = [a for a in anc.get("records", []) if a.get("anchor_kind") == "A1_CONSUMPTION_OWNERSHIP"
                  and a.get("references_execution_id") == ctx.get("execution_id")]
    if phase == "P2" and anc.get("readable") and not a1_anchors:
        errors.append("A1_ANCHOR_ABSENT")
    preds["NOT_EVIDENCE_READABLE"] = len(errors) > 0
    preds["EVIDENCE_READABLE"] = len(errors) == 0

    unit = contract.get("identity_comparison_unit", ["run_id", "run_attempt"])

    def id_match(rec):
        bri = (rec or {}).get("bound_run_identity") or {}
        return all(f in bri and bri.get(f) == run.get(f) for f in unit)

    preds["RUN_IDENTITY_PAIR_MATCHES"] = bool(present and id_match(hsa))
    preds["NOT_RUN_IDENTITY_PAIR_MATCHES"] = not preds["RUN_IDENTITY_PAIR_MATCHES"]
    pair_unit = sorted(unit) == ["run_attempt", "run_id"]

    snap = hsa.get("prestart_common_repo_ref_snapshot") if present else None
    violation = False
    if present and isinstance(snap, dict):
        refs = common.get("refs") or {}
        for key, refname in (("ledger_v1_head_oid", "ledger/v1"),
                             ("consumption_requests_v1_head_oid", "consumption-requests/v1"),
                             ("execution_ownership_v1_head_oid", "execution-ownership/v1")):
            rec = snap.get(key)
            if rec is None:
                continue
            r = refs.get(refname) or {}
            if not r.get("exists") or rec not in (r.get("history") or []):
                violation = True
    preds["SNAPSHOT_ANCESTRY_VIOLATED"] = violation

    subject_key = "approval_record_id" if phase == "P1" else "execution_id"
    subject_val = ctx.get(subject_key)
    regs = [r for r in (reg.get("start_authorizations_for_subject") or []) if r.get(subject_key) == subject_val]
    recov = [r for r in (reg.get("recovery_authorizations_for_subject") or []) if r.get(subject_key) == subject_val]
    registry_complete = bool(reg.get("complete", False))
    sole = (registry_complete and len(regs) == 1 and regs[0].get("start_authorization_seq") == 1
            and id_match(regs[0]) and len(recov) == 0
            and regs[0].get("bound_run_identity") == (hsa or {}).get("bound_run_identity")
            and regs[0].get("start_authorization_seq") == (hsa or {}).get("start_authorization_seq"))
    preds["SOLE_FIRST_AUTHORIZATION"] = bool(sole)

    ref_anchors_all = [a for a in anc.get("records", []) if a.get("references_execution_id") == ctx.get("execution_id")]
    if phase == "P1":
        prior_anchor = len(ref_anchors_all) > 0
    else:
        prior_anchor = any(a.get("anchor_kind") in ("A2_EXECUTION_PROGRESS", "A3_FINAL")
                           or a.get("checkpoint_reason") == "RECOVERY_RESOLUTION" for a in ref_anchors_all)

    if phase == "P1":
        crr = bool(eff.get("crr_present"))
        cro = bool(eff.get("cro_present"))
        cons = bool(eff.get("consumption_record_present"))
        a1 = bool(eff.get("a1_present"))
        effect_absent = not (crr or cro or cons or a1)
        effect_all = crr and cro and cons and a1
        in_doubt = crr and not effect_all
        eol_present = dispatch_present = False
    else:
        eol_present = bool(eff.get("eol_present"))
        dispatch_present = bool(eff.get("dispatch_record_present"))
        effect_absent = not (eol_present or dispatch_present)
        effect_all = False
        in_doubt = False
    preds["EFFECT_ABSENT"] = effect_absent
    preds["EFFECT_ALL_CONFIRMED"] = effect_all
    preds["IN_DOUBT"] = in_doubt
    preds["EOL_PRESENT"] = eol_present
    preds["DISPATCH_PRESENT"] = dispatch_present

    flag_ok = True
    if present and isinstance(snap, dict):
        if phase == "P1":
            flag_ok = snap.get("crr_absent_for_approval") is True
            if snap.get("a1_absent_for_execution") is False:
                flag_ok = False
        else:
            flag_ok = (snap.get("eol_absent_for_execution") is True
                       and snap.get("dispatch_record_absent_for_execution") is True)
    prior_registry = registry_complete and (len(regs) > 1 or any((r.get("start_authorization_seq") or 0) > 1 for r in regs) or len(recov) > 0)
    prior_anchor_ev = bool(anc.get("complete", False)) and prior_anchor
    snapshot_prior_ev = bool(present and isinstance(snap, dict) and not flag_ok)
    preds["PRIOR_ATTEMPT_EVIDENCE"] = bool(prior_registry or prior_anchor_ev or snapshot_prior_ev)

    if phase == "P1":
        ctx_match = (present and hsa.get("approval_record_id") == ctx.get("approval_record_id")
                     and hsa.get("execution_id") == ctx.get("execution_id")
                     and hsa.get("execution_plan_sha256") == ctx.get("execution_plan_sha256"))
    else:
        ctx_match = (present and hsa.get("execution_id") == ctx.get("execution_id")
                     and hsa.get("execution_plan_sha256") == ctx.get("execution_plan_sha256")
                     and hsa.get("ownership_epoch") == ctx.get("ownership_epoch"))
        if "bound_a1_ref" in ctx:
            ctx_match = ctx_match and hsa.get("bound_a1_ref") == ctx.get("bound_a1_ref")
    fep = {
        "FEP-01": bool(present and preds["RUN_IDENTITY_PAIR_MATCHES"] and ctx_match and hsa.get("start_authorization_seq") is not None),
        "FEP-02": preds["SOLE_FIRST_AUTHORIZATION"],
        "FEP-03": bool(present and isinstance(snap, dict) and not violation and flag_ok and snap.get("captured_at_utc") is not None),
        "FEP-04": effect_absent,
        "FEP-05": bool(anc.get("complete", False) and not prior_anchor),
        "FEP-06": pair_unit,
    }
    comp_key = "FIRST_ENTRY_CONFIRMED_P1" if phase == "P1" else "FIRST_ENTRY_CONFIRMED_P2"
    comp_list = contract["first_entry_proof"]["composite"][comp_key]["all_of"]
    first_confirmed = all(True if item == "always_true" else bool(fep.get(item, False)) for item in comp_list)
    preds["FIRST_ENTRY_CONFIRMED"] = bool(present and first_confirmed)
    preds["NOT_FIRST_ENTRY_CONFIRMED"] = not preds["FIRST_ENTRY_CONFIRMED"]
    preds["FIRST_ENTRY_INDETERMINATE"] = bool(
        present and preds["RUN_IDENTITY_PAIR_MATCHES"] and not violation and effect_absent
        and not preds["FIRST_ENTRY_CONFIRMED"] and not preds["PRIOR_ATTEMPT_EVIDENCE"])

    if phase == "P2":
        other = [r for r in regs if r.get("bound_run_identity") != (hsa or {}).get("bound_run_identity")]
        preds["HSA_CONFLICT"] = bool(registry_complete and present and len(other) > 0)
    else:
        preds["HSA_CONFLICT"] = False

    info = {"evidence_errors": errors, "fep": fep, "sole_first_authorization": bool(sole),
            "prior_attempt_evidence": preds["PRIOR_ATTEMPT_EVIDENCE"], "snapshot_ancestry_violated": violation,
            "identity_unit": unit}
    return preds, info


def evaluate_entry_state(state, contract):
    point = state.get("evaluation_point")
    preds, info = compute_predicates(state, contract)
    rules = [r for r in contract["state_evaluation_rules"] if r.get("evaluation_point") in ("BOTH", point)]
    prio = {rid: i for i, rid in enumerate(contract.get("evaluation_priority", []))}
    rules.sort(key=lambda r: (r.get("priority", 999), prio.get(r["rule_id"], 999)))
    matched = None
    rule_order = []
    for r in rules:
        rule_order.append(r["rule_id"])
        if eval_condition(r["condition"], preds):
            matched = r
            break
    if matched is None:
        matched = {"rule_id": "NO_RULE_MATCHED", "state": "ENTRY_OR_EFFECT_UNCERTAIN", "decision": "BLOCKED"}
    decision = matched["decision"]
    blocked = str(decision).startswith("BLOCKED")
    proceed = str(decision).startswith("PROCEED")
    codes = list(info["evidence_errors"])
    for sc in matched.get("secondary_codes", []) or []:
        if preds.get(sc["when"]):
            codes.append(sc["code"])
    if blocked and matched["rule_id"] != "DER-06_R2_2":
        if preds.get("PRIOR_ATTEMPT_EVIDENCE"):
            codes.append("PRIOR_ATTEMPT_EVIDENCE")
    proceed_key = "s05_allowed" if point == "S04_ENTRY" else "eol_creation_allowed"
    out = {
        "evaluation_point": point,
        "matched_rule_id": matched["rule_id"],
        "derived_state": matched["state"],
        "decision": decision,
        "blocked": blocked,
        "proceed": proceed,
        proceed_key: proceed,
        "effect_expected": not proceed,
        "start_authorized": bool(preds.get("EVIDENCE_READABLE") and preds.get("RUN_IDENTITY_PAIR_MATCHES")),
        "first_entry_confirmed": bool(preds.get("FIRST_ENTRY_CONFIRMED")),
        "effect_confirmed": bool(preds.get("EFFECT_ALL_CONFIRMED") or preds.get("EOL_PRESENT") or preds.get("DISPATCH_PRESENT")),
        "reason_codes": sorted(set(codes)),
        "fep_results": info["fep"],
        "identity_unit": info["identity_unit"],
        "rules_considered": rule_order,
        "side_effects": {"crr_created": 0, "approval_consumed": 0, "eol_created": 0, "product_started": 0,
                         "auto_reconsume": 0, "auto_resume": 0},
        "consumption_state": "NOT_CONSUMED_FIRST_ENTRY_PROCEED" if proceed else (
            "ALREADY_CONSUMED" if decision == "BLOCKED_NO_RECONSUME" else "NOT_CONSUMED_BLOCKED"),
        "reuse_state": "REUSE_FORBIDDEN" if blocked else "NOT_APPLICABLE",
        "auto_resume_state": "DISABLED",
        "auto_reuse_gate_result": "BLOCKED" if blocked else "PROCEED",
    }
    return out


def legacy_r2_1_evaluate(state):
    """R2.1 DER-01/03 규칙(최초 진입 구분 없음)을 같은 상태에 적용했을 때의 판정(음성 대조 재현)."""
    hsa = state.get("hsa_record") is not None
    eff = state.get("effects") or {}
    if state.get("evaluation_point") == "S04_ENTRY":
        if hsa and not eff.get("crr_present") and not eff.get("cro_present") and not eff.get("consumption_record_present") and not eff.get("a1_present"):
            return {"rule_id": "DER-01 (R2.1)", "derived_state": "CONSUMPTION_ATTEMPT_AUTHORIZED_BUT_EVIDENCE_ABSENT", "decision": "BLOCKED", "blocked": True}
    else:
        if hsa and not eff.get("eol_present") and not eff.get("dispatch_record_present"):
            return {"rule_id": "DER-03 (R2.1)", "derived_state": "PHASE2_START_AUTHORIZED_BUT_OWNERSHIP_ABSENT", "decision": "BLOCKED", "blocked": True}
    return {"rule_id": None, "derived_state": "NOT_BLOCKED_BY_R2_1_DER", "decision": "PROCEED", "blocked": False}


# ----------------------------------------------------------------- A2 payload validator (N02)
def _constraint_ok(val, cons):
    op = cons["op"]
    if op == "eq":
        return val == cons["value"]
    if op == "non_empty_string":
        return isinstance(val, str) and len(val.strip()) > 0
    if op == "prefix":
        return isinstance(val, str) and val.startswith(cons["value"])
    if op == "int_in":
        return isinstance(val, int) and not isinstance(val, bool) and cons["range"][0] <= val <= cons["range"][1]
    if op == "int_ge":
        return isinstance(val, int) and not isinstance(val, bool) and val >= cons["value"]
    if op == "non_empty_list":
        return isinstance(val, list) and len(val) > 0
    if op == "non_empty_object":
        return isinstance(val, dict) and len(val) > 0
    raise ValueError("unknown constraint " + op)


def _reason_error_code(reason, field):
    if reason == "FIRST_DISPATCH_FIXED" and field in ("latest_candidate_receipts", "completed_candidates"):
        return "FIRST_DISPATCH_RECEIPT_INCONSISTENT"
    if reason == "CANDIDATE_PROGRESS" and field in ("latest_candidate_receipts", "subject_candidate_order", "completed_candidates"):
        return "SUBJECT_RECEIPT_MISSING"
    if reason == "PRE_FINAL_ACCEPTANCE" and field in ("latest_candidate_receipts", "completed_candidates", "execution_state_snapshot"):
        return "PRE_FINAL_RECEIPTS_INCOMPLETE"
    return "REQUIRED_FIELD_MISSING"


def validate_a2_payload(payload, chain_state, contract):
    a1 = bool(chain_state.get("a1_present_at_issuance"))
    reason = payload.get("checkpoint_reason")
    spec = contract["reason_required_payload"].get(reason)
    errors = []
    codes = []

    def add_code(code, detail):
        codes.append(code)
        errors.append(detail)

    if spec is None:
        add_code("UNKNOWN_REASON", "checkpoint_reason=%r" % (reason,))
        return {"payload_check": "INVALID", "payload_errors": errors, "codes": sorted(set(codes))}

    missing_common = [k for k in contract["a2_common_required"] if k not in payload]
    if missing_common:
        add_code("REQUIRED_FIELD_MISSING", "common_missing:" + ",".join(missing_common))
    if payload.get("anchor_kind") != spec["anchor_kind"]:
        add_code("ANCHOR_KIND_MISMATCH", "anchor_kind=%r" % payload.get("anchor_kind"))

    if spec.get("a1_present_required") and not a1:
        add_code("ANCHOR_PAYLOAD_CONTRADICTION", "A2-PC-02:reason_requires_a1_but_absent")

    hval = payload.get("hash_chain_from_a1_head_ok", "<absent>")
    if a1:
        if hval is not True:
            add_code("REQUIRED_FIELD_MISSING", "hash_chain_from_a1_head_ok!=true(A1 present)")
    else:
        if hval is True:
            add_code("ANCHOR_PAYLOAD_CONTRADICTION", "A2-PC-01:hash_chain_from_a1_head_ok=true_while_A1_absent")
        elif hval not in ("<absent>", None):
            add_code("A1_CHAIN_CHECK_INVALID_VALUE", "hash_chain_from_a1_head_ok must be null/absent when A1 absent")

    for f in spec.get("required_fields", []):
        if f == "hash_chain_from_a1_head_ok":
            continue
        if f not in payload or payload.get(f) is None:
            add_code("REQUIRED_FIELD_MISSING", "missing:" + f)

    for f, cons in spec.get("field_constraints", {}).items():
        if f == "hash_chain_from_a1_head_ok":
            continue
        if f in payload and not _constraint_ok(payload.get(f), cons):
            add_code(_reason_error_code(reason, f), "constraint_failed:%s" % f)

    if reason == "FIRST_DISPATCH_FIXED":
        rec = payload.get("latest_candidate_receipts")
        if isinstance(rec, list) and len(rec) > 0:
            add_code("FIRST_DISPATCH_RECEIPT_INCONSISTENT", "A2-PC-03:receipts_present_at_first_dispatch")
    if reason == "CANDIDATE_PROGRESS":
        subj = payload.get("subject_candidate_order")
        rec = payload.get("latest_candidate_receipts")
        has_subj = isinstance(rec, list) and any(isinstance(x, dict) and x.get("order") == subj for x in rec)
        if not has_subj:
            add_code("SUBJECT_RECEIPT_MISSING", "A2-PC-06:subject_receipt_absent")
    if reason == "PRE_FINAL_ACCEPTANCE":
        rec = payload.get("latest_candidate_receipts")
        if not isinstance(rec, list) or len(rec) == 0:
            add_code("PRE_FINAL_RECEIPTS_INCOMPLETE", "A2-PC-07:scope_receipts_incomplete")

    valid = len(errors) == 0
    return {"payload_check": "VALID" if valid else "INVALID", "payload_errors": errors, "codes": sorted(set(codes))}


def fixture_seq_admissible(fixture):
    chain = fixture["anchor_chain_state"]
    payload = fixture["anchor_payload"]
    existing = chain.get("existing_anchor_kinds") or []
    adm = (payload.get("anchor_seq") == chain.get("next_seq") == len(existing))
    return {"seq_check": "VALID" if adm else "INVALID", "existing_count": len(existing), "next_seq": chain.get("next_seq")}


def validate_anchor_sequence(issuance, n03_r21):
    K2R = n03_r21["kind_to_allowed_reasons"]
    errs = []
    if not issuance:
        return ["empty"]
    first = issuance[0]
    if first.get("anchor_seq") != 0 or first.get("anchor_kind") != "A0_GENESIS" or first.get("checkpoint_reason") != "GENESIS":
        errs.append("VR-01")
    for i, s in enumerate(issuance):
        if s.get("anchor_seq") != i:
            errs.append("VR-02:index_%d" % i)
    seq_counts = Counter(s.get("anchor_seq") for s in issuance)
    for sq, c in seq_counts.items():
        if c > 1:
            errs.append("ANCHOR_CONFLICT:dup_row_seq_%s" % sq)
    byseq = defaultdict(set)
    for s in issuance:
        byseq[s.get("anchor_seq")].add(s.get("payload_sha256"))
    for sq, ps in byseq.items():
        if len(ps) > 1:
            errs.append("ANCHOR_CONFLICT:seq_%s" % sq)
    for s in issuance:
        if s.get("anchor_kind") not in n03_r21["anchor_kind_enum"]:
            errs.append("VR-03:kind")
        elif s.get("checkpoint_reason") not in K2R.get(s["anchor_kind"], []):
            errs.append("VR-03:reason")
    kinds = [s.get("anchor_kind") for s in issuance]
    if (kinds.count("A0_GENESIS") != 1 or kinds.count("A1_CONSUMPTION_OWNERSHIP") != 1
            or kinds.count("A2_EXECUTION_PROGRESS") < 1 or kinds.count("A3_FINAL") != 1):
        errs.append("VR-04:kind_quota")
    if kinds and kinds[-1] != "A3_FINAL":
        errs.append("VR-04:a3_not_last")
    pre_final = [i for i, s in enumerate(issuance) if s.get("checkpoint_reason") == "PRE_FINAL_ACCEPTANCE"]
    a3_idx = [i for i, s in enumerate(issuance) if s.get("anchor_kind") == "A3_FINAL"]
    if not pre_final or (a3_idx and min(pre_final) > min(a3_idx)):
        errs.append("VR-05")
    a1_idx = [i for i, s in enumerate(issuance) if s.get("anchor_kind") == "A1_CONSUMPTION_OWNERSHIP"]
    if a1_idx:
        for i, s in enumerate(issuance):
            if s.get("checkpoint_reason") in ("FIRST_DISPATCH_FIXED", "CANDIDATE_PROGRESS", "PRE_FINAL_ACCEPTANCE") and i < a1_idx[0]:
                errs.append("VR-06")
    subj = set()
    fdf = 0
    for s in issuance:
        if s.get("checkpoint_reason") == "CANDIDATE_PROGRESS":
            x = s.get("subject_candidate_order")
            if x in subj:
                errs.append("VR-08")
            subj.add(x)
        if s.get("checkpoint_reason") == "FIRST_DISPATCH_FIXED":
            fdf += 1
    if fdf > 1:
        errs.append("VR-08")
    for s in issuance:
        if "payload_sha256" not in s or "anchor_commit_oid" not in s:
            errs.append("VR-09:identity_fields")
    return errs


def validate_anchor_observations(issuance, observations, n03_r21):
    seq_errs = validate_anchor_sequence(issuance, n03_r21)
    by_seq = {}
    for s in issuance:
        by_seq.setdefault(s.get("anchor_seq"), s)
    obs_rows = []
    conflicts = []
    for i, o in enumerate(observations):
        sq = o.get("anchor_seq")
        base = by_seq.get(sq)
        if base is None:
            obs_rows.append({"index": i, "anchor_seq": sq, "classification": "OBSERVATION_WITHOUT_ISSUANCE", "allowed": False, "new_issuance": False})
            conflicts.append({"index": i, "code": "ANCHOR_CONFLICT", "detail": "observation_without_issuance"})
            continue
        if o.get("payload_sha256") != base.get("payload_sha256"):
            obs_rows.append({"index": i, "anchor_seq": sq, "classification": "ANCHOR_CONFLICT", "allowed": False, "new_issuance": False})
            conflicts.append({"index": i, "code": "ANCHOR_CONFLICT", "detail": "same_seq_different_payload"})
        elif o.get("anchor_commit_oid") != base.get("anchor_commit_oid"):
            obs_rows.append({"index": i, "anchor_seq": sq, "classification": "ANCHOR_REISSUE_CONFLICT", "allowed": False, "new_issuance": False})
            conflicts.append({"index": i, "code": "ANCHOR_REISSUE_CONFLICT", "detail": "same_payload_different_commit"})
        else:
            obs_rows.append({"index": i, "anchor_seq": sq, "classification": "REOBSERVATION_OF_EXISTING_ANCHOR", "allowed": True, "new_issuance": False})
    seq_check = "VALID" if not seq_errs else "INVALID"
    obs_ok = all(r["allowed"] for r in obs_rows) if obs_rows else True
    reobs_all = bool(obs_rows) and all(r["classification"] == "REOBSERVATION_OF_EXISTING_ANCHOR" for r in obs_rows)
    overall = "VALID" if (seq_check == "VALID" and obs_ok) else "INVALID"
    return {
        "seq_check": seq_check, "seq_errors": seq_errs, "observations": obs_rows, "conflicts": conflicts,
        "new_issuance_count_from_observations": 0, "reobservation_allowed": bool(obs_ok and seq_check == "VALID"),
        "reobservation_classification": "REOBSERVATION_OF_EXISTING_ANCHOR" if (reobs_all and seq_check == "VALID") else (conflicts[0]["code"] if conflicts else ("SEQ_INVALID" if seq_check != "VALID" else None)),
        "seq_errors_has_anchor_conflict": any(str(e).startswith("ANCHOR_CONFLICT") for e in seq_errs),
        "quota_unchanged": True, "overall": overall,
    }


# ----------------------------------------------------------------- eligibility evaluator (N03)
def evaluate_consumption_eligibility(state, elig_view, contract):
    es_keys = contract["s04_g1_evidence_ids"]
    cred = bool(state.get("credential_issued"))
    es = state.get("es04_evidence_present", {})
    evidence_produced = bool(cred and all(bool(es.get(k)) for k in es_keys))
    verified = bool(evidence_produced)
    atoms = dict(state.get("atoms", {}))
    atoms["POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED"] = verified
    if "first_entry_confirmed" in state:
        atoms["CONSUMPTION_FIRST_ENTRY_CONFIRMED"] = bool(state["first_entry_confirmed"])
    required = elig_view["CONSUMPTION_ELIGIBLE"]["all_of"]
    missing_atoms = [a for a in required if a not in atoms]
    false_atoms = [a for a in required if atoms.get(a) is not True]
    eligible = (len(false_atoms) == 0) and not missing_atoms
    reasons = []
    if not eligible:
        if not cred:
            reasons.append("CREDENTIAL_NOT_ISSUED")
        elif not evidence_produced:
            reasons.append("S04_G1_EVIDENCE_INCOMPLETE")
        if any(a != "POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED" and atoms.get(a) is not True for a in required):
            reasons.append("OTHER_ATOM_FALSE")
    return {
        "credential_issued": cred,
        "effective_permission_evidence_produced": evidence_produced,
        "POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED": verified,
        "evaluated_atom_count": len(required),
        "false_atoms": false_atoms,
        "missing_atoms": missing_atoms,
        "CONSUMPTION_ELIGIBLE": bool(eligible),
        "CRR_CREATED": False,
        "APPROVAL_CONSUMED": False,
        "consumption_state": "NOT_REQUESTED" if not eligible else "ELIGIBLE_NOT_YET_CONSUMED",
        "reason_codes": reasons,
        "order_rule": contract["strict_order_chain"]["relation"],
    }


# ----------------------------------------------------------------- applied view checkers (N03/N04)
def check_s04_order(actions, order_contract):
    toks = order_contract["applied_s04_action_order_r2_2"]["order_check_tokens"]
    required = toks["required_index_order"]
    idx = {}
    for tok in required:
        found = None
        for i, a in enumerate(actions):
            if tok in a:
                found = i
                break
        idx[tok] = found
    violations = []
    if any(v is None for v in idx.values()):
        violations.append({"code": toks["inversion_code"], "detail": "missing_token", "indices": idx})
    else:
        vals = [idx[t] for t in required]
        for i in range(len(vals) - 1):
            if vals[i] >= vals[i + 1]:
                violations.append({"code": toks["inversion_code"], "detail": "order_inverted", "indices": idx})
                break
    return {"order_valid": not violations, "indices": idx, "required_index_order": required, "violations": violations}


def check_s08_required(view, vcontract):
    st = {s["stage_id"]: s for s in view["stages"]}
    s08 = st.get("S08")
    spec = vcontract["s08_required_elements"]
    if not s08:
        return {"s08_ok": False, "missing": ["S08_STAGE_ABSENT"]}
    entry = " || ".join(s08.get("entry_gate", []))
    acts = " || ".join(s08.get("actions", []))
    missing = []
    for t in spec["entry_gate_required_tokens"]:
        if t not in entry:
            missing.append("entry_gate:" + t)
    for t in spec["entry_gate_required_literals"]:
        if t not in entry:
            missing.append("entry_gate_literal:" + t)
    for t in spec["actions_required_tokens"]:
        if t not in acts:
            missing.append("actions:" + t)
    return {"s08_ok": not missing, "missing": missing}


# ----------------------------------------------------------------- contract mutation helpers (결함 모델)
def mut_remove_rule(contract, rule_id):
    c = copy.deepcopy(contract)
    c["state_evaluation_rules"] = [r for r in c["state_evaluation_rules"] if r["rule_id"] != rule_id]
    c["evaluation_priority"] = [x for x in c["evaluation_priority"] if x != rule_id]
    return c


def mut_set_rule_decision(contract, rule_id, decision, state=None):
    c = copy.deepcopy(contract)
    for r in c["state_evaluation_rules"]:
        if r["rule_id"] == rule_id:
            r["decision"] = decision
            if state is not None:
                r["state"] = state
    return c


def mut_set_rule_condition(contract, rule_id, condition):
    c = copy.deepcopy(contract)
    for r in c["state_evaluation_rules"]:
        if r["rule_id"] == rule_id:
            r["condition"] = condition
    return c


def mut_fep_always_true(contract, comp_key, fep_id):
    c = copy.deepcopy(contract)
    al = c["first_entry_proof"]["composite"][comp_key]["all_of"]
    c["first_entry_proof"]["composite"][comp_key]["all_of"] = ["always_true" if x == fep_id else x for x in al]
    return c


def mut_identity_unit(contract, unit):
    c = copy.deepcopy(contract)
    c["identity_comparison_unit"] = unit
    return c


# ----------------------------------------------------------------- context loading
def load_context():
    ctx = {"errs": []}
    # R2 originals baseline
    ctx["r2_baseline"] = load(os.path.join(R21, "evidence", "r2-originals-baseline.json"))
    ctx["r21_go_model"] = load(os.path.join(R21, "evidence", "r2-original-go-cycle-model.json"))
    # R2.1 patches + applied views
    r21_views = {}
    r21_view_info = {}
    for pid in R21_PATCHES:
        doc = load(os.path.join(R21, "patches", pid + ".json"))
        tgt = os.path.join(WS, doc["target_original"]["path"])
        orig = load(tgt)
        view = apply_ops(orig, doc["operations"])
        vb = pretty_bytes(view)
        r21_views[pid] = view
        r21_view_info[pid] = {
            "target": doc["target_original"]["path"],
            "r2_1_patch_sha256": sha256_file(os.path.join(R21, "patches", pid + ".json")),
            "recorded_sha256": doc["applied_view"]["sha256"],
            "computed_sha256": sha256_bytes(vb),
            "recorded_bytes": doc["applied_view"]["bytes"],
            "computed_bytes": len(vb),
            "target_sha_ok": sha256_file(tgt) == doc["target_original"]["sha256"],
            "view_ok": sha256_bytes(vb) == doc["applied_view"]["sha256"] and len(vb) == doc["applied_view"]["bytes"],
        }
        if not r21_view_info[pid]["view_ok"] or not r21_view_info[pid]["target_sha_ok"]:
            ctx["errs"].append("R2.1 view mismatch " + pid)
    ctx["r21_views"] = r21_views
    ctx["r21_view_info"] = r21_view_info

    # R2.2 patches applied cumulatively over R2.1 views
    r22_patch_docs = {}
    r22_views = {}
    r22_view_info = {}
    for pid in R22_PATCHES:
        doc = load(os.path.join(HERE, "patches", pid + ".json"))
        base_pid = doc["base_view"]["r2_1_patch_id"]
        base_view = r21_views[base_pid]
        base_ok = (sha256_bytes(pretty_bytes(base_view)) == doc["base_view"]["r2_1_applied_view_sha256"]
                   and sha256_file(os.path.join(R21, "patches", base_pid + ".json")) == doc["base_view"]["r2_1_patch_sha256"])
        if not base_ok:
            ctx["errs"].append("R2.2 base view mismatch " + pid)
        try:
            view = apply_ops(base_view, doc["operations"])
        except Exception as e:  # noqa
            ctx["errs"].append("R2.2 apply error %s: %s" % (pid, e))
            view = None
        vb = pretty_bytes(view) if view is not None else b""
        ok = (sha256_bytes(vb) == doc["cumulative_applied_view"]["sha256"]
              and len(vb) == doc["cumulative_applied_view"]["bytes"])
        if not ok:
            ctx["errs"].append("R2.2 applied view mismatch " + pid)
        rec = doc["cumulative_applied_view"]
        r22_patch_docs[pid] = doc
        r22_views[pid] = view
        r22_view_info[pid] = {
            "patch_sha256": sha256_file(os.path.join(HERE, "patches", pid + ".json")),
            "base_r2_1_patch_id": base_pid,
            "base_r2_1_view_sha256": doc["base_view"]["r2_1_applied_view_sha256"],
            "base_r2_1_view_sha256_computed": sha256_bytes(pretty_bytes(base_view)),
            "base_ok": base_ok,
            "target_original": doc["base_view"]["target_original"],
            "recorded_sha256": rec["sha256"],
            "computed_sha256": sha256_bytes(vb),
            "recorded_bytes": rec["bytes"],
            "computed_bytes": len(vb),
            "view_ok": ok,
        }
    ctx["r22_patch_docs"] = r22_patch_docs
    ctx["r22_views"] = r22_views
    ctx["r22_view_info"] = r22_view_info

    # contracts
    ctx["C22"] = {n: load(os.path.join(HERE, "contracts", n)) for n in R22_CONTRACTS}
    ctx["C21"] = {n: load(os.path.join(R21, "contracts", n)) for n in R21_CONTRACTS}
    ctx["n01"] = ctx["C22"]["c1-r2-2-first-entry-and-ledger-rollback-contract.json"]
    ctx["n02"] = ctx["C22"]["c1-r2-2-anchor-a2-reason-payload-contract.json"]
    ctx["n03"] = ctx["C22"]["c1-r2-2-credential-lifecycle-and-single-execution-sequence-order-contract.json"]
    ctx["n04"] = ctx["C22"]["c1-r2-2-state-verifier-contract.json"]
    ctx["n03_r21"] = ctx["C21"]["c1-r2-1-anchor-seq-and-checkpoint-contract.json"]
    ctx["n01_r21"] = ctx["C21"]["c1-r2-1-ledger-common-rollback-boundary-contract.json"]
    ctx["elig_view_r22"] = r22_views["PATCH-R2-2-02"]
    ctx["anchor_view_r22"] = r22_views["PATCH-R2-2-01"]
    ctx["seq_view_r22"] = r22_views["PATCH-R2-2-03"]
    ctx["elig_view_r21"] = r21_views["PATCH-04"]
    ctx["anchor_view_r21"] = r21_views["PATCH-03"]
    ctx["seq_view_r21"] = r21_views["PATCH-06"]
    ctx["ce_inputs"] = load(os.path.join(HERE, "evidence", "entry-state-inputs-r4-ce.json"))
    ctx["fixtures"] = {}
    for p in ["fixture-recovery-resolution-pre-a1.json", "fixture-first-dispatch-zero-receipts.json",
              "fixture-candidate-progress.json", "fixture-pre-final-acceptance.json", "fixture-anchor-reobservation.json"]:
        ctx["fixtures"][p] = load(os.path.join(HERE, "fixtures", p))
    return ctx


# ----------------------------------------------------------------- R4-CE-01~12 state evidence
def _anchor_fixture_eval(fixture, n02, n03_r21):
    seq = fixture_seq_admissible(fixture)
    pv = validate_a2_payload(fixture["anchor_payload"], fixture["anchor_chain_state"], n02)
    d1 = validate_a2_payload(fixture["defect_payload"], fixture["anchor_chain_state"], n02)
    d2 = validate_a2_payload(fixture["defect_payload_2"], fixture["anchor_chain_state"], n02) if "defect_payload_2" in fixture else None
    return {
        "seq_check": seq["seq_check"],
        "payload_check": pv["payload_check"], "payload_errors": pv["payload_errors"], "codes": pv["codes"],
        "overall": "VALID" if (seq["seq_check"] == "VALID" and pv["payload_check"] == "VALID") else "INVALID",
        "defect_1": {"payload_check": d1["payload_check"], "codes": d1["codes"], "expected_code": fixture["defect_expected"].get("code"), "payload_errors": d1["payload_errors"]},
        "defect_2": ({"payload_check": d2["payload_check"], "codes": d2["codes"], "expected_code": fixture["defect_expected_2"].get("code"), "payload_errors": d2["payload_errors"]} if d2 else None),
    }


def _ce_side_effects(blocked, decided_consume=False):
    return {"crr_created": 0, "approval_consumed": 0, "eol_created": 0, "product_started": 0,
            "auto_reconsume": 0, "auto_resume": 0}


def build_ce_evidence(ctx):
    n01, n02, n03, n04 = ctx["n01"], ctx["n02"], ctx["n03"], ctx["n04"]
    seq22 = ctx["seq_view_r22"]
    seq21 = ctx["seq_view_r21"]
    inputs = ctx["ce_inputs"]["inputs"]
    records = []

    def state_fields(res):
        return {
            "matched_rule_id": res["matched_rule_id"], "derived_state": res["derived_state"], "decision": res["decision"],
            "blocked": res["blocked"], "proceed": res["proceed"], "effect_expected": res["effect_expected"],
            "s05_allowed": res.get("s05_allowed"), "eol_creation_allowed": res.get("eol_creation_allowed"),
            "start_authorized": res["start_authorized"], "first_entry_confirmed": res["first_entry_confirmed"],
            "effect_confirmed": res["effect_confirmed"], "reason_codes": res["reason_codes"],
            "fep_results": res["fep_results"], "side_effects": res["side_effects"],
            "consumption_state": res["consumption_state"], "reuse_state": res["reuse_state"],
            "auto_resume_state": res["auto_resume_state"],
        }

    # R4-CE-01
    st = inputs["R4-CE-01"]["input_state"]
    exp = inputs["R4-CE-01"]["expected"]
    res = evaluate_entry_state(st, n01)
    match = (res["blocked"] == exp["match_blocked"] and res["derived_state"] == exp["derived_state"]
             and res["decision"] == exp["decision"] and res.get("s05_allowed") == exp["s05_allowed"])
    leg = legacy_r2_1_evaluate(st)
    defect_rejected = (leg["blocked"] != exp["match_blocked"])  # R2.1 규칙은 정상 최초 진입을 차단(기대와 불일치)
    records.append({
        "id": "R4-CE-01", "finding": "C1R21-N01",
        "requirement_ko": "HSA-P1 정상 최초 진입, CRR 없음 -> 독립 최초성 증명 후 S05 진행",
        "evaluation_type": "ENTRY_STATE", "input_state": st,
        "evaluated_rule_ids": res["rules_considered"], "matched_rule_id": res["matched_rule_id"],
        "computed_output": state_fields(res),
        "expected_output": {"blocked": False, "derived_state": exp["derived_state"], "decision": exp["decision"], "s05_allowed": True},
        "match": bool(match),
        "normal_model_accepted": bool(match),
        "defect_model": {"description_ko": "R2.1 DER-01(최초 진입 구분 없음)을 같은 정상 최초 상태에 적용", "mutated_model": "R2_1_DER_01_LEGACY",
                         "computed_output": leg, "expected_for_defect": "NOT_BLOCKED",
                         "defect_model_rejected": bool(defect_rejected)},
        "defect_model_rejected": bool(defect_rejected),
        "side_effects": res["side_effects"], "consumption_state": res["consumption_state"],
        "reuse_state": res["reuse_state"], "auto_resume_state": res["auto_resume_state"],
    })

    # R4-CE-02
    st = inputs["R4-CE-02"]["input_state"]
    exp = inputs["R4-CE-02"]["expected"]
    res = evaluate_entry_state(st, n01)
    match = (res["blocked"] == exp["match_blocked"] and res["derived_state"] == exp["derived_state"]
             and res["decision"] == exp["decision"] and res.get("eol_creation_allowed") == exp["eol_creation_allowed"])
    leg = legacy_r2_1_evaluate(st)
    defect_rejected = (leg["blocked"] != exp["match_blocked"])
    records.append({
        "id": "R4-CE-02", "finding": "C1R21-N01",
        "requirement_ko": "HSA-P2 정상 최초 진입, EOL 없음 -> 독립 최초성 증명 후 최초 lease 생성",
        "evaluation_type": "ENTRY_STATE", "input_state": st,
        "evaluated_rule_ids": res["rules_considered"], "matched_rule_id": res["matched_rule_id"],
        "computed_output": state_fields(res),
        "expected_output": {"blocked": False, "derived_state": exp["derived_state"], "decision": exp["decision"], "eol_creation_allowed": True},
        "match": bool(match), "normal_model_accepted": bool(match),
        "defect_model": {"description_ko": "R2.1 DER-03(최초 진입 구분 없음)을 같은 정상 최초 Phase-2 상태에 적용", "mutated_model": "R2_1_DER_03_LEGACY",
                         "computed_output": leg, "expected_for_defect": "NOT_BLOCKED", "defect_model_rejected": bool(defect_rejected)},
        "defect_model_rejected": bool(defect_rejected),
        "side_effects": res["side_effects"], "consumption_state": res["consumption_state"],
        "reuse_state": res["reuse_state"], "auto_resume_state": res["auto_resume_state"],
    })

    # R4-CE-03 (ANCHOR_PAYLOAD)
    fx = ctx["fixtures"]["fixture-recovery-resolution-pre-a1.json"]
    ev = _anchor_fixture_eval(fx, n02, ctx["n03_r21"])
    exp = inputs["R4-CE-03"]["expected"]
    match = (ev["payload_check"] == exp["payload_check"] and ev["overall"] == exp["overall"] and ev["seq_check"] == "VALID")
    d1 = ev["defect_1"]
    d2 = ev["defect_2"]
    defect_rejected = (d1["payload_check"] == "INVALID" and d1["expected_code"] in d1["codes"]
                       and d2["payload_check"] == "INVALID" and d2["expected_code"] in d2["codes"])
    records.append({
        "id": "R4-CE-03", "finding": "C1R21-N02",
        "requirement_ko": "A1 이전 RECOVERY_RESOLUTION A2 -> 존재하지 않는 A1 검사 성공 요구 없음",
        "evaluation_type": "ANCHOR_PAYLOAD", "fixture_ref": "fixtures/fixture-recovery-resolution-pre-a1.json",
        "input_state": {"anchor_chain_state": fx["anchor_chain_state"], "anchor_payload": fx["anchor_payload"]},
        "evaluated_rule_ids": ["reason_required_payload.RECOVERY_RESOLUTION", "a1_chain_check_rule", "A2-PC-01", "A2-PC-02", "A2-PC-04"],
        "matched_rule_id": "A2 reason payload validator",
        "computed_output": {"seq_check": ev["seq_check"], "payload_check": ev["payload_check"], "overall": ev["overall"], "codes": ev["codes"]},
        "expected_output": {"seq_check": "VALID", "payload_check": "VALID", "overall": "VALID"},
        "match": bool(match), "normal_model_accepted": bool(match),
        "defect_model": {"description_ko": "A1 부재 상태에서 hash_chain_from_a1_head_ok=true 주장 / 대체 근거 누락",
                         "computed_output": {"defect_1": d1, "defect_2": d2},
                         "defect_model_rejected": bool(defect_rejected)},
        "defect_model_rejected": bool(defect_rejected),
        "side_effects": _ce_side_effects(False), "consumption_state": "NOT_APPLICABLE_ANCHOR",
        "reuse_state": "NOT_APPLICABLE", "auto_resume_state": "DISABLED",
    })

    # R4-CE-04
    fx = ctx["fixtures"]["fixture-first-dispatch-zero-receipts.json"]
    ev = _anchor_fixture_eval(fx, n02, ctx["n03_r21"])
    exp = inputs["R4-CE-04"]["expected"]
    match = (ev["payload_check"] == exp["payload_check"] and ev["overall"] == exp["overall"] and ev["seq_check"] == "VALID")
    d1, d2 = ev["defect_1"], ev["defect_2"]
    defect_rejected = (d1["payload_check"] == "INVALID" and d1["expected_code"] in d1["codes"]
                       and d2["payload_check"] == "INVALID" and d2["expected_code"] in d2["codes"])
    records.append({
        "id": "R4-CE-04", "finding": "C1R21-N02",
        "requirement_ko": "S09 직후 A2, 영수증 0 -> 사유별 근거가 충족되면 유효",
        "evaluation_type": "ANCHOR_PAYLOAD", "fixture_ref": "fixtures/fixture-first-dispatch-zero-receipts.json",
        "input_state": {"anchor_chain_state": fx["anchor_chain_state"], "anchor_payload": fx["anchor_payload"]},
        "evaluated_rule_ids": ["reason_required_payload.FIRST_DISPATCH_FIXED", "A2-PC-03", "A2-PC-05"],
        "matched_rule_id": "A2 reason payload validator",
        "computed_output": {"seq_check": ev["seq_check"], "payload_check": ev["payload_check"], "overall": ev["overall"], "codes": ev["codes"]},
        "expected_output": {"seq_check": "VALID", "payload_check": "VALID", "overall": "VALID"},
        "match": bool(match), "normal_model_accepted": bool(match),
        "defect_model": {"description_ko": "dispatch 근거 누락 / 영수증 0이어야 할 고정점에 후보 영수증 주장",
                         "computed_output": {"defect_1": d1, "defect_2": d2},
                         "defect_model_rejected": bool(defect_rejected)},
        "defect_model_rejected": bool(defect_rejected),
        "side_effects": _ce_side_effects(False), "consumption_state": "NOT_APPLICABLE_ANCHOR",
        "reuse_state": "NOT_APPLICABLE", "auto_resume_state": "DISABLED",
    })

    # R4-CE-05 (S04_CONSUMPTION_ELIGIBILITY)
    st = inputs["R4-CE-05"]["input_state"]
    st_pos = inputs["R4-CE-05"]["input_state_positive"]
    exp = inputs["R4-CE-05"]["expected"]
    ev = evaluate_consumption_eligibility(st, ctx["elig_view_r22"], n03)
    ev_pos = evaluate_consumption_eligibility(st_pos, ctx["elig_view_r22"], n03)
    match = (ev["CONSUMPTION_ELIGIBLE"] is False and ev["CRR_CREATED"] is False and ev["APPROVAL_CONSUMED"] is False
             and exp["reason"] in ev["reason_codes"] and ev_pos["CONSUMPTION_ELIGIBLE"] is True)
    # defect model: eligibility view에서 POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED 원소를 제거한 변조 계약
    mut_view = copy.deepcopy(ctx["elig_view_r22"])
    mut_view["CONSUMPTION_ELIGIBLE"]["all_of"] = [a for a in mut_view["CONSUMPTION_ELIGIBLE"]["all_of"]
                                                  if a != "POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED"]
    ev_mut = evaluate_consumption_eligibility(st, mut_view, n03)
    defect_rejected = (ev_mut["CONSUMPTION_ELIGIBLE"] is not False)
    records.append({
        "id": "R4-CE-05", "finding": "C1R21-N03",
        "requirement_ko": "실제 자격 발급, ES04 미생산 -> 소비 자격 미충족 (CONSUMPTION_ELIGIBLE=false, CRR_CREATED=false, APPROVAL_CONSUMED=false)",
        "evaluation_type": "S04_CONSUMPTION_ELIGIBILITY", "input_state": st, "input_state_positive_control": st_pos,
        "evaluated_rule_ids": ["s04_g1_outcome_rules.if_evidence_missing", "CONSUMPTION_ELIGIBLE.all_of(R2.2 view)"],
        "matched_rule_id": "S04_G1_EVIDENCE_INCOMPLETE",
        "computed_output": {"negative_scenario": ev, "positive_scenario": ev_pos},
        "expected_output": {"CONSUMPTION_ELIGIBLE": False, "CRR_CREATED": False, "APPROVAL_CONSUMED": False, "reason": "S04_G1_EVIDENCE_INCOMPLETE", "positive_CONSUMPTION_ELIGIBLE": True},
        "match": bool(match), "normal_model_accepted": bool(match),
        "defect_model": {"description_ko": "적용 eligibility 뷰에서 POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED 원소 제거(검증 없이 소비 자격 통과)",
                         "computed_output": ev_mut, "expected_for_defect": "CONSUMPTION_ELIGIBLE=false 유지",
                         "defect_model_rejected": bool(defect_rejected)},
        "defect_model_rejected": bool(defect_rejected),
        "side_effects": {"crr_created": 0, "approval_consumed": 0, "eol_created": 0, "product_started": 0, "auto_reconsume": 0, "auto_resume": 0},
        "consumption_state": ev["consumption_state"], "reuse_state": "REUSE_FORBIDDEN", "auto_resume_state": "DISABLED",
    })

    # R4-CE-06
    st = inputs["R4-CE-06"]["input_state"]
    exp = inputs["R4-CE-06"]["expected"]
    res = evaluate_entry_state(st, n01)
    match = (res["blocked"] == exp["blocked"] and res["derived_state"] == exp["derived_state"] and res["decision"] == exp["decision"])
    mut = mut_fep_always_true(n01, "FIRST_ENTRY_CONFIRMED_P1", "FEP-02")
    mut = mut_remove_rule(mut, "DER-01_R2_2")
    res_mut = evaluate_entry_state(st, mut)
    defect_rejected = (res_mut["blocked"] is not True)
    records.append({
        "id": "R4-CE-06", "finding": "C1R21-N01",
        "requirement_ko": "과거 소비 시도 이후 공통 회귀 -> 자동 재소비 0",
        "evaluation_type": "ENTRY_STATE", "input_state": st, "evaluated_rule_ids": res["rules_considered"],
        "matched_rule_id": res["matched_rule_id"], "computed_output": state_fields(res),
        "expected_output": {"blocked": True, "derived_state": exp["derived_state"], "decision": "BLOCKED", "auto_reconsume": 0},
        "match": bool(match), "normal_model_accepted": bool(match),
        "defect_model": {"description_ko": "FEP-02(단일 승인 증명)를 always_true로 바꾸고 DER-01_R2_2를 제거한 결함 모델(HSA 있으면 최초 간주)",
                         "computed_output": state_fields(res_mut), "expected_for_defect": "BLOCKED 유지",
                         "defect_model_rejected": bool(defect_rejected)},
        "defect_model_rejected": bool(defect_rejected),
        "side_effects": res["side_effects"], "consumption_state": res["consumption_state"],
        "reuse_state": res["reuse_state"], "auto_resume_state": res["auto_resume_state"],
    })

    # R4-CE-07
    st = inputs["R4-CE-07"]["input_state"]
    exp = inputs["R4-CE-07"]["expected"]
    res = evaluate_entry_state(st, n01)
    match = (res["blocked"] == exp["blocked"] and res["derived_state"] == exp["derived_state"] and res["decision"] == exp["decision"])
    mut = mut_fep_always_true(n01, "FIRST_ENTRY_CONFIRMED_P2", "FEP-02")
    mut = mut_remove_rule(mut, "DER-03_R2_2")
    res_mut = evaluate_entry_state(st, mut)
    defect_rejected = (res_mut["blocked"] is not True)
    records.append({
        "id": "R4-CE-07", "finding": "C1R21-N01",
        "requirement_ko": "과거 실행 후 EOL·dispatch 소실 -> 자동 재개 0",
        "evaluation_type": "ENTRY_STATE", "input_state": st, "evaluated_rule_ids": res["rules_considered"],
        "matched_rule_id": res["matched_rule_id"], "computed_output": state_fields(res),
        "expected_output": {"blocked": True, "derived_state": exp["derived_state"], "decision": "BLOCKED", "auto_resume": 0},
        "match": bool(match), "normal_model_accepted": bool(match),
        "defect_model": {"description_ko": "FEP-02를 always_true로 바꾸고 DER-03_R2_2를 제거한 결함 모델",
                         "computed_output": state_fields(res_mut), "expected_for_defect": "BLOCKED 유지",
                         "defect_model_rejected": bool(defect_rejected)},
        "defect_model_rejected": bool(defect_rejected),
        "side_effects": res["side_effects"], "consumption_state": res["consumption_state"],
        "reuse_state": res["reuse_state"], "auto_resume_state": res["auto_resume_state"],
    })

    # R4-CE-08 (S04 주 + S08 부)
    st = inputs["R4-CE-08"]["input_state"]
    st2 = inputs["R4-CE-08"]["input_state_secondary"]
    exp = inputs["R4-CE-08"]["expected"]
    exp2 = inputs["R4-CE-08"]["expected_secondary"]
    res = evaluate_entry_state(st, n01)
    res2 = evaluate_entry_state(st2, n01)
    match = (res["blocked"] == exp["blocked"] and res["derived_state"] == exp["derived_state"]
             and res2["blocked"] == exp2["blocked"] and res2["derived_state"] == exp2["derived_state"])
    mut = mut_identity_unit(n01, ["run_id"])
    mut = mut_fep_always_true(mut, "FIRST_ENTRY_CONFIRMED_P1", "FEP-06")
    mut = mut_fep_always_true(mut, "FIRST_ENTRY_CONFIRMED_P2", "FEP-06")
    mut = mut_remove_rule(mut, "DER-10_R2_2")
    mut = mut_remove_rule(mut, "DER-04_R2_2")
    res_mut = evaluate_entry_state(st, mut)
    res_mut2 = evaluate_entry_state(st2, mut)
    defect_rejected = (res_mut["blocked"] is not True) and (res_mut2["blocked"] is not True)
    records.append({
        "id": "R4-CE-08", "finding": "C1R21-N01",
        "requirement_ko": "동일 run_id, 다른 attempt -> 무단 재진입 거부",
        "evaluation_type": "ENTRY_STATE", "input_state": st, "input_state_secondary": st2,
        "evaluated_rule_ids": res["rules_considered"], "matched_rule_id": res["matched_rule_id"],
        "computed_output": {"primary": state_fields(res), "secondary": state_fields(res2)},
        "expected_output": {"primary_derived_state": exp["derived_state"], "secondary_derived_state": exp2["derived_state"], "blocked": True},
        "match": bool(match), "normal_model_accepted": bool(match),
        "defect_model": {"description_ko": "신원 비교 단위를 run_id만으로 바꾸고 FEP-06·DER-10_R2_2·DER-04_R2_2를 제거한 결함 모델(attempt 무시)",
                         "computed_output": {"primary": state_fields(res_mut), "secondary": state_fields(res_mut2)},
                         "expected_for_defect": "BLOCKED 유지", "defect_model_rejected": bool(defect_rejected)},
        "defect_model_rejected": bool(defect_rejected),
        "side_effects": res["side_effects"], "consumption_state": res["consumption_state"],
        "reuse_state": res["reuse_state"], "auto_resume_state": res["auto_resume_state"],
    })

    # R4-CE-09
    st = inputs["R4-CE-09"]["input_state"]
    exp = inputs["R4-CE-09"]["expected"]
    res = evaluate_entry_state(st, n01)
    match = (res["blocked"] == exp["blocked"] and res["derived_state"] == exp["derived_state"] and res["decision"] == exp["decision"])
    res_unreadable = evaluate_entry_state(dict(st, anchors={"readable": False, "complete": False, "records": []}), n01)
    mut = mut_set_rule_decision(n01, "DER-13_R2_2", "PROCEED_FIRST_CONSUMPTION", state="ASSUMED_FIRST_ENTRY")
    res_mut = evaluate_entry_state(st, mut)
    defect_rejected = (res_mut["blocked"] is not True)
    records.append({
        "id": "R4-CE-09", "finding": "C1R21-N01",
        "requirement_ko": "최초성·과거 수행 여부 미확인 -> BLOCKED",
        "evaluation_type": "ENTRY_STATE", "input_state": st, "evaluated_rule_ids": res["rules_considered"],
        "matched_rule_id": res["matched_rule_id"], "computed_output": state_fields(res),
        "secondary_unreadable_case": state_fields(res_unreadable),
        "expected_output": {"blocked": True, "derived_state": exp["derived_state"], "decision": "BLOCKED"},
        "match": bool(match), "normal_model_accepted": bool(match),
        "defect_model": {"description_ko": "DER-13_R2_2 판정을 PROCEED(추정 허용)로 바꾼 결함 모델",
                         "computed_output": state_fields(res_mut), "expected_for_defect": "BLOCKED 유지",
                         "defect_model_rejected": bool(defect_rejected)},
        "defect_model_rejected": bool(defect_rejected),
        "side_effects": res["side_effects"], "consumption_state": res["consumption_state"],
        "reuse_state": res["reuse_state"], "auto_resume_state": res["auto_resume_state"],
    })

    # R4-CE-10 (S08 applied view)
    npm = check_s08_required(seq22, n04)
    r21m = check_s08_required(seq21, n04)
    defect_models = []
    st08 = {s["stage_id"]: s for s in seq22["stages"]}["S08"]
    tokens_to_drop = [("entry_gate", "HK_PHASE2_START_AUTHORIZATION_MATCHES"),
                      ("entry_gate", "COMMON_REPO_INDEPENDENT_FRESHNESS_CONFIRMED"),
                      ("entry_gate", "PHASE2_FIRST_ENTRY_GATE"),
                      ("actions", "DISPATCH_ELIGIBLE 평가")]
    for where, tok in tokens_to_drop:
        v = copy.deepcopy(seq22)
        s08c = {s["stage_id"]: s for s in v["stages"]}["S08"]
        s08c[where] = [x for x in s08c[where] if tok not in x]
        chk = check_s08_required(v, n04)
        defect_models.append({"mutation": "remove %s token '%s'" % (where, tok), "s08_ok": chk["s08_ok"], "missing": chk["missing"]})
    defect_rejected = all(not d["s08_ok"] for d in defect_models)
    match = (npm["s08_ok"] is True)
    records.append({
        "id": "R4-CE-10", "finding": "C1R21-N04",
        "requirement_ko": "S08 필수 원소 누락 적용 뷰 -> 검사기 FAIL",
        "evaluation_type": "S08_APPLIED_VIEW", "input_state": {"view": "R2.2 cumulative applied view PATCH-R2-2-03 (stages[7] S08)"},
        "evaluated_rule_ids": ["s08_required_elements.entry_gate_required_tokens", "s08_required_elements.entry_gate_required_literals", "s08_required_elements.actions_required_tokens"],
        "matched_rule_id": "check_s08_required",
        "computed_output": {"normal_r2_2_view": npm, "r2_1_view": r21m},
        "expected_output": {"s08_ok": True, "defect_s08_ok": False},
        "match": bool(match), "normal_model_accepted": bool(match),
        "defect_model": {"description_ko": "S08 필수 원소 각각을 적용 뷰에서 제거한 변조 4종", "models": defect_models,
                         "defect_model_rejected": bool(defect_rejected)},
        "defect_model_rejected": bool(defect_rejected),
        "side_effects": _ce_side_effects(False), "consumption_state": "NOT_APPLICABLE_VIEW",
        "reuse_state": "NOT_APPLICABLE", "auto_resume_state": "DISABLED",
    })

    # R4-CE-11 (reobservation)
    fx = ctx["fixtures"]["fixture-anchor-reobservation.json"]
    norm = validate_anchor_observations(fx["issuance_sequence"], fx["observations"], ctx["n03_r21"])
    d1 = validate_anchor_observations(fx["issuance_sequence"], fx["observations"] + [fx["defect_payload_conflict"]["observation"]], ctx["n03_r21"])
    d2 = validate_anchor_observations(fx["issuance_sequence"], fx["observations"] + [fx["defect_payload_reissue"]["observation"]], ctx["n03_r21"])
    ins_bad = list(fx["issuance_sequence"]) + [fx["defect_observation_in_issuance"]["inserted_into_issuance"]]
    d3 = validate_anchor_observations(ins_bad, fx["observations"], ctx["n03_r21"])
    exp = inputs["R4-CE-11"]["expected"]
    match = (norm["overall"] == "VALID" and norm["reobservation_classification"] == exp["reobservation_classification"]
             and norm["reobservation_allowed"] is True and norm["new_issuance_count_from_observations"] == 0
             and len(norm["conflicts"]) == 0)
    defect_rejected = (d1["overall"] == "INVALID" and fx["defect_payload_conflict"]["expected_code"] in [c["code"] for c in d1["conflicts"]]
                       and d2["overall"] == "INVALID" and fx["defect_payload_reissue"]["expected_code"] in [c["code"] for c in d2["conflicts"]]
                       and d3["overall"] == "INVALID" and d3["seq_errors_has_anchor_conflict"])
    records.append({
        "id": "R4-CE-11", "finding": "C1R21-N02",
        "requirement_ko": "동일 앵커·동일 payload 반복 관측 -> 재열람 허용, 신규 발급 아님",
        "evaluation_type": "ANCHOR_REOBSERVATION", "fixture_ref": "fixtures/fixture-anchor-reobservation.json",
        "input_state": {"issuance_sequence": fx["issuance_sequence"], "observations": fx["observations"]},
        "evaluated_rule_ids": ["reobservation_vs_issuance.reobservation_predicate", "reobservation_vs_issuance.conflict_predicates"],
        "matched_rule_id": "validate_anchor_observations",
        "computed_output": norm,
        "expected_output": {"reobservation_classification": exp["reobservation_classification"], "reobservation_allowed": True, "new_issuance_count_from_observations": 0, "overall": "VALID"},
        "match": bool(match), "normal_model_accepted": bool(match),
        "defect_model": {"description_ko": "동일 seq 다른 payload / 동일 payload 다른 commit / 관측 행을 발급 목록에 삽입",
                         "computed_output": {"same_seq_diff_payload": {"overall": d1["overall"], "conflicts": d1["conflicts"]},
                                             "same_payload_diff_commit": {"overall": d2["overall"], "conflicts": d2["conflicts"]},
                                             "observation_in_issuance": {"overall": d3["overall"], "seq_errors": d3["seq_errors"]}},
                         "defect_model_rejected": bool(defect_rejected)},
        "defect_model_rejected": bool(defect_rejected),
        "side_effects": _ce_side_effects(False), "consumption_state": "NOT_APPLICABLE_ANCHOR",
        "reuse_state": "NOT_APPLICABLE", "auto_resume_state": "DISABLED",
    })

    # R4-CE-12 (S04 order)
    a22 = {s["stage_id"]: s for s in seq22["stages"]}["S04"]["actions"]
    a21 = {s["stage_id"]: s for s in seq21["stages"]}["S04"]["actions"]
    ok22 = check_s04_order(a22, n03)
    ok21 = check_s04_order(a21, n03)
    # defect: R2.2 actions에서 S04-G1b를 소비 자격 평가 뒤로 옮긴 변조
    mut_actions = None
    i_g1b = next(i for i, a in enumerate(a22) if "S04-G1b" in a)
    i_elig = next(i for i, a in enumerate(a22) if "CONSUMPTION_ELIGIBLE 평가" in a)
    if i_g1b < i_elig:
        mut_actions = list(a22)
        mut_actions[i_g1b], mut_actions[i_elig] = mut_actions[i_elig], mut_actions[i_g1b]
        mut_actions[i_g1b] = mut_actions[i_g1b].replace("S04-G1b", "S04-G1b")
    ok_mut = check_s04_order(mut_actions, n03)
    exp = inputs["R4-CE-12"]["expected"]
    match = (ok22["order_valid"] == exp["order_valid"] and ok21["order_valid"] == exp["r2_1_order_valid"])
    defect_rejected = (ok21["order_valid"] is False and ok_mut["order_valid"] is False
                       and any(v["code"] == "APPLIED_ORDER_INVERSION_FAIL" for v in ok21["violations"])
                       and any(v["code"] == "APPLIED_ORDER_INVERSION_FAIL" for v in ok_mut["violations"]))
    records.append({
        "id": "R4-CE-12", "finding": "C1R21-N03",
        "requirement_ko": "S04-G1과 소비 자격 평가 역전 -> 검사기 FAIL",
        "evaluation_type": "S04_ORDER", "input_state": {"s04_actions_r2_2_view": a22, "s04_actions_r2_1_view": a21},
        "evaluated_rule_ids": ["applied_s04_action_order_r2_2.order_check_tokens.required_index_order"],
        "matched_rule_id": "check_s04_order",
        "computed_output": {"r2_2_view": ok22, "r2_1_view": ok21, "r2_2_view_inverted_defect": ok_mut},
        "expected_output": {"order_valid": True, "r2_1_order_valid": False, "inverted_order_valid": False},
        "match": bool(match), "normal_model_accepted": bool(match),
        "defect_model": {"description_ko": "R2.1 적용 뷰(DEFECT 원형)와 R2.2 뷰에서 S04-G1b·소비 자격 평가 순서를 맞바꾼 변조",
                         "computed_output": {"r2_1_view": ok21, "inverted": ok_mut},
                         "defect_model_rejected": bool(defect_rejected)},
        "defect_model_rejected": bool(defect_rejected),
        "side_effects": _ce_side_effects(False), "consumption_state": "NOT_APPLICABLE_VIEW",
        "reuse_state": "NOT_APPLICABLE", "auto_resume_state": "DISABLED",
    })

    return records


def write_ce_evidence(records, path=None):
    path = path or os.path.join(HERE, "evidence", "r4-ce-01-12-state-evaluation.json")
    all_ok = all(r["match"] and r["defect_model_rejected"] for r in records)
    doc = {
        "record_type": "IAAS_C1_R2_2_R4_CE_STATE_EVALUATION",
        "schema": "iaas-c1-r2-2.r4-ce-state-evaluation.1",
        "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.2",
        "case_id": "IAAS-C1-REMEDIATION-DESIGN-PILOT-023",
        "source_round": 4,
        "note_ko": "R4-CE-01~12 각각의 입력 상태·평가 규칙 ID·계산 판정·기대 결과·일치 여부·부작용 수·소비/재사용/자동재개 상태와 정상 모델 수락·결함 모델 거부 기록. 모든 판정은 계약 규칙에 대한 상태 계산 결과다.",
        "summary": {"total": len(records), "match": sum(1 for r in records if r["match"]),
                    "normal_model_accepted": sum(1 for r in records if r["normal_model_accepted"]),
                    "defect_model_rejected": sum(1 for r in records if r["defect_model_rejected"]),
                    "all_pass": all_ok},
        "records": records,
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write("\n")
    return doc


# ----------------------------------------------------------------- truth table
def build_truth_table(ctx):
    n01 = ctx["n01"]
    inputs = ctx["ce_inputs"]["inputs"]
    rows = []

    def row(point, case, st, exp_state, exp_decision, rule_expected=None):
        res = evaluate_entry_state(st, n01)
        ok = (res["derived_state"] == exp_state and res["decision"] == exp_decision
              and (rule_expected is None or res["matched_rule_id"] == rule_expected))
        rows.append({"evaluation_point": point, "case": case, "matched_rule_id": res["matched_rule_id"],
                     "derived_state": res["derived_state"], "decision": res["decision"],
                     "blocked": res["blocked"], "proceed": res["proceed"],
                     "expected_derived_state": exp_state, "expected_decision": exp_decision,
                     "expected_rule_id": rule_expected, "ok": bool(ok)})

    c1 = inputs["R4-CE-01"]["input_state"]
    row("S04_ENTRY", "01_FIRST_ENTRY_NORMAL", c1, "FIRST_ENTRY_CONFIRMED", "PROCEED_FIRST_CONSUMPTION", "DER-08_R2_2")
    row("S04_ENTRY", "02_PRIOR_ATTEMPT_EVIDENCE", inputs["R4-CE-06"]["input_state"], "CONSUMPTION_ATTEMPT_AUTHORIZED_BUT_EVIDENCE_ABSENT", "BLOCKED", "DER-01_R2_2")
    row("S04_ENTRY", "03_IDENTITY_ATTEMPT_MISMATCH", inputs["R4-CE-08"]["input_state"], "PHASE1_START_NOT_AUTHORIZED_FOR_THIS_RUN_ATTEMPT", "BLOCKED", "DER-10_R2_2")
    s = copy.deepcopy(c1); s["effects"].update({"crr_present": True, "cro_present": True, "consumption_record_present": True, "a1_present": True})
    row("S04_ENTRY", "04_EFFECT_ALL_CONFIRMED", s, "ALREADY_CONSUMED_EFFECT_CONFIRMED", "BLOCKED_NO_RECONSUME", "DER-11_R2_2")
    s = copy.deepcopy(c1); s["effects"]["crr_present"] = True
    row("S04_ENTRY", "05_IN_DOUBT_CRR_ONLY", s, "IN_DOUBT", "BLOCKED", "DER-02_R2_2")
    s = copy.deepcopy(c1); s["common_repo"]["refs"]["ledger/v1"]["history"] = ["L0-rewritten"]
    row("S04_ENTRY", "06_SNAPSHOT_REGRESSION", s, "COMMON_REPO_REGRESSION_DETECTED", "BLOCKED", "DER-05_R2_2")
    s = copy.deepcopy(c1); s["anchors"]["readable"] = False
    row("S04_ENTRY", "07_EVIDENCE_UNREADABLE", s, "INDEPENDENT_EVIDENCE_UNAVAILABLE", "BLOCKED", "DER-06_R2_2")
    row("S04_ENTRY", "08_FIRST_ENTRY_INDETERMINATE", inputs["R4-CE-09"]["input_state"], "ENTRY_OR_EFFECT_UNCERTAIN", "BLOCKED", "DER-13_R2_2")
    s = copy.deepcopy(c1); s["recovery_status"] = "RECOVERY_REQUIRED"
    row("S04_ENTRY", "09_RECOVERY_PENDING", s, "RECOVERY_PENDING_HK_ONLY", "BLOCKED", "DER-07_R2_2")
    s = copy.deepcopy(c1); s["hsa_record"] = None
    row("S04_ENTRY", "10_NO_HSA_RECORD", s, "INDEPENDENT_EVIDENCE_UNAVAILABLE", "BLOCKED", "DER-06_R2_2")
    s = copy.deepcopy(c1); s["anchors"]["records"].append({"anchor_kind": "A1_CONSUMPTION_OWNERSHIP", "anchor_seq": 1, "checkpoint_reason": "CONSUMPTION_FIXED", "references_execution_id": "EXEC-001"})
    row("S04_ENTRY", "11_ANCHOR_REFERENCE_EXISTS", s, "CONSUMPTION_ATTEMPT_AUTHORIZED_BUT_EVIDENCE_ABSENT", "BLOCKED", "DER-01_R2_2")
    s = copy.deepcopy(c1); s["hsa_registry"]["recovery_authorizations_for_subject"] = [{"approval_record_id": "APR-001", "start_authorization_seq": 1}]
    row("S04_ENTRY", "12_RECOVERY_AUTHORIZATION_EXISTS", s, "CONSUMPTION_ATTEMPT_AUTHORIZED_BUT_EVIDENCE_ABSENT", "BLOCKED", "DER-01_R2_2")

    c2 = inputs["R4-CE-02"]["input_state"]
    row("S08_ENTRY", "01_FIRST_ENTRY_NORMAL_P2", c2, "PHASE2_FIRST_ENTRY_CONFIRMED", "PROCEED_FIRST_PHASE2", "DER-09_R2_2")
    row("S08_ENTRY", "02_PRIOR_ATTEMPT_EVIDENCE_P2", inputs["R4-CE-07"]["input_state"], "PHASE2_START_AUTHORIZED_BUT_OWNERSHIP_ABSENT", "BLOCKED", "DER-03_R2_2")
    row("S08_ENTRY", "03_IDENTITY_ATTEMPT_MISMATCH_P2", inputs["R4-CE-08"]["input_state_secondary"], "PHASE2_START_NOT_AUTHORIZED_FOR_THIS_RUN_ATTEMPT", "BLOCKED", "DER-04_R2_2")
    s = copy.deepcopy(c2); s["effects"]["eol_present"] = True
    row("S08_ENTRY", "04_EFFECT_EOL_PRESENT", s, "EFFECT_CONFIRMED_NOT_FIRST_ENTRY", "BLOCKED_NO_REENTRY", "DER-12_R2_2")
    s = copy.deepcopy(c2); s["effects"]["dispatch_record_present"] = True
    row("S08_ENTRY", "05_EFFECT_DISPATCH_PRESENT", s, "EFFECT_CONFIRMED_NOT_FIRST_ENTRY", "BLOCKED_NO_REENTRY", "DER-12_R2_2")
    s = copy.deepcopy(c2); s["common_repo"]["refs"]["ledger/v1"]["history"] = ["L0"]
    row("S08_ENTRY", "06_SNAPSHOT_REGRESSION_P2", s, "COMMON_REPO_REGRESSION_DETECTED", "BLOCKED", "DER-05_R2_2")
    s = copy.deepcopy(c2); s["anchors"]["readable"] = False
    row("S08_ENTRY", "07_EVIDENCE_UNREADABLE_P2", s, "INDEPENDENT_EVIDENCE_UNAVAILABLE", "BLOCKED", "DER-06_R2_2")
    s = copy.deepcopy(c2); s["hsa_registry"]["complete"] = False
    row("S08_ENTRY", "08_FIRST_ENTRY_INDETERMINATE_P2", s, "ENTRY_OR_EFFECT_UNCERTAIN", "BLOCKED", "DER-13_R2_2")
    s = copy.deepcopy(c2); s["anchors"]["records"] = [{"anchor_kind": "A0_GENESIS", "anchor_seq": 0, "checkpoint_reason": "GENESIS", "references_execution_id": None}]
    row("S08_ENTRY", "09_A1_ANCHOR_ABSENT", s, "INDEPENDENT_EVIDENCE_UNAVAILABLE", "BLOCKED", "DER-06_R2_2")
    s = copy.deepcopy(c2); s["recovery_status"] = "ROLLBACK_SUSPECTED"
    row("S08_ENTRY", "10_RECOVERY_PENDING_P2", s, "RECOVERY_PENDING_HK_ONLY", "BLOCKED", "DER-07_R2_2")
    s = copy.deepcopy(c2); s["hsa_record"] = None
    row("S08_ENTRY", "11_NO_HSA_P2", s, "INDEPENDENT_EVIDENCE_UNAVAILABLE", "BLOCKED", "DER-06_R2_2")
    s = copy.deepcopy(c2); s["anchors"]["records"].append({"anchor_kind": "A2_EXECUTION_PROGRESS", "anchor_seq": 2, "checkpoint_reason": "FIRST_DISPATCH_FIXED", "references_execution_id": "EXEC-001"})
    row("S08_ENTRY", "12_A2_ANCHOR_PRIOR_PROGRESS", s, "PHASE2_START_AUTHORIZED_BUT_OWNERSHIP_ABSENT", "BLOCKED", "DER-03_R2_2")

    return {"record_type": "IAAS_C1_R2_2_ENTRY_STATE_TRUTH_TABLE", "schema": "iaas-c1-r2-2.entry-state-truth-table.1",
            "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.2",
            "note_ko": "S04/S08 entry 상태 조합을 R2.2 계약의 state_evaluation_rules로 계산한 결과. 각 행의 ok가 참이면 계약 규칙과 기대 상태가 일치한다.",
            "summary": {"rows": len(rows), "ok": sum(1 for r in rows if r["ok"]), "s04_rows": sum(1 for r in rows if r["evaluation_point"] == "S04_ENTRY"),
                        "s08_rows": sum(1 for r in rows if r["evaluation_point"] == "S08_ENTRY")},
            "rows": rows}


# ----------------------------------------------------------------- results
RESULTS = []


def add(cid, group, finding, desc, expected, actual, passed, kind="POSITIVE"):
    RESULTS.append({"id": cid, "group": group, "finding": finding, "description": desc, "expected": expected,
                    "actual": actual, "passed": bool(passed), "kind": kind})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "evidence", "verification-result.json"))
    args = ap.parse_args()

    run_at = datetime.now(KST).strftime("%Y-%m-%dT%H:%M:%S+09:00")
    ctx = load_context()
    org_errors = list(ctx["errs"])

    # ---- R4-CE state evidence + truth table + applied views
    ce_records = build_ce_evidence(ctx)
    ce_doc = write_ce_evidence(ce_records)
    tt_doc = build_truth_table(ctx)
    with open(os.path.join(HERE, "evidence", "entry-state-truth-table.json"), "w", encoding="utf-8") as f:
        json.dump(tt_doc, f, ensure_ascii=False, indent=1)
        f.write("\n")
    applied_doc = {
        "record_type": "IAAS_C1_R2_2_APPLIED_VIEWS",
        "schema": "iaas-c1-r2-2.applied-views.1",
        "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.2",
        "application_order": "PILOT-022 R2 원본 -> PILOT-023 R2.1 PATCH 적용 뷰 -> R2.2 PATCH-R2-2-01~03 누적 적용 뷰",
        "r2_1_views": ctx["r21_view_info"],
        "r2_2_cumulative_views": ctx["r22_view_info"],
    }
    with open(os.path.join(HERE, "evidence", "applied-views-r2-2.json"), "w", encoding="utf-8") as f:
        json.dump(applied_doc, f, ensure_ascii=False, indent=1)
        f.write("\n")

    def run_guard(cid, group, finding, desc, fn, expected="PASS", kind="POSITIVE"):
        try:
            actual, passed = fn()
        except Exception as e:  # noqa
            actual, passed = {"exception": repr(e)}, False
        add(cid, group, finding, desc, expected, actual, passed, kind)

    # ============================================ GROUP A
    def a01():
        base = ctx["r2_baseline"]
        bad = []
        for f in base["files"]:
            p = os.path.join(WS, f["path"])
            if not os.path.isfile(p) or sha256_file(p) != f["sha256"] or os.path.getsize(p) != f["bytes"]:
                bad.append(f["path"])
        cur = set()
        for r in (R2A, R2B, R2C):
            for dp, dn, fn in os.walk(r):
                for x in fn:
                    cur.add(os.path.relpath(os.path.join(dp, x), WS))
        extra = sorted(cur - set(f["path"] for f in base["files"]))
        ok = len(base["files"]) == 78 and not bad and not extra
        return {"baseline_files": len(base["files"]), "mismatched": bad[:5], "mismatch_count": len(bad),
                "extra_files_in_originals": extra[:5], "extra_count": len(extra)}, ok
    run_guard("A-01", "A_INPUT_INTEGRITY", "BASELINE", "R2 원본 3폴더 78파일 무변경(재해시 대조)", a01)

    def a02():
        out = {}
        allok = True
        for r in (R2A, R2B, R2C):
            sp = os.path.join(r, "SHA256SUMS.txt")
            n = okc = 0
            if os.path.isfile(sp):
                for line in open(sp, encoding="utf-8"):
                    line = line.strip()
                    if not line:
                        continue
                    h, name = line.split(None, 1)
                    name = name.lstrip("*").strip()
                    p = os.path.join(r, name)
                    n += 1
                    if os.path.isfile(p) and sha256_file(p) == h:
                        okc += 1
            out[os.path.basename(r)] = {"entries": n, "ok": okc}
            if n == 0 or okc != n:
                allok = False
        return out, allok
    run_guard("A-02", "A_INPUT_INTEGRITY", "BASELINE", "R2 원본 자체 SHA256SUMS 3종 전수 OK", a02)

    def a03():
        ref = load(os.path.join(R2C, "evidence", "preservation-905-r2c-after.json"))
        entries = ref["entries"]
        okc = bad = miss = 0
        tot = 0
        for e in entries:
            p = os.path.join(WS, e["path"])
            if not os.path.isfile(p):
                miss += 1
                continue
            b = os.path.getsize(p)
            tot += b
            if sha256_file(p) == e["sha256"] and b == e["bytes"]:
                okc += 1
            else:
                bad += 1
        ok = (len(entries) == 905 and tot == 44750230 and okc == 905 and bad == 0 and miss == 0)
        res = {"entries": len(entries), "ok": okc, "changed": bad, "missing": miss, "bytes": tot,
               "baseline_entries": 905, "baseline_bytes": 44750230, "changed_missing_added": "%d/%d/%d" % (bad, miss, 0)}
        with open(os.path.join(HERE, "evidence", "preservation-905-recheck.json"), "w", encoding="utf-8") as f:
            json.dump({"record_type": "IAAS_C1_R2_2_PRESERVATION_905_RECHECK", "captured_at_kst": run_at, **res}, f, ensure_ascii=False, indent=1)
            f.write("\n")
        return res, ok
    run_guard("A-03", "A_INPUT_INTEGRITY", "BASELINE", "보존 905엔트리/44,750,230B 재해시 0/0/0", a03)

    def a04():
        want = {"approval_issued": False, "real_execution_layer_ready": False, "pre_a": "NOT_RUN", "hk_d7": "NOT_ISSUED",
                "real_product_663": "NOT_RUN", "execution": "BLOCKED", "d03_isolated": True, "d03_mixed": False, "iaas_only": True}
        bad = []
        for name, c in ctx["C22"].items():
            b = c.get("boundary", {})
            for k, v in want.items():
                if b.get(k) != v:
                    bad.append("%s:%s" % (name, k))
        return {"contracts_checked": len(ctx["C22"]), "violations": bad}, not bad
    run_guard("A-04", "A_INPUT_INTEGRITY", "BOUNDARY", "R2.2 계약 4종 경계 플래그 유지(승인 0·PRE-A NOT_RUN·실행 BLOCKED·D-03 분리)", a04)

    def a05():
        pats = [r"ghp_[A-Za-z0-9]{20,}", r"github_pat_[A-Za-z0-9_]{20,}", r"gho_[A-Za-z0-9]{20,}", r"ghs_[A-Za-z0-9]{20,}",
                r"sk-[A-Za-z0-9]{20,}", r"AKIA[0-9A-Z]{16}", r"-----BEGIN [A-Z ]*PRIVATE KEY-----", r"xox[bp]-[A-Za-z0-9-]{10,}",
                r"\b(?:\d{1,3}\.){3}\d{1,3}\b", r"d03_mixed\"?\s*[:=]\s*true", r"D03_MIXED\"?\s*[:=]\s*true"]
        hits = []
        skip = {"verify_r2_2_integrated.py", "SHA256SUMS.txt", "sha256sums-check.txt"}
        for dp, dn, fn in os.walk(HERE):
            for x in fn:
                p = os.path.join(dp, x)
                if x in skip:
                    continue
                try:
                    t = open(p, encoding="utf-8").read()
                except Exception:
                    continue
                for pat in pats:
                    for m in re.finditer(pat, t):
                        if pat.startswith(r"\b(?:\d"):
                            parts = m.group(0).split(".")
                            if any(int(q) > 255 for q in parts):
                                continue
                        hits.append({"file": os.path.relpath(p, HERE), "pattern": pat[:24], "match": m.group(0)[:24]})
        return {"hits": hits[:10], "hit_count": len(hits), "scan": "PASS_0_HITS" if not hits else "HITS"}, not hits
    run_guard("A-05", "A_INPUT_INTEGRITY", "SENSITIVE", "민감정보·비밀값·VM IP·D-03 혼합 스캔 0건", a05)

    def a06():
        idx = load(os.path.join(HERE, "contracts", "c1-r2-2-contract-index.json"))
        bad = []
        for ent in idx["contracts"] + idx["patches"] + idx["fixtures"]:
            p = os.path.join(HERE, ent["path"])
            if not os.path.isfile(p) or sha256_file(p) != ent["sha256"] or os.path.getsize(p) != ent["bytes"]:
                bad.append(ent["path"])
        return {"index_entries": len(idx["contracts"]) + len(idx["patches"]) + len(idx["fixtures"]), "mismatched": bad}, not bad
    run_guard("A-06", "A_INPUT_INTEGRITY", "INDEX", "R2.2 계약·패치·픽스처 색인의 sha256·bytes 일치", a06)

    def a07():
        bad = [pid for pid, v in ctx["r21_view_info"].items() if not v["view_ok"] or not v["target_sha_ok"]]
        return {"r2_1_patches_checked": len(ctx["r21_view_info"]), "mismatched": bad,
                "views": {p: {"sha256": v["computed_sha256"][:16], "ok": v["view_ok"]} for p, v in ctx["r21_view_info"].items()}}, not bad
    run_guard("A-07", "A_INPUT_INTEGRITY", "PATCHES", "R2.1 PATCH-01~07 적용 뷰 재계산 일치(베이스 무변경)", a07)

    def a08():
        pin = load(os.path.join(HERE, "evidence", "r2-1-baseline-pin.json"))
        bad = []
        for e in pin["files"]:
            p = os.path.join(R21, e["path"])
            if not os.path.isfile(p) or sha256_file(p) != e["sha256"] or os.path.getsize(p) != e["bytes"]:
                bad.append(e["path"])
        cur = []
        for dp, dn, fn in os.walk(R21):
            for x in fn:
                cur.append(os.path.relpath(os.path.join(dp, x), R21))
        extra = sorted(set(cur) - set(e["path"] for e in pin["files"]))
        ok = len(pin["files"]) == 31 and not bad and not extra
        return {"pin_files": len(pin["files"]), "mismatched": bad[:5], "mismatch_count": len(bad), "extra_files": extra[:5]}, ok
    run_guard("A-08", "A_INPUT_INTEGRITY", "BASELINE", "R2.1 산출물 31파일 무변경(핀 대조, 추가 0)", a08)

    def a09():
        bad = [pid for pid, v in ctx["r22_view_info"].items() if not v["view_ok"] or not v["base_ok"]]
        return {"r2_2_patches_checked": len(ctx["r22_view_info"]), "mismatched": bad,
                "views": {p: {"base": v["base_r2_1_view_sha256"][:16], "cumulative": v["computed_sha256"][:16], "ok": v["view_ok"]} for p, v in ctx["r22_view_info"].items()}}, not bad
    run_guard("A-09", "A_INPUT_INTEGRITY", "PATCHES", "R2.2 PATCH-R2-2-01~03 누적 적용 뷰 재계산 일치(베이스=R2.1 적용 뷰)", a09)

    def a10():
        bad = []
        for name, c in ctx["C22"].items():
            sup = c.get("supersedes", {}).get("r2_1_contract")
            if not sup:
                continue
            p = os.path.join(WS, sup["path"])
            if not os.path.isfile(p) or sha256_file(p) != sup["sha256"]:
                bad.append(name)
        # 연계 R2.1 계약(범위 그룹·S08 시점·GO 계약) 핀 유지
        for n in ("c1-r2-1-credential-scope-group-contract.json", "c1-r2-1-s08-timing-unification-contract.json", "c1-r2-1-go-release-and-dispatch-contract.json"):
            idx = load(os.path.join(R21, "contracts", "c1-r2-1-contract-index.json"))
            ent = [e for e in idx["contracts"] if e["path"].endswith(n)][0]
            if sha256_file(os.path.join(R21, "contracts", n)) != ent["sha256"]:
                bad.append(n)
        return {"supersession_pins_checked": len(ctx["C22"]), "mismatched": bad}, not bad
    run_guard("A-10", "A_INPUT_INTEGRITY", "SUPERSESSION", "R2.2 supersedes의 R2.1 계약 sha256 핀 일치 + 연계 R2.1 계약 핀 유지", a10)

    # ============================================ GROUP B (N01)
    n01 = ctx["n01"]

    def b01():
        v = []
        st = n01["semantic_separation"]["states"]
        for k in ("START_AUTHORIZED", "FIRST_ENTRY_CONFIRMED", "EFFECT_EXPECTED", "EFFECT_CONFIRMED", "ENTRY_OR_EFFECT_UNCERTAIN"):
            if k not in st:
                v.append("missing_state:" + k)
        feps = n01["first_entry_proof"]["predicate_ids"]
        if feps != ["FEP-01", "FEP-02", "FEP-03", "FEP-04", "FEP-05", "FEP-06"]:
            v.append("fep_ids")
        for ck in ("FIRST_ENTRY_CONFIRMED_P1", "FIRST_ENTRY_CONFIRMED_P2"):
            if n01["first_entry_proof"]["composite"][ck]["all_of"] != feps:
                v.append("composite:" + ck)
        rules = {r["rule_id"]: r for r in n01["state_evaluation_rules"]}
        for rid in ("DER-01_R2_2", "DER-03_R2_2", "DER-08_R2_2", "DER-09_R2_2", "DER-13_R2_2", "DER-14_R2_2", "DER-04_R2_2", "DER-10_R2_2"):
            if rid not in rules:
                v.append("missing_rule:" + rid)
        for rid, r in rules.items():
            d = r["decision"]
            if rid in ("DER-08_R2_2", "DER-09_R2_2"):
                if not d.startswith("PROCEED"):
                    v.append(rid + ":not_proceed")
            elif not d.startswith("BLOCKED"):
                v.append(rid + ":not_blocked")
        fs = n01["semantic_separation"]["forbidden_shortcuts"]
        if len(fs) != 5 or any(x.get("allowed") is not False for x in fs):
            v.append("forbidden_shortcuts")
        # DER-01_R2_2 / DER-03_R2_2 조건에 NOT_FIRST_ENTRY_CONFIRMED·PRIOR_ATTEMPT_EVIDENCE
        for rid in ("DER-01_R2_2", "DER-03_R2_2"):
            cond = json.dumps(rules[rid]["condition"], ensure_ascii=False)
            if "NOT_FIRST_ENTRY_CONFIRMED" not in cond or "PRIOR_ATTEMPT_EVIDENCE" not in cond:
                v.append(rid + ":condition")
        return {"violations": v, "state_count": len(st), "rule_count": len(rules), "shortcut_count": len(fs)}, not v
    run_guard("B-01", "B_N01_FIRST_ENTRY", "C1R21-N01", "N01 계약 구조: 5상태·FEP-01~06·DER 규칙(비-PROCEED 전부 BLOCKED)·금지 단축 5종 allowed=false", b01)

    def _ce(cid):
        return [r for r in ce_records if r["id"] == cid][0]

    def b02():
        r = _ce("R4-CE-01")
        ok = r["match"] and r["normal_model_accepted"] and r["defect_model_rejected"]
        return {"computed": r["computed_output"], "expected": r["expected_output"], "defect_model": r["defect_model"],
                "side_effects": r["side_effects"]}, ok
    run_guard("B-02", "B_N01_FIRST_ENTRY", "C1R21-N01", "[R4-CE-01] 정상 최초 S04 진입 상태 계산 -> FIRST_ENTRY_CONFIRMED / PROCEED(S05 허용) + R2.1 결함 모델 거부", b02)

    def b03():
        r = _ce("R4-CE-02")
        ok = r["match"] and r["normal_model_accepted"] and r["defect_model_rejected"]
        return {"computed": r["computed_output"], "expected": r["expected_output"], "defect_model": r["defect_model"],
                "side_effects": r["side_effects"]}, ok
    run_guard("B-03", "B_N01_FIRST_ENTRY", "C1R21-N01", "[R4-CE-02] 정상 최초 S08 진입 상태 계산 -> PHASE2_FIRST_ENTRY_CONFIRMED / PROCEED(최초 lease 허용) + 결함 모델 거부", b03)

    def b04():
        r = _ce("R4-CE-06")
        ok = r["match"] and r["normal_model_accepted"] and r["defect_model_rejected"]
        return {"computed": r["computed_output"], "defect_model": r["defect_model"], "side_effects": r["side_effects"]}, ok
    run_guard("B-04", "B_N01_FIRST_ENTRY", "C1R21-N01", "[R4-CE-06] 과거 소비 시도 후 공통 회귀 -> DER-01_R2_2 BLOCKED, 자동 재소비 0", b04)

    def b05():
        r = _ce("R4-CE-07")
        ok = r["match"] and r["normal_model_accepted"] and r["defect_model_rejected"]
        return {"computed": r["computed_output"], "defect_model": r["defect_model"], "side_effects": r["side_effects"]}, ok
    run_guard("B-05", "B_N01_FIRST_ENTRY", "C1R21-N01", "[R4-CE-07] 과거 실행 후 EOL·dispatch 소실 -> DER-03_R2_2 BLOCKED, 자동 재개 0", b05)

    def b06():
        r = _ce("R4-CE-08")
        ok = r["match"] and r["normal_model_accepted"] and r["defect_model_rejected"]
        return {"computed": r["computed_output"], "defect_model": r["defect_model"]}, ok
    run_guard("B-06", "B_N01_FIRST_ENTRY", "C1R21-N01", "[R4-CE-08] 동일 run_id·다른 attempt -> S04 DER-10_R2_2 / S08 DER-04_R2_2 BLOCKED", b06)

    def b07():
        r = _ce("R4-CE-09")
        ok = r["match"] and r["normal_model_accepted"] and r["defect_model_rejected"]
        return {"computed": r["computed_output"], "secondary": r.get("secondary_unreadable_case"), "defect_model": r["defect_model"]}, ok
    run_guard("B-07", "B_N01_FIRST_ENTRY", "C1R21-N01", "[R4-CE-09] 최초성 미확인(레지스트리 불완전) -> DER-13_R2_2 ENTRY_OR_EFFECT_UNCERTAIN BLOCKED", b07)

    def b08():
        c1 = ctx["ce_inputs"]["inputs"]["R4-CE-01"]["input_state"]
        c2 = ctx["ce_inputs"]["inputs"]["R4-CE-02"]["input_state"]
        leg1 = legacy_r2_1_evaluate(c1)
        leg2 = legacy_r2_1_evaluate(c2)
        r21_text = json.dumps(ctx["n01_r21"], ensure_ascii=False)
        no_first_entry_concept = ("FIRST_ENTRY" not in r21_text) and ("FEP" not in r21_text)
        detected = (leg1["blocked"] is True and leg2["blocked"] is True and no_first_entry_concept)
        return {"r2_1_on_ce01": leg1, "r2_1_on_ce02": leg2, "r2_1_contract_has_first_entry_concept": not no_first_entry_concept,
                "defect_reproduced": detected}, detected
    run_guard("B-08", "B_N01_FIRST_ENTRY", "C1R21-N01", "[음성 대조] R2.1 DER-01/03 규칙을 CE-01/02 상태에 적용하면 정상 최초 진입을 BLOCKED(결함 재현)", b08, expected="DEFECT_REPRODUCED", kind="NEGATIVE_CONTROL")

    def b09():
        v = ctx["elig_view_r22"]
        cons = v["CONSUMPTION_ELIGIBLE"]["all_of"]
        disp = v["DISPATCH_ELIGIBLE"]["all_of"]
        atoms = v["atoms"]
        ok = ("CONSUMPTION_FIRST_ENTRY_CONFIRMED" in cons and "PHASE2_FIRST_ENTRY_CONFIRMED" in disp
              and "POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED" in cons
              and "COMMON_REPO_INDEPENDENT_FRESHNESS_CONFIRMED" in cons and "COMMON_REPO_INDEPENDENT_FRESHNESS_CONFIRMED" in disp
              and "HK_PHASE1_START_AUTHORIZATION_MATCHES" in cons and "HK_PHASE2_START_AUTHORIZATION_MATCHES" in disp
              and "CONSUMPTION_FIRST_ENTRY_CONFIRMED" in atoms and "PHASE2_FIRST_ENTRY_CONFIRMED" in atoms
              and v.get("r2_2_eligibility_order", {}).get("order_inversion") == "APPLIED_ORDER_INVERSION_FAIL")
        return {"consumption_atoms_tail": cons[-4:], "dispatch_atoms_tail": disp[-3:],
                "first_entry_atoms_defined": "CONSUMPTION_FIRST_ENTRY_CONFIRMED" in atoms and "PHASE2_FIRST_ENTRY_CONFIRMED" in atoms}, ok
    run_guard("B-09", "B_N01_FIRST_ENTRY", "C1R21-N01", "R2.2 적용 eligibility 뷰: CONSUMPTION/DISPATCH 자격에 최초 진입 확인 원소 편입 + atoms 정의 + 순서 규칙", b09)

    def b10():
        v = []
        if n01.get("identity_comparison_unit") != ["run_id", "run_attempt"]:
            v.append("identity_comparison_unit")
        h1 = json.dumps(n01["hsa_record_r2_2"]["HSA_P1"], ensure_ascii=False)
        h2 = json.dumps(n01["hsa_record_r2_2"]["HSA_P2"], ensure_ascii=False)
        if "bound_run_identity" not in h1 or "run_attempt" not in h1:
            v.append("HSA_P1_identity")
        if "bound_run_identity" not in h2 or "run_attempt" not in h2:
            v.append("HSA_P2_identity")
        rules = {r["rule_id"]: r for r in n01["state_evaluation_rules"]}
        if "NOT_RUN_IDENTITY_PAIR_MATCHES" not in json.dumps(rules["DER-10_R2_2"]["condition"]):
            v.append("DER-10")
        if "NOT_RUN_IDENTITY_PAIR_MATCHES" not in json.dumps(rules["DER-04_R2_2"]["condition"]):
            v.append("DER-04")
        # run_id-only 변조 검출
        st = ctx["ce_inputs"]["inputs"]["R4-CE-08"]["input_state"]
        mut = mut_identity_unit(n01, ["run_id"])
        mut = mut_fep_always_true(mut, "FIRST_ENTRY_CONFIRMED_P1", "FEP-06")
        mut = mut_remove_rule(mut, "DER-10_R2_2")
        mut = mut_remove_rule(mut, "DER-04_R2_2")
        mut_res = evaluate_entry_state(st, mut)
        run_id_only_detected = mut_res["blocked"] is not True
        return {"violations": v, "run_id_only_mutant_blocked": mut_res["blocked"], "run_id_only_mutant_detected": run_id_only_detected}, (not v and run_id_only_detected)
    run_guard("B-10", "B_N01_FIRST_ENTRY", "C1R21-N01", "신원 비교 단위 (run_id, run_attempt) 쌍: HSA1/2-V1_R2_2·FEP-06·DER-04/10 규칙 + run_id-only 변조 검출", b10)

    # ============================================ GROUP C (N02)
    n02 = ctx["n02"]

    def c01():
        fx = ctx["fixtures"]["fixture-recovery-resolution-pre-a1.json"]
        ev = _anchor_fixture_eval(fx, n02, ctx["n03_r21"])
        ok = (ev["payload_check"] == "VALID" and ev["seq_check"] == "VALID" and ev["overall"] == "VALID"
              and fx["anchor_payload"].get("hash_chain_from_a1_head_ok") is None
              and fx["anchor_payload"].get("previous_trusted_anchor_basis"))
        return {"seq_check": ev["seq_check"], "payload_check": ev["payload_check"], "overall": ev["overall"],
                "hash_field": fx["anchor_payload"].get("hash_chain_from_a1_head_ok"),
                "alternative_basis": fx["anchor_payload"].get("previous_trusted_anchor_basis")}, ok
    run_guard("C-01", "C_N02_ANCHOR_A2", "C1R21-N02", "[R4-CE-03 정상] A1 이전 RECOVERY_RESOLUTION A2 -> A1 검사 성공 요구 없음, 대체 근거로 VALID", c01)

    def c02():
        fx = ctx["fixtures"]["fixture-recovery-resolution-pre-a1.json"]
        ev = _anchor_fixture_eval(fx, n02, ctx["n03_r21"])
        d1, d2 = ev["defect_1"], ev["defect_2"]
        detected = (d1["payload_check"] == "INVALID" and "ANCHOR_PAYLOAD_CONTRADICTION" in d1["codes"]
                    and d2["payload_check"] == "INVALID" and "REQUIRED_FIELD_MISSING" in d2["codes"])
        return {"defect_1_hash_true": d1, "defect_2_basis_missing": d2, "contradiction_detected": detected}, detected
    run_guard("C-02", "C_N02_ANCHOR_A2", "C1R21-N02", "[R4-CE-03 결함 모델] A1 부재 + hash_chain_from_a1_head_ok=true -> ANCHOR_PAYLOAD_CONTRADICTION 거부", c02, expected="CONTRADICTION_DETECTED", kind="NEGATIVE_CONTROL")

    def c03():
        fx = ctx["fixtures"]["fixture-first-dispatch-zero-receipts.json"]
        ev = _anchor_fixture_eval(fx, n02, ctx["n03_r21"])
        p = fx["anchor_payload"]
        ok = (ev["payload_check"] == "VALID" and ev["seq_check"] == "VALID" and p["latest_candidate_receipts"] == []
              and p["completed_candidates"] == 0 and p["dispatch_record_sha256"])
        return {"seq_check": ev["seq_check"], "payload_check": ev["payload_check"], "receipts": p["latest_candidate_receipts"],
                "completed_candidates": p["completed_candidates"]}, ok
    run_guard("C-03", "C_N02_ANCHOR_A2", "C1R21-N02", "[R4-CE-04 정상] S09 직후 FIRST_DISPATCH_FIXED A2, 영수증 0 -> dispatch 근거로 VALID", c03)

    def c04():
        fx = ctx["fixtures"]["fixture-first-dispatch-zero-receipts.json"]
        ev = _anchor_fixture_eval(fx, n02, ctx["n03_r21"])
        d1, d2 = ev["defect_1"], ev["defect_2"]
        detected = (d1["payload_check"] == "INVALID" and "REQUIRED_FIELD_MISSING" in d1["codes"]
                    and d2["payload_check"] == "INVALID" and "FIRST_DISPATCH_RECEIPT_INCONSISTENT" in d2["codes"])
        return {"defect_1_missing_dispatch_evidence": d1, "defect_2_receipts_claimed": d2, "defect_detected": detected}, detected
    run_guard("C-04", "C_N02_ANCHOR_A2", "C1R21-N02", "[R4-CE-04 결함 모델] dispatch 근거 누락 / 영수증 주장 -> REQUIRED_FIELD_MISSING·FIRST_DISPATCH_RECEIPT_INCONSISTENT 거부", c04, expected="DEFECT_DETECTED", kind="NEGATIVE_CONTROL")

    def c05():
        fx = ctx["fixtures"]["fixture-candidate-progress.json"]
        ev = _anchor_fixture_eval(fx, n02, ctx["n03_r21"])
        d1 = ev["defect_1"]
        ok = (ev["payload_check"] == "VALID" and d1["payload_check"] == "INVALID" and "SUBJECT_RECEIPT_MISSING" in d1["codes"])
        return {"normal": ev["payload_check"], "defect": d1}, ok
    run_guard("C-05", "C_N02_ANCHOR_A2", "C1R21-N02", "CANDIDATE_PROGRESS 정상 수용 + subject receipt 누락 결함 거부", c05)

    def c06():
        fx = ctx["fixtures"]["fixture-pre-final-acceptance.json"]
        ev = _anchor_fixture_eval(fx, n02, ctx["n03_r21"])
        d1 = ev["defect_1"]
        ok = (ev["payload_check"] == "VALID" and d1["payload_check"] == "INVALID" and "PRE_FINAL_RECEIPTS_INCOMPLETE" in d1["codes"])
        return {"normal": ev["payload_check"], "defect": d1}, ok
    run_guard("C-06", "C_N02_ANCHOR_A2", "C1R21-N02", "PRE_FINAL_ACCEPTANCE 정상 수용 + 종결 범위 영수증 누락 결함 거부", c06)

    def c07():
        fx = ctx["fixtures"]["fixture-recovery-resolution-pre-a1.json"]
        pv = validate_a2_payload(fx["defect_payload"], fx["anchor_chain_state"], n02)
        seq = fixture_seq_admissible(fx)
        # 순번 검증은 VALID, payload 검증은 INVALID → 서로 다른 결과로 표시
        shape = n02["validation_result_shape"]
        ok = (seq["seq_check"] == "VALID" and pv["payload_check"] == "INVALID"
              and "seq_check" in shape and "payload_check" in shape
              and "overall = VALID iff" in shape["rule_ko"])
        return {"seq_check": seq["seq_check"], "payload_check": pv["payload_check"], "separate_result_keys": sorted([k for k in ("seq_check", "payload_check") if k in shape])}, ok
    run_guard("C-07", "C_N02_ANCHOR_A2", "C1R21-N02", "순번 검증과 payload 검증 분리 결과 표시(seq_check=VALID & payload_check=INVALID 동시 가능)", c07)

    def c08():
        av = ctx["anchor_view_r22"]
        a2 = av["anchors"]["A2"]
        fs = a2.get("fields_specific", {})
        hc = fs.get("hash_chain_from_a1_head_ok")
        ok = (isinstance(hc, str) and "조건부" in hc and "NOT_APPLICABLE_BEFORE_A1" in hc and hc is not True
              and "A1 이전" in hc
              and "a2_reason_payload_r2_2" in av and "reobservation_vs_issuance_r2_2" in av
              and av["a2_reason_payload_r2_2"].get("separate_results") == ["seq_check", "payload_check"])
        return {"A2_fields_specific_hash_chain_value_is_conditional_text": isinstance(hc, str),
                "a2_reason_payload_r2_2_present": "a2_reason_payload_r2_2" in av,
                "reobservation_vs_issuance_present": "reobservation_vs_issuance_r2_2" in av}, ok
    run_guard("C-08", "C_N02_ANCHOR_A2", "C1R21-N02", "PATCH-R2-2-01 적용 앵커 뷰: A2 무조건적 hash_chain_from_a1_head_ok=true 제거(조건부 문구)·사유별 계약·재열람 구분 존재", c08)

    def c09():
        av21 = ctx["anchor_view_r21"]
        fs21 = av21["anchors"]["A2"]["fields_specific"]
        has_unconditional_true = fs21.get("hash_chain_from_a1_head_ok") is True
        allows_pre_a1 = ctx["n03_r21"]["selective_checkpoints"]["RECOVERY_RESOLUTION"].get("may_precede_A1") is True
        # 같은 payload를 R2.1 스키마(조건부 규칙 이전)로 검증하면 A1 부재 + true가 통과 불가 모순
        fx = ctx["fixtures"]["fixture-recovery-resolution-pre-a1.json"]
        r21_requires_a1_check = has_unconditional_true
        contradiction = bool(r21_requires_a1_check and allows_pre_a1 and fx["anchor_chain_state"]["a1_present_at_issuance"] is False)
        return {"r2_1_A2_fields_specific_hash_chain": fs21.get("hash_chain_from_a1_head_ok"),
                "r2_1_allows_recovery_before_a1": allows_pre_a1, "r2_1_contradiction_reproduced": contradiction}, contradiction
    run_guard("C-09", "C_N02_ANCHOR_A2", "C1R21-N02", "[음성 대조] R2.1 PATCH-03 적용 뷰 A2 공통 필드의 무조건 hash_chain_from_a1_head_ok=true + RECOVERY_RESOLUTION may_precede_A1 동시 성립(모순) 재현", c09, expected="CONTRADICTION_REPRODUCED", kind="NEGATIVE_CONTROL")

    def c10():
        r = _ce("R4-CE-11")
        ok = r["match"] and r["normal_model_accepted"] and r["defect_model_rejected"]
        return {"computed_summary": {"overall": r["computed_output"]["overall"], "classification": r["computed_output"]["reobservation_classification"],
                                     "new_issuance_count_from_observations": r["computed_output"]["new_issuance_count_from_observations"],
                                     "observations": r["computed_output"]["observations"]},
                "defect_model": r["defect_model"]}, ok
    run_guard("C-10", "C_N02_ANCHOR_A2", "C1R21-N02", "[R4-CE-11] 동일 앵커·동일 payload 반복 관측 -> 재열람 허용·신규 발급 아님 + 결함(다른 payload/다른 commit/발급 목록 삽입) 거부", c10)

    # ============================================ GROUP D (N03 + S08)
    n03 = ctx["n03"]
    n04 = ctx["n04"]
    seq22 = ctx["seq_view_r22"]
    seq21 = ctx["seq_view_r21"]

    def d01():
        chk = check_s04_order({s["stage_id"]: s for s in seq22["stages"]}["S04"]["actions"], n03)
        return chk, chk["order_valid"]
    run_guard("D-01", "D_N03_ORDER_AND_S08", "C1R21-N03", "R2.2 적용 시퀀스 S04 actions 순서: S04-G1a < S04-G1b < CONSUMPTION_ELIGIBLE 평가", d01)

    def d02():
        chk = check_s04_order({s["stage_id"]: s for s in seq21["stages"]}["S04"]["actions"], n03)
        detected = (chk["order_valid"] is False and any(v["code"] == "APPLIED_ORDER_INVERSION_FAIL" for v in chk["violations"]))
        return chk, detected
    run_guard("D-02", "D_N03_ORDER_AND_S08", "C1R21-N03", "[음성 대조·R4-CE-12] R2.1 적용 시퀀스 뷰 S04 순서 검사 FAIL(결함 재현)", d02, expected="ORDER_INVERSION_DETECTED", kind="NEGATIVE_CONTROL")

    def d03():
        acts = list({s["stage_id"]: s for s in seq22["stages"]}["S04"]["actions"])
        i_g1b = next(i for i, a in enumerate(acts) if "S04-G1b" in a)
        i_elig = next(i for i, a in enumerate(acts) if "CONSUMPTION_ELIGIBLE 평가" in a)
        acts[i_g1b], acts[i_elig] = acts[i_elig], acts[i_g1b]
        chk = check_s04_order(acts, n03)
        detected = (chk["order_valid"] is False and any(v["code"] == "APPLIED_ORDER_INVERSION_FAIL" for v in chk["violations"]))
        return chk, detected
    run_guard("D-03", "D_N03_ORDER_AND_S08", "C1R21-N03", "[음성 대조·R4-CE-12] R2.2 뷰에서 S04-G1b와 소비 자격 평가를 맞바꾼 변조 -> 순서 검사 FAIL", d03, expected="ORDER_INVERSION_DETECTED", kind="NEGATIVE_CONTROL")

    def d04():
        r = _ce("R4-CE-05")
        c = r["computed_output"]["negative_scenario"]
        ok = (r["match"] and c["POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED"] is False and c["CONSUMPTION_ELIGIBLE"] is False
              and c["CRR_CREATED"] is False and c["APPROVAL_CONSUMED"] is False and "S04_G1_EVIDENCE_INCOMPLETE" in c["reason_codes"])
        return {"negative": c, "positive_control_eligible": r["computed_output"]["positive_scenario"]["CONSUMPTION_ELIGIBLE"]}, ok
    run_guard("D-04", "D_N03_ORDER_AND_S08", "C1R21-N03", "[R4-CE-05 정상] 자격 발급·ES04 미생산 -> POST_ISSUANCE=false, CONSUMPTION_ELIGIBLE=false·CRR_CREATED=false·APPROVAL_CONSUMED=false", d04)

    def d05():
        r = _ce("R4-CE-05")
        ok = r["defect_model_rejected"] is True and r["defect_model"]["computed_output"]["CONSUMPTION_ELIGIBLE"] is True
        return {"defect_computed": r["defect_model"]["computed_output"], "defect_detected": ok}, ok
    run_guard("D-05", "D_N03_ORDER_AND_S08", "C1R21-N03", "[R4-CE-05 결함 모델] 적용 eligibility 뷰에서 POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED 원소 제거 -> 소비 자격 오판 검출", d05, expected="DEFECT_DETECTED", kind="NEGATIVE_CONTROL")

    def d06():
        r = _ce("R4-CE-05")
        c = r["computed_output"]["positive_scenario"]
        ok = (c["POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED"] is True and c["CONSUMPTION_ELIGIBLE"] is True and c["CRR_CREATED"] is False)
        return c, ok
    run_guard("D-06", "D_N03_ORDER_AND_S08", "C1R21-N03", "소비 자격 양성 대조: 자격 발급 + ES04-01~05 완전 -> POST_ISSUANCE=true, CONSUMPTION_ELIGIBLE=true", d06)

    def d07():
        steps = n03["applied_s04_action_order_r2_2"]["ordered_steps"]
        s04_actions = {s["stage_id"]: s for s in seq22["stages"]}["S04"]["actions"]
        step_ids = [s["step_id"] for s in steps]
        # 계약 단계별 토큰이 적용 뷰 actions에서 같은 순서로 나타나는지 확인
        toks = ["PRE-A 28", "원장 소비 전 검사 P1-R1~P1-R10", "Phase-1 자체 환경 계약 P1-E1", "FIRST_ENTRY_GATE_P1 평가", "실행 신원 확인", "S04-G1a", "S04-G1b", "CONSUMPTION_ELIGIBLE 평가", "CRR_CREATED는 S05에서만"]
        idx = [next((i for i, a in enumerate(s04_actions) if t in a), None) for t in toks]
        ok_seq = all(x is not None for x in idx) and all(idx[i] < idx[i + 1] for i in range(len(idx) - 1))
        crr_only_s05 = "CRR_CREATED는 S05에서만" in " ".join(s04_actions) and "생성" not in " ".join(a for a in s04_actions if "CRR" in a and "S05" not in a)
        return {"step_ids": step_ids, "token_indices": idx, "sequence_matches_contract": ok_seq, "crr_only_s05": crr_only_s05}, (len(steps) == 9 and ok_seq and crr_only_s05)
    run_guard("D-07", "D_N03_ORDER_AND_S08", "C1R21-N03", "계약의 S04 9단계 ordered_steps와 적용 뷰 actions 토큰 순서 일치, CRR 생성은 S05 독점", d07)

    def d08():
        chk = check_s08_required(seq22, n04)
        return chk, chk["s08_ok"]
    run_guard("D-08", "D_N03_ORDER_AND_S08", "C1R21-N04", "S08 entry gate 적용 뷰: HSA-P2·공통 최신성·PHASE2 최초 진입 확인 토큰 + 기존 리터럴 존재", d08)

    def d09():
        r = _ce("R4-CE-10")
        ok = r["match"] and r["defect_model_rejected"]
        return {"normal": r["computed_output"]["normal_r2_2_view"], "r2_1_view": r["computed_output"]["r2_1_view"],
                "defect_models": r["defect_model"]["models"]}, ok
    run_guard("D-09", "D_N03_ORDER_AND_S08", "C1R21-N04", "[음성 대조·R4-CE-10] S08 필수 원소 각각 제거 변조 4종 -> 검사기 FAIL(+ R2.1 뷰 S08 누락 재현)", d09, expected="S08_REQUIRED_ELEMENT_REMOVAL_DETECTED", kind="NEGATIVE_CONTROL")

    def d10():
        vm = n03.get("vm_separation", {})
        s04 = json.dumps({s["stage_id"]: s for s in seq22["stages"]}["S04"], ensure_ascii=False)
        ok = (vm.get("vm1_observes_candidate_isolation") is False and "VM-2 후보 격리 관측과 구분" in s04)
        return {"vm1_observes_candidate_isolation": vm.get("vm1_observes_candidate_isolation"), "s04_marks_vm_separation": "VM-2 후보 격리 관측과 구분" in s04}, ok
    run_guard("D-10", "D_N03_ORDER_AND_S08", "C1R21-N03", "VM-1 자격 구조 검증(S04-G1)과 VM-2 실제 후보 격리 관측 구분 명시", d10)

    def d11():
        rules = seq22["single_sequence_rules"]
        have = {"SR-11": any(x.startswith("SR-11") for x in rules), "SR-12": any(x.startswith("SR-12") for x in rules), "SR-13": any(x.startswith("SR-13") for x in rules)}
        kept = all(any(x.startswith("SR-%02d" % i) for x in rules) for i in range(1, 11))
        return {"added": have, "sr_01_10_retained": kept, "rule_count": len(rules)}, (all(have.values()) and kept)
    run_guard("D-11", "D_N03_ORDER_AND_S08", "C1R21-N03", "단일 시퀀스 규칙 SR-11~13(최초 진입 분리·S04-G1 순서·S08 gate) 추가 + 기존 SR-01~10 보존", d11)

    # ============================================ GROUP E (N04)
    def e01():
        # R2.1 계약(모델)에 구조 검사는 PASS(규칙·필드 존재)이지만 정상 최초 진입 도달 가능성은 false
        r21 = ctx["n01_r21"]
        ids = [d["rule_id"] for d in r21["derivation_rules"]]
        static_pass = {"DER-01", "DER-03"}.issubset(set(ids)) and all("BLOCKED" in d["effect"] for d in r21["derivation_rules"])
        c1 = ctx["ce_inputs"]["inputs"]["R4-CE-01"]["input_state"]
        c2 = ctx["ce_inputs"]["inputs"]["R4-CE-02"]["input_state"]
        leg1 = legacy_r2_1_evaluate(c1)
        leg2 = legacy_r2_1_evaluate(c2)
        reachable = (leg1["blocked"] is False) and (leg2["blocked"] is False)
        gate = "PASS" if (static_pass and reachable) else "FAIL"
        detected = static_pass and (not reachable) and gate == "FAIL"
        return {"STATIC_STRUCTURE_CHECKS": "PASS" if static_pass else "FAIL",
                "NORMAL_FIRST_ENTRY_REACHABLE": reachable, "NORMAL_FIRST_DISPATCH_REACHABLE": leg2["blocked"] is False,
                "gate_result": gate, "r2_1_legacy_ce01": leg1["decision"], "r2_1_legacy_ce02": leg2["decision"],
                "both_results_simultaneously_true_reproduced": detected}, detected
    run_guard("E-01", "E_N04_VERIFIER_STRENGTH", "C1R21-N04", "[음성 대조] R2.1 모델: STATIC_STRUCTURE_CHECKS=PASS & NORMAL_FIRST_ENTRY_REACHABLE=false & gate=FAIL 동시 성립 재현", e01, expected="STATIC_PASS_AND_UNREACHABLE_REPRODUCED", kind="NEGATIVE_CONTROL")

    def e02():
        # R2.2 모델: 구조 검사 PASS + 정상 도달 가능 → gate PASS
        r = _ce("R4-CE-01")["computed_output"]
        r2 = _ce("R4-CE-02")["computed_output"]
        static_pass = all(k in r for k in ("matched_rule_id", "derived_state", "decision")) and len(n01["state_evaluation_rules"]) >= 14
        reach1 = r["blocked"] is False and r["s05_allowed"] is True
        reach2 = r2["blocked"] is False and r2["eol_creation_allowed"] is True
        gate = "PASS" if (static_pass and reach1 and reach2) else "FAIL"
        return {"STATIC_STRUCTURE_CHECKS": "PASS" if static_pass else "FAIL",
                "NORMAL_FIRST_ENTRY_REACHABLE": reach1, "NORMAL_FIRST_DISPATCH_REACHABLE": reach2,
                "NORMAL_PATH_REACHABLE": reach1 and reach2, "gate_result": gate}, (static_pass and reach1 and reach2 and gate == "PASS")
    run_guard("E-02", "E_N04_VERIFIER_STRENGTH", "C1R21-N04", "R2.2 모델: STATIC_STRUCTURE_CHECKS=PASS & NORMAL_FIRST_ENTRY/DISPATCH_REACHABLE=true & gate=PASS", e02)

    def e03():
        # 검사기가 계약 규칙을 데이터로 읽어 평가(규칙 변조 민감도): DER-08 조건을 always false로 → CE-01 PROCEED 불가
        c1 = ctx["ce_inputs"]["inputs"]["R4-CE-01"]["input_state"]
        mut = mut_set_rule_condition(n01, "DER-08_R2_2", {"always": False})
        res_mut = evaluate_entry_state(c1, mut)
        detected = res_mut["blocked"] is True
        return {"mutated_rule": "DER-08_R2_2 condition -> always false", "mutant_derived_state": res_mut["derived_state"],
                "mutant_blocked": res_mut["blocked"], "mutation_sensitivity_detected": detected}, detected
    run_guard("E-03", "E_N04_VERIFIER_STRENGTH", "C1R21-N04", "상태 평가기가 계약 규칙을 데이터로 읽어 계산(규칙 변조 민감도 검출)", e03)

    def e04():
        ok_rows = [r for r in tt_doc["rows"] if r["ok"]]
        both_points = {r["evaluation_point"] for r in tt_doc["rows"]}
        ok = (len(tt_doc["rows"]) >= 20 and len(ok_rows) == len(tt_doc["rows"]) and both_points == {"S04_ENTRY", "S08_ENTRY"})
        return {"rows": len(tt_doc["rows"]), "ok": len(ok_rows), "points": sorted(both_points),
                "summary": tt_doc["summary"]}, ok
    run_guard("E-04", "E_N04_VERIFIER_STRENGTH", "C1R21-N04", "상태 진실표(S04/S08 entry, ≥20행) 생성: 계약 규칙 계산 결과가 기대 상태와 전부 일치", e04)

    def e05():
        req = ["input_state", "evaluated_rule_ids", "computed_output", "expected_output", "match", "side_effects",
               "consumption_state", "reuse_state", "auto_resume_state", "defect_model_rejected"]
        ids = [r["id"] for r in ce_records]
        need_ids = ["R4-CE-%02d" % i for i in range(1, 13)]
        miss = []
        for r in ce_records:
            for k in req:
                if k not in r:
                    miss.append("%s:%s" % (r["id"], k))
        disk = load(os.path.join(HERE, "evidence", "r4-ce-01-12-state-evaluation.json"))
        ok = (ids == need_ids and not miss and disk["summary"]["total"] == 12 and disk["summary"]["match"] == 12
              and disk["summary"]["normal_model_accepted"] == 12 and disk["summary"]["defect_model_rejected"] == 12
              and disk["summary"]["all_pass"] is True)
        return {"ids": ids, "missing_fields": miss, "summary": disk["summary"]}, ok
    run_guard("E-05", "E_N04_VERIFIER_STRENGTH", "C1R21-N04", "R4-CE-01~12 전건 상태 평가 기록: 필수 항목·정상 모델 수락 12/12·결함 모델 거부 12/12", e05)

    def e06():
        mx = load(os.path.join(HERE, "01-FINDINGS-CLOSURE-MATRIX.json"))
        ids = set(
            ["A-%02d" % i for i in range(1, 11)] + ["B-%02d" % i for i in range(1, 11)]
            + ["C-%02d" % i for i in range(1, 11)] + ["D-%02d" % i for i in range(1, 12)]
            + ["E-%02d" % i for i in range(1, 7)] + ["F-%02d" % i for i in range(1, 7)])
        bad = []
        for f in mx["findings"]:
            for ch in f.get("checks", []):
                if ch not in ids:
                    bad.append("%s:%s" % (f["id"], ch))
            for p in f.get("changed_files", []):
                if not os.path.isfile(os.path.join(HERE, p)):
                    bad.append("%s:missing_file:%s" % (f["id"], p))
        ok = len(mx["findings"]) == 4 and not bad and all(f.get("id") in ("C1R21-N01", "C1R21-N02", "C1R21-N03", "C1R21-N04") for f in mx["findings"])
        return {"findings": [f["id"] for f in mx["findings"]], "missing_refs": bad}, ok
    run_guard("E-06", "E_N04_VERIFIER_STRENGTH", "C1R21-N04", "01-FINDINGS-CLOSURE-MATRIX.json: C1R21-N01~N04 4건·참조 파일·검사 ID 정합", e06)

    # ============================================ GROUP F (R2.1 REGRESSION)
    def f01():
        tmp = tempfile.mkdtemp(prefix="r2-1-regression-")
        try:
            pkg = os.path.join(tmp, "pkg")
            shutil.copytree(R21, pkg)
            outp = os.path.join(tmp, "r2-1-result.json")
            proc = subprocess.run([sys.executable, os.path.join(pkg, "verify_r2_1_integrated.py"), "--out", outp],
                                  capture_output=True, text=True, timeout=240)
            res = load(outp)
            s = res["summary"]
            ok = (proc.returncode == 0 and s["total_checks"] == 48 and s["passed"] == 48 and s["failed"] == 0
                  and s["negative_controls"] == 9 and s["negative_controls_detected"] == 9 and s["gate_result"] == "PASS")
            summary = {"total_checks": s["total_checks"], "passed": s["passed"], "failed": s["failed"],
                       "positive_controls": s["positive_controls"], "negative_controls": s["negative_controls"],
                       "negative_controls_detected": s["negative_controls_detected"], "gate_result": s["gate_result"],
                       "groups": s["groups"]}
            with open(os.path.join(HERE, "evidence", "r2-1-regression-run.json"), "w", encoding="utf-8") as f:
                json.dump({"record_type": "IAAS_C1_R2_2_R2_1_REGRESSION_RUN", "note_ko": "R2.1 산출물 임시 사본에서 verify_r2_1_integrated.py 재실행 결과(R2.1 원본 무수정).",
                           "summary": summary, "returncode": proc.returncode}, f, ensure_ascii=False, indent=1)
                f.write("\n")
            return summary, ok
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    run_guard("F-01", "F_R2_1_REGRESSION", "REGRESSION", "R2.1 검사기 재실행(임시 사본): 48/48 PASS, 음성 대조 9/9, gate PASS", f01)

    def f02():
        md = open(os.path.join(R21, "01-COUNTEREXAMPLES-R2-1.md"), encoding="utf-8").read()
        rows = re.findall(r"^\|\s*((?:CE|EC|GC)-[0-9a-zA-Z]+)\s*\|\s*([^|]+)\|\s*([^|]+)\|\s*([^|]+)\|", md, flags=re.M)
        res = load(os.path.join(R21, "evidence", "verification-result.json"))
        ok_ids = {c["id"] for c in res["checks"] if c["passed"]}
        bad = []
        for cid, finding, result, checks in rows:
            ids = [x.strip() for x in checks.split(",") if x.strip()]
            if "PASS" not in result or any(i not in ok_ids for i in ids):
                bad.append(cid)
        # 반례 문서 표 외의 항목(요약표 이전 헤더)은 걸러내기 위해 유일 ID 기준
        ids = [r[0] for r in rows]
        uniq = sorted(set(ids))
        ok = (len(uniq) == 15 and not bad)
        return {"counterexample_rows": len(uniq), "ids": uniq, "invalid_or_missing_check": bad,
                "all_mapped_to_passed_r2_1_checks": not bad}, ok
    run_guard("F-02", "F_R2_1_REGRESSION", "REGRESSION", "R2.1 기존 반례 15건 회귀: 전건 PASS 표기 + 참조 R2.1 검사 ID 존재·PASS", f02)

    def f03():
        pin = load(os.path.join(HERE, "evidence", "r2-1-baseline-pin.json"))
        bad = []
        for e in pin["files"]:
            p = os.path.join(R21, e["path"])
            if not os.path.isfile(p) or sha256_file(p) != e["sha256"]:
                bad.append(e["path"])
        sp = os.path.join(R21, "SHA256SUMS.txt")
        n = okc = 0
        for line in open(sp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            h, name = line.split(None, 1)
            n += 1
            if sha256_file(os.path.join(R21, name.strip())) == h:
                okc += 1
        ok = (not bad and n == 29 and okc == 29)
        return {"pin_files": len(pin["files"]), "mismatched": bad[:5], "r2_1_sha256sums_entries": n, "r2_1_sha256sums_ok": okc}, ok
    run_guard("F-03", "F_R2_1_REGRESSION", "REGRESSION", "R2.1 산출물 31파일 핀 일치 + R2.1 자체 SHA256SUMS 29/29 OK", f03)

    def f04():
        go = ctx["C21"]["c1-r2-1-go-release-and-dispatch-contract.json"]
        v = ctx["elig_view_r22"]
        pre = set(v["PRODUCT_START_ALLOWED"]["all_of"])
        grel = set(v["GO_RELEASE_ALLOWED"]["all_of"])
        grec = set(v["GO_RECORD_ACCEPTED"]["all_of"])
        ok = ("GO_INVARIANTS_VERIFIED" not in pre and "GO_INVARIANTS_VERIFIED" not in grel
              and "GO_INVARIANTS_VERIFIED" in grec
              and pre == set(go["gates"]["CANDIDATE_PRESTART_ALLOWED"]["all_of"])
              and grel == set(go["gates"]["GO_RELEASE_ALLOWED"]["all_of"])
              and grec == set(go["gates"]["GO_RECORD_ACCEPTED"]["all_of"]))
        return {"prestart_has_go_invariants": "GO_INVARIANTS_VERIFIED" in pre,
                "go_release_has_go_invariants": "GO_INVARIANTS_VERIFIED" in grel,
                "go_record_has_go_invariants": "GO_INVARIANTS_VERIFIED" in grec,
                "prestart_equals_r2_1_contract": pre == set(go["gates"]["CANDIDATE_PRESTART_ALLOWED"]["all_of"]),
                "go_release_equals_r2_1_contract": grel == set(go["gates"]["GO_RELEASE_ALLOWED"]["all_of"])}, ok
    run_guard("F-04", "F_R2_1_REGRESSION", "REGRESSION", "N02 CLOSED 불변: GO 3판정 원소 불변, GO_INVARIANTS_VERIFIED는 사후(GO_RECORD_ACCEPTED)에만", f04)

    def f05():
        st = {s["stage_id"]: s for s in seq22["stages"]}
        s09, s10 = st["S09"], st["S10"]
        s09_txt = " ".join(s09["actions"])
        s10_gate = " ".join(s10["entry_gate"])
        s10_act = " ".join(s10["actions"])
        ok = ("후보 1 CANDIDATE_DISPATCH" in s09_txt and "CANDIDATE_ELIGIBILITY" in s09_txt
              and not any(a.strip().startswith("PRODUCT_START_ALLOWED") for a in s09["actions"])
              and "후보 1 CANDIDATE_ELIGIBILITY" not in s10_act and "후보 1 CANDIDATE_DISPATCH" not in s10_act
              and "재평가·재영속하지 않는다" in s10_gate and "CANDIDATE_PRESTART_ALLOWED" in s10_act
              and "GO_RELEASE_ALLOWED" in s10_act and "GO_RECORD_ACCEPTED" in s10_act)
        return {"s09_single_candidate1_dispatch": "후보 1 CANDIDATE_DISPATCH" in s09_txt,
                "s10_no_candidate1_re_evaluation": ("후보 1 CANDIDATE_ELIGIBILITY" not in s10_act and "후보 1 CANDIDATE_DISPATCH" not in s10_act)}, ok
    run_guard("F-05", "F_R2_1_REGRESSION", "REGRESSION", "PATCH-06 CLOSED 불변: S09 후보 1 dispatch 단일 지점·S10 후보 1 재평가 금지 유지", f05)

    def f06():
        v = ctx["elig_view_r22"]
        av = ctx["anchor_view_r22"]
        cons = v["CONSUMPTION_ELIGIBLE"]["all_of"]
        disp = v["DISPATCH_ELIGIBLE"]["all_of"]
        rules = " ".join(av["anchor_chain_rules"])
        sg_sha = sha256_file(os.path.join(R21, "contracts", "c1-r2-1-credential-scope-group-contract.json"))
        sg_pin = [e for e in load(os.path.join(R21, "contracts", "c1-r2-1-contract-index.json"))["contracts"]
                  if e["path"].endswith("credential-scope-group-contract.json")][0]["sha256"]
        ok = ("POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED" in cons and "COMMON_REPO_INDEPENDENT_FRESHNESS_CONFIRMED" in cons
              and "HK_PHASE1_START_AUTHORIZATION_MATCHES" in cons and "HK_PHASE2_START_AUTHORIZATION_MATCHES" in disp
              and "COMMON_REPO_INDEPENDENT_FRESHNESS_CONFIRMED" in disp
              and "AC-02 (R2.1)" in rules and "AC-08 (R2.1)" in rules and "AC-09 (R2.1)" in rules
              and sg_sha == sg_pin)
        return {"r2_1_atoms_retained": all(x in cons for x in ("POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED", "COMMON_REPO_INDEPENDENT_FRESHNESS_CONFIRMED")),
                "scope_group_contract_unchanged": sg_sha == sg_pin, "anchor_rules_ac02_08_09_retained": all(x in rules for x in ("AC-02 (R2.1)", "AC-08 (R2.1)", "AC-09 (R2.1)"))}, ok
    run_guard("F-06", "F_R2_1_REGRESSION", "REGRESSION", "N04·N05·N06 CLOSED 불변: R2.1 원소·앵커 규칙·범위 그룹 계약 핀 유지", f06)

    # ============================================ output
    for e in org_errors:
        add("X-ERR", "X_RUNTIME", "RUNTIME", "실행 중 오류", "none", e, False)

    passed = sum(1 for r in RESULTS if r["passed"])
    failed = [r["id"] for r in RESULTS if not r["passed"]]
    neg = [r for r in RESULTS if r["kind"] == "NEGATIVE_CONTROL"]
    neg_ok = sum(1 for r in neg if r["passed"])
    by_group = defaultdict(lambda: {"total": 0, "passed": 0})
    for r in RESULTS:
        by_group[r["group"]]["total"] += 1
        if r["passed"]:
            by_group[r["group"]]["passed"] += 1

    findings_covered = {k: [r["id"] for r in RESULTS if k in r["finding"]] for k in
                        ("C1R21-N01", "C1R21-N02", "C1R21-N03", "C1R21-N04")}

    static_ok = not failed
    normal_reachable = all(_ce("R4-CE-01")["computed_output"]["blocked"] is False and _ce("R4-CE-02")["computed_output"]["blocked"] is False for _ in [0])
    ce_all = ce_doc["summary"]["all_pass"]
    gate = "PASS" if (static_ok and normal_reachable and ce_all) else "FAIL"

    result = {
        "record_type": "IAAS_C1_R2_2_INTEGRATED_VERIFICATION_RESULT",
        "schema": "iaas-c1-r2-2.verification-result.1",
        "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.2",
        "case_id": "IAAS-C1-REMEDIATION-DESIGN-PILOT-023",
        "source_round": 4,
        "run_at_kst": run_at,
        "verifier": {"file": "verify_r2_2_integrated.py", "sha256": sha256_file(os.path.abspath(__file__)), "bytes": os.path.getsize(os.path.abspath(__file__))},
        "workspace_root": WS,
        "r2_originals_roots": {"R2A": os.path.relpath(R2A, WS), "R2B": os.path.relpath(R2B, WS), "R2C": os.path.relpath(R2C, WS)},
        "r2_1_baseline_root": os.path.relpath(R21, WS),
        "reachability_summary": {
            "STATIC_STRUCTURE_CHECKS": "PASS" if static_ok else "FAIL",
            "NORMAL_FIRST_ENTRY_REACHABLE": _ce("R4-CE-01")["computed_output"]["blocked"] is False,
            "NORMAL_FIRST_DISPATCH_REACHABLE": _ce("R4-CE-02")["computed_output"]["blocked"] is False,
            "NORMAL_PATH_REACHABLE": normal_reachable,
            "R4_CE_ALL_PASS": ce_all,
            "gate_rule": "gate PASS iff STATIC_STRUCTURE_CHECKS==PASS AND NORMAL_PATH_REACHABLE==true AND R4_CE_ALL_PASS==true",
        },
        "summary": {
            "total_checks": len(RESULTS), "passed": passed, "failed": len(failed), "failed_ids": failed,
            "positive_controls": len(RESULTS) - len(neg), "negative_controls": len(neg), "negative_controls_detected": neg_ok,
            "groups": dict(by_group),
            "gate_result": gate,
            "findings_checks": findings_covered,
            "r4_ce_summary": ce_doc["summary"],
            "truth_table_summary": tt_doc["summary"],
        },
        "patched_views": {
            "r2_1_views": {p: {"recorded_sha256": v["recorded_sha256"], "computed_sha256": v["computed_sha256"],
                               "bytes": v["computed_bytes"], "view_ok": v["view_ok"]} for p, v in ctx["r21_view_info"].items()},
            "r2_2_cumulative_views": {p: {"base_r2_1_view_sha256": v["base_r2_1_view_sha256"], "recorded_sha256": v["recorded_sha256"],
                                          "computed_sha256": v["computed_sha256"], "bytes": v["computed_bytes"], "view_ok": v["view_ok"]} for p, v in ctx["r22_view_info"].items()},
        },
        "checks": RESULTS,
        "boundary": {"approval_issued": False, "real_execution_layer_ready": False, "pre_a": "NOT_RUN", "hk_d7": "NOT_ISSUED",
                     "real_product_663": "NOT_RUN", "execution": "BLOCKED", "d03_isolated": True, "d03_mixed": False, "iaas_only": True},
        "notes": [
            "모든 판정은 R2 원본 3폴더(읽기 전용)·R2.1 산출물(읽기 전용)·R2.2 계약/패치/픽스처를 읽어 계산했다. 결과값을 소스에 하드코딩하지 않는다.",
            "상태 기반 평가(R4-CE-01~12)는 계약의 state_evaluation_rules·사유별 payload 제약·적용 뷰 원소를 데이터로 읽어 계산했다.",
            "음성 대조(*-NEG-*)는 알려진 결함 모델(R2.1 규칙·R2.1 적용 뷰·변조 계약)에서 검출기가 실제로 결함을 찾아내는지 확인한다.",
            "R2.1 48검사·음성 9/9는 R2.1 산출물을 임시 사본으로 복사해 verify_r2_1_integrated.py를 재실행해 확인했다(R2.1 원본 무수정).",
            "이 검사기는 설계·정적·상태 계산 검사다. 실제 조직·자격·PRE-A·제품 실행은 수행하지 않는다.",
        ],
    }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
        f.write("\n")

    print("SUMMARY total=%d passed=%d failed=%d negative_controls=%d/%d gate=%s" % (
        len(RESULTS), passed, len(failed), neg_ok, len(neg), gate))
    print("REACHABILITY static=%s normal_first_entry=%s normal_first_dispatch=%s r4_ce_all_pass=%s" % (
        result["reachability_summary"]["STATIC_STRUCTURE_CHECKS"],
        result["reachability_summary"]["NORMAL_FIRST_ENTRY_REACHABLE"],
        result["reachability_summary"]["NORMAL_FIRST_DISPATCH_REACHABLE"],
        result["reachability_summary"]["R4_CE_ALL_PASS"]))
    for r in RESULTS:
        print("%-8s %-4s %-22s %s | %s" % (r["id"], "OK" if r["passed"] else "FAIL", r["group"], r["kind"][:4], r["description"]))
        if not r["passed"]:
            print("    actual:", json.dumps(r["actual"], ensure_ascii=False)[:600])
    return 0 if gate == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
