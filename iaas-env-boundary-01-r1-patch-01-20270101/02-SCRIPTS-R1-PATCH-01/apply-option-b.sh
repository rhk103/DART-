#!/usr/bin/env bash
# ============================================================================
# IAAS-FIELD-ENV-BOUNDARY-01-R1-PATCH-01 (EB-R1-01 / EB-R1-02 / EB-R1-03)
# apply-option-b.sh — transactional Option B installer
#
# DEFAULT IS DRY-RUN (read-only preflight + plan). Nothing is changed until
# ALL of the following are given with --execute:
#     --confirm-token APPLY-IAAS-ENV-BOUNDARY-01-B
#     --hk-decision FILE --hk-signature FILE --hk-allowed-signers FILE
#     --hk-revocations-dir DIR --hk-consume-ledger DIR --execution-id EXEC-...
#     --expected-case ID --expected-commit HEX40
#     --expected-manifest-sha256 HEX64 --expected-host HOST_ID
#
# R1-PATCH-01 changes vs R1 (36340c64):
#   EB-R1-01 : the root-only consumption ledger is consumed by the restricted
#              trusted component: apply invokes verify-hk-decision.sh through
#              `sudo -n` (real uid 0) and then re-reads the consumption record
#              from the root-only ledger (binding decision sha, execution id,
#              host, commit, measured manifest sha) as a mandatory condition.
#              The consumption ledger path is FIXED to
#              /var/lib/iaas-decisions/consumed (no env override; no widening
#              of ownership/permissions).
#   EB-R1-02 : (a) execution profile separation: production profile refuses
#              --hk-now / --verifier / --scripts-dir / non-empty
#              IAAS_ROOT_PREFIX; offline-test allows them explicitly;
#              (b) MEASURED target binding: apply re-hashes the actual
#              installable artifacts against ARTIFACT-MANIFEST.sha256 whose
#              own sha256 must equal the signed target_manifest_sha256
#              (any modified/missing/extra artifact => rc28, zero changes;
#              if $SRC is a git checkout, HEAD must equal --expected-commit);
#              (c) MEASURED host identity: /etc/machine-id -> host id must
#              equal --expected-host and the signed target_host; (d) trusted
#              time: production uses the system clock; (e) execution limits
#              from the signed decision are enforced: elapsed wall time,
#              evidence output volume, temp storage, minimum free disk, and
#              the zero limits (model requests / paid usage / credential
#              access / production DB ops) are validated == 0 by the verifier.
#   EB-R1-03 : the final apply report install failure is NOT ignored (it
#              triggers rollback, rc24); DART unaffected verification is an
#              explicit gate (4/4 units active + sshd:22 + postgres:5432);
#              if unverified the run exits rc28 and never reports overall
#              success. State tokens are separated:
#              APPLIED != APPLY_EVIDENCE_COMPLETE != DART_UNAFFECTED_VERIFIED
#              != BOUNDARY_ACCEPTED (always false).
#
# Never restarts or edits DART services, never changes opc's sudo, never edits
# firewalld or the `ip filter` / `ip6 filter` tables.
# ============================================================================
set -euo pipefail
umask 022

PROFILE="${IAAS_EXECUTION_PROFILE:-production}"
case "$PROFILE" in
  production|offline-test) : ;;
  *) printf 'ERROR[E_PROFILE]: invalid IAAS_EXECUTION_PROFILE\n' >&2; exit 2 ;;
esac

PREFIX="${IAAS_ROOT_PREFIX:-}"
EXECUTE=0
CONFIRM=""
ALLOW_AUTH_MIRROR=0
ALLOW_CLI_COPY=0
SRC="$(cd -- "$(dirname -- "$0")" && pwd)"
SRC_OVERRIDE=0
VERIFIER=""
VERIFIER_OVERRIDE=0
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
DISK_MIN_KIB="2097152"   # 2 GiB floor free AFTER worst case (EB-N05)
STAGING_KB="4096"
CLI_KB="760000"
ARTIFACT_SET=(apply-option-b.sh rollback.sh verify-hk-decision.sh verify-boundary-negatives.sh \
  run-isolated-audit.sh iaas-egress-allow.sh iaas-collector.py expected-ids.manifest.json \
  sudoers-iaas-audit egress-allowlist.conf.template)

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
  Without --execute this is a dry-run (read-only preflight + plan).
  --hk-now / --scripts-dir / --verifier are ONLY accepted with
  IAAS_EXECUTION_PROFILE=offline-test (offline regression harness).
  --allow-auth-mirror / --allow-cli-copy are REFUSED (exit 25 / 26).
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --execute)            EXECUTE=1; shift ;;
    --confirm-token)      CONFIRM="${2:-}"; shift 2 ;;
    --allow-auth-mirror)  ALLOW_AUTH_MIRROR=1; shift ;;
    --allow-cli-copy)     ALLOW_CLI_COPY=1; shift ;;
    --scripts-dir)        SRC="${2:-}"; SRC_OVERRIDE=1; shift 2 ;;
    --verifier)           VERIFIER="${2:-}"; VERIFIER_OVERRIDE=1; shift 2 ;;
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

