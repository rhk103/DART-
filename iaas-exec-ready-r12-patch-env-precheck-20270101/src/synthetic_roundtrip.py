"""B-10 / B-11 — 오프라인 합성 무중계 왕복 및 사건 복구 (외부 호출 0회).

R1.1 보완:
  - R1-F01: 승인 계약을 입력·지시문·정책 핀에 결속하고, 업무 단계 유효성 → 승인·계약·입력·시간·잔여량
    확인(호출 시작 판정) → 승인된 메시지 전달(단일 전송 경계·수신 확인) → 실행 결과·사용량 기록
    순서를 강제한다. 최초 기록·재검토 증거가 영속 성공한 뒤에만 `RECORDED` 전달 메시지를 공개한다.
  - R1-F02: 각 호출에서 실행 중 계량(begin_metered_request)과 종료 정산(end_invocation)을 1회로 정산한다.
  - R1-F03: 영속 저장 실패는 정상 완료로 처리하지 않으며, 사건 ID만으로 새 객체/새 프로세스에서 복구한다.

HK 중계 금지: 메일박스는 저장소가 HK 역할의 송·수신을 거부한다(`HK_RELAY_FORBIDDEN`).
"""
from __future__ import annotations

import copy
import fcntl
import json
import os

import common as c
import input_pin
import isolation
import transmission_guard as tg
from budget_guard import BudgetGuard, OutcomeTracker, transition_case_state
from store import DurableStore, _case_key, _fsync_dir

SYNTHETIC_CONTRACT_BASE = {
    "additional_charge_ceiling_microusd": 0,
    "max_cases": 1,
    "max_initial_audit_tasks": 1,
    "max_auditor_review_tasks": 1,
    "max_developer_responses": 1,
    "max_recovery_checks": 1,
    "max_second_line_reviews": 1,
    "automatic_retries": 0,
    "max_model_service_requests": 5,
    "max_total_usage": 200_000,
    "max_total_usage_unit": "business_total_usage",
    "auxiliary_uncached_input_limit": 200_000,
    "auxiliary_uncached_input_unit": "uncached_input_tokens",
    "max_elapsed_seconds": 1_300,
    "max_output_volume": 200_000,
    "approval_valid_from": "2027-01-01T18:00:00+09:00",
    "approval_valid_until": "2027-01-01T19:00:00+09:00",
    "enforcement": {
        "pre_run_charge_block_enforced": True,
        "hard_elapsed_termination_enforced": True,
        "output_cap_enforced": True,
        "usage_metering_verified": True,
        "single_use_approval_enforced": True,
    },
}

SYNTHETIC_ACCOUNT_STATE = {
    "business_remaining_usage": 250_000,
    "business_remaining_usage_unit": "business_total_usage",
    "business_additional_cost_control": "ENFORCED_ZERO_CHARGE_STOP",
    "actual_billing_microusd": None,
    "concurrent_account_usage": "NONE",
    "usage_attribution_verified": True,
}

SYNTHETIC_FILES = {
    "input/alpha.txt": b"synthetic input alpha - offline only\n",
    "input/beta.txt": b"synthetic input beta - offline only\n",
}
SYNTHETIC_INSTRUCTION = "SYNTHETIC AUDIT INSTRUCTION v1 - offline only; no real data."

# 합성 전송 정책·목적지(실제 네트워크 호출 없음 — 전부 오프라인 합성 라벨).
SYNTHETIC_DESTINATION = {"scheme": "https", "host": "api.approved-audit.invalid", "port": 443}
SYNTHETIC_TRANSMISSION_POLICY = {
    "cli_version": "0.178.0",
    "analytics": {"explicit": True, "enabled": False},
    "telemetry": {"explicit": True, "enabled": False},
    "otel": {"explicit": True, "enabled": False},
    "error_reporting": {"explicit": True, "enabled": False},
    "usage_tracking": {"explicit": True, "enabled": False},
    "effective_config_source_verified": True,
    "workspace": {"is_git_repo": False, "dot_git_absent": True, "skip_git_repo_check": True},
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
        "allowlist": [{"scheme": "https", "host": "api.approved-audit.invalid", "port": 443}],
    },
    "subprocess_network_allowed": False,
    "output_secret_scan_required": True,
}

# 업무 단계별로 승인된 메시지 종류(그 외 업무 단계·메시지 조합은 소비 가능 요청 0).
TASK_MESSAGE_KINDS = {
    "initial_audit": ("audit_request",),
    "developer_response": ("developer_response",),
    "auditor_review": ("auditor_rereview",),
    "recovery_check": ("recovery_check",),
    "second_line_review": ("second_line_review",),
}


def _zero_usage() -> dict:
    return {
        "metered_requests": 0,
        "total_input_tokens": 0,
        "cached_input_tokens": 0,
        "output_tokens": 0,
        "elapsed_seconds": 0,
        "output_bytes": 0,
        "business_total_usage": 0,
    }


def synthetic_contract(
    case_id: str,
    approval_id: str = "APR-SYN-RT-01",
    *,
    files: dict | None = None,
    instruction=None,
    manifest: dict | None = None,
) -> dict:
    """승인 계약 — 사건·승인 ID와 입력·지시문·정책 핀을 함께 고정한다(R1-F01)."""
    files = SYNTHETIC_FILES if files is None else files
    instruction = SYNTHETIC_INSTRUCTION if instruction is None else instruction
    if manifest is None:
        manifest = input_pin.build_input_manifest(case_id, files, instruction)
    ct = copy.deepcopy(SYNTHETIC_CONTRACT_BASE)
    ct["approval_id"] = approval_id
    ct["case_id"] = case_id
    ct = input_pin.bind_contract_pins(
        ct,
        manifest,
        policy_sha256=isolation.BASELINE_MATRIX_SHA256,
        case_id=case_id,
        approval_id=approval_id,
    )
    return ct


def synthetic_usage(**over) -> dict:
    u = {
        "metered_requests": 1,
        "total_input_tokens": 50_000,
        "cached_input_tokens": 40_000,
        "output_tokens": 500,
        "elapsed_seconds": 60,
        "output_bytes": 2_000,
        "business_total_usage": 10_000,
    }
    u.update(over)
    return u


