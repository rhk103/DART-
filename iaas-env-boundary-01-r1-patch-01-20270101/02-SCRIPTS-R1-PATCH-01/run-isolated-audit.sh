#!/usr/bin/env bash
# ============================================================================
# IAAS-FIELD-ENV-BOUNDARY-01-R1 (EB-N03 / EB-N04 / EB-N05, R1-C/D)
# run-isolated-audit.sh — launch an audit process inside a bubblewrap sandbox
#
# Safety:
#   - Default is DRY-RUN: prints the bwrap argv only. Add --execute to launch.
#   - Refuses to run as root. Runs as unprivileged `opc` (Option A) or
#     `iaas-audit` (Option B).
#   - Writes only under the per-run directory (<run-root>/<run-id>).
#   - Never touches DART paths, systemd units, firewall zones, or sudoers.
#
# Zones:
#   tool   : --unshare-all (network namespace with loopback only), default-deny
#            mount namespace. No host /home, no DART dirs, no DB paths, no
#            credentials, no codex CLI, no host network.
#   client : --unshare-all --share-net (approved audit client), default-deny
#            mount namespace, read-only credential file bound inside an
#            ephemeral tmpfs CODEX_HOME that is remounted read-only, approved
#            input read-only, output read-write.
#            Option B:
#              * strict allowlist parse (malformed / unresolved / non-global
#                addresses => FAIL_CLOSED before any launch);
#              * EMPTY allowlist is rejected (E_EGRESS_ALLOWLIST_EMPTY) unless
#                --negative-probe is given (build-stage default-deny probe only);
#              * the applied nft state is verified (sudo -n iaas-egress-allow
#                verify) before launch and periodically during the run; if the
#                policy is lost or deviates mid-run the sandbox is terminated
#                and exit code 70 (E_EGRESS_POLICY_LOST) is returned;
#              * no /etc/resolv.conf inside the sandbox => DNS impossible;
#              * read-only credential mount inside ephemeral tmpfs is removed
#                with the namespace; cleanup is confirmed after exit.
#            Option A does NOT enforce client-zone egress (documented residual).
# ============================================================================
set -euo pipefail
umask 077

PREFIX="${IAAS_ROOT_PREFIX:-}"
BWRAP="${IAAS_BWRAP:-/usr/bin/bwrap}"
EGRESS_HELPER="${IAAS_EGRESS_HELPER:-$PREFIX/usr/local/sbin/iaas-egress-allow}"
EGRESS_CONF="${IAAS_EGRESS_CONF:-$PREFIX/etc/iaas/egress-allowlist.conf}"

MODE="auto"
ZONE=""
INPUT_DIR=""
RUN_ROOT=""
RUN_ID=""
AUTH_SRC=""
CLI_DIR=""
TIMEOUT_SECS="${IAAS_TIMEOUT_SECS:-0}"
EXECUTE=0
ALLOW_HOSTS=()
CMD=()
NEGATIVE_PROBE=0
WITHOUT_CLI=0
MONITOR_INTERVAL="${IAAS_POLICY_MONITOR_INTERVAL:-2}"

die()  { printf 'ERROR[%s]: %s\n' "${1:-E}" "${2:-failed}" >&2; exit "${3:-1}"; }
note() { printf 'INFO: %s\n' "$*" >&2; }

