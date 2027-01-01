#!/usr/bin/env bash
# ============================================================================
# IAAS-FIELD-ENV-BOUNDARY-01 — DRAFT SCRIPT (NEVER EXECUTED ON PRODUCTION VM)
# apply-option-b.sh — install Option B boundary components on dart2
#
# DEFAULT IS DRY-RUN. Nothing is changed until both flags are given:
#     --execute --confirm-token APPLY-IAAS-ENV-BOUNDARY-01-B
# The auth mirror step additionally needs --allow-auth-mirror.
#
# What it does (Option B, zero change to opc / DART units / firewalld zones /
# existing iptables tables):
#   1. create system user+group `iaas-audit` (nologin, no sudo except the two
#      root helpers below)
#   2. create directories /srv/iaas/{input,run}, /var/lib/iaas-evidence,
#      /etc/iaas, /opt/iaas
#   3. install root-owned helper scripts into /usr/local/sbin
#   4. copy the codex CLI tree read-only to /opt/iaas/codex-cli (root-owned)
#   5. mirror the audit auth file to /etc/iaas/codex-auth.json (0440
#      root:iaas-audit) only with --allow-auth-mirror
#   6. install the root-owned egress allowlist config (empty = block all)
#   7. create the uid-scoped nft table `inet iaas_egress` and refresh sets
#   8. install /etc/sudoers.d/90-iaas-collector (two commands only) and
#      validate it with `visudo -c -f` (auto-remove on failure)
#
# Never restarts or edits DART services, never changes opc's sudo, never edits
# firewalld or the `ip filter` / `ip6 filter` tables.
# ============================================================================
set -euo pipefail
umask 022

EXECUTE=0
CONFIRM=""
ALLOW_AUTH_MIRROR=0
SRC="$(cd -- "$(dirname -- "$0")" && pwd)"

die() { printf 'ERROR[%s]: %s\n' "${1:-E}" "${2:-failed}" >&2; exit "${3:-1}"; }
usage() {
  cat <<'EOF'
Usage:
  apply-option-b.sh [--execute --confirm-token APPLY-IAAS-ENV-BOUNDARY-01-B]
                    [--allow-auth-mirror] [--scripts-dir DIR]

  Without --execute this is a dry-run that prints every planned command.
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --execute)            EXECUTE=1; shift ;;
    --confirm-token)      CONFIRM="${2:-}"; shift 2 ;;
    --allow-auth-mirror)  ALLOW_AUTH_MIRROR=1; shift ;;
    --scripts-dir)        SRC="${2:-}"; shift 2 ;;
    -h|--help)            usage; exit 0 ;;
    *)                    die E_ARG "unknown argument: $1" 2 ;;
  esac
done

[[ "$(id -un)" == "opc" ]] || die E_USER "run as opc (uses existing passwordless sudo)" 4
command -v sudo >/dev/null 2>&1 || die E_SUDO "sudo not found" 4
sudo -n true || die E_SUDO "passwordless sudo is not available for opc" 4

if (( EXECUTE )); then
  [[ "$CONFIRM" == "APPLY-IAAS-ENV-BOUNDARY-01-B" ]] || die E_CONFIRM "missing or wrong --confirm-token" 4
fi

for t in bwrap nft useradd groupadd install visudo ss systemctl df; do
  command -v "$t" >/dev/null 2>&1 || die E_TOOL "required tool missing: $t" 5
done

for f in iaas-collector.py iaas-egress-allow.sh run-isolated-audit.sh \
         verify-boundary-negatives.sh verify-hk-decision.sh \
         sudoers-iaas-audit egress-allowlist.conf.template; do
  [[ -f "$SRC/$f" ]] || die E_SRC "missing draft file: $SRC/$f" 5
done

AVAIL_KB="$(df -Pk / | awk 'NR==2{print $4}')"
(( AVAIL_KB >= 1048576 )) || die E_DISK "need at least 1 GiB free on / for the read-only codex CLI copy" 6

run() {
  if (( EXECUTE )); then
    printf '+'
    printf ' %q' "$@"
    printf '\n'
    "$@"
  else
    printf '[dry-run]'
    printf ' %q' "$@"
    printf '\n'
  fi
}

printf '== IAAS-FIELD-ENV-BOUNDARY-01 Option B apply (execute=%s) ==\n' "$EXECUTE"

# 1) user + group --------------------------------------------------------------
if getent group iaas-audit >/dev/null 2>&1; then
  printf 'group iaas-audit already exists\n'
else
  run sudo groupadd --system iaas-audit
fi
if id -u iaas-audit >/dev/null 2>&1; then
  printf 'user iaas-audit already exists\n'
