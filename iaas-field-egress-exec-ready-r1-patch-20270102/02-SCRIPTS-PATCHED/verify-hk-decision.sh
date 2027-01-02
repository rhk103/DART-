#!/usr/bin/env bash
# ============================================================================
# IAAS-FIELD-ENV-BOUNDARY-01-R1-PATCH-01 (EB-R1-01 / EB-R1-02)
# verify-hk-decision.sh — offline HK-signed decision verifier + one-shot consumer
#
# Verifies, without any network call:
#   1. detached OpenSSH SSHSIG signature (ssh-keygen -Y verify) over the exact
#      decision file bytes against the pinned allowed_signers (HK public key);
#   2. iaas.hk_decision.1 schema, authority=HK, issued_by_non_hk=false;
#   3. decision_type MUST equal the expected type (EXECUTION_APPROVAL,
#      ACCEPTANCE, RESTORATION, POLICY_WAIVER are strictly separated);
#   4. action=ISSUE; case_id; validity window against TRUSTED time;
#   5. target binding: target_commit, target_manifest_sha256, target_host,
#      option, decision_scope.approved_hosts (must contain target_host),
#      allowed_actions/forbidden_actions, single_use=true, consumed must not
#      be self-declared;
#   5b. R1-PATCH-01 (EB-R1-02): decision_scope.execution_limits MUST be a
#      complete, non-null, typed build-stage limit object:
#        max_elapsed_seconds            int 1..86400
#        max_output_volume_bytes        int >= 1
#        max_temp_storage_bytes         int >= 1
#        min_free_disk_bytes            int >= 2147483648 (2 GiB)
#        max_model_service_requests     int == 0
#        max_paid_usage_microusd        int == 0
#        max_real_credential_accesses   int == 0
#        max_production_db_operations   int == 0
#      Missing, null, wrongly typed, out-of-range or non-zero forbidden limits
#      are rejected (rc 11). An unset/null limit can never reach execution.
#   6. revocation lookup is MANDATORY for ISSUE (fail-closed);
#   7. one-shot consumption: --consume-ledger DIR --execution-id ID atomically
#      writes <decision_id>.consumed.json (O_CREAT|O_EXCL under flock).
#      R1-PATCH-01 (EB-R1-01): the consumption ledger is root-only. The
#      effective execution identity is taken from `id -u` (real Linux
#      identity; the test double intercepts `id`). Consumption REQUIRES
#      euid == 0, the ledger directory MUST be owned by uid 0 and MUST NOT be
#      group/world accessible (mode & 0077 == 0). A non-root caller is
#      refused (HK_CONSUME_REQUIRES_ROOT, rc 14) - the installer invokes this
#      verifier through `sudo -n` so the restricted trusted component really
#      runs as root. The consumption record binds decision_sha256, case_id,
#      decision_type, verified action, execution_id, target_host,
#      target_commit and target_manifest_sha256 for later collector
#      cross-checks (EB-R1-04).
#
# Execution profile (EB-R1-02 §7.2):
#   IAAS_EXECUTION_PROFILE=production (default) | offline-test
#   In production the signature verifier binary is pinned to /usr/bin/ssh-keygen
#   and an IAAS_SSH_KEYGEN override is refused; offline-test may override it
#   with the ephemeral test double.
#
# The success JSON is printed ONLY after signature, schema, scope, revocation
# AND consumption have all completed (no early success line).
#
# Exit codes:
#   0 ok | 2 args/profile | 10 signature | 11 schema/scope/limits/window
#   12 revoked | 13 revocation ledger unavailable/corrupt/unverifiable
#   14 consumption (incl. identity/permission contract)
# ============================================================================
set -euo pipefail
umask 077

PROFILE="${IAAS_EXECUTION_PROFILE:-production}"
case "$PROFILE" in
  production|offline-test) : ;;
  *) printf '{"ok": false, "reason_codes": ["ARG_INVALID"], "detail": "invalid IAAS_EXECUTION_PROFILE"}\n'; exit 2 ;;
esac
if [[ "$PROFILE" == "production" ]]; then
  if [[ -n "${IAAS_SSH_KEYGEN:-}" && "${IAAS_SSH_KEYGEN}" != "/usr/bin/ssh-keygen" ]]; then
    printf '{"ok": false, "reason_codes": ["EXECUTION_PROFILE_OVERRIDE_FORBIDDEN"], "detail": "IAAS_SSH_KEYGEN override is forbidden in the production profile"}\n'
    exit 2
  fi
  SSH_KEYGEN="/usr/bin/ssh-keygen"
else
  SSH_KEYGEN="${IAAS_SSH_KEYGEN:-/usr/bin/ssh-keygen}"
fi

DECISION=""
SIGNATURE=""
ALLOWED_SIGNERS=""
SIGNER_ID="hk"
NAMESPACE="iaas-decision"
EXPECT_TYPE=""
EXPECT_CASE=""
EXPECT_COMMIT=""
EXPECT_MANIFEST_SHA=""
EXPECT_HOST=""
EXPECT_OPTION=""
EXPECT_ACTION=""
NOW=""
REVOCATIONS_DIR=""
CONSUME_LEDGER=""
EXECUTION_ID=""
EGRESS_CONTEXT_OUT=""
SKIP_REVOCATION_LOOKUP=0
INTERNAL_REVOKE="${IAAS_VHK_INTERNAL_REVOKE:-0}"

die_json() {
  local code="$1" detail="$2" rc="${3:-1}"
  python3 - "$code" "$detail" <<'PY'
import json, sys
print(json.dumps({"ok": False, "reason_codes": [sys.argv[1]], "detail": sys.argv[2]}, ensure_ascii=False, sort_keys=True))
PY
  exit "$rc"
}

