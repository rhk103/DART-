"""R2-B03 — 사전 $0 추가 과금 차단·집행 가능한 사용량 한도 예산 가드 (오프라인).

EXEC-READY-01-R1 보완:
  - ER-N03: 검증된 계약 → 사전검사 성공 → 승인 유효성·미소비 확인 → 영속적 단일 승인 소비
            → 사건 생성 → 허용 업무 단계 시작 → 실행 전 잔여량 확인 → 호출 → 사용량·원장 확정을
            하나의 강제 경로로 연결한다. 어떤 단계든 선행 조건이 없으면 FAIL_CLOSED.
  - ER-N04: 사후 계량(ACCOUNTING)·초과 탐지(DETECTION)·실행 전/중 차단(ENFORCEMENT)을 구분한다.
            시간·출력·요청 수는 사전/실행 중 차단 경로를 제공하고, 비캐시 입력은 별도 보조 지표로
            분리하며 실제 Business 총사용량 단위(`business_total_usage`)와 동일시하지 않는다.
  - ER-N05: 자동 상태 분류기는 최고 정상 상태로 `COMPLETED_REVIEW_REQUIRED`만 반환한다.
            `PILOT_ACCEPTED`는 독립 심사 + HK 유효 결정에 결속된 명시적 전이로만 기록한다.
            사고 신호는 정상 출력 여부와 무관하게 우선하며, 불확실성·복합 장애 조건을 보존한다.

정직한 한계: 합성 장부·합성 계정 상태에 대한 집행기다. 실제 ChatGPT Business 계정의 잔여량·추가
과금 차단·실제 청구액·실제 서비스 요청 강제 수단은 오프라인에서 확인할 수 없다
→ `BUSINESS_REMAINING_USAGE = UNVERIFIED`, `BUSINESS_ADDITIONAL_COST_CONTROL = UNVERIFIED`,
`actual_billing_microusd = null`, 실제 계정 집행 `UNVERIFIED`.
"""
from __future__ import annotations

import copy
import math
from datetime import datetime

import common as c
import input_pin
import isolation

TASK_LIMIT_KEYS = {
    "initial_audit": ("initial_audit_tasks", "max_initial_audit_tasks"),
    "auditor_review": ("auditor_review_tasks", "max_auditor_review_tasks"),
    "developer_response": ("developer_responses", "max_developer_responses"),
    "recovery_check": ("recovery_checks", "max_recovery_checks"),
    "second_line_review": ("second_line_reviews", "max_second_line_reviews"),
}

BASE_LIMIT_FIELDS = (
    "max_cases",
    "max_initial_audit_tasks",
    "max_auditor_review_tasks",
    "max_developer_responses",
    "max_recovery_checks",
    "max_second_line_reviews",
)

# 파일럿 제안 고정 범위: 사건 1·각 업무 단계 1회. 이 범위를 넘는 상한 확대는 거부한다.
PILOT_FIXED_BASE_LIMITS = {
    "max_cases": 1,
    "max_initial_audit_tasks": 1,
    "max_auditor_review_tasks": 1,
    "max_developer_responses": 1,
    "max_recovery_checks": 1,
    "max_second_line_reviews": 1,
}

HK_REQUIRED_LIMITS = (
    "max_model_service_requests",
    "max_total_usage",
    "max_elapsed_seconds",
    "max_output_volume",
)

# 승인된 실제 계정 총사용량 단위(가칭). 비캐시 입력 지표와 구분한다.
APPROVED_USAGE_UNIT = "business_total_usage"
AUXILIARY_USAGE_UNIT = "uncached_input_tokens"

USAGE_UNIT = APPROVED_USAGE_UNIT  # 하위 호환 상수(승인 단위)

ENFORCEMENT_FLAGS = (
    "pre_run_charge_block_enforced",
    "hard_elapsed_termination_enforced",
    "output_cap_enforced",
    "usage_metering_verified",
    "single_use_approval_enforced",
)

OUTCOME_STATUSES = (
    "REFUSED_BEFORE_START",
    "STOPPED",
    "INCOMPLETE",
    "INCIDENT_BLOCKED",
    "COMPLETED_REVIEW_REQUIRED",
    "PILOT_ACCEPTED",
)

TERMINAL_STATES = ("STOPPED", "INCOMPLETE", "INCIDENT_BLOCKED")

ACCIDENT_FLAGS = (
    "unauthorized_write",
    "input_change_trace",
    "sensitive_transmission_suspected",
    "pre_run_state_write_conflict",
)

STOP_FLAGS = (
    "approval_expired_while_running",
    "timeout",
    "hard_time_limit_terminated",
    "output_cap_blocked",
)

INCOMPLETE_FLAGS = (
    "usage_unverified",
    "ledger_record_failed",
    "approval_duplicate_uncertain",
    "approval_consumption_uncertain",
)

ENFORCEMENT_SEPARATION = {
    "accounting": "IMPLEMENTED_SYNTHETIC",
    "detection": "IMPLEMENTED_SYNTHETIC",
    "enforcement": {
        "elapsed_hard_termination": "ENFORCED_OFFLINE_SUPPLIED_CLOCK",
        "output_cap": "ENFORCED_OFFLINE_BEFORE_ACCEPT",
        "service_request_cap": "ENFORCED_OFFLINE_BEFORE_ACCOUNTING",
        "approved_usage_unit_total": "ENFORCED_OFFLINE_ON_SUPPLIED_METER",
        "auxiliary_uncached_input": "ENFORCED_OFFLINE_AUXILIARY_ONLY",
    },
    "real_account_remaining_usage": "UNVERIFIED",
    "real_additional_charge_block": "UNVERIFIED",
    "business_metering_equivalence": "UNVERIFIED",
}


def token_breakdown(total_input: int, cached_input: int) -> dict:
    """전체 입력과 캐시 입력을 구분해 비캐시 입력을 계산한다(R2-M01)."""
    if (
        not isinstance(total_input, int)
        or isinstance(total_input, bool)
        or not isinstance(cached_input, int)
        or isinstance(cached_input, bool)
        or total_input < 0
        or cached_input < 0
        or cached_input > total_input
    ):
        raise ValueError("INVALID_TOKEN_BREAKDOWN")
    uncached = total_input - cached_input
    ratio = round(cached_input / total_input * 100, 2) if total_input else 0.0
    return {
        "total_input": total_input,
        "cached_input": cached_input,
        "uncached_input": uncached,
        "cached_ratio_pct": ratio,
    }


def _is_pos_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool) and v > 0


def _is_nonneg_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool) and v >= 0


def _is_finite_nonneg_number(v) -> bool:
    return (
        isinstance(v, (int, float))
        and not isinstance(v, bool)
        and math.isfinite(float(v))
        and float(v) >= 0
    )


def _parse_ts(value):
    if isinstance(value, datetime):
        return value
    if not isinstance(value, str) or not value:
        return None
    text = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        return None


def _contract_sha256(contract: dict) -> str:
    return c.canonical_sha256(contract)


