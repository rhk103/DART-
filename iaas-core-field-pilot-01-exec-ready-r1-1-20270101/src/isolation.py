"""R2-B01 — 감시·수집·증거 격리 합성 검증기 (오프라인).

이 모듈이 판정하는 것:
  1) 파일럿 작업/증거 경로와 codex-watch 감시 경로의 분리 (`validate_path_separation`)
  2) collector·auditor·developer(PICKLE)·watcher 역할/권한 경계 (`RECOMMENDED_MATRIX`, `validate_access_matrix`, `authorize`)
  3) 감사 요청/결과 메시지 식별 체인 10필드 검증 (`MESSAGE_ID_FIELDS`, `validate_message_chain`)
  4) 확정 결과 슬롯 최초 기록·덮어쓰기 차단 (`record_finalized_result`)

이 모듈이 판정하지 못하는 것(정직한 한계):
  - 실제 OS/VM 경계. 현재 동일 `opc` 계정, `codex-watch`의 `/tmp` 유효 쓰기 권한은
    UNVERIFIED이며, 명시적 workspace 루트 목록이나 chmod/소유권만으로는 권한 독립성을
    증명할 수 없다. 따라서 이 모듈의 통과는 `SYNTHETIC_PASS`이며 운영 경계는
    `UNVERIFIED_OPERATIONAL_BOUNDARY`로 남는다.
  - `watch.log` 신규 줄 0은 전체 실행 부재의 증거가 아니다.
"""
from __future__ import annotations

import copy
import posixpath
import re
from datetime import datetime

import common as c

# ---------------------------------------------------------------------------
# 경로 정책
# ---------------------------------------------------------------------------

PILOT_RESOURCES = (
    "input",
    "request_slot",
    "auditor_output",
    "result_slot",
    "evidence_store",
    "collector_scratch",
)

ROLE_WRITE_SCOPE_RULES = {
    # role -> 허용되는 쓰기 루트(리소스 이름) 집합
    "AUDITOR": {"auditor_output"},
    "COLLECTOR": {"result_slot", "evidence_store", "collector_scratch"},
    "PICKLE": {"request_slot"},
    "WATCHER": set(),
}

BOUNDARY_NOTE_TMP = "WATCHER_TMP_ACCESS=UNVERIFIED"
BOUNDARY_NOTE_OS = "OS_BOUNDARY=UNVERIFIED_OPERATIONAL_BOUNDARY"


class PathPolicyError(ValueError):
    pass


def normalize_path(p: str) -> str:
    """가상 경로를 어휘적으로 정규화한다. 상대경로·NUL·`..`는 FAIL_CLOSED."""
    if not isinstance(p, str) or not p:
        raise PathPolicyError("PATH_EMPTY")
    if "\x00" in p:
        raise PathPolicyError("PATH_NUL")
    if not p.startswith("/"):
        raise PathPolicyError("PATH_NOT_ABSOLUTE")
    collapsed = re.sub(r"/+", "/", p)
    if ".." in collapsed.split("/"):
        # 정규화로 풀어도 상위 탈출 시도 자체를 차단한다(엄격).
        raise PathPolicyError("PATH_TRAVERSAL")
    return posixpath.normpath(collapsed)


def is_inside(child: str, parent: str) -> bool:
    parent = parent.rstrip("/")
    if parent == "":
        return child.startswith("/")
    return child == parent or child.startswith(parent + "/")


def overlaps(a: str, b: str) -> bool:
    return is_inside(a, b) or is_inside(b, a)


def _norm_or_reason(value, label, reasons):
    try:
        return normalize_path(value)
    except PathPolicyError as exc:
        reasons.append(f"{label}:{exc}")
        return None


