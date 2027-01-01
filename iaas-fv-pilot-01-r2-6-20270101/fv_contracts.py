"""IAAS-FV-PILOT-01 — E 시험군: CrossHair + icontract 계약 래퍼.

각 FV 대상의 정상/결함 모델을 원시 타입 인자로 감싸고, 독립 명세(fv_spec)를
icontract `ensure` 사후조건으로 부착한다. CrossHair 는 이 계약을 기호 실행으로 검사한다.

- 정상 래퍼: 오류(반례) 0 이 기대값.
- 결함 래퍼: CrossHair 가 계약 위반 호출을 찾아내야 한다.

주의: CrossHair 는 실제 파이썬 코드(fv_models)를 직접 분석한다(Z3 처럼 별도 부호화 없음).
"""
from __future__ import annotations

import icontract

import fv_models
import fv_spec

_FV03_VALUES = (True, False, None, "UNKNOWN", "false", "true", 1, 0, [], [True], {"ok": True})
_FV03_KEYS = (
    "post_issuance_effective_permission_verified",
    "consumption_eligible",
    "first_entry_confirmed",
)
_FV04_VALUES = (True, False, None, "true", 1)
_FV04_KEYS = ("approval_present", "approval_consumed", "binding_matches", "first_entry_confirmed")
_FV09_FIELDS = (
    "legacy_callable",
    "legacy_step_ids",
    "legacy_cp02_present",
    "legacy_transitions",
    "new_path_blocks_at_cp02_zero_transitions",
)


def _fv03_atoms(c0: int, c1: int, c2: int) -> dict:
    atoms: dict = {}
    for key, cls in zip(_FV03_KEYS, (c0, c1, c2)):
        if cls != 11:
            atoms[key] = _FV03_VALUES[cls]
    return atoms


def _fv04_atoms(c0: int, c1: int, c2: int, c3: int) -> dict:
    atoms: dict = {}
    for key, cls in zip(_FV04_KEYS, (c0, c1, c2, c3)):
        if cls != 5:
            atoms[key] = _FV04_VALUES[cls]
    return atoms


def _fv09_obs(cc: int, f0: int, f1: int, f2: int, f3: int) -> dict:
    obs: dict = {}
    if cc == 1:
        obs["legacy_callable"] = None
    elif cc == 2:
        obs["legacy_callable"] = True
    elif cc == 3:
        obs["legacy_callable"] = False
    for name, cls in zip(_FV09_FIELDS[1:], (f0, f1, f2, f3)):
        if cls == 1:
            obs[name] = None
        elif cls == 2:
            obs[name] = "EQ"
        elif cls == 3:
            obs[name] = "NEQ"
    return obs


_FV10_KEYS = ("DEFECT_REPRODUCED", "NOT_REPRODUCED", "NOT_VERIFIED", "NOT_APPLICABLE", "NEW_PATH_NOT_BLOCKED")


# ---------------------------------------------------------------------------
# FV-01
# ---------------------------------------------------------------------------
def _fv01_inp(aid: int, kA: bool, kB: bool, cA: bool, cB: bool) -> dict:
    known = tuple(x for x, f in zip(("A", "B"), (kA, kB)) if f)
    consumed = tuple(x for x, f in zip(("A", "B"), (cA, cB)) if f)
    return {"approval_id": ("A", "B", "C")[aid], "known_ids": known, "consumed_ids": consumed}


@icontract.require(lambda aid, kA, kB, cA, cB: 0 <= aid <= 2)
@icontract.ensure(lambda aid, kA, kB, cA, cB, result: fv_spec.is_compliant("FV-01", _fv01_inp(aid, kA, kB, cA, cB), result))
def fv01_normal(aid: int, kA: bool, kB: bool, cA: bool, cB: bool) -> dict:
    return fv_models.fv01_consume_normal(_fv01_inp(aid, kA, kB, cA, cB))


@icontract.require(lambda aid, kA, kB, cA, cB: 0 <= aid <= 2)
@icontract.ensure(lambda aid, kA, kB, cA, cB, result: fv_spec.is_compliant("FV-01", _fv01_inp(aid, kA, kB, cA, cB), result))
def fv01_defect(aid: int, kA: bool, kB: bool, cA: bool, cB: bool) -> dict:
    return fv_models.fv01_consume_defect(_fv01_inp(aid, kA, kB, cA, cB))


# ---------------------------------------------------------------------------
# FV-02
# ---------------------------------------------------------------------------
@icontract.ensure(lambda cp04, cp05, result: fv_spec.is_compliant("FV-02", {"cp04_binding_ok": cp04, "cp05_a1_ok": cp05}, result))
def fv02_normal(cp04: bool, cp05: bool) -> dict:
    return fv_models.fv02_prefix_normal({"cp04_binding_ok": cp04, "cp05_a1_ok": cp05})