# --- EB-R1-02: execution profile separation -----------------------------------
# the consumption ledger path is fixed in EVERY profile (no env override at all)
[[ -z "${IAAS_CONSUME_DIR:-}" ]] || die E_PROFILE "IAAS_CONSUME_DIR override is forbidden (single fixed consumption ledger)" 2
if [[ "$PROFILE" == "production" ]]; then
  [[ -z "$PREFIX" ]] || die E_PROFILE "IAAS_ROOT_PREFIX is forbidden in the production profile" 2
  [[ -z "$HK_NOW" ]] || die E_PROFILE "--hk-now is forbidden in the production profile (trusted system time is used)" 2
  (( VERIFIER_OVERRIDE == 0 )) || die E_PROFILE "--verifier override is forbidden in the production profile" 2
  (( SRC_OVERRIDE == 0 )) || die E_PROFILE "--scripts-dir override is forbidden in the production profile" 2
fi

[[ "$EXPECTED_OPTION" == "option-b" ]] || die E_OPTION "only Option B is implemented (got $EXPECTED_OPTION)" 2
[[ "$(id -un)" == "opc" ]] || die E_USER "run as opc (uses existing passwordless sudo)" 4
command -v sudo >/dev/null 2>&1 || die E_SUDO "sudo not found" 4
sudo -n true || die E_SUDO "passwordless sudo is not available for opc" 4

if (( ALLOW_AUTH_MIRROR )); then
  die E_AUTH_MIRROR_EXCLUDED_BY_R1 "real credential mirror is excluded from the boundary build (synthetic fixture only); flag refused" 25
fi
if (( ALLOW_CLI_COPY )); then
  die E_CLI_COPY_EXCLUDED_BY_R1 "721MB codex CLI copy is excluded from the boundary build; flag refused" 26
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
CONSUME_DIR="$DECISIONS_DIR/consumed"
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
TRAVERSE_PARENTS=("$PREFIX/srv" "$PREFIX/var/lib" "$PREFIX/etc" "$PREFIX/usr/local/sbin" "$PREFIX/usr/local/lib")

for t in bwrap nft useradd groupadd getent install visudo ss systemctl df; do
  command -v "$t" >/dev/null 2>&1 || die E_TOOL "required tool missing: $t" 5
done
for f in iaas-collector.py iaas-egress-allow.sh run-isolated-audit.sh \
         verify-boundary-negatives.sh verify-hk-decision.sh \
         expected-ids.manifest.json sudoers-iaas-audit egress-allowlist.conf.template \
         rollback.sh ARTIFACT-MANIFEST.sha256; do
  [[ -f "$SRC/$f" ]] || die E_SRC "missing install source file: $SRC/$f" 5
done

# --- EB-R1-02: MEASURE the actual installable artifacts -----------------------
# ARTIFACT-MANIFEST.sha256 must list EXACTLY the fixed artifact set with exact
# sha256 per file. Its own sha256 must equal --expected-manifest-sha256 (which
# the signed decision binds as target_manifest_sha256). Any modified, missing
# or extra artifact is refused before consumption with zero changes.
MEASURE_JSON="$(python3 - "$SRC" "${ARTIFACT_SET[@]}" <<'PY'
import hashlib, json, os, sys
src = sys.argv[1]
expected_set = sorted(sys.argv[2:])
mpath = os.path.join(src, "ARTIFACT-MANIFEST.sha256")
out = {"ok": False}
if not os.path.isfile(mpath):
    out["reason"] = "artifact_manifest_missing"
    print(json.dumps(out)); sys.exit(0)
