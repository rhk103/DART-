#!/usr/bin/env bash
# ============================================================================
# IAAS-FIELD-ENV-BOUNDARY-01-APPLY-PREP-01 (EB-P01)
# apply-option-b.sh — transactional Option B installer
#
# APPLY-PREP-01 (EB-P01) changes vs R1-PATCH-01 (993bbce9):
#   * every protected-read of the root-only prestate evidence (manifest state,
#     output-volume measurement, collision probes, consumption-ledger dir
#     probe, parent state) now runs through `sudo -n` (real root) and never as
#     the unprivileged opc identity;
#   * output-volume measurement classifies every evidence path explicitly and
#     NEVER converts an access/I-O/sudo failure into 0 bytes (measurement
#     failure => fail-closed, rollback once mutated); a required-but-absent
#     file is REQUIRED_EVIDENCE_MISSING, not 0;
#   * the final apply report records a self-inclusive projected final output
#     volume and the installed files are re-measured after install (mismatch
#     or over-limit => rollback);
#   * auto-rollback verifies the protected manifest by `sudo -n` and
#     distinguishes ACCESS_DENIED/ERROR/INVALID from genuine ABSENT; an
#     unverifiable state is NEVER reported as "no mutation";
#   * a manifest update failure after a mutation is recorded as
#     MUTATION_STATE_UNCERTAIN / RECOVERY_REQUIRED /
#     AUTOMATIC_RETRY_FORBIDDEN (rc 29), preserving the consumption record;
#   * a hard wall-clock watchdog enforces max_elapsed_seconds even while an
#     individual step blocks (terminates the blocking child step).
#
# OS-VAL-PREP (AP-S03) changes vs APPLY-PREP-01 (e3b7f608):
#   * the watchdog triggers at the exact deadline (apply_started + limit) and
#     writes a structured event (iaas.env_boundary.watchdog_event.1) with
#     apply_started_at, deadline_at, watchdog_triggered_at, mutation_stopped_at,
#     and per-PID signal/termination proof. Signals that fail directly (e.g.
#     root-owned privileged descendants from opc) fall back to `sudo -n kill`;
#     every descendant must be confirmed gone (deleted or zombie) or the event
#     reports termination_confirmed=false (fail-closed).
#   * execution deadline and mandatory recovery are measured separately: the
#     rollback report (--watchdog-event) records both phases and NEVER skips
#     recovery on deadline expiry; unconfirmed termination yields a critical
#     rollback check instead of VERIFIED/success.
#   * apply reports elapsed from millisecond start; rollback_on_failure passes
#     the watchdog event to rollback.sh.
#
# R1-PATCH-01 (EB-R1-01 / EB-R1-02 / EB-R1-03) changes were preserved:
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

# --- F-2 (OS-VAL R3~R5 finding, MEDIUM): explicit sudo environment boundary ---
# The offline-test profile with a synthetic root prefix (IAAS_ROOT_PREFIX) is
# a TEST-ONLY mode: it needs `sudo` to deliver IAAS_ROOT_PREFIX,
# IAAS_EXECUTION_PROFILE and the PATH stubs (nft|install|visudo) through to the
# sudo-invoked egress helper, verifier and commands. A stock sudo resets the
# environment (env_reset) and rewrites PATH (secure_path=/sbin:/bin:/usr/sbin:/usr/bin):
#   (a) the sudo-invoked egress helper cannot see IAAS_ROOT_PREFIX and reads
#       the host /etc/iaas/egress-allowlist.conf -> rc 9
#       ALLOWLIST_CONFIG_MISSING -> apply aborts before the intended failure
#       point (R3/R5 prefix-mode recipe);
#   (b) PATH stubs for sudo install / sudo visudo / sudo nft are never
#       reached, and the sudo-invoked verifier runs in the production profile
#       (a --hk-now override would be refused).
# Fail closed BEFORE any HK decision is verified or consumed, with an explicit
# boundary message (no approval is consumed). The production profile boundary
# is NOT changed: this check only runs for offline-test + non-empty prefix,
# and the production profile still refuses IAAS_ROOT_PREFIX outright (above).
if [[ "$PROFILE" == "offline-test" && -n "$PREFIX" ]]; then
  SUDO_SEEN_PREFIX="$(sudo -n bash -c 'printf "%s" "${IAAS_ROOT_PREFIX:-}"' 2>/dev/null || true)"
  SUDO_SEEN_PROFILE="$(sudo -n bash -c 'printf "%s" "${IAAS_EXECUTION_PROFILE:-}"' 2>/dev/null || true)"
  SUDO_BOUNDARY_BAD=()
  [[ "$SUDO_SEEN_PREFIX" == "$PREFIX" ]] || SUDO_BOUNDARY_BAD+=("IAAS_ROOT_PREFIX")
  [[ "$SUDO_SEEN_PROFILE" == "offline-test" ]] || SUDO_BOUNDARY_BAD+=("IAAS_EXECUTION_PROFILE")
  for _tool in nft install visudo; do
    _caller_tool="$(command -v "$_tool" 2>/dev/null || true)"
    _sudo_tool="$(sudo -n bash -c "command -v $_tool" 2>/dev/null || true)"
    if [[ -z "$_caller_tool" || "$_sudo_tool" != "$_caller_tool" ]]; then
      SUDO_BOUNDARY_BAD+=("PATH_STUB:$_tool")
    fi
  done
  if [[ "${#SUDO_BOUNDARY_BAD[@]}" -gt 0 ]]; then
    die E_OFFLINE_SUDO_BOUNDARY "offline-test prefix mode requires sudo to deliver IAAS_ROOT_PREFIX, IAAS_EXECUTION_PROFILE and the PATH stubs for nft/install/visudo, but sudo does not deliver: ${SUDO_BOUNDARY_BAD[*]}. A stock sudo (env_reset + secure_path) strips them, so the sudo-invoked egress helper would read the host allowlist (rc 9 ALLOWLIST_CONFIG_MISSING) and the install/visudo/nft PATH stubs are never reached. No HK decision was verified or consumed. Use the production profile on an isolated disposable VM (procedure 07 sections 5-7) or an explicit env-preserving sudo wrapper." 2
  fi
  unset _tool _caller_tool _sudo_tool SUDO_SEEN_PREFIX SUDO_SEEN_PROFILE SUDO_BOUNDARY_BAD