@icontract.ensure(lambda cp04, cp05, result: fv_spec.is_compliant("FV-02", {"cp04_binding_ok": cp04, "cp05_a1_ok": cp05}, result))
def fv02_defect(cp04: bool, cp05: bool) -> dict:
    return fv_models.fv02_prefix_defect({"cp04_binding_ok": cp04, "cp05_a1_ok": cp05})


# ---------------------------------------------------------------------------
# FV-03
# ---------------------------------------------------------------------------
@icontract.require(lambda c0, c1, c2: 0 <= c0 <= 11 and 0 <= c1 <= 11 and 0 <= c2 <= 11)
@icontract.ensure(lambda c0, c1, c2, result: fv_spec.is_compliant("FV-03", {"atoms": _fv03_atoms(c0, c1, c2)}, result))
def fv03_normal(c0: int, c1: int, c2: int) -> dict:
    return fv_models.fv03_eligibility_normal({"atoms": _fv03_atoms(c0, c1, c2)})


@icontract.require(lambda c0, c1, c2: 0 <= c0 <= 11 and 0 <= c1 <= 11 and 0 <= c2 <= 11)
@icontract.ensure(lambda c0, c1, c2, result: fv_spec.is_compliant("FV-03", {"atoms": _fv03_atoms(c0, c1, c2)}, result))
def fv03_defect(c0: int, c1: int, c2: int) -> dict:
    return fv_models.fv03_eligibility_defect({"atoms": _fv03_atoms(c0, c1, c2)})


# ---------------------------------------------------------------------------
# FV-04
# ---------------------------------------------------------------------------
@icontract.require(lambda c0, c1, c2, c3: 0 <= c0 <= 5 and 0 <= c1 <= 5 and 0 <= c2 <= 5 and 0 <= c3 <= 5)
@icontract.ensure(lambda c0, c1, c2, c3, result: fv_spec.is_compliant("FV-04", {"atoms": _fv04_atoms(c0, c1, c2, c3)}, result))
def fv04_normal(c0: int, c1: int, c2: int, c3: int) -> dict:
    return fv_models.fv04_dispatch_normal({"atoms": _fv04_atoms(c0, c1, c2, c3)})


@icontract.require(lambda c0, c1, c2, c3: 0 <= c0 <= 5 and 0 <= c1 <= 5 and 0 <= c2 <= 5 and 0 <= c3 <= 5)
@icontract.ensure(lambda c0, c1, c2, c3, result: fv_spec.is_compliant("FV-04", {"atoms": _fv04_atoms(c0, c1, c2, c3)}, result))
def fv04_defect(c0: int, c1: int, c2: int, c3: int) -> dict:
    return fv_models.fv04_dispatch_defect({"atoms": _fv04_atoms(c0, c1, c2, c3)})


# ---------------------------------------------------------------------------
# FV-05
# ---------------------------------------------------------------------------
@icontract.require(lambda n, eligible: 0 <= n <= 5)
@icontract.ensure(lambda n, eligible, result: fv_spec.is_compliant("FV-05", {"dispatch_count": n, "eligible": eligible}, result))
def fv05_normal(n: int, eligible: bool) -> dict:
    return fv_models.fv05_dispatch_once_normal({"dispatch_count": n, "eligible": eligible})


@icontract.require(lambda n, eligible: 0 <= n <= 5)
@icontract.ensure(lambda n, eligible, result: fv_spec.is_compliant("FV-05", {"dispatch_count": n, "eligible": eligible}, result))
def fv05_defect(n: int, eligible: bool) -> dict:
    return fv_models.fv05_dispatch_once_defect({"dispatch_count": n, "eligible": eligible})


# ---------------------------------------------------------------------------
# FV-06
# ---------------------------------------------------------------------------
def _fv06_inp(prior: int, c2: bool, c3: bool, c4: bool, c5: bool) -> dict:
    return {"prior_invocations": prior, "cp02_pass": c2, "cp03_pass": c3, "cp04_pass": c4, "cp05_pass": c5}


@icontract.require(lambda prior, c2, c3, c4, c5: 0 <= prior <= 3)
@icontract.ensure(lambda prior, c2, c3, c4, c5, result: fv_spec.is_compliant("FV-06", _fv06_inp(prior, c2, c3, c4, c5), result))
def fv06_normal(prior: int, c2: bool, c3: bool, c4: bool, c5: bool) -> dict:
    return fv_models.fv06_prefix_normal(_fv06_inp(prior, c2, c3, c4, c5))


@icontract.require(lambda prior, c2, c3, c4, c5: 0 <= prior <= 3)
@icontract.ensure(lambda prior, c2, c3, c4, c5, result: fv_spec.is_compliant("FV-06", _fv06_inp(prior, c2, c3, c4, c5), result))
def fv06_defect(prior: int, c2: bool, c3: bool, c4: bool, c5: bool) -> dict:
    return fv_models.fv06_prefix_defect(_fv06_inp(prior, c2, c3, c4, c5))


