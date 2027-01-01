"""합성 시험용 픽스처 — 전부 가상 경로·가상 호스트·가상 값이며 외부 호출 없음."""
from __future__ import annotations

import copy

CASE_ID = "CASE-SYN-01"
WATCH_A = "/home/opc/dart-collab/to-codex"
WATCH_B = "/home/opc/dart-collab/from-muse"
PILOT_ROOT = "/srv/iaas-pilot/syn-case-01"
APPROVED_HOST = "api.approved-audit.invalid"


def valid_isolation_spec() -> dict:
    return {
        "watch_paths": [WATCH_A, WATCH_B],
        "pilot_roots": {
            "input": f"{PILOT_ROOT}/input",
            "request_slot": f"{PILOT_ROOT}/requests",
            "auditor_output": f"{PILOT_ROOT}/auditor-out",
            "result_slot": f"{PILOT_ROOT}/results",
            "evidence_store": f"{PILOT_ROOT}/evidence",
            "collector_scratch": f"{PILOT_ROOT}/collector-work",
        },
        "role_write_roots": {
            "AUDITOR": [f"{PILOT_ROOT}/auditor-out"],
            "COLLECTOR": [f"{PILOT_ROOT}/results", f"{PILOT_ROOT}/evidence", f"{PILOT_ROOT}/collector-work"],
            "PICKLE": [f"{PILOT_ROOT}/requests"],
            "WATCHER": [WATCH_A, WATCH_B],
        },
        "watcher_access_roots": ["/home/opc/dart-collab"],
        "watcher_tmp_access": "UNVERIFIED",
        "watch_pilot_directory_write_denied": "UNVERIFIED",
        "os_boundary_enforced": False,
        "same_os_identity": True,
        "permission_independence_claim": "UNVERIFIED",
        "watch_log_unchanged_as_zero_execution_proof": False,
    }


def valid_policy() -> dict:
    return {
        "cli_version": "0.178.0",
        "analytics": {"explicit": True, "enabled": False},
        "telemetry": {"explicit": True, "enabled": False},
        "otel": {"explicit": True, "enabled": False},
        "error_reporting": {"explicit": True, "enabled": False},
        "usage_tracking": {"explicit": True, "enabled": False},
        "effective_config_source_verified": True,
        "workspace": {
            "is_git_repo": False,
            "dot_git_absent": True,
            "skip_git_repo_check": True,
        },
        "secret_files": {
            "scan_completed": True,
            "scan_status": "COMPLETED",
            "scan_error": None,
            "dot_env_count": 0,
            "key_file_count": 0,
            "secret_pattern_hits": 0,
            "excluded_patterns": [".env", ".env.*", "*.pem", "*.key", "auth.json", ".npmrc", ".netrc", "id_*"],
        },
        "egress": {
            "mode": "deny_by_default",
            "allowlist": [
                {"scheme": "https", "host": APPROVED_HOST, "port": 443},
            ],
        },
        "subprocess_network_allowed": False,
        "output_secret_scan_required": True,
    }


def valid_contract() -> dict:
    import isolation

    return {
        "approval_id": "APR-SYN-01",
        "case_id": CASE_ID,
        # R1-F01 승인 계약 핀 결속 — 합성 고정값(실제 입력 핀 아님)
        "input_pin_sha256": "1" * 64,
        "input_manifest_sha256": "2" * 64,
        "instruction_sha256": "3" * 64,
        "policy_sha256": isolation.BASELINE_MATRIX_SHA256,
        "approval_valid_from": "2027-01-01T18:00:00+09:00",
        "approval_valid_until": "2027-01-01T19:00:00+09:00",
        "additional_charge_ceiling_microusd": 0,
        "max_cases": 1,
        "max_initial_audit_tasks": 1,
        "max_auditor_review_tasks": 1,
        "max_developer_responses": 1,
        "max_recovery_checks": 1,
        "max_second_line_reviews": 1,
        "automatic_retries": 0,
        # HK 결정 항목 — 합성 픽스처에서만 채워진 가상값. 실제 승인값이 아니다.
        "max_model_service_requests": 5,
        "max_total_usage": 200_000,
        "max_total_usage_unit": "business_total_usage",
        "auxiliary_uncached_input_limit": 200_000,
        "auxiliary_uncached_input_unit": "uncached_input_tokens",
        "max_elapsed_seconds": 1_300,
        "max_output_volume": 200_000,
        "enforcement": {
            "pre_run_charge_block_enforced": True,
            "hard_elapsed_termination_enforced": True,
            "output_cap_enforced": True,
            "usage_metering_verified": True,
            "single_use_approval_enforced": True,
        },
    }