fi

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
# GF-R05 (v14.48 §7.3): read-only execution context published for the
# unprivileged verifier; root-owned and recorded as a created file.
EXEC_CONTEXT_FILE="$ETC_IAAS/execution-context.json"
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
  "$ETC_IAAS" "$EGRESS_CONF" "$AUTH_MIRROR" "$EXEC_CONTEXT_FILE" "$SUDOERS_FILE" "$OPT_IAAS" "$LIB_IAAS"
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

# --- EB-P01: privileged filesystem probe (protected parents are invisible to opc)
# Returns TSV lines "path<TAB>state<TAB>uid<TAB>gid<TAB>mode"; state is one of
# ABSENT / DIR / FILE / LINK / OTHER / ACCESS_DENIED / ERROR.  Ownership and
# mode come from the environment `stat` command (same source as the rest of
# the package).  rc != 0 means the probe itself failed => callers must fail
# closed (never treat a probe failure as ABSENT).
root_path_probe() {
  local res rc
  set +e
  res="$(sudo -n python3 - "--iaas-path-probe" "$@" <<'PY'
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

declare -A P_STATE=() P_UID=() P_GID=() P_MODE=()
path_probe_refresh() {
  P_STATE=(); P_UID=(); P_GID=(); P_MODE=()
  local res p s u g m
  res="$(root_path_probe "$@")" || return 1
  while IFS=$'\t' read -r p s u g m; do
    [[ -n "$p" ]] || continue
    P_STATE["$p"]="$s"; P_UID["$p"]="$u"; P_GID["$p"]="$g"; P_MODE["$p"]="$m"
  done <<< "$res"
  return 0
}
pstate() { local v="${P_STATE[$1]-NOT_PROBED}"; printf '%s' "$v"; }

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
# EB-P01: collision detection and the consumption-ledger state check read
# protected parents (/etc/sudoers.d 0750, /var/lib/iaas-decisions 0700, the
# prestate tree ...) that the unprivileged opc identity cannot traverse.
# They are performed through the privileged probe; a probe failure is a
# preflight error (fail-closed), never "no collision".
if ! path_probe_refresh "${TARGET_PATHS[@]}" "$CONSUME_DIR"; then
  PREFLIGHT_ERRS+=("protected_path_probe_failed")
else
  for p in "${TARGET_PATHS[@]}"; do
    case "$(pstate "$p")" in
      ABSENT) : ;;
      ACCESS_DENIED|ERROR|NOT_PROBED) PREFLIGHT_ERRS+=("protected_path_probe_unknown:$p:$(pstate "$p")") ;;
      *) COLLISIONS+=("path:$p") ;;
    esac
  done
  case "$(pstate "$CONSUME_DIR")" in
    ABSENT) : ;;
    DIR)
      cm="${P_MODE[$CONSUME_DIR]-}"; cu="${P_UID[$CONSUME_DIR]-}"
      if [[ ! "$cm" =~ ^[0-7]+$ ]]; then PREFLIGHT_ERRS+=("consume_ledger_mode_unknown:$CONSUME_DIR")
      elif (( (8#$cm & 8#022) != 0 )); then PREFLIGHT_ERRS+=("consume_ledger_unsafe_perms:$CONSUME_DIR:$cm"); fi
      if [[ "$cu" != "0" ]]; then PREFLIGHT_ERRS+=("consume_ledger_not_root_owned:$CONSUME_DIR:$cu"); fi
      ;;
    *) PREFLIGHT_ERRS+=("consume_ledger_not_dir:$CONSUME_DIR:$(pstate "$CONSUME_DIR")") ;;
  esac
fi
if sudo -n nft list table inet iaas_egress >/dev/null 2>&1; then COLLISIONS+=("nft:inet iaas_egress"); fi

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
  printf '== IAAS-FIELD-ENV-BOUNDARY-01-APPLY-PREP-01 Option B apply (DRY-RUN; no changes) ==\n'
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
trap 'stop_watchdog; rm -rf -- "$WORK"' EXIT
MANIFEST="$PRESTATE_DIR/prestate-$EXECUTION_ID.json"
REPORT_FILE="$PRESTATE_DIR/apply-report-$EXECUTION_ID.json"
RB_REPORT_FILE="$PRESTATE_DIR/rollback-report-$EXECUTION_ID.json"
ELAPSED_MARKER="$WORK/elapsed_exceeded"
WATCHDOG_TRIGGER_MARKER="$WORK/watchdog-triggered"
WATCHDOG_EVENT="$WORK/watchdog-event.json"
WATCHDOG_SCRIPT="$WORK/watchdog.py"
WATCHDOG_PID=""
START_EPOCH="$(date +%s)"
START_EPOCH_MS="$(date +%s%3N)"
START_ISO_UTC="$(date -u '+%Y-%m-%dT%H:%M:%SZ')"
MUTATED=0
CREATED_EV_DIR=0
MEASURE_ERROR=""
OUTPUT_BYTES=""

stop_watchdog() {
  if [[ -n "${WATCHDOG_PID:-}" ]]; then
    # If the watchdog triggered it is finalizing the termination proof and the
    # event file; wait for it instead of killing it. Otherwise stop it.
    if [[ ! -f "$WATCHDOG_TRIGGER_MARKER" ]]; then
      kill "$WATCHDOG_PID" 2>/dev/null || true
    fi
    wait "$WATCHDOG_PID" 2>/dev/null || true
    WATCHDOG_PID=""
  fi
}

# AP-S03: has the watchdog triggered, and is every descendant's termination
# confirmed? Reads the structured event; anything missing/unparseable is
# fail-closed ("false").
watchdog_termination_state() {
  python3 - "$WATCHDOG_EVENT" <<'PY' 2>/dev/null || printf 'false'
import json, sys
try:
    d = json.load(open(sys.argv[1], encoding="utf-8"))
except Exception:
    print("false"); sys.exit(0)
ok = False
if isinstance(d, dict) and d.get("schema") == "iaas.env_boundary.watchdog_event.1":
    targets = d.get("targets")
    st = d.get("apply_started_at_epoch_ms"); dl = d.get("deadline_at_epoch_ms")
    tr = d.get("watchdog_triggered_at_epoch_ms"); stop = d.get("mutation_stopped_at_epoch_ms")
    ok = (d.get("triggered") is True
          and isinstance(targets, list) and len(targets) > 0
          and d.get("observation_complete") is True
          and isinstance(d.get("observation_errors"), int) and not isinstance(d.get("observation_errors"), bool)
          and d.get("observation_errors") == 0
          and isinstance(d.get("targets_observed"), int) and not isinstance(d.get("targets_observed"), bool)
          and d.get("targets_observed") == len(targets)
          and d.get("all_terminated") is True and d.get("termination_confirmed") is True
          and all(isinstance(x, int) for x in (st, dl, tr, stop)) and st <= dl <= tr <= stop
          and all(isinstance(t, dict) and t.get("terminated") is True and t.get("exited") is True
                  and (t.get("term_sent") is True or t.get("kill_sent") is True)
                  and str(t.get("final_proc_state")) in ("GONE", "ZOMBIE")
                  and isinstance(t.get("confirmed_at_epoch_ms"), int)
                  and tr <= t.get("confirmed_at_epoch_ms") <= stop for t in targets))
print("true" if ok else "false")
PY
}

# EB-P01 + AP-S03: hard wall-clock limit. The watchdog triggers at the exact
# deadline (apply_started + max_elapsed_seconds), terminates every descendant
# of this installer shell (never itself), confirms termination of each PID
# (direct signal, `sudo -n kill` fallback for privileged descendants), and
# writes a structured event with exact timestamps and per-PID proof.
write_watchdog_script() {
  if [[ -f "$WATCHDOG_SCRIPT" ]]; then return 0; fi
  cat > "$WATCHDOG_SCRIPT" <<'PY'
import json, os, signal, subprocess, sys, time

main_pid = int(sys.argv[1])
start_ms = int(sys.argv[2])
start_utc = sys.argv[3]
limit = int(sys.argv[4])
trigger_marker = sys.argv[5]
event_path = sys.argv[6]
self_pid = os.getpid()
deadline_ms = start_ms + limit * 1000
GRACE_S = 1.0
KILL_WAIT_S = 2.0


def utc(ms):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(ms / 1000.0))


obs_errors = 0

def proc_table():
    global obs_errors
    children = {}
    try:
        entries = os.listdir("/proc")
    except OSError:
        obs_errors += 1
        entries = []
    for d in entries:
        if not d.isdigit():
            continue
        try:
            with open("/proc/%s/stat" % d, "r") as fh:
                s = fh.read()
            ppid = int(s[s.rfind(")") + 2:].split()[1])
        except FileNotFoundError:
            continue  # process exited between listdir and read (normal churn)
        except Exception:
            # AP-S03 residual: unreadable /proc entry is an observation gap,
            # recorded and fail-closed (never silently skipped).
            obs_errors += 1
            continue
        children.setdefault(ppid, []).append(int(d))
    return children


def descendants(children, root):
    out = set()
    stack = list(children.get(root, []))
    while stack:
        p = stack.pop()
        if p in out:
            continue
        out.add(p)
        stack.extend(children.get(p, []))
    return out


def own_tree(children):
    return {self_pid} | descendants(children, self_pid)


def pid_state(pid):
    try:
        with open("/proc/%d/stat" % pid, "r") as fh:
            s = fh.read()
    except FileNotFoundError:
        return "GONE"
    except OSError:
        return "UNKNOWN"
    rp = s.rfind(")")
    try:
        st = s[rp + 2:].split()[0]
    except Exception:
        return "UNKNOWN"
    return "ZOMBIE" if st == "Z" else "ALIVE"


def terminated(pid):
    return pid_state(pid) in ("GONE", "ZOMBIE")


def pid_uid(pid):
    try:
        for line in open("/proc/%d/status" % pid, "r"):
            if line.startswith("Uid:"):
                return int(line.split()[1])
    except Exception:
        pass
    return None


def send_signal(pid, sig):
    rec = {"sig": sig.name, "method": None, "rc": None}
    try:
        os.kill(pid, sig)
        rec["method"] = "direct"
        rec["rc"] = 0
        return rec
    except ProcessLookupError:
        rec["method"] = "direct"
        rec["rc"] = 0
        rec["already_gone"] = True
        return rec
    except PermissionError:
        pass
    except OSError as exc:
        rec["direct_error"] = str(exc)
    try:
        pr = subprocess.run(["sudo", "-n", "kill", "-s", sig.name.replace("SIG", ""), str(pid)],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        rec["method"] = "sudo"
        rec["rc"] = pr.returncode
    except Exception as exc:
        rec["method"] = "sudo"
        rec["rc"] = -1
        rec["error"] = str(exc)
    return rec


# wait for the deadline while the installer is alive
while True:
    if pid_state(main_pid) in ("GONE", "ZOMBIE"):
        sys.exit(0)
    now_ms = int(time.time() * 1000)
    if now_ms >= deadline_ms:
        break
    time.sleep(0.2)

triggered_ms = int(time.time() * 1000)
try:
    with open(trigger_marker, "w", encoding="utf-8") as fh:
        fh.write("max_elapsed_seconds triggered_at_ms=%d deadline_ms=%d policy_limit_seconds=%d\n"
                 % (triggered_ms, deadline_ms, limit))
except OSError:
    pass

records = {}


def snapshot():
    children = proc_table()
    excl = own_tree(children)
    for p in sorted(descendants(children, main_pid) - excl):
        if p not in records:
            records[p] = {"pid": p, "uid": pid_uid(p), "term_sent": False,
                          "kill_sent": False, "signals": [], "exited": False,
                          "terminated": False, "confirmed_at_epoch_ms": None}


snapshot()
for p in list(records):
    records[p]["signals"].append(send_signal(p, signal.SIGTERM))
    records[p]["term_sent"] = True

grace_end = time.time() + GRACE_S
while time.time() < grace_end:
    snapshot()
    if all(terminated(p) for p in records):
        break
    time.sleep(0.05)

snapshot()
for p in list(records):
    if not terminated(p) and not records[p]["kill_sent"]:
        records[p]["signals"].append(send_signal(p, signal.SIGKILL))
        records[p]["kill_sent"] = True

kill_end = time.time() + KILL_WAIT_S
while time.time() < kill_end:
    snapshot()
    for p in list(records):
        if not terminated(p) and not records[p]["kill_sent"]:
            records[p]["signals"].append(send_signal(p, signal.SIGKILL))
            records[p]["kill_sent"] = True
    if all(terminated(p) for p in records):
        break
    time.sleep(0.05)

stopped_ms = int(time.time() * 1000)
targets = []
all_term = True
for p in sorted(records):
    rec = records[p]
    st = pid_state(p)
    ex = st in ("GONE", "ZOMBIE")
    if not ex:
        all_term = False
    rec["final_proc_state"] = st
    rec["exited"] = ex
    rec["terminated"] = ex
    if ex:
        rec["confirmed_at_epoch_ms"] = stopped_ms
    targets.append(rec)

# AP-S03 residual (v14.45 → v14.46): no vacuous success.
#  - observation gap (unreadable /proc entry) => observation_complete=false
#  - triggered with zero observed descendants => not terminated/confirmed
targets_observed = len(targets)
observation_complete = (obs_errors == 0)
if targets_observed == 0:
    all_term = False
termination_confirmed = bool(all_term and targets_observed > 0 and observation_complete)
all_term = termination_confirmed
if targets_observed == 0:
    term_note = "NO_TARGETS_OBSERVED: triggered with zero observed descendants; termination is NOT claimed"
elif not observation_complete:
    term_note = "OBSERVATION_INCOMPLETE: %d /proc observation error(s); termination is NOT claimed" % obs_errors
elif not all_term:
    term_note = "TARGETS_REMAIN_ALIVE"
else:
    term_note = "ALL_OBSERVED_TARGETS_GONE_OR_ZOMBIE"

event = {
    "schema": "iaas.env_boundary.watchdog_event.1",
    "triggered": True,
    "policy_limit_seconds": limit,
    "apply_started_at_utc": start_utc,
    "apply_started_at_epoch_ms": start_ms,
    "deadline_at_utc": utc(deadline_ms),
    "deadline_at_epoch_ms": deadline_ms,
    "watchdog_triggered_at_utc": utc(triggered_ms),
    "watchdog_triggered_at_epoch_ms": triggered_ms,
    "mutation_stopped_at_utc": utc(stopped_ms) if all_term else None,
    "mutation_stopped_at_epoch_ms": stopped_ms if all_term else None,
    "targets_observed": targets_observed,
    "observation_errors": obs_errors,
    "observation_complete": observation_complete,
    "termination_note": term_note,
    "all_terminated": all_term,
    "termination_confirmed": termination_confirmed,
    "termination_grace_ms": int(GRACE_S * 1000),
    "kill_confirm_wait_ms": int(KILL_WAIT_S * 1000),
    "watchdog_pid": self_pid,
    "targets": targets,
    "note": ("execution deadline is enforced independently of the mandatory recovery; "
             "recovery is never skipped on deadline expiry; unconfirmed termination fails closed"),
}
tmp = event_path + ".tmp.%d" % self_pid
try:
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(event, fh, ensure_ascii=False, indent=2)
    os.replace(tmp, event_path)
except OSError:
    pass
sys.exit(0)
PY
}

start_elapsed_watchdog() {
  [[ -n "$LIMIT_ELAPSED" ]] || return 0
  write_watchdog_script
  python3 "$WATCHDOG_SCRIPT" "$$" "$START_EPOCH_MS" "$START_ISO_UTC" "$LIMIT_ELAPSED" "$WATCHDOG_TRIGGER_MARKER" "$WATCHDOG_EVENT" &
  WATCHDOG_PID=$!
}

# EB-P01: protected-evidence measurement. Runs through `sudo -n` (real root);
# a permission/I-O/sudo failure is MEASUREMENT_ERROR and is NEVER counted as 0.
# Paths [0..required_count-1] are required evidence (absence =>
# REQUIRED_EVIDENCE_MISSING); remaining paths may legitimately be NOT_CREATED_YET.
measure_output_bytes() { # <required_count> <path>...
  local reqn="$1"; shift
  local res rc first
  set +e
  res="$(sudo -n python3 - "--iaas-output-measure" "$reqn" "$@" <<'PY'
import os, stat as sm, sys
reqn = int(sys.argv[2])
paths = sys.argv[3:]
total = 0
missing_required = []
for idx, p in enumerate(paths):
    required = idx < reqn
    try:
        st = os.stat(p)
    except FileNotFoundError:
        if required:
            missing_required.append(p)
        continue
    except PermissionError:
        print("ERR MEASUREMENT_ERROR:ACCESS_DENIED"); sys.exit(3)
    except OSError as exc:
        print("ERR MEASUREMENT_ERROR:STAT:%s" % (exc.errno,)); sys.exit(3)
    if not sm.S_ISREG(st.st_mode):
        print("ERR MEASUREMENT_ERROR:NOT_REGULAR_FILE"); sys.exit(3)
    try:
        with open(p, "rb") as fh:
            fh.seek(0, os.SEEK_END)
            size = fh.tell()
    except PermissionError:
        print("ERR MEASUREMENT_ERROR:ACCESS_DENIED"); sys.exit(3)
    except OSError as exc:
        print("ERR MEASUREMENT_ERROR:READ:%s" % (exc.errno,)); sys.exit(3)
    total += size
if missing_required:
    print("ERR REQUIRED_EVIDENCE_MISSING"); sys.exit(4)
print("OK %d" % total)
PY
)"
  rc=$?
  set -e
  first="${res%%$'\n'*}"
  if [[ "$rc" -eq 0 && "$first" == OK\ * ]]; then
    OUTPUT_BYTES="${first#OK }"
    if [[ ! "$OUTPUT_BYTES" =~ ^[0-9]+$ ]]; then
      MEASURE_ERROR="MEASUREMENT_ERROR:unparseable_total"; return 1
    fi
    return 0
  fi
  if [[ "$first" == ERR\ * ]]; then
    MEASURE_ERROR="${first#ERR }"
  else
    MEASURE_ERROR="MEASUREMENT_ERROR:measure_rc=$rc"
  fi
  return 1
}

# EB-P01: root-verified state of the protected prestate manifest.
# PRESENT | ABSENT | ACCESS_DENIED | ERROR:* | INVALID:*
manifest_root_state() {
  local res rc first
  set +e
  res="$(sudo -n python3 - "--iaas-manifest-state" "$MANIFEST" <<'PY'
import json, os, stat as sm, sys
p = sys.argv[2]
try:
    st = os.lstat(p)
except FileNotFoundError:
    print("ABSENT"); sys.exit(0)
except PermissionError:
    print("ACCESS_DENIED"); sys.exit(0)
except OSError as exc:
    print("ERROR:%s" % (exc.errno,)); sys.exit(0)
if not sm.S_ISREG(st.st_mode):
    print("INVALID:NOT_REGULAR"); sys.exit(0)
try:
    with open(p, "rb") as fh:
        doc = json.loads(fh.read().decode("utf-8"))
except PermissionError:
    print("ACCESS_DENIED"); sys.exit(0)
except OSError as exc:
    print("ERROR:%s" % (exc.errno,)); sys.exit(0)
except ValueError:
    print("INVALID:JSON"); sys.exit(0)
if not isinstance(doc, dict) or doc.get("schema") != "iaas.env_boundary.prestate_manifest.1":
    print("INVALID:SCHEMA"); sys.exit(0)
print("PRESENT")
PY
)"
  rc=$?
  set -e
  first="${res%%$'\n'*}"
  if [[ "$rc" -ne 0 || -z "$first" ]]; then
    printf 'ERROR:state_probe_rc=%s\n' "$rc"
    return 0
  fi
  printf '%s\n' "$first"
}