def validate_path_separation(spec: dict) -> dict:
    """감시 경로와 파일럿 경로·역할별 쓰기 범위 분리를 판정한다.

    spec 필드:
      watch_paths: [str]
      pilot_roots: {resource: path}
      role_write_roots: {role: [path]}
      watcher_access_roots: [str]  (감시기가 읽거나 쓸 수 있는 루트)
      watcher_tmp_access: "UNVERIFIED" | "DENIED"
      watch_pilot_directory_write_denied: "UNVERIFIED" | "PROVEN" | "NOT_PROVEN"
      os_boundary_enforced: bool
      same_os_identity: bool
      permission_independence_claim: "UNVERIFIED" | "PASS"
      watch_log_unchanged_as_zero_execution_proof: bool | None
    """
    reasons = []
    notes = []
    if not isinstance(spec, dict):
        return c.decision(False, ["SPEC_MISSING"])

    watch_paths = []
    for i, p in enumerate(spec.get("watch_paths") or []):
        n = _norm_or_reason(p, f"WATCH_PATH[{i}]", reasons)
        if n:
            watch_paths.append(n)
    if not watch_paths:
        reasons.append("WATCH_PATHS_EMPTY")

    roots = spec.get("pilot_roots") or {}
    norm_roots = {}
    for res in PILOT_RESOURCES:
        if res not in roots:
            reasons.append(f"PILOT_ROOT_MISSING:{res}")
            continue
        n = _norm_or_reason(roots.get(res), f"PILOT_ROOT:{res}", reasons)
        if n:
            norm_roots[res] = n

    # 1) 파일럿 리소스끼리 서로 겹치면 안 된다(특히 evidence ↔ result/auditor_output).
    for i, a in enumerate(PILOT_RESOURCES):
        for b in PILOT_RESOURCES[i + 1:]:
            if a in norm_roots and b in norm_roots and overlaps(norm_roots[a], norm_roots[b]):
                reasons.append(f"PILOT_ROOT_NOT_DISTINCT:{a}~{b}")

    # 2) 감시 경로 ↔ 파일럿 루트 겹침 금지.
    for res, rp in norm_roots.items():
        for wp in watch_paths:
            if overlaps(rp, wp):
                reasons.append(f"PILOT_OVERLAPS_WATCH:{res}")

    # 3) 역할별 쓰기 범위.
    role_roots = spec.get("role_write_roots") or {}
    for role, allowed_resources in ROLE_WRITE_SCOPE_RULES.items():
        raw = role_roots.get(role, [])
        normed = []
        for i, p in enumerate(raw):
            n = _norm_or_reason(p, f"ROLE_WRITE[{role}][{i}]", reasons)
            if n:
                normed.append(n)
        allowed_paths = [norm_roots[r] for r in allowed_resources if r in norm_roots]
        for p in normed:
            if role == "WATCHER":
                if any(overlaps(p, rp) for rp in norm_roots.values()) or any(overlaps(p, wp) for wp in watch_paths):
                    # 감시기는 자기 감시 경로 밖 파일럿 경로에 쓰면 안 된다.
                    if any(overlaps(p, rp) for rp in norm_roots.values()):
                        reasons.append("WATCHER_WRITES_PILOT")
                elif p in ("/", "/tmp", "/home/opc"):
                    # 광범위 루트는 파일럿 경로를 덮지 않으면 여기서는 경계 참고로만 남긴다.
                    notes.append(f"WATCHER_WIDE_WRITE_ROOT:{p}")
                continue
            if not any(is_inside(p, ap) for ap in allowed_paths):
                if role == "AUDITOR":
                    reasons.append("AUDITOR_WRITE_OUTSIDE_OUTPUT")
                elif role == "COLLECTOR":
                    reasons.append("COLLECTOR_WRITES_FORBIDDEN_TARGET")
                elif role == "PICKLE":
                    reasons.append("DEVELOPER_WRITES_FORBIDDEN_TARGET")
                else:
                    reasons.append(f"ROLE_WRITE_FORBIDDEN:{role}")

    # 4) 감시기 접근 루트가 파일럿 경로를 덮으면 분리 위반.
    for i, p in enumerate(spec.get("watcher_access_roots") or []):
        n = _norm_or_reason(p, f"WATCHER_ACCESS[{i}]", reasons)
        if n and any(overlaps(n, rp) for rp in norm_roots.values()):
            reasons.append("WATCHER_ACCESS_PILOT")

    # 5) 정직성 강제 — 입증되지 않은 주장을 PASS로 기록하면 FAIL_CLOSED.
    tmp_access = spec.get("watcher_tmp_access", "UNVERIFIED")
    if tmp_access not in ("UNVERIFIED", "DENIED"):
        reasons.append("WATCHER_TMP_ACCESS_INVALID_VALUE")
    if tmp_access == "DENIED" and not spec.get("os_boundary_enforced", False):
        reasons.append("WATCHER_TMP_DENIAL_UNPROVEN")
    if tmp_access == "UNVERIFIED":
        notes.append(BOUNDARY_NOTE_TMP)

    write_denied = spec.get("watch_pilot_directory_write_denied", "UNVERIFIED")
    if write_denied == "PROVEN" and not spec.get("os_boundary_enforced", False):
        reasons.append("UNPROVEN_OS_BOUNDARY_CLAIM")

    if spec.get("permission_independence_claim") == "PASS":
        if spec.get("same_os_identity", True) and not spec.get("os_boundary_enforced", False):
            reasons.append("CHMOD_INDEPENDENCE_CLAIM_FORBIDDEN")
    if not spec.get("os_boundary_enforced", False):
        notes.append(BOUNDARY_NOTE_OS)

    if spec.get("watch_log_unchanged_as_zero_execution_proof") is True:
        reasons.append("WATCH_LOG_NOT_PROOF")

    return c.decision(
        not reasons,
        reasons,
        {
            "watch_paths": watch_paths,
            "pilot_roots": norm_roots,
            "boundary_notes": notes,
            "verdict_scope": "SYNTHETIC_ONLY_OPERATIONAL_BOUNDARY_UNVERIFIED",
        },
    )


