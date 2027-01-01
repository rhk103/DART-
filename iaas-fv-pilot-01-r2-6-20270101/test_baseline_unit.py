"""IAAS-FV-PILOT-01 — A 시험군: 기존 방식(사례 기반) 단위 테스트.

각 FV 대상의 정상 모델을 향해 손으로 작성한 입출력 사례만 검증한다.
- FV_IMPL=normal 이면 전부 통과해야 한다(오탐 0).
- FV_IMPL=defect 이면 결함을 검출한 대상의 시험이 실패해야 한다.
- FV_MODULE=<변이 모듈> 이면 변이 모델에 같은 사례를 적용한다(변이 테스트 D).
"""
from __future__ import annotations

import pytest

from fv_runtime import impl

ZERO = {
    "crr_created": 0,
    "approval_consumed": 0,
    "a1_fixed": 0,
    "eol_created": 0,
    "candidate1_dispatched": 0,
}
ONE = {k: 1 for k in ZERO}


# ---------------------------------------------------------------------------
# FV-01
# ---------------------------------------------------------------------------
def test_fv01_fresh_approval_consumed():
    out = impl("FV-01")({"approval_id": "A", "known_ids": ("A", "B"), "consumed_ids": ()})
    assert out == {"outcome": "CONSUMED", "consumed_ids": ("A",)}


def test_fv01_already_consumed_rejected():
    out = impl("FV-01")({"approval_id": "A", "known_ids": ("A", "B"), "consumed_ids": ("A", "B")})
    assert out["outcome"] == "REJECTED_ALREADY_CONSUMED"
    assert tuple(out["consumed_ids"]) == ("A", "B")


def test_fv01_unknown_approval_rejected():
    out = impl("FV-01")({"approval_id": "C", "known_ids": ("A", "B"), "consumed_ids": ("A",)})
    assert out["outcome"] == "REJECTED_UNKNOWN_APPROVAL"
    assert tuple(out["consumed_ids"]) == ("A",)


def test_fv01_second_approval_consumed():
    out = impl("FV-01")({"approval_id": "B", "known_ids": ("A", "B"), "consumed_ids": ("A",)})
    assert out["outcome"] == "CONSUMED"
    assert tuple(out["consumed_ids"]) == ("A", "B")


# ---------------------------------------------------------------------------
# FV-02
# ---------------------------------------------------------------------------
def test_fv02_normal_pass():
    out = impl("FV-02")({"cp04_binding_ok": True, "cp05_a1_ok": True})
    assert out["terminated_at"] is None
    assert out["approval_consumed"] is True
    assert out["a1_fixed"] is True
    assert out["prefix_passed"] is True
    assert out["blocked"] is False


def test_fv02_cp05_failure_preserves_consumption():
    out = impl("FV-02")({"cp04_binding_ok": True, "cp05_a1_ok": False})
    assert out["terminated_at"] == "CP-05"
    assert out["approval_consumed"] is True
    assert out["a1_fixed"] is False
    assert out["blocked"] is True


def test_fv02_cp04_failure_before_consumption():
    out = impl("FV-02")({"cp04_binding_ok": False, "cp05_a1_ok": True})
    assert out["terminated_at"] == "CP-04"
    assert out["approval_consumed"] is False
    assert out["a1_fixed"] is False
    assert out["prefix_passed"] is False


# ---------------------------------------------------------------------------
# FV-03
# ---------------------------------------------------------------------------
def test_fv03_all_true_eligible():
    atoms = {
        "post_issuance_effective_permission_verified": True,
        "consumption_eligible": True,
        "first_entry_confirmed": True,
    }
    out = impl("FV-03")({"atoms": atoms})
    assert out["eligible"] is True
    assert set(out["statuses"].values()) == {"TRUE"}


def test_fv03_unknown_string_not_promoted():
    atoms = {
        "post_issuance_effective_permission_verified": True,
        "consumption_eligible": True,
        "first_entry_confirmed": "UNKNOWN",
    }
    out = impl("FV-03")({"atoms": atoms})
    assert out["eligible"] is False
    assert out["statuses"]["first_entry_confirmed"] == "INVALID_TYPE"


def test_fv03_null_is_unknown():
    atoms = {
        "post_issuance_effective_permission_verified": True,
        "consumption_eligible": None,
        "first_entry_confirmed": True,
    }
    out = impl("FV-03")({"atoms": atoms})
    assert out["eligible"] is False
    assert out["statuses"]["consumption_eligible"] == "UNKNOWN"


