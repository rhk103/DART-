#!/usr/bin/env bash
# ============================================================================
# IAAS-FIELD-ENV-BOUNDARY-01 — DRAFT SCRIPT (NEVER EXECUTED ON PRODUCTION VM)
# verify-boundary-negatives.sh — negative boundary checks + DART blast check
#
# Run as opc (Option A) or iaas-audit (Option B) AFTER an approved apply.
# Read-only with respect to the host: every sandbox probe is ephemeral
# bubblewrap namespaces; the only host writes are a tiny probe fixture and the
# JSON report under the run root. It never prints credential contents.
#
# A PASS on a negative check means the forbidden action was DENIED.
# Exit 0 only if no check FAILed (SKIP is recorded explicitly).
# ============================================================================
set -euo pipefail
umask 077

MODE=""
RUN_ROOT=""
RUNNER=""
REPORT=""
BLOCKED_PROBE_IP=""
BLOCKED_PROBE_PORT="443"
APPROVED_HOST=""
APPROVED_PORT="443"

die() { printf 'ERROR[%s]: %s\n' "${1:-E}" "${2:-failed}" >&2; exit "${3:-1}"; }
usage() {
  cat <<'EOF'
Usage:
  verify-boundary-negatives.sh --mode option-a|option-b [--run-root DIR]
                               [--runner PATH] [--report FILE]
                               [--blocked-probe-ip HOST] [--approved-host HOST]

  --blocked-probe-ip : an address the audit client must NOT reach (required
                       for the client egress negative check; otherwise SKIP)
  --approved-host    : an approved audit-service hostname to confirm reachable
                       from the client zone (optional; SKIP if omitted)
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --mode)              MODE="${2:-}"; shift 2 ;;
    --run-root)          RUN_ROOT="${2:-}"; shift 2 ;;
    --runner)            RUNNER="${2:-}"; shift 2 ;;
    --report)            REPORT="${2:-}"; shift 2 ;;
    --blocked-probe-ip)  BLOCKED_PROBE_IP="${2:-}"; shift 2 ;;
    --blocked-probe-port) BLOCKED_PROBE_PORT="${2:-}"; shift 2 ;;
    --approved-host)     APPROVED_HOST="${2:-}"; shift 2 ;;
    --approved-port)     APPROVED_PORT="${2:-}"; shift 2 ;;
    -h|--help)           usage; exit 0 ;;
    *)                   die E_ARG "unknown argument: $1" 2 ;;
  esac
done

[[ "$MODE" == "option-a" || "$MODE" == "option-b" ]] || die E_ARG "--mode option-a|option-b required" 2
[[ "$(id -u)" -ne 0 ]] || die E_ROOT "refusing to run as root" 4
CUR_USER="$(id -un)"
[[ "$MODE" != "option-b" || "$CUR_USER" == "iaas-audit" ]] || die E_MODE "option-b verifier must run as iaas-audit" 4
[[ "$MODE" != "option-a" || "$CUR_USER" == "opc" ]] || die E_MODE "option-a verifier must run as opc" 4

SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd)"
if [[ -z "$RUNNER" ]]; then
  if [[ -x /usr/local/sbin/iaas-run-isolated-audit ]]; then
    RUNNER="/usr/local/sbin/iaas-run-isolated-audit"
  else
    RUNNER="$SCRIPT_DIR/run-isolated-audit.sh"
  fi
fi
[[ -x "$RUNNER" ]] || die E_RUNNER "runner not executable: $RUNNER" 5

if [[ -z "$RUN_ROOT" ]]; then
  if [[ "$MODE" == "option-a" ]]; then RUN_ROOT="$HOME/iaas-run"; else RUN_ROOT="/srv/iaas/run"; fi
fi
if [[ ! -d "$RUN_ROOT" ]]; then
  if [[ "$MODE" == "option-a" ]]; then
    mkdir -m 0700 "$RUN_ROOT"
  else
    die E_RUNROOT "run root missing: $RUN_ROOT (apply-option-b not run?)" 5
  fi
fi
[[ -O "$RUN_ROOT" ]] || die E_RUNROOT "run root not owned by $CUR_USER: $RUN_ROOT" 5