raw = open(mpath, "rb").read()
out["manifest_sha256"] = hashlib.sha256(raw).hexdigest()
entries = {}
try:
    for line in raw.decode("utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) != 2 or len(parts[0]) != 64:
            raise ValueError("bad line")
        entries[parts[1]] = parts[0]
except Exception:
    out["reason"] = "artifact_manifest_format_invalid"
    print(json.dumps(out)); sys.exit(0)
if sorted(entries.keys()) != expected_set:
    out["reason"] = "artifact_set_mismatch"
    out["extra"] = sorted(set(entries) - set(expected_set))
    out["missing"] = sorted(set(expected_set) - set(entries))
    print(json.dumps(out)); sys.exit(0)
mismatch = []
for name in expected_set:
    fp = os.path.join(src, name)
    if not os.path.isfile(fp):
        mismatch.append(name + ":missing")
        continue
    h = hashlib.sha256(open(fp, "rb").read()).hexdigest()
    if h != entries[name]:
        mismatch.append(name + ":sha_mismatch")
out["mismatch"] = mismatch
out["ok"] = not mismatch
out["file_count"] = len(expected_set)
print(json.dumps(out))
PY
)"
MEASURE_OK="$(printf '%s' "$MEASURE_JSON" | python3 -c 'import json,sys; print("1" if json.load(sys.stdin).get("ok") else "0")')"
MEASURED_MANIFEST_SHA="$(printf '%s' "$MEASURE_JSON" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("manifest_sha256",""))')"
if [[ "$MEASURE_OK" != "1" ]]; then
  die E_TARGET_MEASUREMENT "installable artifacts do not match ARTIFACT-MANIFEST.sha256 ($MEASURE_JSON)" 28
fi
if [[ -n "$EXPECTED_MANIFEST_SHA" && "$EXPECTED_MANIFEST_SHA" != "$MEASURED_MANIFEST_SHA" ]]; then
  die E_TARGET_MEASUREMENT "--expected-manifest-sha256 does not equal the MEASURED artifact manifest sha256 ($MEASURED_MANIFEST_SHA)" 28
fi

# commit binding: when $SRC is a git checkout, HEAD must equal --expected-commit
COMMIT_BINDING="SIGNED_MATCH_ONLY_NO_VCS"
if [[ -n "$EXPECTED_COMMIT" ]]; then
  if [[ -d "$SRC/.git" ]] && command -v git >/dev/null 2>&1; then
    HEAD_SHA="$(git -C "$SRC" rev-parse HEAD 2>/dev/null || true)"
    [[ -n "$HEAD_SHA" ]] || die E_TARGET_COMMIT "cannot read git HEAD of $SRC" 28
    [[ "$HEAD_SHA" == "$EXPECTED_COMMIT" ]] || die E_TARGET_COMMIT "git HEAD $HEAD_SHA does not equal --expected-commit $EXPECTED_COMMIT" 28
    COMMIT_BINDING="VCS_HEAD_VERIFIED"
  fi
fi

# --- EB-R1-02: MEASURE host identity ------------------------------------------
HOST_MEASURED="$(python3 - "$PREFIX/etc/machine-id" <<'PY'
import hashlib, os, re, sys
p = sys.argv[1]
try:
    raw = open(p, "r", encoding="utf-8").read().strip()
except OSError:
    print(""); sys.exit(0)
if not re.match(r"^[0-9a-fA-F]{8,64}$", raw):
    print(""); sys.exit(0)
print("iaas-host-v1-" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32])
PY
)"
[[ -n "$HOST_MEASURED" ]] || die E_HOST_ID "cannot measure host identity from $PREFIX/etc/machine-id" 20
if [[ -n "$EXPECTED_HOST" && "$EXPECTED_HOST" != "$HOST_MEASURED" ]]; then
  die E_HOST_MISMATCH "--expected-host does not equal the measured host identity ($HOST_MEASURED)" 20
fi

# --- HK argument completeness (required for --execute) ------------------------
if (( EXECUTE )); then
  [[ "$CONFIRM" == "APPLY-IAAS-ENV-BOUNDARY-01-B" ]] || die E_CONFIRM "missing or wrong --confirm-token" 4
  for v in HK_DECISION HK_SIGNATURE HK_SIGNERS HK_REVOCATIONS_DIR HK_CONSUME_LEDGER EXECUTION_ID EXPECTED_CASE EXPECTED_COMMIT EXPECTED_MANIFEST_SHA EXPECTED_HOST; do
    [[ -n "${!v}" ]] || die E_HK_ARGS "missing HK binding argument: $v" 20
  done
  [[ "$EXECUTION_ID" =~ ^EXEC-[A-Za-z0-9._-]{1,64}$ ]] || die E_HK_ARGS "invalid --execution-id" 20
  [[ "$EXPECTED_COMMIT" =~ ^[0-9a-f]{40}$ ]] || die E_HK_ARGS "--expected-commit must be 40 hex" 20
  [[ "$EXPECTED_MANIFEST_SHA" =~ ^[0-9a-f]{64}$ ]] || die E_HK_ARGS "--expected-manifest-sha256 must be 64 hex" 20
  # EB-R1-02 §7.3: the approved consumption ledger and the ledger actually used
  # must be one and the same path.
  [[ "$HK_CONSUME_LEDGER" == "$CONSUME_DIR" ]] || die E_CONSUME_LEDGER_MISMATCH "--hk-consume-ledger must be the fixed authoritative path $CONSUME_DIR" 20
fi

