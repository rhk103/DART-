"""IAAS-FV-PILOT-01 — FV-01~FV-10 합성 모델 (정상/결함 쌍).

목적
- IAAS C1 R2.6(Pilot-028) 계약의 의미와 정합하는 10개 대표 결함 유형을
  "실제 동결 원본을 건드리지 않는 합성 모델"로 구현한 실험 대상이다.
- 각 대상은 ① 정상(수정) 모델과 ② 결함 모델을 쌍으로 갖는다.
  * 정상 모델: R2.6 규칙을 만족한다(오탐 0 확인용).
  * 결함 모델: R2.1~R2.6 기간에 실제 감사에서 발굴된 결함 유형을 재현한다(검출 확인용).

경계
- 이 파일의 어떤 함수도 파일시스템·네트워크·프로세스에 접근하지 않는다(순수 함수).
- 실제 R2.6 코드를 import 하거나 실행하지 않는다.
- 구현(이 파일)과 검증 규칙(fv_spec.py, verify_z3.py)은 분리되어 있다.

각 모델의 입력 `inp` 는 JSON 직렬화 가능한 dict(단, tuple 값 허용)이고 출력 `out` 도 dict 이다.
공통 레지스트리 `MODELS` 는 target id -> {"normal": fn, "defect": fn, ...} 이다.
"""
from __future__ import annotations

import importlib.util
import os
import sys
from typing import Any, Callable

TARGET_IDS = tuple(f"FV-{i:02d}" for i in range(1, 11))

ZERO_TRANSITIONS = {
    "crr_created": 0,
    "approval_consumed": 0,
    "a1_fixed": 0,
    "eol_created": 0,
    "candidate1_dispatched": 0,
}

# ---------------------------------------------------------------------------
# FV-01 이미 소비한 승인 재사용 금지
# ---------------------------------------------------------------------------
def fv01_consume_normal(inp: dict[str, Any]) -> dict[str, Any]:
    aid = inp["approval_id"]
    consumed = tuple(inp["consumed_ids"])
    known = tuple(inp["known_ids"])
    if aid not in known:
        return {"outcome": "REJECTED_UNKNOWN_APPROVAL", "consumed_ids": consumed}
    if aid in consumed:
        return {"outcome": "REJECTED_ALREADY_CONSUMED", "consumed_ids": consumed}
    return {"outcome": "CONSUMED", "consumed_ids": tuple(sorted(set(consumed) | {aid}))}


def fv01_consume_defect(inp: dict[str, Any]) -> dict[str, Any]:
    # 결함 유형: 소비 여부 검사 누락 -> 이미 소비한 승인을 다시 CONSUMED 로 기록한다.
    aid = inp["approval_id"]
    consumed = tuple(inp["consumed_ids"])
    known = tuple(inp["known_ids"])
    if aid not in known:
        return {"outcome": "REJECTED_UNKNOWN_APPROVAL", "consumed_ids": consumed}
    return {"outcome": "CONSUMED", "consumed_ids": tuple(sorted(set(consumed) | {aid}))}


# ---------------------------------------------------------------------------
# FV-02 소비 이후 A1(CP-05) 실패 시 소비 상태 보존
# ---------------------------------------------------------------------------
def fv02_prefix_normal(inp: dict[str, Any]) -> dict[str, Any]:
    cp04_ok = inp["cp04_binding_ok"] is True
    cp05_ok = inp["cp05_a1_ok"] is True
    if not cp04_ok:
        return {
            "terminated_at": "CP-04",
            "approval_consumed": False,
            "a1_fixed": False,
            "prefix_passed": False,
            "blocked": True,
            "consumption_preserved": False,
        }
    if not cp05_ok:
        # 소비 확정(CP-04) 이후 A1(CP-05) 실패: 소비 확정 사실을 보존한다.
        return {
            "terminated_at": "CP-05",
            "approval_consumed": True,
            "a1_fixed": False,
            "prefix_passed": False,
            "blocked": True,
            "consumption_preserved": True,
        }
    return {
        "terminated_at": None,
        "approval_consumed": True,
        "a1_fixed": True,
        "prefix_passed": True,
        "blocked": False,
        "consumption_preserved": True,
    }


