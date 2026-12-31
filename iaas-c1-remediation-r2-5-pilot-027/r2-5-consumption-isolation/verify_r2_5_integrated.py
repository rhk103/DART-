#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
IAAS-C1-REMEDIATION-DESIGN-01-R2.5 — 소비보존·격리출력 제한적 정정 통합 검사기 (단일).

Round 7 신규 지적 5건(C1R24-N01~N05)과 폐쇄형 반례 R7-CE-01~07을 실행 검증하고
R2.4 기존 56검사·R6-CE-01~08·R5-CE-01~10·R4-CE-01~12·29행 진리표·R2.3/R2.2/R2.1 회귀를 보존한다.

  · R2 원본 3폴더(78파일)·R2.1(31)·R2.2(32)·R2.3(30)·R2.4(29) 산출물은 동결 입력이며 무변경이다.
  · 모든 생성 출력(evidence JSON·로그·체크섬)은 --output-root 아래에만 쓴다. --output-root가 동결 입력과
    같거나 그 내부·상위이면 실행 전에 거부한다(exit 2). 기본값은 시스템 임시 격리 루트다.
  · 과거 검사기(R2.3/R2.2/R2.1)는 격리된 임시 사본에서만 import/실행한다(부모 경로 __pycache__ 생성 금지).
  · N01: CP-04 소비 확정 후 CP-05 실패 시 소비 확정 사실을 보존(CONSUMED_CONFIRMED + ANCHOR_NOT_FIXED)한다.
        공통 결정표 경유, REUSE_FORBIDDEN·BLOCKED. 소비 이전으로 반환하는 경로 없음.
  · N02: 모든 출력 파일을 --output-root 아래로만 기록. 감사 훅으로 출력 루트 밖 쓰기 0을 실측한다.
  · N03: 정상·실패 분기 공통 CP-01~05 접두를 분기당 정확히 1회 실행하고 state_after_cp05를 직접 인계한다.
        blocked는 고정값이 아니라 계산된 자격/경로 결과에서 파생한다.
  · N04: R6-CE-06 defect_model_rejected를 실제 R2.3 함수 실행 관측과 비교해 계산한다(상수 아님).
  · N05: A-03 보존 검사에서 관리 경계(39개 루트)의 추가 경로를 실제 파일시스템 열거로 계산한다.
        측정 불가 시 0이 아니라 NOT_MEASURED(null)로 기록한다.

사용: python3 verify_r2_5_integrated.py --output-root <출력 전용 루트>
      (미지정 시 임시 격리 루트를 만들어 그 경로를 보고한다)