usage() {
  cat <<'EOF'
Usage:
  verify-hk-decision.sh --decision FILE.json --signature FILE.sig
                        --allowed-signers FILE
                        --decision-type EXECUTION_APPROVAL
                        --case CASE_ID
                        --target-commit HEX40 --target-manifest-sha256 HEX64
                        --target-host HOST_ID --option option-b
                        --action-required ACTION
                        --revocations-dir DIR
                        [--now ISO8601]   (offline-test profile only; production uses trusted system time)
                        [--consume-ledger DIR --execution-id EXEC-ID]  (requires real uid 0)
                        [--egress-context-out FILE]   (FIELD_EGRESS_APPROVAL only; fixed
                                                        path <prefix>/etc/iaas/egress-approval-context.json)
                        [--signer-id hk] [--namespace iaas-decision]

  decision-type FIELD_EGRESS_APPROVAL (GF-R07) is a separate signed scope for
  the unauthenticated FIELD-EGRESS probe (allowed_action=field-egress-probe);
  it cannot satisfy an EXECUTION_APPROVAL check and vice versa.

  For ACCEPTANCE / RESTORATION / POLICY_WAIVER decisions the target-binding
  arguments (commit/manifest/host/option/action) are not required.
  --skip-revocation-lookup exists ONLY for the internal recursive REVOKE
  verification (IAAS_VHK_INTERNAL_REVOKE=1); external callers passing it are
  rejected (fail-closed).
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --decision)                DECISION="${2:-}"; shift 2 ;;
    --signature)               SIGNATURE="${2:-}"; shift 2 ;;
    --allowed-signers)         ALLOWED_SIGNERS="${2:-}"; shift 2 ;;
    --signer-id)               SIGNER_ID="${2:-}"; shift 2 ;;
    --namespace)               NAMESPACE="${2:-}"; shift 2 ;;
    --decision-type|--expect-type) EXPECT_TYPE="${2:-}"; shift 2 ;;
    --case|--expect-case)      EXPECT_CASE="${2:-}"; shift 2 ;;
    --target-commit)           EXPECT_COMMIT="${2:-}"; shift 2 ;;
    --target-manifest-sha256)  EXPECT_MANIFEST_SHA="${2:-}"; shift 2 ;;
    --target-host)             EXPECT_HOST="${2:-}"; shift 2 ;;
    --option)                  EXPECT_OPTION="${2:-}"; shift 2 ;;
    --action-required)         EXPECT_ACTION="${2:-}"; shift 2 ;;
    --now)                     NOW="${2:-}"; shift 2 ;;
    --revocations-dir)         REVOCATIONS_DIR="${2:-}"; shift 2 ;;
    --consume-ledger)          CONSUME_LEDGER="${2:-}"; shift 2 ;;
    --execution-id)            EXECUTION_ID="${2:-}"; shift 2 ;;
    --egress-context-out)      EGRESS_CONTEXT_OUT="${2:-}"; shift 2 ;;
    --skip-revocation-lookup)  SKIP_REVOCATION_LOOKUP=1; shift ;;
    --internal-revoke)         INTERNAL_REVOKE=1; shift ;;
    -h|--help)                 usage; exit 0 ;;
    *)                         die_json "ARG_INVALID" "unknown argument: $1" 2 ;;
  esac
done

# EB-R1-02: a caller-supplied clock is a test-profile capability only.
if [[ -n "$NOW" && "$PROFILE" != "offline-test" ]]; then
  die_json "EXECUTION_PROFILE_OVERRIDE_FORBIDDEN" "--now is only permitted in the offline-test profile; production uses the trusted system clock" 2
fi

# --skip-revocation-lookup is only legitimate inside the internal REVOKE
# recursion invoked by this same script; an external caller cannot disable the
# revocation lookup.
if [[ "$SKIP_REVOCATION_LOOKUP" -eq 1 && "$INTERNAL_REVOKE" != "1" ]]; then
  die_json "HK_REVOCATION_LOOKUP_DISABLE_FORBIDDEN" "--skip-revocation-lookup is internal only" 2
fi
if [[ "$INTERNAL_REVOKE" == "1" ]]; then
  [[ "${IAAS_VHK_INTERNAL_REVOKE:-0}" == "1" ]] || die_json "ARG_INVALID" "internal revoke mode requires IAAS_VHK_INTERNAL_REVOKE=1" 2
  SKIP_REVOCATION_LOOKUP=1
fi

[[ -n "$DECISION" && -r "$DECISION" ]] || die_json "HK_DECISION_FILE_MISSING" "decision file not readable" 2
[[ -n "$SIGNATURE" && -r "$SIGNATURE" ]] || die_json "HK_SIGNATURE_FILE_MISSING" "signature file not readable" 2
[[ -n "$ALLOWED_SIGNERS" && -r "$ALLOWED_SIGNERS" ]] || die_json "HK_ALLOWED_SIGNERS_MISSING" "allowed_signers not readable" 2
[[ -x "$SSH_KEYGEN" || -f "$SSH_KEYGEN" ]] || die_json "SSH_KEYGEN_MISSING" "ssh-keygen not executable" 2

if [[ "$INTERNAL_REVOKE" != "1" ]]; then
  case "$EXPECT_TYPE" in
    EXECUTION_APPROVAL|FIELD_EGRESS_APPROVAL|ACCEPTANCE|RESTORATION|POLICY_WAIVER) : ;;
    *) die_json "ARG_DECISION_TYPE_REQUIRED" "--decision-type is required" 2 ;;
  esac
  [[ -n "$EXPECT_CASE" ]] || die_json "ARG_CASE_REQUIRED" "--case is required" 2
  if [[ "$EXPECT_TYPE" == "EXECUTION_APPROVAL" || "$EXPECT_TYPE" == "FIELD_EGRESS_APPROVAL" ]]; then
    [[ -n "$EXPECT_COMMIT" ]] || die_json "ARG_TARGET_COMMIT_REQUIRED" "--target-commit is required for EXECUTION_APPROVAL" 2
    [[ -n "$EXPECT_MANIFEST_SHA" ]] || die_json "ARG_TARGET_MANIFEST_REQUIRED" "--target-manifest-sha256 is required for EXECUTION_APPROVAL" 2
    [[ -n "$EXPECT_HOST" ]] || die_json "ARG_TARGET_HOST_REQUIRED" "--target-host is required for EXECUTION_APPROVAL" 2
    [[ -n "$EXPECT_OPTION" ]] || die_json "ARG_OPTION_REQUIRED" "--option is required for EXECUTION_APPROVAL" 2
    [[ -n "$EXPECT_ACTION" ]] || die_json "ARG_ACTION_REQUIRED" "--action-required is required for EXECUTION_APPROVAL" 2
  fi
fi

WORK_TMP="$(mktemp -d "${TMPDIR:-/tmp}/iaas-vhk.XXXXXXXX")"
trap 'rm -rf -- "$WORK_TMP"' EXIT

# --- 1. detached SSHSIG signature over exact file bytes ----------------------
if ! "$SSH_KEYGEN" -Y verify -f "$ALLOWED_SIGNERS" -I "$SIGNER_ID" -n "$NAMESPACE" -s "$SIGNATURE" < "$DECISION" >"$WORK_TMP/sig.out" 2>&1; then
  die_json "HK_SIGNATURE_INVALID" "signature verification failed" 10
fi

RECORD_SHA="$(sha256sum -- "$DECISION" | awk '{print $1}')"
# trusted effective identity: `id -u` queries the real OS (test double in the
# offline harness). Never os.geteuid() here, so the harness identity model and
# the script identity model are the same single source.
EFFECTIVE_UID="$(id -u)"

# --- 2-5. schema, authority, separation of types, window, target binding -----
export IAAS_VHK_DECISION="$DECISION"
export IAAS_VHK_RECORD_SHA="$RECORD_SHA"
export IAAS_VHK_EXPECT_TYPE="$EXPECT_TYPE"
export IAAS_VHK_EXPECT_CASE="$EXPECT_CASE"
export IAAS_VHK_EXPECT_COMMIT="$EXPECT_COMMIT"
export IAAS_VHK_EXPECT_MANIFEST_SHA="$EXPECT_MANIFEST_SHA"
export IAAS_VHK_EXPECT_HOST="$EXPECT_HOST"
export IAAS_VHK_EXPECT_OPTION="$EXPECT_OPTION"
export IAAS_VHK_EXPECT_ACTION="$EXPECT_ACTION"
export IAAS_VHK_NOW="$NOW"
export IAAS_VHK_PROFILE="$PROFILE"
export IAAS_VHK_EFFECTIVE_UID="$EFFECTIVE_UID"
export IAAS_VHK_INTERNAL_REVOKE="$INTERNAL_REVOKE"
export IAAS_VHK_VERDICT_OUT="$WORK_TMP/verdict.json"