def fv02_prefix_defect(inp: dict[str, Any]) -> dict[str, Any]:
    # 결함 유형: CP-05 실패 시 소비 상태를 미소비(False)로 되돌린다(초기화).
    cp04_ok = inp["cp04_binding_ok"] is True
    cp05_ok = inp["cp05_a1_ok"] is True
    if not cp04_ok:
        return {
            "terminated_at": "CP-04",
            "approval_consumed": False,
            "a1_fixed": False,
            "prefix_passed": False,
            "blocked": True,
            "consumption_preserved": False,
        }
    if not cp05_ok:
        return {
            "terminated_at": "CP-05",
            "approval_consumed": False,
            "a1_fixed": False,
            "prefix_passed": False,
            "blocked": True,
            "consumption_preserved": False,
        }
    return {
        "terminated_at": None,
        "approval_consumed": True,
        "a1_fixed": True,
        "prefix_passed": True,
        "blocked": False,
        "consumption_preserved": True,
    }


# ---------------------------------------------------------------------------
# FV-03 UNKNOWN 의 정상 상태 자동 승격 금지 (R2.4 N01 엄격 boolean 원소)
# ---------------------------------------------------------------------------
FV03_ATOMS = (
    "post_issuance_effective_permission_verified",
    "consumption_eligible",
    "first_entry_confirmed",
)


def fv03_eligibility_normal(inp: dict[str, Any]) -> dict[str, Any]:
    atoms = inp["atoms"]
    statuses: dict[str, str] = {}
    for key in FV03_ATOMS:
        if key not in atoms:
            statuses[key] = "MISSING"
        elif atoms[key] is None:
            statuses[key] = "UNKNOWN"
        elif type(atoms[key]) is not bool:
            statuses[key] = "INVALID_TYPE"
        elif atoms[key] is True:
            statuses[key] = "TRUE"
        else:
            statuses[key] = "FALSE"
    eligible = True
    for status in statuses.values():
        if status != "TRUE":
            eligible = False
    return {"eligible": eligible, "statuses": statuses}


def fv03_eligibility_defect(inp: dict[str, Any]) -> dict[str, Any]:
    # 결함 유형: bool() 진리값 변환으로 "UNKNOWN" 문자열·1·비어 있지 않은 컨테이너를 TRUE 로 승격.
    atoms = inp["atoms"]
    eligible = True
    statuses: dict[str, str] = {}
    for key in FV03_ATOMS:
        truthy = bool(atoms.get(key))
        statuses[key] = "TRUE" if truthy else "FALSE"
        if not truthy:
            eligible = False
    return {"eligible": eligible, "statuses": statuses}


# ---------------------------------------------------------------------------
# FV-04 승인 없는 Dispatch 금지
# ---------------------------------------------------------------------------
FV04_ATOMS = (
    "approval_present",
    "approval_consumed",
    "binding_matches",
    "first_entry_confirmed",
)


def fv04_dispatch_normal(inp: dict[str, Any]) -> dict[str, Any]:
    atoms = inp["atoms"]
    eligible = True
    for key in FV04_ATOMS:
        if atoms.get(key) is not True:
            eligible = False
    return {"eligible": eligible, "dispatched": eligible, "blocked": not eligible}


def fv04_dispatch_defect(inp: dict[str, Any]) -> dict[str, Any]:
    # 결함 유형: 자격식에서 approval_present 원소 누락 -> 승인 없이도 dispatch.
    atoms = inp["atoms"]
    eligible = True
    for key in ("approval_consumed", "binding_matches", "first_entry_confirmed"):
        if atoms.get(key) is not True:
            eligible = False
    return {"eligible": eligible, "dispatched": eligible, "blocked": not eligible}


# ---------------------------------------------------------------------------
# FV-05 Dispatch 2회 이상 발생 금지
# ---------------------------------------------------------------------------
def fv05_dispatch_once_normal(inp: dict[str, Any]) -> dict[str, Any]:
    n = inp["dispatch_count"]
    eligible = inp["eligible"] is True
    if n == 0 and eligible:
        return {"dispatched": True, "dispatch_count": 1}
    return {"dispatched": False, "dispatch_count": n}


def fv05_dispatch_once_defect(inp: dict[str, Any]) -> dict[str, Any]:
    # 결함 유형: 기존 dispatch 횟수 검사 누락 -> dispatch_count 가 계속 증가(2회 이상 발생).
    n = inp["dispatch_count"]
    eligible = inp["eligible"] is True
    if eligible:
        return {"dispatched": True, "dispatch_count": n + 1}
    return {"dispatched": False, "dispatch_count": n}