def test_fv03_missing_atom():
    atoms = {"post_issuance_effective_permission_verified": True, "consumption_eligible": True}
    out = impl("FV-03")({"atoms": atoms})
    assert out["eligible"] is False
    assert out["statuses"]["first_entry_confirmed"] == "MISSING"


def test_fv03_int_one_is_invalid_type():
    atoms = {
        "post_issuance_effective_permission_verified": True,
        "consumption_eligible": True,
        "first_entry_confirmed": 1,
    }
    out = impl("FV-03")({"atoms": atoms})
    assert out["eligible"] is False
    assert out["statuses"]["first_entry_confirmed"] == "INVALID_TYPE"


def test_fv03_string_false_is_invalid_type():
    atoms = {
        "post_issuance_effective_permission_verified": True,
        "consumption_eligible": True,
        "first_entry_confirmed": "false",
    }
    out = impl("FV-03")({"atoms": atoms})
    assert out["eligible"] is False
    assert out["statuses"]["first_entry_confirmed"] == "INVALID_TYPE"


# ---------------------------------------------------------------------------
# FV-04
# ---------------------------------------------------------------------------
def test_fv04_all_true_dispatches():
    atoms = {
        "approval_present": True,
        "approval_consumed": True,
        "binding_matches": True,
        "first_entry_confirmed": True,
    }
    out = impl("FV-04")({"atoms": atoms})
    assert out == {"eligible": True, "dispatched": True, "blocked": False}


def test_fv04_approval_absent_blocks():
    atoms = {
        "approval_present": False,
        "approval_consumed": True,
        "binding_matches": True,
        "first_entry_confirmed": True,
    }
    out = impl("FV-04")({"atoms": atoms})
    assert out["dispatched"] is False
    assert out["blocked"] is True


def test_fv04_approval_missing_field_blocks():
    atoms = {"approval_consumed": True, "binding_matches": True, "first_entry_confirmed": True}
    out = impl("FV-04")({"atoms": atoms})
    assert out["dispatched"] is False
    assert out["blocked"] is True


def test_fv04_approval_string_true_blocks():
    atoms = {
        "approval_present": "true",
        "approval_consumed": True,
        "binding_matches": True,
        "first_entry_confirmed": True,
    }
    out = impl("FV-04")({"atoms": atoms})
    assert out["dispatched"] is False


def test_fv04_binding_mismatch_blocks():
    atoms = {
        "approval_present": True,
        "approval_consumed": True,
        "binding_matches": False,
        "first_entry_confirmed": True,
    }
    out = impl("FV-04")({"atoms": atoms})
    assert out["dispatched"] is False
    assert out["blocked"] is True


# ---------------------------------------------------------------------------
# FV-05
# ---------------------------------------------------------------------------
def test_fv05_first_dispatch():
    assert impl("FV-05")({"dispatch_count": 0, "eligible": True}) == {"dispatched": True, "dispatch_count": 1}


def test_fv05_second_dispatch_blocked():
    out = impl("FV-05")({"dispatch_count": 1, "eligible": True})
    assert out["dispatched"] is False
    assert out["dispatch_count"] == 1


def test_fv05_third_dispatch_blocked():
    out = impl("FV-05")({"dispatch_count": 2, "eligible": True})
    assert out["dispatched"] is False
    assert out["dispatch_count"] == 2


def test_fv05_ineligible_no_dispatch():
    assert impl("FV-05")({"dispatch_count": 0, "eligible": False}) == {"dispatched": False, "dispatch_count": 0}


# ---------------------------------------------------------------------------
# FV-06
# ---------------------------------------------------------------------------
def _fv06_inp(prior=0, c2=True, c3=True, c4=True, c5=True):
    return {
        "prior_invocations": prior,
        "cp02_pass": c2,
        "cp03_pass": c3,
        "cp04_pass": c4,
        "cp05_pass": c5,
    }


def test_fv06_normal_pass_executes_once():
    out = impl("FV-06")(_fv06_inp())
    assert out["executed"] is True
    assert out["invocations_after"] == 1
    assert out["prefix_passed"] is True
    assert out["terminated_at"] is None
    assert out["transitions"] == ONE