set +e
python3 - <<'PY'
import hashlib, json, os, re, sys
from datetime import datetime, timezone

DECISION_TYPES = ["EXECUTION_APPROVAL", "POLICY_WAIVER", "ACCEPTANCE", "RESTORATION", "FIELD_EGRESS_APPROVAL"]
HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
CASE_RE = re.compile(r"^IAAS-[A-Za-z0-9][A-Za-z0-9._-]{0,58}$")
HOST_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{3,127}$")
FQDN_RE = re.compile(r"^(?=.{4,253}$)[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$")
OPTIONS = ("option-b",)
FS_KEYS = {"execution_host", "allowed_action", "approved_egress_destinations",
           "approved_protocols", "approved_ports", "approved_probe_policy_sha256",
           "approved_probe_script_sha256", "max_connection_attempts", "max_transfer_bytes",
           "max_elapsed_seconds", "max_http_requests", "automatic_retry_count",
           "dns_resolution_scope", "credential_accesses",
           "model_requests", "paid_usage_microusd", "rollback_and_preservation_scope"}
DNS_SCOPES = ("NONE", "PINNED_HOSTS_ONLY", "APPROVED_DESTINATIONS_ONLY")

def canonical_json(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

def destination_policy(scope):
    dests = sorted([{"host": d["host"], "protocol": d["protocol"], "port": d["port"]}
                    for d in scope["approved_egress_destinations"]],
                   key=lambda d: (d["host"], d["protocol"], d["port"]))
    return {
        "approved_egress_destinations": dests,
        "approved_protocols": sorted(set(scope["approved_protocols"])),
        "approved_ports": sorted(set(scope["approved_ports"])),
        "dns_resolution_scope": scope["dns_resolution_scope"],
        "max_connection_attempts": scope["max_connection_attempts"],
        "max_transfer_bytes": scope["max_transfer_bytes"],
        "max_elapsed_seconds": scope["max_elapsed_seconds"],
        "max_http_requests": scope["max_http_requests"],
        "automatic_retry_count": scope["automatic_retry_count"],
    }

# R1-PATCH-01 (EB-R1-02): complete, typed, non-null build-stage limits.
# (key, kind, minimum, maximum, must_be_zero)
LIMIT_SPEC = [
    ("max_elapsed_seconds", int, 1, 86400, False),
    ("max_output_volume_bytes", int, 1, None, False),
    ("max_temp_storage_bytes", int, 1, None, False),
    ("min_free_disk_bytes", int, 2147483648, None, False),
    ("max_model_service_requests", int, 0, 0, True),
    ("max_paid_usage_microusd", int, 0, 0, True),
    ("max_real_credential_accesses", int, 0, 0, True),
    ("max_production_db_operations", int, 0, 0, True),
]
LIMIT_KEYS = {k for k, *_ in LIMIT_SPEC}

def parse_ts(value):
    if not isinstance(value, str) or not value:
        return None
    try:
        v = value.strip()
        if v.endswith("Z"):
            v = v[:-1] + "+00:00"
        dt = datetime.fromisoformat(v)
        if dt.tzinfo is None:
            return None
        return dt.astimezone(timezone.utc)
    except ValueError:
        return None

def write_out(payload):
    with open(os.environ["IAAS_VHK_VERDICT_OUT"], "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, sort_keys=True)

path = os.environ["IAAS_VHK_DECISION"]
record_sha = os.environ["IAAS_VHK_RECORD_SHA"]
expect_type = os.environ.get("IAAS_VHK_EXPECT_TYPE", "")
expect_case = os.environ.get("IAAS_VHK_EXPECT_CASE", "")
expect_commit = os.environ.get("IAAS_VHK_EXPECT_COMMIT", "")
expect_manifest = os.environ.get("IAAS_VHK_EXPECT_MANIFEST_SHA", "")
expect_host = os.environ.get("IAAS_VHK_EXPECT_HOST", "")
expect_option = os.environ.get("IAAS_VHK_EXPECT_OPTION", "")
expect_action = os.environ.get("IAAS_VHK_EXPECT_ACTION", "")
now_raw = os.environ.get("IAAS_VHK_NOW", "")
profile = os.environ.get("IAAS_VHK_PROFILE", "production")
internal_revoke = os.environ.get("IAAS_VHK_INTERNAL_REVOKE", "0") == "1"

base = {"record_sha256": record_sha}
try:
    with open(path, "rb") as fh:
        raw = fh.read()
    doc = json.loads(raw.decode("utf-8"))
except Exception:
    write_out({"ok": False, "reason_codes": ["HK_DECISION_JSON_INVALID"], **base})
    sys.exit(1)
if not isinstance(doc, dict):
    write_out({"ok": False, "reason_codes": ["HK_DECISION_NOT_OBJECT"], **base})
    sys.exit(1)

reasons = []
did = doc.get("decision_id")
case_id = doc.get("case_id")
action = doc.get("action")
dtype = doc.get("decision_type")

if doc.get("schema") != "iaas.hk_decision.1":
    reasons.append("HK_DECISION_SCHEMA_INVALID")
if doc.get("authority") != "HK":
    reasons.append("HK_AUTHORITY_PROOF_NOT_HK")
if doc.get("issued_by_non_hk") is not False:
    reasons.append("HK_AUTHORITY_PROOF_NOT_HK")
if not isinstance(did, str) or not ID_RE.match(did):
    reasons.append("HK_DECISION_ID_INVALID")
if not isinstance(case_id, str) or not CASE_RE.match(case_id):
    reasons.append("HK_DECISION_CASE_ID_INVALID")
if action not in ("ISSUE", "REVOKE"):
    reasons.append("HK_DECISION_ACTION_INVALID")
if dtype not in DECISION_TYPES:
    reasons.append("HK_DECISION_TYPE_INVALID")
if doc.get("revoked") is not False:
    reasons.append("HK_AUTHORITY_PROOF_REVOKED")
if "consumed" in doc and doc.get("consumed") is not False:
    reasons.append("HK_DECISION_SELF_DECLARED_CONSUMED")
if parse_ts(doc.get("issued_at")) is None:
    reasons.append("HK_DECISION_ISSUED_AT_INVALID")

# trusted time: production always uses the system clock; only the explicit
# offline-test profile may pin a test clock.
if now_raw and profile == "offline-test":
    now = parse_ts(now_raw)
else:
    now = datetime.now(timezone.utc)
vf = parse_ts(doc.get("valid_from"))
vu = parse_ts(doc.get("valid_until"))
if vf is None or vu is None or vu <= vf:
    reasons.append("HK_AUTHORITY_PROOF_WINDOW_INVALID")
elif now is None:
    reasons.append("HK_AUTHORITY_PROOF_TIME_UNVERIFIED")
else:
    if now < vf:
        reasons.append("HK_AUTHORITY_PROOF_NOT_YET_VALID")
    if now > vu:
        reasons.append("HK_AUTHORITY_PROOF_EXPIRED")
if expect_case and case_id != expect_case:
    reasons.append("HK_AUTHORITY_PROOF_CASE_MISMATCH")

if internal_revoke:
    if action != "REVOKE":
        reasons.append("HK_REVOCATION_RECORD_ACTION_INVALID")
    if not isinstance(doc.get("revokes"), str) or not ID_RE.match(doc.get("revokes") or ""):
        reasons.append("HK_REVOCATION_RECORD_TARGET_INVALID")
    out = {"ok": not reasons, "reason_codes": reasons, "decision_id": did,
           "decision_type": dtype, "case_id": case_id, "action": action,
           "decision_scope": doc.get("decision_scope"), "revokes": doc.get("revokes"), **base}
    write_out(out)
    sys.exit(0 if not reasons else 1)

# ---- ISSUE decision ------------------------------------------------------
if action != "ISSUE":
    reasons.append("HK_DECISION_ACTION_NOT_ISSUE")
if dtype != expect_type:
    reasons.append("HK_DECISION_TYPE_MISMATCH")
if doc.get("single_use") is not True:
    reasons.append("HK_DECISION_SINGLE_USE_MISSING")
if not isinstance(doc.get("decision_scope"), dict) or not doc.get("decision_scope"):
    reasons.append("HK_DECISION_SCOPE_MISSING")
if not isinstance(doc.get("target"), dict) or not doc.get("target"):
    reasons.append("HK_DECISION_TARGET_MISSING")
if not isinstance(doc.get("evidence_refs"), list):
    reasons.append("HK_DECISION_EVIDENCE_REFS_INVALID")

scope = doc.get("decision_scope") if isinstance(doc.get("decision_scope"), dict) else {}
target = doc.get("target") if isinstance(doc.get("target"), dict) else {}

if expect_type in ("EXECUTION_APPROVAL", "FIELD_EGRESS_APPROVAL"):
    tc = target.get("target_commit")
    tm = target.get("target_manifest_sha256")
    th = target.get("target_host")
    opt_t = target.get("option")
    opt_s = scope.get("option")
    if not isinstance(tc, str) or not HEX40.match(tc):
        reasons.append("HK_TARGET_COMMIT_INVALID")
    elif tc != expect_commit:
        reasons.append("HK_TARGET_COMMIT_MISMATCH")
    if not isinstance(tm, str) or not HEX64.match(tm):
        reasons.append("HK_TARGET_MANIFEST_SHA_INVALID")
    elif tm != expect_manifest:
        reasons.append("HK_TARGET_MANIFEST_SHA_MISMATCH")
    if not isinstance(th, str) or not HOST_RE.match(th):
        reasons.append("HK_TARGET_HOST_MISSING")
    elif th != expect_host:
        reasons.append("HK_TARGET_HOST_MISMATCH")
    if opt_t not in OPTIONS or opt_s not in OPTIONS:
        reasons.append("HK_TARGET_OPTION_INVALID")
    elif opt_t != expect_option or opt_s != expect_option:
        reasons.append("HK_TARGET_OPTION_MISMATCH")
    if not isinstance(target.get("package"), str) or not target.get("package"):
        reasons.append("HK_TARGET_PACKAGE_MISSING")
    allowed = scope.get("allowed_actions")
    if not isinstance(allowed, list) or not allowed or not all(isinstance(a, str) and a for a in allowed):
        reasons.append("HK_SCOPE_ALLOWED_ACTIONS_INVALID")
    elif expect_action and expect_action not in allowed:
        reasons.append("HK_ALLOWED_ACTION_MISSING")
    forbidden = scope.get("forbidden_actions")
    if not isinstance(forbidden, list) or not forbidden or not all(isinstance(a, str) and a for a in forbidden):
        reasons.append("HK_SCOPE_FORBIDDEN_ACTIONS_INVALID")
    # R1-PATCH-01: the signed approved_hosts list must exist and must contain
    # the signed target_host (the installer additionally requires target_host
    # to equal the MEASURED host identity). GF-R07: it is the EXECUTION host
    # list only; egress destinations are validated inside field_egress_scope.
    approved_hosts = scope.get("approved_hosts")
    if not isinstance(approved_hosts, list) or not approved_hosts or not all(isinstance(x, str) and HOST_RE.match(x) for x in approved_hosts):
        reasons.append("HK_SCOPE_APPROVED_HOSTS_INVALID")
    elif isinstance(th, str) and th not in approved_hosts:
        reasons.append("HK_TARGET_HOST_NOT_APPROVED")
    if expect_type == "EXECUTION_APPROVAL":
        # R1-PATCH-01: strict execution-limit validation (no null / no missing /
        # no wrong type / zero for forbidden classes).
        limits = scope.get("execution_limits")
        if not isinstance(limits, dict) or not limits:
            reasons.append("HK_SCOPE_EXECUTION_LIMITS_MISSING")
        else:
            for k in sorted(limits.keys()):
                if k not in LIMIT_KEYS:
                    reasons.append("HK_SCOPE_EXECUTION_LIMITS_UNKNOWN:%s" % k)
            for key, typ, lo, hi, zero in LIMIT_SPEC:
                if key not in limits:
                    reasons.append("HK_SCOPE_EXECUTION_LIMITS_MISSING:%s" % key)
                    continue
                v = limits.get(key)
                if v is None:
                    reasons.append("HK_SCOPE_EXECUTION_LIMITS_UNSET:%s" % key)
                    continue
                if isinstance(v, bool) or not isinstance(v, typ):
                    reasons.append("HK_SCOPE_EXECUTION_LIMITS_INVALID:%s" % key)
                    continue
                if zero and v != 0:
                    reasons.append("HK_SCOPE_EXECUTION_LIMITS_NONZERO_FORBIDDEN:%s" % key)
                    continue
                if v < lo:
                    reasons.append("HK_SCOPE_EXECUTION_LIMITS_TOO_LOW:%s" % key)
                    continue
                if hi is not None and v > hi:
                    reasons.append("HK_SCOPE_EXECUTION_LIMITS_TOO_HIGH:%s" % key)
                    continue
        if isinstance(allowed, list) and "field-egress-probe" in allowed:
            reasons.append("HK_SCOPE_ACTION_SEPARATION_VIOLATION:execution-approval-grants-field-egress-probe")
    else:
        # ---- GF-R07: FIELD_EGRESS_APPROVAL signed egress scope ------------
        fs = scope.get("field_egress_scope")
        if not isinstance(fs, dict) or not fs:
            reasons.append("HK_FIELD_EGRESS_SCOPE_MISSING")
            fs = None
        if isinstance(allowed, list) and "apply-option-b" in allowed:
            reasons.append("HK_SCOPE_ACTION_SEPARATION_VIOLATION:field-egress-approval-grants-apply-option-b")
        if expect_action and expect_action != "field-egress-probe":
            reasons.append("HK_ALLOWED_ACTION_INVALID_FOR_FIELD_EGRESS")
        if fs is not None:
            for k in sorted(fs.keys()):
                if k not in FS_KEYS:
                    reasons.append("HK_FIELD_EGRESS_SCOPE_UNKNOWN:%s" % k)
            for k in sorted(FS_KEYS):
                if k not in fs:
                    reasons.append("HK_FIELD_EGRESS_SCOPE_MISSING_FIELD:%s" % k)
            eh = fs.get("execution_host")
            if not isinstance(eh, str) or not HOST_RE.match(eh or ""):
                reasons.append("HK_FIELD_EGRESS_EXECUTION_HOST_INVALID")
            else:
                if isinstance(th, str) and eh != th:
                    reasons.append("HK_FIELD_EGRESS_EXECUTION_HOST_MISMATCH")
                if isinstance(approved_hosts, list) and eh not in approved_hosts:
                    reasons.append("HK_FIELD_EGRESS_EXECUTION_HOST_NOT_APPROVED")
            if fs.get("allowed_action") != "field-egress-probe":
                reasons.append("HK_FIELD_EGRESS_ALLOWED_ACTION_INVALID")
            dests = fs.get("approved_egress_destinations")
            ok_dests = isinstance(dests, list) and 1 <= len(dests) <= 8
            if ok_dests:
                seen = set()
                for d in dests:
                    if not isinstance(d, dict) or set(d.keys()) != {"host", "protocol", "port"}:
                        ok_dests = False; reasons.append("HK_FIELD_EGRESS_DESTINATION_INVALID"); break
                    dh, dp, dk = d.get("host"), d.get("protocol"), d.get("port")
                    if not isinstance(dh, str) or not FQDN_RE.match(dh):
                        ok_dests = False; reasons.append("HK_FIELD_EGRESS_DESTINATION_HOST_INVALID"); break
                    if dp != "tcp":
                        ok_dests = False; reasons.append("HK_FIELD_EGRESS_DESTINATION_PROTOCOL_INVALID"); break
                    if isinstance(dk, bool) or not isinstance(dk, int) or not (1 <= dk <= 65535):
                        ok_dests = False; reasons.append("HK_FIELD_EGRESS_DESTINATION_PORT_INVALID"); break
                    if (dh, dp, dk) in seen:
                        ok_dests = False; reasons.append("HK_FIELD_EGRESS_DESTINATION_DUPLICATE"); break
                    seen.add((dh, dp, dk))
            if not ok_dests and not any("HK_FIELD_EGRESS_DESTINATION" in r for r in reasons):
                reasons.append("HK_FIELD_EGRESS_DESTINATIONS_INVALID")
            if ok_dests:
                want_protocols = sorted({d["protocol"] for d in dests})
                want_ports = sorted({d["port"] for d in dests})
                ap = fs.get("approved_protocols")
                ak = fs.get("approved_ports")
                if ap != want_protocols:
                    reasons.append("HK_FIELD_EGRESS_PROTOCOLS_MISMATCH")
                if not isinstance(ak, list) or sorted(ak) != want_ports or any(isinstance(x, bool) or not isinstance(x, int) for x in ak):
                    reasons.append("HK_FIELD_EGRESS_PORTS_MISMATCH")
            for hk in ("approved_probe_policy_sha256", "approved_probe_script_sha256"):
                if not isinstance(fs.get(hk), str) or not HEX64.match(fs.get(hk) or ""):
                    reasons.append("HK_FIELD_EGRESS_%s_INVALID" % hk.upper())
            for nk, lo, hi in (("max_connection_attempts", 1, 64),
                               ("max_transfer_bytes", 1, 16777216),
                               ("max_elapsed_seconds", 1, 86400),
                               ("max_http_requests", 1, 8)):
                v = fs.get(nk)
                if isinstance(v, bool) or not isinstance(v, int) or not (lo <= v <= hi):
                    reasons.append("HK_FIELD_EGRESS_%s_INVALID" % nk.upper())
            v_retry = fs.get("automatic_retry_count")
            if isinstance(v_retry, bool) or not isinstance(v_retry, int) or v_retry != 0:
                reasons.append("HK_FIELD_EGRESS_NONZERO_FORBIDDEN:automatic_retry_count")
            if fs.get("dns_resolution_scope") not in DNS_SCOPES:
                reasons.append("HK_FIELD_EGRESS_DNS_SCOPE_INVALID")
            for zk in ("credential_accesses", "model_requests", "paid_usage_microusd"):
                v = fs.get(zk)
                if isinstance(v, bool) or not isinstance(v, int) or v != 0:
                    reasons.append("HK_FIELD_EGRESS_NONZERO_FORBIDDEN:%s" % zk)
            rb = fs.get("rollback_and_preservation_scope")
            if not isinstance(rb, str) or not rb.strip():
                reasons.append("HK_FIELD_EGRESS_ROLLBACK_SCOPE_MISSING")
            # R1-PATCH (v14.49 R1-B03): the signed probe policy hash must equal
            # the canonical probe policy derived from the signed scope (the
            # shipped field-egress-probe-policy.json document).
            try:
                derived_pol_sha = hashlib.sha256(canonical_json(destination_policy(fs)).encode("utf-8")).hexdigest()
            except Exception:
                derived_pol_sha = None
                reasons.append("HK_FIELD_EGRESS_SCOPE_NOT_CANONICALIZABLE")
            if derived_pol_sha is not None and fs.get("approved_probe_policy_sha256") != derived_pol_sha:
                reasons.append("HK_FIELD_EGRESS_PROBE_POLICY_SHA_MISMATCH")

if dtype == "ACCEPTANCE":
    ap = doc.get("authority_proof")
    if not isinstance(ap, dict):
        reasons.append("HK_AUTHORITY_PROOF_MISSING")
    else:
        if ap.get("schema") != "iaas.hk_authority_proof.1":
            reasons.append("HK_AUTHORITY_PROOF_SCHEMA_INVALID")
        if ap.get("authority") != "HK" or ap.get("issued_by_non_hk") is True:
            reasons.append("HK_AUTHORITY_PROOF_NOT_HK")
        if ap.get("decision") != "ACCEPT":
            reasons.append("HK_AUTHORITY_PROOF_NOT_ACCEPT")
        if ap.get("proof_valid") is not True:
            reasons.append("HK_AUTHORITY_PROOF_INVALID")
        if ap.get("revoked") is True:
            reasons.append("HK_AUTHORITY_PROOF_REVOKED")
        if ap.get("decision_id") != did:
            reasons.append("HK_AUTHORITY_PROOF_DECISION_MISMATCH")
        if ap.get("case_id") != case_id:
            reasons.append("HK_AUTHORITY_PROOF_CASE_MISMATCH")
        if not isinstance(ap.get("record_sha256"), str) or not HEX64.match(ap.get("record_sha256", "")):
            reasons.append("HK_AUTHORITY_PROOF_RECORD_MISMATCH")
        if not isinstance(ap.get("evidence_head_sha256"), str) or not HEX64.match(ap.get("evidence_head_sha256", "")):
            reasons.append("HK_AUTHORITY_PROOF_EVIDENCE_MISMATCH")
        for k in ("valid_from", "valid_until"):
            if k in ap and parse_ts(ap.get(k)) is None:
                reasons.append("HK_AUTHORITY_PROOF_WINDOW_INVALID")

out = {"ok": not reasons, "reason_codes": reasons, "decision_id": did,
       "decision_type": dtype, "case_id": case_id, "action": action, **base}
if not reasons and expect_type in ("EXECUTION_APPROVAL", "FIELD_EGRESS_APPROVAL"):
    out["target"] = {
        "target_host": target.get("target_host"),
        "target_commit": target.get("target_commit"),
        "target_manifest_sha256": target.get("target_manifest_sha256"),
        "package": target.get("package"),
        "option": target.get("option"),
    }
if not reasons and expect_type == "EXECUTION_APPROVAL":
    out["execution_limits"] = scope.get("execution_limits")
if not reasons and expect_type == "FIELD_EGRESS_APPROVAL":
    fs = scope.get("field_egress_scope")
    pol = destination_policy(fs)
    out["field_egress_scope"] = fs
    out["approved_destination_policy"] = pol
    out["approved_destination_policy_sha256"] = hashlib.sha256(canonical_json(pol).encode("utf-8")).hexdigest()
    out["approved_probe_policy_sha256"] = out["approved_destination_policy_sha256"]
    out["approved_probe_script_sha256"] = fs.get("approved_probe_script_sha256")
    out["max_http_requests"] = fs.get("max_http_requests")
    out["automatic_retry_count"] = fs.get("automatic_retry_count")
write_out(out)
sys.exit(0 if not reasons else 1)
PY
PY_RC=$?
set -e
if [[ "$PY_RC" -ne 0 ]]; then
  python3 - "$WORK_TMP/verdict.json" <<'PY' || printf '{"ok":false,"reason_codes":["HK_DECISION_SCHEMA_CHECK_FAILED"]}\n'
import json, sys
print(json.dumps(json.load(open(sys.argv[1], encoding="utf-8")), ensure_ascii=False, sort_keys=True))
PY
  exit 11
fi

DECISION_ID="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1], encoding="utf-8")).get("decision_id",""))' "$WORK_TMP/verdict.json")"

# Internal REVOKE verification ends here: emit the revoke verdict only.
if [[ "$INTERNAL_REVOKE" == "1" ]]; then
  python3 - "$WORK_TMP/verdict.json" <<'PY'
import json, sys
print(json.dumps(json.load(open(sys.argv[1], encoding="utf-8")), ensure_ascii=False, sort_keys=True))
PY
  exit 0
fi

# --- 6. MANDATORY revocation lookup (fail-closed) ----------------------------
if [[ "$SKIP_REVOCATION_LOOKUP" -eq 0 ]]; then
  [[ -n "$REVOCATIONS_DIR" && -d "$REVOCATIONS_DIR" && -r "$REVOCATIONS_DIR" ]] || \
    die_json "HK_REVOCATION_LEDGER_UNAVAILABLE" "revocation ledger directory missing or unreadable" 13
  REV_LEDGER="$REVOCATIONS_DIR/revocation-ledger.json"
  [[ -f "$REV_LEDGER" && -r "$REV_LEDGER" ]] || \
    die_json "HK_REVOCATION_LEDGER_UNAVAILABLE" "revocation-ledger.json missing or unreadable" 13

  set +e
  python3 - "$REVOCATIONS_DIR" "$REV_LEDGER" <<'PY'
import hashlib, json, os, re, sys
revdir, ledger = sys.argv[1], sys.argv[2]
HEX64 = re.compile(r"^[0-9a-f]{64}$")
def bad(msg):
    print("REVOCATION_LEDGER_CORRUPT:" + msg, file=sys.stderr)
    sys.exit(13)
try:
    doc = json.load(open(ledger, encoding="utf-8"))
except Exception:
    bad("ledger_json_invalid")
if not isinstance(doc, dict) or doc.get("schema") != "iaas.hk_revocation_ledger.1":
    bad("ledger_schema_invalid")
records = doc.get("records")
if not isinstance(records, list):
    bad("ledger_records_invalid")
listed = {}
for rec in records:
    if not isinstance(rec, dict):
        bad("ledger_record_not_object")
    rf = rec.get("revoke_file")
    sha = rec.get("revoke_sha256")
    if not isinstance(rf, str) or "/" in rf or not rf.startswith("revoke-") or not rf.endswith(".json"):
        bad("ledger_record_file_invalid")
    if not isinstance(sha, str) or not HEX64.match(sha):
        bad("ledger_record_sha_invalid")
    fp = os.path.join(revdir, rf)
    if not os.path.isfile(fp):
        bad("ledger_record_file_missing:" + rf)
    actual = hashlib.sha256(open(fp, "rb").read()).hexdigest()
    if actual != sha:
        bad("ledger_record_sha_mismatch:" + rf)
    try:
        doc2 = json.load(open(fp, encoding="utf-8"))
    except Exception:
        bad("revoke_record_json_invalid:" + rf)
    if doc2.get("revokes") != rec.get("decision_id"):
        bad("ledger_record_target_mismatch:" + rf)
    listed[rf] = rec
on_disk = sorted(f for f in os.listdir(revdir) if f.startswith("revoke-") and f.endswith(".json"))
if on_disk != sorted(listed.keys()):
    bad("ledger_file_set_mismatch")
for rf in on_disk:
    if not os.path.isfile(os.path.join(revdir, rf + ".sig")):
        bad("revoke_signature_missing:" + rf)
PY
  LED_RC=$?
  set -e
  if [[ "$LED_RC" -ne 0 ]]; then
    die_json "HK_REVOCATION_LEDGER_CORRUPT" "revocation ledger structure/record integrity failed (rc=$LED_RC)" 13
  fi

  REVOKED_HIT=""
  REV_FILES="$(python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print("\n".join(sorted(r["revoke_file"] for r in d["records"])))' "$REV_LEDGER")"
  while IFS= read -r rf; do
    [[ -n "$rf" ]] || continue
    set +e
    IAAS_VHK_INTERNAL_REVOKE=1 bash "$0" \
      --decision "$REVOCATIONS_DIR/$rf" --signature "$REVOCATIONS_DIR/$rf.sig" \
      --allowed-signers "$ALLOWED_SIGNERS" --signer-id "$SIGNER_ID" --namespace "$NAMESPACE" \
      --case "$EXPECT_CASE" --now "$NOW" --internal-revoke >"$WORK_TMP/rev.out" 2>&1
    REV_RC=$?
    set -e
    if [[ "$REV_RC" -ne 0 ]]; then
      REV_SHA="$(sha256sum -- "$REVOCATIONS_DIR/$rf" | awk '{print $1}')"
      die_json "HK_REVOCATION_VERIFY_FAILED" "revoke record failed verification: $rf (rc=$REV_RC sha256=$REV_SHA)" 13
    fi
    REV_TARGET="$(python3 -c 'import json,sys; print(json.load(sys.stdin).get("revokes",""))' < "$WORK_TMP/rev.out" 2>/dev/null || true)"
    if [[ "$REV_TARGET" == "$DECISION_ID" ]]; then
      REVOKED_HIT="$rf"
    fi
  done <<< "$REV_FILES"

  if [[ -n "$REVOKED_HIT" ]]; then
    die_json "HK_DECISION_REVOKED" "decision $DECISION_ID is revoked by $REVOKED_HIT" 12
  fi
fi

# --- 7. one-shot atomic consumption (root-only ledger, EB-R1-01) -------------
CONSUMPTION_STATE="UNCONSUMED"
CONSUMPTION_FILE_SHA="null"
if [[ -n "$CONSUME_LEDGER" || -n "$EXECUTION_ID" ]]; then
  [[ -n "$CONSUME_LEDGER" && -n "$EXECUTION_ID" ]] || die_json "HK_CONSUME_ARGS_INVALID" "--consume-ledger and --execution-id must be given together" 2
  [[ "$EXECUTION_ID" =~ ^EXEC-[A-Za-z0-9._-]{1,64}$ ]] || die_json "HK_CONSUME_ARGS_INVALID" "invalid --execution-id" 2
  [[ -d "$CONSUME_LEDGER" ]] || die_json "HK_CONSUME_LEDGER_UNAVAILABLE" "consume ledger directory missing" 14
  set +e
  CONS_OUT="$(python3 - "$CONSUME_LEDGER" "$DECISION_ID" "$RECORD_SHA" "$EXECUTION_ID" "$EXPECT_HOST" \
      "$EXPECT_CASE" "$EXPECT_COMMIT" "$EXPECT_MANIFEST_SHA" "$EXPECT_TYPE" "$EXPECT_ACTION" "$EFFECTIVE_UID" <<'PY'
import fcntl, hashlib, json, os, stat as stmod, subprocess, sys
from datetime import datetime, timezone
(ledger, did, dsha, exec_id, host, case_id, commit, manifest_sha,
 typ, action, euid_raw) = sys.argv[1:12]
euid = int(euid_raw)

def emit(obj, rc):
    print(json.dumps(obj, ensure_ascii=False, sort_keys=True))
    sys.exit(rc)

# EB-R1-01: real identity/permission contract. The consumption ledger is a
# root-only trust component; consumption runs as the restricted trusted
# component (root). No ownership widening is permitted to make it pass.
# Ownership/mode come from `stat` (the same OS identity source as `id -u`).
try:
    pr = subprocess.run(["stat", "-c", "%u|%g|%a", ledger], capture_output=True, text=True, timeout=10)
    if pr.returncode != 0 or "|" not in pr.stdout:
        raise OSError("stat failed")
    _u, _g, _m = pr.stdout.strip().split("|")
    st_uid, st_mode = int(_u), int(_m, 8)
    is_dir = stmod.S_ISDIR(os.stat(ledger).st_mode)
except Exception:
    try:
        st = os.stat(ledger)
        st_uid, st_mode, is_dir = st.st_uid, st.st_mode, stmod.S_ISDIR(st.st_mode)
    except OSError:
        emit({"ok": False, "reason_codes": ["HK_CONSUME_LEDGER_UNAVAILABLE"]}, 14)
if not is_dir:
    emit({"ok": False, "reason_codes": ["HK_CONSUME_LEDGER_UNAVAILABLE"]}, 14)
if euid != 0:
    emit({"ok": False, "reason_codes": ["HK_CONSUME_REQUIRES_ROOT"],
          "detail": "consumption ledger is root-only; invoke the verifier via sudo -n"}, 14)
if st_uid != 0:
    emit({"ok": False, "reason_codes": ["HK_CONSUME_LEDGER_NOT_ROOT_OWNED"]}, 14)
if st_mode & 0o077:
    emit({"ok": False, "reason_codes": ["HK_CONSUME_LEDGER_UNSAFE_PERMS"],
          "detail": "ledger dir must not be group/world accessible (expected 0700)"}, 14)
lock = os.path.join(ledger, ".consume.lock")
target = os.path.join(ledger, did + ".consumed.json")
with open(lock, "a+", encoding="utf-8") as lf:
    fcntl.flock(lf.fileno(), fcntl.LOCK_EX)
    try:
        if os.path.exists(target):
            try:
                prev = json.load(open(target, encoding="utf-8"))
            except Exception:
                prev = {}
            emit({"ok": False, "reason_codes": ["HK_DECISION_ALREADY_CONSUMED"],
                  "decision_id": did, "previous_execution_id": prev.get("execution_id"),
                  "previous_consumed_at": prev.get("consumed_at")}, 14)
        rec = {
            "schema": "iaas.hk_decision_consumption.2",
            "decision_id": did,
            "decision_sha256": dsha,
            "decision_type": typ,
            "verified_action": action,
            "case_id": case_id,
            "execution_id": exec_id,
            "target_host": host,
            "target_commit": commit,
            "target_manifest_sha256": manifest_sha,
            "consumed_by_uid": euid,
            "consumed_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        payload = (json.dumps(rec, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            n = os.write(fd, payload)
            if n != len(payload):
                os.close(fd)
                os.unlink(target)
                emit({"ok": False, "reason_codes": ["HK_CONSUME_WRITE_PARTIAL"]}, 14)
            os.fsync(fd)
        finally:
            try:
                os.close(fd)
            except OSError:
                pass
        dfd = os.open(ledger, os.O_RDONLY)
        try:
            os.fsync(dfd)
        finally:
            os.close(dfd)
        back = json.load(open(target, encoding="utf-8"))
        if back != rec:
            emit({"ok": False, "reason_codes": ["HK_CONSUME_READBACK_MISMATCH"]}, 14)
        emit({"ok": True, "reason_codes": [], "decision_id": did, "execution_id": exec_id,
              "consumed_at": rec["consumed_at"],
              "consumption_file_sha256": hashlib.sha256(payload).hexdigest()}, 0)
    finally:
        fcntl.flock(lf.fileno(), fcntl.LOCK_UN)
PY
)"
  CONS_RC=$?
  set -e
  if [[ "$CONS_RC" -ne 0 ]]; then
    printf '%s\n' "$CONS_OUT"
    exit 14
  fi
  CONSUMPTION_STATE="CONSUMED"
  CONSUMPTION_FILE_SHA="\"$(printf '%s' "$CONS_OUT" | python3 -c 'import json,sys; print(json.load(sys.stdin)["consumption_file_sha256"])')\""
fi

# --- 7b. GF-R07: publish the read-only FIELD-EGRESS approval context ---------
EGRESS_CONTEXT_SHA="null"
if [[ -n "$EGRESS_CONTEXT_OUT" ]]; then
  [[ "$EXPECT_TYPE" == "FIELD_EGRESS_APPROVAL" ]] || die_json "ARG_INVALID" "--egress-context-out is only valid for FIELD_EGRESS_APPROVAL" 2
  [[ "$CONSUMPTION_STATE" == "CONSUMED" ]] || die_json "HK_EGRESS_CONTEXT_REQUIRES_CONSUMPTION" "egress approval context is written only after one-shot consumption" 14
  EXPECT_CTX="${IAAS_ROOT_PREFIX:-}/etc/iaas/egress-approval-context.json"
  EGRESS_CTX_RC=0
  EGRESS_CTX_OUT="$(python3 - "$WORK_TMP/verdict.json" "$EGRESS_CONTEXT_OUT" "$EXPECT_CTX" "$CONSUMPTION_FILE_SHA" "$EXECUTION_ID" <<'PY'
import hashlib, json, os, stat as sm, sys
verdict_path, out_path, expected_path, cons_sha_raw, exec_id = sys.argv[1:6]
verdict = json.load(open(verdict_path, encoding="utf-8"))
try:
    decision_doc = json.load(open(os.environ["IAAS_VHK_DECISION"], encoding="utf-8"))
except Exception:
    decision_doc = {}
try:
    cons_sha = json.loads(cons_sha_raw)
except Exception:
    cons_sha = None
out_path = os.path.abspath(out_path)
expected_path = os.path.abspath(expected_path)
if out_path != expected_path:
    print("PATH_NOT_FIXED"); sys.exit(3)
parent = os.path.dirname(out_path)
try:
    pst = os.lstat(parent)
except OSError:
    print("PARENT_MISSING"); sys.exit(3)
if sm.S_ISLNK(pst.st_mode) or not sm.S_ISDIR(pst.st_mode):
    print("PARENT_NOT_DIRECTORY"); sys.exit(3)
if os.path.lexists(out_path):
    try:
        st = os.lstat(out_path)
        if sm.S_ISLNK(st.st_mode) or not sm.S_ISREG(st.st_mode):
            print("EXISTING_NOT_REGULAR"); sys.exit(3)
    except OSError:
        print("EXISTING_UNREADABLE"); sys.exit(3)
doc = {
    "schema": "iaas.egress_approval_context.1",
    "case_id": verdict.get("case_id"),
    "decision_id": verdict.get("decision_id"),
    "decision_sha256": verdict.get("record_sha256"),
    "decision_type": "FIELD_EGRESS_APPROVAL",
    "verified_action": "field-egress-probe",
    "execution_id": exec_id,
    "target_host": (verdict.get("target") or {}).get("target_host"),
    "target_commit": (verdict.get("target") or {}).get("target_commit"),
    "target_manifest_sha256": (verdict.get("target") or {}).get("target_manifest_sha256"),
    "package": (verdict.get("target") or {}).get("package"),
    "consumption_file_sha256": cons_sha,
    "field_egress_scope": verdict.get("field_egress_scope"),
    "approved_destination_policy": verdict.get("approved_destination_policy"),
    "approved_destination_policy_sha256": verdict.get("approved_destination_policy_sha256"),
    "approved_probe_policy_sha256": verdict.get("approved_probe_policy_sha256"),
    "approved_probe_script_sha256": verdict.get("approved_probe_script_sha256"),
    # R1-PATCH (v14.49 R1-B04): the signed decision validity window is carried
    # into the approval context so the probe re-checks expiry right before any
    # connection (not only at consumption time).
    "valid_from": decision_doc.get("valid_from"),
    "valid_until": decision_doc.get("valid_until"),
    "max_http_requests": verdict.get("max_http_requests"),
    "automatic_retry_count": verdict.get("automatic_retry_count"),
}
tmp = out_path + ".tmp.%d" % os.getpid()
try:
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, sort_keys=True, indent=2)
        fh.write("\n")
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, out_path)
    os.chmod(out_path, 0o644)
