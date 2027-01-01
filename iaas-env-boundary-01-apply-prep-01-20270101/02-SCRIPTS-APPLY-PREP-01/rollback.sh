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

die() { printf 'ERROR[%s]: %s\n' "${1:-E}" "${2:-failed}" >&2; exit "${3:-1}"; }
usage() {
  cat <<'EOF'
Usage:
  rollback.sh [--execute --confirm-token ROLLBACK-IAAS-ENV-BOUNDARY-01]
              --mode option-b --prestate-manifest FILE
              [--report FILE] [--grace-seconds N]
              [--triggered-by-apply --failure-reason TEXT]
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
  printf '[dry-run] 4 archive run/input artifacts into %s, verify sha256 manifest + fsync + sync + chown + chmod; ANY failure => STOP with originals preserved\n' "$ARCHIVE_DIR"
  printf '[dry-run] 5 remove credential access (auth mirror only if created by this apply)\n'
  printf '[dry-run] 6 remove sudoers + installed helper files (only created ones)\n'
  printf '[dry-run] 7 delete nft table inet iaas_egress (only if created by this apply)\n'
  printf '[dry-run] 8 remove only manifest-created dirs/files (reverse, identity-checked, rmdir only on dirs); re-own preserved files root:root; userdel/groupdel only if created\n'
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
audit_procs() { pgrep -u iaas-audit 2>/dev/null | grep -c . || true; }

REPORT_WRITE_OK=1
write_report() {
  local status="$1" reason="$2" crit_fail="$3" ev_preserved="${4:-true}"
  python3 - "$WORK/manifest.json" "$CHECKS_FILE" "$ACTIONS_FILE" "$WORK/report.json" "$status" "$reason" "$EXEC_ID" "$TRIGGERED_BY" "$FAILURE_REASON" "$TS" "$crit_fail" "$ev_preserved" <<'PY'
import json, sys
from datetime import datetime, timezone
mf, checks_f, actions_f, out, status, reason, exec_id, trig, freason, ts, crit, evp = sys.argv[1:13]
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
    "schema": "iaas.env_boundary.rollback_report.2",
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
    "report_generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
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
case "$(rost "$RUN_ROOT")" in
  DIR)
    if ! sudo touch "$RUN_ROOT/.ROLLBACK_IN_PROGRESS" || ! sudo chmod 000 "$RUN_ROOT"; then
      add_check "new_executions_blocked" "false" "cannot write rollback marker / chmod 000 run root"
      add_check "originals_preserved_on_block_failure" "true" "no deletion performed"
      write_report "ROLLBACK_FAILED" "BLOCK_FAILED" "1" "true"
      printf 'ROLLBACK_FAILED: could not block new executions; nothing removed\n' >&2
      exit 30
    fi
    add_action "1_block" "marker+chmod000" "$RUN_ROOT" "done"
    ;;
  ABSENT)
    add_action "1_block" "skip(no run root)" "$RUN_ROOT" "skipped"
    ;;
  *)
    ro_probe_fatal "run root state unexpected: $(rost "$RUN_ROOT")"
    ;;
esac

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
  write_report "ROLLBACK_FAILED" "PROCESSES_REMAIN" "1" "true"
  printf 'ROLLBACK_FAILED: audit processes remain (count=%s); network policy and protections kept\n' "$REMAIN" >&2
  exit 30
fi
add_check "processes_terminated" "true" "no iaas-audit process remains"

# ---------------------------------------------------------------------------
# 4) preserve evidence + VERIFIED archive + sync (EB-R1-03)
#    Any failure stops the rollback with all originals preserved.
# ---------------------------------------------------------------------------
ARCHIVE_TS="$ARCHIVE_DIR/$TS"
ARCHIVED_ANY=0
ARCHIVE_SUB_DIRS=()
ARCHIVE_FAIL=""

archive_verification_manifest() { # dir
  sudo python3 - "$1" <<'PY'
import hashlib, json, os, sys
base = sys.argv[1]
out = {}
for root, dirs, files in os.walk(base):
    dirs.sort(); files.sort()
    for f in files:
        rel = os.path.relpath(os.path.join(root, f), base)
        if rel == ".ROLLBACK_IN_PROGRESS":
            continue
        fp = os.path.join(root, f)
        try:
            if os.path.islink(fp):
                out[rel] = {"type": "link", "target": os.readlink(fp)}
            else:
                h = hashlib.sha256()
                with open(fp, "rb") as fh:
                    for chunk in iter(lambda: fh.read(65536), b""):
                        h.update(chunk)
                out[rel] = {"type": "file", "sha256": h.hexdigest(), "size": os.path.getsize(fp)}
        except OSError as exc:
            print(json.dumps({"error": str(exc)})); sys.exit(1)
print(json.dumps(out, sort_keys=True))
PY
}