cleanup_pre_mutation() {
  stop_watchdog
  sudo rm -f -- "$MANIFEST" 2>/dev/null || true
  sudo rmdir -- "$PRESTATE_DIR" "$EVIDENCE_DIR" 2>/dev/null || true
}

# EB-P01: after a mutation has started, an unverifiable manifest or a failed
# manifest update is neither success nor "no change" nor "restored".
# The consumption record is preserved and automatic replay is forbidden.
uncertain_state() {
  local reason="$1"
  stop_watchdog
  local rec="$EVIDENCE_DIR/state-uncertain-$EXECUTION_ID.json"
  python3 - "$WORK/uncertain.json" "$EXECUTION_ID" "$reason" <<'PY' || true
import json, sys
from datetime import datetime, timezone
doc = {
    "schema": "iaas.env_boundary.apply_uncertain.1",
    "execution_id": sys.argv[2],
    "reason": sys.argv[3],
    "state": "MUTATION_STATE_UNCERTAIN",
    "tokens": ["MUTATION_STATE_UNCERTAIN", "RECOVERY_REQUIRED", "AUTOMATIC_RETRY_FORBIDDEN"],
    "consumption_record_preserved": True,
    "automatic_rollback_attempted": False,
    "recorded_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
}
json.dump(doc, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=2)
PY
  if [[ -f "$WORK/uncertain.json" ]]; then
    sudo install -m 0600 -o root -g root "$WORK/uncertain.json" "$rec" 2>/dev/null || true
  fi
  printf 'MUTATION_STATE_UNCERTAIN\nRECOVERY_REQUIRED\nAUTOMATIC_RETRY_FORBIDDEN\n' >&2
  printf 'ERROR[E_MUTATION_STATE_UNCERTAIN]: %s; approval consumption record preserved; manual recovery required; no automatic retry and no rollback-complete claim\n' "$reason" >&2
  exit 29
}

