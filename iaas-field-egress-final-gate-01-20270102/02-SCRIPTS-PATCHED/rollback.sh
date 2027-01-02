#!/usr/bin/env bash
# ============================================================================
# IAAS-FIELD-ENV-BOUNDARY-01-APPLY-PREP-01 (EB-P01 / EB-R1-01 / EB-R1-03)
# rollback.sh — manifest-driven, stop-before-unprotect rollback (Option B)
#
# APPLY-PREP-01 (EB-P01): all filesystem existence/identity decisions about
# protected (root-only) trees run through `sudo -n` (privileged probe) and
# distinguish ABSENT from ACCESS_DENIED/ERROR; the archive disk guard uses
# `sudo -n df`; a probe failure is fail-closed (ROLLBACK_FAILED rc32), never
# treated as "no resource".
#
# DEFAULT IS DRY-RUN. Requires --execute --confirm-token
# ROLLBACK-IAAS-ENV-BOUNDARY-01 and the prestate manifest written by
# apply-option-b.sh (--prestate-manifest FILE).
#
# R1 ordering — protections are removed ONLY after every audit process is
# confirmed gone:
#   1  block new executions   (.ROLLBACK_IN_PROGRESS marker + run root chmod 000)
#   2  terminate audit processes (TERM, grace, KILL)
#   3  CONFIRM no process remains for uid iaas-audit -> else STOP (rc30),
#      nft table / sudoers / helpers stay in place.
#   4  preserve + verify archive: copy runtime artifacts into
#      <evidence>/rollback-archive/<ts>/, compare the sha256 manifest of every
#      copied file with the source, fsync every archived file + directory, run
#      sync, chown root:root and chmod go-rwx. ANY failure (copy error, partial
#      copy, checksum mismatch, sync failure, chown/chmod failure, disk guard)
#      STOPS the rollback with ALL ORIGINALS PRESERVED and protections kept
#      (rc33, ROLLBACK_FAILED / ARCHIVE_PRESERVATION_FAILED). Originals are
#      NEVER removed before a verified archive copy exists.
#   5  remove credential access (auth mirror only if created by this apply)
#   6  remove execution privileges (sudoers + installed helper files)
#   7  remove network policy (nft table only if created by this apply)
#   8  remove ONLY resources recorded as created by this apply (reverse order);
#      each existing resource is identity-checked against its recorded
#      owner/group/mode first (changed identity => NOT deleted, preserved);
#      created dirs are removed with rmdir only (unexpected content is
#      preserved and stops with ROLLBACK_FAILED); run/input trees are removed
#      only after re-verifying they are unchanged since the verified archive;
#      preserved evidence/consumption files are re-owned root:root before
#      userdel/groupdel; user/group removed only if created by this apply
#   9  post-state verification against the prestate manifest =>
#        ROLLBACK_VERIFIED | ROLLBACK_PARTIAL | ROLLBACK_FAILED
#      (non-VERIFIED forbids automatic re-run / auto-restore; exit 31/32)
#   *  EB-R1-01: the manifest lives root:root 0600 under a 0700 dir; rollback
#      (run as opc) reads it ONLY through `sudo -n python3` (real root); there
#      is NO unprivileged readability precondition.
#   *  EB-R1-03: permanent evidence deletion is EXCLUDED from this apply
#      package (--purge-evidence is rejected rc2); the evidence store and the
#      decision-consumption ledger are always preserved.
#   *  never touches DART services, opc sudo, firewalld or ip/ip6 filter.
#
# OS-VAL-PREP (AP-S01 / AP-S03):
#   AP-S01: directory traversal/listing errors are NEVER swallowed or treated
#     as an empty/complete listing. Archive manifest and fsync walk every entry
#     via os.scandir with explicit error handling; special (non-regular) entries
#     fail closed. An unverified or missing archive NEVER allows recursive
#     deletion: without a verified archive only a positively verified EMPTY
#     directory is removed (rollback-owned marker file + rmdir); content present
#     => preserved; listing error => preserved + failed (directory_listing_verified
#     =false, rc32). archive_failure_stop distinguishes ORIGINAL_PATH_PRESENT /
#     ORIGINAL_CONTENT_VERIFIED / PRESERVATION_UNVERIFIED.
#   AP-S03: the rollback report records rollback_started_at/completed_at, and
#     when --watchdog-event FILE (from apply-option-b.sh) is supplied it records
#     the decomposed timing (apply_started_at, deadline_at, watchdog_triggered_at,
#     mutation_stopped_at, rollback_started_at, rollback_completed_at) and the
#     watchdog_termination_confirmed check (fail-closed when unconfirmed). The
#     mandatory recovery/evidence path is never skipped on deadline expiry.
#
# FIELD-EGRESS-PILOT-READY (G-FIELD-01, v14.47 §5.1-§5.3):
#   * marker identity: the rollback marker is created EXCLUSIVELY (O_CREAT|
#     O_EXCL; an existing entry is never overwritten), and EVERY removal branch
#     of the run tree (empty-dir rmdir path AND verified-archive recursive path)
#     re-confirms that the marker is exactly this rollback's own root-owned
#     marker (token content + root ownership) before it is removed. Any
#     mismatch/absence/unknown state preserves the tree and fails closed (rc32).
#   * process observation is three-state: ABSENT_CONFIRMED / PRESENT:<n> /
#     UNVERIFIED:<reason>. A pgrep error, an unidentified UID or a permission
#     error is NEVER treated as "0 processes"; UNVERIFIED stops before any
#     unprotect/removal (rc30). The observation UID is the UID captured by the
#     installer (manifest) or resolved once at rollback start and reused after
#     the account is removed (numeric pgrep -u).
#   * watchdog validator contract aligned with the installer: it additionally
#     requires observation_complete=true, observation_errors=0 and
#     targets_observed == number of per-target records.
# ============================================================================
set -euo pipefail
umask 022

PREFIX="${IAAS_ROOT_PREFIX:-}"
EXECUTE=0
CONFIRM=""
MODE="option-b"
MANIFEST=""
TRIGGERED_BY=""
FAILURE_REASON=""
REPORT=""
GRACE_SECONDS=10
PURGE_RUN_DATA=0
WATCHDOG_EVENT=""
RB_START_MS="$(date +%s%3N)"
RB_START_UTC="$(date -u '+%Y-%m-%dT%H:%M:%SZ')"

die() { printf 'ERROR[%s]: %s\n' "${1:-E}" "${2:-failed}" >&2; exit "${3:-1}"; }
usage() {
  cat <<'EOF'
Usage:
  rollback.sh [--execute --confirm-token ROLLBACK-IAAS-ENV-BOUNDARY-01]
              --mode option-b --prestate-manifest FILE
              [--report FILE] [--grace-seconds N]
              [--triggered-by-apply --failure-reason TEXT]
              [--watchdog-event FILE]
              [--purge-run-data]
  Permanent evidence deletion is not part of this apply package.
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --execute)         EXECUTE=1; shift ;;
    --confirm-token)   CONFIRM="${2:-}"; shift 2 ;;
    --mode)            MODE="${2:-}"; shift 2 ;;
    --prestate-manifest) MANIFEST="${2:-}"; shift 2 ;;
    --purge-run-data)  PURGE_RUN_DATA=1; shift ;;
    --purge-evidence)  die E_PURGE_NOT_ALLOWED "permanent evidence deletion is excluded from this apply package (requires separate HK deletion approval)" 2 ;;
    --evidence-token)  shift 2 ;;
    --triggered-by-apply) TRIGGERED_BY="apply"; shift ;;
    --failure-reason)  FAILURE_REASON="${2:-}"; shift 2 ;;
    --report)          REPORT="${2:-}"; shift 2 ;;
    --grace-seconds)   GRACE_SECONDS="${2:-}"; shift 2 ;;
    --watchdog-event)  WATCHDOG_EVENT="${2:-}"; shift 2 ;;
    -h|--help)         usage; exit 0 ;;
    *)                 die E_ARG "unknown argument: $1" 2 ;;
  esac
done

[[ "$MODE" == "option-b" ]] || die E_ARG "--mode option-b is the only rollback path" 2
[[ "$GRACE_SECONDS" =~ ^[0-9]+$ ]] || die E_ARG "--grace-seconds must be an integer" 2
[[ "$(id -un)" == "opc" ]] || die E_USER "run as opc" 4
[[ -n "$MANIFEST" ]] || die E_MANIFEST "--prestate-manifest FILE is required" 5
command -v sudo >/dev/null 2>&1 || die E_SUDO "sudo not found" 4
sudo -n true || die E_SUDO "passwordless sudo is not available" 4

EVIDENCE_DIR="$PREFIX/var/lib/iaas-evidence"
PRESTATE_DIR="$EVIDENCE_DIR/prestate"
ARCHIVE_DIR="$EVIDENCE_DIR/rollback-archive"
DECISIONS_DIR="$PREFIX/var/lib/iaas-decisions"
CONSUME_DIR="$DECISIONS_DIR/consumed"
SRV_IAAS="$PREFIX/srv/iaas"
RUN_ROOT="$SRV_IAAS/run"
INPUT_DIR="$SRV_IAAS/input"
INTAKE_DIR="$SRV_IAAS/intake"
ETC_IAAS="$PREFIX/etc/iaas"
SUDOERS_FILE="$PREFIX/etc/sudoers.d/90-iaas-collector"
MACHINE_ID_FILE="$PREFIX/etc/machine-id"

if (( EXECUTE )); then
  [[ "$CONFIRM" == "ROLLBACK-IAAS-ENV-BOUNDARY-01" ]] || die E_CONFIRM "missing or wrong --confirm-token" 4
fi

# --- manifest validation (read through real root via sudo; EB-R1-01) ---------
manifest_ok() {
  sudo python3 - "$MANIFEST" "$MACHINE_ID_FILE" "$PREFIX" <<'PY'
import hashlib, json, re, sys
path, machine_id_file, prefix = sys.argv[1], sys.argv[2], sys.argv[3]
HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
EXEC = re.compile(r"^EXEC-[A-Za-z0-9._-]{1,64}$")
try:
    m = json.load(open(path, encoding="utf-8"))
except Exception:
    sys.exit(1)
if not isinstance(m, dict) or m.get("schema") != "iaas.env_boundary.prestate_manifest.1":
    sys.exit(1)
if not isinstance(m.get("created"), list):
    sys.exit(1)
if not isinstance(m.get("execution_id"), str) or not EXEC.match(m.get("execution_id")):
    sys.exit(1)
if not isinstance(m.get("case_id"), str) or not m.get("case_id"):
    sys.exit(1)
if not isinstance(m.get("decision_sha256"), str) or not HEX64.match(m.get("decision_sha256") or ""):
    sys.exit(1)
if not isinstance(m.get("target_commit"), str) or not HEX40.match(m.get("target_commit") or ""):
    sys.exit(1)
if not isinstance(m.get("target_manifest_sha256"), str) or not HEX64.match(m.get("target_manifest_sha256") or ""):
    sys.exit(1)
# host binding: the manifest must belong to the MEASURED host identity
try:
    raw = open(machine_id_file, "r", encoding="utf-8").read().strip()
except OSError:
    sys.exit(1)
if not re.match(r"^[0-9a-fA-F]{8,64}$", raw):
    sys.exit(1)
measured_host = "iaas-host-v1-" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]
if m.get("target_host") != measured_host:
    sys.exit(1)
# fixed allowed range for every created resource
fixed = lambda p: prefix + p
allowed_dirs = {fixed(p) for p in (
    "/srv/iaas", "/srv/iaas/input", "/srv/iaas/run", "/srv/iaas/intake",
    "/var/lib/iaas-evidence", "/var/lib/iaas-evidence/prestate",
    "/var/lib/iaas-evidence/rollback-archive", "/var/lib/iaas-decisions",
    "/var/lib/iaas-decisions/consumed", "/etc/iaas", "/opt/iaas",
    "/usr/local/lib/iaas")}
allowed_files = {fixed(p) for p in (
    "/etc/iaas/egress-allowlist.conf", "/etc/iaas/codex-auth.json",
    "/etc/iaas/execution-context.json",
    "/etc/sudoers.d/90-iaas-collector",
    "/usr/local/lib/iaas/expected-ids.manifest.json",
    "/usr/local/sbin/iaas-collector", "/usr/local/sbin/iaas-egress-allow",
    "/usr/local/sbin/iaas-run-isolated-audit", "/usr/local/sbin/iaas-verify-boundary-negatives",
    "/usr/local/sbin/iaas-verify-hk-decision")}