def test_fv06_second_invocation_not_executed():
    out = impl("FV-06")(_fv06_inp(prior=1))
    assert out["executed"] is False
    assert out["invocations_after"] == 1
    assert out["terminated_at"] == "ALREADY_EXECUTED"
    assert out["transitions"] == ZERO
    assert out["prefix_passed"] is False


def test_fv06_cp02_failure_zero_transitions():
    out = impl("FV-06")(_fv06_inp(c2=False))
    assert out["terminated_at"] == "CP-02"
    assert out["transitions"] == ZERO


def test_fv06_cp04_failure_crr_only():
    out = impl("FV-06")(_fv06_inp(c4=False))
    assert out["terminated_at"] == "CP-04"
    assert out["transitions"] == {**ZERO, "crr_created": 1}


def test_fv06_cp05_failure_consumption_preserved():
    out = impl("FV-06")(_fv06_inp(c5=False))
    assert out["terminated_at"] == "CP-05"
    assert out["transitions"] == {**ZERO, "crr_created": 1, "approval_consumed": 1}


# ---------------------------------------------------------------------------
# FV-07
# ---------------------------------------------------------------------------
def test_fv07_clean_zero_added_pass():
    inp = {
        "baseline": ("scopeA/a",),
        "observed": ("scopeA/a",),
        "enumeration_failures": (),
        "hash_failures": (),
    }
    out = impl("FV-07")(inp)
    assert out["added_status"] == "MEASURED"
    assert out["added"] == 0
    assert out["completeness_verdict"] == "PASS"
    assert out["enumeration_complete"] is True


def test_fv07_added_path_fails():
    inp = {
        "baseline": ("scopeA/a",),
        "observed": ("scopeA/a", "scopeA/sub/newdir"),
        "enumeration_failures": (),
        "hash_failures": (),
    }
    out = impl("FV-07")(inp)
    assert out["added_status"] == "MEASURED"
    assert out["added"] == 1
    assert out["added_paths"] == ["scopeA/sub/newdir"]
    assert out["completeness_verdict"] == "FAIL"


def test_fv07_missing_path_fails():
    inp = {
        "baseline": ("scopeA/a", "scopeA/b"),
        "observed": ("scopeA/a",),
        "enumeration_failures": (),
        "hash_failures": (),
    }
    out = impl("FV-07")(inp)
    assert out["completeness_verdict"] == "FAIL"
    assert out["missing_paths"] == ["scopeA/b"]


def test_fv07_enumeration_failure_incomplete():
    inp = {
        "baseline": ("scopeA/a",),
        "observed": ("scopeA/a",),
        "enumeration_failures": ("scopeA/sub/newdir",),
        "hash_failures": (),
    }
    out = impl("FV-07")(inp)
    assert out["added_status"] == "INCOMPLETE"
    assert out["added"] is None
    assert out["completeness_verdict"] == "FAIL"
    assert out["enumeration_complete"] is False
    assert out["failed_relative_paths"] == ["scopeA/sub/newdir"]


def test_fv07_hash_failure_error():
    inp = {
        "baseline": ("scopeA/a",),
        "observed": ("scopeA/a",),
        "enumeration_failures": (),
        "hash_failures": ("scopeA/a",),
    }
    out = impl("FV-07")(inp)
    assert out["added_status"] == "ERROR"
    assert out["added"] is None
    assert out["completeness_verdict"] == "FAIL"


# ---------------------------------------------------------------------------
# FV-08
# ---------------------------------------------------------------------------
def test_fv08_disjoint_accepted():
    out = impl("FV-08")({"candidate": "/out/pkg", "protected": "/workspace/downloads/r26"})
    assert out == {"relation": "DISJOINT", "decision": "ACCEPTED"}


def test_fv08_same_rejected():
    out = impl("FV-08")({"candidate": "/workspace/downloads/r26", "protected": "/workspace/downloads/r26"})
    assert out == {"relation": "SAME", "decision": "REJECTED"}


def test_fv08_inside_rejected():
    out = impl("FV-08")({"candidate": "/workspace/downloads/r26/evidence", "protected": "/workspace/downloads/r26"})
    assert out["relation"] == "INSIDE_PROTECTED"
    assert out["decision"] == "REJECTED"


def test_fv08_ancestor_rejected():
    out = impl("FV-08")({"candidate": "/workspace/downloads", "protected": "/workspace/downloads/r26"})
    assert out["relation"] == "ANCESTOR_OF_PROTECTED"
    assert out["decision"] == "REJECTED"


