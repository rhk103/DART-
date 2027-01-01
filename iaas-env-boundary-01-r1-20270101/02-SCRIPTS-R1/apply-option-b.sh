#!/usr/bin/env bash
# ============================================================================
# IAAS-FIELD-ENV-BOUNDARY-01-R1 (EB-N02 / EB-N04 / EB-N05, R1-B/D/E)
# apply-option-b.sh — transactional Option B installer (dart2)
#
# DEFAULT IS DRY-RUN (read-only preflight + plan). Nothing is changed until
# ALL of the following are given with --execute:
#     --confirm-token APPLY-IAAS-ENV-BOUNDARY-01-B
#     --hk-decision FILE --hk-signature FILE --hk-allowed-signers FILE
#     --hk-revocations-dir DIR --hk-consume-ledger DIR --execution-id EXEC-...
#     --expected-case ID --expected-commit HEX40
#     --expected-manifest-sha256 HEX64 --expected-host HOST_ID
#
# R1 changes vs the 241c8b02 draft:
#   EB-N02 : the installer DIRECTLY requires a valid HK-signed
#            EXECUTION_APPROVAL bound to this case/commit/manifest sha/host/
#            option/action (verify-hk-decision.sh: signature + schema + type
#            separation + target binding + mandatory revocation ledger) and
#            atomically CONSUMES it once before any mutation. A second run with
#            the same decision is rejected (HK_DECISION_ALREADY_CONSUMED).
#   EB-N04 : parent traversal permissions fixed (/srv/iaas and /etc/iaas are
#            root:iaas-audit 0750, egress config 0640 root:iaas-audit,
#            /srv/iaas/intake 1730 root:iaas-audit, evidence/prestate dirs
#            root-only 0700). Parent paths (/srv,/var/lib,/etc,/usr/local/sbin,
#            /usr/local/lib,/opt) are checked for traverse access before apply.
#   EB-N05 : prestate manifest written before any change; ANY pre-existing
#            user/group/file/dir/table/sudoers => collision refusal (no reuse);
#            every created resource is recorded with owner/group/mode/uid/gid;
#            disk guard >= 2 GiB free AFTER a declared worst case; a failure at
#            any step invokes rollback.sh with the SAME manifest; a partial
#            apply can only be recovered by rollback using its manifest (no
#            automatic re-run).
#   EB-N03 : the 721MB codex CLI copy and the real credential mirror are
#            EXCLUDED from the first boundary build (flags refused, exit 25/26);
#            synthetic fixtures are used instead.
#
# Never restarts or edits DART services, never changes opc's sudo, never edits
# firewalld or the `ip filter` / `ip6 filter` tables.
# ============================================================================
set -euo pipefail
umask 022

PREFIX="${IAAS_ROOT_PREFIX:-}"
EXECUTE=0
CONFIRM=""
ALLOW_AUTH_MIRROR=0
ALLOW_CLI_COPY=0
SRC="$(cd -- "$(dirname -- "$0")" && pwd)"
VERIFIER=""
HK_DECISION=""
HK_SIGNATURE=""
HK_SIGNERS=""
HK_REVOCATIONS_DIR=""
HK_CONSUME_LEDGER=""
EXECUTION_ID=""
EXPECTED_CASE=""
EXPECTED_COMMIT=""
EXPECTED_MANIFEST_SHA=""
EXPECTED_HOST=""
EXPECTED_OPTION="option-b"
ACTION_REQUIRED="apply-option-b"
HK_NOW=""
DISK_MIN_KIB="2097152"   # 2 GiB free AFTER worst case (EB-N05 §10.4)
STAGING_KB="4096"
CLI_KB="760000"

