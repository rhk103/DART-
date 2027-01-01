"""IAAS-FV-PILOT-01 — FV-01~FV-10 입력 도메인.

두 가지를 제공한다.
1. `finite_domain(target)` — 조그마한 유한 입력 도메인 전체 목록.
   유한 도메인 전수 오라클(C 동치 검사기)과 Z3 모델의 입력 우주를 정의하는 데 쓴다.
2. `hypothesis_strategy(target)` — Hypothesis 가 탐색할 입력 전략(더 넓은 공간).

두 함수 모두 fv_models 구현에 의존하지 않는다(입력만 만든다).
"""
from __future__ import annotations

import itertools
from typing import Any

FV03_VALUES = (True, False, None, "UNKNOWN", "false", "true", 1, 0, [], [True], {"ok": True})
FV04_VALUES = (True, False, None, "true", 1)


def _masks(items: tuple[str, ...]):
    for r in range(len(items) + 1):
        for combo in itertools.combinations(items, r):
            yield combo


# ---------------------------------------------------------------------------
# FV-01
# ---------------------------------------------------------------------------
def finite_fv01() -> list[dict[str, Any]]:
    out = []
    known = ("A", "B")
    for consumed in _masks(("A", "B")):
        for aid in ("A", "B", "C"):
            out.append({"approval_id": aid, "known_ids": known, "consumed_ids": consumed})
    return out


# ---------------------------------------------------------------------------
# FV-02
# ---------------------------------------------------------------------------
def finite_fv02() -> list[dict[str, Any]]:
    return [
        {"cp04_binding_ok": a, "cp05_a1_ok": b}
        for a in (True, False)
        for b in (True, False)
    ]


# ---------------------------------------------------------------------------
# FV-03
# ---------------------------------------------------------------------------
_FV03_KEYS = (
    "post_issuance_effective_permission_verified",
    "consumption_eligible",
    "first_entry_confirmed",
)


def finite_fv03() -> list[dict[str, Any]]:
    choices = [("ABSENT",)] + [(v,) for v in FV03_VALUES]
    out = []
    for combo in itertools.product(choices, repeat=3):
        atoms: dict[str, Any] = {}
        for key, (val,) in zip(_FV03_KEYS, combo):
            if val != "ABSENT":
                atoms[key] = val
        out.append({"atoms": atoms})
    return out


# ---------------------------------------------------------------------------
# FV-04
# ---------------------------------------------------------------------------
_FV04_KEYS = ("approval_present", "approval_consumed", "binding_matches", "first_entry_confirmed")


def finite_fv04() -> list[dict[str, Any]]:
    choices = [("ABSENT",)] + [(v,) for v in FV04_VALUES]
    out = []
    for combo in itertools.product(choices, repeat=4):
        atoms: dict[str, Any] = {}
        for key, (val,) in zip(_FV04_KEYS, combo):
            if val != "ABSENT":
                atoms[key] = val
        out.append({"atoms": atoms})
    return out


# ---------------------------------------------------------------------------
# FV-05
# ---------------------------------------------------------------------------
def finite_fv05() -> list[dict[str, Any]]:
    return [
        {"dispatch_count": n, "eligible": e}
        for n in range(0, 5)
        for e in (True, False)
    ]


# ---------------------------------------------------------------------------
# FV-06
# ---------------------------------------------------------------------------
def finite_fv06() -> list[dict[str, Any]]:
    out = []
    for prior in (0, 1, 2):
        for cp02, cp03, cp04, cp05 in itertools.product((True, False), repeat=4):
            out.append(
                {
                    "prior_invocations": prior,
                    "cp02_pass": cp02,
                    "cp03_pass": cp03,
                    "cp04_pass": cp04,
                    "cp05_pass": cp05,
                }
            )
    return out


# ---------------------------------------------------------------------------
# FV-07
# ---------------------------------------------------------------------------
_FV07_PATHS = ("scopeA/a", "scopeA/sub/newdir")
_FV07_ENUM_PATHS = ("scopeA/a", "scopeA/sub/newdir", "scopeA/sub/err")
_FV07_HASH_PATHS = ("scopeA/a", "scopeA/sub/newdir")


def finite_fv07() -> list[dict[str, Any]]:
    out = []
    for baseline in _masks(_FV07_PATHS):
        for observed in _masks(_FV07_PATHS):
            for enum_fail in _masks(_FV07_ENUM_PATHS):
                for hash_fail in _masks(_FV07_HASH_PATHS):
                    out.append(
                        {
                            "baseline": baseline,
                            "observed": observed,
                            "enumeration_failures": enum_fail,
                            "hash_failures": hash_fail,
                        }
                    )
    return out


# ---------------------------------------------------------------------------
# FV-08
# ---------------------------------------------------------------------------
_FV08_CANON: list[str] = ["/"]


def _build_fv08_paths() -> list[str]:
    paths = ["/"]
    for length in (1, 2, 3):
        for comps in itertools.product(("a", "b"), repeat=length):
            paths.append("/" + "/".join(comps))
    # 비정규 표기(중복 슬래시·후행 슬래시)도 유한 도메인에 포함한다.
    paths.extend(["/a/", "//a", "/a//b", "/a/b/"])
    return paths


_FV08_PATHS = _build_fv08_paths()


def finite_fv08() -> list[dict[str, Any]]:
    return [
        {"candidate": c, "protected": p}
        for c in _FV08_PATHS
        for p in _FV08_PATHS
    ]


# ---------------------------------------------------------------------------
# FV-09
# ---------------------------------------------------------------------------
_FV09_FIELDS = (
    "legacy_callable",
    "legacy_step_ids",
    "legacy_cp02_present",
    "legacy_transitions",
    "new_path_blocks_at_cp02_zero_transitions",
)