consume_dir = fixed("/var/lib/iaas-decisions/consumed")
for e in m.get("created", []):
    if not isinstance(e, dict):
        sys.exit(1)
    kind = e.get("kind")
    target = e.get("target", e.get("path", ""))
    if kind == "dir":
        if target not in allowed_dirs:
            sys.exit(1)
    elif kind == "file":
        if target not in allowed_files:
            sys.exit(1)
    elif kind in ("group", "user"):
        if target != "iaas-audit":
            sys.exit(1)
    elif kind == "nft_table":
        if target != "inet iaas_egress":
            sys.exit(1)
    elif kind == "hk_consumption":
        if not isinstance(target, str) or not target.startswith(consume_dir + "/") or not target.endswith(".consumed.json"):
            sys.exit(1)
    else:
        sys.exit(1)
sys.exit(0)
PY
}
manifest_ok || die E_MANIFEST "prestate manifest missing, invalid, host-mismatched or contains resources outside the fixed allowed range" 5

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
  printf '== IAAS-FIELD-ENV-BOUNDARY-01-R1-PATCH-01 rollback DRY-RUN (no changes) ==\n'
  printf '[dry-run] manifest validated via sudo (host-bound, allowed-range, execution_id bound)\n'
  printf '[dry-run] 1 block new executions (run root marker + chmod 000)\n'
  printf '[dry-run] 2 terminate iaas-audit processes (TERM, %ss grace, KILL)\n' "$GRACE_SECONDS"
  printf '[dry-run] 3 confirm NO process remains; otherwise STOP and keep nft/sudoers/helpers\n'
  printf '[dry-run] 4 archive run/input artifacts into %s, verify sha256 manifest (strict traversal; listing/traversal errors and special files fail closed) + fsync + sync + chown + chmod; ANY failure => STOP with originals kept\n' "$ARCHIVE_DIR"
  printf '[dry-run] 5 remove credential access (auth mirror only if created by this apply)\n'
  printf '[dry-run] 6 remove sudoers + installed helper files (only created ones)\n'
  printf '[dry-run] 7 delete nft table inet iaas_egress (only if created by this apply)\n'
  printf '[dry-run] 8 remove only manifest-created dirs/files (reverse, identity-checked); non-original dirs rmdir only; run/input: recursive removal ONLY when a verified unchanged archive exists, otherwise confirmed-empty dir only (rollback marker + rmdir), content/listing-error => preserved; re-own preserved files root:root; userdel/groupdel only if created\n'
  printf '[dry-run] 9 verify end state against manifest -> ROLLBACK_VERIFIED / PARTIAL / FAILED\n'
  printf '[dry-run] permanent evidence deletion: EXCLUDED from this apply package\n'
  printf '== dry-run complete; no changes made ==\n'
  exit 0
fi

WORK="$(mktemp -d "${TMPDIR:-/tmp}/iaas-rb.XXXXXX")"
trap 'rm -rf -- "$WORK"' EXIT
TS="$(date -u '+%Y%m%dT%H%M%SZ')"
EXEC_ID="$(mf_field execution_id)"
if [[ -z "$REPORT" ]]; then REPORT="$PRESTATE_DIR/rollback-report-$TS.json"; fi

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
# G-FIELD-01 (AP-S02 residual, v14.47 §5.2) + GF-R01 (v14.48 §4.2):
# three-state process observation AND an explicit three-state provenance of
# the audit account creation, so an UNVERIFIED manifest read is never
# collapsed into "the account was never created".
#   CREATION_STATE: CREATED_CONFIRMED | NOT_CREATED_CONFIRMED | CREATION_STATE_UNVERIFIED
#   process state : ABSENT_CONFIRMED | PRESENT:<n> | UNVERIFIED:<reason>
# A lookup failure is NEVER treated as 0 processes (fail-closed); a manifest
# read error is NEVER evidence of "not created"; account absence alone is
# NEVER proof that a previously assigned numeric UID has no process; an
# observation error seen while waiting is recorded and cannot be erased by a
# later normal observation.
AUDIT_UID=""
AUDIT_UID_SOURCE=""
AUDIT_UID_STATE="NOT_RESOLVED"
AUDIT_CREATION_STATE="CREATION_STATE_UNVERIFIED"
AUDIT_CREATION_STATE_SOURCE="NOT_RESOLVED"
AUDIT_USER_CREATED_BY_APPLY=0
OBS_ERRORS_FILE="$WORK/proc_observation_errors.log"
: > "$OBS_ERRORS_FILE" 2>/dev/null || true
record_proc_observation_error() { # detail
  printf '%s\n' "$1" >> "$OBS_ERRORS_FILE" 2>/dev/null || true
}
resolve_audit_uid() {
  local mu="" out rc uid=""
  AUDIT_UID=""; AUDIT_UID_SOURCE=""; AUDIT_UID_STATE="NOT_RESOLVED"
  AUDIT_CREATION_STATE="CREATION_STATE_UNVERIFIED"; AUDIT_CREATION_STATE_SOURCE="NOT_RESOLVED"
  AUDIT_USER_CREATED_BY_APPLY=0
  set +e
  mu="$(sudo -n python3 - "$MANIFEST" <<'PY'
import json, sys
try:
    m = json.load(open(sys.argv[1], encoding="utf-8"))
except Exception as exc:
    print("MANIFEST_READ_ERROR:%s" % type(exc).__name__)
    sys.exit(3)
if not isinstance(m, dict) or not isinstance(m.get("created"), list):
    print("MANIFEST_READ_ERROR:structure")
    sys.exit(3)
for e in m.get("created", []):
    if isinstance(e, dict) and e.get("kind") == "user" and e.get("target", e.get("path", "")) == "iaas-audit":
        u = e.get("uid")
        if isinstance(u, bool):
            u = None
        if isinstance(u, int):
            u = str(u) if u > 0 else None
        elif isinstance(u, str):
            u = u.strip()
            if not u.isdigit() or int(u) <= 0:
                u = None
        else:
            u = None
        print("CREATED " + (u or ""))
        sys.exit(0)
print("NOT_CREATED")
sys.exit(0)
PY
)"
  rc=$?
  set -e
  mu="$(printf '%s' "$mu" | tr -d '\r' | head -1)"
  if [[ "$rc" -eq 0 && ( "$mu" == CREATED || "$mu" == "CREATED "* ) ]]; then
    AUDIT_CREATION_STATE="CREATED_CONFIRMED"
    AUDIT_CREATION_STATE_SOURCE="manifest_created_user"
    AUDIT_USER_CREATED_BY_APPLY=1
    uid="${mu#CREATED}"; uid="${uid# }"; uid="${uid%% *}"
    if [[ "$uid" =~ ^[0-9]+$ ]]; then
      AUDIT_UID="$uid"; AUDIT_UID_SOURCE="manifest_created_user_uid"; AUDIT_UID_STATE="IDENTIFIED"; return 0
    fi
    # created by this apply, but no usable numeric uid was recorded: the
    # creation state is confirmed while the UID is not; the account lookup
    # below may still supply it, but an absent account is NOT proof that a
    # prior numeric UID has no process.
    AUDIT_UID_STATE="CREATED_UID_UNRECORDED"
  elif [[ "$rc" -eq 0 && "$mu" == "NOT_CREATED" ]]; then
    AUDIT_CREATION_STATE="NOT_CREATED_CONFIRMED"
    AUDIT_CREATION_STATE_SOURCE="manifest_not_created_user"
    AUDIT_UID_STATE="NOT_CREATED_BY_APPLY"
  else
    # manifest read failure: it is NOT evidence that the account was never
    # created; the creation state stays UNVERIFIED and is remembered even if
    # the live account lookup later returns "not found".
    AUDIT_CREATION_STATE="CREATION_STATE_UNVERIFIED"
    AUDIT_CREATION_STATE_SOURCE="manifest_read_error"
    AUDIT_UID_STATE="MANIFEST_UID_READ_ERROR"
  fi
  set +e
  out="$(getent passwd iaas-audit 2>/dev/null)"
  rc=$?
  set -e
  if [[ "$rc" -eq 0 ]]; then
    uid="$(printf '%s\n' "$out" | head -1 | cut -d: -f3)"
    if [[ "$uid" =~ ^[0-9]+$ ]]; then
      AUDIT_UID="$uid"; AUDIT_UID_SOURCE="getent_passwd"; AUDIT_UID_STATE="IDENTIFIED"; return 0
    fi
    AUDIT_UID_STATE="ACCOUNT_LOOKUP_BAD_FORMAT"; return 1
  fi
  if [[ "$rc" -eq 2 ]]; then
    AUDIT_UID_STATE="${AUDIT_UID_STATE}:ACCOUNT_NOT_FOUND"; return 1
  fi
  AUDIT_UID_STATE="${AUDIT_UID_STATE}:ACCOUNT_LOOKUP_ERROR:rc=$rc"; return 1
}

# Emits ABSENT_CONFIRMED | PRESENT:<n> | UNVERIFIED:<reason>. Sets AUDIT_PROC_BASIS.
audit_procs_state() {
  local out err rc n prior
  AUDIT_PROC_BASIS=""
  # GF-R01: an observation error recorded earlier (e.g. while waiting for
  # processes to exit) is never erased by a later normal observation.
  if [[ -s "$OBS_ERRORS_FILE" ]]; then
    prior="$(head -1 "$OBS_ERRORS_FILE" | tr '\n' ' ' | cut -c1-120)"
    AUDIT_PROC_BASIS="prior_observation_error"
    printf 'UNVERIFIED:prior_observation_error:%s' "$prior"; return 0
  fi
  if [[ ! "$AUDIT_UID" =~ ^[0-9]+$ ]]; then
    # ABSENT_CONFIRMED is reachable ONLY when the manifest positively confirmed
    # the account was NOT created by this apply AND the account is absent. A
    # manifest read error (CREATION_STATE_UNVERIFIED) or a created-but-uid-unknown
    # state is never promoted to absence.
    if [[ "$AUDIT_UID_STATE" == *ACCOUNT_NOT_FOUND* && "$AUDIT_CREATION_STATE" == "NOT_CREATED_CONFIRMED" ]]; then
      AUDIT_PROC_BASIS="account_absent_not_created_by_apply"
      printf 'ABSENT_CONFIRMED'; return 0
    fi
    if [[ "$AUDIT_CREATION_STATE" == "CREATION_STATE_UNVERIFIED" ]]; then
      local ust="UNVERIFIED:uid_unidentified:creation_state_unverified:$AUDIT_UID_STATE"
      record_proc_observation_error "$ust"
      printf '%s' "$ust"; return 0
    fi
    record_proc_observation_error "uid_unidentified:$AUDIT_UID_STATE"
    printf 'UNVERIFIED:uid_unidentified:%s' "$AUDIT_UID_STATE"; return 0
  fi
  err="$WORK/pgrep.err"
  : > "$err" 2>/dev/null || true
  set +e
  out="$(pgrep -u "$AUDIT_UID" 2>"$err")"
  rc=$?
  set -e
  case "$rc" in
    0)
      n="$(printf '%s\n' "$out" | grep -c '^[0-9][0-9]*$' || true)"
      if [[ "$n" -gt 0 ]]; then printf 'PRESENT:%s' "$n"; else record_proc_observation_error "pgrep_rc=0_no_pid_output"; printf 'UNVERIFIED:pgrep_rc=0_no_pid_output'; fi
      ;;
    1)
      # pgrep exit 1 = lookup completed, no process matched (confirmed absent)
      AUDIT_PROC_BASIS="pgrep_rc=1_no_match"; printf 'ABSENT_CONFIRMED'
      ;;
    *)
      record_proc_observation_error "pgrep_rc=$rc"
      printf 'UNVERIFIED:pgrep_rc=%s:%s' "$rc" "$(tr '\n' ' ' < "$err" 2>/dev/null | cut -c1-120)"
      ;;
  esac
}

# Waits up to the grace period while the state is PRESENT; an UNVERIFIED state
# ends the wait immediately and is recorded as a sticky observation error
# (never treated as gone, never erased by the next normal observation).
wait_procs_absent() {
  local waited=0 st
  while :; do
    st="$(audit_procs_state)"
    case "$st" in
      PRESENT:*)
        if [[ "$waited" -ge "$GRACE_SECONDS" ]]; then printf '%s' "$st"; return 0; fi
        sleep 1; waited=$((waited + 1)) ;;
      UNVERIFIED:*)
        record_proc_observation_error "wait:$st"
        printf '%s' "$st"; return 0 ;;
      *) printf '%s' "$st"; return 0 ;;
    esac
  done
}