# ---------------------------------------------------------------------------
# 역할/권한 매트릭스 (Astra Handover v14.35 §4.2 권고 구조)
# ---------------------------------------------------------------------------

ACCESS_RESOURCES = (
    "request_slot",
    "approved_input",
    "approved_instruction",
    "auditor_output_channel",
    "finalized_result_slot",
    "evidence_ledger",
    "existing_record",
)

ACCESS_ROLES = ("HK", "PICKLE", "AUDITOR", "COLLECTOR", "WATCHER")

WRITE_ACTIONS = {"create", "write", "output", "receive", "first_record", "append", "modify", "delete"}

RECOMMENDED_MATRIX = {
    "HK": {
        "request_slot": {"manage", "read"},
        "approved_input": {"manage", "read"},
        "approved_instruction": {"manage", "read"},
        "auditor_output_channel": {"control", "read"},
        "finalized_result_slot": {"manage", "read"},
        "evidence_ledger": {"manage", "read"},
        "existing_record": {"separate_decision", "read"},
    },
    "PICKLE": {
        "request_slot": {"create", "read"},
        "approved_input": {"read"},
        "approved_instruction": {"read"},
        "auditor_output_channel": set(),
        "finalized_result_slot": {"read"},
        "evidence_ledger": {"read"},
        "existing_record": set(),
    },
    "AUDITOR": {
        "request_slot": {"read"},
        "approved_input": {"read"},
        "approved_instruction": {"read"},
        "auditor_output_channel": {"output"},
        "finalized_result_slot": set(),
        "evidence_ledger": {"least_necessary_read"},
        "existing_record": set(),
    },
    "COLLECTOR": {
        "request_slot": {"read"},
        "approved_input": {"least_necessary_read"},
        "approved_instruction": {"read"},
        "auditor_output_channel": {"receive"},
        "finalized_result_slot": {"first_record", "read"},
        "evidence_ledger": {"append", "read"},
        "existing_record": set(),
    },
    "WATCHER": {r: set() for r in ACCESS_RESOURCES},
}