# --- extract signed execution limits (numeric, already validated by verifier) -
LIMIT_ELAPSED=""
LIMIT_OUTPUT=""
LIMIT_TEMP=""
LIMIT_MINDISK=""
if [[ -n "$HK_DECISION" && -r "$HK_DECISION" ]]; then
  LIMIT_LINE="$(python3 - "$HK_DECISION" <<'PY'
import json, sys
try:
    d = json.load(open(sys.argv[1], encoding="utf-8"))
    l = d.get("decision_scope", {}).get("execution_limits", {})
    vals = [l.get(k) for k in ("max_elapsed_seconds", "max_output_volume_bytes", "max_temp_storage_bytes", "min_free_disk_bytes")]
    if not all(isinstance(v, int) and not isinstance(v, bool) for v in vals):
        print(""); sys.exit(0)
    print(" ".join(str(v) for v in vals))
except Exception:
    print("")
PY
)"
  if [[ -n "$LIMIT_LINE" ]]; then
    read -r LIMIT_ELAPSED LIMIT_OUTPUT LIMIT_TEMP LIMIT_MINDISK <<< "$LIMIT_LINE"
  fi
fi

# --- 1) HK decision verification (no consumption yet; runs as opc) ------------
hk_args() {
  local args=(--decision "$HK_DECISION" --signature "$HK_SIGNATURE" --allowed-signers "$HK_SIGNERS"
    --decision-type EXECUTION_APPROVAL --case "$EXPECTED_CASE"
    --target-commit "$EXPECTED_COMMIT" --target-manifest-sha256 "$MEASURED_MANIFEST_SHA"
    --target-host "$HOST_MEASURED" --option "$EXPECTED_OPTION"
    --action-required "$ACTION_REQUIRED" --revocations-dir "$HK_REVOCATIONS_DIR")
  if [[ -n "$HK_NOW" ]]; then args+=(--now "$HK_NOW"); fi
  printf '%s\0' "${args[@]}"
}

if (( EXECUTE )); then
  mapfile -d '' HK_BASE_ARGS < <(hk_args)
  set +e
  HK_OUT="$(bash "$VERIFIER" "${HK_BASE_ARGS[@]}" 2>&1)"
  HK_RC=$?
  set -e
  if [[ "$HK_RC" -ne 0 ]]; then
    printf '%s\n' "$HK_OUT" >&2
    die E_HK_DECISION "HK EXECUTION_APPROVAL verification failed (rc=$HK_RC)" 20
  fi
  printf 'HK decision verified (pre-consume): %s\n' "$HK_OUT"
  # EB-R1-02: declared limits are required at execution time.
  [[ -n "$LIMIT_ELAPSED" && -n "$LIMIT_OUTPUT" && -n "$LIMIT_TEMP" && -n "$LIMIT_MINDISK" ]] || \
    die E_LIMITS "signed execution_limits are incomplete; refusing to execute" 27
fi

# --- 2) preflight: parent traverse, collisions, disk guard, limits ------------
PREFLIGHT_ERRS=()
COLLISIONS=()
for p in "${PARENTS[@]}"; do
  [[ -d "$p" ]] || { PREFLIGHT_ERRS+=("parent_missing:$p"); continue; }