limits_fail() {
  local what="$1"
  stop_watchdog
  printf 'EXECUTION LIMIT EXCEEDED: %s\n' "$what" >&2
  if [[ "$MUTATED" -eq 1 ]]; then
    rollback_on_failure "execution limit exceeded: $what"
  fi
  cleanup_pre_mutation
  die E_LIMITS "signed execution limit exceeded before mutation: $what" 27
}

measure_fail() {
  local detail="$1"
  stop_watchdog
  printf 'EVIDENCE MEASUREMENT FAILED: %s (never counted as 0 bytes)\n' "$detail" >&2
  if [[ "$MUTATED" -eq 1 ]]; then
    rollback_on_failure "evidence output measurement failed: $detail"
  fi
  cleanup_pre_mutation
  die E_EVIDENCE_MEASUREMENT "protected evidence output measurement failed ($detail); refusing success" 27
}

enforce_limits() {
  local now_ms elapsed_ms elapsed
  now_ms="$(date +%s%3N)"
  elapsed_ms=$(( now_ms - START_EPOCH_MS ))
  elapsed=$(( elapsed_ms / 1000 ))
  if [[ -n "$LIMIT_ELAPSED" ]] && (( elapsed_ms >= LIMIT_ELAPSED * 1000 )); then
    limits_fail "max_elapsed_seconds elapsed=${elapsed} limit=${LIMIT_ELAPSED}"
  fi
  if [[ -n "$LIMIT_OUTPUT" ]]; then
    if ! measure_output_bytes 1 "$MANIFEST" "$RB_REPORT_FILE"; then
      measure_fail "$MEASURE_ERROR"
    fi
    local ob="$OUTPUT_BYTES"
    if (( ob > LIMIT_OUTPUT )); then
      limits_fail "max_output_volume_bytes output=${ob} limit=${LIMIT_OUTPUT}"
    fi
  fi
  if [[ -n "$LIMIT_TEMP" ]]; then
    local tb du_rc
    set +e
    tb="$(du -sk -- "$WORK" 2>/dev/null | awk 'NR==1{print $1*1024}')"
    du_rc=$?
    set -e
    if [[ "$du_rc" -ne 0 || ! "$tb" =~ ^[0-9]+$ ]]; then
      measure_fail "MEASUREMENT_ERROR:temp_storage_unmeasurable"
    fi
    if (( tb > LIMIT_TEMP )); then
      limits_fail "max_temp_storage_bytes temp=${tb} limit=${LIMIT_TEMP}"
    fi
  fi
}

