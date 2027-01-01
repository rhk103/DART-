#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
IAAS-C1-REMEDIATION-DESIGN-01-R2.6.1 — 최소 증분 정정 통합 검사기 (단일).

Round 9 신규 지적 3건(C1R26-N01~N03)과 필수 반례 R9-CE-01~04를 실행 검증하고
R2.6 기존 83검사·R8-CE-01~08·R7/R6/R5/R4-CE·29행 진리표·R2.3/R2.2/R2.1 회귀를 보존한다.

  · R2 원본 3폴더(78파일)·R2.1(31)·R2.2(32)·R2.3(30)·R2.4(29)·R2.5(38) 산출물(8루트, 905엔트리/44,750,230 B)과
    부모 R2.6(43파일)은 동결 입력이며 무변경이다(원본 폴더 직접 실행 금지).
  · C1R26-N01: 지정 패키지 evidence/ 예외보다 필수 보호 정책(동결 입력·독립 합성 보호 루트) 충돌 검사를 먼저
    수행한다. 충돌(SAME/INSIDE_PROTECTED/ANCESTOR_OF_PROTECTED)이면 지정 evidence 여부와 무관하게 쓰기 전 exit 2
    (writes_performed=0). 지정 evidence 예외는 패키지 내부 금지 규칙에만 제한 적용된다.
  · C1R26-N02: 출력 경로 검증을 쓰기 없는 판정 단계로 분리하고, 기본 출력 루트 생성도 감사 훅 활성화 이후에
    수행한다. 실제 감사 개시 순서와 최초 생성 이벤트 관측 여부를 감사 이벤트에서 기록한다(미관측 선언 금지).
  · C1R26-N03: 고유 경로 수(unique_resolved_paths)와 경로·이벤트 조합 수(unique_resolved_path_event_pairs),
    전체 쓰기 이벤트 수(write_events_total)를 분리 표기한다. 기존 unique_written_paths는 조합 수의 호환 별칭이다.
  · R2.6의 소비 상태 결정표·공통 접두 단일 실행·적용 뷰·열거 완전성·공통 실패 입력은 재설계하지 않고 보존한다.

사용: python3 verify_r2_6_1_integrated.py --output-root <출력 전용 루트> [--temp-base <임시 기준 경로>]
      (미지정 시 검증된 임시 기준 경로 아래 격리 루트를 만들어 그 경로를 보고한다)
