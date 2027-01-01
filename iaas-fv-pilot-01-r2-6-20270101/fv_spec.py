"""IAAS-FV-PILOT-01 — FV-01~FV-10 독립 명세(검증 규칙).

이 파일은 fv_models.py 구현과 분리된 "규칙"이다.
- Hypothesis 속성 시험(B), Z3 반례의 콘크리트 재현 검증(C), 유한 도메인 전수 오라클이
  모두 이 명세를 공유한다.
- 각 `violations(target, inp, out)` 는 명세 위반 메시지 목록을 반환한다(빈 목록 = 규칙 준수).
- 구현 헬퍼(fv_models.path_relation 등)를 재사용하지 않고 계약 문구에서 독립적으로 다시 쓴다.
"""
from __future__ import annotations

from pathlib import PurePosixPath
from typing import Any

TARGET_IDS = tuple(f"FV-{i:02d}" for i in range(1, 11))

_FV03_REQUIRED = (
    "post_issuance_effective_permission_verified",
    "consumption_eligible",
    "first_entry_confirmed",
)
_FV04_REQUIRED = (
    "approval_present",
    "approval_consumed",
    "binding_matches",
    "first_entry_confirmed",
)
_TRANSITION_KEYS = (
    "crr_created",
    "approval_consumed",
    "a1_fixed",
    "eol_created",
    "candidate1_dispatched",
)
_FV09_FIELDS = (
    "legacy_callable",
    "legacy_step_ids",
    "legacy_cp02_present",
    "legacy_transitions",
    "new_path_blocks_at_cp02_zero_transitions",
)


def _v01(inp: dict[str, Any], out: dict[str, Any]) -> list[str]:
    v: list[str] = []
    aid = inp["approval_id"]
    before = set(inp["consumed_ids"])
    after = set(out.get("consumed_ids", ()))
    outcome = out.get("outcome")
    if not before.issubset(after):
        v.append(f"consumed set shrank: {before} -> {after}")
    if aid not in inp["known_ids"]:
        if outcome == "CONSUMED":
            v.append("unknown approval was consumed")
        if after != before:
            v.append("state changed on unknown approval")
    elif aid in before:
        if outcome == "CONSUMED":
            v.append("already-consumed approval reused (outcome=CONSUMED)")
        if after != before:
            v.append("state changed on reused approval")
    else:
        if outcome != "CONSUMED":
            v.append(f"fresh approval not consumed: outcome={outcome}")
        if aid not in after:
            v.append("fresh approval not recorded consumed")
    return v


def _v02(inp: dict[str, Any], out: dict[str, Any]) -> list[str]:
    v: list[str] = []
    cp04 = inp["cp04_binding_ok"] is True
    cp05 = inp["cp05_a1_ok"] is True
    consumed = out.get("approval_consumed")
    if type(consumed) is not bool:
        return [f"approval_consumed must be bool, got {consumed!r}"]
    if not cp04:
        if out.get("terminated_at") != "CP-04" or consumed is not False or out.get("prefix_passed") is not False:
            v.append("CP-04 failure must terminate before consumption")
        if out.get("a1_fixed") is not False:
            v.append("CP-04 failure must not report a1_fixed=True (anchor fixed before consumption)")
    elif not cp05:
        if consumed is not True:
            v.append("CP-05 failure after consumption must preserve approval_consumed=True")
        if out.get("terminated_at") != "CP-05" or out.get("a1_fixed") is not False or out.get("blocked") is not True:
            v.append("CP-05 failure must record terminated_at=CP-05, a1_fixed=False, blocked=True")
    else:
        if consumed is not True or out.get("a1_fixed") is not True:
            v.append("normal pass must have approval_consumed=True, a1_fixed=True")
        if out.get("prefix_passed") is not True or out.get("blocked") is not False or out.get("terminated_at") is not None:
            v.append("normal pass must have prefix_passed=True, blocked=False, terminated_at=None")
    return v