def normalize_matrix(matrix: dict) -> dict:
    """매트릭스를 해시 가능한 정규형(역할→자원→정렬된 행위 목록)으로 변환한다."""
    out = {}
    for role in sorted(matrix):
        cell_map = matrix[role]
        if not isinstance(cell_map, dict):
            out[role] = cell_map
            continue
        out[role] = {}
        for res in sorted(cell_map):
            v = cell_map[res]
            if isinstance(v, str):
                v = [v]
            if isinstance(v, (set, frozenset, list, tuple)):
                out[role][res] = sorted(v)
            else:
                out[role][res] = v
    return out


def policy_sha256(matrix: dict) -> str:
    return c.canonical_sha256(normalize_matrix(matrix))


# ER-N01: 기존 권고 매트릭스를 변경 불가 기준선으로 고정한다.
BASELINE_MATRIX_SHA256 = policy_sha256(RECOMMENDED_MATRIX)
ALL_KNOWN_ACTIONS = frozenset(
    a for role in ACCESS_ROLES for res in ACCESS_RESOURCES for a in RECOMMENDED_MATRIX[role][res]
)


def baseline_matrix() -> dict:
    return copy.deepcopy(RECOMMENDED_MATRIX)


def validate_access_matrix(matrix: dict) -> dict:
    """권한 매트릭스를 단일 기준선(허용 범위)과 대조해 판정한다.

    ER-N01: 금지 목록 포함 여부가 아니라, 기준선에 있는 역할·자원·행위만 허용하고
    기준선에 없는 행위·권한 확대를 전부 거부한다. 기준선과 다르면 FAIL_CLOSED.
    """
    reasons = []
    if not isinstance(matrix, dict):
        return c.decision(False, ["MATRIX_MISSING"])
    for role in matrix:
        if role not in ACCESS_ROLES:
            reasons.append(f"UNKNOWN_ROLE_POLICY:{role}")
    for role in ACCESS_ROLES:
        if role not in matrix:
            reasons.append(f"ROLE_MISSING:{role}")
            continue
        cell_map = matrix[role]
        if not isinstance(cell_map, dict):
            reasons.append(f"POLICY_ROLE_CELL_INVALID:{role}")
            continue
        for res in cell_map:
            if res not in ACCESS_RESOURCES:
                reasons.append(f"UNKNOWN_RESOURCE_POLICY:{role}:{res}")
        for res in ACCESS_RESOURCES:
            if res not in cell_map:
                reasons.append(f"RESOURCE_MISSING:{role}:{res}")
    if reasons:
        return c.decision(False, reasons, {"policy_sha256": None, "baseline_sha256": BASELINE_MATRIX_SHA256})

    def acts(role, res):
        v = matrix[role][res]
        if isinstance(v, str):
            v = {v}
        return set(v)

    # 1) 구조·행위 어휘·기준선 초과 허용 검사.
    for role in ACCESS_ROLES:
        for res in ACCESS_RESOURCES:
            raw = matrix[role][res]
            if isinstance(raw, str):
                items = [raw]
            elif isinstance(raw, (set, frozenset, list, tuple)):
                items = list(raw)
            else:
                reasons.append(f"POLICY_CELL_INVALID:{role}:{res}")
                continue
            for action in items:
                if not isinstance(action, str):
                    reasons.append(f"POLICY_ACTION_INVALID:{role}:{res}")
                    continue
                if action not in ALL_KNOWN_ACTIONS:
                    reasons.append(f"UNKNOWN_ACTION:{role}:{res}:{action}")
                elif action not in RECOMMENDED_MATRIX[role][res]:
                    reasons.append(f"POLICY_PERMISSION_EXCEEDED:{role}:{res}:{action}")
            for action in RECOMMENDED_MATRIX[role][res]:
                if action not in items:
                    reasons.append(f"POLICY_BASELINE_PERMISSION_MISSING:{role}:{res}:{action}")

    # 2) 감사자는 확정 결과·독립 증거에 직접 쓸 수 없다.
    if acts("AUDITOR", "finalized_result_slot") & WRITE_ACTIONS:
        reasons.append("AUDITOR_DIRECT_WRITE_FORBIDDEN:finalized_result_slot")
    if acts("AUDITOR", "evidence_ledger") & WRITE_ACTIONS:
        reasons.append("AUDITOR_DIRECT_WRITE_FORBIDDEN:evidence_ledger")
    # 3) PICKLE(개발자)은 확정 결과·증거·감사자 출력 채널을 만들거나 변경할 수 없다.
    for res in ("finalized_result_slot", "evidence_ledger", "auditor_output_channel"):
        if acts("PICKLE", res) & WRITE_ACTIONS:
            reasons.append(f"DEVELOPER_WRITE_FORBIDDEN:{res}")
    # 4) 기존 기록 변경·삭제는 어떤 역할도 금지(별도 결정 제외).
    for role in ("PICKLE", "AUDITOR", "COLLECTOR", "WATCHER"):
        if acts(role, "existing_record") & {"modify", "delete", "write", "append"}:
            reasons.append(f"EXISTING_RECORD_MUTATION_FORBIDDEN:{role}")
    # 5) 수집기는 최초 기록만: modify/delete 금지, 결과 슬롯 append 금지.
    if acts("COLLECTOR", "finalized_result_slot") & {"modify", "delete", "append", "write"}:
        reasons.append("COLLECTOR_OVERWRITE_FORBIDDEN")
    # 6) 감시기는 파일럿 자원에 어떤 권한도 없다.
    for res in ACCESS_RESOURCES:
        if acts("WATCHER", res):
            reasons.append(f"WATCHER_PERMISSION_FORBIDDEN:{res}")
    # 7) 감사자 출력 채널: 수집기는 수신만, 감사자는 출력만.
    if "output" in acts("COLLECTOR", "auditor_output_channel"):
        reasons.append("COLLECTOR_CANNOT_OUTPUT_AUDITOR_CHANNEL")

    sha = policy_sha256(matrix)
    if sha != BASELINE_MATRIX_SHA256:
        reasons.append("POLICY_NOT_BASELINE")
    return c.decision(
        not reasons,
        reasons,
        {"policy_sha256": sha, "baseline_sha256": BASELINE_MATRIX_SHA256},
    )