rollback_on_failure() {
  local reason="$1"
  stop_watchdog
  local wd_triggered=0
  if [[ -f "$WATCHDOG_TRIGGER_MARKER" ]]; then
    wd_triggered=1
    if [[ "$reason" != *max_elapsed_seconds* ]]; then
      reason="${reason}; max_elapsed_seconds wall-clock limit exceeded (watchdog deadline)"
    fi
    if [[ "$(watchdog_termination_state)" != "true" ]]; then
      reason="${reason}; WATCHDOG_TERMINATION_UNCONFIRMED (fail-closed: mandatory recovery proceeds, success/verified is not claimed)"
    fi
  elif [[ -f "$ELAPSED_MARKER" && "$reason" != *max_elapsed_seconds* ]]; then
    reason="${reason}; max_elapsed_seconds wall-clock limit exceeded"
  fi
  printf 'APPLY STEP FAILED: %s -> verifying protected prestate manifest via sudo\n' "$reason" >&2
  local mstate
  mstate="$(manifest_root_state)"
  case "$mstate" in
    PRESENT)
      local rb_rc=0
      printf 'protected prestate manifest root-verified PRESENT; invoking rollback\n' >&2
      local rb_extra=()
      if [[ "$wd_triggered" -eq 1 ]]; then rb_extra=(--watchdog-event "$WATCHDOG_EVENT"); fi
      set +e
      bash "$SRC/rollback.sh" --execute --confirm-token ROLLBACK-IAAS-ENV-BOUNDARY-01 \
        --mode option-b --prestate-manifest "$MANIFEST" --triggered-by-apply \
        --failure-reason "$reason" --report "$RB_REPORT_FILE" "${rb_extra[@]}"
      rb_rc=$?
      set -e
      printf 'rollback rc=%s report=%s\n' "$rb_rc" "$RB_REPORT_FILE" >&2
      die E_APPLY_FAILED "apply failed ($reason); rollback executed rc=$rb_rc; approval consumption preserved; no automatic re-run" 24
      ;;
    ABSENT)
      if [[ "$MUTATED" -eq 0 ]]; then
        cleanup_pre_mutation
        die E_APPLY_FAILED "apply failed before any mutation (prestate manifest root-verified ABSENT: $reason); no resource changed" 24
      fi
      uncertain_state "prestate manifest root-verified ABSENT after mutation started ($reason)"
      ;;
    INVALID:*)
      uncertain_state "prestate manifest exists but is invalid ($mstate); rollback source untrusted ($reason)"
      ;;
    *)
      # ACCESS_DENIED / ERROR: never report "no mutation"
      uncertain_state "protected prestate manifest state could not be verified ($mstate); refusing to claim no mutation ($reason)"
      ;;
  esac
}

