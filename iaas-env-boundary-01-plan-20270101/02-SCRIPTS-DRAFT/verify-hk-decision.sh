#!/usr/bin/env bash
# ============================================================================
# IAAS-FIELD-ENV-BOUNDARY-01 — DRAFT SCRIPT (NEVER EXECUTED ON PRODUCTION VM)
# verify-hk-decision.sh — offline verifier for HK-signed decision records
#
# Verifies, without any network call:
#   1. detached OpenSSH signature (ssh-keygen -Y verify) against the pinned
#      allowed_signers file (HK public key only; never a private key);
#   2. iaas.hk_decision.1 schema, authority=HK, issued_by_non_hk=false;
#   3. decision_type ∈ {EXECUTION_APPROVAL, POLICY_WAIVER, ACCEPTANCE,
#      RESTORATION}; action ∈ {ISSUE, REVOKE};
#   4. validity window against --now (default current UTC);
#   5. for ACCEPTANCE: embedded iaas.hk_authority_proof.1 object compatible
#      with resolve_hk_authority_proof() in src/budget_guard.py;
#   6. optional revocation lookup in --revocations-dir: a signed REVOKE
#      record targeting this decision_id makes verification FAIL_CLOSED.
#
# The signature is over the exact decision file bytes; record_sha256 is the
# sha256 of those bytes. Exit 0 only if every check passes.
# ============================================================================
set -euo pipefail

SSH_KEYGEN="${IAAS_SSH_KEYGEN:-/usr/bin/ssh-keygen}"
DECISION=""
SIGNATURE=""
ALLOWED_SIGNERS=""
SIGNER_ID="hk"
NAMESPACE="iaas-decision"
EXPECT_TYPE=""
EXPECT_CASE=""
NOW=""
REVOCATIONS_DIR=""
SKIP_REVOCATION_LOOKUP=0

die_json() {
  printf '{"ok":false,"reason_codes":["%s"],"detail":"%s"}\n' "$1" "${2:-}"
  exit "${3:-1}"
}

usage() {
  cat <<'EOF'
Usage:
  verify-hk-decision.sh --decision FILE.json --signature FILE.sig
                        --allowed-signers FILE
                        [--signer-id hk] [--namespace iaas-decision]
                        [--expect-type TYPE] [--expect-case CASE_ID]
                        [--now ISO8601] [--revocations-dir DIR]

  Exit 0 = signature + schema + window (+ revocation) all valid.
  Any failure prints a JSON verdict with reason_codes and exits non-zero.
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --decision)          DECISION="${2:-}"; shift 2 ;;
    --signature)         SIGNATURE="${2:-}"; shift 2 ;;
    --allowed-signers)   ALLOWED_SIGNERS="${2:-}"; shift 2 ;;
    --signer-id)         SIGNER_ID="${2:-}"; shift 2 ;;
    --namespace)         NAMESPACE="${2:-}"; shift 2 ;;
    --expect-type)       EXPECT_TYPE="${2:-}"; shift 2 ;;
    --expect-case)       EXPECT_CASE="${2:-}"; shift 2 ;;
    --now)               NOW="${2:-}"; shift 2 ;;
    --revocations-dir)   REVOCATIONS_DIR="${2:-}"; shift 2 ;;
    --skip-revocation-lookup) SKIP_REVOCATION_LOOKUP=1; shift ;;
    -h|--help)           usage; exit 0 ;;
    *)                   die_json "ARG_INVALID" "unknown argument: $1" 2 ;;
  esac
done

[[ -n "$DECISION" && -r "$DECISION" ]] || die_json "HK_DECISION_FILE_MISSING" "decision file not readable" 2
[[ -n "$SIGNATURE" && -r "$SIGNATURE" ]] || die_json "HK_SIGNATURE_FILE_MISSING" "signature file not readable" 2
[[ -n "$ALLOWED_SIGNERS" && -r "$ALLOWED_SIGNERS" ]] || die_json "HK_ALLOWED_SIGNERS_MISSING" "allowed_signers not readable" 2
[[ -x "$SSH_KEYGEN" ]] || die_json "SSH_KEYGEN_MISSING" "ssh-keygen not executable" 2

# --- 1. detached signature over exact file bytes -----------------------------
SIG_OUT=""
if ! SIG_OUT="$("$SSH_KEYGEN" -Y verify -f "$ALLOWED_SIGNERS" -I "$SIGNER_ID" -n "$NAMESPACE" -s "$SIGNATURE" < "$DECISION" 2>&1)"; then
  die_json "HK_SIGNATURE_INVALID" "signature verification failed" 10
fi

RECORD_SHA="$(sha256sum -- "$DECISION" | awk '{print $1}')"
export IAAS_VHK_DECISION="$DECISION"
export IAAS_VHK_RECORD_SHA="$RECORD_SHA"
export IAAS_VHK_EXPECT_TYPE="$EXPECT_TYPE"
export IAAS_VHK_EXPECT_CASE="$EXPECT_CASE"
export IAAS_VHK_NOW="$NOW"
export IAAS_VHK_REVOKE_TARGET="${IAAS_VHK_REVOKE_TARGET:-}"

# --- 2-5. schema, authority, decision type, window, acceptance proof ---------
set +e
PY_OUT="$(python3 - <<'PY'
import json, os, re, sys
from datetime import datetime, timezone

DECISION_TYPES = {"EXECUTION_APPROVAL", "POLICY_WAIVER", "ACCEPTANCE", "RESTORATION"}
HEX64 = re.compile(r"^[0-9a-f]{64}$")
CASE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")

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