def verified_account_state() -> dict:
    """합성 '검증 완료' 가정 상태. 실제 계정 관측값이 아니다."""
    return {
        "business_remaining_usage": 250_000,
        "business_remaining_usage_unit": "business_total_usage",
        "business_additional_cost_control": "ENFORCED_ZERO_CHARGE_STOP",
        "actual_billing_microusd": None,
        "concurrent_account_usage": "NONE",
        "usage_attribution_verified": True,
    }


def real_unverified_account_state() -> dict:
    """현재 실제 상태. 잔여량·단위·추가 과금 차단 전부 미확인."""
    return {
        "business_remaining_usage": "UNVERIFIED",
        "business_additional_cost_control": "UNVERIFIED",
        "actual_billing_microusd": None,
        "concurrent_account_usage": "UNKNOWN",
        "usage_attribution_verified": False,
    }


def build_chain(n: int = 6, case_id: str = CASE_ID) -> list:
    import common as c
    import isolation

    chain = []
    prev = None
    for i in range(1, n + 1):
        mid = f"MSG-SYN-{i:04d}"
        payload = {"step": i, "from_case": case_id}
        msg = isolation.make_message(
            case_id=case_id,
            sequence=i,
            message_id=mid,
            parent_message_id=prev,
            payload=payload,
            created_at=f"2027-01-01T18:00:{i:02d}+09:00",
            received_at=f"2027-01-01T18:00:{i + 1:02d}+09:00",
            processing_state="RECEIVED",
        )
        chain.append(msg)
        prev = mid
    return copy.deepcopy(chain)


def build_final_chain(case_id: str = CASE_ID, result: dict | None = None) -> list:
    """ER-N01 확정 기록 결속용 3단계 체인: 요청 → 감사자 출력 → 수집기 최종 전달."""
    import common as c
    import isolation

    result = result or {"conclusion": "CONDITIONAL_SYNTHETIC", "findings": [{"id": "SYN-F-01"}]}
    m1 = isolation.make_message(
        case_id=case_id,
        sequence=1,
        message_id="MSG-SYN-1001",
        parent_message_id=None,
        payload={"kind": "audit_request", "case_id": case_id},
        created_at="2027-01-01T18:00:01+09:00",
        received_at="2027-01-01T18:00:02+09:00",
        processing_state="RECEIVED",
    )
    m2 = isolation.make_message(
        case_id=case_id,
        sequence=2,
        message_id="MSG-SYN-1002",
        parent_message_id="MSG-SYN-1001",
        payload={"kind": "audit_result", "result": result},
        created_at="2027-01-01T18:00:03+09:00",
        received_at="2027-01-01T18:00:04+09:00",
        processing_state="RECEIVED",
    )
    m3 = isolation.make_message(
        case_id=case_id,
        sequence=3,
        message_id="MSG-SYN-1003",
        parent_message_id="MSG-SYN-1002",
        payload={
            "kind": "result_delivery",
            "result": copy.deepcopy(result),
            "source_output_message_id": "MSG-SYN-1002",
            "source_output_sha256": m2["payload_sha256"],
        },
        created_at="2027-01-01T18:00:05+09:00",
        received_at="2027-01-01T18:00:06+09:00",
        processing_state="RECORDED",
    )
    return [m1, m2, m3]