usage() {
  cat <<'EOF'
Usage:
  run-isolated-audit.sh --zone tool   --input-dir DIR --run-root DIR [--run-id ID]
                        [--mode auto|option-a|option-b] [--timeout SECONDS]
                        [--without-cli] [--execute] -- <command> [args...]

  run-isolated-audit.sh --zone client --input-dir DIR --run-root DIR [--run-id ID]
                        [--mode auto|option-a|option-b] [--auth-file FILE]
                        [--codex-cli-dir DIR] [--allow-host HOSTNAME ...]
                        [--negative-probe] [--without-cli]
                        [--policy-monitor-interval SECONDS]
                        [--timeout SECONDS] [--execute] -- <command> [args...]

  Without --execute the script only prints the planned bwrap argv (dry-run).
  --negative-probe : option-b client zone run with EMPTY allowlist permitted
                     (default-deny probe only; no external destination allowed).
  --without-cli    : do not mount a codex CLI tree (first boundary build test
                     excludes the 721MB CLI copy; validation probes need none).
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --zone)        ZONE="${2:-}"; shift 2 ;;
    --mode)        MODE="${2:-}"; shift 2 ;;
    --input-dir)   INPUT_DIR="${2:-}"; shift 2 ;;
    --run-root)    RUN_ROOT="${2:-}"; shift 2 ;;
    --run-id)      RUN_ID="${2:-}"; shift 2 ;;
    --auth-file)   AUTH_SRC="${2:-}"; shift 2 ;;
    --codex-cli-dir) CLI_DIR="${2:-}"; shift 2 ;;
    --timeout)     TIMEOUT_SECS="${2:-}"; shift 2 ;;
    --allow-host)  ALLOW_HOSTS+=("${2:-}"); shift 2 ;;
    --policy-monitor-interval) MONITOR_INTERVAL="${2:-}"; shift 2 ;;
    --negative-probe) NEGATIVE_PROBE=1; shift ;;
    --without-cli) WITHOUT_CLI=1; shift ;;
    --execute)     EXECUTE=1; shift ;;
    -h|--help)     usage; exit 0 ;;
    --)            shift; CMD=("$@"); break ;;
    *)             die E_ARG "unknown argument: $1" 2 ;;
  esac
done

[[ "$ZONE" == "tool" || "$ZONE" == "client" ]] || die E_ARG "--zone must be tool or client" 2
[[ "${#CMD[@]}" -gt 0 ]] || die E_ARG "missing command after --" 2
[[ -n "$INPUT_DIR" ]] || die E_ARG "--input-dir is required" 2
[[ -x "$BWRAP" ]] || die E_BWRAP "bwrap not executable: $BWRAP" 3
[[ "$TIMEOUT_SECS" =~ ^[0-9]+$ ]] || die E_ARG "--timeout must be an integer number of seconds" 2
[[ "$MONITOR_INTERVAL" =~ ^[0-9]+$ && "$MONITOR_INTERVAL" -ge 1 ]] || die E_ARG "--policy-monitor-interval must be >= 1" 2
[[ "$(id -u)" -ne 0 ]] || die E_ROOT "refusing to run as root; use opc (Option A) or iaas-audit (Option B)" 4

CUR_USER="$(id -un)"
case "$MODE" in
  auto)
    if [[ "$CUR_USER" == "iaas-audit" ]]; then MODE="option-b"
    elif [[ "$CUR_USER" == "opc" ]]; then MODE="option-a"
    else die E_MODE "unsupported user '$CUR_USER'; pass --mode explicitly" 4; fi ;;
  option-a) [[ "$CUR_USER" == "opc" ]] || die E_MODE "option-a must run as opc (current: $CUR_USER)" 4 ;;
  option-b) [[ "$CUR_USER" == "iaas-audit" ]] || die E_MODE "option-b must run as iaas-audit (current: $CUR_USER)" 4 ;;
  *) die E_MODE "invalid --mode: $MODE" 2 ;;
esac

if [[ "$MODE" == "option-a" ]]; then
  RUN_ROOT="${RUN_ROOT:-$HOME/iaas-run}"
  AUTH_SRC="${AUTH_SRC:-$HOME/.codex/auth.json}"
  CLI_DIR="${CLI_DIR:-$HOME/.npm-global}"
else
  RUN_ROOT="${RUN_ROOT:-$PREFIX/srv/iaas/run}"
  AUTH_SRC="${AUTH_SRC:-$PREFIX/etc/iaas/codex-auth.json}"
  CLI_DIR="${CLI_DIR:-$PREFIX/opt/iaas/codex-cli}"
fi

# --- rollback lock: no new run while a rollback is in progress ---------------
if [[ -e "$RUN_ROOT/.ROLLBACK_IN_PROGRESS" ]]; then
  die E_ROLLBACK_LOCK "rollback in progress marker present under run root; refusing to start" 14
fi