def preflight(contract: dict, account_state: dict, *, manifest: dict | None = None, policy_sha256: str | None = None) -> dict:
    """실행 전 계약·계정 상태를 판정한다. 하나라도 미확인·미강제면 FAIL_CLOSED.

    R1-F01: 승인 계약에 사건·승인 ID와 입력 핀·매니페스트·지시문·정책 핀 해시가
    고정돼 있어야 하며, 매니페스트가 주어지면 승인 대상과 대조한다.
    """
    reasons = []
    if not isinstance(contract, dict):
        return c.decision(False, ["CONTRACT_MISSING"])
    if not isinstance(account_state, dict):
        account_state = {}

    # 0) 승인 계약 핀 결속(R1-F01) — 입력·지시문·정책 핀 없이 실행 계약을 만들 수 없다.
    expected_policy = policy_sha256 if policy_sha256 is not None else isolation.BASELINE_MATRIX_SHA256
    pin_fmt = input_pin.verify_contract_pin_format(contract)
    if not pin_fmt["ok"]:
        reasons.extend(pin_fmt["reason_codes"])
    if manifest is not None:
        pin_bind = input_pin.verify_contract_pin_binding(
            contract,
            manifest,
            expected_policy_sha256=expected_policy,
            expected_case_id=contract.get("case_id"),
            expected_approval_id=contract.get("approval_id"),
        )
        reasons.extend(pin_bind["reason_codes"])
        if isinstance(manifest, dict) and contract.get("case_id") != manifest.get("case_id"):
            reasons.append("CONTRACT_CASE_MISMATCH:manifest_case_id")
    elif contract.get("policy_sha256") != expected_policy:
        reasons.append("CONTRACT_POLICY_MISMATCH:policy_sha256")

    # 1) 추가 과금 상한 $0 고정.
    ceiling = contract.get("additional_charge_ceiling_microusd")
    if ceiling is None:
        reasons.append("ADDITIONAL_CHARGE_CEILING_MISSING")
    elif not isinstance(ceiling, int) or isinstance(ceiling, bool) or ceiling != 0:
        reasons.append("ADDITIONAL_CHARGE_CEILING_NONZERO")

    # 2) 업무 단계 상한 — 파일럿 고정 계약 범위(각 1회)와 정확히 일치해야 한다.
    for f in BASE_LIMIT_FIELDS:
        v = contract.get(f)
        if not _is_pos_int(v):
            reasons.append(f"INVALID_LIMIT:{f}")
        elif v != PILOT_FIXED_BASE_LIMITS[f]:
            reasons.append(f"PILOT_CONTRACT_LIMIT_EXCEEDED:{f}")
    retries = contract.get("automatic_retries")
    if retries is None:
        reasons.append("AUTOMATIC_RETRIES_MISSING")
    elif retries != 0 or isinstance(retries, bool):
        reasons.append("AUTOMATIC_RETRIES_NOT_ZERO")

    # 3) HK 결정 항목(미정이면 실행 전 차단).
    for f in HK_REQUIRED_LIMITS:
        if not _is_pos_int(contract.get(f)):
            reasons.append(f"LIMIT_UNDECIDED_PENDING_HK:{f}")

    # 4) 사용량 단위 결속 — 승인 단위와 잔여량 단위가 일치해야 한다.
    if contract.get("max_total_usage_unit") != APPROVED_USAGE_UNIT:
        if "max_total_usage_unit" not in contract:
            reasons.append("USAGE_UNIT_MISSING:max_total_usage_unit")
        else:
            reasons.append("USAGE_UNIT_MISMATCH:max_total_usage_unit")
    if account_state.get("business_remaining_usage_unit") != APPROVED_USAGE_UNIT:
        if "business_remaining_usage_unit" not in account_state:
            reasons.append("USAGE_UNIT_MISSING:business_remaining_usage_unit")
        else:
            reasons.append("USAGE_UNIT_MISMATCH:business_remaining_usage_unit")
    # 비캐시 입력은 별도 보조 지표(승인 계약에 별도 상한·단위가 있어야 함).
    if not _is_pos_int(contract.get("auxiliary_uncached_input_limit")):
        reasons.append("INVALID_LIMIT:auxiliary_uncached_input_limit")
    if contract.get("auxiliary_uncached_input_unit") != AUXILIARY_USAGE_UNIT:
        reasons.append("USAGE_UNIT_MISMATCH:auxiliary_uncached_input_unit")

    # 5) 집행 수단 검증.
    enf = contract.get("enforcement")
    if not isinstance(enf, dict):
        reasons.append("ENFORCEMENT_CAPABILITY_UNVERIFIED:missing")
    else:
        for flag in ENFORCEMENT_FLAGS:
            if enf.get(flag) is not True:
                reasons.append(f"ENFORCEMENT_CAPABILITY_UNVERIFIED:{flag}")

    # 6) 계정 상태 — 잔여량·추가 과금 차단·청구액·동시 사용·귀속.
    rem = account_state.get("business_remaining_usage")
    if rem is None or rem == "UNVERIFIED" or not _is_nonneg_int(rem):
        reasons.append("REMAINING_USAGE_UNVERIFIED")
    elif rem <= 0:
        reasons.append("REMAINING_USAGE_EXHAUSTED")
    elif _is_pos_int(contract.get("max_total_usage")) and contract.get("max_total_usage") > rem:
        reasons.append("CONTRACT_LIMIT_EXCEEDS_REMAINING_USAGE")

    if account_state.get("business_additional_cost_control") != "ENFORCED_ZERO_CHARGE_STOP":
        reasons.append("ADDITIONAL_COST_CONTROL_UNVERIFIED")

    if account_state.get("actual_billing_microusd") is not None:
        reasons.append("ACTUAL_BILLING_MUST_BE_NULL_PRERUN")

    if account_state.get("concurrent_account_usage") != "NONE":
        reasons.append("CONCURRENT_ACCOUNT_USAGE_UNVERIFIED")

    if account_state.get("usage_attribution_verified") is not True:
        reasons.append("USAGE_ATTRIBUTION_UNVERIFIED")

    return c.decision(
        not reasons,
        reasons,
        {
            "ceiling_microusd": ceiling if isinstance(ceiling, int) else None,
            "actual_billing_microusd": account_state.get("actual_billing_microusd"),
            "contract_sha256": _contract_sha256(contract),
            "approved_usage_unit": contract.get("max_total_usage_unit"),
            "auxiliary_usage_unit": contract.get("auxiliary_uncached_input_unit"),
            "verdict_scope": "SYNTHETIC_CONTRACT_ONLY_ACCOUNT_STATE_UNVERIFIED_IN_REAL_ENV",
            "enforcement_separation": ENFORCEMENT_SEPARATION,
        },
    )