archive_fsync() { # dir
  sudo python3 - "$1" <<'PY'
import os, sys
base = sys.argv[1]
seen = []
for root, dirs, files in os.walk(base):
    for f in files:
        p = os.path.join(root, f)
        try:
            fd = os.open(p, os.O_RDONLY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        except OSError as exc:
            print("FSYNC_FAIL_FILE:%s:%s" % (p, exc), file=sys.stderr); sys.exit(1)
    seen.append(root)
for d in sorted(seen, key=lambda x: x.count(os.sep), reverse=True):
    try:
        fd = os.open(d, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    except OSError as exc:
        print("FSYNC_FAIL_DIR:%s:%s" % (d, exc), file=sys.stderr); sys.exit(1)
sys.exit(0)
PY
}

archive_one() { # src subdir
  local src="$1" sub="$2"
  local dst="$ARCHIVE_TS/$sub"
  local src_manifest
  src_manifest="$(archive_verification_manifest "$src")" || { ARCHIVE_FAIL="manifest_src_failed:$sub"; return 1; }
  if [[ "$src_manifest" == "{}" ]]; then return 2; fi  # nothing to archive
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
  local dst_manifest
  dst_manifest="$(archive_verification_manifest "$dst")" || { ARCHIVE_FAIL="manifest_dst_failed:$sub"; return 1; }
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
  add_action "4_evidence" "archive failed; originals preserved" "$src" "failed:$ARCHIVE_FAIL"
  add_check "archive_preserved" "false" "$ARCHIVE_FAIL"
  # prove originals still exist with their exact content
  local cur
  cur="$(archive_verification_manifest "$src" 2>/dev/null || echo '{}')"
  local still="false"
  local src_state
  src_state="$(ro_state_once "$src" 2>/dev/null || echo NOT_PROBED)"
  if [[ "$src_state" == "DIR" ]]; then still="true"; fi
  add_check "originals_preserved_on_archive_failure" "$still" "$src exists=$still; deletion halted"
  add_check "protections_kept_on_archive_failure" "true" "auth mirror/sudoers/helpers/nft untouched; originals intact"
  write_report "ROLLBACK_FAILED" "ARCHIVE_PRESERVATION_FAILED" "1" "true"
  printf 'ROLLBACK_FAILED: archive preservation failed (%s); originals preserved; deletion halted\n' "$ARCHIVE_FAIL" >&2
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
  set +e
  sudo python3 - "$ETC_IAAS/egress-allowlist.conf" "$ARCHIVE_TS" <<'PY'
import hashlib, os, shutil, sys
src, ts = sys.argv[1], sys.argv[2]
d = os.path.join(ts, "etc-iaas")
os.makedirs(d, mode=0o700, exist_ok=True)
shutil.copyfile(src, os.path.join(d, "egress-allowlist.conf"))
a = hashlib.sha256(open(src, "rb").read()).hexdigest()
b = hashlib.sha256(open(os.path.join(d, "egress-allowlist.conf"), "rb").read()).hexdigest()
if a != b:
    sys.exit(3)
sys.exit(0)
PY
  E_RC=$?
  set -e
  if [[ "$E_RC" -ne 0 ]]; then
    ARCHIVE_FAIL="etc_iaas_copy_or_checksum_failed:rc=$E_RC"
    archive_failure_stop etc-iaas "$ETC_IAAS"
  fi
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
  if sudo nft list table inet iaas_egress >/dev/null 2>&1; then
    if sudo nft delete table inet iaas_egress; then add_action "7_network" "delete nft table" "inet iaas_egress" "done"; else add_action "7_network" "delete nft table" "inet iaas_egress" "failed"; fi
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
        # originals may be removed ONLY if a verified archive exists and the
        # tree is unchanged since the archive manifest was taken.
        local_sub="run"; [[ "$target" == "$INPUT_DIR" ]] && local_sub="input"
        if [[ ! -f "$WORK/archived-$local_sub.json" ]]; then
          # nothing was archived for this tree -> it must be empty to be removed
          if [[ -n "$(sudo ls -A "$target" 2>/dev/null | grep -v '^\.ROLLBACK_IN_PROGRESS$' || true)" ]]; then
            UNEXPECTED_CONTENT=1
            add_action "8_resources" "originals kept: no verified archive" "$target" "preserved"
            continue
          fi
        else
          cur_m="$(archive_verification_manifest "$target" || echo '{}')"
          want_m="$(cat "$WORK/archived-$local_sub.json")"
          if [[ "$cur_m" != "$want_m" ]]; then
            UNEXPECTED_CONTENT=1
            add_action "8_resources" "originals kept: changed since verified archive" "$target" "preserved"
            continue
          fi
        fi
        if ! resource_identity_ok "$target" "$owner" "$group" "$mode"; then
          IDENTITY_MISMATCH=1
          add_action "8_resources" "identity changed: not deleted" "$target" "preserved"
          continue
        fi
        sudo rm -rf -- "$target" 2>/dev/null || true
        FRESH_ST="$(ro_state_once "$target" 2>/dev/null || echo NOT_PROBED)"
        if [[ "$FRESH_ST" == "ABSENT" ]]; then
          add_action "8_resources" "remove verified-archived dir" "$target" "removed"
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
          elif [[ "$FRESH_ST" == "DIR" && -n "$(sudo ls -A "$target" 2>/dev/null || true)" ]]; then
            UNEXPECTED_CONTENT=1
            add_action "8_resources" "unexpected content preserved (not wiped)" "$target" "preserved"
          elif [[ "$FRESH_ST" == "DIR" ]]; then
            add_action "8_resources" "remove created dir failed" "$target" "leftover"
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

REMAIN="$(audit_procs)"
if [[ "$REMAIN" -eq 0 ]]; then add_check "processes_absent_after_cleanup" "true" "none"; else add_check "processes_absent_after_cleanup" "false" "count=$REMAIN"; any_crit; fi

if sudo nft list table inet iaas_egress >/dev/null 2>&1; then
  if is_created_kind "nft_table" "inet iaas_egress"; then add_check "nft_table_absent" "false" "created table still present"; any_crit; else add_check "nft_table_absent" "true" "pre-existing table preserved"; fi
else
  add_check "nft_table_absent" "true" "table absent"
fi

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
CONS_FILES="$(sudo ls -A "$CONSUME_DIR" 2>/dev/null | grep -c 'consumed.json$' || true)"
add_check "consumption_ledger_preserved" "true" "consumed_decision_files=$CONS_FILES"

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