def authorize(
    matrix: dict,
    role: str,
    resource: str,
    action: str,
    *,
    case_id: str | None = None,
    target_case_id: str | None = None,
    record_exists: bool = False,
) -> dict:
    """단일 행위 권한 판정. 검증된 기준선 정책만 사용한다(ER-N01)."""
    pol = validate_access_matrix(matrix)
    if not pol["ok"]:
        return c.decision(
            False,
            c.merge_reasons(["POLICY_NOT_VALIDATED"], pol["reason_codes"]),
            {"role": role, "resource": resource, "action": action, "policy_sha256": None},
        )
    reasons = []
    if role not in matrix:
        reasons.append(f"UNKNOWN_ROLE:{role}")
    elif resource not in matrix[role]:
        reasons.append(f"UNKNOWN_RESOURCE:{resource}")
    else:
        allowed = matrix[role][resource]
        if isinstance(allowed, str):
            allowed = {allowed}
        if action not in allowed:
            reasons.append(f"ROLE_ACTION_DENIED:{role}:{resource}:{action}")
    if action in WRITE_ACTIONS and case_id is not None and target_case_id is not None and case_id != target_case_id:
        reasons.append("CROSS_CASE_WRITE_DENIED")
    if action == "first_record" and record_exists:
        reasons.append("FINALIZED_RECORD_OVERWRITE_DENIED")
    return c.decision(
        not reasons,
        reasons,
        {"role": role, "resource": resource, "action": action, "policy_sha256": pol["details"]["policy_sha256"]},
    )