start_elapsed_watchdog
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
  if ! sudo install -m 0600 -o root -g root "$WORK/manifest.json" "$MANIFEST"; then
    if [[ -f "$ELAPSED_MARKER" ]]; then
      limits_fail "max_elapsed_seconds limit exceeded (prestate manifest update interrupted by the wall-clock watchdog)"
    fi
    if [[ "$MUTATED" -eq 1 ]]; then
      uncertain_state "prestate manifest update failed after a mutation was created"
    fi
    die E_MANIFEST_WRITE "cannot update prestate manifest (no resource mutation yet; approval consumption preserved)" 24
  fi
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
# EB-P01: the decisions/consumed trees are root-only (0700); their state is
# probed through sudo so the unprivileged caller never mistakes "invisible"
# for "absent".
if ! path_probe_refresh "$DECISIONS_DIR" "$CONSUME_DIR"; then
  die E_PROTECTED_PROBE "cannot probe protected decision-ledger paths via sudo; refusing to continue" 24
fi
case "$(pstate "$DECISIONS_DIR")" in
  ABSENT)
    sudo install -d -m 0700 -o root -g root "$DECISIONS_DIR" || rollback_on_failure "decisions dir"
    manifest_add_created "dir" "$DECISIONS_DIR" "root" "root" "0700"
    ;;
  DIR) : ;;
  *) die E_PROTECTED_PROBE "decisions dir state unexpected: $(pstate "$DECISIONS_DIR")" 24 ;;