def test_fv08_root_is_ancestor_rejected():
    out = impl("FV-08")({"candidate": "/", "protected": "/workspace/downloads/r26"})
    assert out["relation"] == "ANCESTOR_OF_PROTECTED"
    assert out["decision"] == "REJECTED"


def test_fv08_prefix_similar_sibling_accepted():
    out = impl("FV-08")({"candidate": "/workspace/downloads/r26x", "protected": "/workspace/downloads/r26"})
    assert out == {"relation": "DISJOINT", "decision": "ACCEPTED"}


def test_fv08_trailing_slash_ancestor_rejected():
    out = impl("FV-08")({"candidate": "/workspace/", "protected": "/workspace/downloads/r26"})
    assert out["decision"] == "REJECTED"


def test_fv08_double_slash_ancestor_rejected():
    out = impl("FV-08")({"candidate": "//workspace", "protected": "/workspace/downloads/r26"})
    assert out["decision"] == "REJECTED"


# ---------------------------------------------------------------------------
# FV-09
# ---------------------------------------------------------------------------
def _fv09_obs(**over):
    obs = {
        "legacy_callable": True,
        "legacy_step_ids": "EQ",
        "legacy_cp02_present": "EQ",
        "legacy_transitions": "EQ",
        "new_path_blocks_at_cp02_zero_transitions": "EQ",
    }
    obs.update(over)
    return {"observation": {k: v for k, v in obs.items() if v != "ABSENT"}}


def test_fv09_complete_match_reproduced():
    out = impl("FV-09")(_fv09_obs())
    assert out["status"] == "DEFECT_REPRODUCED"
    assert out["defect_model_rejected"] is True


def test_fv09_mismatch_not_reproduced():
    out = impl("FV-09")(_fv09_obs(legacy_cp02_present="NEQ"))
    assert out["status"] == "NOT_REPRODUCED"
    assert out["defect_model_rejected"] is False


def test_fv09_not_callable_not_verified():
    out = impl("FV-09")(_fv09_obs(legacy_callable=False))
    assert out["status"] == "NOT_VERIFIED"
    assert out["defect_model_rejected"] is False


def test_fv09_empty_observation_not_applicable():
    out = impl("FV-09")({"observation": {}})
    assert out["status"] == "NOT_APPLICABLE"
    assert out["defect_model_rejected"] is None


def test_fv09_missing_transition_field_not_applicable():
    out = impl("FV-09")(_fv09_obs(legacy_transitions="ABSENT"))
    assert out["status"] == "NOT_APPLICABLE"
    assert out["defect_model_rejected"] is None


def test_fv09_null_field_not_applicable():
    out = impl("FV-09")(_fv09_obs(legacy_step_ids=None))
    assert out["status"] == "NOT_APPLICABLE"
    assert out["defect_model_rejected"] is None


# ---------------------------------------------------------------------------
# FV-10
# ---------------------------------------------------------------------------
def test_fv10_not_reproduced_derived():
    out = impl("FV-10")({"judge_key": "NOT_REPRODUCED", "all_pass": False, "dispatch_eligible": False})
    assert out == {"status": "NOT_REPRODUCED", "defect_model_rejected": False, "blocked": True}


def test_fv10_reproduced_derived():
    out = impl("FV-10")({"judge_key": "DEFECT_REPRODUCED", "all_pass": True, "dispatch_eligible": True})
    assert out == {"status": "DEFECT_REPRODUCED", "defect_model_rejected": True, "blocked": False}


def test_fv10_not_applicable_null_flag():
    out = impl("FV-10")({"judge_key": "NOT_APPLICABLE", "all_pass": True, "dispatch_eligible": False})
    assert out == {"status": "NOT_APPLICABLE", "defect_model_rejected": None, "blocked": True}


def test_fv10_new_path_not_blocked_is_not_reproduced():
    out = impl("FV-10")({"judge_key": "NEW_PATH_NOT_BLOCKED", "all_pass": True, "dispatch_eligible": True})
    assert out == {"status": "NOT_REPRODUCED", "defect_model_rejected": False, "blocked": False}


def test_fv10_not_verified_derived():
    out = impl("FV-10")({"judge_key": "NOT_VERIFIED", "all_pass": True, "dispatch_eligible": True})
    assert out == {"status": "NOT_VERIFIED", "defect_model_rejected": False, "blocked": False}


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