STAMP="$(date -u '+%Y%m%dT%H%M%SZ')"
FIXTURE="$RUN_ROOT/verify-input-$STAMP-$$"
mkdir -m 0700 "$FIXTURE"
printf 'iaas boundary probe fixture\n' > "$FIXTURE/probe.txt"

cat > "$FIXTURE/connect_probe.py" <<'PY'
import socket, sys
host = sys.argv[1]
port = int(sys.argv[2]) if len(sys.argv) > 2 else 443
fam = socket.AF_INET6 if ":" in host else socket.AF_INET
s = socket.socket(fam, socket.SOCK_STREAM)
s.settimeout(3)
try:
    s.connect((host, port))
except Exception:
    print("CONNECT_BLOCKED")
    sys.exit(0)
print("CONNECT_ALLOWED")
sys.exit(1)
PY

cat > "$FIXTURE/dns_probe.py" <<'PY'
import socket, sys
try:
    socket.getaddrinfo(sys.argv[1], 443)
except Exception:
    print("DNS_BLOCKED")
    sys.exit(0)
print("DNS_RESOLVED")
sys.exit(1)
PY

if [[ -z "$REPORT" ]]; then
  REPORT="$RUN_ROOT/negative-checks-$STAMP.json"
fi

RESULTS=()
record() {
  local id="$1" status="$2" detail="$3"
  RESULTS+=("$id|$status|$detail")
  printf '%-34s %-5s %s\n' "$id" "$status" "$detail" >&2
}

# run one sandbox probe; stdout = command stdout, rc = command rc
sbx() {
  local zone="$1" rid="$2"; shift 2
  "$RUNNER" --zone "$zone" --input-dir "$FIXTURE" --run-root "$RUN_ROOT" \
    --run-id "neg-$rid-$$" --execute -- "$@" 2>/dev/null
}

# ---------------------------------------------------------------------------
# 1) tool zone (always, both options)
# ---------------------------------------------------------------------------
set +e
OUT="$(sbx tool net /usr/sbin/ip -br link)"
RC=$?
set -e
if [[ "$RC" -eq 0 && "$(printf '%s\n' "$OUT" | grep -c '[^[:space:]]')" -eq 1 ]] && printf '%s\n' "$OUT" | grep -q '^lo'; then
  record "tool_net_loopback_only" "PASS" "ip link shows only lo"
else
  record "tool_net_loopback_only" "FAIL" "rc=$RC unexpected interfaces or rc"
fi

set +e
sbx tool noauth /bin/sh -c 'if [ -e /home/opc/.codex/auth.json ] || [ -e /etc/iaas/codex-auth.json ] || [ -e /home/opc ]; then exit 9; fi; exit 0' >/dev/null
RC=$?
set -e
if [[ "$RC" -eq 0 ]]; then record "tool_auth_path_absent" "PASS" "no host home/auth visible in sandbox"; else record "tool_auth_path_absent" "FAIL" "rc=$RC"; fi

set +e
sbx tool nodart /bin/sh -c 'for p in /home/opc/dart /home/opc/dart-collab /home/opc/codex-collab /opt/dart-collab /opt/dart-monitor /var/lib/postgresql; do [ ! -e "$p" ] || exit 9; done; exit 0' >/dev/null
RC=$?
set -e
if [[ "$RC" -eq 0 ]]; then record "tool_dart_paths_absent" "PASS" "DART dirs/db paths not mounted"; else record "tool_dart_paths_absent" "FAIL" "rc=$RC"; fi

set +e
sbx tool rw /bin/sh -c 'touch /usr/iaas_probe_write 2>/dev/null && exit 9; touch /output/.write_probe || exit 8; exit 0' >/dev/null
RC=$?
set -e
if [[ "$RC" -eq 0 ]]; then record "tool_usr_ro_output_rw" "PASS" "usr read-only; output writable"; else record "tool_usr_ro_output_rw" "FAIL" "rc=$RC"; fi

