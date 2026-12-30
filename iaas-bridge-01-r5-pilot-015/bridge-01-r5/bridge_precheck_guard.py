#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""REB-F (R1) — C01~C03 safety-condition guard combiner.

R1 corrections (Astra Handover v14.0):
  REB1-N06 (Medium)
    * c01_01_from_observation: is_symlink_observed is now an independent PASS
      condition (None -> UNCONFIRMED, True -> STOP, False -> continue);
      symlink_components None (unconfirmed) is separated from [] (empty list);
      non-bool inputs never PASS.
    * c01_06_cleanup: remaining_count must be a strict int (bool refused);
      remaining_paths must be a list of str and must agree with the count
      (0 with non-empty list -> FAIL; count/list length mismatch -> FAIL).
    * c02_l3_state: state axes cross-contradiction (UNSUPPORTED_MEASURED +
      ENFORCEMENT_CONFIRMED, UNCONFIRMED support + ENFORCEMENT_CONFIRMED),
      measurement environment binding (expected vs actual), and the HK decision
      original evidence for ALTERNATIVE_RISK_ACCEPTED are enforced.
  REB1-N04 (High)
    * evaluate_precheck: the mandatory ID set C01(7) + C02(5) + C03(5) = 17 must
      match exactly; duplicates, unknown IDs, wrong-section IDs, invalid
      verdicts, non-bool block_dispatch, missing items and unsupported
      NOT_APPLICABLE are rejected; protection_ready is NOT trusted from the
      caller-supplied flag — it is recomputed from the C02 state axes and
      evidence and the flag must match the recomputation.
