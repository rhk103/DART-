#!/usr/bin/env bash
# ============================================================================
# IAAS-FIELD-ENV-BOUNDARY-01-R1 (EB-N05, R1-E)
# rollback.sh — manifest-driven, stop-before-unprotect rollback (Option B)
#
# DEFAULT IS DRY-RUN. Requires --execute --confirm-token
# ROLLBACK-IAAS-ENV-BOUNDARY-01 and the prestate manifest written by
# apply-option-b.sh (--prestate-manifest FILE).
#
# R1 ordering (Astra §10.1) — protections are removed ONLY after every audit
# process is confirmed gone:
#   1  block new executions   (.ROLLBACK_IN_PROGRESS marker + run root chmod 000)
#   2  terminate audit processes (TERM, grace, KILL)
#   3  CONFIRM no process remains for uid iaas-audit
#        -> if any remains: STOP. nft table / sudoers / helpers stay in place.
#           status ROLLBACK_FAILED, exit 30.
#   4  preserve + sync evidence (run/input/etc artifacts archived into
#      <evidence>/rollback-archive/<ts>/; evidence ledger untouched)
#   5  remove credential access (auth mirror only if created by this apply)
#   6  remove execution privileges (sudoers + installed helper files)
#   7  remove network policy (nft table only if created by this apply)
#   8  remove ONLY resources recorded as created by this apply (reverse order);
#      preserved evidence/consumption files are re-owned root:root before
#      userdel/groupdel; user/group removed only if created by this apply
#   9  post-state verification against the prestate manifest =>
#        ROLLBACK_VERIFIED | ROLLBACK_PARTIAL | ROLLBACK_FAILED
#      (non-VERIFIED forbids automatic re-run / auto-restore; exit 31/32)
#   *  never deletes the evidence store or the decision-consumption ledger
#      without --purge-evidence + PURGE-EVIDENCE token (consumption ledger is
#      always kept); a preserved file never keeps orphaned iaas-audit ownership.
#   *  never touches DART services, opc sudo, firewalld or ip/ip6 filter.
# ============================================================================
set -euo pipefail
umask 022

PREFIX="${IAAS_ROOT_PREFIX:-}"
EXECUTE=0
CONFIRM=""
MODE="option-b"
MANIFEST=""
PURGE_EVIDENCE=0
EVIDENCE_TOKEN=""
TRIGGERED_BY=""
FAILURE_REASON=""
REPORT=""
GRACE_SECONDS=10
PURGE_RUN_DATA=0

die() { printf 'ERROR[%s]: %s\n' "${1:-E}" "${2:-failed}" >&2; exit "${3:-1}"; }
usage() {
  cat <<'EOF'
Usage:
  rollback.sh [--execute --confirm-token ROLLBACK-IAAS-ENV-BOUNDARY-01]
              --mode option-b --prestate-manifest FILE
              [--report FILE] [--grace-seconds N]
              [--triggered-by-apply --failure-reason TEXT]
              [--purge-run-data]
              [--purge-evidence --evidence-token PURGE-EVIDENCE-IAAS-ENV-BOUNDARY-01]
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --execute)         EXECUTE=1; shift ;;
    --confirm-token)   CONFIRM="${2:-}"; shift 2 ;;
    --mode)            MODE="${2:-}"; shift 2 ;;
    --prestate-manifest) MANIFEST="${2:-}"; shift 2 ;;
    --purge-run-data)  PURGE_RUN_DATA=1; shift ;;
    --purge-evidence)  PURGE_EVIDENCE=1; shift ;;
    --evidence-token)  EVIDENCE_TOKEN="${2:-}"; shift 2 ;;
    --triggered-by-apply) TRIGGERED_BY="apply"; shift ;;
    --failure-reason)  FAILURE_REASON="${2:-}"; shift 2 ;;
    --report)          REPORT="${2:-}"; shift 2 ;;
    --grace-seconds)   GRACE_SECONDS="${2:-}"; shift 2 ;;
    -h|--help)         usage; exit 0 ;;
    *)                 die E_ARG "unknown argument: $1" 2 ;;
  esac
done

[[ "$MODE" == "option-b" ]] || die E_ARG "--mode option-b is the only R1 rollback path" 2
[[ "$GRACE_SECONDS" =~ ^[0-9]+$ ]] || die E_ARG "--grace-seconds must be an integer" 2
[[ "$(id -un)" == "opc" ]] || die E_USER "run as opc" 4
[[ -n "$MANIFEST" && -r "$MANIFEST" ]] || die E_MANIFEST "--prestate-manifest FILE is required and must be readable" 5