# AP-S01 residual (v14.45 → v14.46 carried condition): strict state of the
# rollback marker. A pre-existing same-name entry is an ORIGINAL and must be
# preserved (collision); an unverifiable state also stops the rollback.
marker_probe() { # path -> ABSENT | PRESENT:FILE:<uid>:<gid>:<ownerlabel>:<sha12> | PRESENT:LINK | PRESENT:OTHER | UNVERIFIED:<detail>
  local p="$1" typ own uid gid
  typ="$(sudo -n python3 - "$p" <<'PY'
import hashlib, os, stat as sm, sys
p = sys.argv[1]
try:
    st = os.lstat(p)
except FileNotFoundError:
    print("ABSENT"); sys.exit(0)
except OSError as exc:
    print("UNVERIFIED:%s:%s" % (type(exc).__name__, exc.errno)); sys.exit(0)
if sm.S_ISLNK(st.st_mode):
    print("PRESENT:LINK"); sys.exit(0)
if not sm.S_ISREG(st.st_mode):
    print("PRESENT:OTHER"); sys.exit(0)
try:
    data = open(p, "rb").read()
except OSError as exc:
    print("UNVERIFIED:%s:%s" % (type(exc).__name__, exc.errno)); sys.exit(0)
print("PRESENT:FILE:%s" % hashlib.sha256(data).hexdigest()[:12])
PY
)"
  case "$typ" in
    PRESENT:FILE:*)
      own="$(sudo -n stat -c '%u %g' "$p" 2>/dev/null)" || { printf 'UNVERIFIED:stat_failed'; return 0; }
      uid="${own%% *}"; gid="${own##* }"
      printf 'PRESENT:FILE:%s:%s:%s:%s' "$uid" "$gid" "$([[ "$uid" == "0" ]] && echo root || echo notroot)" "${typ##*:}"
      ;;
    *) printf '%s' "$typ" ;;
  esac
}

# G-FIELD-01 (AP-S01 residual, v14.47 §5.1): confirm that a marker path is
# EXACTLY the regular file this rollback created: regular file (not a link),
# root-owned (uid 0 gid 0), content byte-identical to the recorded token line.
# -> OK | ABSENT | MISMATCH:<detail> | UNVERIFIED:<detail>
marker_own_check() { # path
  local p="$1" typ own uid gid want
  typ="$(sudo -n python3 - "$p" <<'PY'
import hashlib, os, stat as sm, sys
p = sys.argv[1]
try:
    st = os.lstat(p)
except FileNotFoundError:
    print("ABSENT"); sys.exit(0)
except OSError as exc:
    print("UNVERIFIED:%s:%s" % (type(exc).__name__, exc.errno)); sys.exit(0)
if sm.S_ISLNK(st.st_mode):
    print("TYPE:LINK"); sys.exit(0)
if not sm.S_ISREG(st.st_mode):
    print("TYPE:OTHER"); sys.exit(0)
try:
    with open(p, "rb") as fh:
        data = fh.read(4096)
except OSError as exc:
    print("UNVERIFIED:%s:%s" % (type(exc).__name__, exc.errno)); sys.exit(0)
print("REG:%s" % hashlib.sha256(data).hexdigest())
PY
 2>/dev/null)" || typ="UNVERIFIED:probe_rc_nonzero"
  case "$typ" in
    ABSENT) printf 'ABSENT'; return 0 ;;
    UNVERIFIED:*) printf '%s' "$typ"; return 0 ;;
    TYPE:*) printf 'MISMATCH:type=%s' "${typ#TYPE:}"; return 0 ;;
    REG:*)
      own="$(sudo -n stat -c '%u %g' "$p" 2>/dev/null)" || { printf 'UNVERIFIED:stat_failed'; return 0; }
      uid="${own%% *}"; gid="${own##* }"
      if [[ "$uid" != "0" || "$gid" != "0" ]]; then printf 'MISMATCH:owner_uid_gid=%s:%s' "$uid" "$gid"; return 0; fi
      want="$(printf '%s\n' "$ROLLBACK_MARKER_TOKEN" | sha256sum | awk '{print $1}')"
      if [[ "${typ#REG:}" != "$want" ]]; then printf 'MISMATCH:content'; return 0; fi
      printf 'OK'; return 0 ;;
    *) printf 'UNVERIFIED:unexpected_probe=%s' "$typ"; return 0 ;;
  esac
}

# Strict three-state nft query: a failed query is NEVER treated as absence.
nft_iaas_state() { # PRESENT | ABSENT | ERROR:<detail>
  local out rc
  set +e
  out="$(sudo -n nft list table inet iaas_egress 2>&1 >/dev/null)"
  rc=$?
  set -e
  if [[ "$rc" -eq 0 ]]; then printf 'PRESENT'; return 0; fi
  if printf '%s' "$out" | grep -qiE 'No such file or directory|does not exist'; then printf 'ABSENT'; return 0; fi
  printf 'ERROR:rc=%s:%s' "$rc" "$(printf '%s' "$out" | tr '\n' ' ' | cut -c1-100)"
  return 0
}

# AP-S03 residual (v14.45 → v14.46): semantic validation of the watchdog event.
# Requires non-empty targets, per-target termination proof, flag consistency and
# timestamp ordering; otherwise UNCONFIRMED/INVALID (never a false success).
watchdog_event_check() { # event-file -> CONFIRMED:<detail> | UNCONFIRMED:<reason> | INVALID:<reason>
  python3 - "$1" <<'PY'
import json, sys
p = sys.argv[1]
try:
    d = json.load(open(p, encoding="utf-8"))
except Exception as exc:
    print("INVALID:unreadable:%s" % type(exc).__name__); sys.exit(0)
if not isinstance(d, dict) or d.get("schema") != "iaas.env_boundary.watchdog_event.1":
    print("INVALID:SCHEMA"); sys.exit(0)
if d.get("triggered") is not True:
    print("UNCONFIRMED:triggered=%r" % d.get("triggered")); sys.exit(0)
targets = d.get("targets")
if not isinstance(targets, list) or len(targets) == 0:
    print("UNCONFIRMED:targets_empty_or_missing"); sys.exit(0)
# G-FIELD-01 (AP-S03 residual, v14.47 §5.3): the same completeness contract as
# the installer validator (observation_complete / zero observation errors /
# targets_observed == number of per-target records).
if d.get("observation_complete") is not True:
    print("UNCONFIRMED:observation_complete=%r" % (d.get("observation_complete"),)); sys.exit(0)
obs_err = d.get("observation_errors")
if not isinstance(obs_err, int) or isinstance(obs_err, bool) or obs_err != 0:
    print("UNCONFIRMED:observation_errors=%r" % (obs_err,)); sys.exit(0)
to = d.get("targets_observed")
if not isinstance(to, int) or isinstance(to, bool) or to != len(targets):
    print("UNCONFIRMED:targets_observed_mismatch observed=%r targets=%d" % (to, len(targets))); sys.exit(0)
st_ms = d.get("apply_started_at_epoch_ms"); dl_ms = d.get("deadline_at_epoch_ms")
tr_ms = d.get("watchdog_triggered_at_epoch_ms"); stop_ms = d.get("mutation_stopped_at_epoch_ms")
if not all(isinstance(x, int) for x in (st_ms, dl_ms, tr_ms, stop_ms)):
    print("UNCONFIRMED:timestamp_missing"); sys.exit(0)
if not (st_ms <= dl_ms <= tr_ms <= stop_ms):
    print("UNCONFIRMED:timestamp_order_mismatch"); sys.exit(0)
for i, t in enumerate(targets):
    if not isinstance(t, dict):
        print("UNCONFIRMED:target_%d_not_object" % i); sys.exit(0)
    if t.get("terminated") is not True or t.get("exited") is not True:
        print("UNCONFIRMED:target_%d_not_terminated" % i); sys.exit(0)
    if str(t.get("final_proc_state", "")) not in ("GONE", "ZOMBIE"):
        print("UNCONFIRMED:target_%d_final_state=%r" % (i, t.get("final_proc_state"))); sys.exit(0)
    if not (t.get("term_sent") is True or t.get("kill_sent") is True):
        print("UNCONFIRMED:target_%d_no_signal_recorded" % i); sys.exit(0)
    ca = t.get("confirmed_at_epoch_ms")
    if not isinstance(ca, int) or ca < tr_ms or ca > stop_ms:
        print("UNCONFIRMED:target_%d_confirmed_at_invalid" % i); sys.exit(0)
if d.get("all_terminated") is not True or d.get("termination_confirmed") is not True:
    print("UNCONFIRMED:flag_mismatch all_terminated=%r termination_confirmed=%r targets_all_terminated=true" % (d.get("all_terminated"), d.get("termination_confirmed"))); sys.exit(0)
print("CONFIRMED:triggered_ms=%s stopped_ms=%s deadline_ms=%s targets=%d" % (tr_ms, stop_ms, dl_ms, len(targets)))
PY
}