class BudgetGuard:
    """단일 강제 경로 집행기.

    검증된 계약(preflight) → 승인 소비(영속 단일 사용) → 사건 → 허용 업무 단계 →
    실행 전 잔여량 확인 → 호출 → 계량·탐지. 종료 상태(STOPPED/INCOMPLETE/INCIDENT_BLOCKED)
    이후에는 같은 승인으로 신규 호출·업무 단계를 시작할 수 없다.
    """

    def __init__(self, contract: dict, *, store=None, now: str | datetime | None = None):
        self.contract = copy.deepcopy(contract) if isinstance(contract, dict) else {}
        self.store = store
        self.now = now
        self.preflight_passed = False
        self.bound_contract_sha256 = None
        self.account_state_snapshot = None
        self.approved_manifest_sha256 = None
        self.approved_pin_sha256 = None
        self.counts = {
            "cases": 0,
            "initial_audit_tasks": 0,
            "auditor_review_tasks": 0,
            "developer_responses": 0,
            "recovery_checks": 0,
            "second_line_reviews": 0,
        }
        self.open_cases = {}
        self.consumed_approvals = []
        self.approval_consumed = False
        self.active_case = None
        self.active_task = None
        self.tasks_started = []
        self.in_flight = None
        self.inflight_observation = None
        self.reconciliation = []
        self.persistence_failed = False
        self.persistence_failure_reasons = []
        self.case_outcome_status = None
        self.outcome_locked = False
        self.recovered_from_state = False
        self.recovery_state_status = None
        self.used_invocations = set()
        self.state = "INIT"
        self.uncertain_transmissions = []
        self.rejected_metering = []
        self.run_started_at = None
        self.ledger = {
            "invocations": [],
            "metered_requests": 0,
            "total_input_tokens": 0,
            "cached_input_tokens": 0,
            "uncached_input_tokens": 0,
            "output_tokens": 0,
            "elapsed_seconds": 0.0,
            "output_bytes": 0,
            "business_total_usage": 0,
        }

    # ----- 내부 헬퍼 ------------------------------------------------------
    def _contract_unchanged(self) -> bool:
        return self.bound_contract_sha256 is not None and _contract_sha256(self.contract) == self.bound_contract_sha256

    def _now_ts(self, now=None):
        if now is not None:
            return _parse_ts(now)
        return _parse_ts(self.now)

    def _window_check(self, now=None):
        reasons = []
        start = _parse_ts(self.contract.get("approval_valid_from"))
        end = _parse_ts(self.contract.get("approval_valid_until"))
        if start is None or end is None or end <= start:
            return ["APPROVAL_WINDOW_INVALID"]
        t = self._now_ts(now)
        if t is None:
            return ["APPROVAL_TIME_UNVERIFIED"]
        try:
            if t.tzinfo is None or start.tzinfo is None:
                return ["APPROVAL_WINDOW_INVALID"]
            if t < start:
                reasons.append("APPROVAL_NOT_YET_VALID")
            if t > end:
                reasons.append("APPROVAL_EXPIRED")
        except TypeError:
            reasons.append("APPROVAL_WINDOW_INVALID")
        return reasons

    def _terminal_lock(self):
        reasons = []
        if self.state in TERMINAL_STATES:
            reasons.append(f"TERMINAL_STATE_LOCKOUT:{self.state}")
        if self.outcome_locked:
            reasons.append(f"OUTCOME_LOCKOUT:{self.case_outcome_status or 'UNKNOWN'}")
        return reasons

    def _persist_case(self):
        """사건 상태를 영속 저장한다. 실패를 무시하지 않고 호출자에게 FAIL_CLOSED로 돌려준다."""
        if self.store is None or not self.active_case:
            return c.decision(True, [], {"persisted": False})
        try:
            existing = self.store.read_state(self.active_case) or {}
            existing.update(
                {
                    "schema": "iaas.budget_case_state.1",
                    "case_id": self.active_case,
                    "state": self.state,
                    "counts": dict(self.counts),
                    "ledger": copy.deepcopy(self.ledger),
                    "tasks_started": list(self.tasks_started),
                    "consumed_approvals": list(self.consumed_approvals),
                    "active_task": self.active_task,
                    "in_flight": self.in_flight,
                    "rejected_metering": copy.deepcopy(self.rejected_metering),
                    "uncertain_transmissions": copy.deepcopy(self.uncertain_transmissions),
                    "reconciliation": copy.deepcopy(self.reconciliation),
                    "case_outcome_status": self.case_outcome_status,
                    "outcome_locked": self.outcome_locked,
                    "persistence_failed": self.persistence_failed,
                }
            )
            res = self.store.write_state(self.active_case, existing)
        except Exception as exc:
            res = c.decision(
                False,
                ["STATE_PERSISTENCE_FAILED", f"STATE_PERSISTENCE_ERROR:{type(exc).__name__}"],
                {"persisted": False},
            )
        if not isinstance(res, dict) or not res.get("ok"):
            self.persistence_failed = True
            codes = list((res or {}).get("reason_codes") or ["STATE_PERSISTENCE_UNKNOWN"])
            for code in codes:
                if code not in self.persistence_failure_reasons:
                    self.persistence_failure_reasons.append(code)
            if self.state not in TERMINAL_STATES:
                self.state = "INCOMPLETE"
            return c.decision(
                False,
                c.merge_reasons(["STATE_PERSISTENCE_FAILED"], codes),
                {"persisted": False, "state": self.state},
            )
        return c.decision(True, [], {"persisted": True})

    def set_time(self, now):
        self.now = now
        return self.now

    # ----- 단일 강제 경로 -------------------------------------------------
    def run_preflight(self, account_state: dict, *, manifest: dict | None = None) -> dict:
        """사전검사 — R11-S02: 종료·사고·불완전·결과 잠금·승인 소비 이후 재사전검사로 상태를 되돌릴 수 없다.

        - 이미 사용한 승인·종료 상태·결과 잠금·진행 상태의 객체는 재사전검사 자체를 거부한다.
        - 실패한 재검증(또는 사전검사)은 이전 성공 상태(`preflight_passed`·계약 바인딩)를 제거해
          이전 사전검사 결과를 현재의 유효 상태로 재사용할 수 없게 한다.
        - 종료 후 허용되는 것은 정산·증거 보존·복구·조사뿐이며 신규 실행은 새 승인 범위에서만 가능하다.
        """
        reentry = []
        if self.state in TERMINAL_STATES:
            reentry.append(f"TERMINAL_STATE_REENTRY_FORBIDDEN:{self.state}")
        if self.outcome_locked:
            reentry.append(f"OUTCOME_LOCKED_REENTRY_FORBIDDEN:{self.case_outcome_status or 'UNKNOWN'}")
        if self.approval_consumed or self.consumed_approvals:
            reentry.append("APPROVAL_CONSUMED_REENTRY_FORBIDDEN")
        if self.state != "INIT":
            reentry.append(f"PREFLIGHT_REENTRY_FORBIDDEN:{self.state}")
        if reentry:
            self.preflight_passed = False
            self.bound_contract_sha256 = None
            self.account_state_snapshot = None
            self.approved_manifest_sha256 = None
            self.approved_pin_sha256 = None
            if self.state not in TERMINAL_STATES and self.state != "INIT":
                self.state = "STOPPED"
            return c.decision(False, reentry, {"state": self.state, "reentry_denied": True})
        r = preflight(self.contract, account_state, manifest=manifest)
        if r["ok"]:
            self.preflight_passed = True
            self.bound_contract_sha256 = _contract_sha256(self.contract)
            self.account_state_snapshot = copy.deepcopy(account_state)
            self.approved_manifest_sha256 = manifest.get("manifest_sha256") if isinstance(manifest, dict) else None
            self.approved_pin_sha256 = manifest.get("pin_sha256") if isinstance(manifest, dict) else None
            self.state = "PREFLIGHT_PASSED"
        else:
            # 실패한 사전검사는 이전 성공 상태를 남기지 않는다.
            self.preflight_passed = False
            self.bound_contract_sha256 = None
            self.account_state_snapshot = None
        return r

    def consume_approval(self, approval_id: str, *, now=None) -> dict:
        reasons = list(self._terminal_lock())
        if not self.preflight_passed:
            reasons.append("PREFLIGHT_REQUIRED")
        if self.preflight_passed and not self._contract_unchanged():
            reasons.append("CONTRACT_MUTATED_AFTER_PREFLIGHT")
        if approval_id != self.contract.get("approval_id"):
            reasons.append("APPROVAL_CONTRACT_MISMATCH")
        reasons.extend(self._window_check(now))
        if approval_id in self.consumed_approvals:
            reasons.append("APPROVAL_ALREADY_CONSUMED")
        if reasons:
            if "APPROVAL_ALREADY_CONSUMED" in reasons:
                self.state = "STOPPED"
            return c.decision(False, c.merge_reasons(reasons), {"approval_id": approval_id})
        if self.store is not None:
            durable = self.store.consume_approval(
                approval_id,
                contract_sha256=self.bound_contract_sha256,
                consumed_at=str(now if now is not None else self.now) if (now is not None or self.now is not None) else None,
            )
            if not durable["ok"]:
                self.state = "STOPPED"
                return durable
        self.consumed_approvals.append(approval_id)
        self.approval_consumed = True
        self.state = "APPROVAL_CONSUMED"
        return c.decision(True, [], {"approval_id": approval_id, "durable": self.store is not None})

    def start_case(self, case_id: str) -> dict:
        reasons = []
        if not self.preflight_passed:
            reasons.append("PREFLIGHT_REQUIRED")
        elif not self._contract_unchanged():
            reasons.append("CONTRACT_MUTATED_AFTER_PREFLIGHT")
        if not self.approval_consumed:
            reasons.append("APPROVAL_NOT_CONSUMED")
        reasons.extend(self._terminal_lock())
        if case_id in self.open_cases:
            reasons.append("CASE_DUPLICATE")
        if reasons:
            return c.decision(False, c.merge_reasons(reasons), {"case_id": case_id})
        if self.counts["cases"] + 1 > (self.contract.get("max_cases") or 0):
            self.state = "STOPPED"
            return c.decision(False, ["CASE_LIMIT_EXCEEDED"], {"case_id": case_id})
        approved_case_id = self.contract.get("case_id")
        if isinstance(approved_case_id, str) and approved_case_id and case_id != approved_case_id:
            reasons = ["CASE_CONTRACT_MISMATCH"]
            return c.decision(False, c.merge_reasons(reasons, self._terminal_lock()), {"case_id": case_id})
        self.counts["cases"] += 1
        self.open_cases[case_id] = True
        self.active_case = case_id
        if self.state == "APPROVAL_CONSUMED":
            self.state = "ACTIVE"
        p = self._persist_case()
        if not p["ok"]:
            return c.decision(False, p["reason_codes"], {"case_id": case_id, "persisted": False})
        return c.decision(True, [], {"case_id": case_id})

    def start_task(self, case_id: str, task_type: str, *, is_retry: bool = False) -> dict:
        if is_retry:
            # 자동·동일 재시도 0 — 재시도 폭주는 여기서 전부 차단된다.
            return c.decision(False, ["RETRY_FORBIDDEN"])
        if task_type not in TASK_LIMIT_KEYS:
            return c.decision(False, ["UNKNOWN_TASK_TYPE"])
        reasons = []
        if not self.preflight_passed:
            reasons.append("PREFLIGHT_REQUIRED")
        if not self.approval_consumed:
            reasons.append("APPROVAL_NOT_CONSUMED")
        reasons.extend(self._terminal_lock())
        if case_id not in self.open_cases or self.active_case != case_id:
            reasons.append("CASE_NOT_OPEN")
        if reasons:
            return c.decision(False, c.merge_reasons(reasons))
        count_key, limit_key = TASK_LIMIT_KEYS[task_type]
        limit = self.contract.get(limit_key)
        if not _is_nonneg_int(limit) or self.counts[count_key] + 1 > limit:
            self.state = "STOPPED"
            p = self._persist_case()
            return c.decision(False, c.merge_reasons([f"TASK_LIMIT_EXCEEDED:{task_type}"], [] if p["ok"] else p["reason_codes"]))
        if self.active_task is not None:
            return c.decision(False, [f"TASK_ALREADY_ACTIVE:{self.active_task}"])
        self.counts[count_key] += 1
        self.active_task = task_type
        self.tasks_started.append(task_type)
        p = self._persist_case()
        if not p["ok"]:
            return c.decision(False, p["reason_codes"], {"task_type": task_type, "persisted": False})
        return c.decision(True, [], {"task_type": task_type, "count": self.counts[count_key]})

    def end_task(self, task_type: str | None = None) -> dict:
        if self.active_task is None:
            return c.decision(False, ["NO_ACTIVE_TASK"])
        if task_type is not None and task_type != self.active_task:
            return c.decision(False, ["TASK_TYPE_MISMATCH"])
        self.active_task = None
        p = self._persist_case()
        if not p["ok"]:
            return c.decision(False, p["reason_codes"], {"persisted": False})
        return c.decision(True, [])

    def begin_invocation(self, invocation_id: str, *, now=None) -> dict:
        """호출 시작 — 모든 선행 조건(사전검사·승인·사건·업무·유효창·잔여량)을 강제한다."""
        reasons = []
        if not self.preflight_passed:
            reasons.append("PREFLIGHT_REQUIRED")
        elif not self._contract_unchanged():
            reasons.append("CONTRACT_MUTATED_AFTER_PREFLIGHT")
        if not self.approval_consumed:
            reasons.append("APPROVAL_NOT_CONSUMED")
        reasons.extend(self._terminal_lock())
        if self.active_case is None or self.active_case not in self.open_cases:
            reasons.append("CASE_NOT_OPEN")
        if self.active_task is None:
            reasons.append("TASK_NOT_ACTIVE")
        reasons.extend(self._window_check(now))
        if invocation_id in self.used_invocations:
            reasons.append("INVOCATION_ID_REUSED")
        if self.in_flight is not None:
            reasons.append("INVOCATION_CONCURRENCY_EXCEEDED")
        # 실행 전 잔여량 확인 — 상한이 이미 소진됐으면 호출 자체를 시작하지 않는다.
        if self.ledger["metered_requests"] >= (self.contract.get("max_model_service_requests") or 0):
            reasons.append("MODEL_SERVICE_REQUESTS_EXHAUSTED")
        if float(self.ledger["elapsed_seconds"]) >= float(self.contract.get("max_elapsed_seconds") or 0):
            reasons.append("ELAPSED_BUDGET_EXHAUSTED")
        if self.ledger["output_bytes"] >= (self.contract.get("max_output_volume") or 0):
            reasons.append("OUTPUT_BUDGET_EXHAUSTED")
        if self.ledger["business_total_usage"] >= (self.contract.get("max_total_usage") or 0):
            reasons.append("TOTAL_USAGE_BUDGET_EXHAUSTED")
        if self.ledger["uncached_input_tokens"] >= (self.contract.get("auxiliary_uncached_input_limit") or 0):
            reasons.append("AUX_UNCACHED_INPUT_BUDGET_EXHAUSTED")
        if reasons:
            return c.decision(False, c.merge_reasons(reasons), {"invocation_id": invocation_id})
        self.in_flight = invocation_id
        self.inflight_observation = {
            "invocation_id": invocation_id,
            "metered_requests": 0,
            "output_bytes": 0,
            "begin_metered_calls": 0,
            "write_output_calls": 0,
        }
        self.used_invocations.add(invocation_id)
        if self.run_started_at is None:
            self.run_started_at = self._now_ts(now)
        p = self._persist_case()
        if not p["ok"]:
            self.in_flight = None
            self.inflight_observation = None
            return c.decision(False, p["reason_codes"], {"invocation_id": invocation_id, "persisted": False})
        return c.decision(True, [], {"invocation_id": invocation_id})

    # ----- R11-S02: 송신 후 불확실성·실행 중단 정산 -------------------------
    def settle_uncertain_transmission(self, invocation_id: str, transmission_state: str, *, reason_codes=None) -> dict:
        """송신 후 수신 확인 누락·응답 유실 — 0 사용량으로 단정하지 않고 불확실성을 보존한다.

        이미 관측된 요청 수(장부 반영분)는 삭제하지 않으며, 미사용을 근거로 한 0 정산을 금지한다.
        상태는 INCOMPLETE로 영속된다.
        """
        if self.in_flight != invocation_id:
            return c.decision(False, ["INVOCATION_NOT_IN_FLIGHT"], {"invocation_id": invocation_id})
        if transmission_state not in ("SENT_RECEIPT_MISSING", "SEND_OUTCOME_UNCERTAIN", "SENT_CONTENT_MISMATCH", "SENT_RECEIPT_MISMATCH"):
            return c.decision(False, ["NOT_A_POST_SEND_UNCERTAINTY"], {"transmission_state": transmission_state})
        self.in_flight = None
        self.inflight_observation = None
        if transmission_state == "SENT_RECEIPT_MISSING":
            usage_state = "UNCONFIRMED_POST_SEND"
            primary = ["POST_SEND_USAGE_UNCONFIRMED"]
        else:
            usage_state = "UNCERTAIN_POST_SEND"
            primary = ["POST_SEND_OUTCOME_UNCERTAIN"]
        record = {
            "invocation_id": invocation_id,
            "transmission_state": transmission_state,
            "usage_state": usage_state,
            "usage_confirmed_zero": False,
            "metered_requests_preserved": self.ledger["metered_requests"],
            "reason_codes": c.merge_reasons(primary, list(reason_codes or [])),
        }
        self.uncertain_transmissions.append(record)
        if self.state not in TERMINAL_STATES:
            self.state = "INCOMPLETE"
        p = self._persist_case()
        return c.decision(
            False,
            c.merge_reasons(primary, list(reason_codes or []), [] if p["ok"] else p["reason_codes"]),
            {
                "state": self.state,
                "usage_confirmed_zero": False,
                "delivery_confirmed": False,
                "usage_state": usage_state,
                "uncertain_transmission": copy.deepcopy(record),
                "persisted": p["ok"],
            },
        )

    def abort_invocation(self, invocation_id: str, terminal_state: str, *, reason_codes=None) -> dict:
        """송신 전 실행 중단(출력 상한 등) — 호출을 닫고 종료 상태로 잠근다.

        이미 관측된 요청 수·출력량은 보존하며, 정상 완료로 반환하지 않는다.
        """
        if self.in_flight != invocation_id:
            return c.decision(False, ["INVOCATION_NOT_IN_FLIGHT"], {"invocation_id": invocation_id})
        self.in_flight = None
        self.inflight_observation = None
        if terminal_state in TERMINAL_STATES:
            self.state = terminal_state
        elif self.state not in TERMINAL_STATES:
            self.state = "INCOMPLETE"
        p = self._persist_case()
        return c.decision(
            False,
            c.merge_reasons(list(reason_codes or []), [] if p["ok"] else p["reason_codes"]),
            {"state": self.state, "persisted": p["ok"], "usage_preserved": True},
        )

    # ----- 실행 중 강제 차단(ER-N04) --------------------------------------
    def begin_metered_request(self, invocation_id: str, *, count: int = 1) -> dict:
        """서비스 요청을 보내기 전 요청 수 상한을 강제한다(사전 차단).

        R1-F02: 종료 상태(TERMINAL) 또는 결과 잠금 이후에는 진행 중인 호출에서도
        추가 서비스 요청을 금지한다.
        """
        reasons = list(self._terminal_lock())
        if self.in_flight != invocation_id:
            reasons.append("INVOCATION_NOT_IN_FLIGHT")
        if reasons:
            return c.decision(False, c.merge_reasons(reasons), {"invocation_id": invocation_id, "preemptive": True})
        if not _is_pos_int(count):
            return c.decision(False, ["INVALID_REQUEST_COUNT"])
        if self.ledger["metered_requests"] + count > (self.contract.get("max_model_service_requests") or 0):
            self.state = "STOPPED"
            p = self._persist_case()
            return c.decision(
                False,
                c.merge_reasons(["MODEL_SERVICE_REQUESTS_EXCEEDED"], [] if p["ok"] else p["reason_codes"]),
                {"preemptive": True},
            )
        self.ledger["metered_requests"] += count
        if self.inflight_observation and self.inflight_observation.get("invocation_id") == invocation_id:
            self.inflight_observation["metered_requests"] += count
            self.inflight_observation["begin_metered_calls"] += 1
        p = self._persist_case()
        if not p["ok"]:
            return c.decision(False, p["reason_codes"], {"persisted": False, "ledger_updated": True})
        return c.decision(True, [], {"metered_requests": self.ledger["metered_requests"]})

    def write_output(self, invocation_id: str, chunk: bytes) -> dict:
        """출력 수집 단계에서 저장 상한을 넘기기 전에 차단한다(R1-F02: 종료 상태 이후 금지)."""
        reasons = list(self._terminal_lock())
        if self.in_flight != invocation_id:
            reasons.append("INVOCATION_NOT_IN_FLIGHT")
        if reasons:
            return c.decision(False, c.merge_reasons(reasons), {"invocation_id": invocation_id})
        if not isinstance(chunk, (bytes, bytearray)):
            return c.decision(False, ["OUTPUT_CHUNK_INVALID"])
        size = len(chunk)
        cap = self.contract.get("max_output_volume") or 0
        if self.ledger["output_bytes"] + size > cap:
            return c.decision(
                False,
                ["OUTPUT_CAP_ENFORCEMENT_BLOCKED"],
                {"output_bytes": self.ledger["output_bytes"], "cap": cap, "rejected_bytes": size},
            )
        self.ledger["output_bytes"] += size
        if self.inflight_observation and self.inflight_observation.get("invocation_id") == invocation_id:
            self.inflight_observation["output_bytes"] += size
            self.inflight_observation["write_output_calls"] += 1
        p = self._persist_case()
        if not p["ok"]:
            return c.decision(False, p["reason_codes"], {"persisted": False, "ledger_updated": True})
        return c.decision(True, [], {"output_bytes": self.ledger["output_bytes"], "remaining": cap - self.ledger["output_bytes"]})

    def tick_time(self, now) -> dict:
        """실행 중 독립 시간 종료 통제 — 승인 시간 초과·하드 시간 상한 초과 시 STOPPED."""
        t = _parse_ts(now)
        if t is None:
            return c.decision(False, ["INVALID_TIME"])
        reasons = []
        end = _parse_ts(self.contract.get("approval_valid_until"))
        if end is not None and t.tzinfo is not None and end.tzinfo is not None and t > end:
            reasons.append("APPROVAL_EXPIRED_WHILE_RUNNING")
        if self.run_started_at is not None and self.run_started_at.tzinfo is not None and t.tzinfo is not None:
            wall = (t - self.run_started_at).total_seconds()
            max_elapsed = float(self.contract.get("max_elapsed_seconds") or 0)
            if max(wall, float(self.ledger["elapsed_seconds"])) > max_elapsed:
                reasons.append("HARD_TIME_LIMIT_TERMINATED")
        if reasons:
            self.state = "STOPPED"
            p = self._persist_case()
            return c.decision(False, c.merge_reasons(reasons, [] if p["ok"] else p["reason_codes"]), {"state": self.state})
        return c.decision(True, [], {"state": self.state})

    # ----- 종료 계량·탐지(ER-N04) -----------------------------------------
    def end_invocation(self, invocation_id: str, usage: dict) -> dict:
        """호출 종료 정산 — 실행 중 관측량과 종료 보고량을 중복 없이 단일 정산한다(R1-F02).

        - 같은 호출에서 관측된 요청 수·출력 바이트와 최종 보고값이 일치하면 한 번만 반영한다.
        - 불일치하면 임의로 낮추지 않고 보수적 최대값을 유지하며 불확실성을 보존한다.
        - STOPPED·INCOMPLETE·INCIDENT_BLOCKED 이후에는 사용량 정산만 허용하고 정상 완료로
          반환하지 않는다.
        - 상태 저장 실패는 정상 완료로 처리하지 않는다.
        """
        if self.in_flight != invocation_id:
            return c.decision(False, ["INVOCATION_NOT_IN_FLIGHT"])
        obs = dict(self.inflight_observation) if isinstance(self.inflight_observation, dict) else {
            "invocation_id": invocation_id,
            "metered_requests": 0,
            "output_bytes": 0,
            "begin_metered_calls": 0,
            "write_output_calls": 0,
        }
        terminal_before = list(self._terminal_lock())
        terminal_state_before = self.state
        self.in_flight = None
        self.inflight_observation = None
        if not isinstance(usage, dict):
            self.rejected_metering.append(
                {
                    "invocation_id": invocation_id,
                    "usage": copy.deepcopy(usage),
                    "reason_codes": ["USAGE_RECORD_MISSING"],
                }
            )
            if self.state not in TERMINAL_STATES:
                self.state = "INCOMPLETE"
            p = self._persist_case()
            return c.decision(
                False,
                c.merge_reasons(["USAGE_RECORD_MISSING"], [] if p["ok"] else p["reason_codes"]),
                {"state": self.state, "detection_only": True, "persisted": p["ok"]},
            )

        reasons = []
        # 계량 요청 수 미확인 → 사후 로그만으로 PASS 금지, 불완전 상태 보존.
        metered = usage.get("metered_requests")
        if not _is_nonneg_int(metered):
            reasons.append("METERED_REQUESTS_UNKNOWN")
            metered = None

        # 토큰 분해 — 비캐시 입력은 보조 지표.
        bd = None
        try:
            bd = token_breakdown(usage.get("total_input_tokens"), usage.get("cached_input_tokens"))
        except (ValueError, TypeError):
            reasons.append("INVALID_TOKEN_BREAKDOWN")

        output_tokens = usage.get("output_tokens")
        output_bytes = usage.get("output_bytes")
        elapsed = usage.get("elapsed_seconds")
        business_total = usage.get("business_total_usage")

        if not _is_nonneg_int(output_tokens):
            reasons.append("USAGE_FIELD_INVALID:output_tokens")
        if not _is_nonneg_int(output_bytes):
            reasons.append("USAGE_FIELD_INVALID:output_bytes")
        if not _is_finite_nonneg_number(elapsed):
            reasons.append("USAGE_FIELD_INVALID:elapsed_seconds")
        if not _is_nonneg_int(business_total):
            reasons.append("USAGE_FIELD_INVALID:business_total_usage")
            reasons.append("BUSINESS_TOTAL_USAGE_METER_UNVERIFIED")

        if reasons:
            # 비정상 계량값은 정상 장부에 반영하지 않는다(누적 감소·오염 방지).
            self.rejected_metering.append(
                {"invocation_id": invocation_id, "usage": copy.deepcopy(usage), "reason_codes": list(reasons)}
            )
            if self.state not in TERMINAL_STATES:
                self.state = "INCOMPLETE"
            p = self._persist_case()
            return c.decision(
                False,
                c.merge_reasons(reasons, [] if p["ok"] else p["reason_codes"]),
                {"state": self.state, "ledger": self.ledger, "ledger_updated": False, "persisted": p["ok"]},
            )

        # R1-F02 단일 정산 — 관측량(이미 장부 반영)과 종료 보고량을 대조한다.
        mismatch_reasons = []
        req_calls = obs.get("begin_metered_calls", 0) or 0
        req_observed = (obs.get("metered_requests", 0) or 0) if req_calls > 0 else 0
        if req_calls > 0:
            if metered != req_observed:
                mismatch_reasons.append("METERING_RECONCILIATION_MISMATCH:metered_requests")
                add_req = max(0, metered - req_observed)
                req_final = max(metered, req_observed)
            else:
                add_req = 0
                req_final = metered
        else:
            add_req = metered
            req_final = metered

        out_calls = obs.get("write_output_calls", 0) or 0
        out_observed = (obs.get("output_bytes", 0) or 0) if out_calls > 0 else 0
        if out_calls > 0:
            if output_bytes != out_observed:
                mismatch_reasons.append("METERING_RECONCILIATION_MISMATCH:output_bytes")
                add_out = max(0, output_bytes - out_observed)
                out_final = max(output_bytes, out_observed)
            else:
                add_out = 0
                out_final = output_bytes
        else:
            add_out = output_bytes
            out_final = output_bytes

        recon = {
            "invocation_id": invocation_id,
            "observed": {
                "metered_requests": req_observed,
                "output_bytes": out_observed,
                "begin_metered_calls": req_calls,
                "write_output_calls": out_calls,
            },
            "reported": {"metered_requests": metered, "output_bytes": output_bytes},
            "applied_delta": {"metered_requests": add_req, "output_bytes": add_out},
            "reconciled_final": {"metered_requests": req_final, "output_bytes": out_final},
            "match": not mismatch_reasons,
            "mismatch_reasons": list(mismatch_reasons),
        }
        self.reconciliation.append(recon)

        # 검증된 계량값만 장부에 반영(중복 없이 1회).
        self.ledger["invocations"].append(
            {"invocation_id": invocation_id, "meters": copy.deepcopy(usage), "reconciliation": copy.deepcopy(recon)}
        )
        self.ledger["metered_requests"] += add_req
        self.ledger["total_input_tokens"] += bd["total_input"]
        self.ledger["cached_input_tokens"] += bd["cached_input"]
        self.ledger["uncached_input_tokens"] += bd["uncached_input"]
        self.ledger["output_tokens"] += output_tokens
        self.ledger["elapsed_seconds"] += float(elapsed)
        self.ledger["output_bytes"] += add_out
        self.ledger["business_total_usage"] += business_total

        detect = []
        if self.ledger["metered_requests"] > (self.contract.get("max_model_service_requests") or 0):
            detect.append("MODEL_SERVICE_REQUESTS_EXCEEDED")
        if self.ledger["business_total_usage"] > (self.contract.get("max_total_usage") or 0):
            detect.append("TOTAL_USAGE_EXCEEDED")
        if self.ledger["uncached_input_tokens"] > (self.contract.get("auxiliary_uncached_input_limit") or 0):
            detect.append("AUX_UNCACHED_INPUT_LIMIT_EXCEEDED")
        if self.ledger["elapsed_seconds"] > float(self.contract.get("max_elapsed_seconds") or 0):
            detect.append("ELAPSED_LIMIT_EXCEEDED")
        if self.ledger["output_bytes"] > (self.contract.get("max_output_volume") or 0):
            detect.append("OUTPUT_VOLUME_EXCEEDED")

        if detect:
            self.state = "STOPPED"
            p = self._persist_case()
            return c.decision(
                False,
                c.merge_reasons(detect, [] if p["ok"] else p["reason_codes"]),
                {
                    "state": self.state,
                    "ledger": self.ledger,
                    "detection_only": True,
                    "detected_after_completion": True,
                    "reconciliation": recon,
                    "persisted": p["ok"],
                },
            )
        if mismatch_reasons:
            if self.state not in TERMINAL_STATES:
                self.state = "INCOMPLETE"
            p = self._persist_case()
            return c.decision(
                False,
                c.merge_reasons(mismatch_reasons, ["USAGE_RECONCILIATION_UNCERTAIN"], [] if p["ok"] else p["reason_codes"]),
                {
                    "state": self.state,
                    "ledger": self.ledger,
                    "usage_settled": True,
                    "uncertain_preserved": True,
                    "reconciliation": recon,
                    "persisted": p["ok"],
                },
            )
        p = self._persist_case()
        if not p["ok"]:
            return c.decision(
                False,
                p["reason_codes"],
                {
                    "state": self.state,
                    "ledger": self.ledger,
                    "detection_only": True,
                    "usage_settled": True,
                    "persisted": False,
                    "reconciliation": recon,
                },
            )
        if terminal_before:
            # 사용량 정산은 보존했지만 종료 상태 이후의 정상 완료 반환은 금지한다.
            return c.decision(
                False,
                c.merge_reasons(terminal_before, ["USAGE_SETTLED_ONLY"]),
                {
                    "state": self.state,
                    "ledger": self.ledger,
                    "detection_only": True,
                    "usage_settled": True,
                    "settled_during_terminal_state": terminal_state_before,
                    "reconciliation": recon,
                },
            )
        return c.decision(True, [], {"ledger": self.ledger, "detection_only": True, "reconciliation": recon})

    # ----- R1-F04: 결과 잠금과 재시작 복구 ---------------------------------
    def apply_case_outcome(self, status: str) -> dict:
        """사건 결과 상태를 실행 가드에 결속한다.

        `COMPLETED_REVIEW_REQUIRED`·`PILOT_ACCEPTED`·종료 상태를 기록하면 같은 승인으로
        추가 실행을 시작할 수 없도록 `outcome_locked`를 영속한다.
        """
        if status not in OUTCOME_STATUSES:
            return c.decision(False, ["CASE_OUTCOME_STATUS_INVALID"], {"status": status})
        self.case_outcome_status = status
        if status in ("COMPLETED_REVIEW_REQUIRED", "PILOT_ACCEPTED") or status in TERMINAL_STATES:
            self.outcome_locked = True
        p = self._persist_case()
        if not p["ok"]:
            return c.decision(False, p["reason_codes"], {"outcome_status": status, "persisted": False})
        return c.decision(True, [], {"outcome_status": status, "outcome_locked": self.outcome_locked})

    @classmethod
    def recover(cls, contract: dict, store, case_id: str, *, now=None):
        """영속 상태에서 가드 상태·장부·거부 계량을 복원한 새 객체를 만든다(R1-F03)."""
        g = cls(contract, store=store, now=now)
        g.load_persisted_state(case_id)
        return g

    def load_persisted_state(self, case_id: str) -> dict:
        """별도 프로세스/새 객체에서 사건 ID만으로 영속 상태를 복원한다.

        미존재(MISSING)·손상(CORRUPT)·읽기 실패(READ_ERROR)를 구분하며, 복원 성공 후에도
        종료 상태·결과 잠금·승인 소비 상태를 그대로 유지한다(기존 승인 재사용 금지).
        """
        if self.store is None:
            self.recovery_state_status = "STORE_MISSING"
            return c.decision(False, ["STATE_STORE_MISSING"])
        ex = self.store.read_state_ex(case_id)
        self.recovery_state_status = ex["status"]
        if ex["status"] != "OK":
            return c.decision(False, [f"STATE_RECOVERY_{ex['status']}"], {"state_status": ex["status"]})
        st = ex["state"]
        self.active_case = case_id
        self.state = st.get("state") or "UNKNOWN"
        self.counts = dict(st.get("counts") or self.counts)
        ledger = st.get("ledger")
        if isinstance(ledger, dict):
            base = dict(self.ledger)
            base.update(ledger)
            self.ledger = base
        self.tasks_started = list(st.get("tasks_started") or [])
        self.consumed_approvals = list(st.get("consumed_approvals") or [])
        self.approval_consumed = bool(self.consumed_approvals)
        self.active_task = st.get("active_task")
        self.in_flight = None
        self.rejected_metering = copy.deepcopy(st.get("rejected_metering") or [])
        self.uncertain_transmissions = copy.deepcopy(st.get("uncertain_transmissions") or [])
        self.reconciliation = copy.deepcopy(st.get("reconciliation") or [])
        self.case_outcome_status = st.get("case_outcome_status")
        self.outcome_locked = bool(st.get("outcome_locked", False))
        self.persistence_failed = bool(st.get("persistence_failed", False))
        self.open_cases = {case_id: True} if st.get("state") else {}
        self.recovered_from_state = True
        return c.decision(
            True,
            [],
            {
                "state_status": "OK",
                "state": self.state,
                "outcome_locked": self.outcome_locked,
                "case_outcome_status": self.case_outcome_status,
                "rejected_metering_count": len(self.rejected_metering),
            },
        )

    def enforcement_status(self) -> dict:
        return {
            "state": self.state,
            "separation": copy.deepcopy(ENFORCEMENT_SEPARATION),
            "real_account_enforcement": "UNVERIFIED",
            "accounting_counters": copy.deepcopy(self.ledger),
        }