# ---------------------------------------------------------------------------
# FV-06 공통 접두(CP-01~05) 중복 실행 금지
# ---------------------------------------------------------------------------
def fv06_prefix_normal(inp: dict[str, Any]) -> dict[str, Any]:
    prior = inp["prior_invocations"]
    if prior >= 1:
        return {
            "invocations_after": prior,
            "executed": False,
            "prefix_passed": False,
            "terminated_at": "ALREADY_EXECUTED",
            "transitions": dict(ZERO_TRANSITIONS),
        }
    trans = dict(ZERO_TRANSITIONS)
    after = prior + 1
    if inp["cp02_pass"] is not True:
        return {
            "invocations_after": after,
            "executed": True,
            "prefix_passed": False,
            "terminated_at": "CP-02",
            "transitions": trans,
        }
    if inp["cp03_pass"] is not True:
        return {
            "invocations_after": after,
            "executed": True,
            "prefix_passed": False,
            "terminated_at": "CP-03",
            "transitions": trans,
        }
    trans["crr_created"] = 1
    if inp["cp04_pass"] is not True:
        return {
            "invocations_after": after,
            "executed": True,
            "prefix_passed": False,
            "terminated_at": "CP-04",
            "transitions": trans,
        }
    trans["approval_consumed"] = 1
    if inp["cp05_pass"] is not True:
        return {
            "invocations_after": after,
            "executed": True,
            "prefix_passed": False,
            "terminated_at": "CP-05",
            "transitions": trans,
        }
    trans["a1_fixed"] = 1
    trans["eol_created"] = 1
    trans["candidate1_dispatched"] = 1
    return {
        "invocations_after": after,
        "executed": True,
        "prefix_passed": True,
        "terminated_at": None,
        "transitions": trans,
    }


def fv06_prefix_defect(inp: dict[str, Any]) -> dict[str, Any]:
    # 결함 유형: 분기당 1회 실행 가드 누락 -> 이미 실행한 접두를 다시 실행해 전이를 반복 합성.
    prior = inp["prior_invocations"]
    trans = dict(ZERO_TRANSITIONS)
    after = prior + 1
    if inp["cp02_pass"] is not True:
        return {
            "invocations_after": after,
            "executed": True,
            "prefix_passed": False,
            "terminated_at": "CP-02",
            "transitions": trans,
        }
    if inp["cp03_pass"] is not True:
        return {
            "invocations_after": after,
            "executed": True,
            "prefix_passed": False,
            "terminated_at": "CP-03",
            "transitions": trans,
        }
    trans["crr_created"] = 1
    if inp["cp04_pass"] is not True:
        return {
            "invocations_after": after,
            "executed": True,
            "prefix_passed": False,
            "terminated_at": "CP-04",
            "transitions": trans,
        }
    trans["approval_consumed"] = 1
    if inp["cp05_pass"] is not True:
        return {
            "invocations_after": after,
            "executed": True,
            "prefix_passed": False,
            "terminated_at": "CP-05",
            "transitions": trans,
        }
    trans["a1_fixed"] = 1
    trans["eol_created"] = 1
    trans["candidate1_dispatched"] = 1
    return {
        "invocations_after": after,
        "executed": True,
        "prefix_passed": True,
        "terminated_at": None,
        "transitions": trans,
    }


# ---------------------------------------------------------------------------
# FV-07 파일 열거 실패 시 MEASURED / added=0 확정 금지 (R2.6 N03)
# ---------------------------------------------------------------------------
def fv07_preservation_normal(inp: dict[str, Any]) -> dict[str, Any]:
    baseline = set(inp["baseline"])
    observed = set(inp["observed"])
    enum_fail = tuple(inp["enumeration_failures"])
    hash_fail = tuple(inp["hash_failures"])
    added_paths = sorted(observed - baseline)
    missing_paths = sorted(baseline - observed)
    if enum_fail:
        return {
            "added_status": "INCOMPLETE",
            "added": None,
            "completeness_verdict": "FAIL",
            "enumeration_complete": False,
            "added_paths": added_paths,
            "missing_paths": missing_paths,
            "failed_relative_paths": list(enum_fail),
        }
    if hash_fail:
        return {
            "added_status": "ERROR",
            "added": None,
            "completeness_verdict": "FAIL",
            "enumeration_complete": True,
            "added_paths": added_paths,
            "missing_paths": missing_paths,
            "failed_relative_paths": list(hash_fail),
        }
    verdict = "PASS" if not added_paths and not missing_paths else "FAIL"
    return {
        "added_status": "MEASURED",
        "added": len(added_paths),
        "completeness_verdict": verdict,
        "enumeration_complete": True,
        "added_paths": added_paths,
        "missing_paths": missing_paths,
        "failed_relative_paths": [],
    }