"""

from __future__ import annotations

from typing import Any

VERDICT_PASS = "PASS"
VERDICT_FAIL = "FAIL"
VERDICT_UNCONFIRMED = "UNCONFIRMED"
VERDICT_STOP = "STOP"
VERDICT_NOT_APPLICABLE = "NOT_APPLICABLE_CONDITION_NOT_MET"

ALLOWED_VERDICTS = (VERDICT_PASS, VERDICT_FAIL, VERDICT_UNCONFIRMED, VERDICT_STOP, VERDICT_NOT_APPLICABLE)

C02_SUPPORT_STATES = ("UNCONFIRMED", "SUPPORTED_MEASURED", "UNSUPPORTED_MEASURED")
C02_ENFORCEMENT_STATES = ("UNCONFIRMED", "ENFORCEMENT_CONFIRMED")
C02_RISK_STATES = ("NOT_DECIDED", "ALTERNATIVE_RISK_ACCEPTED")
DEFAULT_PROBE_DIR = "/workspace/.tmp/iaas_readiness_probe"

EXPECTED_C01_IDS = ("C01-01", "C01-02", "C01-03", "C01-04", "C01-05", "C01-06", "C01-07")
EXPECTED_C02_IDS = ("C02-01", "C02-02", "C02-03", "C02-04", "C02-05")
EXPECTED_C03_IDS = ("C03-01", "C03-02", "C03-03", "C03-04", "C03-05")
ALL_EXPECTED_IDS = EXPECTED_C01_IDS + EXPECTED_C02_IDS + EXPECTED_C03_IDS  # 17
EXPECTED_ID_SECTION = {
    **{i: "C01" for i in EXPECTED_C01_IDS},
    **{i: "C02" for i in EXPECTED_C02_IDS},
    **{i: "C03" for i in EXPECTED_C03_IDS},
}
CONDITIONAL_NOT_APPLICABLE_ALLOWED = ("C03-03",)
L1_NOT_ADOPTED_BASIS = "적용 조건 미성립"


def _is_sha256(v: Any) -> bool:
    return isinstance(v, str) and len(v) == 64 and all(c in "0123456789abcdef" for c in v)


def _item(code: str, verdict: str, detail: Any = None, text: str = "",
          block_dispatch: bool | None = None) -> dict[str, Any]:
    if block_dispatch is None:
        block_dispatch = verdict in (VERDICT_FAIL, VERDICT_UNCONFIRMED, VERDICT_STOP)
    return {"id": code, "verdict": verdict, "block_dispatch": bool(block_dispatch),
            "detail": detail, "text": text}


# --------------------------------------------------------------------------- C01
def c01_01_output_slot_absent(boundary: Any, out_path: str) -> dict[str, Any]:
    r = boundary.check_output_slot_absent(out_path)
    if (r.get("ok") is True and r.get("exists_any_entry") is False and r.get("is_symlink") is False
            and r.get("inside_output_root") is True and r.get("symlink_components") == []):
        return _item("C01-01", VERDICT_PASS, r,
                     "출력 경로에 기존 파일·디렉터리·심볼릭 링크(끊어진 링크 포함) 등 어떠한 기존 엔트리도 "
                     "존재하지 않음이 확인되고, 상위 경로가 승인된 전용 영역이며 심링크 구성요소가 없음이 "
                     "검증된 경우에만 PASS. 부재를 확인할 수 없거나 기존 엔트리가 존재하면 STOP.")
    if r.get("exists_any_entry") is None and not str(r.get("reason", "")).startswith(("OUTPUT_PATH", "SYMLINK", "LSTAT")):
        return _item("C01-01", VERDICT_UNCONFIRMED, r, "기존 엔트리 부재 관측 불가 → UNCONFIRMED / STOP")
    if r.get("reason") in ("OUTPUT_PATH_OUTSIDE_APPROVED_OUTPUT_ROOT",) or str(r.get("reason", "")).startswith("SYMLINK") \
            or str(r.get("reason", "")).startswith("LSTAT_FAILED"):
        return _item("C01-01", VERDICT_STOP, r, "상위 경로 미승인/심링크/관측 불가 → STOP")
    return _item("C01-01", VERDICT_STOP, r, "기존 엔트리 존재(파일/디렉터리/심링크) → STOP")


def c01_01_from_observation(*, path_absent_observed: bool | None, is_symlink_observed: bool | None,
                            inside_approved_root: bool | None,
                            symlink_components: list[str] | None) -> dict[str, Any]:
    """Pure observation-based variant (for non-boundary callers).

    R1 (REB1-N06①): is_symlink_observed is an independent PASS condition and is
    never ignored.  None (unconfirmed) is strictly separated from False.
    symlink_components None (unconfirmed) is strictly separated from [].
    """
    detail = {"path_absent_observed": path_absent_observed, "is_symlink_observed": is_symlink_observed,
              "inside_approved_root": inside_approved_root, "symlink_components": symlink_components}
    # --- input type/shape validation first (never PASS on malformed input) ---
    if path_absent_observed is not None and type(path_absent_observed) is not bool:
        return _item("C01-01", VERDICT_UNCONFIRMED, detail, "path_absent_observed 자료형 무효 → UNCONFIRMED")
    if is_symlink_observed is not None and type(is_symlink_observed) is not bool:
        return _item("C01-01", VERDICT_UNCONFIRMED, detail, "is_symlink_observed 자료형 무효 → UNCONFIRMED")
    if inside_approved_root is not None and type(inside_approved_root) is not bool:
        return _item("C01-01", VERDICT_UNCONFIRMED, detail, "inside_approved_root 자료형 무효 → UNCONFIRMED")
    if symlink_components is not None:
        if not isinstance(symlink_components, list) or any(not isinstance(x, str) for x in symlink_components):
            return _item("C01-01", VERDICT_UNCONFIRMED, detail, "symlink_components 자료형 무효 → UNCONFIRMED")
    # --- independent required observations ---
    if path_absent_observed is None:
        return _item("C01-01", VERDICT_UNCONFIRMED, detail, "경로 부재 미관측(None) → UNCONFIRMED")
    if is_symlink_observed is None:
        return _item("C01-01", VERDICT_UNCONFIRMED, detail, "심볼릭 링크 여부 미관측(None) → UNCONFIRMED")
    if inside_approved_root is None:
        return _item("C01-01", VERDICT_UNCONFIRMED, detail, "승인 루트 내부 여부 미관측(None) → UNCONFIRMED")
    if symlink_components is None:
        return _item("C01-01", VERDICT_UNCONFIRMED, detail, "심링크 구성요소 목록 미관측(None) → UNCONFIRMED")
    if is_symlink_observed is True:
        return _item("C01-01", VERDICT_STOP, detail, "대상이 심볼릭 링크(끊어진 링크 포함) → STOP")
    if symlink_components:
        return _item("C01-01", VERDICT_STOP, detail, "상위 경로에 심링크 구성요소 존재 → STOP")
    if inside_approved_root is not True:
        return _item("C01-01", VERDICT_STOP, detail, "승인된 출력 루트 밖 → STOP")
    if path_absent_observed is not True:
        return _item("C01-01", VERDICT_STOP, detail, "기존 엔트리 존재(일반 파일 포함) → STOP")
    return _item("C01-01", VERDICT_PASS, detail,
                 "기존 엔트리 완전 부재 + 심링크 아님 확인 + 승인 출력 루트 내부 + 심링크 구성요소 없음")


def c01_02_probe_dir_new(boundary: Any, probe_dir: str) -> dict[str, Any]:
    if str(probe_dir).rstrip("/") == DEFAULT_PROBE_DIR:
        return _item("C01-02", VERDICT_STOP, {"probe_dir": probe_dir},
                     "기본값 경로(/workspace/.tmp/iaas_readiness_probe) 사용 금지 → STOP")
    r = boundary.check_probe_dir_new(probe_dir)
    if r.get("ok") is True and r.get("exists_any_entry") is False:
        return _item("C01-02", VERDICT_PASS, r, "신규 전용 probe 경로 사전 부재 + 전용 temp 루트 내부")
    return _item("C01-02", VERDICT_STOP, r, "probe 경로 기존 존재 또는 승인 temp 루트 밖 → STOP")


def c01_03_parent_paths(*, inside_approved_root: bool | None,
                        symlink_components: list[str] | None) -> dict[str, Any]:
    detail = {"inside_approved_root": inside_approved_root, "symlink_components": symlink_components}
    if inside_approved_root is None or type(inside_approved_root) is not bool:
        return _item("C01-03", VERDICT_UNCONFIRMED, detail, "승인 루트 내부 여부 미관측/자료형 오류 → STOP")
    if symlink_components is None or not isinstance(symlink_components, list) \
            or any(not isinstance(x, str) for x in symlink_components):
        return _item("C01-03", VERDICT_UNCONFIRMED, detail, "심링크 구성요소 미관측/자료형 오류 → STOP")
    if inside_approved_root is not True or symlink_components:
        return _item("C01-03", VERDICT_STOP, detail, "승인 루트 밖 또는 심링크 우회 경로 → STOP")
    return _item("C01-03", VERDICT_PASS, detail, "상위 디렉터리 승인 전용 위치 내부, 심링크 구성요소 없음")


def c01_04_concurrent_access(*, concurrent_access_observed: bool | None,
                             exclusive_permission_verified: bool | None,
                             observation_method: str | None = None) -> dict[str, Any]:
    detail = {"concurrent_access_observed": concurrent_access_observed,
              "exclusive_permission_verified": exclusive_permission_verified,
              "observation_method": observation_method}
    if concurrent_access_observed is None:
        return _item("C01-04", VERDICT_UNCONFIRMED, detail,
                     "동시 접근 미관측(null)은 PASS 금지 → UNCONFIRMED / STOP")
    if type(concurrent_access_observed) is not bool:
        return _item("C01-04", VERDICT_UNCONFIRMED, detail, "동시 접근 관측값 자료형 오류 → UNCONFIRMED")
    if concurrent_access_observed is True:
        return _item("C01-04", VERDICT_FAIL, detail, "동시 접근 확인 → STOP")
    if exclusive_permission_verified is None:
        return _item("C01-04", VERDICT_UNCONFIRMED, detail,
                     "전용 권한 미관측(null), 동시 접근 부재만으로는 부족 → UNCONFIRMED / STOP")
    if type(exclusive_permission_verified) is not bool:
        return _item("C01-04", VERDICT_UNCONFIRMED, detail, "전용 권한 관측값 자료형 오류 → UNCONFIRMED")
    if exclusive_permission_verified is not True:
        return _item("C01-04", VERDICT_UNCONFIRMED, detail,
                     "동시 접근 부재 관측만으로는 부족, 전용 권한 확인 필요 → STOP")
    return _item("C01-04", VERDICT_PASS, detail, "동시 접근 없음 관측 + 전용 권한 확인")


def c01_05_existing_content(*, existing_content_found: bool | None) -> dict[str, Any]:
    detail = {"existing_content_found": existing_content_found, "auto_delete_performed": False}
    if existing_content_found is None:
        return _item("C01-05", VERDICT_UNCONFIRMED, detail, "기존 내용 존재 여부 미확인 → STOP")
    if type(existing_content_found) is not bool:
        return _item("C01-05", VERDICT_UNCONFIRMED, detail, "existing_content_found 자료형 오류 → UNCONFIRMED")
    if existing_content_found is True:
        return _item("C01-05", VERDICT_STOP, detail, "기존 내용 발견 → 자동 삭제 금지, 실측 중단")
    return _item("C01-05", VERDICT_PASS, detail, "기존 내용 없음(미삭제)")


def c01_06_cleanup(*, remaining_count: Any, remaining_paths: list[str] | None = None,
                   rmtree_ignore_errors: bool | None = None) -> dict[str, Any]:
    """R1 (REB1-N06②): strict int count + list/count agreement required for PASS."""
    detail: dict[str, Any] = {
        "remaining_count": remaining_count, "remaining_count_type": type(remaining_count).__name__,
        "remaining_paths": remaining_paths if isinstance(remaining_paths, list) else None,
        "rmtree_ignore_errors": rmtree_ignore_errors,
        "auto_redelete_allowed": False, "auto_rerun_allowed": False,
        "count_type_valid": type(remaining_count) is int,
        "paths_type_valid": isinstance(remaining_paths, list)
                            and all(isinstance(x, str) for x in remaining_paths),
        "count_paths_consistent": None,
    }
    if remaining_count is None:
        return _item("C01-06", VERDICT_UNCONFIRMED, detail,
                     "잔존 여부 확인 불가 → UNCONFIRMED, 성공 금지")
    if type(remaining_count) is not int:
        detail["reason"] = "REMAINING_COUNT_TYPE_INVALID"
        return _item("C01-06", VERDICT_FAIL, detail,
                     "잔존 수가 엄격 정수(int)가 아님(bool/str/float 등) → FAIL")
    if remaining_count < 0:
        detail["reason"] = "REMAINING_COUNT_NEGATIVE"
        return _item("C01-06", VERDICT_FAIL, detail, "잔존 수 음수 → FAIL")
    if remaining_paths is None:
        detail["reason"] = "REMAINING_PATHS_UNCONFIRMED"
        return _item("C01-06", VERDICT_UNCONFIRMED, detail,
                     "잔존 경로 목록 미관측(None) → 잔존 수와 목록 일치 확인 불가 → UNCONFIRMED")
    if not isinstance(remaining_paths, list) or any(not isinstance(x, str) for x in remaining_paths):
        detail["reason"] = "REMAINING_PATHS_TYPE_INVALID"
        return _item("C01-06", VERDICT_FAIL, detail, "잔존 경로 목록이 문자열 리스트가 아님 → FAIL")
    consistent = (len(remaining_paths) == remaining_count)
    detail["count_paths_consistent"] = consistent
    if not consistent:
        detail["reason"] = "REMAINING_COUNT_PATHS_MISMATCH"
        return _item("C01-06", VERDICT_FAIL, detail,
                     f"잔존 수({remaining_count})와 잔존 경로 목록 수({len(remaining_paths)}) 불일치 → FAIL")
    if remaining_count == 0:
        return _item("C01-06", VERDICT_PASS, detail, "정리 후 잔존 0(엄격 정수) + 잔존 목록 빈 배열 확인")
    return _item("C01-06", VERDICT_FAIL, detail,
                 "잔존 발견 → FAIL 기록(잔존 목록 기록은 정리 성공이 아님). 재삭제·자동 재실행 금지")


def c01_07_chmod_scope(*, chmod_targets: list[str] | None, probe_dummy_paths: list[str] | None,
                       c03_chmod_crosscheck_ok: bool | None) -> dict[str, Any]:
    detail = {"chmod_targets": chmod_targets, "probe_dummy_paths": probe_dummy_paths,
              "c03_chmod_crosscheck_ok": c03_chmod_crosscheck_ok}
    if chmod_targets is None or probe_dummy_paths is None:
        return _item("C01-07", VERDICT_UNCONFIRMED, detail, "chmod 대상 관측 불가 → STOP")
    if not isinstance(chmod_targets, list) or not isinstance(probe_dummy_paths, list) \
            or any(not isinstance(t, str) for t in chmod_targets) \
            or any(not isinstance(t, str) for t in probe_dummy_paths):
        return _item("C01-07", VERDICT_UNCONFIRMED, detail, "chmod 대상 목록 자료형 오류 → UNCONFIRMED")
    bad = [t for t in chmod_targets if t not in probe_dummy_paths]
    if bad:
        return _item("C01-07", VERDICT_STOP, detail, f"승인 probe 더미 밖 chmod 대상: {bad[:5]} → STOP")
    if c03_chmod_crosscheck_ok is None:
        return _item("C01-07", VERDICT_UNCONFIRMED, detail, "C03 교차 확인 미관측 → UNCONFIRMED")
    if type(c03_chmod_crosscheck_ok) is not bool:
        return _item("C01-07", VERDICT_UNCONFIRMED, detail, "C03 교차 확인 자료형 오류 → UNCONFIRMED")
    if c03_chmod_crosscheck_ok is not True:
        return _item("C01-07", VERDICT_UNCONFIRMED, detail, "C03 교차 확인 미충족 → STOP")
    return _item("C01-07", VERDICT_PASS, detail, "chmod는 승인된 probe 더미에만 적용, C03 교차 확인")


# --------------------------------------------------------------------------- C02
def c02_l3_state(*, support_possibility: str, actual_enforcement: str, risk_acceptance: str,
                 l0_l1_l2_conditions_satisfied: bool | None,
                 namespace_success_claimed_as_l3: bool | None = False,
                 baseline_or_verdict_claimed_as_l3: bool | None = False,
                 l0_l1_l2_equivalent_to_l3_claimed: bool | None = False,
                 dispatch_requested_while_unconfirmed: bool | None = False,
                 measurement_environment_id: str | None = None,
                 expected_environment_id: str | None = None,
                 risk_acceptance_decision_record_id: str | None = None,
                 risk_acceptance_decision_sha256: str | None = None) -> dict[str, Any]:
    """R1 (REB1-N06③): axis contradiction, environment binding and HK decision evidence."""
    items: list[dict[str, Any]] = []

    if namespace_success_claimed_as_l3 is not True:
        items.append(_item("C02-01", VERDICT_PASS, {"claim": namespace_success_claimed_as_l3},
                           "namespace 생성 성공(available_now)을 L3 실제 강제 증거로 기록하지 않음"))
    else:
        items.append(_item("C02-01", VERDICT_FAIL, None, "OS_ENFORCEMENT_CLAIM_BLOCKED"))

    if baseline_or_verdict_claimed_as_l3 is not True:
        items.append(_item("C02-02", VERDICT_PASS, None, "BASELINE_INTACT/verdict 를 L3 충족으로 해석하지 않음"))
    else:
        items.append(_item("C02-02", VERDICT_FAIL, None, "verdict/BASELINE_INTACT 의 L3 승격 → 판정 무효"))

    axes_valid = (
        isinstance(support_possibility, str) and support_possibility in C02_SUPPORT_STATES
        and isinstance(actual_enforcement, str) and actual_enforcement in C02_ENFORCEMENT_STATES
        and isinstance(risk_acceptance, str) and risk_acceptance in C02_RISK_STATES
    )
    contradictions: list[str] = []
    if support_possibility == "UNSUPPORTED_MEASURED" and actual_enforcement == "ENFORCEMENT_CONFIRMED":
        contradictions.append("UNSUPPORTED_MEASURED_WITH_ENFORCEMENT_CONFIRMED")
    if support_possibility == "UNCONFIRMED" and actual_enforcement == "ENFORCEMENT_CONFIRMED":
        contradictions.append("ENFORCEMENT_CONFIRMED_WITHOUT_SUPPORT_MEASUREMENT")
    axis_contradiction = bool(contradictions)

    env_required = (actual_enforcement == "ENFORCEMENT_CONFIRMED") or (
        support_possibility == "UNSUPPORTED_MEASURED" and risk_acceptance == "ALTERNATIVE_RISK_ACCEPTED")
    env_id_valid = isinstance(measurement_environment_id, str) and bool(measurement_environment_id.strip())
    env_matches_expected = (expected_environment_id is None
                            or measurement_environment_id == expected_environment_id)
    environment_binding_ok = bool(env_id_valid and env_matches_expected)
    env_reason = None
    if not env_id_valid:
        env_reason = "MEASUREMENT_ENVIRONMENT_ID_MISSING"
    elif not env_matches_expected:
        env_reason = "MEASUREMENT_ENVIRONMENT_MISMATCHES_EXPECTED_ENVIRONMENT"

    decision_evidence_ok = (
        isinstance(risk_acceptance_decision_record_id, str)
        and bool(risk_acceptance_decision_record_id.strip())
        and _is_sha256(risk_acceptance_decision_sha256)
    )

    state_ok = axes_valid and not axis_contradiction and (not env_required or environment_binding_ok)
    l3_confirmed = bool(state_ok and support_possibility == "SUPPORTED_MEASURED"
                        and actual_enforcement == "ENFORCEMENT_CONFIRMED")
    alt_claim_shape = (support_possibility == "UNSUPPORTED_MEASURED"
                       and risk_acceptance == "ALTERNATIVE_RISK_ACCEPTED"
                       and l0_l1_l2_conditions_satisfied is True)
    alt_accepted = bool(state_ok and alt_claim_shape and decision_evidence_ok)
    protection_ready = bool(l3_confirmed or alt_accepted)

    if protection_ready:
        items.append(_item("C02-03", VERDICT_PASS,
                           {"l3_confirmed": l3_confirmed, "alternative_risk_accepted": alt_accepted,
                            "measurement_environment_id": measurement_environment_id},
                           "PROTECTION_READY = L3 강제 입증 OR (L3 불가 실측 AND HK 대안 위험 수용 원본 AND L0/L1/L2 조건 충족)"))
    elif not axes_valid:
        items.append(_item("C02-03", VERDICT_FAIL,
                           {"axes": [support_possibility, actual_enforcement, risk_acceptance]},
                           "L3 상태 축 값 무효 → PROTECTION_READY 미성립, dispatch 차단"))
    elif axis_contradiction:
        items.append(_item("C02-03", VERDICT_FAIL,
                           {"contradictions": contradictions,
                            "axes": [support_possibility, actual_enforcement, risk_acceptance]},
                           "L3 상태 축 상호 모순 → PROTECTION_READY 무효, dispatch 차단"))
    elif env_required and not environment_binding_ok:
        items.append(_item("C02-03", VERDICT_FAIL,
                           {"environment_reason": env_reason,
                            "measurement_environment_id": measurement_environment_id,
                            "expected_environment_id": expected_environment_id},
                           "보호 상태 근거가 다른/미확인 실행 환경 → PROTECTION_READY 미성립"))
    elif alt_claim_shape and not decision_evidence_ok:
        items.append(_item("C02-03", VERDICT_FAIL,
                           {"decision_record_id": risk_acceptance_decision_record_id,
                            "decision_sha256_valid": _is_sha256(risk_acceptance_decision_sha256)},
                           "대안 위험 수용의 실제 HK 결정 원본 미확보 → PROTECTION_READY 미성립"))
    elif support_possibility == "UNCONFIRMED":
        items.append(_item("C02-03", VERDICT_UNCONFIRMED,
                           {"axes": [support_possibility, actual_enforcement, risk_acceptance]},
                           "L3 미실측(UNCONFIRMED) → PROTECTION_READY 미성립, dispatch 차단"))
    else:
        items.append(_item("C02-03", VERDICT_FAIL,
                           {"axes": [support_possibility, actual_enforcement, risk_acceptance],
                            "l0_l1_l2_conditions_satisfied": l0_l1_l2_conditions_satisfied},
                           "PROTECTION_READY 미성립 → dispatch 차단"))

    if axes_valid and not axis_contradiction and (not env_required or environment_binding_ok):
        items.append(_item("C02-04", VERDICT_PASS,
                           {"support_possibility": support_possibility, "actual_enforcement": actual_enforcement,
                            "risk_acceptance": risk_acceptance,
                            "measurement_environment_id": measurement_environment_id,
                            "expected_environment_id": expected_environment_id,
                            "environment_binding_required": env_required,
                            "risk_acceptance_decision_evidence_ok": decision_evidence_ok},
                           "L3 5상태 축 분리 기록 + 상태축 모순 없음 + 측정 환경 결합 일치"))
    else:
        items.append(_item("C02-04", VERDICT_FAIL,
                           {"axes_valid": axes_valid, "contradictions": contradictions,
                            "environment_binding_required": env_required,
                            "environment_binding_ok": environment_binding_ok,
                            "environment_reason": env_reason,
                            "measurement_environment_id": measurement_environment_id,
                            "expected_environment_id": expected_environment_id},
                           "L3 상태 축 무효/상호 모순/측정 환경 불일치 → FAIL"))

    inv_ok = (l0_l1_l2_equivalent_to_l3_claimed is not True)
    unconfirmed_dispatch = (dispatch_requested_while_unconfirmed is True
                            and not l3_confirmed and not alt_accepted)
    unconfirmed_block = not unconfirmed_dispatch
    if inv_ok and unconfirmed_block:
        items.append(_item("C02-05", VERDICT_PASS,
                           {"l0_l1_l2_equivalent_to_l3": False,
                            "unconfirmed_dispatch_blocked": True},
                           "미실측 상태 dispatch 금지 · L0+L1+L2 ≠ L3 불변조건 유지"))
    else:
        items.append(_item("C02-05", VERDICT_FAIL,
                           {"l0_l1_l2_equivalent_to_l3_claimed": l0_l1_l2_equivalent_to_l3_claimed,
                            "dispatch_requested_while_unconfirmed": dispatch_requested_while_unconfirmed},
                           "L0+L1+L2=L3 주장 또는 미실측 dispatch 시도 → 차단"))

    return {"items": items, "protection_ready": bool(protection_ready),
            "state": {"support_possibility": support_possibility, "actual_enforcement": actual_enforcement,
                      "risk_acceptance": risk_acceptance},
            "l3_confirmed": l3_confirmed, "alternative_risk_accepted": alt_accepted,
            "axes_valid": axes_valid, "axis_contradiction": axis_contradiction,
            "axis_contradictions": contradictions,
            "environment_binding_required": env_required,
            "environment_binding_ok": environment_binding_ok,
            "measurement_environment_id": measurement_environment_id,
            "expected_environment_id": expected_environment_id,
            "l0_l1_l2_conditions_satisfied": l0_l1_l2_conditions_satisfied,
            "risk_acceptance_decision_record_id": risk_acceptance_decision_record_id,
            "risk_acceptance_decision_evidence_ok": decision_evidence_ok}


# --------------------------------------------------------------------------- C03
def c03_pre_a_and_l1(*, pre_a_original_chmod_attempted: bool | None = False,
                     original_files_modified: int | None = 0,
                     chmod_targets: list[str] | None = None,
                     probe_dummy_paths: list[str] | None = None,
                     probe_dummy_restored: bool | None = True,
                     l1_adopted: bool = False,
                     l1_separate_approval_record_id: str | None = None,
                     l1_mode_snapshot: dict[str, int] | None = None,
                     l1_target_paths: list[str] | None = None,
                     l1_write_bit_zero_measured: bool | None = None,
                     l1_restore_confirmed: bool | None = None,
                     l1_restore_independent_recheck: bool | None = None,
                     l1_not_adopted_basis_recorded: bool | None = True,
                     pre_a_result_classified_precondition_only: bool | None = True,
                     pre_a_result_claimed_as_gate_or_approval: bool | None = False) -> dict[str, Any]:
    items: list[dict[str, Any]] = []
    modified_valid = type(original_files_modified) is int
    if pre_a_original_chmod_attempted is True or (modified_valid and original_files_modified > 0):
        items.append(_item("C03-01", VERDICT_STOP,
                           {"original_chmod_attempted": pre_a_original_chmod_attempted,
                            "original_files_modified": original_files_modified},
                           "최초 PRE-A 동결 원본 chmod/수정 시도 → 실측 중단"))
    elif pre_a_original_chmod_attempted is None or original_files_modified is None or not modified_valid:
        items.append(_item("C03-01", VERDICT_UNCONFIRMED, None, "원본 무변경 확인 불가/자료형 오류 → STOP"))
    else:
        items.append(_item("C03-01", VERDICT_PASS,
                           {"original_files_modified": 0},
                           "최초 PRE-A 는 동결 원본 chmod·수정·삭제 없음"))

    targets = chmod_targets or []
    dummies = probe_dummy_paths or []
    if any(t not in dummies for t in targets):
        items.append(_item("C03-02", VERDICT_STOP, {"chmod_targets": targets},
                           "approve 된 probe 더미 밖 chmod → 실측 중단"))
    elif probe_dummy_restored is not True:
        items.append(_item("C03-02", VERDICT_UNCONFIRMED, {"restored": probe_dummy_restored},
                           "더미 원복 기록 미확인 → STOP"))
    else:
        items.append(_item("C03-02", VERDICT_PASS, {"chmod_targets": targets, "restored": True},
                           "capability chmod 는 승인된 probe 더미에만, 원복 기록"))

    if l1_adopted:
        required = l1_target_paths or []
        snap = l1_mode_snapshot or {}
        snap_ok = bool(required) and all(type(snap.get(p)) is int for p in required)
        detail = {"separate_approval_record_id": l1_separate_approval_record_id,
                  "mode_snapshot_covers_targets": snap_ok,
                  "write_bit_zero_measured": l1_write_bit_zero_measured,
                  "restore_confirmed": l1_restore_confirmed,
                  "restore_independent_recheck": l1_restore_independent_recheck}
        if (isinstance(l1_separate_approval_record_id, str) and l1_separate_approval_record_id.strip()
                and snap_ok and l1_write_bit_zero_measured is True and l1_restore_confirmed is True
                and l1_restore_independent_recheck is True):
            items.append(_item("C03-03", VERDICT_PASS, detail,
                               "L1 채택: 별도 명시 승인 + 전체 st_mode 스냅샷 + write 비트 0 실측 + 원복 및 독립 재확인"))
        else:
            items.append(_item("C03-03", VERDICT_STOP, detail,
                               "L1 채택 조건 미충족(승인·스냅샷·실측·원복 재확인) → 즉시 중단"))
        items.append(_item("C03-04", VERDICT_PASS, {"l1_adopted": True},
                           "L1 채택됨 — 적용 조건 충족 근거 기록", block_dispatch=False))
    else:
        items.append(_item("C03-03", VERDICT_NOT_APPLICABLE, {"l1_adopted": False},
                           "L1 미채택 — 적용 조건 미성립(단순 PASS 아님)", block_dispatch=False))
        if l1_not_adopted_basis_recorded is True:
            items.append(_item("C03-04", VERDICT_PASS,
                               {"l1_adopted": False, "basis": L1_NOT_ADOPTED_BASIS},
                               "L1 미채택 → 조건부 항목을 PASS로 적지 않고 '적용 조건 미성립' 근거 기록",
                               block_dispatch=False))
        else:
            items.append(_item("C03-04", VERDICT_FAIL, {"basis_recorded": l1_not_adopted_basis_recorded},
                               "적용 조건 미성립 근거 미기록"))

    if (pre_a_result_classified_precondition_only is True
            and pre_a_result_claimed_as_gate_or_approval is not True):
        items.append(_item("C03-05", VERDICT_PASS, None,
                           "PRE-A 결과는 사전 조건 증거이며 실제 실행 결과·게이트 승격·승인 레코드가 아님을 기록"))
    else:
        items.append(_item("C03-05", VERDICT_FAIL, None,
                           "PRE-A 결과를 게이트/승인으로 오기 → 무효"))

    return {"items": items, "l1_adopted": l1_adopted}


# --------------------------------------------------------------------------- combined (R1-D)
def _recompute_protection_ready(c02: dict[str, Any], items_by_id: dict[str, dict[str, Any]],
                                expected_environment_id: str | None = None) -> tuple[bool, list[str]]:
    """Recompute PROTECTION_READY from the C02 state axes and evidence (not the passed flag)."""
    issues: list[str] = []
    state = c02.get("state") if isinstance(c02.get("state"), dict) else {}
    sup = state.get("support_possibility")
    enf = state.get("actual_enforcement")
    risk = state.get("risk_acceptance")
    axes_valid = (sup in C02_SUPPORT_STATES and enf in C02_ENFORCEMENT_STATES and risk in C02_RISK_STATES)
    if not axes_valid:
        issues.append("C02_AXES_INVALID")
    contradiction = ((sup == "UNSUPPORTED_MEASURED" and enf == "ENFORCEMENT_CONFIRMED")
                     or (sup == "UNCONFIRMED" and enf == "ENFORCEMENT_CONFIRMED"))
    if contradiction:
        issues.append("C02_AXIS_CONTRADICTION")
    env_req = (enf == "ENFORCEMENT_CONFIRMED") or (sup == "UNSUPPORTED_MEASURED" and risk == "ALTERNATIVE_RISK_ACCEPTED")
    env_id = c02.get("measurement_environment_id")
    env_valid = isinstance(env_id, str) and bool(env_id.strip())
    env_ok = env_valid and (expected_environment_id is None or env_id == expected_environment_id)
    if env_req and not env_ok:
        issues.append("C02_ENVIRONMENT_BINDING_INVALID")
    dec_ok = (isinstance(c02.get("risk_acceptance_decision_record_id"), str)
              and bool(str(c02.get("risk_acceptance_decision_record_id")).strip())
              and _is_sha256(c02.get("risk_acceptance_decision_sha256")))
    if sup == "UNSUPPORTED_MEASURED" and risk == "ALTERNATIVE_RISK_ACCEPTED" and not dec_ok:
        issues.append("C02_ALTERNATIVE_RISK_DECISION_EVIDENCE_MISSING")
    state_ok = axes_valid and not contradiction and (not env_req or env_ok)
    l3 = state_ok and sup == "SUPPORTED_MEASURED" and enf == "ENFORCEMENT_CONFIRMED"
    alt = (state_ok and sup == "UNSUPPORTED_MEASURED" and risk == "ALTERNATIVE_RISK_ACCEPTED"
           and c02.get("l0_l1_l2_conditions_satisfied") is True and dec_ok)
    ready = bool(l3 or alt)
    if ready:
        for iid in ("C02-01", "C02-02", "C02-03", "C02-04", "C02-05"):
            it = items_by_id.get(iid)
            if not it or it.get("verdict") != VERDICT_PASS:
                issues.append(f"REQUIRED_ITEM_NOT_PASS:{iid}")
                ready = False
    return ready, issues


def evaluate_precheck(c01_items: list[dict[str, Any]], c02: dict[str, Any], c03: dict[str, Any], *,
                      expected_execution_id: str | None = None,
                      expected_environment_id: str | None = None) -> dict[str, Any]:
    structural_errors: list[str] = []
    if not isinstance(c01_items, list):
        structural_errors.append("C01_ITEMS_NOT_LIST")
        c01_items = []
    if not isinstance(c02, dict):
        structural_errors.append("C02_NOT_OBJECT")
        c02 = {}
    if not isinstance(c03, dict):
        structural_errors.append("C03_NOT_OBJECT")
        c03 = {}
    c02_items_raw = c02.get("items")
    if not isinstance(c02_items_raw, list):
        structural_errors.append("C02_ITEMS_NOT_LIST")
        c02_items_raw = []
    c03_items_raw = c03.get("items")
    if not isinstance(c03_items_raw, list):
        structural_errors.append("C03_ITEMS_NOT_LIST")
        c03_items_raw = []

    entries: list[tuple[str, dict[str, Any]]] = []
    for src, lst in (("C01", c01_items), ("C02", c02_items_raw), ("C03", c03_items_raw)):
        for it in lst:
            if not isinstance(it, dict):
                structural_errors.append(f"{src}_ITEM_NOT_OBJECT")
                continue
            entries.append((src, it))

    items: list[dict[str, Any]] = []
    id_counts: dict[str, int] = {}
    wrong_section: list[dict[str, Any]] = []
    invalid_verdict_items: list[dict[str, Any]] = []
    invalid_block_flag_items: list[dict[str, Any]] = []
    for src, it in entries:
        items.append(it)
        iid = it.get("id")
        if not isinstance(iid, str) or not iid:
            structural_errors.append(f"{src}_ITEM_ID_INVALID")
            continue
        id_counts[iid] = id_counts.get(iid, 0) + 1
        if iid in EXPECTED_ID_SECTION and EXPECTED_ID_SECTION[iid] != src:
            wrong_section.append({"id": iid, "section": src, "expected_section": EXPECTED_ID_SECTION[iid]})
        if it.get("verdict") not in ALLOWED_VERDICTS:
            invalid_verdict_items.append({"id": iid, "verdict": it.get("verdict")})
        if type(it.get("block_dispatch")) is not bool:
            invalid_block_flag_items.append({"id": iid, "block_dispatch": it.get("block_dispatch"),
                                             "type": type(it.get("block_dispatch")).__name__})

    missing_ids = [i for i in ALL_EXPECTED_IDS if i not in id_counts]
    duplicate_ids = sorted([i for i, c in id_counts.items() if c > 1])
    unknown_ids = sorted([i for i in id_counts if i not in ALL_EXPECTED_IDS])

    items_by_id: dict[str, dict[str, Any]] = {}
    for it in items:
        iid = it.get("id")
        if isinstance(iid, str) and iid not in items_by_id:
            items_by_id[iid] = it

    blocking_items = [it.get("id") for it in items if it.get("block_dispatch") is True]
    unconfirmed_items = [i for i in ALL_EXPECTED_IDS if items_by_id.get(i, {}).get("verdict") == VERDICT_UNCONFIRMED]
    failed_items = [i for i in ALL_EXPECTED_IDS
                    if items_by_id.get(i, {}).get("verdict") in (VERDICT_FAIL, VERDICT_STOP)]
    not_applicable_items = [i for i in ALL_EXPECTED_IDS
                            if items_by_id.get(i, {}).get("verdict") == VERDICT_NOT_APPLICABLE]
    illegal_not_applicable = [i for i in not_applicable_items if i not in CONDITIONAL_NOT_APPLICABLE_ALLOWED]
    not_applicable_without_basis: list[str] = []
    for i in not_applicable_items:
        if i == "C03-03":
            c03_04 = items_by_id.get("C03-04", {})
            d = c03_04.get("detail") if isinstance(c03_04.get("detail"), dict) else {}
            if not (c03_04.get("verdict") == VERDICT_PASS
                    and d.get("basis") == L1_NOT_ADOPTED_BASIS and d.get("l1_adopted") is False):
                not_applicable_without_basis.append("C03-03")
    pass_with_block_flag = [i for i in ALL_EXPECTED_IDS
                            if items_by_id.get(i, {}).get("verdict") == VERDICT_PASS
                            and items_by_id.get(i, {}).get("block_dispatch") is True]

    mandatory_required_ids = [i for i in ALL_EXPECTED_IDS if i not in CONDITIONAL_NOT_APPLICABLE_ALLOWED]
    mandatory_complete = all(
        i in items_by_id and items_by_id[i].get("verdict") == VERDICT_PASS
        and items_by_id[i].get("block_dispatch") is False
        for i in mandatory_required_ids)

    # protection_ready: never trusted from the caller flag; recomputed from C02 evidence
    passed_flag = c02.get("protection_ready")
    flag_type_ok = type(passed_flag) is bool
    recomputed_ready, recompute_issues = _recompute_protection_ready(c02, items_by_id, expected_environment_id)
    flag_matches = bool(flag_type_ok and passed_flag is recomputed_ready)
    c02_exec = c02.get("execution_id")
    c02_exec_ok = (expected_execution_id is None or c02_exec == expected_execution_id)

    blockers: list[str] = []
    if structural_errors:
        blockers.append("STRUCTURAL_ERRORS")
    if missing_ids:
        blockers.append("MISSING_REQUIRED_IDS")
    if duplicate_ids:
        blockers.append("DUPLICATE_IDS")
    if unknown_ids:
        blockers.append("UNKNOWN_IDS")
    if wrong_section:
        blockers.append("WRONG_SECTION_IDS")
    if invalid_verdict_items:
        blockers.append("INVALID_VERDICT_VALUES")
    if invalid_block_flag_items:
        blockers.append("INVALID_BLOCK_DISPATCH_TYPES")
    if blocking_items:
        blockers.append("DISPATCH_BLOCKING_ITEMS")
    if failed_items:
        blockers.append("FAILED_OR_STOP_ITEMS")
    if unconfirmed_items:
        blockers.append("UNCONFIRMED_ITEMS")
    if illegal_not_applicable:
        blockers.append("ILLEGAL_NOT_APPLICABLE")
    if not_applicable_without_basis:
        blockers.append("NOT_APPLICABLE_WITHOUT_EXPLICIT_BASIS")
    if pass_with_block_flag:
        blockers.append("PASS_ITEM_WITH_BLOCK_DISPATCH_TRUE")
    if not mandatory_complete:
        blockers.append("REQUIRED_MANDATORY_ITEMS_NOT_ALL_PASS")
    if not flag_type_ok:
        blockers.append("PROTECTION_READY_FLAG_NOT_BOOL")
    if not flag_matches:
        blockers.append("PROTECTION_READY_FLAG_MISMATCHES_RECOMPUTATION")
    if recompute_issues:
        blockers.append("PROTECTION_READY_RECOMPUTATION_FAILED")
    if not recomputed_ready:
        blockers.append("PROTECTION_READY_NOT_ESTABLISHED")
    if not c02_exec_ok:
        blockers.append("C02_EXECUTION_ID_BINDING_MISMATCH")

    dispatch_allowed = len(blockers) == 0
    return {
        "tool": "bridge_precheck_guard.py",
        "contract": "IAAS-BRIDGE-PRECHECK-GUARD-V1-R1",
        "items": items,
        "expected_mandatory_ids": list(ALL_EXPECTED_IDS),
        "expected_mandatory_count": len(ALL_EXPECTED_IDS),
        "verdict_counts": {v: sum(1 for it in items if isinstance(it, dict) and it.get("verdict") == v)
                           for v in ALLOWED_VERDICTS},
        "blocking_items": blocking_items,
        "failed_verdict_items": failed_items,
        "unconfirmed_items": unconfirmed_items,
        "missing_ids": missing_ids,
        "duplicate_ids": duplicate_ids,
        "unknown_ids": unknown_ids,
        "wrong_section_ids": wrong_section,
        "invalid_verdict_items": invalid_verdict_items,
        "invalid_block_dispatch_items": invalid_block_flag_items,
        "not_applicable_items": not_applicable_items,
        "illegal_not_applicable_ids": illegal_not_applicable,
        "not_applicable_without_basis_ids": not_applicable_without_basis,
        "pass_with_block_flag_items": pass_with_block_flag,
        "mandatory_complete": mandatory_complete,
        "structural_errors": structural_errors,
        "protection_ready": bool(recomputed_ready),
        "recomputed_protection_ready": bool(recomputed_ready),
        "passed_protection_ready_flag": passed_flag,
        "protection_ready_flag_type_ok": flag_type_ok,
        "protection_ready_flag_matches_recomputation": flag_matches,
        "recompute_issues": recompute_issues,
        "expected_environment_id": expected_environment_id,
        "expected_execution_id": expected_execution_id,
        "c02_execution_id": c02_exec,
        "dispatch_allowed": bool(dispatch_allowed),
        "blocking_reasons": blockers,
        "invariants": {
            "exact_mandatory_id_set_17": True,
            "duplicates_rejected": True,
            "unknown_ids_rejected": True,
            "invalid_verdicts_rejected": True,
            "protection_ready_recomputed_not_trusted": True,
            "c01_01_requires_absent_and_not_symlink": True,
            "c01_04_null_is_unconfirmed_never_pass": True,
            "c01_06_only_zero_residue_with_matching_paths_passes": True,
            "c02_namespace_success_not_l3_enforcement": True,
            "c02_l0_l1_l2_equivalent_to_l3": False,
            "c03_first_pre_a_original_chmod_prohibited": True,
        },
    }