done
for p in "${TRAVERSE_PARENTS[@]}"; do
  if [[ -d "$p" ]]; then
    pm="$(stat -c '%a' "$p")"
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
if [[ -e "$CONSUME_DIR" ]]; then
  if [[ ! -d "$CONSUME_DIR" ]]; then
    PREFLIGHT_ERRS+=("consume_ledger_not_dir:$CONSUME_DIR")
  else
    cm="$(stat -c '%a' "$CONSUME_DIR")"
    cu="$(stat -c '%u' "$CONSUME_DIR")"
    if (( (8#$cm & 8#022) != 0 )); then PREFLIGHT_ERRS+=("consume_ledger_unsafe_perms:$CONSUME_DIR:$cm"); fi
    if [[ "$cu" != "0" ]]; then PREFLIGHT_ERRS+=("consume_ledger_not_root_owned:$CONSUME_DIR:$cu"); fi
  fi
fi

LIMIT_ERRS=()
# EB-R1-02: declared limits participate in preflight.
REQ_FREE_KB="$DISK_MIN_KIB"
if [[ -n "$LIMIT_MINDISK" ]]; then
  LIMIT_MINDISK_KB=$(( LIMIT_MINDISK / 1024 ))
  if (( LIMIT_MINDISK_KB > REQ_FREE_KB )); then REQ_FREE_KB="$LIMIT_MINDISK_KB"; fi
fi
if [[ -n "$LIMIT_TEMP" ]] && (( LIMIT_TEMP < STAGING_KB * 1024 )); then
  LIMIT_ERRS+=("max_temp_storage_bytes($LIMIT_TEMP) < staging worst case ($(( STAGING_KB * 1024 )))")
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
  if (( avail < WORST_KB + REQ_FREE_KB )); then
    DISK_ERRS+=("fs:$key avail_kb=$avail worst_kb=$WORST_KB min_free_kb=$REQ_FREE_KB")
  fi
done

if [[ "${#COLLISIONS[@]}" -gt 0 || "${#PREFLIGHT_ERRS[@]}" -gt 0 || "${#DISK_ERRS[@]}" -gt 0 || "${#LIMIT_ERRS[@]}" -gt 0 ]]; then
  printf '== PREFLIGHT FAILED ==\n' >&2
  for c in "${COLLISIONS[@]:-}"; do [[ -n "$c" ]] && printf 'COLLISION %s\n' "$c" >&2; done
  for c in "${PREFLIGHT_ERRS[@]:-}"; do [[ -n "$c" ]] && printf 'PARENT %s\n' "$c" >&2; done
  for c in "${DISK_ERRS[@]:-}"; do [[ -n "$c" ]] && printf 'DISK %s\n' "$c" >&2; done
  for c in "${LIMIT_ERRS[@]:-}"; do [[ -n "$c" ]] && printf 'LIMIT %s\n' "$c" >&2; done
  if [[ "${#COLLISIONS[@]}" -gt 0 ]]; then die E_COLLISION "existing resource collision; refusing (no reuse, no partial apply)" 21; fi
  if [[ "${#PREFLIGHT_ERRS[@]}" -gt 0 ]]; then die E_PARENT "preflight path/ledger check failed" 21; fi
  if [[ "${#LIMIT_ERRS[@]}" -gt 0 ]]; then die E_LIMITS "signed execution_limits cannot be satisfied" 27; fi
  die E_DISK "disk free-space guard failed (need >= $REQ_FREE_KB KiB free after worst-case $WORST_KB KiB on every target filesystem)" 22
fi

if (( EXECUTE == 0 )); then
  printf '== IAAS-FIELD-ENV-BOUNDARY-01-R1-PATCH-01 Option B apply (DRY-RUN; no changes) ==\n'
  printf '[dry-run] measured artifacts: %s files OK, artifact manifest sha256=%s\n' "${#ARTIFACT_SET[@]}" "$MEASURED_MANIFEST_SHA"
  printf '[dry-run] measured host identity: %s (commit binding %s)\n' "$HOST_MEASURED" "$COMMIT_BINDING"
  printf '[dry-run] preflight OK: no collisions, parents traversable, disk guard >= %s KiB after %s KiB\n' "$REQ_FREE_KB" "$WORST_KB"
  printf '[dry-run] would verify HK decision: %s\n' "$HK_DECISION"
  printf '[dry-run] would consume via sudo (root-only ledger) %s\n' "$CONSUME_DIR"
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
REPORT_FILE="$PRESTATE_DIR/apply-report-$EXECUTION_ID.json"
START_EPOCH="$(date +%s)"
MUTATED=0
CREATED_EV_DIR=0

output_bytes() {
  python3 - "$MANIFEST" "$REPORT_FILE" "$PRESTATE_DIR/rollback-report-$EXECUTION_ID.json" <<'PY'
import os, sys
n = 0
for p in sys.argv[1:]:
    try:
        n += os.path.getsize(p)
    except OSError:
        pass
print(n)
PY
}

cleanup_pre_mutation() {
  sudo rm -f -- "$MANIFEST" 2>/dev/null || true
  sudo rmdir -- "$PRESTATE_DIR" "$EVIDENCE_DIR" 2>/dev/null || true
}

limits_fail() {
  local what="$1"
  printf 'EXECUTION LIMIT EXCEEDED: %s\n' "$what" >&2
  if [[ "$MUTATED" -eq 1 ]]; then
    rollback_on_failure "execution limit exceeded: $what"
  fi
  cleanup_pre_mutation
  die E_LIMITS "signed execution limit exceeded before mutation: $what" 27
}

enforce_limits() {
  local now elapsed
  now="$(date +%s)"
  elapsed=$(( now - START_EPOCH ))
  if [[ -n "$LIMIT_ELAPSED" ]] && (( elapsed > LIMIT_ELAPSED )); then
    limits_fail "max_elapsed_seconds elapsed=${elapsed} limit=${LIMIT_ELAPSED}"
  fi
  if [[ -n "$LIMIT_OUTPUT" ]]; then
    local ob
    ob="$(output_bytes)"
    if (( ob > LIMIT_OUTPUT )); then
      limits_fail "max_output_volume_bytes output=${ob} limit=${LIMIT_OUTPUT}"
    fi
  fi
  if [[ -n "$LIMIT_TEMP" ]]; then
    local tb
    tb="$(du -sk -- "$WORK" 2>/dev/null | awk '{print $1*1024}')"
    [[ "$tb" =~ ^[0-9]+$ ]] || tb=0
    if (( tb > LIMIT_TEMP )); then
      limits_fail "max_temp_storage_bytes temp=${tb} limit=${LIMIT_TEMP}"
    fi
  fi
}

rollback_on_failure() {
  local reason="$1"
  printf 'APPLY STEP FAILED: %s -> invoking rollback with the same prestate manifest\n' "$reason" >&2
  local rb_report="$PRESTATE_DIR/rollback-report-$EXECUTION_ID.json"
  local rb_rc=0
  if [[ ! -f "$MANIFEST" ]]; then
    die E_APPLY_FAILED "apply failed before prestate manifest existed ($reason); no mutation performed" 24
  fi
  set +e
  bash "$SRC/rollback.sh" --execute --confirm-token ROLLBACK-IAAS-ENV-BOUNDARY-01 \
    --mode option-b --prestate-manifest "$MANIFEST" --triggered-by-apply \
    --failure-reason "$reason" --report "$rb_report"
  rb_rc=$?
  set -e
  printf 'rollback rc=%s report=%s\n' "$rb_rc" "$rb_report" >&2
  die E_APPLY_FAILED "apply failed ($reason); rollback executed rc=$rb_rc; no automatic re-run" 24
}

sudo install -d -m 0700 -o root -g root "$EVIDENCE_DIR" || die E_APPLY "cannot create evidence dir" 24
CREATED_EV_DIR=1
sudo install -d -m 0700 -o root -g root "$PRESTATE_DIR" || die E_APPLY "cannot create prestate dir" 24

# build prestate manifest BEFORE any other mutation
python3 - "$WORK/manifest.json" "$EXECUTION_ID" "$EXPECTED_CASE" "$EXPECTED_COMMIT" "$MEASURED_MANIFEST_SHA" "$HOST_MEASURED" \
  "$EVIDENCE_DIR" "$PRESTATE_DIR" "$HK_DECISION" "$HK_REVOCATIONS_DIR" "$LIMIT_ELAPSED" "$LIMIT_OUTPUT" "$LIMIT_TEMP" "$LIMIT_MINDISK" <<'PY'
import hashlib, json, os, sys
from datetime import datetime, timezone
(out, exec_id, case_id, commit, msha, host, ev, pre, dec, rev,
 le, lo, lt, lm) = sys.argv[1:15]
dec_sha = hashlib.sha256(open(dec, "rb").read()).hexdigest() if os.path.isfile(dec) else None
doc = {
    "schema": "iaas.env_boundary.prestate_manifest.1",
    "execution_id": exec_id, "case_id": case_id, "target_commit": commit,
    "target_manifest_sha256": msha, "target_host": host,
    "decision_sha256": dec_sha,
    "revocations_dir": rev,
    "execution_limits": {
        "max_elapsed_seconds": int(le) if le.isdigit() else None,
        "max_output_volume_bytes": int(lo) if lo.isdigit() else None,
        "max_temp_storage_bytes": int(lt) if lt.isdigit() else None,
        "min_free_disk_bytes": int(lm) if lm.isdigit() else None,
    },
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
enforce_limits

manifest_write() {
  sudo install -m 0600 -o root -g root "$WORK/manifest.json" "$MANIFEST" || die E_MANIFEST_WRITE "cannot update prestate manifest" 24
  enforce_limits
}
manifest_add_created() {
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

# --- step: consume the HK decision atomically as root (EB-R1-01) ---------------
if [[ ! -d "$DECISIONS_DIR" ]]; then
  sudo install -d -m 0700 -o root -g root "$DECISIONS_DIR" || rollback_on_failure "decisions dir"
  manifest_add_created "dir" "$DECISIONS_DIR" "root" "root" "0700"
fi
if [[ ! -d "$CONSUME_DIR" ]]; then
  sudo install -d -m 0700 -o root -g root "$CONSUME_DIR" || rollback_on_failure "consume dir"
  manifest_add_created "dir" "$CONSUME_DIR" "root" "root" "0700"
fi

# The root-only consumption ledger is consumed by the restricted trusted
# component: invoke the verifier via sudo so its effective uid is 0.
set +e
CONS_OUT="$(sudo -n bash "$VERIFIER" "${HK_BASE_ARGS[@]}" --consume-ledger "$CONSUME_DIR" --execution-id "$EXECUTION_ID" 2>&1)"
CONS_RC=$?
set -e
printf 'HK decision verify+consume (via sudo, root) rc=%s: %s\n' "$CONS_RC" "$CONS_OUT"
if [[ "$CONS_RC" -ne 0 ]]; then
  # nothing but empty dirs created in this run; remove only what this run created
  if [[ ! -e "$CONSUME_DIR/$(python3 -c 'import json,sys
try: print(json.loads(sys.argv[1]).get("decision_id","x") + ".consumed.json")
except Exception: print("x")' "$CONS_OUT")" ]]; then :; fi
  cleanup_pre_mutation
  printf '%s\n' "$CONS_OUT" >&2
  die E_HK_CONSUME "HK decision consumption failed (rc=$CONS_RC); no changes applied" 23
fi

# live decision id from the signed record
DECISION_ID="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1], encoding="utf-8"))["decision_id"])' "$HK_DECISION")"
DECISION_SHA="$(sha256sum -- "$HK_DECISION" | awk '{print $1}')"
CONS_FILE="$CONSUME_DIR/$DECISION_ID.consumed.json"
# EB-R1-01: mandatory re-read of the consumption record from the root-only
# ledger and binding verification against this execution.
set +e
RB_OUT="$(sudo -n python3 - "$CONS_FILE" "$DECISION_ID" "$DECISION_SHA" "$EXECUTION_ID" "$HOST_MEASURED" \
  "$EXPECTED_COMMIT" "$MEASURED_MANIFEST_SHA" "$EXPECTED_CASE" "$CONS_OUT" <<'PY'
import hashlib, json, os, sys
(path, did, dsha, exec_id, host, commit, msha, case_id, cons_out) = sys.argv[1:10]
def fail(code, detail=""):
    print(json.dumps({"ok": False, "reason_codes": [code], "detail": detail}))
    sys.exit(1)
if not os.path.isfile(path):
    fail("HK_CONSUME_READBACK_MISSING")
raw = open(path, "rb").read()
try:
    rec = json.loads(raw.decode("utf-8"))
except Exception:
    fail("HK_CONSUME_READBACK_CORRUPT")
want = {
    "decision_id": did, "decision_sha256": dsha, "execution_id": exec_id,
    "target_host": host, "target_commit": commit, "target_manifest_sha256": msha,
    "case_id": case_id, "decision_type": "EXECUTION_APPROVAL",
    "verified_action": "apply-option-b", "consumed_by_uid": 0,
}
for k, v in want.items():
    if rec.get(k) != v:
        fail("HK_CONSUME_READBACK_MISMATCH:%s" % k, "%r != %r" % (rec.get(k), v))
try:
    out = json.loads(cons_out)
    if out.get("consumption_file_sha256") != hashlib.sha256(raw).hexdigest():
        fail("HK_CONSUME_READBACK_SHA_MISMATCH")
except Exception:
    fail("HK_CONSUME_READBACK_OUTPUT_INVALID")
print(json.dumps({"ok": True, "consumption_file_sha256": hashlib.sha256(raw).hexdigest(),
                  "consumed_at": rec.get("consumed_at")}))
PY
)"
RB_RC=$?
set -e
if [[ "$RB_RC" -ne 0 ]]; then
  printf '%s\n' "$RB_OUT" >&2
  die E_HK_CONSUME "consumption readback from the root-only ledger failed (rc=$RB_RC); no changes applied" 23
fi
CONSUMED_AT="$(printf '%s' "$RB_OUT" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("consumed_at",""))')"
CONSUMED_FILE_SHA="$(printf '%s' "$RB_OUT" | python3 -c 'import json,sys; print(json.load(sys.stdin)["consumption_file_sha256"])')"
manifest_add_created "hk_consumption" "$CONS_FILE" "root" "root" "0600" "decision_sha256" "$DECISION_SHA" "consumption_file_sha256" "$CONSUMED_FILE_SHA"

# --- step: group + user --------------------------------------------------------
MUTATED=1
sudo groupadd --system iaas-audit || rollback_on_failure "groupadd iaas-audit"
GID="$(getent group iaas-audit | awk -F: '{print $3}')"
manifest_add_created "group" "iaas-audit" "root" "root" "-" "gid" "$GID"
sudo useradd --system --gid iaas-audit --no-create-home --home-dir /nonexistent --shell /usr/sbin/nologin iaas-audit || rollback_on_failure "useradd iaas-audit"
UID_AUDIT="$(id -u iaas-audit)"
manifest_add_created "user" "iaas-audit" "root" "root" "-" "uid" "$UID_AUDIT"

# --- step: directories with fixed permissions ---------------------------------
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

# --- step: DART unaffected verification (EB-R1-03 explicit gate) ---------------
ACTIVE_COUNT="$(systemctl is-active dart-monitor dart-collab codex-watch actions.runner.rhk103-dart.oracle-dart2 2>/dev/null | grep -c '^active$' || true)"
SSHD_OK=0; PG_OK=0
if ss -ltn 2>/dev/null | grep -Eq '[:.]22[[:space:]]'; then SSHD_OK=1; fi
if ss -ltn 2>/dev/null | grep -Eq '[:.]5432[[:space:]]'; then PG_OK=1; fi
if [[ "$ACTIVE_COUNT" -eq 4 ]]; then UNITS_OK=1; else UNITS_OK=0; fi
DART_UNAFFECTED=0
if [[ "$UNITS_OK" -eq 1 && "$SSHD_OK" -eq 1 && "$PG_OK" -eq 1 ]]; then DART_UNAFFECTED=1; fi

# --- step: final apply report (failure is NOT ignored, EB-R1-03) ---------------
NOW_EPOCH="$(date +%s)"
ELAPSED_USED=$(( NOW_EPOCH - START_EPOCH ))
OUTPUT_USED="$(output_bytes)"
python3 - "$WORK/manifest.json" "$WORK/apply-report.json" "$EXECUTION_ID" "$CONSUMED_AT" "$UID_AUDIT" "$GID" \
  "$DECISION_ID" "$DECISION_SHA" "$CONSUMED_FILE_SHA" "$ELAPSED_USED" "$OUTPUT_USED" "$DART_UNAFFECTED" "$UNITS_OK" "$SSHD_OK" "$PG_OK" "$COMMIT_BINDING" <<'PY'
import json, sys
from datetime import datetime, timezone
m = json.load(open(sys.argv[1], encoding="utf-8"))
(b, c, d, e, f, g, h, i, j, k, l, n1, n2, n3, n4) = sys.argv[2:17]
doc = {
    "schema": "iaas.env_boundary.apply_report.2",
    "execution_id": c, "case_id": m.get("case_id"),
    "decision_id": g, "decision_sha256": h,
    "consumption_file_sha256": i,
    "target_commit": m.get("target_commit"),
    "target_manifest_sha256_measured": m.get("target_manifest_sha256"),
    "host_measured": m.get("target_host"),
    "commit_binding_mode": n4,
    "execution_limits": m.get("execution_limits"),
    "enforcement": {
        "elapsed_seconds_used": int(j),
        "max_elapsed_seconds": (m.get("execution_limits") or {}).get("max_elapsed_seconds"),
        "output_bytes_used": int(k),
        "max_output_volume_bytes": (m.get("execution_limits") or {}).get("max_output_volume_bytes"),
        "max_temp_storage_bytes": (m.get("execution_limits") or {}).get("max_temp_storage_bytes"),
        "min_free_disk_bytes": (m.get("execution_limits") or {}).get("min_free_disk_bytes"),
        "model_service_requests": 0, "paid_usage_microusd": 0,
        "real_credential_accesses": 0, "production_db_operations": 0,
    },
    "apply_state": "APPLIED",
    "evidence_complete": True,
    "dart_unaffected_verified": l == "1",
    "dart_unaffected_detail": {"units_active": n1 == "1", "sshd_22": n2 == "1", "postgres_5432": n3 == "1"},
    "boundary_accepted": False,
    "consumed_at_utc": d,
    "iaas_audit_uid": int(e) if e.isdigit() else None,
    "iaas_audit_gid": int(f) if f.isdigit() else None,
    "created_count": len(m.get("created", [])),
    "created": m.get("created", []),
    "excluded_from_first_boundary_build": ["codex_cli_copy_721MB", "real_credential_mirror"],
    "finished_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
}
json.dump(doc, open(b, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
PY
if ! sudo install -m 0600 -o root -g root "$WORK/apply-report.json" "$REPORT_FILE"; then
  rollback_on_failure "final apply report install failed"
fi
enforce_limits
if ! manifest_set_status "APPLIED"; then
  rollback_on_failure "prestate manifest status update failed"
fi

printf '== post-apply read-only summary ==\n'
id iaas-audit || true
sudo "$SBIN/iaas-egress-allow" status | head -25 || true
printf 'DART units (unchanged): '
systemctl is-active dart-monitor dart-collab codex-watch actions.runner.rhk103-dart.oracle-dart2 || true
printf '\n'
printf 'APPLY_STATE=APPLIED\n'
printf 'APPLY_EVIDENCE_COMPLETE=true\n'
if [[ "$DART_UNAFFECTED" -eq 1 ]]; then
  printf 'DART_UNAFFECTED_VERIFIED=true\n'
else
  printf 'DART_UNAFFECTED_VERIFIED=false\n'
fi
printf 'BOUNDARY_ACCEPTED=false\n'
printf 'prestate manifest=%s\n' "$MANIFEST"
if [[ "$DART_UNAFFECTED" -ne 1 ]]; then
  printf 'ERROR[E_UNAFFECTED_UNVERIFIED]: DART unaffected verification failed (units=%s/4 sshd22=%s postgres5432=%s); overall apply success is NOT claimed\n' "$ACTIVE_COUNT" "$SSHD_OK" "$PG_OK" >&2
  exit 28
fi
exit 0