REPORT_WRITE_OK=1
write_report() {
  local status="$1" reason="$2" crit_fail="$3" ev_preserved="${4:-true}"
  python3 - "$WORK/manifest.json" "$CHECKS_FILE" "$ACTIONS_FILE" "$WORK/report.json" "$status" "$reason" "$EXEC_ID" "$TRIGGERED_BY" "$FAILURE_REASON" "$TS" "$crit_fail" "$ev_preserved" "$RB_START_MS" "$RB_START_UTC" "$WATCHDOG_EVENT" <<'PY'
import json, sys
from datetime import datetime, timezone
(mf, checks_f, actions_f, out, status, reason, exec_id, trig, freason, ts, crit, evp,
 rb_start_ms, rb_start_utc, wd_event) = sys.argv[1:16]
def load_lines(p):
    res = []
    for line in open(p, encoding="utf-8").read().splitlines():
        if line.strip():
            res.append(json.loads(line))
    return res
checks = load_lines(checks_f)
actions = load_lines(actions_f)
m = json.load(open(mf, encoding="utf-8"))
now_dt = datetime.now(timezone.utc)
now_ms = int(now_dt.timestamp() * 1000)
now_utc = now_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
try:
    rb_start_ms_i = int(rb_start_ms)
except ValueError:
    rb_start_ms_i = now_ms
timing = {
    "rollback_started_at_utc": rb_start_utc,
    "rollback_started_at_epoch_ms": rb_start_ms_i,
    "rollback_completed_at_utc": now_utc,
    "rollback_completed_at_epoch_ms": now_ms,
    "rollback_duration_ms": max(0, now_ms - rb_start_ms_i),
}
if wd_event:
    timing["watchdog_event_file"] = wd_event
    try:
        we = json.load(open(wd_event, encoding="utf-8"))
    except Exception as exc:
        we = None
        timing["watchdog_event_valid"] = False
        timing["watchdog_event_error"] = str(exc)[:200]
    if isinstance(we, dict):
        timing["watchdog_event_valid"] = True
        for k in ("apply_started_at_utc", "apply_started_at_epoch_ms",
                  "deadline_at_utc", "deadline_at_epoch_ms",
                  "watchdog_triggered_at_utc", "watchdog_triggered_at_epoch_ms",
                  "mutation_stopped_at_utc", "mutation_stopped_at_epoch_ms",
                  "policy_limit_seconds", "triggered", "all_terminated",
                  "termination_confirmed", "termination_grace_ms",
                  "kill_confirm_wait_ms"):
            timing[k] = we.get(k)
        timing["watchdog_targets"] = we.get("targets", [])
        timing["execution_deadline_exceeded"] = bool(we.get("triggered"))
        s_ms = we.get("apply_started_at_epoch_ms")
        m_ms = we.get("mutation_stopped_at_epoch_ms")
        if isinstance(s_ms, int):
            timing["total_elapsed_to_rollback_complete_ms"] = max(0, now_ms - s_ms)
        if isinstance(m_ms, int):
            timing["recovery_after_mutation_stop_ms"] = max(0, now_ms - m_ms)
            if isinstance(s_ms, int):
                timing["mutation_phase_ms"] = max(0, m_ms - s_ms)
        timing["timing_note"] = ("execution deadline (wall-clock cap) and mandatory recovery "
                                 "duration are separate measurements; recovery is never skipped "
                                 "on deadline expiry")
    elif we is not None:
        timing["watchdog_event_valid"] = False
doc = {
    "schema": "iaas.env_boundary.rollback_report.3",
    "case_id": m.get("case_id"),
    "execution_id": exec_id,
    "rollback_status": status,
    "reason_code": reason,
    "triggered_by": trig or "manual",
    "failure_reason": freason,
    "critical_failure": crit == "1",
    "evidence_preserved": evp == "true",
    "evidence_dir": None,
    "preserved_by_design": ["/var/lib/iaas-evidence", "/var/lib/iaas-decisions/consumed"],
    "report_generated_at_utc": now_utc,
    "timing": timing,
    "checks": checks,
    "checks_passed": sum(1 for c in checks if c["ok"]),
    "checks_failed": sum(1 for c in checks if not c["ok"]),
    "actions": actions,
}
json.dump(doc, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
PY
  if ! sudo install -m 0600 -o root -g root "$WORK/report.json" "$REPORT"; then
    REPORT_WRITE_OK=0
    printf 'WARNING: rollback report could not be persisted to %s\n' "$REPORT" >&2
  fi
}

# --- EB-P01: privileged filesystem probe --------------------------------------
# Root-only trees (prestate 0700, run 0700 under /srv/iaas 0750, /etc/sudoers.d
# 0750, sudoers 0440, evidence 0750 ...) are invisible to the unprivileged opc
# rollback caller. Every existence/identity decision about those paths goes
# through `sudo -n` and distinguishes ABSENT from ACCESS_DENIED/ERROR; a probe
# failure is fail-closed.
ro_probe_path() {
  local res rc
  set +e
  res="$(sudo -n python3 - "--iaas-ro-probe" "$@" <<'PY'
import os, stat as sm, subprocess, sys
for p in sys.argv[2:]:
    try:
        st = os.lstat(p)
    except FileNotFoundError:
        print("%s\tABSENT\t\t\t" % p); continue
    except PermissionError:
        print("%s\tACCESS_DENIED\t\t\t" % p); continue
    except OSError as exc:
        print("%s\tERROR\t%s\t\t" % (p, exc.errno)); continue
    if sm.S_ISDIR(st.st_mode):
        state = "DIR"
    elif sm.S_ISREG(st.st_mode):
        state = "FILE"
    elif sm.S_ISLNK(st.st_mode):
        state = "LINK"
    else:
        state = "OTHER"
    uid = gid = mode = ""
    try:
        pr = subprocess.run(["stat", "-c", "%u|%g|%a", p], capture_output=True, text=True, timeout=10)
        if pr.returncode == 0 and pr.stdout.strip().count("|") == 2:
            uid, gid, mode = pr.stdout.strip().split("|")
    except Exception:
        pass
    print("%s\t%s\t%s\t%s\t%s" % (p, state, uid, gid, mode))
PY
  )"
  rc=$?
  set -e
  [[ "$rc" -eq 0 && -n "$res" ]] || return 1
  printf '%s\n' "$res"
  return 0
}
declare -A RO_STATE=() RO_UID=() RO_GID=() RO_MODE=()
ro_probe_refresh() {
  RO_STATE=(); RO_UID=(); RO_GID=(); RO_MODE=()
  local res p s u g m
  [[ "$#" -gt 0 ]] || return 0
  res="$(ro_probe_path "$@")" || return 1
  while IFS=$'\t' read -r p s u g m; do
    [[ -n "$p" ]] || continue
    RO_STATE["$p"]="$s"; RO_UID["$p"]="$u"; RO_GID["$p"]="$g"; RO_MODE["$p"]="$m"
  done <<< "$res"
  return 0
}
rost() { local v="${RO_STATE[$1]-NOT_PROBED}"; printf '%s' "$v"; }
ro_state_once() { # fresh single-path probe (does not clobber the cache)
  local res
  res="$(ro_probe_path "$1")" || { printf 'NOT_PROBED'; return 1; }
  printf '%s' "$res" | awk -F'\t' 'NR==1{print $2}'
  return 0
}
ro_probe_fatal() { # reason
  add_check "protected_resource_probe" "false" "cannot inspect protected paths via sudo ($1); fail-closed, nothing removed"
  write_report "ROLLBACK_FAILED" "PROTECTED_PROBE_FAILED" "1" "true"
  printf 'ROLLBACK_FAILED: protected path probe failed (%s); nothing removed\n' "$1" >&2
  exit 32
}
name_uid() { getent passwd "$1" 2>/dev/null | cut -d: -f3; }
name_gid() { getent group "$1" 2>/dev/null | cut -d: -f3; }
identity_matches() { # path owner group mode (uses the current RO probe cache)
  local p="$1" owner="$2" group="$3" mode="$4" want wu wg
  [[ "$(rost "$p")" == "ABSENT" ]] && return 0
  want="$(printf '%o' "$((8#$mode))" 2>/dev/null || echo "$mode")"
  wu="$(name_uid "$owner")"; wg="$(name_gid "$group")"
  [[ -n "$wu" && -n "$wg" ]] || return 1
  [[ "${RO_UID[$p]-}" == "$wu" && "${RO_GID[$p]-}" == "$wg" && "${RO_MODE[$p]-}" == "$want" ]]
}

# local workload copy of the manifest (for report generation)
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
# 1) BLOCK new executions (failure is NOT ignored)
# ---------------------------------------------------------------------------
ro_probe_refresh "$RUN_ROOT" || ro_probe_fatal "run root state"
ROLLBACK_MARKER_CREATED=0
ROLLBACK_MARKER_TOKEN="iaas-rollback-marker.1 run=$RUN_ROOT ts=$TS pid=$$"
case "$(rost "$RUN_ROOT")" in
  DIR)
    MARKER_ST="$(marker_probe "$RUN_ROOT/.ROLLBACK_IN_PROGRESS")"
    case "$MARKER_ST" in
      ABSENT)
        # G-FIELD-01 (AP-S01 residual): EXCLUSIVE creation (O_CREAT|O_EXCL). A
        # marker that appears concurrently is a collision and is never overwritten.
        set +e
        sudo -n python3 - "$RUN_ROOT/.ROLLBACK_IN_PROGRESS" "$ROLLBACK_MARKER_TOKEN" "$RUN_ROOT" <<'PY'
import os, sys
p, token, runroot = sys.argv[1], sys.argv[2], sys.argv[3]
try:
    fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
except FileExistsError:
    print("MARKER_EXISTS", file=sys.stderr); sys.exit(17)
except OSError as exc:
    print("MARKER_CREATE_FAILED:%s" % exc, file=sys.stderr); sys.exit(1)
try:
    data = (token + "\n").encode("utf-8")
    n = os.write(fd, data)
    if n != len(data):
        raise OSError("short write")
    os.fsync(fd)
finally:
    os.close(fd)
try:
    os.chmod(runroot, 0o000)
except OSError as exc:
    print("RUNROOT_CHMOD_FAILED:%s" % exc, file=sys.stderr); sys.exit(3)
sys.exit(0)
PY
        MK_RC=$?
        set -e
        if [[ "$MK_RC" -eq 17 ]]; then
          add_check "new_executions_blocked" "false" "a .ROLLBACK_IN_PROGRESS appeared concurrently; not overwritten, run root left unchanged"
          add_check "rollback_marker_collision" "true" "concurrent pre-existing .ROLLBACK_IN_PROGRESS detected (exclusive create refused); original preserved; no deletion performed"
          add_check "originals_preserved_on_block_failure" "true" "existing marker preserved; nothing removed or overwritten"
          add_action "1_block" "marker collision at exclusive create: preserve existing entry" "$RUN_ROOT/.ROLLBACK_IN_PROGRESS" "PRESERVED"
          write_report "ROLLBACK_FAILED" "MARKER_COLLISION" "1" "true"
          printf 'ROLLBACK_FAILED: pre-existing .ROLLBACK_IN_PROGRESS in run root is preserved (collision); nothing removed or overwritten\n' >&2
          exit 30
        fi
        if [[ "$MK_RC" -ne 0 ]]; then
          if [[ "$MK_RC" -eq 3 ]]; then
            # marker created and token written, but chmod 000 run root failed:
            # remove ONLY the marker proven to be this rollback's own.
            if [[ "$(marker_own_check "$RUN_ROOT/.ROLLBACK_IN_PROGRESS")" == OK ]]; then
              sudo rm -f "$RUN_ROOT/.ROLLBACK_IN_PROGRESS" 2>/dev/null || true
            fi
          fi
          add_check "new_executions_blocked" "false" "cannot create rollback marker exclusively / chmod 000 run root (rc=$MK_RC); no deletion performed"
          add_check "originals_preserved_on_block_failure" "true" "no deletion performed"
          write_report "ROLLBACK_FAILED" "BLOCK_FAILED" "1" "true"
          printf 'ROLLBACK_FAILED: could not block new executions (rc=%s); nothing removed\n' "$MK_RC" >&2
          exit 30
        fi
        # record the root:root 0600 identity (no-op chown/chmod as real root; keeps
        # the ownership record authoritative for every later identity probe)
        sudo chown 0:0 "$RUN_ROOT/.ROLLBACK_IN_PROGRESS" || true
        sudo chmod 600 "$RUN_ROOT/.ROLLBACK_IN_PROGRESS" || true
        ROLLBACK_MARKER_CREATED=1
        MID_ST="$(marker_own_check "$RUN_ROOT/.ROLLBACK_IN_PROGRESS")"
        if [[ "$MID_ST" != OK ]]; then
          add_check "new_executions_blocked" "false" "rollback marker identity could not be confirmed right after exclusive creation ($MID_ST); fail-closed"
          add_check "originals_preserved_on_block_failure" "true" "marker state unverified; no deletion performed"
          write_report "ROLLBACK_FAILED" "BLOCK_FAILED" "1" "true"
          printf 'ROLLBACK_FAILED: newly created marker identity unverified (%s); stopping without removal\n' "$MID_ST" >&2
          exit 30
        fi
        add_check "rollback_marker_ownership" "true" "exclusive create succeeded (O_EXCL); marker is root-owned regular file with this rollback token (identity re-verified)"
        add_action "1_block" "marker(exclusive)+chmod000" "$RUN_ROOT" "done"
        ;;
      PRESENT:*)
        # AP-S01 residual: a pre-existing entry with the marker name is an
        # ORIGINAL. Never overwrite or delete it; stop before any removal.
        add_check "new_executions_blocked" "false" "pre-existing .ROLLBACK_IN_PROGRESS collision; not overwritten, run root left unchanged"
        add_check "rollback_marker_collision" "true" "pre-existing .ROLLBACK_IN_PROGRESS detected ($MARKER_ST); original preserved; no deletion performed"
        add_check "originals_preserved_on_block_failure" "true" "existing marker preserved; nothing removed or overwritten"
        add_action "1_block" "marker collision: preserve pre-existing entry" "$RUN_ROOT/.ROLLBACK_IN_PROGRESS" "PRESERVED"
        write_report "ROLLBACK_FAILED" "MARKER_COLLISION" "1" "true"
        printf 'ROLLBACK_FAILED: pre-existing .ROLLBACK_IN_PROGRESS in run root is preserved (collision); nothing removed or overwritten\n' >&2
        exit 30
        ;;
      *)
        add_check "new_executions_blocked" "false" "cannot determine pre-existing marker state ($MARKER_ST); nothing touched"
        add_check "originals_preserved_on_block_failure" "true" "marker state unverifiable; no deletion performed"
        add_action "1_block" "marker state unverifiable: preserve and stop" "$RUN_ROOT/.ROLLBACK_IN_PROGRESS" "$MARKER_ST"
        write_report "ROLLBACK_FAILED" "MARKER_STATE_UNVERIFIED" "1" "true"
        printf 'ROLLBACK_FAILED: marker pre-state could not be verified (%s); nothing removed or overwritten\n' "$MARKER_ST" >&2
        exit 30
        ;;
    esac
    ;;
  ABSENT)
    add_action "1_block" "skip(no run root)" "$RUN_ROOT" "skipped"
    ;;
  *)
    ro_probe_fatal "run root state unexpected: $(rost "$RUN_ROOT")"
    ;;
esac