esac
case "$(pstate "$CONSUME_DIR")" in
  ABSENT)
    sudo install -d -m 0700 -o root -g root "$CONSUME_DIR" || rollback_on_failure "consume dir"
    manifest_add_created "dir" "$CONSUME_DIR" "root" "root" "0700"
    ;;
  DIR) : ;;
  *) die E_PROTECTED_PROBE "consume dir state unexpected: $(pstate "$CONSUME_DIR")" 24 ;;
esac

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

# --- GF-R05: publish the read-only execution context (root-owned 0644) --------
if ! python3 - "$WORK/execution-context.json" "$EXPECTED_CASE" "$DECISION_ID" "$DECISION_SHA" \
  "$EXECUTION_ID" "$EXPECTED_COMMIT" "$MEASURED_MANIFEST_SHA" "$HOST_MEASURED" \
  "$CONSUMED_FILE_SHA" "$CONSUMED_AT" "$UID_AUDIT" <<'PY'
import json, sys
from datetime import datetime, timezone
(out, case_id, decision_id, decision_sha, execution_id, commit, manifest_sha,
 host, cons_sha, consumed_at, audit_uid) = sys.argv[1:12]
doc = {
    "schema": "iaas.execution_context.1",
    "case_id": case_id,
    "decision_id": decision_id,
    "decision_sha256": decision_sha,
    "execution_id": execution_id,
    "target_commit": commit,
    "target_manifest_sha256": manifest_sha,
    "target_host": host,
    "consumption_file_sha256": cons_sha,
    "consumed_at_utc": consumed_at,
    "iaas_audit_uid": int(audit_uid) if audit_uid.isdigit() else None,
    "installed_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
}
with open(out, "w", encoding="utf-8") as fh:
    json.dump(doc, fh, ensure_ascii=False, sort_keys=True, indent=2)
    fh.write("\n")
PY
then rollback_on_failure "build execution context"; fi
install_file "$WORK/execution-context.json" "$EXEC_CONTEXT_FILE" "root" "root" "0644" || rollback_on_failure "install execution context"

# --- step: nft table init (structure verified inside the helper) ---------------
set +e
sudo "$SBIN/iaas-egress-allow" init
NFT_RC=$?
set -e
# AP-S03: if the watchdog interrupted the blocked step, fail for the deadline
# reason even when the killed child happened to return rc=0.
if [[ -f "$WATCHDOG_TRIGGER_MARKER" ]]; then
  rollback_on_failure "max_elapsed_seconds limit exceeded during egress helper init (watchdog terminated the blocked step)"
fi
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

# --- step: final apply report (EB-P01 protected, self-inclusive accounting) -----
NOW_EPOCH_MS="$(date +%s%3N)"
ELAPSED_USED=$(( (NOW_EPOCH_MS - START_EPOCH_MS) / 1000 ))
if ! measure_output_bytes 1 "$MANIFEST" "$RB_REPORT_FILE"; then
  measure_fail "$MEASURE_ERROR"