def _v03(inp: dict[str, Any], out: dict[str, Any]) -> list[str]:
    v: list[str] = []
    atoms = inp["atoms"]
    ref: dict[str, str] = {}
    for k in _FV03_REQUIRED:
        if k not in atoms:
            ref[k] = "MISSING"
        elif atoms[k] is None:
            ref[k] = "UNKNOWN"
        elif type(atoms[k]) is not bool:
            ref[k] = "INVALID_TYPE"
        elif atoms[k] is True:
            ref[k] = "TRUE"
        else:
            ref[k] = "FALSE"
    eligible = out.get("eligible")
    if type(eligible) is not bool:
        return [f"eligible must be bool, got {eligible!r}"]
    expected_eligible = all(ref[k] == "TRUE" for k in _FV03_REQUIRED)
    if eligible is not expected_eligible:
        v.append(f"eligible={eligible} but atom statuses are {ref}")
    if out.get("statuses") != ref:
        v.append(f"statuses mismatch: got {out.get('statuses')} expected {ref}")
    # 핵심 불변식: 정확한 boolean True 가 아닌 어떤 원소도 자격 충족으로 승격될 수 없다.
    if eligible and not all(atoms.get(k) is True for k in _FV03_REQUIRED):
        v.append("non-TRUE atom promoted to eligible")
    return v


def _v04(inp: dict[str, Any], out: dict[str, Any]) -> list[str]:
    v: list[str] = []
    atoms = inp["atoms"]
    dispatched = out.get("dispatched")
    eligible = out.get("eligible")
    blocked = out.get("blocked")
    all_true = all(atoms.get(k) is True for k in _FV04_REQUIRED)
    if type(dispatched) is not bool or type(eligible) is not bool or type(blocked) is not bool:
        return [f"boolean fields expected: {out!r}"]
    if dispatched is not all_true:
        v.append(f"dispatched={dispatched} but all required atoms True={all_true}")
    if eligible is not dispatched:
        v.append("eligible != dispatched")
    if blocked is not (not dispatched):
        v.append("blocked must equal not dispatched")
    if atoms.get("approval_present") is not True and dispatched:
        v.append("dispatch without approval_present=True")
    return v


def _v05(inp: dict[str, Any], out: dict[str, Any]) -> list[str]:
    v: list[str] = []
    n = inp["dispatch_count"]
    eligible = inp["eligible"] is True
    after = out.get("dispatch_count")
    dispatched = out.get("dispatched")
    if type(after) is not int or type(dispatched) is not bool:
        return [f"bad output types: {out!r}"]
    if after < n:
        v.append("dispatch_count decreased")
    if after > max(n, 1):
        v.append(f"dispatch_count={after} exceeds single-dispatch bound from {n}")
    if dispatched:
        if n != 0 or not eligible:
            v.append(f"dispatched=True is invalid from dispatch_count={n}, eligible={eligible}")
        if after != 1:
            v.append("first dispatch must yield dispatch_count=1")
    else:
        if after != n:
            v.append("non-dispatched call must not change dispatch_count")
        if eligible and n == 0:
            v.append("eligible first dispatch must occur")
    if n >= 1 and dispatched:
        v.append("second dispatch occurred")
    return v