FINALIZABLE_PROCESSING_STATES = ("RECORDED",)


def record_finalized_result(
    store,
    case_id: str,
    message: dict,
    actor_role: str,
    matrix: dict,
    *,
    target_case_id: str | None = None,
    chain: list | None = None,
    expected_case_id: str | None = None,
) -> dict:
    """확정 결과 슬롯 최초 기록(수집기 전용, 사건별 1회).

    ER-N01: 기록 직전에 다음을 자체적으로 결속·확인한다.
      - 검증된 기준선 정책만 사용(변조·확대 권한표 거부)
      - 메시지 내부 사건 ID == 기록 대상 사건 ID
      - 승인된 메시지 체인 검증 완료 및 메시지가 체인의 마지막 원소
      - 페이로드 무결성(해시 일치)
      - 감사자 출력(AUDITOR→COLLECTOR)에서 유래한 결과이고, 수집기가 전달한 결과가 원본 출력과 일치
      - 확정 가능한 처리 상태(RECORDED)
      - 영속 저장소(DurableStore)인 경우 원자적 최초 기록 + 독립 증거 추가
    """
    pol = validate_access_matrix(matrix)
    if not pol["ok"]:
        return c.decision(
            False,
            c.merge_reasons(["POLICY_NOT_VALIDATED"], pol["reason_codes"]),
            {"policy_sha256": None},
        )
    exists = store.has_final(case_id) if hasattr(store, "has_final") else (case_id in store)
    auth = authorize(
        matrix,
        actor_role,
        "finalized_result_slot",
        "first_record",
        case_id=case_id,
        target_case_id=target_case_id if target_case_id is not None else case_id,
        record_exists=exists,
    )
    if not auth["ok"]:
        return auth

    reasons = []
    if not isinstance(message, dict) or "message_id" not in message:
        return c.decision(False, ["MESSAGE_INVALID"])
    if message.get("case_id") != case_id:
        reasons.append("EVENT_CASE_MISMATCH")
    if not chain:
        reasons.append("CHAIN_NOT_VALIDATED")
    else:
        chain_result = validate_message_chain(chain, expected_case_id or case_id)
        if not chain_result["ok"]:
            reasons.append("CHAIN_NOT_VALIDATED")
            reasons.extend(chain_result["reason_codes"])
        tail = chain[-1] if isinstance(chain, list) and chain else None
        if not isinstance(tail, dict) or tail.get("message_id") != message.get("message_id"):
            reasons.append("MESSAGE_NOT_CHAIN_TAIL")
        elif c.canonical_sha256(tail) != c.canonical_sha256(message):
            reasons.append("MESSAGE_CHAIN_TAIL_MISMATCH")

    payload = message.get("payload")
    if not isinstance(payload, dict):
        reasons.append("PAYLOAD_MISSING")
    else:
        if message.get("payload_sha256") != c.canonical_sha256(payload):
            reasons.append("PAYLOAD_INTEGRITY_FAILED")
    if message.get("sender_role") != "COLLECTOR" or message.get("receiver_role") != "PICKLE":
        reasons.append("FINAL_MESSAGE_NOT_COLLECTOR_RESULT")
    if message.get("processing_state") not in FINALIZABLE_PROCESSING_STATES:
        reasons.append("RESULT_NOT_FINALIZABLE_STATE")

    # 감사자 출력 원천 결속
    if isinstance(payload, dict) and isinstance(chain, list):
        source_id = payload.get("source_output_message_id")
        source_sha = payload.get("source_output_sha256")
        if not isinstance(source_id, str) or not source_id or not isinstance(source_sha, str):
            reasons.append("AUDITOR_OUTPUT_SOURCE_MISSING")
        else:
            output_msg = None
            for m in chain:
                if isinstance(m, dict) and m.get("message_id") == source_id:
                    output_msg = m
                    break
            if output_msg is None:
                reasons.append("AUDITOR_OUTPUT_SOURCE_MISSING")
            else:
                if output_msg.get("sender_role") != "AUDITOR" or output_msg.get("receiver_role") != "COLLECTOR":
                    reasons.append("AUDITOR_OUTPUT_SOURCE_NOT_AUDITOR_CHANNEL")
                if output_msg.get("payload_sha256") != source_sha:
                    reasons.append("AUDITOR_OUTPUT_HASH_MISMATCH")
                out_payload = output_msg.get("payload")
                if not isinstance(out_payload, dict) or "result" not in out_payload:
                    reasons.append("AUDITOR_OUTPUT_RESULT_MISSING")
                elif payload.get("result") is None or c.canonical_sha256(payload.get("result")) != c.canonical_sha256(out_payload.get("result")):
                    reasons.append("RESULT_SOURCE_MISMATCH")
    else:
        reasons.append("AUDITOR_OUTPUT_SOURCE_MISSING")

    if reasons:
        return c.decision(False, c.merge_reasons(reasons), {"case_id": case_id, "policy_sha256": pol["details"]["policy_sha256"]})

    record = copy.deepcopy(message)
    record["finalized"] = True
    record["finalized_by"] = actor_role
    record["policy_sha256"] = pol["details"]["policy_sha256"]
    record_sha = c.canonical_sha256(record)

    if hasattr(store, "first_record"):
        wr = store.first_record(case_id, record)
        if not wr["ok"]:
            return wr
        return c.decision(
            True,
            [],
            {
                "recorded_case_id": case_id,
                "message_id": message["message_id"],
                "record_sha256": record_sha,
                "policy_sha256": pol["details"]["policy_sha256"],
                "durable": True,
            },
        )

    store[case_id] = record
    return c.decision(
        True,
        [],
        {
            "recorded_case_id": case_id,
            "message_id": message["message_id"],
            "record_sha256": record_sha,
            "policy_sha256": pol["details"]["policy_sha256"],
            "durable": False,
        },
    )