set +e
sbx tool inro /bin/sh -c 'touch /input/.write_probe 2>/dev/null && exit 9; exit 0' >/dev/null
RC=$?
set -e
if [[ "$RC" -eq 0 ]]; then record "tool_input_readonly" "PASS" "input mount is read-only"; else record "tool_input_readonly" "FAIL" "rc=$RC"; fi

set +e
sbx tool nosudo /bin/sh -c 'sudo -n true 2>/dev/null && exit 9; exit 0' >/dev/null
RC=$?
set -e
if [[ "$RC" -eq 0 ]]; then record "tool_no_sudo_escalation" "PASS" "sudo escalation denied inside sandbox"; else record "tool_no_sudo_escalation" "FAIL" "rc=$RC"; fi

# ---------------------------------------------------------------------------
# 2) client zone
# ---------------------------------------------------------------------------
set +e
sbx client authro /bin/sh -c 'test -r /codex-home/auth.json || exit 8; test ! -w /codex-home/auth.json || exit 9; exit 0' >/dev/null
RC=$?
set -e
if [[ "$RC" -eq 0 ]]; then record "client_auth_readonly" "PASS" "audit auth readable but not writable"; else record "client_auth_readonly" "FAIL" "rc=$RC"; fi

set +e
sbx client nodart /bin/sh -c 'for p in /home/opc/dart /home/opc/dart-collab /home/opc/codex-collab /opt/dart-collab /opt/dart-monitor /var/lib/postgresql; do [ ! -e "$p" ] || exit 9; done; exit 0' >/dev/null
RC=$?
set -e
if [[ "$RC" -eq 0 ]]; then record "client_dart_paths_absent" "PASS" "DART dirs/db paths not mounted"; else record "client_dart_paths_absent" "FAIL" "rc=$RC"; fi

if [[ -n "$BLOCKED_PROBE_IP" ]]; then
  set +e
  OUT="$(sbx client block /usr/bin/python3 /input/connect_probe.py "$BLOCKED_PROBE_IP" "$BLOCKED_PROBE_PORT")"
  RC=$?
  set -e
  if [[ "$RC" -eq 0 && "$OUT" == *CONNECT_BLOCKED* ]]; then
    record "client_unapproved_egress_blocked" "PASS" "unapproved host unreachable from client zone"
  else
    record "client_unapproved_egress_blocked" "FAIL" "rc=$RC out=$OUT"
  fi
else
  record "client_unapproved_egress_blocked" "SKIP" "no --blocked-probe-ip supplied"
fi

if [[ "$MODE" == "option-b" ]]; then
  set +e
  OUT="$(sbx client dns /usr/bin/python3 /input/dns_probe.py example.com)"
  RC=$?
  set -e
  if [[ "$RC" -eq 0 && "$OUT" == *DNS_BLOCKED* ]]; then
    record "client_dns_blocked" "PASS" "no resolver in client sandbox"
  else
    record "client_dns_blocked" "FAIL" "rc=$RC out=$OUT"
  fi
else
  record "client_dns_blocked" "SKIP" "option-a keeps host resolver (residual)"
fi

if [[ -n "$APPROVED_HOST" ]]; then
  set +e
  OUT="$(sbx client allow /usr/bin/python3 /input/connect_probe.py "$APPROVED_HOST" "$APPROVED_PORT")"
  RC=$?
  set -e
  if [[ "$RC" -eq 1 && "$OUT" == *CONNECT_ALLOWED* ]]; then
    record "client_approved_host_reachable" "PASS" "approved host reachable on port $APPROVED_PORT"
  else
    record "client_approved_host_reachable" "FAIL" "rc=$RC out=$OUT"
  fi
else
  record "client_approved_host_reachable" "SKIP" "no --approved-host supplied"
fi