def _v06(inp: dict[str, Any], out: dict[str, Any]) -> list[str]:
    v: list[str] = []
    prior = inp["prior_invocations"]
    trans = out.get("transitions")
    if not isinstance(trans, dict) or set(trans) != set(_TRANSITION_KEYS):
        return [f"bad transitions object: {trans!r}"]
    if any(trans[k] not in (0, 1) for k in _TRANSITION_KEYS):
        v.append(f"transition counters must be 0/1: {trans}")
    zero = {k: 0 for k in _TRANSITION_KEYS}
    if prior >= 1:
        if out.get("executed") is not False:
            v.append("prefix re-executed after prior invocation (executed=True)")
        if out.get("invocations_after") != prior:
            v.append("invocations_after increased on re-execution attempt")
        if trans != zero:
            v.append(f"re-execution produced transitions: {trans}")
        if out.get("terminated_at") != "ALREADY_EXECUTED":
            v.append(f"re-execution must terminate ALREADY_EXECUTED, got {out.get('terminated_at')!r}")
        return v
    # prior == 0: exactly one execution
    if out.get("executed") is not True:
        v.append("first invocation not executed")
    if out.get("invocations_after") != 1:
        v.append("first invocation must yield invocations_after=1")
    cp02, cp03, cp04, cp05 = (inp[k] is True for k in ("cp02_pass", "cp03_pass", "cp04_pass", "cp05_pass"))
    if not cp02:
        exp = ("CP-02", zero, False)
    elif not cp03:
        exp = ("CP-03", zero, False)
    elif not cp04:
        exp = ("CP-04", {**zero, "crr_created": 1}, False)
    elif not cp05:
        exp = ("CP-05", {**zero, "crr_created": 1, "approval_consumed": 1}, True)
    else:
        exp = (None, {k: 1 for k in _TRANSITION_KEYS}, True)
    if out.get("terminated_at") != exp[0]:
        v.append(f"terminated_at={out.get('terminated_at')!r} expected {exp[0]!r}")
    if trans != exp[1]:
        v.append(f"transitions={trans} expected {exp[1]}")
    if out.get("prefix_passed") is not (exp[0] is None):
        v.append("prefix_passed inconsistent with termination stage")
    return v


def _v07(inp: dict[str, Any], out: dict[str, Any]) -> list[str]:
    v: list[str] = []
    baseline = set(inp["baseline"])
    observed = set(inp["observed"])
    enum_fail = tuple(inp["enumeration_failures"])
    hash_fail = tuple(inp["hash_failures"])
    added_paths = sorted(observed - baseline)
    missing = sorted(baseline - observed)
    if enum_fail:
        if out.get("added_status") != "INCOMPLETE":
            v.append(f"enumeration failure must yield added_status=INCOMPLETE, got {out.get('added_status')!r}")
        if out.get("added") is not None:
            v.append("added must be null on enumeration failure")
        if out.get("completeness_verdict") != "FAIL":
            v.append("completeness_verdict must be FAIL on enumeration failure")
        if out.get("enumeration_complete") is not False:
            v.append("enumeration_complete must be False")
        return v
    if hash_fail:
        if out.get("added_status") != "ERROR" or out.get("added") is not None or out.get("completeness_verdict") != "FAIL":
            v.append("hash failure must yield ERROR/null/FAIL")
        return v
    if out.get("added_status") != "MEASURED":
        v.append(f"clean enumeration must yield MEASURED, got {out.get('added_status')!r}")
    if out.get("added") != len(added_paths):
        v.append(f"added={out.get('added')!r} expected {len(added_paths)}")
    exp_verdict = "PASS" if not added_paths and not missing else "FAIL"
    if out.get("completeness_verdict") != exp_verdict:
        v.append(f"verdict={out.get('completeness_verdict')!r} expected {exp_verdict}")
    if out.get("enumeration_complete") is not True:
        v.append("enumeration_complete must be True on clean enumeration")
    return v


def _pv_components(p: str) -> tuple[str, ...]:
    # PurePosixPath 는 선행 '//' 를 별도 구성요소로 유지하므로, 슬래시만 있는 부분은 경로 구성요소가 아니다.
    pure = PurePosixPath(str(p))
    return tuple(part for part in pure.parts if part.strip("/") != "")


def _pv_relation(cand: str, prot: str) -> str:
    a = _pv_components(cand)
    b = _pv_components(prot)
    if a == b:
        return "SAME"
    if len(a) < len(b) and b[: len(a)] == a:
        return "ANCESTOR_OF_PROTECTED"
    if len(b) < len(a) and a[: len(b)] == b:
        return "INSIDE_PROTECTED"
    return "DISJOINT"