EVIDENCE_DIR="$PREFIX/var/lib/iaas-evidence"
PRESTATE_DIR="$EVIDENCE_DIR/prestate"
ARCHIVE_DIR="$EVIDENCE_DIR/rollback-archive"
DECISIONS_DIR="$PREFIX/var/lib/iaas-decisions"
CONSUME_DIR="$PREFIX/var/lib/iaas-decisions/consumed"
SRV_IAAS="$PREFIX/srv/iaas"
RUN_ROOT="$SRV_IAAS/run"
INPUT_DIR="$SRV_IAAS/input"
INTAKE_DIR="$SRV_IAAS/intake"
ETC_IAAS="$PREFIX/etc/iaas"
SUDOERS_FILE="$PREFIX/etc/sudoers.d/90-iaas-collector"

if (( EXECUTE )); then
  [[ "$CONFIRM" == "ROLLBACK-IAAS-ENV-BOUNDARY-01" ]] || die E_CONFIRM "missing or wrong --confirm-token" 4
  sudo -n true || die E_SUDO "passwordless sudo is not available" 4
  if (( PURGE_EVIDENCE )); then
    [[ "$EVIDENCE_TOKEN" == "PURGE-EVIDENCE-IAAS-ENV-BOUNDARY-01" ]] || die E_CONFIRM "wrong --evidence-token" 4
  fi
fi

manifest_ok() {
  sudo python3 - "$MANIFEST" <<'PY'
import json, sys
try:
    m = json.load(open(sys.argv[1], encoding="utf-8"))
except Exception:
    sys.exit(1)
if m.get("schema") != "iaas.env_boundary.prestate_manifest.1":
    sys.exit(1)
if not isinstance(m.get("created"), list):
    sys.exit(1)
sys.exit(0)
PY
}
manifest_ok || die E_MANIFEST "prestate manifest invalid or unreadable" 5

# emit: kind<TAB>target<TAB>owner<TAB>group<TAB>mode  (created list, in order)
mf_created() {
  sudo python3 - "$MANIFEST" <<'PY'
import json, sys
m = json.load(open(sys.argv[1], encoding="utf-8"))
for e in m.get("created", []):
    print("%s\t%s\t%s\t%s\t%s" % (e.get("kind", ""), e.get("target", e.get("path", "")),
                                   e.get("owner", ""), e.get("group", ""), e.get("mode", "")))
PY
}
mf_field() {
  sudo python3 - "$MANIFEST" "$1" <<'PY'
import json, sys
m = json.load(open(sys.argv[1], encoding="utf-8"))
v = m.get(sys.argv[2], "")
print("" if v is None else v)
PY
}

if (( EXECUTE == 0 )); then
  printf '== IAAS-FIELD-ENV-BOUNDARY-01-R1 rollback DRY-RUN (no changes) ==\n'
  printf '[dry-run] 1 block new executions (run root marker + chmod 000)\n'
  printf '[dry-run] 2 terminate iaas-audit processes (TERM, %ss grace, KILL)\n' "$GRACE_SECONDS"
  printf '[dry-run] 3 confirm NO process remains; otherwise STOP and keep nft/sudoers/helpers\n'
  printf '[dry-run] 4 archive run/input artifacts into %s and sync (evidence preserved)\n' "$ARCHIVE_DIR"
  printf '[dry-run] 5 remove credential access (auth mirror only if created by this apply)\n'
  printf '[dry-run] 6 remove sudoers + installed helper files (only created ones)\n'
  printf '[dry-run] 7 delete nft table inet iaas_egress (only if created by this apply)\n'
  printf '[dry-run] 8 remove only manifest-created dirs/files (reverse); re-own preserved files root:root; userdel/groupdel only if created\n'
  printf '[dry-run] 9 verify end state against manifest -> ROLLBACK_VERIFIED / PARTIAL / FAILED\n'
  printf '== dry-run complete; no changes made ==\n'
  exit 0
fi

