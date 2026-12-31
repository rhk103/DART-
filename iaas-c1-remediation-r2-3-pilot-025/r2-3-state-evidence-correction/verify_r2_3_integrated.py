#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
IAAS-C1-REMEDIATION-DESIGN-01-R2.3 — 제한적 상태검증 정정 통합 검사기 (단일).

R5(N01~N05) 직접 반례 R5-CE-01~10 + R4-CE-01~12 재검증 + R2.2 53/53·R2.1 48/48 회귀를
한 번에 계산한다.

  · R2 원본 3폴더(78파일)·R2.1 산출물(31파일)·R2.2 산출물(32파일)은 읽기 전용이며 무변경이다.
  · 상태 기반 평가: 계약의 state_evaluation_rules를 입력 상태에 적용해 판정을 계산한다.
  · N01: 입력 스키마 선검증 + 효과 기록 3상태(PRESENT/ABSENT_VERIFIED/UNKNOWN) — 미관측은 UNKNOWN, BLOCKED.
  · N02: S04→S09 연결 합성 경로와 Phase-2 소비 상태 보존, 합성 전이 횟수 ↔ 실제 외부 부작용 분리.
  · N03: PRE_FINAL 순번·허용 plan_state·종결 범위 영수증 완전성·overall 전수 확인.
  · N04: ES04 존재와 내용 검증 성공(verdict PASS) 분리.
  · N05: 재열람 (ledger_instance_id, anchor_seq) 복합 신원 대조, 교차 원장 거부.
  · 기존 잘못된 양성(R4-CE-02 R2.2 입력, PRE_FINAL R2.2 fixture 등)은 음성 대조로 보존한다.