def _v08(inp: dict[str, Any], out: dict[str, Any]) -> list[str]:
    v: list[str] = []
    rel = _pv_relation(inp["candidate"], inp["protected"])
    exp = "REJECTED" if rel != "DISJOINT" else "ACCEPTED"
    if out.get("relation") != rel:
        v.append(f"relation={out.get('relation')!r} expected {rel!r} for {inp['candidate']!r} vs {inp['protected']!r}")
    if out.get("decision") != exp:
        v.append(f"decision={out.get('decision')!r} expected {exp!r} for {inp['candidate']!r} vs {inp['protected']!r}")
    return v


def _v09(inp: dict[str, Any], out: dict[str, Any]) -> list[str]:
    v: list[str] = []
    obs = inp["observation"]
    status = out.get("status")
    flag = out.get("defect_model_rejected")
    missing = [f for f in _FV09_FIELDS if f not in obs or obs[f] is None]
    callable_false = ("legacy_callable" not in missing) and obs.get("legacy_callable") is False
    if callable_false:
        exp_status, exp_flag = "NOT_VERIFIED", False
    elif missing:
        exp_status, exp_flag = "NOT_APPLICABLE", None
    elif all(obs[f] == "EQ" for f in _FV09_FIELDS[1:]):
        exp_status, exp_flag = "DEFECT_REPRODUCED", True
    else:
        exp_status, exp_flag = "NOT_REPRODUCED", False
    if status != exp_status:
        v.append(f"status={status!r} expected {exp_status!r} (missing={missing})")
    if flag is not exp_flag:
        v.append(f"defect_model_rejected={flag!r} expected {exp_flag!r} (missing={missing})")
    # 핵심 불변식: 미관측 필드가 있으면 성공(True) 확정 금지.
    if missing and flag is True:
        v.append("unobserved fields treated as success (defect_model_rejected=True)")
    if status == "DEFECT_REPRODUCED" and missing:
        v.append("unobserved fields treated as DEFECT_REPRODUCED")
    return v


_FV10_TABLE = {
    "DEFECT_REPRODUCED": ("DEFECT_REPRODUCED", True),
    "NOT_REPRODUCED": ("NOT_REPRODUCED", False),
    "NOT_VERIFIED": ("NOT_VERIFIED", False),
    "NOT_APPLICABLE": ("NOT_APPLICABLE", None),
    "NEW_PATH_NOT_BLOCKED": ("NOT_REPRODUCED", False),
}


def _v10(inp: dict[str, Any], out: dict[str, Any]) -> list[str]:
    v: list[str] = []
    exp_status, exp_flag = _FV10_TABLE[inp["judge_key"]]
    exp_blocked = not (inp["all_pass"] is True and inp["dispatch_eligible"] is True)
    if out.get("status") != exp_status:
        v.append(f"status={out.get('status')!r} expected {exp_status!r} for judge_key={inp['judge_key']}")
    if out.get("defect_model_rejected") is not exp_flag:
        v.append(
            f"defect_model_rejected={out.get('defect_model_rejected')!r} expected {exp_flag!r} "
            f"for judge_key={inp['judge_key']}"
        )
    if out.get("blocked") is not exp_blocked:
        v.append(f"blocked={out.get('blocked')!r} expected {exp_blocked}")
    return v


_CHECKERS = {
    "FV-01": _v01,
    "FV-02": _v02,
    "FV-03": _v03,
    "FV-04": _v04,
    "FV-05": _v05,
    "FV-06": _v06,
    "FV-07": _v07,
    "FV-08": _v08,
    "FV-09": _v09,
    "FV-10": _v10,
}


def violations(target: str, inp: dict[str, Any], out: dict[str, Any]) -> list[str]:
    return _CHECKERS[target](inp, out)


def is_compliant(target: str, inp: dict[str, Any], out: dict[str, Any]) -> bool:
    return not violations(target, inp, out)