# ---------------------------------------------------------------------------
# FV-07
# ---------------------------------------------------------------------------
def _fv07_inp(b0: bool, b1: bool, o0: bool, o1: bool, e: bool, h: bool) -> dict:
    paths = ("scopeA/a", "scopeA/sub/newdir")
    baseline = tuple(p for p, f in zip(paths, (b0, b1)) if f)
    observed = tuple(p for p, f in zip(paths, (o0, o1)) if f)
    return {
        "baseline": baseline,
        "observed": observed,
        "enumeration_failures": ("scopeA/sub/err",) if e else (),
        "hash_failures": baseline if h else (),
    }


@icontract.ensure(lambda b0, b1, o0, o1, e, h, result: fv_spec.is_compliant("FV-07", _fv07_inp(b0, b1, o0, o1, e, h), result))
def fv07_normal(b0: bool, b1: bool, o0: bool, o1: bool, e: bool, h: bool) -> dict:
    return fv_models.fv07_preservation_normal(_fv07_inp(b0, b1, o0, o1, e, h))


@icontract.ensure(lambda b0, b1, o0, o1, e, h, result: fv_spec.is_compliant("FV-07", _fv07_inp(b0, b1, o0, o1, e, h), result))
def fv07_defect(b0: bool, b1: bool, o0: bool, o1: bool, e: bool, h: bool) -> dict:
    return fv_models.fv07_preservation_defect(_fv07_inp(b0, b1, o0, o1, e, h))


# ---------------------------------------------------------------------------
# FV-08
# ---------------------------------------------------------------------------
def _fv08_abs_ok(candidate: str, protected: str) -> bool:
    # 경로 정책 도메인: 절대 경로이며 '.' 구성요소를 쓰지 않는다(OS 정규화된 경로).
    return (
        candidate.startswith("/")
        and protected.startswith("/")
        and "." not in candidate.split("/")
        and "." not in protected.split("/")
    )


@icontract.require(_fv08_abs_ok)
@icontract.ensure(lambda candidate, protected, result: fv_spec.is_compliant("FV-08", {"candidate": candidate, "protected": protected}, result))
def fv08_normal(candidate: str, protected: str) -> dict:
    return fv_models.fv08_path_normal({"candidate": candidate, "protected": protected})


@icontract.require(_fv08_abs_ok)
@icontract.ensure(lambda candidate, protected, result: fv_spec.is_compliant("FV-08", {"candidate": candidate, "protected": protected}, result))
def fv08_defect(candidate: str, protected: str) -> dict:
    return fv_models.fv08_path_defect({"candidate": candidate, "protected": protected})


# ---------------------------------------------------------------------------
# FV-09
# ---------------------------------------------------------------------------
@icontract.require(lambda cc, f0, f1, f2, f3: 0 <= cc <= 3 and 0 <= f0 <= 3 and 0 <= f1 <= 3 and 0 <= f2 <= 3 and 0 <= f3 <= 3)
@icontract.ensure(lambda cc, f0, f1, f2, f3, result: fv_spec.is_compliant("FV-09", {"observation": _fv09_obs(cc, f0, f1, f2, f3)}, result))
def fv09_normal(cc: int, f0: int, f1: int, f2: int, f3: int) -> dict:
    return fv_models.fv09_judge_normal({"observation": _fv09_obs(cc, f0, f1, f2, f3)})


@icontract.require(lambda cc, f0, f1, f2, f3: 0 <= cc <= 3 and 0 <= f0 <= 3 and 0 <= f1 <= 3 and 0 <= f2 <= 3 and 0 <= f3 <= 3)
@icontract.ensure(lambda cc, f0, f1, f2, f3, result: fv_spec.is_compliant("FV-09", {"observation": _fv09_obs(cc, f0, f1, f2, f3)}, result))
def fv09_defect(cc: int, f0: int, f1: int, f2: int, f3: int) -> dict:
    return fv_models.fv09_judge_defect({"observation": _fv09_obs(cc, f0, f1, f2, f3)})


# ---------------------------------------------------------------------------
# FV-10
# ---------------------------------------------------------------------------
def _fv10_inp(key: int, all_pass: bool, eligible: bool) -> dict:
    return {"judge_key": _FV10_KEYS[key], "all_pass": all_pass, "dispatch_eligible": eligible}


@icontract.require(lambda key, all_pass, eligible: 0 <= key <= 4)
@icontract.ensure(lambda key, all_pass, eligible, result: fv_spec.is_compliant("FV-10", _fv10_inp(key, all_pass, eligible), result))
def fv10_normal(key: int, all_pass: bool, eligible: bool) -> dict:
    return fv_models.fv10_record_normal(_fv10_inp(key, all_pass, eligible))


@icontract.require(lambda key, all_pass, eligible: 0 <= key <= 4)
@icontract.ensure(lambda key, all_pass, eligible, result: fv_spec.is_compliant("FV-10", _fv10_inp(key, all_pass, eligible), result))
def fv10_defect(key: int, all_pass: bool, eligible: bool) -> dict:
    return fv_models.fv10_record_defect(_fv10_inp(key, all_pass, eligible))