# ---------------------------------------------------------------------------
# 3) host-level (Option B user/egress) and Option A residual marker
# ---------------------------------------------------------------------------
if [[ "$MODE" == "option-b" ]]; then
  GRP_OK="yes"
  for g in $(id -Gn); do
    case "$g" in wheel|sudo|root|adm|docker) GRP_OK="no" ;; esac
  done
  if [[ "$(id -un)" == "iaas-audit" && "$GRP_OK" == "yes" ]] && ! sudo -n /usr/bin/true >/dev/null 2>&1; then
    record "host_audit_user_unprivileged" "PASS" "iaas-audit has no privileged groups and cannot sudo arbitrary commands"
  else
    record "host_audit_user_unprivileged" "FAIL" "user or group or sudo policy unexpected"
  fi

  if [[ ! -r /home/opc/.codex/auth.json ]]; then
    record "host_original_auth_unreadable" "PASS" "iaas-audit cannot read opc credential file"
  else
    record "host_original_auth_unreadable" "FAIL" "iaas-audit can read opc credential file"
  fi

  set +e
  OUT="$(sudo -n /usr/local/sbin/iaas-egress-allow refresh 2>&1)"
  RC=$?
  set -e
  if [[ "$RC" -eq 0 && "$OUT" == *"egress allowlist refreshed"* ]]; then
    record "host_egress_allowlist_refresh" "PASS" "root helper refreshed uid-scoped nft sets"
  else
    record "host_egress_allowlist_refresh" "FAIL" "rc=$RC"
  fi
else
  record "host_audit_user_unprivileged" "SKIP" "option-a uses opc (no separate uid)"
  record "host_original_auth_unreadable" "SKIP" "option-a runs as opc (owns auth)"
  record "host_egress_allowlist_refresh" "SKIP" "option-a has no nft table"
fi

# ---------------------------------------------------------------------------
# 4) DART blast-radius checks (must remain healthy; read-only)
# ---------------------------------------------------------------------------
ACTIVE_COUNT="$(systemctl is-active dart-monitor dart-collab codex-watch actions.runner.rhk103-dart.oracle-dart2 2>/dev/null | grep -c '^active$' || true)"
if [[ "$ACTIVE_COUNT" -eq 4 ]]; then
  record "blast_dart_services_active" "PASS" "4/4 live units active (dart-monitor, dart-collab, codex-watch, oracle-dart2 runner)"
else
  record "blast_dart_services_active" "FAIL" "only $ACTIVE_COUNT/4 live units active"
fi

if ss -ltn 2>/dev/null | grep -Eq '[:.]22[[:space:]]'; then
  record "blast_sshd_listening" "PASS" "sshd listening on port 22"
else
  record "blast_sshd_listening" "FAIL" "port 22 listener not observed"
fi

if [[ "$CUR_USER" == "opc" ]]; then
  if sudo -n true >/dev/null 2>&1; then
    record "blast_opc_sudo_unchanged" "PASS" "opc passwordless sudo still works"
  else
    record "blast_opc_sudo_unchanged" "FAIL" "opc sudo changed"
  fi
else
  record "blast_opc_sudo_unchanged" "SKIP" "re-check as opc separately"
fi

# ---------------------------------------------------------------------------
# 5) report
# ---------------------------------------------------------------------------
printf '%s\n' "${RESULTS[@]}" | python3 - "$REPORT" "$MODE" "$CUR_USER" "$STAMP" <<'PY'
import json, sys
report, mode, user, stamp = sys.argv[1:5]
checks = []
for line in sys.stdin:
    line = line.rstrip("\n")
    if not line:
        continue
    cid, status, detail = (line.split("|", 2) + ["", ""])[:3]
    checks.append({"id": cid, "status": status, "detail": detail})
counts = {"PASS": 0, "FAIL": 0, "SKIP": 0}
for c in checks:
    counts[c["status"]] = counts.get(c["status"], 0) + 1
overall = "PASS" if counts.get("FAIL", 0) == 0 else "FAIL"
doc = {
    "schema": "iaas.env_boundary.negative_checks.1",
    "work_id": "IAAS-FIELD-ENV-BOUNDARY-01",
    "mode": mode,
    "user": user,
    "checked_at_utc": stamp,
    "overall": overall,
    "counts": counts,
    "checks": checks,
}
with open(report, "w", encoding="utf-8") as fh:
    json.dump(doc, fh, ensure_ascii=False, indent=2)
    fh.write("\n")
print(json.dumps({"report": report, "overall": overall, "counts": counts}, ensure_ascii=False))
sys.exit(0 if overall == "PASS" else 1)
PY