die() { printf 'ERROR[%s]: %s\n' "${1:-E}" "${2:-failed}" >&2; exit "${3:-1}"; }
usage() {
  cat <<'EOF'
Usage:
  apply-option-b.sh [--execute --confirm-token APPLY-IAAS-ENV-BOUNDARY-01-B
                    --hk-decision FILE --hk-signature FILE --hk-allowed-signers FILE
                    --hk-revocations-dir DIR --hk-consume-ledger DIR
                    --execution-id EXEC-... --expected-case ID
                    --expected-commit HEX40 --expected-manifest-sha256 HEX64
                    --expected-host HOST_ID] [--hk-now ISO8601]
                    [--scripts-dir DIR] [--verifier PATH]
  Without --execute this is a dry-run (read-only preflight + planned commands).
  --allow-auth-mirror / --allow-cli-copy are REFUSED in R1 (excluded from the
  first boundary build; exit 25 / 26).
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --execute)            EXECUTE=1; shift ;;
    --confirm-token)      CONFIRM="${2:-}"; shift 2 ;;
    --allow-auth-mirror)  ALLOW_AUTH_MIRROR=1; shift ;;
    --allow-cli-copy)     ALLOW_CLI_COPY=1; shift ;;
    --scripts-dir)        SRC="${2:-}"; shift 2 ;;
    --verifier)           VERIFIER="${2:-}"; shift 2 ;;
    --hk-decision)        HK_DECISION="${2:-}"; shift 2 ;;
    --hk-signature)       HK_SIGNATURE="${2:-}"; shift 2 ;;
    --hk-allowed-signers) HK_SIGNERS="${2:-}"; shift 2 ;;
    --hk-revocations-dir) HK_REVOCATIONS_DIR="${2:-}"; shift 2 ;;
    --hk-consume-ledger)  HK_CONSUME_LEDGER="${2:-}"; shift 2 ;;
    --execution-id)       EXECUTION_ID="${2:-}"; shift 2 ;;
    --expected-case)      EXPECTED_CASE="${2:-}"; shift 2 ;;
    --expected-commit)    EXPECTED_COMMIT="${2:-}"; shift 2 ;;
    --expected-manifest-sha256) EXPECTED_MANIFEST_SHA="${2:-}"; shift 2 ;;
    --expected-host)      EXPECTED_HOST="${2:-}"; shift 2 ;;
    --expected-option)    EXPECTED_OPTION="${2:-}"; shift 2 ;;
    --hk-now)             HK_NOW="${2:-}"; shift 2 ;;
    -h|--help)            usage; exit 0 ;;
    *)                    die E_ARG "unknown argument: $1" 2 ;;
  esac
done

[[ "$EXPECTED_OPTION" == "option-b" ]] || die E_OPTION "only Option B is implemented (got $EXPECTED_OPTION)" 2
[[ "$(id -un)" == "opc" ]] || die E_USER "run as opc (uses existing passwordless sudo)" 4
command -v sudo >/dev/null 2>&1 || die E_SUDO "sudo not found" 4
sudo -n true || die E_SUDO "passwordless sudo is not available for opc" 4

if (( ALLOW_AUTH_MIRROR )); then
  die E_AUTH_MIRROR_EXCLUDED_BY_R1 "real credential mirror is excluded from the R1 boundary build (synthetic fixture only); flag refused" 25
fi
if (( ALLOW_CLI_COPY )); then
  die E_CLI_COPY_EXCLUDED_BY_R1 "721MB codex CLI copy is excluded from the R1 boundary build; flag refused" 26
fi

if [[ -z "$VERIFIER" ]]; then VERIFIER="$SRC/verify-hk-decision.sh"; fi
[[ -x "$VERIFIER" || -f "$VERIFIER" ]] || die E_VERIFIER "HK verifier missing: $VERIFIER" 5