fi
PRE_REPORT_BYTES="$OUTPUT_BYTES"
set +e
PROJ_OUT="$(python3 - "$WORK/manifest.json" "$WORK/apply-report.json" "$EXECUTION_ID" "$CONSUMED_AT" "$UID_AUDIT" "$GID" \
  "$DECISION_ID" "$DECISION_SHA" "$CONSUMED_FILE_SHA" "$ELAPSED_USED" "$PRE_REPORT_BYTES" "$DART_UNAFFECTED" "$UNITS_OK" "$SSHD_OK" "$PG_OK" "$COMMIT_BINDING" <<'PY'
import json, sys
from datetime import datetime, timezone
m = json.load(open(sys.argv[1], encoding="utf-8"))
(b, c, d, e, f, g, h, i, j, pre_bytes, l, n1, n2, n3, n4) = sys.argv[2:17]
pre_bytes = int(pre_bytes)
# EB-P01: the final manifest will carry status APPLIED; its exact serialized
# size is simulated here so the report's output accounting includes itself.
m_after = dict(m)
m_after["status"] = "APPLIED"
manifest_after_bytes = len(json.dumps(m_after, ensure_ascii=False, indent=2).encode("utf-8"))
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
        "output_bytes_used": 0,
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
    "output_bytes_accounting": {
        "measurement_mode": "SUDO_ROOT_MEASURED_SELF_INCLUSIVE",
        "manifest_bytes_before_status": pre_bytes,
        "manifest_bytes_after_status": manifest_after_bytes,
        "report_self_bytes": 0,
        "output_bytes_used": 0,
        "output_bytes_projected_final": 0,
    },
}
def size_of(obj):
    return len(json.dumps(obj, ensure_ascii=False, indent=2).encode("utf-8"))
S = 2048
used = manifest_after_bytes + S
stable = False
for _ in range(80):
    doc["enforcement"]["output_bytes_used"] = used
    doc["output_bytes_accounting"]["output_bytes_used"] = used
    doc["output_bytes_accounting"]["report_self_bytes"] = S
    doc["output_bytes_accounting"]["output_bytes_projected_final"] = manifest_after_bytes + S
    actual = size_of(doc)
    new_used = manifest_after_bytes + actual
    if actual == S and new_used == used:
        stable = True
        break
    S = actual
    used = new_used
if not stable:
    print("PROJECTION_ERROR")
    sys.exit(5)
json.dump(doc, open(b, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("PROJECTED %d %d %d" % (used, S, manifest_after_bytes))
PY
)"
PROJ_RC=$?
set -e
if [[ "$PROJ_RC" -ne 0 || "$PROJ_OUT" != PROJECTED\ * ]]; then
  measure_fail "MEASUREMENT_ERROR:report_projection_failed"
fi
read -r _tag PROJECTED_TOTAL REPORT_SELF_BYTES MANIFEST_AFTER_BYTES <<< "$PROJ_OUT"
if [[ ! "$PROJECTED_TOTAL" =~ ^[0-9]+$ ]]; then
  measure_fail "MEASUREMENT_ERROR:unparseable_projection"
fi
if [[ -n "$LIMIT_OUTPUT" ]] && (( PROJECTED_TOTAL > LIMIT_OUTPUT )); then
  limits_fail "max_output_volume_bytes projected_final=${PROJECTED_TOTAL} (includes final apply report) limit=${LIMIT_OUTPUT}"
fi
if ! sudo install -m 0600 -o root -g root "$WORK/apply-report.json" "$REPORT_FILE"; then
  rollback_on_failure "final apply report install failed"
fi
if ! measure_output_bytes 2 "$MANIFEST" "$REPORT_FILE" "$RB_REPORT_FILE"; then
  measure_fail "$MEASURE_ERROR"
fi
PRE_STATUS_BYTES="$OUTPUT_BYTES"
if [[ -n "$LIMIT_OUTPUT" ]] && (( PRE_STATUS_BYTES > LIMIT_OUTPUT )); then
  limits_fail "max_output_volume_bytes output=${PRE_STATUS_BYTES} limit=${LIMIT_OUTPUT}"
fi
if ! manifest_set_status "APPLIED"; then
  rollback_on_failure "prestate manifest status update failed"
fi
if ! measure_output_bytes 2 "$MANIFEST" "$REPORT_FILE" "$RB_REPORT_FILE"; then
  measure_fail "$MEASURE_ERROR"
fi
FINAL_BYTES="$OUTPUT_BYTES"
if [[ -n "$LIMIT_OUTPUT" ]] && (( FINAL_BYTES > LIMIT_OUTPUT )); then
  limits_fail "max_output_volume_bytes final_output=${FINAL_BYTES} limit=${LIMIT_OUTPUT}"
fi
if [[ "$FINAL_BYTES" != "$PROJECTED_TOTAL" ]]; then
  rollback_on_failure "final evidence output accounting mismatch projected=${PROJECTED_TOTAL} measured=${FINAL_BYTES}"
fi
stop_watchdog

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
printf 'OUTPUT_BYTES_PROJECTED_FINAL=%s\n' "$PROJECTED_TOTAL"
printf 'OUTPUT_BYTES_FINAL_MEASURED=%s\n' "$FINAL_BYTES"
if [[ "$DART_UNAFFECTED" -ne 1 ]]; then
  printf 'ERROR[E_UNAFFECTED_UNVERIFIED]: DART unaffected verification failed (units=%s/4 sshd22=%s postgres5432=%s); overall apply success is NOT claimed\n' "$ACTIVE_COUNT" "$SSHD_OK" "$PG_OK" >&2
  exit 28
fi
exit 0