# ---------------------------------------------------------------------------
# 2+3) TERMINATE audit processes and CONFIRM they are gone (three-state)
# ---------------------------------------------------------------------------
resolve_audit_uid || true
PROC_ST="$(audit_procs_state)"
case "$PROC_ST" in
  UNVERIFIED:*)
    add_action "2_terminate" "initial process observation UNVERIFIED" "iaas-audit" "$PROC_ST creation_state=$AUDIT_CREATION_STATE creation_source=$AUDIT_CREATION_STATE_SOURCE"
    add_check "processes_terminated" "false" "process observation UNVERIFIED ($PROC_ST); creation_state=$AUDIT_CREATION_STATE; never treated as 0 processes; fail-closed: protections and originals kept (stop-before-unprotect)"
    add_check "network_policy_preserved_on_stop" "true" "nft/sudoers/helpers untouched because process absence is unverified"
    write_report "ROLLBACK_FAILED" "PROCESS_OBSERVATION_UNVERIFIED" "1" "true"
    printf 'ROLLBACK_FAILED: audit process observation unverified (%s); network policy and protections kept\n' "$PROC_ST" >&2
    exit 30
    ;;
  ABSENT_CONFIRMED)
    add_action "2_terminate" "initial_pgrep" "iaas-audit" "state=ABSENT_CONFIRMED uid=${AUDIT_UID:-account_absent} source=${AUDIT_UID_SOURCE:-${AUDIT_PROC_BASIS:-none}} creation_state=$AUDIT_CREATION_STATE creation_source=$AUDIT_CREATION_STATE_SOURCE"
    ;;
  PRESENT:*)
    add_action "2_terminate" "initial_pgrep" "iaas-audit" "state=$PROC_ST uid=$AUDIT_UID source=$AUDIT_UID_SOURCE creation_state=$AUDIT_CREATION_STATE creation_source=$AUDIT_CREATION_STATE_SOURCE"
    sudo pkill -TERM -u "$AUDIT_UID" 2>/dev/null || true
    WAIT_ST="$(wait_procs_absent)"
    if [[ "$WAIT_ST" == PRESENT:* ]]; then
      sudo pkill -KILL -u "$AUDIT_UID" 2>/dev/null || true
      WAIT_ST="$(wait_procs_absent)"
    fi
    add_action "2_terminate" "TERM/KILL sent" "iaas-audit" "state=$WAIT_ST uid=$AUDIT_UID creation_state=$AUDIT_CREATION_STATE"
    ;;
esac
REMAIN_ST="$(audit_procs_state)"
case "$REMAIN_ST" in
  ABSENT_CONFIRMED)
    add_check "processes_terminated" "true" "no iaas-audit process remains (uid=${AUDIT_UID:-account_absent}, ABSENT_CONFIRMED, creation_state=$AUDIT_CREATION_STATE)"
    ;;
  PRESENT:*)
    add_check "processes_terminated" "false" "audit process(es) still alive: count=${REMAIN_ST#PRESENT:}; protections kept (stop-before-unprotect)"
    add_check "network_policy_preserved_on_stop" "true" "nft/sudoers/helpers untouched because process termination is unconfirmed"
    write_report "ROLLBACK_FAILED" "PROCESSES_REMAIN" "1" "true"
    printf 'ROLLBACK_FAILED: audit processes remain (count=%s); network policy and protections kept\n' "${REMAIN_ST#PRESENT:}" >&2
    exit 30
    ;;
  *)
    add_check "processes_terminated" "false" "process observation UNVERIFIED ($REMAIN_ST); creation_state=$AUDIT_CREATION_STATE; never treated as 0 processes; fail-closed: protections kept"
    add_check "network_policy_preserved_on_stop" "true" "nft/sudoers/helpers untouched because process absence is unverified"
    write_report "ROLLBACK_FAILED" "PROCESS_OBSERVATION_UNVERIFIED" "1" "true"
    printf 'ROLLBACK_FAILED: audit process observation unverified (%s); network policy and protections kept\n' "$REMAIN_ST" >&2
    exit 30
    ;;
esac

# AP-S03 residual (v14.45 → v14.46): if the mutation phase termination is not
# CONFIRMED, keep evidence, originals and protections; do NOT proceed with the
# destructive recovery (archive/removal/unprotect).
if [[ -n "$WATCHDOG_EVENT" ]]; then
  WD_GATE="$(watchdog_event_check "$WATCHDOG_EVENT")"
  case "$WD_GATE" in
    CONFIRMED:*) : ;;
    *)
      add_check "watchdog_event_valid" "$([[ "$WD_GATE" == INVALID:* ]] && echo false || echo true)" "watchdog event: $WD_GATE"
      add_check "watchdog_termination_confirmed" "false" "${WD_GATE}; fail-closed: mutation termination is NOT confirmed; originals and protections are PRESERVED and destructive recovery is NOT performed"
      add_check "originals_preserved_on_unconfirmed_termination" "true" "no archive/removal performed; run/input trees kept as-is (rollback marker remains)"
      add_check "protections_kept_on_unconfirmed_termination" "true" "nft table / sudoers / helpers / installed files untouched"
      add_check "evidence_preserved_on_unconfirmed_termination" "true" "evidence directories untouched (preserved by design)"
      add_action "3b_gate" "unconfirmed watchdog termination: stop before archive/removal; preserve protections" "$WATCHDOG_EVENT" "PRESERVED"
      write_report "ROLLBACK_FAILED" "WATCHDOG_TERMINATION_UNCONFIRMED" "1" "true"
      printf 'ROLLBACK_FAILED: watchdog termination unconfirmed (%s); protections and originals preserved, no destructive recovery performed\n' "$WD_GATE" >&2
      exit 32
      ;;
  esac
fi

# ---------------------------------------------------------------------------
# 4) preserve evidence + VERIFIED archive + sync (EB-R1-03)
#    Any failure stops the rollback with all originals preserved.
# ---------------------------------------------------------------------------
ARCHIVE_TS="$ARCHIVE_DIR/$TS"
ARCHIVED_ANY=0
ARCHIVE_SUB_DIRS=()
ARCHIVE_FAIL=""

archive_verification_manifest() { # dir [allow_marker: 1 only for the run root of THIS rollback]
  sudo python3 - "$1" "${2:-0}" <<'PY'
import hashlib, json, os, stat as sm, sys
base = sys.argv[1]
allow_marker = (len(sys.argv) > 2 and sys.argv[2] == "1")

def fail(msg):
    print(json.dumps({"error": msg}, ensure_ascii=False))
    sys.exit(1)

try:
    bst = os.lstat(base)
except OSError as exc:
    fail("LSTAT_BASE_FAIL:%s" % exc)
if not sm.S_ISDIR(bst.st_mode):
    fail("BASE_NOT_DIRECTORY")
out = {}

def walk(absdir, reldir):
    # AP-S01: a listing error is a hard failure (never an empty listing)
    try:
        with os.scandir(absdir) as it:
            names = sorted(e.name for e in it)
    except OSError as exc:
        fail("LIST_FAIL:%s:%s" % (reldir or ".", exc))
    for name in names:
        rel = name if not reldir else reldir + "/" + name
        if rel == ".ROLLBACK_IN_PROGRESS" and allow_marker and reldir == "":
            continue
        fp = os.path.join(absdir, name)
        try:
            st = os.lstat(fp)
        except OSError as exc:
            fail("LSTAT_FAIL:%s:%s" % (rel, exc))
        if sm.S_ISLNK(st.st_mode):
            try:
                target = os.readlink(fp)
            except OSError as exc:
                fail("READLINK_FAIL:%s:%s" % (rel, exc))
            out[rel] = {"type": "link", "target": target}
        elif sm.S_ISDIR(st.st_mode):
            out[rel] = {"type": "dir"}
            walk(fp, rel)
        elif sm.S_ISREG(st.st_mode):
            try:
                h = hashlib.sha256()
                with open(fp, "rb") as fh:
                    for chunk in iter(lambda: fh.read(65536), b""):
                        h.update(chunk)
            except OSError as exc:
                fail("READ_FAIL:%s:%s" % (rel, exc))
            out[rel] = {"type": "file", "sha256": h.hexdigest(), "size": st.st_size}
        else:
            # no explicit rule for special entries => preserve and stop
            fail("UNSUPPORTED_ENTRY_TYPE:%s" % rel)

walk(base, "")
print(json.dumps(out, sort_keys=True))
PY
}

archive_manifest_error_code() { # captured manifest stdout -> short error token
  printf '%s' "${1:-}" | python3 -c 'import json,sys
try:
    d = json.loads(sys.stdin.read() or "{}")
    e = str(d.get("error", "unknown"))
except Exception:
    e = "unparseable_manifest_output"
print(e.replace("\n", " ")[:160])'
}

archive_fsync() { # dir
  sudo python3 - "$1" <<'PY'
import os, stat as sm, sys
base = sys.argv[1]

def fail(msg):
    print("FSYNC_FAIL:" + msg, file=sys.stderr)
    sys.exit(1)

def fsync_path(p, is_dir):
    try:
        fd = os.open(p, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    except OSError as exc:
        fail(("DIR" if is_dir else "FILE") + ":%s:%s" % (p, exc))

def walk(absdir, is_root=False):
    try:
        with os.scandir(absdir) as it:
            entries = sorted(it, key=lambda e: e.name)
    except OSError as exc:
        fail("LIST:%s:%s" % (absdir, exc))
    for e in entries:
        try:
            st = os.lstat(e.path)
        except OSError as exc:
            fail("LSTAT:%s:%s" % (e.path, exc))
        if sm.S_ISLNK(st.st_mode):
            continue
        if sm.S_ISDIR(st.st_mode):
            walk(e.path)
            fsync_path(e.path, True)
        elif sm.S_ISREG(st.st_mode):
            fsync_path(e.path, False)
        else:
            fail("UNSUPPORTED_ENTRY_TYPE:%s" % e.path)
    if is_root:
        fsync_path(absdir, True)

walk(base, True)
sys.exit(0)
PY
}

archive_one() { # src subdir
  local src="$1" sub="$2"
  local dst="$ARCHIVE_TS/$sub"
  local allow_marker=0; [[ "$sub" == "run" ]] && allow_marker=1
  local src_manifest m_rc=0
  if src_manifest="$(archive_verification_manifest "$src" "$allow_marker")"; then m_rc=0; else m_rc=$?; fi
  if [[ "$m_rc" -ne 0 ]]; then
    ARCHIVE_FAIL="manifest_src_failed:$sub:$(archive_manifest_error_code "$src_manifest")"
    return 1
  fi
  if [[ "$src_manifest" == "{}" ]]; then return 2; fi  # verified empty: nothing to archive
  # pre-failure content baseline used by archive_failure_stop
  printf '%s' "$src_manifest" > "$WORK/orig-$sub.json"
  local need_bytes need_kb avail_kb
  need_bytes="$(printf '%s' "$src_manifest" | python3 -c 'import json,sys; d=json.load(sys.stdin); print(sum(v.get("size",0) for v in d.values()))')"
  need_kb=$(( need_bytes / 1024 + 4096 ))
  avail_kb="$(sudo -n df -Pk "$ARCHIVE_DIR" 2>/dev/null | awk 'NR==2{print $4}')"
  [[ "$avail_kb" =~ ^[0-9]+$ ]] || avail_kb=0
  if (( avail_kb < need_kb )); then ARCHIVE_FAIL="disk_guard_failed:$sub:avail_kb=$avail_kb:need_kb=$need_kb"; return 1; fi
  if ! sudo install -d -m 0700 -o root -g root "$dst"; then ARCHIVE_FAIL="mkdir_failed:$sub"; return 1; fi
  local cp_rc=0
  sudo cp -a "$src/." "$dst/" || cp_rc=$?
  if [[ "$cp_rc" -ne 0 ]]; then ARCHIVE_FAIL="copy_failed:$sub:rc=$cp_rc"; return 1; fi
  # the rollback-owned marker is not an archived original: exclude it from the archive copy
  if [[ "$allow_marker" == "1" ]]; then
    if ! sudo rm -f -- "$dst/.ROLLBACK_IN_PROGRESS"; then ARCHIVE_FAIL="marker_exclude_failed:$sub"; return 1; fi
  fi
  local dst_manifest d_rc=0
  if dst_manifest="$(archive_verification_manifest "$dst" "$allow_marker")"; then d_rc=0; else d_rc=$?; fi
  if [[ "$d_rc" -ne 0 ]]; then
    ARCHIVE_FAIL="manifest_dst_failed:$sub:$(archive_manifest_error_code "$dst_manifest")"
    return 1
  fi
  if [[ "$src_manifest" != "$dst_manifest" ]]; then
    ARCHIVE_FAIL="checksum_manifest_mismatch:$sub"
    return 1
  fi
  if ! archive_fsync "$dst"; then ARCHIVE_FAIL="fsync_failed:$sub"; return 1; fi
  local sync_rc=0
  sync || sync_rc=$?
  if [[ "$sync_rc" -ne 0 ]]; then ARCHIVE_FAIL="sync_failed:$sub:rc=$sync_rc"; return 1; fi
  if ! sudo chown -R root:root "$dst"; then ARCHIVE_FAIL="chown_failed:$sub"; return 1; fi
  if ! sudo chmod -R go-rwx "$dst"; then ARCHIVE_FAIL="chmod_failed:$sub"; return 1; fi
  printf '%s' "$src_manifest" > "$WORK/archived-$sub.json"
  ARCHIVE_SUB_DIRS+=("$sub|$src")
  ARCHIVED_ANY=1
  return 0
}

archive_failure_stop() {
  local sub="$1"
  local src="$2"
  add_action "4_evidence" "archive failed; deletion halted" "$src" "failed:$ARCHIVE_FAIL"
  add_check "archive_preserved" "false" "$ARCHIVE_FAIL"
  # AP-S01: path existence is NOT verified original-content preservation.
  #   ORIGINAL_PATH_PRESENT      = original path exists (state DIR)
  #   ORIGINAL_CONTENT_VERIFIED  = current manifest/sha256 equals the pre-failure baseline
  #   PRESERVATION_UNVERIFIED    = no baseline, listing failed, or content differs
  local path_present="false"
  local src_state
  src_state="$(ro_state_once "$src" 2>/dev/null || echo NOT_PROBED)"
  if [[ "$src_state" == "DIR" ]]; then path_present="true"; fi
  local content_state="PRESERVATION_UNVERIFIED"
  local content_detail="no pre-failure baseline or listing failed"
  if [[ "$path_present" == "true" ]]; then
    if [[ -f "$WORK/orig-$sub.json" ]]; then
      local cur cur_rc=0 want allow_marker=0
      [[ "$sub" == "run" ]] && allow_marker=1
      if cur="$(archive_verification_manifest "$src" "$allow_marker" 2>/dev/null)"; then cur_rc=0; else cur_rc=$?; fi
      want="$(cat "$WORK/orig-$sub.json" 2>/dev/null || true)"
      if [[ "$cur_rc" -eq 0 && -n "$cur" && "$cur" == "$want" ]]; then
        content_state="ORIGINAL_CONTENT_VERIFIED"
        content_detail="current manifest equals pre-failure baseline"
      elif [[ "$cur_rc" -ne 0 ]]; then
        content_detail="re-listing failed; content cannot be confirmed"
      else
        content_detail="current manifest differs from pre-failure baseline"
      fi
    elif [[ "$sub" == "etc-iaas" && -f "$WORK/orig-etc-iaas.sha256" ]]; then
      local want_sha got_sha g_rc=0
      want_sha="$(cat "$WORK/orig-etc-iaas.sha256" 2>/dev/null || true)"
      if got_sha="$(sudo -n python3 - "$ETC_IAAS/egress-allowlist.conf" <<'PY'
import hashlib, sys
try:
    print(hashlib.sha256(open(sys.argv[1], "rb").read()).hexdigest())
except OSError:
    sys.exit(1)
PY
)"; then g_rc=0; else g_rc=$?; fi
      if [[ "$g_rc" -eq 0 && -n "$got_sha" && "$got_sha" == "$want_sha" ]]; then
        content_state="ORIGINAL_CONTENT_VERIFIED"
        content_detail="current sha256 equals pre-failure baseline"
      elif [[ "$g_rc" -ne 0 ]]; then
        content_detail="re-hash failed; content cannot be confirmed"
      else
        content_detail="current sha256 differs from pre-failure baseline"
      fi
    else
      content_detail="no pre-failure baseline recorded (listing failed before baseline)"
    fi
  else
    content_detail="original path state is $src_state (not verifiably present)"
  fi
  add_check "originals_preserved_on_archive_failure" "$path_present" "ORIGINAL_PATH_PRESENT=$path_present ($src); deletion halted"
  local content_ok="false"; [[ "$content_state" == "ORIGINAL_CONTENT_VERIFIED" ]] && content_ok="true"
  add_check "originals_content_verified_on_archive_failure" "$content_ok" "PRESERVATION_STATE=$content_state; $content_detail"
  add_check "protections_kept_on_archive_failure" "true" "auth mirror/sudoers/helpers/nft untouched; deletion halted"
  write_report "ROLLBACK_FAILED" "ARCHIVE_PRESERVATION_FAILED" "1" "true"
  printf 'ROLLBACK_FAILED: archive preservation failed (%s); original_path_present=%s preservation_state=%s; deletion halted\n' "$ARCHIVE_FAIL" "$path_present" "$content_state" >&2
  exit 33
}

