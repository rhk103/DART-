#!/usr/bin/env bash
# ============================================================================
# IAAS-FIELD-ENV-BOUNDARY-01 — DRAFT SCRIPT (NEVER EXECUTED ON PRODUCTION VM)
# rollback.sh — revert Option A / Option B boundary components
#
# DEFAULT IS DRY-RUN. Requires both flags to change anything:
#     --execute --confirm-token ROLLBACK-IAAS-ENV-BOUNDARY-01
#
# Safety:
#   - Evidence ledgers (/var/lib/iaas-evidence) and approved inputs
#     (/srv/iaas/input) are PRESERVED by default. Removing them needs a second
#     explicit approval: --purge-evidence --evidence-token PURGE-EVIDENCE-IAAS-ENV-BOUNDARY-01
#   - Never restarts/stops DART services; never touches firewalld or the
#     `ip filter` / `ip6 filter` tables; never changes opc's sudo.
#   - Option A rollback removes run artifacts only with --purge-run-data.
# ============================================================================
set -euo pipefail
umask 022

EXECUTE=0
CONFIRM=""
MODE="all"
PURGE_RUN_DATA=0
KEEP_CLI_COPY=0
PURGE_EVIDENCE=0
EVIDENCE_TOKEN=""

die() { printf 'ERROR[%s]: %s\n' "${1:-E}" "${2:-failed}" >&2; exit "${3:-1}"; }
usage() {
  cat <<'EOF'
Usage:
  rollback.sh [--execute --confirm-token ROLLBACK-IAAS-ENV-BOUNDARY-01]
              [--mode option-a|option-b|all] [--purge-run-data]
              [--keep-cli-copy]
              [--purge-evidence --evidence-token PURGE-EVIDENCE-IAAS-ENV-BOUNDARY-01]

  Run as opc. Without --execute this only prints planned actions.
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --execute)           EXECUTE=1; shift ;;
    --confirm-token)     CONFIRM="${2:-}"; shift 2 ;;
    --mode)              MODE="${2:-}"; shift 2 ;;
    --purge-run-data)    PURGE_RUN_DATA=1; shift ;;
    --keep-cli-copy)     KEEP_CLI_COPY=1; shift ;;
    --purge-evidence)    PURGE_EVIDENCE=1; shift ;;
    --evidence-token)    EVIDENCE_TOKEN="${2:-}"; shift 2 ;;
    -h|--help)           usage; exit 0 ;;
    *)                   die E_ARG "unknown argument: $1" 2 ;;
  esac
done

[[ "$MODE" == "option-a" || "$MODE" == "option-b" || "$MODE" == "all" ]] || die E_ARG "invalid --mode" 2
[[ "$(id -un)" == "opc" ]] || die E_USER "run as opc" 4
if (( EXECUTE )); then
  [[ "$CONFIRM" == "ROLLBACK-IAAS-ENV-BOUNDARY-01" ]] || die E_CONFIRM "missing or wrong --confirm-token" 4
  sudo -n true || die E_SUDO "passwordless sudo is not available" 4
  if (( PURGE_EVIDENCE )); then
    [[ "$EVIDENCE_TOKEN" == "PURGE-EVIDENCE-IAAS-ENV-BOUNDARY-01" ]] || die E_CONFIRM "wrong --evidence-token" 4
  fi
fi

run() {
  if (( EXECUTE )); then
    printf '+'
    printf ' %q' "$@"
    printf '\n'
    "$@" || true
  else
    printf '[dry-run]'
    printf ' %q' "$@"
    printf '\n'
  fi
}

printf '== IAAS-FIELD-ENV-BOUNDARY-01 rollback (mode=%s execute=%s) ==\n' "$MODE" "$EXECUTE"

# ---------------------------------------------------------------------------
# Option A: nothing was installed on the host; only per-run dirs under
# $HOME/iaas-run (owned by opc) exist.
# ---------------------------------------------------------------------------
if [[ "$MODE" == "option-a" || "$MODE" == "all" ]]; then
  if [[ -d "$HOME/iaas-run" ]]; then
    if (( PURGE_RUN_DATA )); then
      run rm -rf "$HOME/iaas-run/run-"*
      run rm -rf "$HOME/iaas-run/verify-input-"*
    else
      printf 'preserved: %s (use --purge-run-data to remove run artifacts)\n' "$HOME/iaas-run"
    fi
  else
    printf 'option-a: no run directory present\n'
  fi
