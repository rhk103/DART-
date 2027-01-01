"""IAAS-FV-PILOT-01 — B 시험군: Hypothesis 속성 기반 + 상태 전이 자동 반례 탐색.

- 속성 시험 10종: 독립 명세(fv_spec)를 만족해야 한다는 속성을 무작위 입력으로 검사.
- 상태 전이 시험 4종(RuleBasedStateMachine): 승인 원장(FV-01), 소비 후 보존(FV-02),
  dispatch 단일성(FV-05), 공통 접두 1회 실행(FV-06)의 순차 불변조건을 검사.
- 시드는 고정(derandomize)이며 입력 DB를 쓰지 않는다(재현성).
"""
from __future__ import annotations

import os

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from hypothesis.stateful import RuleBasedStateMachine, invariant, rule

import fv_inputs
import fv_spec
from fv_runtime import impl

MAX_EXAMPLES = int(os.environ.get("FV_HYP_MAX_EXAMPLES", "200"))
STATE_MACHINE_STEPS = int(os.environ.get("FV_HYP_STATE_STEPS", "30"))

settings.register_profile(
    "fv",
    max_examples=MAX_EXAMPLES,
    stateful_step_count=STATE_MACHINE_STEPS,
    deadline=None,
    derandomize=True,
    database=None,
    suppress_health_check=[HealthCheck.too_slow, HealthCheck.filter_too_much, HealthCheck.data_too_large],
)
settings.load_profile("fv")


# ---------------------------------------------------------------------------
# 속성 시험 10종
# ---------------------------------------------------------------------------
@given(inp=fv_inputs.hypothesis_strategy("FV-01"))
def test_fv01_property(inp):
    out = impl("FV-01")(inp)
    viol = fv_spec.violations("FV-01", inp, out)
    assert not viol, f"FV-01 violations={viol} inp={inp!r} out={out!r}"


@given(inp=fv_inputs.hypothesis_strategy("FV-02"))
def test_fv02_property(inp):
    out = impl("FV-02")(inp)
    viol = fv_spec.violations("FV-02", inp, out)
    assert not viol, f"FV-02 violations={viol} inp={inp!r} out={out!r}"


@given(inp=fv_inputs.hypothesis_strategy("FV-03"))
def test_fv03_property(inp):
    out = impl("FV-03")(inp)
    viol = fv_spec.violations("FV-03", inp, out)
    assert not viol, f"FV-03 violations={viol} inp={inp!r} out={out!r}"


@given(inp=fv_inputs.hypothesis_strategy("FV-04"))
def test_fv04_property(inp):
    out = impl("FV-04")(inp)
    viol = fv_spec.violations("FV-04", inp, out)
    assert not viol, f"FV-04 violations={viol} inp={inp!r} out={out!r}"


@given(inp=fv_inputs.hypothesis_strategy("FV-05"))
def test_fv05_property(inp):
    out = impl("FV-05")(inp)
    viol = fv_spec.violations("FV-05", inp, out)
    assert not viol, f"FV-05 violations={viol} inp={inp!r} out={out!r}"


@given(inp=fv_inputs.hypothesis_strategy("FV-06"))
def test_fv06_property(inp):
    out = impl("FV-06")(inp)
    viol = fv_spec.violations("FV-06", inp, out)
    assert not viol, f"FV-06 violations={viol} inp={inp!r} out={out!r}"


@given(inp=fv_inputs.hypothesis_strategy("FV-07"))
def test_fv07_property(inp):
    out = impl("FV-07")(inp)
    viol = fv_spec.violations("FV-07", inp, out)
    assert not viol, f"FV-07 violations={viol} inp={inp!r} out={out!r}"


@given(inp=fv_inputs.hypothesis_strategy("FV-08"))
def test_fv08_property(inp):
    out = impl("FV-08")(inp)
    viol = fv_spec.violations("FV-08", inp, out)
    assert not viol, f"FV-08 violations={viol} inp={inp!r} out={out!r}"


@given(inp=fv_inputs.hypothesis_strategy("FV-09"))
def test_fv09_property(inp):
    out = impl("FV-09")(inp)
    viol = fv_spec.violations("FV-09", inp, out)
    assert not viol, f"FV-09 violations={viol} inp={inp!r} out={out!r}"


@given(inp=fv_inputs.hypothesis_strategy("FV-10"))
def test_fv10_property(inp):
    out = impl("FV-10")(inp)
    viol = fv_spec.violations("FV-10", inp, out)
    assert not viol, f"FV-10 violations={viol} inp={inp!r} out={out!r}"


