#!/usr/bin/env bash
# ============================================================================
# IAAS-FIELD-ENV-BOUNDARY-01 — DRAFT SCRIPT (NEVER EXECUTED ON PRODUCTION VM)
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
#   tool   : --unshare-all (loopback only), default-deny mount namespace.
#            No host /home, no DART dirs, no DB paths, no credentials.
#   client : --unshare-all --share-net (approved audit client, e.g. codex exec),
#            default-deny mount namespace, read-only audit auth in a tmpfs
#            CODEX_HOME, approved input read-only, output read-write.
#            Option B additionally enforces a uid-scoped nft egress allowlist
#            (root-owned table `inet iaas_egress`) and blocks DNS inside the
#            sandbox by pinning an /etc/hosts built from the root-owned config.
#            Option A does NOT enforce client-zone egress (documented residual).
# ============================================================================
set -euo pipefail
umask 077

BWRAP="${IAAS_BWRAP:-/usr/bin/bwrap}"
EGRESS_HELPER="${IAAS_EGRESS_HELPER:-/usr/local/sbin/iaas-egress-allow}"
EGRESS_CONF="${IAAS_EGRESS_CONF:-/etc/iaas/egress-allowlist.conf}"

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

die()  { printf 'ERROR[%s]: %s\n' "${1:-E}" "${2:-failed}" >&2; exit "${3:-1}"; }
note() { printf 'INFO: %s\n' "$*" >&2; }

