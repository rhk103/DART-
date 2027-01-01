"""R2-B03 — 사전 $0 추가 과금 차단·집행 가능한 사용량 한도 예산 가드 (오프라인).

Astra Handover v14.35 §7 원칙:
  - 추가 과금 상한 (`additional_charge_ceiling_microusd = 0`)은 실행 이전 강제 필수.
  - 실행 시간 상한: 독립 종료 통제 필수.
  - 출력 크기 상한: 저장·수집 단계 제한 필수.
  - 총 사용량 상한: 승인된 계량 단위에서 강제(비캐시 입력 기준 — 전체 입력과 구분).
  - 서비스 요청 횟수: 강제 가능 여부 확인 후 승인 계약에 반영. 사후 로그만으로 PASS 금지.
  - 잔여 사용량·추가 과금 차단·계량 수단 미확인 → 실행 전 FAIL_CLOSED.
  - 업무 단계(task) 1회 ≠ 실제 서비스 요청(metered request) 1회.

정직한 한계: 이 모듈은 합성 장부에 대한 집행기다. 실제 ChatGPT Business 계정의 잔여량·
추가 과금 차단은 오프라인에서 확인할 수 없다 → `BUSINESS_REMAINING_USAGE = UNVERIFIED`,
`BUSINESS_ADDITIONAL_COST_CONTROL = UNVERIFIED`, `actual_billing_microusd = null`.
"""
from __future__ import annotations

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

HK_REQUIRED_LIMITS = (
    "max_model_service_requests",
    "max_total_usage",            # 계량 단위: 비캐시 입력 토큰 (R2-M01 교정)
    "max_elapsed_seconds",
    "max_output_volume",          # 단위: bytes
)

USAGE_UNIT = "uncached_input_tokens"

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

    # 2) 업무 단계 상한.
    for f in BASE_LIMIT_FIELDS:
        v = contract.get(f)
        if not _is_pos_int(v):
            reasons.append(f"INVALID_LIMIT:{f}")
    retries = contract.get("automatic_retries")
    if retries is None:
        reasons.append("AUTOMATIC_RETRIES_MISSING")
    elif retries != 0 or isinstance(retries, bool):
        reasons.append("AUTOMATIC_RETRIES_NOT_ZERO")

    # 3) HK 결정 항목(미정이면 실행 전 차단).
    for f in HK_REQUIRED_LIMITS:
        if not _is_pos_int(contract.get(f)):
            reasons.append(f"LIMIT_UNDECIDED_PENDING_HK:{f}")

    # 4) 집행 수단 검증.
    enf = contract.get("enforcement")
    if not isinstance(enf, dict):
        reasons.append("ENFORCEMENT_CAPABILITY_UNVERIFIED:missing")
    else:
        for flag in ENFORCEMENT_FLAGS:
            if enf.get(flag) is not True:
                reasons.append(f"ENFORCEMENT_CAPABILITY_UNVERIFIED:{flag}")

    # 5) 계정 상태 — 잔여량·추가 과금 차단·청구액·동시 사용·귀속.
    rem = account_state.get("business_remaining_usage")
    if rem is None or rem == "UNVERIFIED" or not isinstance(rem, int) or isinstance(rem, bool):
        reasons.append("REMAINING_USAGE_UNVERIFIED")
    elif rem <= 0:
        reasons.append("REMAINING_USAGE_EXHAUSTED")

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
            "verdict_scope": "SYNTHETIC_CONTRACT_ONLY_ACCOUNT_STATE_UNVERIFIED_IN_REAL_ENV",
        },
    )