fi

# ---------------------------------------------------------------------------
# Option B: remove the additive components; keep evidence unless approved.
# ---------------------------------------------------------------------------
if [[ "$MODE" == "option-b" || "$MODE" == "all" ]]; then
  if [[ -n "$(sudo nft list table inet iaas_egress 2>/dev/null || true)" ]]; then
    run sudo nft delete table inet iaas_egress
  else
    printf 'nft table inet iaas_egress: already absent\n'
  fi
  run sudo rm -f /etc/sudoers.d/90-iaas-collector
  run sudo rm -f /etc/iaas/codex-auth.json
  if [[ -d /etc/iaas ]]; then
    run sudo rmdir /etc/iaas
  fi
  for f in /usr/local/sbin/iaas-collector /usr/local/sbin/iaas-egress-allow \
           /usr/local/sbin/iaas-run-isolated-audit /usr/local/sbin/iaas-verify-boundary-negatives \
           /usr/local/sbin/iaas-verify-hk-decision; do
    if [[ -e "$f" ]]; then run sudo rm -f "$f"; fi
  done
  if [[ -d /srv/iaas/run ]]; then
    run sudo rm -rf /srv/iaas/run
  fi
  if [[ -d /opt/iaas/codex-cli && "$KEEP_CLI_COPY" -eq 0 ]]; then
    run sudo rm -rf /opt/iaas/codex-cli
  elif [[ -d /opt/iaas/codex-cli ]]; then
    printf 'preserved: /opt/iaas/codex-cli (--keep-cli-copy)\n'
  fi
  if id -u iaas-audit >/dev/null 2>&1; then
    run sudo pkill -u iaas-audit
    run sudo userdel iaas-audit
  else
    printf 'user iaas-audit: already absent\n'
  fi
  if getent group iaas-audit >/dev/null 2>&1; then
    run sudo groupdel iaas-audit
  fi

  if (( PURGE_EVIDENCE )); then
    printf 'WARNING: purging evidence store by explicit HK approval token\n'
    run sudo rm -rf /var/lib/iaas-evidence
    run sudo rm -rf /srv/iaas/input
  else
    if [[ -d /var/lib/iaas-evidence ]]; then
      printf 'preserved: /var/lib/iaas-evidence (evidence; removal requires --purge-evidence + token)\n'
    fi
    if [[ -d /srv/iaas/input ]]; then
      printf 'preserved: /srv/iaas/input\n'
    fi
  fi
  if [[ -d /srv/iaas ]]; then run sudo rmdir /srv/iaas; fi
  if [[ -d /opt/iaas ]]; then run sudo rmdir /opt/iaas; fi
fi

printf '== post-rollback verification (read-only) ==\n'
if (( EXECUTE )); then
  printf 'DART units: '
  systemctl is-active dart-monitor dart-collab codex-watch actions.runner.rhk103-dart.oracle-dart2 || true
  printf '\nsshd port 22 listener lines: '
  ss -ltn 2>/dev/null | grep -Ec '[:.]22[[:space:]]' || true
  printf 'opc sudo: '
  if sudo -n true >/dev/null 2>&1; then printf 'OK\n'; else printf 'CHANGED\n'; fi
  if id -u iaas-audit >/dev/null 2>&1; then printf 'iaas-audit user: STILL PRESENT\n'; else printf 'iaas-audit user: absent\n'; fi
  if sudo nft list table inet iaas_egress >/dev/null 2>&1; then printf 'nft iaas_egress: STILL PRESENT\n'; else printf 'nft iaas_egress: absent\n'; fi
else
  printf '[dry-run] systemctl is-active dart-monitor dart-collab codex-watch actions.runner.rhk103-dart.oracle-dart2\n'
  printf '[dry-run] ss -ltn | grep for port 22 listener\n'
  printf '[dry-run] sudo -n true\n'
  printf '== dry-run complete; no changes made ==\n'
fi