usage() {
  cat <<'EOF'
Usage:
  run-isolated-audit.sh --zone tool   --input-dir DIR --run-root DIR [--run-id ID]
                        [--mode auto|option-a|option-b] [--timeout SECONDS]
                        [--execute] -- <command> [args...]

  run-isolated-audit.sh --zone client --input-dir DIR --run-root DIR [--run-id ID]
                        [--mode auto|option-a|option-b] [--auth-file FILE]
                        [--codex-cli-dir DIR] [--allow-host HOSTNAME ...]
                        [--timeout SECONDS] [--execute] -- <command> [args...]

  Without --execute the script only prints the planned bwrap argv (dry-run).
  The command runs inside the sandbox; it is never executed on the host.

Defaults:
  Option A (user opc)        : --run-root "$HOME/iaas-run" --auth-file "$HOME/.codex/auth.json"
                               --codex-cli-dir "$HOME/.npm-global"
  Option B (user iaas-audit) : --run-root /srv/iaas/run --auth-file /etc/iaas/codex-auth.json
                               --codex-cli-dir /opt/iaas/codex-cli

  --input-dir MUST be an approved non-sensitive copy under the run root
  (Option B may also use /srv/iaas/input). Live DART paths are rejected.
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
  RUN_ROOT="${RUN_ROOT:-/srv/iaas/run}"
  AUTH_SRC="${AUTH_SRC:-/etc/iaas/codex-auth.json}"
  CLI_DIR="${CLI_DIR:-/opt/iaas/codex-cli}"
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
  */dart/*|*/dart-collab/*|*/codex-collab/*|*/dart-monitor/*|*/dart-collab/*|/opt/dart-collab/*|/opt/dart-monitor/*|/var/lib/postgresql/*|/var/lib/*|/root/*|/etc/*)
    die E_INPUT "refusing live/secret path as input: $INPUT_REAL" 5 ;;
esac
if [[ "$MODE" == "option-a" ]]; then
  case "$INPUT_REAL/" in
    "$RUN_ROOT_REAL"/*) : ;;
    *) die E_INPUT "option-a input must live under run root ($RUN_ROOT_REAL): $INPUT_REAL" 5 ;;
  esac
else
  case "$INPUT_REAL/" in
    "$RUN_ROOT_REAL"/*|/srv/iaas/input/*) : ;;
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

# --- option B: verify/refresh root-owned egress allowlist before client run ---
if [[ "$MODE" == "option-b" ]]; then
  [[ -x "$EGRESS_HELPER" ]] || die E_EGRESS "egress helper missing: $EGRESS_HELPER" 7
  sudo -n "$EGRESS_HELPER" refresh >/dev/null || die E_EGRESS "egress allowlist refresh failed — refusing (FAIL_CLOSED)" 7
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
  # loopback-only network namespace is already provided by --unshare-all
  RUN_ARGS=("${BASE_ARGS[@]}")
  RESIDUAL_NOTE="tool-zone network isolated (loopback only)"
else
  # ---- client zone: approved audit client (needs approved service egress) ----
  [[ -r "$AUTH_SRC" ]] || die E_AUTH "audit auth file not readable: $AUTH_SRC" 8
  AUTH_MODE="$(stat -c '%a' "$AUTH_SRC")"
  (( (8#$AUTH_MODE & 8#007) == 0 )) || die E_AUTH "audit auth file must not be world-accessible; got mode $AUTH_MODE" 8
  [[ -d "$CLI_DIR" ]] || die E_CLI "codex cli directory missing: $CLI_DIR" 8

  HOSTS_FILE="$RUN_DIR/hosts"
  : > "$HOSTS_FILE"
  chmod 0600 "$HOSTS_FILE"
  printf '::1 localhost\n' >> "$HOSTS_FILE"

  CLIENT_HOSTS=()
  if [[ "$MODE" == "option-b" ]]; then
    # hostnames come only from the root-owned allowlist config, not from caller
    if [[ -r "$EGRESS_CONF" ]]; then
      while IFS= read -r h; do
        h="${h%%#*}"
        h="$(printf '%s' "$h" | tr -d '[:space:]')"
        [[ -n "$h" ]] && CLIENT_HOSTS+=("$h")
      done < "$EGRESS_CONF"
    fi
  else
    CLIENT_HOSTS=("${ALLOW_HOSTS[@]}")
  fi
  for h in "${CLIENT_HOSTS[@]:-}"; do
    [[ -n "$h" ]] || continue
    while IFS= read -r ip; do
      [[ -n "$ip" ]] || continue
      printf '%s %s\n' "$ip" "$h" >> "$HOSTS_FILE"
    done < <(getent ahostsv4 "$h" 2>/dev/null | awk '{print $1}' | sort -u)
    while IFS= read -r ip; do
      [[ -n "$ip" ]] || continue
      printf '%s %s\n' "$ip" "$h" >> "$HOSTS_FILE"
    done < <(getent ahostsv6 "$h" 2>/dev/null | awk '{print $1}' | sort -u)
  done

  RUN_ARGS=("${BASE_ARGS[@]}" --share-net)
  RUN_ARGS+=(--ro-bind "$CLI_DIR" /opt/codex-cli)
  RUN_ARGS+=(--ro-bind "$HOSTS_FILE" /etc/hosts)
  # approved auth mounted read-only inside an ephemeral tmpfs home:
  # SDK state stays in RAM and the shared auth file is never written.
  RUN_ARGS+=(--tmpfs /codex-home --ro-bind "$AUTH_SRC" /codex-home/auth.json)
  RUN_ARGS+=(--setenv CODEX_HOME /codex-home)
  RUN_ARGS+=(--setenv PATH /opt/codex-cli/bin:/usr/local/bin:/usr/bin:/bin)
  if [[ "$MODE" == "option-a" ]]; then
    RUN_ARGS+=(--ro-bind-try /etc/resolv.conf /etc/resolv.conf)
    RESIDUAL_NOTE="option-a client egress allowlist NOT_ENFORCED (host network as opc)"
  else
    # no /etc/resolv.conf inside the sandbox => DNS resolution is impossible;
    # only pre-resolved approved hostnames in /etc/hosts exist.
    RESIDUAL_NOTE="option-b client egress uid-scoped nft allowlist enforced; DNS blocked"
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
  local rc="$1"
  local cmd_base
  cmd_base="$(basename -- "${CMD[0]}")"
  {
    printf '{\n'
    printf '  "schema": "iaas.env_boundary.run_meta.1",\n'
    printf '  "run_id": "%s",\n' "$RUN_ID"
    printf '  "zone": "%s",\n' "$ZONE"
    printf '  "mode": "%s",\n' "$MODE"
    printf '  "user": "%s",\n' "$CUR_USER"
    printf '  "input_dir": "%s",\n' "$INPUT_REAL"
    printf '  "command": "%s",\n' "$cmd_base"
    printf '  "timeout_seconds": %s,\n' "$TIMEOUT_SECS"
    printf '  "exit_code": %s,\n' "$rc"
    printf '  "residual_note": "%s",\n' "$RESIDUAL_NOTE"
    printf '  "recorded_at_utc": "%s"\n' "$(date -u '+%Y-%m-%dT%H:%M:%SZ')"
    printf '}\n'
  } > "$META_FILE"
  chmod 0600 "$META_FILE"
}

if (( EXECUTE == 0 )); then
  printf 'DRY-RUN (add --execute to launch). zone=%s mode=%s residual=%s\n' "$ZONE" "$MODE" "$RESIDUAL_NOTE"
  printf '%q ' "${FULL_ARGV[@]}"
  printf '\n'
  exit 0
fi

note "executing sandbox ($ZONE/$MODE); residual=$RESIDUAL_NOTE"
set +e
"${FULL_ARGV[@]}"
RC=$?
set -e
write_meta "$RC"
note "sandbox exit_code=$RC meta=$META_FILE"
exit "$RC"