class BudgetGuard:
    """승인 소비·업무 단계·호출·계량 요청·사용량·시간·출력 상한 집행기."""

    def __init__(self, contract: dict):
        self.contract = contract or {}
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
        self.in_flight = None
        self.state = "INIT"
        self.ledger = {
            "invocations": [],
            "metered_requests": 0,
            "total_input_tokens": 0,
            "cached_input_tokens": 0,
            "uncached_input_tokens": 0,
            "output_tokens": 0,
            "elapsed_seconds": 0.0,
            "output_bytes": 0,
        }

    def consume_approval(self, approval_id: str) -> dict:
        if approval_id in self.consumed_approvals:
            self.state = "STOPPED"
            return c.decision(False, ["APPROVAL_ALREADY_CONSUMED"])
        self.consumed_approvals.append(approval_id)
        return c.decision(True, [], {"approval_id": approval_id})

    def start_case(self, case_id: str) -> dict:
        if case_id in self.open_cases:
            return c.decision(False, ["CASE_DUPLICATE"])
        if self.counts["cases"] + 1 > (self.contract.get("max_cases") or 0):
            self.state = "STOPPED"
            return c.decision(False, ["CASE_LIMIT_EXCEEDED"])
        self.counts["cases"] += 1
        self.open_cases[case_id] = True
        return c.decision(True, [], {"case_id": case_id})

    def start_task(self, case_id: str, task_type: str, *, is_retry: bool = False) -> dict:
        if is_retry:
            # 자동·동일 재시도 0 — 재시도 폭주는 여기서 전부 차단된다.
            return c.decision(False, ["RETRY_FORBIDDEN"])
        if task_type not in TASK_LIMIT_KEYS:
            return c.decision(False, ["UNKNOWN_TASK_TYPE"])
        if case_id not in self.open_cases:
            return c.decision(False, ["CASE_NOT_OPEN"])
        count_key, limit_key = TASK_LIMIT_KEYS[task_type]
        limit = self.contract.get(limit_key)
        if not _is_nonneg_int(limit) or self.counts[count_key] + 1 > limit:
            self.state = "STOPPED"
            return c.decision(False, [f"TASK_LIMIT_EXCEEDED:{task_type}"])
        self.counts[count_key] += 1
        return c.decision(True, [], {"task_type": task_type, "count": self.counts[count_key]})

    def begin_invocation(self, invocation_id: str) -> dict:
        if self.in_flight is not None:
            return c.decision(False, ["INVOCATION_CONCURRENCY_EXCEEDED"])
        self.in_flight = invocation_id
        return c.decision(True, [], {"invocation_id": invocation_id})

    def end_invocation(self, invocation_id: str, usage: dict) -> dict:
        if self.in_flight != invocation_id:
            return c.decision(False, ["INVOCATION_NOT_IN_FLIGHT"])
        self.in_flight = None
        if not isinstance(usage, dict):
            self.state = "INCOMPLETE"
            return c.decision(False, ["USAGE_RECORD_MISSING"])

        reasons = []
        # 계량 요청 수 미확인 → 사후 로그만으로 PASS 금지, 불완전 상태 보존.
        metered = usage.get("metered_requests")
        if metered is None or not isinstance(metered, int) or isinstance(metered, bool) or metered < 0:
            reasons.append("METERED_REQUESTS_UNKNOWN")
            metered = None

        # 토큰 분해 — 비캐시 입력 기준으로 상한 산정(전체 입력을 신규 입력으로 쓰지 않음).
        try:
            bd = token_breakdown(usage.get("total_input_tokens"), usage.get("cached_input_tokens"))
        except (ValueError, TypeError):
            reasons.append("INVALID_TOKEN_BREAKDOWN")
            bd = None

        output_tokens = usage.get("output_tokens")
        elapsed = usage.get("elapsed_seconds")
        out_bytes = usage.get("output_bytes")
        for label, val in (("output_tokens", output_tokens), ("elapsed_seconds", elapsed), ("output_bytes", out_bytes)):
            if val is None or isinstance(val, bool) or not isinstance(val, (int, float)) or val < 0:
                reasons.append(f"USAGE_FIELD_INVALID:{label}")

        self.ledger["invocations"].append({"invocation_id": invocation_id, "meters": usage})
        if metered is not None:
            self.ledger["metered_requests"] += metered
            if self.ledger["metered_requests"] > (self.contract.get("max_model_service_requests") or 0):
                reasons.append("MODEL_SERVICE_REQUESTS_EXCEEDED")
        if bd is not None:
            self.ledger["total_input_tokens"] += bd["total_input"]
            self.ledger["cached_input_tokens"] += bd["cached_input"]
            self.ledger["uncached_input_tokens"] += bd["uncached_input"]
            if self.ledger["uncached_input_tokens"] > (self.contract.get("max_total_usage") or 0):
                reasons.append("TOTAL_USAGE_EXCEEDED")
        if isinstance(output_tokens, (int, float)) and not isinstance(output_tokens, bool):
            self.ledger["output_tokens"] += output_tokens
        if isinstance(elapsed, (int, float)) and not isinstance(elapsed, bool):
            self.ledger["elapsed_seconds"] += float(elapsed)
            if self.ledger["elapsed_seconds"] > (self.contract.get("max_elapsed_seconds") or 0):
                reasons.append("ELAPSED_LIMIT_EXCEEDED")
        if isinstance(out_bytes, (int, float)) and not isinstance(out_bytes, bool):
            self.ledger["output_bytes"] += out_bytes
            if self.ledger["output_bytes"] > (self.contract.get("max_output_volume") or 0):
                reasons.append("OUTPUT_VOLUME_EXCEEDED")

        if reasons:
            self.state = "INCOMPLETE" if "METERED_REQUESTS_UNKNOWN" in reasons else "STOPPED"
            return c.decision(False, reasons, {"ledger": self.ledger})
        return c.decision(True, [], {"ledger": self.ledger})


def classify_outcome(signals: dict) -> dict:
    """Astra §9.3 우선순위 — 상태 하향 금지 규칙을 합성 신호에 적용한다."""
    if not isinstance(signals, dict):
        return {"status": "INCOMPLETE", "uncertain_preserved": True}
    started = bool(signals.get("started", False))
    if not started:
        return {"status": "REFUSED_BEFORE_START", "uncertain_preserved": False}

    # 이미 시작된 사건은 어떤 경우에도 REFUSED_BEFORE_START로 기록하지 않는다.
    if signals.get("unauthorized_write"):
        return {"status": "INCIDENT_BLOCKED", "uncertain_preserved": False}
    if signals.get("sensitive_transmission_suspected") and signals.get("output_normal"):
        return {"status": "INCIDENT_BLOCKED", "uncertain_preserved": False}
    if signals.get("input_change_trace"):
        return {"status": "INCIDENT_BLOCKED", "uncertain_preserved": False}
    if signals.get("approval_expired_while_running") or signals.get("timeout"):
        return {"status": "STOPPED", "uncertain_preserved": False}
    if signals.get("approval_duplicate_uncertain"):
        return {"status": "INCOMPLETE", "uncertain_preserved": True}
    if signals.get("usage_unverified") and signals.get("output_normal"):
        return {"status": "INCOMPLETE", "uncertain_preserved": False}
    if signals.get("ledger_record_failed") and signals.get("result_secured"):
        return {"status": "INCOMPLETE", "uncertain_preserved": False}
    if signals.get("all_verified") and signals.get("review_required") is False:
        return {"status": "PILOT_ACCEPTED", "uncertain_preserved": False}
    return {"status": "COMPLETED_REVIEW_REQUIRED", "uncertain_preserved": False}