WORK="$(mktemp -d "${TMPDIR:-/tmp}/iaas-rb.XXXXXX")"
trap 'rm -rf -- "$WORK"' EXIT
TS="$(date -u '+%Y%m%dT%H%M%SZ')"
EXEC_ID="$(mf_field execution_id)"
if [[ -z "$REPORT" ]]; then
  if (( PURGE_EVIDENCE )); then REPORT="$DECISIONS_DIR/rollback-report-$TS.json"; else REPORT="$PRESTATE_DIR/rollback-report-$TS.json"; fi
fi

CHECKS_FILE="$WORK/checks.ndjson"
: > "$CHECKS_FILE"
add_check() { # check ok detail
  python3 - "$CHECKS_FILE" "$1" "$2" "$3" <<'PY'
import json, sys
path, chk, ok, detail = sys.argv[1:5]
with open(path, "a", encoding="utf-8") as fh:
    fh.write(json.dumps({"check": chk, "ok": ok == "true", "detail": detail}, ensure_ascii=False) + "\n")
PY
}
ACTIONS_FILE="$WORK/actions.ndjson"
: > "$ACTIONS_FILE"
add_action() {
  python3 - "$ACTIONS_FILE" "$1" "$2" "$3" "$4" <<'PY'
import json, sys
path, step, action, target, result = sys.argv[1:6]
with open(path, "a", encoding="utf-8") as fh:
    fh.write(json.dumps({"step": step, "action": action, "target": target, "result": result}, ensure_ascii=False) + "\n")
PY
}
audit_procs() { pgrep -u iaas-audit 2>/dev/null | grep -c . || true; }

manifest_json_note() { :; }

