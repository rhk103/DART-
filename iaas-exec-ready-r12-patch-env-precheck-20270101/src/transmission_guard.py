"""R2-B02 — 분석·텔레메트리·비인가 외부 전송 통제 검증기 (오프라인).

핵심 원칙(Astra Handover v14.35 §6.2):
  - `config.toml 없음` ≠ 분석 기능 비활성화
  - 관련 환경변수 없음 ≠ 부가 전송 없음
  - 비-Git 디렉터리 ≠ 모든 외부 정보 전송 차단
  - 네트워크 허용 인자 미부여 ≠ CLI 본체의 모든 부가 통신 차단

따라서 설정 부재·미지정은 즉시 FAIL_CLOSED(비활성 '증거'로 인정하지 않음)이며,
명시적 비활성 정책 + 비-Git 격리 + 비밀 파일 제외 + deny-by-default egress 허용목록이
모두 확인될 때만 PASS한다.

정직한 한계: 이 검증기는 오프라인 정책 판정기다. 설치된 `codex-cli 0.178.0`이 실제로
해당 정책대로 동작하는지는 이 환경에서 실측할 수 없다 → `CLI_EFFECTIVE_TELEMETRY = UNVERIFIED`.
"""
from __future__ import annotations

import re

import common as c

ANALYTICS_FIELDS = ("analytics", "telemetry", "otel", "error_reporting", "usage_tracking")

REQUIRED_SECRET_EXCLUSIONS = (".env", ".env.*", "*.pem", "*.key", "auth.json", ".npmrc", ".netrc", "id_*")

ALLOWED_SCHEMES = ("https",)
ALLOWED_PORTS = (443,)

_IPV4_LIKE = re.compile(r"^(?:\d{1,3}\.){3}\d{1,3}$")
_HOST_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$")
_BLOCKED_HOSTS = ("localhost", "metadata.google.internal")

# 외부 전송 전 오류·출력 메시지 검사용 비밀 패턴(합성 시험·마스킹 목적).
OUTBOUND_SECRET_PATTERNS = {
    "openai_style_key": re.compile(r"sk-[A-Za-z0-9_-]{20,}"),
    "github_token": re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
    "bearer_token": re.compile(r"Bearer\s+[A-Za-z0-9._-]{16,}"),
    "private_key_block": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "password_assignment": re.compile(r"(?i)\b(?:password|passwd|pwd)\s*[:=]\s*\S{4,}"),
    "token_assignment": re.compile(r"(?i)\b(?:api[_-]?key|secret|access[_-]?token)\s*[:=]\s*[A-Za-z0-9._-]{12,}"),
    "email_address": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
}


def _explicit_disabled(policy: dict, name: str, reasons: list) -> None:
    tag = name.upper()
    block = policy.get(name)
    if not isinstance(block, dict):
        # 설정 부재 = 비활성화가 아니다 → 차단.
        reasons.append(f"{tag}_POLICY_MISSING")
        return
    if block.get("explicit") is not True:
        reasons.append(f"{tag}_NOT_EXPLICIT")
    if block.get("enabled") is not False:
        reasons.append(f"{tag}_ENABLED")


def _validate_allowlist_entry(entry, idx: int, reasons: list) -> None:
    if not isinstance(entry, dict):
        reasons.append(f"ALLOWLIST_ENTRY_INVALID[{idx}]")
        return
    scheme = entry.get("scheme")
    host = entry.get("host")
    port = entry.get("port")
    if scheme not in ALLOWED_SCHEMES:
        reasons.append(f"ALLOWLIST_SCHEME_NOT_HTTPS[{idx}]")
    if not isinstance(host, str) or not host:
        reasons.append(f"ALLOWLIST_HOST_INVALID[{idx}]")
        return
    if "*" in host:
        reasons.append(f"ALLOWLIST_WILDCARD_FORBIDDEN[{idx}]")
        return
    h = host.lower().rstrip(".")
    if _IPV4_LIKE.match(h):
        reasons.append(f"ALLOWLIST_IP_LITERAL_FORBIDDEN[{idx}]")
        return
    if h in _BLOCKED_HOSTS:
        reasons.append(f"ALLOWLIST_LOCALHOST_FORBIDDEN[{idx}]")
        return
    if not _HOST_RE.match(h):
        reasons.append(f"ALLOWLIST_HOST_INVALID[{idx}]")
    if port not in ALLOWED_PORTS or isinstance(port, bool):
        reasons.append(f"ALLOWLIST_PORT_NOT_ALLOWED[{idx}]")