def emit(ok, reasons, **extra):
    payload = {"ok": ok, "reason_codes": reasons}
    payload.update(extra)
    print(json.dumps(payload, ensure_ascii=False, sort_keys=True))
    sys.exit(0 if ok else 1)

path = os.environ["IAAS_VHK_DECISION"]
record_sha = os.environ["IAAS_VHK_RECORD_SHA"]
expect_type = os.environ.get("IAAS_VHK_EXPECT_TYPE", "")
expect_case = os.environ.get("IAAS_VHK_EXPECT_CASE", "")
revoke_target = os.environ.get("IAAS_VHK_REVOKE_TARGET", "")
now_raw = os.environ.get("IAAS_VHK_NOW", "")
now = parse_ts(now_raw) if now_raw else datetime.now(timezone.utc)

try:
    with open(path, "rb") as fh:
        raw = fh.read()
    doc = json.loads(raw.decode("utf-8"))
except Exception:
    emit(False, ["HK_DECISION_JSON_INVALID"], record_sha256=record_sha)

if not isinstance(doc, dict):
    emit(False, ["HK_DECISION_NOT_OBJECT"], record_sha256=record_sha)

reasons = []
is_revocation_record = bool(revoke_target)

if doc.get("schema") != "iaas.hk_decision.1":
    reasons.append("HK_DECISION_SCHEMA_INVALID")
if doc.get("authority") != "HK":
    reasons.append("HK_AUTHORITY_PROOF_NOT_HK")
if doc.get("issued_by_non_hk") is not False:
    reasons.append("HK_AUTHORITY_PROOF_NOT_HK")
did = doc.get("decision_id")
if not isinstance(did, str) or not did:
    reasons.append("HK_DECISION_ID_MISSING")
case_id = doc.get("case_id")
if not isinstance(case_id, str) or not CASE_RE.match(case_id):
    reasons.append("HK_DECISION_CASE_ID_INVALID")
action = doc.get("action")
if action not in ("ISSUE", "REVOKE"):
    reasons.append("HK_DECISION_ACTION_INVALID")
dtype = doc.get("decision_type")
if dtype not in DECISION_TYPES:
    reasons.append("HK_DECISION_TYPE_INVALID")

if is_revocation_record:
    if action != "REVOKE" or doc.get("revokes") != revoke_target:
        reasons.append("HK_REVOCATION_TARGET_MISMATCH")
    if expect_case and case_id != expect_case:
        reasons.append("HK_AUTHORITY_PROOF_CASE_MISMATCH")
    if reasons:
        emit(False, reasons, record_sha256=record_sha, decision_id=did)
    emit(True, [], record_sha256=record_sha, decision_id=did, decision_type=dtype, case_id=case_id, action=action)

if action != "ISSUE":
    reasons.append("HK_DECISION_ACTION_NOT_ISSUE")
if expect_type and dtype != expect_type:
    reasons.append("HK_DECISION_TYPE_MISMATCH")
if expect_case and case_id != expect_case:
    reasons.append("HK_AUTHORITY_PROOF_CASE_MISMATCH")
if doc.get("revoked") is not False:
    reasons.append("HK_AUTHORITY_PROOF_REVOKED")
if not isinstance(doc.get("decision_scope"), (dict, list, str)) or not doc.get("decision_scope"):
    reasons.append("HK_DECISION_SCOPE_MISSING")
if not isinstance(doc.get("target"), dict) or not doc.get("target"):
    reasons.append("HK_DECISION_TARGET_MISSING")
if not isinstance(doc.get("evidence_refs"), list):
    reasons.append("HK_DECISION_EVIDENCE_REFS_INVALID")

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

if reasons:
    emit(False, reasons, record_sha256=record_sha, decision_id=did, decision_type=dtype, case_id=case_id, action=action)
emit(True, [], record_sha256=record_sha, decision_id=did, decision_type=dtype, case_id=case_id, action=action)
PY
)"
PY_RC=$?
set -e
printf '%s\n' "$PY_OUT"
if [[ "$PY_RC" -ne 0 ]]; then
  exit 11
fi

# --- 6. optional revocation lookup (signed REVOKE record) --------------------
if [[ "$SKIP_REVOCATION_LOOKUP" -eq 0 && -n "$REVOCATIONS_DIR" && -d "$REVOCATIONS_DIR" ]]; then
  DECISION_ID="$(printf '%s' "$PY_OUT" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("decision_id",""))' 2>/dev/null || true)"
  if [[ -n "$DECISION_ID" ]]; then
    REV_FILE="$REVOCATIONS_DIR/revoke-$DECISION_ID.json"
    REV_SIG="$REVOCATIONS_DIR/revoke-$DECISION_ID.json.sig"
    if [[ -f "$REV_FILE" && -f "$REV_SIG" ]]; then
      set +e
      REV_OUT="$(IAAS_VHK_REVOKE_TARGET="$DECISION_ID" "$0" \
        --decision "$REV_FILE" --signature "$REV_SIG" --allowed-signers "$ALLOWED_SIGNERS" \
        --signer-id "$SIGNER_ID" --namespace "$NAMESPACE" \
        --expect-case "$(printf '%s' "$PY_OUT" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("case_id",""))')" \
        --now "$NOW" --skip-revocation-lookup 2>&1)"
      REV_RC=$?
      set -e
      if [[ "$REV_RC" -eq 0 ]]; then
        printf '{"ok":false,"reason_codes":["HK_DECISION_REVOKED"],"decision_id":"%s","revocation_record_sha256":"%s"}\n' \
          "$DECISION_ID" "$(sha256sum -- "$REV_FILE" | awk '{print $1}')"
        exit 12
      fi
    fi
  fi
fi

exit 0