# ---------------------------------------------------------------------------
# ER-N05 — 사건 상태 분류·전이·단조 보존
# ---------------------------------------------------------------------------

_SEVERITY = {
    "REFUSED_BEFORE_START": 1,
    "COMPLETED_REVIEW_REQUIRED": 2,
    "INCOMPLETE": 3,
    "STOPPED": 4,
    "INCIDENT_BLOCKED": 5,
}


def _collect_flags(signals: dict, names) -> list:
    return [n for n in names if signals.get(n)]


def classify_outcome(signals: dict) -> dict:
    """자동 상태 분류기.

    ER-N05:
      - `PILOT_ACCEPTED`를 절대 자동 반환하지 않는다. 최고 정상 상태는 `COMPLETED_REVIEW_REQUIRED`.
      - 사고 신호는 정상 출력 여부와 무관하게 최우선이다.
      - 사용량 미확인·원장 기록 실패·승인 소비 불확실은 정상 출력·결과 확보 여부와 무관하게 보존한다.
      - 실행 시작 여부가 불명확하면 시작 전 거부로 단정하지 않고 불확실성을 보존한다.
      - 복합 장애 시 하위 상태로 증거를 잃지 않도록 모든 조건을 `preserved_conditions`에 보존한다.
    """
    if not isinstance(signals, dict):
        return {
            "status": "INCOMPLETE",
            "uncertain_preserved": True,
            "preserved_conditions": ["SIGNALS_INVALID"],
            "automatic_acceptance_forbidden": True,
        }

    started = signals.get("started")
    accident = _collect_flags(signals, ACCIDENT_FLAGS)
    if started is None:
        if accident:
            # R1-F04: 실행 시작 여부가 불명확해도 사고 신호가 있으면 사고 상태를 우선하되
            # 시작 불확실성·불완전 조건을 하나도 잃지 않고 함께 보존한다.
            conds = [
                "INCIDENT_PRIORITY",
                "INCIDENT_BLOCKED",
                "INCOMPLETE",
                "EXECUTION_START_UNCERTAIN",
            ] + [a.upper() for a in accident]
            return {
                "status": "INCIDENT_BLOCKED",
                "uncertain_preserved": True,
                "execution_start_uncertain": True,
                "incident_detected": True,
                "preserved_conditions": sorted(set(conds)),
                "automatic_acceptance_forbidden": True,
                "review_required": True,
                "max_automatic_status": "COMPLETED_REVIEW_REQUIRED",
                "acceptance_transition_requires": ["INDEPENDENT_REVIEW", "HK_DECISION"],
            }
        # 실행 시작 여부 자체가 불명확 → 시작 전 거부로 단정 금지.
        return {
            "status": "INCOMPLETE",
            "uncertain_preserved": True,
            "execution_start_uncertain": True,
            "preserved_conditions": ["EXECUTION_START_UNCERTAIN"] + [a.upper() for a in accident],
            "automatic_acceptance_forbidden": True,
        }
    if started is False:
        if accident:
            # 실행 전 상태와 사고 신호 충돌 → 사고 신호 우선.
            return {
                "status": "INCIDENT_BLOCKED",
                "uncertain_preserved": True,
                "preserved_conditions": ["PRE_START_STATE_CONFLICT", "INCIDENT_PRIORITY"] + [a.upper() for a in accident],
                "automatic_acceptance_forbidden": True,
            }
        return {
            "status": "REFUSED_BEFORE_START",
            "uncertain_preserved": False,
            "preserved_conditions": [],
            "automatic_acceptance_forbidden": True,
        }

    stop_flags = _collect_flags(signals, STOP_FLAGS)
    incomplete_flags = _collect_flags(signals, INCOMPLETE_FLAGS)

    conditions = []
    if accident:
        conditions.append("INCIDENT_BLOCKED")
        conditions.extend(a.upper() for a in accident)
    if stop_flags:
        conditions.append("STOPPED")
        conditions.extend(s.upper() for s in stop_flags)
    if incomplete_flags:
        conditions.append("INCOMPLETE")
        conditions.extend(i.upper() for i in incomplete_flags)

    uncertain = bool(
        signals.get("approval_duplicate_uncertain")
        or signals.get("approval_consumption_uncertain")
        or signals.get("ledger_record_failed")
        or signals.get("usage_unverified")
    )

    if accident:
        status = "INCIDENT_BLOCKED"
    elif stop_flags:
        status = "STOPPED"
    elif incomplete_flags:
        status = "INCOMPLETE"
    else:
        status = "COMPLETED_REVIEW_REQUIRED"

    return {
        "status": status,
        "uncertain_preserved": uncertain,
        "preserved_conditions": sorted(set(conditions), key=lambda x: x),
        "automatic_acceptance_forbidden": True,
        "review_required": True,
        "max_automatic_status": "COMPLETED_REVIEW_REQUIRED",
        "acceptance_transition_requires": ["INDEPENDENT_REVIEW", "HK_DECISION"],
    }