"""
import sys as _sys
_sys.dont_write_bytecode = True
import argparse
import atexit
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
from collections import defaultdict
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
R23 = os.path.join(DL, "iaas-c1-r2-3-state-evidence-correction-20261231")
R24 = os.path.join(DL, "iaas-c1-r2-4-state-binding-correction-20261231")
# 동결 입력 루트(읽기 전용). 이 다섯+원본 3폴더에는 어떤 쓰기도 일어나서는 안 된다.
FROZEN_INPUT_ROOTS = [R2A, R2B, R2C, R21, R22, R23, R24]
FROZEN_ROOT_LABELS = [("R2A", R2A), ("R2B", R2B), ("R2C", R2C), ("R2_1", R21), ("R2_2", R22), ("R2_3", R23), ("R2_4", R24)]
FROZEN_EXPECTED_FILE_COUNTS = {"R2A": 24, "R2B": 22, "R2C": 32, "R2_1": 31, "R2_2": 32, "R2_3": 30, "R2_4": 29}

R25_CONTRACTS = [
    "c1-r2-5-post-consumption-failure-contract.json",
    "c1-r2-5-output-path-isolation-contract.json",
    "c1-r2-5-branch-parity-and-negative-control-contract.json",
    "c1-r2-5-preservation-management-scope-contract.json",
]

R24_CONTRACTS = [
    "c1-r2-4-strict-eligibility-atom-contract.json",
    "c1-r2-4-common-transition-request-binding-contract.json",
    "c1-r2-4-consumption-state-common-v1-contract.json",
]
R23_CONTRACTS = [
    "c1-r2-3-state-input-completeness-contract.json",
    "c1-r2-3-connected-synthetic-path-contract.json",
    "c1-r2-3-anchor-prefinal-receipt-ledger-binding-contract.json",
    "c1-r2-3-es04-verification-state-contract.json",
]

R6_CE_IDS = ["R6-CE-01", "R6-CE-02", "R6-CE-03", "R6-CE-04", "R6-CE-05", "R6-CE-06", "R6-CE-07", "R6-CE-08"]
R7_CE_IDS = ["R7-CE-01", "R7-CE-02", "R7-CE-03", "R7-CE-04", "R7-CE-05", "R7-CE-06", "R7-CE-07"]
R25_FINDING_IDS = ["C1R24-N01", "C1R24-N02", "C1R24-N03", "C1R24-N04", "C1R24-N05"]
R24_FROZEN_SHA256SUMS_ENTRIES = 27
R24_FROZEN_FILE_COUNT = 29

# ---- R2.5 출력 루트 (모든 생성 파일은 이 아래에만 쓴다)
OUT = None
OUT_CLASSIFICATION = None
AUDIT = {"enabled": False, "events": []}
ALLOWED_TMP_ROOTS = []
ISOLATED_OUT_ROOT_HELD = []
DYNAMIC_DISPATCH_ATOMS = [
    "PHASE2_FIRST_ENTRY_CONFIRMED", "CONSUMPTION_ANCHOR_CONFIRMED",
    "CONSUMPTION_CONFIRMED_R2_3", "CONSUMPTION_BINDING_MATCHES_ANCHOR",
]
STATE_INPUT_DISPATCH_ATOMS = [
    "CURRENT_EXECUTION_ENVIRONMENT_REVALIDATED", "PROTECTION_READY", "NETWORK_BOUNDARY_READY", "RESOURCE_ENFORCEMENT_READY",
    "EXECUTOR_INDEPENDENCE_VERIFIED", "DESIGNATED_PHASE2_EXECUTOR_MATCHES", "EXECUTION_OWNERSHIP_FREE_OR_HELD_BY_THIS_RUN",
    "NO_REVOCATION_OR_EXPIRY_AT_DISPATCH", "EXECUTION_PLAN_BINDING_MATCHES_A1", "NO_OTHER_DISPATCH_BLOCKERS", "INV_D03",
    "HK_PHASE2_START_AUTHORIZATION_MATCHES", "COMMON_REPO_INDEPENDENT_FRESHNESS_CONFIRMED",
]
CP02_DECISION_REQUIRED_KEYS = [
    "evaluation_type", "input_state_sha256", "credential_issued", "first_entry_confirmed", "es04_states",
    "POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED", "CONSUMPTION_ELIGIBLE", "reason_codes",
]
ZERO_EXTERNAL = {"crr_created": 0, "approval_consumed": 0, "eol_created": 0, "product_dispatched": 0,
                 "auto_reconsume": 0, "auto_resume": 0}
ZERO_SYNTH = {"crr_created": 0, "approval_consumed": 0, "a1_fixed": 0, "eol_created": 0, "candidate1_dispatched": 0}
REQUIRED_SYNTH = {"crr_created": 1, "approval_consumed": 1, "a1_fixed": 1, "eol_created": 1, "candidate1_dispatched": 1}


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


def dump(p, obj):
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")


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


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def _nonempty_str(v):
    return isinstance(v, str) and len(v.strip()) > 0


# ----------------------------------------------------------------- output isolation (N02)
def _real(p):
    return os.path.realpath(os.path.abspath(p))


def validate_output_root(raw):
    """N02: 출력 루트를 검증한다. 동결 입력과 같거나 그 내부/상위면 쓰기 전에 거부한다.
    반환: (status, reason, path, classification)"""
    if raw is None:
        tmp = tempfile.mkdtemp(prefix="iaas_r25_out_")
        ISOLATED_OUT_ROOT_HELD.append(tmp)
        return "ACCEPTED", "DEFAULT_ISOLATED_TEMP_OUTPUT_ROOT", _real(tmp), "SYSTEM_ISOLATED_TEMP_OUTPUT_ROOT"
    p = _real(raw)
    frozen = [(_label, _real(d)) for _label, d in FROZEN_ROOT_LABELS]
    for label, fr in frozen:
        if p == fr:
            return "REJECTED", "OUTPUT_ROOT_EQUALS_FROZEN_INPUT:%s" % label, p, None
        if p.startswith(fr + os.sep):
            return "REJECTED", "OUTPUT_ROOT_INSIDE_FROZEN_INPUT:%s" % label, p, None
        if fr.startswith(p + os.sep):
            return "REJECTED", "OUTPUT_ROOT_IS_ANCESTOR_OF_FROZEN_INPUT:%s" % label, p, None
    here = _real(HERE)
    designated = _real(os.path.join(HERE, "evidence"))
    if p == here:
        return "REJECTED", "OUTPUT_ROOT_EQUALS_VERIFIER_PACKAGE_DIR", p, None
    if here.startswith(p + os.sep):
        return "REJECTED", "OUTPUT_ROOT_IS_ANCESTOR_OF_VERIFIER_PACKAGE_DIR", p, None
    if p.startswith(here + os.sep) and p != designated:
        return "REJECTED", "OUTPUT_ROOT_INSIDE_PACKAGE_OUTSIDE_DESIGNATED_EVIDENCE_DIR", p, None
    if p == designated:
        return "ACCEPTED", "DESIGNATED_PACKAGE_EVIDENCE_DIR", p, "R2_5_PACKAGE_EVIDENCE_DIR"
    return "ACCEPTED", "EXPLICIT_SEPARATE_OUTPUT_ROOT", p, "EXTERNAL_OUTPUT_ROOT"


def out_path(name):
    """모든 생성 파일의 유일한 쓰기 경로. 출력 루트 밖으로 벗어나면 예외."""
    if OUT is None:
        raise RuntimeError("OUTPUT_ROOT_NOT_INITIALIZED")
    p = os.path.join(OUT, name)
    rp = _real(p)
    if not (rp == OUT or rp.startswith(OUT + os.sep)):
        raise RuntimeError("OUTPUT_PATH_ESCAPES_OUTPUT_ROOT:" + str(name))
    return p


def dump_out(name, obj):
    p = out_path(name)
    d = os.path.dirname(p)
    if d and d != OUT and not os.path.isdir(d):
        os.makedirs(d, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")
    return p


def write_text_out(name, text):
    p = out_path(name)
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)
    return p


def mkiso(prefix):
    """격리 임시 루트 생성·등록(감사 훅 허용 목록 + atexit 정리)."""
    tmp = tempfile.mkdtemp(prefix=prefix)
    ISO_TMP_DIRS.append(tmp)
    ALLOWED_TMP_ROOTS.append(_real(tmp))
    return tmp


def _audit_record(path, event=None, mode=None, extra=None):
    try:
        if path is None or isinstance(path, int):
            return
        if isinstance(path, bytes):
            path = path.decode("utf-8", "replace")
        if not isinstance(path, str):
            return
        AUDIT["events"].append({"path": _real(path), "raw": path, "event": event, "mode": (str(mode) if mode is not None else None), "extra": extra})
    except Exception:
        pass


def _audit_hook(event, args):
    if not AUDIT["enabled"]:
        return
    try:
        if event == "open":
            path = args[0] if len(args) > 0 else None
            mode = args[1] if len(args) > 1 else None
            flags = args[2] if len(args) > 2 else 0
            wr = False
            if mode is not None and any(c in str(mode) for c in ("w", "a", "x", "+")):
                wr = True
            if (not wr) and isinstance(flags, int) and (flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND)):
                wr = True
            if wr:
                _audit_record(path, event, mode, flags)
        elif event in ("os.mkdir", "os.rmdir", "os.remove", "os.truncate"):
            if args:
                _audit_record(args[0], event)
        elif event in ("os.rename", "os.replace", "os.link", "os.symlink"):
            if len(args) > 0:
                _audit_record(args[0], event)
            if len(args) > 1:
                _audit_record(args[1], event)
    except Exception:
        pass


def classify_audit_writes(out_root):
    inside = 0
    isolated = 0
    outside = []
    outside_detail = []
    seen = set()
    rel_ops = 0
    for e in AUDIT["events"]:
        p = e["path"]
        raw = e.get("raw")
        is_rel_dirfd_op = bool(isinstance(raw, str) and not os.path.isabs(raw) and e.get("event") in ("os.remove", "os.rmdir", "os.rename"))
        key = (p, is_rel_dirfd_op)
        if key in seen:
            continue
        seen.add(key)
        if is_rel_dirfd_op:
            # shutil.rmtree는 dir_fd 기반 상대 경로로 항목을 지운다(대상은 이번 실행이 만든 격리 임시 사본뿐).
            rel_ops += 1
        elif p == out_root or p.startswith(out_root + os.sep):
            inside += 1
        elif any(p == t or p.startswith(t + os.sep) for t in ALLOWED_TMP_ROOTS):
            isolated += 1
        else:
            outside.append(p)
            outside_detail.append({"path": p, "raw": raw, "event": e.get("event"), "mode": e.get("mode"), "extra": e.get("extra")})
    return {"unique_written_paths": len(seen), "written_under_output_root": inside,
            "written_under_isolated_temp_sandboxes": isolated, "isolated_temp_relative_dirfd_ops": rel_ops,
            "written_outside_allowed_roots": len(outside),
            "outside_paths": outside[:20], "outside_detail": outside_detail[:60],
            "first_events_sample": AUDIT["events"][:30],
            "audit_hook_note_ko": "sys.addaudithook로 open(쓰기 모드), mkdir, remove, rename, truncate 이벤트를 기록했다."}


# ----------------------------------------------------------------- frozen input manifests
def dir_manifest(root):
    """루트 아래 모든 파일의 (상대경로 -> {bytes, sha256})와 집계 다이제스트."""
    out = {}
    for dp, dn, fn in os.walk(root):
        for x in fn:
            p = os.path.join(dp, x)
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            try:
                out[rel] = {"bytes": os.path.getsize(p), "sha256": sha256_file(p)}
            except Exception:
                out[rel] = {"bytes": -1, "sha256": None}
    digest = sha256_bytes("\n".join("%s %s %s" % (k, v["sha256"], v["bytes"]) for k, v in sorted(out.items())).encode("utf-8"))
    return out, digest


def frozen_manifests():
    m = {}
    for label, d in FROZEN_ROOT_LABELS:
        files, digest = dir_manifest(d)
        pycache = [dp for dp, dn, fn in os.walk(d) for x in dn if x == "__pycache__"]
        m[label] = {"root": os.path.relpath(d, WS), "file_count": len(files), "digest": digest,
                    "pycache_dirs": len(pycache), "files": files}
    return m


def compare_manifests(pre, post):
    out = {}
    for label in pre:
        a, b = pre[label]["files"], post[label]["files"]
        added = sorted(set(b) - set(a))
        missing = sorted(set(a) - set(b))
        changed = sorted(k for k in set(a) & set(b) if a[k] != b[k])
        out[label] = {"file_count_before": len(a), "file_count_after": len(b), "added": added[:10], "added_count": len(added),
                      "missing": missing[:10], "missing_count": len(missing), "changed": changed[:10], "changed_count": len(changed),
                      "digest_before": pre[label]["digest"], "digest_after": post[label]["digest"],
                      "unchanged": (not added and not missing and not changed and pre[label]["digest"] == post[label]["digest"])}
    return out


# ----------------------------------------------------------------- preservation scope measurement (N05)
def derive_management_roots(entries):
    """기준선 관리 엔트리의 상위 2개 경로 요소로 관리 루트를 도출한다."""
    return sorted({"/".join(e["path"].split("/")[:2]) for e in entries})


def measure_preservation_scope(base_dir, entries, scope_roots=None):
    """N05: 보존 기준선 엔트리와 실제 파일시스템을 대조한다.
    scope_roots=None이면 추가 경로는 측정 불가(NOT_MEASURED, null)로 기록한다(0 하드코딩 금지)."""
    baseline_paths = [e["path"] for e in entries]
    baseline_set = set(baseline_paths)
    okc = bad = miss = tot = 0
    changed_paths = []
    missing_paths = []
    for e in entries:
        p = os.path.join(base_dir, e["path"])
        if not os.path.isfile(p):
            miss += 1
            missing_paths.append(e["path"])
            continue
        b = os.path.getsize(p)
        tot += b
        if sha256_file(p) == e["sha256"] and b == e["bytes"]:
            okc += 1
        else:
            bad += 1
            changed_paths.append(e["path"])
    res = {"management_entries": len(entries), "unique_baseline_paths": len(baseline_set),
           "duplicate_baseline_entries": len(baseline_paths) - len(baseline_set),
           "ok": okc, "changed": bad, "missing": miss, "bytes": tot,
           "changed_paths": changed_paths[:10], "missing_paths": missing_paths[:10]}
    if scope_roots is None:
        res.update({"added_status": "NOT_MEASURED", "added": None, "added_paths": [], "enumerated_files": None,
                    "scope_roots": 0, "changed_missing_added": "%d/%d/NOT_MEASURED" % (bad, miss)})
        return res
    cur = set()
    for r in scope_roots:
        rootp = os.path.join(base_dir, r)
        if not os.path.isdir(rootp):
            continue
        for dp, dn, fn in os.walk(rootp):
            for x in fn:
                cur.add(os.path.relpath(os.path.join(dp, x), base_dir).replace(os.sep, "/"))
    added = sorted(cur - baseline_set)
    res.update({"added_status": "MEASURED", "added": len(added), "added_paths": added[:50],
                "enumerated_files": len(cur), "scope_roots": len(scope_roots),
                "changed_missing_added": "%d/%d/%d" % (bad, miss, len(added))})
    return res


# ----------------------------------------------------------------- N01 prefix failure outcome
PREFIX_OUTCOME_RULE_VERSION = "R2.5_POST_CONSUMPTION_V1"
PREFIX_CALL_COUNTER = {"count": 0}
PREFIX_INVOCATION_SEQ = {"count": 0}

PREFIX_OUTCOME_ROWS = [
    {"outcome": "BEFORE_CONSUMPTION", "condition_ko": "approval_consumed==0 and crr_created==0 (CP-01/CP-02/CP-03 종료)",
     "consumption_state_ko": "NOT_APPLICABLE_BEFORE_CONSUMPTION", "consumption_preserved": False, "blocked": True,
     "approval_reuse": "REUSE_FORBIDDEN", "auto_reconsume": 0, "auto_resume": 0},
    {"outcome": "CRR_CREATED_CONSUMPTION_NOT_CONFIRMED", "condition_ko": "approval_consumed==0 and crr_created==1 (CP-04 결합 실패)",
     "consumption_state_ko": "COMMON_TABLE_RESULT(PARTIAL_CONSUMPTION_EVIDENCE -> UNKNOWN)", "consumption_preserved": False, "blocked": True,
     "approval_reuse": "REUSE_FORBIDDEN", "auto_reconsume": 0, "auto_resume": 0},
    {"outcome": "CONSUMED_CONFIRMED_ANCHOR_NOT_FIXED", "condition_ko": "approval_consumed==1 and a1_fixed==0 (CP-05 A1 결합 실패)",
     "consumption_state_ko": "COMMON_TABLE_RESULT(CONSUMED_CONFIRMED)", "consumption_preserved": True, "blocked": True,
     "approval_reuse": "REUSE_FORBIDDEN", "auto_reconsume": 0, "auto_resume": 0},
    {"outcome": "CONSUMED_CONFIRMED_ANCHOR_FIXED", "condition_ko": "approval_consumed==1 and a1_fixed==1 (CP-05 통과)",
     "consumption_state_ko": "COMMON_TABLE_RESULT(CONSUMED_CONFIRMED)", "consumption_preserved": True, "blocked": None,
     "approval_reuse": "REUSE_FORBIDDEN", "auto_reconsume": 0, "auto_resume": 0},
]


def derive_prefix_consumption_outcome(ctx, terminated_at, transitions, prefix_passed, state_after):
    """N01: 소비 경계는 실제 전이 카운터와 실제 합성 상태에서 도출한다.
    소비 상태 문자열은 공통 결정표(derive_consumption_state_r2_4)의 계산 결과를 사용한다."""
    consumed = transitions.get("approval_consumed", 0)
    crr = transitions.get("crr_created", 0)
    a1 = transitions.get("a1_fixed", 0)
    common_table = None
    if state_after is not None:
        try:
            preds, info = compute_predicates_r2_4(copy.deepcopy(state_after), ctx["n01"])
            cs, cb, cq = derive_consumption_state_r2_4("S04_ENTRY", info["effect_state"], preds, False, info["a1_anchor_present"])
            common_table = {"consumption_state": cs, "consumption_state_basis": cb, "consumption_state_qualifiers": list(cq)}
        except Exception as e:  # noqa
            common_table = {"consumption_state": "UNKNOWN", "consumption_state_basis": "COMMON_TABLE_EVALUATION_ERROR",
                            "consumption_state_qualifiers": [], "error": repr(e)}
    if prefix_passed is True and consumed >= 1 and a1 >= 1:
        outcome = "CONSUMED_CONFIRMED_ANCHOR_FIXED"
    elif consumed >= 1 and a1 == 0:
        outcome = "CONSUMED_CONFIRMED_ANCHOR_NOT_FIXED"
    elif consumed == 0 and crr >= 1:
        outcome = "CRR_CREATED_CONSUMPTION_NOT_CONFIRMED"
    elif consumed == 0 and crr == 0:
        outcome = "BEFORE_CONSUMPTION"
    else:
        outcome = "UNCLASSIFIED_PREFIX_STATE"
    cs = (common_table or {}).get("consumption_state")
    if outcome == "BEFORE_CONSUMPTION" and cs == "NOT_CONSUMED":
        cs = "NOT_APPLICABLE_BEFORE_CONSUMPTION"
    qual = list((common_table or {}).get("consumption_state_qualifiers") or [])
    if outcome == "CONSUMED_CONFIRMED_ANCHOR_NOT_FIXED":
        for q in ("ANCHOR_NOT_FIXED_AFTER_CONSUMPTION", "BLOCKED_CONSUMPTION_PRESERVED", "APPROVAL_REUSE_FORBIDDEN"):
            if q not in qual:
                qual.append(q)
    elif outcome == "BEFORE_CONSUMPTION":
        if "NOT_APPLICABLE_BEFORE_CONSUMPTION" not in qual:
            qual.append("NOT_APPLICABLE_BEFORE_CONSUMPTION")
    preserved = outcome in ("CONSUMED_CONFIRMED_ANCHOR_NOT_FIXED", "CONSUMED_CONFIRMED_ANCHOR_FIXED")
    return {"rule_version": PREFIX_OUTCOME_RULE_VERSION, "terminated_at": terminated_at, "prefix_passed": bool(prefix_passed),
            "consumption_outcome": outcome, "consumption_state": cs,
            "consumption_state_basis": (common_table or {}).get("consumption_state_basis"),
            "consumption_state_qualifiers": qual, "common_decision_table_used": common_table is not None,
            "consumption_preserved": bool(preserved), "approval_consumed": consumed, "crr_created": crr, "a1_fixed": a1,
            "blocked": bool(not prefix_passed),
            "approval_reuse": "REUSE_FORBIDDEN", "auto_reconsume": 0, "auto_resume": 0,
            "transition_boundary_derived_from": "ACTUAL_SYNTHETIC_TRANSITION_COUNTERS_AND_COMMON_DECISION_TABLE"}


# ----------------------------------------------------------------- N04 defect model judgement
def judge_defect_model_rejection(observation, expected_defect):
    """N04: 과거 결함 모델의 실제 관측이 기대한 결함 서명과 일치할 때만 defect_model_rejected=True."""
    reasons = []
    if not observation.get("legacy_callable"):
        return {"defect_model_rejected": False, "status": "NOT_VERIFIED", "reasons": ["legacy_function_not_callable"],
                "observation": observation, "expected_defect": expected_defect}
    if observation.get("legacy_step_ids") != expected_defect["legacy_step_ids"]:
        reasons.append("legacy_step_ids_mismatch")
    if observation.get("legacy_cp02_present") != expected_defect["legacy_cp02_present"]:
        reasons.append("legacy_cp02_presence_mismatch")
    if observation.get("legacy_transitions") != expected_defect["legacy_transitions"]:
        reasons.append("legacy_transitions_mismatch")
    if observation.get("new_path_blocks_at_cp02_zero_transitions") != expected_defect["new_path_blocks_at_cp02_zero_transitions"]:
        reasons.append("new_path_behaviour_mismatch")
    ok = (len(reasons) == 0)
    return {"defect_model_rejected": bool(ok), "status": "DEFECT_REPRODUCED" if ok else "NOT_REPRODUCED",
            "reasons": reasons, "observation": observation, "expected_defect": expected_defect}


# ----------------------------------------------------------------- isolated legacy imports
ISO_TMP_DIRS = []


def _cleanup_iso():
    for d in list(ISO_TMP_DIRS):
        shutil.rmtree(d, ignore_errors=True)


atexit.register(_cleanup_iso)


def isolated_copy(src_dir, tag):
    tmp = mkiso("iaas_r25_iso_%s_" % tag)
    dst = os.path.join(tmp, os.path.basename(src_dir))
    shutil.copytree(src_dir, dst)
    return dst


def load_module_from(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ----------------------------------------------------------------- R2.4 evaluators
BASE = None
ORIG = {}


def classify_atom_status(atoms, key):
    """엄격 boolean 분류: TRUE / FALSE / MISSING / UNKNOWN / INVALID_TYPE."""
    if not isinstance(atoms, dict) or key not in atoms:
        return "MISSING"
    v = atoms.get(key)
    if v is None:
        return "UNKNOWN"
    if type(v) is not bool:
        return "INVALID_TYPE"
    return "TRUE" if v is True else "FALSE"


def _effect_status(eff, key):
    if not isinstance(eff, dict) or key not in eff:
        return "UNKNOWN"
    v = eff.get(key)
    if v is True:
        return "PRESENT"
    if v is False:
        return "ABSENT_VERIFIED"
    return "UNKNOWN"


def evaluate_dispatch_eligibility_r2_4(state, elig_view, s08_result):
    """N01: dispatch 자격식 17원소를 엄격한 boolean으로 평가한다."""
    atoms_view = elig_view["DISPATCH_ELIGIBLE"]["all_of"]
    ctx_ = state.get("context") if isinstance(state.get("context"), dict) else {}
    anc = state.get("anchors") if isinstance(state.get("anchors"), dict) else {}
    eff = state.get("effects") if isinstance(state.get("effects"), dict) else {}
    es = {k: _effect_status(eff, k) for k in
          ("crr_present", "cro_present", "consumption_record_present", "a1_present", "eol_present", "dispatch_record_present")}
    a1_anchors = [a for a in (anc.get("records") or []) if isinstance(a, dict)
                  and a.get("anchor_kind") == "A1_CONSUMPTION_OWNERSHIP"
                  and a.get("references_execution_id") == ctx_.get("execution_id")]
    binding_ok = ORIG["binding_match"](state) if callable(ORIG.get("binding_match")) else False
    cons_present = all(es.get(k) == "PRESENT" for k in ("crr_present", "cro_present", "consumption_record_present", "a1_present"))
    s08 = s08_result if isinstance(s08_result, dict) else {}
    dynamic = {
        "PHASE2_FIRST_ENTRY_CONFIRMED": bool(s08.get("proceed") is True and s08.get("eol_creation_allowed") is True),
        "CONSUMPTION_ANCHOR_CONFIRMED": bool(len(a1_anchors) > 0 and es.get("a1_present") == "PRESENT"),
        "CONSUMPTION_CONFIRMED_R2_3": bool(cons_present and binding_ok is True),
        "CONSUMPTION_BINDING_MATCHES_ANCHOR": bool(binding_ok is True),
    }
    state_atoms = state.get("atoms") if isinstance(state.get("atoms"), dict) else {}
    atom_status = {}
    atom_values = {}
    for a in atoms_view:
        if a in dynamic:
            v = dynamic[a]
            st = "TRUE" if (type(v) is bool and v is True) else "FALSE"
            atom_values[a] = bool(v) if type(v) is bool else v
        else:
            st = classify_atom_status(state_atoms, a)
            atom_values[a] = state_atoms.get(a, "MISSING") if st == "MISSING" else state_atoms.get(a)
        atom_status[a] = st
    true_atoms = [a for a in atoms_view if atom_status[a] == "TRUE"]
    false_atoms = [a for a in atoms_view if atom_status[a] == "FALSE"]
    missing_atoms = [a for a in atoms_view if atom_status[a] == "MISSING"]
    unknown_atoms = [a for a in atoms_view if atom_status[a] == "UNKNOWN"]
    invalid_type_atoms = [a for a in atoms_view if atom_status[a] == "INVALID_TYPE"]
    eligible = bool(len(atoms_view) > 0 and len(true_atoms) == len(atoms_view))
    reasons = []
    if invalid_type_atoms:
        reasons.append("NOT_ELIGIBLE_INVALID_TYPE_ATOMS:" + ",".join(invalid_type_atoms))
    if false_atoms:
        reasons.append("NOT_ELIGIBLE_FALSE_ATOMS:" + ",".join(false_atoms))
    if unknown_atoms:
        reasons.append("NOT_ELIGIBLE_UNKNOWN_ATOMS:" + ",".join(unknown_atoms))
    if missing_atoms:
        reasons.append("NOT_ELIGIBLE_MISSING_ATOMS:" + ",".join(missing_atoms))
    return {
        "DISPATCH_ELIGIBLE": eligible,
        "INVALID_ATOM_TYPE": bool(invalid_type_atoms),
        "atoms_total": len(atoms_view),
        "true_atoms": true_atoms,
        "false_atoms": false_atoms,
        "missing_atoms": missing_atoms,
        "unknown_atoms": unknown_atoms,
        "invalid_type_atoms": invalid_type_atoms,
        "atom_status": atom_status,
        "atom_values": atom_values,
        "dynamic_atom_values": dynamic,
        "state_input_atoms": [a for a in atoms_view if a not in dynamic],
        "dynamic_atoms": [a for a in atoms_view if a in dynamic],
        "reason_codes": reasons,
        "atom_type_rule": "STRICT_BOOLEAN_TRUE_ONLY__NON_BOOL_IS_INVALID_TYPE",
    }


def evaluate_consumption_eligibility_r2_4(state, elig_view, contract):
    """N01: 소비 자격식 — 엄격 boolean. base R2.3 결과 키를 모두 유지한다."""
    es_keys = contract["es04_evidence_ids"]
    cred_raw = state.get("credential_issued") if isinstance(state, dict) else None
    cred = (type(cred_raw) is bool and cred_raw is True)
    structured = state.get("es04_evidence") if isinstance(state, dict) and isinstance(state.get("es04_evidence"), dict) else None
    legacy = state.get("es04_evidence_present") if isinstance(state, dict) and isinstance(state.get("es04_evidence_present"), dict) else None
    es_state, present_state = {}, {}
    for k in es_keys:
        if structured is not None and k in structured:
            st, ps = ORIG["classify_es04"](structured.get(k))
        elif legacy is not None and k in legacy:
            st, ps = ORIG["classify_es04"](legacy.get(k))
        else:
            st, ps = "UNKNOWN", "UNKNOWN"
        es_state[k] = st
        present_state[k] = ps
    evidence_produced = bool(cred and all(present_state[k] == "PRESENT" for k in es_keys))
    verified = bool(cred and all(es_state[k] == "VERIFIED_PASS" for k in es_keys))
    atoms = copy.deepcopy(state.get("atoms")) if isinstance(state, dict) and isinstance(state.get("atoms"), dict) else {}
    required = elig_view["CONSUMPTION_ELIGIBLE"]["all_of"]
    atom_status = {}
    atom_values = {}
    for a in required:
        if a == "POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED":
            st = "TRUE" if verified is True else "FALSE"
            atom_values[a] = verified
        elif a == "CONSUMPTION_FIRST_ENTRY_CONFIRMED" and isinstance(state, dict) and "first_entry_confirmed" in state:
            inj = state.get("first_entry_confirmed")
            if type(inj) is not bool:
                st = "INVALID_TYPE"
            else:
                st = "TRUE" if inj is True else "FALSE"
            atom_values[a] = inj
        else:
            st = classify_atom_status(atoms, a)
            atom_values[a] = atoms.get(a, "MISSING") if st == "MISSING" else atoms.get(a)
        atom_status[a] = st
    true_atoms = [a for a in required if atom_status[a] == "TRUE"]
    false_atoms = [a for a in required if atom_status[a] == "FALSE"]
    missing_atoms = [a for a in required if atom_status[a] == "MISSING"]
    unknown_atoms = [a for a in required if atom_status[a] == "UNKNOWN"]
    invalid_type_atoms = [a for a in required if atom_status[a] == "INVALID_TYPE"]
    eligible = bool(len(required) > 0 and len(true_atoms) == len(required))
    reasons = []
    if type(cred_raw) is not bool:
        reasons.append("CREDENTIAL_NOT_ISSUED_INVALID_TYPE" if "credential_issued" in state else "CREDENTIAL_NOT_ISSUED")
    elif not cred:
        reasons.append("CREDENTIAL_NOT_ISSUED")
    if not evidence_produced and cred:
        if any(present_state[k] == "ABSENT" for k in es_keys) or any(present_state[k] == "UNKNOWN" for k in es_keys):
            reasons.append("S04_G1_EVIDENCE_INCOMPLETE")
    if evidence_produced and not verified:
        if any(es_state[k] == "PRESENT_VERIFICATION_FAILED" for k in es_keys):
            reasons.append("S04_G1_VERIFICATION_FAILED")
        elif any(es_state[k] == "UNKNOWN" for k in es_keys):
            reasons.append("S04_G1_VERIFICATION_UNKNOWN")
    if invalid_type_atoms:
        reasons.append("INVALID_ATOM_TYPE:" + ",".join(invalid_type_atoms))
    if not eligible and any(a != "POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED" and atom_status[a] != "TRUE" for a in required):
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
        "true_atoms": true_atoms,
        "false_atoms": false_atoms,
        "missing_atoms": missing_atoms,
        "unknown_atoms": unknown_atoms,
        "invalid_type_atoms": invalid_type_atoms,
        "INVALID_ATOM_TYPE": bool(invalid_type_atoms),
        "atom_status": atom_status,
        "atom_values": atom_values,
        "CONSUMPTION_ELIGIBLE": eligible,
        "CRR_CREATED": False,
        "APPROVAL_CONSUMED": False,
        "consumption_state": "NOT_REQUESTED" if not eligible else "ELIGIBLE_NOT_YET_CONSUMED",
        "reason_codes": reasons,
        "order_rule": contract["strict_order_chain"]["relation"],
        "external_side_effects_actual": dict(ZERO_EXTERNAL),
        "synthetic_state_transitions": dict(ZERO_SYNTH),
        "atom_type_rule": "STRICT_BOOLEAN_TRUE_ONLY__NON_BOOL_IS_INVALID_TYPE",
    }


def compute_predicates_r2_4(state, contract):
    """R2.3 compute_predicates 유지 + A1 증거 상태/충돌 술어 추가."""
    preds, info = ORIG["compute"](state, contract)
    es = info.get("effect_state") or {}
    anc = state.get("anchors") if isinstance(state, dict) and isinstance(state.get("anchors"), dict) else {}
    ctx_ = state.get("context") if isinstance(state, dict) and isinstance(state.get("context"), dict) else {}
    a1_anchors = [a for a in (anc.get("records") or []) if isinstance(a, dict)
                  and a.get("anchor_kind") == "A1_CONSUMPTION_OWNERSHIP"
                  and a.get("references_execution_id") == ctx_.get("execution_id")]
    a1_effect = es.get("a1_present")
    if len(a1_anchors) > 0 or a1_effect == "PRESENT":
        a1_ev = "PRESENT"
    elif anc.get("readable") is True and anc.get("complete") is True and a1_effect == "ABSENT_VERIFIED":
        a1_ev = "ABSENT_VERIFIED"
    else:
        a1_ev = "UNKNOWN"
    common_absent = all(es.get(k) == "ABSENT_VERIFIED" for k in ("crr_present", "cro_present", "consumption_record_present"))
    info["a1_evidence_state"] = a1_ev
    info["consumption_evidence_conflict"] = bool(common_absent and a1_ev == "PRESENT")
    preds["A1_EVIDENCE_STATE_PRESENT"] = (a1_ev == "PRESENT")
    preds["A1_EVIDENCE_STATE_UNKNOWN"] = (a1_ev == "UNKNOWN")
    preds["A1_EVIDENCE_STATE_ABSENT_VERIFIED"] = (a1_ev == "ABSENT_VERIFIED")
    preds["CONSUMPTION_EVIDENCE_CONFLICT"] = info["consumption_evidence_conflict"]
    return preds, info


def derive_consumption_state_r2_4(point, effect_state, preds, proceed, a1_anchor_present):
    """N04: Phase-1/Phase-2 공통 소비 상태 결정표(R2.4_COMMON_V1)."""
    keys = ("crr_present", "cro_present", "consumption_record_present")
    st = [effect_state.get(k, "UNKNOWN") for k in keys]
    phase = "PHASE1" if point == "S04_ENTRY" else ("PHASE2" if point == "S08_ENTRY" else None)
    if phase is None:
        return "UNKNOWN", "EVALUATION_POINT_INVALID", []
    a1_ev = "PRESENT" if preds.get("A1_EVIDENCE_STATE_PRESENT") else (
        "ABSENT_VERIFIED" if preds.get("A1_EVIDENCE_STATE_ABSENT_VERIFIED") else "UNKNOWN")
    if "UNKNOWN" in st:
        return "UNKNOWN", "EFFECT_STATE_UNKNOWN", [phase]
    if all(x == "PRESENT" for x in st):
        q = [phase]
        if not proceed:
            q.append("BLOCKED_CONSUMPTION_PRESERVED" if phase == "PHASE2" else "BLOCKED")
        return "CONSUMED_CONFIRMED", "CONSUMPTION_RECORDS_PRESENT", q
    if all(x == "ABSENT_VERIFIED" for x in st):
        if a1_ev == "PRESENT" or a1_anchor_present:
            return "CONSUMED_CONFIRMED_BY_ANCHOR", "A1_ANCHOR_INDEPENDENT_EVIDENCE", [phase, "CONSUMPTION_EVIDENCE_CONFLICT"]
        if a1_ev == "UNKNOWN":
            return "UNKNOWN", "A1_EVIDENCE_UNKNOWN", [phase, "CONSUMPTION_EVIDENCE_CONFLICT"]
        if preds.get("PRIOR_ATTEMPT_EVIDENCE"):
            return "UNKNOWN", "PRIOR_ATTEMPT_EVIDENCE_CONFLICT", [phase, "PRIOR_ATTEMPT_EVIDENCE_ABSENCE_MAY_BE_REPO_LOSS", "BLOCKED"]
        if phase == "PHASE2":
            return "UNKNOWN", "CONSUMPTION_EVIDENCE_ABSENT_WITHOUT_ANCHOR", [phase]
        q = [phase]
        q.append("FIRST_ENTRY_PROCEED" if proceed else "BLOCKED")
        return "NOT_CONSUMED", "CONSUMPTION_RECORDS_EXPLICIT_ABSENT", q
    return "UNKNOWN", "PARTIAL_CONSUMPTION_EVIDENCE", [phase]


def evaluate_entry_state_r2_4(state, contract):
    out = ORIG["eval_entry"](state, contract)
    preds, info = compute_predicates_r2_4(state, contract)
    out["a1_evidence_state"] = info["a1_evidence_state"]
    out["consumption_evidence_conflict"] = info["consumption_evidence_conflict"]
    out["consumption_state_rule_version"] = "R2.4_COMMON_V1"
    out["not_consumed_output_forbidden"] = True
    return out


def install_r2_5_patch(base):
    """격리된 R2.3 모듈의 계산 함수를 R2.4 구현으로 교체한다(R2.3 파일 자체는 무변경)."""
    global BASE
    BASE = base
    ORIG["compute"] = base.compute_predicates_r2_3
    ORIG["derive"] = base.derive_consumption_state
    ORIG["eval_entry"] = base.evaluate_entry_state_r2_3
    ORIG["eval_consumption"] = base.evaluate_consumption_eligibility_r2_3
    ORIG["eval_dispatch"] = base.evaluate_dispatch_eligibility_r2_3
    ORIG["binding_match"] = base._binding_match
    ORIG["classify_es04"] = base._classify_es04
    ORIG["consume_to_s07"] = base.consume_to_s07
    ORIG["connected_normal"] = base.run_connected_normal_path
    base.compute_predicates_r2_3 = compute_predicates_r2_4
    base.derive_consumption_state = derive_consumption_state_r2_4
    base.evaluate_entry_state_r2_3 = evaluate_entry_state_r2_4
    base.evaluate_consumption_eligibility_r2_3 = evaluate_consumption_eligibility_r2_4
    base.evaluate_dispatch_eligibility_r2_3 = evaluate_dispatch_eligibility_r2_4
    base.run_connected_normal_path = lambda ctx: run_connected_normal_path_r2_5(ctx)
    base.run_connected_blocked_variant = lambda ctx, variant: run_connected_blocked_variant_r2_4(ctx, variant)


# ----------------------------------------------------------------- connected path (N02/N03)
def _ev_summary(r):
    return {"matched_rule_id": r.get("matched_rule_id"), "derived_state": r.get("derived_state"), "decision": r.get("decision"),
            "blocked": r.get("blocked"), "first_entry_confirmed": r.get("first_entry_confirmed"),
            "consumption_binding_confirmed": r.get("consumption_binding_confirmed"),
            "consumption_state": r.get("consumption_state"), "consumption_state_basis": r.get("consumption_state_basis"),
            "consumption_state_qualifiers": r.get("consumption_state_qualifiers"),
            "consumption_evidence_conflict": r.get("consumption_evidence_conflict"),
            "eol_creation_allowed": r.get("eol_creation_allowed"), "s05_allowed": r.get("s05_allowed")}


def _s08_state_from_r2_4(path_state, fx, current_run_override=None):
    s = copy.deepcopy(path_state)
    s["evaluation_point"] = "S08_ENTRY"
    s["current_run"] = copy.deepcopy(current_run_override or fx["current_run_s08"])
    s["common_repo"] = copy.deepcopy(fx["common_repo_after_s07"])
    s["hsa_record"] = copy.deepcopy(fx["hsa_record_s08"])
    s["hsa_registry"] = copy.deepcopy(fx["hsa_registry_s08"])
    s["context"]["bound_a1_ref"] = fx["context"]["bound_a1_ref"]
    s.pop("atoms", None)
    return s


def verify_request_identity_chain(state):
    """HSA-P1 → S05 CRR → S06 CRO·소비 → S07 A1 → S08 재검증 대상 동일성."""
    chain = state.get("consumption_request_chain") if isinstance(state.get("consumption_request_chain"), dict) else {}
    keys = ["HSA_P1_PRE_ASSIGNED", "S05_CRR", "S06_CRO_CONSUMPTION", "S07_A1"]
    vals = [chain.get(k) for k in keys]
    eff = state.get("effects") if isinstance(state.get("effects"), dict) else {}
    b = eff.get("consumption_binding")
    if isinstance(b, dict) and "consumption_request_id" in b:
        keys.append("S08_REVALIDATION_TARGET")
        vals.append(b.get("consumption_request_id"))
    hsa = state.get("hsa_record") if isinstance(state.get("hsa_record"), dict) else {}
    hsa_req = hsa.get("pre_assigned_consumption_request_id")
    ok = (len(vals) in (4, 5) and all(_nonempty_str(v) for v in vals) and len(set(vals)) == 1
          and (not _nonempty_str(hsa_req) or hsa_req == vals[0]))
    out_chain = dict(chain)
    if "S08_REVALIDATION_TARGET" in keys:
        out_chain["S08_REVALIDATION_TARGET"] = vals[-1]
    return {"verified": bool(ok), "keys": keys, "values": vals, "chain": out_chain,
            "hsa_record_request_id": hsa_req if _nonempty_str(hsa_req) else None}


def cp02_evidence_complete(step, prev_output_sha=None):
    missing = []
    if not isinstance(step, dict):
        return False, ["cp02_step_missing"]
    for f in ("input_state_sha256", "output_state_sha256", "decision_evidence_sha256"):
        if not step.get(f):
            missing.append("missing:" + f)
    if prev_output_sha is not None and step.get("input_state_sha256") != prev_output_sha:
        missing.append("input_pin_not_linked_to_previous_output")
    ev = step.get("evaluated") if isinstance(step.get("evaluated"), dict) else {}
    rec = ev.get("decision_evidence")
    if not isinstance(rec, dict):
        missing.append("missing:decision_evidence_record")
    else:
        for k in CP02_DECISION_REQUIRED_KEYS:
            if k not in rec:
                missing.append("missing:decision_evidence." + k)
        if rec.get("input_state_sha256") != step.get("input_state_sha256"):
            missing.append("decision_evidence_input_pin_mismatch")
        if canonical_sha(rec) != step.get("decision_evidence_sha256"):
            missing.append("decision_evidence_pin_mismatch")
    return (len(missing) == 0), missing


def _prefix_options(options):
    o = dict(options or {})
    return {
        "es04_override": o.get("es04_override"),
        "binding_request_override": o.get("binding_request_override"),
        "a1_request_override": o.get("a1_request_override"),
        "binding_approval_override": o.get("binding_approval_override"),
        "pin_mode": o.get("pin_mode"),
    }


def _run_connected_prefix_cp01_cp05_impl(ctx, fx, options=None):
    """N02: 정상·실패 경로 공통 CP-01~05 상태 전이 함수(소비 상태를 만드는 유일한 코드).
    R2.5: 이 구현은 run_connected_prefix_cp01_cp05() 래퍼를 통해서만 호출한다(호출 횟수 계수·소비 경계 도출)."""
    opts = _prefix_options(options)
    n01 = ctx["n01"]
    elig_view = ctx.get("elig_view") or ctx["elig_view_r23"]
    n04 = ctx["n04"]
    state = copy.deepcopy(fx["state_s04_entry_initial"])
    trans = dict(ZERO_SYNTH)
    ext = dict(ZERO_EXTERNAL)
    steps = []
    res = {"steps": steps, "transitions": trans, "external": ext, "prefix_passed": False, "terminated_at": None,
           "consumption_eligible": None, "request_identity_chain": {}, "request_identity_chain_verified": False,
           "request_identity_mismatch": False, "cp02_evidence_complete": False, "cp02_evidence_missing": [],
           "state_after_cp05": None, "failed_reason": None, "evaluation_mode": "CONNECTED_END_TO_END_FAILURE_PATH"}

    def record(step, step_id, stage, transition, in_sha, out_sha, linked, detail, passed, dec_sha=None):
        steps.append({"step": step, "step_id": step_id, "stage": stage, "transition": transition,
                      "input_state_sha256": in_sha, "output_state_sha256": out_sha,
                      "decision_evidence_sha256": dec_sha, "linked_from_previous": bool(linked),
                      "evaluated": detail, "passed": bool(passed),
                      "synthetic_state_transitions": dict(trans), "external_side_effects_actual": dict(ext)})

    # ---------------- CP-01
    before = canonical_sha(state)
    r1 = evaluate_entry_state_r2_4(copy.deepcopy(state), n01)
    p1 = (r1["derived_state"] == "FIRST_ENTRY_CONFIRMED" and r1["decision"] == "PROCEED_FIRST_CONSUMPTION" and r1["s05_allowed"] is True)
    after = canonical_sha(state)
    dec1 = canonical_sha({"CP-01": _ev_summary(r1)})
    record(1, "CP-01", "S04_ENTRY", "ENTRY_GATE_PASSED", before, after, True, _ev_summary(r1), p1, dec1)
    if not p1:
        res["terminated_at"] = "CP-01"
        res["failed_reason"] = "CP01_NOT_FIRST_ENTRY"
        res["consumption_eligible"] = False
        res["state_after_failure"] = copy.deepcopy(state)
        return res
    prev_after = after

    # ---------------- CP-02 (입력 핀 · 판정 근거 핀 · 출력 핀)
    before = canonical_sha(state)
    es04 = copy.deepcopy(fx["es04_all_pass"])
    if opts["es04_override"]:
        for k, v in opts["es04_override"].items():
            es04[k] = copy.deepcopy(v)
    elig_state = {"evaluation_type": "S04_CONSUMPTION_ELIGIBILITY", "credential_issued": True,
                  "first_entry_confirmed": r1["first_entry_confirmed"], "es04_evidence": es04,
                  "atoms": copy.deepcopy(fx["consumption_eligible_atoms_true"])}
    e2 = evaluate_consumption_eligibility_r2_4(elig_state, elig_view, n04)
    res["consumption_eligible"] = e2["CONSUMPTION_ELIGIBLE"]
    p2 = (e2["CONSUMPTION_ELIGIBLE"] is True and e2["POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED"] is True
          and e2["INVALID_ATOM_TYPE"] is False)
    cp02_decision = {
        "evaluation_type": "S04_CONSUMPTION_ELIGIBILITY",
        "input_state_sha256": before,
        "credential_issued": e2["credential_issued"],
        "first_entry_confirmed": elig_state["first_entry_confirmed"],
        "es04_states": e2["es04_states"],
        "es04_present_states": e2["es04_present_states"],
        "POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED": e2["POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED"],
        "CONSUMPTION_ELIGIBLE": e2["CONSUMPTION_ELIGIBLE"],
        "reason_codes": e2["reason_codes"],
        "atom_type_rule": e2["atom_type_rule"],
    }
    pin_dec = canonical_sha(cp02_decision)
    state["decision_trace"] = {"CP-02": {"evaluation_type": "S04_CONSUMPTION_ELIGIBILITY", "input_state_sha256": before,
                                         "decision_evidence_sha256": pin_dec, "CONSUMPTION_ELIGIBLE": e2["CONSUMPTION_ELIGIBLE"],
                                         "POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED": e2["POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED"]}}
    after = canonical_sha(state)
    detail2 = {"POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED": e2["POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED"],
               "CONSUMPTION_ELIGIBLE": e2["CONSUMPTION_ELIGIBLE"], "reason_codes": e2["reason_codes"],
               "es04_states": e2["es04_states"], "decision_evidence_sha256": pin_dec, "decision_evidence": cp02_decision,
               "state_unchanged_except_decision_trace": True}
    in_pin, out_pin, dec_pin = before, after, pin_dec
    pmode = opts["pin_mode"]
    if pmode == "omit_input_pin":
        in_pin = None
    elif pmode == "omit_output_pin":
        out_pin = None
    elif pmode == "omit_decision_basis":
        dec_pin = None
        detail2.pop("decision_evidence", None)
        detail2["decision_evidence_sha256"] = None
    record(2, "CP-02", "S04_G1a/S04_G1b", "CONSUMPTION_ELIGIBLE", in_pin, out_pin, True, detail2, p2, dec_pin)
    ok_cp02, miss_cp02 = cp02_evidence_complete(steps[-1], prev_after)
    res["cp02_evidence_complete"] = ok_cp02
    res["cp02_evidence_missing"] = miss_cp02
    if not p2:
        res["terminated_at"] = "CP-02"
        res["failed_reason"] = "CONSUMPTION_NOT_ELIGIBLE:" + ",".join(e2["reason_codes"])
        res["state_after_failure"] = copy.deepcopy(state)
        return res
    prev_after = after

    # ---------------- CP-03 synthetic CRR (요청 신원은 HSA-P1 사전 지정 값에서 생성)
    before = canonical_sha(state)
    hsa = state.get("hsa_record") if isinstance(state.get("hsa_record"), dict) else {}
    req = hsa.get("pre_assigned_consumption_request_id")
    if not _nonempty_str(req):
        record(3, "CP-03", "S05_CRR", "SYNTHETIC_CRR_CREATED", before, before, before == prev_after,
               {"reason": "HSA_P1_PRE_ASSIGNED_REQUEST_ID_MISSING"}, False, None)
        res["terminated_at"] = "CP-03"
        res["failed_reason"] = "REQUEST_IDENTITY_MISSING_AT_HSA_P1"
        res["request_identity_mismatch"] = True
        res["state_after_failure"] = copy.deepcopy(state)
        return res
    ctx_ = state.get("context") or {}
    state["s05_crr_record"] = {"crr_id": "crr-0001-synth", "approval_record_id": ctx_.get("approval_record_id"),
                               "execution_id": ctx_.get("execution_id"), "consumption_request_id": req,
                               "request_seq": hsa.get("request_seq")}
    state["consumption_request_chain"] = {"HSA_P1_PRE_ASSIGNED": req, "S05_CRR": req}
    state["effects"]["crr_present"] = True
    trans["crr_created"] += 1
    after = canonical_sha(state)
    dec3 = canonical_sha({"CP-03": state["s05_crr_record"]})
    record(3, "CP-03", "S05_CRR", "SYNTHETIC_CRR_CREATED", before, after, before == prev_after,
           {"crr_request_id": req, "s05_crr_record": state["s05_crr_record"]}, True, dec3)
    prev_after = after

    # ---------------- CP-04 synthetic consumption (CRR 요청 == 소비 결합 요청)
    before = canonical_sha(state)
    b = copy.deepcopy(fx["consumption_binding_after_s06"])
    if opts["binding_request_override"] is not None:
        b["consumption_request_id"] = opts["binding_request_override"]
    if opts["binding_approval_override"] is not None:
        b["approval_record_id"] = opts["binding_approval_override"]
    crr_req = state["s05_crr_record"]["consumption_request_id"]
    mismatches = []
    if b.get("consumption_request_id") != crr_req:
        mismatches.append("consumption_request_id")
    if b.get("approval_record_id") != ctx_.get("approval_record_id"):
        mismatches.append("approval_record_id")
    if b.get("execution_id") != ctx_.get("execution_id"):
        mismatches.append("execution_id")
    if not _is_int(b.get("a1_anchor_seq")):
        mismatches.append("a1_anchor_seq")
    if not _nonempty_str(b.get("cro_record_sha256")):
        mismatches.append("cro_record_sha256")
    if mismatches:
        record(4, "CP-04", "S06_CONSUMPTION_CONFIRMED", "CONSUMPTION_CONFIRMED", before, before, before == prev_after,
               {"request_identity_mismatch": True, "mismatches": mismatches, "expected_request_id": crr_req,
                "actual_request_id": b.get("consumption_request_id")}, False, None)
        res["terminated_at"] = "CP-04"
        res["failed_reason"] = "REQUEST_IDENTITY_MISMATCH"
        res["request_identity_mismatch"] = True
        res["request_identity_chain"] = dict(state["consumption_request_chain"], S06_CRO_CONSUMPTION=b.get("consumption_request_id"))
        res["state_after_failure"] = copy.deepcopy(state)
        return res
    state["effects"]["cro_present"] = True
    state["effects"]["consumption_record_present"] = True
    state["effects"]["consumption_binding"] = b
    state["consumption_request_chain"]["S06_CRO_CONSUMPTION"] = b["consumption_request_id"]
    trans["approval_consumed"] += 1
    after = canonical_sha(state)
    dec4 = canonical_sha({"CP-04": state["effects"]["consumption_binding"]})
    record(4, "CP-04", "S06_CONSUMPTION_CONFIRMED", "CONSUMPTION_CONFIRMED", before, after, before == prev_after,
           {"effects_cro_present": True, "effects_consumption_record_present": True,
            "consumption_binding": state["effects"]["consumption_binding"], "crr_request_id": crr_req}, True, dec4)
    prev_after = after

    # ---------------- CP-05 synthetic A1 (결합 요청 == CP-04 소비 결합 요청)
    before = canonical_sha(state)
    a1 = copy.deepcopy(fx["a1_anchor_record_after_s07"])
    if opts["a1_request_override"] is not None:
        a1["bound_consumption_request_id"] = opts["a1_request_override"]
    cons_req = state["effects"]["consumption_binding"]["consumption_request_id"]
    amis = []
    if a1.get("anchor_kind") != "A1_CONSUMPTION_OWNERSHIP":
        amis.append("anchor_kind")
    if a1.get("bound_consumption_request_id") != cons_req:
        amis.append("bound_consumption_request_id")
    if a1.get("bound_approval_record_id") != ctx_.get("approval_record_id"):
        amis.append("bound_approval_record_id")
    if a1.get("references_execution_id") != ctx_.get("execution_id"):
        amis.append("references_execution_id")
    if amis:
        record(5, "CP-05", "S07_A1_FIXED", "A1_FIXED", before, before, before == prev_after,
               {"request_identity_mismatch": True, "mismatches": amis, "expected_request_id": cons_req,
                "actual_request_id": a1.get("bound_consumption_request_id")}, False, None)
        res["terminated_at"] = "CP-05"
        res["failed_reason"] = "REQUEST_IDENTITY_MISMATCH"
        res["request_identity_mismatch"] = True
        res["request_identity_chain"] = dict(state["consumption_request_chain"], S07_A1=a1.get("bound_consumption_request_id"))
        # R2.5 N01: CP-04에서 이미 확정된 소비 상태를 실패 결과에 보존한다(소비 이전으로 되돌리지 않는다).
        res["state_after_failure"] = copy.deepcopy(state)
        res["effects_at_failure"] = copy.deepcopy(state.get("effects"))
        return res
    state["effects"]["a1_present"] = True
    state["anchors"]["records"].append(a1)
    state["consumption_request_chain"]["S07_A1"] = a1["bound_consumption_request_id"]
    trans["a1_fixed"] += 1
    after = canonical_sha(state)
    dec5 = canonical_sha({"CP-05": a1})
    record(5, "CP-05", "S07_A1_FIXED", "A1_FIXED", before, after, before == prev_after,
           {"effects_a1_present": True, "anchor_appended": a1}, True, dec5)
    res["prefix_passed"] = True
    res["state_after_cp05"] = state
    res["request_identity_chain"] = dict(state["consumption_request_chain"])
    res["request_identity_chain_verified"] = verify_request_identity_chain(state)["verified"]
    return res


def run_connected_prefix_cp01_cp05(ctx, fx, options=None):
    """N01/N03: 공통 CP-01~05 접두의 유일한 진입점. 호출 횟수를 계수하고,
    성공·실패 어느 쪽이든 실제 전이 카운터와 합성 상태에서 소비 경계를 도출한다."""
    PREFIX_CALL_COUNTER["count"] += 1
    PREFIX_INVOCATION_SEQ["count"] += 1
    inv_id = "PREFIX-INV-%04d" % PREFIX_INVOCATION_SEQ["count"]
    res = _run_connected_prefix_cp01_cp05_impl(ctx, fx, options)
    res["invocation_id"] = inv_id
    if res.get("prefix_passed"):
        state_after = res.get("state_after_cp05")
    else:
        state_after = res.get("state_after_failure")
    if state_after is None:
        state_after = copy.deepcopy(fx["state_s04_entry_initial"])
    outcome = derive_prefix_consumption_outcome(ctx, res.get("terminated_at"), res["transitions"],
                                                 bool(res.get("prefix_passed")), state_after)
    res["consumption_outcome"] = outcome["consumption_outcome"]
    res["consumption_state"] = outcome["consumption_state"]
    res["consumption_state_basis"] = outcome["consumption_state_basis"]
    res["consumption_state_qualifiers"] = outcome["consumption_state_qualifiers"]
    res["consumption_state_rule_version"] = outcome["rule_version"]
    res["consumption_preserved"] = outcome["consumption_preserved"]
    res["common_decision_table_used"] = outcome["common_decision_table_used"]
    res["blocked"] = outcome["blocked"]
    res["approval_reuse"] = outcome["approval_reuse"]
    res["auto_reconsume"] = outcome["auto_reconsume"]
    res["auto_resume"] = outcome["auto_resume"]
    res["prefix_outcome_rule_version"] = outcome["rule_version"]
    return res


def run_connected_normal_path_r2_5(ctx, variant=None, prefix=None):
    """N03 정상 경로(CP-06~10). prefix를 인계받으면 공통 CP-01~05를 다시 실행하지 않는다.
    CP-02 핀·요청 사슬이 불완전하면 all_pass=false. blocked는 호출자가 계산 결과에서 파생한다."""
    fx = ctx["fixtures"]["fixture-connected-normal-path.json"]
    elig_view = ctx.get("elig_view") or ctx["elig_view_r23"]
    opts = dict(variant or {})
    calls_before = PREFIX_CALL_COUNTER["count"]
    if prefix is None:
        prefix = run_connected_prefix_cp01_cp05(ctx, fx, opts)
        prefix_source = "COMPUTED_WITHIN_NORMAL_PATH"
    else:
        prefix_source = "HANDED_OFF_FROM_BRANCH_PREFIX"
    prefix_calls = PREFIX_CALL_COUNTER["count"] - calls_before
    steps = prefix["steps"]
    trans = prefix["transitions"]
    ext = prefix["external"]
    cp05_out_pin = steps[-1]["output_state_sha256"] if steps else None
    out = {"steps": steps, "transitions": trans, "external": ext, "all_pass": False,
           "prefix_passed": prefix["prefix_passed"], "terminated_at": prefix["terminated_at"],
           "failed_reason": prefix["failed_reason"],
           "request_identity_chain": prefix["request_identity_chain"],
           "request_identity_chain_verified": prefix.get("request_identity_chain_verified"),
           "request_identity_mismatch": bool(prefix.get("request_identity_mismatch")),
           "cp02_evidence_complete": prefix["cp02_evidence_complete"],
           "cp02_evidence_missing": prefix.get("cp02_evidence_missing", []),
           "connected_evidence_complete": False, "full_normal_reachability": False,
           "evaluation_mode": "CONNECTED_END_TO_END_FAILURE_PATH",
           "common_prefix_invocation_count": prefix_calls,
           "prefix_source": prefix_source,
           "prefix_invocation_id": prefix.get("invocation_id"),
           "cp05_output_state_pin": cp05_out_pin,
           "cp05_step_identity": {s["step_id"]: s["output_state_sha256"] for s in steps if s["step_id"] == "CP-05"},
           "consumption_outcome": prefix.get("consumption_outcome"),
           "consumption_state_from_prefix": prefix.get("consumption_state"),
           "consumption_preserved_from_prefix": prefix.get("consumption_preserved")}
    if not prefix["prefix_passed"]:
        return out
    state = prefix["state_after_cp05"]
    prev_after = steps[-1]["output_state_sha256"]

    def record(step, step_id, stage, transition, in_sha, out_sha, linked, detail, passed, dec_sha=None):
        steps.append({"step": step, "step_id": step_id, "stage": stage, "transition": transition,
                      "input_state_sha256": in_sha, "output_state_sha256": out_sha,
                      "decision_evidence_sha256": dec_sha, "linked_from_previous": bool(linked),
                      "evaluated": detail, "passed": bool(passed),
                      "synthetic_state_transitions": dict(trans), "external_side_effects_actual": dict(ext)})

    # ---------------- CP-06 S08 entry + 요청 신원 사슬 확인
    before = canonical_sha(state)
    out["cp06_input_state_pin"] = before
    out["cp06_input_equals_cp05_output"] = bool(before == cp05_out_pin)
    s08 = _s08_state_from_r2_4(state, fx, opts.get("s08_run_override"))
    chain_check = verify_request_identity_chain(s08)
    r6 = evaluate_entry_state_r2_4(copy.deepcopy(s08), ctx["n01"])
    p6 = (r6["derived_state"] == "PHASE2_FIRST_ENTRY_CONFIRMED" and r6["decision"] == "PROCEED_FIRST_PHASE2"
          and r6["eol_creation_allowed"] is True and r6["consumption_binding_confirmed"] is True
          and chain_check["verified"] is True)
    after = canonical_sha(s08)
    dec6 = canonical_sha({"CP-06": _ev_summary(r6), "request_identity_chain": chain_check["chain"]})
    detail6 = dict(_ev_summary(r6))
    detail6["request_identity_chain_check"] = chain_check
    record(6, "CP-06", "S08_ENTRY", "PHASE2_ENTRY_GATE_PASSED", before, after, before == prev_after, detail6, p6, dec6)
    prev_after = after
    state = s08
    out["s08_result"] = _ev_summary(r6)
    out["request_identity_chain"] = chain_check["chain"]
    out["request_identity_chain_verified"] = chain_check["verified"]
    if not p6:
        out["terminated_at"] = "CP-06"
        return out

    # ---------------- CP-07 dispatch eligibility (엄격 boolean)
    before = canonical_sha(state)
    atoms = copy.deepcopy(fx["phase2_atoms_true"])
    if opts.get("s08_run_override"):
        state["current_run"] = copy.deepcopy(opts["s08_run_override"])
    if opts.get("phase2_atom_override"):
        atom, val = opts["phase2_atom_override"]
        atoms[atom] = val
    state["atoms"] = atoms
    after = canonical_sha(state)
    d7 = evaluate_dispatch_eligibility_r2_4(state, elig_view, r6)
    p7 = d7["DISPATCH_ELIGIBLE"] is True
    dec7 = canonical_sha({"CP-07": {"DISPATCH_ELIGIBLE": d7["DISPATCH_ELIGIBLE"], "atom_status": d7["atom_status"]}})
    record(7, "CP-07", "S08_DISPATCH_ELIGIBILITY", "DISPATCH_ELIGIBLE", before, after, before == prev_after,
           {"DISPATCH_ELIGIBLE": d7["DISPATCH_ELIGIBLE"], "INVALID_ATOM_TYPE": d7["INVALID_ATOM_TYPE"],
            "atoms_total": d7["atoms_total"], "false_atoms": d7["false_atoms"], "missing_atoms": d7["missing_atoms"],
            "unknown_atoms": d7["unknown_atoms"], "invalid_type_atoms": d7["invalid_type_atoms"]}, p7, dec7)
    prev_after = after
    out["dispatch"] = d7
    if not p7:
        out["terminated_at"] = "CP-07"
        out["blocked_at"] = "S08_DISPATCH_ELIGIBILITY"
        out["connected_evidence_complete"] = bool(prefix["cp02_evidence_complete"])
        return out

    # ---------------- CP-08 synthetic EOL
    before = canonical_sha(state)
    state["effects"]["eol_present"] = True
    trans["eol_created"] += 1
    after = canonical_sha(state)
    record(8, "CP-08", "S09_EOL_CREATED", "EOL_CREATED", before, after, before == prev_after,
           {"effects_eol_present": True}, True, canonical_sha({"CP-08": True}))
    prev_after = after

    # ---------------- CP-09 first candidate dispatch
    before = canonical_sha(state)
    state["effects"]["dispatch_record_present"] = True
    trans["candidate1_dispatched"] += 1
    after = canonical_sha(state)
    record(9, "CP-09", "FIRST_CANDIDATE_DISPATCH", "FIRST_DISPATCH_REACHED", before, after, before == prev_after,
           {"effects_dispatch_record_present": True}, True, canonical_sha({"CP-09": True}))
    prev_after = after

    # ---------------- CP-10 post-dispatch reentry check
    r10 = evaluate_entry_state_r2_4(copy.deepcopy(state), ctx["n01"])
    p10 = (r10["derived_state"] == "EFFECT_CONFIRMED_NOT_FIRST_ENTRY" and r10["decision"] == "BLOCKED_NO_REENTRY")
    record(10, "CP-10", "POST_DISPATCH_REENTRY_CHECK", "REENTRY_BLOCKED_AFTER_EFFECT", prev_after, prev_after, True,
           _ev_summary(r10), p10, canonical_sha({"CP-10": r10["matched_rule_id"]}))

    pins_ok = all(bool(s.get("input_state_sha256")) and bool(s.get("output_state_sha256")) for s in steps)
    linked_ok = all(s["linked_from_previous"] for s in steps[1:])
    evidence_complete = bool(prefix["cp02_evidence_complete"] and pins_ok and linked_ok and all(s["passed"] for s in steps))
    all_pass = bool(evidence_complete and trans == REQUIRED_SYNTH and all(v == 0 for v in ext.values()) and p10)
    out["connected_evidence_complete"] = evidence_complete
    out["full_normal_reachability"] = all_pass
    out["all_pass"] = all_pass
    out["required_state_transitions"] = {
        "ENTRY_GATE_PASSED": bool(steps[0]["passed"]),
        "CONSUMPTION_ELIGIBLE": bool(steps[1]["passed"]) and bool(prefix["cp02_evidence_complete"]),
        "CONSUMPTION_CONFIRMED": bool(steps[3]["passed"]),
        "DISPATCH_ELIGIBLE": bool(steps[6]["passed"]),
        "EOL_CREATED": bool(steps[7]["passed"]),
        "FIRST_DISPATCH_REACHED": bool(steps[8]["passed"]),
    }
    out["post_dispatch_reentry"] = _ev_summary(r10)
    return out


def run_connected_failure_branch(ctx, branch, options=None):
    """N01/N03: 실패 분기도 공통 CP-01~05 접두를 분기당 정확히 1회 실행하고,
    결과 상태·소비 경계는 접두의 계산값에서 파생한다. blocked는 고정값이 아니다."""
    fx = ctx["fixtures"]["fixture-connected-normal-path.json"]
    elig_view = ctx.get("elig_view") or ctx["elig_view_r23"]
    opts = dict(options or {})
    if branch == "es04_fail_at_cp02":
        opts["es04_override"] = {"ES04-03": {"present": True, "readable": True, "binding_matches": True, "verdict": "FAIL", "fresh": True}}
    if branch == "cp05_a1_request_mismatch":
        opts["a1_request_override"] = opts.get("a1_request_override") or "CRQ-002"
    if branch == "cp04_binding_request_mismatch":
        opts["binding_request_override"] = opts.get("binding_request_override") or "CRQ-002"
        opts["a1_request_override"] = opts.get("a1_request_override") or "CRQ-002"
    calls_before = PREFIX_CALL_COUNTER["count"]
    prefix = run_connected_prefix_cp01_cp05(ctx, fx, opts)
    branch_prefix_calls = PREFIX_CALL_COUNTER["count"] - calls_before
    out = {"branch": branch, "steps": prefix["steps"], "transitions": prefix["transitions"], "external": prefix["external"],
           "prefix_passed": prefix["prefix_passed"], "terminated_at": prefix["terminated_at"],
           "failed_reason": prefix["failed_reason"], "blocked": None, "blocked_at": None,
           "consumption_eligible": prefix["consumption_eligible"],
           "consumption_outcome": prefix.get("consumption_outcome"),
           "consumption_state": prefix.get("consumption_state"),
           "consumption_state_basis": prefix.get("consumption_state_basis"),
           "consumption_state_qualifiers": prefix.get("consumption_state_qualifiers"),
           "common_decision_table_used": prefix.get("common_decision_table_used"),
           "consumption_preserved": bool(prefix.get("consumption_preserved")),
           "approval_reuse": prefix.get("approval_reuse"), "auto_reconsume": prefix.get("auto_reconsume"),
           "auto_resume": prefix.get("auto_resume"),
           "prefix_invocation_id": prefix.get("invocation_id"),
           "common_prefix_invocation_count": branch_prefix_calls,
           "cp05_output_state_pin": (prefix["steps"][-1]["output_state_sha256"] if prefix["steps"] else None),
           "DISPATCH_ELIGIBLE": None,
           "request_identity_mismatch": bool(prefix.get("request_identity_mismatch")),
           "request_identity_chain": prefix["request_identity_chain"],
           "cp02_evidence_complete": prefix["cp02_evidence_complete"],
           "evaluation_mode": "CONNECTED_END_TO_END_FAILURE_PATH",
           "unit_test_classification": "CONNECTED_END_TO_END_FAILURE_PATH"}
    if not prefix["prefix_passed"]:
        out["blocked"] = bool(prefix.get("blocked"))
        out["blocked_at"] = prefix["terminated_at"]
        out["blocked_derived_from"] = "COMPUTED_PREFIX_OUTCOME(prefix_passed=false, consumption_outcome=%s)" % prefix.get("consumption_outcome")
        return out
    state = prefix["state_after_cp05"]
    trans = out["transitions"]
    if branch in ("s08_normal",):
        # N03: 같은 접두 결과를 그대로 인계한다(공통 CP-01~05 재실행 없음).
        calls_before_s08 = PREFIX_CALL_COUNTER["count"]
        s08 = run_connected_normal_path_r2_5(ctx, prefix=prefix)
        s08_prefix_calls = PREFIX_CALL_COUNTER["count"] - calls_before_s08
        out["s08"] = s08
        dispatch_eligible = (s08.get("dispatch") or {}).get("DISPATCH_ELIGIBLE")
        blocked = not bool(s08.get("all_pass") is True and dispatch_eligible is True)
        out["blocked"] = bool(blocked)
        out["blocked_at"] = None if not blocked else (s08.get("terminated_at") or "S08_PATH_INCOMPLETE")
        out["blocked_derived_from"] = "COMPUTED_NORMAL_PATH(all_pass=%s, DISPATCH_ELIGIBLE=%s)" % (s08.get("all_pass"), dispatch_eligible)
        out["DISPATCH_ELIGIBLE"] = dispatch_eligible
        out["consumption_state"] = (s08.get("s08_result") or {}).get("consumption_state")
        out["consumption_state_basis"] = (s08.get("s08_result") or {}).get("consumption_state_basis")
        out["consumption_state_qualifiers"] = (s08.get("s08_result") or {}).get("consumption_state_qualifiers")
        out["consumption_preserved"] = str(out["consumption_state"]).startswith("CONSUMED_CONFIRMED")
        out["consumption_outcome"] = s08.get("consumption_outcome") or prefix.get("consumption_outcome")
        out["normal_path_prefix_invocation_count"] = s08_prefix_calls
        out["normal_path_prefix_source"] = s08.get("prefix_source")
        out["cp05_output_state_pin"] = s08.get("cp05_output_state_pin")
        out["cp06_input_state_pin"] = s08.get("cp06_input_state_pin")
        out["cp06_input_equals_cp05_output"] = s08.get("cp06_input_equals_cp05_output")
        out["transitions"] = s08["transitions"]
        out["steps"] = s08["steps"]
        out["all_pass"] = s08.get("all_pass")
        return out
    if branch == "s08_run_identity_mismatch":
        s08 = _s08_state_from_r2_4(state, fx, current_run_override={"run_id": "R-200", "run_attempt": 2})
        chain = verify_request_identity_chain(s08)
        r = evaluate_entry_state_r2_4(copy.deepcopy(s08), ctx["n01"])
        out.update({"blocked": r["blocked"], "rule": r["matched_rule_id"], "matched_rule_id": r["matched_rule_id"],
                    "derived_state": r["derived_state"], "consumption_state": r["consumption_state"],
                    "consumption_state_basis": r["consumption_state_basis"],
                    "consumption_state_qualifiers": r["consumption_state_qualifiers"],
                    "consumption_preserved": str(r["consumption_state"]).startswith("CONSUMED_CONFIRMED"),
                    "request_identity_chain_verified": chain["verified"], "request_identity_chain": chain["chain"],
                    "blocked_at": "S08_ENTRY", "reuse_state": r["reuse_state"], "auto_resume_state": r["auto_resume_state"]})
        out["consumption_state_rule_version"] = r.get("consumption_state_rule_version")
        out["consumption_outcome"] = prefix.get("consumption_outcome")
        out["blocked_derived_from"] = "COMPUTED_S08_ENTRY_STATE(decision=%s)" % r["decision"]
        return out
    if branch == "s08_revalidation_fail":
        s08 = _s08_state_from_r2_4(state, fx)
        chain = verify_request_identity_chain(s08)
        r = evaluate_entry_state_r2_4(copy.deepcopy(s08), ctx["n01"])
        atoms = copy.deepcopy(fx["phase2_atoms_true"])
        atoms["CURRENT_EXECUTION_ENVIRONMENT_REVALIDATED"] = False
        s08["atoms"] = atoms
        d = evaluate_dispatch_eligibility_r2_4(s08, elig_view, r)
        blocked = d["DISPATCH_ELIGIBLE"] is not True
        out.update({"blocked": blocked, "blocked_at": "S08_DISPATCH_ELIGIBILITY" if blocked else None,
                    "DISPATCH_ELIGIBLE": d["DISPATCH_ELIGIBLE"], "false_atoms": d["false_atoms"],
                    "missing_atoms": d["missing_atoms"], "invalid_type_atoms": d["invalid_type_atoms"],
                    "consumption_state": r["consumption_state"], "consumption_state_basis": r["consumption_state_basis"],
                    "consumption_state_qualifiers": r["consumption_state_qualifiers"],
                    "consumption_preserved": str(r["consumption_state"]).startswith("CONSUMED_CONFIRMED"),
                    "request_identity_chain_verified": chain["verified"], "request_identity_chain": chain["chain"],
                    "s08_entry_decision": r["decision"], "reuse_state": r["reuse_state"],
                    "auto_resume_state": r["auto_resume_state"]})
        out["consumption_state_rule_version"] = r.get("consumption_state_rule_version")
        out["consumption_outcome"] = prefix.get("consumption_outcome")
        out["blocked_derived_from"] = "COMPUTED_DISPATCH_ELIGIBILITY(DISPATCH_ELIGIBLE=%s)" % d["DISPATCH_ELIGIBLE"]
        return out
    raise ValueError("unknown branch " + str(branch))


def run_connected_blocked_variant_r2_4(ctx, variant):
    """R5-CE-06 호환 변형: 공통 접두(run_connected_prefix_cp01_cp05)를 거쳐 소비 확정 후 차단/보존을 확인한다."""
    vtype = variant.get("type")
    if vtype == "entry_state_literal":
        st = copy.deepcopy(ctx["r4_inputs"][variant["input_ref"]]["input_state"])
        r = evaluate_entry_state_r2_4(st, ctx["n01"])
        return {"blocked": r["blocked"], "rule": r["matched_rule_id"], "matched_rule_id": r["matched_rule_id"],
                "derived_state": r["derived_state"], "consumption_state": r["consumption_state"],
                "consumption_state_basis": r["consumption_state_basis"],
                "consumption_state_qualifiers": r["consumption_state_qualifiers"],
                "consumption_evidence_conflict": r["consumption_evidence_conflict"],
                "synthetic_state_transitions": dict(ZERO_SYNTH), "auto_reconsume": 0, "auto_resume": 0,
                "consumption_preserved": str(r["consumption_state"]).startswith("CONSUMED_CONFIRMED"),
                "evaluation_mode": "PRECONSUMED_FIXTURE_UNIT_TEST"}
    if vtype == "run_attempt_mismatch_at_s08":
        b = run_connected_failure_branch(ctx, "s08_run_identity_mismatch")
        return {"blocked": b["blocked"], "rule": b["rule"], "matched_rule_id": b["matched_rule_id"],
                "derived_state": b["derived_state"], "consumption_state": b["consumption_state"],
                "consumption_state_basis": b["consumption_state_basis"],
                "consumption_state_qualifiers": b.get("consumption_state_qualifiers"),
                "synthetic_state_transitions": dict(b["transitions"]), "auto_reconsume": 0, "auto_resume": 0,
                "consumption_preserved": b["consumption_preserved"],
                "evaluation_mode": "CONNECTED_END_TO_END_FAILURE_PATH"}
    if vtype == "dispatch_atom_false":
        fx = ctx["fixtures"]["fixture-connected-normal-path.json"]
        elig_view = ctx.get("elig_view") or ctx["elig_view_r23"]
        prefix = run_connected_prefix_cp01_cp05(ctx, fx, {})
        if not prefix["prefix_passed"]:
            return {"blocked": bool(prefix.get("blocked")), "blocked_at": prefix["terminated_at"], "DISPATCH_ELIGIBLE": False,
                    "false_atoms": [], "missing_atoms": [], "consumption_state": prefix.get("consumption_state"),
                    "consumption_state_basis": prefix.get("consumption_state_basis"),
                    "consumption_outcome": prefix.get("consumption_outcome"),
                    "synthetic_state_transitions": dict(prefix["transitions"]),
                    "auto_reconsume": 0, "auto_resume": 0, "consumption_preserved": bool(prefix.get("consumption_preserved"))}
        state = prefix["state_after_cp05"]
        s08 = _s08_state_from_r2_4(state, fx)
        r = evaluate_entry_state_r2_4(copy.deepcopy(s08), ctx["n01"])
        atoms = copy.deepcopy(fx["phase2_atoms_true"])
        atoms[variant["atom"]] = False
        s08["atoms"] = atoms
        d = evaluate_dispatch_eligibility_r2_4(s08, elig_view, r)
        blocked = d["DISPATCH_ELIGIBLE"] is not True
        return {"blocked": blocked, "blocked_at": "S08_DISPATCH_ELIGIBILITY" if blocked else None,
                "DISPATCH_ELIGIBLE": d["DISPATCH_ELIGIBLE"], "false_atoms": d["false_atoms"],
                "missing_atoms": d["missing_atoms"], "consumption_state": r["consumption_state"],
                "consumption_state_basis": r["consumption_state_basis"],
                "synthetic_state_transitions": dict(prefix["transitions"]),
                "auto_reconsume": 0, "auto_resume": 0,
                "consumption_preserved": str(r["consumption_state"]).startswith("CONSUMED_CONFIRMED"),
                "evaluation_mode": "CONNECTED_END_TO_END_FAILURE_PATH"}
    raise ValueError("unknown variant " + str(vtype))


# ----------------------------------------------------------------- R6-CE records
def _s08_stage_state(ctx, atom_override=None):
    fx = ctx["fixtures"]["fixture-connected-normal-path.json"]
    prefix = run_connected_prefix_cp01_cp05(ctx, fx, {})
    if not prefix["prefix_passed"]:
        raise RuntimeError("prefix did not pass")
    state = prefix["state_after_cp05"]
    s08 = _s08_state_from_r2_4(state, fx)
    r6 = evaluate_entry_state_r2_4(copy.deepcopy(s08), ctx["n01"])
    atoms = copy.deepcopy(fx["phase2_atoms_true"])
    if atom_override:
        atoms[atom_override[0]] = atom_override[1]
    s08["atoms"] = atoms
    return s08, r6, prefix


def build_r6_ce_records(ctx):
    fx = ctx["fixtures"]["fixture-connected-normal-path.json"]
    fx23 = load(os.path.join(R23, "fixtures", "fixture-connected-normal-path.json"))
    n01, n04 = ctx["n01"], ctx["n04"]
    R6 = ctx["r6_inputs"]
    recs = []

    normal = run_connected_normal_path_r2_5(ctx)

    # ---------------- R6-CE-01 (N01): 문자열 "false" dispatch 원소
    inp1 = R6["R6-CE-01"]
    defect1 = run_connected_normal_path_r2_5(ctx, {"phase2_atom_override": (inp1["atom"], inp1["defect_value"])})
    s08_stage = None
    try:
        s08_stage, r6_stage, _p = _s08_stage_state(ctx, (inp1["atom"], inp1["defect_value"]))
    except Exception:
        s08_stage, r6_stage = None, None
    leg1 = ORIG["eval_dispatch"](s08_stage, ctx["elig_view_r23_original"], r6_stage) if s08_stage is not None else None
    d7 = defect1.get("dispatch") or {}
    exp1 = inp1["expected"]
    match1 = (normal["all_pass"] is True and defect1["all_pass"] is False and defect1["terminated_at"] == "CP-07"
              and d7.get("INVALID_ATOM_TYPE") is True and inp1["atom"] in (d7.get("invalid_type_atoms") or [])
              and d7.get("DISPATCH_ELIGIBLE") is False and defect1["transitions"]["eol_created"] == 0
              and defect1["transitions"]["candidate1_dispatched"] == 0)
    defect_repro1 = bool(leg1 is not None and leg1.get("DISPATCH_ELIGIBLE") is True
                         and leg1.get("atom_values", {}).get(inp1["atom"]) is True)
    recs.append({
        "id": "R6-CE-01", "finding": "C1R23-N01", "evaluation_type": "CONNECTED_PATH_DISPATCH_ELIGIBILITY",
        "evaluation_mode": "CONNECTED_END_TO_END_FAILURE_PATH", "description_ko": inp1["description_ko"],
        "input": {"normal_path": "fixtures/fixture-connected-normal-path-r2-4.json", "atom": inp1["atom"], "defect_value": inp1["defect_value"]},
        "computed_output": {"positive_normal_path": {"all_pass": normal["all_pass"], "steps_passed": sum(1 for s in normal["steps"] if s["passed"]),
                                                      "DISPATCH_ELIGIBLE": (normal.get("dispatch") or {}).get("DISPATCH_ELIGIBLE"),
                                                      "transitions": normal["transitions"]},
                            "defect_string_false": {"all_pass": defect1["all_pass"], "terminated_at": defect1["terminated_at"],
                                                    "INVALID_ATOM_TYPE": d7.get("INVALID_ATOM_TYPE"),
                                                    "invalid_type_atoms": d7.get("invalid_type_atoms"),
                                                    "DISPATCH_ELIGIBLE": d7.get("DISPATCH_ELIGIBLE"),
                                                    "atom_status": {inp1["atom"]: (d7.get("atom_status") or {}).get(inp1["atom"])},
                                                    "transitions": defect1["transitions"]}},
        "expected_output": exp1, "match": bool(match1), "normal_model_accepted": bool(normal["all_pass"]),
        "defect_model": {"description_ko": "R2.3 evaluate_dispatch_eligibility_r2_3(같은 S08 상태·문자열 \"false\") — bool() 변환으로 참 승격",
                         "legacy_verifier_kind": "LEGACY_R2_3_VERIFIER_REPLAY",
                         "r2_3_computed_output": {"DISPATCH_ELIGIBLE": leg1.get("DISPATCH_ELIGIBLE") if leg1 else None,
                                                  "atom_value_for_changed_atom": (leg1.get("atom_values") or {}).get(inp1["atom"]) if leg1 else None},
                         "expected_for_defect": "R2.3은 통과(false를 참으로 승격)", "defect_model_rejected": defect_repro1},
        "defect_model_rejected": defect_repro1,
        "synthetic_state_transitions": defect1["transitions"], "external_side_effects_actual": defect1["external"],
        "consumption_state": (defect1.get("s08_result") or {}).get("consumption_state"), "reuse_state": "NOT_APPLICABLE", "auto_resume_state": "DISABLED",
    })

    # ---------------- R6-CE-02 (N02): ES04-03 FAIL + S08 실패 변형 요청
    inp2 = R6["R6-CE-02"]
    br2 = run_connected_failure_branch(ctx, "es04_fail_at_cp02", {"es04_override": inp2["es04_override"]})
    t2 = br2["transitions"]
    match2 = (br2["prefix_passed"] is False and br2["terminated_at"] == "CP-02" and br2["consumption_eligible"] is False
              and all(t2[k] == 0 for k in ZERO_SYNTH) and br2["blocked"] is True
              and len(br2["steps"]) == 2 and br2["steps"][1]["passed"] is False)
    leg_state, leg_trans, leg_steps = ORIG["consume_to_s07"](fx23, ctx["n01"]) if callable(ORIG.get("consume_to_s07")) else (None, None, None)
    defect_repro2 = bool(leg_trans == {"crr_created": 1, "approval_consumed": 1, "a1_fixed": 1, "eol_created": 0, "candidate1_dispatched": 0}
                         and len(leg_steps or {}) == 1)
    recs.append({
        "id": "R6-CE-02", "finding": "C1R23-N02", "evaluation_type": "CONNECTED_PATH_FAILURE_BRANCH",
        "evaluation_mode": "CONNECTED_END_TO_END_FAILURE_PATH", "description_ko": inp2["description_ko"],
        "input": {"requested_branch": inp2["requested_branch"], "es04_override": inp2["es04_override"]},
        "computed_output": {"prefix_terminated_at": br2["terminated_at"], "prefix_passed": br2["prefix_passed"],
                            "CONSUMPTION_ELIGIBLE": br2["consumption_eligible"], "segment": "run_connected_prefix_cp01_cp05",
                            "blocked": br2["blocked"], "blocked_at": br2["blocked_at"],
                            "synthetic_state_transitions": t2,
                            "steps": [{"step_id": s["step_id"], "passed": s["passed"], "evaluated": s["evaluated"]} for s in br2["steps"]]},
        "expected_output": inp2["expected"], "match": bool(match2), "normal_model_accepted": bool(match2),
        "defect_model": {"description_ko": "R2.3 실패 변형 준비 함수 consume_to_s07() (ES04·CONSUMPTION_ELIGIBLE 검증 생략)",
                         "legacy_verifier_kind": "LEGACY_R2_3_VERIFIER_REPLAY",
                         "r2_3_computed_output": {"synthetic_state_transitions": leg_trans, "steps": list((leg_steps or {}).keys())},
                         "expected_for_defect": "R2.3은 검증 없이 CRR·소비·A1 생성", "defect_model_rejected": defect_repro2},
        "defect_model_rejected": defect_repro2,
        "synthetic_state_transitions": t2, "external_side_effects_actual": br2["external"],
        "consumption_state": br2["consumption_state"], "reuse_state": "REUSE_FORBIDDEN", "auto_resume_state": "DISABLED",
    })

    # ---------------- R6-CE-03 (N03): 요청 신원 CRQ-001 → CRQ-002
    inp3 = R6["R6-CE-03"]
    defect3 = run_connected_normal_path_r2_5(ctx, {"binding_request_override": inp3["later_binding_request_id"],
                                                   "a1_request_override": inp3["later_a1_request_id"]})
    d3_ok = (defect3["all_pass"] is False and defect3["request_identity_mismatch"] is True
             and defect3["terminated_at"] == "CP-04" and defect3["transitions"]["approval_consumed"] == 0
             and defect3["transitions"]["a1_fixed"] == 0 and defect3["transitions"]["crr_created"] == 1)
    chain_pos = normal.get("request_identity_chain") or {}
    pos3_ok = (normal["all_pass"] is True and normal.get("request_identity_chain_verified") is True
               and all(chain_pos.get(k) == inp3["hsa_p1_request_id"] for k in
                       ("HSA_P1_PRE_ASSIGNED", "S05_CRR", "S06_CRO_CONSUMPTION", "S07_A1", "S08_REVALIDATION_TARGET")))
    # 결함 모델: R2.3 정상 경로는 같은 CRQ-002 fixture를 그대로 통과시킨다
    fx_mut = copy.deepcopy(fx23)
    fx_mut["consumption_binding_after_s06"]["consumption_request_id"] = inp3["later_binding_request_id"]
    fx_mut["a1_anchor_record_after_s07"]["bound_consumption_request_id"] = inp3["later_a1_request_id"]
    ctx_b = dict(ctx)
    ctx_b["fixtures"] = dict(ctx["fixtures"])
    ctx_b["fixtures"]["fixture-connected-normal-path.json"] = fx_mut
    ctx_b["elig_view_r23"] = ctx["elig_view_r23_original"]
    leg3 = ORIG["connected_normal"](ctx_b)
    defect_repro3 = bool(leg3.get("all_pass") is True and leg3.get("transitions") == REQUIRED_SYNTH)
    recs.append({
        "id": "R6-CE-03", "finding": "C1R23-N03", "evaluation_type": "REQUEST_IDENTITY_CHAIN",
        "evaluation_mode": "CONNECTED_END_TO_END_FAILURE_PATH", "description_ko": inp3["description_ko"],
        "input": {"hsa_p1_request_id": inp3["hsa_p1_request_id"], "later_binding_request_id": inp3["later_binding_request_id"],
                  "later_a1_request_id": inp3["later_a1_request_id"]},
        "computed_output": {"positive_request_identity_chain": chain_pos,
                            "chain_verified": normal.get("request_identity_chain_verified"),
                            "defect_mismatch": {"all_pass": defect3["all_pass"], "terminated_at": defect3["terminated_at"],
                                                "failed_reason": defect3["failed_reason"], "request_identity_mismatch": defect3["request_identity_mismatch"],
                                                "transitions": defect3["transitions"],
                                                "failed_step": [s["step_id"] for s in defect3["steps"] if not s["passed"]],
                                                "mismatch_detail": [s["evaluated"] for s in defect3["steps"] if s["step_id"] == "CP-04"][0]}},
        "expected_output": inp3["expected"], "match": bool(d3_ok and pos3_ok), "normal_model_accepted": bool(pos3_ok),
        "defect_model": {"description_ko": "R2.3 run_connected_normal_path(같은 CRQ-002 fixture) — HSA-P1 요청과 후속 결합을 직접 비교하지 않음",
                         "legacy_verifier_kind": "LEGACY_R2_3_VERIFIER_REPLAY",
                         "r2_3_computed_output": {"all_pass": leg3.get("all_pass"), "transitions": leg3.get("transitions"),
                                                  "steps_passed": sum(1 for s in leg3.get("steps", []) if s["passed"])},
                         "expected_for_defect": "R2.3은 최초 요청 불일치를 검출하지 못하고 정상 경로로 통과", "defect_model_rejected": defect_repro3},
        "defect_model_rejected": defect_repro3,
        "synthetic_state_transitions": defect3["transitions"], "external_side_effects_actual": defect3["external"],
        "consumption_state": "NOT_REQUESTED" if defect3["transitions"]["approval_consumed"] == 0 else "CONSUMED_CONFIRMED",
        "reuse_state": "REUSE_FORBIDDEN", "auto_resume_state": "DISABLED",
    })

    # ---------------- R6-CE-04 (N04): Phase-1 공통 기록 부재 + 독립 A1
    inp4 = R6["R6-CE-04"]
    st4 = inp4["input_state"]
    r4 = evaluate_entry_state_r2_4(copy.deepcopy(st4), n01)
    exp4 = inp4["expected"]
    match4 = (r4["consumption_state"] != "NOT_CONSUMED" and r4["consumption_state"] in exp4["consumption_state_in"]
              and r4["consumption_evidence_conflict"] is True and r4["blocked"] is True
              and r4["reuse_state"] == "REUSE_FORBIDDEN" and r4["a1_evidence_state"] == "PRESENT")
    preds4, info4 = compute_predicates_r2_4(copy.deepcopy(st4), n01)
    leg4_state, leg4_basis, leg4_qual = ORIG["derive"]("S04_ENTRY", info4["effect_state"], preds4, False, info4["a1_anchor_present"])
    leg4 = {"consumption_state": leg4_state, "consumption_state_basis": leg4_basis, "consumption_state_qualifiers": leg4_qual,
            "blocked": r4["blocked"]}
    defect_repro4 = bool(leg4["consumption_state"] == "NOT_CONSUMED" and r4["consumption_state"] != "NOT_CONSUMED")
    recs.append({
        "id": "R6-CE-04", "finding": "C1R23-N04", "evaluation_type": "ENTRY_STATE_CONSUMPTION_STATE",
        "evaluation_mode": "STATE_EVALUATION", "description_ko": inp4["description_ko"],
        "input": st4,
        "computed_output": {k: r4[k] for k in ("matched_rule_id", "derived_state", "decision", "blocked", "consumption_state",
                                               "consumption_state_basis", "consumption_state_qualifiers", "consumption_evidence_conflict",
                                               "a1_evidence_state", "effect_state", "reuse_state", "auto_resume_state",
                                               "consumption_state_rule_version", "approval_must_not_become_unconsumed")},
        "expected_output": exp4, "match": bool(match4), "normal_model_accepted": bool(match4),
        "defect_model": {"description_ko": "R2.3 derive_consumption_state(같은 입력) — Phase-1에서 공통 기록 부재만으로 NOT_CONSUMED 반환(a1_anchor_present 미사용)",
                         "legacy_verifier_kind": "LEGACY_R2_3_VERIFIER_REPLAY",
                         "r2_3_computed_output": {"consumption_state": leg4["consumption_state"], "consumption_state_basis": leg4["consumption_state_basis"],
                                                  "consumption_state_qualifiers": leg4["consumption_state_qualifiers"], "blocked": leg4["blocked"]},
                         "expected_for_defect": "R2.3은 독립 A1이 있는데도 NOT_CONSUMED 출력", "defect_model_rejected": defect_repro4},
        "defect_model_rejected": defect_repro4,
        "synthetic_state_transitions": r4["synthetic_state_transitions"], "external_side_effects_actual": r4["external_side_effects_actual"],
        "consumption_state": r4["consumption_state"], "reuse_state": r4["reuse_state"], "auto_resume_state": r4["auto_resume_state"],
    })

    # ---------------- R6-CE-05 (N01): 숫자 1, "UNKNOWN", 객체, 배열, null, false
    inp5 = R6["R6-CE-05"]
    vals = inp5["defect_values"]
    exp_status = inp5["expected_status"]
    atom5 = "PROTECTION_READY"
    cases5 = []
    all_rejected = True
    for val, exp_st in zip(vals, exp_status):
        s08, r6v, _p = _s08_stage_state(ctx, (atom5, val))
        d = evaluate_dispatch_eligibility_r2_4(s08, ctx.get("elig_view") or ctx["elig_view_r23"], r6v)
        st = d["atom_status"].get(atom5)
        ok = (st == exp_st and d["DISPATCH_ELIGIBLE"] is False)
        all_rejected = all_rejected and ok
        cases5.append({"atom": atom5, "value_repr": repr(val), "expected_status": exp_st, "actual_status": st,
                       "INVALID_ATOM_TYPE": d["INVALID_ATOM_TYPE"], "DISPATCH_ELIGIBLE": d["DISPATCH_ELIGIBLE"], "ok": ok})
    # 13개 상태 입력 원소 전체에 잘못된 자료형 4종 적용
    swept = {"atoms": 0, "checks": 0, "all_invalid_type_rejected": True}
    for a in STATE_INPUT_DISPATCH_ATOMS:
        swept["atoms"] += 1
        for val in (1, "UNKNOWN", {"ok": True}, [True]):
            s08, r6v, _p = _s08_stage_state(ctx, (a, val))
            d = evaluate_dispatch_eligibility_r2_4(s08, ctx.get("elig_view") or ctx["elig_view_r23"], r6v)
            swept["checks"] += 1
            if not (d["atom_status"].get(a) == "INVALID_TYPE" and d["DISPATCH_ELIGIBLE"] is False and d["INVALID_ATOM_TYPE"] is True):
                swept["all_invalid_type_rejected"] = False
    # 소비 자격식: first_entry_confirmed 문자열 "false" / atom 숫자 1
    pos_atoms = copy.deepcopy(fx["consumption_eligible_atoms_true"])
    es_pass = copy.deepcopy(fx["es04_all_pass"])
    st_ce = {"evaluation_type": "S04_CONSUMPTION_ELIGIBILITY", "credential_issued": True, "first_entry_confirmed": "false",
             "es04_evidence": es_pass, "atoms": copy.deepcopy(pos_atoms)}
    ce_strict = evaluate_consumption_eligibility_r2_4(st_ce, ctx.get("elig_view") or ctx["elig_view_r23"], n04)
    st_ce2 = copy.deepcopy(st_ce); st_ce2["first_entry_confirmed"] = True; st_ce2["atoms"]["INV_D03"] = 1
    ce_strict2 = evaluate_consumption_eligibility_r2_4(st_ce2, ctx.get("elig_view") or ctx["elig_view_r23"], n04)
    leg_ce = ORIG["eval_consumption"](st_ce, ctx["elig_view_r23_original"], n04)
    defect_repro5 = bool(leg_ce["CONSUMPTION_ELIGIBLE"] is True)  # bool("false") == True → 결함 재현
    match5 = (all_rejected and swept["all_invalid_type_rejected"]
              and ce_strict["CONSUMPTION_ELIGIBLE"] is False and ce_strict["INVALID_ATOM_TYPE"] is True
              and ce_strict2["CONSUMPTION_ELIGIBLE"] is False and ce_strict2["INVALID_ATOM_TYPE"] is True)
    recs.append({
        "id": "R6-CE-05", "finding": "C1R23-N01", "evaluation_type": "DISPATCH_AND_CONSUMPTION_ATOM_TYPES",
        "evaluation_mode": "STATE_EVALUATION", "description_ko": inp5["description_ko"],
        "input": {"defect_values_repr": [repr(v) for v in vals], "atom_probe": atom5, "consumption_first_entry_confirmed": "false", "consumption_atom_INV_D03": 1},
        "computed_output": {"cases": cases5, "state_input_atom_sweep": swept,
                            "consumption_first_entry_confirmed_string_false": {k: ce_strict[k] for k in ("CONSUMPTION_ELIGIBLE", "INVALID_ATOM_TYPE", "invalid_type_atoms", "reason_codes")},
                            "consumption_atom_numeric_1": {k: ce_strict2[k] for k in ("CONSUMPTION_ELIGIBLE", "INVALID_ATOM_TYPE", "invalid_type_atoms", "reason_codes")}},
        "expected_output": inp5["expected"], "match": bool(match5), "normal_model_accepted": bool(match5),
        "defect_model": {"description_ko": "R2.3 evaluate_consumption_eligibility_r2_3(first_entry_confirmed=\"false\") — bool() 변환으로 참 승격",
                         "legacy_verifier_kind": "LEGACY_R2_3_VERIFIER_REPLAY",
                         "r2_3_computed_output": {"CONSUMPTION_ELIGIBLE": leg_ce["CONSUMPTION_ELIGIBLE"], "first_entry_confirmed_injected": bool("false")},
                         "expected_for_defect": "R2.3은 문자열 \"false\"를 참으로 계산", "defect_model_rejected": defect_repro5},
        "defect_model_rejected": defect_repro5,
        "synthetic_state_transitions": dict(ZERO_SYNTH), "external_side_effects_actual": dict(ZERO_EXTERNAL),
        "consumption_state": ce_strict["consumption_state"], "reuse_state": "REUSE_FORBIDDEN", "auto_resume_state": "DISABLED",
    })

    # ---------------- R6-CE-06 (N02): 공통 CP-01~05 이후 분기 동등성
    inp6 = R6["R6-CE-06"]
    exp6 = inp6["expected"]
    br_n = run_connected_failure_branch(ctx, "s08_normal")
    br_i = run_connected_failure_branch(ctx, "s08_run_identity_mismatch")
    br_r = run_connected_failure_branch(ctx, "s08_revalidation_fail")
    pre_n = [s for s in br_n["steps"] if s["step_id"] in ("CP-01", "CP-02", "CP-03", "CP-04", "CP-05")]
    pre_i = [s for s in br_i["steps"] if s["step_id"] in ("CP-01", "CP-02", "CP-03", "CP-04", "CP-05")]
    pre_r = [s for s in br_r["steps"] if s["step_id"] in ("CP-01", "CP-02", "CP-03", "CP-04", "CP-05")]

    def _pre_sig(steps):
        return [(s["step_id"], s["input_state_sha256"], s["output_state_sha256"], s["passed"], canonical_sha(s["evaluated"])) for s in steps]
    prefix_identical = bool(len(pre_n) == 5 and _pre_sig(pre_n) == _pre_sig(pre_i) == _pre_sig(pre_r))
    ok_n = (br_n["blocked"] is False and br_n["DISPATCH_ELIGIBLE"] is True and br_n["transitions"] == exp6["s08_normal"]["transitions"])
    ok_i = (br_i["blocked"] is True and br_i["rule"] == exp6["s08_run_identity_mismatch"]["rule"]
            and br_i["consumption_state"] == exp6["s08_run_identity_mismatch"]["consumption_state"]
            and br_i["transitions"] == exp6["s08_run_identity_mismatch"]["transitions"])
    ok_r = (br_r["blocked"] is True and br_r["DISPATCH_ELIGIBLE"] is False and br_r["consumption_state"] == exp6["s08_revalidation_fail"]["consumption_state"]
            and exp6["s08_revalidation_fail"]["false_atom"] in br_r["false_atoms"]
            and br_r["transitions"] == exp6["s08_revalidation_fail"]["transitions"])
    match6_base = bool(prefix_identical and ok_n and ok_i and ok_r)
    branch_prefix_calls = {"s08_normal": br_n["common_prefix_invocation_count"],
                           "s08_run_identity_mismatch": br_i["common_prefix_invocation_count"],
                           "s08_revalidation_fail": br_r["common_prefix_invocation_count"]}
    single_prefix_call_per_branch = bool(all(v == 1 for v in branch_prefix_calls.values())
                                         and br_n.get("normal_path_prefix_invocation_count") == 0
                                         and br_n.get("normal_path_prefix_source") == "HANDED_OFF_FROM_BRANCH_PREFIX")
    handoff_pin_ok = bool(br_n.get("cp06_input_equals_cp05_output") is True
                          and br_i["cp05_output_state_pin"] == br_n["cp05_output_state_pin"] == br_r["cp05_output_state_pin"]
                          and br_i["cp05_output_state_pin"] == br_n.get("cp06_input_state_pin"))
    blocked_derived_ok = bool(str(br_n.get("blocked_derived_from", "")).startswith("COMPUTED_NORMAL_PATH")
                              and str(br_r.get("blocked_derived_from", "")).startswith("COMPUTED_DISPATCH_ELIGIBILITY")
                              and str(br_i.get("blocked_derived_from", "")).startswith("COMPUTED_S08_ENTRY_STATE"))
    match6 = bool(match6_base and single_prefix_call_per_branch and handoff_pin_ok and blocked_derived_ok)

    # N04: R6-CE-06 결함 모델 거부 결과는 실제 R2.3 함수 실행 관측에서 계산한다(상수 금지).
    legacy_callable6 = callable(ORIG.get("consume_to_s07"))
    if legacy_callable6:
        _leg6_state, leg6_trans, leg6_steps = ORIG["consume_to_s07"](fx23, ctx["n01"])
    else:
        _leg6_state, leg6_trans, leg6_steps = None, None, None
    leg6_step_ids = sorted(list((leg6_steps or {}).keys()))
    es04_fail_ref6 = run_connected_failure_branch(ctx, "es04_fail_at_cp02")
    obs6 = {"legacy_callable": bool(legacy_callable6), "legacy_step_ids": leg6_step_ids,
            "legacy_cp02_present": ("CP-02" in leg6_step_ids), "legacy_transitions": leg6_trans,
            "new_path_blocks_at_cp02_zero_transitions": bool(es04_fail_ref6["terminated_at"] == "CP-02"
                                                               and es04_fail_ref6["prefix_passed"] is False
                                                               and all(es04_fail_ref6["transitions"][k] == 0 for k in ZERO_SYNTH))}
    judge6 = judge_defect_model_rejection(obs6, ctx["r7_inputs"]["R7-CE-05"]["expected_legacy_defect_signature"])
    defect_repro6 = bool(judge6["defect_model_rejected"])
    recs.append({
        "id": "R6-CE-06", "finding": "C1R23-N02", "evaluation_type": "CONNECTED_PATH_BRANCH_PARITY",
        "evaluation_mode": inp6["evaluation_mode"], "unit_test_classification": inp6["unit_test_classification"],
        "description_ko": inp6["description_ko"],
        "input": {"branches": inp6["branches"], "fixture_ref": "fixtures/fixture-connected-normal-path-r2-4.json"},
        "computed_output": {"common_prefix_steps_identical": prefix_identical,
                            "common_prefix_step_ids": [s["step_id"] for s in pre_n],
                            "branch_common_prefix_invocation_counts": branch_prefix_calls,
                            "normal_path_prefix_invocation_count": br_n.get("normal_path_prefix_invocation_count"),
                            "normal_path_prefix_source": br_n.get("normal_path_prefix_source"),
                            "single_prefix_call_per_branch": single_prefix_call_per_branch,
                            "cp05_output_state_pin": br_n["cp05_output_state_pin"],
                            "cp06_input_state_pin": br_n.get("cp06_input_state_pin"),
                            "cp06_input_equals_cp05_output": br_n.get("cp06_input_equals_cp05_output"),
                            "handoff_pin_ok": handoff_pin_ok,
                            "blocked_derived_from": {"s08_normal": br_n.get("blocked_derived_from"),
                                                     "s08_run_identity_mismatch": br_i.get("blocked_derived_from"),
                                                     "s08_revalidation_fail": br_r.get("blocked_derived_from")},
                            "s08_normal": {"blocked": br_n["blocked"], "DISPATCH_ELIGIBLE": br_n["DISPATCH_ELIGIBLE"], "transitions": br_n["transitions"],
                                           "all_pass": br_n.get("all_pass")},
                            "s08_run_identity_mismatch": {"blocked": br_i["blocked"], "rule": br_i.get("rule"), "consumption_state": br_i["consumption_state"],
                                                          "consumption_preserved": br_i["consumption_preserved"], "transitions": br_i["transitions"]},
                            "s08_revalidation_fail": {"blocked": br_r["blocked"], "DISPATCH_ELIGIBLE": br_r["DISPATCH_ELIGIBLE"], "false_atoms": br_r["false_atoms"],
                                                      "consumption_state": br_r["consumption_state"], "consumption_preserved": br_r["consumption_preserved"],
                                                      "transitions": br_r["transitions"], "blocked_derived_from_eligibility": br_r["blocked"] == (br_r["DISPATCH_ELIGIBLE"] is not True)},
                            "branch_divergence_only_after_cp05": prefix_identical},
        "expected_output": exp6, "match": match6, "normal_model_accepted": match6,
        "defect_model": {"description_ko": "R2.3 consume_to_s07은 CP-02 검증을 생략하고 CP-03~05를 직접 수행한다 — 실제 호출 관측과 기대 결함 서명의 대조로 판정한다",
                         "legacy_verifier_kind": "LEGACY_R2_3_FUNCTION_OBSERVATION",
                         "r2_3_computed_output": {"consume_to_s07_transitions_on_es04_fail": leg6_trans,
                                                  "legacy_step_ids": leg6_step_ids,
                                                  "new_path_on_same_failure_input": {"terminated_at": es04_fail_ref6["terminated_at"],
                                                                                     "transitions": es04_fail_ref6["transitions"]}},
                         "expected_for_defect": "R2.3은 공통 접두 없이 실패 분기 준비(CP-02 부재, CRR·소비·A1 각 1)",
                         "defect_model_rejection_status": judge6["status"], "defect_model_rejection_reasons": judge6["reasons"],
                         "observed_vs_expected": {"observation": obs6, "expected_defect": judge6["expected_defect"]},
                         "defect_model_rejected": defect_repro6},
        "defect_model_rejected": defect_repro6,
        "synthetic_state_transitions": {"s08_normal": br_n["transitions"], "s08_run_identity_mismatch": br_i["transitions"], "s08_revalidation_fail": br_r["transitions"]},
        "external_side_effects_actual": dict(ZERO_EXTERNAL),
        "consumption_state": br_i["consumption_state"], "reuse_state": "REUSE_FORBIDDEN", "auto_resume_state": "DISABLED",
    })

    # ---------------- R6-CE-07 (N03): CP-02 핀·판정 근거 누락
    inp7 = R6["R6-CE-07"]
    pin_results = []
    all_incomplete = True
    for mode in inp7["pin_modes"]:
        pv = run_connected_normal_path_r2_5(ctx, {"pin_mode": mode})
        cp02 = [s for s in pv["steps"] if s["step_id"] == "CP-02"][0]
        ok = (pv["cp02_evidence_complete"] is False and pv["all_pass"] is False and pv["full_normal_reachability"] is False
              and len(pv["cp02_evidence_missing"]) > 0)
        all_incomplete = all_incomplete and ok
        pin_results.append({"pin_mode": mode, "cp02_evidence_complete": pv["cp02_evidence_complete"],
                            "cp02_evidence_missing": pv["cp02_evidence_missing"], "all_pass": pv["all_pass"],
                            "full_normal_reachability": pv["full_normal_reachability"], "ok": ok})
    cp02_pos = [s for s in normal["steps"] if s["step_id"] == "CP-02"][0]
    cp01_pos = [s for s in normal["steps"] if s["step_id"] == "CP-01"][0]
    cp03_pos = [s for s in normal["steps"] if s["step_id"] == "CP-03"][0]
    pos7_ok = (normal["cp02_evidence_complete"] is True and bool(cp02_pos["input_state_sha256"]) and bool(cp02_pos["output_state_sha256"])
               and bool(cp02_pos["decision_evidence_sha256"]) and cp02_pos["input_state_sha256"] == cp01_pos["output_state_sha256"]
               and cp02_pos["output_state_sha256"] == cp03_pos["input_state_sha256"])
    r23_log = load(os.path.join(R23, "evidence", "connected-path-transition-log.json"))
    cp02_leg = [s for s in r23_log["steps"] if s["step_id"] == "CP-02"][0]
    defect_repro7 = bool(cp02_leg["input_state_sha256"] is None and cp02_leg["output_state_sha256"] is None)
    match7 = bool(all_incomplete and pos7_ok)
    recs.append({
        "id": "R6-CE-07", "finding": "C1R23-N03", "evaluation_type": "CP02_STATE_PIN_AND_DECISION_EVIDENCE",
        "evaluation_mode": "CONNECTED_END_TO_END_FAILURE_PATH", "description_ko": inp7["description_ko"],
        "input": {"pin_modes": inp7["pin_modes"], "fixture_ref": "fixtures/fixture-connected-normal-path-r2-4.json"},
        "computed_output": {"positive_cp02_pins": {"input_state_sha256": cp02_pos["input_state_sha256"], "output_state_sha256": cp02_pos["output_state_sha256"],
                                                   "decision_evidence_sha256": cp02_pos["decision_evidence_sha256"],
                                                   "input_equals_cp01_output": cp02_pos["input_state_sha256"] == cp01_pos["output_state_sha256"],
                                                   "output_equals_cp03_input": cp02_pos["output_state_sha256"] == cp03_pos["input_state_sha256"],
                                                   "decision_evidence_keys": sorted((cp02_pos["evaluated"].get("decision_evidence") or {}).keys())},
                            "pin_omission_variants": pin_results,
                            "positive_all_pass": normal["all_pass"]},
        "expected_output": inp7["expected"], "match": match7, "normal_model_accepted": bool(pos7_ok),
        "defect_model": {"description_ko": "R2.3 게시 evidence/connected-path-transition-log.json CP-02: input_state_sha256=null, output_state_sha256=null, C-03가 null 인접 비교 생략",
                         "legacy_verifier_kind": "LEGACY_R2_3_PUBLISHED_EVIDENCE_REPLAY",
                         "r2_3_computed_output": {"cp02_input_state_sha256": cp02_leg["input_state_sha256"], "cp02_output_state_sha256": cp02_leg["output_state_sha256"]},
                         "expected_for_defect": "R2.3 CP-02 상태 핀 null", "defect_model_rejected": defect_repro7},
        "defect_model_rejected": defect_repro7,
        "synthetic_state_transitions": normal["transitions"], "external_side_effects_actual": normal["external"],
        "consumption_state": (normal.get("s08_result") or {}).get("consumption_state"), "reuse_state": "NOT_APPLICABLE", "auto_resume_state": "DISABLED",
    })

    # ---------------- R6-CE-08 (N04): 과거 시도 근거 충돌 + 공통 기록 부재
    inp8 = R6["R6-CE-08"]
    st8 = inp8["input_state"]
    r8 = evaluate_entry_state_r2_4(copy.deepcopy(st8), n01)
    exp8 = inp8["expected"]
    match8 = (r8["consumption_state"] != "NOT_CONSUMED" and r8["consumption_state"] == exp8["consumption_state"]
              and r8["consumption_state_basis"] == exp8["conflict_basis"] and r8["blocked"] is True
              and r8["reuse_state"] == "REUSE_FORBIDDEN"
              and "PRIOR_ATTEMPT_EVIDENCE_ABSENCE_MAY_BE_REPO_LOSS" in r8["consumption_state_qualifiers"])
    preds8, info8 = compute_predicates_r2_4(copy.deepcopy(st8), n01)
    leg8_state, leg8_basis, leg8_qual = ORIG["derive"]("S04_ENTRY", info8["effect_state"], preds8, False, info8["a1_anchor_present"])
    leg8 = {"consumption_state": leg8_state, "consumption_state_basis": leg8_basis, "consumption_state_qualifiers": leg8_qual,
            "blocked": r8["blocked"]}
    defect_repro8 = bool(leg8["consumption_state"] == "NOT_CONSUMED" and r8["consumption_state"] != "NOT_CONSUMED")
    recs.append({
        "id": "R6-CE-08", "finding": "C1R23-N04", "evaluation_type": "ENTRY_STATE_CONSUMPTION_STATE",
        "evaluation_mode": "STATE_EVALUATION", "description_ko": inp8["description_ko"],
        "input": st8,
        "computed_output": {k: r8[k] for k in ("matched_rule_id", "derived_state", "decision", "blocked", "consumption_state",
                                               "consumption_state_basis", "consumption_state_qualifiers", "consumption_evidence_conflict",
                                               "a1_evidence_state", "effect_state", "reuse_state", "auto_resume_state",
                                               "consumption_state_rule_version", "approval_must_not_become_unconsumed")},
        "expected_output": exp8, "match": bool(match8), "normal_model_accepted": bool(match8),
        "defect_model": {"description_ko": "R2.3 evaluate_entry_state_r2_3(같은 입력) — 과거 시도 근거가 있어도 공통 기록 부재만으로 NOT_CONSUMED 반환",
                         "legacy_verifier_kind": "LEGACY_R2_3_VERIFIER_REPLAY",
                         "r2_3_computed_output": {"consumption_state": leg8["consumption_state"], "consumption_state_basis": leg8["consumption_state_basis"],
                                                  "consumption_state_qualifiers": leg8["consumption_state_qualifiers"], "blocked": leg8["blocked"]},
                         "expected_for_defect": "R2.3은 NOT_CONSUMED + PRIOR_ATTEMPT_EVIDENCE qualifier만 부여", "defect_model_rejected": defect_repro8},
        "defect_model_rejected": defect_repro8,
        "synthetic_state_transitions": r8["synthetic_state_transitions"], "external_side_effects_actual": r8["external_side_effects_actual"],
        "consumption_state": r8["consumption_state"], "reuse_state": r8["reuse_state"], "auto_resume_state": r8["auto_resume_state"],
    })
    return recs


def write_r6_ce_evidence(records):
    all_ok = all(r["match"] and r["defect_model_rejected"] for r in records)
    doc = {
        "record_type": "IAAS_C1_R2_5_R6_CE_STATE_EVALUATION",
        "schema": "iaas-c1-r2-5.r6-ce-state-evaluation.1",
        "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.5",
        "case_id": "IAAS-C1-REMEDIATION-DESIGN-PILOT-026",
        "source_round": 7,
        "note_ko": "R6-CE-01~08 폐쇄형 반례 R2.5 재평가. 각 반례는 정상 모델 수락 + 과거 결함 모델 거부(음성 대조)를 기록한다. R6-CE-06의 defect_model_rejected는 실제 R2.3 함수 호출 관측과 기대 결함 서명의 대조로 계산한다(상수 아님).",
        "summary": {"total": len(records),
                    "match": sum(1 for r in records if r["match"]),
                    "normal_model_accepted": sum(1 for r in records if r["normal_model_accepted"]),
                    "defect_model_rejected": sum(1 for r in records if r["defect_model_rejected"]),
                    "all_pass": bool(all_ok)},
        "records": records,
    }
    dump_out("r6-ce-01-08-state-evaluation.json", doc)
    lines = ["SUMMARY total=%d match=%d normal_model_accepted=%d defect_model_rejected=%d all_pass=%s" % (
        len(records), doc["summary"]["match"], doc["summary"]["normal_model_accepted"], doc["summary"]["defect_model_rejected"], all_ok)]
    for r in records:
        lines.append("%-8s %-4s %-12s %-4s normal=%s defect_rejected=%s | %s" % (
            r["id"], "OK" if (r["match"] and r["defect_model_rejected"]) else "FAIL", r["finding"],
            r["evaluation_type"][:12], r["normal_model_accepted"], r["defect_model_rejected"], r["description_ko"][:90]))
    write_text_out("r6-ce-run.log", "\n".join(lines) + "\n")
    return doc


EXPECTED_EVIDENCE_FILES = [
    "r6-ce-01-08-state-evaluation.json", "r6-ce-run.log", "r7-ce-01-07-state-evaluation.json", "r7-ce-run.log",
    "r4-ce-01-12-state-evaluation-r2-5.json", "r5-ce-01-10-state-evaluation-r2-5.json",
    "entry-state-truth-table-r2-5.json", "connected-path-transition-log-r2-5.json",
    "failure-branch-evaluation-r2-5.json", "post-consumption-boundary-evaluation-r2-5.json",
    "branch-parity-evaluation-r2-5.json", "negative-control-evaluation-r2-5.json",
    "applied-views-r2-5.json", "preservation-905-recheck.json", "preservation-scope-synthetic-test.json",
    "output-isolation-reproduction-probe.json", "output-root-rejection-tests.json",
    "output-isolation-audit.json", "original-protection-audit.json",
    "parent-cache-contact-and-output-path.json",
    "r2-3-regression-run.json", "r2-2-regression-run.json", "r2-1-regression-run.json",
    "verification-result.json", "verification-run.log",
]


# ----------------------------------------------------------------- boundary probes (N01/N03)
def _prefix_probe_view(p, name):
    return {"branch": name, "probe_kind": "PREFIX_WRAPPER_DIRECT",
            "prefix_passed": p["prefix_passed"], "terminated_at": p["terminated_at"],
            "transitions": dict(p["transitions"]), "failed_reason": p.get("failed_reason"),
            "consumption_outcome": p.get("consumption_outcome"), "consumption_state": p.get("consumption_state"),
            "consumption_state_basis": p.get("consumption_state_basis"),
            "consumption_state_qualifiers": p.get("consumption_state_qualifiers"),
            "consumption_preserved": bool(p.get("consumption_preserved")), "blocked": bool(p.get("blocked")),
            "approval_reuse": p.get("approval_reuse"), "auto_reconsume": p.get("auto_reconsume"), "auto_resume": p.get("auto_resume"),
            "common_decision_table_used": p.get("common_decision_table_used"),
            "common_prefix_invocation_count": 1, "prefix_invocation_id": p.get("invocation_id"),
            "request_identity_mismatch": bool(p.get("request_identity_mismatch")),
            "steps": [(s["step_id"], s["passed"]) for s in p["steps"]]}


def run_boundary_probes(ctx):
    fx = ctx["fixtures"]["fixture-connected-normal-path.json"]
    probes = {}
    fxc1 = copy.deepcopy(fx)
    fxc1["state_s04_entry_initial"]["current_run"] = {"run_id": "R-999", "run_attempt": 2}
    p1 = run_connected_prefix_cp01_cp05(ctx, fxc1, {})
    probes["cp01_run_identity_mismatch"] = _prefix_probe_view(p1, "cp01_run_identity_mismatch")
    fxc3 = copy.deepcopy(fx)
    fxc3["state_s04_entry_initial"]["hsa_record"]["pre_assigned_consumption_request_id"] = None
    p3 = run_connected_prefix_cp01_cp05(ctx, fxc3, {})
    probes["cp03_hsa_request_missing"] = _prefix_probe_view(p3, "cp03_hsa_request_missing")
    for name in ("es04_fail_at_cp02", "cp04_binding_request_mismatch", "cp05_a1_request_mismatch",
                 "s08_run_identity_mismatch", "s08_revalidation_fail", "s08_normal"):
        probes[name] = run_connected_failure_branch(ctx, name)
    return probes


def build_post_consumption_boundary(ctx, probes):
    contract = ctx["N25"]["c1-r2-5-post-consumption-failure-contract.json"]
    rows = contract["failure_state_truth_table"]
    rows_out = []
    all_match = True
    closure_violations = []
    for row in rows:
        b = probes[row["probe_branch"]]
        tr = b["transitions"]
        observed = {"crr": tr.get("crr_created"), "consumption": tr.get("approval_consumed"), "a1": tr.get("a1_fixed"),
                    "eol": tr.get("eol_created"), "dispatch": tr.get("candidate1_dispatched"),
                    "consumption_outcome": b.get("consumption_outcome"), "consumption_state": b.get("consumption_state"),
                    "consumption_preserved": bool(b.get("consumption_preserved")), "blocked": bool(b.get("blocked")),
                    "terminated_at": b.get("terminated_at"), "approval_reuse": b.get("approval_reuse"),
                    "auto_reconsume": b.get("auto_reconsume"), "auto_resume": b.get("auto_resume")}
        checks = {}
        for k in ("consumption_outcome", "consumption_state", "consumption_preserved", "blocked", "approval_reuse",
                  "auto_reconsume", "auto_resume"):
            exp = row.get(k)
            if exp is None:
                continue
            checks[k] = (observed[k] == exp)
        if row.get("terminated_at") is not None:
            checks["terminated_at"] = (observed["terminated_at"] == row["terminated_at"])
        for k in ("crr", "consumption", "a1", "eol", "dispatch"):
            checks[k] = (observed[k] == row[k])
        ok = all(checks.values())
        all_match = all_match and ok
        if observed["consumption"] == 1 and observed["consumption_state"] == "NOT_APPLICABLE_BEFORE_CONSUMPTION":
            closure_violations.append(row["probe_branch"])
        rows_out.append({"row": row["row"], "id": row["id"], "probe_branch": row["probe_branch"], "observed": observed,
                         "expected": {k: row.get(k) for k in ("crr", "consumption", "a1", "eol", "dispatch", "consumption_outcome",
                                                               "consumption_state", "consumption_preserved", "blocked",
                                                               "terminated_at", "approval_reuse")},
                         "checks": checks, "match": bool(ok), "atomic_rule_ko": row.get("atomic_rule_ko")})
    return {"rule_version": contract.get("rule_version"), "rows": rows_out, "rows_total": len(rows_out),
            "rows_match": sum(1 for r in rows_out if r["match"]), "all_match": bool(all_match),
            "closure_condition_ko": contract.get("closure_condition_ko"),
            "closure_violations": closure_violations, "closure_condition_satisfied": not closure_violations}


def build_branch_parity_doc(probes, contract):
    out = {}
    for name in ("s08_normal", "s08_run_identity_mismatch", "s08_revalidation_fail"):
        b = probes[name]
        out[name] = {"common_prefix_invocation_count": b.get("common_prefix_invocation_count"),
                     "normal_path_prefix_invocation_count": b.get("normal_path_prefix_invocation_count"),
                     "normal_path_prefix_source": b.get("normal_path_prefix_source"),
                     "prefix_invocation_id": b.get("prefix_invocation_id"),
                     "cp05_output_state_pin": b.get("cp05_output_state_pin"),
                     "cp06_input_state_pin": b.get("cp06_input_state_pin"),
                     "cp06_input_equals_cp05_output": b.get("cp06_input_equals_cp05_output"),
                     "blocked": b.get("blocked"), "blocked_derived_from": b.get("blocked_derived_from"),
                     "DISPATCH_ELIGIBLE": b.get("DISPATCH_ELIGIBLE"), "all_pass": b.get("all_pass"),
                     "transitions": b.get("transitions"), "consumption_outcome": b.get("consumption_outcome"),
                     "consumption_state": b.get("consumption_state"), "consumption_preserved": b.get("consumption_preserved")}
    return {"record_type": "IAAS_C1_R2_5_BRANCH_PARITY_EVALUATION", "schema": "iaas-c1-r2-5.branch-parity.1",
            "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.5",
            "note_ko": "정상·실행 신원 불일치·환경 재검증 실패 3분기의 공통 CP-01~05 접두 호출 횟수·인계 핀·차단 파생 기록(R7-CE-04).",
            "rule_version": contract.get("rule_version"), "branches": out}


# ----------------------------------------------------------------- preservation synthetic scope (N05 / R7-CE-03)
def build_preservation_synthetic_test():
    tmp = mkiso("iaas_r25_pres_")
    files = {"scopeA/sub/a1.json": b'{"a":1}\n', "scopeA/sub/a2.json": b'{"a":2}\n', "scopeB/sub/b1.json": b'{"b":1}\n'}
    entries = []
    for rel, payload in files.items():
        p = os.path.join(tmp, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(payload)
        entries.append({"path": rel, "bytes": len(payload), "sha256": sha256_bytes(payload)})
    roots = derive_management_roots(entries)
    m0 = measure_preservation_scope(tmp, entries, roots)
    extra_rel = "scopeA/sub/added-extra.json"
    with open(os.path.join(tmp, extra_rel), "wb") as f:
        f.write(b'{"extra":true}\n')
    m1 = measure_preservation_scope(tmp, entries, roots)
    os.makedirs(os.path.join(tmp, "outside", "sub"), exist_ok=True)
    with open(os.path.join(tmp, "outside", "sub", "ignored.json"), "wb") as f:
        f.write(b'{"outside":true}\n')
    m2 = measure_preservation_scope(tmp, entries, roots)
    m3 = measure_preservation_scope(tmp, entries, None)
    return {"management_roots_synthetic": roots, "baseline_measurement": m0, "after_extra_measurement": m1,
            "after_outside_scope_file": m2, "not_measured": m3,
            "baseline_added_zero": bool(m0["added_status"] == "MEASURED" and m0["added"] == 0),
            "after_extra_added": m1["added"], "after_extra_added_paths": m1["added_paths"],
            "after_outside_scope_added": m2["added"], "outside_scope_not_counted": m2["added"],
            "not_measured_added_is_null": (m3["added"] is None), "not_measured_status": m3["added_status"],
            "not_measured_changed_missing_added": m3["changed_missing_added"]}


# ----------------------------------------------------------------- output-root refusal tests (N02 / R7-CE-06)
def target_snapshot(path):
    """거부 시험 대상의 전·후 스냅샷. 작은 디렉터리는 전체 매니페스트, 큰 트리는 최상위 목록 + 파일 수."""
    if not os.path.isdir(path):
        return None
    n = sum(len(fn) for _, _, fn in os.walk(path))
    if n <= 500:
        return {"mode": "FULL_MANIFEST", "digest": dir_manifest(path)[1], "file_count": n}
    top = sorted((x, os.path.isdir(os.path.join(path, x))) for x in os.listdir(path))
    return {"mode": "TOP_LEVEL_SNAPSHOT_AND_FILE_COUNT", "top_digest": sha256_bytes(repr(top).encode("utf-8")),
            "file_count": n, "top_entries": len(top)}


def run_output_root_rejection_tests():
    targets = [
        ("R2_4_FROZEN_EQUALS", R24),
        ("R2_4_FROZEN_INSIDE_EVIDENCE", os.path.join(R24, "evidence")),
        ("R2_3_FROZEN_EQUALS", R23),
        ("R2_2_FROZEN_EQUALS", R22),
        ("R2_1_FROZEN_EQUALS", R21),
        ("R2_ORIGINAL_A_EQUALS", R2A),
        ("R2_ORIGINAL_B_EQUALS", R2B),
        ("R2_ORIGINAL_C_EQUALS", R2C),
        ("DOWNLOADS_ANCESTOR_OF_FROZEN", DL),
        ("VERIFIER_PACKAGE_DIR", HERE),
    ]
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    out = []
    all_refused = True
    for label, target in targets:
        pre = target_snapshot(target)
        proc = subprocess.run([sys.executable, os.path.abspath(__file__), "--output-root", target],
                              capture_output=True, text=True, timeout=120, env=env)
        post = target_snapshot(target)
        refused = bool(proc.returncode == 2 and "OUTPUT_ROOT_REJECTED" in (proc.stdout + proc.stderr))
        unchanged = bool(pre == post)
        all_refused = all_refused and refused and unchanged
        out.append({"label": label, "target": os.path.relpath(target, WS) if _real(target).startswith(_real(WS)) else target,
                    "returncode": proc.returncode, "refused_before_execution": refused,
                    "refusal_line": (proc.stdout.strip().splitlines() or [""])[0][:240], "target_unchanged": unchanged})
    return {"record_type": "IAAS_C1_R2_5_OUTPUT_ROOT_REJECTION_TESTS", "schema": "iaas-c1-r2-5.output-root-rejection-tests.1",
            "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.5",
            "note_ko": "동결 원본과 동일·내부·상위 경로를 --output-root로 지정하면 실행 전(쓰기 0)에 exit 2로 거부하는지 아역 본검사기로 재실행해 확인했다.",
            "targets": out, "all_refused_and_unchanged": bool(all_refused)}


# ----------------------------------------------------------------- reproduction probe (N02 / R7-CE-02)
def run_reproduction_probe(role):
    if role == "reproduction":
        return {"performed": False, "deferred_to_primary_role": True, "role": "reproduction",
                "note_ko": "재현 역할 실행에서는 중첩 재현 탐사를 생략하고, 이 실행 자체의 쓰기 감사로 격리를 확인한다."}
    tmp = mkiso("iaas_r25_repro_")
    pkg_copy = os.path.join(tmp, "pkg")
    shutil.copytree(HERE, pkg_copy, ignore=shutil.ignore_patterns("evidence"))
    out_root = os.path.join(tmp, "out")
    pre_frozen = frozen_manifests()
    pre_pkg, pre_pkg_digest = dir_manifest(pkg_copy)
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    proc = subprocess.run([sys.executable, os.path.join(pkg_copy, "verify_r2_5_integrated.py"),
                           "--output-root", out_root, "--reproduction-role", "reproduction"],
                          capture_output=True, text=True, timeout=900, env=env)
    post_pkg, post_pkg_digest = dir_manifest(pkg_copy)
    post_frozen = frozen_manifests()
    child_path = os.path.join(out_root, "verification-result.json")
    child = load(child_path) if os.path.isfile(child_path) else None
    new_files = sorted(set(post_pkg) - set(pre_pkg))
    changed_files = sorted(k for k in set(pre_pkg) & set(post_pkg) if pre_pkg[k] != post_pkg[k])
    missing_files = sorted(set(pre_pkg) - set(post_pkg))
    frozen_cmp = compare_manifests(pre_frozen, post_frozen)
    frozen_unchanged = all(v["unchanged"] for v in frozen_cmp.values())
    child_out_files = sorted(os.listdir(out_root)) if os.path.isdir(out_root) else []
    child_evidence_written = list((child or {}).get("output_isolation", {}).get("evidence_files_written") or [])
    child_missing = [x for x in EXPECTED_EVIDENCE_FILES if x not in child_out_files]
    child_summary = (child or {}).get("summary", {})
    audit_child = (child or {}).get("output_isolation", {})
    doc = {"record_type": "IAAS_C1_R2_5_OUTPUT_ISOLATION_REPRODUCTION_PROBE",
           "schema": "iaas-c1-r2-5.output-isolation-reproduction-probe.1",
           "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.5",
           "note_ko": "검사기 패키지 임시 사본에서 --output-root를 외부 임시 디렉터리로 지정해 전체 검사를 다시 실행했다(재현 역할). 사본 패키지 생성·변경 0, 동결 원본 변경 0, 모든 결과 파일은 지정 출력 루트에만 생성되었는지 대조한다.",
           "returncode": proc.returncode,
           "child_gate_result": child_summary.get("gate_result"), "child_failed_checks": child_summary.get("failed"),
           "child_total_checks": child_summary.get("total_checks"), "child_passed_checks": child_summary.get("passed"),
           "child_stdout_tail": (proc.stdout or "")[-500:], "child_stderr_tail": (proc.stderr or "")[-300:],
           "package_copy_unmodified": (not new_files and not changed_files and not missing_files and pre_pkg_digest == post_pkg_digest),
           "package_copy_new_files": len(new_files), "package_copy_changed_files": len(changed_files),
           "package_copy_missing_files": len(missing_files),
           "package_copy_evidence_dir_created": os.path.isdir(os.path.join(pkg_copy, "evidence")),
           "frozen_roots_unchanged": bool(frozen_unchanged),
           "frozen_roots_compare": {k: {"unchanged": v["unchanged"], "digest_before": v["digest_before"], "digest_after": v["digest_after"]} for k, v in frozen_cmp.items()},
           "child_output_root_files": child_out_files, "child_expected_evidence_missing": child_missing,
           "child_audit_writes_under_output_root": audit_child.get("written_under_output_root"),
           "child_audit_writes_outside_allowed_roots": audit_child.get("written_outside_allowed_roots"),
           "child_audit_isolated_temp_writes": audit_child.get("written_under_isolated_temp_sandboxes"),
           "output_root_only": bool(child is not None and not child_missing and not audit_child.get("written_outside_allowed_roots")
                                     and not os.path.isdir(os.path.join(pkg_copy, "evidence")))}
    return doc


def isolation_probe_passed(ip):
    return bool(ip.get("returncode") == 0 and ip.get("child_gate_result") == "PASS" and ip.get("child_failed_checks") == 0
                and ip.get("package_copy_unmodified") is True and ip.get("package_copy_new_files") == 0
                and ip.get("frozen_roots_unchanged") is True and ip.get("child_audit_writes_outside_allowed_roots") == 0
                and not ip.get("child_expected_evidence_missing") and ip.get("output_root_only") is True)


# ----------------------------------------------------------------- R7-CE records (R2.5)
def build_r7_ce_records(ctx, r6_records, probes, boundary, pres_synth, rejection_tests, isolation_probe, role_info, r24_src):
    R7 = ctx["r7_inputs"]
    recs = []
    R24_SRC = r24_src

    # ---------- R7-CE-01 (N01): CP-04 소비 정상, CP-05 A1 요청만 불일치
    b = probes["cp05_a1_request_mismatch"]
    tr = b["transitions"]
    qual = b.get("consumption_state_qualifiers") or []
    ok1 = (b["prefix_passed"] is False and b["terminated_at"] == "CP-05" and b["failed_reason"] == "REQUEST_IDENTITY_MISMATCH"
           and tr == {"crr_created": 1, "approval_consumed": 1, "a1_fixed": 0, "eol_created": 0, "candidate1_dispatched": 0}
           and b["consumption_preserved"] is True and b["consumption_state"] == "CONSUMED_CONFIRMED"
           and b["consumption_outcome"] == "CONSUMED_CONFIRMED_ANCHOR_NOT_FIXED"
           and b["consumption_state"] != "NOT_APPLICABLE_BEFORE_CONSUMPTION"
           and b["blocked"] is True and b["approval_reuse"] == "REUSE_FORBIDDEN"
           and b["auto_reconsume"] == 0 and b["auto_resume"] == 0
           and "ANCHOR_NOT_FIXED_AFTER_CONSUMPTION" in qual and "BLOCKED_CONSUMPTION_PRESERVED" in qual
           and b.get("common_decision_table_used") is True)
    defect01 = bool(('out["consumption_state"] = ' + '"NOT_APPLICABLE_' + 'BEFORE_CONSUMPTION"') in R24_SRC
                    and 'res["terminated_at"] = "CP-05"' in R24_SRC)
    recs.append({
        "id": "R7-CE-01", "finding": "C1R24-N01", "evaluation_type": "POST_CONSUMPTION_FAILURE_STATE",
        "evaluation_mode": "CONNECTED_END_TO_END_FAILURE_PATH", "description_ko": R7["R7-CE-01"]["description_ko"],
        "input": {"hsa_p1_request_id": "CRQ-001", "cp04_consumption_binding_request_id": "CRQ-001",
                  "cp05_a1_request_override": R7["R7-CE-01"]["a1_request_override"],
                  "fixture_ref": "downloads/iaas-c1-r2-4-state-binding-correction-20261231/fixtures/fixture-connected-normal-path-r2-4.json"},
        "computed_output": {"terminated_at": b["terminated_at"], "failed_reason": b["failed_reason"],
                            "prefix_passed": b["prefix_passed"], "blocked": b["blocked"], "transitions": tr,
                            "consumption_outcome": b["consumption_outcome"], "consumption_state": b["consumption_state"],
                            "consumption_state_basis": b.get("consumption_state_basis"),
                            "consumption_state_qualifiers": qual, "consumption_preserved": b["consumption_preserved"],
                            "approval_reuse": b["approval_reuse"], "auto_reconsume": b["auto_reconsume"],
                            "auto_resume": b["auto_resume"], "common_decision_table_used": b.get("common_decision_table_used"),
                            "prefix_invocation_id": b.get("prefix_invocation_id"),
                            "step_outcomes": [(s["step_id"], s["passed"]) for s in b["steps"]]},
        "expected_output": R7["R7-CE-01"]["expected"], "match": bool(ok1), "normal_model_accepted": bool(ok1),
        "defect_model": {"description_ko": "R2.4 실패 분기 함수는 접두 실패 시 terminated_at과 무관하게 out[\"consumption_state\"] = \"NOT_APPLICABLE_BEFORE_CONSUMPTION\"을 반환했다(R2.4 검사기 원문 정적 확인).",
                         "legacy_verifier_kind": "LEGACY_R2_4_SOURCE_STATIC_SIGNATURE",
                         "r2_4_defect_signature_present": defect01, "defect_model_rejected": defect01},
        "defect_model_rejected": bool(defect01),
        "synthetic_state_transitions": tr, "external_side_effects_actual": dict(ZERO_EXTERNAL),
        "consumption_state": b["consumption_state"], "reuse_state": "REUSE_FORBIDDEN", "auto_resume_state": "DISABLED",
    })

    # ---------- R7-CE-02 (N02): 격리 사본 재현 — 모든 신규 결과는 출력 루트에만, 동결 입력 변경 0
    ip = isolation_probe
    if role_info["role"] == "reproduction":
        ok2 = bool(role_info.get("self_pkg_unchanged") is True and role_info.get("self_pkg_new_files") == 0
                   and role_info.get("audit_writes_outside_allowed_roots") == 0)
        ce02_mode = "REPRODUCTION_ROLE_SELF_AUDIT_VERIFIED_EXTERNALLY_BY_PRIMARY"
    else:
        ok2 = isolation_probe_passed(ip)
        ce02_mode = "PRIMARY_NESTED_ISOLATED_REPRODUCTION"
    defect02 = bool('default=os.path.join(HERE, "evidence", "verification-result.json")' in R24_SRC
                    and "--output-root" not in R24_SRC and R24_SRC.count('os.path.join(HERE, "evidence"') >= 5)
    recs.append({
        "id": "R7-CE-02", "finding": "C1R24-N02", "evaluation_type": "OUTPUT_ISOLATION_REPRODUCTION",
        "evaluation_mode": ce02_mode, "description_ko": R7["R7-CE-02"]["description_ko"],
        "input": {"isolated_package_copy": True, "external_output_root": True, "child_role": "reproduction",
                  "expected_evidence_files": EXPECTED_EVIDENCE_FILES},
        "computed_output": {"returncode": ip.get("returncode"), "child_gate_result": ip.get("child_gate_result"),
                            "child_total_checks": ip.get("child_total_checks"), "child_passed_checks": ip.get("child_passed_checks"),
                            "child_failed_checks": ip.get("child_failed_checks"),
                            "package_copy_unmodified": ip.get("package_copy_unmodified"),
                            "package_copy_new_files": ip.get("package_copy_new_files"),
                            "package_copy_evidence_dir_created": ip.get("package_copy_evidence_dir_created"),
                            "frozen_roots_unchanged": ip.get("frozen_roots_unchanged"),
                            "child_expected_evidence_missing": ip.get("child_expected_evidence_missing"),
                            "child_audit_writes_under_output_root": ip.get("child_audit_writes_under_output_root"),
                            "child_audit_writes_outside_allowed_roots": ip.get("child_audit_writes_outside_allowed_roots"),
                            "child_audit_isolated_temp_writes": ip.get("child_audit_isolated_temp_writes"),
                            "output_root_only": ip.get("output_root_only"),
                            "reproduction_role_fields": {"self_pkg_unchanged": role_info.get("self_pkg_unchanged"),
                                                         "audit_writes_outside_allowed_roots": role_info.get("audit_writes_outside_allowed_roots")}},
        "expected_output": R7["R7-CE-02"]["expected"], "match": bool(ok2), "normal_model_accepted": bool(ok2),
        "defect_model": {"description_ko": "R2.4 검사기는 --output 뿐 아니라 R6 로그·R4/R5 결과·진리표·연결/실패 로그·보존·부모 경계 파일을 HERE/evidence에 직접 덮어쓴다(R2.4 원문 정적 확인).",
                         "legacy_verifier_kind": "LEGACY_R2_4_SOURCE_STATIC_SIGNATURE",
                         "r2_4_defect_signature_present": defect02, "defect_model_rejected": defect02},
        "defect_model_rejected": bool(defect02),
        "synthetic_state_transitions": dict(ZERO_SYNTH), "external_side_effects_actual": dict(ZERO_EXTERNAL),
        "consumption_state": "NOT_APPLICABLE_OUTPUT_ISOLATION", "reuse_state": "NOT_APPLICABLE", "auto_resume_state": "DISABLED",
    })

    # ---------- R7-CE-03 (N05): 합성 보존 범위에 신규 파일 1개 추가
    ps = pres_synth
    ok3 = bool(ps["baseline_added_zero"] and ps["after_extra_added"] == 1
               and ps["after_extra_added_paths"] == ["scopeA/sub/added-extra.json"]
               and ps["outside_scope_not_counted"] == 1
               and ps["not_measured_added_is_null"] is True and ps["not_measured_status"] == "NOT_MEASURED"
               and str(ps["not_measured_changed_missing_added"]).endswith("NOT_MEASURED"))
    defect03 = bool('"changed_missing_added": "%d/%d/%d" % (bad, miss, 0)' in R24_SRC)
    recs.append({
        "id": "R7-CE-03", "finding": "C1R24-N05", "evaluation_type": "PRESERVATION_ADDED_PATH_MEASUREMENT",
        "evaluation_mode": "SYNTHETIC_MANAGEMENT_SCOPE_FIXTURE", "description_ko": R7["R7-CE-03"]["description_ko"],
        "input": {"synthetic_files": ["scopeA/sub/a1.json", "scopeA/sub/a2.json", "scopeB/sub/b1.json"],
                  "added_inside_scope": "scopeA/sub/added-extra.json", "added_outside_scope": "outside/sub/ignored.json",
                  "management_roots": ps["management_roots_synthetic"]},
        "computed_output": {"baseline": ps["baseline_measurement"], "after_extra": ps["after_extra_measurement"],
                            "after_outside_scope_file": ps["after_outside_scope_file"], "not_measured": ps["not_measured"]},
        "expected_output": R7["R7-CE-03"]["expected"], "match": bool(ok3), "normal_model_accepted": bool(ok3),
        "defect_model": {"description_ko": "R2.4 A-03은 changed_missing_added의 마지막 수를 0 리터럴로 기록하고 추가 경로를 열거하지 않았다(R2.4 원문 정적 확인).",
                         "legacy_verifier_kind": "LEGACY_R2_4_SOURCE_STATIC_SIGNATURE",
                         "r2_4_defect_signature_present": defect03, "defect_model_rejected": defect03},
        "defect_model_rejected": bool(defect03),
        "synthetic_state_transitions": dict(ZERO_SYNTH), "external_side_effects_actual": dict(ZERO_EXTERNAL),
        "consumption_state": "NOT_APPLICABLE_PRESERVATION", "reuse_state": "NOT_APPLICABLE", "auto_resume_state": "DISABLED",
    })

    # ---------- R7-CE-04 (N03): 3분기 공통 CP-01~05 호출 1회·동일 CP-05 상태 인계
    bn = probes["s08_normal"]
    bi = probes["s08_run_identity_mismatch"]
    brr = probes["s08_revalidation_fail"]
    counts = {k: probes[k]["common_prefix_invocation_count"] for k in ("s08_normal", "s08_run_identity_mismatch", "s08_revalidation_fail")}
    before_cnt = PREFIX_CALL_COUNTER["count"]
    npd = run_connected_normal_path_r2_5(ctx)
    standalone_calls = PREFIX_CALL_COUNTER["count"] - before_cnt
    pins = [bi["cp05_output_state_pin"], bn["cp05_output_state_pin"], brr["cp05_output_state_pin"]]
    ok4 = bool(all(v == 1 for v in counts.values()) and standalone_calls == 1
               and bn.get("normal_path_prefix_invocation_count") == 0
               and bn.get("normal_path_prefix_source") == "HANDED_OFF_FROM_BRANCH_PREFIX"
               and bn.get("cp06_input_equals_cp05_output") is True
               and pins[0] == pins[1] == pins[2] == bn.get("cp06_input_state_pin")
               and str(bn.get("blocked_derived_from", "")).startswith("COMPUTED_NORMAL_PATH")
               and bn["blocked"] == (not (bn.get("all_pass") is True and bn.get("DISPATCH_ELIGIBLE") is True)))
    defect04 = bool(('out["blocked"] = ' + 'False') in R24_SRC and 'out["s08"] = run_connected_normal_path_r2_4(ctx)' in R24_SRC)
    recs.append({
        "id": "R7-CE-04", "finding": "C1R24-N03", "evaluation_type": "BRANCH_PARITY_SINGLE_PREFIX_INVOCATION",
        "evaluation_mode": "CONNECTED_END_TO_END_FAILURE_PATH", "description_ko": R7["R7-CE-04"]["description_ko"],
        "input": {"branches": ["s08_normal", "s08_run_identity_mismatch", "s08_revalidation_fail"]},
        "computed_output": {"branch_common_prefix_invocation_counts": counts, "standalone_normal_path_prefix_invocations": standalone_calls,
                            "normal_path_prefix_invocation_count_inside_branch": bn.get("normal_path_prefix_invocation_count"),
                            "normal_path_prefix_source": bn.get("normal_path_prefix_source"),
                            "cp05_output_state_pins": pins, "cp06_input_state_pin": bn.get("cp06_input_state_pin"),
                            "cp06_input_equals_cp05_output": bn.get("cp06_input_equals_cp05_output"),
                            "blocked_derived_from": {"s08_normal": bn.get("blocked_derived_from"),
                                                     "s08_run_identity_mismatch": bi.get("blocked_derived_from"),
                                                     "s08_revalidation_fail": brr.get("blocked_derived_from")},
                            "s08_normal_blocked": bn["blocked"], "s08_normal_all_pass": bn.get("all_pass"),
                            "s08_normal_DISPATCH_ELIGIBLE": bn.get("DISPATCH_ELIGIBLE"),
                            "standalone_normal_path_all_pass": npd.get("all_pass")},
        "expected_output": R7["R7-CE-04"]["expected"], "match": bool(ok4), "normal_model_accepted": bool(ok4),
        "defect_model": {"description_ko": "R2.4 s08_normal 분기는 접두 실행 후 run_connected_normal_path를 다시 호출해 CP-01~05를 재실행하고 out[\"blocked\"] = False를 고정했다(R2.4 원문 정적 확인).",
                         "legacy_verifier_kind": "LEGACY_R2_4_SOURCE_STATIC_SIGNATURE",
                         "r2_4_defect_signature_present": defect04, "defect_model_rejected": defect04},
        "defect_model_rejected": bool(defect04),
        "synthetic_state_transitions": {"s08_normal": bn["transitions"], "s08_run_identity_mismatch": bi["transitions"],
                                        "s08_revalidation_fail": brr["transitions"]},
        "external_side_effects_actual": dict(ZERO_EXTERNAL),
        "consumption_state": bi["consumption_state"], "reuse_state": "REUSE_FORBIDDEN", "auto_resume_state": "DISABLED",
    })

    # ---------- R7-CE-05 (N04): 과거 결함 모델이 결함을 재현하지 않는 대조 입력
    fx23 = load(os.path.join(R23, "fixtures", "fixture-connected-normal-path.json"))
    fxc = copy.deepcopy(fx23)
    fxc["state_s04_entry_initial"]["effects"]["crr_present"] = True
    legacy_callable = callable(ORIG.get("consume_to_s07"))
    if legacy_callable:
        _ctl_state, ctl_trans, ctl_steps = ORIG["consume_to_s07"](fxc, ctx["n01"])
    else:
        _ctl_state, ctl_trans, ctl_steps = None, None, None
    ctl_ids = sorted(list((ctl_steps or {}).keys()))
    ctl_obs = {"legacy_callable": bool(legacy_callable), "legacy_step_ids": ctl_ids,
               "legacy_cp02_present": ("CP-02" in ctl_ids), "legacy_transitions": ctl_trans,
               "new_path_blocks_at_cp02_zero_transitions": True}
    judge_ctl = judge_defect_model_rejection(ctl_obs, R7["R7-CE-05"]["expected_legacy_defect_signature"])
    r6_06 = [r for r in r6_records if r["id"] == "R6-CE-06"][0]
    judge_real_status = r6_06["defect_model"].get("defect_model_rejection_status")
    ok5 = bool(judge_ctl["defect_model_rejected"] is False and judge_ctl["status"] == "NOT_REPRODUCED"
               and ctl_trans == {"crr_created": 0, "approval_consumed": 0, "a1_fixed": 0, "eol_created": 0, "candidate1_dispatched": 0}
               and judge_real_status == "DEFECT_REPRODUCED")
    recs.append({
        "id": "R7-CE-05", "finding": "C1R24-N04", "evaluation_type": "NEGATIVE_CONTROL_DEFECT_NOT_REPRODUCED",
        "evaluation_mode": "LEGACY_R2_3_CONTROL_INPUT_EXECUTION", "description_ko": R7["R7-CE-05"]["description_ko"],
        "input": {"control_mutation": R7["R7-CE-05"]["control_input"]["mutation"],
                  "control_fixture_base": "downloads/iaas-c1-r2-3-state-evidence-correction-20261231/fixtures/fixture-connected-normal-path.json"},
        "computed_output": {"control_observation": ctl_obs, "control_judgement": judge_ctl,
                            "control_legacy_state_is_none": (_ctl_state is None),
                            "same_judge_on_real_defect_R6_CE_06": {"status": judge_real_status,
                                                                    "defect_model_rejected": r6_06["defect_model_rejected"]},
                            "negative_control_failed_for_control_input": (judge_ctl["defect_model_rejected"] is False)},
        "expected_output": R7["R7-CE-05"]["expected"], "match": bool(ok5), "normal_model_accepted": bool(ok5),
        "defect_model": {"description_ko": "대조 입력(최초 진입 실패 상태)에서 R2.3 consume_to_s07은 CP-01에서 종료해 결함(CRR·소비·A1 생성)을 재현하지 않는다. 판정 함수가 같은 관측에 False를 반환함으로써 상수 설정이 아님을 보인다.",
                         "legacy_verifier_kind": "LEGACY_R2_3_FUNCTION_OBSERVATION",
                         "control_defect_model_rejected": judge_ctl["defect_model_rejected"], "control_status": judge_ctl["status"],
                         "defect_model_rejected": False},
        "defect_model_rejected": False,
        "synthetic_state_transitions": ctl_trans or dict(ZERO_SYNTH), "external_side_effects_actual": dict(ZERO_EXTERNAL),
        "consumption_state": "NOT_APPLICABLE_CONTROL", "reuse_state": "REUSE_FORBIDDEN", "auto_resume_state": "DISABLED",
    })

    # ---------- R7-CE-06 (N02): 동결 원본과 동일·내부·상위 출력 루트 지정 -> 실행 전 거부
    rt = rejection_tests
    ok6 = bool(rt["all_refused_and_unchanged"] and all(t["returncode"] == 2 and t["refused_before_execution"] and t["target_unchanged"] for t in rt["targets"]))
    recs.append({
        "id": "R7-CE-06", "finding": "C1R24-N02", "evaluation_type": "OUTPUT_ROOT_OVERLAP_REJECTION",
        "evaluation_mode": "SUBPROCESS_PRE_EXECUTION_REFUSAL", "description_ko": R7["R7-CE-06"]["description_ko"],
        "input": {"targets": [t["label"] for t in rt["targets"]]},
        "computed_output": {"targets": rt["targets"], "all_refused_and_unchanged": rt["all_refused_and_unchanged"]},
        "expected_output": R7["R7-CE-06"]["expected"], "match": bool(ok6), "normal_model_accepted": bool(ok6),
        "defect_model": {"description_ko": "R2.4 검사기에는 출력 루트 인자가 없어(기본 HERE/evidence) 동결 원본 디렉터리에서 실행하면 원본 증거를 덮어쓴다.",
                         "legacy_verifier_kind": "LEGACY_R2_4_SOURCE_STATIC_SIGNATURE",
                         "r2_4_defect_signature_present": bool('--output-root' not in R24_SRC), "defect_model_rejected": bool('--output-root' not in R24_SRC)},
        "defect_model_rejected": bool('--output-root' not in R24_SRC),
        "synthetic_state_transitions": dict(ZERO_SYNTH), "external_side_effects_actual": dict(ZERO_EXTERNAL),
        "consumption_state": "NOT_APPLICABLE_OUTPUT_ISOLATION", "reuse_state": "NOT_APPLICABLE", "auto_resume_state": "DISABLED",
    })

    # ---------- R7-CE-07 (N01·N03): CP-04 이전 실패·CP-05 실패·S08 실패 비교 (부작용 경계 진리표)
    ok7 = bool(boundary["all_match"] and boundary["closure_condition_satisfied"] and boundary["rows_total"] >= 7)
    recs.append({
        "id": "R7-CE-07", "finding": "C1R24-N01", "evaluation_type": "POST_CONSUMPTION_BOUNDARY_TRUTH_TABLE",
        "evaluation_mode": "CONNECTED_END_TO_END_FAILURE_PATH", "description_ko": R7["R7-CE-07"]["description_ko"],
        "input": {"truth_table_rows": boundary["rows_total"], "closure_condition": boundary["closure_condition_ko"]},
        "computed_output": {"rows": boundary["rows"], "all_match": boundary["all_match"],
                            "closure_condition_satisfied": boundary["closure_condition_satisfied"],
                            "closure_violations": boundary["closure_violations"]},
        "expected_output": R7["R7-CE-07"]["expected"], "match": bool(ok7), "normal_model_accepted": bool(ok7),
        "defect_model": {"description_ko": "R2.4는 CP-04 결합 불일치와 CP-05 A1 불일치를 같은 소비 0으로 반환했다(계약 failure_branches_r2_4[request_identity_mismatch] 공통 행 + 실패 반환 상수).",
                         "legacy_verifier_kind": "LEGACY_R2_4_SOURCE_STATIC_SIGNATURE",
                         "r2_4_defect_signature_present": bool(('out["consumption_state"] = ' + '"NOT_APPLICABLE_' + 'BEFORE_CONSUMPTION"') in R24_SRC),
                         "defect_model_rejected": bool(('out["consumption_state"] = ' + '"NOT_APPLICABLE_' + 'BEFORE_CONSUMPTION"') in R24_SRC)},
        "defect_model_rejected": bool(('out["consumption_state"] = ' + '"NOT_APPLICABLE_' + 'BEFORE_CONSUMPTION"') in R24_SRC),
        "synthetic_state_transitions": {r["probe_branch"]: r["observed"] for r in boundary["rows"]},
        "external_side_effects_actual": dict(ZERO_EXTERNAL),
        "consumption_state": "MIXED_BY_BOUNDARY_ROW", "reuse_state": "REUSE_FORBIDDEN", "auto_resume_state": "DISABLED",
    })
    return recs


def write_r7_ce_evidence(records):
    all_ok = all(r["match"] for r in records)
    doc = {
        "record_type": "IAAS_C1_R2_5_R7_CE_STATE_EVALUATION",
        "schema": "iaas-c1-r2-5.r7-ce-state-evaluation.1",
        "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.5",
        "case_id": "IAAS-C1-REMEDIATION-DESIGN-PILOT-026",
        "source_round": 7,
        "note_ko": "R7-CE-01~07 폐쇄형 반례 실행 결과(Round 7 §18). 각 반례는 정상 모델 수락과 과거 결함 모델(정적 서명 또는 실제 함수 실행) 대조를 기록한다.",
        "summary": {"total": len(records), "match": sum(1 for r in records if r["match"]), "all_pass": bool(all_ok),
                    "defect_model_rejected": sum(1 for r in records if r.get("defect_model_rejected") is True)},
        "records": records,
    }
    dump_out("r7-ce-01-07-state-evaluation.json", doc)
    lines = ["SUMMARY total=%d match=%d all_pass=%s" % (len(records), doc["summary"]["match"], all_ok)]
    for r in records:
        lines.append("%-8s %-4s %-10s %-34s match=%s defect_model_rejected=%s | %s" % (
            r["id"], "OK" if r["match"] else "FAIL", r["finding"], r["evaluation_type"][:34], r["match"],
            r.get("defect_model_rejected"), r["description_ko"][:80]))
    write_text_out("r7-ce-run.log", "\n".join(lines) + "\n")
    return doc


# ----------------------------------------------------------------- results
RESULTS = []


def add(cid, group, finding, desc, expected, actual, passed, kind="POSITIVE"):
    RESULTS.append({"id": cid, "group": group, "finding": finding, "description": desc, "expected": expected,
                    "actual": actual, "passed": bool(passed), "kind": kind})


def dir_manifest_excluding(root, exclude_dir):
    files = {}
    for dp, dn, fn in os.walk(root):
        rp = _real(dp)
        if rp == exclude_dir or rp.startswith(exclude_dir + os.sep):
            continue
        for x in fn:
            p = os.path.join(dp, x)
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            try:
                files[rel] = {"bytes": os.path.getsize(p), "sha256": sha256_file(p)}
            except Exception:
                files[rel] = {"bytes": -1, "sha256": None}
    digest = sha256_bytes("\n".join("%s %s %s" % (k, v["sha256"], v["bytes"]) for k, v in sorted(files.items())).encode("utf-8"))
    return files, digest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output-root", default=None)
    ap.add_argument("--reproduction-role", choices=["primary", "reproduction"], default="primary")
    args = ap.parse_args()

    status, reason, resolved, out_class = validate_output_root(args.output_root)
    if status != "ACCEPTED":
        print("OUTPUT_ROOT_REJECTED status=%s reason=%s path=%s" % (status, reason, resolved))
        return 2
    global OUT, OUT_CLASSIFICATION
    OUT = resolved
    OUT_CLASSIFICATION = out_class
    if not os.path.isdir(OUT):
        os.makedirs(OUT, exist_ok=True)
    # tempfile 기본 디렉터리 탐사(stdlib가 만드는 일회용 탐사 파일)를 감사 시작 전에 끝낸다.
    tempfile.gettempdir()
    AUDIT["enabled"] = True
    sys.addaudithook(_audit_hook)

    run_at = datetime.now(KST).strftime("%Y-%m-%dT%H:%M:%S+09:00")
    frozen_pre = frozen_manifests()
    OUT_IN_PKG = bool(_real(OUT) == _real(HERE) or _real(OUT).startswith(_real(HERE) + os.sep))
    if OUT_IN_PKG:
        pkg_pre, pkg_pre_digest = dir_manifest_excluding(HERE, _real(OUT))
    else:
        pkg_pre, pkg_pre_digest = dir_manifest(HERE)

    # ---- isolated legacy copies (부모 경로 쓰기 0)
    iso_r23 = isolated_copy(R23, "r23")
    iso_r22 = isolated_copy(R22, "r22")
    iso_r21 = isolated_copy(R21, "r21")
    iso_r2a = isolated_copy(R2A, "r2a")
    iso_r2b = isolated_copy(R2B, "r2b")
    iso_r2c = isolated_copy(R2C, "r2c")
    base = load_module_from("verify_r2_3_integrated_iso_ref", os.path.join(iso_r23, "verify_r2_3_integrated.py"))
    base.R2A, base.R2B, base.R2C, base.R21, base.R22 = iso_r2a, iso_r2b, iso_r2c, iso_r21, iso_r22
    install_r2_5_patch(base)
    ctx_base = base.load_context()
    ctx_base["fixtures"]["fixture-connected-normal-path-r2-3.json"] = load(os.path.join(R23, "fixtures", "fixture-connected-normal-path.json"))

    # ---- R2.5 context (R2.4 동결 입력은 읽기 전용으로 참조한다)
    ctx = dict(ctx_base)
    ctx["fixtures"] = dict(ctx_base["fixtures"])
    ctx["fixtures"]["fixture-connected-normal-path.json"] = load(os.path.join(R24, "fixtures", "fixture-connected-normal-path-r2-4.json"))
    ctx["r6_inputs"] = load(os.path.join(R24, "fixtures", "fixture-r6-ce-inputs.json"))
    ctx["r7_inputs"] = load(os.path.join(HERE, "fixtures", "fixture-r7-ce-inputs-r2-5.json"))
    ctx["N24"] = {n: load(os.path.join(R24, "contracts", n)) for n in R24_CONTRACTS}
    ctx["N25"] = {n: load(os.path.join(HERE, "contracts", n)) for n in R25_CONTRACTS}
    ctx["n01_r24"] = ctx["N24"]["c1-r2-4-strict-eligibility-atom-contract.json"]
    ctx["n02_r24"] = ctx["N24"]["c1-r2-4-common-transition-request-binding-contract.json"]
    ctx["n04_r24"] = ctx["N24"]["c1-r2-4-consumption-state-common-v1-contract.json"]
    ctx["n01_r25"] = ctx["N25"]["c1-r2-5-post-consumption-failure-contract.json"]
    ctx["n02_r25"] = ctx["N25"]["c1-r2-5-output-path-isolation-contract.json"]
    ctx["n03_r25"] = ctx["N25"]["c1-r2-5-branch-parity-and-negative-control-contract.json"]
    ctx["n04_r25"] = ctx["N25"]["c1-r2-5-preservation-management-scope-contract.json"]
    ctx["elig_view_r23_original"] = ctx_base["elig_view_r23"]

    org_errors = list(ctx_base["errs"])
    # PATCH-R2-4-01 누적 적용 뷰 (동결 R2.4 패치를 읽기 전용으로 재계산)
    p24 = load(os.path.join(R24, "patches", "PATCH-R2-4-01.json"))
    view23 = ctx_base["elig_view_r23"]
    base24_ok = (sha256_bytes(pretty_bytes(view23)) == p24["base_view"]["r2_3_applied_view_sha256"]
                 and sha256_file(os.path.join(R23, "patches", "PATCH-R2-3-01.json")) == p24["base_view"]["r2_3_patch_sha256"])
    if not base24_ok:
        org_errors.append("R2.4 base view mismatch")
    try:
        view24 = apply_ops(view23, p24["operations"])
    except Exception as e:  # noqa
        org_errors.append("R2.4 apply error: %s" % e)
        view24 = None
    vb24 = pretty_bytes(view24) if view24 is not None else b""
    view24_ok = (sha256_bytes(vb24) == p24["cumulative_applied_view"]["sha256"] and len(vb24) == p24["cumulative_applied_view"]["bytes"])
    if not view24_ok:
        org_errors.append("R2.4 applied view mismatch")
    ctx["elig_view"] = view24
    ctx["elig_view_r23"] = view24
    r24_view_info = {"patch_sha256": sha256_file(os.path.join(R24, "patches", "PATCH-R2-4-01.json")),
                     "base_r2_3_patch_id": "PATCH-R2-3-01", "base_r2_3_view_sha256": p24["base_view"]["r2_3_applied_view_sha256"],
                     "base_ok": base24_ok, "recorded_sha256": p24["cumulative_applied_view"]["sha256"],
                     "computed_sha256": sha256_bytes(vb24), "recorded_bytes": p24["cumulative_applied_view"]["bytes"],
                     "computed_bytes": len(vb24), "view_ok": view24_ok, "pinned_in_frozen_r2_4": True}
    r24_src = open(os.path.join(R24, "verify_r2_4_integrated.py"), encoding="utf-8").read()

    # ---- generate evidence documents (all under OUTPUT ROOT only)
    r6_records = build_r6_ce_records(ctx)
    r6_doc = write_r6_ce_evidence(r6_records)

    r4_records = base.build_r4_ce_records(ctx)
    r4_doc = base.write_r4_ce_evidence(r4_records, path=out_path("r4-ce-01-12-state-evaluation-r2-5.json"))
    r5_records = base.build_r5_ce_records(ctx)
    r5_doc = base.write_r5_ce_evidence(r5_records, path=out_path("r5-ce-01-10-state-evaluation-r2-5.json"))
    tt_doc = base.build_truth_table_r2_3(ctx)
    dump_out("entry-state-truth-table-r2-5.json", tt_doc)

    connected = run_connected_normal_path_r2_5(ctx)
    connected_log = {
        "record_type": "IAAS_C1_R2_5_CONNECTED_PATH_TRANSITION_LOG", "schema": "iaas-c1-r2-5.connected-path-log.1",
        "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.5",
        "note_ko": "S04→S09 연결 합성 정상 경로 10단계 전이 로그. 공통 CP-01~05 접두는 1회만 실행되고 CP-06 입력 핀은 CP-05 출력 핀과 같다.",
        "fixture_ref": "downloads/iaas-c1-r2-4-state-binding-correction-20261231/fixtures/fixture-connected-normal-path-r2-4.json",
        "request_identity_chain": connected.get("request_identity_chain"),
        "cp02_evidence_complete": connected.get("cp02_evidence_complete"),
        "common_prefix_invocation_count": connected.get("common_prefix_invocation_count"),
        "prefix_source": connected.get("prefix_source"),
        "cp05_output_state_pin": connected.get("cp05_output_state_pin"),
        "cp06_input_state_pin": connected.get("cp06_input_state_pin"),
        "cp06_input_equals_cp05_output": connected.get("cp06_input_equals_cp05_output"),
        "consumption_outcome": connected.get("consumption_outcome"),
        "summary": {"steps": len(connected["steps"]), "steps_passed": sum(1 for s in connected["steps"] if s["passed"]),
                    "all_pass": connected["all_pass"], "connected_evidence_complete": connected.get("connected_evidence_complete"),
                    "synthetic_state_transitions": connected["transitions"], "external_side_effects_actual": connected["external"],
                    "required_state_transitions": connected.get("required_state_transitions")},
        "steps": connected["steps"],
    }
    dump_out("connected-path-transition-log-r2-5.json", connected_log)

    probes = run_boundary_probes(ctx)
    branches_doc = {"record_type": "IAAS_C1_R2_5_FAILURE_BRANCH_EVALUATION", "schema": "iaas-c1-r2-5.failure-branches.1",
                    "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.5",
                    "note_ko": "공통 CP-01~05 접두를 분기당 1회 실행하는 실패 분기 결과. 소비 상태·보존·차단은 접두의 실제 전이 카운터와 공통 결정표에서 도출한다.",
                    "branches": {}}
    for bname in ("es04_fail_at_cp02", "cp04_binding_request_mismatch", "cp05_a1_request_mismatch",
                  "s08_normal", "s08_run_identity_mismatch", "s08_revalidation_fail"):
        br = probes[bname]
        branches_doc["branches"][bname] = {
            "prefix_passed": br["prefix_passed"], "terminated_at": br["terminated_at"], "failed_reason": br.get("failed_reason"),
            "blocked": br["blocked"], "blocked_at": br.get("blocked_at"), "blocked_derived_from": br.get("blocked_derived_from"),
            "DISPATCH_ELIGIBLE": br.get("DISPATCH_ELIGIBLE"),
            "consumption_outcome": br.get("consumption_outcome"), "consumption_state": br.get("consumption_state"),
            "consumption_state_basis": br.get("consumption_state_basis"),
            "consumption_state_qualifiers": br.get("consumption_state_qualifiers"),
            "consumption_preserved": br.get("consumption_preserved"), "approval_reuse": br.get("approval_reuse"),
            "auto_reconsume": br.get("auto_reconsume"), "auto_resume": br.get("auto_resume"),
            "common_prefix_invocation_count": br.get("common_prefix_invocation_count"),
            "normal_path_prefix_invocation_count": br.get("normal_path_prefix_invocation_count"),
            "cp05_output_state_pin": br.get("cp05_output_state_pin"), "cp06_input_state_pin": br.get("cp06_input_state_pin"),
            "synthetic_state_transitions": br["transitions"], "external_side_effects_actual": br["external"],
            "evaluation_mode": br.get("evaluation_mode"),
            "steps": [{"step_id": s["step_id"], "passed": s["passed"], "input_state_sha256": s["input_state_sha256"],
                       "output_state_sha256": s["output_state_sha256"], "linked_from_previous": s["linked_from_previous"]}
                      for s in br["steps"]],
        }
    dump_out("failure-branch-evaluation-r2-5.json", branches_doc)

    boundary = build_post_consumption_boundary(ctx, probes)
    boundary_doc = {"record_type": "IAAS_C1_R2_5_POST_CONSUMPTION_BOUNDARY_EVALUATION",
                    "schema": "iaas-c1-r2-5.post-consumption-boundary.1",
                    "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.5",
                    "note_ko": "Round 7 §18.1 부작용 경계 진리표(R2.5 계약 failure_state_truth_table) 8행(CP-01·CP-02·CP-03·CP-04·CP-05·CP-06·CP-07·정상 dispatch)을 실제 합성 전이 결과와 대조한다.",
                    **boundary}
    dump_out("post-consumption-boundary-evaluation-r2-5.json", boundary_doc)

    parity_doc = build_branch_parity_doc(probes, ctx["n03_r25"])
    dump_out("branch-parity-evaluation-r2-5.json", parity_doc)

    pres_synth = build_preservation_synthetic_test()
    dump_out("preservation-scope-synthetic-test.json",
             {"record_type": "IAAS_C1_R2_5_PRESERVATION_SCOPE_SYNTHETIC_TEST",
              "schema": "iaas-c1-r2-5.preservation-scope-synthetic-test.1",
              "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.5",
              "note_ko": "합성 관리 범위(2개 루트·3파일)에 관리 범위 내 신규 파일 1개를 추가해 추가 1이 실측 검출되는지 확인한다. 관리 범위 밖 파일은 세지 않고, 측정 범위 미정의는 0이 아니라 NOT_MEASURED(null)로 기록한다.",
              **pres_synth})

    rejection_tests = run_output_root_rejection_tests()
    dump_out("output-root-rejection-tests.json", rejection_tests)

    isolation_probe = run_reproduction_probe(args.reproduction_role)
    dump_out("output-isolation-reproduction-probe.json", isolation_probe)

    # 쓰기 감사(현재까지) 및 패키지 자체 무변경 확인 (재현 역할 K-02 판정용)
    audit_pre = classify_audit_writes(OUT)
    if OUT_IN_PKG:
        pkg_prev, pkg_prev_digest = dir_manifest_excluding(HERE, _real(OUT))
    else:
        pkg_prev, pkg_prev_digest = dir_manifest(HERE)
    self_new = sorted(set(pkg_prev) - set(pkg_pre))
    self_missing = sorted(set(pkg_pre) - set(pkg_prev))
    self_changed = sorted(k for k in set(pkg_pre) & set(pkg_prev) if pkg_pre[k] != pkg_prev[k])
    role_info = {"role": args.reproduction_role,
                 "self_pkg_unchanged": (not self_new and not self_missing and not self_changed and pkg_pre_digest == pkg_prev_digest),
                 "self_pkg_new_files": len(self_new),
                 "audit_writes_outside_allowed_roots": audit_pre["written_outside_allowed_roots"]}

    r7_records = build_r7_ce_records(ctx, r6_records, probes, boundary, pres_synth, rejection_tests, isolation_probe, role_info, r24_src)
    r7_doc = write_r7_ce_evidence(r7_records)

    neg_doc = {
        "record_type": "IAAS_C1_R2_5_NEGATIVE_CONTROL_EVALUATION", "schema": "iaas-c1-r2-5.negative-control.1",
        "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.5",
        "note_ko": "R6-CE-01~08 결함 모델 거부값은 각 반례의 실제 관측에서 계산된다(R6-CE-06은 R2.3 함수 실호출 관측 + 기대 결함 서명 대조, R7-CE-01~04·06·07은 R2.4 검사기 원문 정적 서명). R7-CE-05는 결함이 재현되지 않는 대조 입력에서 판정 함수가 NOT_REPRODUCED를 반환하는지 확인한다.",
        "r6_defect_model_rejected": {r["id"]: {"defect_model_rejected": r["defect_model_rejected"],
                                               "legacy_verifier_kind": r["defect_model"].get("legacy_verifier_kind"),
                                               "status": r["defect_model"].get("defect_model_rejection_status")} for r in r6_records},
        "r7_defect_model_rejected": {r["id"]: {"defect_model_rejected": r.get("defect_model_rejected"),
                                               "legacy_verifier_kind": (r.get("defect_model") or {}).get("legacy_verifier_kind"),
                                               "status": (r.get("defect_model") or {}).get("defect_model_rejection_status") or (r.get("defect_model") or {}).get("control_status")} for r in r7_records},
    }
    dump_out("negative-control-evaluation-r2-5.json", neg_doc)

    applied_doc = {
        "record_type": "IAAS_C1_R2_5_APPLIED_VIEWS", "schema": "iaas-c1-r2-5.applied-views.1",
        "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.5",
        "application_order": "PILOT-022 R2 원본 -> PILOT-023 R2.1 PATCH 적용 뷰 -> PILOT-024 R2.2 PATCH-R2-2-01~03 누적 적용 뷰 -> PILOT-025 R2.3 PATCH-R2-3-01 누적 적용 뷰 -> PILOT-026 R2.4 PATCH-R2-4-01 누적 적용 뷰(R2.5는 적용 뷰를 변경하지 않고 재검증만 한다)",
        "r2_1_views": ctx_base["r21_view_info"], "r2_2_cumulative_views": ctx_base["r22_view_info"],
        "r2_3_cumulative_views": {"PATCH-R2-3-01": ctx_base["r23_view_info"]},
        "r2_4_cumulative_views": {"PATCH-R2-4-01": r24_view_info},
        "r2_5_changes_applied_view": False,
    }
    dump_out("applied-views-r2-5.json", applied_doc)

    def run_guard(cid, group, finding, desc, fn, expected="PASS", kind="POSITIVE"):
        try:
            actual, passed = fn()
        except Exception as e:  # noqa
            import traceback
            actual, passed = {"exception": repr(e), "trace": traceback.format_exc()[-800:]}, False
        add(cid, group, finding, desc, expected, actual, passed, kind)

    # ============================================ GROUP A (integrity / baseline)
    def a01():
        bs = ctx_base["r2_baseline"]
        bad = []
        for f in bs["files"]:
            p = os.path.join(WS, f["path"])
            if not os.path.isfile(p) or sha256_file(p) != f["sha256"] or os.path.getsize(p) != f["bytes"]:
                bad.append(f["path"])
        cur = set()
        for r in (R2A, R2B, R2C):
            for dp, dn, fn in os.walk(r):
                for x in fn:
                    cur.add(os.path.relpath(os.path.join(dp, x), WS))
        extra = sorted(cur - set(f["path"] for f in bs["files"]))
        ok = len(bs["files"]) == 78 and not bad and not extra
        return {"baseline_files": len(bs["files"]), "mismatch_count": len(bad), "mismatched": bad[:5],
                "extra_count": len(extra), "extra": extra[:5]}, ok
    run_guard("A-01", "A_INPUT_INTEGRITY", "BASELINE", "R2 원본 3폴더 78파일 무변경(재해시 대조)", a01)

    def a02():
        out, allok = {}, True
        for r in (R2A, R2B, R2C):
            sp = os.path.join(r, "SHA256SUMS.txt")
            n = okc = 0
            for line in open(sp, encoding="utf-8"):
                line = line.strip()
                if not line:
                    continue
                h, name = line.split(None, 1)
                name = name.lstrip("*").strip()
                n += 1
                if os.path.isfile(os.path.join(r, name)) and sha256_file(os.path.join(r, name)) == h:
                    okc += 1
            out[os.path.basename(r)] = {"entries": n, "ok": okc}
            allok = allok and n > 0 and okc == n
        return out, allok
    run_guard("A-02", "A_INPUT_INTEGRITY", "BASELINE", "R2 원본 자체 SHA256SUMS 3종 전수 OK", a02)

    def a03():
        ref = load(os.path.join(R2C, "evidence", "preservation-905-r2c-after.json"))
        entries = ref["entries"]
        roots = derive_management_roots(entries)
        res = measure_preservation_scope(WS, entries, roots)
        res["baseline_entries"] = 905
        res["baseline_bytes"] = 44750230
        res["management_scope_ko"] = "기준선 905 엔트리의 상위 2경로 요소로 도출한 39개 관리 루트(downloads/<폴더>)"
        res["excluded_note_ko"] = "관리 루트 밖(다운로드의 신규 버전 폴더·임시 출력 등)은 관리 경계 밖이므로 추가로 세지 않는다."
        res["added_measurement_ko"] = "관리 루트 39개 아래 현재 파일 전체를 os.walk로 열거한 뒤 기준선 경로 집합과의 차집합으로 계산한다."
        ok = (res["management_entries"] == 905 and res["unique_baseline_paths"] == 905 and res["bytes"] == 44750230
              and res["ok"] == 905 and res["changed"] == 0 and res["missing"] == 0
              and res["added_status"] == "MEASURED" and res["added"] == 0 and res["scope_roots"] == len(roots))
        dump_out("preservation-905-recheck.json", {"record_type": "IAAS_C1_R2_5_PRESERVATION_905_RECHECK", "captured_at_kst": run_at, **res})
        return res, ok
    run_guard("A-03", "A_INPUT_INTEGRITY", "BASELINE", "보존 905엔트리/44,750,230B 재해시 + 관리 루트 39개 추가 경로 실측(0/0/0, added_status=MEASURED)", a03)

    def a04():
        want = {"approval_issued": False, "real_execution_layer_ready": False, "pre_a": "NOT_RUN", "hk_d7": "NOT_ISSUED",
                "real_product_663": "NOT_RUN", "execution": "BLOCKED", "d03_isolated": True, "d03_mixed": False, "iaas_only": True}
        bad = []
        for name, c in ctx["N25"].items():
            for k, v in want.items():
                if c.get("boundary", {}).get(k) != v:
                    bad.append("%s:%s" % (name, k))
        for name, c in ctx["N24"].items():
            for k, v in want.items():
                if c.get("boundary", {}).get(k) != v:
                    bad.append("R2.4:%s:%s" % (name, k))
        return {"r2_5_contracts_checked": len(ctx["N25"]), "r2_4_contracts_checked": len(ctx["N24"]), "violations": bad}, not bad
    run_guard("A-04", "A_INPUT_INTEGRITY", "BOUNDARY", "R2.5 계약 4종 + R2.4 계약 3종 경계 플래그 유지(승인 0·PRE-A NOT_RUN·실행 BLOCKED·D-03 분리)", a04)

    def a05():
        pats = [r"ghp_[A-Za-z0-9]{20,}", r"github_pat_[A-Za-z0-9_]{20,}", r"gho_[A-Za-z0-9]{20,}", r"ghs_[A-Za-z0-9]{20,}",
                r"sk-[A-Za-z0-9]{20,}", r"AKIA[0-9A-Z]{16}", r"-----BEGIN [A-Z ]*PRIVATE KEY-----", r"xox[bp]-[A-Za-z0-9-]{10,}",
                r"\b(?:\d{1,3}\.){3}\d{1,3}\b", r"d03_mixed\"?\s*[:=]\s*true", r"D03_MIXED\"?\s*[:=]\s*true"]
        hits = []
        skip = {"verify_r2_5_integrated.py", "SHA256SUMS.txt", "sha256sums-check.txt"}
        scan_roots = [HERE] + ([OUT] if not OUT_IN_PKG else [])
        seen = set()
        for root in scan_roots:
            for dp, dn, fn in os.walk(root):
                if "__pycache__" in dp.split(os.sep):
                    continue
                for x in fn:
                    p = os.path.join(dp, x)
                    if x in skip or p in seen:
                        continue
                    seen.add(p)
                    try:
                        t = open(p, encoding="utf-8").read()
                    except Exception:
                        continue
                    for pat in pats:
                        for m in re.finditer(pat, t):
                            if pat.startswith(r"\b(?:\\d".replace("\\\\", "\\")):
                                parts = m.group(0).split(".")
                                if any(int(q) > 255 for q in parts):
                                    continue
                            hits.append({"file": os.path.relpath(p, HERE) if p.startswith(HERE) else os.path.relpath(p, OUT),
                                         "pattern": pat[:24], "match": m.group(0)[:24]})
        return {"hits": hits[:10], "hit_count": len(hits), "scanned_files": len(seen),
                "scan": "PASS_0_HITS" if not hits else "HITS"}, not hits
    run_guard("A-05", "A_INPUT_INTEGRITY", "SENSITIVE", "민감정보·비밀값·VM IP·D-03 혼합 스캔 0건(PASS_0_HITS)", a05)

    def a06():
        idx = load(os.path.join(HERE, "contracts", "c1-r2-5-contract-index.json"))
        bad, n = [], 0
        for key in ("contracts", "fixtures"):
            for ent in idx.get(key, []):
                n += 1
                p = os.path.join(HERE, ent["path"])
                if not os.path.isfile(p) or sha256_file(p) != ent["sha256"] or os.path.getsize(p) != ent["bytes"]:
                    bad.append(ent["path"])
        return {"index_entries": n, "mismatched": bad}, (not bad and n >= 5)
    run_guard("A-06", "A_INPUT_INTEGRITY", "INDEX", "R2.5 계약·fixture 색인의 sha256·bytes 일치", a06)

    def a07():
        bad = [pid for pid, v in ctx_base["r21_view_info"].items() if not v["view_ok"] or not v["target_sha_ok"]]
        return {"r2_1_patches_checked": len(ctx_base["r21_view_info"]), "mismatched": bad}, not bad
    run_guard("A-07", "A_INPUT_INTEGRITY", "PATCHES", "R2.1 PATCH-01~07 적용 뷰 재계산 일치(베이스 무변경)", a07)

    def a08():
        sp = os.path.join(R23, "SHA256SUMS.txt")
        n = okc = 0
        for line in open(sp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            h, name = line.split(None, 1)
            name = name.lstrip("*").strip()
            n += 1
            if os.path.isfile(os.path.join(R23, name)) and sha256_file(os.path.join(R23, name)) == h:
                okc += 1
        cur = []
        for dp, dn, fn in os.walk(R23):
            for x in fn:
                cur.append(os.path.relpath(os.path.join(dp, x), R23))
        extra = sorted(set(cur) - set(["SHA256SUMS.txt", "evidence/sha256sums-check.txt"]))
        n_expected = 28
        ok = (n == n_expected and okc == n_expected and len(cur) == 30
              and "SHA256SUMS.txt" in cur and "evidence/sha256sums-check.txt" in cur)
        return {"r2_3_files": len(cur), "r2_3_sha256sums_entries": n, "r2_3_sha256sums_ok": okc,
                "r2_3_file_count_expected": 30, "extra_files": [e for e in extra if e not in cur][:3]}, ok
    run_guard("A-08", "A_INPUT_INTEGRITY", "BASELINE", "R2.3 산출물 30파일 무변경(SHA256SUMS 28/28 OK, 자기·sha256sums-check 제외 구조 유지)", a08)

    def a09():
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
        bad = [pid for pid, v in ctx_base["r22_view_info"].items() if not v["view_ok"] or not v["base_ok"]]
        ok = (n == 30 and okc == 30 and len(cur) == 32 and not bad)
        return {"r2_2_files": len(cur), "r2_2_sha256sums_entries": n, "r2_2_sha256sums_ok": okc, "r2_2_view_mismatched": bad}, ok
    run_guard("A-09", "A_INPUT_INTEGRITY", "BASELINE", "R2.2 산출물 32파일 무변경(SHA256SUMS 30/30 OK) + R2.2 누적 적용 뷰 재계산 일치", a09)

    def a10():
        ok = (view24_ok and base24_ok and view24 is not None and len(view24["DISPATCH_ELIGIBLE"]["all_of"]) == 17
              and len(view24["CONSUMPTION_ELIGIBLE"]["all_of"]) == 20
              and view24["r2_4_binding_correction"]["patch_id"] == "PATCH-R2-4-01")
        return {"r2_4_patch": {"base_r2_3_view_sha256": r24_view_info["base_r2_3_view_sha256"],
                               "recorded_sha256": r24_view_info["recorded_sha256"], "computed_sha256": r24_view_info["computed_sha256"],
                               "bytes": r24_view_info["computed_bytes"], "view_ok": view24_ok, "base_ok": base24_ok},
                "dispatch_atoms": len(view24["DISPATCH_ELIGIBLE"]["all_of"]), "consumption_atoms": len(view24["CONSUMPTION_ELIGIBLE"]["all_of"])}, ok
    run_guard("A-10", "A_INPUT_INTEGRITY", "PATCHES", "R2.4 PATCH-R2-4-01 누적 적용 뷰(베이스=R2.3 적용 뷰) 재계산 일치 + 원소 목록 17/20 유지(R2.5는 적용 뷰 무변경)", a10)

    def a11():
        cur = []
        for dp, dn, fn in os.walk(R24):
            for x in fn:
                cur.append(os.path.relpath(os.path.join(dp, x), R24).replace(os.sep, "/"))
        sp = os.path.join(R24, "SHA256SUMS.txt")
        n = okc = 0
        for line in open(sp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            h, name = line.split(None, 1)
            name = name.lstrip("*").strip()
            n += 1
            if os.path.isfile(os.path.join(R24, name)) and sha256_file(os.path.join(R24, name)) == h:
                okc += 1
        vsha = sha256_file(os.path.join(R24, "verify_r2_4_integrated.py"))
        pycache = [dp for dp, dn, fn in os.walk(R24) if os.path.basename(dp) == "__pycache__"]
        ok = (len(cur) == R24_FROZEN_FILE_COUNT and n == R24_FROZEN_SHA256SUMS_ENTRIES and okc == n
              and vsha == "da109b2d3046f60fbc9d526c7ccb330769eadf308ca5d464b2b5f99a15746fca" and not pycache)
        return {"r2_4_files": len(cur), "r2_4_sha256sums_entries": n, "r2_4_sha256sums_ok": okc,
                "r2_4_verifier_sha256": vsha, "pycache_dirs": len(pycache)}, ok
    run_guard("A-11", "A_INPUT_INTEGRITY", "BASELINE", "R2.4 동결 입력 29파일·SHA256SUMS 27/27 OK·검사기 sha da109b2d…·__pycache__ 0 (읽기 전용)", a11)

    # ============================================ GROUP B (N01 strict atom typing, R2.4 closed preserved)
    def _r6(cid):
        return [r for r in r6_records if r["id"] == cid][0]

    def _r7(cid):
        return [r for r in r7_records if r["id"] == cid][0]

    def b01():
        v = []
        c = ctx["n01_r24"]
        tm = c.get("atom_type_model", {})
        for st in ("TRUE", "FALSE", "MISSING", "UNKNOWN", "INVALID_TYPE"):
            if st not in tm.get("states", {}):
                v.append("state:" + st)
        if len(tm.get("forbidden_conversions", [])) < 6 or any(x.get("allowed") is not False for x in tm["forbidden_conversions"]):
            v.append("forbidden_conversions")
        if "type(atoms[key]) is not bool" not in tm.get("reference_python_ko", ""):
            v.append("reference_rule")
        de = c.get("dispatch_eligibility", {})
        if de.get("state_input_atom_count") != 13 or de.get("computed_atom_count") != 4 or de.get("atoms_total") != 17:
            v.append("dispatch_atom_counts")
        if "INVALID_ATOM_TYPE" not in de.get("output_fields", []):
            v.append("output_fields")
        return {"violations": v, "states": sorted(tm.get("states", {}).keys()), "forbidden_conversions": len(tm.get("forbidden_conversions", []))}, not v
    run_guard("B-01", "B_N01_STRICT_ATOM", "C1R23-N01", "N01 계약 구조: 5상태 분류(TRUE/FALSE/MISSING/UNKNOWN/INVALID_TYPE)·금지 변환 6종·dispatch 13+4=17원소·INVALID_ATOM_TYPE 출력", b01)

    def b02():
        r = _r6("R6-CE-01")
        return {"match": r["match"], "defect_model_rejected": r["defect_model_rejected"],
                "positive_all_pass": r["computed_output"]["positive_normal_path"]["all_pass"],
                "defect": r["computed_output"]["defect_string_false"],
                "r2_3_defect": r["defect_model"]["r2_3_computed_output"]}, (r["match"] and r["defect_model_rejected"])
    run_guard("B-02", "B_N01_STRICT_ATOM", "C1R23-N01", "[R6-CE-01] 정상 dispatch 원소 하나를 문자열 \"false\"로 변경 -> INVALID_TYPE·DISPATCH_ELIGIBLE=false·EOL 0·dispatch 0 + R2.3은 bool() 승격으로 통과(결함 재현)", b02)

    def b03():
        r = _r6("R6-CE-05")
        return {"match": r["match"], "defect_model_rejected": r["defect_model_rejected"],
                "cases": [(c["value_repr"], c["actual_status"], c["ok"]) for c in r["computed_output"]["cases"]],
                "sweep": r["computed_output"]["state_input_atom_sweep"]}, (r["match"] and r["defect_model_rejected"])
    run_guard("B-03", "B_N01_STRICT_ATOM", "C1R23-N01", "[R6-CE-05] 자격 원소에 숫자 1·\"UNKNOWN\"·객체·배열·null·false 입력 -> 상태별 INVALID_TYPE/UNKNOWN/FALSE 분류·전부 거부(13원소×4종 전수)", b03)

    def b04():
        r = _r6("R6-CE-05")
        co = r["computed_output"]
        ok = (co["consumption_first_entry_confirmed_string_false"]["CONSUMPTION_ELIGIBLE"] is False
              and co["consumption_first_entry_confirmed_string_false"]["INVALID_ATOM_TYPE"] is True
              and co["consumption_atom_numeric_1"]["CONSUMPTION_ELIGIBLE"] is False
              and co["consumption_atom_numeric_1"]["INVALID_ATOM_TYPE"] is True
              and r["defect_model_rejected"] is True)
        return {"first_entry_confirmed_false_string": co["consumption_first_entry_confirmed_string_false"],
                "atom_numeric_1": co["consumption_atom_numeric_1"], "r2_3_defect": r["defect_model"]["r2_3_computed_output"]}, ok
    run_guard("B-04", "B_N01_STRICT_ATOM", "C1R23-N01", "소비 자격식 엄격 타입: first_entry_confirmed 문자열 \"false\"·원소 숫자 1 -> 소비 불허(INVALID_ATOM_TYPE) + R2.3 bool() 참 승격 결함 재현", b04)

    def b05():
        cases = {}
        for val in (True, False, None, "false", "UNKNOWN", 1, 0, {"ok": True}, [True]):
            cases[repr(val)] = classify_atom_status({"X": val}, "X")
        cases["<missing key>"] = classify_atom_status({}, "X")
        exp = {repr(True): "TRUE", repr(False): "FALSE", repr(None): "UNKNOWN", repr("false"): "INVALID_TYPE",
               repr("UNKNOWN"): "INVALID_TYPE", repr(1): "INVALID_TYPE", repr(0): "INVALID_TYPE",
               repr({"ok": True}): "INVALID_TYPE", repr([True]): "INVALID_TYPE", "<missing key>": "MISSING"}
        return {"classification": cases}, cases == exp
    run_guard("B-05", "B_N01_STRICT_ATOM", "C1R23-N01", "원소 상태 분류 정확성: 정확한 boolean true만 TRUE, false는 FALSE, null은 UNKNOWN, 키 누락은 MISSING, 그 외 전부 INVALID_TYPE", b05)

    # ============================================ GROUP C (N02 common transition — R2.4 closed preserved, R2.5 reinforced)
    def c01():
        v = []
        c = ctx["n02_r24"]
        ctr = c.get("common_transition_rule", {})
        if not str(ctr.get("function", "")).startswith("run_connected_prefix_cp01_cp05"):
            v.append("function_name")
        if "no_separate_consumption_creator_ko" not in ctr:
            v.append("no_separate_rule")
        steps = {s["step_id"]: s for s in c.get("connected_path_steps_r2_4", [])}
        if len(steps) != 10:
            v.append("steps_count")
        for sid in ("CP-01", "CP-02"):
            if "부작용 0" not in steps[sid]["on_pass_ko"]:
                v.append(sid + ":on_pass_side_effect_zero")
        for br in c.get("failure_branches_r2_4", []):
            if br["branch"] == "es04_fail_at_cp02" and all(br["transitions"][k] == 0 for k in ZERO_SYNTH) is False:
                v.append("es04_fail_branch_transitions")
        if "CONNECTED_END_TO_END_FAILURE_PATH" not in c.get("test_classification", {}).get("values", []):
            v.append("test_classification")
        c25 = ctx["n01_r25"]
        if c25.get("rule_version") != "R2.5_POST_CONSUMPTION_V1":
            v.append("r2_5_rule_version")
        if len(c25.get("failure_state_truth_table", [])) < 8:
            v.append("r2_5_truth_table_rows")
        return {"violations": v, "steps": len(steps), "function": ctr.get("function"),
                "r2_5_rule_version": c25.get("rule_version"), "r2_5_truth_rows": len(c25.get("failure_state_truth_table", []))}, not v
    run_guard("C-01", "C_N02_COMMON_TRANSITION", "C1R23-N02", "N02/R2.5 계약 구조: 공통 CP-01~05 함수 1개·부작용 0·ES04 실패 분기 전이 0·R2.5 소비 경계 진리표 8행·rule_version R2.5_POST_CONSUMPTION_V1", c01)

    def c02():
        r = _r6("R6-CE-02")
        co = r["computed_output"]
        ok = (r["match"] and r["defect_model_rejected"] and co["prefix_terminated_at"] == "CP-02" and co["prefix_passed"] is False
              and co["CONSUMPTION_ELIGIBLE"] is False and all(co["synthetic_state_transitions"][k] == 0 for k in ZERO_SYNTH))
        return {"match": r["match"], "defect_model_rejected": r["defect_model_rejected"], "terminated_at": co["prefix_terminated_at"],
                "transitions": co["synthetic_state_transitions"], "CONSUMPTION_ELIGIBLE": co["CONSUMPTION_ELIGIBLE"],
                "r2_3_consume_to_s07_transitions": r["defect_model"]["r2_3_computed_output"]["synthetic_state_transitions"]}, ok
    run_guard("C-02", "C_N02_COMMON_TRANSITION", "C1R23-N02", "[R6-CE-02] ES04-03 FAIL로 S08 실패 변형 요청 -> 공통 CP-02에서 종료, CRR·소비·A1·EOL·dispatch 모두 0 + R2.3 consume_to_s07은 CRR·소비·A1 생성(결함 재현)", c02)

    def c03():
        r = _r6("R6-CE-06")
        co = r["computed_output"]
        ok = (r["match"] and co["common_prefix_steps_identical"] is True
              and co["s08_normal"]["transitions"] == REQUIRED_SYNTH
              and co["s08_run_identity_mismatch"]["transitions"] == {"crr_created": 1, "approval_consumed": 1, "a1_fixed": 1, "eol_created": 0, "candidate1_dispatched": 0}
              and co["s08_revalidation_fail"]["transitions"] == {"crr_created": 1, "approval_consumed": 1, "a1_fixed": 1, "eol_created": 0, "candidate1_dispatched": 0})
        return {"match": r["match"], "common_prefix_steps_identical": co["common_prefix_steps_identical"],
                "prefix_step_ids": co["common_prefix_step_ids"], "s08_normal": co["s08_normal"],
                "s08_run_identity_mismatch": co["s08_run_identity_mismatch"], "s08_revalidation_fail": co["s08_revalidation_fail"]}, ok
    run_guard("C-03", "C_N02_COMMON_TRANSITION", "C1R23-N02", "[R6-CE-06] 공통 CP-01~05 이후 S08 정상·신원 불일치·재검증 실패 분기 -> 접두 5단계 해시·판정 동일, 분기 이후만 차이", c03)

    def c04():
        r = _r6("R6-CE-06")
        co = r["computed_output"]
        ok = (co["s08_revalidation_fail"]["blocked"] is True and co["s08_revalidation_fail"]["DISPATCH_ELIGIBLE"] is False
              and co["s08_revalidation_fail"]["blocked_derived_from_eligibility"] is True
              and co["s08_normal"]["blocked"] is False and co["s08_normal"]["DISPATCH_ELIGIBLE"] is True
              and co["blocked_derived_from"]["s08_normal"].startswith("COMPUTED_NORMAL_PATH")
              and co["blocked_derived_from"]["s08_revalidation_fail"].startswith("COMPUTED_DISPATCH_ELIGIBILITY"))
        return {"revalidation_fail": co["s08_revalidation_fail"], "normal_blocked": co["s08_normal"]["blocked"],
                "normal_DISPATCH_ELIGIBLE": co["s08_normal"]["DISPATCH_ELIGIBLE"],
                "blocked_derived_from": co["blocked_derived_from"]}, ok
    run_guard("C-04", "C_N02_COMMON_TRANSITION", "C1R23-N02", "실패 분기 blocked는 고정값이 아니라 계산된 DISPATCH_ELIGIBLE/entry decision에서 파생(정상=COMPUTED_NORMAL_PATH, 재검증 실패=COMPUTED_DISPATCH_ELIGIBILITY)", c04)

    def c05():
        ok = (connected["all_pass"] is True and connected["transitions"] == REQUIRED_SYNTH and all(v == 0 for v in connected["external"].values())
              and len(connected["steps"]) == 10 and all(s["passed"] for s in connected["steps"]))
        return {"steps": len(connected["steps"]), "steps_passed": sum(1 for s in connected["steps"] if s["passed"]),
                "transitions": connected["transitions"], "external": connected["external"], "all_pass": connected["all_pass"]}, ok
    run_guard("C-05", "C_N02_COMMON_TRANSITION", "C1R23-N02", "정상 연결 경로 10단계 전부 통과·합성 전이 각 1회·실제 외부 부작용 0·요청 신원 사슬 일치", c05)

    def c06():
        r = connected.get("post_dispatch_reentry", {})
        cp10 = connected["steps"][-1]
        ok = (r.get("derived_state") == "EFFECT_CONFIRMED_NOT_FIRST_ENTRY" and r.get("decision") == "BLOCKED_NO_REENTRY"
              and r.get("matched_rule_id") == "DER-12_R2_2" and cp10["step_id"] == "CP-10" and cp10["passed"] is True)
        return {"post_dispatch_reentry": r, "cp10_passed": cp10["passed"]}, ok
    run_guard("C-06", "C_N02_COMMON_TRANSITION", "C1R23-N02", "경로 완주 직후 재평가 -> DER-12_R2_2 BLOCKED_NO_REENTRY(자동 재개 0)", c06)

    def c07():
        r = _r6("R6-CE-06")
        co = r["computed_output"]
        r5_06 = [x for x in r5_records if x["id"] == "R5-CE-06"][0]
        ok = (co["s08_run_identity_mismatch"]["consumption_state"] == "CONSUMED_CONFIRMED"
              and co["s08_run_identity_mismatch"]["consumption_preserved"] is True
              and co["s08_revalidation_fail"]["consumption_state"] == "CONSUMED_CONFIRMED"
              and co["s08_revalidation_fail"]["consumption_preserved"] is True
              and r5_06["match"] is True and all(c["computed_output"]["consumption_preserved"] is True for c in r5_06["cases"]))
        return {"run_identity_mismatch": co["s08_run_identity_mismatch"], "revalidation_fail": co["s08_revalidation_fail"],
                "r5_ce_06_under_r2_5": [{"case_id": c["case_id"], "consumption_state": c["computed_output"]["consumption_state"],
                                          "match": c["match"]} for c in r5_06["cases"]]}, ok
    run_guard("C-07", "C_N02_COMMON_TRANSITION", "C1R23-N02", "소비 확정 후 차단 분기(R6-CE-06·R5-CE-06 3변형) 모두 consumption_state=CONSUMED_CONFIRMED 보존(미소비 변경 0)", c07)

    def c08():
        src = open(os.path.abspath(__file__), encoding="utf-8").read()
        legacy_pat = "def " + "consume_to_" + "s07("
        inc_pat = '["approval_' + 'consumed"] += 1'
        no_old = (legacy_pat not in src)
        has_prefix = ("def " + "run_connected_prefix_cp01_cp05(" in src)
        v = []
        if not no_old:
            v.append("legacy_consume_to_s07_defined")
        if not has_prefix:
            v.append("missing_shared_prefix")
        n_inc = src.count(inc_pat)
        if n_inc != 1:
            v.append("approval_consumed_increment_sites:%d" % n_inc)
        n_calls = src.count("run_connected_prefix_cp01_cp05(")
        if n_calls < 3:
            v.append("prefix_call_sites:%d" % n_calls)
        return {"violations": v, "legacy_consume_to_s07_defined": not no_old, "shared_prefix_defined": has_prefix,
                "approval_consumed_increment_sites": n_inc, "prefix_call_sites": n_calls}, not v
    run_guard("C-08", "C_N02_COMMON_TRANSITION", "C1R23-N02", "소스 정적 확인: 실패 전용 소비 생성 함수(consume_to_s07) 없음·소비 확정 증가 지점 1곳(공통 접두)·정상/실패 경로 모두 공통 접두 호출", c08)

    # ============================================ GROUP D (N03 request identity + CP-02 trace)
    def d01():
        v = []
        c = ctx["n02_r24"]
        rib = c.get("request_identity_binding", {})
        links = rib.get("identity_chain_fields", [])
        for k in ("HSA_P1_PRE_ASSIGNED", "S05_CRR", "S06_CRO_CONSUMPTION", "S07_A1", "S08_REVALIDATION_TARGET"):
            if k not in links:
                v.append("chain_field:" + k)
        if len(rib.get("links", [])) < 5:
            v.append("links")
        cp02 = c.get("cp02_state_pin_and_decision_evidence", {})
        for k in ("input_state_sha256", "output_state_sha256", "decision_evidence_sha256", "linked_from_previous", "decision_evidence"):
            if k not in cp02.get("required_fields", []):
                v.append("cp02_required:" + k)
        return {"violations": v, "chain_fields": links, "cp02_required_fields": cp02.get("required_fields")}, not v
    run_guard("D-01", "D_N03_REQUEST_BINDING_CP02_TRACE", "C1R23-N03", "N03 계약 구조: 요청 신원 사슬 5연결(HSA-P1→CRR→CRO·소비→A1→S08)·CP-02 입력/판정/출력 핀 필수", d01)

    def d02():
        r = _r6("R6-CE-03")
        co = r["computed_output"]
        ok = (r["match"] and r["defect_model_rejected"]
              and co["chain_verified"] is True
              and co["defect_mismatch"]["all_pass"] is False and co["defect_mismatch"]["terminated_at"] == "CP-04"
              and co["defect_mismatch"]["request_identity_mismatch"] is True
              and co["defect_mismatch"]["transitions"]["approval_consumed"] == 0)
        return {"match": r["match"], "defect_model_rejected": r["defect_model_rejected"], "positive_chain": co["positive_request_identity_chain"],
                "defect": co["defect_mismatch"], "r2_3_defect": r["defect_model"]["r2_3_computed_output"]}, ok
    run_guard("D-02", "D_N03_REQUEST_BINDING_CP02_TRACE", "C1R23-N03", "[R6-CE-03] HSA-P1=CRQ-001, 후속 소비·A1=CRQ-002 -> CP-04 REQUEST_IDENTITY_MISMATCH로 정상 경로 거부(소비 0) + R2.3은 통과(결함 재현)", d02)

    def d03():
        steps = connected["steps"]
        cp02 = [s for s in steps if s["step_id"] == "CP-02"][0]
        cp01 = [s for s in steps if s["step_id"] == "CP-01"][0]
        cp03 = [s for s in steps if s["step_id"] == "CP-03"][0]
        ev = cp02["evaluated"].get("decision_evidence") or {}
        ok = (connected.get("cp02_evidence_complete") is True and cp02["input_state_sha256"] is not None and cp02["output_state_sha256"] is not None
              and cp02["decision_evidence_sha256"] is not None
              and cp02["input_state_sha256"] == cp01["output_state_sha256"] and cp02["output_state_sha256"] == cp03["input_state_sha256"]
              and canonical_sha(ev) == cp02["decision_evidence_sha256"] and ev.get("input_state_sha256") == cp02["input_state_sha256"]
              and all(s.get("input_state_sha256") and s.get("output_state_sha256") for s in steps)
              and all(s["linked_from_previous"] for s in steps[1:]))
        return {"cp02_input_pin": cp02["input_state_sha256"], "cp02_output_pin": cp02["output_state_sha256"],
                "cp02_decision_evidence_pin": cp02["decision_evidence_sha256"],
                "input_equals_cp01_output": cp02["input_state_sha256"] == cp01["output_state_sha256"],
                "output_equals_cp03_input": cp02["output_state_sha256"] == cp03["input_state_sha256"],
                "decision_evidence_keys": sorted(ev.keys()), "all_steps_pinned": all(bool(s.get("input_state_sha256")) and bool(s.get("output_state_sha256")) for s in steps)}, ok
    run_guard("D-03", "D_N03_REQUEST_BINDING_CP02_TRACE", "C1R23-N03", "CP-02가 입력 상태 핀·판정 근거 핀(ES04 상태·CONSUMPTION_ELIGIBLE 포함)·출력 상태 핀을 모두 비-null로 기록하고 CP-01 출력·CP-03 입력과 해시 연결", d03)

    def d04():
        r = _r6("R6-CE-07")
        co = r["computed_output"]
        ok = (r["match"] and r["defect_model_rejected"] and co["positive_all_pass"] is True
              and all(v["cp02_evidence_complete"] is False and v["all_pass"] is False and v["full_normal_reachability"] is False
                      for v in co["pin_omission_variants"]))
        return {"match": r["match"], "defect_model_rejected": r["defect_model_rejected"],
                "positive_cp02_pins": co["positive_cp02_pins"],
                "variants": [{"pin_mode": v["pin_mode"], "missing": v["cp02_evidence_missing"], "all_pass": v["all_pass"]} for v in co["pin_omission_variants"]],
                "r2_3_cp02": r["defect_model"]["r2_3_computed_output"]}, ok
    run_guard("D-04", "D_N03_REQUEST_BINDING_CP02_TRACE", "C1R23-N03", "[R6-CE-07] CP-02 입력 핀·출력 핀·판정 근거 중 하나라도 누락 -> 연결 증거 불완전·전체 정상 도달 PASS 금지(3변형) + R2.3 CP-02 해시 null 결함 재현", d04)

    def d05():
        fx_h = copy.deepcopy(ctx["fixtures"]["fixture-connected-normal-path.json"])
        fx_h["state_s04_entry_initial"]["hsa_record"]["pre_assigned_consumption_request_id"] = "CRQ-009"
        p = run_connected_prefix_cp01_cp05(ctx, fx_h, {})
        cp03 = [s for s in p["steps"] if s["step_id"] == "CP-03"][0]
        ok = (p["prefix_passed"] is False and p["terminated_at"] == "CP-04" and p["request_identity_mismatch"] is True
              and cp03["evaluated"].get("crr_request_id") == "CRQ-009")
        return {"terminated_at": p["terminated_at"], "request_identity_mismatch": p["request_identity_mismatch"],
                "cp03_crr_request_id": cp03["evaluated"].get("crr_request_id"), "injected_hsa_p1_request_id": "CRQ-009"}, ok
    run_guard("D-05", "D_N03_REQUEST_BINDING_CP02_TRACE", "C1R23-N03", "요청 신원 전파 확인: HSA-P1만 CRQ-009로 바꾸면 CP-03 CRR이 CRQ-009로 생성되고 CP-04에서 불일치 거부(독립 입력 맞춤이 아님)", d05)

    # ============================================ GROUP E (N04 consumption state common v1)
    def e01():
        v = []
        c = ctx["n04_r24"]
        if c.get("rule_version") != "R2.4_COMMON_V1":
            v.append("rule_version")
        rows = c.get("decision_table", [])
        if len(rows) < 7:
            v.append("decision_table_rows")
        for tok in ("INDEPENDENT", "PRIOR_ATTEMPT", "Phase-2"):
            if tok not in json.dumps(c, ensure_ascii=False):
                v.append("missing_rule_text:" + tok)
        if c.get("not_consumed_rule", {}).get("reuse_and_auto_resume", {}).get("approval_reuse_allowed") is not False:
            v.append("reuse_rule")
        return {"violations": v, "rule_version": c.get("rule_version"), "decision_table_rows": len(rows)}, not v
    run_guard("E-01", "E_N04_CONSUMPTION_STATE_COMMON_V1", "C1R23-N04", "N04 계약 구조: Phase-1/2 공통 결정표 7행·NOT_CONSUMED 허용 조건 제한·A1/과거시도 충돌 시 금지·재사용/자동재개 금지", e01)

    def e02():
        r = _r6("R6-CE-04")
        co = r["computed_output"]
        ok = (r["match"] and r["defect_model_rejected"] and co["consumption_state"] != "NOT_CONSUMED"
              and co["consumption_evidence_conflict"] is True and co["blocked"] is True and co["reuse_state"] == "REUSE_FORBIDDEN"
              and "CONSUMPTION_EVIDENCE_CONFLICT" in (co["consumption_state_qualifiers"] or []))
        return {"match": r["match"], "defect_model_rejected": r["defect_model_rejected"],
                "consumption_state": co["consumption_state"], "consumption_state_basis": co["consumption_state_basis"],
                "qualifiers": co["consumption_state_qualifiers"], "conflict": co["consumption_evidence_conflict"],
                "a1_evidence_state": co["a1_evidence_state"], "blocked": co["blocked"], "reuse_state": co["reuse_state"],
                "r2_3_defect": r["defect_model"]["r2_3_computed_output"]}, ok
    run_guard("E-02", "E_N04_CONSUMPTION_STATE_COMMON_V1", "C1R23-N04", "[R6-CE-04] Phase-1 공통 소비 기록 부재 + 독립 A1 존재 -> NOT_CONSUMED 금지, CONSUMED_CONFIRMED_BY_ANCHOR·충돌 true·BLOCKED·재사용 금지 + R2.3 NOT_CONSUMED 결함 재현", e02)

    def e03():
        r = _r6("R6-CE-08")
        co = r["computed_output"]
        ok = (r["match"] and r["defect_model_rejected"] and co["consumption_state"] == "UNKNOWN"
              and co["consumption_state_basis"] == "PRIOR_ATTEMPT_EVIDENCE_CONFLICT"
              and "PRIOR_ATTEMPT_EVIDENCE_ABSENCE_MAY_BE_REPO_LOSS" in (co["consumption_state_qualifiers"] or [])
              and co["blocked"] is True and co["reuse_state"] == "REUSE_FORBIDDEN")
        return {"match": r["match"], "defect_model_rejected": r["defect_model_rejected"], "consumption_state": co["consumption_state"],
                "basis": co["consumption_state_basis"], "qualifiers": co["consumption_state_qualifiers"],
                "blocked": co["blocked"], "reuse_state": co["reuse_state"], "r2_3_defect": r["defect_model"]["r2_3_computed_output"]}, ok
    run_guard("E-03", "E_N04_CONSUMPTION_STATE_COMMON_V1", "C1R23-N04", "[R6-CE-08] 과거 시도 근거와 공통 기록 부재 충돌 -> 미소비 확정 금지, UNKNOWN·PRIOR_ATTEMPT_EVIDENCE_CONFLICT·BLOCKED·재사용 금지 + R2.3 NOT_CONSUMED 결함 재현", e03)

    def e04():
        st = copy.deepcopy(ctx["r4_inputs"]["R4-CE-01"]["input_state"])
        r = evaluate_entry_state_r2_4(st, ctx["n01"])
        ok = (r["consumption_state"] == "NOT_CONSUMED" and "FIRST_ENTRY_PROCEED" in r["consumption_state_qualifiers"]
              and r["decision"] == "PROCEED_FIRST_CONSUMPTION" and r["consumption_evidence_conflict"] is False)
        return {"consumption_state": r["consumption_state"], "qualifiers": r["consumption_state_qualifiers"],
                "decision": r["decision"], "a1_evidence_state": r["a1_evidence_state"]}, ok
    run_guard("E-04", "E_N04_CONSUMPTION_STATE_COMMON_V1", "C1R23-N04", "정상 최초 Phase-1 진입(모든 기록 명시적 부재·A1 부재 확인)은 계속 NOT_CONSUMED + FIRST_ENTRY_PROCEED(과차단 0)", e04)

    def e05():
        bad = []
        n = 0
        for rec in r4_records:
            co = rec.get("computed_output")
            cos = co if isinstance(co, dict) else {}
            if rec["id"] == "R4-CE-08":
                cos = co.get("primary", {})
            if cos.get("evaluation_point") == "S08_ENTRY":
                n += 1
                if str(cos.get("consumption_state", "")).startswith("NOT_CONSUMED"):
                    bad.append(rec["id"])
        for rec in r5_records:
            for c in rec.get("cases", []):
                co = c.get("computed_output")
                if isinstance(co, dict) and co.get("evaluation_point") == "S08_ENTRY":
                    n += 1
                    if str(co.get("consumption_state", "")).startswith("NOT_CONSUMED"):
                        bad.append(rec["id"] + ":" + c["case_id"])
        c2 = copy.deepcopy(ctx["r4_inputs"]["R4-CE-02_R2_3_POSITIVE"]["input_state"])
        c2["effects"].update({"crr_present": False, "cro_present": False, "consumption_record_present": False, "a1_present": False})
        c2["anchors"]["records"] = [{"anchor_kind": "A0_GENESIS", "anchor_seq": 0, "checkpoint_reason": "GENESIS", "references_execution_id": None}]
        r_no_anchor = evaluate_entry_state_r2_4(c2, ctx["n01"])
        c3 = copy.deepcopy(c2); c3["effects"]["a1_present"] = True
        r_anchor = evaluate_entry_state_r2_4(c3, ctx["n01"])
        ok = (not bad and n >= 5 and r_no_anchor["consumption_state"] == "UNKNOWN" and r_anchor["consumption_state"] == "CONSUMED_CONFIRMED_BY_ANCHOR")
        return {"s08_results_checked": n, "bad": bad, "p2_records_absent_no_anchor": r_no_anchor["consumption_state"],
                "p2_records_absent_with_a1": r_anchor["consumption_state"]}, ok
    run_guard("E-05", "E_N04_CONSUMPTION_STATE_COMMON_V1", "C1R23-N04", "Phase-2 불변식: 모든 S08 평가에서 NOT_CONSUMED* 미출력(기록 부재+무앵커=UNKNOWN, 기록 부재+A1=BY_ANCHOR)", e05)

    # ============================================ GROUP F (R6-CE table)
    def f01():
        s = r6_doc["summary"]
        ok = (s["total"] == 8 and s["match"] == 8 and s["normal_model_accepted"] == 8 and s["defect_model_rejected"] == 8 and s["all_pass"] is True)
        return {"summary": s, "ids": [r["id"] for r in r6_records]}, ok
    run_guard("F-01", "F_R6_CE_TABLE", "R6-CE", "R6-CE-01~08 실행 결과: 8/8 일치(정상 모델 수락)·8/8 결함 모델 거부(계산값)·all_pass=true (evidence/r6-ce-01-08-state-evaluation.json)", f01)

    def f02():
        need = ("id", "finding", "evaluation_type", "description_ko", "input", "computed_output", "expected_output", "match",
                "normal_model_accepted", "defect_model", "defect_model_rejected", "synthetic_state_transitions",
                "external_side_effects_actual", "consumption_state", "reuse_state", "auto_resume_state")
        bad = []
        for r in r6_records:
            for k in need:
                if k not in r:
                    bad.append(r["id"] + ":" + k)
            if not isinstance(r.get("defect_model"), dict) or "legacy_verifier_kind" not in r["defect_model"]:
                bad.append(r["id"] + ":legacy_verifier_kind")
        disk = load(out_path("r6-ce-01-08-state-evaluation.json"))
        ok = (not bad and len(disk["records"]) == 8 and all(x["match"] and x["defect_model_rejected"] for x in disk["records"]))
        return {"violations": bad, "disk_records": len(disk["records"])}, ok
    run_guard("F-02", "F_R6_CE_TABLE", "R6-CE", "R6-CE 기록 완전성: 입력·계산 출력·기대·일치·결함 모델(시험 유형)·부작용·합성 전이·소비 상태 항목 전건 + 디스크 증거 파일 대조", f02)

    def f03():
        mapping = defaultdict(list)
        for r in r6_records:
            mapping[r["finding"]].append(r["id"])
        ok = (sorted(mapping.get("C1R23-N01", [])) == ["R6-CE-01", "R6-CE-05"]
              and sorted(mapping.get("C1R23-N02", [])) == ["R6-CE-02", "R6-CE-06"]
              and sorted(mapping.get("C1R23-N03", [])) == ["R6-CE-03", "R6-CE-07"]
              and sorted(mapping.get("C1R23-N04", [])) == ["R6-CE-04", "R6-CE-08"])
        return {"mapping": dict(mapping)}, ok
    run_guard("F-03", "F_R6_CE_TABLE", "R6-CE", "R6-CE → 지적 대응: C1R23-N01(CE-01·05)·N02(CE-02·06)·N03(CE-03·07)·N04(CE-04·08) 각 2건", f03)

    def f04():
        r = _r6("R6-CE-06")
        r2 = _r6("R6-CE-02")
        ok = (r.get("unit_test_classification", "").startswith("PRECONSUMED_FIXTURE_UNIT_TEST")
              and r.get("evaluation_mode") == "CONNECTED_END_TO_END_FAILURE_PATH"
              and r2.get("evaluation_mode") == "CONNECTED_END_TO_END_FAILURE_PATH")
        return {"ce06_evaluation_mode": r.get("evaluation_mode"), "ce06_unit_test_classification": r.get("unit_test_classification"),
                "ce02_evaluation_mode": r2.get("evaluation_mode")}, ok
    run_guard("F-04", "F_R6_CE_TABLE", "R6-CE", "시험 유형 구분: 연결 실패 분기는 CONNECTED_END_TO_END_FAILURE_PATH, 사전 소비 주입 단위시험은 PRECONSUMED_FIXTURE_UNIT_TEST로 분리 표기", f04)

    # ============================================ GROUP G (R4/R5/truth table under R2.5 semantics)
    def g01():
        s = r4_doc["summary"]
        ok = (s["total"] == 12 and s["match"] == 12 and s["normal_model_accepted"] == 12 and s["defect_model_rejected"] == 12 and s["all_pass"] is True)
        return {"summary": s}, ok
    run_guard("G-01", "G_R4_R5_RECHECK", "R4-CE", "R4-CE-01~12 R2.5 의미 재평가: 12/12 일치·정상 모델 수락·결함 모델 거부(evidence/r4-ce-01-12-state-evaluation-r2-5.json)", g01)

    def g02():
        s = r5_doc["summary"]
        ok = (s["total"] == 10 and s["match"] == 10 and s["normal_model_accepted"] == 10 and s["defect_model_rejected"] == 10 and s["all_pass"] is True)
        return {"summary": s}, ok
    run_guard("G-02", "G_R4_R5_RECHECK", "R5-CE", "R5-CE-01~10 R2.5 의미 재평가: 10/10 일치·정상 모델 수락·결함 모델 거부(evidence/r5-ce-01-10-state-evaluation-r2-5.json)", g02)

    def g03():
        s = tt_doc["summary"]
        ok = (s["rows"] == 29 and s["ok"] == 29 and s["s04_rows"] == 14 and s["s08_rows"] == 15)
        return {"summary": s}, ok
    run_guard("G-03", "G_R4_R5_RECHECK", "TRUTH_TABLE", "상태 진리표 29행(S04 14 + S08 15) 전부 계약 규칙과 일치", g03)

    def g04():
        paths = ["r6-ce-01-08-state-evaluation.json", "r4-ce-01-12-state-evaluation-r2-5.json",
                 "r5-ce-01-10-state-evaluation-r2-5.json", "entry-state-truth-table-r2-5.json",
                 "connected-path-transition-log-r2-5.json", "failure-branch-evaluation-r2-5.json",
                 "applied-views-r2-5.json", "preservation-905-recheck.json"]
        missing = [p for p in paths if not os.path.isfile(out_path(p))]
        return {"missing": missing, "files": len(paths), "output_root": OUT}, not missing
    run_guard("G-04", "G_R4_R5_RECHECK", "EVIDENCE", "R2.5 증거 파일 생성 확인(R6-CE·R4/R5 재평가·진리표·연결 로그·실패 분기·적용 뷰·보존 재해시) — 출력 루트 아래", g04)

    def g05():
        r = [x for x in r5_records if x["id"] == "R5-CE-06"][0]
        ok = (r["match"] is True and all(c["match"] for c in r["cases"])
              and [c["computed_output"]["consumption_state"] for c in r["cases"]] == ["CONSUMED_CONFIRMED", "CONSUMED_CONFIRMED", "CONSUMED_CONFIRMED_BY_ANCHOR"])
        return {"match": r["match"], "cases": [{"case_id": c["case_id"], "consumption_state": c["computed_output"]["consumption_state"],
                                                 "transitions": c["computed_output"]["synthetic_state_transitions"], "match": c["match"]} for c in r["cases"]]}, ok
    run_guard("G-05", "G_R4_R5_RECHECK", "R5-CE", "R5-CE-06 3변형 R2.5 재평가: 실행 신원 불일치·재검증 실패=CONSUMED_CONFIRMED, EOL 소실 의심=CONSUMED_CONFIRMED_BY_ANCHOR", g05)

    def g06():
        r4 = {x["id"]: x for x in r4_records}
        ce06 = r4["R4-CE-06"]["computed_output"]
        ce07 = r4["R4-CE-07"]["computed_output"]
        ok = (ce06["consumption_state"] != "NOT_CONSUMED" and ce06["consumption_state_basis"] == "PRIOR_ATTEMPT_EVIDENCE_CONFLICT"
              and ce06["blocked"] is True and ce07["consumption_state"] == "CONSUMED_CONFIRMED_BY_ANCHOR" and ce07["blocked"] is True)
        return {"r4_ce_06": {"consumption_state": ce06["consumption_state"], "basis": ce06["consumption_state_basis"], "blocked": ce06["blocked"]},
                "r4_ce_07": {"consumption_state": ce07["consumption_state"], "blocked": ce07["blocked"]}}, ok
    run_guard("G-06", "G_R4_R5_RECHECK", "R4-CE", "N04 의도된 의미 변경 유지: R4-CE-06(과거 시도 후 회귀)은 UNKNOWN·PRIOR_ATTEMPT_EVIDENCE_CONFLICT, R4-CE-07은 CONSUMED_CONFIRMED_BY_ANCHOR", g06)

    # ============================================ GROUP H (regression)
    def _run_copy(src_dir, script, out_name):
        tmp = mkiso("iaas_r25_reg_")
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
        rc, res = _run_copy(R23, "verify_r2_3_integrated.py", "r2-3-result.json")
        s = res["summary"]
        ok = (rc == 0 and s["total_checks"] == 73 and s["passed"] == 73 and s["failed"] == 0
              and s["negative_controls"] == 5 and s["negative_controls_detected"] == 5 and s["gate_result"] == "PASS")
        summary = {"total_checks": s["total_checks"], "passed": s["passed"], "failed": s["failed"],
                   "negative_controls": s["negative_controls"], "negative_controls_detected": s["negative_controls_detected"],
                   "gate_result": s["gate_result"], "groups": s["groups"]}
        dump_out("r2-3-regression-run.json",
                 {"record_type": "IAAS_C1_R2_5_R2_3_REGRESSION_RUN",
                  "note_ko": "R2.3 산출물 임시 사본에서 verify_r2_3_integrated.py 재실행 결과(R2.3 원본 무수정, R2.2/R2.1/원본 무수정).",
                  "summary": summary, "returncode": rc})
        return {k: summary[k] for k in ("total_checks", "passed", "failed", "negative_controls", "negative_controls_detected", "gate_result")}, ok
    run_guard("H-01", "H_REGRESSION", "REGRESSION", "R2.3 검사기 재실행(임시 사본): 73/73 PASS, 음성 대조 5/5, gate PASS", h01)

    def h02():
        rc, res = _run_copy(R22, "verify_r2_2_integrated.py", "r2-2-result.json")
        s = res["summary"]
        ok = (rc == 0 and s["total_checks"] == 53 and s["passed"] == 53 and s["failed"] == 0
              and s["negative_controls"] == 9 and s["negative_controls_detected"] == 9 and s["gate_result"] == "PASS")
        summary = {"total_checks": s["total_checks"], "passed": s["passed"], "failed": s["failed"],
                   "negative_controls": s["negative_controls"], "negative_controls_detected": s["negative_controls_detected"],
                   "gate_result": s["gate_result"], "groups": s["groups"]}
        dump_out("r2-2-regression-run.json",
                 {"record_type": "IAAS_C1_R2_5_R2_2_REGRESSION_RUN",
                  "note_ko": "R2.2 산출물 임시 사본에서 verify_r2_2_integrated.py 재실행 결과(R2.2 원본 무수정).",
                  "summary": summary, "returncode": rc})
        return {k: summary[k] for k in ("total_checks", "passed", "failed", "negative_controls", "negative_controls_detected", "gate_result")}, ok
    run_guard("H-02", "H_REGRESSION", "REGRESSION", "R2.2 검사기 재실행(임시 사본): 53/53 PASS, 음성 대조 9/9, gate PASS", h02)

    def h03():
        rc, res = _run_copy(R21, "verify_r2_1_integrated.py", "r2-1-result.json")
        s = res["summary"]
        ok = (rc == 0 and s["total_checks"] == 48 and s["passed"] == 48 and s["failed"] == 0
              and s["negative_controls"] == 9 and s["negative_controls_detected"] == 9 and s["gate_result"] == "PASS")
        summary = {"total_checks": s["total_checks"], "passed": s["passed"], "failed": s["failed"],
                   "negative_controls": s["negative_controls"], "negative_controls_detected": s["negative_controls_detected"],
                   "gate_result": s["gate_result"], "groups": s["groups"]}
        dump_out("r2-1-regression-run.json",
                 {"record_type": "IAAS_C1_R2_5_R2_1_REGRESSION_RUN",
                  "note_ko": "R2.1 산출물 임시 사본에서 verify_r2_1_integrated.py 재실행 결과(R2.1 원본 무수정).",
                  "summary": summary, "returncode": rc})
        return {k: summary[k] for k in ("total_checks", "passed", "failed", "negative_controls", "negative_controls_detected", "gate_result")}, ok
    run_guard("H-03", "H_REGRESSION", "REGRESSION", "R2.1 검사기 재실행(임시 사본): 48/48 PASS, 음성 대조 9/9, gate PASS", h03)

    def h04():
        v = []
        for name, c in ctx["N24"].items():
            sup = c.get("supersedes", {})
            for key in ("r2_3_state_input_contract", "r2_3_connected_path_contract"):
                s = sup.get(key)
                if not s:
                    continue
                p = os.path.join(WS, s["path"])
                if not os.path.isfile(p) or sha256_file(p) != s["sha256"]:
                    v.append("%s:%s" % (name, key))
            if not sup:
                v.append(name + ":no_supersedes")
        for name, c in ctx["N25"].items():
            sup = c.get("amends", {})
            if not sup:
                v.append(name + ":no_amends")
                continue
            for key, s in sup.items():
                if not isinstance(s, dict) or "path" not in s:
                    continue
                p = os.path.join(WS, s["path"])
                if not os.path.isfile(p) or sha256_file(p) != s["sha256"]:
                    v.append("%s:%s" % (name, key))
        return {"violations": v, "r2_4_contracts_checked": len(ctx["N24"]), "r2_5_contracts_checked": len(ctx["N25"])}, not v
    run_guard("H-04", "H_REGRESSION", "REGRESSION", "계약 대체 관계: R2.4 계약 3종 supersedes.sha256 = 실제 R2.3 계약 파일, R2.5 계약 4종 amends.sha256 = 실제 R2.4 동결 계약/R7 원문 파일", h04)

    def h05():
        v = []
        elig = view24
        go = ctx_base["C21"]["c1-r2-1-go-release-and-dispatch-contract.json"]
        pre = set(elig["PRODUCT_START_ALLOWED"]["all_of"])
        grel = set(elig["GO_RELEASE_ALLOWED"]["all_of"])
        grec = set(elig["GO_RECORD_ACCEPTED"]["all_of"])
        if not ("GO_INVARIANTS_VERIFIED" not in pre and "GO_INVARIANTS_VERIFIED" not in grel and "GO_INVARIANTS_VERIFIED" in grec
                and pre == set(go["gates"]["CANDIDATE_PRESTART_ALLOWED"]["all_of"])
                and grel == set(go["gates"]["GO_RELEASE_ALLOWED"]["all_of"])
                and grec == set(go["gates"]["GO_RECORD_ACCEPTED"]["all_of"])):
            v.append("GO_3")
        st = {s["stage_id"]: s for s in ctx_base["seq_view_r22"]["stages"]}
        s09_txt = " ".join(st["S09"]["actions"])
        s10_act = " ".join(st["S10"]["actions"])
        s10_gate = " ".join(st["S10"]["entry_gate"])
        if not ("후보 1 CANDIDATE_DISPATCH" in s09_txt and "후보 1 CANDIDATE_DISPATCH" not in s10_act and "재평가·재영속하지 않는다" in s10_gate):
            v.append("S09_S10")
        rules = " ".join(ctx_base["anchor_view_r22"]["anchor_chain_rules"])
        for tok in ("AC-02 (R2.1)", "AC-08 (R2.1)", "AC-09 (R2.1)"):
            if tok not in rules:
                v.append("anchor_rule:" + tok)
        return {"violations": v}, not v
    run_guard("H-05", "H_REGRESSION", "REGRESSION", "CLOSED 불변: GO 3판정 원소·S09 후보1 단일 dispatch·S10 재평가 금지·앵커 규칙 AC-02/08/09 유지", h05)

    def h06():
        counts = {"R2": 78, "R2_1": 31, "R2_2": 32, "R2_3": 30, "R2_4": 29}
        found = {}
        pycache = []
        for key, d in (("R2_1", R21), ("R2_2", R22), ("R2_3", R23), ("R2_4", R24)):
            n = 0
            for dp, dn, fn in os.walk(d):
                if "__pycache__" in dp.split(os.sep):
                    pycache.append(os.path.relpath(dp, WS))
                n += len(fn)
            found[key] = n
        n2 = sum(sum(len(fn) for _, _, fn in os.walk(d)) for d in (R2A, R2B, R2C))
        found["R2"] = n2
        extra_pc = [os.path.relpath(dp, WS) for base_d in (R2A, R2B, R2C, R21, R22, R23, R24)
                    for dp, dn, fn in os.walk(base_d) if os.path.basename(dp) == "__pycache__"]
        ok = (found == counts and not pycache and not extra_pc)
        dump_out("parent-cache-contact-and-output-path.json", {
            "record_type": "IAAS_C1_R2_5_PARENT_CACHE_CONTACT_AND_OUTPUT_PATH",
            "captured_at_kst": run_at,
            "parent_cache_contact_history": {
                "record_id": "R2.3-PARENT-CACHE-CONTACT-01", "source": "R2.3 제출자 고지 / Astra Round 6 §15",
                "parent_version": "R2.2", "temporary_cache_creation_reported": True, "temporary_cache_removal_reported": True,
                "original_payload_content_changed_reported": False, "parent_directory_zero_touch_complied": False,
                "historical_deviation_retroactively_approved": False,
                "counted_as_additional_technical_finding": False},
            "r2_4_output_path_defect": {
                "finding": "C1R24-N02", "note_ko": "R2.4 검사기는 --out으로 최종 결과만 분리하고 보조 증거 다수를 HERE/evidence에 직접 기록했다. R2.5는 동결 R2.4 폴더에서 재실행하지 않으며, 어떤 파일도 쓰지 않는다.",
                "r2_4_direct_rerun_performed": False},
            "r2_5_execution_policy": {
                "legacy_verifier_import": "ISOLATED_TEMP_COPY_ONLY", "sys_dont_write_bytecode": True,
                "python_dont_write_bytecode_env": True, "output_root": (os.path.relpath(OUT, WS) if _real(OUT).startswith(_real(WS)) else OUT),
                "output_root_classification": OUT_CLASSIFICATION,
                "frozen_input_roots": [os.path.relpath(d, WS) for d in FROZEN_INPUT_ROOTS],
                "frozen_roots_written_by_verifier": 0, "parent_pycache_created": 0,
                "all_generated_outputs_via": "out_path() -> OUTPUT_ROOT only",
                "note_ko": "R2 원본·R2.1·R2.2·R2.3·R2.4는 읽기 전용 입력이며 tempfile 임시 사본으로만 import/실행했다. 모든 생성 파일은 --output-root 아래에만 쓴다."},
            "verification_after_run": {"parent_file_counts": found, "expected_counts": counts, "pycache_dirs": extra_pc},
            "reproduce_output_path_rule_ko": "독립 재현: python3 verify_r2_5_integrated.py --output-root <동결 입력과 겹치지 않는 별도 출력 루트>. --output-root가 동결 입력과 같거나 내부·상위이면 실행 전에 exit 2로 거부한다.",
        })
        return {"parent_file_counts": found, "expected": counts, "pycache_dirs": extra_pc}, ok
    run_guard("H-06", "H_REGRESSION", "BOUNDARY", "부모 경로 무접촉: R2 78·R2.1 31·R2.2 32·R2.3 30·R2.4 29파일 유지, 부모 폴더 __pycache__ 0 (격리 임시 사본만 사용)", h06)

    # ============================================ GROUP J (negative controls)
    def j01():
        bad = [r["id"] for r in r6_records if not r["defect_model_rejected"]]
        return {"records": len(r6_records), "defect_model_rejected": sum(1 for r in r6_records if r["defect_model_rejected"]), "bad": bad}, (not bad and len(r6_records) == 8)
    run_guard("J-01", "J_NEGATIVE_CONTROL", "NEGATIVE", "[음성 대조] R6-CE-01~08 전건: R2.3 검사기/함수 또는 R2.3 게시 증거에서 같은 결함이 재현됨(8/8, R6-CE-06은 실호출 관측으로 계산)", j01, expected="DEFECT_REPRODUCED", kind="NEGATIVE_CONTROL")

    def j02():
        leg_state, leg_trans, leg_steps = ORIG["consume_to_s07"](load(os.path.join(R23, "fixtures", "fixture-connected-normal-path.json")), ctx_base["n01"])
        ok = (leg_trans == {"crr_created": 1, "approval_consumed": 1, "a1_fixed": 1, "eol_created": 0, "candidate1_dispatched": 0}
              and list((leg_steps or {}).keys()) == ["CP-01"]
              and leg_state is not None and leg_state["effects"]["crr_present"] is True)
        return {"r2_3_consume_to_s07_transitions": leg_trans, "steps": list((leg_steps or {}).keys()),
                "r2_5_es04_fail_cp02_transitions": branches_doc["branches"]["es04_fail_at_cp02"]["synthetic_state_transitions"]}, ok
    run_guard("J-02", "J_NEGATIVE_CONTROL", "NEGATIVE", "[음성 대조] R2.3 consume_to_s07은 ES04 FAIL과 무관하게 CP-01 후 CRR·소비·A1 생성(전이 1/1/1) — R2.5 공통 접두는 같은 입력에서 CP-02 종료·전이 0/0/0", j02, expected="DEFECT_REPRODUCED", kind="NEGATIVE_CONTROL")

    def j03():
        p = out_path("parent-cache-contact-and-output-path.json")
        d = load(p)
        pc = [os.path.relpath(dp, WS) for bd in (R2A, R2B, R2C, R21, R22, R23, R24)
              for dp, dn, fn in os.walk(bd) if os.path.basename(dp) == "__pycache__"]
        ok = (d["r2_5_execution_policy"]["legacy_verifier_import"] == "ISOLATED_TEMP_COPY_ONLY"
              and d["r2_5_execution_policy"]["parent_pycache_created"] == 0 and not pc
              and d["r2_5_execution_policy"]["frozen_roots_written_by_verifier"] == 0
              and d["parent_cache_contact_history"]["record_id"] == "R2.3-PARENT-CACHE-CONTACT-01")
        return {"legacy_verifier_import": d["r2_5_execution_policy"]["legacy_verifier_import"], "parent_pycache_dirs": pc,
                "history_record_id": d["parent_cache_contact_history"]["record_id"], "historical_contact_disclosed": True}, ok
    run_guard("J-03", "J_NEGATIVE_CONTROL", "NEGATIVE", "[운영 이력] R2.3 부모 캐시 접촉 이력(R2.3-PARENT-CACHE-CONTACT-01) 기록 + R2.5 격리 임시 사본 실행·부모 __pycache__ 0", j03, expected="DISCLOSED_AND_PREVENTED", kind="NEGATIVE_CONTROL")

    def j04():
        d23 = ctx_base["elig_view_r23"]
        ok = (view24 is not None and len(view24["DISPATCH_ELIGIBLE"]["all_of"]) == len(d23["DISPATCH_ELIGIBLE"]["all_of"]) == 17
              and set(view24["DISPATCH_ELIGIBLE"]["all_of"]) == set(d23["DISPATCH_ELIGIBLE"]["all_of"])
              and set(view24["CONSUMPTION_ELIGIBLE"]["all_of"]) == set(d23["CONSUMPTION_ELIGIBLE"]["all_of"])
              and view24["DISPATCH_ELIGIBLE"].get("atom_type_rule_r2_4") == "STRICT_BOOLEAN_TRUE_ONLY__NON_BOOL_IS_INVALID_TYPE")
        return {"dispatch_atoms_r2_3": len(d23["DISPATCH_ELIGIBLE"]["all_of"]), "dispatch_atoms_r2_4": len(view24["DISPATCH_ELIGIBLE"]["all_of"]) if view24 else None,
                "consumption_atoms_r2_3": len(d23["CONSUMPTION_ELIGIBLE"]["all_of"]), "consumption_atoms_r2_4": len(view24["CONSUMPTION_ELIGIBLE"]["all_of"]) if view24 else None,
                "atom_type_rule": view24["DISPATCH_ELIGIBLE"].get("atom_type_rule_r2_4") if view24 else None}, ok
    run_guard("J-04", "J_NEGATIVE_CONTROL", "NEGATIVE", "PATCH-R2-4-01은 원소 목록을 바꾸지 않고 엄격 타입 규칙 표식만 추가(dispatch 17·consumption 20 동일, 이름 집합 동일, R2.5 적용 뷰 무변경)", j04, expected="NARROW_DIFF_CONFIRMED", kind="NEGATIVE_CONTROL")

    # ============================================ GROUP K (R7-CE table)
    for i, cid in enumerate(R7_CE_IDS, start=1):
        def _mk(idx, _cid):
            def fn():
                r = _r7(_cid)
                extra_ok = True
                if _cid == "R7-CE-05":
                    extra_ok = (r["defect_model_rejected"] is False and r["computed_output"]["negative_control_failed_for_control_input"] is True)
                elif _cid in ("R7-CE-01", "R7-CE-02", "R7-CE-03", "R7-CE-04", "R7-CE-06", "R7-CE-07"):
                    extra_ok = bool(r["defect_model_rejected"] is True)
                return {"match": r["match"], "normal_model_accepted": r["normal_model_accepted"],
                        "defect_model_rejected": r.get("defect_model_rejected"),
                        "evaluation_type": r["evaluation_type"],
                        "legacy_verifier_kind": (r.get("defect_model") or {}).get("legacy_verifier_kind")}, bool(r["match"] and extra_ok)
            return fn
        run_guard("K-%02d" % i, "K_R7_CE_TABLE", "R7-CE", "[%s] %s" % (cid, "R7-CE 폐쇄형 반례 실행 검증"), _mk(i, cid))

    def k08():
        s = r7_doc["summary"]
        all_need = ["r7-ce-01-07-state-evaluation.json", "r7-ce-run.log", "post-consumption-boundary-evaluation-r2-5.json",
                    "branch-parity-evaluation-r2-5.json", "negative-control-evaluation-r2-5.json",
                    "output-isolation-reproduction-probe.json", "output-root-rejection-tests.json",
                    "preservation-scope-synthetic-test.json"]
        missing = [x for x in all_need if not os.path.isfile(out_path(x))]
        ok = (s["total"] == 7 and s["match"] == 7 and s["all_pass"] is True and not missing)
        return {"summary": s, "missing_evidence": missing}, ok
    run_guard("K-08", "K_R7_CE_TABLE", "R7-CE", "R7-CE-01~07 종합: 7/7 일치·all_pass=true·증거 파일 8종 생성(위치: 출력 루트)", k08)

    # ============================================ GROUP L (N02 output isolation / original protection)
    def l03():
        tests = {}
        for label, p in (("R2_4_EQUALS", R24), ("R2_4_INSIDE", os.path.join(R24, "evidence")),
                         ("R2_3_EQUALS", R23), ("R2_1_EQUALS", R21),
                         ("DOWNLOADS_ANCESTOR", DL), ("PACKAGE_DIR", HERE)):
            st, rs, _, _ = validate_output_root(p)
            tests[label] = {"status": st, "reason": rs}
        tmp = mkiso("iaas_r25_l03_")
        st_t, rs_t, _p_t, cls_t = validate_output_root(tmp)
        st_d, rs_d, _p_d, cls_d = validate_output_root(os.path.join(HERE, "evidence"))
        st_i, rs_i, _, _ = validate_output_root(os.path.join(HERE, "contracts"))
        ok = (all(v["status"] == "REJECTED" for v in tests.values())
              and st_t == "ACCEPTED" and cls_t == "EXTERNAL_OUTPUT_ROOT"
              and st_d == "ACCEPTED" and cls_d == "R2_5_PACKAGE_EVIDENCE_DIR"
              and st_i == "REJECTED")
        tests["ISOLATED_TEMP"] = {"status": st_t, "reason": rs_t, "classification": cls_t}
        tests["PACKAGE_EVIDENCE_DIR"] = {"status": st_d, "reason": rs_d, "classification": cls_d}
        tests["PACKAGE_NON_EVIDENCE_SUBDIR"] = {"status": st_i, "reason": rs_i}
        return {"validate_output_root_cases": tests}, ok
    run_guard("L-03", "L_OUTPUT_ISOLATION", "C1R24-N02", "출력 루트 검증 단위 대조: 동결 입력·상위·패키지 비증거 경로는 REJECTED, 외부 임시 루트·패키지 evidence는 ACCEPTED", l03)

    def l04():
        src = open(os.path.abspath(__file__), encoding="utf-8").read()
        v = []
        n_write_here = "with open(os.path.join(" + "HERE"
        if n_write_here in src:
            v.append("direct_write_to_HERE")
        n_dump_here = "dump(os.path.join(" + "HERE"
        if n_dump_here in src:
            v.append("dump_to_HERE")
        n_assign = '] = "NOT_APPLICABLE_' + 'BEFORE_CONSUMPTION"'
        n_map = 'cs = "NOT_APPLICABLE_' + 'BEFORE_CONSUMPTION"'
        if n_assign in src.replace(n_map, ""):
            v.append("direct_assignment_before_consumption_state")
        if n_map not in src:
            v.append("missing_derived_mapping")
        n_const1 = '"defect_model_rejected"' + ": True"
        n_const2 = "defect_model_rejected" + " = True"
        if n_const1 in src or n_const2 in src:
            v.append("constant_defect_model_rejected")
        n_blocked = 'out["blocked"] = ' + "False"
        if n_blocked in src:
            v.append("constant_blocked_false")
        if "judge_defect_model_rejection(" not in src or src.count("judge_defect_model_rejection(") < 3:
            v.append("judge_function_unused")
        if 'with open(p, "w", encoding="utf-8") as f:' not in src or 'def out_path(name):' not in src:
            v.append("missing_out_path_writer")
        if 'res["consumption_state"] = outcome["consumption_state"]' not in src:
            v.append("prefix_state_not_from_common_outcome")
        return {"violations": v, "checks_ko": ["HERE 직접 쓰기 0", "NOT_APPLICABLE_BEFORE_CONSUMPTION 직접 대입 0(도출 매핑만)",
                                                "defect_model_rejected 상수 0", "blocked=false 상수 0", "판정 함수 사용 확인"]}, not v
    run_guard("L-04", "L_OUTPUT_ISOLATION", "C1R24-N01~N04", "소스 정적 자체 감사: HERE 직접 쓰기 0·소비 이전 상태 직접 대입 0·defect_model_rejected 상수 0·blocked=false 상수 0·공통 결정표 경유", l04)

    # ============================================ N02 audit + original protection (before docs checks)
    def l01():
        cls = classify_audit_writes(OUT)
        cls["output_root"] = OUT
        cls["output_root_classification"] = OUT_CLASSIFICATION
        cls["allowed_isolated_temp_roots"] = len(ALLOWED_TMP_ROOTS)
        cls["evidence_files_written"] = sorted([x for x in os.listdir(OUT) if os.path.isfile(os.path.join(OUT, x))])
        ok = (cls["written_outside_allowed_roots"] == 0 and cls["written_under_output_root"] > 0)
        return cls, ok
    audit_res, audit_ok = None, False
    try:
        audit_res, audit_ok = l01()
    except Exception as e:  # noqa
        audit_res, audit_ok = {"exception": repr(e)}, False
    audit_res["snapshot_note_ko"] = "집계 시점은 이 감사 파일·원본 보호 감사·최종 검증 결과·실행 로그를 쓰기 직전이다. 그 4파일도 같은 출력 루트 아래에 쓴다."
    dump_out("output-isolation-audit.json", {"record_type": "IAAS_C1_R2_5_OUTPUT_ISOLATION_AUDIT",
                                             "schema": "iaas-c1-r2-5.output-isolation-audit.1",
                                             "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.5",
                                             "captured_at_kst": run_at, **audit_res})
    add("L-01", "L_OUTPUT_ISOLATION", "C1R24-N02", "쓰기 감사 훅 실측: 이번 실행의 모든 쓰기는 --output-root 또는 격리 임시 샌드박스 아래에만 있었고 허용 밖 쓰기 0",
        "PASS", {k: audit_res.get(k) for k in ("unique_written_paths", "written_under_output_root", "written_under_isolated_temp_sandboxes",
                                                "written_outside_allowed_roots", "outside_paths", "output_root_classification")}, audit_ok)

    frozen_post = frozen_manifests()
    frozen_cmp = compare_manifests(frozen_pre, frozen_post)
    frozen_ok = all(v["unchanged"] for v in frozen_cmp.values()) and all(
        frozen_post[l]["file_count"] == FROZEN_EXPECTED_FILE_COUNTS[l] and frozen_post[l]["pycache_dirs"] == 0 for l in frozen_post)
    protection_doc = {"record_type": "IAAS_C1_R2_5_ORIGINAL_PROTECTION_AUDIT", "schema": "iaas-c1-r2-5.original-protection-audit.1",
                      "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.5", "captured_at_kst": run_at,
                      "note_ko": "실행 전·후 동결 입력(R2 원본 3폴더·R2.1·R2.2·R2.3·R2.4)의 전체 파일 목록·바이트·sha256 다이제스트를 대조했다. 변경·누락·추가 0건.",
                      "frozen_roots": {k: {"root": frozen_post[k]["root"], "file_count": frozen_post[k]["file_count"],
                                           "digest_before": frozen_pre[k]["digest"], "digest_after": frozen_post[k]["digest"],
                                           "changed_count": frozen_cmp[k]["changed_count"], "missing_count": frozen_cmp[k]["missing_count"],
                                           "added_count": frozen_cmp[k]["added_count"], "unchanged": frozen_cmp[k]["unchanged"],
                                           "pycache_dirs": frozen_post[k]["pycache_dirs"]} for k in frozen_post},
                      "all_frozen_inputs_unchanged": bool(frozen_ok),
                      "frozen_roots_modified": sum(frozen_cmp[k]["changed_count"] + frozen_cmp[k]["missing_count"] + frozen_cmp[k]["added_count"] for k in frozen_cmp)}
    dump_out("original-protection-audit.json", protection_doc)
    add("L-02", "L_OUTPUT_ISOLATION", "C1R24-N02", "동결 입력 원본 보호: 실행 전·후 R2 78·R2.1 31·R2.2 32·R2.3 30·R2.4 29파일 목록·바이트·sha 대조 → 변경·누락·추가 0, __pycache__ 0",
        "PASS", {"frozen_roots": {k: {"file_count": frozen_post[k]["file_count"], "unchanged": frozen_cmp[k]["unchanged"],
                                      "digest": frozen_post[k]["digest"]} for k in frozen_post},
                "frozen_roots_modified": protection_doc["frozen_roots_modified"]}, frozen_ok)

    # ============================================ GROUP I (matrix / docs)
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
            for ev in f.get("evidence", []):
                if not os.path.isfile(out_path(ev)):
                    bad.append("%s:missing_evidence:%s" % (f["id"], ev))
        ok = (len(mx["findings"]) == 5 and not bad and sorted(f["id"] for f in mx["findings"]) == sorted(R25_FINDING_IDS))
        return {"findings": [f["id"] for f in mx["findings"]], "missing_refs": bad}, ok
    run_guard("I-01", "I_MATRIX_DOC", "MATRIX", "01-FINDINGS-CLOSURE-MATRIX.json: C1R24-N01~N05 5건·참조 검사 ID 전건 통과·변경 파일 존재·증거 파일 존재", i01)

    def i02():
        v = []
        for p in ("00-R2-5-CHANGELOG.md", "02-VALID-ARTIFACT-MAP.md", "03-R7-COUNTEREXAMPLES-R2-5.md"):
            if not os.path.isfile(os.path.join(HERE, p)):
                v.append("missing:" + p)
        if v:
            return {"violations": v}, False
        cl = open(os.path.join(HERE, "00-R2-5-CHANGELOG.md"), encoding="utf-8").read()
        for tok in R7_CE_IDS + R25_FINDING_IDS:
            if tok not in cl:
                v.append("changelog_mentions:" + tok)
        r7d = open(os.path.join(HERE, "03-R7-COUNTEREXAMPLES-R2-5.md"), encoding="utf-8").read()
        for tok in R7_CE_IDS:
            if tok not in r7d:
                v.append("r7doc_mentions:" + tok)
        if "R2.4" not in cl:
            v.append("changelog_r2_4_note")
        return {"violations": v}, not v
    run_guard("I-02", "I_MATRIX_DOC", "DOCS", "변경 정본·유효 산출물 대응표·R7 반례 문서 존재 및 R7-CE-01~07·C1R24-N01~05 기재", i02)

    def i03():
        mp = open(os.path.join(HERE, "02-VALID-ARTIFACT-MAP.md"), encoding="utf-8").read()
        v = []
        vsha = sha256_file(os.path.abspath(__file__))
        if vsha not in mp:
            v.append("verifier_sha")
        for name in R25_CONTRACTS:
            if sha256_file(os.path.join(HERE, "contracts", name)) not in mp:
                v.append("contract_sha:" + name)
        for name in ("fixture-r7-ce-inputs-r2-5.json",):
            if sha256_file(os.path.join(HERE, "fixtures", name)) not in mp:
                v.append("fixture_sha:" + name)
        return {"violations": v, "verifier_sha256": vsha}, not v
    run_guard("I-03", "I_MATRIX_DOC", "DOCS", "유효 산출물 대응표(02): 유효 검사기·R2.5 계약 4종·fixture sha256 핀 일치", i03)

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
                        (R25_FINDING_IDS + ["C1R23-N01", "C1R23-N02", "C1R23-N03", "C1R23-N04", "R6-CE", "R7-CE"])}
    static_ok = not failed
    r6_all = r6_doc["summary"]["all_pass"]
    r5_all = r5_doc["summary"]["all_pass"]
    r4_all = r4_doc["summary"]["all_pass"]
    r7_all = r7_doc["summary"]["all_pass"]
    normal_path_reachable = bool(connected["all_pass"] and connected.get("connected_evidence_complete") is True
                                 and connected.get("request_identity_chain_verified") is True)
    gate = "PASS" if (static_ok and normal_path_reachable and r6_all and r5_all and r4_all and r7_all
                      and boundary["all_match"] and boundary["closure_condition_satisfied"]) else "FAIL"

    result = {
        "record_type": "IAAS_C1_R2_5_INTEGRATED_VERIFICATION_RESULT",
        "schema": "iaas-c1-r2-5.verification-result.1",
        "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.5",
        "case_id": "IAAS-C1-REMEDIATION-DESIGN-PILOT-026",
        "source_round": 7,
        "remediation_round": "R2.5",
        "reproduction_role": args.reproduction_role,
        "run_at_kst": run_at,
        "verifier": {"file": "verify_r2_5_integrated.py", "sha256": sha256_file(os.path.abspath(__file__)), "bytes": os.path.getsize(os.path.abspath(__file__))},
        "workspace_root": WS,
        "output_root": OUT,
        "output_root_classification": OUT_CLASSIFICATION,
        "r2_originals_roots": {"R2A": os.path.relpath(R2A, WS), "R2B": os.path.relpath(R2B, WS), "R2C": os.path.relpath(R2C, WS)},
        "r2_1_baseline_root": os.path.relpath(R21, WS),
        "r2_2_baseline_root": os.path.relpath(R22, WS),
        "r2_3_baseline_root": os.path.relpath(R23, WS),
        "r2_4_baseline_root": os.path.relpath(R24, WS),
        "output_isolation": {"classification": OUT_CLASSIFICATION, "output_root": OUT,
                             "written_under_output_root": audit_res.get("written_under_output_root"),
                             "written_under_isolated_temp_sandboxes": audit_res.get("written_under_isolated_temp_sandboxes"),
                             "written_outside_allowed_roots": audit_res.get("written_outside_allowed_roots"),
                             "evidence_files_written": audit_res.get("evidence_files_written"),
                             "frozen_roots_modified": protection_doc["frozen_roots_modified"],
                             "frozen_roots_unchanged": bool(frozen_ok)},
        "reachability_summary": {
            "STATIC_STRUCTURE_CHECKS": "PASS" if static_ok else "FAIL",
            "NORMAL_PATH_REACHABLE": normal_path_reachable,
            "NORMAL_PATH_REACHABLE_DEFINITION_KO": "공통 CP-01~05(1회) + CP-06~10 10단계 완주 ∧ CP-02 입력·판정·출력 핀 완전 ∧ 요청 신원 사슬 일치",
            "R6_CE_ALL_PASS": r6_all, "R5_CE_ALL_PASS": r5_all, "R4_CE_ALL_PASS": r4_all, "R7_CE_ALL_PASS": r7_all,
            "POST_CONSUMPTION_BOUNDARY_ALL_MATCH": boundary["all_match"],
            "POST_CONSUMPTION_CLOSURE_CONDITION_SATISFIED": boundary["closure_condition_satisfied"],
            "connected_path_transitions": connected["transitions"],
            "external_side_effects_actual": connected["external"],
            "request_identity_chain": connected.get("request_identity_chain"),
            "cp02_evidence_complete": connected.get("cp02_evidence_complete"),
            "common_prefix_invocation_count_on_normal_path": connected.get("common_prefix_invocation_count"),
            "gate_rule": "gate PASS iff STATIC_STRUCTURE_CHECKS==PASS AND NORMAL_PATH_REACHABLE AND R6/R5/R4/R7 all_pass AND boundary all_match AND closure satisfied",
        },
        "summary": {
            "total_checks": len(RESULTS), "passed": passed, "failed": len(failed), "failed_ids": failed,
            "positive_controls": len(RESULTS) - len(neg), "negative_controls": len(neg), "negative_controls_detected": neg_ok,
            "groups": dict(by_group), "gate_result": gate, "findings_checks": findings_covered,
            "r6_ce_summary": r6_doc["summary"], "r5_ce_summary": r5_doc["summary"], "r4_ce_summary": r4_doc["summary"],
            "r7_ce_summary": r7_doc["summary"],
            "truth_table_summary": tt_doc["summary"],
            "post_consumption_boundary": {"rows_total": boundary["rows_total"], "rows_match": boundary["rows_match"],
                                          "closure_condition_satisfied": boundary["closure_condition_satisfied"]},
        },
        "patched_views": {
            "r2_1_views": {p: {"recorded_sha256": v["recorded_sha256"], "computed_sha256": v["computed_sha256"], "bytes": v["computed_bytes"], "view_ok": v["view_ok"]} for p, v in ctx_base["r21_view_info"].items()},
            "r2_2_cumulative_views": {p: {"recorded_sha256": v["recorded_sha256"], "computed_sha256": v["computed_sha256"], "bytes": v["computed_bytes"], "view_ok": v["view_ok"]} for p, v in ctx_base["r22_view_info"].items()},
            "r2_3_cumulative_views": {"PATCH-R2-3-01": ctx_base["r23_view_info"]},
            "r2_4_cumulative_views": {"PATCH-R2-4-01": r24_view_info},
        },
        "checks": RESULTS,
        "boundary": {"approval_issued": False, "real_execution_layer_ready": False, "pre_a": "NOT_RUN", "hk_d7": "NOT_ISSUED",
                     "real_product_663": "NOT_RUN", "execution": "BLOCKED", "d03_isolated": True, "d03_mixed": False, "iaas_only": True,
                     "execution_plan_sha256": None, "execution_plan_sha256_status": "NOT_COMPUTED"},
        "notes": [
            "모든 판정은 R2 원본 3폴더·R2.1·R2.2·R2.3·R2.4 산출물(읽기 전용, 임시 사본)과 R2.5 계약/fixture를 읽어 계산했다. 결과값을 소스에 하드코딩하지 않는다.",
            "모든 생성 파일은 --output-root 아래에만 쓴다(out_path). 동결 입력과 같거나 그 내부·상위이면 실행 전 exit 2로 거부한다.",
            "과거 검사기(R2.3/R2.2/R2.1)는 tempfile 임시 사본에서만 import/실행했다(sys.dont_write_bytecode=True, PYTHONDONTWRITEBYTECODE=1). 부모 폴더에 __pycache__를 만들지 않는다.",
            "이 검사기는 설계·정적·합성 상태 계산 검사다. 실제 조직·자격·PRE-A·제품 실행은 수행하지 않는다.",
        ],
    }
    with open(out_path("verification-result.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
        f.write("\n")

    log_lines = ["SUMMARY total=%d passed=%d failed=%d negative_controls=%d/%d gate=%s" % (
        len(RESULTS), passed, len(failed), neg_ok, len(neg), gate),
        "REACHABILITY static=%s normal_path=%s r6=%s r5=%s r4=%s r7=%s boundary=%s closure=%s" % (
            result["reachability_summary"]["STATIC_STRUCTURE_CHECKS"], normal_path_reachable, r6_all, r5_all, r4_all, r7_all,
            boundary["all_match"], boundary["closure_condition_satisfied"]),
        "OUTPUT_ROOT=%s classification=%s written_outside_allowed_roots=%s frozen_roots_modified=%s" % (
            OUT, OUT_CLASSIFICATION, audit_res.get("written_outside_allowed_roots"), protection_doc["frozen_roots_modified"])]
    for r in RESULTS:
        log_lines.append("%-6s %-4s %-34s %s | %s" % (r["id"], "OK" if r["passed"] else "FAIL", r["group"], r["kind"][:4], r["description"]))
        if not r["passed"]:
            log_lines.append("    actual: " + json.dumps(r["actual"], ensure_ascii=False)[:900])
    write_text_out("verification-run.log", "\n".join(log_lines) + "\n")

    print(log_lines[0])
    print(log_lines[1])
    print(log_lines[2])
    for r in RESULTS:
        print("%-6s %-4s %-34s %s | %s" % (r["id"], "OK" if r["passed"] else "FAIL", r["group"], r["kind"][:4], r["description"]))
        if not r["passed"]:
            print("    actual:", json.dumps(r["actual"], ensure_ascii=False)[:900])
    return 0 if gate == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