# --- path map (prefix is empty on the real host) ------------------------------
SRV_IAAS="$PREFIX/srv/iaas"
INPUT_DIR="$SRV_IAAS/input"
RUN_ROOT="$SRV_IAAS/run"
INTAKE_DIR="$SRV_IAAS/intake"
EVIDENCE_DIR="$PREFIX/var/lib/iaas-evidence"
PRESTATE_DIR="$EVIDENCE_DIR/prestate"
ARCHIVE_DIR="$EVIDENCE_DIR/rollback-archive"
DECISIONS_DIR="$PREFIX/var/lib/iaas-decisions"
CONSUME_DIR="${IAAS_CONSUME_DIR:-$PREFIX/var/lib/iaas-decisions/consumed}"
ETC_IAAS="$PREFIX/etc/iaas"
EGRESS_CONF="$ETC_IAAS/egress-allowlist.conf"
AUTH_MIRROR="$ETC_IAAS/codex-auth.json"
SUDOERS_FILE="$PREFIX/etc/sudoers.d/90-iaas-collector"
OPT_IAAS="$PREFIX/opt/iaas"
LIB_IAAS="$PREFIX/usr/local/lib/iaas"
EXPECTED_MANIFEST_DST="$LIB_IAAS/expected-ids.manifest.json"
SBIN="$PREFIX/usr/local/sbin"
HELPERS=(
  "iaas-collector.py:iaas-collector"
  "iaas-egress-allow.sh:iaas-egress-allow"
  "run-isolated-audit.sh:iaas-run-isolated-audit"
  "verify-boundary-negatives.sh:iaas-verify-boundary-negatives"
  "verify-hk-decision.sh:iaas-verify-hk-decision"
)
TARGET_PATHS=(
  "$SRV_IAAS" "$INPUT_DIR" "$RUN_ROOT" "$INTAKE_DIR"
  "$EVIDENCE_DIR" "$PRESTATE_DIR" "$ARCHIVE_DIR"
  "$ETC_IAAS" "$EGRESS_CONF" "$AUTH_MIRROR" "$SUDOERS_FILE" "$OPT_IAAS" "$LIB_IAAS"
  "$EXPECTED_MANIFEST_DST"
  "$SBIN/iaas-collector" "$SBIN/iaas-egress-allow" "$SBIN/iaas-run-isolated-audit"
  "$SBIN/iaas-verify-boundary-negatives" "$SBIN/iaas-verify-hk-decision"
)
PARENTS=("$PREFIX/srv" "$PREFIX/var/lib" "$PREFIX/etc" "$PREFIX/etc/sudoers.d" "$PREFIX/usr/local/sbin" "$PREFIX/usr/local/lib" "$PREFIX/opt")
# parents the unprivileged iaas-audit uid must traverse itself
TRAVERSE_PARENTS=("$PREFIX/srv" "$PREFIX/var/lib" "$PREFIX/etc" "$PREFIX/usr/local/sbin" "$PREFIX/usr/local/lib")

for t in bwrap nft useradd groupadd getent install visudo ss systemctl df; do
  command -v "$t" >/dev/null 2>&1 || die E_TOOL "required tool missing: $t" 5
done
for f in iaas-collector.py iaas-egress-allow.sh run-isolated-audit.sh \
         verify-boundary-negatives.sh verify-hk-decision.sh \
         expected-ids.manifest.json sudoers-iaas-audit egress-allowlist.conf.template; do
  [[ -f "$SRC/$f" ]] || die E_SRC "missing R1 script file: $SRC/$f" 5
done

# --- HK argument completeness (required for --execute) ------------------------
if (( EXECUTE )); then
  [[ "$CONFIRM" == "APPLY-IAAS-ENV-BOUNDARY-01-B" ]] || die E_CONFIRM "missing or wrong --confirm-token" 4
  for v in HK_DECISION HK_SIGNATURE HK_SIGNERS HK_REVOCATIONS_DIR HK_CONSUME_LEDGER EXECUTION_ID EXPECTED_CASE EXPECTED_COMMIT EXPECTED_MANIFEST_SHA EXPECTED_HOST; do
    [[ -n "${!v}" ]] || die E_HK_ARGS "missing HK binding argument: $v" 20
  done
  [[ "$EXECUTION_ID" =~ ^EXEC-[A-Za-z0-9._-]{1,64}$ ]] || die E_HK_ARGS "invalid --execution-id" 20
  [[ "$EXPECTED_COMMIT" =~ ^[0-9a-f]{40}$ ]] || die E_HK_ARGS "--expected-commit must be 40 hex" 20
  [[ "$EXPECTED_MANIFEST_SHA" =~ ^[0-9a-f]{64}$ ]] || die E_HK_ARGS "--expected-manifest-sha256 must be 64 hex" 20