except Exception as exc:
    try:
        os.unlink(tmp)
    except OSError:
        pass
    print("WRITE_FAILED:%s" % type(exc).__name__); sys.exit(3)
print(hashlib.sha256(open(out_path, "rb").read()).hexdigest())
PY
)" || EGRESS_CTX_RC=$?
  if [[ "$EGRESS_CTX_RC" -ne 0 ]]; then
    die_json "HK_EGRESS_CONTEXT_WRITE_FAILED" "egress approval context could not be published ($EGRESS_CTX_OUT)" 14
  fi
  EGRESS_CONTEXT_SHA="\"$EGRESS_CTX_OUT\""
fi

# --- 8. single final success JSON (only after every check completed) ---------
python3 - "$WORK_TMP/verdict.json" "$CONSUMPTION_STATE" "$CONSUMPTION_FILE_SHA" "$REVOCATIONS_DIR" "$NOW" "$PROFILE" "$EGRESS_CONTEXT_SHA" <<'PY'
import hashlib, json, os, sys
from datetime import datetime, timezone
verdict = json.load(open(sys.argv[1], encoding="utf-8"))
state = sys.argv[2]
cons_sha = sys.argv[3]
revdir = sys.argv[4]
now_raw = sys.argv[5]
profile = sys.argv[6]
egress_ctx_sha = sys.argv[7]
if now_raw and profile == "offline-test":
    checked = now_raw