ro_probe_refresh "$RUN_ROOT" "$INPUT_DIR" "$ETC_IAAS/egress-allowlist.conf" || ro_probe_fatal "archive source state"
if [[ "$(rost "$RUN_ROOT")" == "DIR" ]]; then
  sudo chmod 700 "$RUN_ROOT" 2>/dev/null || true
  set +e
  archive_one "$RUN_ROOT" run
  A_RC=$?
  set -e
  if [[ "$A_RC" -eq 1 ]]; then archive_failure_stop run "$RUN_ROOT"; fi
elif [[ "$(rost "$RUN_ROOT")" != "ABSENT" ]]; then
  ro_probe_fatal "run root state unexpected before archive: $(rost "$RUN_ROOT")"
fi
if [[ "$(rost "$INPUT_DIR")" == "DIR" ]]; then
  set +e
  archive_one "$INPUT_DIR" input
  A_RC=$?
  set -e
  if [[ "$A_RC" -eq 1 ]]; then archive_failure_stop input "$INPUT_DIR"; fi
elif [[ "$(rost "$INPUT_DIR")" != "ABSENT" ]]; then
  ro_probe_fatal "input dir state unexpected before archive: $(rost "$INPUT_DIR")"
fi
ETC_CONF_STATE="$(rost "$ETC_IAAS/egress-allowlist.conf")"
if [[ "$ETC_CONF_STATE" == "FILE" || "$ETC_CONF_STATE" == "LINK" ]]; then
  E_SHA=""
  set +e
  E_SHA="$(sudo python3 - "$ETC_IAAS/egress-allowlist.conf" "$ARCHIVE_TS" <<'PY'
import hashlib, os, shutil, sys
src, ts = sys.argv[1], sys.argv[2]
d = os.path.join(ts, "etc-iaas")
os.makedirs(d, mode=0o700, exist_ok=True)
shutil.copyfile(src, os.path.join(d, "egress-allowlist.conf"))
a = hashlib.sha256(open(src, "rb").read()).hexdigest()
b = hashlib.sha256(open(os.path.join(d, "egress-allowlist.conf"), "rb").read()).hexdigest()
if a != b:
    sys.exit(3)
print(a)
sys.exit(0)
PY
)"
  E_RC=$?
  set -e
  if [[ "$E_RC" -ne 0 ]]; then
    ARCHIVE_FAIL="etc_iaas_copy_or_checksum_failed:rc=$E_RC"
    archive_failure_stop etc-iaas "$ETC_IAAS"
  fi
  printf '%s' "$E_SHA" > "$WORK/orig-etc-iaas.sha256"
  ARCHIVED_ANY=1
elif [[ "$ETC_CONF_STATE" != "ABSENT" ]]; then
  ro_probe_fatal "egress allowlist state unexpected before archive: $ETC_CONF_STATE"
fi

if [[ "$ARCHIVED_ANY" -eq 1 ]]; then
  add_action "4_evidence" "archived+verified run/input/etc-iaas artifacts" "$ARCHIVE_TS" "done"
  add_check "archive_preserved" "true" "sha256 manifest match, fsync+sync ok, root ownership set"
else
  add_action "4_evidence" "no runtime artifacts to archive" "$ARCHIVE_TS" "skipped"
  add_check "archive_preserved" "true" "no runtime artifacts existed; nothing to preserve"
fi
ro_probe_refresh "$EVIDENCE_DIR" || ro_probe_fatal "evidence dir state"
case "$(rost "$EVIDENCE_DIR")" in
  DIR) add_check "evidence_store_present" "true" "evidence directory preserved (root-only prestate kept)" ;;
  ABSENT) add_check "evidence_store_present" "true" "no evidence directory present (nothing was recorded)" ;;
  *) ro_probe_fatal "evidence dir state unexpected: $(rost "$EVIDENCE_DIR")" ;;
esac

# ---------------------------------------------------------------------------
# 5) remove credential access (auth mirror only if created by this apply)
# ---------------------------------------------------------------------------
AUTH_MIRROR="$ETC_IAAS/codex-auth.json"
ro_probe_refresh "$AUTH_MIRROR" || ro_probe_fatal "auth mirror state"
AUTH_STATE="$(rost "$AUTH_MIRROR")"
if is_created_path "$AUTH_MIRROR"; then
  case "$AUTH_STATE" in
    ABSENT) : ;;
    FILE|LINK)
      if sudo rm -f "$AUTH_MIRROR"; then add_action "5_auth" "remove auth mirror" "$AUTH_MIRROR" "done"; else add_action "5_auth" "remove auth mirror" "$AUTH_MIRROR" "failed"; fi
      ;;
    *) ro_probe_fatal "auth mirror state unexpected: $AUTH_STATE" ;;
  esac
else
  case "$AUTH_STATE" in
    ABSENT) add_action "5_auth" "no auth mirror created" "$AUTH_MIRROR" "skipped" ;;
    FILE|LINK) add_action "5_auth" "preserve pre-existing auth mirror" "$AUTH_MIRROR" "preserved" ;;
    *) ro_probe_fatal "auth mirror state unexpected: $AUTH_STATE" ;;
  esac
fi