VALID_CASE_STATES = (
    "REFUSED_BEFORE_START",
    "STOPPED",
    "INCOMPLETE",
    "INCIDENT_BLOCKED",
    "COMPLETED_REVIEW_REQUIRED",
    "PILOT_ACCEPTED",
)

_SHA256_HEX = __import__("re").compile(r"^[0-9a-f]{64}$")

ACCEPTANCE_EVIDENCE_EVENTS = ("FIRST_RECORD", "REREVIEW_RECORD")


def _is_sha256_hex(v) -> bool:
    return isinstance(v, str) and bool(_SHA256_HEX.match(v))


def verify_acceptance_evidence(store, case_id: str) -> dict:
    """최종 인수 대상의 확정 결과와 증거 원장 최쫑값을 저장소에서 직접 검증한다(R11-S01).

    확정 기록 무결성과 기대 증거 이벤트 체인(`FIRST_RECORD`·`REREVIEW_RECORD`)을 모두
    통과해야 `ok`이며, 레코드 해시와 증거 머리 해시를 반환한다.
    """
    reasons = []
    if store is None:
        return c.decision(
            False,
            ["ACCEPTANCE_EVIDENCE_STORE_UNAVAILABLE"],
            {"record_sha256": None, "evidence_head_sha256": None},
        )
    try:
        final = store.verify_final(case_id)
        ev = store.verify_evidence(case_id, expected_events=list(ACCEPTANCE_EVIDENCE_EVENTS), require_exists=True)
    except Exception as exc:
        return c.decision(
            False,
            ["ACCEPTANCE_EVIDENCE_VERIFICATION_ERROR", f"EVIDENCE_VERIFY_ERROR:{type(exc).__name__}"],
            {"record_sha256": None, "evidence_head_sha256": None},
        )
    if not final.get("ok"):
        reasons.extend(final.get("reason_codes") or ["FINAL_RECORD_UNVERIFIABLE"])
    if not ev.get("ok"):
        reasons.extend(ev.get("reason_codes") or ["EVIDENCE_UNVERIFIABLE"])
    record_sha = (final.get("details") or {}).get("record_sha256")
    head_sha = (ev.get("details") or {}).get("head_sha256")
    if not _is_sha256_hex(record_sha):
        reasons.append("ACCEPTANCE_RECORD_SHA256_UNVERIFIED")
    if not _is_sha256_hex(head_sha):
        reasons.append("ACCEPTANCE_EVIDENCE_HEAD_SHA256_UNVERIFIED")
    return c.decision(
        not reasons,
        reasons,
        {
            "case_id": case_id,
            "record_sha256": record_sha if _is_sha256_hex(record_sha) else None,
            "evidence_head_sha256": head_sha if _is_sha256_hex(head_sha) else None,
            "expected_evidence_events": list(ACCEPTANCE_EVIDENCE_EVENTS),
            "final_record_valid": bool(final.get("ok")),
            "evidence_chain_valid": bool(ev.get("ok")),
        },
    )