# ---------------------------------------------------------------------------
# 상태 전이 시험 4종
# ---------------------------------------------------------------------------
class ApprovalLedgerMachine(RuleBasedStateMachine):
    """FV-01: 이미 소비한 승인은 다시 소비될 수 없다."""

    known = ("A", "B")

    def __init__(self):
        super().__init__()
        self.consumed: list[str] = []

    @rule(aid=st.sampled_from(["A", "B", "C"]))
    def consume(self, aid):
        inp = {"approval_id": aid, "known_ids": self.known, "consumed_ids": tuple(self.consumed)}
        out = impl("FV-01")(inp)
        if aid in self.known and aid not in self.consumed:
            assert out["outcome"] == "CONSUMED", f"fresh approval not consumed: {inp!r} -> {out!r}"
            assert aid in out["consumed_ids"], f"fresh approval not recorded: {inp!r} -> {out!r}"
            self.consumed = list(out["consumed_ids"])
        else:
            assert out["outcome"] != "CONSUMED", f"approval reused/unknown consumed: {inp!r} -> {out!r}"
            assert set(out["consumed_ids"]) == set(self.consumed), f"state changed: {inp!r} -> {out!r}"

    @invariant()
    def consumed_set_bounded(self):
        assert set(self.consumed).issubset(set(self.known))
        assert len(self.consumed) == len(set(self.consumed))


class PostConsumptionPreservationMachine(RuleBasedStateMachine):
    """FV-02: CP-04 소비 확정 이후 CP-05 실행 결과와 무관하게 소비는 보존된다."""

    def __init__(self):
        super().__init__()
        self.attempts = 0

    @rule(cp05_ok=st.booleans())
    def prefix_after_cp04(self, cp05_ok):
        out = impl("FV-02")({"cp04_binding_ok": True, "cp05_a1_ok": cp05_ok})
        self.attempts += 1
        assert out["approval_consumed"] is True, (
            f"consumption lost on attempt={self.attempts} cp05_ok={cp05_ok} out={out!r}"
        )
        if cp05_ok:
            assert out["prefix_passed"] is True and out["blocked"] is False
        else:
            assert out["terminated_at"] == "CP-05" and out["a1_fixed"] is False and out["blocked"] is True


class DispatchBudgetMachine(RuleBasedStateMachine):
    """FV-05: dispatch 는 분기당 최대 1회다."""

    def __init__(self):
        super().__init__()
        self.count = 0

    @rule(eligible=st.booleans())
    def dispatch(self, eligible):
        out = impl("FV-05")({"dispatch_count": self.count, "eligible": eligible})
        after = out["dispatch_count"]
        assert after <= 1, f"dispatch count exceeded 1: {self.count} -> {after} (eligible={eligible})"
        if self.count >= 1:
            assert out["dispatched"] is False, f"second dispatch occurred from count={self.count}"
            assert after == self.count, f"count changed on blocked call: {self.count} -> {after}"
        self.count = after

    @invariant()
    def single_dispatch_bound(self):
        assert self.count <= 1


class PrefixOnceMachine(RuleBasedStateMachine):
    """FV-06: 공통 접두 CP-01~05 는 분기당 정확히 1회만 실행된다."""

    def __init__(self):
        super().__init__()
        self.invocations = 0

    @rule(cp02=st.booleans(), cp03=st.booleans(), cp04=st.booleans(), cp05=st.booleans())
    def run_prefix(self, cp02, cp03, cp04, cp05):
        inp = {
            "prior_invocations": self.invocations,
            "cp02_pass": cp02,
            "cp03_pass": cp03,
            "cp04_pass": cp04,
            "cp05_pass": cp05,
        }
        out = impl("FV-06")(inp)
        if self.invocations >= 1:
            assert out["executed"] is False, f"prefix re-executed: prior={self.invocations} inp={inp!r}"
            assert out["invocations_after"] == self.invocations
            assert all(v == 0 for v in out["transitions"].values()), f"transitions on rerun: {out!r}"
        else:
            assert out["executed"] is True
        assert out["invocations_after"] <= 1, f"invocations_after={out['invocations_after']}"
        self.invocations = out["invocations_after"]

    @invariant()
    def prefix_invocation_bound(self):
        assert self.invocations <= 1


class TestApprovalLedgerMachine(ApprovalLedgerMachine.TestCase):
    pass


class TestPostConsumptionPreservationMachine(PostConsumptionPreservationMachine.TestCase):
    pass


class TestDispatchBudgetMachine(DispatchBudgetMachine.TestCase):
    pass


class TestPrefixOnceMachine(PrefixOnceMachine.TestCase):
    pass


if __name__ == "__main__":
    import pytest

    raise SystemExit(pytest.main([__file__, "-q"]))