fi

# --- 1) HK decision verification (no consumption yet) -------------------------
hk_verify() {
  local extra=("$@")
  local args=(--decision "$HK_DECISION" --signature "$HK_SIGNATURE" --allowed-signers "$HK_SIGNERS"
    --decision-type EXECUTION_APPROVAL --case "$EXPECTED_CASE"
    --target-commit "$EXPECTED_COMMIT" --target-manifest-sha256 "$EXPECTED_MANIFEST_SHA"
    --target-host "$EXPECTED_HOST" --option "$EXPECTED_OPTION"
    --action-required "$ACTION_REQUIRED" --revocations-dir "$HK_REVOCATIONS_DIR")
  if [[ -n "$HK_NOW" ]]; then args+=(--now "$HK_NOW"); fi
  args+=("${extra[@]}")
  bash "$VERIFIER" "${args[@]}"
}

if (( EXECUTE )); then
  set +e
  HK_OUT="$(hk_verify 2>&1)"
  HK_RC=$?
  set -e
  if [[ "$HK_RC" -ne 0 ]]; then
    printf '%s\n' "$HK_OUT" >&2
    die E_HK_DECISION "HK EXECUTION_APPROVAL verification failed (rc=$HK_RC)" 20
  fi
  printf 'HK decision verified (pre-consume): %s\n' "$HK_OUT"
fi

# --- 2) preflight: parent traverse, collisions, disk guard --------------------
PREFLIGHT_ERRS=()
COLLISIONS=()
for p in "${PARENTS[@]}"; do
  [[ -d "$p" ]] || { PREFLIGHT_ERRS+=("parent_missing:$p"); continue; }