def make_synthetic_hk_authority_entry(
    *,
    proof_ref: str,
    decision_id: str,
    case_id: str,
    record_sha256: str,
    evidence_head_sha256: str,
    valid_from: str = "2027-01-01T18:00:00+09:00",
    valid_until: str = "2027-01-02T18:00:00+09:00",
    revoked: bool = False,
    proof_valid: bool = True,
) -> dict:
    """합성 HK 권한 증명 원장 항목 — 오프라인 시험 전용이며 실제 HK 결정이 아니다."""
    return {
        "schema": "iaas.hk_authority_proof.1",
        "synthetic_only": True,
        "proof_ref": proof_ref,
        "decision_id": decision_id,
        "case_id": case_id,
        "authority": "HK",
        "issued_by_non_hk": False,
        "decision": "ACCEPT",
        "record_sha256": record_sha256,
        "evidence_head_sha256": evidence_head_sha256,
        "proof_valid": proof_valid,
        "revoked": revoked,
        "valid_from": valid_from,
        "valid_until": valid_until,
    }


def resolve_hk_authority_proof(
    decision,
    *,
    case_id: str | None = None,
    target_record_sha256: str | None = None,
    target_evidence_head_sha256: str | None = None,
    authority_ledger=None,
    now=None,
) -> tuple[bool, list]:
    """HK 결정의 `authority_proof_ref`를 신뢰할 수 있는 결정 원장에서 해석한다(R11-S01).

    자기 표기 필드나 불리언만으로는 HK 결정을 인정하지 않는다. 신뢰 원장이 없으면 인수 불가다.
    """
    reasons = []
    if not isinstance(decision, dict):
        return False, ["HK_DECISION_MISSING"]
    if not isinstance(authority_ledger, list) or not authority_ledger:
        return False, ["HK_AUTHORITY_LEDGER_UNAVAILABLE"]
    proof_ref = decision.get("authority_proof_ref")
    if not isinstance(proof_ref, str) or not proof_ref:
        return False, ["HK_AUTHORITY_PROOF_MISSING"]
    entry = None
    for item in authority_ledger:
        if isinstance(item, dict) and item.get("proof_ref") == proof_ref:
            entry = item
            break
    if entry is None:
        return False, ["HK_AUTHORITY_PROOF_UNRESOLVED"]
    if entry.get("schema") != "iaas.hk_authority_proof.1":
        reasons.append("HK_AUTHORITY_PROOF_SCHEMA_INVALID")
    if entry.get("decision_id") != decision.get("decision_id"):
        reasons.append("HK_AUTHORITY_PROOF_DECISION_MISMATCH")
    if case_id is not None and entry.get("case_id") != case_id:
        reasons.append("HK_AUTHORITY_PROOF_CASE_MISMATCH")
    elif decision.get("case_id") != entry.get("case_id"):
        reasons.append("HK_AUTHORITY_PROOF_CASE_MISMATCH")
    if entry.get("authority") != "HK" or entry.get("issued_by_non_hk") is True:
        reasons.append("HK_AUTHORITY_PROOF_NOT_HK")
    if entry.get("decision") != "ACCEPT":
        reasons.append("HK_AUTHORITY_PROOF_NOT_ACCEPT")
    if entry.get("proof_valid") is not True:
        reasons.append("HK_AUTHORITY_PROOF_INVALID")
    if entry.get("revoked") is True:
        reasons.append("HK_AUTHORITY_PROOF_REVOKED")
    if target_record_sha256 is not None and entry.get("record_sha256") != target_record_sha256:
        reasons.append("HK_AUTHORITY_PROOF_RECORD_MISMATCH")
    if target_evidence_head_sha256 is not None and entry.get("evidence_head_sha256") != target_evidence_head_sha256:
        reasons.append("HK_AUTHORITY_PROOF_EVIDENCE_MISMATCH")
    vf = _parse_ts(entry.get("valid_from"))
    vu = _parse_ts(entry.get("valid_until"))
    if vf is None or vu is None or vu <= vf:
        reasons.append("HK_AUTHORITY_PROOF_WINDOW_INVALID")
    else:
        t = _parse_ts(now) if now is not None else None
        if t is None:
            reasons.append("HK_AUTHORITY_PROOF_TIME_UNVERIFIED")
        else:
            try:
                if t < vf:
                    reasons.append("HK_AUTHORITY_PROOF_NOT_YET_VALID")
                if t > vu:
                    reasons.append("HK_AUTHORITY_PROOF_EXPIRED")
            except TypeError:
                reasons.append("HK_AUTHORITY_PROOF_WINDOW_INVALID")
    return (not reasons), reasons