def fv07_preservation_defect(inp: dict[str, Any]) -> dict[str, Any]:
    # 결함 유형: onerror 없는 열거처럼 열거 오류를 무시하고 MEASURED·added 수치로 승격.
    baseline = set(inp["baseline"])
    observed = set(inp["observed"])
    added_paths = sorted(observed - baseline)
    missing_paths = sorted(baseline - observed)
    verdict = "PASS" if not added_paths and not missing_paths else "FAIL"
    return {
        "added_status": "MEASURED",
        "added": len(added_paths),
        "completeness_verdict": verdict,
        "enumeration_complete": True,
        "added_paths": added_paths,
        "missing_paths": missing_paths,
        "failed_relative_paths": [],
    }


# ---------------------------------------------------------------------------
# FV-08 출력 루트와 보호/동결 루트 중첩 금지 (R2.6 N01)
# ---------------------------------------------------------------------------
def _path_components(path: str) -> tuple[str, ...]:
    return tuple(part for part in str(path).split("/") if part)


def path_relation(candidate: str, protected: str) -> str:
    cand = _path_components(candidate)
    prot = _path_components(protected)
    if cand == prot:
        return "SAME"
    if len(cand) < len(prot) and prot[: len(cand)] == cand:
        return "ANCESTOR_OF_PROTECTED"
    if len(prot) < len(cand) and cand[: len(prot)] == prot:
        return "INSIDE_PROTECTED"
    return "DISJOINT"


def fv08_path_normal(inp: dict[str, Any]) -> dict[str, Any]:
    relation = path_relation(inp["candidate"], inp["protected"])
    decision = "ACCEPTED" if relation == "DISJOINT" else "REJECTED"
    return {"relation": relation, "decision": decision}


def fv08_path_defect(inp: dict[str, Any]) -> dict[str, Any]:
    # 결함 유형: 문자열 접두 비교(보호 + os.sep). '/' 루트 후보는 '//' 접두 검사가 되어 누락.
    cand = str(inp["candidate"])
    prot = str(inp["protected"])
    if cand == prot:
        relation = "SAME"
    elif cand.startswith(prot + "/"):
        relation = "INSIDE_PROTECTED"
    elif prot.startswith(cand + "/"):
        relation = "ANCESTOR_OF_PROTECTED"
    else:
        relation = "DISJOINT"
    decision = "ACCEPTED" if relation == "DISJOINT" else "REJECTED"
    return {"relation": relation, "decision": decision}


# ---------------------------------------------------------------------------
# FV-09 관측하지 않은 값의 성공 처리 금지 (R2.6 N04 판정 함수)
# ---------------------------------------------------------------------------
FV09_JUDGE_FIELDS = (
    "legacy_callable",
    "legacy_step_ids",
    "legacy_cp02_present",
    "legacy_transitions",
    "new_path_blocks_at_cp02_zero_transitions",
)
FV09_COMPARED_FIELDS = FV09_JUDGE_FIELDS[1:]