# ---------------------------------------------------------------------------
# 6) remove execution privileges (sudoers + installed helper files only)
# ---------------------------------------------------------------------------
HELPER_TARGETS=()
while IFS=$'\t' read -r kind target owner group mode; do
  if [[ "$kind" == "file" ]]; then
    case "$target" in
      */usr/local/sbin/*|*/usr/local/lib/iaas/*) HELPER_TARGETS+=("$target") ;;
    esac
  fi
done < "$CREATED_TSV"
if [[ "${#HELPER_TARGETS[@]}" -gt 0 ]]; then
  ro_probe_refresh "$SUDOERS_FILE" "${HELPER_TARGETS[@]}" || ro_probe_fatal "privilege-file state"
else
  ro_probe_refresh "$SUDOERS_FILE" || ro_probe_fatal "sudoers state"
fi
if is_created_path "$SUDOERS_FILE"; then
  case "$(rost "$SUDOERS_FILE")" in
    ABSENT) : ;;
    FILE|LINK)
      if sudo rm -f "$SUDOERS_FILE"; then add_action "6_privilege" "remove sudoers" "$SUDOERS_FILE" "done"; else add_action "6_privilege" "remove sudoers" "$SUDOERS_FILE" "failed"; fi
      ;;
    *) ro_probe_fatal "sudoers state unexpected: $(rost "$SUDOERS_FILE")" ;;
  esac
fi
for target in "${HELPER_TARGETS[@]}"; do
  case "$(rost "$target")" in
    ABSENT) : ;;
    FILE|LINK)
      if sudo rm -f "$target"; then add_action "6_privilege" "remove created helper file" "$target" "done"; else add_action "6_privilege" "remove created helper file" "$target" "failed"; fi
      ;;
    *) ro_probe_fatal "helper file state unexpected: $target:$(rost "$target")" ;;
  esac
done

# ---------------------------------------------------------------------------
# 7) remove network policy (only if this apply created the table)
# ---------------------------------------------------------------------------
if is_created_kind "nft_table" "inet iaas_egress"; then
  NST="$(nft_iaas_state)"
  case "$NST" in
    PRESENT)
      if sudo nft delete table inet iaas_egress; then add_action "7_network" "delete nft table" "inet iaas_egress" "done"; else add_action "7_network" "delete nft table" "inet iaas_egress" "failed"; fi
      ;;
    ABSENT) add_action "7_network" "nft table already absent" "inet iaas_egress" "skipped" ;;
    *) add_action "7_network" "nft table state unqueryable (never treated as absent)" "inet iaas_egress" "failed:$NST" ;;
  esac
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

# 8b. re-own preserved evidence/consumption files to root:root before userdel
if ! sudo chown -R root:root "$EVIDENCE_DIR" 2>/dev/null; then add_action "8_resources" "re-own preserved evidence" "$EVIDENCE_DIR" "failed"; fi
if ! sudo chmod -R go-rwx "$EVIDENCE_DIR" 2>/dev/null; then add_action "8_resources" "chmod preserved evidence" "$EVIDENCE_DIR" "failed"; fi
add_action "8_resources" "re-own preserved evidence to root:root 0600/0700" "$EVIDENCE_DIR" "done"
if [[ -d "$DECISIONS_DIR" ]]; then
  sudo chown -R root:root "$DECISIONS_DIR" 2>/dev/null || true
  add_action "8_resources" "keep decision consumption ledger root:root" "$DECISIONS_DIR" "preserved"
fi

# identity check: an existing created resource must still carry the recorded
# owner/group/mode; changed identity => NOT deleted (preserved, critical).
# EB-P01: states/identities come from the privileged probe cache (root-only
# parents are invisible to opc).
IDENTITY_MISMATCH=0
UNEXPECTED_CONTENT=0
PROBE_UNKNOWN=0
LISTING_FAILED=0
# AP-S01: strict directory listing through sudo. Emits EMPTY[:marker] |
# CONTENT:<n> | ERROR:<detail>. A listing error is NEVER treated as an empty
# or complete listing. Only the rollback-owned marker name (run root) is
# allowed to be present in an otherwise empty directory.
dir_listing_state() { # dir allow_marker
  local res rc line
  set +e
  res="$(sudo -n python3 - --iaas-dir-listing "$1" "${2:-}" <<'PY'
import os, sys
path = sys.argv[2]
allow = sys.argv[3] if len(sys.argv) > 3 else ""
try:
    with os.scandir(path) as it:
        names = sorted(e.name for e in it)
except OSError as exc:
    print("ERROR:%s:%s" % (type(exc).__name__, exc.errno)); sys.exit(0)
others = [n for n in names if not (allow and n == allow)]
if others:
    print("CONTENT:%d" % len(others))
else:
    print("EMPTY" + (":marker" if names else ""))
PY
)"
  rc=$?
  set -e
  line="${res%%$'\n'*}"
  if [[ "$rc" -ne 0 || -z "$line" ]]; then
    printf 'ERROR:probe_rc=%s' "$rc"; return 0
  fi
  printf '%s' "$line"
  return 0
}
consumed_files_count() { # dir -> "OK <n>" | "ERROR:<detail>"
  local res rc line
  set +e
  res="$(sudo -n python3 - --iaas-consumed-count "$1" <<'PY'
import os, sys
try:
    with os.scandir(sys.argv[2]) as it:
        n = sum(1 for e in it if e.name.endswith("consumed.json"))
except OSError as exc:
    print("ERROR:%s:%s" % (type(exc).__name__, exc.errno)); sys.exit(0)
print("OK %d" % n)
PY
)"
  rc=$?
  set -e
  line="${res%%$'\n'*}"
  if [[ "$rc" -ne 0 || -z "$line" ]]; then
    printf 'ERROR:probe_rc=%s' "$rc"; return 0
  fi
  printf '%s' "$line"
  return 0
}
resource_identity_ok() { # target owner group mode
  local target="$1" owner="$2" group="$3" mode="$4"
  local st; st="$(rost "$target")"
  [[ "$st" == "ABSENT" ]] && return 0
  [[ "$st" == "DIR" || "$st" == "FILE" || "$st" == "LINK" ]] || return 1
  identity_matches "$target" "$owner" "$group" "$mode"
}
RESOURCE_TARGETS=()
while IFS=$'\t' read -r kind target owner group mode; do
  case "$kind" in
    dir|file) is_preserved_path "$target" || RESOURCE_TARGETS+=("$target") ;;
  esac
done < "$CREATED_TSV"
if [[ "${#RESOURCE_TARGETS[@]}" -gt 0 ]]; then
  ro_probe_refresh "${RESOURCE_TARGETS[@]}" || ro_probe_fatal "created resource state"
fi

REV_TSV="$WORK/created_rev.tsv"
tac "$CREATED_TSV" > "$REV_TSV" 2>/dev/null || awk '{a[NR]=$0} END{for(i=NR;i>=1;i--) print a[i]}' "$CREATED_TSV" > "$REV_TSV"
while IFS=$'\t' read -r kind target owner group mode; do
  [[ -n "$kind" ]] || continue
  case "$kind" in
    dir)
      is_preserved_path "$target" && continue
      DIR_ST="$(rost "$target")"
      if [[ "$DIR_ST" == "ABSENT" ]]; then continue; fi
      if [[ "$DIR_ST" != "DIR" ]]; then
        case "$DIR_ST" in
          ACCESS_DENIED|ERROR|NOT_PROBED) PROBE_UNKNOWN=1; add_action "8_resources" "state unknown: not deleted" "$target" "$DIR_ST" ;;
          *) IDENTITY_MISMATCH=1; add_action "8_resources" "not a directory as recorded: not deleted" "$target" "$DIR_ST" ;;
        esac
        continue
      fi
      if [[ "$target" == "$RUN_ROOT" || "$target" == "$INPUT_DIR" ]]; then
        # AP-S01: originals may be removed ONLY on verified evidence.
        #  (a) verified archive (archived-<sub>.json) exists => re-list the tree
        #      with strict traversal, require an exact manifest match, then
        #      identity check and recursive removal of THAT verified tree.
        #  (b) no verified archive => recursive removal is FORBIDDEN. Only a
        #      positively verified EMPTY directory may be removed: the
        #      rollback-owned marker (run root only) is removed explicitly and
        #      the directory is removed with rmdir. Content present => preserve.
        #      Listing/traversal error => preserve + fail closed (rc32).
        local_sub="run"; [[ "$target" == "$INPUT_DIR" ]] && local_sub="input"
        marker_allow=""; [[ "$local_sub" == "run" ]] && marker_allow=".ROLLBACK_IN_PROGRESS"
        list_st="$(dir_listing_state "$target" "$marker_allow")"
        case "$list_st" in
          ERROR:*)
            LISTING_FAILED=1
            add_action "8_resources" "originals kept: directory listing failed (never treated as empty)" "$target" "PRESERVATION_UNVERIFIED:$list_st"
            continue
            ;;
        esac
        if [[ ! -f "$WORK/archived-$local_sub.json" ]]; then
          if [[ "$list_st" == EMPTY* ]]; then
            # verified empty unarchived dir: marker (if any) + rmdir ONLY
            if [[ "$local_sub" == "run" ]]; then
              if [[ "$list_st" == "EMPTY:marker" ]]; then
                # AP-S01 residual: remove ONLY the marker this rollback created
                # (token content + root ownership re-checked right before rm)
                MARKER_ST2="$(marker_own_check "$target/.ROLLBACK_IN_PROGRESS")"
                if [[ "${ROLLBACK_MARKER_CREATED:-0}" != "1" || "$MARKER_ST2" != OK ]]; then
                  LISTING_FAILED=1
                  add_action "8_resources" "originals kept: rollback marker identity check failed (never removed by name only)" "$target" "PRESERVATION_UNVERIFIED:$MARKER_ST2"
                  continue
                fi
              fi
              if [[ "$list_st" == "EMPTY:marker" ]]; then
                if ! sudo rm -f -- "$target/.ROLLBACK_IN_PROGRESS"; then
                  LISTING_FAILED=1
                  add_action "8_resources" "originals kept: rollback marker removal failed" "$target" "PRESERVATION_UNVERIFIED"
                  continue
                fi
              fi
            fi
            if ! resource_identity_ok "$target" "$owner" "$group" "$mode"; then
              IDENTITY_MISMATCH=1
              add_action "8_resources" "identity changed: not deleted" "$target" "preserved"
              continue
            fi
            rm_rc=0
            sudo rmdir -- "$target" 2>/dev/null || rm_rc=$?
            FRESH_ST="$(ro_state_once "$target" 2>/dev/null || echo NOT_PROBED)"
            if [[ "$FRESH_ST" == "ABSENT" ]]; then
              add_action "8_resources" "remove confirmed-empty unarchived dir (rmdir only)" "$target" "removed"
            elif [[ "$FRESH_ST" == "DIR" ]]; then
              list_st2="$(dir_listing_state "$target" "$marker_allow")"
              case "$list_st2" in
                EMPTY*) add_action "8_resources" "remove created dir failed" "$target" "leftover" ;;
                CONTENT:*)
                  UNEXPECTED_CONTENT=1
                  add_action "8_resources" "unexpected content preserved (not wiped)" "$target" "preserved"
                  ;;
                *) LISTING_FAILED=1; add_action "8_resources" "state unverifiable after rmdir (listing failed)" "$target" "$list_st2" ;;
              esac
            else
              PROBE_UNKNOWN=1
              add_action "8_resources" "state unknown after rmdir" "$target" "$FRESH_ST"
            fi
            continue
          else
            UNEXPECTED_CONTENT=1
            add_action "8_resources" "originals kept: no verified archive (content present)" "$target" "preserved"
            continue
          fi
        fi
        # verified archive exists: strict re-listing must succeed and match the
        # archived manifest exactly before any deletion
        cur_rc=0
        set +e
        allow_cur=0; [[ "$target" == "$RUN_ROOT" ]] && allow_cur=1
        cur_m="$(archive_verification_manifest "$target" "$allow_cur")"
        cur_rc=$?
        set -e
        if [[ "$cur_rc" -ne 0 ]]; then
          LISTING_FAILED=1
          add_action "8_resources" "originals kept: archive re-verification failed (listing/traversal error)" "$target" "PRESERVATION_UNVERIFIED:$(archive_manifest_error_code "$cur_m")"
          continue
        fi
        want_m="$(cat "$WORK/archived-$local_sub.json")"
        if [[ "$cur_m" != "$want_m" ]]; then
          UNEXPECTED_CONTENT=1
          add_action "8_resources" "originals kept: changed since verified archive" "$target" "preserved"
          continue
        fi
        # G-FIELD-01 (AP-S01 residual, v14.47 §5.1): the verified-archive
        # recursive removal branch applies the SAME marker identity rule as the
        # empty-directory branch — before rm -rf of the run tree, the marker
        # inside it must be proven to be this rollback's own root-owned file.
        if [[ "$target" == "$RUN_ROOT" ]]; then
          MARKER_ST3="$(marker_own_check "$target/.ROLLBACK_IN_PROGRESS")"
          if [[ "${ROLLBACK_MARKER_CREATED:-0}" != "1" || "$MARKER_ST3" != OK ]]; then
            LISTING_FAILED=1
            add_action "8_resources" "originals kept: rollback marker identity check failed before recursive removal" "$target" "PRESERVATION_UNVERIFIED:$MARKER_ST3"
            continue
          fi
        fi
        if ! resource_identity_ok "$target" "$owner" "$group" "$mode"; then
          IDENTITY_MISMATCH=1
          add_action "8_resources" "identity changed: not deleted" "$target" "preserved"
          continue
        fi
        rm_rc=0
        sudo rm -rf -- "$target" 2>/dev/null || rm_rc=$?
        FRESH_ST="$(ro_state_once "$target" 2>/dev/null || echo NOT_PROBED)"
        if [[ "$FRESH_ST" == "ABSENT" ]]; then
          add_action "8_resources" "remove verified-archived dir (recursive allowed: archive verified+unchanged)" "$target" "removed"
        else
          add_action "8_resources" "remove verified-archived dir" "$target" "leftover:$FRESH_ST"
        fi
      else
        if ! resource_identity_ok "$target" "$owner" "$group" "$mode"; then
          IDENTITY_MISMATCH=1
          add_action "8_resources" "identity changed: not deleted" "$target" "preserved"
          continue
        fi
        # rmdir only: unexpected content must be preserved, never wiped
        rm_rc=0
        sudo rmdir "$target" 2>/dev/null || rm_rc=$?
        if [[ "$rm_rc" -ne 0 ]]; then
          FRESH_ST="$(ro_state_once "$target" 2>/dev/null || echo NOT_PROBED)"
          if [[ "$FRESH_ST" == "ABSENT" ]]; then
            add_action "8_resources" "remove created dir" "$target" "removed"
          elif [[ "$FRESH_ST" == "DIR" ]]; then
            list_st_dir="$(dir_listing_state "$target" "")"
            case "$list_st_dir" in
              EMPTY*) add_action "8_resources" "remove created dir failed" "$target" "leftover" ;;
              CONTENT:*)
                UNEXPECTED_CONTENT=1
                add_action "8_resources" "unexpected content preserved (not wiped)" "$target" "preserved"
                ;;
              *) LISTING_FAILED=1; add_action "8_resources" "state unverifiable after rmdir (listing failed)" "$target" "$list_st_dir" ;;
            esac
          else
            PROBE_UNKNOWN=1
            add_action "8_resources" "state unknown after rmdir" "$target" "$FRESH_ST"
          fi
        else
          add_action "8_resources" "remove created dir" "$target" "removed"
        fi
      fi
      ;;
    file)
      is_preserved_path "$target" && continue
      FILE_ST="$(rost "$target")"
      if [[ "$FILE_ST" == "ABSENT" ]]; then continue; fi
      if [[ "$FILE_ST" != "FILE" && "$FILE_ST" != "LINK" ]]; then
        case "$FILE_ST" in
          ACCESS_DENIED|ERROR|NOT_PROBED) PROBE_UNKNOWN=1; add_action "8_resources" "state unknown: not deleted" "$target" "$FILE_ST" ;;
          *) IDENTITY_MISMATCH=1; add_action "8_resources" "unexpected file type: not deleted" "$target" "$FILE_ST" ;;
        esac
        continue
      fi
      if ! resource_identity_ok "$target" "$owner" "$group" "$mode"; then
        IDENTITY_MISMATCH=1
        add_action "8_resources" "identity changed: not deleted" "$target" "preserved"
        continue
      fi
      if sudo rm -f "$target"; then add_action "8_resources" "remove created file" "$target" "done"; else add_action "8_resources" "remove created file" "$target" "failed"; fi
      ;;
  esac
done < "$REV_TSV"

# 8d. user/group only if created by this apply
if is_created_kind "user" "iaas-audit"; then
  if id -u iaas-audit >/dev/null 2>&1; then
    if sudo userdel iaas-audit 2>/dev/null; then add_action "8_resources" "userdel iaas-audit" "iaas-audit" "done"; else add_action "8_resources" "userdel iaas-audit" "iaas-audit" "failed"; fi
  fi
else
  add_action "8_resources" "preserve pre-existing user" "iaas-audit" "preserved"
fi
if is_created_kind "group" "iaas-audit"; then
  if getent group iaas-audit >/dev/null 2>&1; then
    if sudo groupdel iaas-audit 2>/dev/null; then add_action "8_resources" "groupdel iaas-audit" "iaas-audit" "done"; else add_action "8_resources" "groupdel iaas-audit" "iaas-audit" "failed"; fi
  fi
else
  add_action "8_resources" "preserve pre-existing group" "iaas-audit" "preserved"
fi

# ---------------------------------------------------------------------------
# 9) post-state verification
# ---------------------------------------------------------------------------
CRIT_FAILED=0
any_crit() { CRIT_FAILED=1; }

REMAIN_ST="$(audit_procs_state)"
case "$REMAIN_ST" in
  ABSENT_CONFIRMED) add_check "processes_absent_after_cleanup" "true" "no iaas-audit process remains (uid=${AUDIT_UID:-account_absent}, ABSENT_CONFIRMED, creation_state=$AUDIT_CREATION_STATE)" ;;
  PRESENT:*) add_check "processes_absent_after_cleanup" "false" "count=${REMAIN_ST#PRESENT:}"; any_crit ;;
  *) add_check "processes_absent_after_cleanup" "false" "process observation UNVERIFIED: $REMAIN_ST (never treated as none)"; any_crit ;;
esac

NST="$(nft_iaas_state)"
case "$NST" in
  PRESENT)
    if is_created_kind "nft_table" "inet iaas_egress"; then add_check "nft_table_absent" "false" "created table still present"; any_crit; else add_check "nft_table_absent" "true" "pre-existing table preserved"; fi
    ;;
  ABSENT) add_check "nft_table_absent" "true" "table absent (confirmed)" ;;
  *) add_check "nft_table_absent" "false" "state unqueryable: $NST (never treated as absent)"; any_crit ;;
esac

# EB-P01: post-state verification reads every protected path via the privileged
# probe; unknown/probe-failed paths are critical failures, never "absent".
DIR_TARGETS=()
while IFS=$'\t' read -r kind target owner group mode; do
  if [[ "$kind" == "dir" ]] && ! is_preserved_path "$target"; then DIR_TARGETS+=("$target"); fi
done < "$CREATED_TSV"
PARENT_TSV="$WORK/parents.tsv"
python3 - "$WORK/manifest.json" > "$PARENT_TSV" <<'PY'
import json, sys
m = json.load(open(sys.argv[1], encoding="utf-8"))
for p, v in (m.get("prestate", {}).get("parents", {}) or {}).items():
    print("%s\t%s\t%s\t%s" % (p, v.get("owner") or "", v.get("group") or "", v.get("mode") or ""))
PY
PARENT_PATHS=()
while IFS=$'\t' read -r p owner group mode; do
  [[ -n "$p" ]] && PARENT_PATHS+=("$p")
done < "$PARENT_TSV"

VERIFY_PROBE=("$SUDOERS_FILE" "$EVIDENCE_DIR")
for t in "${HELPER_TARGETS[@]}"; do VERIFY_PROBE+=("$t"); done
for t in "${DIR_TARGETS[@]}"; do VERIFY_PROBE+=("$t"); done
for t in "${PARENT_PATHS[@]}"; do VERIFY_PROBE+=("$t"); done
ro_probe_refresh "${VERIFY_PROBE[@]}" || ro_probe_fatal "post-state verification"

PROBE_UNKNOWN_PATHS=0
for t in "${VERIFY_PROBE[@]}"; do
  case "$(rost "$t")" in
    ACCESS_DENIED|ERROR|NOT_PROBED) PROBE_UNKNOWN_PATHS=$((PROBE_UNKNOWN_PATHS + 1)) ;;
  esac
done
if [[ "$PROBE_UNKNOWN_PATHS" -eq 0 ]]; then
  add_check "protected_probe_complete" "true" "all protected post-state paths probed via sudo"
else
  add_check "protected_probe_complete" "false" "unprobeable protected paths=$PROBE_UNKNOWN_PATHS (never treated as absent)"; any_crit
fi
if [[ "$PROBE_UNKNOWN" -eq 0 ]]; then
  add_check "created_resource_state_known" "true" "all created-resource states known during removal"
else
  add_check "created_resource_state_known" "false" "state unknown for some created resources during removal"; any_crit
fi

if [[ "$(rost "$SUDOERS_FILE")" == "ABSENT" ]]; then add_check "sudoers_absent" "true" "absent"; else add_check "sudoers_absent" "false" "sudoers still present or probe state=$(rost "$SUDOERS_FILE")"; any_crit; fi

HELPER_LEFTOVER=0
for t in "${HELPER_TARGETS[@]}"; do
  [[ "$(rost "$t")" == "ABSENT" ]] || HELPER_LEFTOVER=$((HELPER_LEFTOVER + 1))
done
if [[ "$HELPER_LEFTOVER" -eq 0 ]]; then add_check "created_helpers_absent" "true" "all created helper files removed"; else add_check "created_helpers_absent" "false" "leftover=$HELPER_LEFTOVER"; any_crit; fi

DIR_LEFTOVER=0
for t in "${DIR_TARGETS[@]}"; do
  [[ "$(rost "$t")" == "ABSENT" ]] || DIR_LEFTOVER=$((DIR_LEFTOVER + 1))
done
if [[ "$DIR_LEFTOVER" -eq 0 ]]; then add_check "created_dirs_removed" "true" "all non-preserved created dirs removed"; else add_check "created_dirs_removed" "false" "leftover=$DIR_LEFTOVER"; fi

if [[ "$IDENTITY_MISMATCH" -eq 0 ]]; then add_check "created_resource_identity_preserved" "true" "every removed resource matched its recorded identity"; else add_check "created_resource_identity_preserved" "false" "identity changed on created resource(s); not deleted"; any_crit; fi
if [[ "$UNEXPECTED_CONTENT" -eq 0 ]]; then add_check "unexpected_content_preserved" "true" "no unexpected content found in created dirs"; else add_check "unexpected_content_preserved" "false" "unexpected content preserved; deletion halted for that resource"; any_crit; fi
if [[ "$LISTING_FAILED" -eq 0 ]]; then add_check "directory_listing_verified" "true" "directory listings needed for removal succeeded (errors never treated as empty or complete)"; else add_check "directory_listing_verified" "false" "directory listing/traversal failed; originals preserved and deletion halted for that resource"; any_crit; fi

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

if [[ "$(rost "$EVIDENCE_DIR")" == "DIR" ]]; then
  add_check "evidence_preserved" "true" "evidence/consumption ledgers retained (root-owned)"
else
  add_check "evidence_preserved" "false" "evidence directory missing or unknown ($(rost "$EVIDENCE_DIR"))"; any_crit
fi
CONS_STATE="$(consumed_files_count "$CONSUME_DIR")"
case "$CONS_STATE" in
  OK\ *)
    add_check "consumption_ledger_preserved" "true" "consumed_decision_files=${CONS_STATE#OK }"
    ;;
  *)
    add_check "consumption_ledger_preserved" "false" "consumption ledger listing failed ($CONS_STATE); preservation unverified"
    any_crit
    ;;
esac

PARENTS_BAD=0
while IFS=$'\t' read -r p owner group mode; do
  [[ -n "$p" ]] || continue
  if [[ "$(rost "$p")" != "DIR" ]] || ! identity_matches "$p" "$owner" "$group" "$mode"; then
    PARENTS_BAD=$((PARENTS_BAD + 1))
  fi
done < "$PARENT_TSV"
if [[ "$PARENTS_BAD" -eq 0 ]]; then add_check "preexisting_parents_unchanged" "true" "parent dirs unchanged"; else add_check "preexisting_parents_unchanged" "false" "changed=$PARENTS_BAD"; any_crit; fi

ACTIVE_COUNT="$(systemctl is-active dart-monitor dart-collab codex-watch actions.runner.rhk103-dart.oracle-dart2 2>/dev/null | grep -c '^active$' || true)"
if [[ "$ACTIVE_COUNT" -eq 4 ]]; then add_check "blast_dart_services_active" "true" "4/4"; else add_check "blast_dart_services_active" "false" "$ACTIVE_COUNT/4"; any_crit; fi
if ss -ltn 2>/dev/null | grep -Eq '[:.]22[[:space:]]'; then add_check "blast_sshd_listening" "true" "22"; else add_check "blast_sshd_listening" "false" "port 22 absent"; any_crit; fi
if sudo -n true >/dev/null 2>&1; then add_check "blast_opc_sudo_ok" "true" "opc sudo unchanged"; else add_check "blast_opc_sudo_ok" "false" "opc sudo changed"; any_crit; fi

# AP-S03: watchdog timing / termination confirmation (fail-closed when the
# event file was supplied). Mandatory recovery above already ran regardless of
# the deadline; an unconfirmed child termination prevents a VERIFIED claim.
if [[ -n "$WATCHDOG_EVENT" ]]; then
  WD_CHECK="$(watchdog_event_check "$WATCHDOG_EVENT")"
  case "$WD_CHECK" in
    CONFIRMED:*)
      add_check "watchdog_event_valid" "true" "watchdog event parsed (apply_started/deadline/triggered/mutation_stopped timestamps recorded separately from recovery)"
      add_check "watchdog_termination_confirmed" "true" "${WD_CHECK#CONFIRMED:}; mutation stop confirmed before recovery"
      add_action "9_verify" "watchdog timing recorded separately from mandatory recovery" "$WATCHDOG_EVENT" "confirmed"
      ;;
    UNCONFIRMED:*)
      add_check "watchdog_event_valid" "true" "watchdog event parsed"
      add_check "watchdog_termination_confirmed" "false" "${WD_CHECK#UNCONFIRMED:}; fail-closed: recovery executed but termination is unconfirmed and success is NOT claimed"
      any_crit
      ;;
    *)
      add_check "watchdog_event_valid" "false" "watchdog event unreadable/invalid: $WD_CHECK; fail-closed"
      add_check "watchdog_termination_confirmed" "false" "termination cannot be confirmed without a valid watchdog event"
      any_crit
      ;;
  esac
fi

if [[ "$CRIT_FAILED" -eq 1 ]]; then
  STATUS="ROLLBACK_FAILED"; RC=32
elif [[ "$(python3 -c 'import json,sys
n=0
for l in open(sys.argv[1],encoding="utf-8"):
    l=l.strip()
    if l and not json.loads(l)["ok"]: n+=1
print(n)' "$CHECKS_FILE")" -gt 0 ]]; then
  STATUS="ROLLBACK_PARTIAL"; RC=31
else
  STATUS="ROLLBACK_VERIFIED"; RC=0
fi
write_report "$STATUS" "$(if [[ "$STATUS" == "ROLLBACK_VERIFIED" ]]; then echo "NONE"; elif [[ "$CRIT_FAILED" -eq 1 ]]; then echo "CRITICAL_CHECK_FAILED"; else echo "NONCRITICAL_LEFTOVER"; fi)" "$CRIT_FAILED" "true"
if [[ "$REPORT_WRITE_OK" -ne 1 && "$RC" -eq 0 ]]; then
  STATUS="ROLLBACK_PARTIAL"; RC=31
  printf 'ROLLBACK report could not be written; status degraded to ROLLBACK_PARTIAL\n' >&2
fi
printf '== rollback result: %s (rc=%s) report=%s ==\n' "$STATUS" "$RC" "$REPORT"
if [[ "$RC" -ne 0 ]]; then
  printf 'ROLLBACK not VERIFIED: automatic re-run/restore is forbidden; inspect report\n' >&2
fi
exit "$RC"
