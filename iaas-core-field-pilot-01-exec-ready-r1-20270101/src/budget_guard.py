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


def preflight(contract: dict, account_state: dict) -> dict:
    """실행 전 계약·계정 상태를 판정한다. 하나라도 미확인·미강제면 FAIL_CLOSED."""
    reasons = []
    if not isinstance(contract, dict):
        return c.decision(False, ["CONTRACT_MISSING"])
    if not isinstance(account_state, dict):
        account_state = {}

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
        self.used_invocations = set()
        self.state = "INIT"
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
        if self.state in TERMINAL_STATES:
            return [f"TERMINAL_STATE_LOCKOUT:{self.state}"]
        return []

    def _persist_case(self):
        if self.store is None or not self.active_case:
            return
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
                }
            )
            self.store.write_state(self.active_case, existing)
        except Exception:
            pass

    def set_time(self, now):
        self.now = now
        return self.now

    # ----- 단일 강제 경로 -------------------------------------------------
    def run_preflight(self, account_state: dict) -> dict:
        r = preflight(self.contract, account_state)
        if r["ok"]:
            self.preflight_passed = True
            self.bound_contract_sha256 = _contract_sha256(self.contract)
            self.account_state_snapshot = copy.deepcopy(account_state)
            self.state = "PREFLIGHT_PASSED"
        return r

    def consume_approval(self, approval_id: str, *, now=None) -> dict:
        reasons = []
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
        self.counts["cases"] += 1
        self.open_cases[case_id] = True
        self.active_case = case_id
        if self.state == "APPROVAL_CONSUMED":
            self.state = "ACTIVE"
        self._persist_case()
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
            self._persist_case()
            return c.decision(False, [f"TASK_LIMIT_EXCEEDED:{task_type}"])
        if self.active_task is not None:
            return c.decision(False, [f"TASK_ALREADY_ACTIVE:{self.active_task}"])
        self.counts[count_key] += 1
        self.active_task = task_type
        self.tasks_started.append(task_type)
        self._persist_case()
        return c.decision(True, [], {"task_type": task_type, "count": self.counts[count_key]})

    def end_task(self, task_type: str | None = None) -> dict:
        if self.active_task is None:
            return c.decision(False, ["NO_ACTIVE_TASK"])
        if task_type is not None and task_type != self.active_task:
            return c.decision(False, ["TASK_TYPE_MISMATCH"])
        self.active_task = None
        self._persist_case()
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
        self.used_invocations.add(invocation_id)
        if self.run_started_at is None:
            self.run_started_at = self._now_ts(now)
        self._persist_case()
        return c.decision(True, [], {"invocation_id": invocation_id})

    # ----- 실행 중 강제 차단(ER-N04) --------------------------------------
    def begin_metered_request(self, invocation_id: str, *, count: int = 1) -> dict:
        """서비스 요청을 보내기 전 요청 수 상한을 강제한다(사전 차단)."""
        if self.in_flight != invocation_id:
            return c.decision(False, ["INVOCATION_NOT_IN_FLIGHT"])
        if not _is_pos_int(count):
            return c.decision(False, ["INVALID_REQUEST_COUNT"])
        if self.ledger["metered_requests"] + count > (self.contract.get("max_model_service_requests") or 0):
            self.state = "STOPPED"
            self._persist_case()
            return c.decision(False, ["MODEL_SERVICE_REQUESTS_EXCEEDED"], {"preemptive": True})
        self.ledger["metered_requests"] += count
        self._persist_case()
        return c.decision(True, [], {"metered_requests": self.ledger["metered_requests"]})

    def write_output(self, invocation_id: str, chunk: bytes) -> dict:
        """출력 수집 단계에서 저장 상한을 넘기기 전에 차단한다."""
        if self.in_flight != invocation_id:
            return c.decision(False, ["INVOCATION_NOT_IN_FLIGHT"])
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
        self._persist_case()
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
            self._persist_case()
            return c.decision(False, reasons, {"state": self.state})
        return c.decision(True, [], {"state": self.state})

    # ----- 종료 계량·탐지(ER-N04) -----------------------------------------
    def end_invocation(self, invocation_id: str, usage: dict) -> dict:
        if self.in_flight != invocation_id:
            return c.decision(False, ["INVOCATION_NOT_IN_FLIGHT"])
        self.in_flight = None
        if not isinstance(usage, dict):
            self.state = "INCOMPLETE"
            self._persist_case()
            return c.decision(False, ["USAGE_RECORD_MISSING"], {"state": self.state, "detection_only": True})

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
            self.rejected_metering.append({"invocation_id": invocation_id, "usage": copy.deepcopy(usage), "reason_codes": list(reasons)})
            self.state = "INCOMPLETE"
            self._persist_case()
            return c.decision(False, c.merge_reasons(reasons), {"state": self.state, "ledger": self.ledger, "ledger_updated": False})

        # 검증된 계량값만 장부에 반영.
        self.ledger["invocations"].append({"invocation_id": invocation_id, "meters": copy.deepcopy(usage)})
        self.ledger["metered_requests"] += metered
        self.ledger["total_input_tokens"] += bd["total_input"]
        self.ledger["cached_input_tokens"] += bd["cached_input"]
        self.ledger["uncached_input_tokens"] += bd["uncached_input"]
        self.ledger["output_tokens"] += output_tokens
        self.ledger["elapsed_seconds"] += float(elapsed)
        self.ledger["output_bytes"] += output_bytes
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
            self._persist_case()
            return c.decision(
                False,
                detect,
                {"state": self.state, "ledger": self.ledger, "detection_only": True, "detected_after_completion": True},
            )
        self._persist_case()
        return c.decision(True, [], {"ledger": self.ledger, "detection_only": True})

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


def validate_independent_review(review) -> tuple[bool, list]:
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
    return (not reasons), reasons


def validate_hk_decision(decision) -> tuple[bool, list]:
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
    return (not reasons), reasons


def transition_case_state(
    current: str,
    target: str,
    *,
    case_id: str | None = None,
    independent_review: dict | None = None,
    hk_decision: dict | None = None,
) -> dict:
    """명시적 상태 전이. `PILOT_ACCEPTED`는 독립 심사 + HK 유효 결정에만 결속된다."""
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
        ok, rv = validate_independent_review(independent_review)
        reasons.extend(rv)
        ok_hk, hk = validate_hk_decision(hk_decision)
        reasons.extend(hk)
        if isinstance(hk_decision, dict) and case_id is not None and hk_decision.get("case_id") != case_id:
            reasons.append("HK_DECISION_CASE_MISMATCH")
        if isinstance(independent_review, dict) and case_id is not None and independent_review.get("case_id") not in (None, case_id):
            reasons.append("REVIEW_CASE_MISMATCH")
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
                "bound_review_id": independent_review.get("review_record_id"),
                "bound_hk_decision_id": hk_decision.get("decision_id"),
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
            self.store.write_state(self.case_id, existing)
        return result