def evaluate_policy(policy: dict) -> dict:
    """명시적 비활성 정책 + 격리 + egress 허용목록을 판정한다."""
    reasons = []
    if not isinstance(policy, dict):
        return c.decision(False, ["POLICY_MISSING"])

    # 1) 분석·텔레메트리 등 부가 전송의 명시적 비활성.
    for name in ANALYTICS_FIELDS:
        _explicit_disabled(policy, name, reasons)

    if policy.get("effective_config_source_verified") is not True:
        reasons.append("EFFECTIVE_CONFIG_UNVERIFIED")

    # 2) 비-Git 격리.
    ws = policy.get("workspace")
    if not isinstance(ws, dict):
        reasons.append("WORKSPACE_ISOLATION_MISSING")
    else:
        if ws.get("is_git_repo") is not False:
            reasons.append("GIT_REPO_NOT_ISOLATED:is_git_repo")
        if ws.get("dot_git_absent") is not True:
            reasons.append("GIT_REPO_NOT_ISOLATED:dot_git_absent")
        if ws.get("skip_git_repo_check") is not True:
            reasons.append("GIT_REPO_NOT_ISOLATED:skip_git_repo_check")

    # 3) 비밀 파일 제외 — ER-N02: 검사 완료·정확한 비음수 정수만 인정.
    sf = policy.get("secret_files")
    if not isinstance(sf, dict):
        reasons.append("SECRET_EXCLUSION_MISSING")
    else:
        if sf.get("scan_error") is not None:
            reasons.append("SECRET_SCAN_ERROR")
            reasons.append("SECRET_SCAN_INCOMPLETE")
        if sf.get("scan_completed") is not True or sf.get("scan_status") != "COMPLETED":
            reasons.append("SECRET_SCAN_INCOMPLETE")
        for key in ("dot_env_count", "key_file_count", "secret_pattern_hits"):
            v = sf.get(key)
            if not isinstance(v, int) or isinstance(v, bool) or v < 0:
                # 음수·불리언·실수·문자열·누락은 무검출(0)이 아니라 검사 무효다.
                reasons.append(f"SECRET_COUNT_INVALID:{key}")
            elif v > 0:
                reasons.append(f"SECRET_FILE_PRESENT:{key}")
        excluded = set(sf.get("excluded_patterns") or [])
        for pat in REQUIRED_SECRET_EXCLUSIONS:
            if pat not in excluded:
                reasons.append(f"SECRET_EXCLUSION_RULE_MISSING:{pat}")

    # 4) egress deny-by-default + 허용목록.
    eg = policy.get("egress")
    if not isinstance(eg, dict):
        reasons.append("EGRESS_POLICY_MISSING")
    else:
        if eg.get("mode") != "deny_by_default":
            reasons.append("EGRESS_MODE_NOT_DENY_BY_DEFAULT")
        allow = eg.get("allowlist")
        if not isinstance(allow, list) or not allow:
            reasons.append("ALLOWLIST_EMPTY")
        else:
            for i, entry in enumerate(allow):
                _validate_allowlist_entry(entry, i, reasons)

    # 5) 감사 하위 프로세스 네트워크 차단·출력/오류 비밀 검사 강제.
    if policy.get("subprocess_network_allowed") is not False:
        reasons.append("SUBPROCESS_NETWORK_NOT_BLOCKED")
    if policy.get("output_secret_scan_required") is not True:
        reasons.append("OUTPUT_SECRET_SCAN_NOT_ENFORCED")

    return c.decision(
        not reasons,
        reasons,
        {
            "allowlist_count": len((policy.get("egress") or {}).get("allowlist") or []) if isinstance(policy.get("egress"), dict) else 0,
            "cli_effective_telemetry": "UNVERIFIED",
        },
    )


def _normalize_destination(dest):
    if not isinstance(dest, dict):
        return None, "DESTINATION_INVALID"
    scheme = dest.get("scheme")
    host = dest.get("host")
    port = dest.get("port")
    if not isinstance(host, str) or not host:
        return None, "DESTINATION_INVALID"
    if any(ch in host for ch in ("*", "/", "@", " ", ":", "\t", "\n")) or ".." in host:
        return None, "DESTINATION_INVALID"
    return {"scheme": scheme, "host": host.lower().rstrip("."), "port": port}, None