[[ -d "$RUN_ROOT" ]] || die E_RUNROOT "run root does not exist: $RUN_ROOT" 5
[[ -O "$RUN_ROOT" ]] || die E_RUNROOT "run root is not owned by $CUR_USER: $RUN_ROOT" 5
ROOT_MODE="$(stat -c '%a' "$RUN_ROOT")"
(( (8#$ROOT_MODE & 8#077) == 0 )) || die E_RUNROOT "run root must be mode 700 (group/world access forbidden); got $ROOT_MODE" 5
RUN_ROOT_REAL="$(realpath -e -- "$RUN_ROOT")"

# --- input directory must be an approved copy, never a live DART path --------
INPUT_REAL="$(realpath -e -- "$INPUT_DIR" 2>/dev/null)" || die E_INPUT "input dir not found: $INPUT_DIR" 5
[[ -d "$INPUT_REAL" ]] || die E_INPUT "input path is not a directory: $INPUT_DIR" 5
case "$INPUT_REAL/" in
  */dart/*|*/dart-collab/*|*/codex-collab/*|*/dart-monitor/*|/opt/dart-collab/*|/opt/dart-monitor/*|/opt/iaas/*|/var/lib/postgresql/*|/var/lib/*|/root/*|/etc/*)
    die E_INPUT "refusing live/secret path as input: $INPUT_REAL" 5 ;;
esac
if [[ "$MODE" == "option-a" ]]; then
  case "$INPUT_REAL/" in
    "$RUN_ROOT_REAL"/*) : ;;
    *) die E_INPUT "option-a input must live under run root ($RUN_ROOT_REAL): $INPUT_REAL" 5 ;;
  esac
else
  case "$INPUT_REAL/" in
    "$RUN_ROOT_REAL"/*|"$PREFIX/srv/iaas/input"/*) : ;;
    *) die E_INPUT "option-b input must be under /srv/iaas/input or run root: $INPUT_REAL" 5 ;;
  esac
fi

# --- disk guard ---------------------------------------------------------------
AVAIL_KB="$(df -Pk "$RUN_ROOT" | awk 'NR==2{print $4}')"
[[ "$AVAIL_KB" =~ ^[0-9]+$ ]] || AVAIL_KB=0
(( AVAIL_KB >= 65536 )) || die E_DISK "free space below 64 MiB on run root filesystem" 6

# --- per-run directory ---------------------------------------------------------
if [[ -z "$RUN_ID" ]]; then
  RUN_ID="run-$(date -u '+%Y%m%dT%H%M%SZ')-$$"
fi
[[ "$RUN_ID" =~ ^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$ ]] || die E_RUNID "invalid run id" 2
RUN_DIR="$RUN_ROOT/$RUN_ID"
mkdir -m 0700 "$RUN_DIR" || die E_RUNID "run dir already exists or cannot be created: $RUN_DIR" 5
mkdir -m 0700 "$RUN_DIR/out"
note "run_dir=$RUN_DIR mode=$MODE zone=$ZONE user=$CUR_USER"

# --- option B: strict allowlist + applied-state verification before launch ----
CLIENT_HOSTS=()
POLICY_MONITOR_ENABLED=0
if [[ "$MODE" == "option-b" && "$ZONE" == "client" ]]; then
  [[ -x "$EGRESS_HELPER" ]] || die E_EGRESS "egress helper missing: $EGRESS_HELPER" 7
  if [[ ! -r "$EGRESS_CONF" ]]; then
    die E_EGRESS_ALLOWLIST_MISSING "egress allowlist config missing/unreadable: $EGRESS_CONF" 12
  fi
  set +e
  HOSTS_PARSED="$(python3 - "$EGRESS_CONF" <<'PY'
import os, re, sys
path = sys.argv[1]
LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
HOST_RE = re.compile(r"^(?=.{4,253}$)" + LABEL + r"(?:\." + LABEL + r")+$")
hosts = []
try:
    raw = open(path, "r", encoding="utf-8").read()
except OSError:
    print("ALLOWLIST_UNREADABLE", file=sys.stderr); sys.exit(12)
for lineno, line in enumerate(raw.splitlines(), start=1):
    line = line.split("#", 1)[0].strip()
    if not line:
        continue
    h = line.lower()
    if not HOST_RE.match(h):
        print("ALLOWLIST_MALFORMED_LINE:%d" % lineno, file=sys.stderr); sys.exit(12)
    if h not in hosts:
        hosts.append(h)
print("\n".join(hosts))
PY
)"
  HOSTS_RC=$?
  set -e
  if [[ "$HOSTS_RC" -ne 0 ]]; then
    die E_EGRESS_ALLOWLIST_MALFORMED "egress allowlist config malformed" 12
  fi
  while IFS= read -r h; do
    [[ -n "$h" ]] && CLIENT_HOSTS+=("$h")
  done <<< "$HOSTS_PARSED"
  if [[ "${#CLIENT_HOSTS[@]}" -eq 0 && "$NEGATIVE_PROBE" -eq 0 ]]; then
    die E_EGRESS_ALLOWLIST_EMPTY "egress allowlist is empty; client zone refused (fail-closed; use --negative-probe only for default-deny boundary probes)" 12
  fi
  # resolve + global-unicast validation (all entries, both families)
  RESOLVED_TMP="$RUN_DIR/.resolved-hosts"
  : > "$RESOLVED_TMP"
  if [[ "${#CLIENT_HOSTS[@]}" -gt 0 ]]; then
    for h in "${CLIENT_HOSTS[@]}"; do
      while IFS= read -r ip; do [[ -n "$ip" ]] && printf '%s %s\n' "$ip" "$h" >> "$RESOLVED_TMP"; done < <(getent ahostsv4 "$h" 2>/dev/null | awk '{print $1}' | sort -u)
      while IFS= read -r ip; do [[ -n "$ip" ]] && printf '%s %s\n' "$ip" "$h" >> "$RESOLVED_TMP"; done < <(getent ahostsv6 "$h" 2>/dev/null | awk '{print $1}' | sort -u)
    done
  fi
  set +e
  python3 - "$RESOLVED_TMP" "$RUN_DIR/hosts" "${#CLIENT_HOSTS[@]}" <<'PY'
import ipaddress, sys
resolved, out, nhosts = sys.argv[1], sys.argv[2], int(sys.argv[3])
lines = [l.split() for l in open(resolved, encoding="utf-8").read().splitlines() if l.strip()]
if nhosts > 0:
    seen_hosts = {p[1] for p in lines if len(p) == 2}
    if len(seen_hosts) < nhosts:
        print("ALLOWLIST_HOST_UNRESOLVED", file=sys.stderr); sys.exit(11)
for ip_raw, _h in lines:
    try:
        ip = ipaddress.ip_address(ip_raw)
    except ValueError:
        print("ALLOWLIST_IP_INVALID", file=sys.stderr); sys.exit(12)
    if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved or ip.is_unspecified or not ip.is_global:
        print("ALLOWLIST_NON_GLOBAL_ADDRESS", file=sys.stderr); sys.exit(10)
with open(out, "w", encoding="utf-8") as fh:
    fh.write("%s localhost\n" % ipaddress.ip_address(1))
    for ip_raw, h in lines:
        fh.write("%s %s\n" % (ip_raw, h))
PY
  RES_RC=$?
  set -e
  rm -f "$RESOLVED_TMP"
  [[ "$RES_RC" -eq 0 ]] || die E_EGRESS_ALLOWLIST_INVALID "egress allowlist resolution/global-unicast validation failed (rc=$RES_RC)" 12
  chmod 0600 "$RUN_DIR/hosts"
  # applied nft policy must match the allowlist BEFORE any client run
  set +e
  VERIFY_OUT="$(sudo -n "$EGRESS_HELPER" verify 2>&1)"
  VERIFY_RC=$?
  set -e
  if [[ "$VERIFY_RC" -ne 0 || "$VERIFY_OUT" != *"verified=yes"* ]]; then
    die E_EGRESS_STATE "applied egress policy does not match allowlist (helper verify rc=$VERIFY_RC); refusing to launch (FAIL_CLOSED)" 13
  fi
  POLICY_MONITOR_ENABLED=1
fi

# --- common default-deny mount namespace --------------------------------------
BASE_ARGS=(
  --die-with-parent --new-session
  --unshare-all --clearenv --cap-drop ALL
  --ro-bind /usr /usr
  --symlink usr/bin /bin
  --symlink usr/sbin /sbin
  --symlink usr/lib /lib
  --symlink usr/lib64 /lib64
  --ro-bind-try /etc/ld.so.cache /etc/ld.so.cache
  --ro-bind-try /etc/ssl /etc/ssl
  --ro-bind-try /etc/pki /etc/pki
  --ro-bind-try /etc/localtime /etc/localtime
  --ro-bind-try /etc/passwd /etc/passwd
  --ro-bind-try /etc/group /etc/group
  --ro-bind-try /etc/nsswitch.conf /etc/nsswitch.conf
  --proc /proc --dev /dev --tmpfs /tmp --tmpfs /home --tmpfs /work
  --chdir /work
  --setenv PATH /usr/local/bin:/usr/bin:/bin
  --setenv HOME /home
  --setenv LANG C.UTF-8
  --setenv LC_ALL C.UTF-8
  --setenv TMPDIR /tmp
  --setenv IAAS_SANDBOX_ZONE "$ZONE"
  --setenv IAAS_RUN_ID "$RUN_ID"
  --ro-bind "$INPUT_REAL" /input
  --bind "$RUN_DIR/out" /output
)

if [[ "$ZONE" == "tool" ]]; then
  # loopback-only network namespace is provided by --unshare-all; NO host
  # network, NO credential bind, NO codex CLI bind in the tool zone.
  RUN_ARGS=("${BASE_ARGS[@]}")
  RESIDUAL_NOTE="tool-zone network isolated (loopback only); no secrets mounted"
else
  [[ -r "$AUTH_SRC" ]] || die E_AUTH "audit auth file not readable: $AUTH_SRC" 8
  # R1-PATCH-01 (EB-R1-04): the credential fixture must live OUTSIDE the
  # shared general input directory; otherwise the tool zone (which mounts the
  # input dir read-only) could observe it.
  AUTH_REAL="$(realpath -e -- "$AUTH_SRC" 2>/dev/null || true)"
  [[ -n "$AUTH_REAL" ]] || die E_AUTH "audit auth path not resolvable: $AUTH_SRC" 8
  case "$AUTH_REAL/" in
    "$INPUT_REAL"/*) die E_AUTH_SEPARATION "credential file must not reside inside the shared input directory: $AUTH_REAL" 8 ;;
  esac
  AUTH_MODE="$(stat -c '%a' "$AUTH_SRC")"
  (( (8#$AUTH_MODE & 8#007) == 0 )) || die E_AUTH "audit auth file must not be world-accessible; got mode $AUTH_MODE" 8
  if [[ "$WITHOUT_CLI" -eq 0 ]]; then
    [[ -d "$CLI_DIR" && -r "$CLI_DIR" ]] || die E_CLI "codex cli directory missing: $CLI_DIR (use --without-cli for the first boundary build test)" 8
  fi
  RUN_ARGS=("${BASE_ARGS[@]}" --share-net)
  RUN_ARGS+=(--ro-bind "$RUN_DIR/hosts" /etc/hosts)
  if [[ "$WITHOUT_CLI" -eq 0 ]]; then
    RUN_ARGS+=(--ro-bind "$CLI_DIR" /opt/codex-cli)
    RUN_ARGS+=(--setenv PATH /opt/codex-cli/bin:/usr/local/bin:/usr/bin:/bin)
  fi
  # approved credential mounted read-only inside an ephemeral tmpfs home,
  # then the tmpfs home is remounted read-only; it vanishes with the namespace.
  RUN_ARGS+=(--tmpfs /codex-home --ro-bind "$AUTH_SRC" /codex-home/auth.json --remount-ro /codex-home)
  RUN_ARGS+=(--setenv CODEX_HOME /codex-home)
  if [[ "$MODE" == "option-a" ]]; then
    RUN_ARGS+=(--ro-bind-try /etc/resolv.conf /etc/resolv.conf)
    RESIDUAL_NOTE="option-a client egress allowlist NOT_ENFORCED (host network as opc)"
  else
    # no /etc/resolv.conf inside the sandbox => DNS resolution impossible;
    # only pre-resolved approved hostnames in /etc/hosts exist.
    if [[ "$NEGATIVE_PROBE" -eq 1 ]]; then
      RESIDUAL_NOTE="option-b client NEGATIVE_PROBE default-deny (empty allowlist allowed; verified nft state; DNS blocked)"
    else
      RESIDUAL_NOTE="option-b client egress uid-scoped nft allowlist enforced + verified; DNS blocked"
    fi
  fi
fi

if (( TIMEOUT_SECS > 0 )); then
  RUN_CMD=(/usr/bin/timeout --signal=TERM --kill-after=10 "$TIMEOUT_SECS" "${CMD[@]}")
else
  RUN_CMD=("${CMD[@]}")
fi

FULL_ARGV=("$BWRAP" "${RUN_ARGS[@]}" "${RUN_CMD[@]}")

META_FILE="$RUN_DIR/run-meta.json"
write_meta() {
  local rc="$1" policy_lost="$2" cleanup_confirmed="$3"
  local cmd_base
  cmd_base="$(basename -- "${CMD[0]}")"
  python3 - "$META_FILE" "$RUN_ID" "$ZONE" "$MODE" "$CUR_USER" "$INPUT_REAL" "$cmd_base" "$TIMEOUT_SECS" "$rc" "$RESIDUAL_NOTE" "$policy_lost" "$POLICY_MONITOR_ENABLED" "$NEGATIVE_PROBE" "$WITHOUT_CLI" "$cleanup_confirmed" <<'PY'
import json, sys
from datetime import datetime, timezone
out, run_id, zone, mode, user, inp, cmd, timeout, rc, residual, policy_lost, monitor, neg, nocli, cleanup = sys.argv[1:16]
doc = {
    "schema": "iaas.env_boundary.run_meta.2",
    "run_id": run_id, "zone": zone, "mode": mode, "user": user, "input_dir": inp,
    "command": cmd, "timeout_seconds": int(timeout), "exit_code": int(rc),
    "residual_note": residual,
    "policy_monitor_enabled": monitor == "1",
    "policy_lost": policy_lost == "1",
    "negative_probe": neg == "1",
    "codex_cli_mounted": nocli == "0",
    "cleanup_confirmed": cleanup == "1",
    "recorded_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
}
with open(out, "w", encoding="utf-8") as fh:
    json.dump(doc, fh, ensure_ascii=False, indent=2, sort_keys=True)
    fh.write("\n")
PY
  chmod 0600 "$META_FILE"
}

if (( EXECUTE == 0 )); then
  printf 'DRY-RUN (add --execute to launch). zone=%s mode=%s residual=%s\n' "$ZONE" "$MODE" "$RESIDUAL_NOTE"
  printf '%q ' "${FULL_ARGV[@]}"
  printf '\n'
  exit 0
fi

note "executing sandbox ($ZONE/$MODE); residual=$RESIDUAL_NOTE"
POLICY_LOST=0
MONITOR_PID=""
SANDBOX_PID=""
set +e
"${FULL_ARGV[@]}" &
SANDBOX_PID=$!
if [[ "$POLICY_MONITOR_ENABLED" -eq 1 ]]; then
  (
    while kill -0 "$SANDBOX_PID" 2>/dev/null; do
      sleep "$MONITOR_INTERVAL"
      if ! sudo -n "$EGRESS_HELPER" verify >/dev/null 2>&1; then
        : > "$RUN_DIR/.policy_lost"
        kill -TERM "$SANDBOX_PID" 2>/dev/null || true
        sleep 1
        kill -KILL "$SANDBOX_PID" 2>/dev/null || true
        exit 0
      fi
    done
  ) &
  MONITOR_PID=$!
fi
wait "$SANDBOX_PID"
RC=$?
if [[ -n "$MONITOR_PID" ]]; then
  kill "$MONITOR_PID" 2>/dev/null || true
  wait "$MONITOR_PID" 2>/dev/null || true
fi
set -e
if [[ -f "$RUN_DIR/.policy_lost" ]]; then
  POLICY_LOST=1
  RC=70
  rm -f "$RUN_DIR/.policy_lost"
fi

# --- cleanup confirmation (no lingering resources) -----------------------------
CLEANUP_OK=1
rm -f "$RUN_DIR/hosts"
[[ ! -e "$RUN_DIR/hosts" ]] || CLEANUP_OK=0
# the credential is bound read-only inside the namespace tmpfs; no copy may
# exist under the run directory on the host
if find "$RUN_DIR" -maxdepth 2 -name 'auth.json' -o -name 'codex-auth.json' 2>/dev/null | grep -q .; then
  CLEANUP_OK=0
fi
[[ "$(stat -c '%a' "$RUN_DIR")" == "700" ]] || CLEANUP_OK=0

write_meta "$RC" "$POLICY_LOST" "$CLEANUP_OK"
note "sandbox exit_code=$RC meta=$META_FILE policy_lost=$POLICY_LOST cleanup_confirmed=$CLEANUP_OK"
if [[ "$POLICY_LOST" -eq 1 ]]; then
  printf 'ERROR[E_EGRESS_POLICY_LOST]: egress policy verify failed during run; sandbox terminated\n' >&2
fi
exit "$RC"