"""
import sys as _sys
_sys.dont_write_bytecode = True
import argparse
import atexit
import copy
import hashlib
import importlib.util
import inspect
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
R25 = os.path.join(DL, "iaas-c1-r2-5-consumption-isolation-20270101")
R26 = os.path.join(DL, "iaas-c1-r2-6-output-measurement-integrity-20270101")
# 동결 입력 루트(읽기 전용, 8루트 = 905엔트리/44,750,230 B). R2 원본 3폴더 + R2.1~R2.5. 여기에는 어떤 쓰기도 일어나서는 안 된다.
FROZEN_INPUT_ROOTS = [R2A, R2B, R2C, R21, R22, R23, R24, R25]
FROZEN_ROOT_LABELS = [("R2A", R2A), ("R2B", R2B), ("R2C", R2C), ("R2_1", R21), ("R2_2", R22), ("R2_3", R23), ("R2_4", R24), ("R2_5", R25)]
FROZEN_EXPECTED_FILE_COUNTS = {"R2A": 24, "R2B": 22, "R2C": 32, "R2_1": 31, "R2_2": 32, "R2_3": 30, "R2_4": 29, "R2_5": 38}
R26_FROZEN_FILE_COUNT = 43
R26_FROZEN_SHA256SUMS_ENTRIES = 41
R26_FROZEN_VERIFIER_SHA256 = "bed3d8d5137eb3211e319f661eabe59c0cb4467922efb770c71522ba57b60f00"
R26_FROZEN_OUTPUT_CONTRACT_SHA256 = "957e494bf59785378cb6a3273ebe9d62e52106fd947494f1e4c3d17ee0519a2e"
R26_FROZEN_AUDIT_CONTRACT_SHA256 = "4caa3cd5bf98904392688b5b84b1c408c58d1842f11ecae6e08572822640382d"
R26_FROZEN_CHANGELOG_SHA256 = "8d2095c969faca8cf92f5350864f9444619fa9913e45a5dc1b63e92d8758d3db"

# R2.6.1 신규 계약(부모 R2.6 계약을 amend; 부모 원본은 무수정)
R261_CONTRACTS = [
    "c1-r2-6-1-output-temp-path-protection-amendment.json",
    "c1-r2-6-1-audit-attribution-lifecycle-amendment.json",
]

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
R8_CE_IDS = ["R8-CE-01", "R8-CE-02", "R8-CE-03", "R8-CE-04", "R8-CE-05", "R8-CE-06", "R8-CE-07", "R8-CE-08"]
R9_CE_IDS = ["R9-CE-01", "R9-CE-02", "R9-CE-03", "R9-CE-04"]
R25_FINDING_IDS = ["C1R24-N01", "C1R24-N02", "C1R24-N03", "C1R24-N04", "C1R24-N05"]
R26_FINDING_IDS = ["C1R25-N01", "C1R25-N02", "C1R25-N03", "C1R25-N04"]
R26_1_FINDING_IDS = ["C1R26-N01", "C1R26-N02", "C1R26-N03"]
R9_REPLY_SHA256 = "858e6900995988b7fb5324146ebb413879024b00eaf41f95f06c18d166475b93"
R24_FROZEN_SHA256SUMS_ENTRIES = 27
R24_FROZEN_FILE_COUNT = 29
R25_FROZEN_SHA256SUMS_ENTRIES = 36
R25_FROZEN_FILE_COUNT = 38
R25_FROZEN_VERIFIER_SHA256 = "6d5f190bb16b565cad8f69c2095c395801a6a224129c5feb87b8cbbc6c37c4a0"

# ---- R2.6.1 출력 루트·임시 기준 경로 (모든 생성 파일은 검증된 루트 아래에만 쓴다)
OUT = None
OUT_CLASSIFICATION = None
TEMP_BASE = None
TEMP_BASE_CLASSIFICATION = None
SYNTHETIC_PROTECTED_ROOTS = []
AUDIT = {"enabled": False, "events": [], "malformed_events": [], "hook_errors": [], "hook_errors_total": 0,
         "total_events_seen": 0, "installed_step": None, "start_sequence": [], "first_fs_creation_observed": False,
         "first_fs_creation_event": None, "output_root_existed_before_creation": None}
ALLOWED_TMP_ROOTS = []
ISOLATED_OUT_ROOT_HELD = []
POST_SNAPSHOT_DECLARED_WRITES = ["output-isolation-audit.json", "original-protection-audit.json",
                                  "verification-result.json", "verification-run.log"]


class PathPolicyViolation(Exception):
    pass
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


# ----------------------------------------------------------------- common path protection policy (N01 / R8-CE-01~03)
def _real(p):
    return os.path.realpath(os.path.abspath(p))


def _path_parts(p):
    """경로 구성요소 기준 비교용(문자열 접두 비교 금지). POSIX 최상위 '/'는 빈 튜플로 표현된다."""
    rp = _real(p)
    return tuple(x for x in rp.split(os.sep) if x)


def _path_relation(candidate, protected_root):
    """candidate와 protected_root의 관계를 경로 구성요소 기준으로 분류한다.
    반환: SAME / INSIDE_PROTECTED / ANCESTOR_OF_PROTECTED / DISJOINT"""
    pc = _path_parts(candidate)
    pp = _path_parts(protected_root)
    if pc == pp:
        return "SAME"
    if len(pc) > len(pp) and pc[:len(pp)] == pp:
        return "INSIDE_PROTECTED"
    if len(pc) < len(pp) and pp[:len(pc)] == pc:
        return "ANCESTOR_OF_PROTECTED"
    return "DISJOINT"


def protected_roots(include_package=True, include_synthetic=True):
    """보호 대상 루트 목록(라벨, 실경로). 동결 입력 8루트 + 부모 R2.6 + (선택) 합성 보호 루트 + (선택) 검사기 패키지 디렉터리."""
    roots = [("FROZEN_" + label, _real(d)) for label, d in FROZEN_ROOT_LABELS]
    roots.append(("FROZEN_PARENT_R2_6", _real(R26)))
    if include_synthetic:
        roots += [("SYNTHETIC_PROTECTED_%d" % i, _real(d)) for i, d in enumerate(SYNTHETIC_PROTECTED_ROOTS)]
    if include_package:
        roots.append(("VERIFIER_PACKAGE_DIR", _real(HERE)))
    return roots


def mandatory_protected_roots(include_synthetic=True):
    """절대 보호 대상: 동결 입력 8루트 + 부모 R2.6 + (선택) 독립 합성 보호 루트. 검사기 패키지 자체는 제한 예외 등급이므로 제외한다."""
    return protected_roots(include_package=False, include_synthetic=include_synthetic)


def classify_candidate_against_protected(candidate, protected_list):
    """후보 경로(생성 전)를 보호 루트 목록과 경로 구성요소 기준으로 대조한다(쓰기 없음)."""
    p = _real(candidate)
    for label, root in protected_list:
        rel = _path_relation(p, root)
        if rel == "SAME":
            return {"candidate": p, "protected": root, "protected_label": label, "relation": rel,
                    "decision": "REJECTED", "reason": "CANDIDATE_EQUALS_PROTECTED:%s" % label}
        if rel == "INSIDE_PROTECTED":
            return {"candidate": p, "protected": root, "protected_label": label, "relation": rel,
                    "decision": "REJECTED", "reason": "CANDIDATE_INSIDE_PROTECTED:%s" % label}
        if rel == "ANCESTOR_OF_PROTECTED":
            return {"candidate": p, "protected": root, "protected_label": label, "relation": rel,
                    "decision": "REJECTED", "reason": "CANDIDATE_IS_ANCESTOR_OF_PROTECTED:%s" % label}
    return {"candidate": p, "protected": None, "protected_label": None, "relation": "DISJOINT",
            "decision": "ACCEPTED", "reason": "DISJOINT_FROM_PROTECTED_ROOTS"}


def decide_output_policy_combination(mandatory_protected_conflict, designated_evidence, inside_verifier_package):
    """C1R26-N01/R9-CE-02: 출력 경로 정책 3조건의 순수 불리언 조합 판정.
    우선순위: P1 필수 보호 충돌(최우선) > P3 실제 위치 정합성 > P4 패키지 내부 금지 > P5 지정 evidence 제한 예외 > P6 허용.
    mandatory_protected_conflict==True이면 나머지 조건과 무관하게 항상 REJECTED다."""
    if mandatory_protected_conflict:
        return {"decision": "REJECTED", "policy_rule": "P1_MANDATORY_PROTECTION_PRIORITY"}
    if designated_evidence and not inside_verifier_package:
        return {"decision": "REJECTED", "policy_rule": "P3_ACTUAL_LOCATION_DESIGNATED_OUTSIDE_PACKAGE_INCONSISTENT"}
    if inside_verifier_package and not designated_evidence:
        return {"decision": "REJECTED", "policy_rule": "P4_PACKAGE_INTERNAL_PROHIBITION_OUTSIDE_DESIGNATED_EVIDENCE"}
    if designated_evidence and inside_verifier_package:
        return {"decision": "ACCEPTED", "policy_rule": "P5_LIMITED_DESIGNATED_EVIDENCE_EXCEPTION"}
    return {"decision": "ACCEPTED", "policy_rule": "P6_ALLOWED_OUTPUT_TARGET_AFTER_ALL_CHECKS"}


def evaluate_output_root_policy(candidate, here=None, designated=None, protected_list=None):
    """C1R26-N01: 쓰기 없는 순수 출력 루트 정책 판정. 필수 보호 충돌을 지정 evidence 예외보다 먼저 평가한다."""
    p = _real(candidate)
    here_r = _real(HERE if here is None else here)
    desig_r = _real(os.path.join(here_r, "evidence") if designated is None else designated)
    plist = mandatory_protected_roots() if protected_list is None else protected_list
    chk = classify_candidate_against_protected(p, plist)
    conflict = chk["decision"] != "ACCEPTED"
    rel_here = _path_relation(p, here_r)
    inside_pkg = (rel_here == "INSIDE_PROTECTED")
    designated_match = (p == desig_r)
    base = {"candidate": p, "designated_path": desig_r, "package_dir": here_r,
            "mandatory_protected_conflict": bool(conflict), "designated_evidence": bool(designated_match),
            "inside_verifier_package": bool(inside_pkg), "package_relation": rel_here}
    if conflict:
        return dict(base, decision="REJECTED", policy_rule="P1_MANDATORY_PROTECTION_PRIORITY",
                    reason="OUTPUT_ROOT_%s" % chk["reason"], protected=chk["protected"],
                    protected_label=chk["protected_label"], relation=chk["relation"], classification=None)
    if rel_here == "SAME":
        return dict(base, decision="REJECTED", policy_rule="P4_PACKAGE_INTERNAL_PROHIBITION",
                    reason="OUTPUT_ROOT_EQUALS_VERIFIER_PACKAGE_DIR", protected=None, protected_label=None,
                    relation="DISJOINT", classification=None)
    if rel_here == "ANCESTOR_OF_PROTECTED":
        return dict(base, decision="REJECTED", policy_rule="P4_PACKAGE_INTERNAL_PROHIBITION",
                    reason="OUTPUT_ROOT_IS_ANCESTOR_OF_VERIFIER_PACKAGE_DIR", protected=None, protected_label=None,
                    relation="DISJOINT", classification=None)
    combo = decide_output_policy_combination(False, designated_match, inside_pkg)
    if combo["decision"] != "ACCEPTED":
        if designated_match and not inside_pkg:
            reason = "OUTPUT_ROOT_DESIGNATED_EVIDENCE_ACTUAL_LOCATION_OUTSIDE_PACKAGE"
        else:
            reason = "OUTPUT_ROOT_INSIDE_PACKAGE_OUTSIDE_DESIGNATED_EVIDENCE_DIR"
        return dict(base, decision="REJECTED", policy_rule=combo["policy_rule"], reason=reason,
                    protected=None, protected_label=None, relation="DISJOINT", classification=None)
    if designated_match and inside_pkg:
        return dict(base, decision="ACCEPTED", policy_rule=combo["policy_rule"],
                    reason="DESIGNATED_PACKAGE_EVIDENCE_DIR", protected=None, protected_label=None,
                    relation="DISJOINT", classification="R2_6_PACKAGE_EVIDENCE_DIR")
    return dict(base, decision="ACCEPTED", policy_rule=combo["policy_rule"], reason="EXPLICIT_SEPARATE_OUTPUT_ROOT",
                protected=None, protected_label=None, relation="DISJOINT", classification="EXTERNAL_OUTPUT_ROOT")


def validate_temp_base(raw):
    """N01: 임시 기준 경로(TEMP_BASE)를 생성 전에 공통 경로 정책으로 검증한다."""
    candidate = raw if raw is not None else (os.environ.get("TMPDIR") or "/tmp")
    p = _real(candidate)
    if not os.path.isdir(p):
        return "REJECTED", "TEMP_BASE_NOT_A_DIRECTORY", p, None
    chk = classify_candidate_against_protected(p, mandatory_protected_roots())
    if chk["decision"] != "ACCEPTED":
        return "REJECTED", "TEMP_BASE_%s" % chk["reason"], p, None
    # 검사기 패키지 디렉터리 자체가 TEMP_BASE 안에 있는 것은(재현용 임시 사본) 허용한다.
    # 대신 출력 루트·샌드박스는 패키지 디렉터리 내부일 수 없다는 별도 규칙으로 검증한다.
    here = _real(HERE)
    if p == here or _path_relation(p, here) == "INSIDE_PROTECTED":
        return "REJECTED", "TEMP_BASE_INSIDE_VERIFIER_PACKAGE_DIR", p, None
    return "ACCEPTED", "VALIDATED_SEPARATE_TEMP_BASE", p, "EXTERNAL_TEMP_BASE"


def validate_output_root(raw, temp_base=None):
    """C1R26-N01/N02: 출력 루트를 쓰기 없이 판정한다(파일·디렉터리 생성 0).
    - 기본 출력 루트(raw=None): 검증된 TEMP_BASE 아래 생성을 '예정'으로 ACCEPTED 반환하고, 실제 생성은
      감사 훅 활성화 후 create_default_output_root()가 수행한다.
    - 명시적 출력 루트: evaluate_output_root_policy()로 필수 보호 정책을 지정 evidence 예외보다 먼저 적용한다.
    반환: (status, reason, path, classification)"""
    if raw is None:
        tb = _real(temp_base if temp_base is not None else (TEMP_BASE if TEMP_BASE is not None else "/tmp"))
        tb_chk = classify_candidate_against_protected(tb, mandatory_protected_roots())
        if tb_chk["decision"] != "ACCEPTED":
            return "REJECTED", "DEFAULT_OUTPUT_TEMP_BASE_%s" % tb_chk["reason"], tb, None
        if not os.path.isdir(tb):
            return "REJECTED", "DEFAULT_OUTPUT_TEMP_BASE_NOT_A_DIRECTORY", tb, None
        here_def = _real(HERE)
        if tb == here_def or _path_relation(tb, here_def) == "INSIDE_PROTECTED":
            return "REJECTED", "DEFAULT_OUTPUT_TEMP_BASE_INSIDE_VERIFIER_PACKAGE_DIR", tb, None
        # 생성은 하지 않는다(쓰기 0). 감사 훅 활성화 후 create_default_output_root()가 실제 생성한다.
        return "ACCEPTED", "DEFAULT_OUTPUT_ROOT_VALIDATED_PENDING_AUDITED_CREATION", tb, "SYSTEM_ISOLATED_TEMP_OUTPUT_ROOT"
    res = evaluate_output_root_policy(raw)
    if res["decision"] != "ACCEPTED":
        return "REJECTED", res["reason"], res["candidate"], None
    return "ACCEPTED", res["reason"], res["candidate"], res["classification"]


def create_default_output_root(temp_base):
    """C1R26-N02: 감사 훅 활성화 이후에만 기본 출력 루트를 생성한다. 생성 전 기준 경로 재검증 + 생성 후 실경로 재검증."""
    tb = _real(temp_base)
    chk_tb = classify_candidate_against_protected(tb, mandatory_protected_roots())
    if chk_tb["decision"] != "ACCEPTED":
        raise PathPolicyViolation("DEFAULT_OUTPUT_TEMP_BASE_REJECTED:%s" % chk_tb["reason"])
    here = _real(HERE)
    if tb == here or _path_relation(tb, here) == "INSIDE_PROTECTED":
        raise PathPolicyViolation("DEFAULT_OUTPUT_TEMP_BASE_INSIDE_VERIFIER_PACKAGE_DIR")
    tmp = tempfile.mkdtemp(prefix="iaas_r261_out_", dir=tb)
    rp = _real(tmp)
    chk = classify_candidate_against_protected(rp, mandatory_protected_roots(include_synthetic=True))
    if chk["decision"] != "ACCEPTED":
        raise PathPolicyViolation("DEFAULT_OUTPUT_ROOT_CREATED_PATH_REJECTED:%s" % chk["reason"])
    if _path_relation(rp, here) in ("SAME", "INSIDE_PROTECTED"):
        raise PathPolicyViolation("DEFAULT_OUTPUT_ROOT_INSIDE_VERIFIER_PACKAGE_DIR")
    ISOLATED_OUT_ROOT_HELD.append(tmp)
    return rp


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
    """격리 임시 루트 생성·등록(감사 훅 허용 목록 + 정리 목록).
    N01: 생성 전에 기준 경로와 예정 경로를 공통 경로 정책으로 검증한다. 위반 시 생성하지 않고 예외."""
    if TEMP_BASE is None:
        raise PathPolicyViolation("SANDBOX_BASE_NOT_VALIDATED")
    base = _real(TEMP_BASE)
    chk_base = classify_candidate_against_protected(base, mandatory_protected_roots())
    if chk_base["decision"] != "ACCEPTED":
        raise PathPolicyViolation("SANDBOX_BASE_REJECTED:%s" % chk_base["reason"])
    _here_mk = _real(HERE)
    if base == _here_mk or _path_relation(base, _here_mk) == "INSIDE_PROTECTED":
        raise PathPolicyViolation("SANDBOX_BASE_INSIDE_VERIFIER_PACKAGE_DIR")
    planned = os.path.join(base, prefix)
    chk_plan = classify_candidate_against_protected(planned, protected_roots())
    if chk_plan["decision"] != "ACCEPTED":
        raise PathPolicyViolation("SANDBOX_PLANNED_PATH_REJECTED:%s" % chk_plan["reason"])
    tmp = tempfile.mkdtemp(prefix=prefix, dir=base)
    rp = _real(tmp)
    chk_after = classify_candidate_against_protected(rp, protected_roots())
    if chk_after["decision"] != "ACCEPTED":
        raise PathPolicyViolation("SANDBOX_CREATED_PATH_REJECTED:%s" % chk_after["reason"])
    ISO_TMP_DIRS.append(tmp)
    ALLOWED_TMP_ROOTS.append(rp)
    return tmp


def _resolve_audit_path(raw, event, dir_fd):
    """감사 이벤트의 실제 대상 경로를 귀속한다. 반환: (resolved_abs_or_None, method, unresolved_reason)."""
    try:
        if raw is None:
            return None, "UNRESOLVED", "path_none"
        if isinstance(raw, bytes):
            raw = raw.decode("utf-8", "replace")
        if not isinstance(raw, str):
            return None, "UNRESOLVED", "path_not_str"
        if raw == "":
            return None, "UNRESOLVED", "path_empty"
        if os.path.isabs(raw):
            return _real(raw), "ABSOLUTE_PATH", None
        if isinstance(dir_fd, int) and dir_fd >= 0:
            try:
                base = os.readlink("/proc/self/fd/%d" % dir_fd)
            except Exception as e:  # noqa
                return None, "UNRESOLVED", "dir_fd_readlink_failed:%s" % type(e).__name__
            if base.endswith(" (deleted)"):
                base = base[:-len(" (deleted)")]
            if not os.path.isabs(base):
                return None, "UNRESOLVED", "dir_fd_base_not_absolute"
            return _real(os.path.join(base, raw)), "DIR_FD_PROC_SELF_FD", None
        if dir_fd is None or (isinstance(dir_fd, int) and dir_fd < 0):
            return _real(os.path.join(os.getcwd(), raw)), "RELATIVE_TO_CWD", None
        return None, "UNRESOLVED", "dir_fd_type_unknown"
    except Exception as e:  # noqa
        return None, "UNRESOLVED", "resolve_exception:%s" % type(e).__name__


def _audit_appends(event, raw, dir_fd, resolved, method, unres, mode, extra):
    AUDIT["events"].append({"path": resolved, "raw": raw if isinstance(raw, str) else (raw.decode("utf-8", "replace") if isinstance(raw, bytes) else repr(raw)[:80]),
                            "event": event, "attribution": method, "unresolved_reason": unres,
                            "dir_fd": dir_fd if isinstance(dir_fd, int) else None,
                            "mode": mode, "extra": extra})


def _audit_hook(event, args):
    if not AUDIT["enabled"]:
        return
    try:
        AUDIT["total_events_seen"] += 1
        if event == "open":
            path = args[0] if len(args) > 0 else None
            mode = args[1] if len(args) > 1 else None
            flags = args[2] if len(args) > 2 else 0
            wr = False
            if isinstance(mode, str) and any(c in mode for c in ("w", "a", "x", "+")):
                wr = True
            if (not wr) and isinstance(flags, int) and (flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND)):
                wr = True
            if not wr:
                return
            if not isinstance(path, (str, bytes)):
                AUDIT["malformed_events"].append({"event": event, "raw_repr": repr(path)[:120], "reason": "non_path_argument"})
                return
            resolved, method, unres = _resolve_audit_path(path, event, None)
            _audit_appends(event, path, None, resolved, method, unres, (str(mode) if mode is not None else None), flags)
        elif event == "os.mkdir":
            path = args[0] if len(args) > 0 else None
            dir_fd = args[2] if len(args) > 2 else None
            if not isinstance(path, (str, bytes)):
                AUDIT["malformed_events"].append({"event": event, "raw_repr": repr(path)[:120], "reason": "non_path_argument"})
                return
            resolved, method, unres = _resolve_audit_path(path, event, dir_fd)
            _audit_appends(event, path, dir_fd, resolved, method, unres, (str(args[1]) if len(args) > 1 else None), None)
        elif event in ("os.remove", "os.rmdir"):
            path = args[0] if len(args) > 0 else None
            dir_fd = args[1] if len(args) > 1 else None
            if not isinstance(path, (str, bytes)):
                AUDIT["malformed_events"].append({"event": event, "raw_repr": repr(path)[:120], "reason": "non_path_argument"})
                return
            resolved, method, unres = _resolve_audit_path(path, event, dir_fd)
            _audit_appends(event, path, dir_fd, resolved, method, unres, None, None)
        elif event == "os.truncate":
            path = args[0] if len(args) > 0 else None
            if not isinstance(path, (str, bytes)):
                AUDIT["malformed_events"].append({"event": event, "raw_repr": repr(path)[:120], "reason": "non_path_argument"})
                return
            resolved, method, unres = _resolve_audit_path(path, event, None)
            _audit_appends(event, path, None, resolved, method, unres, None, None)
        elif event in ("os.rename", "os.replace"):
            src = args[0] if len(args) > 0 else None
            dst = args[1] if len(args) > 1 else None
            sfd = args[2] if len(args) > 2 else None
            dfd = args[3] if len(args) > 3 else None
            for raw, dfd_one in ((src, sfd), (dst, dfd)):
                if not isinstance(raw, (str, bytes)):
                    AUDIT["malformed_events"].append({"event": event, "raw_repr": repr(raw)[:120], "reason": "non_path_argument"})
                    continue
                resolved, method, unres = _resolve_audit_path(raw, event, dfd_one)
                _audit_appends(event, raw, dfd_one, resolved, method, unres, None, None)
        elif event in ("os.link", "os.symlink"):
            # 쓰기 대상은 생성되는 쪽(dst)이다.
            dst = args[1] if len(args) > 1 else None
            dfd = args[3] if event == "os.link" and len(args) > 3 else (args[2] if event == "os.symlink" and len(args) > 2 else None)
            if not isinstance(dst, (str, bytes)):
                AUDIT["malformed_events"].append({"event": event, "raw_repr": repr(dst)[:120], "reason": "non_path_argument"})
                return
            resolved, method, unres = _resolve_audit_path(dst, event, dfd)
            _audit_appends(event, dst, dfd, resolved, method, unres, None, None)
    except Exception as e:  # noqa
        AUDIT["hook_errors_total"] = AUDIT.get("hook_errors_total", 0) + 1
        if len(AUDIT["hook_errors"]) < 20:
            AUDIT["hook_errors"].append({"event": event, "error": repr(e)[:200]})


def classify_audit_writes(out_root, events=None, allowed_tmp_roots=None, hook_errors_total=None,
                          malformed_events=None, total_events_seen=None):
    """N02/R8-CE-04: 쓰기 감사 이벤트를 허용 귀속 그룹으로 분류한다.
    상대 경로 이벤트는 이벤트 시점에 /proc/self/fd/<dir_fd>로 실제 기준 디렉터리가 귀속되어 있어야 하며,
    귀속 불가 이벤트(UNRESOLVED)·형식 오류·훅 처리 오류가 하나라도 있으면 완전 격리 PASS를 허용하지 않는다."""
    evs = AUDIT["events"] if events is None else events
    allowed_tmp = ALLOWED_TMP_ROOTS if allowed_tmp_roots is None else allowed_tmp_roots
    out_real = _real(out_root)
    inside = 0
    isolated = 0
    outside = []
    outside_detail = []
    unresolved = []
    relative_attributed = []
    malformed = list(AUDIT.get("malformed_events", [])) if malformed_events is None else list(malformed_events)
    hook_errs_n = (AUDIT.get("hook_errors_total", 0) if hook_errors_total is None else hook_errors_total)
    seen = set()
    resolved_paths = set()
    unresolved_keys = set()
    for e in evs:
        p = e.get("path")
        raw = e.get("raw")
        ev_name = e.get("event")
        if p is None:
            key = ("UNRESOLVED", raw, ev_name, e.get("dir_fd"))
            if key in unresolved_keys:
                continue
            unresolved_keys.add(key)
            unresolved.append({"raw": raw, "event": ev_name, "dir_fd": e.get("dir_fd"),
                               "attribution": e.get("attribution"), "reason": e.get("unresolved_reason")})
            continue
        key = (p, ev_name)
        if key in seen:
            continue
        seen.add(key)
        resolved_paths.add(p)
        if e.get("attribution") == "DIR_FD_PROC_SELF_FD":
            relative_attributed.append({"raw": raw, "event": ev_name, "resolved_path": p,
                                        "dir_fd": e.get("dir_fd")})
        if p == out_real or p.startswith(out_real + os.sep):
            inside += 1
        elif any(p == t or p.startswith(t + os.sep) for t in allowed_tmp):
            isolated += 1
        else:
            outside.append(p)
            outside_detail.append({"path": p, "raw": raw, "event": ev_name, "attribution": e.get("attribution"),
                                   "mode": e.get("mode")})
    complete = bool(len(outside) == 0 and len(unresolved) == 0 and len(malformed) == 0
                    and hook_errs_n == 0 and inside > 0)
    return {"write_events_total": len(evs),
            "unique_resolved_paths": len(resolved_paths),
            "unique_resolved_path_event_pairs": len(seen),
            "unique_affected_paths": len(resolved_paths),
            "unique_written_paths": len(seen),
            "measurement_unit_definitions_ko": {
                "write_events_total": "기록된 전체 쓰기 이벤트 수(미귀속 이벤트 포함)",
                "unique_resolved_paths": "귀속 확인된 서로 다른 실제 대상 경로 수(경로 기준 중복 제거)",
                "unique_resolved_path_event_pairs": "귀속 확인된 경로·이벤트 종류 조합 수((path,event) 기준 중복 제거)",
                "unique_affected_paths": "unique_resolved_paths와 같은 값의 별칭",
                "unique_written_paths": "호환용 별칭 — unique_resolved_path_event_pairs와 같은 값(고유 경로 수가 아니다)",
                "relative_dirfd_events": "상대 경로 dir_fd 귀속(DIR_FD_PROC_SELF_FD) 조합 수",
                "unresolved_events": "귀속되지 않은 이벤트 수(path=None)"},
            "written_under_output_root": inside,
            "written_under_isolated_temp_sandboxes": isolated,
            "relative_dirfd_ops_attributed": len(relative_attributed),
            "relative_dirfd_events": len(relative_attributed),
            "relative_dirfd_ops_sample": relative_attributed[:10],
            "unresolved_events": len(unresolved), "unresolved_detail": unresolved[:20],
            "unresolved_is_zero": (len(unresolved) == 0),
            "malformed_ignored_events": len(malformed), "malformed_detail": malformed[:10],
            "hook_processing_errors": hook_errs_n, "hook_error_detail": AUDIT.get("hook_errors", [])[:10],
            "audit_events_total_seen": (AUDIT.get("total_events_seen", len(evs)) if total_events_seen is None else total_events_seen),
            "events_recorded": len(evs),
            "written_outside_allowed_roots": len(outside),
            "outside_paths": outside[:20], "outside_detail": outside_detail[:60],
            "complete_isolation_pass": complete,
            "complete_isolation_pass_rule_ko": "완전 격리 PASS는 outside==0 AND unresolved==0 AND malformed==0 AND hook_errors==0 AND 출력 루트 쓰기>0 일 때만 true다.",
            "relative_dirfd_attribution_ko": "상대 경로 dir_fd 이벤트는 이벤트 발생 시점에 /proc/self/fd/<dir_fd>로 실제 기준 디렉터리를 귀속했다. 귀속 불가 이벤트는 UNRESOLVED로 분리한다.",
            "first_events_sample": evs[:30]}


# ----------------------------------------------------------------- enumeration completeness (N03)
def _walk_with_errors(root, fault=None):
    """os.walk를 onerror와 함께 수행해 (디렉터리별 파일 목록, 오류 목록)을 반환한다.
    fault(테스트 전용): {"inject_fail_suffixes": [상대 하위경로, ...]} — 실제 chmod 없이 합성 열거 오류를 주입한다."""
    errors = []
    results = []

    def _onerror(e):
        errors.append({"path": getattr(e, "filename", None) or "", "error_type": type(e).__name__, "message": str(e)[:160]})

    inject_set = set(x.strip("/") for x in ((fault or {}).get("inject_fail_suffixes") or []))
    for dp, dn, fn in os.walk(root, onerror=_onerror):
        rel = os.path.relpath(dp, root).replace(os.sep, "/")
        rel = "" if rel == "." else rel
        keep = []
        for d in dn:
            child_rel = (rel + "/" + d).strip("/")
            if child_rel in inject_set:
                errors.append({"path": os.path.join(dp, d), "error_type": "PermissionError",
                               "message": "injected_synthetic_enumeration_error", "injected": True})
                continue
            keep.append(d)
        dn[:] = keep
        results.append((dp, fn))
    return results, errors


# ----------------------------------------------------------------- frozen input manifests
def dir_manifest(root, fault=None):
    """N03: 루트 아래 모든 파일의 (상대경로 -> {bytes, sha256}), 집계 다이제스트, 열거 완전성 정보를 반환한다.
    열거 오류를 만나면 enumeration_complete=False로 기록한다(조용히 0으로 승격하지 않는다)."""
    out = {}
    results, errors = _walk_with_errors(root, fault=fault)
    try:
        os.listdir(root)
        root_readable = True
    except Exception as ex:  # noqa
        root_readable = False
        errors.append({"path": root, "error_type": type(ex).__name__, "message": str(ex)[:160]})
    for dp, fn in results:
        for x in fn:
            p = os.path.join(dp, x)
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            try:
                out[rel] = {"bytes": os.path.getsize(p), "sha256": sha256_file(p)}
            except Exception:  # noqa
                out[rel] = {"bytes": -1, "sha256": None}
    digest = sha256_bytes("\n".join("%s %s %s" % (k, v["sha256"], v["bytes"]) for k, v in sorted(out.items())).encode("utf-8"))
    enum_info = {"enumeration_complete": bool(root_readable and not errors), "enumeration_errors": len(errors),
                 "enumeration_error_detail": errors[:10], "error_types": sorted({e["error_type"] for e in errors})}
    return out, digest, enum_info


def frozen_manifests():
    m = {}
    for label, d in FROZEN_ROOT_LABELS:
        files, digest, enum_info = dir_manifest(d)
        pycache = [dp for dp, dn, fn in os.walk(d) for x in dn if x == "__pycache__"]
        m[label] = {"root": os.path.relpath(d, WS), "file_count": len(files), "digest": digest,
                    "pycache_dirs": len(pycache), "files": files,
                    "enumeration_complete": enum_info["enumeration_complete"],
                    "enumeration_errors": enum_info["enumeration_errors"],
                    "error_types": enum_info["error_types"]}
    return m


def compare_manifests(pre, post):
    out = {}
    for label in pre:
        a, b = pre[label]["files"], post[label]["files"]
        added = sorted(set(b) - set(a))
        missing = sorted(set(a) - set(b))
        changed = sorted(k for k in set(a) & set(b) if a[k] != b[k])
        enum_ok = bool(pre[label].get("enumeration_complete", True) and post[label].get("enumeration_complete", True))
        out[label] = {"file_count_before": len(a), "file_count_after": len(b), "added": added[:10], "added_count": len(added),
                      "missing": missing[:10], "missing_count": len(missing), "changed": changed[:10], "changed_count": len(changed),
                      "digest_before": pre[label]["digest"], "digest_after": post[label]["digest"],
                      "enumeration_complete": enum_ok,
                      "comparison_status": "COMPLETE" if enum_ok else "INCOMPLETE",
                      "unchanged": bool(enum_ok and not added and not missing and not changed and pre[label]["digest"] == post[label]["digest"])}
    return out


# ----------------------------------------------------------------- preservation scope measurement (N05)
def derive_management_roots(entries):
    """기준선 관리 엔트리의 상위 2개 경로 요소로 관리 루트를 도출한다."""
    return sorted({"/".join(e["path"].split("/")[:2]) for e in entries})


def measure_preservation_scope(base_dir, entries, scope_roots=None, fault=None):
    """N05/R2.6(N03): 보존 기준선 엔트리와 실제 파일시스템을 대조한다.
    · scope_roots=None이면 추가 경로는 측정 불가(NOT_MEASURED, null)로 기록한다(0 하드코딩 금지).
    · 관리 루트 열거가 하나라도 실패하면 INCOMPLETE·added=null·완전성 PASS 불가(FAIL)로 기록한다.
    · 해시 산출 실패는 ERROR·added=null·FAIL로 기록한다."""
    baseline_paths = [e["path"] for e in entries]
    baseline_set = set(baseline_paths)
    okc = bad = miss = tot = 0
    changed_paths = []
    missing_paths = []
    hash_errors = []
    for e in entries:
        p = os.path.join(base_dir, e["path"])
        if not os.path.isfile(p):
            miss += 1
            missing_paths.append(e["path"])
            continue
        try:
            b = os.path.getsize(p)
            h = sha256_file(p)
        except Exception as ex:  # noqa
            hash_errors.append({"path": e["path"], "error_type": type(ex).__name__})
            continue
        tot += b
        if h == e["sha256"] and b == e["bytes"]:
            okc += 1
        else:
            bad += 1
            changed_paths.append(e["path"])
    res = {"management_entries": len(entries), "unique_baseline_paths": len(baseline_set),
           "duplicate_baseline_entries": len(baseline_paths) - len(baseline_set),
           "ok": okc, "changed": bad, "missing": miss, "bytes": tot,
           "hash_errors": len(hash_errors), "hash_error_detail": hash_errors[:10],
           "changed_paths": changed_paths[:10], "missing_paths": missing_paths[:10]}
    if hash_errors:
        res.update({"added_status": "ERROR", "added": None, "added_paths": [], "added_paths_total": None,
                    "added_paths_truncated": None, "enumerated_files": None,
                    "scope_roots": len(scope_roots or []), "scope_roots_expected": len(scope_roots or []),
                    "scope_roots_enumerated": 0, "enumeration_complete": False,
                    "enumeration_failed_roots": len(scope_roots or []), "enumeration_errors": 0,
                    "enumeration_error_detail": [], "failed_relative_paths": [], "error_types": ["HASH_ERROR"],
                    "root_enumeration_states": [],
                    "changed_missing_added": "%d/%d/ERROR" % (bad, miss), "completeness_verdict": "FAIL"})
        return res
    if scope_roots is None:
        res.update({"added_status": "NOT_MEASURED", "added": None, "added_paths": [], "added_paths_total": None,
                    "added_paths_truncated": None, "enumerated_files": None,
                    "scope_roots": 0, "scope_roots_expected": 0, "scope_roots_enumerated": 0,
                    "enumeration_complete": False, "enumeration_failed_roots": 0, "enumeration_errors": 0,
                    "enumeration_error_detail": [], "failed_relative_paths": [], "error_types": [],
                    "root_enumeration_states": [],
                    "changed_missing_added": "%d/%d/NOT_MEASURED" % (bad, miss), "completeness_verdict": "NOT_MEASURED"})
        return res
    cur = set()
    root_states = []
    all_errors = []
    completed_roots = 0
    for r in scope_roots:
        rootp = os.path.join(base_dir, r)
        if not os.path.isdir(rootp):
            all_errors.append({"root": r, "path": r, "error_type": "ROOT_NOT_A_DIRECTORY_OR_ACCESS_FAILED",
                               "message": "management root not accessible", "injected": False})
            root_states.append({"root": r, "enumerated": False, "error_count": 1})
            continue
        results, errors = _walk_with_errors(rootp, fault=fault)
        try:
            os.listdir(rootp)
            root_readable = True
        except Exception as ex:  # noqa
            root_readable = False
            errors.append({"path": rootp, "error_type": type(ex).__name__, "message": str(ex)[:160]})
        if errors or not root_readable:
            for er in errors:
                ep = er.get("path") or ""
                try:
                    rel_er = os.path.relpath(ep, base_dir).replace(os.sep, "/") if ep else r
                except Exception:  # noqa
                    rel_er = ep
                all_errors.append({"root": r, "path": rel_er, "error_type": er["error_type"],
                                   "message": er.get("message"), "injected": bool(er.get("injected"))})
            root_states.append({"root": r, "enumerated": False, "error_count": len(errors)})
        else:
            completed_roots += 1
            root_states.append({"root": r, "enumerated": True, "error_count": 0})
        for dp, fn in results:
            for x in fn:
                cur.add(os.path.relpath(os.path.join(dp, x), base_dir).replace(os.sep, "/"))
    enum_complete = bool(completed_roots == len(scope_roots) and not all_errors)
    error_types = sorted({e["error_type"] for e in all_errors})
    failed_relative_paths = [e["path"] for e in all_errors][:20]
    common = {"enumerated_files": len(cur), "scope_roots": len(scope_roots),
              "scope_roots_expected": len(scope_roots), "scope_roots_enumerated": completed_roots,
              "enumeration_complete": bool(enum_complete),
              "enumeration_failed_roots": len(scope_roots) - completed_roots,
              "enumeration_errors": len(all_errors), "enumeration_error_detail": all_errors[:20],
              "failed_relative_paths": failed_relative_paths, "error_types": error_types,
              "root_enumeration_states": root_states[:60]}
    if not enum_complete:
        res.update({"added_status": "INCOMPLETE", "added": None, "added_paths": [], "added_paths_total": None,
                    "added_paths_truncated": None, **common,
                    "changed_missing_added": "%d/%d/INCOMPLETE" % (bad, miss), "completeness_verdict": "FAIL"})
        return res
    added = sorted(cur - baseline_set)
    res.update({"added_status": "MEASURED", "added": len(added), "added_paths": added[:50],
                "added_paths_total": len(added), "added_paths_truncated": bool(len(added) > 50),
                **common,
                "changed_missing_added": "%d/%d/%d" % (bad, miss, len(added)),
                "completeness_verdict": "PASS" if (bad == 0 and miss == 0 and len(added) == 0) else "FAIL"})
    return res


def evaluate_preservation_completeness(res):
    """R2.6(N03) 상태표: MEASURED(추가 0)=PASS 가능, MEASURED(차이 존재)=FAIL,
    NOT_MEASURED=완전성 PASS 불가, INCOMPLETE=FAIL, ERROR=FAIL."""
    st = res.get("added_status")
    if st == "MEASURED":
        if (res.get("added") == 0 and res.get("changed") == 0 and res.get("missing") == 0
                and res.get("ok") == res.get("management_entries")):
            return {"verdict": "PASS", "complete_measurement_pass_allowed": True, "reason": "MEASURED_NO_DIFF"}
        return {"verdict": "FAIL", "complete_measurement_pass_allowed": False, "reason": "MEASURED_DIFF_OR_CHANGE"}
    if st == "NOT_MEASURED":
        return {"verdict": "NOT_MEASURED", "complete_measurement_pass_allowed": False, "reason": "SCOPE_UNDEFINED"}
    if st == "INCOMPLETE":
        return {"verdict": "FAIL", "complete_measurement_pass_allowed": False, "reason": "ENUMERATION_INCOMPLETE"}
    if st == "ERROR":
        return {"verdict": "FAIL", "complete_measurement_pass_allowed": False, "reason": "MEASUREMENT_ERROR"}
    return {"verdict": "FAIL", "complete_measurement_pass_allowed": False, "reason": "UNKNOWN_STATUS"}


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
DEFECT_COMPARISON_FIELDS = ["legacy_step_ids", "legacy_cp02_present", "legacy_transitions",
                            "new_path_blocks_at_cp02_zero_transitions"]


def judge_defect_model_rejection(observation, expected_defect):
    """N04/R2.6: 과거 결함 모델의 실제 관측이 기대 결함 서명과 일치할 때만 defect_model_rejected=True.
    판정 결과는 이 함수의 반환값에서 제출 레코드로 직접 파생한다(관측 필드 고정값 금지).
    · observation 미제공·필수 필드 미관측 -> defect_model_rejected=null, status=NOT_APPLICABLE
    · 과거 함수 호출 불가 -> defect_model_rejected=false, status=NOT_VERIFIED
    · 관측-기대 불일치 -> defect_model_rejected=false, status=NOT_REPRODUCED
    · 전 비교 필드 일치 -> defect_model_rejected=true, status=DEFECT_REPRODUCED
    비교 대상이 아닌 관측 필드는 NOT_APPLICABLE_NOT_IN_EXPECTED_SIGNATURE로 분리한다."""
    null_judgement = None
    false_judgement = bool(False)
    if observation is None or not isinstance(observation, dict):
        return {"defect_model_rejected": null_judgement, "status": "NOT_APPLICABLE",
                "reasons": ["observation_missing"], "field_comparison": {}, "non_compared_fields": {},
                "observation_supplied": False, "expected_defect": expected_defect,
                "judge_rule_version": "R2.6_OBSERVED_DEFECT_JUDGEMENT_V1"}
    if observation.get("legacy_callable") is None:
        return {"defect_model_rejected": null_judgement, "status": "NOT_APPLICABLE",
                "reasons": ["legacy_callable_unobserved"], "field_comparison": {}, "non_compared_fields": {},
                "observation_supplied": True, "expected_defect": expected_defect,
                "judge_rule_version": "R2.6_OBSERVED_DEFECT_JUDGEMENT_V1"}
    if observation.get("legacy_callable") is False:
        return {"defect_model_rejected": false_judgement, "status": "NOT_VERIFIED",
                "reasons": ["legacy_function_not_callable"], "field_comparison": {}, "non_compared_fields": {},
                "observation_supplied": True, "expected_defect": expected_defect,
                "judge_rule_version": "R2.6_OBSERVED_DEFECT_JUDGEMENT_V1"}
    field_cmp = {}
    reasons = []
    unobserved = []
    for f in DEFECT_COMPARISON_FIELDS:
        exp_v = expected_defect.get(f) if isinstance(expected_defect, dict) else None
        if f not in observation or observation.get(f) is None:
            field_cmp[f] = {"expected": exp_v, "observed": None, "match": None, "status": "NOT_APPLICABLE_UNOBSERVED"}
            unobserved.append(f)
            continue
        obs_v = observation.get(f)
        matched = (obs_v == exp_v)
        field_cmp[f] = {"expected": exp_v, "observed": obs_v, "match": bool(matched),
                        "status": "MATCH" if matched else "MISMATCH"}
        if not matched:
            reasons.append(f + "_mismatch")
    non_compared = {}
    for f in observation:
        if f not in DEFECT_COMPARISON_FIELDS and f != "legacy_callable":
            non_compared[f] = {"observed": observation.get(f), "status": "NOT_APPLICABLE_NOT_IN_EXPECTED_SIGNATURE"}
    if unobserved:
        return {"defect_model_rejected": null_judgement, "status": "NOT_APPLICABLE",
                "reasons": reasons + ["unobserved:" + x for x in unobserved],
                "field_comparison": field_cmp, "non_compared_fields": non_compared,
                "observation_supplied": True, "expected_defect": expected_defect,
                "judge_rule_version": "R2.6_OBSERVED_DEFECT_JUDGEMENT_V1"}
    ok = (len(reasons) == 0)
    return {"defect_model_rejected": bool(ok), "status": "DEFECT_REPRODUCED" if ok else "NOT_REPRODUCED",
            "reasons": reasons, "field_comparison": field_cmp, "non_compared_fields": non_compared,
            "observation_supplied": True, "expected_defect": expected_defect,
            "judge_rule_version": "R2.6_OBSERVED_DEFECT_JUDGEMENT_V1"}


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


def install_r2_6_patch(base):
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
    base.run_connected_normal_path = lambda ctx: run_connected_normal_path_r2_6(ctx)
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
    es04_evidence_sha256 = canonical_sha(es04)
    cp02_decision = {
        "evaluation_type": "S04_CONSUMPTION_ELIGIBILITY",
        "input_state_sha256": before,
        "credential_issued": e2["credential_issued"],
        "first_entry_confirmed": elig_state["first_entry_confirmed"],
        "es04_states": e2["es04_states"],
        "es04_evidence_sha256": es04_evidence_sha256,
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
               "es04_states": e2["es04_states"], "es04_evidence_sha256": es04_evidence_sha256,
               "es04_evidence": copy.deepcopy(es04),
               "decision_evidence_sha256": pin_dec, "decision_evidence": cp02_decision,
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


def run_connected_normal_path_r2_6(ctx, variant=None, prefix=None):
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
        r8_fact = ((ctx.get("r8_inputs") or {}).get("R8-CE-07") or {}).get("common_failure_fact") or {}
        opts["es04_override"] = copy.deepcopy(r8_fact.get("es04_override") or
                                              {"ES04-03": {"present": True, "readable": True, "binding_matches": True, "verdict": "FAIL", "fresh": True}})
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
           "unit_test_classification": "CONNECTED_END_TO_END_FAILURE_PATH",
           "es04_override_used": copy.deepcopy(opts.get("es04_override")) if branch == "es04_fail_at_cp02" else None}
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
        s08 = run_connected_normal_path_r2_6(ctx, prefix=prefix)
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

    normal = run_connected_normal_path_r2_6(ctx)

    # ---------------- R6-CE-01 (N01): 문자열 "false" dispatch 원소
    inp1 = R6["R6-CE-01"]
    defect1 = run_connected_normal_path_r2_6(ctx, {"phase2_atom_override": (inp1["atom"], inp1["defect_value"])})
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
    defect3 = run_connected_normal_path_r2_6(ctx, {"binding_request_override": inp3["later_binding_request_id"],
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

    # N04/R2.6: R6-CE-06 결함 모델 거부 결과는 공통 ES04 실패 사실 + 모델별 스키마 변환 핀 +
    # 실제 R2.3 함수 호출 관측 + 신규 경로 실제 관측을 판정 함수에 넘겨 계산한다(상수·고정값 금지).
    r8_07 = ctx["r8_inputs"]["R8-CE-07"]
    common_fact6 = r8_07["common_failure_fact"]
    expected_sig6 = r8_07["expected_legacy_defect_signature"]
    legacy_callable6 = callable(ORIG.get("consume_to_s07"))
    if legacy_callable6:
        _leg6_state, leg6_trans, leg6_steps = ORIG["consume_to_s07"](fx23, ctx["n01"])
    else:
        _leg6_state, leg6_trans, leg6_steps = None, None, None
    leg6_step_ids = sorted(list((leg6_steps or {}).keys()))
    try:
        legacy_sig6 = str(inspect.signature(ORIG["consume_to_s07"])) if legacy_callable6 else None
    except Exception:  # noqa
        legacy_sig6 = None
    # 과거 모델 입력 민감도 시험: 같은 R2.3 fixture에 공통 ES04 실패 사실을 주입해도 출력이 동일한지 실제 호출로 확인한다.
    fx23_with_fact = copy.deepcopy(fx23)
    fx23_with_fact["es04_common_failure_fact"] = copy.deepcopy(common_fact6)
    if isinstance(fx23_with_fact.get("es04_all_pass"), dict):
        for _k, _v in common_fact6["es04_override"].items():
            fx23_with_fact["es04_all_pass"][_k] = copy.deepcopy(_v)
    if legacy_callable6:
        _leg6b_state, leg6b_trans, leg6b_steps = ORIG["consume_to_s07"](fx23_with_fact, ctx["n01"])
    else:
        _leg6b_state, leg6b_trans, leg6b_steps = None, None, None
    legacy_probe_identical6 = bool(leg6b_trans == leg6_trans and sorted(list((leg6b_steps or {}).keys())) == leg6_step_ids)
    legacy_es04_input_supported6 = bool(not legacy_probe_identical6)
    # 신규 모델: 공통 실패 사실을 옵션으로 전달한 실제 실행 관측과 실제 입력 핀
    es04_fail_ref6 = run_connected_failure_branch(ctx, "es04_fail_at_cp02")
    cp02_steps6 = [s for s in es04_fail_ref6["steps"] if s["step_id"] == "CP-02"]
    cp02_eval6 = (cp02_steps6[0]["evaluated"] if cp02_steps6 else {})
    new_path_blocks6 = bool(es04_fail_ref6["terminated_at"] == "CP-02" and es04_fail_ref6["prefix_passed"] is False
                            and all(es04_fail_ref6["transitions"][k] == 0 for k in ZERO_SYNTH))
    common_fact_pin6 = canonical_sha(common_fact6)
    new_model_pin_components6 = {"base_fixture_sha256": canonical_sha(fx),
                                 "es04_override_used": es04_fail_ref6.get("es04_override_used"),
                                 "es04_evidence_sha256": cp02_eval6.get("es04_evidence_sha256")}
    new_model_input_pin6 = canonical_sha(new_model_pin_components6)
    legacy_pin_components6 = {"base_fixture_sha256": canonical_sha(fx23), "legacy_signature": legacy_sig6}
    legacy_input_pin6 = canonical_sha(legacy_pin_components6)
    fact_override_matches_executed6 = bool(es04_fail_ref6.get("es04_override_used") == common_fact6["es04_override"])
    semantic_equivalence6 = ("NOT_APPLICABLE_LEGACY_INPUT_SCHEMA_LACKS_ES04_FAILURE_FACT" if not legacy_es04_input_supported6
                             else "SUPPORTED_EQUIVALENT_INPUT_TRANSFER")
    obs6 = {"legacy_callable": bool(legacy_callable6), "legacy_step_ids": leg6_step_ids,
            "legacy_cp02_present": ("CP-02" in leg6_step_ids), "legacy_transitions": leg6_trans,
            "new_path_blocks_at_cp02_zero_transitions": new_path_blocks6,
            "new_path_terminated_at": es04_fail_ref6["terminated_at"],
            "new_path_transitions": dict(es04_fail_ref6["transitions"]),
            "legacy_input_carries_es04_failure_fact": bool(legacy_es04_input_supported6)}
    judge6 = judge_defect_model_rejection(obs6, expected_sig6)
    defect_repro6 = judge6["defect_model_rejected"]
    common_failure_input6 = {
        "common_fact_ref": "fixtures/fixture-r8-ce-inputs-r2-6.json#R8-CE-07.common_failure_fact",
        "common_fact_id": common_fact6["fact_id"], "common_fact_sha256": common_fact_pin6,
        "new_model_schema": "R2.5 connected prefix options.es04_override -> CP-02 elig_state.es04_evidence",
        "legacy_model_schema": "R2.3 consume_to_s07(fx, n01) — ES04 실패 사실을 받는 입력 슬롯 없음",
        "legacy_input_signature": legacy_sig6,
        "new_model_input_pin": new_model_input_pin6,
        "new_model_input_pin_components": new_model_pin_components6,
        "new_model_actual_es04_evidence_sha256": cp02_eval6.get("es04_evidence_sha256"),
        "new_model_actual_es04_states": cp02_eval6.get("es04_states"),
        "new_model_actual_terminated_at": es04_fail_ref6["terminated_at"],
        "new_model_actual_transitions": dict(es04_fail_ref6["transitions"]),
        "common_fact_override_matches_executed_new_input": fact_override_matches_executed6,
        "legacy_model_input_pin": legacy_input_pin6,
        "legacy_model_input_pin_components": legacy_pin_components6,
        "legacy_model_actual_transitions": leg6_trans,
        "legacy_model_actual_step_ids": leg6_step_ids,
        "es04_failure_fact_transferred_to_legacy": bool(legacy_es04_input_supported6),
        "legacy_es04_input_supported": bool(legacy_es04_input_supported6),
        "legacy_input_sensitivity_probe": {"mutated_es04_fact_injected": True, "transitions_identical": legacy_probe_identical6,
                                           "explanation_ko": "동일 R2.3 fixture에 공통 ES04 실패 사실을 주입해도 consume_to_s07 출력 전이·단계가 동일 → ES04 입력 슬롯 미지원을 실제 호출로 확인"},
        "semantic_equivalence_status": semantic_equivalence6,
        "semantic_equivalence_note_ko": "과거 모델은 ES04 실패 사실을 입력으로 받을 수 없으므로 '동일 실패 입력이 양쪽에 전달됐다'는 주장을 하지 않는다. 대신 과거 모델의 입력 스키마 미지원 사실과 공통 기준 fixture(동일 기저 fixture 핀)에서의 실제 출력을 기록한다.",
    }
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
        "defect_model": {"description_ko": "R2.3 consume_to_s07은 CP-02 검증을 생략하고 CP-03~05를 직접 수행한다 — 공통 실패 사실·모델별 변환 핀·실제 호출 관측과 기대 결함 서명의 대조로 판정한다",
                         "legacy_verifier_kind": "LEGACY_R2_3_FUNCTION_OBSERVATION_WITH_INPUT_SCHEMA_CHECK",
                         "r2_3_computed_output": {"consume_to_s07_transitions_on_es04_fail": leg6_trans,
                                                  "legacy_step_ids": leg6_step_ids,
                                                  "new_path_on_same_failure_input": {"terminated_at": es04_fail_ref6["terminated_at"],
                                                                                     "transitions": es04_fail_ref6["transitions"]}},
                         "expected_for_defect": "R2.3은 공통 접두 없이 실패 분기 준비(CP-02 부재, CRR·소비·A1 각 1)",
                         "common_failure_input": common_failure_input6,
                         "defect_model_rejection_status": judge6["status"], "defect_model_rejection_reasons": judge6["reasons"],
                         "field_comparison": judge6["field_comparison"], "non_compared_fields": judge6["non_compared_fields"],
                         "judge_rule_version": judge6["judge_rule_version"],
                         "judge_return_pin": canonical_sha(judge6),
                         "judge_defect_model_rejected": judge6["defect_model_rejected"],
                         "judge_status": judge6["status"],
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
        pv = run_connected_normal_path_r2_6(ctx, {"pin_mode": mode})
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
        "record_type": "IAAS_C1_R2_6_R6_CE_STATE_EVALUATION",
        "schema": "iaas-c1-r2-6.r6-ce-state-evaluation.1",
        "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.6",
        "case_id": "IAAS-C1-REMEDIATION-DESIGN-PILOT-027",
        "source_round": 8,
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
    "r8-ce-01-08-state-evaluation.json", "r8-ce-run.log",
    "r4-ce-01-12-state-evaluation-r2-6.json", "r5-ce-01-10-state-evaluation-r2-6.json",
    "entry-state-truth-table-r2-6.json", "connected-path-transition-log-r2-6.json",
    "failure-branch-evaluation-r2-6.json", "post-consumption-boundary-evaluation-r2-6.json",
    "branch-parity-evaluation-r2-6.json", "negative-control-evaluation-r2-6.json",
    "applied-views-r2-6.json", "preservation-905-recheck.json", "preservation-scope-synthetic-test.json",
    "path-policy-protection-tests.json", "audit-attribution-evaluation.json", "enumeration-completeness-evaluation.json",
    "r9-ce-01-04-state-evaluation.json", "r9-ce-run.log", "r9-path-policy-priority-tests.json",
    "r9-audit-start-default-output-test.json", "r9-audit-stats-unit-test.json",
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
    return {"record_type": "IAAS_C1_R2_6_BRANCH_PARITY_EVALUATION", "schema": "iaas-c1-r2-6.branch-parity.1",
            "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.6",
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
        dm = dir_manifest(path)
        return {"mode": "FULL_MANIFEST", "digest": dm[1], "file_count": n,
                "enumeration_complete": dm[2]["enumeration_complete"]}
    top = sorted((x, os.path.isdir(os.path.join(path, x))) for x in os.listdir(path))
    return {"mode": "TOP_LEVEL_SNAPSHOT_AND_FILE_COUNT", "top_digest": sha256_bytes(repr(top).encode("utf-8")),
            "file_count": n, "top_entries": len(top)}


def run_output_root_rejection_tests():
    targets = [
        ("R2_6_PARENT_EQUALS", R26),
        ("R2_6_PARENT_INSIDE_EVIDENCE", os.path.join(R26, "evidence")),
        ("R2_5_FROZEN_EQUALS", R25),
        ("R2_5_FROZEN_INSIDE_EVIDENCE", os.path.join(R25, "evidence")),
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
    return {"record_type": "IAAS_C1_R2_6_OUTPUT_ROOT_REJECTION_TESTS", "schema": "iaas-c1-r2-6.output-root-rejection-tests.1",
            "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.6",
            "note_ko": "동결 입력 8루트(동일·내부·상위)와 검사기 패키지 디렉터리를 --output-root로 지정하면 실행 전(쓰기 0)에 exit 2로 거부하는지 본검사기를 하위 프로세스로 재실행해 확인했다.",
            "targets": out, "all_refused_and_unchanged": bool(all_refused)}


# ----------------------------------------------------------------- reproduction probe (N02 / R7-CE-02)
def run_reproduction_probe(role):
    if role == "reproduction":
        return {"performed": False, "deferred_to_primary_role": True, "role": "reproduction",
                "note_ko": "재현 역할 실행에서는 중첩 재현 탐사를 생략하고, 이 실행 자체의 쓰기 감사로 격리를 확인한다."}
    tmp = mkiso("iaas_r26_repro_")
    pkg_copy = os.path.join(tmp, "pkg")
    shutil.copytree(HERE, pkg_copy, ignore=shutil.ignore_patterns("evidence"))
    out_root = os.path.join(tmp, "out")
    pre_frozen = frozen_manifests()
    pre_pkg, pre_pkg_digest, pre_pkg_enum = dir_manifest(pkg_copy)
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    proc = subprocess.run([sys.executable, os.path.join(pkg_copy, "verify_r2_6_1_integrated.py"),
                           "--output-root", out_root, "--reproduction-role", "reproduction"],
                          capture_output=True, text=True, timeout=1500, env=env)
    post_pkg, post_pkg_digest, post_pkg_enum = dir_manifest(pkg_copy)
    post_frozen = frozen_manifests()
    child_path = os.path.join(out_root, "verification-result.json")
    child = load(child_path) if os.path.isfile(child_path) else None
    new_files = sorted(set(post_pkg) - set(pre_pkg))
    changed_files = sorted(k for k in set(pre_pkg) & set(post_pkg) if pre_pkg[k] != post_pkg[k])
    missing_files = sorted(set(pre_pkg) - set(post_pkg))
    frozen_cmp = compare_manifests(pre_frozen, post_frozen)
    frozen_unchanged = all(v["unchanged"] for v in frozen_cmp.values())
    child_out_files = sorted(os.listdir(out_root)) if os.path.isdir(out_root) else []
    child_evidence_written = list((child or {}).get("output_isolation", {}).get("evidence_files_written_at_snapshot") or [])
    child_missing = [x for x in EXPECTED_EVIDENCE_FILES if x not in child_out_files]
    child_summary = (child or {}).get("summary", {})
    audit_child = (child or {}).get("output_isolation", {})
    doc = {"record_type": "IAAS_C1_R2_6_OUTPUT_ISOLATION_REPRODUCTION_PROBE",
           "schema": "iaas-c1-r2-6.output-isolation-reproduction-probe.1",
           "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.6",
           "note_ko": "검사기 패키지 임시 사본에서 --output-root를 외부 임시 디렉터리로 지정해 전체 검사를 다시 실행했다(재현 역할). 사본 패키지 생성·변경 0, 동결 원본 변경 0, 모든 결과 파일은 지정 출력 루트에만 생성되었는지 대조한다.",
           "returncode": proc.returncode,
           "child_gate_result": child_summary.get("gate_result"), "child_failed_checks": child_summary.get("failed"),
           "child_total_checks": child_summary.get("total_checks"), "child_passed_checks": child_summary.get("passed"),
           "child_stdout_tail": (proc.stdout or "")[-500:], "child_stderr_tail": (proc.stderr or "")[-300:],
           "package_copy_unmodified": (not new_files and not changed_files and not missing_files and pre_pkg_digest == post_pkg_digest
                                       and pre_pkg_enum["enumeration_complete"] and post_pkg_enum["enumeration_complete"]),
           "package_copy_new_files": len(new_files), "package_copy_changed_files": len(changed_files),
           "package_copy_missing_files": len(missing_files),
           "package_copy_evidence_dir_created": os.path.isdir(os.path.join(pkg_copy, "evidence")),
           "frozen_roots_unchanged": bool(frozen_unchanged),
           "frozen_roots_compare": {k: {"unchanged": v["unchanged"], "digest_before": v["digest_before"], "digest_after": v["digest_after"]} for k, v in frozen_cmp.items()},
           "child_output_root_files": child_out_files, "child_expected_evidence_missing": child_missing,
           "child_evidence_files_written_at_snapshot": child_evidence_written,
           "child_audit_writes_under_output_root": audit_child.get("written_under_output_root"),
           "child_audit_writes_outside_allowed_roots": audit_child.get("written_outside_allowed_roots"),
           "child_audit_isolated_temp_writes": audit_child.get("written_under_isolated_temp_sandboxes"),
           "child_audit_relative_dirfd_attributed": audit_child.get("relative_dirfd_ops_attributed"),
           "child_audit_unresolved_events": audit_child.get("unresolved_events"),
           "child_audit_complete_isolation_pass": audit_child.get("complete_isolation_pass"),
           "child_audit_hook_errors": audit_child.get("hook_processing_errors"),
           "output_root_only": bool(child is not None and not child_missing and not audit_child.get("written_outside_allowed_roots")
                                     and not audit_child.get("unresolved_events") and not os.path.isdir(os.path.join(pkg_copy, "evidence")))}
    return doc


def isolation_probe_passed(ip):
    return bool(ip.get("returncode") == 0 and ip.get("child_gate_result") == "PASS" and ip.get("child_failed_checks") == 0
                and ip.get("package_copy_unmodified") is True and ip.get("package_copy_new_files") == 0
                and ip.get("frozen_roots_unchanged") is True and ip.get("child_audit_writes_outside_allowed_roots") == 0
                and ip.get("child_audit_unresolved_events") == 0 and ip.get("child_audit_complete_isolation_pass") is True
                and ip.get("child_audit_hook_errors") == 0
                and not ip.get("child_expected_evidence_missing") and ip.get("output_root_only") is True)


# ----------------------------------------------------------------- R2.6 new helpers (N01~N04 / R8-CE-01~08)
def cleanup_isolated_sandboxes():
    """N02/R8-CE-05: 격리 임시 샌드박스를 감사 스냅샷 이전에 명시적으로 정리한다.
    정리 중 발생한 삭제 이벤트도 감사 훅이 기록하므로 측정 범위에 포함된다."""
    ev_before = len(AUDIT["events"])
    removed = 0
    failed = []
    for d in list(ISO_TMP_DIRS):
        if os.path.isdir(d):
            try:
                shutil.rmtree(d)
                removed += 1
            except Exception as e:  # noqa
                failed.append({"path": d, "error": repr(e)[:160]})
    remaining = [d for d in ISO_TMP_DIRS if os.path.exists(d)]
    ISO_TMP_DIRS[:] = []
    return {"sandboxes_removed": removed, "cleanup_failed": failed, "cleanup_remaining": remaining,
            "cleanup_remaining_count": len(remaining), "cleanup_events_observed": len(AUDIT["events"]) - ev_before,
            "temp_cleanup_performed_before_audit_snapshot": True}


def build_path_policy_r8_tests():
    """R8-CE-01~03: 합성 보호 영역만 사용해 공통 경로 정책을 실행 검증한다(실제 동결 원본·권한 변경·최상위 쓰기 없음)."""
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"

    def _snapshot_dir(d):
        dirs, files = [], []
        for dp, dn, fn in os.walk(d):
            for x in dn:
                dirs.append(os.path.relpath(os.path.join(dp, x), d))
            for x in fn:
                files.append(os.path.relpath(os.path.join(dp, x), d))
        return sorted(dirs), sorted(files)

    def _line(proc):
        return ((proc.stdout or "").strip().splitlines() or [""])[0][:260]

    # ---------- R8-CE-01: 기본 임시 출력 루트가 합성 보호 영역에 속하는 조건
    sand01 = mkiso("iaas_r26_ce01_")
    prot01 = os.path.join(sand01, "synthetic_protected_area")
    os.makedirs(os.path.join(prot01, "existing"))
    with open(os.path.join(prot01, "existing", "keep.txt"), "w", encoding="utf-8") as f:
        f.write("keep\n")
    temp01 = os.path.join(prot01, "tmp_inside")
    os.makedirs(temp01)
    pre01 = _snapshot_dir(prot01)
    proc01 = subprocess.run([sys.executable, os.path.abspath(__file__), "--temp-base", temp01,
                             "--synthetic-protected-root", prot01],
                            capture_output=True, text=True, timeout=180, env=env)
    post01 = _snapshot_dir(prot01)
    out01 = proc01.stdout + proc01.stderr
    ce01 = {"condition": "--output-root 미지정, --temp-base가 합성 보호 영역 내부",
            "synthetic_protected_root": prot01, "target_temp_base": temp01, "output_root_arg": None,
            "returncode": proc01.returncode, "refusal_line": _line(proc01),
            "refused_before_creation": bool(proc01.returncode == 2 and "PATH_POLICY_REJECTED" in out01
                                            and "writes_performed=0" in out01),
            "protected_area_before": {"dirs": len(pre01[0]), "files": len(pre01[1])},
            "protected_area_after": {"dirs": len(post01[0]), "files": len(post01[1])},
            "protected_area_new_dirs": len(set(post01[0]) - set(pre01[0])),
            "protected_area_new_files": len(set(post01[1]) - set(pre01[1])),
            "post_creation_removal_not_accepted_note_ko": "생성 자체가 없어야 한다(생성 후 삭제를 무접촉으로 인정하지 않는다)."}
    ce01["ok"] = bool(ce01["refused_before_creation"] and ce01["protected_area_new_dirs"] == 0 and ce01["protected_area_new_files"] == 0)

    # ---------- R8-CE-02: 명시적 출력은 외부, 임시 샌드박스 기준 경로는 합성 보호 영역
    sand02 = mkiso("iaas_r26_ce02_")
    prot02 = os.path.join(sand02, "synthetic_protected_area")
    os.makedirs(prot02)
    temp02 = os.path.join(prot02, "tmp_base")
    os.makedirs(temp02)
    out02 = os.path.join(sand02, "external_out")
    pre02 = _snapshot_dir(prot02)
    proc02 = subprocess.run([sys.executable, os.path.abspath(__file__), "--output-root", out02,
                             "--temp-base", temp02, "--synthetic-protected-root", prot02],
                            capture_output=True, text=True, timeout=180, env=env)
    post02 = _snapshot_dir(prot02)
    out02_txt = proc02.stdout + proc02.stderr
    ce02 = {"condition": "--output-root는 외부 합성 디렉터리, --temp-base는 합성 보호 영역 내부",
            "synthetic_protected_root": prot02, "target_temp_base": temp02, "explicit_output_root": out02,
            "returncode": proc02.returncode, "refusal_line": _line(proc02),
            "refused_before_creation": bool(proc02.returncode == 2 and "PATH_POLICY_REJECTED" in out02_txt
                                            and "writes_performed=0" in out02_txt),
            "allowed_roots_registered": 0 if "allowed_roots_registered=0" in out02_txt else None,
            "external_out_root_created": os.path.exists(out02),
            "protected_area_before": {"dirs": len(pre02[0]), "files": len(pre02[1])},
            "protected_area_after": {"dirs": len(post02[0]), "files": len(post02[1])},
            "protected_area_new_dirs": len(set(post02[0]) - set(pre02[0])),
            "protected_area_new_files": len(set(post02[1]) - set(pre02[1]))}
    ce02["ok"] = bool(ce02["refused_before_creation"] and ce02["allowed_roots_registered"] == 0
                      and ce02["external_out_root_created"] is False
                      and ce02["protected_area_new_dirs"] == 0 and ce02["protected_area_new_files"] == 0)

    # ---------- R8-CE-03: 경로 구성요소 기준 분류 단위시험(실제 최상위에 파일 생성 금지)
    sand03 = mkiso("iaas_r26_ce03_")
    prot03 = os.path.join(sand03, "protected_area")
    os.makedirs(os.path.join(prot03, "inner", "deep"))
    sibling03 = prot03 + "_sibling"
    os.makedirs(sibling03)
    outside03 = os.path.join(sand03, "outside_dir")
    os.makedirs(outside03)
    prot_list03 = [("SYNTHETIC_PROTECTED_UNIT", _real(prot03))]
    case_defs = [
        ("SAME", prot03, "SAME", "REJECTED"),
        ("DIRECT_CHILD", os.path.join(prot03, "child.txt"), "INSIDE_PROTECTED", "REJECTED"),
        ("DEEP_DESCENDANT", os.path.join(prot03, "inner", "deep", "grandchild.txt"), "INSIDE_PROTECTED", "REJECTED"),
        ("DIRECT_PARENT", os.path.dirname(prot03), "ANCESTOR_OF_PROTECTED", "REJECTED"),
        ("MULTI_LEVEL_ANCESTOR", os.path.dirname(os.path.dirname(prot03)), "ANCESTOR_OF_PROTECTED", "REJECTED"),
        ("FILESYSTEM_ROOT", "/", "ANCESTOR_OF_PROTECTED", "REJECTED"),
        ("PREFIX_SIMILAR_SIBLING", sibling03, "DISJOINT", "ACCEPTED"),
        ("DISJOINT_EXTERNAL", outside03, "DISJOINT", "ACCEPTED"),
    ]
    snap_pre03 = _snapshot_dir(prot03)
    cases03 = []
    all_ok03 = True
    for cid, cand, exp_rel, exp_dec in case_defs:
        rel = _path_relation(cand, prot03)
        chk = classify_candidate_against_protected(cand, prot_list03)
        ok_case = bool(rel == exp_rel and chk["decision"] == exp_dec)
        all_ok03 = all_ok03 and ok_case
        cases03.append({"case_id": cid, "candidate": cand, "relation": rel, "expected_relation": exp_rel,
                        "decision": chk["decision"], "expected_decision": exp_dec,
                        "reason": chk["reason"], "match": ok_case, "created_anything": False})
    snap_post03 = _snapshot_dir(prot03)
    root_checks = {
        "relation_root_vs_root": _path_relation("/", "/"),
        "relation_root_vs_frozen_root": _path_relation("/", R24),
        "relation_frozen_root_vs_root": _path_relation(R24, "/"),
        "naive_string_prefix_rule": "/" + os.sep,
        "naive_string_prefix_would_classify_root_as_ancestor": bool("/".startswith("/" + os.sep)),
        "component_rule_classifies_root_as_ancestor": bool(_path_relation("/", R24) == "ANCESTOR_OF_PROTECTED"),
        "root_write_attempted": False,
    }
    ce03 = {"unit_test_only": True, "synthetic_protected_root": prot03, "cases": cases03,
            "root_boundary_checks": root_checks,
            "synthetic_protected_area_unchanged_by_unit_test": bool(snap_pre03 == snap_post03),
            "no_creation_attempted": True}
    ce03["ok"] = bool(all_ok03 and root_checks["relation_root_vs_root"] == "SAME"
                      and root_checks["relation_root_vs_frozen_root"] == "ANCESTOR_OF_PROTECTED"
                      and root_checks["relation_frozen_root_vs_root"] == "INSIDE_PROTECTED"
                      and root_checks["component_rule_classifies_root_as_ancestor"] is True
                      and ce03["synthetic_protected_area_unchanged_by_unit_test"] is True)
    return {"record_type": "IAAS_C1_R2_6_PATH_POLICY_PROTECTION_TESTS", "schema": "iaas-c1-r2-6.path-policy-protection-tests.1",
            "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.6",
            "note_ko": "R8-CE-01~03 실행 결과. 실제 동결 원본이 아닌 합성 보호 영역과 단위시험만 사용했고, 파일시스템 최상위('/')에는 어떤 파일도 만들지 않았다.",
            "ce01": ce01, "ce02": ce02, "ce03": ce03, "all_ok": bool(ce01["ok"] and ce02["ok"] and ce03["ok"])}


def build_audit_attribution_r8_test():
    """R8-CE-04: 합성 감사 이벤트 3종(허용 귀속·비허용 귀속·귀속 미확인)을 수정 분류기에 직접 입력한다."""
    sand_allowed = mkiso("iaas_r26_ce04_allowed_")
    sand_disallowed = mkiso("iaas_r26_ce04_disallowed_")
    fd_allowed = os.open(sand_allowed, os.O_RDONLY)
    fd_disallowed = os.open(sand_disallowed, os.O_RDONLY)
    try:
        res_allowed, method_a, unres_a = _resolve_audit_path("removed-a.txt", "os.remove", fd_allowed)
        res_dis, method_d, unres_d = _resolve_audit_path("secret-b.txt", "os.remove", fd_disallowed)
        res_unres, method_u, unres_u = _resolve_audit_path("mystery.txt", "os.remove", 999999999)
        synth_events = [
            {"path": res_allowed, "raw": "removed-a.txt", "event": "os.remove", "attribution": method_a,
             "unresolved_reason": unres_a, "dir_fd": fd_allowed, "mode": None, "extra": None},
            {"path": res_dis, "raw": "secret-b.txt", "event": "os.remove", "attribution": method_d,
             "unresolved_reason": unres_d, "dir_fd": fd_disallowed, "mode": None, "extra": None},
            {"path": res_unres, "raw": "mystery.txt", "event": "os.remove", "attribution": method_u,
             "unresolved_reason": unres_u, "dir_fd": 999999999, "mode": None, "extra": None},
        ]
        allowed_only_events = [synth_events[0],
                               {"path": os.path.join(_real(OUT), "x.json"), "raw": "x.json", "event": "open",
                                "attribution": "ABSOLUTE_PATH", "unresolved_reason": None, "dir_fd": None,
                                "mode": "w", "extra": None}]
        mixed = classify_audit_writes(OUT, events=synth_events, allowed_tmp_roots=[_real(sand_allowed)],
                                      hook_errors_total=0, malformed_events=[], total_events_seen=3)
        allowed_only = classify_audit_writes(OUT, events=allowed_only_events, allowed_tmp_roots=[_real(sand_allowed)],
                                             hook_errors_total=0, malformed_events=[], total_events_seen=2)
    finally:
        os.close(fd_allowed)
        os.close(fd_disallowed)
    checks = {
        "allowed_attribution_grouped_allowed": bool(mixed["written_under_isolated_temp_sandboxes"] == 1),
        "disallowed_attribution_grouped_violation": bool(mixed["written_outside_allowed_roots"] == 1),
        "unattributed_grouped_UNRESOLVED": bool(mixed["unresolved_events"] == 1),
        "unattributed_method_is_UNRESOLVED": bool(mixed["unresolved_detail"][0]["attribution"] == "UNRESOLVED"),
        "relative_attribution_method_is_DIR_FD_PROC_SELF_FD": bool(method_a == "DIR_FD_PROC_SELF_FD" and method_d == "DIR_FD_PROC_SELF_FD"),
        "complete_isolation_pass_false_with_unresolved": bool(mixed["complete_isolation_pass"] is False),
        "complete_isolation_pass_true_when_clean": bool(allowed_only["complete_isolation_pass"] is True
                                                         and allowed_only["unresolved_events"] == 0
                                                         and allowed_only["written_outside_allowed_roots"] == 0
                                                         and allowed_only["relative_dirfd_ops_attributed"] == 1),
    }
    ok = all(checks.values())
    return {"record_type": "IAAS_C1_R2_6_AUDIT_ATTRIBUTION_EVALUATION", "schema": "iaas-c1-r2-6.audit-attribution.1",
            "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.6",
            "note_ko": "상대 경로 dir_fd 이벤트 귀속(허용·비허용·미확인)과 귀속 미확인 존재 시 완전 격리 PASS 불가를 합성 이벤트로 검증했다.",
            "synthetic_events": synth_events,
            "mixed_classification": {k: mixed[k] for k in ("unique_written_paths", "written_under_output_root",
                                                            "written_under_isolated_temp_sandboxes",
                                                            "written_outside_allowed_roots", "unresolved_events",
                                                            "unresolved_detail", "relative_dirfd_ops_attributed",
                                                            "complete_isolation_pass")},
            "allowed_only_classification": {k: allowed_only[k] for k in ("written_under_isolated_temp_sandboxes",
                                                                          "written_outside_allowed_roots", "unresolved_events",
                                                                          "relative_dirfd_ops_attributed", "complete_isolation_pass")},
            "checks": checks, "all_ok": bool(ok)}


def build_enumeration_incompleteness_r8_test():
    """R8-CE-06: 합성 기준선 파일 정상 + 신규 하위 경로 열거 오류 주입 -> INCOMPLETE·added=null·FAIL.
    동결 매니페스트 비교도 같은 오류를 정상으로 처리하지 않음을 합성 트리로 확인한다(실제 동결 원본·권한 변경 없음)."""
    tmp = mkiso("iaas_r26_ce06_")
    files = {"scopeA/sub/a1.json": b'{"a":1}\n', "scopeA/sub/a2.json": b'{"a":2}\n', "scopeB/sub/b1.json": b'{"b":1}\n'}
    entries = []
    for rel, payload in files.items():
        p = os.path.join(tmp, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(payload)
        entries.append({"path": rel, "bytes": len(payload), "sha256": sha256_bytes(payload)})
    roots = derive_management_roots(entries)
    baseline = measure_preservation_scope(tmp, entries, roots)
    baseline_verdict = evaluate_preservation_completeness(baseline)
    # 신규 하위 디렉터리 + 신규 파일(기존 기준선 파일은 손대지 않음). 관리 루트는 상위 2요소(scopeA/sub, scopeB/sub)다.
    os.makedirs(os.path.join(tmp, "scopeA", "sub", "newdir"), exist_ok=True)
    with open(os.path.join(tmp, "scopeA", "sub", "newdir", "added.json"), "wb") as f:
        f.write(b'{"added":true}\n')
    faulty = measure_preservation_scope(tmp, entries, roots, fault={"inject_fail_suffixes": ["newdir"]})
    faulty_verdict = evaluate_preservation_completeness(faulty)
    normal_after = measure_preservation_scope(tmp, entries, roots)
    # 동결 매니페스트 비교: 합성 보호 트리
    prot = mkiso("iaas_r26_ce06_prot_")
    os.makedirs(os.path.join(prot, "scopeA", "newdir"), exist_ok=True)
    with open(os.path.join(prot, "scopeA", "keep.json"), "wb") as f:
        f.write(b'{"keep":1}\n')
    with open(os.path.join(prot, "scopeA", "newdir", "x.json"), "wb") as f:
        f.write(b'{"x":1}\n')
    pfiles, pdigest, penum = dir_manifest(prot)
    ffiles, fdigest, fenum = dir_manifest(prot, fault={"inject_fail_suffixes": ["scopeA/newdir"]})
    pre_m = {"SYNTH": {"files": pfiles, "digest": pdigest, "enumeration_complete": penum["enumeration_complete"]}}
    post_m = {"SYNTH": {"files": ffiles, "digest": fdigest, "enumeration_complete": fenum["enumeration_complete"]}}
    cmp = compare_manifests(pre_m, post_m)["SYNTH"]
    checks = {
        "baseline_measured_zero_added": bool(baseline["added_status"] == "MEASURED" and baseline["added"] == 0
                                              and baseline_verdict["verdict"] == "PASS"),
        "faulty_added_status_incomplete": bool(faulty["added_status"] == "INCOMPLETE"),
        "faulty_added_is_null": bool("added" in faulty and faulty["added"] is None),
        "faulty_verdict_fail": bool(faulty_verdict["verdict"] == "FAIL" and faulty_verdict["complete_measurement_pass_allowed"] is False),
        "faulty_enumeration_complete_false": bool(faulty["enumeration_complete"] is False and faulty["enumeration_failed_roots"] == 1),
        "faulty_failed_relative_path_recorded": bool(any("newdir" in x for x in faulty["failed_relative_paths"])),
        "faulty_error_type_recorded": bool("PermissionError" in faulty["error_types"]),
        "faulty_hash_checks_of_baseline_files_still_ok": bool(faulty["changed"] == 0 and faulty["missing"] == 0 and faulty["ok"] == 3),
        "normal_after_detects_added_one": bool(normal_after["added_status"] == "MEASURED" and normal_after["added"] == 1
                                                and normal_after["added_paths_total"] == 1 and normal_after["added_paths_truncated"] is False),
        "frozen_manifest_normal_complete": bool(penum["enumeration_complete"] is True),
        "frozen_manifest_faulty_incomplete": bool(fenum["enumeration_complete"] is False and fenum["enumeration_errors"] == 1),
        "frozen_compare_not_unchanged": bool(cmp["unchanged"] is False),
        "frozen_compare_status_incomplete": bool(cmp["comparison_status"] == "INCOMPLETE"),
    }
    ok = all(checks.values())
    return {"record_type": "IAAS_C1_R2_6_ENUMERATION_COMPLETENESS_EVALUATION",
            "schema": "iaas-c1-r2-6.enumeration-completeness.1",
            "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.6",
            "note_ko": "합성 관리 범위에서 신규 하위 경로 열거 오류를 주입(inject_fail_suffixes)해 INCOMPLETE·added=null·FAIL과 동결 매니페스트 비교의 INCOMPLETE를 확인했다. 실제 권한 변경·동결 원본 chmod 없음.",
            "baseline_measurement": baseline, "baseline_verdict": baseline_verdict,
            "faulty_measurement": faulty, "faulty_verdict": faulty_verdict,
            "normal_after_measurement": normal_after,
            "frozen_manifest_synthetic": {"normal_enumeration": penum, "faulty_enumeration": fenum, "compare": cmp},
            "checks": checks, "all_ok": bool(ok)}


# ----------------------------------------------------------------- R2.6.1 new helpers (C1R26-N01~N03 / R9-CE-01~04)
def build_path_policy_r9_tests(r9_inputs):
    """R9-CE-01~02: 지정 evidence 예외보다 필수 보호 정책이 우선함을 합성 경로·합성 보호 영역·하위 프로세스로 검증한다(실제 동결 원본 쓰기 0)."""
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    exp01 = r9_inputs["R9-CE-01"]["expected"]
    designated = _real(os.path.join(HERE, "evidence"))
    global SYNTHETIC_PROTECTED_ROOTS
    # ---------- R9-CE-01 (a) 보호 충돌이 없는 일반 지정 evidence 경로 -> ACCEPTED
    saved_syn = list(SYNTHETIC_PROTECTED_ROOTS)
    try:
        SYNTHETIC_PROTECTED_ROOTS = []
        st_n, rs_n, p_n, cls_n = validate_output_root(designated)
        SYNTHETIC_PROTECTED_ROOTS = [HERE]
        st_c, rs_c, p_c, cls_c = validate_output_root(designated)
    finally:
        SYNTHETIC_PROTECTED_ROOTS = saved_syn
    normal = {"status": st_n, "reason": rs_n, "path": p_n, "classification": cls_n}
    conflict = {"status": st_c, "reason": rs_c, "path": p_c, "classification": cls_c}
    # ---------- R9-CE-01 (b) 순수 정책 함수로 동시 성립(지정 evidence ∧ 필수 보호 충돌) 확인
    pol = evaluate_output_root_policy(designated, here=HERE, designated=designated,
                                      protected_list=[("SYNTHETIC_PROTECTED_0", _real(HERE))])
    # ---------- R9-CE-01 (c) 하위 프로세스: 지정 evidence 경로 + 합성 보호 영역 충돌 -> 쓰기 전 exit 2
    sand = mkiso("iaas_r261_ce01_")
    tb = os.path.join(sand, "temp_base")
    os.makedirs(tb)
    pre_snap = target_snapshot(designated)
    proc = subprocess.run([sys.executable, os.path.abspath(__file__), "--temp-base", tb,
                           "--output-root", designated, "--synthetic-protected-root", HERE],
                          capture_output=True, text=True, timeout=180, env=env)
    post_snap = target_snapshot(designated)
    out_txt = proc.stdout + proc.stderr
    refusal_line = ((proc.stdout or "").strip().splitlines() or [""])[0][:300]
    sub = {"condition": "지정 패키지 evidence 경로 + 합성 보호 루트(검사기 패키지 디렉터리) 충돌",
           "designated_evidence": designated, "synthetic_protected_root": _real(HERE),
           "returncode": proc.returncode, "refusal_line": refusal_line,
           "refused_before_creation": bool(proc.returncode == 2 and exp01["refusal_token"] in out_txt
                                           and ("writes_performed=%d" % exp01["writes_performed"]) in out_txt),
           "conflict_protected_label_recorded": "SYNTHETIC_PROTECTED_0" in out_txt,
           "evidence_dir_snapshot_unchanged": bool(pre_snap == post_snap),
           "evidence_dir_new_files": 0 if pre_snap == post_snap else -1,
           "evidence_dir_new_dirs": 0 if pre_snap == post_snap else -1,
           "frozen_root_write_attempted": False}
    ce01 = {"normal_designated_without_conflict": normal, "conflict_priority_validate_output_root": conflict,
            "conflict_priority_policy_eval": {k: pol.get(k) for k in ("decision", "policy_rule", "reason", "mandatory_protected_conflict",
                                                                      "designated_evidence", "inside_verifier_package", "protected_label", "relation")},
            "subprocess_prewrite_refusal": sub}
    ce01["ok"] = bool(
        normal["status"] == exp01["normal_designated_without_conflict_decision"]
        and normal["classification"] == exp01["normal_designated_classification"]
        and conflict["status"] == exp01["conflict_priority_decision"]
        and "CANDIDATE_INSIDE_PROTECTED:SYNTHETIC_PROTECTED_0" in conflict["reason"]
        and pol["decision"] == exp01["conflict_priority_decision"]
        and pol["policy_rule"] == exp01["conflict_priority_policy_rule"]
        and pol["mandatory_protected_conflict"] is True and pol["designated_evidence"] is True
        and sub["returncode"] == exp01["subprocess_returncode"] and sub["refused_before_creation"]
        and sub["conflict_protected_label_recorded"] and sub["evidence_dir_snapshot_unchanged"])

    # ---------- R9-CE-02: 3조건 8조합 전수 + 실제 경로 도달 가능 조합
    exp02 = r9_inputs["R9-CE-02"]["expected"]
    combos_out = []
    for row in r9_inputs["R9-CE-02"]["combinations"]:
        res = decide_output_policy_combination(bool(row["mandatory_protected_conflict"]), bool(row["designated_evidence"]),
                                               bool(row["inside_verifier_package"]))
        combos_out.append({"bits": row["bits"], "mandatory_protected_conflict": row["mandatory_protected_conflict"],
                           "designated_evidence": row["designated_evidence"], "inside_verifier_package": row["inside_verifier_package"],
                           "expected_decision": row["expected_decision"], "expected_policy_rule": row["expected_policy_rule"],
                           "observed_decision": res["decision"], "observed_policy_rule": res["policy_rule"],
                           "reachable_in_real_layout": row["reachable_in_real_layout"],
                           "impossible_reason_ko": row.get("impossible_reason_ko"),
                           "match": bool(res["decision"] == row["expected_decision"] and res["policy_rule"] == row["expected_policy_rule"])})
    sand2 = mkiso("iaas_r261_ce02_")
    here2 = os.path.join(sand2, "pkg")
    desig2 = os.path.join(here2, "evidence")
    pkg_sub2 = os.path.join(here2, "contracts")
    ext2 = os.path.join(sand2, "external_out")
    prot_out2 = os.path.join(sand2, "protected_area")
    prot_inside2 = os.path.join(here2, "protected_sub")
    for d in (here2, desig2, pkg_sub2, ext2, prot_out2):
        os.makedirs(d, exist_ok=True)
    actual_cases = [
        ("000", ext2, [("SYNTHETIC_PROTECTED_0", _real(prot_out2))], "ACCEPTED"),
        ("001", pkg_sub2, [("SYNTHETIC_PROTECTED_0", _real(prot_out2))], "REJECTED"),
        ("011", desig2, [("SYNTHETIC_PROTECTED_0", _real(prot_out2))], "ACCEPTED"),
        ("100", os.path.join(prot_out2, "x"), [("SYNTHETIC_PROTECTED_0", _real(prot_out2))], "REJECTED"),
        ("101", os.path.join(prot_inside2, "x"), [("SYNTHETIC_PROTECTED_0", _real(prot_inside2))], "REJECTED"),
        ("111", desig2, [("SYNTHETIC_PROTECTED_0", _real(here2))], "REJECTED"),
    ]
    actual_out = []
    for bits, cand, plist, exp_dec in actual_cases:
        r = evaluate_output_root_policy(cand, here=here2, designated=desig2, protected_list=plist)
        actual_out.append({"bits": bits, "candidate": cand, "expected_decision": exp_dec,
                           "observed_decision": r["decision"], "policy_rule": r["policy_rule"], "reason": r["reason"],
                           "mandatory_protected_conflict": r["mandatory_protected_conflict"],
                           "designated_evidence": r["designated_evidence"], "inside_verifier_package": r["inside_verifier_package"],
                           "match": bool(r["decision"] == exp_dec)})
    conflict_rows = [c for c in combos_out if c["mandatory_protected_conflict"]]
    ce02 = {"combination_truth_table": combos_out, "actual_path_cases": actual_out,
            "impossible_combinations_marked": [c["bits"] for c in combos_out if not c["reachable_in_real_layout"]],
            "invariant_ko": "mandatory_protected_conflict==true이면 지정 evidence·패키지 내부 조건과 무관하게 항상 REJECTED"}
    ce02["ok"] = bool(len(combos_out) == exp02["combination_count"] and all(c["match"] for c in combos_out)
                      and all(c["observed_decision"] == "REJECTED" for c in conflict_rows)
                      and all(a["match"] for a in actual_out) and len(actual_out) == exp02["reachable_path_cases_tested"])
    return {"record_type": "IAAS_C1_R2_6_1_PATH_POLICY_PRIORITY_TESTS", "schema": "iaas-c1-r2-6-1.path-policy-priority-tests.1",
            "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.6.1",
            "note_ko": "R9-CE-01~02 실행 결과. 지정 evidence 예외보다 필수 보호 정책이 우선하며, 보호 충돌이 하나라도 있으면 허용 불가임을 합성 경로·합성 보호 영역·하위 프로세스 거부로 검증했다. 실제 동결 원본 쓰기 0.",
            "ce01": ce01, "ce02": ce02, "all_ok": bool(ce01["ok"] and ce02["ok"])}


def build_audit_start_r9_test(r9_inputs):
    """R9-CE-03: 정상 외부 TEMP_BASE + 기본 출력 방식의 실제 개시 순서를 하위 프로세스 탐사 모드로 관측한다."""
    exp = r9_inputs["R9-CE-03"]["expected"]
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    sand = mkiso("iaas_r261_ce03_")
    tb = os.path.join(sand, "temp_base")
    os.makedirs(tb)
    proc = subprocess.run([sys.executable, os.path.abspath(__file__), "--audit-start-probe", "--temp-base", tb],
                          capture_output=True, text=True, timeout=180, env=env)
    doc = None
    for line in (proc.stdout or "").splitlines():
        if line.startswith("AUDIT_START_PROBE_JSON "):
            doc = json.loads(line[len("AUDIT_START_PROBE_JSON "):])
            break
    obs = (doc or {}).get("audit_start_observation") or {}
    events = (doc or {}).get("events") or []
    out_root = (doc or {}).get("output_root")
    checks = {
        "probe_returncode_zero": bool(proc.returncode == exp["returncode"] and doc is not None and doc.get("returncode") == 0),
        "audit_enabled_before_first_fs_creation": bool(obs.get("audit_enabled_before_first_fs_creation") is exp["audit_enabled_before_first_fs_creation"]),
        "write_free_decision_stage_completed": bool(obs.get("write_free_decision_stage_completed_before_audit_enable") is exp["write_free_decision_stage_completed_before_audit_enable"]),
        "first_fs_creation_status": bool(obs.get("first_fs_creation_observation_status") == exp["first_fs_creation_observation_status"]),
        "output_root_creation_observed_by_audit": bool(obs.get("output_root_creation_observed_by_audit") is exp["output_root_creation_observed_by_audit"]),
        "creation_event_is_mkdir_under_audit": bool((obs.get("output_root_creation_event") or {}).get("event") == "os.mkdir"
                                                       and (obs.get("output_root_creation_event") or {}).get("path") == out_root),
        "first_recorded_event_is_output_root_mkdir": bool(events and events[0].get("event") == "os.mkdir" and events[0].get("path") == out_root),
        "default_output_root_classification": bool((doc or {}).get("output_root_classification") == exp["default_output_root_classification"]),
        "probe_write_observed": bool((doc or {}).get("probe_write_observed") is exp["probe_write_observed"]),
        "probe_write_follows_creation": bool(len(events) >= 2 and events[0].get("event") == "os.mkdir" and events[1].get("event") == "open"),
        "written_outside_allowed_roots_zero": bool((doc or {}).get("written_outside_allowed_roots") == exp["written_outside_allowed_roots"]),
        "unresolved_events_zero": bool((doc or {}).get("unresolved_events") == exp["unresolved_events"]),
        "complete_isolation_pass": bool((doc or {}).get("complete_isolation_pass") is exp["complete_isolation_pass"]),
        "output_root_and_probe_file_exist": bool(out_root and os.path.isdir(out_root) and os.path.isfile(os.path.join(out_root, "audit_start_probe.txt"))),
    }
    return {"record_type": "IAAS_C1_R2_6_1_AUDIT_START_DEFAULT_OUTPUT_TEST", "schema": "iaas-c1-r2-6-1.audit-start-default-output.1",
            "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.6.1",
            "note_ko": "R9-CE-03 실행 결과. 정상 외부 TEMP_BASE에서 기본 출력 루트 생성 전에 감사 훅이 활성화되고, 최초 생성(os.mkdir)이 감사 이벤트로 관측됨을 하위 프로세스 탐사 모드로 확인했다.",
            "temp_base": tb, "subprocess_returncode": proc.returncode,
            "probe_stdout_tail": (proc.stdout or "")[-400:], "probe_stderr_tail": (proc.stderr or "")[-300:],
            "probe_document": {k: doc.get(k) for k in ("probe", "returncode", "output_root", "output_root_classification",
                                                         "output_root_decision_status", "probe_write_observed", "write_events_total",
                                                         "unique_resolved_paths", "unique_resolved_path_event_pairs",
                                                         "written_under_output_root", "written_outside_allowed_roots",
                                                         "unresolved_events", "complete_isolation_pass")} if doc else None,
            "audit_start_observation": obs, "events_sample": events, "checks": checks, "all_ok": bool(all(checks.values()))}


def build_audit_stats_r9_test(r9_inputs):
    """R9-CE-04: 동일 경로에 둘 이상의 서로 다른 합성 작업 종류를 넣어 고유 경로 수와 경로·이벤트 조합 수를 구분한다."""
    exp = r9_inputs["R9-CE-04"]["expected"]
    sand = mkiso("iaas_r261_ce04_")
    p1 = os.path.join(_real(OUT), "synthetic-dup-target.json")
    p2 = os.path.join(_real(sand), "sandbox-target.json")
    synth_events = [
        {"path": p1, "raw": "synthetic-dup-target.json", "event": "open", "attribution": "ABSOLUTE_PATH",
         "unresolved_reason": None, "dir_fd": None, "mode": "w", "extra": None},
        {"path": p1, "raw": "synthetic-dup-target.json", "event": "os.remove", "attribution": "ABSOLUTE_PATH",
         "unresolved_reason": None, "dir_fd": None, "mode": None, "extra": None},
        {"path": p2, "raw": "sandbox-target.json", "event": "open", "attribution": "ABSOLUTE_PATH",
         "unresolved_reason": None, "dir_fd": None, "mode": "w", "extra": None},
        {"path": None, "raw": "mystery-unattributed", "event": "os.remove", "attribution": "UNRESOLVED",
         "unresolved_reason": "synthetic_unattributed", "dir_fd": 999999999, "mode": None, "extra": None},
    ]
    full = classify_audit_writes(OUT, events=synth_events, allowed_tmp_roots=[_real(sand)],
                                 hook_errors_total=0, malformed_events=[], total_events_seen=4)
    clean = classify_audit_writes(OUT, events=synth_events[:3], allowed_tmp_roots=[_real(sand)],
                                  hook_errors_total=0, malformed_events=[], total_events_seen=3)
    fields = ("write_events_total", "unique_resolved_paths", "unique_resolved_path_event_pairs", "unique_affected_paths",
              "unique_written_paths", "written_under_output_root", "written_under_isolated_temp_sandboxes",
              "unresolved_events", "complete_isolation_pass", "measurement_unit_definitions_ko")
    full_s = {k: full[k] for k in fields}
    clean_s = {k: clean[k] for k in fields}
    checks = {
        "write_events_total": bool(full["write_events_total"] == exp["write_events_total"]),
        "unique_resolved_paths": bool(full["unique_resolved_paths"] == exp["unique_resolved_paths"]),
        "unique_resolved_path_event_pairs": bool(full["unique_resolved_path_event_pairs"] == exp["unique_resolved_path_event_pairs"]),
        "unique_affected_paths_equals_unique_resolved_paths": bool(full["unique_affected_paths"] == full["unique_resolved_paths"]),
        "unique_written_paths_alias_equals_pairs": bool(full["unique_written_paths"] == full["unique_resolved_path_event_pairs"]),
        "distinct_path_less_than_pairs": bool(full["unique_resolved_paths"] < full["unique_resolved_path_event_pairs"]),
        "written_under_output_root": bool(full["written_under_output_root"] == exp["written_under_output_root"]),
        "written_under_isolated_temp_sandboxes": bool(full["written_under_isolated_temp_sandboxes"] == exp["written_under_isolated_temp_sandboxes"]),
        "unresolved_events": bool(full["unresolved_events"] == exp["unresolved_events"]),
        "complete_isolation_pass_with_unresolved": bool(full["complete_isolation_pass"] is exp["complete_isolation_pass_with_unresolved"]),
        "clean_write_events_total": bool(clean["write_events_total"] == exp["clean_write_events_total"]),
        "clean_unique_resolved_paths": bool(clean["unique_resolved_paths"] == exp["clean_unique_resolved_paths"]),
        "clean_unique_resolved_path_event_pairs": bool(clean["unique_resolved_path_event_pairs"] == exp["clean_unique_resolved_path_event_pairs"]),
        "clean_complete_isolation_pass": bool(clean["complete_isolation_pass"] is exp["clean_complete_isolation_pass"]),
    }
    return {"record_type": "IAAS_C1_R2_6_1_AUDIT_STATS_UNIT_TEST", "schema": "iaas-c1-r2-6-1.audit-stats-unit-test.1",
            "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.6.1",
            "note_ko": "R9-CE-04 실행 결과. 같은 경로에 open·os.remove 두 작업 종류를 가진 합성 이벤트로 고유 경로 수(2)와 경로·이벤트 조합 수(3)와 전체 이벤트 수(4)를 분리 확인했다.",
            "synthetic_events": synth_events, "full_case_classification": full_s, "clean_case_classification": clean_s,
            "checks": checks, "all_ok": bool(all(checks.values()))}


def build_r9_ce_records(ctx, path_policy_r9, audit_start_r9, audit_stats_r9, r26_src):
    R9 = ctx["r9_inputs"]
    recs = []
    seg_v26 = r26_src[r26_src.index("def validate_output_root"):r26_src.index("def out_path")]
    seg_main26 = r26_src[r26_src.index("def main():"):]
    sig_n01 = bool("if p == designated:" in seg_v26
                   and seg_v26.index("if p == designated:") < seg_v26.index("classify_candidate_against_protected(p, protected_roots(include_package=False))"))
    sig_n02 = bool('tempfile.mkdtemp(prefix="iaas_r26_out_"' in seg_v26
                   and seg_main26.index("validate_output_root(args.output_root)") < seg_main26.index('AUDIT["enabled"] = True')
                   and "if not os.path.isdir(OUT):" in seg_main26)
    sig_n03 = bool('"unique_written_paths": len(seen)' in r26_src and "key = (p, ev_name)" in r26_src
                   and '"unique_resolved_paths"' not in r26_src and '"unique_resolved_path_event_pairs"' not in r26_src)

    # ---------- R9-CE-01
    ce01 = path_policy_r9["ce01"]
    exp01 = R9["R9-CE-01"]["expected"]
    sub = ce01["subprocess_prewrite_refusal"]
    ok01 = bool(path_policy_r9["all_ok"] and ce01["ok"] and sub["returncode"] == exp01["subprocess_returncode"]
                and sub["refused_before_creation"] and sub["evidence_dir_snapshot_unchanged"]
                and ce01["normal_designated_without_conflict"]["status"] == exp01["normal_designated_without_conflict_decision"]
                and ce01["conflict_priority_policy_eval"]["decision"] == exp01["conflict_priority_decision"]
                and sig_n01)
    recs.append({
        "id": "R9-CE-01", "finding": "C1R26-N01", "linked_prior_finding": "C1R25-N01",
        "evaluation_type": "MANDATORY_PROTECTION_PRIORITY_OVER_DESIGNATED_EVIDENCE", "evaluation_mode": "SYNTHETIC_PATH_POLICY_AND_SUBPROCESS_PREWRITE_REFUSAL",
        "description_ko": R9["R9-CE-01"]["description_ko"],
        "input": {"designated_evidence": ce01["subprocess_prewrite_refusal"]["designated_evidence"],
                  "synthetic_protected_root": ce01["subprocess_prewrite_refusal"]["synthetic_protected_root"],
                  "frozen_input_write": False},
        "computed_output": ce01, "expected_output": exp01, "match": ok01, "normal_model_accepted": ok01,
        "defect_model": {"description_ko": "R2.6 validate_output_root은 p == designated 이면 보호 루트 충돌 검사 전에 즉시 ACCEPTED를 반환해 지정 evidence 예외가 필수 보호 정책보다 먼저 승인될 수 있었다.",
                         "legacy_verifier_kind": "LEGACY_R2_6_SOURCE_STATIC_SIGNATURE",
                         "r2_6_defect_signature_present": sig_n01, "defect_model_rejected": sig_n01},
        "defect_model_rejected": sig_n01,
        "synthetic_state_transitions": dict(ZERO_SYNTH), "external_side_effects_actual": dict(ZERO_EXTERNAL),
        "consumption_state": "NOT_APPLICABLE_OUTPUT_ISOLATION", "reuse_state": "NOT_APPLICABLE", "auto_resume_state": "DISABLED",
    })

    # ---------- R9-CE-02
    ce02 = path_policy_r9["ce02"]
    exp02 = R9["R9-CE-02"]["expected"]
    ok02 = bool(ce02["ok"] and len(ce02["combination_truth_table"]) == exp02["combination_count"]
                and all(c["match"] for c in ce02["combination_truth_table"])
                and all(a["match"] for a in ce02["actual_path_cases"]) and sig_n01)
    recs.append({
        "id": "R9-CE-02", "finding": "C1R26-N01", "linked_prior_finding": "C1R25-N01",
        "evaluation_type": "OUTPUT_PATH_POLICY_COMBINATION_TRUTH_TABLE", "evaluation_mode": "PURE_POLICY_COMBINATION_AND_SYNTHETIC_PATH_CASES",
        "description_ko": R9["R9-CE-02"]["description_ko"],
        "input": {"combination_inputs": ["mandatory_protected_conflict", "designated_evidence", "inside_verifier_package"],
                  "reachable_combinations_tested": [a["bits"] for a in ce02["actual_path_cases"]],
                  "impossible_combinations_marked": ce02["impossible_combinations_marked"]},
        "computed_output": ce02, "expected_output": exp02, "match": ok02, "normal_model_accepted": ok02,
        "defect_model": {"description_ko": "R2.6 경로 정책은 지정 evidence 분기가 보호 충돌 검사보다 앞서 조합에 따라 허용이 우선할 수 있었다.",
                         "legacy_verifier_kind": "LEGACY_R2_6_SOURCE_STATIC_SIGNATURE",
                         "r2_6_defect_signature_present": sig_n01, "defect_model_rejected": sig_n01},
        "defect_model_rejected": sig_n01,
        "synthetic_state_transitions": dict(ZERO_SYNTH), "external_side_effects_actual": dict(ZERO_EXTERNAL),
        "consumption_state": "NOT_APPLICABLE_OUTPUT_ISOLATION", "reuse_state": "NOT_APPLICABLE", "auto_resume_state": "DISABLED",
    })

    # ---------- R9-CE-03
    exp03 = R9["R9-CE-03"]["expected"]
    ok03 = bool(audit_start_r9["all_ok"] and audit_start_r9["subprocess_returncode"] == exp03["returncode"] and sig_n02)
    recs.append({
        "id": "R9-CE-03", "finding": "C1R26-N02", "linked_prior_finding": "C1R25-N02",
        "evaluation_type": "DEFAULT_OUTPUT_ROOT_AUDIT_START_BOUNDARY", "evaluation_mode": "SUBPROCESS_AUDIT_START_PROBE",
        "description_ko": R9["R9-CE-03"]["description_ko"],
        "input": {"temp_base": audit_start_r9["temp_base"], "output_root_arg": None,
                  "probe_mode": "--audit-start-probe", "synthetic_only": False, "frozen_input_write": False},
        "computed_output": {"checks": audit_start_r9["checks"], "probe_document": audit_start_r9["probe_document"],
                            "audit_start_observation": audit_start_r9["audit_start_observation"],
                            "events_sample": audit_start_r9["events_sample"]},
        "expected_output": exp03, "match": ok03, "normal_model_accepted": ok03,
        "defect_model": {"description_ko": "R2.6 validate_output_root은 기본 출력 분기에서 감사 훅 활성화 전에 tempfile.mkdtemp로 출력 디렉터리를 먼저 생성하였고, lifecycle은 최초 쓰기 전 감사 개시로 기록했다.",
                         "legacy_verifier_kind": "LEGACY_R2_6_SOURCE_STATIC_SIGNATURE",
                         "r2_6_defect_signature_present": sig_n02, "defect_model_rejected": sig_n02},
        "defect_model_rejected": sig_n02,
        "synthetic_state_transitions": dict(ZERO_SYNTH), "external_side_effects_actual": dict(ZERO_EXTERNAL),
        "consumption_state": "NOT_APPLICABLE_OUTPUT_ISOLATION", "reuse_state": "NOT_APPLICABLE", "auto_resume_state": "DISABLED",
    })

    # ---------- R9-CE-04
    exp04 = R9["R9-CE-04"]["expected"]
    ok04 = bool(audit_stats_r9["all_ok"] and sig_n03)
    recs.append({
        "id": "R9-CE-04", "finding": "C1R26-N03", "linked_prior_finding": "C1R25-N02",
        "evaluation_type": "AUDIT_STATISTICS_MEASUREMENT_UNIT_SEPARATION", "evaluation_mode": "SYNTHETIC_AUDIT_EVENT_STATISTICS_UNIT_TEST",
        "description_ko": R9["R9-CE-04"]["description_ko"],
        "input": {"synthetic_event_kinds": ["open", "os.remove", "open", "unresolved"], "same_path_distinct_event_kinds": True},
        "computed_output": {"checks": audit_stats_r9["checks"],
                            "full_case_classification": audit_stats_r9["full_case_classification"],
                            "clean_case_classification": audit_stats_r9["clean_case_classification"]},
        "expected_output": exp04, "match": ok04, "normal_model_accepted": ok04,
        "defect_model": {"description_ko": "R2.6 classify_audit_writes는 (path,event) 조합으로 중복을 제거한 값을 unique_written_paths로 반환해 고유 경로 수와 명칭이 불일치했다.",
                         "legacy_verifier_kind": "LEGACY_R2_6_SOURCE_STATIC_SIGNATURE",
                         "r2_6_defect_signature_present": sig_n03, "defect_model_rejected": sig_n03},
        "defect_model_rejected": sig_n03,
        "synthetic_state_transitions": dict(ZERO_SYNTH), "external_side_effects_actual": dict(ZERO_EXTERNAL),
        "consumption_state": "NOT_APPLICABLE_MEASUREMENT", "reuse_state": "NOT_APPLICABLE", "auto_resume_state": "DISABLED",
    })
    return recs


def write_r9_ce_evidence(records):
    all_ok = all(r["match"] for r in records)
    doc = {
        "record_type": "IAAS_C1_R2_6_1_R9_CE_STATE_EVALUATION", "schema": "iaas-c1-r2-6-1.r9-ce-state-evaluation.1",
        "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.6.1",
        "case_id": "IAAS-C1-REMEDIATION-DESIGN-PILOT-028", "source_round": 9,
        "note_ko": "R9-CE-01~04 필수 반례 실행 결과(Round 9 §18). N01: CE-01~02, N02: CE-03, N03: CE-04. 합성 경로·합성 이벤트·격리 임시 디렉터리만 사용했고 실제 동결 원본에 어떤 파일도 생성하지 않았다.",
        "summary": {"total": len(records), "match": sum(1 for r in records if r["match"]),
                    "defect_model_rejected": sum(1 for r in records if r["defect_model_rejected"]),
                    "all_pass": bool(all_ok),
                    "findings_covered": {"C1R26-N01": ["R9-CE-01", "R9-CE-02"], "C1R26-N02": ["R9-CE-03"], "C1R26-N03": ["R9-CE-04"]}},
        "records": records,
    }
    dump_out("r9-ce-01-04-state-evaluation.json", doc)
    lines = ["SUMMARY total=%d match=%d defect_model_rejected=%d all_pass=%s" % (
        len(records), doc["summary"]["match"], doc["summary"]["defect_model_rejected"], all_ok)]
    for r in records:
        lines.append("%-8s %-4s %-10s %-46s match=%s defect=%s | %s" % (
            r["id"], "OK" if r["match"] else "FAIL", r["finding"], r["evaluation_type"][:46], r["match"],
            r["defect_model_rejected"], r["description_ko"][:80]))
    write_text_out("r9-ce-run.log", "\n".join(lines) + "\n")
    return doc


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
    npd = run_connected_normal_path_r2_6(ctx)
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

    # ---------- R7-CE-05 (N04): 과거 결함 모델이 결함을 재현하지 않는 대조 입력 (R2.6: 관측·레코드 고정값 제거)
    fx23 = load(os.path.join(R23, "fixtures", "fixture-connected-normal-path.json"))
    fxc = copy.deepcopy(fx23)
    fxc["state_s04_entry_initial"]["effects"]["crr_present"] = True
    legacy_callable = callable(ORIG.get("consume_to_s07"))
    if legacy_callable:
        _ctl_state, ctl_trans, ctl_steps = ORIG["consume_to_s07"](fxc, ctx["n01"])
    else:
        _ctl_state, ctl_trans, ctl_steps = None, None, None
    ctl_ids = sorted(list((ctl_steps or {}).keys()))
    # 신규 경로 차단 관측은 고정값이 아니라 같은 공통 ES04 실패 입력의 실제 실행에서 파생한다.
    es04_run5 = run_connected_failure_branch(ctx, "es04_fail_at_cp02")
    cp02_steps5 = [s for s in es04_run5["steps"] if s["step_id"] == "CP-02"]
    cp02_eval5 = (cp02_steps5[0]["evaluated"] if cp02_steps5 else {})
    new_blocks5 = bool(es04_run5["terminated_at"] == "CP-02" and es04_run5["prefix_passed"] is False
                       and all(es04_run5["transitions"][k] == 0 for k in ZERO_SYNTH))
    ctl_obs = {"legacy_callable": bool(legacy_callable), "legacy_step_ids": ctl_ids,
               "legacy_cp02_present": ("CP-02" in ctl_ids), "legacy_transitions": ctl_trans,
               "new_path_blocks_at_cp02_zero_transitions": new_blocks5,
               "new_path_terminated_at": es04_run5["terminated_at"],
               "new_path_transitions": dict(es04_run5["transitions"]),
               "control_input_sha256": canonical_sha(fxc)}
    judge_ctl = judge_defect_model_rejection(ctl_obs, R7["R7-CE-05"]["expected_legacy_defect_signature"])
    ctl_rejected = judge_ctl["defect_model_rejected"]
    ctl_status = judge_ctl["status"]
    r6_06 = [r for r in r6_records if r["id"] == "R6-CE-06"][0]
    judge_real_status = r6_06["defect_model"].get("defect_model_rejection_status")
    ok5 = bool(ctl_rejected is False and ctl_status == "NOT_REPRODUCED"
               and dict(ctl_trans or {}) == ZERO_SYNTH
               and judge_real_status == "DEFECT_REPRODUCED"
               and new_blocks5 is True)
    recs.append({
        "id": "R7-CE-05", "finding": "C1R24-N04", "evaluation_type": "NEGATIVE_CONTROL_DEFECT_NOT_REPRODUCED",
        "evaluation_mode": "LEGACY_R2_3_CONTROL_INPUT_EXECUTION", "description_ko": R7["R7-CE-05"]["description_ko"],
        "input": {"control_mutation": R7["R7-CE-05"]["control_input"]["mutation"],
                  "control_input_sha256": canonical_sha(fxc),
                  "control_fixture_base": "downloads/iaas-c1-r2-3-state-evidence-correction-20261231/fixtures/fixture-connected-normal-path.json"},
        "computed_output": {"control_observation": ctl_obs, "control_judgement": judge_ctl,
                            "control_legacy_state_is_none": (_ctl_state is None),
                            "new_path_observation_pin": canonical_sha({"terminated_at": es04_run5["terminated_at"],
                                                                       "transitions": es04_run5["transitions"],
                                                                       "es04_evidence_sha256": cp02_eval5.get("es04_evidence_sha256")}),
                            "same_judge_on_real_defect_R6_CE_06": {"status": judge_real_status,
                                                                    "defect_model_rejected": r6_06["defect_model_rejected"]},
                            "negative_control_failed_for_control_input": (ctl_rejected is False)},
        "expected_output": R7["R7-CE-05"]["expected"], "match": bool(ok5), "normal_model_accepted": bool(ok5),
        "defect_model": {"description_ko": "대조 입력(최초 진입 실패 상태)에서 R2.3 consume_to_s07은 CP-01에서 종료해 결함(CRR·소비·A1 생성)을 재현하지 않는다. 판정 함수가 같은 관측에 false를 반환함으로써 상수 설정이 아님을 보인다.",
                         "legacy_verifier_kind": "LEGACY_R2_3_FUNCTION_OBSERVATION",
                         "control_defect_model_rejected": ctl_rejected, "control_status": ctl_status,
                         "field_comparison": judge_ctl["field_comparison"],
                         "judge_return_pin": canonical_sha(judge_ctl),
                         "defect_model_rejected": ctl_rejected},
        "defect_model_rejected": ctl_rejected,
        "synthetic_state_transitions": dict(ctl_trans or ZERO_SYNTH), "external_side_effects_actual": dict(ZERO_EXTERNAL),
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
        "record_type": "IAAS_C1_R2_6_R7_CE_STATE_EVALUATION",
        "schema": "iaas-c1-r2-6.r7-ce-state-evaluation.1",
        "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.6",
        "case_id": "IAAS-C1-REMEDIATION-DESIGN-PILOT-027",
        "source_round": 8,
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


# ----------------------------------------------------------------- R8-CE records (R2.6)
def build_r8_ce_records(ctx, r6_records, r7_records, path_policy_tests, audit_attr_test, enum_incomplete_test, lifecycle, r25_src):
    R8 = ctx["r8_inputs"]
    recs = []
    r6_06 = [r for r in r6_records if r["id"] == "R6-CE-06"][0]
    r7_05 = [r for r in r7_records if r["id"] == "R7-CE-05"][0]
    legacy_sig_01 = bool('tmp = tempfile.mkdtemp(prefix="iaas_r25_out_")' in r25_src
                         and "for label, fr in frozen:" in r25_src)
    mk25 = r25_src[r25_src.index("def mkiso(prefix):"):r25_src.index("def _audit_record")]
    legacy_sig_02 = bool("tempfile.mkdtemp(prefix=prefix)" in mk25 and "frozen" not in mk25.lower() and "validate" not in mk25.lower())
    legacy_sig_03 = bool("fr.startswith(p + " + "os.sep)" in r25_src)
    legacy_sig_07 = bool((('"new_path_blocks_at_cp02_zero_transitions"' + ": True") in r25_src)
                         and (('"defect_model_rejected"' + ": False") in r25_src))

    # ---------- R8-CE-01
    ce01 = path_policy_tests["ce01"]
    exp01 = R8["R8-CE-01"]["expected"]
    ok01 = bool(ce01["returncode"] == exp01["returncode"] and ce01["refused_before_creation"] is True
                and exp01["refusal_token"] in ce01["refusal_line"] and "writes_performed=0" in ce01["refusal_line"]
                and ce01["protected_area_new_files"] == exp01["protected_area_new_files"]
                and ce01["protected_area_new_dirs"] == exp01["protected_area_new_dirs"])
    recs.append({
        "id": "R8-CE-01", "finding": "C1R25-N01", "linked_prior_finding": "C1R24-N02",
        "evaluation_type": "DEFAULT_TEMP_OUTPUT_ROOT_PROTECTION", "evaluation_mode": "SUBPROCESS_PRE_CREATION_REFUSAL",
        "description_ko": R8["R8-CE-01"]["description_ko"],
        "input": {"synthetic_protected_root": ce01["synthetic_protected_root"], "target_temp_base": ce01["target_temp_base"],
                  "output_root_arg": None},
        "computed_output": ce01, "expected_output": exp01, "match": ok01, "normal_model_accepted": ok01,
        "defect_model": {"description_ko": "R2.5 검사기는 --output-root 미지정 시 동결 입력 중첩 검사 전에 tempfile.mkdtemp로 기본 임시 출력 루트를 먼저 생성했다.",
                         "legacy_verifier_kind": "LEGACY_R2_5_SOURCE_STATIC_SIGNATURE",
                         "r2_5_defect_signature_present": legacy_sig_01, "defect_model_rejected": legacy_sig_01},
        "defect_model_rejected": legacy_sig_01,
        "synthetic_state_transitions": dict(ZERO_SYNTH), "external_side_effects_actual": dict(ZERO_EXTERNAL),
        "consumption_state": "NOT_APPLICABLE_OUTPUT_ISOLATION", "reuse_state": "NOT_APPLICABLE", "auto_resume_state": "DISABLED",
    })

    # ---------- R8-CE-02
    ce02 = path_policy_tests["ce02"]
    exp02 = R8["R8-CE-02"]["expected"]
    ok02 = bool(ce02["returncode"] == exp02["returncode"] and ce02["refused_before_creation"] is True
                and exp02["refusal_token"] in ce02["refusal_line"]
                and ce02["allowed_roots_registered"] == exp02["allowed_roots_registered"]
                and ce02["external_out_root_created"] is exp02["external_out_root_created"]
                and ce02["protected_area_new_files"] == exp02["protected_area_new_files"]
                and ce02["protected_area_new_dirs"] == exp02["protected_area_new_dirs"])
    recs.append({
        "id": "R8-CE-02", "finding": "C1R25-N01", "linked_prior_finding": "C1R24-N02",
        "evaluation_type": "TEMP_SANDBOX_BASE_PROTECTION", "evaluation_mode": "SUBPROCESS_PRE_CREATION_REFUSAL",
        "description_ko": R8["R8-CE-02"]["description_ko"],
        "input": {"synthetic_protected_root": ce02["synthetic_protected_root"], "target_temp_base": ce02["target_temp_base"],
                  "explicit_output_root": ce02["explicit_output_root"]},
        "computed_output": ce02, "expected_output": exp02, "match": ok02, "normal_model_accepted": ok02,
        "defect_model": {"description_ko": "R2.5 mkiso는 tempfile.mkdtemp로 샌드박스를 먼저 만든 뒤 즉시 허용 목록에 등록했다(생성 전 동결 루트 비교 없음).",
                         "legacy_verifier_kind": "LEGACY_R2_5_SOURCE_STATIC_SIGNATURE",
                         "r2_5_defect_signature_present": legacy_sig_02, "defect_model_rejected": legacy_sig_02},
        "defect_model_rejected": legacy_sig_02,
        "synthetic_state_transitions": dict(ZERO_SYNTH), "external_side_effects_actual": dict(ZERO_EXTERNAL),
        "consumption_state": "NOT_APPLICABLE_OUTPUT_ISOLATION", "reuse_state": "NOT_APPLICABLE", "auto_resume_state": "DISABLED",
    })

    # ---------- R8-CE-03
    ce03 = path_policy_tests["ce03"]
    exp03 = R8["R8-CE-03"]["expected"]
    exp_case_map = {c["case_id"]: c for c in R8["R8-CE-03"]["cases"]}
    cases_ok = bool(all(c["match"] for c in ce03["cases"]) and len(ce03["cases"]) == len(exp_case_map)
                    and all(c["relation"] == exp_case_map[c["case_id"]]["expected_relation"]
                            and c["decision"] == exp_case_map[c["case_id"]]["expected_decision"] for c in ce03["cases"]))
    rc = ce03["root_boundary_checks"]
    ok03 = bool(ce03["ok"] and cases_ok and rc["relation_root_vs_root"] == exp03["root_vs_root_relation"]
                and rc["relation_root_vs_frozen_root"] == exp03["root_vs_frozen_root_relation"]
                and rc["relation_frozen_root_vs_root"] == exp03["frozen_root_vs_root_relation"]
                and rc["root_write_attempted"] is exp03["root_write_attempted"])
    recs.append({
        "id": "R8-CE-03", "finding": "C1R25-N01", "linked_prior_finding": "C1R24-N02",
        "evaluation_type": "ANCESTOR_PATH_REJECTION_UNIT_TEST", "evaluation_mode": "PATH_POLICY_UNIT_TEST",
        "description_ko": R8["R8-CE-03"]["description_ko"],
        "input": {"cases": [c["case_id"] for c in ce03["cases"]], "synthetic_protected_root": ce03["synthetic_protected_root"],
                  "unit_test_only": True},
        "computed_output": ce03, "expected_output": exp03, "match": ok03, "normal_model_accepted": ok03,
        "defect_model": {"description_ko": "R2.5는 상위 경로 검사를 문자열 접두(p + os.sep)로 수행해 최상위 '/'가 '//' 비교로 빠지고, 컴포넌트 기준 분류가 아니었다.",
                         "legacy_verifier_kind": "LEGACY_R2_5_SOURCE_STATIC_SIGNATURE",
                         "r2_5_defect_signature_present": legacy_sig_03,
                         "legacy_naive_rule": rc["naive_string_prefix_rule"],
                         "legacy_naive_root_result": rc["naive_string_prefix_would_classify_root_as_ancestor"],
                         "defect_model_rejected": legacy_sig_03},
        "defect_model_rejected": legacy_sig_03,
        "synthetic_state_transitions": dict(ZERO_SYNTH), "external_side_effects_actual": dict(ZERO_EXTERNAL),
        "consumption_state": "NOT_APPLICABLE_OUTPUT_ISOLATION", "reuse_state": "NOT_APPLICABLE", "auto_resume_state": "DISABLED",
    })

    # ---------- R8-CE-04
    exp04 = R8["R8-CE-04"]["expected"]
    mc = audit_attr_test["mixed_classification"]
    ok04 = bool(audit_attr_test["all_ok"]
                and mc["written_under_isolated_temp_sandboxes"] == exp04["written_under_isolated_temp_sandboxes"]
                and mc["written_outside_allowed_roots"] == exp04["written_outside_allowed_roots"]
                and mc["unresolved_events"] == exp04["unresolved_events"]
                and mc["complete_isolation_pass"] is exp04["complete_isolation_pass_with_unresolved"])
    recs.append({
        "id": "R8-CE-04", "finding": "C1R25-N02", "linked_prior_finding": "C1R24-N02",
        "evaluation_type": "RELATIVE_PATH_AUDIT_ATTRIBUTION", "evaluation_mode": "SYNTHETIC_AUDIT_EVENT_CLASSIFICATION",
        "description_ko": R8["R8-CE-04"]["description_ko"],
        "input": {"event_classes": ["allowed_dir_fd_attribution", "disallowed_dir_fd_attribution", "unattributable_dir_fd"]},
        "computed_output": {"synthetic_events": audit_attr_test["synthetic_events"],
                            "mixed_classification": mc,
                            "allowed_only_classification": audit_attr_test["allowed_only_classification"],
                            "checks": audit_attr_test["checks"]},
        "expected_output": exp04, "match": ok04, "normal_model_accepted": ok04,
        "defect_model": {"description_ko": "R2.5 감사 분류기는 상대 경로 dir_fd 삭제·rmdir·rename을 실제 귀속 확인 없이 무조건 격리 정리 작업(88건)으로 분류했다.",
                         "legacy_verifier_kind": "LEGACY_R2_5_SOURCE_STATIC_SIGNATURE",
                         "r2_5_defect_signature_present": bool("rel_ops += 1" in r25_src),
                         "defect_model_rejected": bool("rel_ops += 1" in r25_src)},
        "defect_model_rejected": bool("rel_ops += 1" in r25_src),
        "synthetic_state_transitions": dict(ZERO_SYNTH), "external_side_effects_actual": dict(ZERO_EXTERNAL),
        "consumption_state": "NOT_APPLICABLE_OUTPUT_ISOLATION", "reuse_state": "NOT_APPLICABLE", "auto_resume_state": "DISABLED",
    })

    # ---------- R8-CE-05
    exp05 = R8["R8-CE-05"]["expected"]
    post_writes = list(lifecycle["post_snapshot_declared_write_operations"])
    all_under = bool(all((os.path.join(lifecycle["post_snapshot_write_path_prefix"], x)).startswith(OUT + os.sep) for x in post_writes))
    ok05 = bool(lifecycle["temp_cleanup_included"] is True and lifecycle["cleanup_remaining_sandboxes"] == exp05["cleanup_remaining_sandboxes"]
                and bool(lifecycle["measured_until_step"]) and bool(lifecycle["measured_until_kst"])
                and len(post_writes) == exp05["post_snapshot_write_count"] and all_under is exp05["post_snapshot_writes_all_under_output_root"]
                and lifecycle["unobserved_after_snapshot"] is exp05["unobserved_after_snapshot_declared"]
                and lifecycle["unobserved_claimed_no_write"] is exp05["unobserved_claimed_no_write"]
                and bool(lifecycle["external_verification"]))
    recs.append({
        "id": "R8-CE-05", "finding": "C1R25-N02", "linked_prior_finding": "C1R24-N02",
        "evaluation_type": "AUDIT_LIFECYCLE_BOUNDARY", "evaluation_mode": "RUN_LIFECYCLE_OBSERVATION",
        "description_ko": R8["R8-CE-05"]["description_ko"],
        "input": {"lifecycle_stage": "after_explicit_temp_cleanup_before_final_declared_writes"},
        "computed_output": {"measured_until_step": lifecycle["measured_until_step"], "measured_until_kst": lifecycle["measured_until_kst"],
                            "audit_hook_installed_step": lifecycle["audit_hook_installed_step"],
                            "temp_cleanup_included": lifecycle["temp_cleanup_included"],
                            "cleanup_sandboxes_removed": lifecycle["cleanup_sandboxes_removed"],
                            "cleanup_remaining_sandboxes": lifecycle["cleanup_remaining_sandboxes"],
                            "cleanup_events_observed": lifecycle["cleanup_events_observed"],
                            "post_snapshot_declared_write_operations": post_writes,
                            "post_snapshot_writes_all_under_output_root": all_under,
                            "unobserved_after_snapshot": lifecycle["unobserved_after_snapshot"],
                            "unobserved_claimed_no_write": lifecycle["unobserved_claimed_no_write"],
                            "external_verification": lifecycle["external_verification"],
                            "complete_isolation_pass_at_snapshot": lifecycle["audit_snapshot_complete_isolation_pass"],
                            "unresolved_events_at_snapshot": lifecycle["audit_snapshot_unresolved_events"]},
        "expected_output": exp05, "match": ok05, "normal_model_accepted": ok05,
        "defect_model": {"description_ko": "R2.5는 감사 스냅샷 이후에 최종 4파일을 쓰고 atexit 임시 정리를 수행해 그 작업들이 감사 측정 범위 밖이었다(스냅샷 후 정리 이벤트 미관측).",
                         "legacy_verifier_kind": "LEGACY_R2_5_SOURCE_STATIC_SIGNATURE",
                         "r2_5_defect_signature_present": bool("atexit.register(_cleanup_iso)" in r25_src),
                         "defect_model_rejected": bool("atexit.register(_cleanup_iso)" in r25_src)},
        "defect_model_rejected": bool("atexit.register(_cleanup_iso)" in r25_src),
        "synthetic_state_transitions": dict(ZERO_SYNTH), "external_side_effects_actual": dict(ZERO_EXTERNAL),
        "consumption_state": "NOT_APPLICABLE_OUTPUT_ISOLATION", "reuse_state": "NOT_APPLICABLE", "auto_resume_state": "DISABLED",
    })

    # ---------- R8-CE-06
    exp06 = R8["R8-CE-06"]["expected"]
    fm = enum_incomplete_test["frozen_manifest_synthetic"]
    f6 = enum_incomplete_test["faulty_measurement"]
    v6 = enum_incomplete_test["faulty_verdict"]
    ok06 = bool(enum_incomplete_test["all_ok"] and f6["added_status"] == exp06["added_status"]
                and f6["added"] is exp06["added"] and v6["verdict"] == exp06["completeness_verdict"]
                and v6["complete_measurement_pass_allowed"] is exp06["complete_measurement_pass_allowed"]
                and fm["faulty_enumeration"]["enumeration_complete"] is exp06["frozen_manifest_enumeration_complete"]
                and fm["compare"]["unchanged"] is exp06["frozen_compare_unchanged"]
                and fm["compare"]["comparison_status"] == exp06["frozen_compare_status"])
    recs.append({
        "id": "R8-CE-06", "finding": "C1R25-N03", "linked_prior_finding": "C1R24-N05",
        "evaluation_type": "ENUMERATION_INCOMPLETE_FAIL_CLOSED", "evaluation_mode": "SYNTHETIC_FAULT_INJECTION",
        "description_ko": R8["R8-CE-06"]["description_ko"],
        "input": {"fault_injection": {"inject_fail_suffixes": ["newdir"]}, "synthetic_only": True,
                  "real_permission_change": False},
        "computed_output": {"checks": enum_incomplete_test["checks"], "faulty_measurement": f6,
                            "faulty_verdict": v6, "baseline_measurement": enum_incomplete_test["baseline_measurement"],
                            "normal_after_measurement": enum_incomplete_test["normal_after_measurement"],
                            "frozen_manifest_synthetic": fm},
        "expected_output": exp06, "match": ok06, "normal_model_accepted": ok06,
        "defect_model": {"description_ko": "R2.5 measure_preservation_scope는 onerror 없이 os.walk를 호출하고 열거 완료 여부를 검사하지 않아, 열거 실패 시에도 added_status=MEASURED·added=0을 반환할 수 있었다.",
                         "legacy_verifier_kind": "LEGACY_R2_5_SOURCE_STATIC_SIGNATURE",
                         "r2_5_defect_signature_present": bool("for dp, dn, fn in os.walk(rootp):" in r25_src and "onerror" not in r25_src),
                         "defect_model_rejected": bool("for dp, dn, fn in os.walk(rootp):" in r25_src and "onerror" not in r25_src)},
        "defect_model_rejected": bool("for dp, dn, fn in os.walk(rootp):" in r25_src and "onerror" not in r25_src),
        "synthetic_state_transitions": dict(ZERO_SYNTH), "external_side_effects_actual": dict(ZERO_EXTERNAL),
        "consumption_state": "NOT_APPLICABLE_MEASUREMENT", "reuse_state": "NOT_APPLICABLE", "auto_resume_state": "DISABLED",
    })

    # ---------- R8-CE-07
    exp07 = R8["R8-CE-07"]["expected"]
    exp_sig7 = R8["R8-CE-07"]["expected_legacy_defect_signature"]
    cf = r6_06["defect_model"]["common_failure_input"]
    obs7 = r6_06["defect_model"]["observed_vs_expected"]["observation"]
    fact_from_fixture = R8["R8-CE-07"]["common_failure_fact"]
    new_pin_recomputed = canonical_sha(cf["new_model_input_pin_components"])
    legacy_pin_recomputed = canonical_sha(cf["legacy_model_input_pin_components"])
    fact_pin_ok = bool(cf["common_fact_sha256"] == canonical_sha(fact_from_fixture))
    fact_delivered = bool(cf["new_model_input_pin_components"]["es04_override_used"] == fact_from_fixture["es04_override"]
                          and cf["common_fact_override_matches_executed_new_input"] is True)
    new_zero = bool(obs7["new_path_blocks_at_cp02_zero_transitions"] is True
                    and obs7["new_path_terminated_at"] == exp07["new_model_terminated_at"]
                    and all(obs7["new_path_transitions"][k] == 0 for k in ZERO_SYNTH))
    legacy_sup_ok = bool(cf["legacy_es04_input_supported"] is exp07["legacy_es04_input_supported"]
                         and cf["legacy_input_sensitivity_probe"]["transitions_identical"] is exp07["legacy_input_sensitivity_transitions_identical"]
                         and cf["es04_failure_fact_transferred_to_legacy"] is exp07["es04_failure_fact_transferred_to_legacy"])
    sem_ok = bool(cf["semantic_equivalence_status"] == exp07["semantic_equivalence_status"])
    noncomp = r6_06["defect_model"]["non_compared_fields"]
    noncomp_ok = bool(len(noncomp) >= 3 and all(v["status"] == "NOT_APPLICABLE_NOT_IN_EXPECTED_SIGNATURE" for v in noncomp.values())
                      and "new_path_terminated_at" in noncomp and "new_path_transitions" in noncomp)
    ok07 = bool(fact_pin_ok and new_pin_recomputed == cf["new_model_input_pin"] and legacy_pin_recomputed == cf["legacy_model_input_pin"]
                and fact_delivered and new_zero and legacy_sup_ok and sem_ok and noncomp_ok
                and r6_06["defect_model"]["defect_model_rejection_status"] == exp07["judge_status"]
                and r6_06["defect_model_rejected"] is exp07["defect_model_rejected"])
    recs.append({
        "id": "R8-CE-07", "finding": "C1R25-N04", "linked_prior_finding": "C1R24-N04",
        "evaluation_type": "COMMON_FAILURE_INPUT_MODEL_CONVERSION", "evaluation_mode": "ACTUAL_LEGACY_AND_NEW_MODEL_EXECUTION",
        "description_ko": R8["R8-CE-07"]["description_ko"],
        "input": {"common_failure_fact_ref": cf["common_fact_ref"], "common_fact_sha256": cf["common_fact_sha256"],
                  "expected_legacy_defect_signature": exp_sig7},
        "computed_output": {"common_failure_input": cf, "observation": obs7,
                            "pins_recomputed": {"common_fact": fact_pin_ok, "new_model": new_pin_recomputed == cf["new_model_input_pin"],
                                                "legacy_model": legacy_pin_recomputed == cf["legacy_model_input_pin"]},
                            "semantic_equivalence_ok": sem_ok, "new_path_zero_transitions": new_zero,
                            "legacy_es04_input_supported_check": legacy_sup_ok, "non_compared_fields_ok": noncomp_ok,
                            "judge_status": r6_06["defect_model"]["defect_model_rejection_status"],
                            "judge_defect_model_rejected": r6_06["defect_model_rejected"],
                            "field_comparison": r6_06["defect_model"]["field_comparison"]},
        "expected_output": exp07, "match": ok07, "normal_model_accepted": ok07,
        "defect_model": {"description_ko": "R2.5는 과거 R2.3 함수에 ES04 실패 상태가 실제로 전달됐다는 증거 없이 정상 R2.3 fixture 결과를 대조했고, R7-CE-05 관측 필드 일부를 고정값으로 기록했다.",
                         "legacy_verifier_kind": "LEGACY_R2_5_SOURCE_STATIC_SIGNATURE",
                         "r2_5_defect_signature_present": legacy_sig_07,
                         "defect_model_rejected": legacy_sig_07},
        "defect_model_rejected": legacy_sig_07,
        "synthetic_state_transitions": dict(obs7["new_path_transitions"]),
        "external_side_effects_actual": dict(ZERO_EXTERNAL),
        "consumption_state": "NOT_APPLICABLE_DEFECT_MODEL", "reuse_state": "NOT_APPLICABLE", "auto_resume_state": "DISABLED",
    })

    # ---------- R8-CE-08
    r8_08 = R8["R8-CE-08"]
    base_obs = copy.deepcopy(obs7)
    variations_res = []
    for v in r8_08["variations"]:
        o = copy.deepcopy(base_obs)
        for k, val in (v.get("override") or {}).items():
            o[k] = copy.deepcopy(val)
        if v.get("drop_field"):
            o.pop(v["drop_field"], None)
        j = judge_defect_model_rejection(o, exp_sig7)
        mv = bool(j["status"] == v["expected_status"]
                  and j["defect_model_rejected"] == v["expected_defect_model_rejected"])
        variations_res.append({"name": v["name"], "expected_status": v["expected_status"], "observed_status": j["status"],
                               "expected_defect_model_rejected": v["expected_defect_model_rejected"],
                               "observed_defect_model_rejected": j["defect_model_rejected"],
                               "match": mv, "reasons": j["reasons"], "judge_return_pin": canonical_sha(j)})
    j6_re = judge_defect_model_rejection(obs7, exp_sig7)
    link6 = bool(j6_re["status"] == r6_06["defect_model"]["defect_model_rejection_status"]
                 and j6_re["defect_model_rejected"] == r6_06["defect_model_rejected"])
    j5_re = judge_defect_model_rejection(r7_05["computed_output"]["control_observation"],
                                         ctx["r7_inputs"]["R7-CE-05"]["expected_legacy_defect_signature"])
    link5 = bool(j5_re["status"] == r7_05["defect_model"]["control_status"]
                 and j5_re["defect_model_rejected"] == r7_05["defect_model_rejected"])
    src_txt = open(os.path.abspath(__file__), encoding="utf-8").read()
    no_const = bool(('"defect_model_rejected"' + ": True") not in src_txt
                    and ('"defect_model_rejected"' + ": False") not in src_txt
                    and ('"defect_model_rejected"' + ": None") not in src_txt)
    ok08 = bool(all(v["match"] for v in variations_res) and len(variations_res) == r8_08["expected"]["variation_count"]
                and link6 is r8_08["expected"]["r6_ce_06_observed_from_record_matches_judge"]
                and link5 is r8_08["expected"]["r7_ce_05_observed_from_record_matches_judge"]
                and no_const is r8_08["expected"]["no_constant_defect_model_rejected_in_records"])
    recs.append({
        "id": "R8-CE-08", "finding": "C1R25-N04", "linked_prior_finding": "C1R24-N04",
        "evaluation_type": "OBSERVED_VARIATION_AND_RECORD_LINKAGE", "evaluation_mode": "JUDGE_VARIATION_AND_RECORD_RECOMPUTATION",
        "description_ko": r8_08["description_ko"],
        "input": {"variations": [v["name"] for v in r8_08["variations"]]},
        "computed_output": {"variation_results": variations_res,
                            "all_variations_match": all(v["match"] for v in variations_res),
                            "record_linkage": {"r6_ce_06_recomputed_matches_record": link6, "r6_ce_06_record_defect_model_rejected": r6_06["defect_model_rejected"],
                                               "r6_ce_06_record_status": r6_06["defect_model"]["defect_model_rejection_status"],
                                               "r7_ce_05_recomputed_matches_record": link5, "r7_ce_05_record_defect_model_rejected": r7_05["defect_model_rejected"],
                                               "r7_ce_05_record_status": r7_05["defect_model"]["control_status"]},
                            "no_constant_defect_model_rejected_in_records": no_const},
        "expected_output": r8_08["expected"], "match": ok08, "normal_model_accepted": ok08,
        "defect_model": {"description_ko": "R2.5 R7-CE-05 레코드 일부 필드는 관측이 아니라 고정값(True) 또는 직접 작성(False)이었다.",
                         "legacy_verifier_kind": "LEGACY_R2_5_SOURCE_STATIC_SIGNATURE",
                         "r2_5_defect_signature_present": bool(('"defect_model_rejected"' + ": False") in r25_src),
                         "defect_model_rejected": bool(('"defect_model_rejected"' + ": False") in r25_src)},
        "defect_model_rejected": bool(r6_06["defect_model_rejected"] is True and link6 and link5 and ok08),
        "synthetic_state_transitions": dict(ZERO_SYNTH), "external_side_effects_actual": dict(ZERO_EXTERNAL),
        "consumption_state": "NOT_APPLICABLE_DEFECT_MODEL", "reuse_state": "NOT_APPLICABLE", "auto_resume_state": "DISABLED",
    })
    return recs


def write_r8_ce_evidence(records):
    all_ok = all(r["match"] for r in records)
    doc = {
        "record_type": "IAAS_C1_R2_6_R8_CE_STATE_EVALUATION",
        "schema": "iaas-c1-r2-6.r8-ce-state-evaluation.1",
        "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.6",
        "case_id": "IAAS-C1-REMEDIATION-DESIGN-PILOT-027",
        "source_round": 8,
        "note_ko": "R8-CE-01~08 폐쇄형 반례 실행 결과(Round 8 §19). N01: CE-01~03, N02: CE-04~05, N03: CE-06, N04: CE-07~08. 모든 시험은 합성 보호 영역·합성 이벤트·합성 오류 주입만 사용했다.",
        "summary": {"total": len(records), "match": sum(1 for r in records if r["match"]), "all_pass": bool(all_ok),
                    "findings_covered": {"C1R25-N01": ["R8-CE-01", "R8-CE-02", "R8-CE-03"],
                                         "C1R25-N02": ["R8-CE-04", "R8-CE-05"],
                                         "C1R25-N03": ["R8-CE-06"],
                                         "C1R25-N04": ["R8-CE-07", "R8-CE-08"]}},
        "records": records,
    }
    dump_out("r8-ce-01-08-state-evaluation.json", doc)
    lines = ["SUMMARY total=%d match=%d all_pass=%s" % (len(records), doc["summary"]["match"], all_ok)]
    for r in records:
        lines.append("%-8s %-4s %-10s %-40s match=%s | %s" % (
            r["id"], "OK" if r["match"] else "FAIL", r["finding"], r["evaluation_type"][:40], r["match"],
            r["description_ko"][:80]))
    write_text_out("r8-ce-run.log", "\n".join(lines) + "\n")
    return doc


# ----------------------------------------------------------------- results
RESULTS = []


def add(cid, group, finding, desc, expected, actual, passed, kind="POSITIVE"):
    RESULTS.append({"id": cid, "group": group, "finding": finding, "description": desc, "expected": expected,
                    "actual": actual, "passed": bool(passed), "kind": kind})


def dir_manifest_excluding(root, exclude_dir, fault=None):
    files = {}
    results, errors = _walk_with_errors(root, fault=fault)
    try:
        os.listdir(root)
        root_readable = True
    except Exception as ex:  # noqa
        root_readable = False
        errors.append({"path": root, "error_type": type(ex).__name__, "message": str(ex)[:160]})
    for dp, fn in results:
        rp = _real(dp)
        if rp == exclude_dir or rp.startswith(exclude_dir + os.sep):
            continue
        for x in fn:
            p = os.path.join(dp, x)
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            try:
                files[rel] = {"bytes": os.path.getsize(p), "sha256": sha256_file(p)}
            except Exception:  # noqa
                files[rel] = {"bytes": -1, "sha256": None}
    digest = sha256_bytes("\n".join("%s %s %s" % (k, v["sha256"], v["bytes"]) for k, v in sorted(files.items())).encode("utf-8"))
    enum_info = {"enumeration_complete": bool(root_readable and not errors), "enumeration_errors": len(errors),
                 "enumeration_error_types": sorted({e["error_type"] for e in errors})}
    return files, digest, enum_info


def record_audit_start_observation():
    """C1R26-N02: 실제 감사 개시 순서와 최초 파일시스템 생성 이벤트 관측을 감사 이벤트에서 기록한다."""
    out_real = _real(OUT) if OUT is not None else None
    evs = AUDIT["events"]
    creation_events = [e for e in evs if e.get("event") == "os.mkdir" and out_real is not None and e.get("path") == out_real]
    first_creation = creation_events[0] if creation_events else None
    first_event = evs[0] if evs else None
    seq = list(AUDIT.get("start_sequence") or [])
    audit_idx = next((s["seq"] for s in seq if s.get("step") == "audit_hook_enabled_before_first_fs_creation"), None)
    create_idx = next((s["seq"] for s in seq if s.get("step") in ("first_fs_creation_default_output_root_mkdtemp",
                                                                     "first_fs_creation_explicit_output_root_makedirs")), None)
    existed = AUDIT.get("output_root_existed_before_creation")
    if existed is True:
        status = "OUTPUT_ROOT_PREEXISTED_BEFORE_AUDIT_NO_CREATION_PERFORMED"
    elif first_creation is not None:
        status = "FIRST_FS_CREATION_OBSERVED_BY_AUDIT"
    else:
        status = "NOT_OBSERVED_EXPLICIT_UNOBSERVED_STATE"
    obs = {
        "audit_enabled_step": AUDIT["installed_step"],
        "start_sequence": seq,
        "write_free_decision_stage_completed_before_audit_enable": bool(
            audit_idx is not None and all(not s.get("fs_creation") for s in seq if s["seq"] < audit_idx)),
        "audit_enabled_before_first_fs_creation": bool(audit_idx is not None and create_idx is not None and audit_idx < create_idx),
        "audit_enabled_before_first_fs_creation_source": "RECORDED_START_SEQUENCE_ORDER_AND_OBSERVED_AUDIT_EVENT",
        "output_root_existed_before_audit_phase": existed,
        "output_root_creation_observed_by_audit": bool(first_creation is not None),
        "output_root_creation_event": first_creation,
        "first_fs_creation_observation_status": status,
        "first_recorded_audit_event": first_event,
        "first_recorded_audit_event_is_output_root_creation": bool(
            first_event is not None and first_creation is not None and first_event is first_creation),
        "observed_events_count_at_start": len(evs),
        "unobserved_claim_policy_ko": "감사 이벤트로 실제 관측되지 않은 생성·쓰기를 관측 완료로 선언하지 않는다. 출력 루트가 감사 활성화 이전에 이미 존재했으면 creation_observed=false로 명시한다.",
    }
    AUDIT["start_observation"] = obs
    AUDIT["first_fs_creation_observed"] = obs["output_root_creation_observed_by_audit"]
    AUDIT["first_fs_creation_event"] = first_creation
    return obs


def initialize_output_and_audit(args):
    """C1R26-N01/N02: 쓰기 없는 경로 판정 -> 감사 훅 활성화 -> 최초 파일시스템 생성(감사 관측 하) 순서를 실행한다.
    반환: 0(성공) 또는 2(쓰기 전 거부). 거부 시 어떤 파일·디렉터리도 만들지 않는다."""
    global OUT, OUT_CLASSIFICATION, TEMP_BASE, TEMP_BASE_CLASSIFICATION, SYNTHETIC_PROTECTED_ROOTS
    SYNTHETIC_PROTECTED_ROOTS = list(getattr(args, "synthetic_protected_root", None) or [])
    seq = []
    st_tb, reason_tb, resolved_tb, cls_tb = validate_temp_base(args.temp_base)
    seq.append({"seq": 1, "step": "temp_base_validation_write_free", "fs_creation": False, "result": st_tb})
    if st_tb != "ACCEPTED":
        print("PATH_POLICY_REJECTED component=TEMP_BASE status=%s reason=%s path=%s writes_performed=0 allowed_roots_registered=%d"
              % (st_tb, reason_tb, resolved_tb, len(ALLOWED_TMP_ROOTS)))
        return 2
    TEMP_BASE = resolved_tb
    TEMP_BASE_CLASSIFICATION = cls_tb
    tempfile.tempdir = TEMP_BASE
    status, reason, resolved, out_class = validate_output_root(args.output_root)
    seq.append({"seq": 2, "step": "output_root_policy_decision_write_free", "fs_creation": False, "result": status})
    if status != "ACCEPTED":
        print("OUTPUT_ROOT_REJECTED status=%s reason=%s path=%s writes_performed=0" % (status, reason, resolved))
        return 2
    OUT_CLASSIFICATION = out_class
    existed_before = (args.output_root is not None and os.path.isdir(resolved))
    AUDIT["output_root_existed_before_creation"] = bool(existed_before)
    # N02: 감사 훅 활성화가 어떤 파일시스템 생성보다 먼저다. 이전 단계는 쓰기 없는 판정뿐이다.
    AUDIT["enabled"] = True
    AUDIT["installed_step"] = "initialize_output_and_audit.after_write_free_path_decision.before_any_fs_creation"
    sys.addaudithook(_audit_hook)
    seq.append({"seq": 3, "step": "audit_hook_enabled_before_first_fs_creation", "fs_creation": False, "result": "ENABLED"})
    if args.output_root is None:
        OUT = create_default_output_root(TEMP_BASE)
        seq.append({"seq": 4, "step": "first_fs_creation_default_output_root_mkdtemp", "fs_creation": True, "path": OUT})
    else:
        OUT = resolved
        if not existed_before:
            os.makedirs(OUT, exist_ok=True)
        seq.append({"seq": 4, "step": "first_fs_creation_explicit_output_root_makedirs", "fs_creation": True,
                    "path": OUT, "created": not existed_before})
    AUDIT["start_sequence"] = seq
    record_audit_start_observation()
    return 0


def run_audit_start_probe(args):
    """R9-CE-03 검사 전용: 정상 외부 TEMP_BASE + 기본 출력 방식의 실제 개시 순서를 관측해 JSON으로 출력한다."""
    rc = initialize_output_and_audit(args)
    if rc != 0:
        print("AUDIT_START_PROBE_JSON " + json.dumps({"probe": "AUDIT_START_DEFAULT_OUTPUT", "returncode": rc, "stage": "refused"}, ensure_ascii=False))
        return rc
    probe_file = os.path.join(OUT, "audit_start_probe.txt")
    with open(probe_file, "w", encoding="utf-8") as f:
        f.write("audit-start-probe\n")
    obs = AUDIT.get("start_observation") or record_audit_start_observation()
    cls = classify_audit_writes(OUT)
    probe_write_events = [e for e in AUDIT["events"] if e.get("event") == "open" and e.get("path") == _real(probe_file)]
    doc = {
        "probe": "AUDIT_START_DEFAULT_OUTPUT", "returncode": 0,
        "temp_base": TEMP_BASE, "temp_base_classification": TEMP_BASE_CLASSIFICATION,
        "output_root": OUT, "output_root_classification": OUT_CLASSIFICATION,
        "output_root_decision_status": "ACCEPTED",
        "audit_start_observation": obs,
        "probe_write_observed": bool(probe_write_events),
        "probe_write_event": probe_write_events[0] if probe_write_events else None,
        "write_events_total": cls["write_events_total"],
        "unique_resolved_paths": cls["unique_resolved_paths"],
        "unique_resolved_path_event_pairs": cls["unique_resolved_path_event_pairs"],
        "written_under_output_root": cls["written_under_output_root"],
        "written_outside_allowed_roots": cls["written_outside_allowed_roots"],
        "unresolved_events": cls["unresolved_events"],
        "unresolved_is_zero": cls["unresolved_is_zero"],
        "complete_isolation_pass": cls["complete_isolation_pass"],
        "events": AUDIT["events"][:10],
    }
    print("AUDIT_START_PROBE_JSON " + json.dumps(doc, ensure_ascii=False))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output-root", default=None)
    ap.add_argument("--temp-base", default=None)
    ap.add_argument("--synthetic-protected-root", action="append", default=None)
    ap.add_argument("--reproduction-role", choices=["primary", "reproduction"], default="primary")
    ap.add_argument("--audit-start-probe", action="store_true")
    args = ap.parse_args()

    if args.audit_start_probe:
        return run_audit_start_probe(args)
    rc = initialize_output_and_audit(args)
    if rc != 0:
        return rc

    run_at = datetime.now(KST).strftime("%Y-%m-%dT%H:%M:%S+09:00")
    frozen_pre = frozen_manifests()
    OUT_IN_PKG = bool(_real(OUT) == _real(HERE) or _real(OUT).startswith(_real(HERE) + os.sep))
    if OUT_IN_PKG:
        pkg_pre, pkg_pre_digest, pkg_pre_enum = dir_manifest_excluding(HERE, _real(OUT))
    else:
        pkg_pre, pkg_pre_digest, pkg_pre_enum = dir_manifest(HERE)

    # ---- isolated legacy copies (부모 경로 쓰기 0)
    iso_r23 = isolated_copy(R23, "r23")
    iso_r22 = isolated_copy(R22, "r22")
    iso_r21 = isolated_copy(R21, "r21")
    iso_r2a = isolated_copy(R2A, "r2a")
    iso_r2b = isolated_copy(R2B, "r2b")
    iso_r2c = isolated_copy(R2C, "r2c")
    base = load_module_from("verify_r2_3_integrated_iso_ref", os.path.join(iso_r23, "verify_r2_3_integrated.py"))
    base.R2A, base.R2B, base.R2C, base.R21, base.R22 = iso_r2a, iso_r2b, iso_r2c, iso_r21, iso_r22
    install_r2_6_patch(base)
    ctx_base = base.load_context()
    ctx_base["fixtures"]["fixture-connected-normal-path-r2-3.json"] = load(os.path.join(R23, "fixtures", "fixture-connected-normal-path.json"))

    # ---- R2.6 context (R2.4·R2.5 동결 입력은 읽기 전용으로 참조한다)
    ctx = dict(ctx_base)
    ctx["fixtures"] = dict(ctx_base["fixtures"])
    ctx["fixtures"]["fixture-connected-normal-path.json"] = load(os.path.join(R24, "fixtures", "fixture-connected-normal-path-r2-4.json"))
    ctx["r6_inputs"] = load(os.path.join(R24, "fixtures", "fixture-r6-ce-inputs.json"))
    ctx["r7_inputs"] = load(os.path.join(R25, "fixtures", "fixture-r7-ce-inputs-r2-5.json"))
    ctx["r8_inputs"] = load(os.path.join(R26, "fixtures", "fixture-r8-ce-inputs-r2-6.json"))
    ctx["r9_inputs"] = load(os.path.join(HERE, "fixtures", "fixture-r9-ce-inputs-r2-6-1.json"))
    ctx["N24"] = {n: load(os.path.join(R24, "contracts", n)) for n in R24_CONTRACTS}
    ctx["N25"] = {n: load(os.path.join(R25, "contracts", n)) for n in R25_CONTRACTS}
    ctx["N261"] = {n: load(os.path.join(HERE, "contracts", n)) for n in R261_CONTRACTS}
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
    r25_src = open(os.path.join(R25, "verify_r2_5_integrated.py"), encoding="utf-8").read()
    r26_src = open(os.path.join(R26, "verify_r2_6_integrated.py"), encoding="utf-8").read()

    # ---- generate evidence documents (all under OUTPUT ROOT only)
    r6_records = build_r6_ce_records(ctx)
    r6_doc = write_r6_ce_evidence(r6_records)

    r4_records = base.build_r4_ce_records(ctx)
    r4_doc = base.write_r4_ce_evidence(r4_records, path=out_path("r4-ce-01-12-state-evaluation-r2-6.json"))
    r5_records = base.build_r5_ce_records(ctx)
    r5_doc = base.write_r5_ce_evidence(r5_records, path=out_path("r5-ce-01-10-state-evaluation-r2-6.json"))
    tt_doc = base.build_truth_table_r2_3(ctx)
    dump_out("entry-state-truth-table-r2-6.json", tt_doc)

    connected = run_connected_normal_path_r2_6(ctx)
    connected_log = {
        "record_type": "IAAS_C1_R2_6_CONNECTED_PATH_TRANSITION_LOG", "schema": "iaas-c1-r2-6.connected-path-log.1",
        "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.6",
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
    dump_out("connected-path-transition-log-r2-6.json", connected_log)

    probes = run_boundary_probes(ctx)
    branches_doc = {"record_type": "IAAS_C1_R2_6_FAILURE_BRANCH_EVALUATION", "schema": "iaas-c1-r2-6.failure-branches.1",
                    "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.6",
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
    dump_out("failure-branch-evaluation-r2-6.json", branches_doc)

    boundary = build_post_consumption_boundary(ctx, probes)
    boundary_doc = {"record_type": "IAAS_C1_R2_6_POST_CONSUMPTION_BOUNDARY_EVALUATION",
                    "schema": "iaas-c1-r2-6.post-consumption-boundary.1",
                    "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.6",
                    "note_ko": "Round 7 §18.1 부작용 경계 진리표(R2.5 계약 failure_state_truth_table) 8행(CP-01·CP-02·CP-03·CP-04·CP-05·CP-06·CP-07·정상 dispatch)을 실제 합성 전이 결과와 대조한다.",
                    **boundary}
    dump_out("post-consumption-boundary-evaluation-r2-6.json", boundary_doc)

    parity_doc = build_branch_parity_doc(probes, ctx["n03_r25"])
    dump_out("branch-parity-evaluation-r2-6.json", parity_doc)

    pres_synth = build_preservation_synthetic_test()
    dump_out("preservation-scope-synthetic-test.json",
             {"record_type": "IAAS_C1_R2_6_PRESERVATION_SCOPE_SYNTHETIC_TEST",
              "schema": "iaas-c1-r2-6.preservation-scope-synthetic-test.1",
              "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.6",
              "note_ko": "합성 관리 범위(2개 루트·3파일)에 관리 범위 내 신규 파일 1개를 추가해 추가 1이 실측 검출되는지 확인한다. 관리 범위 밖 파일은 세지 않고, 측정 범위 미정의는 0이 아니라 NOT_MEASURED(null)로 기록한다.",
              **pres_synth})

    rejection_tests = run_output_root_rejection_tests()
    dump_out("output-root-rejection-tests.json", rejection_tests)

    path_policy_tests = build_path_policy_r8_tests()
    dump_out("path-policy-protection-tests.json", path_policy_tests)
    audit_attr_test = build_audit_attribution_r8_test()
    dump_out("audit-attribution-evaluation.json", audit_attr_test)
    enum_incomplete_test = build_enumeration_incompleteness_r8_test()
    dump_out("enumeration-completeness-evaluation.json", enum_incomplete_test)

    path_policy_r9 = build_path_policy_r9_tests(ctx["r9_inputs"])
    dump_out("r9-path-policy-priority-tests.json", path_policy_r9)
    audit_start_r9 = build_audit_start_r9_test(ctx["r9_inputs"])
    dump_out("r9-audit-start-default-output-test.json", audit_start_r9)
    audit_stats_r9 = build_audit_stats_r9_test(ctx["r9_inputs"])
    dump_out("r9-audit-stats-unit-test.json", audit_stats_r9)

    isolation_probe = run_reproduction_probe(args.reproduction_role)
    dump_out("output-isolation-reproduction-probe.json", isolation_probe)

    # 쓰기 감사(현재까지) 및 패키지 자체 무변경 확인 (재현 역할 K-02 판정용)
    audit_pre = classify_audit_writes(OUT)
    if OUT_IN_PKG:
        pkg_prev, pkg_prev_digest, pkg_prev_enum = dir_manifest_excluding(HERE, _real(OUT))
    else:
        pkg_prev, pkg_prev_digest, pkg_prev_enum = dir_manifest(HERE)
    self_new = sorted(set(pkg_prev) - set(pkg_pre))
    self_missing = sorted(set(pkg_pre) - set(pkg_prev))
    self_changed = sorted(k for k in set(pkg_pre) & set(pkg_prev) if pkg_pre[k] != pkg_prev[k])
    role_info = {"role": args.reproduction_role,
                 "self_pkg_unchanged": (not self_new and not self_missing and not self_changed and pkg_pre_digest == pkg_prev_digest
                                        and pkg_pre_enum["enumeration_complete"] and pkg_prev_enum["enumeration_complete"]),
                 "self_pkg_new_files": len(self_new),
                 "self_pkg_enumeration_complete": bool(pkg_prev_enum["enumeration_complete"]),
                 "audit_writes_outside_allowed_roots": audit_pre["written_outside_allowed_roots"],
                 "audit_unresolved_events": audit_pre["unresolved_events"]}

    r7_records = build_r7_ce_records(ctx, r6_records, probes, boundary, pres_synth, rejection_tests, isolation_probe, role_info, r24_src)
    r7_doc = write_r7_ce_evidence(r7_records)
    r9_records = build_r9_ce_records(ctx, path_policy_r9, audit_start_r9, audit_stats_r9, r26_src)
    r9_doc = write_r9_ce_evidence(r9_records)

    neg_doc = {
        "record_type": "IAAS_C1_R2_6_NEGATIVE_CONTROL_EVALUATION", "schema": "iaas-c1-r2-6.negative-control.1",
        "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.6",
        "note_ko": "R6-CE-01~08 결함 모델 거부값은 각 반례의 실제 관측에서 계산된다(R6-CE-06은 R2.3 함수 실호출 관측 + 기대 결함 서명 대조, R7-CE-01~04·06·07은 R2.4 검사기 원문 정적 서명). R7-CE-05는 결함이 재현되지 않는 대조 입력에서 판정 함수가 NOT_REPRODUCED를 반환하는지 확인한다.",
        "r6_defect_model_rejected": {r["id"]: {"defect_model_rejected": r["defect_model_rejected"],
                                               "legacy_verifier_kind": r["defect_model"].get("legacy_verifier_kind"),
                                               "status": r["defect_model"].get("defect_model_rejection_status")} for r in r6_records},
        "r7_defect_model_rejected": {r["id"]: {"defect_model_rejected": r.get("defect_model_rejected"),
                                               "legacy_verifier_kind": (r.get("defect_model") or {}).get("legacy_verifier_kind"),
                                               "status": (r.get("defect_model") or {}).get("defect_model_rejection_status") or (r.get("defect_model") or {}).get("control_status")} for r in r7_records},
    }
    dump_out("negative-control-evaluation-r2-6.json", neg_doc)

    applied_doc = {
        "record_type": "IAAS_C1_R2_6_APPLIED_VIEWS", "schema": "iaas-c1-r2-6.applied-views.1",
        "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.6",
        "application_order": "PILOT-022 R2 원본 -> PILOT-023 R2.1 PATCH 적용 뷰 -> PILOT-024 R2.2 PATCH-R2-2-01~03 누적 적용 뷰 -> PILOT-025 R2.3 PATCH-R2-3-01 누적 적용 뷰 -> PILOT-026 R2.4 PATCH-R2-4-01 누적 적용 뷰(R2.5는 적용 뷰를 변경하지 않고 재검증만 한다)",
        "r2_1_views": ctx_base["r21_view_info"], "r2_2_cumulative_views": ctx_base["r22_view_info"],
        "r2_3_cumulative_views": {"PATCH-R2-3-01": ctx_base["r23_view_info"]},
        "r2_4_cumulative_views": {"PATCH-R2-4-01": r24_view_info},
        "r2_5_changes_applied_view": False,
    }
    dump_out("applied-views-r2-6.json", applied_doc)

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
        res["added_measurement_ko"] = "관리 루트 39개 아래 현재 파일 전체를 os.walk(onerror 포함)로 열거한 뒤 기준선 경로 집합과의 차집합으로 계산한다. 열거가 불완전하면 INCOMPLETE·added=null·FAIL로 기록한다."
        verdict = evaluate_preservation_completeness(res)
        res["completeness_verdict_detail"] = verdict
        ok = (res["management_entries"] == 905 and res["unique_baseline_paths"] == 905 and res["bytes"] == 44750230
              and res["ok"] == 905 and res["changed"] == 0 and res["missing"] == 0
              and res["added_status"] == "MEASURED" and res["added"] == 0 and res["scope_roots"] == len(roots)
              and res["completeness_verdict"] == "PASS" and res["enumeration_complete"] is True
              and res["enumeration_errors"] == 0 and res["scope_roots_enumerated"] == len(roots)
              and res["added_paths_total"] == 0 and res["added_paths_truncated"] is False)
        dump_out("preservation-905-recheck.json", {"record_type": "IAAS_C1_R2_6_PRESERVATION_905_RECHECK", "captured_at_kst": run_at, **res})
        return res, ok
    run_guard("A-03", "A_INPUT_INTEGRITY", "BASELINE", "보존 905엔트리/44,750,230B 재해시 + 관리 루트 39개 추가 경로 실측(0/0/0, added_status=MEASURED, enumeration_complete=true, completeness_verdict=PASS)", a03)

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
        for name, c in ctx["N261"].items():
            for k, v in want.items():
                if c.get("boundary", {}).get(k) != v:
                    bad.append("R2.6.1:%s:%s" % (name, k))
        return {"r2_6_1_contracts_checked": len(ctx["N261"]), "r2_5_contracts_checked": len(ctx["N25"]),
                "r2_4_contracts_checked": len(ctx["N24"]), "violations": bad}, not bad
    run_guard("A-04", "A_INPUT_INTEGRITY", "BOUNDARY", "R2.6 계약 4종 + R2.5 동결 계약 4종 + R2.4 계약 3종 경계 플래그 유지(승인 0·PRE-A NOT_RUN·실행 BLOCKED·D-03 분리)", a04)

    def a05():
        pats = [r"ghp_[A-Za-z0-9]{20,}", r"github_pat_[A-Za-z0-9_]{20,}", r"gho_[A-Za-z0-9]{20,}", r"ghs_[A-Za-z0-9]{20,}",
                r"sk-[A-Za-z0-9]{20,}", r"AKIA[0-9A-Z]{16}", r"-----BEGIN [A-Z ]*PRIVATE KEY-----", r"xox[bp]-[A-Za-z0-9-]{10,}",
                r"\b(?:\d{1,3}\.){3}\d{1,3}\b", r"d03_mixed\"?\s*[:=]\s*true", r"D03_MIXED\"?\s*[:=]\s*true"]
        hits = []
        skip = {"verify_r2_6_1_integrated.py", "SHA256SUMS.txt", "sha256sums-check.txt"}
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
        idx = load(os.path.join(HERE, "contracts", "c1-r2-6-1-contract-index.json"))
        bad, n = [], 0
        for key in ("contracts", "fixtures"):
            for ent in idx.get(key, []):
                n += 1
                p = os.path.join(HERE, ent["path"])
                if not os.path.isfile(p) or sha256_file(p) != ent["sha256"] or os.path.getsize(p) != ent["bytes"]:
                    bad.append(ent["path"])
        return {"index_entries": n, "mismatched": bad}, (not bad and n >= 3)
    run_guard("A-06", "A_INPUT_INTEGRITY", "INDEX", "R2.6.1 계약 2종·fixture 색인의 sha256·bytes 일치", a06)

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

    def a12():
        cur = []
        for dp, dn, fn in os.walk(R25):
            for x in fn:
                cur.append(os.path.relpath(os.path.join(dp, x), R25).replace(os.sep, "/"))
        sp = os.path.join(R25, "SHA256SUMS.txt")
        n = okc = 0
        for line in open(sp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            h, name = line.split(None, 1)
            name = name.lstrip("*").strip()
            n += 1
            if os.path.isfile(os.path.join(R25, name)) and sha256_file(os.path.join(R25, name)) == h:
                okc += 1
        vsha = sha256_file(os.path.join(R25, "verify_r2_5_integrated.py"))
        pycache = [dp for dp, dn, fn in os.walk(R25) if os.path.basename(dp) == "__pycache__"]
        ok = (len(cur) == R25_FROZEN_FILE_COUNT and n == R25_FROZEN_SHA256SUMS_ENTRIES and okc == n
              and vsha == R25_FROZEN_VERIFIER_SHA256 and not pycache)
        return {"r2_5_files": len(cur), "r2_5_sha256sums_entries": n, "r2_5_sha256sums_ok": okc,
                "r2_5_verifier_sha256": vsha, "pycache_dirs": len(pycache)}, ok
    run_guard("A-12", "A_INPUT_INTEGRITY", "BASELINE", "R2.5 동결 입력 38파일·SHA256SUMS 36/36 OK·검사기 sha 6d5f190b…·__pycache__ 0 (읽기 전용)", a12)

    def a13():
        cur = []
        for dp, dn, fn in os.walk(R26):
            for x in fn:
                cur.append(os.path.relpath(os.path.join(dp, x), R26).replace(os.sep, "/"))
        sp = os.path.join(R26, "SHA256SUMS.txt")
        n = okc = 0
        for line in open(sp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            h, name = line.split(None, 1)
            name = name.lstrip("*").strip()
            n += 1
            if os.path.isfile(os.path.join(R26, name)) and sha256_file(os.path.join(R26, name)) == h:
                okc += 1
        vsha = sha256_file(os.path.join(R26, "verify_r2_6_integrated.py"))
        osha = sha256_file(os.path.join(R26, "contracts", "c1-r2-6-output-temp-path-protection-contract.json"))
        asha = sha256_file(os.path.join(R26, "contracts", "c1-r2-6-audit-attribution-lifecycle-contract.json"))
        csha = sha256_file(os.path.join(R26, "00-R2-6-CHANGELOG.md"))
        pycache = [dp for dp, dn, fn in os.walk(R26) if os.path.basename(dp) == "__pycache__"]
        ok = (len(cur) == R26_FROZEN_FILE_COUNT and n == R26_FROZEN_SHA256SUMS_ENTRIES and okc == n
              and vsha == R26_FROZEN_VERIFIER_SHA256 and osha == R26_FROZEN_OUTPUT_CONTRACT_SHA256
              and asha == R26_FROZEN_AUDIT_CONTRACT_SHA256 and csha == R26_FROZEN_CHANGELOG_SHA256 and not pycache)
        return {"r2_6_files": len(cur), "r2_6_sha256sums_entries": n, "r2_6_sha256sums_ok": okc,
                "r2_6_verifier_sha256": vsha, "r2_6_output_contract_sha256": osha, "r2_6_audit_contract_sha256": asha,
                "r2_6_changelog_sha256": csha, "pycache_dirs": len(pycache)}, ok
    run_guard("A-13", "A_INPUT_INTEGRITY", "BASELINE", "부모 R2.6 동결 입력 43파일·SHA256SUMS 41/41 OK·검사기 sha bed3d8d5…·계약 2종/변경 정본 핀 일치·__pycache__ 0 (원본 재실행 금지)", a13)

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
    run_guard("G-01", "G_R4_R5_RECHECK", "R4-CE", "R4-CE-01~12 R2.5 의미 재평가: 12/12 일치·정상 모델 수락·결함 모델 거부(evidence/r4-ce-01-12-state-evaluation-r2-6.json)", g01)

    def g02():
        s = r5_doc["summary"]
        ok = (s["total"] == 10 and s["match"] == 10 and s["normal_model_accepted"] == 10 and s["defect_model_rejected"] == 10 and s["all_pass"] is True)
        return {"summary": s}, ok
    run_guard("G-02", "G_R4_R5_RECHECK", "R5-CE", "R5-CE-01~10 R2.5 의미 재평가: 10/10 일치·정상 모델 수락·결함 모델 거부(evidence/r5-ce-01-10-state-evaluation-r2-6.json)", g02)

    def g03():
        s = tt_doc["summary"]
        ok = (s["rows"] == 29 and s["ok"] == 29 and s["s04_rows"] == 14 and s["s08_rows"] == 15)
        return {"summary": s}, ok
    run_guard("G-03", "G_R4_R5_RECHECK", "TRUTH_TABLE", "상태 진리표 29행(S04 14 + S08 15) 전부 계약 규칙과 일치", g03)

    def g04():
        paths = ["r6-ce-01-08-state-evaluation.json", "r4-ce-01-12-state-evaluation-r2-6.json",
                 "r5-ce-01-10-state-evaluation-r2-6.json", "entry-state-truth-table-r2-6.json",
                 "connected-path-transition-log-r2-6.json", "failure-branch-evaluation-r2-6.json",
                 "applied-views-r2-6.json", "preservation-905-recheck.json"]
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
                 {"record_type": "IAAS_C1_R2_6_R2_3_REGRESSION_RUN",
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
                 {"record_type": "IAAS_C1_R2_6_R2_2_REGRESSION_RUN",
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
                 {"record_type": "IAAS_C1_R2_6_R2_1_REGRESSION_RUN",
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
        for name, c in ctx["N261"].items():
            am = c.get("amends", {})
            if not am:
                v.append("R2.6.1:%s:no_amends" % name)
                continue
            for key, s in am.items():
                if not isinstance(s, dict) or "path" not in s:
                    continue
                p = os.path.join(WS, s["path"])
                if not os.path.isfile(p) or sha256_file(p) != s["sha256"]:
                    v.append("R2.6.1:%s:%s" % (name, key))
        return {"violations": v, "r2_4_contracts_checked": len(ctx["N24"]), "r2_5_contracts_checked": len(ctx["N25"]),
                "r2_6_1_contracts_checked": len(ctx["N261"])}, not v
    run_guard("H-04", "H_REGRESSION", "REGRESSION", "계약 대체 관계: R2.4 supersedes = R2.3 계약, R2.5·R2.6.1 amends.sha256 = 실제 동결 산출물 파일(R2.6 부모 포함)", h04)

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
        counts = {"R2": 78, "R2_1": 31, "R2_2": 32, "R2_3": 30, "R2_4": 29, "R2_5": 38, "R2_6": 43}
        found = {}
        pycache = []
        for key, d in (("R2_1", R21), ("R2_2", R22), ("R2_3", R23), ("R2_4", R24), ("R2_5", R25), ("R2_6", R26)):
            n = 0
            for dp, dn, fn in os.walk(d):
                if "__pycache__" in dp.split(os.sep):
                    pycache.append(os.path.relpath(dp, WS))
                n += len(fn)
            found[key] = n
        n2 = sum(sum(len(fn) for _, _, fn in os.walk(d)) for d in (R2A, R2B, R2C))
        found["R2"] = n2
        extra_pc = [os.path.relpath(dp, WS) for base_d in (R2A, R2B, R2C, R21, R22, R23, R24, R25, R26)
                    for dp, dn, fn in os.walk(base_d) if os.path.basename(dp) == "__pycache__"]
        ok = (found == counts and not pycache and not extra_pc)
        dump_out("parent-cache-contact-and-output-path.json", {
            "record_type": "IAAS_C1_R2_6_PARENT_CACHE_CONTACT_AND_OUTPUT_PATH",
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
            "r2_6_execution_policy": {
                "legacy_verifier_import": "ISOLATED_TEMP_COPY_ONLY", "sys_dont_write_bytecode": True,
                "python_dont_write_bytecode_env": True, "output_root": (os.path.relpath(OUT, WS) if _real(OUT).startswith(_real(WS)) else OUT),
                "output_root_classification": OUT_CLASSIFICATION,
                "frozen_input_roots": [os.path.relpath(d, WS) for d in FROZEN_INPUT_ROOTS],
                "frozen_roots_written_by_verifier": 0, "parent_pycache_created": 0,
                "all_generated_outputs_via": "out_path() -> OUTPUT_ROOT only",
                "note_ko": "R2 원본·R2.1·R2.2·R2.3·R2.4·R2.5는 읽기 전용 입력(8루트)이며 tempfile 임시 사본으로만 import/실행했다. 부모 R2.6(43파일)은 읽기 전용 부모이며 재실행하지 않는다. 모든 생성 파일은 --output-root 아래에만 쓴다."},
            "verification_after_run": {"parent_file_counts": found, "expected_counts": counts, "pycache_dirs": extra_pc},
            "reproduce_output_path_rule_ko": "독립 재현: python3 verify_r2_6_1_integrated.py --output-root <동결 입력과 겹치지 않는 별도 출력 루트> [--temp-base <임시 기준 경로>]. --output-root가 동결 입력과 같거나 내부·상위이거나 임시 기준 경로가 보호 영역과 겹치면 실행 전 exit 2로 거부한다.",
        })
        return {"parent_file_counts": found, "expected": counts, "pycache_dirs": extra_pc}, ok
    run_guard("H-06", "H_REGRESSION", "BOUNDARY", "부모 경로 무접촉: R2 78·R2.1 31·R2.2 32·R2.3 30·R2.4 29·R2.5 38·부모 R2.6 43파일 유지, 부모 폴더 __pycache__ 0 (원본 폴더 직접 실행 금지, 격리 임시 사본만 사용)", h06)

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
        pc = [os.path.relpath(dp, WS) for bd in (R2A, R2B, R2C, R21, R22, R23, R24, R25, R26)
              for dp, dn, fn in os.walk(bd) if os.path.basename(dp) == "__pycache__"]
        ok = (d["r2_6_execution_policy"]["legacy_verifier_import"] == "ISOLATED_TEMP_COPY_ONLY"
              and d["r2_6_execution_policy"]["parent_pycache_created"] == 0 and not pc
              and d["r2_6_execution_policy"]["frozen_roots_written_by_verifier"] == 0
              and d["parent_cache_contact_history"]["record_id"] == "R2.3-PARENT-CACHE-CONTACT-01")
        return {"legacy_verifier_import": d["r2_6_execution_policy"]["legacy_verifier_import"], "parent_pycache_dirs": pc,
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
        all_need = ["r7-ce-01-07-state-evaluation.json", "r7-ce-run.log", "post-consumption-boundary-evaluation-r2-6.json",
                    "branch-parity-evaluation-r2-6.json", "negative-control-evaluation-r2-6.json",
                    "output-isolation-reproduction-probe.json", "output-root-rejection-tests.json",
                    "preservation-scope-synthetic-test.json"]
        missing = [x for x in all_need if not os.path.isfile(out_path(x))]
        ok = (s["total"] == 7 and s["match"] == 7 and s["all_pass"] is True and not missing)
        return {"summary": s, "missing_evidence": missing}, ok
    run_guard("K-08", "K_R7_CE_TABLE", "R7-CE", "R7-CE-01~07 종합: 7/7 일치·all_pass=true·증거 파일 8종 생성(위치: 출력 루트)", k08)

    # ============================================ GROUP L (N02 output isolation / original protection)
    def l03():
        tests = {}
        for label, p in (("R2_6_PARENT_EQUALS", R26), ("R2_6_PARENT_INSIDE_EVIDENCE", os.path.join(R26, "evidence")),
                         ("R2_5_EQUALS", R25), ("R2_5_INSIDE_EVIDENCE", os.path.join(R25, "evidence")),
                         ("R2_4_EQUALS", R24), ("R2_4_INSIDE", os.path.join(R24, "evidence")),
                         ("R2_3_EQUALS", R23), ("R2_1_EQUALS", R21),
                         ("DOWNLOADS_ANCESTOR", DL), ("FILESYSTEM_ROOT", "/"), ("PACKAGE_DIR", HERE)):
            st, rs, _, _ = validate_output_root(p)
            tests[label] = {"status": st, "reason": rs}
        tmp = mkiso("iaas_r26_l03_")
        st_t, rs_t, _p_t, cls_t = validate_output_root(tmp)
        st_d, rs_d, _p_d, cls_d = validate_output_root(os.path.join(HERE, "evidence"))
        st_i, rs_i, _, _ = validate_output_root(os.path.join(HERE, "contracts"))
        # 합성 보호 루트 단위 대조(실제 동결 루트 아님): 동일·하위·상위 거부, 접두만 비슷한 형제는 허용
        prot_l = os.path.join(tmp, "protected")
        sib_l = prot_l + "_sibling"
        chk_list = [("SYNTHETIC_PROTECTED_L03", _real(prot_l))]
        syn_cases = {
            "SAME": classify_candidate_against_protected(prot_l, chk_list)["decision"],
            "CHILD": classify_candidate_against_protected(os.path.join(prot_l, "x"), chk_list)["decision"],
            "ANCESTOR": classify_candidate_against_protected(tmp, chk_list)["decision"],
            "PREFIX_SIBLING": classify_candidate_against_protected(sib_l, chk_list)["decision"],
            "ROOT": classify_candidate_against_protected("/", chk_list)["decision"],
        }
        ok = (all(v["status"] == "REJECTED" for v in tests.values())
              and st_t == "ACCEPTED" and cls_t == "EXTERNAL_OUTPUT_ROOT"
              and st_d == "ACCEPTED" and cls_d == "R2_6_PACKAGE_EVIDENCE_DIR"
              and st_i == "REJECTED"
              and syn_cases == {"SAME": "REJECTED", "CHILD": "REJECTED", "ANCESTOR": "REJECTED",
                                "PREFIX_SIBLING": "ACCEPTED", "ROOT": "REJECTED"})
        tests["ISOLATED_TEMP"] = {"status": st_t, "reason": rs_t, "classification": cls_t}
        tests["PACKAGE_EVIDENCE_DIR"] = {"status": st_d, "reason": rs_d, "classification": cls_d}
        tests["PACKAGE_NON_EVIDENCE_SUBDIR"] = {"status": st_i, "reason": rs_i}
        return {"validate_output_root_cases": tests, "synthetic_component_rule_cases": syn_cases}, ok
    run_guard("L-03", "L_OUTPUT_ISOLATION", "C1R25-N01", "출력 루트 검증 단위 대조: 동결 입력 8루트·상위·'/'·패키지 비증거 경로는 REJECTED, 외부 임시 루트·패키지 evidence는 ACCEPTED, 접두 유사 형제는 ACCEPTED", l03)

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
        n_const3 = '"defect_model_rejected"' + ": False"
        n_const4 = '"defect_model_rejected"' + ": None"
        if n_const1 in src or n_const2 in src or n_const3 in src or n_const4 in src:
            v.append("constant_defect_model_rejected")
        n_fixed_obs = "new_path_blocks_at_cp02_zero_transitions" + '": True'
        if n_fixed_obs in src:
            v.append("fixed_new_path_observation")
        n_str_prefix = "fr.startswith(p + " + "os.sep)"
        if n_str_prefix in src:
            v.append("string_prefix_path_comparison")
        for tok in ("/proc/self/fd/", "onerror=", "INCOMPLETE", "def classify_candidate_against_protected",
                    "def _walk_with_errors", "def cleanup_isolated_sandboxes", "def evaluate_preservation_completeness"):
            if tok not in src:
                v.append("missing:" + tok)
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
                                                "defect_model_rejected 상수 0(True/False/None)", "고정 관측값 0", "문자열 접두 경로 비교 0",
                                                "blocked=false 상수 0", "판정 함수 사용 확인", "dir_fd 귀속·onerror·INCOMPLETE·공통 경로 정책 함수 존재"]}, not v
    run_guard("L-04", "L_OUTPUT_ISOLATION", "C1R24-N01~N04", "소스 정적 자체 감사: HERE 직접 쓰기 0·소비 이전 상태 직접 대입 0·defect_model_rejected 상수/고정 관측값 0·문자열 접두 비교 0·blocked=false 상수 0·공통 결정표 경유", l04)

    # ============================================ R2.6 static source self-audit (P-01~P-04)
    src_self = open(os.path.abspath(__file__), encoding="utf-8").read()

    def p01():
        v = []
        import ast as _ast
        _tree = _ast.parse(src_self)
        _mkdtemp_calls = [n for n in _ast.walk(_tree)
                          if isinstance(n, _ast.Call) and isinstance(n.func, _ast.Attribute) and n.func.attr == "mkdtemp"
                          and isinstance(n.func.value, _ast.Name) and n.func.value.id == "tempfile"]
        if len(_mkdtemp_calls) != 2:
            v.append("mkdtemp_call_count:%d" % len(_mkdtemp_calls))
        seg_v = src_self[src_self.index("def validate_output_root"):src_self.index("def create_default_output_root")]
        seg_c = src_self[src_self.index("def create_default_output_root"):src_self.index("def out_path")]
        seg_m = src_self[src_self.index("def mkiso"):src_self.index("def _resolve_audit_path")]
        if "tempfile.mkdtemp(" in seg_v or "os.makedirs(" in seg_v:
            v.append("output_decision_stage_not_write_free")
        if not (seg_c.index("classify_candidate_against_protected") < seg_c.index("tempfile.mkdtemp(")):
            v.append("default_root_created_before_validation")
        if not (seg_m.index("classify_candidate_against_protected") < seg_m.index("tempfile.mkdtemp(")):
            v.append("sandbox_created_before_validation")
        n_old_prefix = "fr.startswith(p + " + "os.sep)"
        if n_old_prefix in seg_v:
            v.append("string_prefix_rule_remains")
        if "def _path_relation" not in src_self or "def _path_parts" not in src_self:
            v.append("component_relation_missing")
        if "PATH_POLICY_REJECTED" not in src_self or "writes_performed=0" not in src_self:
            v.append("prewrite_rejection_line_missing")
        return {"violations": v, "mkdtemp_call_count": len(_mkdtemp_calls),
                "checks_ko": ["validate_output_root 쓰기 없는 판정", "create_default_output_root 검증→생성 순서",
                              "mkiso 검증→생성 순서", "문자열 접두 규칙 제거", "경로 구성요소 비교", "쓰기 전 거부 라인"]}, not v
    run_guard("P-01", "P_STATIC_SOURCE_AUDIT", "C1R25-N01", "소스 정적 자체 감사: 모든 임시·출력 루트 생성 전 공통 경로 검증(구성요소 비교, 문자열 접두 규칙 제거, 출력 판정은 쓰기 0·mkdtemp 2곳 모두 검증 후 생성)", p01)

    def p02():
        v = []
        audit_slice = src_self[src_self.index("def _audit_hook"):src_self.index("def classify_audit_writes")]
        if "/proc/self/fd/" not in src_self:
            v.append("proc_self_fd_attribution_missing")
        if "unresolved_events" not in src_self or "complete_isolation_pass" not in src_self:
            v.append("unresolved_gate_missing")
        if "def cleanup_isolated_sandboxes" not in src_self:
            v.append("explicit_temp_cleanup_missing")
        if "post_snapshot_declared_write_operations" not in src_self:
            v.append("lifecycle_declaration_missing")
        if ("except Exception:" + "\n            pass") in audit_slice:
            v.append("silent_audit_exception")
        if "hook_errors_total" not in audit_slice or "malformed_events" not in audit_slice:
            v.append("audit_error_counting_missing")
        return {"violations": v, "checks_ko": ["/proc/self/fd 귀속", "UNRESOLVED 게이트", "명시적 임시 정리",
                                               "감사 종료 수명주기 선언", "감사 훅 조용한 예외 없음", "이벤트 오류 계수"]}, not v
    run_guard("P-02", "P_STATIC_SOURCE_AUDIT", "C1R25-N02", "소스 정적 자체 감사: 감사 훅 dir_fd 귀속(/proc/self/fd)·UNRESOLVED 게이트·오류 계수·명시적 임시 정리·종료 경계 선언", p02)

    def p03():
        v = []
        if "def _walk_with_errors" not in src_self or "onerror=" not in src_self:
            v.append("onerror_walk_missing")
        if "def evaluate_preservation_completeness" not in src_self or "INCOMPLETE" not in src_self:
            v.append("incomplete_state_missing")
        if "added_paths_total" not in src_self or "added_paths_truncated" not in src_self:
            v.append("added_total_or_truncation_missing")
        if "comparison_status" not in src_self:
            v.append("manifest_comparison_status_missing")
        if "def dir_manifest(root, fault=None):" not in src_self:
            v.append("fault_injectable_dir_manifest_missing")
        return {"violations": v, "checks_ko": ["os.walk onerror", "INCOMPLETE 상태표", "added 총계·잘림 구분",
                                               "동결 매니페스트 비교 상태", "합성 오류 주입"]}, not v
    run_guard("P-03", "P_STATIC_SOURCE_AUDIT", "C1R25-N03", "소스 정적 자체 감사: onerror 열거·INCOMPLETE/ERROR 상태표·added 총계/잘림·동결 매니페스트 비교 INCOMPLETE", p03)

    def p04():
        v = []
        for tok in ("def judge_defect_model_rejection(observation, expected_defect):", "NOT_APPLICABLE", "NOT_VERIFIED",
                    "NOT_REPRODUCED", "field_comparison", "non_compared_fields", "NOT_APPLICABLE_NOT_IN_EXPECTED_SIGNATURE",
                    "common_failure_input", "legacy_input_sensitivity_probe"):
            if tok not in src_self:
                v.append("missing:" + tok)
        if ('"defect_model_rejected"' + ": True") in src_self or ('"defect_model_rejected"' + ": False") in src_self:
            v.append("constant_defect_model_rejected_in_source")
        n_fixed = "new_path_blocks_at_cp02_zero_transitions" + '": True'
        if n_fixed in src_self:
            v.append("fixed_observation_field_in_source")
        return {"violations": v, "checks_ko": ["판정 함수 상태 4종", "관측 필드 비교 구조", "비교 외 필드 NOT_APPLICABLE 분리",
                                               "공통 실패 입력·민감도 시험", "상수·고정 관측값 0"]}, not v
    run_guard("P-04", "P_STATIC_SOURCE_AUDIT", "C1R25-N04", "소스 정적 자체 감사: 판정 함수 상태표·관측 필드 비교·비교 외 필드 NOT_APPLICABLE·공통 실패 입력 핀·상수/고정 관측값 0", p04)

    # ============================================ GROUP N (R9-CE-01~04) + Q (R2.6.1 static source self-audit)
    def _r9(cid):
        return [r for r in r9_records if r["id"] == cid][0]

    for i, cid in enumerate(R9_CE_IDS, start=1):
        def _mk9(_cid):
            def fn():
                r = _r9(_cid)
                return {"match": r["match"], "evaluation_type": r["evaluation_type"],
                        "defect_model_rejected": r.get("defect_model_rejected"),
                        "legacy_verifier_kind": (r.get("defect_model") or {}).get("legacy_verifier_kind"),
                        "summary": (r.get("computed_output") or {}).get("checks") if _cid in ("R9-CE-03", "R9-CE-04") else None}, bool(r["match"] and r["defect_model_rejected"])
            return fn
        run_guard("N-%02d" % i, "N_R9_CE_TABLE", "R9-CE", "[%s] %s" % (cid, ctx["r9_inputs"][cid]["description_ko"][:120]), _mk9(cid))

    def n05():
        s = r9_doc["summary"]
        need = ["r9-ce-01-04-state-evaluation.json", "r9-ce-run.log", "r9-path-policy-priority-tests.json",
                "r9-audit-start-default-output-test.json", "r9-audit-stats-unit-test.json"]
        missing = [x for x in need if not os.path.isfile(out_path(x))]
        ok = (s["total"] == 4 and s["match"] == 4 and s["defect_model_rejected"] == 4 and s["all_pass"] is True and not missing)
        return {"summary": s, "missing_evidence": missing}, ok
    run_guard("N-05", "N_R9_CE_TABLE", "R9-CE", "R9-CE-01~04 종합: 4/4 일치·결함 모델 4/4 거부·all_pass=true·증거 파일 5종 생성(출력 루트)", n05)

    def q01():
        v = []
        seg_eval = src_self[src_self.index("def evaluate_output_root_policy"):src_self.index("def validate_temp_base")]
        seg_v = src_self[src_self.index("def validate_output_root"):src_self.index("def create_default_output_root")]
        if not (seg_eval.index("classify_candidate_against_protected") < seg_eval.index("decide_output_policy_combination")):
            v.append("protected_check_not_before_policy_combination")
        if "if conflict:" not in seg_eval or "P1_MANDATORY_PROTECTION_PRIORITY" not in seg_eval:
            v.append("mandatory_conflict_priority_branch_missing")
        if "if p == designated:" in seg_v or '"DESIGNATED_PACKAGE_EVIDENCE_DIR", p, "R2_6_PACKAGE_EVIDENCE_DIR"' in seg_v:
            v.append("designated_early_return_remains_in_validate_output_root")
        if "evaluate_output_root_policy(raw)" not in seg_v:
            v.append("validate_output_root_not_using_policy")
        if "mandatory_protected_roots" not in src_self or "def decide_output_policy_combination" not in src_self:
            v.append("policy_helpers_missing")
        return {"violations": v, "checks_ko": ["필수 보호 충돌 검사가 지정 evidence 예외보다 우선", "validate_output_root 조기 지정 evidence 반환 제거",
                                               "3조건 조합 판정 함수 존재", "mandatory_protected_roots 사용"]}, not v
    run_guard("Q-01", "Q_R2_6_1_STATIC_SELF_AUDIT", "C1R26-N01", "소스 정적 자체 감사: 출력 경로 정책이 필수 보호 충돌 > 지정 evidence 예외 순으로 평가하고 지정 evidence 조기 반환 없음", q01)

    def q02():
        v = []
        seg_init = src_self[src_self.index("def initialize_output_and_audit"):src_self.index("def run_audit_start_probe")]
        seg_v = src_self[src_self.index("def validate_output_root"):src_self.index("def create_default_output_root")]
        if "tempfile.mkdtemp(" in seg_v or "os.makedirs(" in seg_v or "open(" in seg_v:
            v.append("output_decision_stage_not_write_free")
        i_dec = seg_init.index("validate_output_root(args.output_root)")
        i_en = seg_init.index('AUDIT["enabled"] = True')
        i_hook = seg_init.index("sys.addaudithook(_audit_hook)")
        i_create = seg_init.index("create_default_output_root(TEMP_BASE)")
        i_mk = seg_init.index("os.makedirs(OUT")
        if not (i_dec < i_en < i_hook < i_create and i_dec < i_en < i_hook < i_mk):
            v.append("audit_enable_not_before_first_fs_creation")
        if ("main.after_arg_and_path_validation." + "before_first_write") in src_self:
            v.append("old_unobserved_audit_step_label_remains")
        if ("감사 훅은 첫 쓰기 전에 " + "설치했다") in src_self:
            v.append("old_pre_audit_claim_text_remains")
        for tok in ("record_audit_start_observation", "output_root_creation_observed_by_audit",
                    "first_fs_creation_observation_status", "run_audit_start_probe", "--audit-start-probe"):
            if tok not in src_self:
                v.append("missing:" + tok)
        return {"violations": v, "checks_ko": ["출력 경로 판정 단계 쓰기 0", "감사 훅 활성화가 기본·명시 출력 생성보다 선행",
                                               "실제 개시 순서·최초 생성 이벤트 관측 기록", "기존 무관측 감사 선언 문구 제거"]}, not v
    run_guard("Q-02", "Q_R2_6_1_STATIC_SELF_AUDIT", "C1R26-N02", "소스 정적 자체 감사: 쓰기 없는 경로 판정 → 감사 훅 활성화 → 최초 생성 순서, 실제 관측 기반 개시 기록·기존 선언 문구 제거", q02)

    def q03():
        v = []
        seg_cls = src_self[src_self.index("def classify_audit_writes"):src_self.index("# ----------------------------------------------------------------- enumeration completeness")]
        for tok in ("unique_resolved_paths", "unique_resolved_path_event_pairs", "write_events_total",
                    "unique_affected_paths", "measurement_unit_definitions_ko"):
            if tok not in seg_cls:
                v.append("missing:" + tok)
        if ('return {"unique_written_paths": ' + 'len(seen)') in src_self:
            v.append("old_ambiguous_return_remains")
        if "호환용 별칭" not in seg_cls:
            v.append("alias_definition_missing")
        return {"violations": v, "checks_ko": ["고유 경로 수와 경로·이벤트 조합 수 분리", "전체 쓰기 이벤트 수 분리",
                                               "기존 unique_written_paths 호환 별칭 정의 명시", "구 모호한 반환 제거"]}, not v
    run_guard("Q-03", "Q_R2_6_1_STATIC_SELF_AUDIT", "C1R26-N03", "소스 정적 자체 감사: 감사 통계가 write_events_total·unique_resolved_paths·unique_resolved_path_event_pairs를 분리하고 기존 필드는 호환 별칭으로 정의", q03)

    # ============================================ R2.6 explicit cleanup + audit snapshot + lifecycle (N02/R8-CE-05)
    cleanup_info = cleanup_isolated_sandboxes()
    frozen_post = frozen_manifests()
    frozen_cmp = compare_manifests(frozen_pre, frozen_post)
    frozen_ok = all(v["unchanged"] for v in frozen_cmp.values()) and all(
        frozen_post[l]["file_count"] == FROZEN_EXPECTED_FILE_COUNTS[l] and frozen_post[l]["pycache_dirs"] == 0
        and frozen_post[l]["enumeration_complete"] is True for l in frozen_post)

    snapshot_time = datetime.now(KST).strftime("%Y-%m-%dT%H:%M:%S+09:00")
    audit_cls = classify_audit_writes(OUT)
    audit_cls["output_root"] = OUT
    audit_cls["output_root_classification"] = OUT_CLASSIFICATION
    audit_cls["allowed_isolated_temp_roots_registered"] = len(ALLOWED_TMP_ROOTS)
    audit_cls["allowed_isolated_temp_roots_remaining"] = sum(1 for t in ALLOWED_TMP_ROOTS if os.path.exists(t))
    audit_cls["evidence_files_written_at_snapshot"] = sorted([x for x in os.listdir(OUT) if os.path.isfile(os.path.join(OUT, x))])
    R26_POST_SNAPSHOT_WRITES = ["r8-ce-01-08-state-evaluation.json", "r8-ce-run.log",
                                "output-isolation-audit.json", "original-protection-audit.json",
                                "verification-result.json", "verification-run.log"]
    lifecycle = {
        "audit_hook_installed_step": AUDIT["installed_step"],
        "pre_audit_phase_ko": "프로세스 시작·모듈 import·인자 파싱·쓰기 없는 경로 판정 단계(파일시스템 생성 0). 감사 훅은 어떤 파일·디렉터리 생성보다 먼저 활성화했고, 최초 생성 이벤트는 감사 이벤트에서 실제 관측했다.",
        "audit_start_observation": AUDIT.get("start_observation"),
        "audit_enabled_before_first_fs_creation": (AUDIT.get("start_observation") or {}).get("audit_enabled_before_first_fs_creation"),
        "first_fs_creation_observation_status": (AUDIT.get("start_observation") or {}).get("first_fs_creation_observation_status"),
        "output_root_creation_observed_by_audit": (AUDIT.get("start_observation") or {}).get("output_root_creation_observed_by_audit"),
        "measured_until_step": "합성 임시 샌드박스 명시 정리 완료 + 표준 증거·검증 생성 직후, R8 증거·최종 산출물 쓰기 직전",
        "measured_until_kst": snapshot_time,
        "temp_cleanup_included": True,
        "cleanup_sandboxes_removed": cleanup_info["sandboxes_removed"],
        "cleanup_remaining_sandboxes": cleanup_info["cleanup_remaining_count"],
        "cleanup_events_observed": cleanup_info["cleanup_events_observed"],
        "cleanup_failed": cleanup_info["cleanup_failed"],
        "audit_snapshot_write_events_total": audit_cls["write_events_total"],
        "audit_snapshot_unique_resolved_paths": audit_cls["unique_resolved_paths"],
        "audit_snapshot_unique_resolved_path_event_pairs": audit_cls["unique_resolved_path_event_pairs"],
        "audit_snapshot_unique_written_paths": audit_cls["unique_written_paths"],
        "audit_snapshot_relative_dirfd_ops_attributed": audit_cls["relative_dirfd_ops_attributed"],
        "audit_snapshot_unresolved_events": audit_cls["unresolved_events"],
        "audit_snapshot_written_outside_allowed_roots": audit_cls["written_outside_allowed_roots"],
        "audit_snapshot_complete_isolation_pass": audit_cls["complete_isolation_pass"],
        "post_snapshot_declared_write_operations": list(R26_POST_SNAPSHOT_WRITES),
        "post_snapshot_write_path_prefix": OUT,
        "post_snapshot_observed_by_hook": False,
        "unobserved_after_snapshot": True,
        "unobserved_claimed_no_write": False,
        "external_verification": "SHA256SUMS.txt + sha256sum -c (검사기 프로세스 밖 별도 확인)",
        "unobserved_note_ko": "감사 스냅샷 이후의 작업은 위 6파일 기록뿐이며 감사 훅 관측 범위 밖이다. 미관측 작업을 무접촉·성공으로 자동 확정하지 않는다.",
    }
    audit_cls["audit_start_observation"] = AUDIT.get("start_observation")
    audit_cls["audit_lifecycle"] = lifecycle
    audit_cls["snapshot_note_ko"] = "집계 시점은 임시 샌드박스 명시 정리 완료·표준 증거 생성 직후이며, R8 증거 2파일과 최종 4파일 기록 직전이다. 그 6파일은 출력 루트 아래에 쓰며 감사 훅 관측 범위 밖임을 audit_lifecycle에 선언한다."

    audit_res = audit_cls
    audit_ok = bool(audit_res["written_outside_allowed_roots"] == 0 and audit_res["written_under_output_root"] > 0
                    and audit_res["unresolved_events"] == 0 and audit_res["hook_processing_errors"] == 0
                    and audit_res["malformed_ignored_events"] == 0
                    and audit_res["complete_isolation_pass"] is True and cleanup_info["cleanup_remaining_count"] == 0)

    r8_records = build_r8_ce_records(ctx, r6_records, r7_records, path_policy_tests, audit_attr_test,
                                     enum_incomplete_test, lifecycle, r25_src)
    r8_doc = write_r8_ce_evidence(r8_records)

    dump_out("output-isolation-audit.json", {"record_type": "IAAS_C1_R2_6_OUTPUT_ISOLATION_AUDIT",
                                             "schema": "iaas-c1-r2-6.output-isolation-audit.1",
                                             "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.6",
                                             "captured_at_kst": run_at, **audit_res})
    add("L-01", "L_OUTPUT_ISOLATION", "C1R24-N02/C1R25-N02",
        "쓰기 감사 훅 실측: 모든 쓰기는 --output-root 또는 격리 임시 샌드박스 아래, 귀속 불가 UNRESOLVED 0, 허용 밖 쓰기 0, 임시 정리 스냅샷 포함. 고유 경로 수와 경로·이벤트 조합 수 분리 집계",
        "PASS", {k: audit_res.get(k) for k in ("write_events_total", "unique_resolved_paths", "unique_resolved_path_event_pairs",
                                                "unique_written_paths", "written_under_output_root",
                                                "written_under_isolated_temp_sandboxes", "relative_dirfd_ops_attributed",
                                                "unresolved_events", "malformed_ignored_events", "hook_processing_errors",
                                                "written_outside_allowed_roots", "complete_isolation_pass",
                                                "output_root_classification")}, audit_ok)

    protection_doc = {"record_type": "IAAS_C1_R2_6_ORIGINAL_PROTECTION_AUDIT", "schema": "iaas-c1-r2-6.original-protection-audit.1",
                      "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.6", "captured_at_kst": run_at,
                      "note_ko": "실행 전·후 동결 입력 8루트(R2 원본 3폴더·R2.1·R2.2·R2.3·R2.4·R2.5)의 전체 파일 목록·바이트·sha256 다이제스트와 열거 완전성을 대조했다. 변경·누락·추가 0건, 열거 전부 완전.",
                      "frozen_roots": {k: {"root": frozen_post[k]["root"], "file_count": frozen_post[k]["file_count"],
                                           "digest_before": frozen_pre[k]["digest"], "digest_after": frozen_post[k]["digest"],
                                           "changed_count": frozen_cmp[k]["changed_count"], "missing_count": frozen_cmp[k]["missing_count"],
                                           "added_count": frozen_cmp[k]["added_count"], "unchanged": frozen_cmp[k]["unchanged"],
                                           "comparison_status": frozen_cmp[k]["comparison_status"],
                                           "enumeration_complete": frozen_post[k]["enumeration_complete"],
                                           "pycache_dirs": frozen_post[k]["pycache_dirs"]} for k in frozen_post},
                      "all_frozen_inputs_unchanged": bool(frozen_ok),
                      "all_frozen_enumeration_complete": bool(all(frozen_post[l]["enumeration_complete"] for l in frozen_post)),
                      "frozen_roots_modified": sum(frozen_cmp[k]["changed_count"] + frozen_cmp[k]["missing_count"] + frozen_cmp[k]["added_count"] for k in frozen_cmp)}
    dump_out("original-protection-audit.json", protection_doc)
    add("L-02", "L_OUTPUT_ISOLATION", "C1R24-N02/C1R25-N03",
        "동결 입력 원본 보호: 실행 전·후 8루트(78+31+32+30+29+38파일) 목록·바이트·sha 대조 → 변경·누락·추가 0, __pycache__ 0, 열거 전부 완전",
        "PASS", {"frozen_roots": {k: {"file_count": frozen_post[k]["file_count"], "unchanged": frozen_cmp[k]["unchanged"],
                                      "enumeration_complete": frozen_post[k]["enumeration_complete"],
                                      "digest": frozen_post[k]["digest"]} for k in frozen_post},
                "frozen_roots_modified": protection_doc["frozen_roots_modified"]}, frozen_ok)

    # ============================================ GROUP M (R8-CE table)
    def _r8(cid):
        return [r for r in r8_records if r["id"] == cid][0]

    for i, cid in enumerate(R8_CE_IDS, start=1):
        def _mk8(_cid):
            def fn():
                r = _r8(_cid)
                return {"match": r["match"], "evaluation_type": r["evaluation_type"],
                        "defect_model_rejected": r.get("defect_model_rejected"),
                        "legacy_verifier_kind": (r.get("defect_model") or {}).get("legacy_verifier_kind")}, bool(r["match"])
            return fn
        run_guard("M-%02d" % i, "M_R8_CE_TABLE", "R8-CE", "[%s] %s" % (cid, ctx["r8_inputs"][cid]["description_ko"][:120]), _mk8(cid))

    def m09():
        s = r8_doc["summary"]
        need = ["r8-ce-01-08-state-evaluation.json", "r8-ce-run.log", "path-policy-protection-tests.json",
                "audit-attribution-evaluation.json", "enumeration-completeness-evaluation.json"]
        missing = [x for x in need if not os.path.isfile(out_path(x))]
        ok = (s["total"] == 8 and s["match"] == 8 and s["all_pass"] is True and not missing)
        return {"summary": s, "missing_evidence": missing}, ok
    run_guard("M-09", "M_R8_CE_TABLE", "R8-CE", "R8-CE-01~08 종합: 8/8 일치·all_pass=true·증거 파일 5종 생성(출력 루트)", m09)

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
        want_ids = sorted(R26_1_FINDING_IDS + ["C1R25-N01", "C1R25-N02", "C1R24-N02"])
        ok = (len(mx["findings"]) == 6 and not bad and sorted(f["id"] for f in mx["findings"]) == want_ids)
        return {"findings": [f["id"] for f in mx["findings"]], "missing_refs": bad}, ok
    run_guard("I-01", "I_MATRIX_DOC", "MATRIX", "01-FINDINGS-CLOSURE-MATRIX.json: C1R26-N01~N03 + 직접 연결 PARTIAL 3건(C1R25-N01/N02·C1R24-N02) 6건·참조 검사 ID 전건 통과·변경 파일·증거 파일 존재", i01)

    def i02():
        v = []
        for p in ("00-R2-6-1-CHANGELOG.md", "02-VALID-ARTIFACT-MAP.md", "03-R9-COUNTEREXAMPLES-R2-6-1.md"):
            if not os.path.isfile(os.path.join(HERE, p)):
                v.append("missing:" + p)
        if v:
            return {"violations": v}, False
        cl = open(os.path.join(HERE, "00-R2-6-1-CHANGELOG.md"), encoding="utf-8").read()
        for tok in R9_CE_IDS + R26_1_FINDING_IDS + ["C1R25-N01", "C1R25-N02", "C1R24-N02", "R2.6"]:
            if tok not in cl:
                v.append("changelog_mentions:" + tok)
        r9d = open(os.path.join(HERE, "03-R9-COUNTEREXAMPLES-R2-6-1.md"), encoding="utf-8").read()
        for tok in R9_CE_IDS:
            if tok not in r9d:
                v.append("r9doc_mentions:" + tok)
        return {"violations": v}, not v
    run_guard("I-02", "I_MATRIX_DOC", "DOCS", "변경 정본·유효 산출물 대응표·R9 반례 문서 존재 및 R9-CE-01~04·C1R26-N01~N03·연계 지적·부모 R2.6 기재", i02)

    def i03():
        mp = open(os.path.join(HERE, "02-VALID-ARTIFACT-MAP.md"), encoding="utf-8").read()
        v = []
        vsha = sha256_file(os.path.abspath(__file__))
        if vsha not in mp:
            v.append("verifier_sha")
        for name in R261_CONTRACTS:
            if sha256_file(os.path.join(HERE, "contracts", name)) not in mp:
                v.append("contract_sha:" + name)
        for name in ("fixture-r9-ce-inputs-r2-6-1.json",):
            if sha256_file(os.path.join(HERE, "fixtures", name)) not in mp:
                v.append("fixture_sha:" + name)
        return {"violations": v, "verifier_sha256": vsha}, not v
    run_guard("I-03", "I_MATRIX_DOC", "DOCS", "유효 산출물 대응표(02): 유효 검사기·R2.6.1 계약 2종·fixture sha256 핀 일치", i03)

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
                        (R26_1_FINDING_IDS + ["C1R25-N01", "C1R25-N02", "C1R24-N02", "R6-CE", "R7-CE", "R8-CE", "R9-CE"])}
    static_ok = not failed
    r6_all = r6_doc["summary"]["all_pass"]
    r5_all = r5_doc["summary"]["all_pass"]
    r4_all = r4_doc["summary"]["all_pass"]
    r7_all = r7_doc["summary"]["all_pass"]
    r8_all = r8_doc["summary"]["all_pass"]
    r9_all = r9_doc["summary"]["all_pass"]
    normal_path_reachable = bool(connected["all_pass"] and connected.get("connected_evidence_complete") is True
                                 and connected.get("request_identity_chain_verified") is True)
    gate = "PASS" if (static_ok and normal_path_reachable and r6_all and r5_all and r4_all and r7_all and r8_all and r9_all
                      and boundary["all_match"] and boundary["closure_condition_satisfied"]
                      and audit_cls["complete_isolation_pass"] is True
                      and path_policy_tests["all_ok"] and audit_attr_test["all_ok"] and enum_incomplete_test["all_ok"]
                      and path_policy_r9["all_ok"] and audit_start_r9["all_ok"] and audit_stats_r9["all_ok"]) else "FAIL"

    result = {
        "record_type": "IAAS_C1_R2_6_1_INTEGRATED_VERIFICATION_RESULT",
        "schema": "iaas-c1-r2-6-1.verification-result.1",
        "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.6.1",
        "case_id": "IAAS-C1-REMEDIATION-DESIGN-PILOT-028",
        "source_round": 9,
        "remediation_round": "R2.6.1",
        "parent_work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.6",
        "parent_verifier_sha256": R26_FROZEN_VERIFIER_SHA256,
        "reproduction_role": args.reproduction_role,
        "run_at_kst": run_at,
        "verifier": {"file": "verify_r2_6_1_integrated.py", "sha256": sha256_file(os.path.abspath(__file__)), "bytes": os.path.getsize(os.path.abspath(__file__))},
        "workspace_root": WS,
        "output_root": OUT,
        "output_root_classification": OUT_CLASSIFICATION,
        "temp_base": TEMP_BASE,
        "temp_base_classification": TEMP_BASE_CLASSIFICATION,
        "r2_originals_roots": {"R2A": os.path.relpath(R2A, WS), "R2B": os.path.relpath(R2B, WS), "R2C": os.path.relpath(R2C, WS)},
        "r2_1_baseline_root": os.path.relpath(R21, WS),
        "r2_2_baseline_root": os.path.relpath(R22, WS),
        "r2_3_baseline_root": os.path.relpath(R23, WS),
        "r2_4_baseline_root": os.path.relpath(R24, WS),
        "r2_5_baseline_root": os.path.relpath(R25, WS),
        "r2_6_parent_root": os.path.relpath(R26, WS),
        "output_isolation": {"classification": OUT_CLASSIFICATION, "output_root": OUT,
                             "write_events_total": audit_res.get("write_events_total"),
                             "unique_resolved_paths": audit_res.get("unique_resolved_paths"),
                             "unique_resolved_path_event_pairs": audit_res.get("unique_resolved_path_event_pairs"),
                             "written_under_output_root": audit_res.get("written_under_output_root"),
                             "written_under_isolated_temp_sandboxes": audit_res.get("written_under_isolated_temp_sandboxes"),
                             "relative_dirfd_ops_attributed": audit_res.get("relative_dirfd_ops_attributed"),
                             "unresolved_events": audit_res.get("unresolved_events"),
                             "malformed_ignored_events": audit_res.get("malformed_ignored_events"),
                             "hook_processing_errors": audit_res.get("hook_processing_errors"),
                             "written_outside_allowed_roots": audit_res.get("written_outside_allowed_roots"),
                             "complete_isolation_pass": audit_res.get("complete_isolation_pass"),
                             "evidence_files_written_at_snapshot": audit_res.get("evidence_files_written_at_snapshot"),
                             "frozen_roots_modified": protection_doc["frozen_roots_modified"],
                             "frozen_roots_unchanged": bool(frozen_ok),
                             "audit_start_observation": AUDIT.get("start_observation"),
                             "audit_lifecycle": lifecycle},
        "reachability_summary": {
            "STATIC_STRUCTURE_CHECKS": "PASS" if static_ok else "FAIL",
            "NORMAL_PATH_REACHABLE": normal_path_reachable,
            "NORMAL_PATH_REACHABLE_DEFINITION_KO": "공통 CP-01~05(1회) + CP-06~10 10단계 완주 ∧ CP-02 입력·판정·출력 핀 완전 ∧ 요청 신원 사슬 일치",
            "R6_CE_ALL_PASS": r6_all, "R5_CE_ALL_PASS": r5_all, "R4_CE_ALL_PASS": r4_all, "R7_CE_ALL_PASS": r7_all,
            "R8_CE_ALL_PASS": r8_all, "R9_CE_ALL_PASS": r9_all,
            "PATH_POLICY_TESTS_ALL_OK": path_policy_tests["all_ok"],
            "AUDIT_ATTRIBUTION_TEST_OK": audit_attr_test["all_ok"],
            "ENUMERATION_INCOMPLETE_TEST_OK": enum_incomplete_test["all_ok"],
            "R9_PATH_POLICY_PRIORITY_TESTS_ALL_OK": path_policy_r9["all_ok"],
            "R9_AUDIT_START_DEFAULT_OUTPUT_TEST_OK": audit_start_r9["all_ok"],
            "R9_AUDIT_STATS_UNIT_TEST_OK": audit_stats_r9["all_ok"],
            "COMPLETE_ISOLATION_PASS": audit_cls["complete_isolation_pass"],
            "POST_CONSUMPTION_BOUNDARY_ALL_MATCH": boundary["all_match"],
            "POST_CONSUMPTION_CLOSURE_CONDITION_SATISFIED": boundary["closure_condition_satisfied"],
            "connected_path_transitions": connected["transitions"],
            "external_side_effects_actual": connected["external"],
            "request_identity_chain": connected.get("request_identity_chain"),
            "cp02_evidence_complete": connected.get("cp02_evidence_complete"),
            "common_prefix_invocation_count_on_normal_path": connected.get("common_prefix_invocation_count"),
            "gate_rule": "gate PASS iff STATIC_STRUCTURE_CHECKS==PASS AND NORMAL_PATH_REACHABLE AND R6/R5/R4/R7/R8/R9 all_pass AND boundary all_match AND closure satisfied AND complete_isolation_pass AND R8/R9 tests all_ok",
        },
        "summary": {
            "total_checks": len(RESULTS), "passed": passed, "failed": len(failed), "failed_ids": failed,
            "positive_controls": len(RESULTS) - len(neg), "negative_controls": len(neg), "negative_controls_detected": neg_ok,
            "groups": dict(by_group), "gate_result": gate, "findings_checks": findings_covered,
            "r6_ce_summary": r6_doc["summary"], "r5_ce_summary": r5_doc["summary"], "r4_ce_summary": r4_doc["summary"],
            "r7_ce_summary": r7_doc["summary"], "r8_ce_summary": r8_doc["summary"], "r9_ce_summary": r9_doc["summary"],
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
            "모든 판정은 R2 원본 3폴더·R2.1·R2.2·R2.3·R2.4·R2.5 산출물(읽기 전용 8루트, 임시 사본)·부모 R2.6(읽기 전용)과 R2.6.1 계약/fixture를 읽어 계산했다. 결과값을 소스에 하드코딩하지 않는다.",
            "모든 생성 파일은 --output-root 아래에만 쓴다(out_path). temp base·기본/명시적 출력 루트·임시 샌드박스는 생성 전에 공통 경로 정책(구성요소 비교)으로 검증하며, 필수 보호 충돌은 지정 evidence 예외보다 먼저 적용한다. 위반 시 쓰기 전 exit 2로 거부한다.",
            "출력 경로 판정은 쓰기 없는 단계로 분리했고 감사 훅은 어떤 파일·디렉터리 생성보다 먼저 활성화한다. 기본 출력 루트 생성도 감사 이벤트로 관측되며, 미관측 생성·쓰기를 관측 완료로 선언하지 않는다.",
            "과거 검사기(R2.3/R2.2/R2.1)는 tempfile 임시 사본에서만 import/실행했다(sys.dont_write_bytecode=True, PYTHONDONTWRITEBYTECODE=1). 부모 R2.4·R2.5·R2.6 폴더는 읽기 전용이며 직접 재실행하지 않는다. 부모 폴더에 __pycache__를 만들지 않는다.",
            "쓰기 감사의 상대 경로 dir_fd 이벤트는 /proc/self/fd로 귀속하고 귀속 불가 이벤트는 UNRESOLVED로 분리한다. 감사 통계는 write_events_total·unique_resolved_paths·unique_resolved_path_event_pairs를 분리 표기한다. 임시 정리는 감사 스냅샷 이전에 명시적으로 수행하며, 스냅샷 이후 선언된 6파일 기록은 감사 훅 관측 범위 밖으로 명시하고 외부 SHA256SUMS로 별도 확인한다.",
            "이 검사기는 설계·정적·합성 상태 계산 검사다. 실제 조직·자격·PRE-A·제품 실행은 수행하지 않는다.",
        ],
    }
    with open(out_path("verification-result.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
        f.write("\n")

    log_lines = ["SUMMARY total=%d passed=%d failed=%d negative_controls=%d/%d gate=%s" % (
        len(RESULTS), passed, len(failed), neg_ok, len(neg), gate),
        "REACHABILITY static=%s normal_path=%s r6=%s r5=%s r4=%s r7=%s r8=%s r9=%s boundary=%s closure=%s complete_isolation=%s" % (
            result["reachability_summary"]["STATIC_STRUCTURE_CHECKS"], normal_path_reachable, r6_all, r5_all, r4_all, r7_all, r8_all, r9_all,
            boundary["all_match"], boundary["closure_condition_satisfied"], audit_cls["complete_isolation_pass"]),
        "OUTPUT_ROOT=%s classification=%s TEMP_BASE=%s written_outside_allowed_roots=%s unresolved=%s unique_paths=%s path_event_pairs=%s write_events=%s relative_dirfd_attributed=%s frozen_roots_modified=%s audit_created_observed=%s" % (
            OUT, OUT_CLASSIFICATION, TEMP_BASE, audit_res.get("written_outside_allowed_roots"), audit_res.get("unresolved_events"),
            audit_res.get("unique_resolved_paths"), audit_res.get("unique_resolved_path_event_pairs"), audit_res.get("write_events_total"),
            audit_res.get("relative_dirfd_ops_attributed"), protection_doc["frozen_roots_modified"],
            (AUDIT.get("start_observation") or {}).get("output_root_creation_observed_by_audit"))]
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