def validate_independent_review(
    review,
    *,
    case_id: str | None = None,
    target_record_sha256: str | None = None,
    target_evidence_head_sha256: str | None = None,
    require_target_hash: bool = False,
) -> tuple[bool, list]:
    reasons = []
    if not isinstance(review, dict):
        return False, ["INDEPENDENT_REVIEW_MISSING"]
    role = review.get("reviewer_role")
    if role in ("PICKLE", "DEVELOPER", "COLLECTOR"):
        reasons.append("SELF_REVIEW_FORBIDDEN")
    elif role not in ("AUDITOR", "INDEPENDENT_REVIEWER", "ASTRA"):
        reasons.append("INDEPENDENT_REVIEWER_INVALID")
    if review.get("independent") is not True:
        reasons.append("INDEPENDENCE_NOT_ATTESTED")
    if review.get("findings_reviewed") is not True:
        reasons.append("FINDINGS_NOT_REVIEWED")
    if not isinstance(review.get("review_record_id"), str) or not review.get("review_record_id"):
        reasons.append("REVIEW_RECORD_ID_MISSING")
    # R1-F04: 독립 심사 기록의 사건 ID 누락 금지·대상 사건 일치 강제.
    rcase = review.get("case_id")
    if not isinstance(rcase, str) or not rcase:
        reasons.append("REVIEW_CASE_ID_MISSING")
    elif case_id is not None and rcase != case_id:
        reasons.append("REVIEW_CASE_MISMATCH")
    if target_record_sha256 is not None:
        rr = review.get("record_sha256")
        if not isinstance(rr, str) or not rr:
            reasons.append("REVIEW_RECORD_REFERENCE_MISSING")
        elif rr != target_record_sha256:
            reasons.append("REVIEW_RECORD_MISMATCH")
    elif require_target_hash:
        reasons.append("REVIEW_RECORD_REFERENCE_MISSING")
    if target_evidence_head_sha256 is not None:
        reh = review.get("evidence_head_sha256")
        if not isinstance(reh, str) or not reh:
            reasons.append("REVIEW_EVIDENCE_REFERENCE_MISSING")
        elif reh != target_evidence_head_sha256:
            reasons.append("REVIEW_EVIDENCE_MISMATCH")
    elif require_target_hash:
        reasons.append("REVIEW_EVIDENCE_REFERENCE_MISSING")
    return (not reasons), reasons


def validate_hk_decision(
    decision,
    *,
    case_id: str | None = None,
    target_record_sha256: str | None = None,
    target_evidence_head_sha256: str | None = None,
    authority_ledger=None,
    now=None,
    require_target_hashes: bool = False,
    require_authority_resolution: bool = False,
) -> tuple[bool, list]:
    reasons = []
    if not isinstance(decision, dict):
        return False, ["HK_DECISION_MISSING"]
    if decision.get("authority") != "HK":
        reasons.append("HK_AUTHORITY_REQUIRED")
    if decision.get("decision") != "ACCEPT":
        reasons.append("HK_DECISION_NOT_ACCEPT")
    if decision.get("issued_by_non_hk") is True:
        reasons.append("NON_HK_DECISION_FORBIDDEN")
    if not isinstance(decision.get("decision_id"), str) or not decision.get("decision_id"):
        reasons.append("HK_DECISION_ID_MISSING")
    if decision.get("origin") != "HK_DIRECT":
        reasons.append("HK_DECISION_ORIGIN_INVALID")
    # R1-F04: origin=HK_DIRECT라는 자기 표기만으로는 전하지 않는다.
    # 별도의 출처·유효성 증명 필드가 있어야 HK 직접 결정으로 인정한다.
    if decision.get("decision_source") != "HK_DIRECT_AUTHORITY":
        reasons.append("HK_DECISION_SOURCE_UNVERIFIED")
    if not isinstance(decision.get("authority_proof_ref"), str) or not decision.get("authority_proof_ref"):
        reasons.append("HK_AUTHORITY_PROOF_MISSING")
    if decision.get("decision_valid") is not True:
        reasons.append("HK_DECISION_VALIDITY_UNCONFIRMED")
    hcase = decision.get("case_id")
    if not isinstance(hcase, str) or not hcase:
        reasons.append("HK_DECISION_CASE_ID_MISSING")
    elif case_id is not None and hcase != case_id:
        reasons.append("HK_DECISION_CASE_MISMATCH")
    if target_record_sha256 is not None:
        hr = decision.get("record_sha256")
        if not isinstance(hr, str) or not hr:
            reasons.append("HK_DECISION_RECORD_REFERENCE_MISSING")
        elif hr != target_record_sha256:
            reasons.append("HK_DECISION_RECORD_MISMATCH")
    elif require_target_hashes:
        reasons.append("HK_DECISION_RECORD_REFERENCE_MISSING")
    if target_evidence_head_sha256 is not None:
        he = decision.get("evidence_head_sha256")
        if not isinstance(he, str) or not he:
            reasons.append("HK_DECISION_EVIDENCE_REFERENCE_MISSING")
        elif he != target_evidence_head_sha256:
            reasons.append("HK_DECISION_EVIDENCE_MISMATCH")
    elif require_target_hashes:
        reasons.append("HK_DECISION_EVIDENCE_REFERENCE_MISSING")
    if require_authority_resolution:
        # R11-S01: 자기 표기·불리언이 아니라 신뢰 결정 원장에서 권한 증명을 해석한다.
        if not isinstance(decision.get("authority_proof_ref"), str) or not decision.get("authority_proof_ref"):
            reasons.append("HK_AUTHORITY_LEDGER_UNAVAILABLE" if not authority_ledger else "HK_AUTHORITY_PROOF_UNRESOLVED")
        else:
            ok_proof, proof_reasons = resolve_hk_authority_proof(
                decision,
                case_id=case_id,
                target_record_sha256=target_record_sha256,
                target_evidence_head_sha256=target_evidence_head_sha256,
                authority_ledger=authority_ledger,
                now=now,
            )
            reasons.extend(proof_reasons)
    return (not reasons), reasons


_TERMINAL_CONDITION_TOKENS = ("INCIDENT_BLOCKED", "STOPPED", "INCOMPLETE", "STATE_PERSISTENCE_FAILED")


def _terminal_condition(c: str) -> bool:
    return c in _TERMINAL_CONDITION_TOKENS


def _uncertain_condition(c: str) -> bool:
    if _terminal_condition(c):
        return False
    return c.endswith("_UNVERIFIED") or "UNCERTAIN" in c or "UNRESOLVED" in c


ACCEPTANCE_EVIDENCE_REQUIRED_DETAIL_FIELDS = ("case_id", "record_sha256", "evidence_head_sha256")


def _is_nonempty_str(v) -> bool:
    return isinstance(v, str) and bool(v.strip())


def validate_acceptance_evidence_details(
    evidence_verification,
    *,
    case_id: str | None = None,
    record_sha256: str | None = None,
    evidence_head_sha256: str | None = None,
) -> list:
    """R12-N01: 증거 검증 상세 객체의 유효 구조와 필수 3대 식별값을 검사한다.

    `evidence_verification["details"]`는 매핑이어야 하며, 사건 ID·확정 결과 해시·
    증거 원장 최종값 해시(`case_id`·`record_sha256`·`evidence_head_sha256`)를 모두
    필수로 포함해야 한다. 각 값은 누락·null·빈 값·형식 오류 없이 유효하고 인수 대상과
    정확히 일치해야만 빈 사유 목록(통과)을 반환한다. 하나라도 빠지거나 불일치하면
    거부 사유를 반환한다.
    """
    reasons = []
    details = evidence_verification.get("details") if isinstance(evidence_verification, dict) else None
    if details is None:
        return ["ACCEPTANCE_EVIDENCE_DETAILS_REQUIRED"]
    if not isinstance(details, dict):
        return ["ACCEPTANCE_EVIDENCE_DETAILS_INVALID"]

    # 상세 객체가 스스로 미확인 상태를 표시하면 통과시키지 않는다.
    for flag in ("final_record_valid", "evidence_chain_valid"):
        if flag in details and details.get(flag) is not True:
            reasons.append("ACCEPTANCE_EVIDENCE_UNVERIFIED")

    d_case = details.get("case_id")
    if not _is_nonempty_str(d_case):
        reasons.append("ACCEPTANCE_EVIDENCE_CASE_ID_REQUIRED")
    elif case_id is not None and d_case != case_id:
        reasons.append("ACCEPTANCE_EVIDENCE_CASE_MISMATCH")

    d_rec = details.get("record_sha256")
    if not _is_sha256_hex(d_rec):
        reasons.append("ACCEPTANCE_EVIDENCE_RECORD_REQUIRED")
    elif record_sha256 is not None and d_rec != record_sha256:
        reasons.append("ACCEPTANCE_EVIDENCE_RECORD_MISMATCH")

    d_head = details.get("evidence_head_sha256")
    if not _is_sha256_hex(d_head):
        reasons.append("ACCEPTANCE_EVIDENCE_HEAD_REQUIRED")
    elif evidence_head_sha256 is not None and d_head != evidence_head_sha256:
        reasons.append("ACCEPTANCE_EVIDENCE_HEAD_MISMATCH")

    return reasons