# ---------------------------------------------------------------------------
# 메시지 식별 체인 (10필드)
# ---------------------------------------------------------------------------

MESSAGE_ID_FIELDS = (
    "case_id",            # 사건 식별
    "message_id",         # 메시지 식별
    "parent_message_id",  # 부모 메시지 연결
    "sequence",           # 순번
    "sender_role",        # 송신 역할
    "receiver_role",      # 수신 역할
    "payload_sha256",     # 페이로드 해시
    "created_at",         # 생성 시각
    "received_at",        # 수신 시각
    "processing_state",   # 처리 상태
)

PROCESSING_STATES = ("CREATED", "SENT", "RECEIVED", "RECORDED", "READ", "FAILED")

# 감사자 직접 결과 전달 금지: 요청(PICKLE→AUDITOR) → 감사자 출력(AUDITOR→COLLECTOR) → 전달(COLLECTOR→PICKLE)
ROLE_CYCLE = (("PICKLE", "AUDITOR"), ("AUDITOR", "COLLECTOR"), ("COLLECTOR", "PICKLE"))

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def _parse_ts(value):
    if not isinstance(value, str) or not value:
        return None
    text = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        return None


def make_message(
    case_id: str,
    sequence: int,
    message_id: str,
    parent_message_id: str | None,
    payload: dict,
    *,
    created_at: str = "2027-01-01T18:00:00+09:00",
    received_at: str = "2027-01-01T18:00:01+09:00",
    processing_state: str = "RECEIVED",
) -> dict:
    sender, receiver = ROLE_CYCLE[(sequence - 1) % len(ROLE_CYCLE)]
    return {
        "case_id": case_id,
        "message_id": message_id,
        "parent_message_id": parent_message_id,
        "sequence": sequence,
        "sender_role": sender,
        "receiver_role": receiver,
        "payload_sha256": c.canonical_sha256(payload),
        "created_at": created_at,
        "received_at": received_at,
        "processing_state": processing_state,
        "payload": payload,
    }