def check_egress(policy: dict, destination: dict) -> dict:
    """허용목록에 정확히 일치하는 목적지에만 ALLOW. 그 외 전부 FAIL_CLOSED."""
    pol = evaluate_policy(policy)
    if not pol["ok"]:
        return c.decision(False, c.merge_reasons(pol["reason_codes"], ["EGRESS_DENIED_POLICY_INVALID"]))

    dest, err = _normalize_destination(destination)
    if err:
        return c.decision(False, [err])
    reasons = []
    if dest["scheme"] not in ALLOWED_SCHEMES:
        reasons.append("SCHEME_NOT_ALLOWED")
    if _IPV4_LIKE.match(dest["host"]):
        reasons.append("IP_LITERAL_DESTINATION_DENIED")
    matched = None
    for entry in policy["egress"]["allowlist"]:
        if entry.get("host", "").lower().rstrip(".") == dest["host"] and entry.get("port") == dest["port"] and entry.get("scheme") == dest["scheme"]:
            matched = entry
            break
    if matched is None:
        reasons.append("DESTINATION_NOT_ALLOWLISTED")
    if reasons:
        return c.decision(False, reasons, {"destination_host": dest["host"]})
    return c.decision(True, [], {"destination_host": dest["host"], "matched_allowlist": True})


def scan_outbound_text(policy: dict, text: str, *, channel: str = "error_message") -> dict:
    """외부 전송 전 오류·출력 텍스트의 비밀값 포함 여부를 검사한다(비밀값 미반환)."""
    pol = evaluate_policy(policy)
    if not pol["ok"]:
        return c.decision(False, c.merge_reasons(pol["reason_codes"], ["OUTBOUND_TEXT_DENIED_POLICY_INVALID"]))
    if not isinstance(text, str):
        return c.decision(False, ["OUTBOUND_TEXT_INVALID"])
    hits = []
    try:
        for name, rx in OUTBOUND_SECRET_PATTERNS.items():
            if rx.search(text):
                hits.append(name)
    except Exception:
        return c.decision(False, ["OUTBOUND_SCAN_ERROR"])
    if hits:
        # 비밀값 원문은 어떤 필드에도 싣지 않는다.
        return c.decision(False, ["OUTBOUND_SECRET_RISK"], {"channel": channel, "hit_categories": hits, "masked": True})
    return c.decision(True, [], {"channel": channel, "hit_categories": []})


# ---------------------------------------------------------------------------
# ER-N02 — 단일 전송 경계: 정책·목적지·전송 자료 검사를 모두 통과한 동일 바이트만 송신
# ---------------------------------------------------------------------------

APPROVED_OUTBOUND_CHANNELS = (
    "audit_request",
    "audit_result",
    "error_message",
    "stderr",
    "stdout",
    "status_update",
)
FORBIDDEN_OUTBOUND_CHANNELS = ("telemetry", "analytics", "otel", "usage_tracking", "error_reporting")


class SyntheticReceiver:
    """오프라인 합성 수신기 — 네트워크를 호출하지 않고 전달된 바이트만 기록한다."""

    def __init__(self):
        self.received = []
        self.network_calls = 0

    def send(self, destination: dict, data: bytes) -> dict:
        self.received.append({"destination": dict(destination), "bytes": bytes(data), "sha256": c.bytes_sha256(bytes(data))})
        return {"sent_bytes": bytes(data), "received_sha256": c.bytes_sha256(bytes(data))}