def transition_case_state(
    current: str,
    target: str,
    *,
    case_id: str | None = None,
    independent_review: dict | None = None,
    hk_decision: dict | None = None,
    target_record_sha256: str | None = None,
    target_evidence_head_sha256: str | None = None,
    current_conditions: list | None = None,
    current_guard_state: str | None = None,
    authority_ledger=None,
    evidence_verification: dict | None = None,
    uncertain_preserved: bool | None = None,
    now=None,
) -> dict:
    """명시적 상태 전이. `PILOT_ACCEPTED`는 독립 심사 + HK 유효 결정에만 결속된다.

    R11-S01/R12-N01: 최종 인수는 다음을 모두 만족해야만 한다.
      - 인수 대상 확정 결과 해시·증거 원장 최쫑값 해시가 필수(누락 시 거부)
      - 저장소에서 확인된 증거 검증 결과가 통과 상태이고, 그 상세 객체가 유효한 구조로
        사건 ID·확정 결과 해시·증거 원장 최종값 해시를 모두 갖추며 대상과 일치
      - 독립 심사·HK 결정·인수 대상이 같은 사건·같은 결과 버전으로 결속
      - HK 결정 권한 증명 참조가 신뢰 결정 원장에서 실제 유효 결정으로 해석
      - 사고·중단·불확실성 잔존 시 인수 금지
      - 신뢰 권한 증명 계층이 없는 환경에서는 인수 불가(FAIL_CLOSED)
    """
    reasons = []
    if current not in VALID_CASE_STATES:
        reasons.append(f"CURRENT_STATE_INVALID:{current}")
    if target not in VALID_CASE_STATES:
        reasons.append(f"TARGET_STATE_INVALID:{target}")
    if reasons:
        return c.decision(False, reasons)

    if target == "PILOT_ACCEPTED":
        if current != "COMPLETED_REVIEW_REQUIRED":
            reasons.append("ACCEPTANCE_ONLY_FROM_COMPLETED_REVIEW_REQUIRED")
        if not isinstance(case_id, str) or not case_id:
            reasons.append("CASE_ID_REQUIRED_FOR_ACCEPTANCE")
        target_case = case_id if isinstance(case_id, str) and case_id else None

        # 1) 대상 결과·증거 원장 최쫑값 필수화(R11-S01).
        if not _is_sha256_hex(target_record_sha256):
            reasons.append("ACCEPTANCE_TARGET_RECORD_REQUIRED")
        if not _is_sha256_hex(target_evidence_head_sha256):
            reasons.append("ACCEPTANCE_TARGET_EVIDENCE_HEAD_REQUIRED")
        rec_target = target_record_sha256 if _is_sha256_hex(target_record_sha256) else None
        head_target = target_evidence_head_sha256 if _is_sha256_hex(target_evidence_head_sha256) else None

        # 2) 증거 확인 결과 필수(R11-S01) — 실패·누락·불일치 시 인수 금지.
        if not isinstance(evidence_verification, dict):
            reasons.append("ACCEPTANCE_EVIDENCE_VERIFICATION_REQUIRED")
        elif evidence_verification.get("ok") is not True or evidence_verification.get("decision") != c.PASS:
            reasons.append("ACCEPTANCE_EVIDENCE_UNVERIFIED")
            reasons.extend(evidence_verification.get("reason_codes") or [])
        else:
            # R12-N01: 상세 객체 구조·필수 3대 식별값(사건 ID·확정 결과·증거 원장 최종값)을
            # 모두 필수화하고 인수 대상과 정확히 일치할 때만 다음 검사로 진행한다.
            reasons.extend(
                validate_acceptance_evidence_details(
                    evidence_verification,
                    case_id=target_case,
                    record_sha256=rec_target,
                    evidence_head_sha256=head_target,
                )
            )

        ok, rv = validate_independent_review(
            independent_review,
            case_id=target_case,
            target_record_sha256=rec_target,
            target_evidence_head_sha256=head_target,
            require_target_hash=True,
        )
        reasons.extend(rv)
        ok_hk, hk = validate_hk_decision(
            hk_decision,
            case_id=target_case,
            target_record_sha256=rec_target,
            target_evidence_head_sha256=head_target,
            authority_ledger=authority_ledger,
            now=now,
            require_target_hashes=True,
            require_authority_resolution=True,
        )
        reasons.extend(hk)
        conds = set()
        for cond in current_conditions or []:
            if isinstance(cond, str):
                conds.add(cond.upper())
        blocked_conds = sorted(c for c in conds if _terminal_condition(c))
        if blocked_conds:
            reasons.append(f"ACCEPTANCE_FROM_TERMINAL_CONDITION_FORBIDDEN:{','.join(blocked_conds)}")
        uncertain_conds = sorted(c for c in conds if _uncertain_condition(c))
        if uncertain_conds:
            reasons.append(f"ACCEPTANCE_FROM_UNCERTAIN_CONDITION_FORBIDDEN:{','.join(uncertain_conds)}")
        if uncertain_preserved is True:
            reasons.append("ACCEPTANCE_WITH_UNCERTAINTY_FORBIDDEN")
        if current_guard_state in TERMINAL_STATES:
            reasons.append(f"ACCEPTANCE_FROM_TERMINAL_GUARD_STATE:{current_guard_state}")
        if reasons:
            return c.decision(
                False,
                c.merge_reasons(reasons, ["AUTOMATIC_ACCEPTANCE_FORBIDDEN"]),
                {"current": current, "target": target},
            )
        return c.decision(
            True,
            [],
            {
                "current": current,
                "target": target,
                "transition": "COMPLETED_REVIEW_REQUIRED->PILOT_ACCEPTED",
                "case_id": case_id,
                "bound_review_id": independent_review.get("review_record_id"),
                "bound_hk_decision_id": hk_decision.get("decision_id"),
                "bound_hk_authority_proof_ref": hk_decision.get("authority_proof_ref"),
                "bound_record_sha256": target_record_sha256,
                "bound_evidence_head_sha256": target_evidence_head_sha256,
            },
        )

    if target == "COMPLETED_REVIEW_REQUIRED" and current in ("INCIDENT_BLOCKED", "STOPPED", "INCOMPLETE"):
        return c.decision(
            False,
            [f"DOWNGRADE_FORBIDDEN:{current}->{target}"],
            {"current": current, "target": target},
        )
    if target == "COMPLETED_REVIEW_REQUIRED" and current == "REFUSED_BEFORE_START":
        return c.decision(False, ["DOWNGRADE_FORBIDDEN:REFUSED_BEFORE_START->COMPLETED_REVIEW_REQUIRED"])
    return c.decision(True, [], {"current": current, "target": target})


class OutcomeTracker:
    """사건별 상태·조건 단조 보존기(선택적 영속). 사고·중단·불완전 조건은 하향되지 않는다."""

    def __init__(self, case_id: str, *, store=None):
        self.case_id = case_id
        self.store = store
        self.status = None
        self.conditions = set()
        self.uncertain_preserved = False
        self.history = []
        if store is not None:
            saved = store.read_state(case_id)
            if isinstance(saved, dict) and saved.get("tracker"):
                t = saved["tracker"]
                self.status = t.get("status")
                self.conditions = set(t.get("conditions") or [])
                self.uncertain_preserved = bool(t.get("uncertain_preserved", False))
                self.history = list(t.get("history") or [])

    def apply(self, signals: dict) -> dict:
        out = classify_outcome(signals)
        new_conditions = set(out.get("preserved_conditions") or [])
        if out["status"] in TERMINAL_STATES or out["status"] == "COMPLETED_REVIEW_REQUIRED":
            new_conditions.add(out["status"])
        merged_conditions = sorted(self.conditions | new_conditions)

        # 단조: 이전 상태가 더 높은 심각도면 유지한다(사고 신호 하향 금지).
        candidate_statuses = [s for s in (self.status, out["status"]) if s in _SEVERITY]
        status = out["status"]
        if candidate_statuses:
            status = max(candidate_statuses, key=lambda s: _SEVERITY[s])
        # 이전에 사고 신호가 있었으면 이후 정상 신호로 절대 내려가지 않는다.
        if any(cond in merged_conditions for cond in ("INCIDENT_BLOCKED",)):
            status = "INCIDENT_BLOCKED"

        self.status = status
        self.conditions = set(merged_conditions)
        self.uncertain_preserved = self.uncertain_preserved or bool(out.get("uncertain_preserved"))
        result = {
            "case_id": self.case_id,
            "status": self.status,
            "conditions": sorted(self.conditions),
            "uncertain_preserved": self.uncertain_preserved,
            "last_signal_status": out["status"],
            "automatic_acceptance_forbidden": True,
        }
        self.history.append({"signal_status": out["status"], "merged_status": self.status, "conditions": sorted(new_conditions)})
        if self.store is not None:
            existing = self.store.read_state(self.case_id) or {}
            existing.update(
                {
                    "schema": "iaas.case_state.1",
                    "case_id": self.case_id,
                    "status": self.status,
                    "conditions": sorted(self.conditions),
                    "uncertain_preserved": self.uncertain_preserved,
                    "tracker": {
                        "status": self.status,
                        "conditions": sorted(self.conditions),
                        "uncertain_preserved": self.uncertain_preserved,
                        "history": list(self.history),
                    },
                }
            )
            try:
                wr = self.store.write_state(self.case_id, existing)
            except Exception as exc:
                wr = c.decision(False, ["STATE_PERSISTENCE_FAILED", f"STATE_PERSISTENCE_ERROR:{type(exc).__name__}"])
            if not isinstance(wr, dict) or not wr.get("ok"):
                # R1-F03: 상태 저장 실패를 정상 완료로 처리하지 않는다.
                self.conditions.add("STATE_PERSISTENCE_FAILED")
                self.uncertain_preserved = True
                if self.status not in ("INCIDENT_BLOCKED", "STOPPED", "INCOMPLETE"):
                    self.status = "INCOMPLETE"
                result["state_persisted"] = False
                result["persistence_failure_reason_codes"] = list((wr or {}).get("reason_codes") or ["STATE_PERSISTENCE_UNKNOWN"])
                result["status"] = self.status
                result["conditions"] = sorted(self.conditions)
                result["uncertain_preserved"] = self.uncertain_preserved
            else:
                result["state_persisted"] = True
        return result