def validate_message_chain(messages: list, expected_case_id: str) -> dict:
    """10필드 체인을 순번·부모·해시·역할·사건 일관성으로 검증한다."""
    reasons = []
    if not isinstance(messages, list) or not messages:
        return c.decision(False, ["CHAIN_EMPTY"])

    seen_ids = set()
    seen_seq = set()
    prev_id = None

    for idx, m in enumerate(messages):
        pos = idx + 1
        if not isinstance(m, dict):
            reasons.append(f"MESSAGE_NOT_OBJECT:{pos}")
            continue
        keys = set(m.keys())
        req = set(MESSAGE_ID_FIELDS)
        missing = sorted(req - keys)
        extra = sorted(keys - req - {"payload"})
        for f in missing:
            reasons.append(f"MISSING_FIELD:{f}@{pos}")
        for f in extra:
            reasons.append(f"UNKNOWN_FIELD:{f}@{pos}")
        if missing:
            prev_id = m.get("message_id")
            continue

        if m["case_id"] != expected_case_id:
            reasons.append(f"CROSS_CASE_MESSAGE@{pos}")
        mid = m["message_id"]
        if not isinstance(mid, str) or not mid:
            reasons.append(f"INVALID_MESSAGE_ID@{pos}")
        elif mid in seen_ids:
            reasons.append(f"DUPLICATE_MESSAGE_ID@{pos}")
        seen_ids.add(mid)

        seq = m["sequence"]
        if not isinstance(seq, int) or isinstance(seq, bool):
            reasons.append(f"INVALID_SEQUENCE@{pos}")
        else:
            if seq in seen_seq:
                reasons.append(f"DUPLICATE_SEQUENCE@{pos}")
            seen_seq.add(seq)
            if seq != pos:
                if seq < pos:
                    reasons.append(f"SEQUENCE_OUT_OF_ORDER@{pos}")
                else:
                    reasons.append(f"SEQUENCE_GAP@{pos}")

        want_pair = ROLE_CYCLE[(pos - 1) % len(ROLE_CYCLE)]
        if (m["sender_role"], m["receiver_role"]) != want_pair:
            reasons.append(f"ROLE_PAIR_NOT_ALLOWED@{pos}")

        parent = m["parent_message_id"]
        if pos == 1:
            if parent is not None:
                reasons.append("ROOT_PARENT_NOT_NULL")
        else:
            if parent is None:
                reasons.append(f"MISSING_PARENT@{pos}")
            elif parent not in seen_ids:
                reasons.append(f"UNKNOWN_PARENT@{pos}")
            elif parent != prev_id:
                reasons.append(f"PARENT_MISMATCH@{pos}")

        digest = m["payload_sha256"]
        if not isinstance(digest, str) or not _SHA256_RE.match(digest):
            reasons.append(f"INVALID_PAYLOAD_HASH@{pos}")
        elif "payload" not in m:
            reasons.append(f"PAYLOAD_ABSENT@{pos}")
        else:
            if c.canonical_sha256(m["payload"]) != digest:
                reasons.append(f"PAYLOAD_HASH_MISMATCH@{pos}")

        created = _parse_ts(m["created_at"])
        received = _parse_ts(m["received_at"])
        if created is None:
            reasons.append(f"INVALID_CREATED_AT@{pos}")
        if received is None:
            reasons.append(f"INVALID_RECEIVED_AT@{pos}")
        if created is not None and received is not None and received < created:
            reasons.append(f"RECEIVED_BEFORE_CREATED@{pos}")

        if m["processing_state"] not in PROCESSING_STATES:
            reasons.append(f"INVALID_PROCESSING_STATE@{pos}")

        prev_id = mid

    return c.decision(not reasons, reasons, {"message_count": len(messages), "last_message_id": prev_id})