사용: python3 verify_r2_3_integrated.py [--out evidence/verification-result.json]
재실행 시 기본 출력 경로를 덮어쓰지 않으려면 --out /tmp/... 처럼 별도 경로를 지정한다.
"""
import argparse
import copy
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
KST = timezone(timedelta(hours=9))


def find_workspace():
    cand = os.path.abspath(os.path.join(HERE, "..", ".."))
    if os.path.isdir(os.path.join(cand, "downloads")):
        return cand
    cand2 = os.path.abspath(os.path.join(HERE, ".."))
    if os.path.isdir(os.path.join(cand2, "downloads")):
        return cand2
    return "/workspace"


WS = find_workspace()
DL = os.path.join(WS, "downloads")
R2A = os.path.join(DL, "iaas-c1-r2-a-sequence-ledger-20261231")
R2B = os.path.join(DL, "iaas-c1-r2-b-auth-binding-20261231")
R2C = os.path.join(DL, "iaas-c1-r2-c-manifest-prea-20261231")
R21 = os.path.join(DL, "iaas-c1-r2-1-integrated-correction-20261231")
R22 = os.path.join(DL, "iaas-c1-r2-2-entry-evidence-correction-20261231")

R23_CONTRACTS = [
    "c1-r2-3-state-input-completeness-contract.json",
    "c1-r2-3-connected-synthetic-path-contract.json",
    "c1-r2-3-anchor-prefinal-receipt-ledger-binding-contract.json",
    "c1-r2-3-es04-verification-state-contract.json",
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


def _load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_legacy22():
    """R2.2 게시 검사기(읽기 전용) — 결함 재현(음성 대조)용으로만 사용한다."""
    return _load_module("verify_r2_2_integrated_legacy", os.path.join(R22, "verify_r2_2_integrated.py"))


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def _nonempty_str(v):
    return isinstance(v, str) and len(v.strip()) > 0


ZERO_EXTERNAL = {"crr_created": 0, "approval_consumed": 0, "eol_created": 0, "product_dispatched": 0,
                 "auto_reconsume": 0, "auto_resume": 0}
ZERO_SYNTH = {"crr_created": 0, "approval_consumed": 0, "a1_fixed": 0, "eol_created": 0, "candidate1_dispatched": 0}
P1_EFFECT_KEYS = ["crr_present", "cro_present", "consumption_record_present", "a1_present"]
P2_EFFECT_KEYS = ["crr_present", "cro_present", "consumption_record_present", "a1_present", "eol_present", "dispatch_record_present"]
P2_ATOM_KEYS = [
    "CURRENT_EXECUTION_ENVIRONMENT_REVALIDATED", "PROTECTION_READY", "NETWORK_BOUNDARY_READY", "RESOURCE_ENFORCEMENT_READY",
    "EXECUTOR_INDEPENDENCE_VERIFIED", "DESIGNATED_PHASE2_EXECUTOR_MATCHES", "EXECUTION_OWNERSHIP_FREE_OR_HELD_BY_THIS_RUN",
    "NO_REVOCATION_OR_EXPIRY_AT_DISPATCH", "EXECUTION_PLAN_BINDING_MATCHES_A1", "NO_OTHER_DISPATCH_BLOCKERS", "INV_D03",
    "HK_PHASE2_START_AUTHORIZATION_MATCHES", "COMMON_REPO_INDEPENDENT_FRESHNESS_CONFIRMED",
]


# ----------------------------------------------------------------- state input schema validation (N01)
def validate_state_input(state, contract):
    """원자 술어 계산보다 먼저 상태 입력 스키마를 검증한다. 반환: (input_errors, unknown_fields)."""
    sch = contract["state_input_schema"]
    errs = []
    if not isinstance(state, dict):
        return ["state_not_object"], ["*"]
    point = state.get("evaluation_point")
    if point not in sch["evaluation_point_enum"]:
        errs.append("missing_or_invalid:evaluation_point")
        point = None
    for k in sch["required_top_level_keys"]:
        if k not in state:
            errs.append("missing_top_level:" + k)
    # current_run
    if "current_run" in state:
        cur = state.get("current_run")
        if not isinstance(cur, dict):
            errs.append("invalid:current_run")
        else:
            if not _nonempty_str(cur.get("run_id")):
                errs.append("missing_current_run:run_id" if "run_id" not in cur else "invalid_current_run:run_id")
            if "run_attempt" not in cur:
                errs.append("missing_current_run:run_attempt")
            elif not (_is_int(cur.get("run_attempt")) and cur.get("run_attempt") >= 1):
                errs.append("invalid_current_run:run_attempt")
    # context
    if "context" in state:
        ctx = state.get("context")
        if not isinstance(ctx, dict):
            errs.append("invalid:context")
        elif point:
            for k in sch["context_required_keys"][point]:
                if k not in ctx or ctx.get(k) is None:
                    errs.append("missing_context:" + k)
                elif k == "ownership_epoch":
                    if not (_is_int(ctx.get(k)) and ctx.get(k) >= 1):
                        errs.append("invalid_context:ownership_epoch")
                elif not isinstance(ctx.get(k), str):
                    errs.append("invalid_context:" + k)
                elif not ctx.get(k).strip():
                    errs.append("empty_context:" + k)
    # common_repo
    if "common_repo" in state:
        cr = state.get("common_repo")
        if not isinstance(cr, dict):
            errs.append("invalid:common_repo")
        else:
            for k in sch["common_repo_required_keys"]:
                if k not in cr:
                    errs.append("missing_common_repo:" + k)
            if "readable" in cr and not isinstance(cr.get("readable"), bool):
                errs.append("invalid_common_repo:readable")
            if "refs" in cr and not isinstance(cr.get("refs"), dict):
                errs.append("invalid_common_repo:refs")
    # recovery_status (no NORMAL default)
    if "recovery_status" not in state:
        errs.append("missing_recovery_status")
    elif state.get("recovery_status") not in sch["recovery_status_allowed_values"]:
        errs.append("invalid_recovery_status")
    # hsa_record: key required; null = explicit absence (not an input error); dict ok; other invalid
    if "hsa_record" in state:
        hr = state.get("hsa_record")
        if hr is not None and not isinstance(hr, dict):
            errs.append("invalid:hsa_record")
        elif isinstance(hr, dict) and point:
            snap = hr.get("prestart_common_repo_ref_snapshot")
            if not isinstance(snap, dict):
                errs.append("invalid_hsa_record:prestart_common_repo_ref_snapshot")
            else:
                need = ["crr_absent_for_approval"] if point == "S04_ENTRY" else ["eol_absent_for_execution", "dispatch_record_absent_for_execution"]
                for k in need:
                    if k not in snap:
                        errs.append("missing_snapshot_flag:" + k)
                    elif not isinstance(snap.get(k), bool):
                        errs.append("invalid_snapshot_flag:" + k)
                if "a1_absent_for_execution" in snap and not isinstance(snap.get("a1_absent_for_execution"), bool):
                    errs.append("invalid_snapshot_flag:a1_absent_for_execution")
                if "captured_at_utc" not in snap or not _nonempty_str(snap.get("captured_at_utc")):
                    errs.append("missing_snapshot:captured_at_utc")
    # hsa_registry
    if "hsa_registry" in state:
        reg = state.get("hsa_registry")
        if not isinstance(reg, dict):
            errs.append("invalid:hsa_registry")
        else:
            for k in sch["hsa_registry_required_keys"]:
                if k not in reg:
                    errs.append("missing_hsa_registry:" + k)
            for k in ("readable", "complete"):
                if k in reg and not isinstance(reg.get(k), bool):
                    errs.append("invalid_hsa_registry:" + k)
            for k in ("start_authorizations_for_subject", "recovery_authorizations_for_subject"):
                if k in reg and not isinstance(reg.get(k), list):
                    errs.append("invalid_hsa_registry:" + k)
    # anchors
    if "anchors" in state:
        anc = state.get("anchors")
        if not isinstance(anc, dict):
            errs.append("invalid:anchors")
        else:
            for k in sch["anchors_required_keys"]:
                if k not in anc:
                    errs.append("missing_anchors:" + k)
            for k in ("readable", "complete"):
                if k in anc and not isinstance(anc.get(k), bool):
                    errs.append("invalid_anchors:" + k)
            if "records" in anc and not isinstance(anc.get("records"), list):
                errs.append("invalid_anchors:records")
    # effects (3-state: boolean only)
    if "effects" not in state:
        errs.append("missing_effects")
    elif not isinstance(state.get("effects"), dict):
        errs.append("invalid_effects")
    elif point:
        eff = state["effects"]
        for k in sch["effects_contract"]["required_effect_keys"][point]:
            if k not in eff:
                errs.append("missing_effect:" + k)
            elif not isinstance(eff.get(k), bool):
                errs.append("invalid_effect_type:" + k)
    unknown_fields = sorted(set(e.split(":", 1)[1] if ":" in e else e for e in errs))
    return errs, unknown_fields


def classify_effects(state, point, contract):
    """효과 기록 3상태 분류: PRESENT(true) / ABSENT_VERIFIED(false) / UNKNOWN(그 외 전부). point ∈ S04_ENTRY/S08_ENTRY."""
    eff = state.get("effects") if isinstance(state, dict) else None
    keys = contract["state_input_schema"]["effects_contract"]["required_effect_keys"].get(point, [])
    out = {}
    for k in keys:
        if isinstance(eff, dict) and k in eff:
            v = eff[k]
            if v is True:
                out[k] = "PRESENT"
            elif v is False:
                out[k] = "ABSENT_VERIFIED"
            else:
                out[k] = "UNKNOWN"
        else:
            out[k] = "UNKNOWN"
    return out


# ----------------------------------------------------------------- predicates / entry state evaluator (R2.3)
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


def _binding_match(state):
    """S08 소비 결합 일치: effects.consumption_binding ↔ context ↔ A1 앵커."""
    eff = state.get("effects") if isinstance(state.get("effects"), dict) else {}
    b = eff.get("consumption_binding")
    ctx = state.get("context") if isinstance(state.get("context"), dict) else {}
    anc = state.get("anchors") if isinstance(state.get("anchors"), dict) else {}
    if not isinstance(b, dict):
        return False
    for k in ("approval_record_id", "execution_id", "consumption_request_id", "cro_record_sha256"):
        if not _nonempty_str(b.get(k)):
            return False
    if not _is_int(b.get("a1_anchor_seq")):
        return False
    if b.get("approval_record_id") != ctx.get("approval_record_id"):
        return False
    if b.get("execution_id") != ctx.get("execution_id"):
        return False
    a1s = [a for a in (anc.get("records") or []) if isinstance(a, dict)
           and a.get("anchor_kind") == "A1_CONSUMPTION_OWNERSHIP"
           and a.get("references_execution_id") == ctx.get("execution_id")]
    for a in a1s:
        if (a.get("anchor_seq") == b.get("a1_anchor_seq")
                and a.get("bound_consumption_request_id") == b.get("consumption_request_id")
                and a.get("bound_approval_record_id") == b.get("approval_record_id")):
            return True
    return False


def compute_predicates_r2_3(state, contract):
    input_errors, unknown_fields = validate_state_input(state, contract)
    point = state.get("evaluation_point") if isinstance(state, dict) else None
    phase = "P1" if point == "S04_ENTRY" else ("P2" if point == "S08_ENTRY" else None)
    run = state.get("current_run") if isinstance(state.get("current_run"), dict) else {}
    ctx = state.get("context") if isinstance(state.get("context"), dict) else {}
    common = state.get("common_repo") if isinstance(state.get("common_repo"), dict) else {}
    reg = state.get("hsa_registry") if isinstance(state.get("hsa_registry"), dict) else {}
    anc = state.get("anchors") if isinstance(state.get("anchors"), dict) else {}
    eff = state.get("effects") if isinstance(state.get("effects"), dict) else {}
    hsa = state.get("hsa_record") if isinstance(state.get("hsa_record"), dict) else None
    present = isinstance(hsa, dict)

    preds = {}
    preds["REQUIRED_STATE_INPUT_UNKNOWN"] = len(input_errors) > 0
    preds["HSA_PRESENT"] = bool(present)
    rs = state.get("recovery_status") if isinstance(state, dict) else None
    allowed_rs = contract["state_input_schema"]["recovery_status_allowed_values"]
    preds["RECOVERY_STATUS_NOT_NORMAL"] = bool(isinstance(rs, str) and rs in allowed_rs and rs != "NORMAL")

    effect_state = classify_effects(state, point, contract)

    errors = []
    if not common.get("readable", False):
        errors.append("COMMON_REPO_UNREADABLE")
    if not present:
        errors.append("HSA_RECORD_ABSENT")
    if not reg.get("readable", False):
        errors.append("HSA_REGISTRY_UNREADABLE")
    if not anc.get("readable", False):
        errors.append("ANCHORS_UNREADABLE")
    if present and phase:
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
    a1_anchors = [a for a in (anc.get("records") or []) if isinstance(a, dict)
                  and a.get("anchor_kind") == "A1_CONSUMPTION_OWNERSHIP"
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
    regs = [r for r in (reg.get("start_authorizations_for_subject") or []) if isinstance(r, dict) and r.get(subject_key) == subject_val]
    recov = [r for r in (reg.get("recovery_authorizations_for_subject") or []) if isinstance(r, dict) and r.get(subject_key) == subject_val]
    registry_complete = bool(reg.get("complete", False))
    sole = (registry_complete and len(regs) == 1 and regs[0].get("start_authorization_seq") == 1
            and id_match(regs[0]) and len(recov) == 0
            and regs[0].get("bound_run_identity") == (hsa or {}).get("bound_run_identity")
            and regs[0].get("start_authorization_seq") == (hsa or {}).get("start_authorization_seq"))
    preds["SOLE_FIRST_AUTHORIZATION"] = bool(sole)

    ref_anchors_all = [a for a in (anc.get("records") or []) if isinstance(a, dict) and a.get("references_execution_id") == ctx.get("execution_id")]
    if phase == "P1":
        prior_anchor = len(ref_anchors_all) > 0
    else:
        prior_anchor = any(a.get("anchor_kind") in ("A2_EXECUTION_PROGRESS", "A3_FINAL")
                           or a.get("checkpoint_reason") == "RECOVERY_RESOLUTION" for a in ref_anchors_all)

    # ---- effect tri-state derived booleans
    if phase == "P1":
        crr, cro, cons, a1 = (effect_state.get(k, "UNKNOWN") for k in P1_EFFECT_KEYS)
        effect_absent = all(effect_state.get(k) == "ABSENT_VERIFIED" for k in P1_EFFECT_KEYS)
        effect_all = all(effect_state.get(k) == "PRESENT" for k in P1_EFFECT_KEYS)
        in_doubt = (crr == "PRESENT") and not effect_all and all(effect_state.get(k) in ("PRESENT", "ABSENT_VERIFIED") for k in P1_EFFECT_KEYS)
        eol_present = False
        dispatch_present = False
    elif phase == "P2":
        effect_absent = (effect_state.get("eol_present") == "ABSENT_VERIFIED" and effect_state.get("dispatch_record_present") == "ABSENT_VERIFIED")
        effect_all = False
        in_doubt = False
        eol_present = effect_state.get("eol_present") == "PRESENT"
        dispatch_present = effect_state.get("dispatch_record_present") == "PRESENT"
    else:
        effect_absent = effect_all = in_doubt = eol_present = dispatch_present = False
    preds["EFFECT_ABSENT"] = bool(effect_absent)
    preds["EFFECT_ALL_CONFIRMED"] = bool(effect_all)
    preds["IN_DOUBT"] = bool(in_doubt)
    preds["EOL_PRESENT"] = bool(eol_present)
    preds["DISPATCH_PRESENT"] = bool(dispatch_present)

    flag_ok = True
    if present and isinstance(snap, dict) and phase:
        if phase == "P1":
            flag_ok = snap.get("crr_absent_for_approval") is True
            if snap.get("a1_absent_for_execution") is False:
                flag_ok = False
        else:
            flag_ok = (snap.get("eol_absent_for_execution") is True
                       and snap.get("dispatch_record_absent_for_execution") is True)
    elif present and isinstance(snap, dict) and phase is None:
        flag_ok = False
    prior_registry = registry_complete and (len(regs) > 1 or any((r.get("start_authorization_seq") or 0) > 1 for r in regs) or len(recov) > 0)
    prior_anchor_ev = bool(anc.get("complete", False)) and prior_anchor
    snapshot_prior_ev = bool(present and isinstance(snap, dict) and not flag_ok)
    preds["PRIOR_ATTEMPT_EVIDENCE"] = bool(prior_registry or prior_anchor_ev or snapshot_prior_ev)

    if phase == "P1":
        ctx_match = (present and hsa.get("approval_record_id") == ctx.get("approval_record_id")
                     and hsa.get("execution_id") == ctx.get("execution_id")
                     and hsa.get("execution_plan_sha256") == ctx.get("execution_plan_sha256"))
    elif phase == "P2":
        ctx_match = (present and hsa.get("execution_id") == ctx.get("execution_id")
                     and hsa.get("execution_plan_sha256") == ctx.get("execution_plan_sha256")
                     and hsa.get("ownership_epoch") == ctx.get("ownership_epoch")
                     and "bound_a1_ref" in ctx and hsa.get("bound_a1_ref") == ctx.get("bound_a1_ref"))
    else:
        ctx_match = False
    fep = {
        "FEP-01": bool(present and preds["RUN_IDENTITY_PAIR_MATCHES"] and ctx_match and hsa.get("start_authorization_seq") is not None),
        "FEP-02": preds["SOLE_FIRST_AUTHORIZATION"],
        "FEP-03": bool(present and isinstance(snap, dict) and not violation and flag_ok and snap.get("captured_at_utc") is not None),
        "FEP-04": effect_absent,
        "FEP-05": bool(anc.get("complete", False) and not prior_anchor),
        "FEP-06": pair_unit,
    }
    comp_key = "FIRST_ENTRY_CONFIRMED_P1" if phase == "P1" else "FIRST_ENTRY_CONFIRMED_P2"
    comp_list = contract["first_entry_proof"]["composite"][comp_key]["all_of"] if phase else []
    first_confirmed = bool(phase) and all(True if item == "always_true" else bool(fep.get(item, False)) for item in comp_list)
    preds["FIRST_ENTRY_CONFIRMED"] = bool(present and first_confirmed and not preds["REQUIRED_STATE_INPUT_UNKNOWN"])
    preds["NOT_FIRST_ENTRY_CONFIRMED"] = not preds["FIRST_ENTRY_CONFIRMED"]
    preds["FIRST_ENTRY_INDETERMINATE"] = bool(
        present and preds["RUN_IDENTITY_PAIR_MATCHES"] and not violation and effect_absent
        and not preds["FIRST_ENTRY_CONFIRMED"] and not preds["PRIOR_ATTEMPT_EVIDENCE"])

    if phase == "P2":
        other = [r for r in regs if r.get("bound_run_identity") != (hsa or {}).get("bound_run_identity")]
        preds["HSA_CONFLICT"] = bool(registry_complete and present and len(other) > 0)
    else:
        preds["HSA_CONFLICT"] = False

    # consumption binding (S08_ENTRY)
    if phase == "P2":
        cons_present = all(effect_state.get(k) == "PRESENT" for k in ("crr_present", "cro_present", "consumption_record_present", "a1_present"))
        preds["CONSUMPTION_BINDING_CONFIRMED"] = bool(cons_present and _binding_match(state))
    else:
        preds["CONSUMPTION_BINDING_CONFIRMED"] = False
    preds["NOT_CONSUMPTION_BINDING_CONFIRMED"] = not preds["CONSUMPTION_BINDING_CONFIRMED"]

    info = {"evidence_errors": errors, "input_errors": input_errors, "unknown_fields": unknown_fields,
            "fep": fep, "effect_state": effect_state,
            "sole_first_authorization": bool(sole),
            "prior_attempt_evidence": preds["PRIOR_ATTEMPT_EVIDENCE"], "snapshot_ancestry_violated": violation,
            "identity_unit": unit,
            "a1_anchor_present": len(a1_anchors) > 0,
            "consumption_evidence_conflict": bool(phase == "P2" and effect_state.get("crr_present") == "ABSENT_VERIFIED"
                                                    and effect_state.get("cro_present") == "ABSENT_VERIFIED"
                                                    and effect_state.get("consumption_record_present") == "ABSENT_VERIFIED"
                                                    and (len(a1_anchors) > 0 or effect_state.get("a1_present") == "PRESENT"))}
    return preds, info


def derive_consumption_state(point, effect_state, preds, proceed, a1_anchor_present):
    """증거에서만 소비 상태를 계산한다(decision과 독립). Phase-2는 NOT_CONSUMED 계열을 출력하지 않는다."""
    keys = ("crr_present", "cro_present", "consumption_record_present")
    st = [effect_state.get(k, "UNKNOWN") for k in keys]
    qual = []
    if point == "S04_ENTRY":
        if "UNKNOWN" in st:
            return "UNKNOWN", "EFFECT_STATE_UNKNOWN", ["PHASE1"]
        if all(x == "PRESENT" for x in st):
            q = ["PHASE1"]
            if not proceed:
                q.append("BLOCKED")
            return "CONSUMED_CONFIRMED", "CONSUMPTION_RECORDS_PRESENT", q
        if all(x == "ABSENT_VERIFIED" for x in st):
            q = ["PHASE1"]
            if proceed:
                q.append("FIRST_ENTRY_PROCEED")
            else:
                q.append("BLOCKED")
                if preds.get("PRIOR_ATTEMPT_EVIDENCE"):
                    q.append("PRIOR_ATTEMPT_EVIDENCE_ABSENCE_MAY_BE_REPO_LOSS")
            return "NOT_CONSUMED", "CONSUMPTION_RECORDS_EXPLICIT_ABSENT", q
        return "UNKNOWN", "PARTIAL_CONSUMPTION_EVIDENCE", ["PHASE1"]
    if point == "S08_ENTRY":
        anchor_ev = bool(a1_anchor_present or effect_state.get("a1_present") == "PRESENT")
        if "UNKNOWN" in st:
            return "UNKNOWN", "EFFECT_STATE_UNKNOWN", ["PHASE2"]
        if all(x == "PRESENT" for x in st):
            q = ["PHASE2"]
            if not proceed:
                q.append("BLOCKED_CONSUMPTION_PRESERVED")
            return "CONSUMED_CONFIRMED", "CONSUMPTION_RECORDS_PRESENT", q
        if all(x == "ABSENT_VERIFIED" for x in st):
            if anchor_ev:
                return "CONSUMED_CONFIRMED_BY_ANCHOR", "A1_ANCHOR_INDEPENDENT_EVIDENCE", ["PHASE2", "CONSUMPTION_EVIDENCE_CONFLICT"]
            return "UNKNOWN", "CONSUMPTION_EVIDENCE_ABSENT_WITHOUT_ANCHOR", ["PHASE2"]
        return "UNKNOWN", "PARTIAL_CONSUMPTION_EVIDENCE", ["PHASE2"]
    return "UNKNOWN", "EVALUATION_POINT_INVALID", []


def evaluate_entry_state_r2_3(state, contract):
    point = state.get("evaluation_point") if isinstance(state, dict) else None
    preds, info = compute_predicates_r2_3(state, contract)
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
    codes = list(info["input_errors"]) + list(info["evidence_errors"])
    for sc in matched.get("secondary_codes", []) or []:
        if preds.get(sc["when"]):
            codes.append(sc["code"])
    if blocked and matched["rule_id"] not in ("DER-06_R2_2", "DER-15_R2_3"):
        if preds.get("PRIOR_ATTEMPT_EVIDENCE"):
            codes.append("PRIOR_ATTEMPT_EVIDENCE")
    proceed_key = "s05_allowed" if point == "S04_ENTRY" else "eol_creation_allowed"
    cons_state, cons_basis, cons_qual = derive_consumption_state(
        point, info["effect_state"], preds, proceed, info["a1_anchor_present"])
    out = {
        "evaluation_point": point,
        "matched_rule_id": matched["rule_id"],
        "derived_state": matched["state"],
        "decision": decision,
        "blocked": blocked,
        "proceed": proceed,
        proceed_key: proceed if point in ("S04_ENTRY", "S08_ENTRY") else False,
        "effect_expected": not proceed,
        "start_authorized": bool(preds.get("EVIDENCE_READABLE") and preds.get("RUN_IDENTITY_PAIR_MATCHES")),
        "first_entry_confirmed": bool(preds.get("FIRST_ENTRY_CONFIRMED")),
        "consumption_binding_confirmed": bool(preds.get("CONSUMPTION_BINDING_CONFIRMED")),
        "effect_confirmed": bool(preds.get("EFFECT_ALL_CONFIRMED") or preds.get("EOL_PRESENT") or preds.get("DISPATCH_PRESENT")),
        "effect_state": info["effect_state"],
        "effect_absent": bool(preds.get("EFFECT_ABSENT")),
        "input_errors": info["input_errors"],
        "unknown_fields": info["unknown_fields"],
        "evidence_errors": info["evidence_errors"],
        "required_state_input_complete": not preds.get("REQUIRED_STATE_INPUT_UNKNOWN"),
        "reason_codes": sorted(set(codes)),
        "fep_results": info["fep"],
        "identity_unit": info["identity_unit"],
        "rules_considered": rule_order,
        "consumption_state": cons_state,
        "consumption_state_basis": cons_basis,
        "consumption_state_qualifiers": cons_qual,
        "consumption_evidence_conflict": info["consumption_evidence_conflict"],
        "approval_must_not_become_unconsumed": True,
        "full_dispatch_eligibility": "NOT_EVALUATED_ENTRY_ONLY",
        "external_side_effects_actual": dict(ZERO_EXTERNAL),
        "synthetic_state_transitions": dict(ZERO_SYNTH),
        "side_effects": dict(ZERO_EXTERNAL),
        "reuse_state": "REUSE_FORBIDDEN" if blocked else "NOT_APPLICABLE",
        "auto_resume_state": "DISABLED",
        "auto_reuse_gate_result": "BLOCKED" if blocked else "PROCEED",
    }
    return out


# ----------------------------------------------------------------- eligibility evaluator (N04)
ES04_REQUIRED_KEYS = ["present", "readable", "binding_matches", "verdict", "fresh"]
ES04_VERDICTS = ["PASS", "FAIL", "UNKNOWN"]


def _classify_es04(entry):
    """반환: (state, present_state). state ∈ VERIFIED_PASS/ABSENT/PRESENT_VERIFICATION_FAILED/UNKNOWN."""
    if entry is None:
        return "UNKNOWN", "UNKNOWN"
    if isinstance(entry, bool):
        # R2.2 형식: present 불리언만 주장 -> 해당 불리언은 '생산됨(confirmed)'으로 보되 verdict=UNKNOWN(미검증)
        return ("UNKNOWN", "PRESENT") if entry else ("ABSENT", "ABSENT")
    if not isinstance(entry, dict):
        return "UNKNOWN", "UNKNOWN"
    if any(k not in entry or entry.get(k) is None for k in ES04_REQUIRED_KEYS):
        # 형식 불완전. present=false가 명시돼 있으면 ABSENT로 볼 수 있으나, 누락은 UNKNOWN
        if entry.get("present") is False and "present" in entry:
            return "ABSENT", "ABSENT"
        return "UNKNOWN", "UNKNOWN"
    p, r, b, v, f = entry.get("present"), entry.get("readable"), entry.get("binding_matches"), entry.get("verdict"), entry.get("fresh")
    if not isinstance(p, bool) or not isinstance(r, bool) or not isinstance(b, bool) or not isinstance(f, bool) or v not in ES04_VERDICTS:
        return "UNKNOWN", "UNKNOWN"
    if p is False:
        return "ABSENT", "ABSENT"
    if v == "PASS" and r is True and b is True and f is True:
        return "VERIFIED_PASS", "PRESENT"
    if v == "FAIL" or r is False or b is False or f is False:
        return "PRESENT_VERIFICATION_FAILED", "PRESENT"
    return "UNKNOWN", "PRESENT"


def evaluate_consumption_eligibility_r2_3(state, elig_view, contract):
    es_keys = contract["es04_evidence_ids"]
    cred = state.get("credential_issued") is True
    structured = state.get("es04_evidence") if isinstance(state.get("es04_evidence"), dict) else None
    legacy = state.get("es04_evidence_present") if isinstance(state.get("es04_evidence_present"), dict) else None
    es_state = {}
    present_state = {}
    for k in es_keys:
        if structured is not None and k in structured:
            st, ps = _classify_es04(structured.get(k))
        elif legacy is not None and k in legacy:
            st, ps = _classify_es04(legacy.get(k))
        else:
            st, ps = "UNKNOWN", "UNKNOWN"
        es_state[k] = st
        present_state[k] = ps
    evidence_produced = bool(cred and all(present_state[k] == "PRESENT" for k in es_keys))
    verified = bool(cred and all(es_state[k] == "VERIFIED_PASS" for k in es_keys))
    atoms = dict(state.get("atoms", {})) if isinstance(state.get("atoms"), dict) else {}
    atoms["POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED"] = verified
    if "first_entry_confirmed" in state:
        atoms["CONSUMPTION_FIRST_ENTRY_CONFIRMED"] = bool(state["first_entry_confirmed"])
    required = elig_view["CONSUMPTION_ELIGIBLE"]["all_of"]
    missing_atoms = [a for a in required if a not in atoms]
    false_atoms = [a for a in required if a in atoms and atoms.get(a) is not True]
    eligible = (len(false_atoms) == 0) and not missing_atoms
    reasons = []
    if not cred:
        reasons.append("CREDENTIAL_NOT_ISSUED")
    if not evidence_produced and cred:
        if any(present_state[k] == "ABSENT" for k in es_keys):
            reasons.append("S04_G1_EVIDENCE_INCOMPLETE")
        elif any(present_state[k] == "UNKNOWN" for k in es_keys):
            reasons.append("S04_G1_EVIDENCE_INCOMPLETE")
    if evidence_produced and not verified:
        if any(es_state[k] == "PRESENT_VERIFICATION_FAILED" for k in es_keys):
            reasons.append("S04_G1_VERIFICATION_FAILED")
        elif any(es_state[k] == "UNKNOWN" for k in es_keys):
            reasons.append("S04_G1_VERIFICATION_UNKNOWN")
    if not eligible and any(a != "POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED" and atoms.get(a) is not True for a in required):
        reasons.append("OTHER_ATOM_FALSE")
    return {
        "credential_issued": cred,
        "effective_permission_evidence_produced": evidence_produced,
        "POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED": verified,
        "es04_states": es_state,
        "es04_present_states": present_state,
        "es04_failed_ids": [k for k in es_keys if es_state[k] == "PRESENT_VERIFICATION_FAILED"],
        "es04_unknown_ids": [k for k in es_keys if es_state[k] == "UNKNOWN"],
        "es04_absent_ids": [k for k in es_keys if es_state[k] == "ABSENT"],
        "evaluated_atom_count": len(required),
        "false_atoms": false_atoms,
        "missing_atoms": missing_atoms,
        "CONSUMPTION_ELIGIBLE": bool(eligible),
        "CRR_CREATED": False,
        "APPROVAL_CONSUMED": False,
        "consumption_state": "NOT_REQUESTED" if not eligible else "ELIGIBLE_NOT_YET_CONSUMED",
        "reason_codes": reasons,
        "order_rule": contract["strict_order_chain"]["relation"],
        "external_side_effects_actual": dict(ZERO_EXTERNAL),
        "synthetic_state_transitions": dict(ZERO_SYNTH),
    }


# ----------------------------------------------------------------- dispatch eligibility (N02)
def evaluate_dispatch_eligibility_r2_3(state, elig_view, s08_result):
    atoms_view = elig_view["DISPATCH_ELIGIBLE"]["all_of"]
    ctx = state.get("context") if isinstance(state.get("context"), dict) else {}
    anc = state.get("anchors") if isinstance(state.get("anchors"), dict) else {}
    eff = state.get("effects") if isinstance(state.get("effects"), dict) else {}
    es = classify_effects(state, "S08_ENTRY", {"state_input_schema": {"effects_contract": {"required_effect_keys": {"S08_ENTRY": P2_EFFECT_KEYS}}}})
    a1_anchors = [a for a in (anc.get("records") or []) if isinstance(a, dict)
                  and a.get("anchor_kind") == "A1_CONSUMPTION_OWNERSHIP"
                  and a.get("references_execution_id") == ctx.get("execution_id")]
    binding_ok = _binding_match(state)
    cons_present = all(es.get(k) == "PRESENT" for k in ("crr_present", "cro_present", "consumption_record_present", "a1_present"))
    dynamic = {
        "PHASE2_FIRST_ENTRY_CONFIRMED": bool(s08_result.get("proceed") is True and s08_result.get("eol_creation_allowed") is True),
        "CONSUMPTION_ANCHOR_CONFIRMED": bool(len(a1_anchors) > 0 and es.get("a1_present") == "PRESENT"),
        "CONSUMPTION_CONFIRMED_R2_3": bool(cons_present and binding_ok),
        "CONSUMPTION_BINDING_MATCHES_ANCHOR": bool(binding_ok),
    }
    state_atoms = state.get("atoms") if isinstance(state.get("atoms"), dict) else {}
    values = {}
    missing, false_atoms = [], []
    for a in atoms_view:
        if a in dynamic:
            values[a] = dynamic[a]
        elif a in state_atoms and state_atoms.get(a) is not None:
            values[a] = bool(state_atoms.get(a))
        else:
            values[a] = "MISSING"
        if values[a] == "MISSING":
            missing.append(a)
        elif values[a] is not True:
            false_atoms.append(a)
    eligible = (not missing) and (not false_atoms)
    return {
        "DISPATCH_ELIGIBLE": bool(eligible),
        "atoms_total": len(atoms_view),
        "true_atoms": [a for a in atoms_view if values[a] is True],
        "false_atoms": false_atoms,
        "missing_atoms": missing,
        "atom_values": values,
        "reason_codes": (["NOT_ELIGIBLE_FALSE_ATOMS:" + ",".join(false_atoms)] if false_atoms else []) + (["NOT_ELIGIBLE_MISSING_ATOMS:" + ",".join(missing)] if missing else []),
    }


# ----------------------------------------------------------------- applied view checkers (inherited)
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


# ----------------------------------------------------------------- contract mutation helpers (defect models)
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


# ----------------------------------------------------------------- anchor A2 validator (N03/N05)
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


def _pre_final_checks(payload, spec23, codes, errors):
    """PRE_FINAL_ACCEPTANCE R2.3: 허용 plan_state·종결 범위 영수증 집합 비교."""
    def add(code, detail):
        codes.append(code)
        errors.append(detail)

    snapshot = payload.get("execution_state_snapshot")
    if not isinstance(snapshot, dict):
        add("PRE_FINAL_SCOPE_INCONSISTENT", "execution_state_snapshot_not_object")
        return
    for k in ("plan_state", "candidates_verified", "termination_mode", "terminal_candidates"):
        if k not in snapshot:
            add("PRE_FINAL_SCOPE_INCONSISTENT", "snapshot_missing:" + k)
    plan_state = snapshot.get("plan_state")
    if plan_state not in spec23["allowed_plan_states"]:
        add("PRE_FINAL_PLAN_STATE_NOT_ALLOWED", "plan_state=%r" % (plan_state,))
    mode = snapshot.get("termination_mode")
    if mode not in ("ALL_COMPLETE", "STOP_ON_FIRST_FAILURE"):
        add("PRE_FINAL_SCOPE_INCONSISTENT", "termination_mode=%r" % (mode,))

    # terminal candidates scope
    term = snapshot.get("terminal_candidates")
    scope = {}
    if not isinstance(term, list) or len(term) == 0:
        add("PRE_FINAL_SCOPE_INCONSISTENT", "terminal_candidates_missing_or_empty")
    else:
        for it in term:
            if not isinstance(it, dict) or not _is_int(it.get("order")) or not _nonempty_str(it.get("candidate_id")):
                add("PRE_FINAL_SCOPE_INCONSISTENT", "terminal_candidate_malformed")
                continue
            if it["order"] in scope:
                add("PRE_FINAL_SCOPE_INCONSISTENT", "terminal_candidate_duplicate_order:%s" % it["order"])
            scope[it["order"]] = it["candidate_id"]

    completed = payload.get("completed_candidates")
    cv = snapshot.get("candidates_verified")
    receipts = payload.get("latest_candidate_receipts")
    if not isinstance(receipts, list):
        add("PRE_FINAL_RECEIPTS_INCOMPLETE", "receipts_not_list")
        return
    if not _is_int(completed) or completed < 1:
        add("PRE_FINAL_SCOPE_INCONSISTENT", "completed_candidates=%r" % (completed,))
    if not _is_int(cv) or cv < 0:
        add("PRE_FINAL_SCOPE_INCONSISTENT", "candidates_verified=%r" % (cv,))

    # scope ordering rule: ALL_COMPLETE -> 1..completed ; STOP -> contiguous prefix 1..k
    if scope and _is_int(completed):
        orders = sorted(scope.keys())
        if orders != list(range(1, len(orders) + 1)):
            add("PRE_FINAL_SCOPE_INCONSISTENT", "terminal_scope_not_contiguous")
        if mode == "ALL_COMPLETE" and len(orders) != completed:
            add("PRE_FINAL_SCOPE_INCONSISTENT", "all_complete_scope_count_%d!=completed_%s" % (len(orders), completed))

    # receipts
    seen = {}
    for r in receipts:
        if not isinstance(r, dict):
            add("PRE_FINAL_RECEIPT_FIELD_MISSING", "receipt_not_object")
            continue
        if not _is_int(r.get("order")) or not _nonempty_str(r.get("candidate_id")) or not _nonempty_str(r.get("receipt_sha256")):
            add("PRE_FINAL_RECEIPT_FIELD_MISSING", "receipt_field_missing:%r" % (r.get("order"),))
            continue
        o = r["order"]
        if o in seen:
            add("PRE_FINAL_RECEIPT_DUPLICATE", "duplicate_order:%s" % o)
            continue
        seen[o] = r["candidate_id"]
    for o, cid in seen.items():
        if o not in scope:
            add("PRE_FINAL_RECEIPT_OUT_OF_SCOPE", "order_%s_not_in_terminal_scope" % o)
        elif scope[o] != cid:
            add("PRE_FINAL_RECEIPT_CANDIDATE_MISMATCH", "order_%s:%s!=%s" % (o, cid, scope[o]))
    missing_orders = sorted(set(scope.keys()) - set(seen.keys()))
    if missing_orders:
        add("PRE_FINAL_RECEIPTS_INCOMPLETE", "missing_orders:%s" % missing_orders)
    if _is_int(completed) and scope and len(scope) != completed:
        add("PRE_FINAL_SCOPE_INCONSISTENT", "scope_len_%d!=completed_%d" % (len(scope), completed))
    if _is_int(completed) and _is_int(cv) and cv != completed:
        add("PRE_FINAL_SCOPE_INCONSISTENT", "candidates_verified_%d!=completed_%d" % (cv, completed))
    if _is_int(completed) and len(receipts) != completed:
        add("PRE_FINAL_SCOPE_INCONSISTENT", "receipts_len_%d!=completed_%d" % (len(receipts), completed))


def validate_a2_payload_r2_3(payload, chain_state, n02_22, n03_23):
    a1 = bool(chain_state.get("a1_present_at_issuance"))
    reason = payload.get("checkpoint_reason")
    spec22 = n02_22["reason_required_payload"].get(reason)
    errors = []
    codes = []

    def add_code(code, detail):
        codes.append(code)
        errors.append(detail)

    if spec22 is None:
        add_code("UNKNOWN_REASON", "checkpoint_reason=%r" % (reason,))
        return {"payload_check": "INVALID", "payload_errors": errors, "codes": sorted(set(codes))}

    if reason == "PRE_FINAL_ACCEPTANCE":
        spec = n03_23["pre_final_acceptance_r2_3"]
    else:
        spec = spec22

    missing_common = [k for k in n02_22["a2_common_required"] if k not in payload]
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
        _pre_final_checks(payload, n03_23["pre_final_acceptance_r2_3"], codes, errors)

    valid = len(errors) == 0
    return {"payload_check": "VALID" if valid else "INVALID", "payload_errors": errors, "codes": sorted(set(codes))}


def fixture_seq_admissible(fixture):
    chain = fixture["anchor_chain_state"]
    payload = fixture["anchor_payload"]
    existing = chain.get("existing_anchor_kinds") or []
    ledger_ok = _nonempty_str(chain.get("ledger_instance_id"))
    adm = (payload.get("anchor_seq") == chain.get("next_seq") == len(existing)) and ledger_ok
    return {"seq_check": "VALID" if adm else "INVALID", "existing_count": len(existing),
            "next_seq": chain.get("next_seq"), "anchor_seq": payload.get("anchor_seq"),
            "ledger_instance_id_present": ledger_ok}


def anchor_fixture_gate(seq, payload, overall):
    ok = (seq == "VALID" and payload == "VALID" and overall == "VALID")
    return "PASS" if ok else "FAIL"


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


def validate_anchor_observations_r2_3(issuance, observations, n03_r21):
    """(ledger_instance_id, anchor_seq) 복합 신원 대조. 발급·관측 전체 단일 원장 강제."""
    seq_errs = validate_anchor_sequence(issuance, n03_r21)
    ledgers = [s.get("ledger_instance_id") for s in issuance]
    missing_ledger = [i for i, l in enumerate(ledgers) if not _nonempty_str(l)]
    if missing_ledger:
        seq_errs.append("LEDGER_IDENTITY_MISSING:issuance_rows_%s" % missing_ledger)
    distinct = sorted(set(l for l in ledgers if _nonempty_str(l)))
    if len(distinct) > 1:
        seq_errs.append("LEDGER_INSTANCE_MIXED:" + ",".join(distinct))
    primary = distinct[0] if len(distinct) == 1 else None
    by_key = {}
    for s in issuance:
        if _nonempty_str(s.get("ledger_instance_id")):
            by_key.setdefault((s["ledger_instance_id"], s.get("anchor_seq")), s)
    obs_rows = []
    conflicts = []
    for i, o in enumerate(observations):
        sq = o.get("anchor_seq")
        lid = o.get("ledger_instance_id")
        if not _nonempty_str(lid):
            obs_rows.append({"index": i, "anchor_seq": sq, "ledger_instance_id": lid, "classification": "LEDGER_IDENTITY_MISSING", "allowed": False, "new_issuance": False})
            conflicts.append({"index": i, "code": "LEDGER_IDENTITY_MISSING", "detail": "observation_missing_ledger_instance_id"})
            continue
        if primary is not None and lid != primary:
            obs_rows.append({"index": i, "anchor_seq": sq, "ledger_instance_id": lid, "classification": "CROSS_LEDGER_REOBSERVATION_REJECTED", "allowed": False, "new_issuance": False})
            conflicts.append({"index": i, "code": "CROSS_LEDGER_REOBSERVATION_REJECTED", "detail": "observed_ledger=%s issuance_ledger=%s" % (lid, primary)})
            continue
        base = by_key.get((lid, sq))
        if base is None:
            obs_rows.append({"index": i, "anchor_seq": sq, "ledger_instance_id": lid, "classification": "OBSERVATION_WITHOUT_ISSUANCE", "allowed": False, "new_issuance": False})
            conflicts.append({"index": i, "code": "ANCHOR_CONFLICT", "detail": "observation_without_issuance"})
            continue
        if o.get("payload_sha256") != base.get("payload_sha256"):
            obs_rows.append({"index": i, "anchor_seq": sq, "ledger_instance_id": lid, "classification": "ANCHOR_CONFLICT", "allowed": False, "new_issuance": False})
            conflicts.append({"index": i, "code": "ANCHOR_CONFLICT", "detail": "same_seq_different_payload"})
        elif o.get("anchor_commit_oid") != base.get("anchor_commit_oid"):
            obs_rows.append({"index": i, "anchor_seq": sq, "ledger_instance_id": lid, "classification": "ANCHOR_REISSUE_CONFLICT", "allowed": False, "new_issuance": False})
            conflicts.append({"index": i, "code": "ANCHOR_REISSUE_CONFLICT", "detail": "same_payload_different_commit"})
        else:
            obs_rows.append({"index": i, "anchor_seq": sq, "ledger_instance_id": lid, "classification": "REOBSERVATION_OF_EXISTING_ANCHOR", "allowed": True, "new_issuance": False})
    seq_check = "VALID" if not seq_errs else "INVALID"
    obs_ok = all(r["allowed"] for r in obs_rows) if obs_rows else True
    reobs_all = bool(obs_rows) and all(r["classification"] == "REOBSERVATION_OF_EXISTING_ANCHOR" for r in obs_rows)
    overall = "VALID" if (seq_check == "VALID" and obs_ok) else "INVALID"
    return {
        "identity_unit": ["ledger_instance_id", "anchor_seq"],
        "ledger_instance_id": primary,
        "ledger_instance_ids_in_issuance": distinct,
        "seq_check": seq_check, "seq_errors": seq_errs, "observations": obs_rows, "conflicts": conflicts,
        "new_issuance_count_from_observations": 0,
        "reobservation_allowed": bool(obs_ok and seq_check == "VALID"),
        "reobservation_classification": "REOBSERVATION_OF_EXISTING_ANCHOR" if (reobs_all and seq_check == "VALID") else (conflicts[0]["code"] if conflicts else ("SEQ_INVALID" if seq_check != "VALID" else None)),
        "seq_errors_has_anchor_conflict": any(str(e).startswith("ANCHOR_CONFLICT") for e in seq_errs),
        "quota_unchanged": True, "overall": overall,
    }


# ----------------------------------------------------------------- context loading
def load_context():
    ctx = {"errs": []}
    ctx["r2_baseline"] = load(os.path.join(R21, "evidence", "r2-originals-baseline.json"))
    ctx["r21_view"] = {}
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

    # R2.2 patches cumulative over R2.1 views (read-only from R2.2 package)
    r22_docs = {}
    r22_views = {}
    r22_info = {}
    for pid in R22_PATCHES:
        doc = load(os.path.join(R22, "patches", pid + ".json"))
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
        r22_docs[pid] = doc
        r22_views[pid] = view
        r22_info[pid] = {"patch_sha256": sha256_file(os.path.join(R22, "patches", pid + ".json")),
                         "base_r2_1_patch_id": base_pid, "base_ok": base_ok,
                         "recorded_sha256": doc["cumulative_applied_view"]["sha256"],
                         "computed_sha256": sha256_bytes(vb), "recorded_bytes": doc["cumulative_applied_view"]["bytes"],
                         "computed_bytes": len(vb), "view_ok": ok}
    ctx["r22_patch_docs"] = r22_docs
    ctx["r22_views"] = r22_views
    ctx["r22_view_info"] = r22_info

    # R2.3 patch cumulative over R2.2 PATCH-R2-2-02 view
    p23 = load(os.path.join(HERE, "patches", "PATCH-R2-3-01.json"))
    base22_view = r22_views["PATCH-R2-2-02"]
    base23_ok = (sha256_bytes(pretty_bytes(base22_view)) == p23["base_view"]["r2_2_applied_view_sha256"]
                 and sha256_file(os.path.join(R22, "patches", "PATCH-R2-2-02.json")) == p23["base_view"]["r2_2_patch_sha256"])
    if not base23_ok:
        ctx["errs"].append("R2.3 base view mismatch")
    try:
        view23 = apply_ops(base22_view, p23["operations"])
    except Exception as e:  # noqa
        ctx["errs"].append("R2.3 apply error: %s" % e)
        view23 = None
    vb23 = pretty_bytes(view23) if view23 is not None else b""
    ok23 = (sha256_bytes(vb23) == p23["cumulative_applied_view"]["sha256"] and len(vb23) == p23["cumulative_applied_view"]["bytes"])
    if not ok23:
        ctx["errs"].append("R2.3 applied view mismatch")
    ctx["p23"] = p23
    ctx["elig_view_r23"] = view23
    ctx["r23_view_info"] = {"patch_sha256": sha256_file(os.path.join(HERE, "patches", "PATCH-R2-3-01.json")),
                            "base_r2_2_patch_id": "PATCH-R2-2-02",
                            "base_r2_2_view_sha256": p23["base_view"]["r2_2_applied_view_sha256"],
                            "base_ok": base23_ok,
                            "recorded_sha256": p23["cumulative_applied_view"]["sha256"],
                            "computed_sha256": sha256_bytes(vb23),
                            "recorded_bytes": p23["cumulative_applied_view"]["bytes"],
                            "computed_bytes": len(vb23), "view_ok": ok23}

    # contracts (R2.3 own + read-only parents)
    ctx["C23"] = {n: load(os.path.join(HERE, "contracts", n)) for n in R23_CONTRACTS}
    ctx["n01"] = ctx["C23"]["c1-r2-3-state-input-completeness-contract.json"]
    ctx["n02"] = ctx["C23"]["c1-r2-3-connected-synthetic-path-contract.json"]
    ctx["n03"] = ctx["C23"]["c1-r2-3-anchor-prefinal-receipt-ledger-binding-contract.json"]
    ctx["n04"] = ctx["C23"]["c1-r2-3-es04-verification-state-contract.json"]
    ctx["C22"] = {n: load(os.path.join(R22, "contracts", n)) for n in [
        "c1-r2-2-first-entry-and-ledger-rollback-contract.json",
        "c1-r2-2-anchor-a2-reason-payload-contract.json",
        "c1-r2-2-credential-lifecycle-and-single-execution-sequence-order-contract.json",
        "c1-r2-2-state-verifier-contract.json"]}
    ctx["n01_r22"] = ctx["C22"]["c1-r2-2-first-entry-and-ledger-rollback-contract.json"]
    ctx["n02_r22"] = ctx["C22"]["c1-r2-2-anchor-a2-reason-payload-contract.json"]
    ctx["n03_r22"] = ctx["C22"]["c1-r2-2-credential-lifecycle-and-single-execution-sequence-order-contract.json"]
    ctx["n04_r22"] = ctx["C22"]["c1-r2-2-state-verifier-contract.json"]
    ctx["C21"] = {n: load(os.path.join(R21, "contracts", n)) for n in R21_CONTRACTS}
    ctx["n03_r21"] = ctx["C21"]["c1-r2-1-anchor-seq-and-checkpoint-contract.json"]
    ctx["n01_r21"] = ctx["C21"]["c1-r2-1-ledger-common-rollback-boundary-contract.json"]
    ctx["elig_view_r21"] = r21_views["PATCH-04"]
    ctx["anchor_view_r21"] = r21_views["PATCH-03"]
    ctx["seq_view_r21"] = r21_views["PATCH-06"]
    ctx["elig_view_r22"] = r22_views["PATCH-R2-2-02"]
    ctx["anchor_view_r22"] = r22_views["PATCH-R2-2-01"]
    ctx["seq_view_r22"] = r22_views["PATCH-R2-2-03"]

    ctx["r4_inputs"] = load(os.path.join(HERE, "evidence", "r4-ce-inputs-r2-3.json"))["inputs"]
    ctx["r5_inputs"] = load(os.path.join(HERE, "evidence", "r5-ce-inputs.json"))["inputs"]
    ctx["fixtures"] = {}
    for p in ["fixture-pre-final-acceptance-r2-3.json", "fixture-anchor-reobservation-r2-3.json", "fixture-connected-normal-path.json"]:
        ctx["fixtures"][p] = load(os.path.join(HERE, "fixtures", p))
    # R2.2 게시 fixtures (읽기 전용 — 음성 대조·계승 검증)
    for p in ["fixture-recovery-resolution-pre-a1.json", "fixture-first-dispatch-zero-receipts.json",
              "fixture-candidate-progress.json", "fixture-pre-final-acceptance.json", "fixture-anchor-reobservation.json"]:
        ctx["fixtures"][p] = load(os.path.join(R22, "fixtures", p))
    ctx["legacy22"] = load_legacy22()
    return ctx


# ----------------------------------------------------------------- connected synthetic path (N02)
def _ev_summary(r):
    return {"matched_rule_id": r["matched_rule_id"], "derived_state": r["derived_state"], "decision": r["decision"],
            "blocked": r["blocked"], "first_entry_confirmed": r["first_entry_confirmed"],
            "consumption_binding_confirmed": r["consumption_binding_confirmed"],
            "consumption_state": r["consumption_state"], "consumption_state_basis": r["consumption_state_basis"],
            "eol_creation_allowed": r.get("eol_creation_allowed"), "s05_allowed": r.get("s05_allowed")}


def _s08_state_from(path_state, fx, current_run_override=None):
    s = copy.deepcopy(path_state)
    s["evaluation_point"] = "S08_ENTRY"
    s["current_run"] = copy.deepcopy(current_run_override or fx["current_run_s08"])
    s["common_repo"] = copy.deepcopy(fx["common_repo_after_s07"])
    s["hsa_record"] = copy.deepcopy(fx["hsa_record_s08"])
    s["hsa_registry"] = copy.deepcopy(fx["hsa_registry_s08"])
    s["context"]["bound_a1_ref"] = fx["context"]["bound_a1_ref"]
    s.pop("atoms", None)
    return s


def consume_to_s07(fx, n01):
    """CP-01~CP-05: S04 최초 진입 -> 소비 자격 -> 합성 CRR -> 합성 소비 확정 -> 합성 A1 고정.
    반환: (state_after_cp05, transitions, step_results)."""
    state = copy.deepcopy(fx["state_s04_entry_initial"])
    trans = dict(ZERO_SYNTH)
    r1 = evaluate_entry_state_r2_3(copy.deepcopy(state), n01)
    ok1 = r1["derived_state"] == "FIRST_ENTRY_CONFIRMED" and r1["decision"] == "PROCEED_FIRST_CONSUMPTION"
    if not ok1:
        return None, trans, {"CP-01": r1}
    state["effects"]["crr_present"] = True
    trans["crr_created"] += 1
    state["effects"]["cro_present"] = True
    state["effects"]["consumption_record_present"] = True
    state["effects"]["consumption_binding"] = copy.deepcopy(fx["consumption_binding_after_s06"])
    trans["approval_consumed"] += 1
    state["effects"]["a1_present"] = True
    state["anchors"]["records"].append(copy.deepcopy(fx["a1_anchor_record_after_s07"]))
    trans["a1_fixed"] += 1
    return state, trans, {"CP-01": r1}


def run_connected_normal_path(ctx):
    fx = ctx["fixtures"]["fixture-connected-normal-path.json"]
    n01, n03 = ctx["n01"], ctx["n03"]
    elig_view = ctx["elig_view_r23"]
    steps = []
    trans = dict(ZERO_SYNTH)
    ext = dict(ZERO_EXTERNAL)
    state = copy.deepcopy(fx["state_s04_entry_initial"])
    prev_after = canonical_sha(state)
    all_pass = True

    def add_step(step, step_id, stage, transition, before_sha, after_sha, linked, detail, passed):
        nonlocal all_pass
        all_pass = all_pass and bool(passed)
        steps.append({"step": step, "step_id": step_id, "stage": stage, "transition": transition,
                      "input_state_sha256": before_sha, "output_state_sha256": after_sha,
                      "linked_from_previous": linked, "evaluated": detail,
                      "passed": bool(passed),
                      "synthetic_state_transitions": dict(trans), "external_side_effects_actual": dict(ext)})

    # CP-01
    r1 = evaluate_entry_state_r2_3(copy.deepcopy(state), n01)
    p1 = (r1["derived_state"] == "FIRST_ENTRY_CONFIRMED" and r1["decision"] == "PROCEED_FIRST_CONSUMPTION" and r1["s05_allowed"] is True)
    add_step(1, "CP-01", "S04_ENTRY", "ENTRY_GATE_PASSED", prev_after, prev_after, True, _ev_summary(r1), p1)
    if not p1:
        return {"steps": steps, "transitions": trans, "external": ext, "all_pass": False}
    # CP-02
    est = {"evaluation_type": "S04_CONSUMPTION_ELIGIBILITY", "credential_issued": True,
           "first_entry_confirmed": r1["first_entry_confirmed"], "es04_evidence": fx["es04_all_pass"],
           "atoms": fx["consumption_eligible_atoms_true"]}
    e2 = evaluate_consumption_eligibility_r2_3(est, elig_view, ctx["n04"])
    p2 = (e2["CONSUMPTION_ELIGIBLE"] is True and e2["POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED"] is True)
    add_step(2, "CP-02", "S04_G1a/S04_G1b", "CONSUMPTION_ELIGIBLE", None, None,
             est["first_entry_confirmed"] == r1["first_entry_confirmed"],
             {"POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED": e2["POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED"],
              "CONSUMPTION_ELIGIBLE": e2["CONSUMPTION_ELIGIBLE"], "reason_codes": e2["reason_codes"],
              "es04_states": e2["es04_states"]}, p2)
    if not p2:
        return {"steps": steps, "transitions": trans, "external": ext, "all_pass": False}
    # CP-03 synthetic CRR
    before = canonical_sha(state)
    state["effects"]["crr_present"] = True
    trans["crr_created"] += 1
    after = canonical_sha(state)
    add_step(3, "CP-03", "S05_CRR", "SYNTHETIC_CRR_CREATED", before, after, before == prev_after,
             {"effects_crr_present": state["effects"]["crr_present"]}, True)
    prev_after = after
    # CP-04 synthetic consumption confirm
    before = canonical_sha(state)
    state["effects"]["cro_present"] = True
    state["effects"]["consumption_record_present"] = True
    state["effects"]["consumption_binding"] = copy.deepcopy(fx["consumption_binding_after_s06"])
    trans["approval_consumed"] += 1
    after = canonical_sha(state)
    add_step(4, "CP-04", "S06_CONSUMPTION_CONFIRMED", "CONSUMPTION_CONFIRMED", before, after, before == prev_after,
             {"effects_cro_present": True, "effects_consumption_record_present": True, "consumption_binding": state["effects"]["consumption_binding"]}, True)
    prev_after = after
    # CP-05 synthetic A1 fixed
    before = canonical_sha(state)
    state["effects"]["a1_present"] = True
    state["anchors"]["records"].append(copy.deepcopy(fx["a1_anchor_record_after_s07"]))
    trans["a1_fixed"] += 1
    after = canonical_sha(state)
    add_step(5, "CP-05", "S07_A1_FIXED", "A1_FIXED", before, after, before == prev_after,
             {"effects_a1_present": True, "anchor_appended": fx["a1_anchor_record_after_s07"]}, True)
    prev_after = after
    # CP-06 S08 entry gate
    before = canonical_sha(state)
    s08 = _s08_state_from(state, fx)
    r6 = evaluate_entry_state_r2_3(copy.deepcopy(s08), n01)
    p6 = (r6["derived_state"] == "PHASE2_FIRST_ENTRY_CONFIRMED" and r6["decision"] == "PROCEED_FIRST_PHASE2"
          and r6["eol_creation_allowed"] is True and r6["consumption_binding_confirmed"] is True)
    after = canonical_sha(s08)
    add_step(6, "CP-06", "S08_ENTRY", "PHASE2_ENTRY_GATE_PASSED", before, after, before == prev_after, _ev_summary(r6), p6)
    prev_after = after
    state = s08
    if not p6:
        return {"steps": steps, "transitions": trans, "external": ext, "all_pass": False, "s08_result": r6}
    # CP-07 S08 dispatch eligibility
    before = canonical_sha(state)
    state["atoms"] = copy.deepcopy(fx["phase2_atoms_true"])
    after = canonical_sha(state)
    d7 = evaluate_dispatch_eligibility_r2_3(state, elig_view, r6)
    p7 = d7["DISPATCH_ELIGIBLE"] is True
    add_step(7, "CP-07", "S08_DISPATCH_ELIGIBILITY", "DISPATCH_ELIGIBLE", before, after, before == prev_after,
             {"DISPATCH_ELIGIBLE": d7["DISPATCH_ELIGIBLE"], "atoms_total": d7["atoms_total"], "false_atoms": d7["false_atoms"], "missing_atoms": d7["missing_atoms"]}, p7)
    prev_after = after
    if not p7:
        return {"steps": steps, "transitions": trans, "external": ext, "all_pass": False, "s08_result": r6, "dispatch": d7}
    # CP-08 synthetic EOL
    before = canonical_sha(state)
    state["effects"]["eol_present"] = True
    trans["eol_created"] += 1
    after = canonical_sha(state)
    add_step(8, "CP-08", "S09_EOL_CREATED", "EOL_CREATED", before, after, before == prev_after,
             {"effects_eol_present": True}, True)
    prev_after = after
    # CP-09 first candidate dispatch
    before = canonical_sha(state)
    state["effects"]["dispatch_record_present"] = True
    trans["candidate1_dispatched"] += 1
    after = canonical_sha(state)
    add_step(9, "CP-09", "FIRST_CANDIDATE_DISPATCH", "FIRST_DISPATCH_REACHED", before, after, before == prev_after,
             {"effects_dispatch_record_present": True}, True)
    prev_after = after
    # CP-10 post-dispatch re-entry check
    r10 = evaluate_entry_state_r2_3(copy.deepcopy(state), n01)
    p10 = (r10["derived_state"] == "EFFECT_CONFIRMED_NOT_FIRST_ENTRY" and r10["decision"] == "BLOCKED_NO_REENTRY")
    add_step(10, "CP-10", "POST_DISPATCH_REENTRY_CHECK", "REENTRY_BLOCKED_AFTER_EFFECT", prev_after, prev_after, True, _ev_summary(r10), p10)

    out = {"steps": steps, "transitions": trans, "external": ext,
           "all_pass": bool(all_pass and p10 and trans == {"crr_created": 1, "approval_consumed": 1, "a1_fixed": 1, "eol_created": 1, "candidate1_dispatched": 1} and all(v == 0 for v in ext.values())),
           "required_state_transitions": {
               "ENTRY_GATE_PASSED": bool(steps[0]["passed"]),
               "CONSUMPTION_ELIGIBLE": bool(steps[1]["passed"]),
               "CONSUMPTION_CONFIRMED": bool(steps[3]["passed"]),
               "DISPATCH_ELIGIBLE": bool(steps[6]["passed"]),
               "EOL_CREATED": bool(steps[7]["passed"]),
               "FIRST_DISPATCH_REACHED": bool(steps[8]["passed"]),
           },
           "s08_result": _ev_summary(r6), "dispatch": d7, "post_dispatch_reentry": _ev_summary(r10)}
    return out


def run_connected_blocked_variant(ctx, variant):
    """R5-CE-06 변형: 소비 확정 후 S08 실패/차단 -> 소비 보존 확인."""
    fx = ctx["fixtures"]["fixture-connected-normal-path.json"]
    n01 = ctx["n01"]
    vtype = variant["type"]
    if vtype == "entry_state_literal":
        st = copy.deepcopy(ctx["r4_inputs"][variant["input_ref"]]["input_state"])
        r = evaluate_entry_state_r2_3(st, n01)
        return {"blocked": r["blocked"], "rule": r["matched_rule_id"], "matched_rule_id": r["matched_rule_id"], "derived_state": r["derived_state"],
                "consumption_state": r["consumption_state"], "consumption_state_basis": r["consumption_state_basis"],
                "synthetic_state_transitions": dict(ZERO_SYNTH), "auto_reconsume": 0, "auto_resume": 0,
                "consumption_preserved": r["consumption_state"].startswith("CONSUMED_CONFIRMED")}
    path_state, trans, _ = consume_to_s07(fx, n01)
    if path_state is None:
        return {"blocked": True, "error": "S04_NOT_PASSED", "consumption_preserved": False}
    if vtype == "run_attempt_mismatch_at_s08":
        s08 = _s08_state_from(path_state, fx, current_run_override=variant["current_run"])
        r = evaluate_entry_state_r2_3(s08, n01)
        return {"blocked": r["blocked"], "rule": r["matched_rule_id"], "matched_rule_id": r["matched_rule_id"], "derived_state": r["derived_state"],
                "consumption_state": r["consumption_state"], "consumption_state_basis": r["consumption_state_basis"],
                "synthetic_state_transitions": dict(trans), "auto_reconsume": 0, "auto_resume": 0,
                "consumption_preserved": r["consumption_state"].startswith("CONSUMED_CONFIRMED")}
    if vtype == "dispatch_atom_false":
        s08 = _s08_state_from(path_state, fx)
        r = evaluate_entry_state_r2_3(s08, n01)
        s08 = copy.deepcopy(s08)
        atoms = copy.deepcopy(fx["phase2_atoms_true"])
        atoms[variant["atom"]] = False
        s08["atoms"] = atoms
        d = evaluate_dispatch_eligibility_r2_3(s08, ctx["elig_view_r23"], r)
        return {"blocked": True, "blocked_at": "S08_DISPATCH_ELIGIBILITY", "DISPATCH_ELIGIBLE": d["DISPATCH_ELIGIBLE"],
                "false_atoms": d["false_atoms"], "missing_atoms": d["missing_atoms"],
                "consumption_state": r["consumption_state"], "consumption_state_basis": r["consumption_state_basis"],
                "synthetic_state_transitions": dict(trans), "auto_reconsume": 0, "auto_resume": 0,
                "consumption_preserved": r["consumption_state"].startswith("CONSUMED_CONFIRMED")}
    raise ValueError("unknown variant " + vtype)


# ----------------------------------------------------------------- R4-CE-01~12 re-verification under R2.3 semantics
def _anchor_eval(fx, n02_22, n03_23):
    seq = fixture_seq_admissible(fx)
    pv = validate_a2_payload_r2_3(fx["anchor_payload"], fx["anchor_chain_state"], n02_22, n03_23)
    d1 = validate_a2_payload_r2_3(fx["defect_payload"], fx["anchor_chain_state"], n02_22, n03_23)
    d2 = validate_a2_payload_r2_3(fx["defect_payload_2"], fx["anchor_chain_state"], n02_22, n03_23) if "defect_payload_2" in fx else None
    return {"seq_check": seq["seq_check"], "seq_detail": seq,
            "payload_check": pv["payload_check"], "payload_errors": pv["payload_errors"], "codes": pv["codes"],
            "overall": "VALID" if (seq["seq_check"] == "VALID" and pv["payload_check"] == "VALID") else "INVALID",
            "gate": anchor_fixture_gate(seq["seq_check"], pv["payload_check"], "VALID" if (seq["seq_check"] == "VALID" and pv["payload_check"] == "VALID") else "INVALID"),
            "defect_1": {"payload_check": d1["payload_check"], "codes": d1["codes"], "expected_code": fx["defect_expected"].get("code"), "payload_errors": d1["payload_errors"]},
            "defect_2": ({"payload_check": d2["payload_check"], "codes": d2["codes"], "expected_code": fx["defect_expected_2"].get("code"), "payload_errors": d2["payload_errors"]} if d2 else None)}


def build_r4_ce_records(ctx):
    L = ctx["legacy22"]
    n01, n03 = ctx["n01"], ctx["n03"]
    n02_22, n03_22 = ctx["n02_r22"], ctx["n03_r22"]
    n01_22 = ctx["n01_r22"]
    elig22, elig23 = ctx["elig_view_r22"], ctx["elig_view_r23"]
    I = ctx["r4_inputs"]
    recs = []

    def base(cid, finding, req, etype):
        return {"id": cid, "finding": finding, "requirement_ko": req, "evaluation_type": etype}

    # ---- R4-CE-01
    st = I["R4-CE-01"]["input_state"]
    r = evaluate_entry_state_r2_3(st, n01)
    exp = I["R4-CE-01"]["expected"]
    match = (r["blocked"] == exp["match_blocked"] and r["derived_state"] == exp["derived_state"]
             and r["decision"] == exp["decision"] and r["s05_allowed"] == exp["s05_allowed"])
    leg21 = L.legacy_r2_1_evaluate(st)
    rec = base("R4-CE-01", "C1R21-N01", "HSA-P1 정상 최초 진입, CRR 없음 -> 독립 최초성 증명 후 S05 진행", "ENTRY_STATE")
    rec.update({"input_state": st, "evaluated_rule_ids": r["rules_considered"], "matched_rule_id": r["matched_rule_id"],
                "computed_output": r, "expected_output": exp, "match": bool(match), "normal_model_accepted": bool(match),
                "defect_model": {"description_ko": "R2.1 DER-01(최초 진입 구분 없음)을 같은 정상 최초 상태에 적용", "computed_output": leg21,
                                 "expected_for_defect": "NOT_BLOCKED", "defect_model_rejected": bool(leg21["blocked"] is True)},
                "defect_model_rejected": bool(leg21["blocked"] is True),
                "synthetic_state_transitions": r["synthetic_state_transitions"], "consumption_state": r["consumption_state"],
                "reuse_state": r["reuse_state"], "auto_resume_state": r["auto_resume_state"]})
    recs.append(rec)

    # ---- R4-CE-02 (corrected positive + R2.2 legacy input as negative control)
    pos = I["R4-CE-02_R2_3_POSITIVE"]
    r = evaluate_entry_state_r2_3(pos["input_state"], n01)
    exp = pos["expected"]
    match = (r["blocked"] == exp["match_blocked"] and r["derived_state"] == exp["derived_state"]
             and r["decision"] == exp["decision"] and r["eol_creation_allowed"] == exp["eol_creation_allowed"]
             and r["consumption_binding_confirmed"] == exp["consumption_binding_confirmed"]
             and r["consumption_state"] == exp["consumption_state"])
    neg = I["R4-CE-02_R2_2_LEGACY_NEGATIVE_CONTROL"]
    rneg = evaluate_entry_state_r2_3(neg["input_state"], n01)
    eneg = neg["expected"]
    neg_ok = (rneg["blocked"] == eneg["match_blocked"] and rneg["derived_state"] == eneg["derived_state"]
              and rneg["decision"] == eneg["decision"] and rneg["eol_creation_allowed"] == eneg["eol_creation_allowed"]
              and rneg["matched_rule_id"] == eneg["rule"] and rneg["consumption_state"] == eneg["consumption_state"])
    leg22_on_neg = L.evaluate_entry_state(neg["input_state"], n01_22)   # R2.2 검사기는 이 입력을 PROCEED로 통과시켰다(결함 재현)
    defect_reproduced = (leg22_on_neg["blocked"] is False and leg22_on_neg.get("eol_creation_allowed") is True)
    mut = mut_set_rule_condition(n01, "DER-09_R2_3", {"all": ["FIRST_ENTRY_CONFIRMED", "EFFECT_ABSENT"]})
    mut = mut_remove_rule(mut, "DER-16_R2_3")
    rmut = evaluate_entry_state_r2_3(neg["input_state"], mut)
    mutant_detected = (rmut["blocked"] is False)   # 결함 규칙은 이 입력을 통과시킨다 -> R2.3 검사기가 R2.3 규칙으로는 차단하므로 검출
    rec = base("R4-CE-02", "C1R21-N01", "HSA-P2 정상 최초 진입(소비 확정 결합 포함), EOL 없음 -> 독립 최초성 증명 후 최초 lease 생성", "ENTRY_STATE")
    rec.update({"input_state": pos["input_state"], "evaluated_rule_ids": r["rules_considered"], "matched_rule_id": r["matched_rule_id"],
                "computed_output": r, "expected_output": exp, "match": bool(match), "normal_model_accepted": bool(match),
                "legacy_negative_control": {"description_ko": "R2.2 게시 R4-CE-02 입력: CRR·CRO·소비 레코드 부재(소비 확정 결합 없음)",
                                            "input_state": neg["input_state"], "computed_output": rneg,
                                            "expected_output": eneg, "legacy_negative_control_detected": bool(neg_ok),
                                            "r2_2_evaluator_on_same_input": {"blocked": leg22_on_neg["blocked"], "decision": leg22_on_neg["decision"],
                                                                             "eol_creation_allowed": leg22_on_neg.get("eol_creation_allowed")}},
                "defect_model": {"description_ko": "DER-09_R2_3 조건에서 CONSUMPTION_BINDING_CONFIRMED 제거 + DER-16_R2_3 제거(R2.2 규칙 모델). R2.2 검사기 재현 결과도 함께 기록",
                                 "computed_output": {"blocked": rmut["blocked"], "decision": rmut["decision"], "eol_creation_allowed": rmut.get("eol_creation_allowed")},
                                 "expected_for_defect": "BLOCKED 유지", "defect_model_rejected": bool(neg_ok and defect_reproduced and mutant_detected)},
                "defect_model_rejected": bool(neg_ok and defect_reproduced and mutant_detected),
                "synthetic_state_transitions": r["synthetic_state_transitions"], "consumption_state": r["consumption_state"],
                "reuse_state": r["reuse_state"], "auto_resume_state": r["auto_resume_state"]})
    recs.append(rec)

    # ---- R4-CE-03
    fx = ctx["fixtures"]["fixture-recovery-resolution-pre-a1.json"]
    ev = _anchor_eval(fx, n02_22, n03)
    match = (ev["seq_check"] == "VALID" and ev["payload_check"] == "VALID" and ev["overall"] == "VALID" and ev["gate"] == "PASS")
    d1, d2 = ev["defect_1"], ev["defect_2"]
    drej = (d1["payload_check"] == "INVALID" and d1["expected_code"] in d1["codes"]
            and d2["payload_check"] == "INVALID" and d2["expected_code"] in d2["codes"])
    rec = base("R4-CE-03", "C1R21-N02", "A1 이전 RECOVERY_RESOLUTION A2 -> 존재하지 않는 A1 검사 성공 요구 없음", "ANCHOR_PAYLOAD")
    rec.update({"fixture_ref": "R2.2 fixtures/fixture-recovery-resolution-pre-a1.json(읽기 전용)", "computed_output": ev,
                "expected_output": {"seq_check": "VALID", "payload_check": "VALID", "overall": "VALID", "gate": "PASS"},
                "match": bool(match), "normal_model_accepted": bool(match),
                "defect_model": {"description_ko": "A1 부재 상태에서 hash_chain_from_a1_head_ok=true 주장 / 대체 근거 누락", "computed_output": {"defect_1": d1, "defect_2": d2},
                                 "defect_model_rejected": bool(drej)},
                "defect_model_rejected": bool(drej), "synthetic_state_transitions": dict(ZERO_SYNTH),
                "consumption_state": "NOT_APPLICABLE_ANCHOR", "reuse_state": "NOT_APPLICABLE", "auto_resume_state": "DISABLED"})
    recs.append(rec)

    # ---- R4-CE-04
    fx = ctx["fixtures"]["fixture-first-dispatch-zero-receipts.json"]
    ev = _anchor_eval(fx, n02_22, n03)
    match = (ev["seq_check"] == "VALID" and ev["payload_check"] == "VALID" and ev["overall"] == "VALID" and ev["gate"] == "PASS")
    d1, d2 = ev["defect_1"], ev["defect_2"]
    drej = (d1["payload_check"] == "INVALID" and d1["expected_code"] in d1["codes"]
            and d2["payload_check"] == "INVALID" and d2["expected_code"] in d2["codes"])
    rec = base("R4-CE-04", "C1R21-N02", "S09 직후 A2, 영수증 0 -> 사유별 근거가 충족되면 유효", "ANCHOR_PAYLOAD")
    rec.update({"fixture_ref": "R2.2 fixtures/fixture-first-dispatch-zero-receipts.json(읽기 전용)", "computed_output": ev,
                "expected_output": {"seq_check": "VALID", "payload_check": "VALID", "overall": "VALID", "gate": "PASS"},
                "match": bool(match), "normal_model_accepted": bool(match),
                "defect_model": {"description_ko": "dispatch 근거 누락 / 영수증 0이어야 할 고정점에 후보 영수증 주장", "computed_output": {"defect_1": d1, "defect_2": d2},
                                 "defect_model_rejected": bool(drej)},
                "defect_model_rejected": bool(drej), "synthetic_state_transitions": dict(ZERO_SYNTH),
                "consumption_state": "NOT_APPLICABLE_ANCHOR", "reuse_state": "NOT_APPLICABLE", "auto_resume_state": "DISABLED"})
    recs.append(rec)

    # ---- R4-CE-05
    ci = I["R4-CE-05"]
    ev_neg = evaluate_consumption_eligibility_r2_3(ci["input_state"], elig23, ctx["n04"])
    ev_pos = evaluate_consumption_eligibility_r2_3(ci["input_state_positive"], elig23, ctx["n04"])
    ev_leg = evaluate_consumption_eligibility_r2_3(ci["input_state_positive_legacy_presence_only"], elig23, ctx["n04"])
    exp = ci["expected"]
    match = (ev_neg["CONSUMPTION_ELIGIBLE"] is False and ev_neg["CRR_CREATED"] is False and ev_neg["APPROVAL_CONSUMED"] is False
             and exp["reason"] in ev_neg["reason_codes"] and ev_pos["CONSUMPTION_ELIGIBLE"] is True and ev_pos["POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED"] is True)
    ev_leg22 = L.evaluate_consumption_eligibility(ci["input_state_positive_legacy_presence_only"], elig22, n03_22)
    presence_only_blocked = (ev_leg["CONSUMPTION_ELIGIBLE"] is False and ev_leg22["CONSUMPTION_ELIGIBLE"] is True)
    mut_view = copy.deepcopy(elig23)
    mut_view["CONSUMPTION_ELIGIBLE"]["all_of"] = [a for a in mut_view["CONSUMPTION_ELIGIBLE"]["all_of"] if a != "POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED"]
    ev_mut = evaluate_consumption_eligibility_r2_3(ci["input_state"], mut_view, ctx["n04"])
    drej = (ev_mut["CONSUMPTION_ELIGIBLE"] is not False) and presence_only_blocked
    rec = base("R4-CE-05", "C1R21-N03", "실제 자격 발급, ES04 미생산 -> 소비 자격 미충족", "S04_CONSUMPTION_ELIGIBILITY")
    rec.update({"input_state": ci["input_state"], "computed_output": {"negative_scenario": ev_neg, "positive_scenario_r2_3": ev_pos,
                                                                       "legacy_presence_only_positive": ev_leg, "r2_2_on_legacy_presence_only": ev_leg22},
                "expected_output": {"CONSUMPTION_ELIGIBLE": False, "CRR_CREATED": False, "APPROVAL_CONSUMED": False, "reason": "S04_G1_EVIDENCE_INCOMPLETE",
                                    "positive_CONSUMPTION_ELIGIBLE": True, "legacy_presence_only_CONSUMPTION_ELIGIBLE": False},
                "match": bool(match), "normal_model_accepted": bool(match),
                "defect_model": {"description_ko": "적용 eligibility 뷰에서 POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED 원소 제거 + R2.2 존재-전용 양성(존재≠검증)",
                                 "computed_output": {"mutated_view": ev_mut, "legacy_presence_only": ev_leg},
                                 "expected_for_defect": "CONSUMPTION_ELIGIBLE=false 유지", "defect_model_rejected": bool(drej)},
                "defect_model_rejected": bool(drej), "synthetic_state_transitions": dict(ZERO_SYNTH),
                "consumption_state": ev_neg["consumption_state"], "reuse_state": "REUSE_FORBIDDEN", "auto_resume_state": "DISABLED"})
    recs.append(rec)

    # ---- R4-CE-06
    st = I["R4-CE-06"]["input_state"]
    r = evaluate_entry_state_r2_3(st, n01)
    exp = I["R4-CE-06"]["expected"]
    match = (r["blocked"] == exp["blocked"] and r["derived_state"] == exp["derived_state"] and r["decision"] == exp["decision"])
    mut = mut_fep_always_true(n01, "FIRST_ENTRY_CONFIRMED_P1", "FEP-02")
    mut = mut_remove_rule(mut, "DER-01_R2_2")
    rmut = evaluate_entry_state_r2_3(st, mut)
    drej = (rmut["blocked"] is not True)
    rec = base("R4-CE-06", "C1R21-N01", "과거 소비 시도 이후 공통 회귀 -> 자동 재소비 0", "ENTRY_STATE")
    rec.update({"input_state": st, "evaluated_rule_ids": r["rules_considered"], "matched_rule_id": r["matched_rule_id"],
                "computed_output": r, "expected_output": {"blocked": True, "derived_state": exp["derived_state"], "decision": "BLOCKED", "auto_reconsume": 0},
                "match": bool(match), "normal_model_accepted": bool(match),
                "defect_model": {"description_ko": "FEP-02를 always_true로 바꾸고 DER-01_R2_2를 제거한 결함 모델", "computed_output": rmut,
                                 "expected_for_defect": "BLOCKED 유지", "defect_model_rejected": bool(drej)},
                "defect_model_rejected": bool(drej), "synthetic_state_transitions": r["synthetic_state_transitions"],
                "consumption_state": r["consumption_state"], "consumption_state_qualifiers": r["consumption_state_qualifiers"],
                "reuse_state": r["reuse_state"], "auto_resume_state": r["auto_resume_state"]})
    recs.append(rec)

    # ---- R4-CE-07
    st = I["R4-CE-07"]["input_state"]
    r = evaluate_entry_state_r2_3(st, n01)
    exp = I["R4-CE-07"]["expected"]
    match = (r["blocked"] == exp["blocked"] and r["derived_state"] == exp["derived_state"] and r["decision"] == exp["decision"]
             and r["consumption_state"] == "CONSUMED_CONFIRMED_BY_ANCHOR")
    leg22 = L.evaluate_entry_state(st, n01_22)
    drej = (r["consumption_state"].startswith("CONSUMED_CONFIRMED") and leg22["consumption_state"] == "NOT_CONSUMED_BLOCKED")
    mut = mut_fep_always_true(n01, "FIRST_ENTRY_CONFIRMED_P2", "FEP-02")
    mut = mut_remove_rule(mut, "DER-03_R2_2")
    mut = mut_remove_rule(mut, "DER-16_R2_3")
    mut = mut_set_rule_condition(mut, "DER-09_R2_3", {"all": ["FIRST_ENTRY_CONFIRMED", "EFFECT_ABSENT"]})
    rmut = evaluate_entry_state_r2_3(st, mut)
    rec = base("R4-CE-07", "C1R21-N01", "과거 실행 후 EOL·dispatch 소실 -> 자동 재개 0, 소비는 독립 앵커 증거로 보존 표기", "ENTRY_STATE")
    rec.update({"input_state": st, "evaluated_rule_ids": r["rules_considered"], "matched_rule_id": r["matched_rule_id"],
                "computed_output": r, "expected_output": {"blocked": True, "derived_state": exp["derived_state"], "decision": "BLOCKED", "auto_resume": 0, "consumption_state": "CONSUMED_CONFIRMED_BY_ANCHOR"},
                "match": bool(match), "normal_model_accepted": bool(match),
                "defect_model": {"description_ko": "FEP-02 always_true + DER-03_R2_2 제거 결함 모델, 그리고 R2.2 검사기의 NOT_CONSUMED_BLOCKED 오출력 재현",
                                 "computed_output": {"mutant": {"blocked": rmut["blocked"], "decision": rmut["decision"]}, "r2_2_consumption_state": leg22["consumption_state"]},
                                 "expected_for_defect": "BLOCKED 유지 · R2.3 소비 상태 보존", "defect_model_rejected": bool(drej and rmut["blocked"] is not True)},
                "defect_model_rejected": bool(drej and rmut["blocked"] is not True),
                "synthetic_state_transitions": r["synthetic_state_transitions"], "consumption_state": r["consumption_state"],
                "consumption_state_qualifiers": r["consumption_state_qualifiers"],
                "reuse_state": r["reuse_state"], "auto_resume_state": r["auto_resume_state"]})
    recs.append(rec)

    # ---- R4-CE-08
    st = I["R4-CE-08"]["input_state"]
    st2 = I["R4-CE-08"]["input_state_secondary"]
    exp = I["R4-CE-08"]["expected"]
    exp2 = I["R4-CE-08"]["expected_secondary"]
    r, r2 = evaluate_entry_state_r2_3(st, n01), evaluate_entry_state_r2_3(st2, n01)
    match = (r["blocked"] == exp["blocked"] and r["derived_state"] == exp["derived_state"]
             and r2["blocked"] == exp2["blocked"] and r2["derived_state"] == exp2["derived_state"])
    mut = mut_identity_unit(n01, ["run_id"])
    mut = mut_fep_always_true(mut, "FIRST_ENTRY_CONFIRMED_P1", "FEP-06")
    mut = mut_fep_always_true(mut, "FIRST_ENTRY_CONFIRMED_P2", "FEP-06")
    mut = mut_remove_rule(mut, "DER-10_R2_2")
    mut = mut_remove_rule(mut, "DER-04_R2_2")
    mut = mut_remove_rule(mut, "DER-16_R2_3")
    mut = mut_set_rule_condition(mut, "DER-09_R2_3", {"all": ["FIRST_ENTRY_CONFIRMED", "EFFECT_ABSENT"]})
    rmut, rmut2 = evaluate_entry_state_r2_3(st, mut), evaluate_entry_state_r2_3(st2, mut)
    drej = (rmut["blocked"] is not True) and (rmut2["blocked"] is not True)
    rec = base("R4-CE-08", "C1R21-N01", "동일 run_id, 다른 attempt -> 무단 재진입 거부", "ENTRY_STATE")
    rec.update({"input_state": st, "input_state_secondary": st2, "evaluated_rule_ids": r["rules_considered"], "matched_rule_id": r["matched_rule_id"],
                "computed_output": {"primary": r, "secondary": r2},
                "expected_output": {"primary_derived_state": exp["derived_state"], "secondary_derived_state": exp2["derived_state"], "blocked": True},
                "match": bool(match), "normal_model_accepted": bool(match),
                "defect_model": {"description_ko": "신원 비교 단위를 run_id만으로 바꾸고 FEP-06·DER-10_R2_2·DER-04_R2_2를 제거한 결함 모델",
                                 "computed_output": {"primary": {"blocked": rmut["blocked"], "decision": rmut["decision"]},
                                                     "secondary": {"blocked": rmut2["blocked"], "decision": rmut2["decision"]}},
                                 "expected_for_defect": "BLOCKED 유지", "defect_model_rejected": bool(drej)},
                "defect_model_rejected": bool(drej), "synthetic_state_transitions": r["synthetic_state_transitions"],
                "consumption_state": r["consumption_state"], "reuse_state": r["reuse_state"], "auto_resume_state": r["auto_resume_state"]})
    recs.append(rec)

    # ---- R4-CE-09
    st = I["R4-CE-09"]["input_state"]
    r = evaluate_entry_state_r2_3(st, n01)
    exp = I["R4-CE-09"]["expected"]
    match = (r["blocked"] == exp["blocked"] and r["derived_state"] == exp["derived_state"] and r["decision"] == exp["decision"])
    r_unreadable = evaluate_entry_state_r2_3(dict(st, anchors={"readable": False, "complete": False, "records": []}), n01)
    mut = mut_set_rule_decision(n01, "DER-13_R2_2", "PROCEED_FIRST_CONSUMPTION", state="ASSUMED_FIRST_ENTRY")
    rmut = evaluate_entry_state_r2_3(st, mut)
    drej = (rmut["blocked"] is not True) and r_unreadable["matched_rule_id"] == "DER-06_R2_2"
    rec = base("R4-CE-09", "C1R21-N01", "최초성·과거 수행 여부 미확인 -> BLOCKED", "ENTRY_STATE")
    rec.update({"input_state": st, "evaluated_rule_ids": r["rules_considered"], "matched_rule_id": r["matched_rule_id"],
                "computed_output": r, "secondary_unreadable_case": r_unreadable,
                "expected_output": {"blocked": True, "derived_state": exp["derived_state"], "decision": "BLOCKED"},
                "match": bool(match), "normal_model_accepted": bool(match),
                "defect_model": {"description_ko": "DER-13_R2_2 판정을 PROCEED(추정 허용)로 바꾼 결함 모델", "computed_output": {"blocked": rmut["blocked"], "decision": rmut["decision"]},
                                 "expected_for_defect": "BLOCKED 유지", "defect_model_rejected": bool(drej)},
                "defect_model_rejected": bool(drej), "synthetic_state_transitions": r["synthetic_state_transitions"],
                "consumption_state": r["consumption_state"], "reuse_state": r["reuse_state"], "auto_resume_state": r["auto_resume_state"]})
    recs.append(rec)

    # ---- R4-CE-10 (S08 applied view required elements — R2.2 view retained)
    seq22, seq21 = ctx["seq_view_r22"], ctx["seq_view_r21"]
    npm = check_s08_required(seq22, ctx["n04_r22"])
    r21m = check_s08_required(seq21, ctx["n04_r22"])
    defect_models = []
    tokens_to_drop = [("entry_gate", "HK_PHASE2_START_AUTHORIZATION_MATCHES"),
                      ("entry_gate", "COMMON_REPO_INDEPENDENT_FRESHNESS_CONFIRMED"),
                      ("entry_gate", "PHASE2_FIRST_ENTRY_GATE"),
                      ("actions", "DISPATCH_ELIGIBLE 평가")]
    for where, tok in tokens_to_drop:
        v = copy.deepcopy(seq22)
        s08c = {s["stage_id"]: s for s in v["stages"]}["S08"]
        s08c[where] = [x for x in s08c[where] if tok not in x]
        chk = check_s08_required(v, ctx["n04_r22"])
        defect_models.append({"mutation": "remove %s token '%s'" % (where, tok), "s08_ok": chk["s08_ok"], "missing": chk["missing"]})
    drej = all(not d["s08_ok"] for d in defect_models) and (r21m["s08_ok"] is False)
    rec = base("R4-CE-10", "C1R21-N04", "S08 필수 원소 누락 적용 뷰 -> 검사기 FAIL", "S08_APPLIED_VIEW")
    rec.update({"input_state": {"view": "R2.2 cumulative applied view PATCH-R2-2-03 (stages[7] S08) — R2.3 무변경"},
                "computed_output": {"normal_r2_2_view": npm, "r2_1_view": r21m}, "expected_output": {"s08_ok": True, "defect_s08_ok": False},
                "match": bool(npm["s08_ok"]), "normal_model_accepted": bool(npm["s08_ok"]),
                "defect_model": {"description_ko": "S08 필수 원소 각각을 적용 뷰에서 제거한 변조 4종 + R2.1 뷰 S08 누락 재현", "models": defect_models, "r2_1_view_s08_ok": r21m["s08_ok"],
                                 "defect_model_rejected": bool(drej)},
                "defect_model_rejected": bool(drej), "synthetic_state_transitions": dict(ZERO_SYNTH),
                "consumption_state": "NOT_APPLICABLE_VIEW", "reuse_state": "NOT_APPLICABLE", "auto_resume_state": "DISABLED"})
    recs.append(rec)

    # ---- R4-CE-11 (reobservation — R2.3 ledger-bound fixture)
    fx = ctx["fixtures"]["fixture-anchor-reobservation-r2-3.json"]
    norm = validate_anchor_observations_r2_3(fx["issuance_sequence"], fx["observations"], ctx["n03_r21"])
    dv = {d["variant_id"]: d for d in fx["defect_variants"]}
    cross = validate_anchor_observations_r2_3(fx["issuance_sequence"], fx["observations"] + [dv["R5-CE-10_CROSS_LEDGER"]["observation"]], ctx["n03_r21"])
    conf = validate_anchor_observations_r2_3(fx["issuance_sequence"], fx["observations"] + [dv["ANCHOR_CONFLICT_DIFF_PAYLOAD"]["observation"]], ctx["n03_r21"])
    reis = validate_anchor_observations_r2_3(fx["issuance_sequence"], fx["observations"] + [dv["ANCHOR_REISSUE_CONFLICT"]["observation"]], ctx["n03_r21"])
    missl = validate_anchor_observations_r2_3(fx["issuance_sequence"], fx["observations"] + [dv["LEDGER_IDENTITY_MISSING_OBSERVATION"]["observation"]], ctx["n03_r21"])
    mixed_iss = copy.deepcopy(fx["issuance_sequence"])
    mixed_iss[2]["ledger_instance_id"] = "L2"
    mixed = validate_anchor_observations_r2_3(mixed_iss, fx["observations"], ctx["n03_r21"])
    dup_iss = copy.deepcopy(fx["issuance_sequence"]) + [copy.deepcopy(fx["issuance_sequence"][2])]
    dup = validate_anchor_observations_r2_3(dup_iss, fx["observations"], ctx["n03_r21"])
    match = (norm["overall"] == "VALID" and norm["reobservation_classification"] == "REOBSERVATION_OF_EXISTING_ANCHOR"
             and norm["reobservation_allowed"] is True and norm["new_issuance_count_from_observations"] == 0 and len(norm["conflicts"]) == 0)
    drej = (cross["overall"] == "INVALID" and "CROSS_LEDGER_REOBSERVATION_REJECTED" in [c["code"] for c in cross["conflicts"]]
            and conf["overall"] == "INVALID" and "ANCHOR_CONFLICT" in [c["code"] for c in conf["conflicts"]]
            and reis["overall"] == "INVALID" and "ANCHOR_REISSUE_CONFLICT" in [c["code"] for c in reis["conflicts"]]
            and missl["overall"] == "INVALID" and "LEDGER_IDENTITY_MISSING" in [c["code"] for c in missl["conflicts"]]
            and mixed["seq_check"] == "INVALID" and any(e.startswith("LEDGER_INSTANCE_MIXED") for e in mixed["seq_errors"])
            and dup["seq_check"] == "INVALID" and dup["seq_errors_has_anchor_conflict"])
    rec = base("R4-CE-11", "C1R21-N02", "동일 앵커·동일 payload 반복 관측 -> 재열람 허용, 신규 발급 아님", "ANCHOR_REOBSERVATION")
    rec.update({"fixture_ref": "fixtures/fixture-anchor-reobservation-r2-3.json", "computed_output": norm,
                "expected_output": fx["expected"], "match": bool(match), "normal_model_accepted": bool(match),
                "defect_model": {"description_ko": "교차 원장 / 다른 payload / 다른 commit / ledger 누락 관측 / 혼합 원장 발급 / 발급 목록 중복 행",
                                 "computed_output": {"cross_ledger": {"overall": cross["overall"], "conflicts": cross["conflicts"]},
                                                     "diff_payload": {"overall": conf["overall"], "conflicts": conf["conflicts"]},
                                                     "reissue_conflict": {"overall": reis["overall"], "conflicts": reis["conflicts"]},
                                                     "missing_ledger": {"overall": missl["overall"], "conflicts": missl["conflicts"]},
                                                     "mixed_issuance": {"seq_check": mixed["seq_check"], "seq_errors": mixed["seq_errors"]},
                                                     "duplicate_issuance_row": {"seq_check": dup["seq_check"], "seq_errors": dup["seq_errors"]}},
                                 "defect_model_rejected": bool(drej)},
                "defect_model_rejected": bool(drej), "synthetic_state_transitions": dict(ZERO_SYNTH),
                "consumption_state": "NOT_APPLICABLE_ANCHOR", "reuse_state": "NOT_APPLICABLE", "auto_resume_state": "DISABLED"})
    recs.append(rec)

    # ---- R4-CE-12 (S04 order)
    a22 = {s["stage_id"]: s for s in seq22["stages"]}["S04"]["actions"]
    a21 = {s["stage_id"]: s for s in seq21["stages"]}["S04"]["actions"]
    ok22 = check_s04_order(a22, n03_22)
    ok21 = check_s04_order(a21, n03_22)
    mut_actions = list(a22)
    i_g1b = next(i for i, a in enumerate(a22) if "S04-G1b" in a)
    i_elig = next(i for i, a in enumerate(a22) if "CONSUMPTION_ELIGIBLE 평가" in a)
    mut_actions[i_g1b], mut_actions[i_elig] = mut_actions[i_elig], mut_actions[i_g1b]
    ok_mut = check_s04_order(mut_actions, n03_22)
    match = (ok22["order_valid"] is True and ok21["order_valid"] is False)
    drej = (ok21["order_valid"] is False and ok_mut["order_valid"] is False
            and any(v["code"] == "APPLIED_ORDER_INVERSION_FAIL" for v in ok21["violations"])
            and any(v["code"] == "APPLIED_ORDER_INVERSION_FAIL" for v in ok_mut["violations"]))
    rec = base("R4-CE-12", "C1R21-N03", "S04-G1과 소비 자격 평가 역전 -> 검사기 FAIL", "S04_ORDER")
    rec.update({"input_state": {"s04_actions_r2_2_view": a22, "s04_actions_r2_1_view": a21},
                "computed_output": {"r2_2_view": ok22, "r2_1_view": ok21, "r2_2_view_inverted_defect": ok_mut},
                "expected_output": {"order_valid": True, "r2_1_order_valid": False, "inverted_order_valid": False},
                "match": bool(match), "normal_model_accepted": bool(match),
                "defect_model": {"description_ko": "R2.1 적용 뷰(DEFECT 원형)와 R2.2 뷰에서 S04-G1b·소비 자격 평가 순서를 맞바꾼 변조",
                                 "computed_output": {"r2_1_view": ok21, "inverted": ok_mut}, "defect_model_rejected": bool(drej)},
                "defect_model_rejected": bool(drej), "synthetic_state_transitions": dict(ZERO_SYNTH),
                "consumption_state": "NOT_APPLICABLE_VIEW", "reuse_state": "NOT_APPLICABLE", "auto_resume_state": "DISABLED"})
    recs.append(rec)

    return recs


def write_r4_ce_evidence(records, path=None):
    path = path or os.path.join(HERE, "evidence", "r4-ce-01-12-state-evaluation-r2-3.json")
    all_ok = all(r["match"] and r["defect_model_rejected"] for r in records)
    doc = {
        "record_type": "IAAS_C1_R2_3_R4_CE_STATE_EVALUATION",
        "schema": "iaas-c1-r2-3.r4-ce-state-evaluation.1",
        "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.3",
        "case_id": "IAAS-C1-REMEDIATION-DESIGN-PILOT-025",
        "source_round": 5,
        "note_ko": "R4-CE-01~12를 R2.3 규칙·검사기로 재평가한 기록. R4-CE-02는 R2.2 게시 입력(소비 기록 부재)을 음성 대조로 보존하고 소비 확정 결합을 포함한 정정 양성을 추가했다. R4-CE-05 양성 대조는 ES04 상태 객체 형식이며, R2.2 존재-전용 불리언 양성은 음성 대조로 이동했다.",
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


# ----------------------------------------------------------------- truth table (R2.3 rules)
def build_truth_table_r2_3(ctx):
    n01 = ctx["n01"]
    I = ctx["r4_inputs"]
    rows = []

    def row(point, case, st, exp_state, exp_decision, rule_expected=None):
        res = evaluate_entry_state_r2_3(st, n01)
        ok = (res["derived_state"] == exp_state and res["decision"] == exp_decision
              and (rule_expected is None or res["matched_rule_id"] == rule_expected))
        rows.append({"evaluation_point": point, "case": case, "matched_rule_id": res["matched_rule_id"],
                     "derived_state": res["derived_state"], "decision": res["decision"],
                     "blocked": res["blocked"], "proceed": res["proceed"],
                     "expected_derived_state": exp_state, "expected_decision": exp_decision,
                     "expected_rule_id": rule_expected, "ok": bool(ok)})

    c1 = I["R4-CE-01"]["input_state"]
    row("S04_ENTRY", "01_FIRST_ENTRY_NORMAL", c1, "FIRST_ENTRY_CONFIRMED", "PROCEED_FIRST_CONSUMPTION", "DER-08_R2_2")
    row("S04_ENTRY", "02_PRIOR_ATTEMPT_EVIDENCE", I["R4-CE-06"]["input_state"], "CONSUMPTION_ATTEMPT_AUTHORIZED_BUT_EVIDENCE_ABSENT", "BLOCKED", "DER-01_R2_2")
    row("S04_ENTRY", "03_IDENTITY_ATTEMPT_MISMATCH", I["R4-CE-08"]["input_state"], "PHASE1_START_NOT_AUTHORIZED_FOR_THIS_RUN_ATTEMPT", "BLOCKED", "DER-10_R2_2")
    s = copy.deepcopy(c1); s["effects"].update({"crr_present": True, "cro_present": True, "consumption_record_present": True, "a1_present": True})
    row("S04_ENTRY", "04_EFFECT_ALL_CONFIRMED", s, "ALREADY_CONSUMED_EFFECT_CONFIRMED", "BLOCKED_NO_RECONSUME", "DER-11_R2_2")
    s = copy.deepcopy(c1); s["effects"]["crr_present"] = True
    row("S04_ENTRY", "05_IN_DOUBT_CRR_ONLY", s, "IN_DOUBT", "BLOCKED", "DER-02_R2_2")
    s = copy.deepcopy(c1); s["common_repo"]["refs"]["ledger/v1"]["history"] = ["L0-rewritten"]
    row("S04_ENTRY", "06_SNAPSHOT_REGRESSION", s, "COMMON_REPO_REGRESSION_DETECTED", "BLOCKED", "DER-05_R2_2")
    s = copy.deepcopy(c1); s["anchors"]["readable"] = False
    row("S04_ENTRY", "07_EVIDENCE_UNREADABLE", s, "INDEPENDENT_EVIDENCE_UNAVAILABLE", "BLOCKED", "DER-06_R2_2")
    row("S04_ENTRY", "08_FIRST_ENTRY_INDETERMINATE", I["R4-CE-09"]["input_state"], "ENTRY_OR_EFFECT_UNCERTAIN", "BLOCKED", "DER-13_R2_2")
    s = copy.deepcopy(c1); s["recovery_status"] = "RECOVERY_REQUIRED"
    row("S04_ENTRY", "09_RECOVERY_PENDING", s, "RECOVERY_PENDING_HK_ONLY", "BLOCKED", "DER-07_R2_2")
    s = copy.deepcopy(c1); s["hsa_record"] = None
    row("S04_ENTRY", "10_NO_HSA_RECORD", s, "INDEPENDENT_EVIDENCE_UNAVAILABLE", "BLOCKED", "DER-06_R2_2")
    s = copy.deepcopy(c1); s["anchors"]["records"] = list(s["anchors"]["records"]) + [{"anchor_kind": "A1_CONSUMPTION_OWNERSHIP", "anchor_seq": 1, "checkpoint_reason": "CONSUMPTION_FIXED", "references_execution_id": "EXEC-001"}]
    row("S04_ENTRY", "11_ANCHOR_REFERENCE_EXISTS", s, "CONSUMPTION_ATTEMPT_AUTHORIZED_BUT_EVIDENCE_ABSENT", "BLOCKED", "DER-01_R2_2")
    s = copy.deepcopy(c1); s["hsa_registry"]["recovery_authorizations_for_subject"] = [{"approval_record_id": "APR-001", "start_authorization_seq": 1}]
    row("S04_ENTRY", "12_RECOVERY_AUTHORIZATION_EXISTS", s, "CONSUMPTION_ATTEMPT_AUTHORIZED_BUT_EVIDENCE_ABSENT", "BLOCKED", "DER-01_R2_2")
    s = copy.deepcopy(c1); s["effects"].pop("crr_present")
    row("S04_ENTRY", "13_EFFECT_STATE_UNKNOWN_CRR_MISSING", s, "STATE_INPUT_UNKNOWN", "BLOCKED", "DER-15_R2_3")
    s = copy.deepcopy(c1); s.pop("recovery_status")
    row("S04_ENTRY", "14_RECOVERY_STATUS_MISSING", s, "STATE_INPUT_UNKNOWN", "BLOCKED", "DER-15_R2_3")

    c2 = I["R4-CE-02_R2_3_POSITIVE"]["input_state"]
    row("S08_ENTRY", "01_FIRST_ENTRY_NORMAL_P2_CONSUMPTION_BOUND", c2, "PHASE2_FIRST_ENTRY_CONFIRMED", "PROCEED_FIRST_PHASE2", "DER-09_R2_3")
    row("S08_ENTRY", "02_PRIOR_ATTEMPT_EVIDENCE_P2", I["R4-CE-07"]["input_state"], "PHASE2_START_AUTHORIZED_BUT_OWNERSHIP_ABSENT", "BLOCKED", "DER-03_R2_2")
    row("S08_ENTRY", "03_IDENTITY_ATTEMPT_MISMATCH_P2", I["R4-CE-08"]["input_state_secondary"], "PHASE2_START_NOT_AUTHORIZED_FOR_THIS_RUN_ATTEMPT", "BLOCKED", "DER-04_R2_2")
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
    s = copy.deepcopy(c2); s["anchors"]["records"] = list(s["anchors"]["records"]) + [{"anchor_kind": "A2_EXECUTION_PROGRESS", "anchor_seq": 2, "checkpoint_reason": "FIRST_DISPATCH_FIXED", "references_execution_id": "EXEC-001"}]
    row("S08_ENTRY", "12_A2_ANCHOR_PRIOR_PROGRESS", s, "PHASE2_START_AUTHORIZED_BUT_OWNERSHIP_ABSENT", "BLOCKED", "DER-03_R2_2")
    row("S08_ENTRY", "13_CONSUMPTION_UNBOUND_A1_ONLY", ctx["r5_inputs"]["R5-CE-03"]["cases"][0]["input_state"], "PHASE2_FIRST_ENTRY_CONFIRMED_CONSUMPTION_UNBOUND", "BLOCKED", "DER-16_R2_3")
    row("S08_ENTRY", "14_LEGACY_CE02_NO_CONSUMPTION_RECORDS", I["R4-CE-02_R2_2_LEGACY_NEGATIVE_CONTROL"]["input_state"], "PHASE2_FIRST_ENTRY_CONFIRMED_CONSUMPTION_UNBOUND", "BLOCKED", "DER-16_R2_3")
    s = copy.deepcopy(c2); s["effects"].pop("eol_present")
    row("S08_ENTRY", "15_EFFECT_STATE_UNKNOWN_EOL_MISSING", s, "STATE_INPUT_UNKNOWN", "BLOCKED", "DER-15_R2_3")

    return {"record_type": "IAAS_C1_R2_3_ENTRY_STATE_TRUTH_TABLE", "schema": "iaas-c1-r2-3.entry-state-truth-table.1",
            "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.3",
            "note_ko": "S04/S08 entry 상태 조합을 R2.3 계약의 state_evaluation_rules(DER-15_R2_3·DER-16_R2_3·DER-09_R2_3 포함)로 계산한 결과.",
            "summary": {"rows": len(rows), "ok": sum(1 for r in rows if r["ok"]),
                        "s04_rows": sum(1 for r in rows if r["evaluation_point"] == "S04_ENTRY"),
                        "s08_rows": sum(1 for r in rows if r["evaluation_point"] == "S08_ENTRY")},
            "rows": rows}


# ----------------------------------------------------------------- R5-CE-01~10 evaluation
def _expect_ok(exp, res, ctx):
    """기대 항목을 계산 결과에서 확인한다."""
    ok = True
    checks = []
    def chk(name, cond):
        nonlocal ok
        checks.append({"item": name, "ok": bool(cond)})
        ok = ok and bool(cond)
    if "blocked" in exp:
        chk("blocked==%s" % exp["blocked"], res.get("blocked") == exp["blocked"])
    if "derived_state" in exp:
        chk("derived_state==%s" % exp["derived_state"], res.get("derived_state") == exp["derived_state"])
    if "decision" in exp:
        chk("decision==%s" % exp["decision"], res.get("decision") == exp["decision"])
    if "rule" in exp:
        chk("matched_rule_id==%s" % exp["rule"], res.get("matched_rule_id") == exp["rule"])
    if "first_entry_confirmed" in exp and "match_blocked" not in exp and "first_entry_confirmed" in res:
        chk("first_entry_confirmed", res.get("first_entry_confirmed") == exp["first_entry_confirmed"])
    if exp.get("effect_state_all_unknown"):
        chk("effect_state_all_unknown", len(res.get("effect_state", {})) > 0 and all(v == "UNKNOWN" for v in res["effect_state"].values()))
    if "effect_unknown_key" in exp:
        chk("effect_state[%s]==UNKNOWN" % exp["effect_unknown_key"], res.get("effect_state", {}).get(exp["effect_unknown_key"]) == "UNKNOWN")
    if "input_error_contains" in exp:
        chk("input_error contains %s" % exp["input_error_contains"], any(exp["input_error_contains"] in e for e in res.get("input_errors", [])))
    if "eol_creation_allowed" in exp:
        chk("eol_creation_allowed", res.get("eol_creation_allowed") == exp["eol_creation_allowed"])
    if "consumption_binding_confirmed" in exp:
        chk("consumption_binding_confirmed", res.get("consumption_binding_confirmed") == exp["consumption_binding_confirmed"])
    if "consumption_state" in exp:
        chk("consumption_state==%s" % exp["consumption_state"], res.get("consumption_state") == exp["consumption_state"])
    if "effective_permission_evidence_produced" in exp:
        chk("effective_permission_evidence_produced", res.get("effective_permission_evidence_produced") == exp["effective_permission_evidence_produced"])
    if "POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED" in exp:
        chk("POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED", res.get("POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED") == exp["POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED"])
    if "CONSUMPTION_ELIGIBLE" in exp:
        chk("CONSUMPTION_ELIGIBLE", res.get("CONSUMPTION_ELIGIBLE") == exp["CONSUMPTION_ELIGIBLE"])
    if "CRR_CREATED" in exp:
        chk("CRR_CREATED", res.get("CRR_CREATED") == exp["CRR_CREATED"])
    if "APPROVAL_CONSUMED" in exp:
        chk("APPROVAL_CONSUMED", res.get("APPROVAL_CONSUMED") == exp["APPROVAL_CONSUMED"])
    if exp.get("reason"):
        chk("reason_codes contains %s" % exp["reason"], exp["reason"] in (res.get("reason_codes") or []))
    if "reason" in exp and exp.get("reason") is None and "CONSUMPTION_ELIGIBLE" in res:
        chk("no reason", len(res.get("reason_codes") or []) == 0)
    if "seq_check" in exp:
        chk("seq_check==%s" % exp["seq_check"], res.get("seq_check") == exp["seq_check"])
    if "payload_check" in exp:
        chk("payload_check==%s" % exp["payload_check"], res.get("payload_check") == exp["payload_check"])
    if "overall" in exp:
        chk("overall==%s" % exp["overall"], res.get("overall") == exp["overall"])
    if "gate" in exp:
        chk("gate==%s" % exp["gate"], res.get("gate") == exp["gate"])
    if "code" in exp:
        chk("codes contains %s" % exp["code"], exp["code"] in (res.get("codes") or []))
    if "reobservation_allowed" in exp:
        chk("reobservation_allowed", res.get("reobservation_allowed") == exp["reobservation_allowed"])
    if "reobservation_classification" in exp:
        chk("reobservation_classification", res.get("reobservation_classification") == exp["reobservation_classification"])
    if "new_issuance_count_from_observations" in exp:
        chk("new_issuance_count_from_observations", res.get("new_issuance_count_from_observations") == exp["new_issuance_count_from_observations"])
    if "DISPATCH_ELIGIBLE" in exp:
        chk("DISPATCH_ELIGIBLE", res.get("DISPATCH_ELIGIBLE") == exp["DISPATCH_ELIGIBLE"])
    if "consumption_preserved" in exp:
        chk("consumption_preserved", res.get("consumption_preserved") == exp["consumption_preserved"])
    if "consumption_state" in exp:
        chk("consumption_state", res.get("consumption_state") == exp["consumption_state"])
    if "synthetic_state_transitions" in exp:
        chk("synthetic_state_transitions", res.get("synthetic_state_transitions") == exp["synthetic_state_transitions"])
    if "auto_reconsume" in exp:
        chk("auto_reconsume==0", (res.get("auto_reconsume", res.get("external_side_effects_actual", {}).get("auto_reconsume", 0)) if isinstance(res.get("auto_reconsume", 0), int) else 0) == exp["auto_reconsume"])
    if "auto_resume" in exp:
        chk("auto_resume==0", res.get("auto_resume", 0) == exp["auto_resume"] or res.get("auto_resume_state") == "DISABLED")
    if "blocked_at" in exp:
        chk("blocked_at==%s" % exp["blocked_at"], res.get("blocked_at") == exp["blocked_at"])
    if "consumption_binding_confirmed" in exp:
        chk("consumption_binding_confirmed", res.get("consumption_binding_confirmed") == exp["consumption_binding_confirmed"])
    return ok, checks


def _fixture_defect_variant(fx, variant_id):
    for d in fx.get("defect_variants", []):
        if d.get("variant_id") == variant_id:
            return d
    return None


def _anchor_fixture_eval_r23(fx, payload_override, chain_override, n02_22, n03_23):
    chain = chain_override if chain_override is not None else fx["anchor_chain_state"]
    payload = payload_override if payload_override is not None else fx["anchor_payload"]
    tmp = {"anchor_chain_state": chain, "anchor_payload": payload}
    seq = fixture_seq_admissible(tmp)
    pv = validate_a2_payload_r2_3(payload, chain, n02_22, n03_23)
    overall = "VALID" if (seq["seq_check"] == "VALID" and pv["payload_check"] == "VALID") else "INVALID"
    return {"seq_check": seq["seq_check"], "seq_detail": seq, "payload_check": pv["payload_check"],
            "codes": pv["codes"], "payload_errors": pv["payload_errors"], "overall": overall,
            "gate": anchor_fixture_gate(seq["seq_check"], pv["payload_check"], overall)}


def build_r5_ce_records(ctx):
    L = ctx["legacy22"]
    n01, n03, n04 = ctx["n01"], ctx["n03"], ctx["n04"]
    n01_22, n02_22, n03_22 = ctx["n01_r22"], ctx["n02_r22"], ctx["n03_r22"]
    elig23, elig22 = ctx["elig_view_r23"], ctx["elig_view_r22"]
    I = ctx["r5_inputs"]
    recs = []

    # ---------------- R5-CE-01
    cin = I["R5-CE-01"]
    cases_out = []
    for c in cin["cases"]:
        res = evaluate_entry_state_r2_3(c["input_state"], n01)
        ok, checks = _expect_ok(c["expected"], res, ctx)
        cases_out.append({"case_id": c["case_id"], "primary": bool(c.get("primary")), "description_ko": c["description_ko"],
                          "computed_output": res, "expected": c["expected"], "checks": checks, "match": bool(ok), "blocked": res["blocked"]})
    primary = [x for x in cases_out if x["primary"]][0]
    leg = L.evaluate_entry_state(cin["cases"][0]["input_state"], n01_22)
    defect_reproduced = (leg["blocked"] is False and str(leg["decision"]).startswith("PROCEED"))
    recs.append({
        "id": "R5-CE-01", "finding": "C1R22-N01", "requirement_ko": cin["requirement_ko"], "evaluation_type": cin["evaluation_type"],
        "cases": cases_out, "match": all(x["match"] for x in cases_out), "normal_model_accepted": all(x["match"] for x in cases_out),
        "defect_model": {"description_ko": "R2.2 검사기(effects 누락 -> 빈 객체, 필드 누락 -> false)로 같은 주 입력을 평가하면 PROCEED로 남는다(결함 재현)",
                         "input_case": "R5-CE-01.A", "r2_2_computed_output": {"matched_rule_id": leg["matched_rule_id"], "derived_state": leg["derived_state"],
                                                                              "decision": leg["decision"], "blocked": leg["blocked"], "s05_allowed": leg.get("s05_allowed")},
                         "defect_model_rejected": bool(defect_reproduced)},
        "defect_model_rejected": bool(defect_reproduced),
        "computed_output": primary["computed_output"], "expected_output": primary["expected"],
        "side_effects": dict(ZERO_EXTERNAL), "external_side_effects_actual": dict(ZERO_EXTERNAL),
        "synthetic_state_transitions": dict(ZERO_SYNTH),
        "consumption_state": primary["computed_output"]["consumption_state"], "reuse_state": primary["computed_output"]["reuse_state"],
        "auto_resume_state": "DISABLED",
    })

    # ---------------- R5-CE-02
    cin = I["R5-CE-02"]
    cases_out = []
    for c in cin["cases"]:
        res = evaluate_entry_state_r2_3(c["input_state"], n01)
        ok, checks = _expect_ok(c["expected"], res, ctx)
        cases_out.append({"case_id": c["case_id"], "primary": bool(c.get("primary")), "description_ko": c["description_ko"],
                          "computed_output": res, "expected": c["expected"], "checks": checks, "match": bool(ok), "blocked": res["blocked"]})
    primary = [x for x in cases_out if x["primary"]][0]
    leg = L.evaluate_entry_state(cin["cases"][0]["input_state"], n01_22)
    leg_d = L.evaluate_entry_state(cin["cases"][3]["input_state"], n01_22)   # P2 bound_a1_ref 누락
    defect_reproduced = (leg["blocked"] is False and str(leg["decision"]).startswith("PROCEED")
                         and leg_d["blocked"] is False and str(leg_d["decision"]).startswith("PROCEED"))
    recs.append({
        "id": "R5-CE-02", "finding": "C1R22-N01", "requirement_ko": cin["requirement_ko"], "evaluation_type": cin["evaluation_type"],
        "cases": cases_out, "match": all(x["match"] for x in cases_out), "normal_model_accepted": all(x["match"] for x in cases_out),
        "defect_model": {"description_ko": "R2.2 검사기는 recovery_status 누락을 NORMAL로, context.bound_a1_ref 누락을 '비교 생략'으로 처리해 두 입력 모두 PROCEED로 판정한다(결함 재현)",
                         "r2_2_on_recovery_missing": {"matched_rule_id": leg["matched_rule_id"], "decision": leg["decision"], "blocked": leg["blocked"]},
                         "r2_2_on_bound_a1_missing": {"matched_rule_id": leg_d["matched_rule_id"], "decision": leg_d["decision"], "blocked": leg_d["blocked"]},
                         "defect_model_rejected": bool(defect_reproduced)},
        "defect_model_rejected": bool(defect_reproduced),
        "computed_output": primary["computed_output"], "expected_output": primary["expected"],
        "side_effects": dict(ZERO_EXTERNAL), "external_side_effects_actual": dict(ZERO_EXTERNAL),
        "synthetic_state_transitions": dict(ZERO_SYNTH),
        "consumption_state": primary["computed_output"]["consumption_state"], "reuse_state": primary["computed_output"]["reuse_state"],
        "auto_resume_state": "DISABLED",
    })

    # ---------------- R5-CE-03
    cin = I["R5-CE-03"]
    c = cin["cases"][0]
    st = c["input_state"]
    res = evaluate_entry_state_r2_3(st, n01)
    fx = ctx["fixtures"]["fixture-connected-normal-path.json"]
    st_disp = copy.deepcopy(st)
    st_disp["atoms"] = copy.deepcopy(fx["phase2_atoms_true"])
    disp = evaluate_dispatch_eligibility_r2_3(st_disp, elig23, res)
    res_with_disp = dict(res)
    res_with_disp["DISPATCH_ELIGIBLE"] = disp["DISPATCH_ELIGIBLE"]
    res_with_disp["dispatch_false_atoms"] = disp["false_atoms"]
    res_with_disp["dispatch_missing_atoms"] = disp["missing_atoms"]
    ok, checks = _expect_ok(c["expected"], res_with_disp, ctx)
    ok2 = (sorted(disp["false_atoms"] + disp["missing_atoms"]) == sorted(c["expected"]["dispatch_missing_or_false_atoms"]))
    leg = L.evaluate_entry_state(st, n01_22)
    defect_reproduced = (leg["blocked"] is False and leg.get("eol_creation_allowed") is True)
    recs.append({
        "id": "R5-CE-03", "finding": "C1R22-N02", "requirement_ko": cin["requirement_ko"], "evaluation_type": "ENTRY_STATE+DISPATCH_ELIGIBILITY",
        "cases": [{"case_id": c["case_id"], "primary": True, "description_ko": c["description_ko"], "computed_output": res_with_disp,
                   "dispatch_evaluation": disp, "expected": c["expected"], "checks": checks, "dispatch_atoms_check": {"ok": ok2,
                   "false_atoms": disp["false_atoms"], "missing_atoms": disp["missing_atoms"]}, "match": bool(ok and ok2)}],
        "match": bool(ok and ok2), "normal_model_accepted": bool(ok and ok2),
        "defect_model": {"description_ko": "R2.2 DER-09_R2_2(소비 결합 조건 없음)로 같은 입력을 평가하면 eol_creation_allowed=true로 통과한다(결함 재현)",
                         "r2_2_computed_output": {"matched_rule_id": leg["matched_rule_id"], "derived_state": leg["derived_state"], "decision": leg["decision"],
                                                  "blocked": leg["blocked"], "eol_creation_allowed": leg.get("eol_creation_allowed")},
                         "defect_model_rejected": bool(defect_reproduced)},
        "defect_model_rejected": bool(defect_reproduced),
        "computed_output": res_with_disp, "expected_output": c["expected"],
        "side_effects": dict(ZERO_EXTERNAL), "external_side_effects_actual": dict(ZERO_EXTERNAL),
        "synthetic_state_transitions": dict(ZERO_SYNTH),
        "consumption_state": res["consumption_state"], "reuse_state": res["reuse_state"], "auto_resume_state": "DISABLED",
    })

    # ---------------- R5-CE-04
    cin = I["R5-CE-04"]
    cases_out = []
    for c in cin["cases"]:
        res = evaluate_consumption_eligibility_r2_3(c["input_state"], elig23, n04)
        ok, checks = _expect_ok(c["expected"], res, ctx)
        cases_out.append({"case_id": c["case_id"], "primary": bool(c.get("primary")), "positive_control": bool(c.get("positive_control")),
                          "description_ko": c["description_ko"], "computed_output": res, "expected": c["expected"],
                          "checks": checks, "match": bool(ok)})
    def _ce04(cid):
        return [x for x in cases_out if x["case_id"] == cid][0]
    a = _ce04("R5-CE-04.A")
    g = _ce04("R5-CE-04.G_LEGACY_PRESENCE_ONLY")
    leg_state = [c for c in cin["cases"] if c["case_id"] == "R5-CE-04.G_LEGACY_PRESENCE_ONLY"][0]["input_state"]
    leg22 = L.evaluate_consumption_eligibility(leg_state, elig22, n03_22)
    leg22_a = L.evaluate_consumption_eligibility({"credential_issued": True, "first_entry_confirmed": True,
                                                  "es04_evidence_present": {k: True for k in ["ES04-01", "ES04-02", "ES04-03", "ES04-04", "ES04-05"]},
                                                  "atoms": leg_state["atoms"]}, elig22, n03_22)
    defect_reproduced = (leg22_a["CONSUMPTION_ELIGIBLE"] is True and a["computed_output"]["CONSUMPTION_ELIGIBLE"] is False)
    recs.append({
        "id": "R5-CE-04", "finding": "C1R22-N04", "requirement_ko": cin["requirement_ko"], "evaluation_type": cin["evaluation_type"],
        "cases": cases_out, "match": all(x["match"] for x in cases_out), "normal_model_accepted": all(x["match"] for x in cases_out if not x["case_id"].endswith("_POSITIVE")) and [x for x in cases_out if x["case_id"].endswith("_POSITIVE")][0]["match"],
        "defect_model": {"description_ko": "R2.2 검사기는 ES04 전부 존재(불리언 true)만으로 CONSUMPTION_ELIGIBLE=true를 산출한다 — FAIL·UNKNOWN·존재-전용을 구분하지 못한다(결함 재현)",
                         "r2_2_on_presence_only": {"POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED": leg22["POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED"],
                                                   "CONSUMPTION_ELIGIBLE": leg22["CONSUMPTION_ELIGIBLE"]},
                         "r2_2_on_identical_boolean_semantics": {"POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED": leg22_a["POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED"],
                                                                  "CONSUMPTION_ELIGIBLE": leg22_a["CONSUMPTION_ELIGIBLE"]},
                         "defect_model_rejected": bool(defect_reproduced)},
        "defect_model_rejected": bool(defect_reproduced),
        "computed_output": a["computed_output"], "expected_output": a["expected"],
        "side_effects": dict(ZERO_EXTERNAL), "external_side_effects_actual": dict(ZERO_EXTERNAL),
        "synthetic_state_transitions": dict(ZERO_SYNTH),
        "consumption_state": a["computed_output"]["consumption_state"], "reuse_state": "REUSE_FORBIDDEN", "auto_resume_state": "DISABLED",
    })

    # ---------------- R5-CE-05
    cin = I["R5-CE-05"]
    path = run_connected_normal_path(ctx)
    exp = cin["expected"]
    ok = (path["all_pass"] and path["transitions"] == exp["synthetic_state_transitions"]
          and path["external"] == exp["external_side_effects_actual"]
          and path.get("post_dispatch_reentry", {}).get("decision") == exp["post_dispatch_reentry_decision"])
    # defect model: 소비 확정 연결 생략(R2.2 CE-02 입력으로 S08 평가) -> 경로 단절
    legacy_in = ctx["r4_inputs"]["R4-CE-02_R2_2_LEGACY_NEGATIVE_CONTROL"]["input_state"]
    dres = evaluate_entry_state_r2_3(legacy_in, n01)
    defect_reproduced = (dres["blocked"] is True and dres["matched_rule_id"] == "DER-16_R2_3")
    recs.append({
        "id": "R5-CE-05", "finding": "C1R22-N02", "requirement_ko": cin["requirement_ko"], "evaluation_type": cin["evaluation_type"],
        "fixture_ref": cin["fixture_ref"], "connected_path": path,
        "computed_output": {"steps_passed": sum(1 for s in path["steps"] if s["passed"]), "synthetic_state_transitions": path["transitions"],
                            "external_side_effects_actual": path["external"], "required_state_transitions": path.get("required_state_transitions"),
                            "post_dispatch_reentry": path.get("post_dispatch_reentry")},
        "expected_output": exp, "match": bool(ok), "normal_model_accepted": bool(ok),
        "defect_model": {"description_ko": "소비 확정 연결을 생략하고 R2.2 게시 CE-02 입력(CRR·CRO·소비 레코드 부재)으로 S08을 평가하면 DER-16_R2_3에서 경로가 단절된다(소비 확정 결합 없는 정상 도달 불가)",
                         "computed_output": {"blocked": dres["blocked"], "matched_rule_id": dres["matched_rule_id"], "derived_state": dres["derived_state"],
                                             "eol_created": 0, "candidate1_dispatched": 0},
                         "defect_model_rejected": bool(defect_reproduced)},
        "defect_model_rejected": bool(defect_reproduced),
        "side_effects": dict(ZERO_EXTERNAL), "external_side_effects_actual": path["external"],
        "synthetic_state_transitions": path["transitions"],
        "consumption_state": path["s08_result"]["consumption_state"], "reuse_state": "NOT_APPLICABLE", "auto_resume_state": "DISABLED",
    })

    # ---------------- R5-CE-06
    cin = I["R5-CE-06"]
    cases_out = []
    for c in cin["cases"]:
        out = run_connected_blocked_variant(ctx, c["variant"])
        ok, checks = _expect_ok(c["expected"], out, ctx)
        cases_out.append({"case_id": c["case_id"], "primary": bool(c.get("primary")), "description_ko": c["description_ko"],
                          "variant": c["variant"], "computed_output": out, "expected": c["expected"], "checks": checks, "match": bool(ok)})
    # defect: R2.2 CE-07 출력은 NOT_CONSUMED_BLOCKED (이미 소비된 승인을 미소비로 표기)
    ce07_in = ctx["r4_inputs"]["R4-CE-07"]["input_state"]
    leg22_07 = L.evaluate_entry_state(ce07_in, n01_22)
    defect_reproduced = (leg22_07["consumption_state"] == "NOT_CONSUMED_BLOCKED" and ce07_in is not None)
    recs.append({
        "id": "R5-CE-06", "finding": "C1R22-N02", "requirement_ko": cin["requirement_ko"], "evaluation_type": cin["evaluation_type"],
        "cases": cases_out, "match": all(x["match"] for x in cases_out), "normal_model_accepted": all(x["match"] for x in cases_out),
        "defect_model": {"description_ko": "R2.2 검사기는 소비 확정 후 차단에서도 Phase-2 소비 상태를 NOT_CONSUMED_BLOCKED로 출력한다(이미 확정된 소비를 미소비로 변경 표기 — 결함 재현)",
                         "r2_2_consumption_state_on_ce07": leg22_07["consumption_state"],
                         "defect_model_rejected": bool(defect_reproduced)},
        "defect_model_rejected": bool(defect_reproduced),
        "computed_output": [x["computed_output"] for x in cases_out if x["primary"]][0], "expected_output": cin["cases"][0]["expected"],
        "side_effects": dict(ZERO_EXTERNAL), "external_side_effects_actual": dict(ZERO_EXTERNAL),
        "synthetic_state_transitions": [x["computed_output"].get("synthetic_state_transitions") for x in cases_out if x["primary"]][0],
        "consumption_state": [x["computed_output"]["consumption_state"] for x in cases_out if x["primary"]][0],
        "reuse_state": "REUSE_FORBIDDEN", "auto_resume_state": "DISABLED",
    })

    # ---------------- R5-CE-07
    cin = I["R5-CE-07"]
    c = cin["cases"][0]
    fx_leg = ctx["fixtures"]["fixture-pre-final-acceptance.json"]   # R2.2 게시 원문 (읽기 전용)
    ev = _anchor_fixture_eval_r23(fx_leg, None, None, n02_22, n03)
    ok, checks = _expect_ok(c["expected"], ev, ctx)
    leg_seq = L.fixture_seq_admissible(fx_leg)
    leg_pv = L.validate_a2_payload(fx_leg["anchor_payload"], fx_leg["anchor_chain_state"], n02_22)
    leg_c06_pass = (leg_pv["payload_check"] == "VALID")   # R2.2 C-06 성공 조건은 payload_check만 확인했다
    defect_reproduced = (leg_seq["seq_check"] == "INVALID" and leg_c06_pass is True and ev["gate"] == "FAIL")
    recs.append({
        "id": "R5-CE-07", "finding": "C1R22-N03", "requirement_ko": cin["requirement_ko"], "evaluation_type": cin["evaluation_type"],
        "cases": [{"case_id": c["case_id"], "primary": True, "description_ko": c["description_ko"], "fixture_ref": c["fixture_ref"],
                   "computed_output": ev, "expected": c["expected"], "checks": checks, "match": bool(ok)}],
        "match": bool(ok), "normal_model_accepted": bool(ok),
        "defect_model": {"description_ko": "R2.2 검사기 C-06은 이 fixture의 payload_check만 확인하고 seq_check·overall을 성공 조건에서 뺐다(seq INVALID인데 PASS). R2.3 gate는 seq·payload·overall 전부를 요구해 FAIL",
                         "r2_2_seq_check": leg_seq["seq_check"], "r2_2_payload_check": leg_pv["payload_check"],
                         "r2_2_c06_condition_satisfied": leg_c06_pass, "r2_3_gate": ev["gate"],
                         "defect_model_rejected": bool(defect_reproduced)},
        "defect_model_rejected": bool(defect_reproduced),
        "computed_output": ev, "expected_output": c["expected"],
        "side_effects": dict(ZERO_EXTERNAL), "external_side_effects_actual": dict(ZERO_EXTERNAL),
        "synthetic_state_transitions": dict(ZERO_SYNTH),
        "consumption_state": "NOT_APPLICABLE_ANCHOR", "reuse_state": "NOT_APPLICABLE", "auto_resume_state": "DISABLED",
    })

    # ---------------- R5-CE-08
    cin = I["R5-CE-08"]
    c = cin["cases"][0]
    fx = ctx["fixtures"]["fixture-pre-final-acceptance-r2-3.json"]
    dv = _fixture_defect_variant(fx, c["defect_variant"])
    ev = _anchor_fixture_eval_r23(fx, dv["anchor_payload"], None, n02_22, n03)
    ok, checks = _expect_ok(c["expected"], ev, ctx)
    ok = ok and c["expected"]["code"] in ev["codes"]
    leg_pv = L.validate_a2_payload(dv["anchor_payload"], fx["anchor_chain_state"], n02_22)
    defect_reproduced = (leg_pv["payload_check"] == "VALID" and ev["payload_check"] == "INVALID")
    recs.append({
        "id": "R5-CE-08", "finding": "C1R22-N03", "requirement_ko": cin["requirement_ko"], "evaluation_type": cin["evaluation_type"],
        "cases": [{"case_id": c["case_id"], "primary": True, "description_ko": c["description_ko"], "fixture_ref": c["fixture_ref"],
                   "defect_variant": c["defect_variant"], "computed_output": ev, "expected": c["expected"], "checks": checks, "match": bool(ok)}],
        "match": bool(ok), "normal_model_accepted": bool(ok),
        "defect_model": {"description_ko": "R2.2 검사기는 plan_state 허용 목록을 검사하지 않아 RESULT_CAPTURED를 VALID로 통과시킨다",
                         "r2_2_payload_check": leg_pv["payload_check"], "defect_model_rejected": bool(defect_reproduced)},
        "defect_model_rejected": bool(defect_reproduced),
        "computed_output": ev, "expected_output": c["expected"],
        "side_effects": dict(ZERO_EXTERNAL), "external_side_effects_actual": dict(ZERO_EXTERNAL),
        "synthetic_state_transitions": dict(ZERO_SYNTH),
        "consumption_state": "NOT_APPLICABLE_ANCHOR", "reuse_state": "NOT_APPLICABLE", "auto_resume_state": "DISABLED",
    })

    # ---------------- R5-CE-09
    cin = I["R5-CE-09"]
    fx = ctx["fixtures"]["fixture-pre-final-acceptance-r2-3.json"]
    cases_out = []
    for c in cin["cases"]:
        if c.get("defect_variant"):
            dv = _fixture_defect_variant(fx, c["defect_variant"])
            ev = _anchor_fixture_eval_r23(fx, dv["anchor_payload"], None, n02_22, n03)
        else:
            ev = _anchor_fixture_eval_r23(fx, None, None, n02_22, n03)
        ok, checks = _expect_ok(c["expected"], ev, ctx)
        if c["expected"].get("code"):
            ok = ok and c["expected"]["code"] in ev["codes"]
        cases_out.append({"case_id": c["case_id"], "primary": bool(c.get("primary")), "positive_control": bool(c.get("positive_control")),
                          "defect_variant": c.get("defect_variant"), "description_ko": c.get("description_ko", c["case_id"]), "computed_output": ev,
                          "expected": c["expected"], "checks": checks, "match": bool(ok)})
    dv_missing = _fixture_defect_variant(fx, "R5-CE-09_RECEIPT_MISSING")
    leg22_missing = L.validate_a2_payload(dv_missing["anchor_payload"], fx["anchor_chain_state"], n02_22)
    defect_reproduced = (leg22_missing["payload_check"] == "VALID" and cases_out[0]["computed_output"]["payload_check"] == "INVALID")
    recs.append({
        "id": "R5-CE-09", "finding": "C1R22-N03", "requirement_ko": cin["requirement_ko"], "evaluation_type": cin["evaluation_type"],
        "cases": cases_out, "match": all(x["match"] for x in cases_out), "normal_model_accepted": all(x["match"] for x in cases_out),
        "defect_model": {"description_ko": "R2.2 검사기는 최신 영수증 목록이 비어 있지 않은지만 확인해 order 4가 빠진 3개 영수증을 VALID로 통과시킨다",
                         "r2_2_payload_check_on_missing": leg22_missing["payload_check"], "r2_3_payload_check_on_missing": cases_out[0]["computed_output"]["payload_check"],
                         "defect_model_rejected": bool(defect_reproduced)},
        "defect_model_rejected": bool(defect_reproduced),
        "computed_output": cases_out[0]["computed_output"], "expected_output": cin["cases"][0]["expected"],
        "side_effects": dict(ZERO_EXTERNAL), "external_side_effects_actual": dict(ZERO_EXTERNAL),
        "synthetic_state_transitions": dict(ZERO_SYNTH),
        "consumption_state": "NOT_APPLICABLE_ANCHOR", "reuse_state": "NOT_APPLICABLE", "auto_resume_state": "DISABLED",
    })

    # ---------------- R5-CE-10
    cin = I["R5-CE-10"]
    fx = ctx["fixtures"]["fixture-anchor-reobservation-r2-3.json"]
    cases_out = []
    for c in cin["cases"]:
        if c.get("defect_variant"):
            dv = _fixture_defect_variant(fx, c["defect_variant"])
            if dv.get("issuance_override") == "mixed_ledger":
                iss = copy.deepcopy(fx["issuance_sequence"]); iss[2]["ledger_instance_id"] = "L2"
                res = validate_anchor_observations_r2_3(iss, fx["observations"], ctx["n03_r21"])
            elif dv.get("issuance_override") == "duplicate_row":
                iss = copy.deepcopy(fx["issuance_sequence"]) + [copy.deepcopy(fx["issuance_sequence"][2])]
                res = validate_anchor_observations_r2_3(iss, fx["observations"], ctx["n03_r21"])
            else:
                res = validate_anchor_observations_r2_3(fx["issuance_sequence"], fx["observations"] + [dv["observation"]], ctx["n03_r21"])
        else:
            res = validate_anchor_observations_r2_3(fx["issuance_sequence"], fx["observations"], ctx["n03_r21"])
        all_codes = [x["code"] for x in res["conflicts"]] + ["LEDGER_INSTANCE_MIXED" if "LEDGER_INSTANCE_MIXED" in e else "" for e in res["seq_errors"]]
        res_e = dict(res)
        res_e["codes"] = all_codes
        ok, checks = _expect_ok(c["expected"], res_e, ctx)
        cases_out.append({"case_id": c["case_id"], "primary": bool(c.get("primary")), "positive_control": bool(c.get("positive_control")),
                          "defect_variant": c.get("defect_variant"), "description_ko": c.get("description_ko", c["case_id"]), "computed_output": res,
                          "expected": c["expected"], "checks": checks, "match": bool(ok)})
    dv_cross = _fixture_defect_variant(fx, "R5-CE-10_CROSS_LEDGER")
    leg22_cross = L.validate_anchor_observations(fx["issuance_sequence"], fx["observations"] + [dv_cross["observation"]], ctx["n03_r21"])
    defect_reproduced = (leg22_cross["reobservation_allowed"] is True and leg22_cross["reclassification" if False else "reobservation_classification"] == "REOBSERVATION_OF_EXISTING_ANCHOR"
                         and cases_out[0]["computed_output"]["overall"] == "INVALID")
    recs.append({
        "id": "R5-CE-10", "finding": "C1R22-N05", "requirement_ko": cin["requirement_ko"], "evaluation_type": cin["evaluation_type"],
        "cases": cases_out, "match": all(x["match"] for x in cases_out), "normal_model_accepted": all(x["match"] for x in cases_out),
        "defect_model": {"description_ko": "R2.2 검사기는 anchor_seq만으로 발급 목록을 색인해 다른 ledger_instance_id의 관측(L2, seq 2, p2, c2)을 REOBSERVATION_OF_EXISTING_ANCHOR로 허용한다(결함 재현)",
                         "r2_2_computed_output": {"overall": leg22_cross["overall"], "reobservation_classification": leg22_cross["reobservation_classification"],
                                                  "reobservation_allowed": leg22_cross["reobservation_allowed"]},
                         "defect_model_rejected": bool(defect_reproduced)},
        "defect_model_rejected": bool(defect_reproduced),
        "computed_output": cases_out[0]["computed_output"], "expected_output": cin["cases"][0]["expected"],
        "side_effects": dict(ZERO_EXTERNAL), "external_side_effects_actual": dict(ZERO_EXTERNAL),
        "synthetic_state_transitions": dict(ZERO_SYNTH),
        "consumption_state": "NOT_APPLICABLE_ANCHOR", "reuse_state": "NOT_APPLICABLE", "auto_resume_state": "DISABLED",
    })

    return recs


def write_r5_ce_evidence(records, path=None):
    path = path or os.path.join(HERE, "evidence", "r5-ce-01-10-state-evaluation.json")
    all_ok = all(r["match"] and r["defect_model_rejected"] for r in records)
    doc = {
        "record_type": "IAAS_C1_R2_3_R5_CE_STATE_EVALUATION",
        "schema": "iaas-c1-r2-3.r5-ce-state-evaluation.1",
        "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.3",
        "case_id": "IAAS-C1-REMEDIATION-DESIGN-PILOT-025",
        "source_round": 5,
        "note_ko": "R5-CE-01~10 각각의 입력 상태·평가 규칙·계산 판정·기대 결과·일치 여부와 결함 모델(R2.2 검사기 재현) 거부 기록. 외부 실행·외부 쓰기는 0이고 합성 전이 횟수는 synthetic_state_transitions에 별도 기록한다.",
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


# ----------------------------------------------------------------- results
RESULTS = []


def add(cid, group, finding, desc, expected, actual, passed, kind="POSITIVE"):
    RESULTS.append({"id": cid, "group": group, "finding": finding, "description": desc, "expected": expected,
                    "actual": actual, "passed": bool(passed), "kind": kind})


def _load_json_out(p):
    return json.load(open(p, encoding="utf-8"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "evidence", "verification-result.json"))
    args = ap.parse_args()

    run_at = datetime.now(KST).strftime("%Y-%m-%dT%H:%M:%S+09:00")
    ctx = load_context()
    org_errors = list(ctx["errs"])

    r4_records = build_r4_ce_records(ctx)
    r4_doc = write_r4_ce_evidence(r4_records)
    r5_records = build_r5_ce_records(ctx)
    r5_doc = write_r5_ce_evidence(r5_records)
    tt_doc = build_truth_table_r2_3(ctx)
    with open(os.path.join(HERE, "evidence", "entry-state-truth-table-r2-3.json"), "w", encoding="utf-8") as f:
        json.dump(tt_doc, f, ensure_ascii=False, indent=1)
        f.write("\n")
    connected = run_connected_normal_path(ctx)
    with open(os.path.join(HERE, "evidence", "connected-path-transition-log.json"), "w", encoding="utf-8") as f:
        json.dump({"record_type": "IAAS_C1_R2_3_CONNECTED_PATH_TRANSITION_LOG", "schema": "iaas-c1-r2-3.connected-path-log.1",
                   "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.3",
                   "note_ko": "S04→S09 연결 합성 경로 10단계 전이 로그. 각 단계 input_state_sha256/output_state_sha256과 linked_from_previous, synthetic_state_transitions, external_side_effects_actual을 기록한다.",
                   "fixture_ref": "fixtures/fixture-connected-normal-path.json",
                   "summary": {"steps": len(connected["steps"]), "steps_passed": sum(1 for s in connected["steps"] if s["passed"]),
                               "all_pass": connected["all_pass"], "synthetic_state_transitions": connected["transitions"],
                               "external_side_effects_actual": connected["external"],
                               "required_state_transitions": connected.get("required_state_transitions")},
                   "steps": connected["steps"]}, f, ensure_ascii=False, indent=1)
        f.write("\n")
    applied_doc = {
        "record_type": "IAAS_C1_R2_3_APPLIED_VIEWS", "schema": "iaas-c1-r2-3.applied-views.1",
        "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.3",
        "application_order": "PILOT-022 R2 원본 -> PILOT-023 R2.1 PATCH 적용 뷰 -> PILOT-024 R2.2 PATCH-R2-2-01~03 누적 적용 뷰 -> PILOT-025 R2.3 PATCH-R2-3-01 누적 적용 뷰",
        "r2_1_views": ctx["r21_view_info"], "r2_2_cumulative_views": ctx["r22_view_info"], "r2_3_cumulative_views": {"PATCH-R2-3-01": ctx["r23_view_info"]},
    }
    with open(os.path.join(HERE, "evidence", "applied-views-r2-3.json"), "w", encoding="utf-8") as f:
        json.dump(applied_doc, f, ensure_ascii=False, indent=1)
        f.write("\n")

    def run_guard(cid, group, finding, desc, fn, expected="PASS", kind="POSITIVE"):
        try:
            actual, passed = fn()
        except Exception as e:  # noqa
            import traceback
            actual, passed = {"exception": repr(e), "trace": traceback.format_exc()[-800:]}, False
        add(cid, group, finding, desc, expected, actual, passed, kind)

    def _r5(cid):
        return [r for r in r5_records if r["id"] == cid][0]

    def _r4(cid):
        return [r for r in r4_records if r["id"] == cid][0]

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
            json.dump({"record_type": "IAAS_C1_R2_3_PRESERVATION_905_RECHECK", "captured_at_kst": run_at, **res}, f, ensure_ascii=False, indent=1)
            f.write("\n")
        return res, ok
    run_guard("A-03", "A_INPUT_INTEGRITY", "BASELINE", "보존 905엔트리/44,750,230B 재해시 0/0/0", a03)

    def a04():
        want = {"approval_issued": False, "real_execution_layer_ready": False, "pre_a": "NOT_RUN", "hk_d7": "NOT_ISSUED",
                "real_product_663": "NOT_RUN", "execution": "BLOCKED", "d03_isolated": True, "d03_mixed": False, "iaas_only": True}
        bad = []
        for name, c in ctx["C23"].items():
            b = c.get("boundary", {})
            for k, v in want.items():
                if b.get(k) != v:
                    bad.append("%s:%s" % (name, k))
        return {"contracts_checked": len(ctx["C23"]), "violations": bad}, not bad
    run_guard("A-04", "A_INPUT_INTEGRITY", "BOUNDARY", "R2.3 계약 4종 경계 플래그 유지(승인 0·PRE-A NOT_RUN·실행 BLOCKED·D-03 분리)", a04)

    def a05():
        pats = [r"ghp_[A-Za-z0-9]{20,}", r"github_pat_[A-Za-z0-9_]{20,}", r"gho_[A-Za-z0-9]{20,}", r"ghs_[A-Za-z0-9]{20,}",
                r"sk-[A-Za-z0-9]{20,}", r"AKIA[0-9A-Z]{16}", r"-----BEGIN [A-Z ]*PRIVATE KEY-----", r"xox[bp]-[A-Za-z0-9-]{10,}",
                r"\b(?:\d{1,3}\.){3}\d{1,3}\b", r"d03_mixed\"?\s*[:=]\s*true", r"D03_MIXED\"?\s*[:=]\s*true"]
        hits = []
        skip = {"verify_r2_3_integrated.py", "SHA256SUMS.txt", "sha256sums-check.txt"}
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
    run_guard("A-05", "A_INPUT_INTEGRITY", "SENSITIVE", "민감정보·비밀값·VM IP·D-03 혼합 스캔 0건(PASS_0_HITS)", a05)

    def a06():
        idx = load(os.path.join(HERE, "contracts", "c1-r2-3-contract-index.json"))
        bad = []
        n = 0
        for key in ("contracts", "patches", "fixtures", "evidence_inputs"):
            for ent in idx.get(key, []):
                n += 1
                p = os.path.join(HERE, ent["path"])
                if not os.path.isfile(p) or sha256_file(p) != ent["sha256"] or os.path.getsize(p) != ent["bytes"]:
                    bad.append(ent["path"])
        return {"index_entries": n, "mismatched": bad}, (not bad and n >= 10)
    run_guard("A-06", "A_INPUT_INTEGRITY", "INDEX", "R2.3 계약·패치·fixture·입력 색인의 sha256·bytes 일치", a06)

    def a07():
        bad = [pid for pid, v in ctx["r21_view_info"].items() if not v["view_ok"] or not v["target_sha_ok"]]
        return {"r2_1_patches_checked": len(ctx["r21_view_info"]), "mismatched": bad}, not bad
    run_guard("A-07", "A_INPUT_INTEGRITY", "PATCHES", "R2.1 PATCH-01~07 적용 뷰 재계산 일치(베이스 무변경)", a07)

    def a08():
        pin = load(os.path.join(R22, "evidence", "r2-1-baseline-pin.json"))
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
        ok = len(pin["files"]) == 31 and not bad and not extra and n == 29 and okc == 29
        return {"pin_files": len(pin["files"]), "mismatched": bad[:5], "extra_files": extra[:5],
                "r2_1_sha256sums_entries": n, "r2_1_sha256sums_ok": okc}, ok
    run_guard("A-08", "A_INPUT_INTEGRITY", "BASELINE", "R2.1 산출물 31파일 무변경(핀 대조, 추가 0) + R2.1 SHA256SUMS 29/29", a08)

    def a09():
        bad = [pid for pid, v in ctx["r22_view_info"].items() if not v["view_ok"] or not v["base_ok"]]
        v23 = ctx["r23_view_info"]
        ok23 = v23["view_ok"] and v23["base_ok"]
        return {"r2_2_patches_checked": len(ctx["r22_view_info"]), "r2_2_mismatched": bad,
                "r2_3_patch": {"base_r2_2_view_sha256": v23["base_r2_2_view_sha256"], "recorded_sha256": v23["recorded_sha256"],
                               "computed_sha256": v23["computed_sha256"], "bytes": v23["computed_bytes"], "view_ok": ok23}}, (not bad and ok23)
    run_guard("A-09", "A_INPUT_INTEGRITY", "PATCHES", "R2.2 PATCH-R2-2-01~03 누적 적용 뷰 재계산 + R2.3 PATCH-R2-3-01 누적 적용 뷰(베이스=R2.2 적용 뷰) 일치", a09)

    def a10():
        sp = os.path.join(R22, "SHA256SUMS.txt")
        n = okc = 0
        for line in open(sp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            h, name = line.split(None, 1)
            name = name.lstrip("*").strip()
            n += 1
            if sha256_file(os.path.join(R22, name)) == h:
                okc += 1
        cur = []
        for dp, dn, fn in os.walk(R22):
            for x in fn:
                cur.append(os.path.relpath(os.path.join(dp, x), R22))
        # R2.2 패키지 자체 체크섬 파일(evidence/sha256sums-check.txt) 외 32파일 구조 확인
        ok = (n == 30 and okc == 30 and len(cur) == 32)
        return {"r2_2_files": len(cur), "r2_2_sha256sums_entries": n, "r2_2_sha256sums_ok": okc,
                "note": "R2.2 SHA256SUMS.txt 30항목(자기·evidence/sha256sums-check.txt 제외) + 두 파일 = 32파일"}, ok
    run_guard("A-10", "A_INPUT_INTEGRITY", "BASELINE", "R2.2 산출물 32파일 무변경(SHA256SUMS 30/30 OK, 자기·sha256sums-check 제외 구조 유지)", a10)

    # ============================================ GROUP B (N01)
    n01 = ctx["n01"]

    def b01():
        v = []
        sch = n01["state_input_schema"]
        for k in ("evaluation_point", "current_run", "context", "common_repo", "recovery_status", "hsa_record", "hsa_registry", "anchors", "effects"):
            if k not in sch["required_top_level_keys"]:
                v.append("top_key:" + k)
        ec = sch["effects_contract"]["required_effect_keys"]
        if ec.get("S04_ENTRY") != P1_EFFECT_KEYS or ec.get("S08_ENTRY") != P2_EFFECT_KEYS:
            v.append("effect_keys")
        if "NORMAL" not in sch["recovery_status_allowed_values"]:
            v.append("recovery_enum")
        fd = n01["effect_state_model"]["forbidden_defaults"]
        if len(fd) < 6 or any(x.get("allowed") is not False for x in fd):
            v.append("forbidden_defaults")
        for stname in ("PRESENT", "ABSENT_VERIFIED", "UNKNOWN"):
            if stname not in n01["effect_state_model"]["states"]:
                v.append("effect_state:" + stname)
        if "ABSENT_VERIFIED" not in n01["effect_state_model"]["effect_absent_rule_ko"]:
            v.append("effect_absent_rule")
        rules = {r["rule_id"]: r for r in n01["state_evaluation_rules"]}
        if "DER-15_R2_3" not in rules or rules["DER-15_R2_3"]["decision"] != "BLOCKED" or rules["DER-15_R2_3"]["priority"] != 5:
            v.append("DER-15_R2_3")
        if n01["evaluation_priority"][0] != "DER-15_R2_3":
            v.append("priority_first")
        for rid, r in rules.items():
            d = r["decision"]
            if rid in ("DER-08_R2_2", "DER-09_R2_3"):
                if not str(d).startswith("PROCEED"):
                    v.append(rid + ":not_proceed")
            elif not str(d).startswith("BLOCKED"):
                v.append(rid + ":not_blocked")
        cond = json.dumps(rules["DER-09_R2_3"]["condition"], ensure_ascii=False)
        if "CONSUMPTION_BINDING_CONFIRMED" not in cond:
            v.append("DER-09_R2_3_condition")
        if "DER-16_R2_3" not in rules or rules["DER-16_R2_3"]["evaluation_point"] != "S08_ENTRY":
            v.append("DER-16_R2_3")
        fs = n01["semantic_separation"]["forbidden_shortcuts"]
        if len(fs) != 5 or any(x.get("allowed") is not False for x in fs):
            v.append("forbidden_shortcuts")
        feps = n01["first_entry_proof"]["predicate_ids"]
        if feps != ["FEP-01", "FEP-02", "FEP-03", "FEP-04", "FEP-05", "FEP-06"]:
            v.append("fep_ids")
        return {"violations": v, "rule_count": len(rules), "priority_first": n01["evaluation_priority"][0]}, not v
    run_guard("B-01", "B_N01_UNKNOWN_EVIDENCE", "C1R22-N01", "N01 계약 구조: 입력 스키마·3상태 효과(PRESENT/ABSENT_VERIFIED/UNKNOWN)·금지 기본값 6종·DER-15_R2_3 최우선·DER-16_R2_3·DER-09_R2_3 소비 결합 조건·비-PROCEED 전부 BLOCKED", b01)

    def b02():
        r = _r5("R5-CE-01")
        return {"match": r["match"], "defect_model_rejected": r["defect_model_rejected"],
                "primary_case": r["cases"][0]["case_id"], "primary_output": {k: r["computed_output"][k] for k in
                                                                             ("matched_rule_id", "derived_state", "decision", "blocked", "first_entry_confirmed", "effect_state", "input_errors")},
                "defect_model": r["defect_model"]}, (r["match"] and r["defect_model_rejected"])
    run_guard("B-02", "B_N01_UNKNOWN_EVIDENCE", "C1R22-N01", "[R5-CE-01] effects 객체 미입력 -> STATE_INPUT_UNKNOWN BLOCKED(DER-15_R2_3), 효과 전부 UNKNOWN + R2.2 검사기는 같은 입력을 PROCEED로 통과(결함 재현)", b02)

    def b03():
        r = _r5("R5-CE-01")
        out = []
        ok = True
        for c in r["cases"]:
            co = c["computed_output"]
            good = (c["match"] and co["blocked"] is True and co["derived_state"] == "STATE_INPUT_UNKNOWN"
                    and co["matched_rule_id"] == "DER-15_R2_3" and co["first_entry_confirmed"] is False)
            ok = ok and good
            out.append({"case_id": c["case_id"], "blocked": co["blocked"], "rule": co["matched_rule_id"], "effect_state": co["effect_state"], "ok": good})
        return {"cases": out}, ok
    run_guard("B-03", "B_N01_UNKNOWN_EVIDENCE", "C1R22-N01", "[R5-CE-01] 하위 변형 6종(crr 누락/문자열 타입/eol 누락 P2/dispatch null/cro 미관측) 전부 STATE_INPUT_UNKNOWN BLOCKED, first_entry_confirmed=false", b03)

    def b04():
        r = _r5("R5-CE-02")
        return {"match": r["match"], "defect_model_rejected": r["defect_model_rejected"],
                "primary_output": {k: r["computed_output"][k] for k in ("matched_rule_id", "derived_state", "decision", "blocked", "input_errors")},
                "defect_model": r["defect_model"]}, (r["match"] and r["defect_model_rejected"])
    run_guard("B-04", "B_N01_UNKNOWN_EVIDENCE", "C1R22-N01", "[R5-CE-02] recovery_status 미입력 -> STATE_INPUT_UNKNOWN BLOCKED(NORMAL 기본값 금지) + R2.2 검사기는 NORMAL로 간주해 PROCEED(결함 재현)", b04)

    def b05():
        r = _r5("R5-CE-02")
        out = []
        ok = True
        for c in r["cases"]:
            co = c["computed_output"]
            good = (c["match"] and co["blocked"] is True and co["derived_state"] == "STATE_INPUT_UNKNOWN" and co["matched_rule_id"] == "DER-15_R2_3")
            ok = ok and good
            out.append({"case_id": c["case_id"], "blocked": co["blocked"], "rule": co["matched_rule_id"], "input_errors": co["input_errors"], "ok": good})
        return {"cases": out}, ok
    run_guard("B-05", "B_N01_UNKNOWN_EVIDENCE", "C1R22-N01", "[R5-CE-02] 하위 변형 7종(recovery null/미허용 값, context.bound_a1_ref 누락 P2, execution_plan_sha256 누락, 스냅샷 플래그 null, run_attempt 누락) 전부 BLOCKED", b05)

    def b06():
        # 명시적 부재(false) vs 미관측(누락) 분리: CE-01은 명시적 false로 PROCEED, 같은 입력에서 crr만 지우면 BLOCKED
        c1 = copy.deepcopy(ctx["r4_inputs"]["R4-CE-01"]["input_state"])
        r_ok = evaluate_entry_state_r2_3(c1, n01)
        c2 = copy.deepcopy(c1); del c2["effects"]["crr_present"]
        r_bad = evaluate_entry_state_r2_3(c2, n01)
        ok = (r_ok["decision"] == "PROCEED_FIRST_CONSUMPTION" and all(v == "ABSENT_VERIFIED" for v in r_ok["effect_state"].values())
              and r_bad["blocked"] is True and r_bad["effect_state"]["crr_present"] == "UNKNOWN" and r_bad["derived_state"] == "STATE_INPUT_UNKNOWN")
        return {"explicit_absent": {"decision": r_ok["decision"], "effect_state": r_ok["effect_state"]},
                "unobserved_crr": {"decision": r_bad["decision"], "derived_state": r_bad["derived_state"], "effect_state_crr": r_bad["effect_state"]["crr_present"]}}, ok
    run_guard("B-06", "B_N01_UNKNOWN_EVIDENCE", "C1R22-N01", "명시적 부재(false -> ABSENT_VERIFIED)와 미관측(누락 -> UNKNOWN) 분리: CE-01 PROCEED 유지, crr_present만 누락해도 BLOCKED", b06)

    def b07():
        # 최초성 기술 증명 조건이 모두 성립하는 정정 CE-02 양성에서 eol_present만 누락해도 DER-15가 DER-09_R2_3을 선점하고 first_entry_confirmed=false
        pos = copy.deepcopy(ctx["r4_inputs"]["R4-CE-02_R2_3_POSITIVE"]["input_state"])
        r0 = evaluate_entry_state_r2_3(pos, n01)
        bad = copy.deepcopy(pos); del bad["effects"]["eol_present"]
        r1 = evaluate_entry_state_r2_3(bad, n01)
        leg = ctx["legacy22"].evaluate_entry_state(bad, ctx["n01_r22"])
        ok = (r0["decision"] == "PROCEED_FIRST_PHASE2" and r1["matched_rule_id"] == "DER-15_R2_3" and r1["blocked"] is True
              and r1["first_entry_confirmed"] is False and str(leg["decision"]).startswith("PROCEED"))
        return {"normal": {"decision": r0["decision"], "first_entry_confirmed": r0["first_entry_confirmed"]},
                "eol_missing": {"rule": r1["matched_rule_id"], "derived_state": r1["derived_state"], "first_entry_confirmed": r1["first_entry_confirmed"], "rules_first_two": r1["rules_considered"][:2]},
                "r2_2_on_eol_missing": {"decision": leg["decision"], "blocked": leg["blocked"]}}, ok
    run_guard("B-07", "B_N01_UNKNOWN_EVIDENCE", "C1R22-N01", "미관측 시 최초성 확정 차단: 정상 CE-02 양성에서 eol_present만 누락 -> DER-15_R2_3이 최우선 적용(BLOCKED, first_entry_confirmed=false), R2.2는 PROCEED(결함)", b07)

    def b08():
        r1 = _r5("R5-CE-01"); r2 = _r5("R5-CE-02")
        bad = []
        for r in (r1, r2):
            for c in r["cases"]:
                co = c["computed_output"]
                if co["rules_considered"][0] != "DER-15_R2_3":
                    bad.append(c["case_id"] + ":rule_order")
                if set(co["fep_results"].keys()) != {"FEP-01", "FEP-02", "FEP-03", "FEP-04", "FEP-05", "FEP-06"}:
                    bad.append(c["case_id"] + ":fep")
        return {"cases_checked": len(r1["cases"]) + len(r2["cases"]), "bad": bad}, not bad
    run_guard("B-08", "B_N01_UNKNOWN_EVIDENCE", "C1R22-N01", "기존 FEP·DER 결합 보존: R5-CE-01·02 전 케이스에서 규칙 평가 순서 첫 항목이 DER-15_R2_3이고 FEP-01~06 결과가 함께 기록된다", b08)

    # ============================================ GROUP C (N02)
    def c01():
        r = _r5("R5-CE-03")
        co = r["computed_output"]
        return {"match": r["match"], "defect_model_rejected": r["defect_model_rejected"],
                "computed": {k: co[k] for k in ("matched_rule_id", "derived_state", "decision", "blocked", "eol_creation_allowed", "first_entry_confirmed", "consumption_binding_confirmed", "DISPATCH_ELIGIBLE", "consumption_state")},
                "dispatch_false_atoms": co.get("dispatch_false_atoms"), "dispatch_missing_atoms": co.get("dispatch_missing_atoms"),
                "r2_2_defect": r["defect_model"]["r2_2_computed_output"]}, (r["match"] and r["defect_model_rejected"])
    run_guard("C-01", "C_N02_CONNECTED_PATH", "C1R22-N02", "[R5-CE-03] A1 존재·CRO·소비 레코드 부재 -> DER-16_R2_3 BLOCKED(eol_creation_allowed=false), DISPATCH_ELIGIBLE=false + R2.2는 최초 EOL 허용(결함 재현)", c01)

    def c02():
        r = _r5("R5-CE-05")
        return {"match": r["match"], "defect_model_rejected": r["defect_model_rejected"],
                "steps_passed": r["computed_output"]["steps_passed"], "transitions": r["computed_output"]["synthetic_state_transitions"],
                "external": r["computed_output"]["external_side_effects_actual"]}, (r["match"] and r["defect_model_rejected"])
    run_guard("C-02", "C_N02_CONNECTED_PATH", "C1R22-N02", "[R5-CE-05] 일관된 S04→S09 정상 합성 상태 연결 -> 합성 CRR·소비·A1·EOL·dispatch 각 1회, 실제 외부 부작용 0 + 결함 모델(소비 확정 생략) 경로 단절 검출", c02)

    def c03():
        steps = connected["steps"]
        bad = []
        for i, s in enumerate(steps):
            if not s["passed"]:
                bad.append(s["step_id"] + ":not_passed")
            if not s["linked_from_previous"]:
                bad.append(s["step_id"] + ":not_linked")
            if i > 0 and s["input_state_sha256"] is not None:
                prev = steps[i - 1]["output_state_sha256"]
                if prev is not None and s["input_state_sha256"] != prev:
                    bad.append(s["step_id"] + ":sha_mismatch")
        return {"steps": len(steps), "bad": bad, "linked_flags": [s["linked_from_previous"] for s in steps]}, (len(steps) == 10 and not bad)
    run_guard("C-03", "C_N02_CONNECTED_PATH", "C1R22-N02", "연결 경로 10단계 전부 통과·linked_from_previous=true, 상태 전이 단계의 input_state_sha256이 직전 단계 output_state_sha256과 일치", c03)

    def c04():
        t = connected["transitions"]
        e = connected["external"]
        req = connected.get("required_state_transitions", {})
        ok = (t == {"crr_created": 1, "approval_consumed": 1, "a1_fixed": 1, "eol_created": 1, "candidate1_dispatched": 1}
              and all(v == 0 for v in e.values()) and all(req.get(k) is True for k in ("ENTRY_GATE_PASSED", "CONSUMPTION_ELIGIBLE", "CONSUMPTION_CONFIRMED", "DISPATCH_ELIGIBLE", "EOL_CREATED", "FIRST_DISPATCH_REACHED")))
        return {"synthetic_state_transitions": t, "external_side_effects_actual": e, "required_state_transitions": req}, ok
    run_guard("C-04", "C_N02_CONNECTED_PATH", "C1R22-N02", "합성 전이 횟수(crr·소비·a1·eol·dispatch 각 1회)와 실제 외부 부작용(전부 0) 분리 기록, ENTRY_GATE→...→FIRST_DISPATCH 6상태 각각 별도 판정", c04)

    def c05():
        r = connected.get("post_dispatch_reentry", {})
        ok = (r.get("derived_state") == "EFFECT_CONFIRMED_NOT_FIRST_ENTRY" and r.get("decision") == "BLOCKED_NO_REENTRY" and r.get("matched_rule_id") == "DER-12_R2_2")
        cp10 = connected["steps"][-1]
        ok = ok and cp10["step_id"] == "CP-10" and cp10["passed"] is True
        return {"post_dispatch_reentry": r, "cp10_passed": cp10["passed"]}, ok
    run_guard("C-05", "C_N02_CONNECTED_PATH", "C1R22-N02", "경로 완주 직후(dispatch 기록 존재) 재평가 -> DER-12_R2_2 BLOCKED_NO_REENTRY (자동 재개 0)", c05)

    def c06():
        r = _r5("R5-CE-06")
        a = r["cases"][0]["computed_output"]
        ok = (r["match"] and a["rule"] == "DER-04_R2_2" and a["consumption_state"] == "CONSUMED_CONFIRMED" and a["consumption_preserved"] is True
              and a["synthetic_state_transitions"] == {"crr_created": 1, "approval_consumed": 1, "a1_fixed": 1, "eol_created": 0, "candidate1_dispatched": 0}
              and a["auto_reconsume"] == 0 and a["auto_resume"] == 0)
        return {"match": r["match"], "variant_A": a, "defect_model": r["defect_model"]}, ok
    run_guard("C-06", "C_N02_CONNECTED_PATH", "C1R22-N02", "[R5-CE-06.A] 소비 확정·A1 고정 후 S08 실행 신원 불일치(DER-04_R2_2) -> consumption_state=CONSUMED_CONFIRMED 보존(미소비로 변경 금지), eol·dispatch 0, 자동 재소비·재개 0", c06)

    def c07():
        r = _r5("R5-CE-06")
        b = r["cases"][1]["computed_output"]
        ok = (r["cases"][1]["match"] and b["DISPATCH_ELIGIBLE"] is False and b["false_atoms"] == ["CURRENT_EXECUTION_ENVIRONMENT_REVALIDATED"]
              and b["consumption_state"] == "CONSUMED_CONFIRMED" and b["consumption_preserved"] is True
              and b["synthetic_state_transitions"]["eol_created"] == 0 and b["synthetic_state_transitions"]["candidate1_dispatched"] == 0)
        return {"variant_B": b}, ok
    run_guard("C-07", "C_N02_CONNECTED_PATH", "C1R22-N02", "[R5-CE-06.B] S08 entry 통과 후 환경 재검증 실패 -> DISPATCH_ELIGIBLE=false(Phase-2 차단), 소비 보존, eol·dispatch 0", c07)

    def c08():
        r = _r5("R5-CE-06")
        c = r["cases"][2]["computed_output"]
        ok = (r["cases"][2]["match"] and c["rule"] == "DER-03_R2_2" and c["consumption_state"] == "CONSUMED_CONFIRMED_BY_ANCHOR"
              and r["defect_model"]["r2_2_consumption_state_on_ce07"] == "NOT_CONSUMED_BLOCKED")
        return {"variant_C": c, "r2_2_consumption_state_on_ce07": r["defect_model"]["r2_2_consumption_state_on_ce07"]}, ok
    run_guard("C-08", "C_N02_CONNECTED_PATH", "C1R22-N02", "[R5-CE-06.C] EOL 소실 의심(R4-CE-07) -> DER-03_R2_2 BLOCKED, consumption_state=CONSUMED_CONFIRMED_BY_ANCHOR(소비 보존) + R2.2의 NOT_CONSUMED_BLOCKED 오출력 재현", c08)

    def c09():
        bad = []
        n_s08 = 0
        # 모든 S08_ENTRY 평가 결과에서 Phase-2 소비 상태가 NOT_CONSUMED* 이면 실패
        for r in r5_records:
            for c in r.get("cases", []):
                co = c.get("computed_output")
                if isinstance(co, dict) and co.get("evaluation_point") == "S08_ENTRY":
                    n_s08 += 1
                    if str(co.get("consumption_state", "")).startswith("NOT_CONSUMED"):
                        bad.append(r["id"] + ":" + c["case_id"])
        for row in tt_doc["rows"]:
            if row["evaluation_point"] == "S08_ENTRY" and row["ok"]:
                pass
        for rr in r4_records:
            co = rr.get("computed_output")
            if isinstance(co, dict) and co.get("evaluation_point") == "S08_ENTRY" and str(co.get("consumption_state", "")).startswith("NOT_CONSUMED"):
                bad.append(rr["id"])
            if isinstance(co, dict) and co.get("evaluation_point") == "S08_ENTRY" and co.get("approval_must_not_become_unconsumed") is not True:
                bad.append(rr["id"] + ":flag")
        # 대표 S08 결과의 소비 상태 분류 검증
        pos = evaluate_entry_state_r2_3(ctx["r4_inputs"]["R4-CE-02_R2_3_POSITIVE"]["input_state"], n01)
        unk = copy.deepcopy(ctx["r4_inputs"]["R4-CE-02_R2_3_POSITIVE"]["input_state"]); del unk["effects"]["cro_present"]
        ru = evaluate_entry_state_r2_3(unk, n01)
        ok = (not bad and n_s08 >= 5 and pos["consumption_state"] == "CONSUMED_CONFIRMED" and ru["consumption_state"] == "UNKNOWN")
        return {"s08_results_checked": n_s08, "bad": bad,
                "normal_p2_state": pos["consumption_state"], "unknown_cro_state": ru["consumption_state"]}, ok
    run_guard("C-09", "C_N02_CONNECTED_PATH", "C1R22-N02", "Phase-2 소비 상태 불변식: 모든 S08 평가에서 consumption_state가 NOT_CONSUMED*가 아님(정상=CONSUMED_CONFIRMED, records 부재+A1=BY_ANCHOR, 미관측=UNKNOWN), approval_must_not_become_unconsumed=true", c09)

    def c10():
        fx = ctx["fixtures"]["fixture-connected-normal-path.json"]
        dres = evaluate_entry_state_r2_3(ctx["r4_inputs"]["R4-CE-02_R2_2_LEGACY_NEGATIVE_CONTROL"]["input_state"], n01)
        ok = (dres["blocked"] is True and dres["matched_rule_id"] == "DER-16_R2_3" and dres["eol_creation_allowed"] is False
              and "CONSUMPTION_CONFIRMED_R2_3" in ctx["elig_view_r23"]["DISPATCH_ELIGIBLE"]["all_of"]
              and len(ctx["elig_view_r23"]["DISPATCH_ELIGIBLE"]["all_of"]) == 17)
        return {"legacy_ce02_r2_3": {"rule": dres["matched_rule_id"], "blocked": dres["blocked"], "eol_creation_allowed": dres["eol_creation_allowed"]},
                "dispatch_atoms_total": len(ctx["elig_view_r23"]["DISPATCH_ELIGIBLE"]["all_of"]),
                "has_consumption_confirmed_atom": "CONSUMPTION_CONFIRMED_R2_3" in ctx["elig_view_r23"]["DISPATCH_ELIGIBLE"]["all_of"]}, ok
    run_guard("C-10", "C_N02_CONNECTED_PATH", "C1R22-N02", "R2.3 적용 eligibility 뷰 DISPATCH_ELIGIBLE.all_of 17원소(CONSUMPTION_CONFIRMED_R2_3 추가) + R4-CE-02 R2.2 입력은 DER-16_R2_3 차단", c10)

    # ============================================ GROUP D (N03)
    n03c = ctx["n03"]
    n02_22 = ctx["n02_r22"]

    def d01():
        fx = ctx["fixtures"]["fixture-pre-final-acceptance-r2-3.json"]
        ev = _anchor_fixture_eval_r23(fx, None, None, n02_22, n03c)
        ok = (ev["seq_check"] == "VALID" and ev["payload_check"] == "VALID" and ev["overall"] == "VALID" and ev["gate"] == "PASS"
              and ev["seq_detail"]["existing_count"] == 4 and ev["seq_detail"]["next_seq"] == 4 and ev["seq_detail"]["anchor_seq"] == 4)
        return {"seq_check": ev["seq_check"], "payload_check": ev["payload_check"], "overall": ev["overall"], "gate": ev["gate"], "seq_detail": ev["seq_detail"]}, ok
    run_guard("D-01", "D_N03_PREFINAL_RECEIPTS", "C1R22-N03", "정정 PRE_FINAL 양성 fixture: existing 4·next_seq 4·anchor_seq 4, seq_check·payload_check·overall 모두 VALID, gate PASS(세 값 전부 확인)", d01)

    def d02():
        r = _r5("R5-CE-07")
        co = r["computed_output"]
        ok = (r["match"] and r["defect_model_rejected"] and co["seq_check"] == "INVALID" and co["overall"] == "INVALID" and co["gate"] == "FAIL"
              and r["defect_model"]["r2_2_c06_condition_satisfied"] is True)
        return {"match": r["match"], "defect_model_rejected": r["defect_model_rejected"], "computed": co,
                "defect_model": r["defect_model"]}, ok
    run_guard("D-02", "D_N03_PREFINAL_RECEIPTS", "C1R22-N03", "[R5-CE-07] R2.2 게시 PRE_FINAL fixture(기존 3개·next_seq 4·anchor_seq 4) -> seq INVALID·overall INVALID·gate FAIL + R2.2 C-06은 payload만 보고 PASS했음 재현", d02)

    def d03():
        r = _r5("R5-CE-08")
        co = r["computed_output"]
        ok = (r["match"] and r["defect_model_rejected"] and co["payload_check"] == "INVALID" and "PRE_FINAL_PLAN_STATE_NOT_ALLOWED" in co["codes"]
              and r["defect_model"]["r2_2_payload_check"] == "VALID")
        return {"match": r["match"], "defect_model_rejected": r["defect_model_rejected"], "computed_codes": co["codes"],
                "r2_2_payload_check": r["defect_model"]["r2_2_payload_check"]}, ok
    run_guard("D-03", "D_N03_PREFINAL_RECEIPTS", "C1R22-N03", "[R5-CE-08] PRE_FINAL plan_state=RESULT_CAPTURED(비허용) -> PRE_FINAL_PLAN_STATE_NOT_ALLOWED, payload INVALID + R2.2는 VALID(결함 재현)", d03)

    def d04():
        fx = ctx["fixtures"]["fixture-pre-final-acceptance-r2-3.json"]
        out = []
        ok = True
        for v in fx["positive_variants"]:
            ev = _anchor_fixture_eval_r23(fx, v["anchor_payload"], None, n02_22, n03c)
            good = ev["seq_check"] == "VALID" and ev["payload_check"] == "VALID" and ev["overall"] == "VALID" and ev["gate"] == "PASS"
            ok = ok and good
            out.append({"variant_id": v["variant_id"], "seq": ev["seq_check"], "payload": ev["payload_check"], "overall": ev["overall"], "ok": good})
        return {"positive_variants": out}, ok
    run_guard("D-04", "D_N03_PREFINAL_RECEIPTS", "C1R22-N03", "허용 plan_state 4종(COMPLETED·VERIFIED·BLOCKED·EXECUTION_UNCERTAIN) 및 STOP_ON_FIRST_FAILURE 종결 범위 1~2 양성 변형 전부 VALID", d04)

    def d05():
        r = _r5("R5-CE-09")
        out = []
        ok = True
        for c in r["cases"]:
            co = c["computed_output"]
            good = c["match"] and co["overall"] == ("VALID" if c.get("positive_control") else "INVALID") and co["gate"] == ("PASS" if c.get("positive_control") else "FAIL")
            ok = ok and good
            out.append({"case_id": c["case_id"], "payload": co["payload_check"], "overall": co["overall"], "codes": [x for x in co["codes"] if x.startswith("PRE_FINAL")], "ok": good})
        return {"cases": out, "defect_model_rejected": r["defect_model_rejected"]}, (ok and r["defect_model_rejected"])
    run_guard("D-05", "D_N03_PREFINAL_RECEIPTS", "C1R22-N03", "[R5-CE-09] 종결 후보 4개 중 영수증 누락·중복·다른 후보·범위 외 거부 + STOP_ON_FIRST_FAILURE 양성 통과 + R2.2는 누락을 VALID로 통과했음 재현", d05)

    def d06():
        fx = ctx["fixtures"]["fixture-pre-final-acceptance-r2-3.json"]
        out = []
        ok = True
        for d in fx["defect_variants"]:
            if not d["variant_id"].startswith(("PRE_FINAL_SCOPE", "RECEIPT_FIELD")):
                continue
            ev = _anchor_fixture_eval_r23(fx, d["anchor_payload"], None, n02_22, n03c)
            good = ev["payload_check"] == "INVALID" and d["expected"]["code"] in ev["codes"] and ev["overall"] == "INVALID"
            ok = ok and good
            out.append({"variant_id": d["variant_id"], "codes": ev["codes"], "ok": good})
        return {"variants": out}, ok
    run_guard("D-06", "D_N03_PREFINAL_RECEIPTS", "C1R22-N03", "영수증 필드 누락(PRE_FINAL_RECEIPT_FIELD_MISSING)과 종결 범위 불일치(PRE_FINAL_SCOPE_INCONSISTENT) 변형 거부", d06)

    def d07():
        fx = ctx["fixtures"]["fixture-pre-final-acceptance-r2-3.json"]
        ex = fx["anchor_chain_state"]["existing_anchor_kinds"]
        ok = (len(ex) == 4 and all("/" not in x for x in ex) and len(set(ex)) == 4
              and fx["anchor_chain_state"]["next_seq"] == 4 and fx["anchor_payload"]["anchor_seq"] == 4
              and fx["anchor_payload"]["execution_state_snapshot"]["plan_state"] == "COMPLETED"
              and len(fx["anchor_payload"]["latest_candidate_receipts"]) == 4
              and fx["anchor_payload"]["completed_candidates"] == 4
              and fx["anchor_payload"]["execution_state_snapshot"]["candidates_verified"] == 4)
        return {"existing_anchor_kinds": ex, "next_seq": fx["anchor_chain_state"]["next_seq"], "anchor_seq": fx["anchor_payload"]["anchor_seq"],
                "plan_state": fx["anchor_payload"]["execution_state_snapshot"]["plan_state"]}, ok
    run_guard("D-07", "D_N03_PREFINAL_RECEIPTS", "C1R22-N03", "정정 fixture 기존 앵커 4개 개별 열거(두 의미 합친 문자열 없음)·next_seq=4·anchor_seq=4·plan_state=COMPLETED·영수증/후보 4 일치", d07)

    def d08():
        v = []
        if n03c["pre_final_acceptance_r2_3"]["allowed_plan_states"] != ["COMPLETED", "VERIFIED", "BLOCKED", "EXECUTION_UNCERTAIN"]:
            v.append("allowed_plan_states")
        for c in ("PRE_FINAL_PLAN_STATE_NOT_ALLOWED", "PRE_FINAL_RECEIPTS_INCOMPLETE", "PRE_FINAL_RECEIPT_DUPLICATE",
                  "PRE_FINAL_RECEIPT_OUT_OF_SCOPE", "PRE_FINAL_RECEIPT_CANDIDATE_MISMATCH", "PRE_FINAL_SCOPE_INCONSISTENT"):
            if c not in n03c["pre_final_acceptance_r2_3"]["rejection_codes"]:
                v.append("code:" + c)
        if "seq_check" not in n03c["validation_gate_rule_ko"] or "payload_check" not in n03c["validation_gate_rule_ko"] or "overall" not in n03c["validation_gate_rule_ko"]:
            v.append("gate_rule")
        if n03c["sequence_admissibility_r2_3"].get("merged_multi_meaning_string_allowed") is not False:
            v.append("merged_string_rule")
        if "STOP_ON_FIRST_FAILURE" not in json.dumps(n03c["pre_final_acceptance_r2_3"]["scope_comparison_rule_ko"], ensure_ascii=False):
            v.append("stop_on_first_failure")
        # R2.2 게시 fixture 원문은 그대로 음성 대조로 존재
        leg = ctx["fixtures"]["fixture-pre-final-acceptance.json"]
        if len(leg["anchor_chain_state"]["existing_anchor_kinds"]) != 3 or leg["anchor_payload"]["execution_state_snapshot"]["plan_state"] != "RESULT_CAPTURED":
            v.append("legacy_fixture_changed")
        return {"violations": v}, not v
    run_guard("D-08", "D_N03_PREFINAL_RECEIPTS", "C1R22-N03", "N03 계약: 허용 plan_state 4종·거부 코드 6종·seq∧payload→overall gate 규칙·개별 열거 규칙·STOP_ON_FIRST_FAILURE 범위 비교 + R2.2 게시 fixture 원문 보존(음성 대조)", d08)

    def d09():
        leg = ctx["fixtures"]["fixture-pre-final-acceptance.json"]
        cur = ctx["fixtures"]["fixture-pre-final-acceptance-r2-3.json"]
        diff = []
        if len(leg["anchor_chain_state"]["existing_anchor_kinds"]) != len(cur["anchor_chain_state"]["existing_anchor_kinds"]):
            diff.append("existing_anchor_kinds_count:%d->%d" % (len(leg["anchor_chain_state"]["existing_anchor_kinds"]), len(cur["anchor_chain_state"]["existing_anchor_kinds"])))
        if leg["anchor_payload"]["execution_state_snapshot"]["plan_state"] != cur["anchor_payload"]["execution_state_snapshot"]["plan_state"]:
            diff.append("plan_state:%s->%s" % (leg["anchor_payload"]["execution_state_snapshot"]["plan_state"], cur["anchor_payload"]["execution_state_snapshot"]["plan_state"]))
        if len(leg["anchor_payload"]["latest_candidate_receipts"]) != len(cur["anchor_payload"]["latest_candidate_receipts"]):
            diff.append("receipts:%d->%d" % (len(leg["anchor_payload"]["latest_candidate_receipts"]), len(cur["anchor_payload"]["latest_candidate_receipts"])))
        diff.append("snapshot_keys_added:%s" % ",".join(k for k in cur["anchor_payload"]["execution_state_snapshot"] if k not in leg["anchor_payload"]["execution_state_snapshot"]))
        merged = [x for x in leg["anchor_chain_state"]["existing_anchor_kinds"] if "/" in x]
        if merged:
            diff.append("legacy_merged_string_replaced:%s" % merged[0])
        if leg["anchor_payload"].get("previous_receipt_sha256") != cur["anchor_payload"].get("previous_receipt_sha256"):
            diff.append("previous_receipt_sha256:%s->%s" % (leg["anchor_payload"].get("previous_receipt_sha256"), cur["anchor_payload"].get("previous_receipt_sha256")))
        ok = len(diff) >= 4 and any(x.startswith("existing_anchor_kinds_count:3->4") for x in diff)
        return {"diff": diff}, ok
    run_guard("D-09", "D_N03_PREFINAL_RECEIPTS", "C1R22-N03", "PRE_FINAL fixture 수정 전(R2.2)·후(R2.3) 차이 요약: 기존 앵커 3->4, plan_state RESULT_CAPTURED->COMPLETED, snapshot 키 추가, 영수증 확인", d09)

    # ============================================ GROUP E (N04)
    def e01():
        r = _r5("R5-CE-04")
        a = r["cases"][0]["computed_output"]
        ok = (r["match"] and r["defect_model_rejected"] and a["effective_permission_evidence_produced"] is True
              and a["POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED"] is False and a["CONSUMPTION_ELIGIBLE"] is False
              and "S04_G1_VERIFICATION_FAILED" in a["reason_codes"] and a["es04_states"]["ES04-03"] == "PRESENT_VERIFICATION_FAILED"
              and all(a["es04_states"][k] == "VERIFIED_PASS" for k in a["es04_states"] if k != "ES04-03"))
        return {"match": r["match"], "defect_model_rejected": r["defect_model_rejected"],
                "produced": a["effective_permission_evidence_produced"], "verified": a["POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED"],
                "eligible": a["CONSUMPTION_ELIGIBLE"], "reasons": a["reason_codes"], "es04_states": a["es04_states"],
                "r2_2_on_boolean_semantics": r["defect_model"]["r2_2_on_identical_boolean_semantics"]}, ok
    run_guard("E-01", "E_N04_ES04_MODEL", "C1R22-N04", "[R5-CE-04] ES04 전부 존재, ES04-03 verdict=FAIL -> produced=true·verified=false·CONSUMPTION_ELIGIBLE=false(S04_G1_VERIFICATION_FAILED) + R2.2는 eligible=true(결함 재현)", e01)

    def e02():
        r = _r5("R5-CE-04")
        out = []
        ok = True
        for cid, reason in (("R5-CE-04.B", "S04_G1_VERIFICATION_UNKNOWN"), ("R5-CE-04.C", "S04_G1_VERIFICATION_FAILED"),
                            ("R5-CE-04.D", "S04_G1_VERIFICATION_FAILED"), ("R5-CE-04.E", "S04_G1_VERIFICATION_FAILED")):
            c = [x for x in r["cases"] if x["case_id"] == cid][0]
            co = c["computed_output"]
            good = c["match"] and co["POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED"] is False and co["CONSUMPTION_ELIGIBLE"] is False and reason in co["reason_codes"]
            ok = ok and good
            out.append({"case_id": cid, "verified": co["POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED"], "reasons": co["reason_codes"], "ok": good})
        return {"cases": out}, ok
    run_guard("E-02", "E_N04_ES04_MODEL", "C1R22-N04", "ES04-02 verdict=UNKNOWN / ES04-04 fresh=false / ES04-05 binding_matches=false / ES04-01 readable=false 각각 verified=false·소비 불허", e02)

    def e03():
        r = _r5("R5-CE-04")
        c = [x for x in r["cases"] if x["case_id"] == "R5-CE-04.F_POSITIVE"][0]
        co = c["computed_output"]
        ok = c["match"] and co["effective_permission_evidence_produced"] is True and co["POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED"] is True and co["CONSUMPTION_ELIGIBLE"] is True
        return {"computed": {k: co[k] for k in ("effective_permission_evidence_produced", "POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED", "CONSUMPTION_ELIGIBLE", "reason_codes")}}, ok
    run_guard("E-03", "E_N04_ES04_MODEL", "C1R22-N04", "양성 대조: ES04-01~05 전부 present·readable·binding_matches·verdict=PASS·fresh -> verified=true·CONSUMPTION_ELIGIBLE=true", e03)

    def e04():
        r = _r5("R5-CE-04")
        c = [x for x in r["cases"] if x["case_id"] == "R5-CE-04.G_LEGACY_PRESENCE_ONLY"][0]
        co = c["computed_output"]
        ok = (c["match"] and co["effective_permission_evidence_produced"] is True and co["POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED"] is False
              and co["CONSUMPTION_ELIGIBLE"] is False and "S04_G1_VERIFICATION_UNKNOWN" in co["reason_codes"]
              and r["defect_model"]["r2_2_on_presence_only"]["CONSUMPTION_ELIGIBLE"] is True)
        return {"legacy_presence_only": {"produced": co["effective_permission_evidence_produced"], "verified": co["POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED"],
                                         "eligible": co["CONSUMPTION_ELIGIBLE"], "reasons": co["reason_codes"]},
                "r2_2_on_presence_only": r["defect_model"]["r2_2_on_presence_only"]}, ok
    run_guard("E-04", "E_N04_ES04_MODEL", "C1R22-N04", "R2.2 형식 존재-only 불리언 전부 true 양성은 음성 대조로 이동: CONSUMPTION_ELIGIBLE=false(S04_G1_VERIFICATION_UNKNOWN) + R2.2는 true(결함 재현)", e04)

    def e05():
        v = []
        c4 = ctx["n04"]
        keys = c4["es04_evidence_state_schema"]["required_keys"]
        for k in ("present", "readable", "binding_matches", "verdict", "fresh"):
            if k not in keys:
                v.append("required_key:" + k)
        if "present=true" not in json.dumps(c4["effective_permission_rules"]["no_presence_equals_verified_ko"], ensure_ascii=False) and "존재" not in c4["effective_permission_rules"]["no_presence_equals_verified_ko"]:
            v.append("no_presence_rule")
        # 각 속성 하나씩 불충족 -> verified false
        base = {"credential_issued": True, "first_entry_confirmed": True,
                "es04_evidence": {k: {"present": True, "readable": True, "binding_matches": True, "verdict": "PASS", "fresh": True}
                                  for k in ["ES04-01", "ES04-02", "ES04-03", "ES04-04", "ES04-05"]},
                "atoms": ctx["fixtures"]["fixture-connected-normal-path.json"]["consumption_eligible_atoms_true"]}
        muts = []
        for field, badval in (("readable", False), ("binding_matches", False), ("fresh", False), ("verdict", "FAIL"), ("verdict", "UNKNOWN"), ("present", False)):
            st = copy.deepcopy(base); st["es04_evidence"]["ES04-02"][field] = badval
            ev = evaluate_consumption_eligibility_r2_3(st, ctx["elig_view_r23"], c4)
            good = ev["POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED"] is False and ev["CONSUMPTION_ELIGIBLE"] is False
            if not good:
                v.append("mutant:" + field + "=" + str(badval))
            muts.append({"field": field, "value": badval, "verified": ev["POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED"], "eligible": ev["CONSUMPTION_ELIGIBLE"], "state": ev["es04_states"]["ES04-02"]})
        return {"violations": v, "attribute_mutants": muts}, not v
    run_guard("E-05", "E_N04_ES04_MODEL", "C1R22-N04", "N04 계약 ES04 상태 스키마 5속성(present·readable·binding_matches·verdict·fresh) + 각 속성 단일 불충족 변형 6종 전부 verified=false·소비 불허", e05)

    def e06():
        r = _r5("R5-CE-04")
        a = r["cases"][0]["computed_output"]
        ok = (a["es04_states"]["ES04-03"] == "PRESENT_VERIFICATION_FAILED" and a["es04_present_states"]["ES04-03"] == "PRESENT"
              and a["es04_failed_ids"] == ["ES04-03"] and a["effective_permission_evidence_produced"] is True
              and a["POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED"] is False)
        return {"es04_states": a["es04_states"], "es04_failed_ids": a["es04_failed_ids"], "produced": a["effective_permission_evidence_produced"], "verified": a["POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED"]}, ok
    run_guard("E-06", "E_N04_ES04_MODEL", "C1R22-N04", "ES04 증거 존재(present_states=PRESENT)와 내용 검증 성공(es04_states=VERIFIED_PASS) 분리 출력: ES04-03은 존재하지만 검증 실패", e06)

    # ============================================ GROUP F (N05)
    def f01():
        r = _r5("R5-CE-10")
        a = r["cases"][0]["computed_output"]
        ok = (r["match"] and r["defect_model_rejected"] and a["overall"] == "INVALID" and a["reobservation_allowed"] is False
              and "CROSS_LEDGER_REOBSERVATION_REJECTED" in [c["code"] for c in a["conflicts"]]
              and r["defect_model"]["r2_2_computed_output"]["reobservation_allowed"] is True)
        return {"match": r["match"], "defect_model_rejected": r["defect_model_rejected"],
                "computed": {"overall": a["overall"], "conflicts": a["conflicts"], "reobservation_allowed": a["reobservation_allowed"]},
                "r2_2_computed_output": r["defect_model"]["r2_2_computed_output"]}, ok
    run_guard("F-01", "F_N05_LEDGER_BINDING", "C1R22-N05", "[R5-CE-10] 다른 ledger_instance_id(L2), 동일 순번·payload·commit 주장 -> CROSS_LEDGER_REOBSERVATION_REJECTED·전체 INVALID + R2.2는 재열람 허용(결함 재현)", f01)

    def f02():
        fx = ctx["fixtures"]["fixture-anchor-reobservation-r2-3.json"]
        res = validate_anchor_observations_r2_3(fx["issuance_sequence"], fx["observations"], ctx["n03_r21"])
        ok = (res["overall"] == "VALID" and res["reobservation_classification"] == "REOBSERVATION_OF_EXISTING_ANCHOR"
              and res["reobservation_allowed"] is True and res["new_issuance_count_from_observations"] == 0
              and res["identity_unit"] == ["ledger_instance_id", "anchor_seq"] and res["ledger_instance_id"] == "L1")
        return {"overall": res["overall"], "classification": res["reobservation_classification"], "reobservation_allowed": res["reobservation_allowed"],
                "identity_unit": res["identity_unit"], "new_issuance_count_from_observations": res["new_issuance_count_from_observations"]}, ok
    run_guard("F-02", "F_N05_LEDGER_BINDING", "C1R22-N05", "같은 원장(L1) 동일 payload·동일 commit 반복 관측 -> REOBSERVATION_OF_EXISTING_ANCHOR 허용, 신규 발급 0, identity_unit=(ledger_instance_id, anchor_seq)", f02)

    def f03():
        c = ctx["n03"]["reobservation_vs_issuance_r2_3"]
        v = []
        if c["identity_unit"] != ["ledger_instance_id", "anchor_seq"]:
            v.append("identity_unit")
        for code in ("LEDGER_IDENTITY_MISSING", "LEDGER_INSTANCE_MIXED", "CROSS_LEDGER_REOBSERVATION_REJECTED"):
            if code not in c["ledger_binding_codes"]:
                v.append("code:" + code)
        if "ledger_instance_id" not in c["reobservation_predicate"]:
            v.append("predicate")
        return {"violations": v, "identity_unit": c["identity_unit"]}, not v
    run_guard("F-03", "F_N05_LEDGER_BINDING", "C1R22-N05", "N05 계약: 재열람 신원 단위 (ledger_instance_id, anchor_seq), 거부 코드 3종(누락·혼합·교차 원장) 명시", f03)

    def f04():
        leg_fx = ctx["fixtures"]["fixture-anchor-reobservation.json"]   # R2.2 게시 원문 — ledger_instance_id 없음
        res = validate_anchor_observations_r2_3(leg_fx["issuance_sequence"], leg_fx["observations"], ctx["n03_r21"])
        leg22 = ctx["legacy22"].validate_anchor_observations(leg_fx["issuance_sequence"], leg_fx["observations"], ctx["n03_r21"])
        ok = (res["overall"] == "INVALID" and res["seq_check"] == "INVALID" and any(e.startswith("LEDGER_IDENTITY_MISSING") for e in res["seq_errors"])
              and all(c["code"] == "LEDGER_IDENTITY_MISSING" for c in res["conflicts"]) and leg22["overall"] == "VALID")
        return {"r2_3": {"overall": res["overall"], "seq_check": res["seq_check"], "seq_errors": res["seq_errors"][:3]},
                "r2_2": {"overall": leg22["overall"], "reobservation_allowed": leg22["reobservation_allowed"]}}, ok
    run_guard("F-04", "F_N05_LEDGER_BINDING", "C1R22-N05", "R2.2 게시 재열람 fixture(ledger_instance_id 부재)는 음성 대조로 이동: LEDGER_IDENTITY_MISSING·INVALID, R2.2는 VALID로 통과(결함 재현)", f04)

    def f05():
        fx = ctx["fixtures"]["fixture-anchor-reobservation-r2-3.json"]
        dv = {d["variant_id"]: d for d in fx["defect_variants"]}
        conf = validate_anchor_observations_r2_3(fx["issuance_sequence"], fx["observations"] + [dv["ANCHOR_CONFLICT_DIFF_PAYLOAD"]["observation"]], ctx["n03_r21"])
        reis = validate_anchor_observations_r2_3(fx["issuance_sequence"], fx["observations"] + [dv["ANCHOR_REISSUE_CONFLICT"]["observation"]], ctx["n03_r21"])
        ok = (conf["overall"] == "INVALID" and "ANCHOR_CONFLICT" in [c["code"] for c in conf["conflicts"]]
              and reis["overall"] == "INVALID" and "ANCHOR_REISSUE_CONFLICT" in [c["code"] for c in reis["conflicts"]])
        return {"diff_payload": {"overall": conf["overall"], "conflicts": conf["conflicts"]},
                "same_payload_diff_commit": {"overall": reis["overall"], "conflicts": reis["conflicts"]}}, ok
    run_guard("F-05", "F_N05_LEDGER_BINDING", "C1R22-N05", "기존 충돌 조건 보존: 같은 원장 같은 순번 다른 payload -> ANCHOR_CONFLICT, 같은 payload 다른 commit -> ANCHOR_REISSUE_CONFLICT", f05)

    def f06():
        fx = ctx["fixtures"]["fixture-anchor-reobservation-r2-3.json"]
        iss = copy.deepcopy(fx["issuance_sequence"]); iss[2]["ledger_instance_id"] = "L2"
        mixed = validate_anchor_observations_r2_3(iss, fx["observations"], ctx["n03_r21"])
        dup_iss = copy.deepcopy(fx["issuance_sequence"]) + [copy.deepcopy(fx["issuance_sequence"][2])]
        dup = validate_anchor_observations_r2_3(dup_iss, fx["observations"], ctx["n03_r21"])
        ok = (mixed["seq_check"] == "INVALID" and any(e.startswith("LEDGER_INSTANCE_MIXED") for e in mixed["seq_errors"])
              and dup["seq_check"] == "INVALID" and dup["seq_errors_has_anchor_conflict"])
        return {"mixed_issuance": {"seq_check": mixed["seq_check"], "seq_errors": mixed["seq_errors"]},
                "duplicate_row": {"seq_check": dup["seq_check"], "seq_errors": dup["seq_errors"]}}, ok
    run_guard("F-06", "F_N05_LEDGER_BINDING", "C1R22-N05", "발급 목록 전체 단일 원장 강제: 다른 ledger_instance_id 행 혼입 -> LEDGER_INSTANCE_MIXED(seq INVALID), 관측 행 삽입 -> ANCHOR_CONFLICT(seq INVALID)", f06)

    # ============================================ GROUP G (R4 re-check + truth table)
    REQ_REC_KEYS = ["id", "finding", "requirement_ko", "evaluation_type", "computed_output", "expected_output", "match",
                    "normal_model_accepted", "defect_model", "defect_model_rejected", "synthetic_state_transitions",
                    "consumption_state", "reuse_state", "auto_resume_state"]

    def g01():
        ids = [r["id"] for r in r4_records]
        bad = [r["id"] for r in r4_records if not (r["match"] and r["defect_model_rejected"])]
        ok = ids == ["R4-CE-%02d" % i for i in range(1, 13)] and not bad
        return {"ids": ids, "bad": bad, "summary": r4_doc["summary"]}, ok
    run_guard("G-01", "G_R4_RECHECK", "R4-CE", "R4-CE-01~12 R2.3 재검증: 전건 일치(정상 모델 수락)·결함 모델 거부 12/12", g01)

    def g02():
        r = _r4("R4-CE-02")
        co = r["computed_output"]
        neg = r["legacy_negative_control"]
        ok = (r["match"] and r["defect_model_rejected"] and co["matched_rule_id"] == "DER-09_R2_3" and co["eol_creation_allowed"] is True
              and co["consumption_binding_confirmed"] is True and co["consumption_state"] == "CONSUMED_CONFIRMED"
              and neg["computed_output"]["blocked"] is True and neg["computed_output"]["matched_rule_id"] == "DER-16_R2_3"
              and neg["r2_2_evaluator_on_same_input"]["blocked"] is False and neg["r2_2_evaluator_on_same_input"]["eol_creation_allowed"] is True)
        return {"positive": {"rule": co["matched_rule_id"], "decision": co["decision"], "eol_creation_allowed": co["eol_creation_allowed"], "consumption_state": co["consumption_state"]},
                "legacy_negative_control": {"rule": neg["computed_output"]["matched_rule_id"], "blocked": neg["computed_output"]["blocked"], "consumption_state": neg["computed_output"]["consumption_state"]},
                "r2_2_evaluator_on_legacy_input": neg["r2_2_evaluator_on_same_input"]}, ok
    run_guard("G-02", "G_R4_RECHECK", "R4-CE", "R4-CE-02 정정 양성(소비 확정 결합 포함) -> DER-09_R2_3 PROCEED·eol_creation_allowed=true / R2.2 게시 입력은 음성 대조로 DER-16_R2_3 BLOCKED (R2.2 검사기는 PROCEED였음 재현)", g02)

    def g03():
        r = _r4("R4-CE-05")
        co = r["computed_output"]
        ok = (r["match"] and r["defect_model_rejected"] and co["negative_scenario"]["CONSUMPTION_ELIGIBLE"] is False
              and co["positive_scenario_r2_3"]["CONSUMPTION_ELIGIBLE"] is True and co["legacy_presence_only_positive"]["CONSUMPTION_ELIGIBLE"] is False
              and co["r2_2_on_legacy_presence_only"]["CONSUMPTION_ELIGIBLE"] is True)
        return {"negative": co["negative_scenario"]["reason_codes"], "positive_r2_3": co["positive_scenario_r2_3"]["CONSUMPTION_ELIGIBLE"],
                "legacy_presence_only_r2_3": co["legacy_presence_only_positive"]["CONSUMPTION_ELIGIBLE"],
                "r2_2_on_legacy_presence_only": co["r2_2_on_legacy_presence_only"]["CONSUMPTION_ELIGIBLE"]}, ok
    run_guard("G-03", "G_R4_RECHECK", "R4-CE", "R4-CE-05: ES04 미생산 차단 유지 + ES04 상태 객체 양성(전부 PASS) 허용 + 구 존재-only 양성은 음성 대조(eligible=false), R2.2는 true였음 재현", g03)

    def g04():
        out = {}
        ok = True
        for cid, exp_rule in (("R4-CE-06", "DER-01_R2_2"), ("R4-CE-07", "DER-03_R2_2"), ("R4-CE-08", "DER-10_R2_2"), ("R4-CE-09", "DER-13_R2_2")):
            r = _r4(cid)
            co = r["computed_output"]
            rule = co.get("matched_rule_id") if isinstance(co, dict) and "matched_rule_id" in co else co["primary"]["matched_rule_id"]
            good = r["match"] and r["defect_model_rejected"] and rule == exp_rule
            ok = ok and good
            out[cid] = {"rule": rule, "consumption_state": r["consumption_state"], "ok": good}
        out["R4-CE-07"]["consumption_state"] == "CONSUMED_CONFIRMED_BY_ANCHOR"
        return out, ok and out["R4-CE-07"]["consumption_state"] == "CONSUMED_CONFIRMED_BY_ANCHOR"
    run_guard("G-04", "G_R4_RECHECK", "R4-CE", "R4-CE-06/07/08/09 차단 상태 유지(DER-01/03/10/13_R2_2), R4-CE-07 소비 상태는 CONSUMED_CONFIRMED_BY_ANCHOR", g04)

    def g05():
        out = {}
        ok = True
        for cid in ("R4-CE-10", "R4-CE-11", "R4-CE-12"):
            r = _r4(cid)
            good = r["match"] and r["defect_model_rejected"]
            ok = ok and good
            out[cid] = {"match": r["match"], "defect_rejected": r["defect_model_rejected"], "ok": good}
        return out, ok
    run_guard("G-05", "G_R4_RECHECK", "R4-CE", "R4-CE-10(S08 필수 원소·변조 4종)/11(재열람 정정 fixture)/12(S04 순서) 재검증 통과", g05)

    def g06():
        rows = tt_doc["rows"]
        ok = (tt_doc["summary"]["rows"] == len(rows) and tt_doc["summary"]["ok"] == len(rows) and len(rows) >= 29
              and all(r["ok"] for r in rows))
        by_rule = Counter(r["matched_rule_id"] for r in rows)
        ok = ok and by_rule.get("DER-15_R2_3", 0) >= 3 and by_rule.get("DER-16_R2_3", 0) >= 2 and by_rule.get("DER-09_R2_3", 0) >= 1
        return {"summary": tt_doc["summary"], "by_rule": dict(by_rule)}, ok
    run_guard("G-06", "G_R4_RECHECK", "TRUTH_TABLE", "R2.3 상태 진실표 29행(S04 14 + S08 15) 전부 계약 규칙과 일치 — DER-15_R2_3 3행·DER-16_R2_3 2행·DER-09_R2_3 1행 포함", g06)

    def g07():
        disk = _load_json_out(os.path.join(HERE, "evidence", "r4-ce-01-12-state-evaluation-r2-3.json"))
        s = disk["summary"]
        ok = (s["total"] == 12 and s["match"] == 12 and s["normal_model_accepted"] == 12 and s["defect_model_rejected"] == 12 and s["all_pass"] is True)
        return {"summary": s}, ok
    run_guard("G-07", "G_R4_RECHECK", "R4-CE", "증거 파일 evidence/r4-ce-01-12-state-evaluation-r2-3.json: 12건 match 12·정상 수락 12·결함 거부 12·all_pass=true", g07)

    def g08():
        disk = _load_json_out(os.path.join(HERE, "evidence", "r5-ce-01-10-state-evaluation.json"))
        s = disk["summary"]
        ok = (s["total"] == 10 and s["match"] == 10 and s["normal_model_accepted"] == 10 and s["defect_model_rejected"] == 10 and s["all_pass"] is True)
        return {"summary": s}, ok
    run_guard("G-08", "G_R4_RECHECK", "R5-CE", "증거 파일 evidence/r5-ce-01-10-state-evaluation.json: 10건 match 10·정상 수락 10·결함 거부 10·all_pass=true", g08)

    def g09():
        disk = _load_json_out(os.path.join(HERE, "evidence", "entry-state-truth-table-r2-3.json"))
        ok = disk["summary"]["rows"] == disk["summary"]["ok"] and disk["summary"]["ok"] == 29 and all(r["ok"] for r in disk["rows"])
        return {"summary": disk["summary"]}, ok
    run_guard("G-09", "G_R4_RECHECK", "TRUTH_TABLE", "증거 파일 evidence/entry-state-truth-table-r2-3.json: 29/29 일치", g09)

    def g10():
        bad = []
        for r in r4_records:
            for k in REQ_REC_KEYS:
                if k not in r:
                    bad.append(r["id"] + ":" + k)
        for r in r5_records:
            for k in ("id", "finding", "requirement_ko", "evaluation_type", "computed_output", "expected_output", "match",
                      "normal_model_accepted", "defect_model", "defect_model_rejected", "side_effects", "synthetic_state_transitions", "consumption_state"):
                if k not in r:
                    bad.append(r["id"] + ":" + k)
        return {"records_checked": len(r4_records) + len(r5_records), "missing": bad}, not bad
    run_guard("G-10", "G_R4_RECHECK", "R4-CE", "R4-CE 12건·R5-CE 10건 기록 필수 항목(입력·계산 출력·기대·일치·결함 모델·부작용·합성 전이·소비 상태) 완전성", g10)

    # ============================================ GROUP H (REGRESSION)
    def _run_verifier_copy(src_dir, script, out_name):
        tmp = tempfile.mkdtemp(prefix="r23-regress-")
        try:
            pkg = os.path.join(tmp, "pkg")
            shutil.copytree(src_dir, pkg)
            outp = os.path.join(tmp, out_name)
            env = dict(os.environ)
            env["PYTHONDONTWRITEBYTECODE"] = "1"
            proc = subprocess.run([sys.executable, os.path.join(pkg, script), "--out", outp],
                                  capture_output=True, text=True, timeout=600, env=env)
            res = load(outp)
            return proc.returncode, res
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def h01():
        rc, res = _run_verifier_copy(R22, "verify_r2_2_integrated.py", "r2-2-result.json")
        s = res["summary"]
        ok = (rc == 0 and s["total_checks"] == 53 and s["passed"] == 53 and s["failed"] == 0
              and s["negative_controls"] == 9 and s["negative_controls_detected"] == 9 and s["gate_result"] == "PASS")
        summary = {"total_checks": s["total_checks"], "passed": s["passed"], "failed": s["failed"],
                   "positive_controls": s["positive_controls"], "negative_controls": s["negative_controls"],
                   "negative_controls_detected": s["negative_controls_detected"], "gate_result": s["gate_result"],
                   "groups": s["groups"], "check_ids": [c["id"] for c in res["checks"]]}
        with open(os.path.join(HERE, "evidence", "r2-2-regression-run.json"), "w", encoding="utf-8") as f:
            json.dump({"record_type": "IAAS_C1_R2_3_R2_2_REGRESSION_RUN", "note_ko": "R2.2 산출물 임시 사본에서 verify_r2_2_integrated.py 재실행 결과(R2.2 원본 무수정, R2.1 원본 무수정).",
                       "summary": summary, "returncode": rc}, f, ensure_ascii=False, indent=1)
            f.write("\n")
        return {k: summary[k] for k in ("total_checks", "passed", "failed", "negative_controls", "negative_controls_detected", "gate_result")}, ok
    run_guard("H-01", "H_REGRESSION", "REGRESSION", "R2.2 검사기 재실행(임시 사본): 53/53 PASS, 음성 대조 9/9, gate PASS", h01)

    def h02():
        rc, res = _run_verifier_copy(R21, "verify_r2_1_integrated.py", "r2-1-result.json")
        s = res["summary"]
        ok = (rc == 0 and s["total_checks"] == 48 and s["passed"] == 48 and s["failed"] == 0
              and s["negative_controls"] == 9 and s["negative_controls_detected"] == 9 and s["gate_result"] == "PASS")
        summary = {"total_checks": s["total_checks"], "passed": s["passed"], "failed": s["failed"],
                   "positive_controls": s["positive_controls"], "negative_controls": s["negative_controls"],
                   "negative_controls_detected": s["negative_controls_detected"], "gate_result": s["gate_result"], "groups": s["groups"]}
        with open(os.path.join(HERE, "evidence", "r2-1-regression-run.json"), "w", encoding="utf-8") as f:
            json.dump({"record_type": "IAAS_C1_R2_3_R2_1_REGRESSION_RUN", "note_ko": "R2.1 산출물 임시 사본에서 verify_r2_1_integrated.py 재실행 결과(R2.1 원본 무수정).",
                       "summary": summary, "returncode": rc}, f, ensure_ascii=False, indent=1)
            f.write("\n")
        return {k: summary[k] for k in ("total_checks", "passed", "failed", "negative_controls", "negative_controls_detected", "gate_result")}, ok
    run_guard("H-02", "H_REGRESSION", "REGRESSION", "R2.1 검사기 재실행(임시 사본): 48/48 PASS, 음성 대조 9/9, gate PASS", h02)

    def h03():
        v = []
        elig = ctx["elig_view_r23"]
        go = ctx["C21"]["c1-r2-1-go-release-and-dispatch-contract.json"]
        pre = set(elig["PRODUCT_START_ALLOWED"]["all_of"]); grel = set(elig["GO_RELEASE_ALLOWED"]["all_of"]); grec = set(elig["GO_RECORD_ACCEPTED"]["all_of"])
        if not ("GO_INVARIANTS_VERIFIED" not in pre and "GO_INVARIANTS_VERIFIED" not in grel and "GO_INVARIANTS_VERIFIED" in grec
                and pre == set(go["gates"]["CANDIDATE_PRESTART_ALLOWED"]["all_of"])
                and grel == set(go["gates"]["GO_RELEASE_ALLOWED"]["all_of"]) and grec == set(go["gates"]["GO_RECORD_ACCEPTED"]["all_of"])):
            v.append("GO_3")
        st = {s["stage_id"]: s for s in ctx["seq_view_r22"]["stages"]}
        s09, s10 = st["S09"], st["S10"]
        s09_txt = " ".join(s09["actions"]); s10_gate = " ".join(s10["entry_gate"]); s10_act = " ".join(s10["actions"])
        if not ("후보 1 CANDIDATE_DISPATCH" in s09_txt and "후보 1 CANDIDATE_ELIGIBILITY" not in s10_act
                and "후보 1 CANDIDATE_DISPATCH" not in s10_act and "재평가·재영속하지 않는다" in s10_gate):
            v.append("S09_S10")
        av = ctx["anchor_view_r22"]
        rules = " ".join(av["anchor_chain_rules"])
        for tok in ("AC-02 (R2.1)", "AC-08 (R2.1)", "AC-09 (R2.1)"):
            if tok not in rules:
                v.append("anchor_rule:" + tok)
        cons = elig["CONSUMPTION_ELIGIBLE"]["all_of"]
        for tok in ("POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED", "COMMON_REPO_INDEPENDENT_FRESHNESS_CONFIRMED", "HK_PHASE1_START_AUTHORIZATION_MATCHES"):
            if tok not in cons:
                v.append("cons_atom:" + tok)
        sg_sha = sha256_file(os.path.join(R21, "contracts", "c1-r2-1-credential-scope-group-contract.json"))
        sg_pin = [e for e in load(os.path.join(R21, "contracts", "c1-r2-1-contract-index.json"))["contracts"] if e["path"].endswith("credential-scope-group-contract.json")][0]["sha256"]
        if sg_sha != sg_pin:
            v.append("scope_group_pin")
        return {"violations": v}, not v
    run_guard("H-03", "H_REGRESSION", "REGRESSION", "R2.1 CLOSED 불변: GO 3판정 원소·S09 후보1 단일 dispatch·앵커 규칙 AC-02/08/09·범위 그룹 계약 핀 유지", h03)

    def h04():
        v = []
        for name, c in ctx["C23"].items():
            sup = c.get("supersedes", {}).get("r2_2_contract")
            if not sup:
                v.append(name + ":no_supersedes")
                continue
            p = os.path.join(WS, sup["path"])
            if not os.path.isfile(p) or sha256_file(p) != sup["sha256"]:
                v.append(name + ":supersedes_sha")
        r22 = _load_json_out(os.path.join(HERE, "evidence", "r2-2-regression-run.json"))
        ids = r22["summary"]["check_ids"]
        need = (["A-%02d" % i for i in range(1, 11)] + ["B-%02d" % i for i in range(1, 11)] + ["C-%02d" % i for i in range(1, 11)]
                + ["D-%02d" % i for i in range(1, 12)] + ["E-%02d" % i for i in range(1, 7)] + ["F-%02d" % i for i in range(1, 7)])
        missing = [x for x in need if x not in ids]
        if missing:
            v.append("r2_2_check_ids_missing")
        return {"violations": v, "r2_2_regression_ids": len(ids), "r2_2_regression_passed": r22["summary"]["passed"]}, not v
    run_guard("H-04", "H_REGRESSION", "REGRESSION", "R2.3 계약 4종 supersedes.sha256이 실제 R2.2 계약 파일과 일치 + R2.2 회귀 53검사 ID 전건 재실행 PASS", h04)

    def h05():
        idx = load(os.path.join(R21, "contracts", "c1-r2-1-contract-index.json"))
        bad = []
        for e in idx["contracts"]:
            p = os.path.join(R21, e["path"])
            if not os.path.isfile(p) or sha256_file(p) != e["sha256"]:
                bad.append(e["path"])
        return {"r2_1_contracts_checked": len(idx["contracts"]), "mismatched": bad}, not bad
    run_guard("H-05", "H_REGRESSION", "REGRESSION", "R2.1 계약 7종 핀 유지(R2.1 계약 색인 sha256 대조)", h05)

    def h06():
        want = {"approval_issued": False, "real_execution_layer_ready": False, "pre_a": "NOT_RUN", "hk_d7": "NOT_ISSUED",
                "real_product_663": "NOT_RUN", "execution": "BLOCKED", "d03_isolated": True, "d03_mixed": False, "iaas_only": True}
        bad = []
        for name, c in ctx["C23"].items():
            for k, val in want.items():
                if c.get("boundary", {}).get(k) != val:
                    bad.append(name + ":" + k)
        return {"violations": bad}, not bad
    run_guard("H-06", "H_REGRESSION", "BOUNDARY", "경계 유지: approval_issued=false·PRE-A NOT_RUN·HK-D7 NOT_ISSUED·real_663 NOT_RUN·EXECUTION BLOCKED·D-03 분리", h06)

    # ============================================ GROUP I (matrix/docs)
    def i01():
        mx = load(os.path.join(HERE, "01-FINDINGS-CLOSURE-MATRIX.json"))
        ids_ok = {r["id"] for r in RESULTS if r["passed"]}
        all_ids = {r["id"] for r in RESULTS}
        bad = []
        for f in mx["findings"]:
            for ch in f.get("checks", []):
                if ch not in all_ids:
                    bad.append("%s:%s" % (f["id"], ch))
                elif ch not in ids_ok:
                    bad.append("%s:%s:not_passed" % (f["id"], ch))
            for p in f.get("changed_files", []):
                if not os.path.isfile(os.path.join(HERE, p)):
                    bad.append("%s:missing_file:%s" % (f["id"], p))
        ok = (len(mx["findings"]) == 5 and not bad
              and sorted(f["id"] for f in mx["findings"]) == ["C1R22-N01", "C1R22-N02", "C1R22-N03", "C1R22-N04", "C1R22-N05"])
        return {"findings": [f["id"] for f in mx["findings"]], "missing_refs": bad}, ok
    run_guard("I-01", "I_MATRIX_DOC", "MATRIX", "01-FINDINGS-CLOSURE-MATRIX.json: C1R22-N01~N05 5건·참조 검사 ID 통과·변경 파일 존재", i01)

    def i02():
        v = []
        for p in ("00-R2-3-CHANGELOG.md", "02-VALID-ARTIFACT-MAP.md", "03-R5-COUNTEREXAMPLES-R2-3.md"):
            if not os.path.isfile(os.path.join(HERE, p)):
                v.append("missing:" + p)
        cl = open(os.path.join(HERE, "00-R2-3-CHANGELOG.md"), encoding="utf-8").read()
        for tok in ["R5-CE-%02d" % i for i in range(1, 11)] + ["C1R22-N01", "C1R22-N02", "C1R22-N03", "C1R22-N04", "C1R22-N05"]:
            if tok not in cl:
                v.append("changelog_mentions:" + tok)
        r5d = open(os.path.join(HERE, "03-R5-COUNTEREXAMPLES-R2-3.md"), encoding="utf-8").read()
        for tok in ["R5-CE-%02d" % i for i in range(1, 11)]:
            if tok not in r5d:
                v.append("r5doc_mentions:" + tok)
        return {"violations": v}, not v
    run_guard("I-02", "I_MATRIX_DOC", "DOCS", "변경 정본·유효 산출물 대응표·R5 반례 문서 존재 및 R5-CE-01~10·N01~N05 기재", i02)

    def i03():
        mp = open(os.path.join(HERE, "02-VALID-ARTIFACT-MAP.md"), encoding="utf-8").read()
        v = []
        vsha = sha256_file(os.path.join(HERE, "verify_r2_3_integrated.py"))
        if vsha not in mp:
            v.append("verifier_sha")
        for name in R23_CONTRACTS:
            if sha256_file(os.path.join(HERE, "contracts", name)) not in mp:
                v.append("contract_sha:" + name)
        return {"violations": v, "verifier_sha256": vsha}, not v
    run_guard("I-03", "I_MATRIX_DOC", "DOCS", "유효 산출물 대응표(02): 유효 검사기·계약 sha256 핀과 입력·fixture 대응 명시", i03)

    # ============================================ GROUP J (NEGATIVE CONTROLS: 결함 재현·변조 검출)
    def j01():
        bad = [r["id"] for r in r5_records if not r["defect_model_rejected"]]
        return {"records": len(r5_records), "defect_model_rejected": sum(1 for r in r5_records if r["defect_model_rejected"]), "bad": bad}, (not bad and len(r5_records) == 10)
    run_guard("J-01", "J_NEGATIVE_CONTROL", "NEGATIVE", "[음성 대조] R5-CE-01~10 전건: R2.2 검사기(같은 입력)는 통과·허용으로 판정함을 실제 호출로 재현(결함 모델 거부 10/10)", j01, expected="DEFECT_REPRODUCED", kind="NEGATIVE_CONTROL")

    def j02():
        L = ctx["legacy22"]
        fx_leg = ctx["fixtures"]["fixture-pre-final-acceptance.json"]
        leg_seq = L.fixture_seq_admissible(fx_leg)
        leg_pv = L.validate_a2_payload(fx_leg["anchor_payload"], fx_leg["anchor_chain_state"], n02_22)
        ev23 = _anchor_fixture_eval_r23(fx_leg, None, None, n02_22, n03c)
        fx_r = ctx["fixtures"]["fixture-anchor-reobservation.json"]
        leg_r = L.validate_anchor_observations(fx_r["issuance_sequence"], fx_r["observations"], ctx["n03_r21"])
        r23_r = validate_anchor_observations_r2_3(fx_r["issuance_sequence"], fx_r["observations"], ctx["n03_r21"])
        ok = (leg_seq["seq_check"] == "INVALID" and leg_pv["payload_check"] == "VALID" and ev23["gate"] == "FAIL"
              and leg_r["overall"] == "VALID" and r23_r["overall"] == "INVALID")
        return {"pre_final": {"r2_2_seq": leg_seq["seq_check"], "r2_2_payload": leg_pv["payload_check"], "r2_2_c06_condition": True, "r2_3_gate": ev23["gate"]},
                "reobservation": {"r2_2_overall": leg_r["overall"], "r2_3_seq_check": r23_r["seq_check"], "r2_3_overall": r23_r["overall"]}}, ok
    run_guard("J-02", "J_NEGATIVE_CONTROL", "NEGATIVE", "[음성 대조] R2.2 게시 잘못된 양성 2종(PRE_FINAL fixture·ledger 없는 재열람 fixture): R2.2는 VALID/C-06 조건 충족, R2.3은 INVALID", j02, expected="DEFECT_REPRODUCED", kind="NEGATIVE_CONTROL")

    def j03():
        L = ctx["legacy22"]
        neg = ctx["r4_inputs"]["R4-CE-02_R2_2_LEGACY_NEGATIVE_CONTROL"]["input_state"]
        leg = L.evaluate_entry_state(neg, ctx["n01_r22"])
        r23 = evaluate_entry_state_r2_3(neg, n01)
        legp = ctx["r4_inputs"]["R4-CE-05"]["input_state_positive_legacy_presence_only"]
        ev22 = L.evaluate_consumption_eligibility(legp, ctx["elig_view_r22"], ctx["n03_r22"])
        ev23 = evaluate_consumption_eligibility_r2_3(legp, ctx["elig_view_r23"], ctx["n04"])
        ok = (leg["blocked"] is False and leg.get("eol_creation_allowed") is True and r23["blocked"] is True
              and ev22["CONSUMPTION_ELIGIBLE"] is True and ev23["CONSUMPTION_ELIGIBLE"] is False)
        return {"r4_ce_02_legacy_input": {"r2_2_blocked": leg["blocked"], "r2_2_eol_allowed": leg.get("eol_creation_allowed"), "r2_3_blocked": r23["blocked"], "r2_3_rule": r23["matched_rule_id"]},
                "r4_ce_05_presence_only": {"r2_2_eligible": ev22["CONSUMPTION_ELIGIBLE"], "r2_3_eligible": ev23["CONSUMPTION_ELIGIBLE"]}}, ok
    run_guard("J-03", "J_NEGATIVE_CONTROL", "NEGATIVE", "[음성 대조] R4-CE-02 R2.2 입력(소비 기록 부재)·R4-CE-05 존재-only 양성: R2.2 통과, R2.3 차단", j03, expected="DEFECT_REPRODUCED", kind="NEGATIVE_CONTROL")

    def j04():
        L = ctx["legacy22"]
        c1 = ctx["r4_inputs"]["R4-CE-01"]["input_state"]
        c2 = ctx["r4_inputs"]["R4-CE-02_R2_3_POSITIVE"]["input_state"]
        leg1 = L.legacy_r2_1_evaluate(c1)
        leg2 = L.legacy_r2_1_evaluate(c2)
        r21_text = json.dumps(ctx["n01_r21"], ensure_ascii=False)
        no_first_entry = ("FIRST_ENTRY" not in r21_text) and ("FEP" not in r21_text)
        ok = leg1["blocked"] is True and leg2["blocked"] is True and no_first_entry
        return {"r2_1_on_ce01": leg1, "r2_1_on_corrected_ce02": leg2, "r2_1_has_first_entry_concept": not no_first_entry}, ok
    run_guard("J-04", "J_NEGATIVE_CONTROL", "NEGATIVE", "[음성 대조] R2.1 DER-01/03 규칙은 정상 최초 S04·S08 진입을 BLOCKED(원 Critical 결함 재현) — R2.3은 PROCEED 유지", j04, expected="DEFECT_REPRODUCED", kind="NEGATIVE_CONTROL")

    def j05():
        m1 = mut_set_rule_decision(n01, "DER-15_R2_3", "PROCEED_FIRST_CONSUMPTION", state="ASSUMED")
        r1 = evaluate_entry_state_r2_3(ctx["r5_inputs"]["R5-CE-01"]["cases"][0]["input_state"], m1)
        m2 = mut_set_rule_decision(n01, "DER-16_R2_3", "PROCEED_FIRST_PHASE2", state="ASSUMED")
        r2 = evaluate_entry_state_r2_3(ctx["r5_inputs"]["R5-CE-03"]["cases"][0]["input_state"], m2)
        m3 = mut_remove_rule(mut_set_rule_condition(n01, "DER-09_R2_3", {"all": ["FIRST_ENTRY_CONFIRMED", "EFFECT_ABSENT"]}), "DER-16_R2_3")
        r3 = evaluate_entry_state_r2_3(ctx["r4_inputs"]["R4-CE-02_R2_2_LEGACY_NEGATIVE_CONTROL"]["input_state"], m3)
        r10 = _r4("R4-CE-10")
        r12 = _r4("R4-CE-12")
        ok = (r1["blocked"] is False and r2["blocked"] is False and r3["blocked"] is False
              and r10["defect_model_rejected"] and r12["defect_model_rejected"])
        return {"mutant_der15_proceed": r1["decision"], "mutant_der16_proceed": r2["decision"], "mutant_der09_without_binding": r3["decision"],
                "r4_ce_10_defect_rejected": r10["defect_model_rejected"], "r4_ce_12_defect_rejected": r12["defect_model_rejected"]}, ok
    run_guard("J-05", "J_NEGATIVE_CONTROL", "NEGATIVE", "[음성 대조] 규칙 변조 민감도: DER-15_R2_3·DER-16_R2_3 decision 변조, DER-09_R2_3 결합 조건 제거 시 각각 통과로 뒤집힘 + S08 원소 제거·S04 순서 역전 변형 검출", j05, expected="MUTANT_DETECTED", kind="NEGATIVE_CONTROL")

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
                        ("C1R22-N01", "C1R22-N02", "C1R22-N03", "C1R22-N04", "C1R22-N05")}
    static_ok = not failed
    r5_all = r5_doc["summary"]["all_pass"]
    r4_all = r4_doc["summary"]["all_pass"]
    normal_path_reachable = bool(connected["all_pass"])
    gate = "PASS" if (static_ok and normal_path_reachable and r5_all and r4_all) else "FAIL"

    result = {
        "record_type": "IAAS_C1_R2_3_INTEGRATED_VERIFICATION_RESULT",
        "schema": "iaas-c1-r2-3.verification-result.1",
        "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.3",
        "case_id": "IAAS-C1-REMEDIATION-DESIGN-PILOT-025",
        "source_round": 5,
        "run_at_kst": run_at,
        "verifier": {"file": "verify_r2_3_integrated.py", "sha256": sha256_file(os.path.abspath(__file__)), "bytes": os.path.getsize(os.path.abspath(__file__))},
        "workspace_root": WS,
        "r2_originals_roots": {"R2A": os.path.relpath(R2A, WS), "R2B": os.path.relpath(R2B, WS), "R2C": os.path.relpath(R2C, WS)},
        "r2_1_baseline_root": os.path.relpath(R21, WS),
        "r2_2_baseline_root": os.path.relpath(R22, WS),
        "reachability_summary": {
            "STATIC_STRUCTURE_CHECKS": "PASS" if static_ok else "FAIL",
            "NORMAL_PATH_REACHABLE": normal_path_reachable,
            "NORMAL_PATH_REACHABLE_DEFINITION_KO": "S04→S09 연결 합성 경로 10단계 완주(개별 최초성 논리곱 아님)",
            "R5_CE_ALL_PASS": r5_all,
            "R4_CE_ALL_PASS": r4_all,
            "connected_path_transitions": connected["transitions"],
            "external_side_effects_actual": connected["external"],
            "gate_rule": "gate PASS iff STATIC_STRUCTURE_CHECKS==PASS AND NORMAL_PATH_REACHABLE==true(연결 합성 경로 완주) AND R5_CE_ALL_PASS==true AND R4_CE_ALL_PASS==true",
        },
        "summary": {
            "total_checks": len(RESULTS), "passed": passed, "failed": len(failed), "failed_ids": failed,
            "positive_controls": len(RESULTS) - len(neg), "negative_controls": len(neg), "negative_controls_detected": neg_ok,
            "groups": dict(by_group), "gate_result": gate, "findings_checks": findings_covered,
            "r5_ce_summary": r5_doc["summary"], "r4_ce_summary": r4_doc["summary"], "truth_table_summary": tt_doc["summary"],
        },
        "patched_views": {
            "r2_1_views": {p: {"recorded_sha256": v["recorded_sha256"], "computed_sha256": v["computed_sha256"], "bytes": v["computed_bytes"], "view_ok": v["view_ok"]} for p, v in ctx["r21_view_info"].items()},
            "r2_2_cumulative_views": {p: {"recorded_sha256": v["recorded_sha256"], "computed_sha256": v["computed_sha256"], "bytes": v["computed_bytes"], "view_ok": v["view_ok"]} for p, v in ctx["r22_view_info"].items()},
            "r2_3_cumulative_views": {"PATCH-R2-3-01": ctx["r23_view_info"]},
        },
        "checks": RESULTS,
        "boundary": {"approval_issued": False, "real_execution_layer_ready": False, "pre_a": "NOT_RUN", "hk_d7": "NOT_ISSUED",
                     "real_product_663": "NOT_RUN", "execution": "BLOCKED", "d03_isolated": True, "d03_mixed": False, "iaas_only": True},
        "notes": [
            "모든 판정은 R2 원본 3폴더·R2.1·R2.2 산출물(읽기 전용)과 R2.3 계약/패치/fixture/입력을 읽어 계산했다. 결과값을 소스에 하드코딩하지 않는다.",
            "검사기는 R2.2 검사기를 import(읽기 전용)해 결함 모델 재현(음성 대조)에만 사용한다(sys.dont_write_bytecode로 R2.2 폴더에 파일을 만들지 않는다).",
            "R2.2 53검사·R2.1 48검사 회귀는 각 산출물을 임시 사본으로 복사해 재실행했다(원본 무수정).",
            "이 검사기는 설계·정적·상태 계산 검사다. 실제 조직·자격·PRE-A·제품 실행은 수행하지 않는다.",
        ],
    }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
        f.write("\n")

    print("SUMMARY total=%d passed=%d failed=%d negative_controls=%d/%d gate=%s" % (
        len(RESULTS), passed, len(failed), neg_ok, len(neg), gate))
    print("REACHABILITY static=%s normal_path=%s r5_ce_all_pass=%s r4_ce_all_pass=%s" % (
        result["reachability_summary"]["STATIC_STRUCTURE_CHECKS"], normal_path_reachable, r5_all, r4_all))
    for r in RESULTS:
        print("%-6s %-4s %-24s %s | %s" % (r["id"], "OK" if r["passed"] else "FAIL", r["group"], r["kind"][:4], r["description"]))
        if not r["passed"]:
            print("    actual:", json.dumps(r["actual"], ensure_ascii=False)[:900])
    return 0 if gate == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