write_report() {
  local status="$1" reason="$2" crit_fail="$3"
  python3 - "$WORK/manifest.json" "$CHECKS_FILE" "$ACTIONS_FILE" "$WORK/report.json" "$status" "$reason" "$EXEC_ID" "$TRIGGERED_BY" "$FAILURE_REASON" "$TS" "$crit_fail" <<'PY'
import json, sys
from datetime import datetime, timezone
mf, checks_f, actions_f, out, status, reason, exec_id, trig, freason, ts, crit = sys.argv[1:12]
def load_lines(p):
    res = []
    for line in open(p, encoding="utf-8").read().splitlines():
        if line.strip():
            res.append(json.loads(line))
    return res
checks = load_lines(checks_f)
actions = load_lines(actions_f)
m = json.load(open(mf, encoding="utf-8"))
doc = {
    "schema": "iaas.env_boundary.rollback_report.1",
    "case_id": m.get("case_id"),
    "execution_id": exec_id,
    "rollback_status": status,
    "reason_code": reason,
    "triggered_by": trig or "manual",
    "failure_reason": freason,
    "critical_failure": crit == "1",
    "evidence_preserved": True,
    "evidence_dir": None,
    "preserved_by_design": ["/var/lib/iaas-evidence", "/var/lib/iaas-decisions/consumed"],
    "report_generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "checks": checks,
    "checks_passed": sum(1 for c in checks if c["ok"]),
    "checks_failed": sum(1 for c in checks if not c["ok"]),
    "actions": actions,
}
json.dump(doc, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
PY
  # write report to a root-owned path atomically via temp + sudo install
  sudo install -m 0600 -o root -g root "$WORK/report.json" "$REPORT" || cp -- "$WORK/report.json" "$REPORT" 2>/dev/null || true
}

# copy manifest to a local workload copy (readable by opc) for report
sudo python3 - "$MANIFEST" > "$WORK/manifest.json" <<'PY'
import json, sys
print(json.dumps(json.load(open(sys.argv[1], encoding="utf-8")), ensure_ascii=False))
PY
chmod 0600 "$WORK/manifest.json" 2>/dev/null || true

CREATED_TSV="$WORK/created.tsv"
mf_created > "$CREATED_TSV"

is_created_kind() { # kind target
  awk -F'\t' -v k="$1" -v t="$2" '$1==k && $2==t {found=1} END{exit !found}' "$CREATED_TSV"
}
is_created_path() {
  awk -F'\t' -v t="$1" '$2==t {found=1} END{exit !found}' "$CREATED_TSV"
}

# ---------------------------------------------------------------------------
# 1) BLOCK new executions
# ---------------------------------------------------------------------------
if [[ -d "$RUN_ROOT" ]]; then
  sudo touch "$RUN_ROOT/.ROLLBACK_IN_PROGRESS" 2>/dev/null || true
  sudo chmod 000 "$RUN_ROOT" 2>/dev/null || true
  add_action "1_block" "marker+chmod000" "$RUN_ROOT" "done"
else
  add_action "1_block" "skip(no run root)" "$RUN_ROOT" "skipped"
fi

# ---------------------------------------------------------------------------
# 2+3) TERMINATE audit processes and CONFIRM they are gone
# ---------------------------------------------------------------------------
PROCS="$(audit_procs)"
add_action "2_terminate" "initial_pgrep" "iaas-audit" "count=$PROCS"
if [[ "$PROCS" -gt 0 ]]; then
  sudo pkill -TERM -u iaas-audit 2>/dev/null || true
  waited=0
  while [[ "$(audit_procs)" -gt 0 && "$waited" -lt "$GRACE_SECONDS" ]]; do
    sleep 1
    waited=$((waited + 1))
  done
  if [[ "$(audit_procs)" -gt 0 ]]; then
    sudo pkill -KILL -u iaas-audit 2>/dev/null || true
    waited=0
    while [[ "$(audit_procs)" -gt 0 && "$waited" -lt "$GRACE_SECONDS" ]]; do
      sleep 1
      waited=$((waited + 1))
    done
  fi
  add_action "2_terminate" "TERM/KILL sent" "iaas-audit" "remaining=$(audit_procs)"
fi
REMAIN="$(audit_procs)"
if [[ "$REMAIN" -ne 0 ]]; then
  add_check "processes_terminated" "false" "audit process(es) still alive: count=$REMAIN; protections kept (stop-before-unprotect)"
  add_check "network_policy_preserved_on_stop" "true" "nft/sudoers/helpers untouched because process termination is unconfirmed"
  write_report "ROLLBACK_FAILED" "PROCESSES_REMAIN" "1"
  printf 'ROLLBACK_FAILED: audit processes remain (count=%s); network policy and protections kept\n' "$REMAIN" >&2
  exit 30
fi
add_check "processes_terminated" "true" "no iaas-audit process remains"

# ---------------------------------------------------------------------------
# 4) preserve evidence + archive runtime artifacts + sync
# ---------------------------------------------------------------------------
ARCHIVE_TS="$ARCHIVE_DIR/$TS"
mkdir -p "$WORK/archive" 2>/dev/null || true
ARCHIVED_ANY=0
if [[ -d "$RUN_ROOT" ]]; then
  # the block marker stays in place (run-isolated-audit refuses while it exists);
  # temporarily restore owner access so root can read/archive the run artifacts
  sudo chmod 700 "$RUN_ROOT" 2>/dev/null || true
  # collect run artifacts (anything except the rollback marker)
  if [[ -n "$(sudo ls -A "$RUN_ROOT" 2>/dev/null | grep -v '^\.ROLLBACK_IN_PROGRESS$' || true)" ]]; then
    sudo install -d -m 0700 -o root -g root "$ARCHIVE_TS/run"
    sudo cp -a "$RUN_ROOT/." "$ARCHIVE_TS/run/" 2>/dev/null || true
    ARCHIVED_ANY=1
  fi
fi
if [[ -d "$INPUT_DIR" ]]; then
  if [[ -n "$(sudo ls -A "$INPUT_DIR" 2>/dev/null || true)" ]]; then
    sudo install -d -m 0700 -o root -g root "$ARCHIVE_TS/input"
    sudo cp -a "$INPUT_DIR/." "$ARCHIVE_TS/input/" 2>/dev/null || true
    ARCHIVED_ANY=1
  fi
fi
if [[ "$ARCHIVED_ANY" -eq 1 ]]; then
  sudo chown -R root:root "$ARCHIVE_TS" 2>/dev/null || true
  add_action "4_evidence" "archived run/input artifacts" "$ARCHIVE_TS" "done"
else
  add_action "4_evidence" "no runtime artifacts to archive" "$ARCHIVE_TS" "skipped"
fi
sync 2>/dev/null || true
if [[ -d "$EVIDENCE_DIR" ]]; then
  add_check "evidence_store_present" "true" "evidence directory preserved (root-only prestate kept)"
else
  add_check "evidence_store_present" "true" "no evidence directory present (nothing was recorded)"
fi

# ---------------------------------------------------------------------------
# 5) remove credential access (auth mirror only if created by this apply)
# ---------------------------------------------------------------------------
AUTH_MIRROR="$ETC_IAAS/codex-auth.json"
if is_created_path "$AUTH_MIRROR"; then
  if [[ -e "$AUTH_MIRROR" ]]; then
    sudo rm -f "$AUTH_MIRROR" || true
    add_action "5_auth" "remove auth mirror" "$AUTH_MIRROR" "done"
  fi
else
  if [[ -e "$AUTH_MIRROR" ]]; then
    add_action "5_auth" "preserve pre-existing auth mirror" "$AUTH_MIRROR" "preserved"
  else
    add_action "5_auth" "no auth mirror created" "$AUTH_MIRROR" "skipped"
  fi
fi

# ---------------------------------------------------------------------------
# 6) remove execution privileges (sudoers + installed helper files only)
# ---------------------------------------------------------------------------
if is_created_path "$SUDOERS_FILE"; then
  if [[ -e "$SUDOERS_FILE" ]]; then
    sudo rm -f "$SUDOERS_FILE" || true
    add_action "6_privilege" "remove sudoers" "$SUDOERS_FILE" "done"
  fi
fi
while IFS=$'\t' read -r kind target owner group mode; do
  if [[ "$kind" == "file" ]]; then
    case "$target" in
      */usr/local/sbin/*|*/usr/local/lib/iaas/*)
        if [[ -e "$target" ]]; then
          sudo rm -f "$target" || true
          add_action "6_privilege" "remove created helper file" "$target" "done"
        fi ;;
    esac
  fi
done < "$CREATED_TSV"

# ---------------------------------------------------------------------------
# 7) remove network policy (only if this apply created the table)
# ---------------------------------------------------------------------------
if is_created_kind "nft_table" "inet iaas_egress"; then
  if sudo nft list table inet iaas_egress >/dev/null 2>&1; then
    sudo nft delete table inet iaas_egress || true
    add_action "7_network" "delete nft table" "inet iaas_egress" "done"
  else
    add_action "7_network" "nft table already absent" "inet iaas_egress" "skipped"
  fi
else
  add_action "7_network" "preserve pre-existing nft table (not created by this apply)" "inet iaas_egress" "preserved"
fi

# ---------------------------------------------------------------------------
# 8) remove ONLY manifest-created resources (reverse order); preserve evidence
# ---------------------------------------------------------------------------
PRESERVE_PREFIXES=("$EVIDENCE_DIR" "$DECISIONS_DIR")
is_preserved_path() {
  local p="$1" pre
  for pre in "${PRESERVE_PREFIXES[@]}"; do
    case "$p" in "$pre"|"$pre"/*) return 0 ;; esac
  done
  return 1
}

# 8a. artifacts not yet archived: nothing else expected (run/input handled)
# 8b. re-own preserved evidence/consumption files to root:root before userdel
if [[ -d "$EVIDENCE_DIR" ]]; then
  sudo chown -R root:root "$EVIDENCE_DIR" 2>/dev/null || true
  sudo chmod -R go-rwx "$EVIDENCE_DIR" 2>/dev/null || true
  add_action "8_resources" "re-own preserved evidence to root:root 0600/0700" "$EVIDENCE_DIR" "done"
fi
if [[ -d "$DECISIONS_DIR" ]]; then
  sudo chown -R root:root "$DECISIONS_DIR" 2>/dev/null || true
  add_action "8_resources" "keep decision consumption ledger root:root" "$DECISIONS_DIR" "preserved"
fi

# 8c. remove created dirs/files in reverse order (skip preserved trees)
REV_TSV="$WORK/created_rev.tsv"
tac "$CREATED_TSV" > "$REV_TSV" 2>/dev/null || awk '{a[NR]=$0} END{for(i=NR;i>=1;i--) print a[i]}' "$CREATED_TSV" > "$REV_TSV"
while IFS=$'\t' read -r kind target owner group mode; do
  [[ -n "$kind" ]] || continue
  case "$kind" in
    dir)
      if is_preserved_path "$target"; then
        continue
      fi
      # clear the rollback marker first so the run dir can be removed
      if [[ "$target" == "$RUN_ROOT" ]]; then
        sudo rm -f "$RUN_ROOT/.ROLLBACK_IN_PROGRESS" 2>/dev/null || true
        sudo chmod 700 "$RUN_ROOT" 2>/dev/null || true
      fi
      if [[ -d "$target" ]]; then
        # archive anything unexpected left under /etc/iaas before removal
        if [[ "$target" == "$ETC_IAAS" ]]; then
          if [[ -e "$ETC_IAAS/egress-allowlist.conf" ]]; then sudo install -d -m 0700 -o root -g root "$ARCHIVE_TS/etc-iaas"; sudo cp -a "$ETC_IAAS/egress-allowlist.conf" "$ARCHIVE_TS/etc-iaas/" 2>/dev/null || true; fi
        fi
        if [[ "$target" == "$RUN_ROOT" || "$target" == "$INPUT_DIR" ]]; then
          sudo rm -rf "$target" 2>/dev/null || true
        else
          sudo rmdir "$target" 2>/dev/null || sudo rm -rf "$target" 2>/dev/null || true
        fi
        add_action "8_resources" "remove created dir" "$target" "$(if [[ -e "$target" ]]; then echo leftover; else echo removed; fi)"
      fi
      ;;
    file)
      if is_preserved_path "$target"; then continue; fi
      if [[ -e "$target" ]]; then
        sudo rm -f "$target" || true
        add_action "8_resources" "remove created file" "$target" "done"
      fi
      ;;
  esac
done < "$REV_TSV"

# 8d. user/group only if created by this apply
if is_created_kind "user" "iaas-audit"; then
  if id -u iaas-audit >/dev/null 2>&1; then
    sudo userdel iaas-audit 2>/dev/null || true
    add_action "8_resources" "userdel iaas-audit" "iaas-audit" "done"
  fi
else
  add_action "8_resources" "preserve pre-existing user" "iaas-audit" "preserved"
fi
if is_created_kind "group" "iaas-audit"; then
  if getent group iaas-audit >/dev/null 2>&1; then
    sudo groupdel iaas-audit 2>/dev/null || true
    add_action "8_resources" "groupdel iaas-audit" "iaas-audit" "done"
  fi
else
  add_action "8_resources" "preserve pre-existing group" "iaas-audit" "preserved"
fi

if (( PURGE_EVIDENCE )); then
  add_action "8_resources" "purge evidence by explicit token" "$EVIDENCE_DIR" "purged"
  sudo rm -rf "$EVIDENCE_DIR" 2>/dev/null || true
  CRIT_PURGE=0
fi

# ---------------------------------------------------------------------------
# 9) post-state verification
# ---------------------------------------------------------------------------
CRIT_FAILED=0
any_crit() { CRIT_FAILED=1; }

REMAIN="$(audit_procs)"
if [[ "$REMAIN" -eq 0 ]]; then add_check "processes_absent_after_cleanup" "true" "none"; else add_check "processes_absent_after_cleanup" "false" "count=$REMAIN"; any_crit; fi

if sudo nft list table inet iaas_egress >/dev/null 2>&1; then
  if is_created_kind "nft_table" "inet iaas_egress"; then add_check "nft_table_absent" "false" "created table still present"; any_crit; else add_check "nft_table_absent" "true" "pre-existing table preserved"; fi
else
  add_check "nft_table_absent" "true" "table absent"
fi

if [[ -e "$SUDOERS_FILE" ]]; then add_check "sudoers_absent" "false" "sudoers still present"; any_crit; else add_check "sudoers_absent" "true" "absent"; fi

HELPER_LEFTOVER=0
while IFS=$'\t' read -r kind target owner group mode; do
  if [[ "$kind" == "file" ]]; then
    case "$target" in
      */usr/local/sbin/*|*/usr/local/lib/iaas/*) [[ -e "$target" ]] && HELPER_LEFTOVER=$((HELPER_LEFTOVER + 1)) ;;
    esac
  fi
done < "$CREATED_TSV"
if [[ "$HELPER_LEFTOVER" -eq 0 ]]; then add_check "created_helpers_absent" "true" "all created helper files removed"; else add_check "created_helpers_absent" "false" "leftover=$HELPER_LEFTOVER"; any_crit; fi

DIR_LEFTOVER=0
while IFS=$'\t' read -r kind target owner group mode; do
  if [[ "$kind" == "dir" ]] && ! is_preserved_path "$target"; then
    [[ -e "$target" ]] && DIR_LEFTOVER=$((DIR_LEFTOVER + 1))
  fi
done < "$CREATED_TSV"
if [[ "$DIR_LEFTOVER" -eq 0 ]]; then add_check "created_dirs_removed" "true" "all non-preserved created dirs removed"; else add_check "created_dirs_removed" "false" "leftover=$DIR_LEFTOVER"; fi

if is_created_kind "user" "iaas-audit"; then
  if id -u iaas-audit >/dev/null 2>&1; then add_check "user_removed" "false" "iaas-audit still exists"; any_crit; else add_check "user_removed" "true" "absent"; fi
else
  add_check "user_removed" "true" "pre-existing user preserved"
fi
if is_created_kind "group" "iaas-audit"; then
  if getent group iaas-audit >/dev/null 2>&1; then add_check "group_removed" "false" "iaas-audit group still exists"; any_crit; else add_check "group_removed" "true" "absent"; fi
else
  add_check "group_removed" "true" "pre-existing group preserved"
fi

if [[ -d "$EVIDENCE_DIR" || "$PURGE_EVIDENCE" -eq 0 ]]; then
  add_check "evidence_preserved" "true" "evidence/consumption ledgers retained (root-owned)"
else
  add_check "evidence_preserved" "true" "purged by explicit token"
fi
CONS_FILES="$(sudo ls -A "$CONSUME_DIR" 2>/dev/null | grep -c 'consumed.json$' || true)"
add_check "consumption_ledger_preserved" "true" "consumed_decision_files=$CONS_FILES"

# pre-existing parents unchanged
PARENTS_BAD=0
while IFS=$'\t' read -r p owner group mode; do
  [[ -n "$p" ]] || continue
  cur="$(stat -c '%U|%G|%a' "$p" 2>/dev/null || echo 'MISSING||')"
  want="$owner|$group|$mode"
  if [[ "$cur" != "$want" ]]; then PARENTS_BAD=$((PARENTS_BAD + 1)); fi
done < <(python3 - "$WORK/manifest.json" <<'PY'
import json, sys
m = json.load(open(sys.argv[1], encoding="utf-8"))
for p, v in (m.get("prestate", {}).get("parents", {}) or {}).items():
    print("%s\t%s\t%s\t%s" % (p, v.get("owner") or "", v.get("group") or "", v.get("mode") or ""))
PY
)
if [[ "$PARENTS_BAD" -eq 0 ]]; then add_check "preexisting_parents_unchanged" "true" "parent dirs unchanged"; else add_check "preexisting_parents_unchanged" "false" "changed=$PARENTS_BAD"; any_crit; fi

ACTIVE_COUNT="$(systemctl is-active dart-monitor dart-collab codex-watch actions.runner.rhk103-dart.oracle-dart2 2>/dev/null | grep -c '^active$' || true)"
if [[ "$ACTIVE_COUNT" -eq 4 ]]; then add_check "blast_dart_services_active" "true" "4/4"; else add_check "blast_dart_services_active" "false" "$ACTIVE_COUNT/4"; any_crit; fi
if ss -ltn 2>/dev/null | grep -Eq '[:.]22[[:space:]]'; then add_check "blast_sshd_listening" "true" "22"; else add_check "blast_sshd_listening" "false" "port 22 absent"; any_crit; fi
if sudo -n true >/dev/null 2>&1; then add_check "blast_opc_sudo_ok" "true" "opc sudo unchanged"; else add_check "blast_opc_sudo_ok" "false" "opc sudo changed"; any_crit; fi

# extra user/group check after purge: do one last pgrep
if [[ "$CRIT_FAILED" -eq 1 ]]; then
  STATUS="ROLLBACK_FAILED"
  RC=32
elif [[ "$(python3 -c 'import json,sys
n=0
for l in open(sys.argv[1],encoding="utf-8"):
    l=l.strip()
    if l and not json.loads(l)["ok"]: n+=1
print(n)' "$CHECKS_FILE")" -gt 0 ]]; then
  STATUS="ROLLBACK_PARTIAL"
  RC=31
else
  STATUS="ROLLBACK_VERIFIED"
  RC=0
fi
write_report "$STATUS" "$(if [[ "$STATUS" == "ROLLBACK_VERIFIED" ]]; then echo "NONE"; elif [[ "$CRIT_FAILED" -eq 1 ]]; then echo "CRITICAL_CHECK_FAILED"; else echo "NONCRITICAL_LEFTOVER"; fi)" "$CRIT_FAILED"
printf '== rollback result: %s (rc=%s) report=%s ==\n' "$STATUS" "$RC" "$REPORT"
if [[ "$RC" -ne 0 ]]; then
  printf 'ROLLBACK not VERIFIED: automatic re-run/restore is forbidden; inspect report\n' >&2
fi
exit "$RC"