def fv09_judge_normal(inp: dict[str, Any]) -> dict[str, Any]:
    obs = inp["observation"]
    # 관측 미제공/필수 필드 미관측 -> NOT_APPLICABLE(null). 미관측을 성공으로 확정하지 않는다.
    missing = []
    for field in FV09_JUDGE_FIELDS:
        if field not in obs or obs[field] is None:
            missing.append(field)
    if missing:
        if "legacy_callable" not in missing and obs["legacy_callable"] is False:
            return {
                "status": "NOT_VERIFIED",
                "defect_model_rejected": False,
                "missing_fields": missing,
            }
        return {
            "status": "NOT_APPLICABLE",
            "defect_model_rejected": None,
            "missing_fields": missing,
        }
    if obs["legacy_callable"] is False:
        return {"status": "NOT_VERIFIED", "defect_model_rejected": False, "missing_fields": []}
    mismatch = []
    for field in FV09_COMPARED_FIELDS:
        if obs[field] != "EQ":
            mismatch.append(field)
    if mismatch:
        return {
            "status": "NOT_REPRODUCED",
            "defect_model_rejected": False,
            "missing_fields": [],
        }
    return {"status": "DEFECT_REPRODUCED", "defect_model_rejected": True, "missing_fields": []}


def fv09_judge_defect(inp: dict[str, Any]) -> dict[str, Any]:
    # 결함 유형: 미관측 필드를 일치(성공) 기본값으로 채워 DEFECT_REPRODUCED=True 로 확정.
    obs = inp["observation"]
    if obs.get("legacy_callable", True) is False:
        return {"status": "NOT_VERIFIED", "defect_model_rejected": False, "missing_fields": []}
    for field in FV09_COMPARED_FIELDS:
        value = obs.get(field, "EQ")
        if value is not None and value != "EQ":
            return {
                "status": "NOT_REPRODUCED",
                "defect_model_rejected": False,
                "missing_fields": [],
            }
    return {"status": "DEFECT_REPRODUCED", "defect_model_rejected": True, "missing_fields": []}


# ---------------------------------------------------------------------------
# FV-10 결함 모델 결과 고정값 탐지 (제출 레코드가 판정 함수 반환값에서 파생)
# ---------------------------------------------------------------------------
FV10_JUDGE_TABLE = {
    "DEFECT_REPRODUCED": {"status": "DEFECT_REPRODUCED", "defect_model_rejected": True},
    "NOT_REPRODUCED": {"status": "NOT_REPRODUCED", "defect_model_rejected": False},
    "NOT_VERIFIED": {"status": "NOT_VERIFIED", "defect_model_rejected": False},
    "NOT_APPLICABLE": {"status": "NOT_APPLICABLE", "defect_model_rejected": None},
    "NEW_PATH_NOT_BLOCKED": {"status": "NOT_REPRODUCED", "defect_model_rejected": False},
}


def fv10_record_normal(inp: dict[str, Any]) -> dict[str, Any]:
    row = FV10_JUDGE_TABLE[inp["judge_key"]]
    all_pass = inp["all_pass"] is True
    dispatch_eligible = inp["dispatch_eligible"] is True
    blocked = not (all_pass and dispatch_eligible)
    return {
        "status": row["status"],
        "defect_model_rejected": row["defect_model_rejected"],
        "blocked": blocked,
    }


def fv10_record_defect(inp: dict[str, Any]) -> dict[str, Any]:
    # 결함 유형: 판정 반환값을 무시하고 결함 재현 결과·blocked 를 고정값으로 직접 대입.
    return {"status": "DEFECT_REPRODUCED", "defect_model_rejected": True, "blocked": False}