done
for p in "${TRAVERSE_PARENTS[@]}"; do
  if [[ -d "$p" ]]; then
    pm="$(stat -c '%a' "$p")"
    # other-execute bit required for the unprivileged audit uid to traverse
    if (( (8#$pm & 8#001) == 0 )); then
      PREFLIGHT_ERRS+=("parent_not_traversable_other:$p:$pm")
    fi
  fi
done
if getent group iaas-audit >/dev/null 2>&1; then COLLISIONS+=("group:iaas-audit"); fi
if id -u iaas-audit >/dev/null 2>&1; then COLLISIONS+=("user:iaas-audit"); fi
for p in "${TARGET_PATHS[@]}"; do
  if [[ -e "$p" || -L "$p" ]]; then COLLISIONS+=("path:$p"); fi
done
if sudo nft list table inet iaas_egress >/dev/null 2>&1; then COLLISIONS+=("nft:inet iaas_egress"); fi
# The decision consumption ledger is an append-only approval audit ledger (not a
# boundary resource): it may pre-exist (e.g. a previous consumed execution), so
# it is NOT a collision - but an existing one must be a safe root-only dir.
if [[ -e "$CONSUME_DIR" ]]; then
  if [[ ! -d "$CONSUME_DIR" ]]; then
    PREFLIGHT_ERRS+=("consume_ledger_not_dir:$CONSUME_DIR")
  else
    cm="$(stat -c '%a' "$CONSUME_DIR")"
    if (( (8#$cm & 8#022) != 0 )); then PREFLIGHT_ERRS+=("consume_ledger_unsafe_perms:$CONSUME_DIR:$cm"); fi
  fi
fi

disk_avail_kb() {
  df -Pk "$1" | awk 'NR==2{print $4}'
}
WORST_KB=$(( STAGING_KB ))
if (( ALLOW_CLI_COPY )); then WORST_KB=$(( WORST_KB + CLI_KB )); fi
DISK_ERRS=()
declare -A SEEN_FS=()
for p in "$SRV_IAAS" "$EVIDENCE_DIR" "$DECISIONS_DIR" "$ETC_IAAS" "$OPT_IAAS" "$LIB_IAAS" "$SBIN"; do
  probe="$p"
  while [[ ! -e "$probe" && "$probe" != "/" ]]; do probe="$(dirname -- "$probe")"; done
  key="$(df -Pk "$probe" | awk 'NR==2{print $1}')"
  [[ -n "${SEEN_FS[$key]:-}" ]] && continue
  SEEN_FS[$key]=1
  avail="$(disk_avail_kb "$probe")"
  [[ "$avail" =~ ^[0-9]+$ ]] || avail=0
  if (( avail < WORST_KB + DISK_MIN_KIB )); then
    DISK_ERRS+=("fs:$key avail_kb=$avail worst_kb=$WORST_KB min_free_kb=$DISK_MIN_KIB")
  fi
done

if [[ "${#COLLISIONS[@]}" -gt 0 || "${#PREFLIGHT_ERRS[@]}" -gt 0 || "${#DISK_ERRS[@]}" -gt 0 ]]; then
  printf '== PREFLIGHT FAILED ==\n' >&2
  for c in "${COLLISIONS[@]:-}"; do [[ -n "$c" ]] && printf 'COLLISION %s\n' "$c" >&2; done
  for c in "${PREFLIGHT_ERRS[@]:-}"; do [[ -n "$c" ]] && printf 'PARENT %s\n' "$c" >&2; done
  for c in "${DISK_ERRS[@]:-}"; do [[ -n "$c" ]] && printf 'DISK %s\n' "$c" >&2; done
  if [[ "${#COLLISIONS[@]}" -gt 0 ]]; then die E_COLLISION "existing resource collision; refusing (no reuse, no partial apply)" 21; fi
  if [[ "${#PREFLIGHT_ERRS[@]}" -gt 0 ]]; then die E_PARENT "parent path missing or not traversable" 21; fi
  die E_DISK "disk free-space guard failed (need >= $DISK_MIN_KIB KiB free after worst-case $WORST_KB KiB on every target filesystem)" 22
fi

if (( EXECUTE == 0 )); then
  printf '== IAAS-FIELD-ENV-BOUNDARY-01-R1 Option B apply (DRY-RUN; no changes) ==\n'
  printf '[dry-run] preflight OK: no collisions, parents traversable, disk guard >= %s KiB after %s KiB\n' "$DISK_MIN_KIB" "$WORST_KB"
  printf '[dry-run] would verify HK decision: %s\n' "$HK_DECISION"
  printf '[dry-run] would create: group/user iaas-audit; dirs (/srv/iaas 0750 root:iaas-audit, input 0750, run 0700 iaas-audit, intake 1730, /etc/iaas 0750 root:iaas-audit, evidence 0750 root:iaas-audit, prestate/archive 0700 root, decisions/consumed 0700 root, /opt/iaas 0755, /usr/local/lib/iaas 0755)\n'
  printf '[dry-run] would install helpers into %s and %s + expected-ids manifest + egress config 0640\n' "$SBIN" "$EXPECTED_MANIFEST_DST"
  printf '[dry-run] would create nft table inet iaas_egress via helper init (structure verified) and sudoers %s (visudo validated)\n' "$SUDOERS_FILE"
  printf '[dry-run] EXCLUDED: 721MB codex CLI copy, real credential mirror\n'
  printf '== dry-run complete; no changes made ==\n'
  exit 0
fi

# --- 3) transactional apply ----------------------------------------------------
WORK="$(mktemp -d "${TMPDIR:-/tmp}/iaas-apply.XXXXXX")"
trap 'rm -rf -- "$WORK"' EXIT
MANIFEST="$PRESTATE_DIR/prestate-$EXECUTION_ID.json"

sudo install -d -m 0700 -o root -g root "$EVIDENCE_DIR" || die E_APPLY "cannot create evidence dir" 24
sudo install -d -m 0700 -o root -g root "$PRESTATE_DIR" || die E_APPLY "cannot create prestate dir" 24

# build prestate manifest BEFORE any other mutation
python3 - "$WORK/manifest.json" "$EXECUTION_ID" "$EXPECTED_CASE" "$EXPECTED_COMMIT" "$EXPECTED_MANIFEST_SHA" "$EXPECTED_HOST" \
  "$EVIDENCE_DIR" "$PRESTATE_DIR" "$HK_DECISION" "$HK_REVOCATIONS_DIR" <<'PY'
import hashlib, json, os, sys
from datetime import datetime, timezone
out, exec_id, case_id, commit, msha, host, ev, pre, dec, rev = sys.argv[1:11]
dec_sha = hashlib.sha256(open(dec, "rb").read()).hexdigest() if os.path.isfile(dec) else None
doc = {
    "schema": "iaas.env_boundary.prestate_manifest.1",
    "execution_id": exec_id, "case_id": case_id, "target_commit": commit,
    "target_manifest_sha256": msha, "target_host": host,
    "decision_sha256": dec_sha,
    "revocations_dir": rev,
    "created_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "prestate": {
        "group_iaas_audit_existed": False,
        "user_iaas_audit_existed": False,
        "paths_existed": {},
        "nft_table_existed": False,
        "parents": {},
    },
    "created": [
        {"seq": 1, "kind": "dir", "path": ev, "owner": "root", "group": "root", "mode": "0700"},
        {"seq": 2, "kind": "dir", "path": pre, "owner": "root", "group": "root", "mode": "0700"},
    ],
    "external_created": [],
    "status": "APPLY_IN_PROGRESS",
}
json.dump(doc, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
PY
for p in "${PARENTS[@]}"; do
  o="$(stat -c '%U|%G|%a' "$p" 2>/dev/null || true)"
  python3 - "$WORK/manifest.json" "$p" "$o" <<'PY'
import json, sys
m = json.load(open(sys.argv[1], encoding="utf-8"))
parts = sys.argv[3].split("|")
m["prestate"]["parents"][sys.argv[2]] = {"owner": parts[0] if len(parts) > 0 else None, "group": parts[1] if len(parts) > 1 else None, "mode": parts[2] if len(parts) > 2 else None}
json.dump(m, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=2)
PY
done
sudo install -m 0600 -o root -g root "$WORK/manifest.json" "$MANIFEST" || die E_MANIFEST_WRITE "cannot write prestate manifest" 24

manifest_write() {
  sudo install -m 0600 -o root -g root "$WORK/manifest.json" "$MANIFEST"
}
manifest_add_created() {
  # kind, path/name, owner, group, mode, extra_key(optional) extra_val(optional)
  python3 - "$WORK/manifest.json" "$@" <<'PY'
import json, sys
from datetime import datetime, timezone
path = sys.argv[1]
vals = sys.argv[2:]
kind, target, owner, group, mode = vals[:5]
extra = vals[5:]
m = json.load(open(path, encoding="utf-8"))
ent = {"seq": len(m["created"]) + 1, "kind": kind, "target": target, "owner": owner, "group": group, "mode": mode,
       "recorded_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
for i in range(0, len(extra) - 1, 2):
    ent[extra[i]] = extra[i + 1]
m["created"].append(ent)
json.dump(m, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
PY
  manifest_write
}
manifest_set_status() {
  python3 - "$WORK/manifest.json" "$1" <<'PY'
import json, sys
m = json.load(open(sys.argv[1], encoding="utf-8"))
m["status"] = sys.argv[2]
json.dump(m, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=2)
PY
  manifest_write
}

rollback_on_failure() {
  local reason="$1"
  printf 'APPLY STEP FAILED: %s -> invoking rollback with the same prestate manifest\n' "$reason" >&2
  local rb_report="$PRESTATE_DIR/rollback-report-$EXECUTION_ID.json"
  local rb_rc=0
  set +e
  bash "$SRC/rollback.sh" --execute --confirm-token ROLLBACK-IAAS-ENV-BOUNDARY-01 \
    --mode option-b --prestate-manifest "$MANIFEST" --triggered-by-apply \
    --failure-reason "$reason" --report "$rb_report"
  rb_rc=$?
  set -e
  printf 'rollback rc=%s report=%s\n' "$rb_rc" "$rb_report" >&2
  die E_APPLY_FAILED "apply failed ($reason); rollback executed rc=$rb_rc; no automatic re-run" 24
}

run_priv() {
  printf '+'
  printf ' %q' "$@"
  printf '\n'
  "$@"
}

# --- step: consume the HK decision atomically (single use) ---------------------
# the consume ledger directory is created if absent and recorded in the manifest
CONSUME_CREATED=0
DECISIONS_CREATED=0
if [[ ! -d "$DECISIONS_DIR" ]]; then
  sudo install -d -m 0700 -o root -g root "$DECISIONS_DIR" || rollback_on_failure "decisions dir"
  manifest_add_created "dir" "$DECISIONS_DIR" "root" "root" "0700"
  DECISIONS_CREATED=1
fi
if [[ ! -d "$CONSUME_DIR" ]]; then
  sudo install -d -m 0700 -o root -g root "$CONSUME_DIR" || rollback_on_failure "consume dir"
  manifest_add_created "dir" "$CONSUME_DIR" "root" "root" "0700"
  CONSUME_CREATED=1
fi

set +e
CONS_OUT="$(hk_verify --consume-ledger "$CONSUME_DIR" --execution-id "$EXECUTION_ID" 2>&1)"
CONS_RC=$?
set -e
printf 'HK decision verify+consume rc=%s: %s\n' "$CONS_RC" "$CONS_OUT"
if [[ "$CONS_RC" -ne 0 ]]; then
  # nothing but empty dirs created in this run; remove only what this run created
  if [[ "$CONSUME_CREATED" -eq 1 ]]; then
    sudo rmdir -- "$CONSUME_DIR" 2>/dev/null || true
  fi
  if [[ "$DECISIONS_CREATED" -eq 1 ]]; then
    sudo rmdir -- "$DECISIONS_DIR" 2>/dev/null || true
  fi
  sudo rm -f -- "$MANIFEST" 2>/dev/null || true
  sudo rmdir -- "$PRESTATE_DIR" "$EVIDENCE_DIR" 2>/dev/null || true
  printf '%s\n' "$CONS_OUT" >&2
  die E_HK_CONSUME "HK decision consumption failed (rc=$CONS_RC); no changes applied" 23
fi
CONSUMED_AT="$(date -u '+%Y-%m-%dT%H:%M:%SZ')"
manifest_add_created "hk_consumption" "$CONSUME_DIR/$(printf '%s' "$CONS_OUT" | python3 -c 'import json,sys; print(json.load(sys.stdin)["decision_id"])').consumed.json" "root" "root" "0600"

# --- step: group + user --------------------------------------------------------
sudo groupadd --system iaas-audit || rollback_on_failure "groupadd iaas-audit"
GID="$(getent group iaas-audit | awk -F: '{print $3}')"
manifest_add_created "group" "iaas-audit" "root" "root" "-" "gid" "$GID"
sudo useradd --system --gid iaas-audit --no-create-home --home-dir /nonexistent --shell /usr/sbin/nologin iaas-audit || rollback_on_failure "useradd iaas-audit"
UID_AUDIT="$(id -u iaas-audit)"
manifest_add_created "user" "iaas-audit" "root" "root" "-" "uid" "$UID_AUDIT"

# --- step: directories with fixed permissions (EB-N04) -------------------------
install_dir() { # path owner group mode
  local path="$1" owner="$2" group="$3" mode="$4"
  sudo install -d -m "$mode" -o "$owner" -g "$group" "$path" || return 1
  manifest_add_created "dir" "$path" "$owner" "$group" "$mode"
}
install_dir "$SRV_IAAS" "root" "iaas-audit" "0750" || rollback_on_failure "dir $SRV_IAAS"
install_dir "$INPUT_DIR" "root" "iaas-audit" "0750" || rollback_on_failure "dir $INPUT_DIR"
install_dir "$RUN_ROOT" "iaas-audit" "iaas-audit" "0700" || rollback_on_failure "dir $RUN_ROOT"
install_dir "$INTAKE_DIR" "root" "iaas-audit" "1730" || rollback_on_failure "dir $INTAKE_DIR"
install_dir "$EVIDENCE_DIR" "root" "iaas-audit" "0750" || rollback_on_failure "dir chmod $EVIDENCE_DIR"
install_dir "$ARCHIVE_DIR" "root" "root" "0700" || rollback_on_failure "dir $ARCHIVE_DIR"
install_dir "$ETC_IAAS" "root" "iaas-audit" "0750" || rollback_on_failure "dir $ETC_IAAS"
install_dir "$OPT_IAAS" "root" "root" "0755" || rollback_on_failure "dir $OPT_IAAS"
install_dir "$LIB_IAAS" "root" "root" "0755" || rollback_on_failure "dir $LIB_IAAS"

# --- step: root-owned helpers --------------------------------------------------
install_file() { # src dst owner group mode
  local s="$1" d="$2" o="$3" g="$4" m="$5"
  sudo install -m "$m" -o "$o" -g "$g" "$s" "$d" || return 1
  manifest_add_created "file" "$d" "$o" "$g" "$m"
}
for pair in "${HELPERS[@]}"; do
  s="${pair%%:*}"; d="${pair##*:}"
  install_file "$SRC/$s" "$SBIN/$d" "root" "root" "0755" || rollback_on_failure "install helper $d"
done
install_file "$SRC/expected-ids.manifest.json" "$EXPECTED_MANIFEST_DST" "root" "root" "0644" || rollback_on_failure "install expected-ids manifest"

# --- step: egress allowlist config (root-owned; empty = deny all) --------------
install_file "$SRC/egress-allowlist.conf.template" "$EGRESS_CONF" "root" "iaas-audit" "0640" || rollback_on_failure "install egress allowlist config"

# --- step: nft table init (structure verified inside the helper) ---------------
set +e
sudo "$SBIN/iaas-egress-allow" init
NFT_RC=$?
set -e
if [[ "$NFT_RC" -ne 0 ]]; then rollback_on_failure "egress helper init rc=$NFT_RC"; fi
manifest_add_created "nft_table" "inet iaas_egress" "root" "root" "-"

# --- step: sudoers fragment + visudo validation --------------------------------
install_file "$SRC/sudoers-iaas-audit" "$SUDOERS_FILE" "root" "root" "0440" || rollback_on_failure "install sudoers"
if ! sudo visudo -c -f "$SUDOERS_FILE" >/dev/null 2>&1; then
  rollback_on_failure "visudo validation failed"
fi

manifest_set_status "APPLIED"

# --- post-apply report (read-only summary) -------------------------------------
python3 - "$WORK/manifest.json" "$WORK/apply-report.json" "$EXECUTION_ID" "$CONSUMED_AT" "$UID_AUDIT" "$GID" <<'PY'
import json, sys
from datetime import datetime, timezone
m = json.load(open(sys.argv[1], encoding="utf-8"))
doc = {
    "schema": "iaas.env_boundary.apply_report.1",
    "execution_id": sys.argv[3], "case_id": m.get("case_id"),
    "decision_sha256": m.get("decision_sha256"),
    "target_commit": m.get("target_commit"), "target_manifest_sha256": m.get("target_manifest_sha256"),
    "target_host": m.get("target_host"),
    "status": "APPLIED", "consumed_at_utc": sys.argv[4],
    "iaas_audit_uid": int(sys.argv[5]) if sys.argv[5].isdigit() else None,
    "iaas_audit_gid": int(sys.argv[6]) if sys.argv[6].isdigit() else None,
    "created_count": len(m.get("created", [])),
    "created": m.get("created", []),
    "excluded_from_first_boundary_build": ["codex_cli_copy_721MB", "real_credential_mirror"],
    "finished_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
}
json.dump(doc, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=2)
PY
sudo install -m 0600 -o root -g root "$WORK/apply-report.json" "$PRESTATE_DIR/apply-report-$EXECUTION_ID.json" || true

printf '== post-apply read-only summary ==\n'
id iaas-audit || true
sudo "$SBIN/iaas-egress-allow" status | head -25 || true
printf 'DART units (unchanged): '
systemctl is-active dart-monitor dart-collab codex-watch actions.runner.rhk103-dart.oracle-dart2 || true
printf '\nOption B R1 apply complete. Evidence dir kept root:iaas-audit 0750; prestate manifest=%s\n' "$MANIFEST"
exit 0