else
  run sudo useradd --system --gid iaas-audit --no-create-home --home-dir /nonexistent --shell /usr/sbin/nologin iaas-audit
fi

# 2) directories ---------------------------------------------------------------
run sudo install -d -m 0750 -o root -g root /srv/iaas
run sudo install -d -m 0750 -o root -g iaas-audit /srv/iaas/input
run sudo install -d -m 0700 -o iaas-audit -g iaas-audit /srv/iaas/run
run sudo install -d -m 0750 -o root -g iaas-audit /var/lib/iaas-evidence
run sudo install -d -m 0750 -o root -g root /etc/iaas
run sudo install -d -m 0755 -o root -g root /opt/iaas

# 3) root-owned helpers --------------------------------------------------------
run sudo install -m 0755 -o root -g root "$SRC/iaas-collector.py" /usr/local/sbin/iaas-collector
run sudo install -m 0755 -o root -g root "$SRC/iaas-egress-allow.sh" /usr/local/sbin/iaas-egress-allow
run sudo install -m 0755 -o root -g root "$SRC/run-isolated-audit.sh" /usr/local/sbin/iaas-run-isolated-audit
run sudo install -m 0755 -o root -g root "$SRC/verify-boundary-negatives.sh" /usr/local/sbin/iaas-verify-boundary-negatives
run sudo install -m 0755 -o root -g root "$SRC/verify-hk-decision.sh" /usr/local/sbin/iaas-verify-hk-decision

# 4) read-only codex CLI copy --------------------------------------------------
if [[ -x /opt/iaas/codex-cli/bin/codex ]]; then
  printf 'read-only codex CLI copy already present at /opt/iaas/codex-cli\n'
else
  [[ -d "$HOME/.npm-global/bin" ]] || die E_CLI "source CLI tree missing: $HOME/.npm-global" 5
  run sudo mkdir -p /opt/iaas/codex-cli
  run sudo cp -a "$HOME/.npm-global/." /opt/iaas/codex-cli/
  run sudo chown -R root:root /opt/iaas/codex-cli
  run sudo chmod -R go-w /opt/iaas/codex-cli
fi

# 5) auth mirror (sensitive; explicit flag required) ---------------------------
if [[ -f /etc/iaas/codex-auth.json ]]; then
  printf 'auth mirror already present at /etc/iaas/codex-auth.json\n'
else
  if (( ALLOW_AUTH_MIRROR == 0 )); then
    printf 'HOLD: auth mirror not installed; re-run with --allow-auth-mirror after HK approval\n'
  else
    [[ -f "$HOME/.codex/auth.json" ]] || die E_AUTH "source auth file missing" 5
    run sudo install -m 0440 -o root -g iaas-audit "$HOME/.codex/auth.json" /etc/iaas/codex-auth.json
  fi
fi

# 6) egress allowlist config (empty list = block all egress for iaas-audit) ----
if [[ -f /etc/iaas/egress-allowlist.conf ]]; then
  printf 'egress allowlist config already exists\n'
else
  run sudo install -m 0644 -o root -g root "$SRC/egress-allowlist.conf.template" /etc/iaas/egress-allowlist.conf
fi

# 7) nft table + refresh -------------------------------------------------------
if (( EXECUTE )); then
  sudo /usr/local/sbin/iaas-egress-allow init
else
  printf '[dry-run] sudo /usr/local/sbin/iaas-egress-allow init\n'
fi

# 8) sudoers (two commands only) with visudo validation ------------------------
if [[ -f /etc/sudoers.d/90-iaas-collector ]]; then
  printf 'sudoers file already exists\n'
else
  run sudo install -m 0440 -o root -g root "$SRC/sudoers-iaas-audit" /etc/sudoers.d/90-iaas-collector
  if (( EXECUTE )); then
    if ! sudo visudo -c -f /etc/sudoers.d/90-iaas-collector; then
      sudo rm -f /etc/sudoers.d/90-iaas-collector
      die E_SUDOERS "visudo validation failed; file removed" 7
    fi
  else
    printf '[dry-run] sudo visudo -c -f /etc/sudoers.d/90-iaas-collector\n'
  fi
fi

if (( EXECUTE )); then
  printf '== post-apply read-only summary ==\n'
  id iaas-audit
  sudo /usr/local/sbin/iaas-egress-allow status | head -25
  printf 'DART units (unchanged): '
  systemctl is-active dart-monitor dart-collab codex-watch actions.runner.rhk103-dart.oracle-dart2 || true
  printf '\nOption B apply complete. Evidence dir kept root:iaas-audit 0750.\n'
else
  printf '== dry-run complete; no changes made ==\n'
fi