else:
    checked = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
out = {
    "ok": True,
    "reason_codes": [],
    "decision_id": verdict.get("decision_id"),
    "decision_type": verdict.get("decision_type"),
    "case_id": verdict.get("case_id"),
    "action": verdict.get("action"),
    "record_sha256": verdict.get("record_sha256"),
    "revocation_state": "NOT_REVOKED",
    "consumption_state": state,
    "revocation_ledger_sha256": None,
    "time_source": "offline-test-pinned" if (now_raw and profile == "offline-test") else "system-clock",
    "checked_at_utc": checked,
}
if verdict.get("target") is not None:
    out["target"] = verdict.get("target")
if verdict.get("execution_limits") is not None:
    out["execution_limits"] = verdict.get("execution_limits")
if verdict.get("field_egress_scope") is not None:
    out["field_egress_scope"] = verdict.get("field_egress_scope")
    out["approved_destination_policy_sha256"] = verdict.get("approved_destination_policy_sha256")
    out["approved_probe_policy_sha256"] = verdict.get("approved_probe_policy_sha256")
    out["approved_probe_script_sha256"] = verdict.get("approved_probe_script_sha256")
if verdict.get("max_http_requests") is not None:
    out["max_http_requests"] = verdict.get("max_http_requests")
    out["automatic_retry_count"] = verdict.get("automatic_retry_count")
if egress_ctx_sha != "null":
    out["egress_context_sha256"] = json.loads(egress_ctx_sha)
if cons_sha != "null":
    out["consumption_file_sha256"] = json.loads(cons_sha)
lg = os.path.join(revdir, "revocation-ledger.json") if revdir else None
if lg and os.path.isfile(lg):
    out["revocation_ledger_sha256"] = hashlib.sha256(open(lg, "rb").read()).hexdigest()
print(json.dumps(out, ensure_ascii=False, sort_keys=True))
PY
exit 0