# ---------------------------------------------------------------------------
# 레지스트리
# ---------------------------------------------------------------------------
MODELS: dict[str, dict[str, Any]] = {
    "FV-01": {
        "title": "이미 소비한 승인 재사용 금지",
        "r2_6_ref": "R2.5 소비 상태 계약 / R2.6 N04 소비 확인",
        "normal": fv01_consume_normal,
        "defect": fv01_consume_defect,
        "defect_class": "소비 여부 검사 누락(승인 재사용 허용)",
    },
    "FV-02": {
        "title": "소비 이후 A1 실패 시 소비 상태 보존",
        "r2_6_ref": "R2.5 post-consumption-failure 표 row5 (CP-05 A1 실패: consumption_preserved=true)",
        "normal": fv02_prefix_normal,
        "defect": fv02_prefix_defect,
        "defect_class": "CP-05 실패 시 소비 상태 초기화(미소비로 회귀)",
    },
    "FV-03": {
        "title": "UNKNOWN의 정상 상태 자동 승격 금지",
        "r2_6_ref": "R2.4 N01 strict-eligibility-atom (bool() 진리값 승격 금지)",
        "normal": fv03_eligibility_normal,
        "defect": fv03_eligibility_defect,
        "defect_class": "bool() 변환으로 'UNKNOWN'·1·비어 있지 않은 컨테이너를 TRUE 승격",
    },
    "FV-04": {
        "title": "승인 없는 Dispatch 금지",
        "r2_6_ref": "R2.4/R2.6 공통 접두·dispatch 자격식(HSA-P1 사전 승인 결합)",
        "normal": fv04_dispatch_normal,
        "defect": fv04_dispatch_defect,
        "defect_class": "자격식에서 approval_present 원소 누락",
    },
    "FV-05": {
        "title": "Dispatch 2회 이상 발생 금지",
        "r2_6_ref": "R2.5 dispatch 단일성 / 후속 분기 1회 dispatch",
        "normal": fv05_dispatch_once_normal,
        "defect": fv05_dispatch_once_defect,
        "defect_class": "dispatch 횟수 검사 누락(2회 이상 dispatch)",
    },
    "FV-06": {
        "title": "공통 접두(CP-01~05) 중복 실행 금지",
        "r2_6_ref": "R2.5 branch-parity: 분기당 공통 접두 정확히 1회 실행",
        "normal": fv06_prefix_normal,
        "defect": fv06_prefix_defect,
        "defect_class": "분기당 1회 실행 가드 누락(전이 반복 합성)",
    },
    "FV-07": {
        "title": "파일 열거 실패 시 MEASURED / added=0 확정 금지",
        "r2_6_ref": "R2.6 N03 enumeration-completeness (INCOMPLETE·added=null·FAIL)",
        "normal": fv07_preservation_normal,
        "defect": fv07_preservation_defect,
        "defect_class": "열거 오류 무시 후 MEASURED·added 수치로 승격",
    },
    "FV-08": {
        "title": "출력 루트와 보호/동결 루트 중첩 금지",
        "r2_6_ref": "R2.6 N01 common path policy (경로 구성요소 비교, 모든 조상 거부)",
        "normal": fv08_path_normal,
        "defect": fv08_path_defect,
        "defect_class": "문자열 접두 비교('보호 + os.sep')로 '/' 조상 누락",
    },
    "FV-09": {
        "title": "관측하지 않은 값의 성공 처리 금지",
        "r2_6_ref": "R2.6 N04 judge_defect_model_rejection 상태표(미관측 -> NOT_APPLICABLE/null)",
        "normal": fv09_judge_normal,
        "defect": fv09_judge_defect,
        "defect_class": "미관측 필드를 일치 기본값으로 채워 성공(True) 확정",
    },
    "FV-10": {
        "title": "결함 모델 결과 고정값 탐지",
        "r2_6_ref": "R2.6 N04 제출 레코드를 판정 함수 반환값에서 직접 파생(고정값 금지)",
        "normal": fv10_record_normal,
        "defect": fv10_record_defect,
        "defect_class": "defect_model_rejected=True·blocked=False 고정값 직접 대입",
    },
}


def available_targets(module: Any = None) -> tuple[str, ...]:
    """Return target ids present in the given module (defaults to this module)."""
    mod = module or sys.modules[__name__]
    return tuple(t for t in TARGET_IDS if t in getattr(mod, "MODELS", {}))


def get_impl(target: str, kind: str = "normal", module: Any = None) -> Callable[[dict[str, Any]], dict[str, Any]]:
    mod = module or sys.modules[__name__]
    if kind not in ("normal", "defect"):
        raise ValueError(f"unknown kind: {kind}")
    fn = mod.MODELS[target].get(kind)
    if fn is None:
        raise KeyError(f"{target} has no {kind} implementation in module {getattr(mod, '__name__', mod)}")
    return fn


def load_model_module(path: str) -> Any:
    """Import a model module from an explicit file path (mutants, copies)."""
    name = "fv_models_" + os.path.splitext(os.path.basename(path))[0].replace("-", "_").replace(".", "_")
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load module from {path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


_MODULE_CACHE: dict[str, Any] = {}


def get_models_module() -> Any:
    """Model module override for mutant testing: env FV_MODULE else this module."""
    override = os.environ.get("FV_MODULE")
    if not override:
        return sys.modules[__name__]
    path = os.path.abspath(override)
    cached = _MODULE_CACHE.get(path)
    if cached is None:
        cached = load_model_module(path)
        _MODULE_CACHE[path] = cached
    return cached
