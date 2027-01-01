#!/usr/bin/env bash
# ============================================================================
# IAAS-FIELD-ENV-BOUNDARY-01 — DRAFT SCRIPT (NEVER EXECUTED ON PRODUCTION VM)
# iaas-egress-allow.sh — root-owned egress allowlist helper (Option B)
#
# Installed at /usr/local/sbin/iaas-egress-allow (root:root 0755).
# Only `iaas-audit` is matched by the nft rules; DART traffic (uid opc) is
# never matched by this table, so firewalld zones and iptables policies are
# left untouched.
#
#   init    | refresh : ensure `inet iaas_egress` table exists, then flush and
#                       re-populate approved IPv4/IPv6 sets from the root-owned
#                       hostname list (/etc/iaas/egress-allowlist.conf).
#   status            : print the table and the allowlist host count.
#
# Fail-closed: an empty hostname list leaves the sets empty, so uid
# iaas-audit has NO egress at all (except loopback).
# ============================================================================
set -euo pipefail

ALLOW_CONF="${IAAS_EGRESS_CONF:-/etc/iaas/egress-allowlist.conf}"
AUDIT_USER="iaas-audit"
TABLE_FAMILY="inet"
TABLE_NAME="iaas_egress"

die() { printf 'ERROR[%s]: %s\n' "${1:-E}" "${2:-failed}" >&2; exit "${3:-1}"; }

usage() {
  cat <<'EOF'
Usage:
  iaas-egress-allow.sh init|refresh
  iaas-egress-allow.sh status

  init/refresh re-resolve the approved hostnames in
  /etc/iaas/egress-allowlist.conf (root-owned) into the nft sets
  `inet iaas_egress approved4` and `approved6`.
EOF
}

[[ "$(id -u)" -eq 0 ]] || die E_ROOT "must run as root (invoked via sudo by iaas-audit or apply script)" 2

CMD="${1:-}"
case "$CMD" in
  init|refresh|status) : ;;
  -h|--help) usage; exit 0 ;;
  *) usage >&2; exit 2 ;;
esac

command -v nft >/dev/null 2>&1 || die E_NFT "nft not installed" 3
AUDIT_UID="$(id -u "$AUDIT_USER" 2>/dev/null)" || die E_USER "user $AUDIT_USER does not exist" 3

table_exists() {
  nft list table "$TABLE_FAMILY" "$TABLE_NAME" >/dev/null 2>&1
}

ensure_table() {
  if table_exists; then
    return 0
  fi
  nft -f - <<EOF
table $TABLE_FAMILY $TABLE_NAME {
  set approved4 {
    type ipv4_addr
    flags interval
  }
  set approved6 {
    type ipv6_addr
    flags interval
  }
  chain output {
    type filter hook output priority 0; policy accept;
    meta skuid $AUDIT_UID oifname "lo" accept
    meta skuid $AUDIT_UID ip daddr @approved4 tcp dport 443 accept
    meta skuid $AUDIT_UID ip6 daddr @approved6 tcp dport 443 accept
    meta skuid $AUDIT_UID drop
  }
}
EOF
}

read_hosts() {
  local h
  [[ -r "$ALLOW_CONF" ]] || return 0
  while IFS= read -r h || [[ -n "$h" ]]; do
    h="${h%%#*}"
    h="$(printf '%s' "$h" | tr -d '[:space:]')"
    [[ -n "$h" ]] || continue
    printf '%s\n' "$h"
  done < "$ALLOW_CONF"
}

refresh_sets() {
  ensure_table
  local e4="" e6="" h ip
  while IFS= read -r h; do
    [[ -n "$h" ]] || continue
    while IFS= read -r ip; do
      [[ -n "$ip" ]] || continue
      if [[ -z "$e4" ]]; then e4="$ip"; else e4="$e4,$ip"; fi
    done < <(getent ahostsv4 "$h" 2>/dev/null | awk '{print $1}' | sort -u)
    while IFS= read -r ip; do
      [[ -n "$ip" ]] || continue
      if [[ -z "$e6" ]]; then e6="$ip"; else e6="$e6,$ip"; fi
    done < <(getent ahostsv6 "$h" 2>/dev/null | awk '{print $1}' | sort -u)
  done < <(read_hosts)

  {
    printf 'flush set %s %s approved4\n' "$TABLE_FAMILY" "$TABLE_NAME"
    printf 'flush set %s %s approved6\n' "$TABLE_FAMILY" "$TABLE_NAME"
    if [[ -n "$e4" ]]; then
      printf 'add element %s %s approved4 { %s }\n' "$TABLE_FAMILY" "$TABLE_NAME" "$e4"
    fi
    if [[ -n "$e6" ]]; then
      printf 'add element %s %s approved6 { %s }\n' "$TABLE_FAMILY" "$TABLE_NAME" "$e6"
    fi
  } | nft -f -
  printf 'egress allowlist refreshed: hosts=%s ipv4=%s ipv6=%s uid=%s\n' \
    "$(read_hosts | wc -l | tr -d ' ')" \
    "$(if [[ -n "$e4" ]]; then printf '%s' "$e4" | tr ',' '\n' | wc -l | tr -d ' '; else printf 0; fi)" \
    "$(if [[ -n "$e6" ]]; then printf '%s' "$e6" | tr ',' '\n' | wc -l | tr -d ' '; else printf 0; fi)" \
    "$AUDIT_UID"
}

case "$CMD" in
  init|refresh) refresh_sets ;;
  status)
    if table_exists; then
      nft list table "$TABLE_FAMILY" "$TABLE_NAME"
    else
      printf 'table %s %s: ABSENT\n' "$TABLE_FAMILY" "$TABLE_NAME"
    fi
    printf 'allowlist_host_count=%s\n' "$(read_hosts | wc -l | tr -d ' ')"
    ;;
esac