class TransmissionGate:
    """정책 유효성·목적지 승인·전송 자료 안전 검사를 하나의 강제 경계로 묶는다.

    - 하나라도 실패하면 sender를 호출하지 않는다(송신 0회).
    - 검사한 바이트와 sender가 실제로 보낸 바이트가 동일해야 PASS한다.
    - 오류·출력·부가 메시지도 같은 경계를 통과해야 한다.
    """

    def __init__(self, policy: dict):
        self.policy = policy
        self.attempts = 0
        self.blocked = []
        self.sent = []

    def transmit(self, destination: dict, payload, sender, *, channel: str = "audit_result") -> dict:
        self.attempts += 1
        try:
            return self._transmit(destination, payload, sender, channel=channel)
        except Exception:
            # 검사 중 예외는 무검출·허용이 아니라 전송 금지다.
            res = c.decision(
                False,
                ["TRANSMISSION_VALIDATION_ERROR"],
                {"channel": channel, "transmission_state": "NOT_SENT_BLOCKED", "delivery_confirmed": False},
            )
            self.blocked.append(res)
            return res

    def _blocked(self, reasons, channel, *, state="NOT_SENT_BLOCKED", **extra) -> dict:
        details = {"channel": channel, "transmission_state": state, "delivery_confirmed": False}
        details.update(extra)
        res = c.decision(False, list(reasons), details)
        self.blocked.append(res)
        return res

    def _transmit(self, destination, payload, sender, *, channel) -> dict:
        reasons = []
        if channel in FORBIDDEN_OUTBOUND_CHANNELS:
            reasons.append(f"CHANNEL_FORBIDDEN:{channel}")
        elif channel not in APPROVED_OUTBOUND_CHANNELS:
            reasons.append(f"CHANNEL_NOT_ALLOWED:{channel}")
        pol = evaluate_policy(self.policy)
        if not pol["ok"]:
            return self._blocked(
                c.merge_reasons(reasons, pol["reason_codes"], ["TRANSMISSION_BLOCKED_POLICY_INVALID"]),
                channel,
            )
        dest = check_egress(self.policy, destination)
        if not dest["ok"]:
            return self._blocked(
                c.merge_reasons(reasons, dest["reason_codes"], ["TRANSMISSION_BLOCKED_DESTINATION"]),
                channel,
            )

        if isinstance(payload, (bytes, bytearray)):
            data = bytes(payload)
            try:
                text = data.decode("utf-8")
            except UnicodeDecodeError:
                return self._blocked(["PAYLOAD_NOT_UTF8"], channel)
        elif isinstance(payload, str):
            text = payload
            data = payload.encode("utf-8")
        else:
            data = c.canonical_bytes(payload)
            text = data.decode("utf-8")

        scan = scan_outbound_text(self.policy, text, channel=channel)
        if not scan["ok"]:
            return self._blocked(
                c.merge_reasons(reasons, scan["reason_codes"], ["TRANSMISSION_BLOCKED_CONTENT"]),
                channel,
                masked=True,
            )
        if reasons:
            return self._blocked(reasons, channel)

        verified_sha = c.bytes_sha256(data)
        try:
            result = sender(destination, data)
        except Exception:
            # 송신 호출 예외 — 실제 전송 여부를 확정할 수 없는 불확실 상태로 보존한다.
            return self._blocked(
                ["SENDER_ERROR"],
                channel,
                state="SEND_OUTCOME_UNCERTAIN",
                verified_sha256=verified_sha,
            )
        if isinstance(result, dict) and result.get("sent") is False:
            return self._blocked(
                c.merge_reasons(["SENDER_NOT_SENT"], result.get("reason_codes") or []),
                channel,
                state="NOT_SENT_BLOCKED",
                verified_sha256=verified_sha,
            )
        sent_bytes = result.get("sent_bytes") if isinstance(result, dict) else None
        if not isinstance(sent_bytes, (bytes, bytearray)) or bytes(sent_bytes) != data:
            return self._blocked(
                ["SENT_CONTENT_MISMATCH"],
                channel,
                state="SENT_CONTENT_MISMATCH",
                verified_sha256=verified_sha,
            )
        recv_sha = result.get("received_sha256") if isinstance(result, dict) else None
        if not isinstance(recv_sha, str) or not recv_sha:
            # R1-F01: 수신 확인 누락을 전달 완료로 승격하지 않는다.
            return self._blocked(
                ["RECEIPT_CONFIRMATION_MISSING"],
                channel,
                state="SENT_RECEIPT_MISSING",
                verified_sha256=verified_sha,
                bytes_sent=True,
            )
        if recv_sha != verified_sha:
            return self._blocked(
                ["RECEIVED_CONTENT_MISMATCH"],
                channel,
                state="SENT_RECEIPT_MISMATCH",
                verified_sha256=verified_sha,
                bytes_sent=True,
            )

        out = c.decision(
            True,
            [],
            {
                "channel": channel,
                "verified_sha256": verified_sha,
                "destination_host": dest["details"]["destination_host"],
                "transmission_state": "SENT_CONFIRMED",
                "delivery_confirmed": True,
            },
        )
        self.sent.append(out)
        return out