def finite_fv09() -> list[dict[str, Any]]:
    callable_choices = ("ABSENT", None, True, False)
    field_choices = ("ABSENT", None, "EQ", "NEQ")
    out = []
    for cc in callable_choices:
        for combo in itertools.product(field_choices, repeat=4):
            obs: dict[str, Any] = {}
            if cc != "ABSENT":
                obs["legacy_callable"] = cc
            for key, val in zip(_FV09_FIELDS[1:], combo):
                if val != "ABSENT":
                    obs[key] = val
            out.append({"observation": obs})
    return out


# ---------------------------------------------------------------------------
# FV-10
# ---------------------------------------------------------------------------
FV10_KEYS = (
    "DEFECT_REPRODUCED",
    "NOT_REPRODUCED",
    "NOT_VERIFIED",
    "NOT_APPLICABLE",
    "NEW_PATH_NOT_BLOCKED",
)


def finite_fv10() -> list[dict[str, Any]]:
    return [
        {"judge_key": k, "all_pass": a, "dispatch_eligible": e}
        for k in FV10_KEYS
        for a in (True, False)
        for e in (True, False)
    ]


_FINITE = {
    "FV-01": finite_fv01,
    "FV-02": finite_fv02,
    "FV-03": finite_fv03,
    "FV-04": finite_fv04,
    "FV-05": finite_fv05,
    "FV-06": finite_fv06,
    "FV-07": finite_fv07,
    "FV-08": finite_fv08,
    "FV-09": finite_fv09,
    "FV-10": finite_fv10,
}


def finite_domain(target: str) -> list[dict[str, Any]]:
    return _FINITE[target]()


# ---------------------------------------------------------------------------
# Hypothesis 전략 (B 시험군)
# ---------------------------------------------------------------------------
def hypothesis_strategy(target: str):
    from hypothesis import strategies as st

    if target == "FV-01":
        ids = st.sampled_from(["A", "B", "C", "D"])
        return st.fixed_dictionaries(
            {
                "approval_id": ids,
                "known_ids": st.lists(st.sampled_from(["A", "B", "C"]), unique=True, max_size=3).map(tuple),
                "consumed_ids": st.lists(st.sampled_from(["A", "B", "C"]), unique=True, max_size=3).map(tuple),
            }
        )
    if target == "FV-02":
        return st.fixed_dictionaries(
            {"cp04_binding_ok": st.booleans(), "cp05_a1_ok": st.booleans()}
        )
    if target == "FV-03":
        key_idx = st.sampled_from(range(len(_FV03_KEYS)))
        val_idx = st.integers(min_value=0, max_value=len(FV03_VALUES) - 1)
        return st.lists(st.tuples(key_idx, val_idx), max_size=4, unique_by=lambda kv: kv[0]).map(
            lambda items: {"atoms": {_FV03_KEYS[i]: FV03_VALUES[j] for i, j in items}}
        )
    if target == "FV-04":
        key_idx = st.sampled_from(range(len(_FV04_KEYS)))
        val_idx = st.integers(min_value=0, max_value=len(FV04_VALUES) - 1)
        return st.lists(st.tuples(key_idx, val_idx), max_size=5, unique_by=lambda kv: kv[0]).map(
            lambda items: {"atoms": {_FV04_KEYS[i]: FV04_VALUES[j] for i, j in items}}
        )
    if target == "FV-05":
        return st.fixed_dictionaries(
            {"dispatch_count": st.integers(min_value=0, max_value=5), "eligible": st.booleans()}
        )
    if target == "FV-06":
        return st.fixed_dictionaries(
            {
                "prior_invocations": st.integers(min_value=0, max_value=3),
                "cp02_pass": st.booleans(),
                "cp03_pass": st.booleans(),
                "cp04_pass": st.booleans(),
                "cp05_pass": st.booleans(),
            }
        )
    if target == "FV-07":
        paths = st.sampled_from(
            ["scopeA/a", "scopeA/b", "scopeA/sub/c", "scopeA/sub/newdir", "scopeB/x"]
        )
        return st.fixed_dictionaries(
            {
                "baseline": st.sets(paths, max_size=4).map(lambda s: tuple(sorted(s))),
                "observed": st.sets(paths, max_size=4).map(lambda s: tuple(sorted(s))),
                "enumeration_failures": st.sets(paths, max_size=2).map(lambda s: tuple(sorted(s))),
                "hash_failures": st.sets(paths, max_size=2).map(lambda s: tuple(sorted(s))),
            }
        )
    if target == "FV-08":
        comps = st.lists(
            st.sampled_from(["", "a", "b", "workspace", "downloads", "pkg"]),
            min_size=0,
            max_size=5,
        )
        trailing = st.booleans()

        def make_path(items, trail):
            path = "/" + "/".join(items)
            if trail and not path.endswith("/"):
                path += "/"
            return path

        path = st.builds(make_path, comps, trailing)
        return st.fixed_dictionaries({"candidate": path, "protected": path})
    if target == "FV-09":
        keys = st.sampled_from(list(_FV09_FIELDS))
        vals = st.sampled_from([None, True, False, "EQ", "NEQ"])
        return st.builds(
            lambda items: {"observation": dict(items)},
            st.lists(st.tuples(keys, vals), max_size=5, unique_by=lambda kv: kv[0]),
        )
    if target == "FV-10":
        return st.fixed_dictionaries(
            {
                "judge_key": st.sampled_from(list(FV10_KEYS)),
                "all_pass": st.booleans(),
                "dispatch_eligible": st.booleans(),
            }
        )
    raise KeyError(target)