class LocalMailbox:
    """로컬 파일 기반 합성 메일박스. HK 중계 역할을 거부한다."""

    def __init__(self, root: str):
        self.dir = os.path.join(os.path.abspath(root), "mailbox")
        os.makedirs(self.dir, exist_ok=True)
        self.hk_relay_attempts = 0
        self.hk_relay_rejections = 0

    def path(self, case_id: str) -> str:
        return os.path.join(self.dir, _case_key(case_id) + ".jsonl")

    def messages(self, case_id: str) -> list:
        p = self.path(case_id)
        out = []
        if not os.path.isfile(p):
            return out
        with open(p, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    out.append(json.loads(line))
        return out

    def read_receipt(self, case_id: str, message_id: str) -> str | None:
        """디스크에 보존된 메시지 줄 원문의 SHA-256을 재독해 수신 확인 값으로 돌려준다."""
        p = self.path(case_id)
        if not os.path.isfile(p):
            return None
        last = None
        try:
            with open(p, "rb") as fh:
                for raw in fh:
                    raw = raw.rstrip(b"\n")
                    if not raw:
                        continue
                    try:
                        obj = json.loads(raw.decode("utf-8"))
                    except Exception:
                        continue
                    if isinstance(obj, dict) and obj.get("message_id") == message_id:
                        last = raw
        except OSError:
            return None
        if last is None:
            return None
        return c.bytes_sha256(last)

    def send(self, message: dict) -> dict:
        if not isinstance(message, dict):
            return c.decision(False, ["MESSAGE_INVALID"])
        if message.get("sender_role") == "HK" or message.get("receiver_role") == "HK":
            self.hk_relay_attempts += 1
            self.hk_relay_rejections += 1
            return c.decision(False, ["HK_RELAY_FORBIDDEN"])
        case_id = message.get("case_id")
        if not isinstance(case_id, str) or not case_id:
            return c.decision(False, ["CASE_ID_MISSING"])
        lock_path = os.path.join(self.dir, ".mailbox.lock")
        with open(lock_path, "a+", encoding="utf-8") as lock_fh:
            fcntl.flock(lock_fh.fileno(), fcntl.LOCK_EX)
            try:
                existing = self.messages(case_id)
                candidate = existing + [copy.deepcopy(message)]
                check = isolation.validate_message_chain(candidate, case_id)
                if not check["ok"]:
                    return c.decision(False, c.merge_reasons(["MESSAGE_CHAIN_REJECTED"], check["reason_codes"]))
                line = json.dumps(message, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
                data = line.encode("utf-8")
                try:
                    fd = os.open(self.path(case_id), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
                except OSError as exc:
                    return c.decision(False, ["MAILBOX_OPEN_FAILED", f"MAILBOX_OPEN_ERROR:{type(exc).__name__}"])
                try:
                    written = 0
                    try:
                        while written < len(data):
                            n = os.write(fd, data[written:])
                            if not isinstance(n, int) or n <= 0:
                                break
                            written += n
                    except OSError as exc:
                        return c.decision(
                            False,
                            ["MAILBOX_WRITE_FAILED", f"MAILBOX_WRITE_ERROR:{type(exc).__name__}"],
                            {"bytes_written": written, "bytes_expected": len(data)},
                        )
                    if written != len(data):
                        return c.decision(
                            False,
                            ["MAILBOX_PARTIAL_WRITE"],
                            {"bytes_written": written, "bytes_expected": len(data)},
                        )
                    try:
                        os.fsync(fd)
                    except OSError as exc:
                        return c.decision(False, ["MAILBOX_FSYNC_FAILED", f"MAILBOX_FSYNC_ERROR:{type(exc).__name__}"])
                finally:
                    os.close(fd)
                try:
                    _fsync_dir(self.dir)
                except OSError as exc:
                    return c.decision(False, ["MAILBOX_DIR_SYNC_FAILED", f"MAILBOX_DIR_SYNC_ERROR:{type(exc).__name__}"])
                return c.decision(True, [], {"message_id": message.get("message_id"), "sequence": message.get("sequence")})
            finally:
                fcntl.flock(lock_fh.fileno(), fcntl.LOCK_UN)


class _MailboxTransport:
    """TransmissionGate의 sender — 합성 메일박스에 기록하고 수신 해시를 재독해 돌려준다."""

    def __init__(self, mailbox: LocalMailbox):
        self.mailbox = mailbox

    def __call__(self, destination, data):
        try:
            msg = json.loads(data.decode("utf-8"))
        except Exception:
            return {"sent": False, "reason_codes": ["MAILBOX_PAYLOAD_DECODE_FAILED"]}
        res = self.mailbox.send(msg)
        if not res["ok"]:
            return {"sent": False, "reason_codes": res["reason_codes"]}
        receipt = self.mailbox.read_receipt(msg["case_id"], msg["message_id"])
        return {"sent": True, "sent_bytes": data, "received_sha256": receipt}


def validate_task_message_authority(task_type: str, payload_kind: str) -> dict:
    """업무 단계 유효성 확인 — 승인된 업무 단계와 메시지 종류가 일치해야 한다(T02)."""
    if task_type not in TASK_MESSAGE_KINDS:
        return c.decision(False, ["UNKNOWN_TASK_TYPE"], {"task_type": task_type})
    if payload_kind not in TASK_MESSAGE_KINDS[task_type]:
        return c.decision(
            False,
            [f"UNAUTHORIZED_TASK_MESSAGE:{payload_kind}"],
            {"task_type": task_type, "payload_kind": payload_kind},
        )
    return c.decision(True, [], {"task_type": task_type, "payload_kind": payload_kind})


def _mk_message(case_id, seq, mid, parent, payload, *, state="RECEIVED"):
    return isolation.make_message(
        case_id=case_id,
        sequence=seq,
        message_id=mid,
        parent_message_id=parent,
        payload=payload,
        created_at=f"2027-01-01T18:31:{seq:02d}+09:00",
        received_at=f"2027-01-01T18:31:{seq + 1:02d}+09:00",
        processing_state=state,
    )


def _authorized_step(
    guard,
    gate,
    mailbox,
    case_id,
    *,
    task_type,
    invocation_id,
    message,
    channel,
    usage,
    contract,
    trace,
):
    """R1-F01 강제 순서 + R1.2(R11-S02/S12) 종료·실패 전파·송신 후 불확실 정산.

    - 모든 `end_task` 반환값을 확인한다. 호출 종료와 업무 종료 중 하나라도 실패하면 정상 단계
      완료로 처리하지 않으며, 최초 실패와 정리 과정의 추가 실패를 함께 보존한다.
    - 실행 중 출력을 `write_output`으로 관측하고 종료 정산(`end_invocation`)과 1회만 합산한다.
    - 송신 전 차단만 실제 미사용 0 정산을 허용하고, 송신 후 수신 확인 누락·응답 유실은
      0 사용량으로 단정하지 않고 불확실 상태로 보존한다.
    - 이미 발생한 전달·계량·기록은 삭제하지 않는다.
    """
    payload = message.get("payload") or {}
    kind = payload.get("kind")
    ta = validate_task_message_authority(task_type, kind)
    if not ta["ok"]:
        return {"ok": False, "stage": "TASK_MESSAGE_AUTHORITY", "decision": ta}
    pp = input_pin.payload_pins_match_contract(payload, contract)
    if not pp["ok"]:
        return {"ok": False, "stage": "PAYLOAD_PIN_BINDING", "decision": pp}

    st = guard.start_task(case_id, task_type)
    if not st["ok"]:
        return {"ok": False, "stage": "TASK_START", "decision": st}

    inv = guard.begin_invocation(invocation_id)
    if not inv["ok"]:
        te = guard.end_task(task_type)
        codes = c.merge_reasons(inv.get("reason_codes") or [], [] if te.get("ok") else te.get("reason_codes") or [])
        return {
            "ok": False,
            "stage": "INVOCATION_BEGIN",
            "decision": c.decision(
                False,
                codes,
                {
                    "primary_reason_codes": inv.get("reason_codes") or [],
                    "cleanup_reason_codes": [] if te.get("ok") else te.get("reason_codes") or [],
                    "task_end_decision": te.get("decision"),
                    "primary_stage": "INVOCATION_BEGIN",
                },
            ),
        }

    mr = guard.begin_metered_request(invocation_id, count=1)
    if not mr["ok"]:
        end = guard.end_invocation(invocation_id, _zero_usage())
        te = guard.end_task(task_type)
        codes = c.merge_reasons(
            mr.get("reason_codes") or [],
            [] if end.get("ok") else end.get("reason_codes") or [],
            [] if te.get("ok") else te.get("reason_codes") or [],
        )
        return {
            "ok": False,
            "stage": "METERED_REQUEST",
            "decision": c.decision(
                False,
                codes,
                {
                    "primary_reason_codes": mr.get("reason_codes") or [],
                    "cleanup_reason_codes": c.merge_reasons(
                        [] if end.get("ok") else end.get("reason_codes") or [],
                        [] if te.get("ok") else te.get("reason_codes") or [],
                    ),
                    "end_decision": end.get("decision"),
                    "task_end_decision": te.get("decision"),
                    "primary_stage": "METERED_REQUEST",
                },
            ),
        }

    # R11-S02·S12: 실행 중 출력 관측 — 종료 정산과 같은 양을 한 번만 반영한다.
    out_size = usage.get("output_bytes") if isinstance(usage, dict) else None
    if isinstance(out_size, int) and not isinstance(out_size, bool) and out_size >= 0:
        base = ("OUTPUT:" + invocation_id + ":").encode("utf-8")
        chunk = (base * ((out_size // len(base)) + 1))[:out_size] if out_size else b""
        wo = guard.write_output(invocation_id, chunk)
        trace.setdefault("inflight_output_observations", []).append(
            {
                "step": invocation_id,
                "decision": wo["decision"],
                "output_bytes_observed": (wo.get("details") or {}).get("output_bytes"),
                "reason_codes": wo.get("reason_codes"),
            }
        )
        if not wo["ok"]:
            ab = guard.abort_invocation(invocation_id, "STOPPED", reason_codes=wo["reason_codes"])
            te = guard.end_task(task_type)
            codes = c.merge_reasons(
                wo.get("reason_codes") or [],
                ab.get("reason_codes") or [],
                [] if te.get("ok") else te.get("reason_codes") or [],
            )
            return {
                "ok": False,
                "stage": "OUTPUT_CAP",
                "decision": c.decision(
                    False,
                    codes,
                    {
                        "output": wo.get("details"),
                        "aborted_state": guard.state,
                        "task_end_decision": te.get("decision"),
                        "primary_stage": "OUTPUT_CAP",
                    },
                ),
            }

    pub = gate.transmit(SYNTHETIC_DESTINATION, message, _MailboxTransport(mailbox), channel=channel)
    trace.setdefault("transmission_checks", []).append(
        {
            "step": invocation_id,
            "channel": channel,
            "message_id": message.get("message_id"),
            "decision": pub["decision"],
            "transmission_state": pub["details"].get("transmission_state"),
            "delivery_confirmed": pub["details"].get("delivery_confirmed"),
            "verified_sha256": pub["details"].get("verified_sha256"),
        }
    )
    if not pub["ok"]:
        tstate = (pub.get("details") or {}).get("transmission_state")
        if tstate == "NOT_SENT_BLOCKED":
            # 송신 시도 전 차단 — 실제 미사용 근거가 있을 때만 0 정산을 허용한다.
            end = guard.end_invocation(invocation_id, _zero_usage())
            te = guard.end_task(task_type)
            codes = c.merge_reasons(
                pub.get("reason_codes") or [],
                [] if end.get("ok") else end.get("reason_codes") or [],
                [] if te.get("ok") else te.get("reason_codes") or [],
            )
            return {
                "ok": False,
                "stage": "TRANSMISSION",
                "publication": pub,
                "decision": c.decision(
                    False,
                    codes,
                    {
                        "transmission_state": tstate,
                        "usage_confirmed_zero": bool(end.get("ok")),
                        "delivery_confirmed": False,
                        "primary_reason_codes": pub.get("reason_codes") or [],
                        "cleanup_reason_codes": c.merge_reasons(
                            [] if end.get("ok") else end.get("reason_codes") or [],
                            [] if te.get("ok") else te.get("reason_codes") or [],
                        ),
                        "end_decision": end.get("decision"),
                        "task_end_decision": te.get("decision"),
                        "primary_stage": "TRANSMISSION",
                    },
                ),
            }
        # R11-S02·S07: 송신 후 수신 확인 누락·응답 유실 — 0 사용량으로 단정하지 않는다.
        settle = guard.settle_uncertain_transmission(invocation_id, tstate, reason_codes=pub.get("reason_codes"))
        te = guard.end_task(task_type)
        codes = c.merge_reasons(
            settle.get("reason_codes") or pub.get("reason_codes") or [],
            [] if te.get("ok") else te.get("reason_codes") or [],
        )
        return {
            "ok": False,
            "stage": "TRANSMISSION",
            "publication": pub,
            "decision": c.decision(
                False,
                codes,
                {
                    "transmission_state": tstate,
                    "usage_confirmed_zero": False,
                    "delivery_confirmed": False,
                    "settlement": settle.get("details"),
                    "primary_reason_codes": settle.get("reason_codes") or pub.get("reason_codes") or [],
                    "cleanup_reason_codes": [] if te.get("ok") else te.get("reason_codes") or [],
                    "task_end_decision": te.get("decision"),
                    "primary_stage": "TRANSMISSION",
                },
            ),
        }

    end = guard.end_invocation(invocation_id, usage)
    te = guard.end_task(task_type)
    if not end["ok"] or not te["ok"]:
        codes = c.merge_reasons(
            [] if end.get("ok") else end.get("reason_codes") or [],
            [] if te.get("ok") else te.get("reason_codes") or [],
        )
        stage = "TASK_END" if end.get("ok") else "INVOCATION_END"
        return {
            "ok": False,
            "stage": stage,
            "publication": pub,
            "decision": c.decision(
                False,
                codes,
                {
                    "primary_reason_codes": [] if end.get("ok") else end.get("reason_codes") or [],
                    "cleanup_reason_codes": [] if te.get("ok") else te.get("reason_codes") or [],
                    "end_decision": end.get("decision"),
                    "task_end_decision": te.get("decision"),
                    "delivery_preserved": True,
                    "delivery_confirmed": True,
                    "primary_stage": stage,
                },
            ),
        }
    return {"ok": True, "publication": pub, "end": end}


def run_roundtrip(
    root: str,
    case_id: str = "CASE-SYN-RT-01",
    *,
    files=None,
    instruction=None,
    tamper_files_before_request=None,
    approval_id: str = "APR-SYN-RT-01",
    store=None,
    mailbox=None,
    guard_factory=None,
    contract_overrides: dict | None = None,
    task_overrides: dict | None = None,
) -> dict:
    """합성 무중계 왕복 전체를 실행하고 trace를 반환한다."""
    files = dict(files or SYNTHETIC_FILES)
    instruction = instruction if instruction is not None else SYNTHETIC_INSTRUCTION
    store = store if store is not None else DurableStore(root)
    mailbox = mailbox if mailbox is not None else LocalMailbox(root)
    now = "2027-01-01T18:30:00+09:00"
    task_overrides = dict(task_overrides or {})
    gate = tg.TransmissionGate(copy.deepcopy(SYNTHETIC_TRANSMISSION_POLICY))
    trace = {
        "schema": "iaas.synthetic_roundtrip_trace.2",
        "case_id": case_id,
        "scope": "OFFLINE_SYNTHETIC_NO_NETWORK_NO_HK_RELAY",
        "steps": [],
        "hk_relay_count": 0,
        "external_transmission_count": 0,
        "network_calls": 0,
        "synthetic_only": True,
        "transmission_checks": [],
        "metering_reconciliations": [],
        "inflight_output_observations": [],
    }
    steps = trace["steps"]
    guard_ref = {"guard": None}

    def fail(stage, failure):
        trace["failed_at"] = stage
        trace["failure"] = failure
        g = guard_ref.get("guard")
        if g is not None:
            trace["ledger_final"] = copy.deepcopy(g.ledger)
            trace["uncertain_transmissions"] = copy.deepcopy(g.uncertain_transmissions)
            trace["guard_state"] = g.state
            trace["guard_outcome_status"] = g.case_outcome_status
            trace["outcome_locked"] = g.outcome_locked
        return trace

    # 1) 승인된 합성 입력·지시문 고정 (B-03)
    manifest = input_pin.build_input_manifest(case_id, files, instruction)
    pin_check = input_pin.verify_input_pin(manifest, files, instruction, expected_case_id=case_id)
    if not pin_check["ok"]:
        return fail("INPUT_PIN", pin_check)
    steps.append(
        {
            "step": "INPUT_PIN",
            "decision": pin_check["decision"],
            "pin_sha256": manifest["pin_sha256"],
            "manifest_sha256": manifest["manifest_sha256"],
        }
    )

    # 2) 승인 계약 — 입력·지시문·정책 핀 결속(R1-F01)
    contract = synthetic_contract(case_id, approval_id=approval_id, manifest=manifest)
    if contract_overrides:
        contract.update(contract_overrides)
    trace["approval_binding"] = {f: contract.get(f) for f in input_pin.CONTRACT_PIN_FIELDS}

    # 3) 요청 직전 입력 재검증
    if tamper_files_before_request:
        files.update(tamper_files_before_request)
    request_pin_check = input_pin.verify_input_pin(manifest, files, instruction, expected_case_id=case_id)
    if not request_pin_check["ok"]:
        return fail("INPUT_PIN_AT_REQUEST", request_pin_check)

    cpin = input_pin.verify_contract_pin_binding(
        contract,
        manifest,
        expected_policy_sha256=isolation.BASELINE_MATRIX_SHA256,
        expected_case_id=case_id,
        expected_approval_id=approval_id,
    )
    if not cpin["ok"]:
        return fail("CONTRACT_PIN_BINDING", cpin)
    steps.append({"step": "CONTRACT_PIN_BINDING", "decision": cpin["decision"], "pin_sha256": manifest["pin_sha256"]})

    # 4) PICKLE: 사전검사(매니페스트 대조 포함) → 승인 소비 → 사건
    guard = (guard_factory or BudgetGuard)(contract, store=store, now=now)
    guard_ref["guard"] = guard
    pf = guard.run_preflight(SYNTHETIC_ACCOUNT_STATE, manifest=manifest)
    if not pf["ok"]:
        return fail("PREFLIGHT", pf)
    ap = guard.consume_approval(contract["approval_id"])
    if not ap["ok"]:
        return fail("APPROVAL", ap)
    sc = guard.start_case(case_id)
    if not sc["ok"]:
        return fail("CASE_START", sc)
    steps.append(
        {
            "step": "PICKLE_PREFLIGHT_APPROVAL_CASE_TASK",
            "decision": c.PASS,
            "approval_id": contract["approval_id"],
            "task": "initial_audit",
            "contract_sha256": guard.bound_contract_sha256,
            "contract_pin_sha256": contract["input_pin_sha256"],
            "policy_sha256": contract["policy_sha256"],
        }
    )

    # 5) PICKLE 요청 (PICKLE→AUDITOR) — 업무 유효성 → 호출 시작 판정 → 전달 → 사용량 기록
    request_payload = {
        "kind": "audit_request",
        "case_id": case_id,
        "request_id": "REQ-SYN-RT-01",
        "input_pin_sha256": manifest["pin_sha256"],
        "input_manifest_sha256": manifest["manifest_sha256"],
        "instruction_sha256": manifest["instruction_sha256"],
        "policy_sha256": contract["policy_sha256"],
    }
    msg1 = _mk_message(case_id, 1, "MSG-RT-0001", None, request_payload)
    r1 = _authorized_step(
        guard,
        gate,
        mailbox,
        case_id,
        task_type=task_overrides.get("request", "initial_audit"),
        invocation_id="INV-RT-1",
        message=msg1,
        channel="audit_request",
        usage=synthetic_usage(metered_requests=1, business_total_usage=10_000),
        contract=contract,
        trace=trace,
    )
    if not r1["ok"]:
        return fail(r1["stage"], r1["decision"])
    steps.append(
        {
            "step": "PICKLE_REQUEST_CREATED",
            "message_id": "MSG-RT-0001",
            "invocation_ok": True,
            "relay": False,
            "transmission_state": r1["publication"]["details"].get("transmission_state"),
        }
    )

    # 6) 독립 합성 감사자: 요청 수신·핀 대조·감사 결과 생성 (AUDITOR→COLLECTOR)
    msgs = mailbox.messages(case_id)
    chain_r = isolation.validate_message_chain(msgs, case_id)
    req = msgs[0]["payload"]
    bind = input_pin.check_pin_binding(
        manifest,
        expected_pin_sha256=req["input_pin_sha256"],
        expected_manifest_sha256=req["input_manifest_sha256"],
    )
    auditor_pin = input_pin.verify_input_pin(manifest, files, instruction, expected_case_id=case_id)
    if not (chain_r["ok"] and bind["ok"] and auditor_pin["ok"]):
        trace["failed_at"] = "AUDITOR_REQUEST_VALIDATION"
        trace["failure"] = {"chain": chain_r, "binding": bind, "pin": auditor_pin}
        return trace
    result_initial = {
        "case_id": case_id,
        "findings": [
            {
                "finding_id": "SYN-F-01",
                "severity": "MEDIUM",
                "input_alpha_sha256": manifest["files"][0]["sha256"],
                "note": "synthetic finding only",
            }
        ],
        "conclusion": "CONDITIONAL_SYNTHETIC",
        "unresolved": ["SECOND_LINE_REVIEW_PENDING", "REAL_ENVIRONMENT_VERIFICATION_PENDING"],
    }
    result_initial_sha = c.canonical_sha256(result_initial)
    result_payload = {
        "kind": "audit_result",
        "case_id": case_id,
        "result": result_initial,
        "source_request_message_id": "MSG-RT-0001",
        "input_pin_sha256": manifest["pin_sha256"],
        "policy_sha256": contract["policy_sha256"],
    }
    msg2 = _mk_message(case_id, 2, "MSG-RT-0002", "MSG-RT-0001", result_payload)
    pub2 = gate.transmit(SYNTHETIC_DESTINATION, msg2, _MailboxTransport(mailbox), channel="audit_result")
    trace["transmission_checks"].append(
        {
            "step": "AUDITOR_RESULT",
            "channel": "audit_result",
            "message_id": "MSG-RT-0002",
            "decision": pub2["decision"],
            "transmission_state": pub2["details"].get("transmission_state"),
            "delivery_confirmed": pub2["details"].get("delivery_confirmed"),
            "verified_sha256": pub2["details"].get("verified_sha256"),
        }
    )
    if not pub2["ok"]:
        return fail("AUDITOR_RESULT_SEND", pub2)
    steps.append({"step": "AUDITOR_RESULT_CREATED", "message_id": "MSG-RT-0002", "result_sha256": result_initial_sha})

    # 7) 제한 수집기: 체인 검증 → 최초 확정 기록·증거 영속 성공 후에만 전달 메시지 공개(R1-F01)
    msgs = mailbox.messages(case_id)
    chain_c = isolation.validate_message_chain(msgs, case_id)
    output_msg = msgs[1]
    delivery_payload = {
        "kind": "result_delivery",
        "case_id": case_id,
        "result": copy.deepcopy(result_initial),
        "source_output_message_id": output_msg["message_id"],
        "source_output_sha256": output_msg["payload_sha256"],
        "input_pin_sha256": manifest["pin_sha256"],
        "policy_sha256": contract["policy_sha256"],
    }
    msg3 = _mk_message(case_id, 3, "MSG-RT-0003", "MSG-RT-0002", delivery_payload, state="RECORDED")
    candidate_chain = list(msgs) + [msg3]
    if not chain_c["ok"]:
        return fail("COLLECTOR_CHAIN", chain_c)
    rec = isolation.record_finalized_result(
        store, case_id, msg3, "COLLECTOR", isolation.RECOMMENDED_MATRIX, chain=candidate_chain
    )
    if not rec["ok"]:
        # 확정 기록·증거 실패 시 전달 메시지는 메일박스에 공개되지 않는다(R1-F01/T04).
        return fail("COLLECTOR_FIRST_RECORD", rec)
    steps.append(
        {
            "step": "COLLECTOR_FIRST_RECORD",
            "message_id": "MSG-RT-0003",
            "record_sha256": rec["details"]["record_sha256"],
            "policy_sha256": rec["details"]["policy_sha256"],
            "durable": rec["details"].get("durable"),
            "delivery_published": False,
        }
    )
    pub3 = gate.transmit(SYNTHETIC_DESTINATION, msg3, _MailboxTransport(mailbox), channel="audit_result")
    trace["transmission_checks"].append(
        {
            "step": "COLLECTOR_DELIVERY",
            "channel": "audit_result",
            "message_id": "MSG-RT-0003",
            "decision": pub3["decision"],
            "transmission_state": pub3["details"].get("transmission_state"),
            "delivery_confirmed": pub3["details"].get("delivery_confirmed"),
            "verified_sha256": pub3["details"].get("verified_sha256"),
        }
    )
    if not pub3["ok"]:
        return fail(
            "COLLECTOR_DELIVERY_AFTER_RECORD",
            {"publication": pub3, "record_durable": True, "delivery_confirmed": False},
        )
    steps.append(
        {
            "step": "COLLECTOR_DELIVERY_PUBLISHED",
            "message_id": "MSG-RT-0003",
            "delivery_confirmed": True,
            "published_only_after_durable_record": True,
        }
    )

    # 8) PICKLE 결과 수신 → 반론 제출 (PICKLE→AUDITOR)
    rebuttal_payload = {
        "kind": "developer_response",
        "case_id": case_id,
        "rebuttal_id": "REB-SYN-RT-01",
        "delivery_message_id": "MSG-RT-0003",
        "result_sha256": c.canonical_sha256(result_initial),
        "input_pin_sha256": manifest["pin_sha256"],
        "response": {"argument": "synthetic counter-argument", "target_finding": "SYN-F-01"},
    }
    msg4 = _mk_message(case_id, 4, "MSG-RT-0004", "MSG-RT-0003", rebuttal_payload)
    r4 = _authorized_step(
        guard,
        gate,
        mailbox,
        case_id,
        task_type=task_overrides.get("rebuttal", "developer_response"),
        invocation_id="INV-RT-2",
        message=msg4,
        channel="status_update",
        usage=synthetic_usage(metered_requests=1, business_total_usage=10_000),
        contract=contract,
        trace=trace,
    )
    if not r4["ok"]:
        return fail(r4["stage"], r4["decision"])
    steps.append({"step": "PICKLE_REBUTTAL_SUBMITTED", "message_id": "MSG-RT-0004", "invocation_ok": True})

    # 9) 감사자 재검토 (AUDITOR→COLLECTOR), 원 결론 보존
    msgs = mailbox.messages(case_id)
    if not isolation.validate_message_chain(msgs, case_id)["ok"]:
        trace["failed_at"] = "AUDITOR_REREVIEW_CHAIN"
        return trace
    result_rereview = {
        "case_id": case_id,
        "findings": copy.deepcopy(result_initial["findings"]),
        "conclusion": "ORIGINAL_CONCLUSION_MAINTAINED",
        "prior_result_sha256": result_initial_sha,
        "rebuttal_assessment": "REBUTTAL_DOES_NOT_ALTER_SYNTHETIC_CONCLUSION",
        "unresolved": copy.deepcopy(result_initial["unresolved"]),
    }
    rereview_payload = {
        "kind": "auditor_rereview",
        "case_id": case_id,
        "result": result_rereview,
        "source_response_message_id": "MSG-RT-0004",
        "source_output_message_id": "MSG-RT-0002",
        "input_pin_sha256": manifest["pin_sha256"],
        "policy_sha256": contract["policy_sha256"],
    }
    msg5 = _mk_message(case_id, 5, "MSG-RT-0005", "MSG-RT-0004", rereview_payload)
    r5 = _authorized_step(
        guard,
        gate,
        mailbox,
        case_id,
        task_type=task_overrides.get("rereview", "auditor_review"),
        invocation_id="INV-RT-3",
        message=msg5,
        channel="audit_result",
        usage=synthetic_usage(metered_requests=1, business_total_usage=10_000),
        contract=contract,
        trace=trace,
    )
    if not r5["ok"]:
        return fail(r5["stage"], r5["decision"])
    steps.append({"step": "AUDITOR_REREVIEW_CREATED", "message_id": "MSG-RT-0005", "invocation_ok": True})

    # 10) 수집기 추가 기록: 최초 기록 재작성 거부 + 재검토 증거 영속 성공 후에만 재검토 전달 공개(R1-F01)
    msgs = mailbox.messages(case_id)
    rereview_msg = msgs[-1]
    rereview_delivery_payload = {
        "kind": "rereview_delivery",
        "case_id": case_id,
        "result": copy.deepcopy(result_rereview),
        "source_output_message_id": rereview_msg["message_id"],
        "source_output_sha256": rereview_msg["payload_sha256"],
        "preserved_final_message_id": "MSG-RT-0003",
        "input_pin_sha256": manifest["pin_sha256"],
        "policy_sha256": contract["policy_sha256"],
    }
    msg6 = _mk_message(case_id, 6, "MSG-RT-0006", rereview_msg["message_id"], rereview_delivery_payload, state="RECORDED")
    candidate_chain6 = list(msgs) + [msg6]
    overwrite_attempt = isolation.record_finalized_result(
        store, case_id, msg6, "COLLECTOR", isolation.RECOMMENDED_MATRIX, chain=candidate_chain6
    )
    if overwrite_attempt["ok"]:
        return fail("COLLECTOR_ADDITIONAL_RECORD", {"overwrite": overwrite_attempt, "unexpected_overwrite": True})
    final_verify = store.verify_final(case_id)
    if not final_verify["ok"]:
        return fail("COLLECTOR_FINAL_VERIFY", final_verify)
    additional = store.append_evidence(
        case_id,
        {
            "event": "REREVIEW_RECORD",
            "message_id": "MSG-RT-0006",
            "message_payload_sha256": msg6["payload_sha256"],
            "source_output_message_id": "MSG-RT-0005",
            "source_output_sha256": rereview_msg["payload_sha256"],
            "final_record_sha256": final_verify["details"]["record_sha256"],
            "conclusion": "ORIGINAL_CONCLUSION_MAINTAINED",
            "conclusion_preserved": True,
        },
    )
    if not additional["ok"]:
        # 재검토 증거 기록 실패 → 재검토 전달 메시지 공개 금지(R1-F01/T05).
        return fail("COLLECTOR_EVIDENCE", {"evidence": additional, "rereview_delivery_published": False})
    pub6 = gate.transmit(SYNTHETIC_DESTINATION, msg6, _MailboxTransport(mailbox), channel="audit_result")
    trace["transmission_checks"].append(
        {
            "step": "COLLECTOR_REREVIEW_DELIVERY",
            "channel": "audit_result",
            "message_id": "MSG-RT-0006",
            "decision": pub6["decision"],
            "transmission_state": pub6["details"].get("transmission_state"),
            "delivery_confirmed": pub6["details"].get("delivery_confirmed"),
            "verified_sha256": pub6["details"].get("verified_sha256"),
        }
    )
    if not pub6["ok"]:
        return fail(
            "COLLECTOR_REREVIEW_DELIVERY_AFTER_EVIDENCE",
            {"publication": pub6, "evidence_written": True, "delivery_confirmed": False},
        )
    steps.append(
        {
            "step": "COLLECTOR_REREVIEW_RECORD_APPENDED",
            "message_id": "MSG-RT-0006",
            "first_record_overwrite_denied": True,
            "overwrite_reason_codes": overwrite_attempt["reason_codes"],
            "evidence_seq": additional["details"]["seq"],
            "conclusion_preserved": True,
            "published_only_after_evidence": True,
        }
    )

    # 11) 사건 상태: 자동 분류 최고 정상 상태는 COMPLETED_REVIEW_REQUIRED + 실행 가드 결과 잠금(R1-F04)
    tracker = OutcomeTracker(case_id, store=store)
    outcome = tracker.apply({"started": True, "usage_unverified": False, "ledger_record_failed": False})
    if outcome.get("state_persisted") is False:
        return fail("OUTCOME_PERSISTENCE", outcome)
    auto_accept = transition_case_state("COMPLETED_REVIEW_REQUIRED", "PILOT_ACCEPTED")
    lock_res = guard.apply_case_outcome(outcome["status"])
    if not lock_res["ok"]:
        return fail("OUTCOME_LOCK_PERSISTENCE", lock_res)
    post_attempt = guard.begin_invocation("INV-POST-OUTCOME")
    steps.append(
        {
            "step": "OUTCOME_CLASSIFIED",
            "status": outcome["status"],
            "automatic_acceptance_attempt_denied": not auto_accept["ok"],
            "automatic_acceptance_reason_codes": auto_accept["reason_codes"],
            "outcome_locked": guard.outcome_locked,
            "additional_execution_allowed": False,
            "post_outcome_invocation_denied": not post_attempt["ok"],
            "post_outcome_reason_codes": post_attempt["reason_codes"],
        }
    )

    # 12) 프로세스 종료 후 사건 ID만으로 복구(새 객체)
    recovered = recover_case(root, case_id)
    trace["recovered"] = {
        "status": recovered["status"],
        "approval_consumed": recovered["approval_consumed"],
        "messages_count": recovered["messages_count"],
        "chain_valid": recovered["chain_valid"],
        "final_record_valid": recovered["final_record_valid"],
        "evidence_chain_valid": recovered["evidence_chain_valid"],
        "unresolved": recovered["unresolved"],
        "conclusion_preserved": recovered["conclusion_preserved"],
        "recovery_complete": recovered["recovery_complete"],
        "recovery_reasons": recovered["recovery_reasons"],
        "recovery_refused": recovered.get("recovery_refused"),
        "state_phase": recovered.get("state_phase"),
        "message_kinds": recovered.get("message_kinds"),
        "outcome_locked": recovered.get("outcome_locked"),
        "additional_execution_allowed": recovered.get("additional_execution_allowed"),
        "rejected_metering": recovered.get("rejected_metering"),
        "uncertain_transmissions": recovered.get("uncertain_transmissions"),
    }
    trace["guard_state"] = guard.state
    trace["guard_outcome_status"] = guard.case_outcome_status
    trace["outcome_locked"] = guard.outcome_locked
    trace["additional_execution_allowed"] = False
    trace["final_record_sha256"] = final_verify["details"]["record_sha256"]
    trace["evidence_seq_last"] = additional["details"]["seq"]
    trace["metering_reconciliations"] = copy.deepcopy(guard.reconciliation)
    trace["ledger_final"] = copy.deepcopy(guard.ledger)
    trace["uncertain_transmissions"] = copy.deepcopy(guard.uncertain_transmissions)
    return trace


COMPLETED_OUTCOME_STATUSES = ("COMPLETED_REVIEW_REQUIRED", "PILOT_ACCEPTED")
EXPECTED_COMPLETED_MESSAGE_KINDS = (
    "audit_request",
    "audit_result",
    "result_delivery",
    "developer_response",
    "auditor_rereview",
    "rereview_delivery",
)
EXPECTED_COMPLETED_TASKS = ("initial_audit", "developer_response", "auditor_review")
REQUIRED_LEDGER_KEYS = (
    "invocations",
    "metered_requests",
    "total_input_tokens",
    "cached_input_tokens",
    "uncached_input_tokens",
    "output_tokens",
    "elapsed_seconds",
    "output_bytes",
    "business_total_usage",
)
STAGE_MESSAGE_PREFIXES = {
    "initial_audit": ("audit_request", "audit_result"),
    "developer_response": ("audit_request", "audit_result", "result_delivery", "developer_response"),
    "auditor_review": ("audit_request", "audit_result", "result_delivery", "developer_response", "auditor_rereview"),
}


def _state_phase(guard_state, case_outcome_status, tracker_status, conditions, outcome_locked) -> str:
    """영속 상태에서 사건 단계를 도출한다(메시지·증거와 상호 대조하기 위한 독립 기준)."""
    cond_set = {str(x).upper() for x in (conditions or [])}
    if (
        guard_state == "INCIDENT_BLOCKED"
        or tracker_status == "INCIDENT_BLOCKED"
        or "INCIDENT_BLOCKED" in cond_set
    ):
        return "INCIDENT_BLOCKED"
    if guard_state in ("STOPPED", "INCOMPLETE") or tracker_status in ("STOPPED", "INCOMPLETE"):
        return "TERMINAL_INCOMPLETE"
    if case_outcome_status in COMPLETED_OUTCOME_STATUSES or tracker_status in COMPLETED_OUTCOME_STATUSES:
        return "COMPLETED"
    if outcome_locked:
        return "OUTCOME_LOCKED"
    if guard_state in ("ACTIVE", "APPROVAL_CONSUMED", "PREFLIGHT_PASSED", "INIT"):
        return "IN_PROGRESS"
    return "UNKNOWN"


def recover_case(root: str, case_id: str) -> dict:
    """사건 ID만으로 요청·결과·반론·재검토·미해결·승인 소비·확정 기록·거부 계량을 복원한다.

    R11-S03: 복구 완료 판정은 남아 있는 메시지만으로 계산하지 않고,
      영속된 사건 단계·실행 상태 ↔ 메시지 체인 ↔ 확정 기록·증거 원장을 상호 대조해
      다음을 모두 만족할 때만 `recovery_complete=True`로 한다.
      - 정상 완료 단계(`COMPLETED_REVIEW_REQUIRED`)이며 사고·중단·불확실성·결과 잠금 상태가 정상
      - 승인 소비 기록이 실제 존재하고 그 계약이 이 사건·승인 대상과 일치
      - 결과 잠금(`outcome_locked`)이 영속됨
      - 완료 단계의 필수 메시지 6종·필수 업무 단계 3종·필수 증거 2종이 모두 일치
      - 계량 장부의 필수 항목이 완전하고 호출 수와 일치
      - 단계별 메시지 접두와 사건 상태가 상호 일치
      하나라도 어긋나면 불완전(`recovery_complete=False`) 또는 복구 거부(`recovery_refused=True`)다.
    """
    store = DurableStore(root)
    mailbox = LocalMailbox(root)
    messages = mailbox.messages(case_id)
    chain = isolation.validate_message_chain(messages, case_id) if messages else c.decision(False, ["CHAIN_EMPTY"])
    final_verify = store.verify_final(case_id)
    state_ex = store.read_state_ex(case_id)
    state = state_ex.get("state") if state_ex["status"] == "OK" else {}
    if not isinstance(state, dict):
        state = {}
    evidence = store.read_evidence(case_id)

    by_kind = {}
    for m in messages:
        payload = m.get("payload") if isinstance(m, dict) else None
        if isinstance(payload, dict) and payload.get("kind"):
            by_kind[payload["kind"]] = m
    message_kinds = [(m.get("payload") or {}).get("kind") if isinstance(m, dict) else None for m in messages]

    # 영속 상태에서 사건 단계·필수 자료를 도출한다(메시지만으로 기대값을 계산하지 않는다).
    guard_state = state.get("state")
    status = state.get("status") or "UNKNOWN"
    conditions = state.get("conditions") or []
    uncertain_preserved = bool(state.get("uncertain_preserved", False))
    case_outcome_status = state.get("case_outcome_status")
    outcome_locked = bool(state.get("outcome_locked", False))
    tasks_started = list(state.get("tasks_started") or [])
    ledger = state.get("ledger") if isinstance(state.get("ledger"), dict) else {}
    count_tasks = len([t for t in tasks_started if t in STAGE_MESSAGE_PREFIXES])
    phase = _state_phase(guard_state, case_outcome_status, status, conditions, outcome_locked)

    # 메시지로부터 기대 증거 이벤트를 도출해 마지막 기록 누락까지 검사한다(R1-F03).
    mailbox_expected_events = []
    if "result_delivery" in by_kind:
        mailbox_expected_events.append("FIRST_RECORD")
    if "rereview_delivery" in by_kind:
        mailbox_expected_events.append("REREVIEW_RECORD")
    # R11-S03: 영속 업무 상태에서도 기대 증거를 도출해 교차 확인한다.
    state_expected_events = []
    if phase == "COMPLETED" or "initial_audit" in tasks_started or "result_delivery" in by_kind:
        state_expected_events.append("FIRST_RECORD")
    if phase == "COMPLETED" or "auditor_review" in tasks_started or "rereview_delivery" in by_kind:
        state_expected_events.append("REREVIEW_RECORD")
    expected_events = [ev for ev in ("FIRST_RECORD", "REREVIEW_RECORD") if ev in mailbox_expected_events or ev in state_expected_events]
    if expected_events:
        evidence_verify = store.verify_evidence(case_id, expected_events=expected_events, require_exists=True)
    else:
        evidence_verify = store.verify_evidence(case_id)

    final_envelope = final_verify["details"].get("envelope") if final_verify["ok"] else None
    final_record = final_envelope.get("record") if isinstance(final_envelope, dict) else None
    final_result = (final_record or {}).get("payload", {}).get("result") if isinstance(final_record, dict) else None

    rereview = by_kind.get("auditor_rereview")
    rereview_result = rereview.get("payload", {}).get("result") if isinstance(rereview, dict) else None
    delivery = by_kind.get("result_delivery")
    delivery_result = delivery.get("payload", {}).get("result") if isinstance(delivery, dict) else None

    rereview_evidence = [
        e for e in evidence if isinstance(e, dict) and isinstance(e.get("data"), dict) and e["data"].get("event") == "REREVIEW_RECORD"
    ]
    conclusion_preserved = bool(
        isinstance(final_result, dict)
        and isinstance(rereview_result, dict)
        and final_result.get("conclusion") == "CONDITIONAL_SYNTHETIC"
        and rereview_result.get("conclusion") == "ORIGINAL_CONCLUSION_MAINTAINED"
        and rereview_evidence
        and rereview_evidence[-1]["data"].get("conclusion_preserved") is True
    )

    unresolved = []
    if isinstance(rereview_result, dict) and isinstance(rereview_result.get("unresolved"), list):
        unresolved = list(rereview_result["unresolved"])
    elif isinstance(final_result, dict) and isinstance(final_result.get("unresolved"), list):
        unresolved = list(final_result.get("unresolved") or [])

    # 승인 소비 여부는 승인 ID로 영속 저장소에서 확인한다.
    approval_id = None
    if isinstance(state.get("consumed_approvals"), list) and state["consumed_approvals"]:
        approval_id = state["consumed_approvals"][0]
    approval_consumed = store.approval_consumed(approval_id) if approval_id else False
    approval_record = store.read_approval(approval_id) if approval_id else None

    recovery_reasons = []
    refused_reasons = []
    if not chain.get("ok"):
        recovery_reasons.extend(chain.get("reason_codes") or [])
    if not final_verify.get("ok"):
        recovery_reasons.extend(final_verify.get("reason_codes") or [])
    if not evidence_verify.get("ok"):
        recovery_reasons.extend(evidence_verify.get("reason_codes") or [])
    if state_ex["status"] != "OK":
        recovery_reasons.append(f"STATE_RECOVERY_{state_ex['status']}")
    if "result_delivery" in by_kind and not final_verify.get("ok"):
        recovery_reasons.append("FINALIZED_RESULT_MISSING")
    ev_names = [e.get("event") for e in evidence if isinstance(e, dict)]
    if "REREVIEW_RECORD" in expected_events and "REREVIEW_RECORD" not in ev_names:
        recovery_reasons.append("REREVIEW_EVIDENCE_MISSING")
    if "FIRST_RECORD" in expected_events and "FIRST_RECORD" not in ev_names:
        recovery_reasons.append("FIRST_RECORD_EVIDENCE_MISSING")
    if "rereview_delivery" in by_kind and "REREVIEW_RECORD" not in ev_names:
        recovery_reasons.append("REREVIEW_EVIDENCE_MISSING")
    if conclusion_preserved is False and "result_delivery" in by_kind:
        recovery_reasons.append("CONCLUSION_PRESERVATION_UNVERIFIED")

    # --- R11-S03: 단계·승인·결과 잠금·계량 장부 상호 대조 -------------------------
    # 1) 승인 소비 기록 필수(정상 종료 사건·전달 단계 도달 사건).
    if (phase == "COMPLETED" or "result_delivery" in by_kind) and not approval_consumed:
        recovery_reasons.append("APPROVAL_CONSUMPTION_RECORD_MISSING")
    if approval_id and approval_consumed and isinstance(approval_record, dict):
        expected_contract_sha = _contract_sha_for_approval(case_id, approval_id)
        if approval_record.get("contract_sha256") != expected_contract_sha:
            refused_reasons.append("APPROVAL_TARGET_CONTRACT_MISMATCH")
    elif approval_id and approval_consumed and approval_record is None:
        refused_reasons.append("APPROVAL_RECORD_CORRUPT")

    # 2) 결과 잠금 필수(정상 종료·검토 대기 사건).
    if case_outcome_status in COMPLETED_OUTCOME_STATUSES and not outcome_locked:
        recovery_reasons.append("OUTCOME_LOCK_MISSING_FOR_COMPLETED_CASE")
    if "result_delivery" in by_kind and phase == "COMPLETED" and not outcome_locked:
        recovery_reasons.append("OUTCOME_LOCK_MISSING")

    # 3) 단계별 사건 상태 ↔ 메시지 체인 교차 대조.
    for task_name, prefix in STAGE_MESSAGE_PREFIXES.items():
        if task_name in tasks_started and len(message_kinds) < len(prefix):
            recovery_reasons.append(f"STAGE_MESSAGE_MISSING:{task_name}")
        elif task_name in tasks_started and tuple(message_kinds[: len(prefix)]) != prefix:
            recovery_reasons.append(f"STAGE_MESSAGE_PHASE_MISMATCH:{task_name}")
    if phase == "COMPLETED":
        if len(messages) != len(EXPECTED_COMPLETED_MESSAGE_KINDS):
            recovery_reasons.append(f"COMPLETED_MESSAGE_COUNT_MISMATCH:{len(messages)}")
        missing_kinds = [k for k in EXPECTED_COMPLETED_MESSAGE_KINDS if k not in message_kinds]
        if missing_kinds:
            recovery_reasons.append("REQUIRED_MESSAGE_MISSING:" + ",".join(missing_kinds))
        if tuple(message_kinds) != EXPECTED_COMPLETED_MESSAGE_KINDS:
            recovery_reasons.append("COMPLETED_MESSAGE_SEQUENCE_MISMATCH")
        if tuple(tasks_started) != EXPECTED_COMPLETED_TASKS:
            recovery_reasons.append("TASK_PHASE_MISMATCH:" + (",".join(tasks_started) or "NONE"))
        if case_outcome_status != "COMPLETED_REVIEW_REQUIRED":
            recovery_reasons.append(f"CASE_OUTCOME_STATUS_MISMATCH:{case_outcome_status}")
        if uncertain_preserved or status in ("STOPPED", "INCOMPLETE", "INCIDENT_BLOCKED"):
            recovery_reasons.append("UNCERTAINTY_OR_TERMINAL_STATUS_IN_COMPLETED_CASE")
        if any(str(x).upper() in ("STOPPED", "INCOMPLETE", "INCIDENT_BLOCKED") for x in conditions):
            recovery_reasons.append("TERMINAL_CONDITION_PRESENT_IN_COMPLETED_CASE")
    else:
        # 정상 완료 단계가 아닌 상태를 완전 복구로 판정하지 않는다.
        recovery_reasons.append(f"CASE_NOT_IN_COMPLETED_PHASE:{phase}")

    # 4) 사고 사건 — 사고 보존 및 정상 완료 금지.
    if phase == "INCIDENT_BLOCKED":
        recovery_reasons.append("INCIDENT_PRESERVED_NORMAL_COMPLETION_FORBIDDEN")
        refused_reasons.append("INCIDENT_STATE_PRESERVED")
    if "EVIDENCE_CASE_MISMATCH" in " ".join(recovery_reasons) or any(
        str(r).startswith("EVIDENCE_CASE_MISMATCH") for r in recovery_reasons
    ):
        refused_reasons.append("CASE_STATE_EVIDENCE_MISMATCH")

    # 5) 계량 장부 필수 항목·호출 수 일치.
    missing_ledger = [k for k in REQUIRED_LEDGER_KEYS if k not in ledger]
    if missing_ledger:
        recovery_reasons.append("METERING_LEDGER_INCOMPLETE:" + ",".join(missing_ledger))
    else:
        invs = ledger.get("invocations")
        if not isinstance(invs, list):
            recovery_reasons.append("METERING_LEDGER_INCOMPLETE:invocations")
        elif len(invs) != count_tasks:
            recovery_reasons.append(f"METERING_INVOCATION_COUNT_MISMATCH:{len(invs)}!={count_tasks}")
        for key in ("metered_requests", "business_total_usage", "output_bytes", "total_input_tokens", "cached_input_tokens", "uncached_input_tokens", "output_tokens"):
            v = ledger.get(key)
            if not isinstance(v, int) or isinstance(v, bool) or v < 0:
                recovery_reasons.append(f"METERING_LEDGER_FIELD_INVALID:{key}")
        el = ledger.get("elapsed_seconds")
        if not isinstance(el, (int, float)) or isinstance(el, bool) or el < 0:
            recovery_reasons.append("METERING_LEDGER_FIELD_INVALID:elapsed_seconds")
        if isinstance(ledger.get("metered_requests"), int) and isinstance(invs, list) and ledger["metered_requests"] < len(invs):
            recovery_reasons.append("METERING_REQUESTS_BELOW_INVOCATIONS")

    uncertain_transmissions = state.get("uncertain_transmissions") or []
    if uncertain_transmissions:
        recovery_reasons.append(f"UNCERTAIN_TRANSMISSIONS_PRESENT:{len(uncertain_transmissions)}")

    recovery_reasons = list(dict.fromkeys(recovery_reasons))
    refused_reasons = list(dict.fromkeys(refused_reasons))
    recovery_complete = (not recovery_reasons) and (not refused_reasons)
    if refused_reasons:
        recovery_complete = False

    guard_states_in_terminal = guard_state in ("STOPPED", "INCOMPLETE", "INCIDENT_BLOCKED")
    additional_execution_allowed = False if (outcome_locked or guard_states_in_terminal) else None

    return {
        "case_id": case_id,
        "messages_count": len(messages),
        "message_kinds": message_kinds,
        "chain_valid": bool(chain.get("ok")),
        "audit_request": by_kind.get("audit_request", {}).get("payload") if "audit_request" in by_kind else None,
        "audit_result": by_kind.get("audit_result", {}).get("payload", {}).get("result") if "audit_result" in by_kind else None,
        "result_delivery": delivery_result,
        "rebuttal": by_kind.get("developer_response", {}).get("payload") if "developer_response" in by_kind else None,
        "rereview": rereview_result,
        "rereview_delivery": by_kind.get("rereview_delivery", {}).get("payload", {}).get("result") if "rereview_delivery" in by_kind else None,
        "final_record_valid": bool(final_verify.get("ok")),
        "final_record_sha256": final_verify.get("details", {}).get("record_sha256"),
        "evidence_chain_valid": bool(evidence_verify.get("ok")),
        "evidence_events": [e.get("event") for e in evidence if isinstance(e, dict)],
        "evidence_head_sha256": store.evidence_head_sha256(case_id),
        "expected_evidence_events": expected_events,
        "mailbox_expected_events": mailbox_expected_events,
        "state_expected_events": state_expected_events,
        "recovery_complete": recovery_complete,
        "recovery_reasons": recovery_reasons,
        "recovery_refused": bool(refused_reasons),
        "recovery_refused_reasons": refused_reasons,
        "state_phase": phase,
        "approval_id": approval_id,
        "approval_consumed": approval_consumed,
        "approval_record": approval_record,
        "unresolved": unresolved,
        "conclusion_preserved": conclusion_preserved,
        "status": status,
        "state_status": state_ex["status"],
        "guard_state": guard_state,
        "case_outcome_status": case_outcome_status,
        "outcome_locked": outcome_locked,
        "additional_execution_allowed": additional_execution_allowed,
        "conditions": conditions,
        "uncertain_preserved": uncertain_preserved,
        "task_counts": state.get("counts") or {},
        "ledger": ledger,
        "tasks_started": tasks_started,
        "rejected_metering": state.get("rejected_metering") or [],
        "uncertain_transmissions": uncertain_transmissions,
        "reconciliation": state.get("reconciliation") or [],
        "state_raw": state,
    }


def _contract_sha_for_approval(case_id: str, approval_id: str) -> str:
    """사건·승인 ID로 재구성한 합성 계약의 해시 — 승인 소비 기록의 대상 계약 대조용."""
    return c.canonical_sha256(synthetic_contract(case_id, approval_id=approval_id))
