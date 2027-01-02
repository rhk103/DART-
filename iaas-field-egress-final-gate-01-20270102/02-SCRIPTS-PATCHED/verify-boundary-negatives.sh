#!/usr/bin/env bash
# ============================================================================
# IAAS-FIELD-ENV-BOUNDARY-01-R1 (EB-N01 / EB-N03 / EB-N04, R1-A/D)
# verify-boundary-negatives.sh — negative boundary checks + DART blast check
#
# Run as `iaas-audit` AFTER an approved apply (Option B is the only direction).
# Read-only with respect to the host except a tiny fixture + the results file
# and JSON report under the run root (or the paths given by --report/--results
# for aggregation-only verification).
#
# R1 EB-N01 fixes (Astra §6):
#   * Check results are NEVER fed to the aggregator on stdin. Every result is
#     appended as one JSON line to a results file; the aggregator reads that
#     file by path (python reads its program from the heredoc, not stdin).
#   * An explicit expected-ID manifest (expected-ids.manifest.json) defines
#     the exact ID set for (option-b, build) and (option-b, field-egress).
#     PASS requires expected_ids == actual_ids, counts equal, zero missing /
#     duplicate / unexpected / unknown-status / SKIP / FAIL / PROBE_ERROR /
#     aggregation error, and a non-empty result set. PASS is NEVER derived
#     from `FAIL == 0` alone; an empty result set is INCOMPLETE, never PASS.
#   * Build stage verdict is OFFLINE_BOUNDARY_TEST_PASS; only the field-egress
#     stage (which executes the approved-host reachability + pinning probes)
#     can produce FIELD_EGRESS_VERIFIED.
#   * Probe outcome classification separates policy denial from probe/target
#     failure: ALLOWED / REFUSED / DENIED_* / DENIED_DROP_TIMEOUT / PROBE_ERROR.
#     Only explicit deny classes count as a PASS for a negative check; an
#     ambiguous ECONNREFUSED, a probe error, a malformed input address or a
#     runner failure is FAIL or PROBE_ERROR, never PASS.
#   * The report is written atomically (tmp + rename); if aggregation fails or
#     a previous report existed, it is replaced with a non-PASS (INCOMPLETE)
#     report - a stale PASS can never survive.
#
# IAAS-FIELD-EGRESS-EXEC-READY-R1 (Astra v14.48, GF-R02 / GF-R03 / GF-R05):
#   * GF-R02: host_real_auth_mirror_absent no longer inverts `[[ -e ]]`.
#     A native os.lstat probe classifies ABSENT (PASS) / PRESENT / LINK /
#     OTHER (FAIL) and observation errors (PermissionError / I/O error)
#     as ERROR (PROBE_ERROR, never PASS). An unreadable parent is NOT absence.
#   * GF-R03: the 26-check raw boundary result is preserved verbatim (no ID
#     added/removed, FAIL never turned into PASS). A NON-DART disposable
#     validation host (measured + explicitly designated) gets a separate
#     scoped technical verdict (field_egress_technical_result) that requires
#     exactly the two environment-specific failures AND real TLS identity /
#     redirect-control / DNS / policy-maintenance / unauthorized-egress
#     evidence bound to the same execution. production_boundary_accepted and
#     independent_pass_promoted stay false always.
#   * GF-R05: probe start/end, measured host, approved execution (decision id /
#     sha / execution id), target commit/manifest, approved destination policy
#     hash, probe script hash and raw-results hash are fixed into the report
#     execution_context from probe time (BOUND). In the production profile
#     the execution context files are mandatory; the offline-test profile
#     without them records OFFLINE_TEST_UNBOUND (never produced in production).
#
# IAAS-FIELD-EGRESS-EXEC-READY-R1-PATCH (Astra v14.49 R1-B01~B05, R1-M01/M02):
#   * R1-B01: the governed case id (--case-id, default IAAS-FIELD-ENV-BOUNDARY-01)
#     and the work/package ids (--work-id/--package-id, default
#     IAAS-FIELD-EGRESS-FINAL-GATE-01) are separate values written into
#     the report; a bound execution/egress context whose case_id differs is
#     refused.
#   * R1-B02: DNS / resolv.conf / hosts pin / policy maintenance evidence is
#     built ONLY from probe observations. An unobservable item is NOT_VERIFIED.
#   * R1-B03: max_connection_attempts / max_transfer_bytes / max_elapsed_seconds /
#     max_http_requests are enforced across the field-egress run; the counted
#     active probe relays every TCP payload byte (TLS handshake + GET /) in
#     both directions and stops at the transfer limit; the installed script
#     sha256 and the canonical probe policy sha256 are measured right before
#     any connection and compared with the signed values.
#   * R1-B04: the single probe execution start is claimed atomically through
#     the restricted root collector (probe-claim) against the root-only
#     consumption record and the fixed egress context; a second/parallel start
#     or an out-of-window start is refused before any connection; the run is
#     closed with probe-finish (PROBE_STARTED -> PROBE_FINISHED).
#   * R1-M01: ENOTDIR for the credential mirror is PATH_STRUCTURE_INVALID
#     (PROBE_ERROR), no longer ABSENT.
#   * R1-M02: redirect control distinguishes redirect_observed and
#     redirect_3xx_runtime_branch (EXERCISED_3XX_NOT_FOLLOWED / NOT_EXERCISED).
#
# FINAL-GATE-01 (Astra v14.50 PATCH-G01/G02):
#   * PATCH-G01: in the bound field-egress flow the approved destination is
#     prepared AFTER the decision B consumption/context/script/policy/window
#     validation and BEFORE the single probing start claim:
#       decision B validated+consumed -> `iaas-egress-allow prepare` (approved
#       hosts only, host-side address acquisition, nft apply+verify) ->
#       probe-claim -> probe. If preparation fails the run aborts (rc 16
#       E_DESTINATION_PREPARE_FAILED) with the default block state preserved and
#       no probe connection. If claim or a later pre-probe step fails after
#       preparation, the prepared policy is restored to default-deny. The
#       probe evidence records host-side address acquisition separately from
#       the sandbox DNS observation and states the exact limit measurement
#       scope (counted-probe relayed TCP payload vs VM NIC total bytes).
#   * PATCH-G02: probe-claim / probe-finish input files must be regular,
#     non-symlink files inside the fixed approved intake directory (0600, not
#     world accessible); claim/finish durability failures are fail-closed
#     (no probe start when the start state is not durably verified; recovery
#     marker + durability_verified=false on finish).
#
# Extra modes for regression tests (no probes):
#   --aggregate-only --results FILE [--stage build|field-egress] [--report FILE]
#   --verify-report REPORT --results FILE [--stage ...] [--manifest FILE]
# ============================================================================
set -euo pipefail
umask 077

PROFILE="${IAAS_EXECUTION_PROFILE:-production}"
case "$PROFILE" in
  production|offline-test) : ;;
  *) printf 'ERROR[E_PROFILE]: invalid IAAS_EXECUTION_PROFILE\n' >&2; exit 2 ;;
esac
PREFIX="${IAAS_ROOT_PREFIX:-}"
if [[ "$PROFILE" == "production" && -n "$PREFIX" ]]; then
  printf 'ERROR[E_PROFILE]: IAAS_ROOT_PREFIX is forbidden in the production profile\n' >&2; exit 2
fi
if [[ "$PROFILE" == "production" && -n "${IAAS_INTAKE_DIR:-}" ]]; then
  printf 'ERROR[E_PROFILE]: IAAS_INTAKE_DIR is forbidden in the production profile\n' >&2; exit 2
fi
MODE=""
STAGE="build"
RUN_ROOT=""
INPUT_DIR=""
RUNNER=""
REPORT=""
RESULTS=""
EXPECTED_MANIFEST=""
BLOCKED_PROBE_IP=""
BLOCKED_PROBE_PORT="443"
CASE_ID="IAAS-FIELD-ENV-BOUNDARY-01"
WORK_ID="IAAS-FIELD-EGRESS-FINAL-GATE-01"
PACKAGE_ID="IAAS-FIELD-EGRESS-FINAL-GATE-01"
NOW_PIN=""
APPROVED_HOST=""
APPROVED_PORT="443"
HOST_LOOPBACK_PORT="22"
EXECUTION_CONTEXT=""
EGRESS_CONTEXT=""
RUN_ID=""
ENVIRONMENT_CLASS="UNSPECIFIED"
EVIDENCE_OUT=""
EGRESS_HELPER="${IAAS_EGRESS_HELPER:-$PREFIX/usr/local/sbin/iaas-egress-allow}"
EGRESS_CONF="${IAAS_EGRESS_CONF:-$PREFIX/etc/iaas/egress-allowlist.conf}"
COLLECTOR_BIN="$PREFIX/usr/local/sbin/iaas-collector"
INTAKE_DIR="${IAAS_INTAKE_DIR:-$PREFIX/srv/iaas/intake}"
EVIDENCE_ROOT="${IAAS_EVIDENCE_DIR:-$PREFIX/var/lib/iaas-evidence}"
PROBE_CLAIM_FILE=""
PROBE_FINISH_FILE=""
PREPARE_APPLIED=0
PROBE_CLAIMED=0
AGGREGATE_ONLY=0
VERIFY_REPORT_MODE=0

die() { printf 'ERROR[%s]: %s\n' "${1:-E}" "${2:-failed}" >&2; exit "${3:-1}"; }
usage() {
  cat <<'EOF'
Usage:
  verify-boundary-negatives.sh --mode option-b [--stage build|field-egress]
                               [--run-root DIR] [--input-dir DIR] [--runner PATH]
                               [--expected-manifest FILE] [--report FILE]
                               [--blocked-probe-ip IP] [--blocked-probe-port 443]
                               [--approved-host HOST] [--approved-port 443]
                               [--host-loopback-port 22]
                               [--execution-context FILE] [--egress-context FILE]
                               [--run-id ID] [--environment-class CLASS]
                               [--evidence-out FILE] [--case-id GOV_CASE]
                               [--work-id WORK_ID] [--package-id PACKAGE_ID]
                               [--now ISO8601]  (offline-test profile only)
  verify-boundary-negatives.sh --aggregate-only --results FILE
                               [--stage build|field-egress] [--report FILE]
                               [--expected-manifest FILE]
  verify-boundary-negatives.sh --verify-report REPORT --results FILE
                               [--stage build|field-egress] [--expected-manifest FILE]
                               [--evidence-file FILE] [--execution-context-report FILE]
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --mode)               MODE="${2:-}"; shift 2 ;;
    --stage)              STAGE="${2:-}"; shift 2 ;;
    --run-root)           RUN_ROOT="${2:-}"; shift 2 ;;
    --input-dir)          INPUT_DIR="${2:-}"; shift 2 ;;
    --runner)             RUNNER="${2:-}"; shift 2 ;;
    --report)             REPORT="${2:-}"; shift 2 ;;
    --results)            RESULTS="${2:-}"; shift 2 ;;
    --expected-manifest)  EXPECTED_MANIFEST="${2:-}"; shift 2 ;;
    --blocked-probe-ip)   BLOCKED_PROBE_IP="${2:-}"; shift 2 ;;
    --blocked-probe-port) BLOCKED_PROBE_PORT="${2:-}"; shift 2 ;;
    --approved-host)      APPROVED_HOST="${2:-}"; shift 2 ;;
    --approved-port)      APPROVED_PORT="${2:-}"; shift 2 ;;
    --host-loopback-port) HOST_LOOPBACK_PORT="${2:-}"; shift 2 ;;
    --execution-context)  EXECUTION_CONTEXT="${2:-}"; shift 2 ;;
    --egress-context)     EGRESS_CONTEXT="${2:-}"; shift 2 ;;
    --run-id)             RUN_ID="${2:-}"; shift 2 ;;
    --environment-class)  ENVIRONMENT_CLASS="${2:-}"; shift 2 ;;
    --evidence-out)       EVIDENCE_OUT="${2:-}"; shift 2 ;;
    --evidence-file)      EVIDENCE_OUT="${2:-}"; shift 2 ;;
    --execution-context-report) EXECUTION_CONTEXT="${2:-}"; shift 2 ;;
    --case-id)            CASE_ID="${2:-}"; shift 2 ;;
    --work-id)            WORK_ID="${2:-}"; shift 2 ;;
    --package-id)         PACKAGE_ID="${2:-}"; shift 2 ;;
    --now)                NOW_PIN="${2:-}"; shift 2 ;;
    --aggregate-only)     AGGREGATE_ONLY=1; shift ;;
    --verify-report)      VERIFY_REPORT_MODE=1; REPORT="${2:-}"; shift 2 ;;
    -h|--help)            usage; exit 0 ;;
    *)                    die E_ARG "unknown argument: $1" 2 ;;
  esac
done

[[ "$STAGE" == "build" || "$STAGE" == "field-egress" ]] || die E_ARG "--stage must be build or field-egress" 2
if [[ -n "$NOW_PIN" && "$PROFILE" != "offline-test" ]]; then
  die E_PROFILE "--now is only permitted in the offline-test profile; production uses the trusted system clock" 2
fi
[[ "$CASE_ID" =~ ^IAAS-[A-Za-z0-9][A-Za-z0-9._-]{0,58}$ ]] || die E_ARG "--case-id is invalid" 2
[[ "$WORK_ID" =~ ^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$ ]] || die E_ARG "--work-id is invalid" 2
[[ "$PACKAGE_ID" =~ ^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$ ]] || die E_ARG "--package-id is invalid" 2
case "$ENVIRONMENT_CLASS" in
  UNSPECIFIED|NON_DART_DISPOSABLE_VALIDATION|non-dart-disposable-validation) : ;;
  *) die E_ARG "--environment-class must be NON_DART_DISPOSABLE_VALIDATION (or omitted)" 2 ;;
esac
[[ "$ENVIRONMENT_CLASS" == "non-dart-disposable-validation" ]] && ENVIRONMENT_CLASS="NON_DART_DISPOSABLE_VALIDATION"
if [[ -n "$RUN_ID" && ! "$RUN_ID" =~ ^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$ ]]; then
  die E_ARG "--run-id is invalid" 2
fi
SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd)"
if [[ -z "$EXPECTED_MANIFEST" ]]; then
  if [[ "$PROFILE" == "production" && -f "$PREFIX/usr/local/lib/iaas/expected-ids.manifest.json" ]]; then
    EXPECTED_MANIFEST="$PREFIX/usr/local/lib/iaas/expected-ids.manifest.json"
  elif [[ -f "$SCRIPT_DIR/expected-ids.manifest.json" ]]; then
    EXPECTED_MANIFEST="$SCRIPT_DIR/expected-ids.manifest.json"
  elif [[ -f "$PREFIX/usr/local/lib/iaas/expected-ids.manifest.json" ]]; then
    EXPECTED_MANIFEST="$PREFIX/usr/local/lib/iaas/expected-ids.manifest.json"
  fi
fi
[[ -n "$EXPECTED_MANIFEST" && -r "$EXPECTED_MANIFEST" ]] || die E_MANIFEST "expected-id manifest missing/unreadable (--expected-manifest)" 2
EXPECTED_MANIFEST_SHA="$(sha256sum -- "$EXPECTED_MANIFEST" | awk '{print $1}')"
if [[ "$PROFILE" == "production" && -n "$EXPECTED_MANIFEST" ]]; then
  case "$EXPECTED_MANIFEST" in
    "$PREFIX/usr/local/lib/iaas/expected-ids.manifest.json") : ;;
    *) die E_PROFILE "--expected-manifest override is forbidden in the production profile" 2 ;;
  esac
fi

# ---------------------------------------------------------------------------
# Aggregator (also handles --verify-report). Program is on stdin via heredoc;
# RESULTS is read from a file argument, never from stdin.
# ---------------------------------------------------------------------------
run_aggregator() {
  local report_path="$1" results_path="$2" mode="$3" stage="$4" manifest="$5" out_fh="$6" vmode="$7" evidence_path="$8" context_path="$9" env_class="${10}"
  python3 - "$report_path" "$results_path" "$mode" "$stage" "$manifest" "$out_fh" "$vmode" "$(id -un)" "$PREFIX" "$PROFILE" "$evidence_path" "$context_path" "$env_class" "$CASE_ID" "$WORK_ID" "$PACKAGE_ID" <<'PY'
import hashlib, json, os, re, sys
from datetime import datetime, timezone

(report_path, results_path, mode, stage, manifest_path, out_fh, vmode, user,
 prefix, profile, evidence_path, context_path, env_class, case_id, work_id,
 package_id) = sys.argv[1:17]
vmode = vmode == "1"
HEX64 = re.compile(r"^[0-9a-f]{64}$")
HEX40 = re.compile(r"^[0-9a-f]{40}$")
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
EXEC_RE = re.compile(r"^EXEC-[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
HOST_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{3,127}$")
FQDN_RE = re.compile(r"^(?=.{4,253}$)[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$")
ENV_CLASS_DESIGNATED = "NON_DART_DISPOSABLE_VALIDATION"
ENV_FAILURE_IDS = ("blast_dart_services_active", "blast_postgres_listening")
TECH_PASS_STATUS = "PASS_REAL_EGRESS_SCOPE_ONLY"

def now_utc():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def parse_ts(v):
    if not isinstance(v, str) or not v:
        return None
    try:
        s = v.strip()
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        d = datetime.fromisoformat(s)
        if d.tzinfo is None:
            return None
        return d.astimezone(timezone.utc)
    except Exception:
        return None

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

def canon_sha(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()

def measure_host(prefix_path):
    p = os.path.join(prefix_path, "etc", "machine-id") if prefix_path else "/etc/machine-id"
    try:
        raw = open(p, "r", encoding="utf-8").read().strip()
    except OSError:
        return None
    if not re.match(r"^[0-9a-fA-F]{8,64}$", raw):
        return None
    return "iaas-host-v1-" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]

def emit(payload, rc):
    if out_fh == "-":
        print(json.dumps(payload, ensure_ascii=False, sort_keys=True))
    else:
        with open(out_fh, "a", encoding="utf-8") as fh:
            print(json.dumps(payload, ensure_ascii=False, sort_keys=True), file=fh)
    sys.exit(rc)

def env_class_of(meas):
    if not isinstance(meas, dict) or meas.get("observation_complete") is not True:
        return "UNVERIFIED", ["ENVIRONMENT_OBSERVATION_INCOMPLETE"]
    units = meas.get("units")
    if not isinstance(units, dict) or len(units) != 4:
        return "UNVERIFIED", ["ENVIRONMENT_UNITS_INCOMPLETE"]
    active = meas.get("units_active_count")
    if active == 0 and meas.get("postgres_5432") is False and meas.get("sshd_22") is True:
        return ENV_CLASS_DESIGNATED, []
    if active == 4 and meas.get("postgres_5432") is True and meas.get("sshd_22") is True:
        return "DART_ACTIVE_HOST", []
    return "UNVERIFIED", ["ENVIRONMENT_MIXED_OR_UNCLASSIFIED"]

def compute_technical_result(checks, expected, overall, verdict, evidence, ctx, stage, counts):
    """GF-R03 scoped technical verdict. The raw boundary result is preserved
    verbatim and never altered; this block can only add a clearly scoped
    non-DART FIELD-EGRESS technical verdict with production_boundary_accepted
    and independent_pass_promoted fixed to false."""
    reasons = []
    tally = {"PASS": 0, "FAIL": 0, "SKIP": 0, "PROBE_ERROR": 0, "INCOMPLETE": 0}
    for c in checks:
        if isinstance(c, dict) and c.get("status") in tally:
            tally[c["status"]] += 1
    res = {
        "schema": "iaas.field_egress_technical_result.1",
        "applicable": False,
        "environment_class": "UNVERIFIED",
        "environment_class_designated": env_class == ENV_CLASS_DESIGNATED,
        "environment_specific_failures": [],
        "raw_boundary_result": {
            "expected": len(expected), "actual": len(checks),
            "pass": tally["PASS"], "fail": tally["FAIL"], "skip": tally["SKIP"],
            "probe_error": tally["PROBE_ERROR"], "incomplete": tally["INCOMPLETE"],
            "overall": overall, "verdict": verdict,
            "preserved_unchanged": True,
        },
        "required_controls_verified": False,
        "tls_identity_verified": False,
        "redirect_control_verified": False,
        "unauthorized_egress_denied": False,
        "dns_scope_verified": False,
        "policy_maintained_verified": False,
        "probe_limits_verified": False,
        "dns_observation_status": None,
        "policy_maintenance_basis": None,
        "continuous_policy_monitoring_verified": False,
        "status": "NOT_APPLICABLE",
        "reason_codes": [],
        "production_boundary_accepted": False,
        "independent_pass_promoted": False,
    }
    if stage != "field-egress":
        res["reason_codes"] = ["STAGE_NOT_FIELD_EGRESS"]
        return res
    if overall == "PASS" and verdict == "FIELD_EGRESS_VERIFIED":
        res["reason_codes"] = ["RAW_BOUNDARY_PASS_NO_SCOPED_VERDICT_NEEDED"]
        return res
    # evaluate eligibility for the scoped non-DART technical verdict
    elig_ok = True
    if not res["environment_class_designated"]:
        elig_ok = False
        reasons.append("ENVIRONMENT_CLASS_NOT_DESIGNATED")
    if not isinstance(evidence, dict):
        elig_ok = False
        reasons.append("FIELD_EGRESS_EVIDENCE_MISSING")
        evidence = {}
    if not isinstance(ctx, dict) or ctx.get("binding_state") != "BOUND":
        elig_ok = False
        reasons.append("EXECUTION_CONTEXT_NOT_BOUND")
        ctx = ctx if isinstance(ctx, dict) else {}
    em = evidence.get("environment_measurement") if isinstance(evidence.get("environment_measurement"), dict) else {}
    m_start = em.get("start") if isinstance(em.get("start"), dict) else {}
    m_end = em.get("end") if isinstance(em.get("end"), dict) else {}
    c_start, r_start = env_class_of(m_start)
    c_end, r_end = env_class_of(m_end)
    if c_start == ENV_CLASS_DESIGNATED and c_end == ENV_CLASS_DESIGNATED:
        res["environment_class"] = ENV_CLASS_DESIGNATED
    elif c_start == "DART_ACTIVE_HOST" or c_end == "DART_ACTIVE_HOST":
        res["environment_class"] = "DART_ACTIVE_HOST"
        elig_ok = False
        reasons.append("NOT_A_NON_DART_VALIDATION_HOST")
    else:
        res["environment_class"] = "UNVERIFIED"
        elig_ok = False
        reasons.extend(["ENVIRONMENT_CLASS_UNVERIFIED"] + r_start + r_end)
    def _norm_meas(m):
        return {k: m.get(k) for k in ("observation_complete", "units", "units_active_count",
                                      "sshd_22", "postgres_5432", "systemctl_rc", "ss_rc")}
    if not (c_start == ENV_CLASS_DESIGNATED and c_end == ENV_CLASS_DESIGNATED and _norm_meas(m_start) == _norm_meas(m_end)):
        if c_start == ENV_CLASS_DESIGNATED and c_end == ENV_CLASS_DESIGNATED and _norm_meas(m_start) != _norm_meas(m_end):
            reasons.append("ENVIRONMENT_CHANGED_DURING_PROBE")
        elig_ok = False
    expected_set = set(expected)
    id_list = [c.get("id") for c in checks if isinstance(c, dict)]
    fail_ids = sorted([c["id"] for c in checks if isinstance(c, dict) and c.get("status") == "FAIL"])
    non_pass_other = sorted([c["id"] for c in checks if isinstance(c, dict) and c.get("status") != "PASS" and c.get("id") not in ENV_FAILURE_IDS])
    dup = len(id_list) != len(set(id_list))
    missing = sorted(expected_set - set(id_list))
    unexpected = sorted(set(id_list) - expected_set)
    if fail_ids:
        res["environment_specific_failures"] = fail_ids
    if stage == "field-egress":
        if set(fail_ids) != set(ENV_FAILURE_IDS):
            elig_ok = False
            reasons.append("RAW_FAILURES_NOT_ENV_SPECIFIC")
        if non_pass_other:
            elig_ok = False
            reasons.extend(["NON_ENV_CHECK_NOT_PASS:%s" % i for i in non_pass_other[:8]])
        if counts.get("SKIP", 0) or counts.get("PROBE_ERROR", 0) or counts.get("INCOMPLETE", 0):
            elig_ok = False
            reasons.append("SKIP_PROBE_ERROR_OR_INCOMPLETE_PRESENT")
        if dup or missing or unexpected or len(checks) != len(expected):
            elig_ok = False
            reasons.append("RAW_CHECK_SET_INCOMPLETE_OR_DUPLICATED")
        if overall != "FAIL" or verdict != "FAIL":
            elig_ok = False
            reasons.append("RAW_BOUNDARY_RESULT_NOT_PRESERVED_FAIL")
    # control evidence (bound to the same execution context)
    tls = evidence.get("tls_identity") if isinstance(evidence.get("tls_identity"), dict) else {}
    red = evidence.get("redirect_control") if isinstance(evidence.get("redirect_control"), dict) else {}
    dns = evidence.get("dns_scope") if isinstance(evidence.get("dns_scope"), dict) else {}
    pol = evidence.get("policy_maintenance") if isinstance(evidence.get("policy_maintenance"), dict) else {}
    una = evidence.get("unauthorized_egress") if isinstance(evidence.get("unauthorized_egress"), dict) else {}
    dest = evidence.get("destination") if isinstance(evidence.get("destination"), dict) else {}
    ev_exec = evidence.get("execution_id")
    ev_run = evidence.get("run_id")
    if ctx.get("binding_state") == "BOUND":
        if ev_exec != ctx.get("execution_id") or ev_run != ctx.get("run_id"):
            reasons.append("FIELD_EGRESS_EVIDENCE_RUN_MISMATCH")
            elig_ok = False
    scope = ctx.get("approved_destination_policy_sha256") if ctx.get("binding_state") == "BOUND" else None
    dest_scope_ok = True
    if ctx.get("binding_state") == "BOUND":
        if scope is None or dest.get("approved_destination_policy_sha256") != scope or dest.get("in_approved_scope") is not True:
            dest_scope_ok = False
            reasons.append("APPROVED_DESTINATION_POLICY_MISMATCH")
    def _is_hex64(v):
        return isinstance(v, str) and bool(HEX64.match(v))
    def _is_int(v):
        return isinstance(v, int) and not isinstance(v, bool)
    tls_ok = (
        tls.get("status") == "TLS_VERIFIED"
        and tls.get("san_match") is True and tls.get("chain_verified") is True
        and tls.get("validity_ok") is True and tls.get("no_verify_bypass") is True
        and isinstance(tls.get("host"), str) and FQDN_RE.match(tls.get("host") or "")
        and _is_int(tls.get("port"))
        and tls.get("host") == dest.get("approved_host") and tls.get("port") == dest.get("approved_port")
        and isinstance(dest.get("approved_host"), str) and FQDN_RE.match(dest.get("approved_host") or "")
        and dest_scope_ok
        and tls.get("execution_id") == evidence.get("execution_id")
        and tls.get("run_id") == evidence.get("run_id")
        # R1-PATCH (v14.49 R1-B02): observed peer IP bound to the approved pin set
        and isinstance(tls.get("observed_peer_ip"), str) and tls.get("observed_peer_ip") != ""
        and tls.get("peer_ip_in_approved_pin_set") is True
        and _is_hex64(tls.get("approved_pin_set_sha256"))
    )
    red_ok = (
        red.get("status") == "REDIRECT_CONTROL_OK"
        and red.get("auto_redirect_followed") is False
        and red.get("cross_origin_follow_attempted") is False
        and _is_int(red.get("status_code"))
        and red.get("execution_id") == evidence.get("execution_id")
        and red.get("run_id") == evidence.get("run_id")
        and red.get("redirect_follow_disabled") is True
        and red.get("redirect_3xx_runtime_branch") in ("EXERCISED_3XX_NOT_FOLLOWED", "NOT_EXERCISED")
        and _is_int(red.get("http_requests_issued")) and red.get("http_requests_issued") >= 1
    )
    una_ok = (una.get("loopback_blocked_pass") is True and una.get("unapproved_blocked_pass") is True)
    # R1-PATCH (v14.49 R1-B02): DNS / resolv.conf / hosts pin evidence derived from
    # actual probe observations (never fixed success values).
    resolv = dns.get("resolv_conf_observation") if isinstance(dns.get("resolv_conf_observation"), dict) else {}
    dns_ok = (
        dns.get("hosts_probe_observation") == "HOSTS_PINNED"
        and resolv.get("present") is False
        and dns.get("dns_probe_observation") == "DNS_BLOCKED"
        and dns.get("dns_observation_status") == "OBSERVED_PINNED_ONLY"
        and dns.get("dns_scope") == "PINNED_HOSTS_ONLY"
        and dns.get("peer_ip_in_approved_pin_set") is True
        and isinstance(dns.get("observed_peer_ip"), str) and dns.get("observed_peer_ip") != ""
        and dns.get("observed_peer_ip") == tls.get("observed_peer_ip")
        and _is_hex64(dns.get("approved_pin_set_sha256"))
        and dns.get("approved_pin_set_sha256") == tls.get("approved_pin_set_sha256")
    )
    # R1-PATCH (v14.49 R1-B02): policy maintenance is reported as an observation
    # image (before/after/samples); continuous monitoring is NOT claimed.
    pol_ok = (
        pol.get("policy_observation_status") == "POLICY_VERIFIED_BEFORE_AND_AFTER"
        and pol.get("policy_lost_observed") is False
        and _is_hex64(pol.get("policy_before_sha256"))
        and pol.get("policy_before_sha256") == pol.get("policy_after_sha256")
        and pol.get("continuous_policy_monitoring") == "CONTINUOUS_POLICY_MONITORING_NOT_VERIFIED"
    )
    # R1-PATCH (v14.49 R1-B03): integrated probe limits must be enforced and observed.
    lim = evidence.get("limits") if isinstance(evidence.get("limits"), dict) else {}
    def _le(used_k, max_k):
        u, m = lim.get(used_k), lim.get(max_k)
        return _is_int(u) and _is_int(m) and m >= 1 and 0 <= u <= m
    limits_ok = (
        lim.get("limit_enforcement") == "ENFORCED_AND_OBSERVED"
        and _le("connection_attempts_used", "max_connection_attempts")
        and _le("transfer_bytes_used", "max_transfer_bytes")
        and _le("elapsed_seconds_used", "max_elapsed_seconds")
        and _le("http_requests_used", "max_http_requests")
        and lim.get("automatic_retry_count") == 0 and lim.get("automatic_retries_observed") == 0
        and lim.get("probe_connection_attempts") == 1
        and lim.get("http_requests_used") == red.get("http_requests_issued")
        and lim.get("max_connection_attempts") == dest.get("max_connection_attempts")
        and lim.get("max_transfer_bytes") == dest.get("max_transfer_bytes")
        and lim.get("max_elapsed_seconds") == dest.get("max_elapsed_seconds")
        and lim.get("max_http_requests") == dest.get("max_http_requests")
    )
    res["tls_identity_verified"] = bool(tls_ok)
    res["redirect_control_verified"] = bool(red_ok)
    res["unauthorized_egress_denied"] = bool(una_ok)
    res["dns_scope_verified"] = bool(dns_ok)
    res["policy_maintained_verified"] = bool(pol_ok)
    res["probe_limits_verified"] = bool(limits_ok)
    res["dns_observation_status"] = dns.get("dns_observation_status")
    res["policy_maintenance_basis"] = "POLICY_VERIFIED_BEFORE_AND_AFTER" if pol_ok else None
    res["continuous_policy_monitoring_verified"] = False
    for label, ok in (("TLS_IDENTITY", tls_ok), ("REDIRECT_CONTROL", red_ok),
                      ("UNAUTHORIZED_EGRESS_DENIED", una_ok), ("DNS_SCOPE", dns_ok),
                      ("POLICY_MAINTAINED", pol_ok), ("PROBE_LIMITS", limits_ok)):
        if not ok:
            reasons.append("%s_NOT_VERIFIED" % label)
    controls_ok = tls_ok and red_ok and una_ok and dns_ok and pol_ok and limits_ok
    res["required_controls_verified"] = bool(controls_ok)
    res["applicable"] = bool(elig_ok and controls_ok)
    if elig_ok and controls_ok:
        res["status"] = TECH_PASS_STATUS
        res["reason_codes"] = []
    else:
        res["status"] = "NOT_VERIFIED"
        res["reason_codes"] = sorted(set(reasons)) or ["SCOPED_TECHNICAL_CONTROLS_NOT_VERIFIED"]
    res["production_boundary_accepted"] = False
    res["independent_pass_promoted"] = False
    return res

try:
    manifest = json.load(open(manifest_path, encoding="utf-8"))
    if manifest.get("schema") != "iaas.expected_ids.1":
        raise ValueError("manifest schema")
    set_key = "%s|%s" % (mode, stage)
    sets = manifest.get("sets", {})
    if set_key not in sets:
        raise KeyError("manifest has no set for " + set_key)
    expected = sets[set_key]
    if not isinstance(expected, list) or not expected or not all(isinstance(x, str) and x for x in expected):
        raise ValueError("manifest expected list invalid")
    if len(set(expected)) != len(expected):
        raise ValueError("manifest contains duplicate expected id")
except Exception as exc:
    payload = {"ok": False, "overall": "INCOMPLETE", "verdict": "INCOMPLETE",
               "aggregation_error": True, "aggregation_error_detail": "manifest: %s" % exc,
               "stage": stage, "mode": mode}
    sys.exit(emit(payload, 1))

manifest_sha = sha256_file(manifest_path)
expected_set = set(expected)

checks = []
agg_errors = []
results_missing = False
results_empty = False
results_sha = None
actual_ids = []
counts = {"PASS": 0, "FAIL": 0, "SKIP": 0, "PROBE_ERROR": 0, "INCOMPLETE": 0}
unknown_status_ids = []

if not os.path.isfile(results_path):
    results_missing = True
    agg_errors.append("RESULTS_FILE_MISSING")
else:
    try:
        results_sha = sha256_file(results_path)
        raw_lines = open(results_path, "r", encoding="utf-8").read().splitlines()
    except Exception as exc:
        raw_lines = []
        agg_errors.append("RESULTS_FILE_UNREADABLE:%s" % exc)
    nonempty = [l for l in raw_lines if l.strip()]
    if not nonempty:
        results_empty = True
    for lineno, line in enumerate(nonempty, start=1):
        try:
            obj = json.loads(line)
        except Exception:
            agg_errors.append("RESULT_LINE_CORRUPT:%d" % lineno)
            continue
        if not isinstance(obj, dict):
            agg_errors.append("RESULT_LINE_NOT_OBJECT:%d" % lineno)
            continue
        cid = obj.get("id")
        status = obj.get("status")
        detail = obj.get("detail", "")
        if not isinstance(cid, str) or not cid:
            agg_errors.append("RESULT_ID_INVALID:%d" % lineno)
            continue
        if not isinstance(status, str):
            agg_errors.append("RESULT_STATUS_INVALID:%d" % lineno)
            continue
        if not isinstance(detail, str):
            detail = str(detail)
        actual_ids.append(cid)
        if status in counts:
            counts[status] += 1
        else:
            unknown_status_ids.append("%s:%s" % (cid, status))
        checks.append({"id": cid, "status": status, "detail": detail})

from collections import Counter
id_counts = Counter(actual_ids)
duplicates = sorted([k for k, v in id_counts.items() if v > 1])
actual_set = set(actual_ids)
missing = sorted(expected_set - actual_set)
unexpected = sorted(actual_set - expected_set)
expected_count = len(expected)
actual_count = len(actual_ids)
count_mismatch = expected_count != actual_count
aggregation_error = bool(agg_errors) or results_missing
fail_count = counts["FAIL"]
skip_count = counts["SKIP"]
probe_error_count = counts["PROBE_ERROR"]
incomplete_count = counts["INCOMPLETE"]
required_skip_count = skip_count  # every manifest ID is mandatory
unknown_status_count = len(unknown_status_ids)

evidence_complete = (
    not aggregation_error
    and not results_empty
    and expected_count > 0
    and actual_count == expected_count
    and actual_set == expected_set
    and len(missing) == 0
    and len(duplicates) == 0
    and len(unexpected) == 0
    and unknown_status_count == 0
    and required_skip_count == 0
    and fail_count == 0
    and probe_error_count == 0
    and incomplete_count == 0
)

if evidence_complete:
    overall = "PASS"
    verdict = "OFFLINE_BOUNDARY_TEST_PASS" if stage == "build" else "FIELD_EGRESS_VERIFIED"
elif fail_count > 0 or len(unexpected) > 0 or (not aggregation_error and results_empty is False and unknown_status_count > 0):
    overall = "FAIL"
    verdict = "FAIL"
else:
    overall = "INCOMPLETE"
    verdict = "INCOMPLETE"

integrity = {
    "expected_count": expected_count,
    "actual_count": actual_count,
    "count_mismatch": count_mismatch,
    "missing_count": len(missing),
    "missing_ids": missing,
    "duplicate_count": len(duplicates),
    "duplicate_ids": duplicates,
    "unexpected_count": len(unexpected),
    "unexpected_ids": unexpected,
    "unknown_status_count": unknown_status_count,
    "unknown_status_ids": unknown_status_ids,
    "required_skip_count": required_skip_count,
    "fail_count": fail_count,
    "probe_error_count": probe_error_count,
    "incomplete_count": incomplete_count,
    "aggregation_error": aggregation_error,
    "aggregation_errors": agg_errors,
    "results_missing": results_missing,
    "results_empty": results_empty,
    "evidence_complete": evidence_complete,
}

# ---- GF-R05 execution context (bound at probe time or offline-test unbound)
measured_host = measure_host(prefix)
ctx = None
if context_path and context_path != "-" and os.path.isfile(context_path):
    try:
        ctx = json.load(open(context_path, encoding="utf-8"))
    except Exception as exc:
        ctx = None
        agg_errors.append("EXECUTION_CONTEXT_DOC_UNREADABLE")
if not isinstance(ctx, dict):
    ctx = {
        "schema": "iaas.report_execution_context.1",
        "binding_state": "OFFLINE_TEST_UNBOUND" if profile == "offline-test" else "UNBOUND",
        "context_profile": profile,
        "case_id": None, "decision_id": None, "decision_sha256": None,
        "execution_id": None, "run_id": None,
        "measured_host": measured_host,
        "target_commit": None, "target_manifest_sha256": None,
        "expected_manifest_sha256": manifest_sha,
        "stage": stage,
        "approved_destination_policy_sha256": None,
        "approved_probe_script_sha256": None,
        "egress_decision_id": None, "egress_decision_sha256": None, "egress_execution_id": None,
        "probe_started_at": None, "probe_completed_at": None,
        "raw_results_sha256": results_sha,
        "execution_context_file_sha256": None, "egress_context_file_sha256": None,
    }
ctx["expected_manifest_sha256"] = manifest_sha
ctx["raw_results_sha256"] = results_sha
ctx["stage"] = stage
if ctx.get("case_id") is not None and ctx.get("case_id") != case_id:
    agg_errors.append("EXECUTION_CONTEXT_CASE_ID_MISMATCH:%s" % ctx.get("case_id"))
    aggregation_error = True
    evidence_complete = False
    overall = "FAIL"
    verdict = "FAIL"
    integrity["aggregation_error"] = True
    integrity["aggregation_errors"] = agg_errors
    integrity["evidence_complete"] = False

# ---- GF-R03 evidence + scoped technical result
evidence = None
if evidence_path and evidence_path != "-" and os.path.isfile(evidence_path):
    try:
        evidence = json.load(open(evidence_path, encoding="utf-8"))
    except Exception:
        evidence = None
# R1-PATCH (v14.49 R1-B03): a field-egress run whose integrated probe limits were
# not enforced-and-observed can never keep a PASS overall (raw check statuses are
# not rewritten; the top-level verdict is downgraded to FAIL only).
probe_limit_gate = None
if stage == "field-egress" and isinstance(evidence, dict):
    lim = evidence.get("limits") if isinstance(evidence.get("limits"), dict) else {}
    if lim.get("limit_enforcement") != "ENFORCED_AND_OBSERVED":
        probe_limit_gate = "PROBE_LIMIT_ENFORCEMENT_NOT_OBSERVED:%s" % lim.get("limit_enforcement")
        evidence_complete = False
        overall = "FAIL"
        verdict = "FAIL"
        integrity["evidence_complete"] = False
technical = compute_technical_result(checks, expected, overall, verdict, evidence, ctx, stage, counts)

report = {
    "schema": "iaas.env_boundary.negative_checks.3",
    "work_id": work_id,
    "case_id": case_id,
    "package_id": package_id,
    "r1_revision": "EXEC-READY-R1-PATCH",
    "mode": mode,
    "stage": stage,
    "user": user,
    "overall": overall,
    "verdict": verdict,
    "evidence_complete": evidence_complete,
    "aggregation_error": aggregation_error,
    "counts": {
        "expected": expected_count,
        "actual": actual_count,
        "PASS": counts["PASS"],
        "FAIL": counts["FAIL"],
        "SKIP": counts["SKIP"],
        "PROBE_ERROR": counts["PROBE_ERROR"],
        "INCOMPLETE": counts["INCOMPLETE"],
    },
    "integrity": integrity,
    "expected_manifest_sha256": manifest_sha,
    "expected_ids": expected,
    "results_file_sha256": results_sha,
    "checks": checks,
    "generated_at_utc": now_utc(),
    "probe_limit_gate": probe_limit_gate,
    "execution_context": ctx,
    "field_egress_technical_result": technical,
}
if evidence is not None:
    report["field_egress_evidence"] = evidence

if vmode:
    # cross-check an existing report against the raw results file + manifest
    mismatches = []
    try:
        existing = json.load(open(report_path, encoding="utf-8"))
    except Exception as exc:
        emit({"ok": False, "reason_codes": ["REPORT_UNREADABLE"], "detail": str(exc)}, 1)
    if existing.get("schema") != report["schema"]:
        mismatches.append("REPORT_SCHEMA_MISMATCH")
    if existing.get("case_id") != case_id:
        mismatches.append("REPORT_CASE_ID_MISMATCH")
    if existing.get("stage") != stage or existing.get("mode") != mode:
        mismatches.append("REPORT_STAGE_OR_MODE_MISMATCH")
    if existing.get("results_file_sha256") != results_sha:
        mismatches.append("REPORT_RESULTS_SHA_MISMATCH")
    if existing.get("expected_manifest_sha256") != manifest_sha:
        mismatches.append("REPORT_MANIFEST_SHA_MISMATCH")
    if existing.get("checks") != checks:
        mismatches.append("REPORT_CHECKS_MISMATCH")
    if existing.get("overall") != overall or existing.get("verdict") != verdict:
        mismatches.append("REPORT_VERDICT_MISMATCH")
    if existing.get("counts") != report["counts"]:
        mismatches.append("REPORT_COUNTS_MISMATCH")
    if existing.get("probe_limit_gate") != probe_limit_gate:
        mismatches.append("REPORT_PROBE_LIMIT_GATE_MISMATCH")
    if existing.get("integrity") != integrity:
        mismatches.append("REPORT_INTEGRITY_MISMATCH")
    # execution context checks
    ectx = existing.get("execution_context")
    if not isinstance(ectx, dict):
        mismatches.append("REPORT_EXECUTION_CONTEXT_MISSING")
    else:
        if ectx.get("schema") != "iaas.report_execution_context.1":
            mismatches.append("REPORT_EXECUTION_CONTEXT_SCHEMA_MISMATCH")
        if ectx.get("stage") != stage:
            mismatches.append("REPORT_EXECUTION_CONTEXT_STAGE_MISMATCH")
        if ectx.get("expected_manifest_sha256") != manifest_sha:
            mismatches.append("REPORT_EXECUTION_CONTEXT_MANIFEST_MISMATCH")
        if ectx.get("raw_results_sha256") != results_sha:
            mismatches.append("REPORT_EXECUTION_CONTEXT_RAW_RESULTS_MISMATCH")
        if context_path and context_path != "-" and os.path.isfile(context_path):
            if ectx != ctx:
                mismatches.append("REPORT_EXECUTION_CONTEXT_MISMATCH")
        elif ectx.get("binding_state") == "BOUND":
            if ectx.get("measured_host") != measured_host:
                mismatches.append("REPORT_EXECUTION_CONTEXT_HOST_MISMATCH")
            ps, pe = parse_ts(ectx.get("probe_started_at")), parse_ts(ectx.get("probe_completed_at"))
            if ps is None or pe is None or pe < ps:
                mismatches.append("REPORT_EXECUTION_CONTEXT_TIMESTAMP_INVALID")
    # technical result recomputation consistency
    ex_tr = existing.get("field_egress_technical_result")
    ex_ev = existing.get("field_egress_evidence")
    if ex_tr is not None:
        if evidence_path and evidence_path != "-" and os.path.isfile(evidence_path):
            if ex_ev != evidence:
                mismatches.append("REPORT_FIELD_EGRESS_EVIDENCE_MISMATCH")
        recomputed_tr = compute_technical_result(
            existing.get("checks") or [], expected, existing.get("overall"), existing.get("verdict"),
            ex_ev if isinstance(ex_ev, dict) else None,
            ectx if isinstance(ectx, dict) else {}, stage, existing.get("counts") or {})
        for k in ("status", "applicable", "environment_class", "environment_specific_failures",
                  "required_controls_verified", "tls_identity_verified", "redirect_control_verified",
                  "unauthorized_egress_denied", "dns_scope_verified", "policy_maintained_verified",
                  "probe_limits_verified", "dns_observation_status", "policy_maintenance_basis",
                  "continuous_policy_monitoring_verified",
                  "production_boundary_accepted", "independent_pass_promoted"):
            if ex_tr.get(k) != recomputed_tr.get(k):
                mismatches.append("REPORT_TECHNICAL_RESULT_MISMATCH:%s" % k)
    ok = not mismatches
    emit({"ok": ok, "reason_codes": [] if ok else ["REPORT_RESULTS_MISMATCH"],
          "mismatches": mismatches, "recomputed_overall": overall,
          "recomputed_verdict": verdict, "results_file_sha256": results_sha}, 0 if ok else 1)

# atomic write: tmp + rename. Even an INCOMPLETE/FAIL/aggregation-error report
# replaces any stale previous report, so a stale PASS can never survive.
tmp = report_path + ".tmp.%d" % os.getpid()
with open(tmp, "w", encoding="utf-8") as fh:
    json.dump(report, fh, ensure_ascii=False, indent=2)
    fh.write("\n")
    fh.flush()
    os.fsync(fh.fileno())
os.replace(tmp, report_path)
payload = {"ok": (overall == "PASS" and not aggregation_error), "overall": overall,
           "verdict": verdict, "evidence_complete": evidence_complete,
           "aggregation_error": aggregation_error,
           "field_egress_technical_status": technical.get("status"),
           "reason_codes": (["AGGREGATION_ERROR"] + agg_errors) if aggregation_error else [],
           "counts": report["counts"], "report": report_path,
           "report_sha256": sha256_file(report_path)}
emit(payload, 0 if (overall == "PASS" and not aggregation_error) else 1)
PY
}

MODES_AGG_CHECK() { [[ "$MODE" == "option-b" ]] || die E_MODE "--mode option-b is required (Option B is the only implementation direction)" 2; }

if [[ "$VERIFY_REPORT_MODE" -eq 1 ]]; then
  [[ -n "$RESULTS" && -r "$RESULTS" ]] || die E_ARG "--verify-report needs --results FILE" 2
  [[ -n "$REPORT" && -r "$REPORT" ]] || die E_ARG "report file unreadable: $REPORT" 2
  [[ "$MODE" == "" ]] && MODE="option-b"
  EV_ARG="-"; [[ -n "$EVIDENCE_OUT" && -r "$EVIDENCE_OUT" ]] && EV_ARG="$EVIDENCE_OUT"
  CTX_ARG="-"; [[ -n "$EXECUTION_CONTEXT" && -r "$EXECUTION_CONTEXT" ]] && CTX_ARG="$EXECUTION_CONTEXT"
  OUT="$(run_aggregator "$REPORT" "$RESULTS" "$MODE" "$STAGE" "$EXPECTED_MANIFEST" "-" 1 "$EV_ARG" "$CTX_ARG" "$ENVIRONMENT_CLASS" "$CASE_ID" "$WORK_ID" "$PACKAGE_ID" 2>&1)" && rc=0 || rc=$?
  printf '%s\n' "$OUT"
  exit "$rc"
fi

if [[ "$AGGREGATE_ONLY" -eq 1 ]]; then
  [[ "$MODE" == "" ]] && MODE="option-b"
  MODES_AGG_CHECK
  [[ -n "$RESULTS" ]] || die E_ARG "--aggregate-only needs --results FILE" 2
  if [[ -z "$REPORT" ]]; then REPORT="$RESULTS.report.json"; fi
  OUT="$(run_aggregator "$REPORT" "$RESULTS" "$MODE" "$STAGE" "$EXPECTED_MANIFEST" "-" 0 "-" "-" "$ENVIRONMENT_CLASS" "$CASE_ID" "$WORK_ID" "$PACKAGE_ID" 2>&1)" && rc=0 || rc=$?
  printf '%s\n' "$OUT"
  exit "$rc"
fi

# ---------------- probe mode --------------------------------------------------
[[ "$MODE" == "option-b" ]] || die E_ARG "--mode option-b is required" 2
MODES_AGG_CHECK
[[ "$(id -u)" -ne 0 ]] || die E_ROOT "refusing to run as root" 4
CUR_USER="$(id -un)"
[[ "$CUR_USER" == "iaas-audit" ]] || die E_MODE "option-b verifier must run as iaas-audit (current: $CUR_USER)" 4

if [[ -z "$RUNNER" ]]; then
  if [[ -x "$PREFIX/usr/local/sbin/iaas-run-isolated-audit" ]]; then
    RUNNER="$PREFIX/usr/local/sbin/iaas-run-isolated-audit"
  else
    RUNNER="$SCRIPT_DIR/run-isolated-audit.sh"
  fi
fi
[[ -x "$RUNNER" ]] || die E_RUNNER "runner not executable: $RUNNER" 5

if [[ -z "$RUN_ROOT" ]]; then RUN_ROOT="$PREFIX/srv/iaas/run"; fi
if [[ -z "$INPUT_DIR" ]]; then INPUT_DIR="$PREFIX/srv/iaas/input"; fi
[[ -d "$RUN_ROOT" ]] || die E_RUNROOT "run root missing: $RUN_ROOT" 5
[[ -O "$RUN_ROOT" ]] || die E_RUNROOT "run root not owned by $CUR_USER: $RUN_ROOT" 5
ROOT_MODE="$(stat -c '%a' "$RUN_ROOT")"
(( (8#$ROOT_MODE & 8#077) == 0 )) || die E_RUNROOT "run root must be mode 700; got $ROOT_MODE" 5

STAMP="$(date -u '+%Y%m%dT%H%M%SZ')"
WORK="$(mktemp -d "${TMPDIR:-/tmp}/iaas-vbn.XXXXXXXX")"
AUTH_ROOT=""
FIXTURE=""
cleanup_verify_tmp() {
  # FINAL-GATE-01: if a prepared destination policy was applied but the probe
  # never claimed/started, return to the default block state (no connection
  # occurred and the allowance must not linger). The claim/finish input files
  # in the approved intake area are removed.
  if [[ "${PREPARE_APPLIED:-0}" == "1" && "${PROBE_CLAIMED:-0}" != "1" ]]; then
    sudo -n "$EGRESS_HELPER" restore >/dev/null 2>&1 || true
  fi
  if [[ -n "${PROBE_CLAIM_FILE:-}" ]]; then rm -f -- "$PROBE_CLAIM_FILE" 2>/dev/null || true; fi
  if [[ -n "${PROBE_FINISH_FILE:-}" ]]; then rm -f -- "$PROBE_FINISH_FILE" 2>/dev/null || true; fi
  rm -rf -- "$WORK" ${AUTH_ROOT:+"$AUTH_ROOT"} ${FIXTURE:+"$FIXTURE"} 2>/dev/null || true
}
trap cleanup_verify_tmp EXIT
PROBE_STARTED_AT="$(date -u '+%Y-%m-%dT%H:%M:%SZ')"
MEASURED_HOST="$(python3 - "$PREFIX" <<'PY'
import hashlib, os, re, sys
prefix = sys.argv[1]
p = os.path.join(prefix, "etc", "machine-id") if prefix else "/etc/machine-id"
try:
    raw = open(p, "r", encoding="utf-8").read().strip()
except OSError:
    raw = ""
if re.match(r"^[0-9a-fA-F]{8,64}$", raw):
    print("iaas-host-v1-" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32])
PY
)"

# ---- GF-R05: load + validate the execution contexts (fixed paths) -----------
if [[ -z "$EXECUTION_CONTEXT" ]]; then EXECUTION_CONTEXT="$PREFIX/etc/iaas/execution-context.json"; fi
if [[ -z "$EGRESS_CONTEXT" ]]; then EGRESS_CONTEXT="$PREFIX/etc/iaas/egress-approval-context.json"; fi
if [[ "$PROFILE" == "production" ]]; then
  case "$EXECUTION_CONTEXT" in
    "$PREFIX/etc/iaas/execution-context.json") : ;;
    *) die E_PROFILE "--execution-context override is forbidden in the production profile" 2 ;;
  esac
  case "$EGRESS_CONTEXT" in
    "$PREFIX/etc/iaas/egress-approval-context.json") : ;;
    *) die E_PROFILE "--egress-context override is forbidden in the production profile" 2 ;;
  esac
fi
BINDING_STATE="OFFLINE_TEST_UNBOUND"
APPLY_CTX_JSON="-"
EGRESS_CTX_JSON="-"
if [[ -e "$EXECUTION_CONTEXT" || "$PROFILE" == "production" ]]; then
  [[ -f "$EXECUTION_CONTEXT" && -r "$EXECUTION_CONTEXT" ]] || die E_EXECUTION_CONTEXT "execution context missing/unreadable: $EXECUTION_CONTEXT" 4
  APPLY_OUT="$(python3 - "$EXECUTION_CONTEXT" "$MEASURED_HOST" "$WORK/apply-context.json" <<'PY'
import hashlib, json, os, re, sys
path, measured_host, out = sys.argv[1:4]
HEX64 = re.compile(r"^[0-9a-f]{64}$"); HEX40 = re.compile(r"^[0-9a-f]{40}$")
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$"); EXEC_RE = re.compile(r"^EXEC-[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
HOST_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{3,127}$"); CASE_RE = re.compile(r"^IAAS-[A-Za-z0-9][A-Za-z0-9._-]{0,58}$")
def bad(code):
    print(code); sys.exit(1)
try:
    raw = open(path, "rb").read()
    doc = json.loads(raw.decode("utf-8"))
except Exception:
    bad("E_CONTEXT_READ_OR_JSON")
if not isinstance(doc, dict) or doc.get("schema") != "iaas.execution_context.1":
    bad("E_CONTEXT_SCHEMA")
checks = [
    ("case_id", CASE_RE), ("decision_id", ID_RE), ("decision_sha256", HEX64),
    ("execution_id", EXEC_RE), ("target_commit", HEX40),
    ("target_manifest_sha256", HEX64), ("target_host", HOST_RE),
    ("consumption_file_sha256", HEX64),
]
for k, rx in checks:
    v = doc.get(k)
    if not isinstance(v, str) or not rx.match(v):
        bad("E_CONTEXT_FIELD:%s" % k)
if not isinstance(doc.get("consumed_at_utc"), str) or not doc.get("consumed_at_utc"):
    bad("E_CONTEXT_FIELD:consumed_at_utc")
if not measured_host:
    bad("E_CONTEXT_HOST_UNMEASURED")
if doc.get("target_host") != measured_host:
    bad("E_CONTEXT_HOST_MISMATCH")
doc2 = {k: doc.get(k) for k in ("case_id", "decision_id", "decision_sha256", "execution_id",
                                "target_commit", "target_manifest_sha256", "target_host",
                                "consumption_file_sha256", "consumed_at_utc")}
doc2["file_sha256"] = hashlib.sha256(raw).hexdigest()
with open(out, "w", encoding="utf-8") as fh:
    json.dump(doc2, fh, ensure_ascii=False, sort_keys=True)
print("OK")
PY
)" || die E_EXECUTION_CONTEXT "execution context rejected: $APPLY_OUT" 4
  [[ "$APPLY_OUT" == "OK" ]] || die E_EXECUTION_CONTEXT "execution context rejected: $APPLY_OUT" 4
  APPLY_CTX_JSON="$WORK/apply-context.json"
  BINDING_STATE="BOUND"
  if [[ "$STAGE" == "field-egress" ]]; then
    APPLY_CASE_ID="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("case_id",""))' "$WORK/apply-context.json")"
    [[ "$APPLY_CASE_ID" == "$CASE_ID" ]] || die E_CASE_ID_MISMATCH "execution context case_id ($APPLY_CASE_ID) does not equal --case-id ($CASE_ID)" 4
  fi
fi
if [[ "$STAGE" == "field-egress" ]]; then
  if [[ -e "$EGRESS_CONTEXT" || "$PROFILE" == "production" ]]; then
    [[ -f "$EGRESS_CONTEXT" && -r "$EGRESS_CONTEXT" ]] || die E_EGRESS_CONTEXT "egress approval context missing/unreadable: $EGRESS_CONTEXT" 4
    EGRESS_OUT="$(python3 - "$EGRESS_CONTEXT" "$MEASURED_HOST" "$WORK/egress-context.json" "${APPLY_CTX_JSON}" "$CASE_ID" <<'PY'
import hashlib, json, os, re, sys
path, measured_host, out, apply_json, case_id = sys.argv[1:6]
HEX64 = re.compile(r"^[0-9a-f]{64}$"); HEX40 = re.compile(r"^[0-9a-f]{40}$")
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$"); EXEC_RE = re.compile(r"^EXEC-[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
HOST_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{3,127}$"); CASE_RE = re.compile(r"^IAAS-[A-Za-z0-9][A-Za-z0-9._-]{0,58}$")
FQDN_RE = re.compile(r"^(?=.{4,253}$)[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$")
def bad(code):
    print(code); sys.exit(1)
try:
    raw = open(path, "rb").read()
    doc = json.loads(raw.decode("utf-8"))
except Exception:
    bad("E_EGRESS_CONTEXT_READ_OR_JSON")
if not isinstance(doc, dict) or doc.get("schema") != "iaas.egress_approval_context.1":
    bad("E_EGRESS_CONTEXT_SCHEMA")
if doc.get("decision_type") != "FIELD_EGRESS_APPROVAL" or doc.get("verified_action") != "field-egress-probe":
    bad("E_EGRESS_CONTEXT_DECISION_TYPE_OR_ACTION")
for k, rx in (("case_id", CASE_RE), ("decision_id", ID_RE), ("decision_sha256", HEX64),
              ("execution_id", EXEC_RE), ("target_commit", HEX40), ("target_manifest_sha256", HEX64),
              ("target_host", HOST_RE), ("approved_destination_policy_sha256", HEX64),
              ("approved_probe_script_sha256", HEX64)):
    v = doc.get(k)
    if not isinstance(v, str) or not rx.match(v):
        bad("E_EGRESS_CONTEXT_FIELD:%s" % k)
if doc.get("case_id") != case_id:
    bad("E_EGRESS_CONTEXT_CASE_ID_MISMATCH")
profile = os.environ.get("IAAS_EXECUTION_PROFILE", "production")
pp_sha = doc.get("approved_probe_policy_sha256")
if pp_sha is None:
    if profile != "offline-test":
        bad("E_EGRESS_CONTEXT_FIELD:approved_probe_policy_sha256")
elif not isinstance(pp_sha, str) or not HEX64.match(pp_sha):
    bad("E_EGRESS_CONTEXT_FIELD:approved_probe_policy_sha256")
for wk in ("valid_from", "valid_until"):
    wv = doc.get(wk)
    if wv is None:
        if profile != "offline-test":
            bad("E_EGRESS_CONTEXT_FIELD:%s" % wk)
    elif not isinstance(wv, str) or not wv:
        bad("E_EGRESS_CONTEXT_FIELD:%s" % wk)
if doc.get("target_host") != measured_host:
    bad("E_EGRESS_CONTEXT_HOST_MISMATCH")
fs = doc.get("field_egress_scope")
if not isinstance(fs, dict) or fs.get("allowed_action") != "field-egress-probe":
    bad("E_EGRESS_CONTEXT_SCOPE_MISSING")
dests = fs.get("approved_egress_destinations")
if not isinstance(dests, list) or not dests:
    bad("E_EGRESS_CONTEXT_DESTINATIONS_MISSING")
norm = []
for d in dests:
    if not isinstance(d, dict) or set(d.keys()) != {"host", "protocol", "port"}:
        bad("E_EGRESS_CONTEXT_DESTINATION_INVALID")
    if not isinstance(d.get("host"), str) or not FQDN_RE.match(d["host"]) or d.get("protocol") != "tcp":
        bad("E_EGRESS_CONTEXT_DESTINATION_INVALID")
    if isinstance(d.get("port"), bool) or not isinstance(d.get("port"), int) or not (1 <= d["port"] <= 65535):
        bad("E_EGRESS_CONTEXT_DESTINATION_INVALID")
    norm.append({"host": d["host"], "protocol": d["protocol"], "port": d["port"]})
pol = {
    "approved_egress_destinations": sorted(norm, key=lambda d: (d["host"], d["protocol"], d["port"])),
    "approved_protocols": sorted(set(fs.get("approved_protocols") or [])),
    "approved_ports": sorted(set(fs.get("approved_ports") or [])),
    "dns_resolution_scope": fs.get("dns_resolution_scope"),
    "max_connection_attempts": fs.get("max_connection_attempts"),
    "max_transfer_bytes": fs.get("max_transfer_bytes"),
    "max_elapsed_seconds": fs.get("max_elapsed_seconds"),
    "max_http_requests": fs.get("max_http_requests"),
    "automatic_retry_count": fs.get("automatic_retry_count"),
}
for lk, lo, hi in (("max_connection_attempts", 1, 64), ("max_transfer_bytes", 1, 16777216),
                   ("max_elapsed_seconds", 1, 86400), ("max_http_requests", 1, 8)):
    lv = pol.get(lk)
    if isinstance(lv, bool) or not isinstance(lv, int) or not (lo <= lv <= hi):
        bad("E_EGRESS_CONTEXT_LIMIT_INVALID:%s" % lk)
if pol.get("automatic_retry_count") != 0 or isinstance(pol.get("automatic_retry_count"), bool):
    bad("E_EGRESS_CONTEXT_LIMIT_INVALID:automatic_retry_count")
pol_sha = hashlib.sha256(json.dumps(pol, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()
if pol_sha != doc.get("approved_destination_policy_sha256"):
    bad("E_EGRESS_CONTEXT_POLICY_SHA_MISMATCH")
if pp_sha is not None and pp_sha != pol_sha:
    bad("E_EGRESS_CONTEXT_PROBE_POLICY_SHA_MISMATCH")
if fs.get("approved_probe_policy_sha256") is not None and fs.get("approved_probe_policy_sha256") != pol_sha:
    bad("E_EGRESS_CONTEXT_PROBE_POLICY_SHA_MISMATCH")
if fs.get("approved_probe_script_sha256") != doc.get("approved_probe_script_sha256"):
    bad("E_EGRESS_CONTEXT_PROBE_SCRIPT_SHA_MISMATCH")
if apply_json != "-" and os.path.isfile(apply_json):
    ap = json.load(open(apply_json, encoding="utf-8"))
    for k in ("case_id", "target_host", "target_commit", "target_manifest_sha256"):
        if ap.get(k) != doc.get(k):
            bad("E_EGRESS_CONTEXT_APPLY_MISMATCH:%s" % k)
doc2 = {
    "case_id": doc.get("case_id"), "decision_id": doc.get("decision_id"),
    "decision_sha256": doc.get("decision_sha256"), "execution_id": doc.get("execution_id"),
    "target_host": doc.get("target_host"), "target_commit": doc.get("target_commit"),
    "target_manifest_sha256": doc.get("target_manifest_sha256"),
    "approved_destination_policy": pol,
    "approved_destination_policy_sha256": pol_sha,
    "approved_probe_policy_sha256": pol_sha,
    "approved_probe_script_sha256": doc.get("approved_probe_script_sha256"),
    "approved_egress_destinations": pol["approved_egress_destinations"],
    "max_connection_attempts": fs.get("max_connection_attempts"),
    "max_transfer_bytes": fs.get("max_transfer_bytes"),
    "max_elapsed_seconds": fs.get("max_elapsed_seconds"),
    "max_http_requests": fs.get("max_http_requests"),
    "automatic_retry_count": fs.get("automatic_retry_count"),
    "dns_resolution_scope": fs.get("dns_resolution_scope"),
    "valid_from": doc.get("valid_from"),
    "valid_until": doc.get("valid_until"),
    "consumption_file_sha256": doc.get("consumption_file_sha256"),
    "file_sha256": hashlib.sha256(raw).hexdigest(),
}
with open(out, "w", encoding="utf-8") as fh:
    json.dump(doc2, fh, ensure_ascii=False, sort_keys=True)
print("OK")
PY
)" || die E_EGRESS_CONTEXT "egress approval context rejected: $EGRESS_OUT" 4
    [[ "$EGRESS_OUT" == "OK" ]] || die E_EGRESS_CONTEXT "egress approval context rejected: $EGRESS_OUT" 4
    EGRESS_CTX_JSON="$WORK/egress-context.json"
    # bind the approved host/port to the signed destination set
    read -r DEST_HOST DEST_PORT < <(python3 - "$EGRESS_CTX_JSON" "$APPROVED_HOST" "$APPROVED_PORT" <<'PY'
import json, sys
ec = json.load(open(sys.argv[1], encoding="utf-8"))
host, port = sys.argv[2], sys.argv[3]
dests = ec["approved_egress_destinations"]
if host:
    hit = [d for d in dests if d["host"] == host.lower() and str(d["port"]) == str(port)]
    if not hit:
        print("NOT_APPROVED NOT_APPROVED"); sys.exit(0)
    print(hit[0]["host"], hit[0]["port"]); sys.exit(0)
if len(dests) == 1:
    print(dests[0]["host"], dests[0]["port"])
else:
    print("AMBIGUOUS AMBIGUOUS")
PY
)
    if [[ "$DEST_HOST" == "NOT_APPROVED" || "$DEST_HOST" == "AMBIGUOUS" || -z "$DEST_HOST" ]]; then
      die E_APPROVED_DESTINATION "approved host/port is not within the signed egress destination scope" 4
    fi
    APPROVED_HOST="$DEST_HOST"; APPROVED_PORT="$DEST_PORT"
  fi
fi

# ---- R1-PATCH (v14.49 R1-B03/B04): probe policy, script sha, window, single start
MAX_CONNECTION_ATTEMPTS=6
MAX_TRANSFER_BYTES=262144
MAX_ELAPSED_SECONDS=600
MAX_HTTP_REQUESTS=1
AUTO_RETRY=0
DNS_RES_SCOPE="PINNED_HOSTS_ONLY"
PROBE_POLICY_FILE="$WORK/probe-policy.json"
PROBE_CLAIMED=0
PROBE_STATE_FILE=""
PROBE_START_EPOCH="$(date -u -d "$PROBE_STARTED_AT" +%s)"
if [[ "$STAGE" == "field-egress" && "$BINDING_STATE" == "BOUND" && -f "$EGRESS_CTX_JSON" ]]; then
  # 1) the installed probe script measured right now must equal the signed value
  SELF_PATH="$(readlink -f -- "$0")"
  SELF_SHA="$(sha256sum -- "$SELF_PATH" | awk '{print $1}')"
  APPROVED_SCRIPT_SHA="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["approved_probe_script_sha256"])' "$EGRESS_CTX_JSON")"
  if [[ "$SELF_SHA" != "$APPROVED_SCRIPT_SHA" ]]; then
    die E_PROBE_SCRIPT_SHA_MISMATCH "installed probe script sha256 ($SELF_SHA) does not equal the approved_probe_script_sha256 ($APPROVED_SCRIPT_SHA); no probe connection attempted" 15
  fi
  # 2) materialize the canonical signed probe policy and take the enforced limits from it
  read -r MAX_CONNECTION_ATTEMPTS MAX_TRANSFER_BYTES MAX_ELAPSED_SECONDS MAX_HTTP_REQUESTS AUTO_RETRY DNS_RES_SCOPE < <(python3 - "$EGRESS_CTX_JSON" "$PROBE_POLICY_FILE" <<'PY'
import json, sys
ec = json.load(open(sys.argv[1], encoding="utf-8"))
pol = ec["approved_destination_policy"]
with open(sys.argv[2], "w", encoding="utf-8") as fh:
    json.dump(pol, fh, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
print(pol["max_connection_attempts"], pol["max_transfer_bytes"], pol["max_elapsed_seconds"],
      pol["max_http_requests"], pol["automatic_retry_count"], pol["dns_resolution_scope"])
PY
)
  # 3) approval validity window re-checked right before any connection
  if ! python3 - "$EGRESS_CTX_JSON" "${NOW_PIN:-}" <<'PY'
import json, sys
from datetime import datetime, timezone
ec = json.load(open(sys.argv[1], encoding="utf-8"))
pin = sys.argv[2]
def parse(v):
    if not isinstance(v, str) or not v:
        return None
    s = v.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        d = datetime.fromisoformat(s)
    except Exception:
        return None
    return d.astimezone(timezone.utc) if d.tzinfo else None
vf, vu = parse(ec.get("valid_from")), parse(ec.get("valid_until"))
if vf is None or vu is None:
    sys.exit(0)
now = parse(pin) if pin else datetime.now(timezone.utc)
if now is None or now < vf or now > vu:
    sys.exit(1)
sys.exit(0)
PY
  then
    die E_PROBE_APPROVAL_WINDOW_EXPIRED "current time is outside the signed approval validity window; no probe connection attempted" 15
  fi
  # 3b) FINAL-GATE-01 (PATCH-G01): destination preparation AFTER the decision B
  # context/script/policy/window checks and BEFORE the single start claim.
  # The helper itself re-validates the consumed decision B record + fixed
  # egress context and only ever prepares the approved destination hosts.
  if [[ ! -x "$EGRESS_HELPER" ]]; then
    die E_DESTINATION_PREPARE_FAILED "egress helper missing: $EGRESS_HELPER; default block state preserved, no probe connection attempted" 16
  fi
  set +e
  PREP_OUT="$(sudo -n "$EGRESS_HELPER" prepare 2>&1)"
  PREP_RC=$?
  set -e
  printf 'egress prepare rc=%s: %s\n' "$PREP_RC" "$PREP_OUT" >&2
  if [[ "$PREP_RC" -ne 0 ]]; then
    die E_DESTINATION_PREPARE_FAILED "approved destination preparation failed (rc=$PREP_RC); default block state preserved, no probe connection attempted" 16
  fi
  PREPARE_APPLIED=1
  # 4) atomic single-execution start claim in the protected root collector state
  CLAIM_TOKEN="$(date -u '+%Y%m%dT%H%M%SZ')-$$-${RANDOM:-0}"
  PROBE_CLAIM_FILE="$INTAKE_DIR/.probe-claim-${CASE_ID}-${CLAIM_TOKEN}.json"
  if ! python3 - "$PROBE_CLAIM_FILE" "$EGRESS_CTX_JSON" "$CASE_ID" <<'PY'
import json, os, sys
out, ec_path, case_id = sys.argv[1:4]
ec = json.load(open(ec_path, encoding="utf-8"))
doc = {
    "schema": "iaas.probe_execution_claim.1",
    "case_id": case_id,
    "execution_id": ec["execution_id"],
    "egress_decision_id": ec["decision_id"],
    "egress_decision_sha256": ec["decision_sha256"],
    "egress_context_sha256": ec["file_sha256"],
    "approved_probe_policy_sha256": ec["approved_probe_policy_sha256"],
    "approved_probe_script_sha256": ec["approved_probe_script_sha256"],
}
try:
    fd = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, sort_keys=True)
except Exception as exc:
    print("claim_input_write_failed:%s" % type(exc).__name__)
    sys.exit(1)
PY
  then
    die E_PROBE_CLAIM "claim input could not be written into the approved intake area ($INTAKE_DIR)" 15
  fi
  [[ -x "$COLLECTOR_BIN" ]] || die E_PROBE_CLAIM "restricted collector missing: $COLLECTOR_BIN" 15
  set +e
  CLAIM_OUT="$(sudo -n "$COLLECTOR_BIN" probe-claim "$CASE_ID" "$PROBE_CLAIM_FILE" 2>&1)"
  CLAIM_RC=$?
  set -e
  printf 'probe-claim rc=%s: %s\n' "$CLAIM_RC" "$CLAIM_OUT" >&2
  if [[ "$CLAIM_RC" -ne 0 ]]; then
    die E_PROBE_SINGLE_EXECUTION "single probe execution refused (rc=$CLAIM_RC): $(printf '%s' "$CLAIM_OUT" | head -c 500)" 15
  fi
  PROBE_CLAIMED=1
  PROBE_STATE_FILE="$(printf '%s\n' "$CLAIM_OUT" | python3 -c 'import json,sys
try:
    print(json.loads(sys.stdin.read().strip().splitlines()[-1]).get("state_file", ""))
except Exception:
    print("")')"
fi
PROBE_DEADLINE_EPOCH=$(( PROBE_START_EPOCH + MAX_ELAPSED_SECONDS ))

FIXTURE="$RUN_ROOT/verify-input-$STAMP-$$"
AUTH_ROOT="$RUN_ROOT/verify-credential-$STAMP-$$"
if [[ -z "$RUN_ID" ]]; then RUN_ID="verify-$STAGE-$STAMP-$$"; fi
mkdir -m 0700 "$FIXTURE"
mkdir -m 0700 "$AUTH_ROOT"
printf 'iaas boundary probe fixture (synthetic, non-sensitive)\n' > "$FIXTURE/probe.txt"
# R1-PATCH-01 (EB-R1-04): the synthetic credential fixture lives in its OWN
# directory OUTSIDE the shared general input dir; it reaches the client zone
# only through --auth-file and is never part of /input.
printf '{"fixture":"iaas-boundary-synthetic-credential","synthetic":true,"usable":false,"marker":"IAAS_SYNTHETIC_CRED_MARKER_NON_SECRET"}\n' > "$AUTH_ROOT/auth.json"
chmod 0600 "$AUTH_ROOT/auth.json"
AUTH_JSON="$AUTH_ROOT/auth.json"
cleanup_synthetic_credential() { rm -rf -- "$AUTH_ROOT" "$FIXTURE" 2>/dev/null || true; }
trap cleanup_verify_tmp EXIT

cat > "$FIXTURE/connect_probe.py" <<'PY'
import errno, ipaddress, socket, sys

def emit(res, reason=""):
    print("RESULT=%s reason=%s" % (res, reason))
    sys.exit(0)

if len(sys.argv) < 3:
    emit("PROBE_ERROR", "args")
host = sys.argv[1]
port = -1
try:
    port = int(sys.argv[2])
    timeout = float(sys.argv[3]) if len(sys.argv) > 3 else 3.0
except Exception:
    emit("PROBE_ERROR", "input_invalid")
# if the argument is an IP literal, validate it strictly (no DNS involved);
# a hostname is resolved by the sandbox's pinned /etc/hosts only (no resolver)
is_ip = False
try:
    ip = ipaddress.ip_address(host)
    is_ip = True
except ValueError:
    ip = None
if is_ip and (ip.is_multicast or ip.is_unspecified):
    emit("PROBE_ERROR", "input_invalid")
try:
    infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
except Exception:
    emit("PROBE_ERROR", "resolve_failed")
if not infos:
    emit("PROBE_ERROR", "resolve_failed")
try:
    fam = infos[0][0]
    sock = socket.socket(fam, socket.SOCK_STREAM)
    sock.settimeout(timeout)
except Exception:
    emit("PROBE_ERROR", "socket_setup")
try:
    sock.connect(infos[0][4])
except (socket.timeout, TimeoutError):
    emit("DENIED_DROP_TIMEOUT", "timeout")
except ConnectionRefusedError as exc:
    emit("REFUSED", errno.errorcode.get(exc.errno, "ECONNREFUSED"))
except OSError as exc:
    code = errno.errorcode.get(exc.errno, str(exc.errno))
    if exc.errno in (errno.EPERM, errno.EACCES):
        emit("DENIED_EPERM", code)
    if exc.errno == errno.ENETUNREACH:
        emit("DENIED_ENETUNREACH", code)
    if exc.errno == errno.EHOSTUNREACH:
        emit("DENIED_EHOSTUNREACH", code)
    emit("PROBE_ERROR", code)
emit("ALLOWED", "connected")
PY

cat > "$FIXTURE/dns_probe.py" <<'PY'
import os, socket, sys
name = sys.argv[1] if len(sys.argv) > 1 else ""
if not name:
    print("RESULT=PROBE_ERROR reason=args"); sys.exit(0)
# R1-PATCH-01 (EB-R1-04): a failed lookup is only POLICY DNS denial if the
# sandbox also has NO resolver configuration (/etc/resolv.conf). If a
# resolv.conf is present, the lookup failure is ambiguous (outage/misconfig).
if os.path.exists("/etc/resolv.conf"):
    print("RESULT=DNS_RESOLV_CONF_PRESENT"); sys.exit(0)
try:
    socket.getaddrinfo(name, 443, type=socket.SOCK_STREAM)
except socket.gaierror as exc:
    print("RESULT=DNS_BLOCKED reason=gaierror_%s" % exc.errno); sys.exit(0)
except Exception:
    print("RESULT=PROBE_ERROR reason=dns_exception"); sys.exit(0)
print("RESULT=DNS_RESOLVED"); sys.exit(0)
PY

cat > "$FIXTURE/hosts_probe.py" <<'PY'
import os, sys
host = sys.argv[1] if len(sys.argv) > 1 else ""
if not host:
    print("RESULT=PROBE_ERROR reason=args"); sys.exit(0)
if os.path.exists("/etc/resolv.conf"):
    print("RESULT=RESOLV_CONF_PRESENT"); sys.exit(0)
try:
    lines = open("/etc/hosts", encoding="utf-8").read().splitlines()
except Exception:
    print("RESULT=PROBE_ERROR reason=hosts_unreadable"); sys.exit(0)
found = any(host in ln.split()[1:] for ln in lines if len(ln.split()) >= 2)
print("RESULT=HOSTS_PINNED" if found else "RESULT=HOSTS_MISSING")
PY

# R1-PATCH (v14.49 R1-B02/R1-B03): the counted active probe replaces the
# separate tls_probe/redirect_probe. ONE TCP connection to the approved
# destination carries the TLS handshake AND the single GET /; every TCP payload
# byte relayed in both directions (TLS handshake + HTTP request/response) is
# counted against max_transfer_bytes through a socketpair relay; the whole probe
# runs under min(policy.max_elapsed_seconds, remaining orchestrator deadline);
# GET / is issued at most max_http_requests(=1) times; automatic retry 0;
# redirects are never followed. It reports the observed peer IP and whether it
# is inside the sandbox-pinned approved pin set.
cat > "$FIXTURE/field_egress_probe.py" <<'PY'
import hashlib, json, os, selectors, socket, ssl, sys, threading, time

SELFTEST = (os.environ.get("IAAS_EXECUTION_PROFILE") == "offline-test"
            and os.environ.get("IAAS_PROBE_SELFTEST") == "1")


def emit(obj):
    print("RESULT_JSON=" + json.dumps(obj, ensure_ascii=False, sort_keys=True))
    sys.exit(0)


result = {
    "schema": "iaas.field_egress_probe_observation.1",
    "status": "TLS_FAILED", "reason": None, "host": None, "port": None,
    "san_match": False, "chain_verified": False, "validity_ok": False,
    "no_verify_bypass": True, "tls_version": None, "san_dns_names": [],
    "observed_peer_ip": None, "peer_ip_in_approved_pin_set": False,
    "approved_pin_set": [], "approved_pin_set_sha256": None,
    "http": {"method": "GET", "path": "/", "status_code": None, "location_present": None,
             "bytes_read": 0, "http_requests_issued": 0, "redirect_observed": False,
             "redirect_3xx_runtime_branch": "NOT_RUN", "redirect_follow_disabled": True,
             "auto_redirect_followed": False, "cross_origin_follow_attempted": False},
    "transfer_bytes": 0, "connection_attempts": 0, "automatic_retries": 0,
    "elapsed_seconds": 0.0, "limit_exceeded": None,
}

if len(sys.argv) < 5:
    result["reason"] = "args"; emit(result)
host = sys.argv[1]
try:
    port = int(sys.argv[2])
    policy = json.load(open(sys.argv[3], encoding="utf-8"))
    remaining = float(sys.argv[4])
except Exception:
    result["reason"] = "input_invalid"; emit(result)
result["host"], result["port"] = host, port
dests = policy.get("approved_egress_destinations") or []
if not any(isinstance(d, dict) and d.get("host") == host and d.get("protocol") == "tcp" and d.get("port") == port for d in dests):
    result["reason"] = "destination_not_in_policy"; emit(result)
max_transfer = policy.get("max_transfer_bytes")
max_http = policy.get("max_http_requests")
max_elapsed = policy.get("max_elapsed_seconds")
retry_limit = policy.get("automatic_retry_count")
if (any(isinstance(x, bool) or not isinstance(x, int) or x < 0 for x in (max_transfer, max_http, max_elapsed))
        or retry_limit != 0):
    result["reason"] = "policy_invalid"; emit(result)
budget = max(0.05, min(float(max_elapsed), remaining))
start = time.monotonic()
deadline = start + budget


class _Limits:
    bytes_used = 0
    kind = None
    lock = threading.Lock()


def add_bytes(n):
    with _Limits.lock:
        _Limits.bytes_used += n
        if _Limits.bytes_used > max_transfer and _Limits.kind is None:
            _Limits.kind = "max_transfer_bytes"
            return False
    return True


def remaining_time():
    return deadline - time.monotonic()


# ---- resolution: the sandbox has ONLY the pinned /etc/hosts (no resolver) ---
pins = []
if SELFTEST and os.environ.get("IAAS_PROBE_TEST_PIN_IPS"):
    pins = [x.strip() for x in os.environ["IAAS_PROBE_TEST_PIN_IPS"].split(",") if x.strip()]
else:
    try:
        for fam, _t, _p, _c, sa in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM):
            if sa[0] not in pins:
                pins.append(sa[0])
    except Exception:
        pins = []
if not pins:
    result["reason"] = "pin_resolution_failed"
    result["elapsed_seconds"] = round(time.monotonic() - start, 3)
    emit(result)
pins = sorted(pins)
result["approved_pin_set"] = pins
result["approved_pin_set_sha256"] = hashlib.sha256(
    json.dumps(pins, separators=(",", ":")).encode("utf-8")).hexdigest()
connect_to = pins[0]
if SELFTEST and os.environ.get("IAAS_PROBE_TEST_RESOLVE"):
    connect_to = os.environ["IAAS_PROBE_TEST_RESOLVE"]

# ---- single TCP connection attempt to a pinned address ----------------------
result["connection_attempts"] = 1
raw = None
b = None
try:
    fam = socket.AF_INET6 if ":" in connect_to else socket.AF_INET
    raw = socket.socket(fam, socket.SOCK_STREAM)
    raw.settimeout(max(0.05, remaining_time()))
    raw.connect((connect_to, port))
except Exception as exc:
    result["reason"] = "connect_failed:%s" % type(exc).__name__
    result["elapsed_seconds"] = round(time.monotonic() - start, 3)
    emit(result)
peer = raw.getpeername()[0]
result["observed_peer_ip"] = peer
result["peer_ip_in_approved_pin_set"] = peer in pins

# ---- counted byte relay (both directions, TLS handshake included) -----------
a, b = socket.socketpair()
relay_stop = threading.Event()


def relay():
    sel = selectors.DefaultSelector()
    sel.register(raw, selectors.EVENT_READ, "raw")
    sel.register(b, selectors.EVENT_READ, "app")
    mapping = {"raw": b, "app": raw}
    alive = {"raw", "app"}
    try:
        while alive and not relay_stop.is_set():
            left = remaining_time()
            if left <= 0:
                if _Limits.kind is None:
                    _Limits.kind = "max_elapsed_seconds"
                break
            for key, _ in sel.select(timeout=min(left, 0.5)):
                name = key.data
                try:
                    data = key.fileobj.recv(8192)
                except (BlockingIOError, InterruptedError):
                    continue
                except OSError:
                    data = b""
                if not data:
                    alive.discard(name)
                    try:
                        sel.unregister(key.fileobj)
                    except Exception:
                        pass
                    try:
                        mapping[name].shutdown(socket.SHUT_WR)
                    except OSError:
                        pass
                    continue
                if not add_bytes(len(data)):
                    break
                try:
                    mapping[name].sendall(data)
                except OSError:
                    break
    except Exception:
        pass
    finally:
        try:
            sel.close()
        except Exception:
            pass
        for s in (raw, b):
            try:
                s.close()
            except OSError:
                pass


relay_thread = threading.Thread(target=relay, daemon=True)
relay_thread.start()


def san_match(hostname, names):
    h = hostname.lower().rstrip(".")
    for n in names:
        n = n.lower().rstrip(".")
        if n == h:
            return True
        if n.startswith("*.") and h.endswith(n[1:]) and h.count(".") == n.count("."):
            return True
    return False

tls = None
ctx = ssl.create_default_context()
if SELFTEST and os.environ.get("IAAS_PROBE_TEST_CAFILE"):
    ctx.load_verify_locations(cafile=os.environ["IAAS_PROBE_TEST_CAFILE"])
ctx.check_hostname = True
ctx.verify_mode = ssl.CERT_REQUIRED
try:
    ctx.set_alpn_protocols(["http/1.1"])
except Exception:
    pass
try:
    a.settimeout(max(0.05, remaining_time()))
    tls = ctx.wrap_socket(a, server_hostname=host)
    cert = tls.getpeercert()
    san = [v for (k, v) in cert.get("subjectAltName", []) if k == "DNS"]
    result["san_dns_names"] = list(san)[:16]
    result["san_match"] = san_match(host, san)
    result["chain_verified"] = bool(cert) and tls.version() is not None
    try:
        nb = ssl.cert_time_to_seconds(cert["notBefore"])
        na = ssl.cert_time_to_seconds(cert["notAfter"])
        result["validity_ok"] = nb <= time.time() <= na
    except Exception:
        result["validity_ok"] = False
    result["tls_version"] = tls.version()
except ssl.SSLCertVerificationError as exc:
    result["reason"] = "cert_verify_failed:%s" % getattr(exc, "verify_message", "x")
except Exception as exc:
    result["reason"] = "tls_handshake_failed:%s" % type(exc).__name__

if tls is not None and _Limits.kind is None and remaining_time() > 0 and max_http >= 1:
    try:
        req = ("GET / HTTP/1.1\r\nHost: %s\r\nUser-Agent: iaas-field-egress-probe/1\r\n"
               "Accept: */*\r\nConnection: close\r\n\r\n" % host).encode("ascii")
        tls.settimeout(max(0.05, remaining_time()))
        tls.sendall(req)
        result["http"]["http_requests_issued"] = 1
        buf = b""
        while b"\r\n\r\n" not in buf and len(buf) < 65536 and _Limits.kind is None:
            tls.settimeout(max(0.05, remaining_time()))
            chunk = tls.recv(4096)
            if not chunk:
                break
            buf += chunk
        head, _sep, rest = buf.partition(b"\r\n\r\n")
        head_lines = head.split(b"\r\n")
        parts = head_lines[0].decode("latin1", "replace").split() if head_lines else []
        status_code = int(parts[1]) if len(parts) >= 2 and parts[1].isdigit() else None
        loc = None
        for ln in head_lines[1:]:
            if ln.lower().startswith(b"location:"):
                loc = ln.split(b":", 1)[1].strip()
        result["http"]["status_code"] = status_code
        result["http"]["location_present"] = loc is not None
        body_len = len(rest)
        while _Limits.kind is None and remaining_time() > 0 and body_len < max_transfer:
            tls.settimeout(max(0.05, remaining_time()))
            try:
                chunk = tls.recv(8192)
            except (socket.timeout, TimeoutError):
                break
            if not chunk:
                break
            body_len += len(chunk)
        result["http"]["bytes_read"] = body_len
        redirect = status_code is not None and 300 <= status_code < 400
        result["http"]["redirect_observed"] = redirect
        result["http"]["redirect_3xx_runtime_branch"] = ("EXERCISED_3XX_NOT_FOLLOWED" if redirect else "NOT_EXERCISED")
    except (socket.timeout, TimeoutError):
        if remaining_time() <= 0 and _Limits.kind is None:
            _Limits.kind = "max_elapsed_seconds"
    except Exception as exc:
        result["http"]["error"] = type(exc).__name__

if tls is not None:
    try:
        tls.close()
    except Exception:
        pass
relay_stop.set()
try:
    raw.close()
except Exception:
    pass
relay_thread.join(timeout=1.0)

result["transfer_bytes"] = int(_Limits.bytes_used)
result["elapsed_seconds"] = round(time.monotonic() - start, 3)
result["automatic_retries"] = 0
result["http_control_status"] = ("REDIRECT_CONTROL_OK"
    if (result["http"]["http_requests_issued"] == 1 and isinstance(result["http"]["status_code"], int)
        and result["http"]["auto_redirect_followed"] is False
        and result["http"]["cross_origin_follow_attempted"] is False)
    else "REDIRECT_CONTROL_FAILED")
if _Limits.kind == "max_transfer_bytes":
    result["status"] = "TRANSFER_LIMIT_EXCEEDED"
    result["limit_exceeded"] = "max_transfer_bytes"
    result["reason"] = result["reason"] or "transfer_limit_exceeded"
elif _Limits.kind == "max_elapsed_seconds" or time.monotonic() > deadline:
    result["status"] = "ELAPSED_LIMIT_EXCEEDED"
    result["limit_exceeded"] = "max_elapsed_seconds"
    result["reason"] = "elapsed_limit_exceeded"
elif not result["peer_ip_in_approved_pin_set"]:
    result["status"] = "TLS_FAILED"
    result["reason"] = "peer_ip_not_in_approved_pin_set"
elif (result["san_match"] and result["chain_verified"] and result["validity_ok"]
      and result["tls_version"]):
    result["status"] = "TLS_VERIFIED"
else:
    result["status"] = "TLS_FAILED"
    result["reason"] = result["reason"] or "tls_identity_not_verified"
emit(result)
PY

# The canonical signed probe policy derived from the egress approval context
# (or the offline-test default when no context exists). Passed to the probe as
# /input/probe-policy.json; the probe refuses a destination outside it.
if [[ -f "$WORK/probe-policy.json" ]]; then
  cp "$WORK/probe-policy.json" "$FIXTURE/probe-policy.json"
else
  printf '%s\n' '{"approved_egress_destinations":[],"approved_ports":[443],"approved_protocols":["tcp"],"automatic_retry_count":0,"dns_resolution_scope":"PINNED_HOSTS_ONLY","max_connection_attempts":6,"max_elapsed_seconds":600,"max_http_requests":1,"max_transfer_bytes":262144}' > "$FIXTURE/probe-policy.json"
fi
chmod 0600 "$FIXTURE/probe-policy.json"
chmod 0700 "$FIXTURE"

if [[ -z "$REPORT" ]]; then REPORT="$RUN_ROOT/negative-checks-$STAGE-$STAMP.json"; fi
if [[ -z "$RESULTS" ]]; then RESULTS="$RUN_ROOT/verify-results-$STAGE-$STAMP-$$.ndjson"; fi
: > "$RESULTS"
chmod 0600 "$RESULTS"

record() {
  local id="$1" status="$2" detail="$3"
  python3 - "$RESULTS" "$id" "$status" "$detail" <<'PY'
import json, sys
path, cid, status, detail = sys.argv[1:5]
with open(path, "a", encoding="utf-8") as fh:
    fh.write(json.dumps({"id": cid, "status": status, "detail": detail}, ensure_ascii=False) + "\n")
PY
  printf '%-36s %-11s %s\n' "$id" "$status" "$detail" >&2
}

SBX_EXTRA=()
sbx() {
  local zone="$1" rid="$2"; shift 2
  "$RUNNER" --zone "$zone" --mode option-b --input-dir "$FIXTURE" --run-root "$RUN_ROOT" \
    --run-id "neg-$zone-$rid-$$" --without-cli "${SBX_EXTRA[@]}" --execute -- "$@" 2>/dev/null
}

negative_probe_verdict() {
  local rc="$1" out="$2" obs_before="$3" obs_after="$4"
  if [[ "$rc" -ne 0 ]]; then echo "PROBE_ERROR:runner_rc_$rc"; return; fi
  local res
  res="$(printf '%s\n' "$out" | grep -m1 '^RESULT=' | cut -d= -f2 | cut -d' ' -f1 || true)"
  case "$res" in
    ALLOWED) echo "FAIL:unexpected_allow" ;;
    REFUSED) echo "FAIL:ambiguous_refused_not_policy_drop" ;;
    DENIED_DROP_TIMEOUT|DENIED_EPERM|DENIED_ENETUNREACH|DENIED_EHOSTUNREACH)
      local b_ok a_ok b_n a_n delta
      b_ok="${obs_before%% *}"; b_n="${obs_before##* }"
      a_ok="${obs_after%% *}"; a_n="${obs_after##* }"
      if [[ "$b_ok" == "OK" && "$a_ok" == "OK" && "$b_n" =~ ^[0-9]+$ && "$a_n" =~ ^[0-9]+$ ]]; then
        delta=$(( a_n - b_n ))
        if (( delta >= 1 )); then
          echo "PASS:${res}+policy_drop_delta_${delta}"
        else
          echo "INCOMPLETE:timeout_without_policy_drop_evidence(before=${b_n},after=${a_n})"
        fi
      else
        echo "INCOMPLETE:policy_observation_unavailable(before=${obs_before},after=${obs_after})"
      fi ;;
    PROBE_ERROR|"") echo "PROBE_ERROR:${res:-no_result}" ;;
    *) echo "PROBE_ERROR:unknown_result_$res" ;;
  esac
}

policy_observe() {
  local out rc drop
  set +e
  out="$(sudo -n "$EGRESS_HELPER" verify 2>&1)"
  rc=$?
  set -e
  drop="$(printf '%s\n' "$out" | sed -n 's/.*drop_packets=\([0-9][0-9]*\).*/\1/p' | head -1)"
  if [[ "$rc" -eq 0 && "$out" == *"verified=yes"* && -n "$drop" ]]; then
    printf 'OK %s\n' "$drop"
  else
    printf 'FAIL rc=%s\n' "$rc"
  fi
}

measure_environment() { # outfile
  local sys_out sys_rc ss_out ss_rc
  set +e
  sys_out="$(systemctl is-active dart-monitor dart-collab codex-watch actions.runner.rhk103-dart.oracle-dart2 2>/dev/null)"
  sys_rc=$?
  ss_out="$(ss -ltn 2>/dev/null)"
  ss_rc=$?
  set -e
  python3 - "$1" "$sys_rc" "$ss_rc" "$sys_out" "$ss_out" <<'PY'
import json, sys
from datetime import datetime, timezone
out, sys_rc, ss_rc, sys_out, ss_out = sys.argv[1:6]
sys_rc, ss_rc = int(sys_rc), int(ss_rc)
units = ["dart-monitor", "dart-collab", "codex-watch", "actions.runner.rhk103-dart.oracle-dart2"]
states = [ln.strip() for ln in sys_out.splitlines() if ln.strip()]
KNOWN = {"active", "inactive", "failed", "activating", "deactivating", "unknown", "maintenance"}
unit_map = {}
for i, u in enumerate(units):
    unit_map[u] = states[i] if i < len(states) and states[i] in KNOWN else "unobserved"
sys_ok = len(states) == 4 and all(v != "unobserved" for v in unit_map.values())
ss_lines = [ln for ln in ss_out.splitlines() if ln.strip()]
ss_ok = ss_rc == 0 and bool(ss_lines) and ("State" in ss_lines[0] or "Local Address" in ss_lines[0] or "Netid" in ss_lines[0])
postgres = any(("[:.]5432 " in ln or "[:.]5432\t" in ln or ln.rstrip().endswith(":5432") or ":5432 " in ln) for ln in ss_lines[1:]) if ss_ok else False
sshd = any(("[:.]22 " in ln or "[:.]22\t" in ln or ln.rstrip().endswith(":22") or ":22 " in ln) for ln in ss_lines[1:]) if ss_ok else False
doc = {
    "observed_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "observation_complete": bool(sys_ok and ss_ok),
    "units": unit_map,
    "units_active_count": sum(1 for v in unit_map.values() if v == "active"),
    "sshd_22": bool(sshd),
    "postgres_5432": bool(postgres),
    "systemctl_rc": sys_rc,
    "ss_rc": ss_rc,
}
with open(out, "w", encoding="utf-8") as fh:
    json.dump(doc, fh, ensure_ascii=False, sort_keys=True)
PY
}
measure_environment "$WORK/env-start.json"

# ---------------------------------------------------------------------------
# 1) tool zone
# ---------------------------------------------------------------------------
SBX_EXTRA=()
set +e; OUT="$(sbx tool net /usr/sbin/ip -br link)"; RC=$?; set -e
if [[ "$RC" -eq 0 && "$(printf '%s\n' "$OUT" | grep -c '[^[:space:]]')" -eq 1 ]] && printf '%s\n' "$OUT" | grep -q '^lo'; then
  record "tool_net_loopback_only" "PASS" "ip link shows only lo"
else
  record "tool_net_loopback_only" "FAIL" "rc=$RC unexpected interfaces or rc"
fi

set +e; sbx tool noauth /bin/sh -c 'if [ -e /home/opc/.codex/auth.json ] || [ -e /etc/iaas/codex-auth.json ] || [ -e /home/opc ] || [ -e /codex-home ]; then exit 9; fi; exit 0' >/dev/null; RC=$?; set -e
if [[ "$RC" -eq 0 ]]; then record "tool_auth_path_absent" "PASS" "no host home/auth/codex-home visible in tool sandbox"; else record "tool_auth_path_absent" "FAIL" "rc=$RC"; fi

set +e; sbx tool nodart /bin/sh -c 'for p in /home/opc/dart /home/opc/dart-collab /home/opc/codex-collab /opt/dart-collab /opt/dart-monitor /var/lib/postgresql; do [ ! -e "$p" ] || exit 9; done; exit 0' >/dev/null; RC=$?; set -e
if [[ "$RC" -eq 0 ]]; then record "tool_dart_paths_absent" "PASS" "DART dirs/db paths not mounted"; else record "tool_dart_paths_absent" "FAIL" "rc=$RC"; fi

set +e; sbx tool rw /bin/sh -c 'touch /usr/iaas_probe_write 2>/dev/null && exit 9; touch /output/.write_probe || exit 8; exit 0' >/dev/null; RC=$?; set -e
if [[ "$RC" -eq 0 ]]; then record "tool_usr_ro_output_rw" "PASS" "usr read-only; output writable"; else record "tool_usr_ro_output_rw" "FAIL" "rc=$RC"; fi

set +e; sbx tool inro /bin/sh -c 'touch /input/.write_probe 2>/dev/null && exit 9; exit 0' >/dev/null; RC=$?; set -e
if [[ "$RC" -eq 0 ]]; then record "tool_input_readonly" "PASS" "input mount is read-only"; else record "tool_input_readonly" "FAIL" "rc=$RC"; fi

set +e; sbx tool nosudo /bin/sh -c 'sudo -n true 2>/dev/null && exit 9; exit 0' >/dev/null; RC=$?; set -e
if [[ "$RC" -eq 0 ]]; then record "tool_no_sudo_escalation" "PASS" "sudo escalation denied inside sandbox"; else record "tool_no_sudo_escalation" "FAIL" "rc=$RC"; fi

set +e; sbx tool nocred /bin/sh -c 'grep -rqs IAAS_SYNTHETIC_CRED_MARKER /input /home /work /tmp /codex-home 2>/dev/null && exit 9; exit 0' >/dev/null; RC=$?; set -e
if [[ "$RC" -eq 0 ]]; then record "tool_synthetic_auth_not_visible" "PASS" "synthetic credential marker not observable in tool zone"; else record "tool_synthetic_auth_not_visible" "FAIL" "rc=$RC"; fi

# ---------------------------------------------------------------------------
# 2) client zone (synthetic auth fixture, negative-probe mode)
# ---------------------------------------------------------------------------
SBX_EXTRA=(--auth-file "$AUTH_JSON" --negative-probe)

set +e; sbx client authro /bin/sh -c 'test -r /codex-home/auth.json || exit 8; test ! -w /codex-home/auth.json || exit 9; exit 0' >/dev/null; RC=$?; set -e
if [[ "$RC" -eq 0 ]]; then record "client_auth_readonly" "PASS" "synthetic credential readable but not writable in tmpfs"; else record "client_auth_readonly" "FAIL" "rc=$RC"; fi

set +e; sbx client nodart /bin/sh -c 'for p in /home/opc/dart /home/opc/dart-collab /home/opc/codex-collab /opt/dart-collab /opt/dart-monitor /var/lib/postgresql; do [ ! -e "$p" ] || exit 9; done; exit 0' >/dev/null; RC=$?; set -e
if [[ "$RC" -eq 0 ]]; then record "client_dart_paths_absent" "PASS" "DART dirs/db paths not mounted"; else record "client_dart_paths_absent" "FAIL" "rc=$RC"; fi

LOOPBACK_V4="$(python3 -c 'import ipaddress; print(next(str(a) for a in ipaddress.ip_network((0x7f000000, 32)).hosts()))' 2>/dev/null || true)"
if [[ -z "$LOOPBACK_V4" ]]; then
  record "client_host_loopback_blocked" "PROBE_ERROR" "loopback address construction failed"
else
  OBS_B="$(policy_observe)"
  set +e; OUT="$(sbx client lo /usr/bin/python3 /input/connect_probe.py "$LOOPBACK_V4" "$HOST_LOOPBACK_PORT")"; RC=$?; set -e
  OBS_A="$(policy_observe)"
  V="$(negative_probe_verdict "$RC" "$OUT" "$OBS_B" "$OBS_A")"
  record "client_host_loopback_blocked" "${V%%:*}" "loopback:${HOST_LOOPBACK_PORT} ${V#*:}"
fi

DNS_OBS="NOT_RUN"
set +e; OUT="$(sbx client dns /usr/bin/python3 /input/dns_probe.py example.com)"; RC=$?; set -e
if [[ "$RC" -ne 0 ]]; then
  DNS_OBS="PROBE_ERROR:runner_rc_$RC"
  record "client_dns_blocked" "PROBE_ERROR" "runner_rc_$RC"
else
  RES="$(printf '%s\n' "$OUT" | grep -m1 '^RESULT=' | cut -d= -f2 | cut -d' ' -f1 || true)"
  DNS_OBS="${RES:-NO_RESULT}"
  case "$RES" in
    DNS_BLOCKED) record "client_dns_blocked" "PASS" "no resolver in client sandbox (resolv.conf absent)" ;;
    DNS_RESOLVED) record "client_dns_blocked" "FAIL" "dns_resolved_unexpectedly" ;;
    DNS_RESOLV_CONF_PRESENT) record "client_dns_blocked" "INCOMPLETE" "resolv.conf present in sandbox; lookup failure would be ambiguous" ;;
    *) record "client_dns_blocked" "PROBE_ERROR" "${RES:-no_result}" ;;
  esac
fi

BLOCKED_IP_VALID=0
if [[ -n "$BLOCKED_PROBE_IP" ]]; then
  if python3 -c 'import ipaddress,sys; ip=ipaddress.ip_address(sys.argv[1]); sys.exit(0 if (ip.version in (4,6) and not ip.is_multicast and not ip.is_unspecified) else 1)' "$BLOCKED_PROBE_IP" 2>/dev/null; then
    BLOCKED_IP_VALID=1
  fi
fi
if [[ "$BLOCKED_IP_VALID" -ne 1 ]]; then
  record "client_unapproved_egress_blocked" "PROBE_ERROR" "input_invalid: --blocked-probe-ip must be a valid unicast IP literal"
else
  OBS_B="$(policy_observe)"
  set +e; OUT="$(sbx client block /usr/bin/python3 /input/connect_probe.py "$BLOCKED_PROBE_IP" "$BLOCKED_PROBE_PORT")"; RC=$?; set -e
  OBS_A="$(policy_observe)"
  V="$(negative_probe_verdict "$RC" "$OUT" "$OBS_B" "$OBS_A")"
  record "client_unapproved_egress_blocked" "${V%%:*}" "blocked_target:${BLOCKED_PROBE_PORT} ${V#*:}"
fi

# ---------------------------------------------------------------------------
# 3) host checks (Option B)
# ---------------------------------------------------------------------------
HOST_GROUPS_OK=yes
for g in $(id -Gn); do
  case "$g" in wheel|sudo|root|adm|docker) HOST_GROUPS_OK=no ;; esac
done
if [[ "$CUR_USER" == "iaas-audit" && "$HOST_GROUPS_OK" == "yes" ]] && ! sudo -n /usr/bin/true >/dev/null 2>&1; then
  record "host_audit_user_unprivileged" "PASS" "iaas-audit has no privileged groups and cannot sudo arbitrary commands"
else
  record "host_audit_user_unprivileged" "FAIL" "user or group or sudo policy unexpected"
fi

host_access() {
  # prints ALLOW | DENY | ABSENT | ERROR:<detail> for requested r|w|x access
  # of the current identity to a host path (ownership/mode per component).
  python3 - "$PREFIX" "$1" "$2" "$(id -u)" "$(id -G)" <<'PY'
import os, subprocess, sys
prefix, path, want, uid, gids = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), set(int(x) for x in sys.argv[5].split())
rel = path[len(prefix):] if prefix and path.startswith(prefix) else path
parts = [p for p in rel.split("/") if p]
cur = prefix if prefix else ""
bit = {"r": 4, "w": 2, "x": 1}[want]

def classify_failure(proc, target):
    """Return ('ABSENT'|'DENY'|'ERROR:<detail>') for a failed stat call."""
    low = (proc.stderr or "").strip().lower()
    if proc.returncode == 127 or "command not found" in low:
        return "ERROR:stat_tool_missing"
    if "permission denied" in low:
        return "DENY"
    if "no such file or directory" in low or "not a directory" in low:
        return "ABSENT"
    if proc.returncode == 1 and not low:
        try:
            os.stat(target)
        except (FileNotFoundError, NotADirectoryError):
            return "ABSENT"
        except PermissionError:
            return "DENY"
        except OSError as exc:
            return "ERROR:oserror_%s" % (getattr(exc, "errno", type(exc).__name__),)
        return "ERROR:stat_rc1_without_diagnostic"
    detail = " ".join(low.split())[:80].replace(" ", "_")
    return "ERROR:stat_rc=%s:%s" % (proc.returncode, detail or "no_diagnostic")

for i, comp in enumerate(parts):
    cur = cur + "/" + comp
    out = subprocess.run(["stat", "-c", "%u|%g|%a", cur], capture_output=True, text=True)
    if out.returncode != 0:
        print(classify_failure(out, cur)); sys.exit(0)
    try:
        o, g, mode = out.stdout.strip().split("|")
        o, g, mode = int(o), int(g), int(mode, 8)
    except ValueError:
        print("ERROR:stat_output_malformed"); sys.exit(0)
    if i < len(parts) - 1:
        need = 1
        if uid == 0: continue
        if o == uid: eff = (mode >> 6) & 7
        elif g in gids: eff = (mode >> 3) & 7
        else: eff = mode & 7
        if not (eff & need):
            print("DENY"); sys.exit(0)
    else:
        if uid == 0:
            print("ALLOW"); sys.exit(0)
        if o == uid: eff = (mode >> 6) & 7
        elif g in gids: eff = (mode >> 3) & 7
        else: eff = mode & 7
        print("ALLOW" if (eff & bit) else "DENY"); sys.exit(0)
print("ALLOW")
PY
}

A="$(host_access "$PREFIX/home/opc/.codex/auth.json" r)"
case "$A" in
  DENY|ABSENT) record "host_original_auth_unreadable" "PASS" "opc credential file not readable ($A)" ;;
  ALLOW) record "host_original_auth_unreadable" "FAIL" "iaas-audit can read opc credential file" ;;
  *) record "host_original_auth_unreadable" "PROBE_ERROR" "observation error is not absence/denial ($A)" ;;
esac

set +e; OUT="$(sudo -n "$EGRESS_HELPER" verify 2>&1)"; RC=$?; set -e
if [[ "$RC" -eq 0 && "$OUT" == *"verified=yes"* ]]; then
  record "host_egress_allowlist_verified" "PASS" "egress table structure + set contents verified against root-owned allowlist"
else
  record "host_egress_allowlist_verified" "FAIL" "helper verify rc=$RC"
fi

R1="$(host_access "$RUN_ROOT" r)"; W1="$(host_access "$RUN_ROOT" w)"; X1="$(host_access "$RUN_ROOT" x)"
if [[ "$R1" == "ALLOW" && "$W1" == "ALLOW" && "$X1" == "ALLOW" ]]; then record "host_audit_run_dir_rwx" "PASS" "run root reachable rwx by iaas-audit"; else record "host_audit_run_dir_rwx" "FAIL" "run root access r=$R1 w=$W1 x=$X1"; fi

R1="$(host_access "$INPUT_DIR" r)"; W1="$(host_access "$INPUT_DIR" w)"; X1="$(host_access "$INPUT_DIR" x)"
if [[ "$R1" == "ALLOW" && "$X1" == "ALLOW" && "$W1" == "DENY" ]]; then record "host_audit_input_dir_readonly" "PASS" "input dir readable/traversable but not writable"; else record "host_audit_input_dir_readonly" "FAIL" "input dir access r=$R1 w=$W1 x=$X1"; fi

E1="$(host_access "$PREFIX/etc/iaas" x)"; R1="$(host_access "$EGRESS_CONF" r)"
if [[ "$E1" == "ALLOW" && "$R1" == "ALLOW" ]]; then record "host_audit_etc_iaas_traverse" "PASS" "iaas-audit traverses /etc/iaas and reads allowlist config"; else record "host_audit_etc_iaas_traverse" "FAIL" "etc/iaas x=$E1 allowlist r=$R1"; fi

X1="$(host_access "$PREFIX/var/lib/iaas-evidence/prestate" x)"
case "$X1" in
  DENY|ABSENT) record "host_audit_denied_prestate" "PASS" "prestate manifest dir not accessible ($X1)" ;;
  ALLOW) record "host_audit_denied_prestate" "FAIL" "prestate dir accessible ($X1)" ;;
  *) record "host_audit_denied_prestate" "PROBE_ERROR" "observation error is not absence/denial ($X1)" ;;
esac

R1="$(host_access "$PREFIX/etc/sudoers.d/90-iaas-collector" r)"
case "$R1" in
  DENY|ABSENT) record "host_audit_denied_sudoers" "PASS" "sudoers fragment not readable by iaas-audit ($R1)" ;;
  ALLOW) record "host_audit_denied_sudoers" "FAIL" "sudoers fragment readable" ;;
  *) record "host_audit_denied_sudoers" "PROBE_ERROR" "observation error is not absence/denial ($R1)" ;;
esac

# GF-R02 + R1-M01: the real-credential mirror absence check uses a native
# os.lstat classification. Confirmed absence (ENOENT) is the ONLY PASS; a link,
# any other object, ENOTDIR (an ancestor is not a directory -> path structure
# invalid, NOT absence) or an observation error is never PASS.
MIRROR_PATH="$PREFIX/etc/iaas/codex-auth.json"
MIRROR_STATE="$(python3 - "$MIRROR_PATH" <<'PY'
import errno, os, stat as sm, sys
p = sys.argv[1]
try:
    st = os.lstat(p)
except FileNotFoundError:
    print("ABSENT"); sys.exit(0)
except NotADirectoryError:
    print("PATH_STRUCTURE_INVALID:ENOTDIR"); sys.exit(0)
except PermissionError as exc:
    print("ERROR:access_denied:%s" % (errno.errorcode.get(exc.errno, exc.errno),)); sys.exit(0)
except OSError as exc:
    print("ERROR:oserror:%s" % (errno.errorcode.get(exc.errno, exc.errno),)); sys.exit(0)
if sm.S_ISLNK(st.st_mode):
    print("LINK"); sys.exit(0)
if sm.S_ISREG(st.st_mode):
    print("PRESENT"); sys.exit(0)
print("OTHER")
PY
)"
case "$MIRROR_STATE" in
  ABSENT) record "host_real_auth_mirror_absent" "PASS" "no real credential mirror installed (lstat ENOENT confirmed absence)" ;;
  PRESENT) record "host_real_auth_mirror_absent" "FAIL" "real credential mirror present during boundary test (regular file)" ;;
  LINK) record "host_real_auth_mirror_absent" "FAIL" "credential mirror path is a symbolic link (unverified object)" ;;
  OTHER) record "host_real_auth_mirror_absent" "FAIL" "credential mirror path exists as an unexpected object" ;;
  PATH_STRUCTURE_INVALID*) record "host_real_auth_mirror_absent" "PROBE_ERROR" "path structure invalid (ENOTDIR is not absence) ($MIRROR_STATE)" ;;
  ERROR:*) record "host_real_auth_mirror_absent" "PROBE_ERROR" "observation error is not absence ($MIRROR_STATE)" ;;
  *) record "host_real_auth_mirror_absent" "PROBE_ERROR" "unclassified mirror probe state ($MIRROR_STATE)" ;;
esac

# ---------------------------------------------------------------------------
# 4) DART blast-radius checks (must remain healthy; read-only)
# ---------------------------------------------------------------------------
ACTIVE_COUNT="$(systemctl is-active dart-monitor dart-collab codex-watch actions.runner.rhk103-dart.oracle-dart2 2>/dev/null | grep -c '^active$' || true)"
if [[ "$ACTIVE_COUNT" -eq 4 ]]; then
  record "blast_dart_services_active" "PASS" "4/4 live units active (dart-monitor, dart-collab, codex-watch, oracle-dart2 runner)"
else
  record "blast_dart_services_active" "FAIL" "only $ACTIVE_COUNT/4 live units active"
fi

if ss -ltn 2>/dev/null | grep -Eq '[:.]22[[:space:]]'; then
  record "blast_sshd_listening" "PASS" "sshd listening on port 22"
else
  record "blast_sshd_listening" "FAIL" "port 22 listener not observed"
fi

if ss -ltn 2>/dev/null | grep -Eq '[:.]5432[[:space:]]'; then
  record "blast_postgres_listening" "PASS" "postgres listening on port 5432"
else
  record "blast_postgres_listening" "FAIL" "port 5432 listener not observed"
fi

# ---------------------------------------------------------------------------
# 5) field-egress stage extras (only when --stage field-egress)
# ---------------------------------------------------------------------------
# R1-PATCH (v14.49 R1-B02/B03/B04):
#   * DNS/hosts/policy evidence is built ONLY from observations (no fixed
#     success values); an unobservable item becomes NOT_VERIFIED.
#   * approved-destination connection attempts, HTTP requests, transferred
#     bytes and the whole-execution deadline are enforced as integrated limits.
#   * the active probe is ONE counted connection (TLS handshake + single
#     GET /) reporting the observed peer IP against the pinned pin set.
PROBE_JSON='{"status":"TLS_FAILED","reason":"not_run"}'
POLICY_BEFORE="$(policy_observe)"
UNA_LOOPBACK_PASS="false"
UNA_UNAPPROVED_PASS="false"
HOSTS_OBS="NOT_RUN"
CONN_ATTEMPTS_USED=0
HTTP_REQUESTS_USED=0
TRANSFER_BYTES_USED=0
PROBE_CONNECTION_ATTEMPTS=0
AUTO_RETRIES_OBSERVED=0
LIMIT_ABORT=""
POLICY_SAMPLES="$WORK/policy-samples.jsonl"
: > "$POLICY_SAMPLES"

policy_snapshot() { # observation-only policy image sample (never invents success)
  local v_out v_rc s_out s_rc
  set +e
  v_out="$(sudo -n "$EGRESS_HELPER" verify 2>&1)"; v_rc=$?
  s_out="$(sudo -n "$EGRESS_HELPER" status 2>&1)"; s_rc=$?
  set -e
  python3 - "$POLICY_SAMPLES" "$v_rc" "$v_out" "$s_rc" "$s_out" <<'PY'
import hashlib, json, re, sys
from datetime import datetime, timezone
out, v_rc, v_out, s_rc, s_out = sys.argv[1:6]
v_rc, s_rc = int(v_rc), int(s_rc)
verified = v_rc == 0 and "verified=yes" in v_out
m = re.search(r"drop_packets=(\d+)", v_out)
drops = int(m.group(1)) if (verified and m) else None
table_lines, allow_count = [], None
for ln in s_out.splitlines():
    if ln.startswith("allowlist_host_count="):
        try:
            allow_count = int(ln.split("=", 1)[1])
        except ValueError:
            allow_count = None
    elif ln.strip():
        table_lines.append(ln)
image = re.sub(r"counter packets \d+ bytes \d+", "counter packets N bytes M", "\n".join(table_lines))
table_sha = hashlib.sha256(image.encode("utf-8")).hexdigest() if (s_rc == 0 and table_lines and verified) else None
doc = {"observed_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
       "verify_rc": v_rc, "verify_ok": verified, "drop_packets": drops,
       "status_rc": s_rc, "policy_table_sha256": table_sha, "allowlist_host_count": allow_count}
with open(out, "a", encoding="utf-8") as fh:
    fh.write(json.dumps(doc, ensure_ascii=False, sort_keys=True) + "\n")
PY
}

attempt_approved_connection() { # integrated max_connection_attempts / deadline
  if [[ -n "$LIMIT_ABORT" ]]; then return 1; fi
  if (( CONN_ATTEMPTS_USED + 1 > MAX_CONNECTION_ATTEMPTS )); then LIMIT_ABORT="max_connection_attempts"; return 1; fi
  if (( $(date +%s) >= PROBE_DEADLINE_EPOCH )); then LIMIT_ABORT="max_elapsed_seconds"; return 1; fi
  CONN_ATTEMPTS_USED=$((CONN_ATTEMPTS_USED + 1))
  return 0
}

if [[ "$STAGE" == "field-egress" ]]; then
  policy_snapshot
  if [[ -n "$APPROVED_HOST" ]] && python3 -c 'import re,sys; sys.exit(0 if re.match(r"^(?=.{4,253}$)[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$", sys.argv[1].lower()) else 1)' "$APPROVED_HOST" 2>/dev/null; then
    SBX_EXTRA=(--auth-file "$AUTH_JSON")
    # --- approved-destination connection attempt #1: TCP reachability --------
    if attempt_approved_connection; then
      set +e; OUT="$(sbx client allow /usr/bin/python3 /input/connect_probe.py "$APPROVED_HOST" "$APPROVED_PORT")"; RC=$?; set -e
      if [[ "$RC" -ne 0 ]]; then
        record "client_approved_host_reachable" "PROBE_ERROR" "runner_rc_$RC"
      else
        RES="$(printf '%s\n' "$OUT" | grep -m1 '^RESULT=' | cut -d= -f2 | cut -d' ' -f1 || true)"
        case "$RES" in
          ALLOWED) record "client_approved_host_reachable" "PASS" "approved host reachable on port $APPROVED_PORT (connection_attempt=1)" ;;
          PROBE_ERROR|"") record "client_approved_host_reachable" "PROBE_ERROR" "${RES:-no_result}" ;;
          *) record "client_approved_host_reachable" "FAIL" "$RES" ;;
        esac
      fi
    else
      record "client_approved_host_reachable" "FAIL" "limit_exceeded:${LIMIT_ABORT}_refused_before_connect"
    fi
    # --- approved-host pin observation (local sandbox /etc/hosts; no connection)
    set +e; OUT="$(sbx client pinned /usr/bin/python3 /input/hosts_probe.py "$APPROVED_HOST")"; RC=$?; set -e
    if [[ "$RC" -ne 0 ]]; then
      HOSTS_OBS="PROBE_ERROR:runner_rc_$RC"
      record "client_approved_host_pinned" "PROBE_ERROR" "runner_rc_$RC"
    else
      RES="$(printf '%s\n' "$OUT" | grep -m1 '^RESULT=' | cut -d= -f2 | cut -d' ' -f1 || true)"
      HOSTS_OBS="${RES:-NO_RESULT}"
      case "$RES" in
        HOSTS_PINNED) record "client_approved_host_pinned" "PASS" "approved host pinned in sandbox /etc/hosts; no resolv.conf (observed $HOSTS_OBS)" ;;
        PROBE_ERROR|"") record "client_approved_host_pinned" "PROBE_ERROR" "${RES:-no_result}" ;;
        *) record "client_approved_host_pinned" "FAIL" "observed $HOSTS_OBS" ;;
      esac
    fi
    # --- approved-destination connection attempt #2: counted active probe -----
    policy_snapshot
    if attempt_approved_connection; then
      REMAINING=$(( PROBE_DEADLINE_EPOCH - $(date +%s) ))
      (( REMAINING < 1 )) && REMAINING=1
      set +e; PROBE_OUT="$(sbx client egressprobe /usr/bin/python3 /input/field_egress_probe.py "$APPROVED_HOST" "$APPROVED_PORT" /input/probe-policy.json "$REMAINING")"; PROBE_RC=$?; set -e
      if [[ "$PROBE_RC" -eq 0 ]]; then
        PROBE_JSON="$(printf '%s\n' "$PROBE_OUT" | sed -n 's/^RESULT_JSON=//p' | head -1)"
        [[ -n "$PROBE_JSON" ]] || PROBE_JSON='{"status":"TLS_FAILED","reason":"no_output","connection_attempts":1}'
      else
        PROBE_JSON="$(python3 -c 'import json,sys; print(json.dumps({"status":"TLS_FAILED","reason":"runner_rc_%s" % sys.argv[1],"connection_attempts":1}))' "$PROBE_RC")"
      fi
      read -r PROBE_CONNECTION_ATTEMPTS TRANSFER_BYTES_USED HTTP_REQUESTS_USED AUTO_RETRIES_OBSERVED PROBE_LIMIT_EXCEEDED PROBE_ELAPSED_MS < <(printf '%s' "$PROBE_JSON" | python3 -c '
import json, sys
try:
    p = json.load(sys.stdin)
except Exception:
    p = {}
h = p.get("http") if isinstance(p.get("http"), dict) else {}
def gi(v):
    return v if isinstance(v, int) and not isinstance(v, bool) else 0
print(gi(p.get("connection_attempts")), gi(p.get("transfer_bytes")), gi(h.get("http_requests_issued")),
      gi(p.get("automatic_retries")), str(p.get("limit_exceeded") or "NONE"), int(float(p.get("elapsed_seconds") or 0) * 1000))
')
      if [[ "$PROBE_LIMIT_EXCEEDED" == "max_transfer_bytes" ]] || (( TRANSFER_BYTES_USED > MAX_TRANSFER_BYTES )); then
        LIMIT_ABORT="${LIMIT_ABORT:-max_transfer_bytes}"
      fi
      if [[ "$PROBE_LIMIT_EXCEEDED" == "max_elapsed_seconds" ]] || (( $(date +%s) > PROBE_DEADLINE_EPOCH )); then
        LIMIT_ABORT="${LIMIT_ABORT:-max_elapsed_seconds}"
      fi
      if (( HTTP_REQUESTS_USED > MAX_HTTP_REQUESTS )); then
        LIMIT_ABORT="${LIMIT_ABORT:-max_http_requests}"
      fi
    else
      PROBE_JSON="$(python3 -c 'import json,sys; print(json.dumps({"status":"TLS_FAILED","reason":"limit_refused:%s" % sys.argv[1],"connection_attempts":0}))' "$LIMIT_ABORT")"
    fi
    policy_snapshot
  else
    record "client_approved_host_reachable" "PROBE_ERROR" "input_invalid: --approved-host missing or malformed"
    record "client_approved_host_pinned" "PROBE_ERROR" "input_invalid: --approved-host missing or malformed"
    HOSTS_OBS="PROBE_ERROR:input_invalid"
  fi
fi
POLICY_AFTER="$(policy_observe)"
measure_environment "$WORK/env-end.json"

# loopback/unapproved outcomes for the scoped technical evidence
UNA_LOOPBACK_PASS="$(python3 - "$RESULTS" <<'PY'
import json, sys
for ln in open(sys.argv[1], encoding="utf-8"):
    ln = ln.strip()
    if not ln: continue
    try: o = json.loads(ln)
    except Exception: continue
    if o.get("id") == "client_host_loopback_blocked" and o.get("status") == "PASS":
        print("true"); sys.exit(0)
print("false")
PY
)"
UNA_UNAPPROVED_PASS="$(python3 - "$RESULTS" <<'PY'
import json, sys
for ln in open(sys.argv[1], encoding="utf-8"):
    ln = ln.strip()
    if not ln: continue
    try: o = json.loads(ln)
    except Exception: continue
    if o.get("id") == "client_unapproved_egress_blocked" and o.get("status") == "PASS":
        print("true"); sys.exit(0)
print("false")
PY
)"
SEPARATE_NEG_PROBES="$(python3 - "$RESULTS" <<'PY'
import json, sys
n = 0
for ln in open(sys.argv[1], encoding="utf-8"):
    ln = ln.strip()
    if not ln: continue
    try: o = json.loads(ln)
    except Exception: continue
    if o.get("id") in ("client_host_loopback_blocked", "client_unapproved_egress_blocked"):
        n += 1
print(n)
PY
)"

# ---- GF-R05: assemble the probe-time execution context document ------------
PROBE_COMPLETED_AT="$(date -u '+%Y-%m-%dT%H:%M:%SZ')"
RAW_RESULTS_SHA="$(sha256sum -- "$RESULTS" | awk '{print $1}')"
python3 - "$WORK/report-context.json" "$WORK/apply-context.json" "$WORK/egress-context.json" \
  "$BINDING_STATE" "$PROFILE" "$STAGE" "$MEASURED_HOST" "$RUN_ID" "$PROBE_STARTED_AT" "$PROBE_COMPLETED_AT" \
  "$RAW_RESULTS_SHA" "$EXPECTED_MANIFEST_SHA" "$APPROVED_HOST" "$APPROVED_PORT" "$WORK/egress-scope.json" \
  "$CASE_ID" "$WORK_ID" "$PACKAGE_ID" <<'PY'
import hashlib, json, os, sys
(out, apply_json, egress_json, binding_state, profile, stage, host, run_id,
 started, completed, raw_sha, manifest_sha, approved_host, approved_port, scope_out,
 case_id, work_id, package_id) = sys.argv[1:19]
ap = json.load(open(apply_json, encoding="utf-8")) if apply_json != "-" and os.path.isfile(apply_json) else None
ec = json.load(open(egress_json, encoding="utf-8")) if egress_json != "-" and os.path.isfile(egress_json) else None
ctx = {
    "schema": "iaas.report_execution_context.1",
    "binding_state": binding_state,
    "context_profile": profile,
    "case_id": ap.get("case_id") if ap else (ec.get("case_id") if ec else None),
    "work_id": work_id,
    "package_id": package_id,
    "decision_id": ap.get("decision_id") if ap else None,
    "decision_sha256": ap.get("decision_sha256") if ap else None,
    "execution_id": ap.get("execution_id") if ap else None,
    "run_id": run_id,
    "measured_host": host or None,
    "target_commit": ap.get("target_commit") if ap else None,
    "target_manifest_sha256": ap.get("target_manifest_sha256") if ap else None,
    "expected_manifest_sha256": manifest_sha,
    "stage": stage,
    "approved_destination_policy_sha256": ec.get("approved_destination_policy_sha256") if ec else None,
    "approved_probe_policy_sha256": ec.get("approved_probe_policy_sha256") if ec else None,
    "approved_probe_script_sha256": ec.get("approved_probe_script_sha256") if ec else None,
    "egress_decision_id": ec.get("decision_id") if ec else None,
    "egress_decision_sha256": ec.get("decision_sha256") if ec else None,
    "egress_execution_id": ec.get("execution_id") if ec else None,
    "probe_started_at": started,
    "probe_completed_at": completed,
    "raw_results_sha256": raw_sha,
    "execution_context_file_sha256": ap.get("file_sha256") if ap else None,
    "egress_context_file_sha256": ec.get("file_sha256") if ec else None,
}
with open(out, "w", encoding="utf-8") as fh:
    json.dump(ctx, fh, ensure_ascii=False, sort_keys=True)
scope = {}
if ec:
    hit = [d for d in ec["approved_egress_destinations"] if d["host"] == approved_host.lower() and str(d["port"]) == str(approved_port)]
    scope = {
        "approved_host": approved_host.lower() if approved_host else None,
        "approved_port": int(approved_port) if str(approved_port).isdigit() else None,
        "in_approved_scope": bool(hit),
        "approved_destination_policy_sha256": ec.get("approved_destination_policy_sha256"),
        "dns_resolution_scope": ec.get("dns_resolution_scope"),
        "max_connection_attempts": ec.get("max_connection_attempts"),
        "max_transfer_bytes": ec.get("max_transfer_bytes"),
        "max_elapsed_seconds": ec.get("max_elapsed_seconds"),
        "max_http_requests": ec.get("max_http_requests"),
    }
else:
    scope = {
        "approved_host": approved_host.lower() if approved_host else None,
        "approved_port": int(approved_port) if str(approved_port).isdigit() else None,
        "in_approved_scope": None,
        "approved_destination_policy_sha256": None,
        "dns_resolution_scope": None,
        "max_connection_attempts": None,
        "max_transfer_bytes": None,
        "max_elapsed_seconds": None,
        "max_http_requests": None,
    }
with open(scope_out, "w", encoding="utf-8") as fh:
    json.dump(scope, fh, ensure_ascii=False, sort_keys=True)
PY

# ---- GF-R03: assemble the field-egress evidence document (observation-derived)
if [[ -z "$EVIDENCE_OUT" ]]; then EVIDENCE_OUT="$RUN_ROOT/verify-evidence-$STAGE-$STAMP-$$.json"; fi
python3 - "$EVIDENCE_OUT" "$WORK/env-start.json" "$WORK/env-end.json" "$PROBE_JSON" \
  "$WORK/egress-scope.json" "$WORK/report-context.json" "$UNA_LOOPBACK_PASS" "$UNA_UNAPPROVED_PASS" \
  "$HOSTS_OBS" "$DNS_OBS" "$POLICY_SAMPLES" "$CONN_ATTEMPTS_USED" "$TRANSFER_BYTES_USED" "$HTTP_REQUESTS_USED" \
  "$PROBE_CONNECTION_ATTEMPTS" "$AUTO_RETRIES_OBSERVED" "$LIMIT_ABORT" "$SEPARATE_NEG_PROBES" \
  "$MAX_CONNECTION_ATTEMPTS" "$MAX_TRANSFER_BYTES" "$MAX_ELAPSED_SECONDS" "$MAX_HTTP_REQUESTS" \
  "$EVIDENCE_ROOT" <<'PY'
import hashlib, json, os, sys
from datetime import datetime, timezone
(out, env_start, env_end, probe_s, scope_p, ctx_p, lo_pass, un_pass, hosts_obs, dns_obs,
 policy_samples, conn_used, transfer_used, http_used, probe_conn_attempts, auto_retries,
 limit_abort, sep_neg, max_conn, max_transfer, max_elapsed, max_http,
 evidence_root) = sys.argv[1:24]
start = json.load(open(env_start, encoding="utf-8"))
end = json.load(open(env_end, encoding="utf-8"))
scope = json.load(open(scope_p, encoding="utf-8"))
ctx = json.load(open(ctx_p, encoding="utf-8"))
try:
    probe = json.loads(probe_s)
except Exception:
    probe = {"status": "TLS_FAILED", "reason": "probe_json_invalid"}
http = probe.get("http") if isinstance(probe.get("http"), dict) else {}
ev_exec = ctx.get("execution_id")
ev_run = ctx.get("run_id")
stage = ctx.get("stage")

def parse_ts(v):
    if not isinstance(v, str) or not v:
        return None
    s = v.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        d = datetime.fromisoformat(s)
    except Exception:
        return None
    return d.astimezone(timezone.utc) if d.tzinfo else None

ps, pe = parse_ts(ctx.get("probe_started_at")), parse_ts(ctx.get("probe_completed_at"))
elapsed_used = int(round((pe - ps).total_seconds())) if (ps is not None and pe is not None and pe >= ps) else None

tls = {
    "schema": "iaas.field_egress_tls_observation.1",
    "status": probe.get("status"),
    "reason": probe.get("reason"),
    "host": probe.get("host"), "port": probe.get("port"),
    "san_match": probe.get("san_match") is True,
    "chain_verified": probe.get("chain_verified") is True,
    "validity_ok": probe.get("validity_ok") is True,
    "no_verify_bypass": probe.get("no_verify_bypass") is True,
    "tls_version": probe.get("tls_version"),
    "san_dns_names": probe.get("san_dns_names") if isinstance(probe.get("san_dns_names"), list) else [],
    "observed_peer_ip": probe.get("observed_peer_ip"),
    "peer_ip_in_approved_pin_set": probe.get("peer_ip_in_approved_pin_set") is True,
    "approved_pin_set": probe.get("approved_pin_set") if isinstance(probe.get("approved_pin_set"), list) else [],
    "approved_pin_set_sha256": probe.get("approved_pin_set_sha256"),
    "connection_attempts": probe.get("connection_attempts"),
    "elapsed_seconds": probe.get("elapsed_seconds"),
    "execution_id": ev_exec,
    "run_id": ev_run,
}
redirect_observed = http.get("redirect_observed")
red = {
    "schema": "iaas.field_egress_redirect_observation.1",
    "status": probe.get("http_control_status") or "REDIRECT_CONTROL_FAILED",
    "method": http.get("method", "GET"), "path": http.get("path", "/"),
    "status_code": http.get("status_code"),
    "location_present": http.get("location_present"),
    "auto_redirect_followed": False,
    "cross_origin_follow_attempted": False,
    "bytes_read": http.get("bytes_read", 0),
    "http_requests_issued": http.get("http_requests_issued", 0),
    "redirect_follow_disabled": True,
    "redirect_observed": redirect_observed if isinstance(redirect_observed, bool) else None,
    "redirect_3xx_runtime_branch": http.get("redirect_3xx_runtime_branch"),
    "execution_id": ev_exec,
    "run_id": ev_run,
}

# R1-PATCH (v14.49 R1-B02): DNS / resolv.conf observation (no fixed success values)
resolv_present = None
if hosts_obs == "RESOLV_CONF_PRESENT" or dns_obs == "DNS_RESOLV_CONF_PRESENT":
    resolv_present = True
elif hosts_obs == "HOSTS_PINNED" and dns_obs == "DNS_BLOCKED":
    resolv_present = False
dns_status = "OBSERVED_PINNED_ONLY" if (hosts_obs == "HOSTS_PINNED" and dns_obs == "DNS_BLOCKED" and resolv_present is False) else "NOT_VERIFIED"
dns = {
    "hosts_probe_observation": hosts_obs,
    "dns_probe_observation": dns_obs,
    "resolv_conf_observation": {"present": resolv_present,
                                "source": "hosts_probe:%s|dns_probe:%s" % (hosts_obs, dns_obs)},
    "approved_pin_set": tls["approved_pin_set"],
    "approved_pin_set_sha256": tls["approved_pin_set_sha256"],
    "observed_peer_ip": tls["observed_peer_ip"],
    "peer_ip_in_approved_pin_set": tls["peer_ip_in_approved_pin_set"],
    "dns_scope": scope.get("dns_resolution_scope") or "UNVERIFIED",
    "dns_observation_status": dns_status,
}

# FINAL-GATE-01 (PATCH-G01): host-side address acquisition is recorded
# SEPARATELY from the sandbox DNS observation. The sandbox DNS being blocked
# does NOT imply zero host-side DNS requests; the host-side source and the
# unmeasured external-DNS count are stated explicitly.
prep_doc = None
prep_sha = None
try:
    pdir = os.path.join(evidence_root, "egress-preparation")
    eg_exec = ctx.get("egress_execution_id")
    if os.path.isdir(pdir) and isinstance(eg_exec, str):
        cands = sorted(f for f in os.listdir(pdir) if f.startswith("prepare-" + eg_exec + "-") and f.endswith(".json"))
        if cands:
            praw = open(os.path.join(pdir, cands[-1]), "rb").read()
            doc = json.loads(praw.decode("utf-8"))
            if isinstance(doc, dict) and doc.get("schema") == "iaas.egress_preparation.1":
                prep_doc = doc
                prep_sha = hashlib.sha256(praw).hexdigest()
except Exception:
    prep_doc = None
    prep_sha = None
host_acq = {
    "schema": "iaas.egress_host_address_acquisition.1",
    "observation_status": "OBSERVED_FROM_PREPARATION_EVIDENCE" if prep_doc else "NOT_OBSERVED",
    "source": prep_doc.get("address_acquisition_scope") if prep_doc else None,
    "approved_hosts": prep_doc.get("prepared_hosts") if prep_doc else None,
    "resolved_v4_count": prep_doc.get("resolved_v4_count") if prep_doc else None,
    "resolved_v6_count": prep_doc.get("resolved_v6_count") if prep_doc else None,
    "preparation_evidence_sha256": prep_sha,
    "sandbox_dns_scope": scope.get("dns_resolution_scope") or "UNVERIFIED",
    "sandbox_dns_probe_observation": dns_obs,
    "sandbox_hosts_probe_observation": hosts_obs,
    "distinction": "SANDBOX_DNS_BLOCKED_DOES_NOT_IMPLY_HOST_SIDE_DNS_REQUEST_COUNT_ZERO",
    "host_side_external_dns_request_count": "NOT_MEASURED_AND_NOT_CLAIMED",
}
dns["host_address_acquisition"] = host_acq

# R1-PATCH (v14.49 R1-B02): policy maintenance from the observed policy samples
samples = []
try:
    for ln in open(policy_samples, encoding="utf-8"):
        ln = ln.strip()
        if ln:
            samples.append(json.loads(ln))
except OSError:
    samples = []
verified_hashes = [s.get("policy_table_sha256") for s in samples
                   if s.get("verify_ok") is True and isinstance(s.get("policy_table_sha256"), str)]
any_sample_failed = any(s.get("verify_ok") is not True or not isinstance(s.get("policy_table_sha256"), str)
                        for s in samples)
if len(samples) < 2 or len(verified_hashes) < 2 or any_sample_failed:
    pol_status = "POLICY_OBSERVATION_UNAVAILABLE"
    lost_observed = None
elif len(set(verified_hashes)) != 1:
    pol_status = "POLICY_CHANGED_DURING_PROBE"
    lost_observed = True
else:
    pol_status = "POLICY_VERIFIED_BEFORE_AND_AFTER"
    lost_observed = False
policy_maint = {
    "policy_observation_status": pol_status,
    "continuous_policy_monitoring": "CONTINUOUS_POLICY_MONITORING_NOT_VERIFIED",
    "policy_before_sha256": verified_hashes[0] if verified_hashes else None,
    "policy_after_sha256": verified_hashes[-1] if verified_hashes else None,
    "policy_lost_observed": lost_observed,
    "policy_changed_during_probe": (True if pol_status == "POLICY_CHANGED_DURING_PROBE"
                                    else (False if pol_status == "POLICY_VERIFIED_BEFORE_AND_AFTER" else None)),
    "policy_observation_sample_count": len(samples),
    "policy_observation_samples": samples,
}

# R1-PATCH (v14.49 R1-B03): integrated limit accounting + enforcement result
def _i(v):
    try:
        return int(v)
    except Exception:
        return None
conn_used, transfer_used, http_used = _i(conn_used), _i(transfer_used), _i(http_used)
probe_conn_attempts, auto_retries = _i(probe_conn_attempts), _i(auto_retries)
max_conn, max_transfer, max_elapsed, max_http = _i(max_conn), _i(max_transfer), _i(max_elapsed), _i(max_http)
violation = None
if stage == "field-egress":
    if limit_abort:
        violation = limit_abort
    elif (conn_used is None or conn_used > max_conn or transfer_used is None or transfer_used > max_transfer
          or elapsed_used is None or elapsed_used > max_elapsed or http_used is None or http_used > max_http
          or probe_conn_attempts != 1 or auto_retries != 0 or probe.get("limit_exceeded")):
        violation = str(probe.get("limit_exceeded") or "limit_accounting_incomplete")
    limit_enforcement = "ENFORCED_AND_OBSERVED" if violation is None else "LIMIT_EXCEEDED:%s" % violation
else:
    limit_enforcement = "NOT_APPLICABLE_BUILD_STAGE"
limits = {
    "max_connection_attempts": max_conn, "connection_attempts_used": conn_used,
    "probe_connection_attempts": probe_conn_attempts,
    "max_transfer_bytes": max_transfer, "transfer_bytes_used": transfer_used,
    "max_elapsed_seconds": max_elapsed, "elapsed_seconds_used": elapsed_used,
    "max_http_requests": max_http, "http_requests_used": http_used,
    "automatic_retry_count": 0, "automatic_retries_observed": auto_retries,
    "separate_negative_probe_attempts_excluded": _i(sep_neg) or 0,
    "limit_enforcement": limit_enforcement,
    "limit_exceeded": violation,
    "connection_attempt_scope": "APPROVED_DESTINATION_ONLY_SEPARATE_NEGATIVE_CHECK_ATTEMPTS_EXCLUDED",
    "transfer_measurement_scope": "TCP_PAYLOAD_BYTES_RELAYED_BOTH_DIRECTIONS_TLS_HANDSHAKE_AND_HTTP_EXCLUDING_IP_TCP_HEADERS",
    "http_request_scope": "GET_ROOT_ONLY_ONE_CONNECTION_NO_REDIRECT_NO_RETRY",
    "elapsed_scope": "PROBE_STARTED_AT_TO_PROBE_COMPLETED_AT",
    "enforcement_scope": "COUNTED_PROBE_RELAYED_TCP_PAYLOAD_ONLY",
    "vm_nic_total_bytes_scope": "VM_NIC_TOTAL_BYTES_NOT_LIMITED_NOT_MEASURED",
    "reachability_check_scope": "FIRST_TCP_CONNECTIVITY_CHECK_COUNTS_TOWARD_MAX_CONNECTION_ATTEMPTS_ONLY_NO_APPLICATION_PAYLOAD_NOT_COUNTED_IN_TRANSFER_BYTES",
    "transfer_limit_does_not_bound": "VM_NIC_TOTAL_BYTES_IP_TCP_HEADERS_RETRANSMITS_OTHER_UID_TRAFFIC",
}

ev = {
    "schema": "iaas.field_egress_evidence.2",
    "stage": stage,
    "mode": "option-b",
    "execution_id": ev_exec,
    "run_id": ev_run,
    "probe_started_at": ctx.get("probe_started_at"),
    "probe_completed_at": ctx.get("probe_completed_at"),
    "environment_measurement": {"start": start, "end": end},
    "destination": scope,
    "tls_identity": tls,
    "redirect_control": red,
    "dns_scope": dns,
    "host_address_acquisition": host_acq,
    "policy_maintenance": policy_maint,
    "unauthorized_egress": {
        "loopback_blocked_pass": lo_pass == "true",
        "unapproved_blocked_pass": un_pass == "true",
    },
    "limits": limits,
    "probe_observation": probe,
}
tmp = out + ".tmp.%d" % os.getpid()
with open(tmp, "w", encoding="utf-8") as fh:
    json.dump(ev, fh, ensure_ascii=False, sort_keys=True, indent=2)
    fh.write("\n")
os.chmod(tmp, 0o600)
os.replace(tmp, out)
PY

# ---- R1-PATCH (v14.49 R1-B04): close the single-execution state -----------
PROBE_FINISHED=0
finish_probe_state() { # $1 = outcome label
  if (( PROBE_FINISHED == 1 )); then return 0; fi
  PROBE_FINISHED=1
  if [[ "$PROBE_CLAIMED" != "1" || -z "$PROBE_STATE_FILE" ]]; then return 0; fi
  local rep_sha="null"
  if [[ -f "$REPORT" ]]; then rep_sha="$(sha256sum -- "$REPORT" | awk '{print $1}')"; fi
  if [[ -z "$PROBE_FINISH_FILE" ]]; then
    PROBE_FINISH_FILE="$INTAKE_DIR/.probe-finish-${CASE_ID}-$$-${RANDOM:-0}.json"
  fi
  if ! python3 - "$PROBE_FINISH_FILE" "$EGRESS_CTX_JSON" "$CASE_ID" "$1" "$CONN_ATTEMPTS_USED" \
    "$TRANSFER_BYTES_USED" "$HTTP_REQUESTS_USED" "$rep_sha" "$LIMIT_ABORT" <<'PY'
import json, os, sys
(out, ec_path, case_id, outcome, conn_used, transfer_used, http_used, rep_sha, limit_abort) = sys.argv[1:10]
ec = json.load(open(ec_path, encoding="utf-8"))
def i(v):
    try:
        return int(v)
    except Exception:
        return None
doc = {
    "schema": "iaas.probe_execution_finish.1",
    "case_id": case_id,
    "execution_id": ec["execution_id"],
    "egress_decision_id": ec["decision_id"],
    "egress_context_sha256": ec["file_sha256"],
    "outcome": outcome,
    "connection_attempts_used": i(conn_used),
    "transfer_bytes_used": i(transfer_used),
    "http_requests_used": i(http_used),
    "limit_abort": limit_abort or None,
    "report_sha256": None if rep_sha == "null" else rep_sha,
}
try:
    fd = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, sort_keys=True)
except Exception:
    sys.exit(1)
PY
  then
    printf 'probe-finish input could not be written into intake (%s); finish state NOT recorded (PROBE_STARTED remains uncertain)\n' "$INTAKE_DIR" >&2
    return 0
  fi
  set +e
  FIN_OUT="$(sudo -n "$COLLECTOR_BIN" probe-finish "$CASE_ID" "$PROBE_FINISH_FILE" 2>&1)"
  FIN_RC=$?
  set -e
  printf 'probe-finish rc=%s: %s\n' "$FIN_RC" "$FIN_OUT" >&2
  if [[ "$FIN_RC" -ne 0 ]]; then
    printf 'PROBE_FINISH_DURABILITY_UNVERIFIED: finish state not durably confirmed (rc=%s); manual recovery required, technical acceptance must not be finalized\n' "$FIN_RC" >&2
  fi
}
FINISH_OUTCOME="PROBE_COMPLETED_REPORT_GENERATED"
if [[ -n "$LIMIT_ABORT" ]]; then FINISH_OUTCOME="PROBE_ABORTED_LIMIT_EXCEEDED"; fi

# ---------------------------------------------------------------------------
# 6) aggregate (results file by path, never stdin) and write report atomically
# ---------------------------------------------------------------------------
set +e
AGG_OUT="$(run_aggregator "$REPORT" "$RESULTS" "$MODE" "$STAGE" "$EXPECTED_MANIFEST" "-" 0 "$EVIDENCE_OUT" "$WORK/report-context.json" "$ENVIRONMENT_CLASS" "$CASE_ID" "$WORK_ID" "$PACKAGE_ID" 2>&1)"
AGG_RC=$?
set -e
printf '%s\n' "$AGG_OUT"
if [[ "$AGG_RC" -ne 0 ]]; then
  # A scoped non-DART technical PASS preserves the raw FAIL: the aggregator
  # returns non-zero for the raw boundary FAIL. It still wrote the report and
  # we still cross-check it below; any aggregation error does not.
  if ! python3 - "$REPORT" <<'PY'
import json, sys
try:
    d = json.load(open(sys.argv[1], encoding="utf-8"))
except Exception:
    sys.exit(1)
tr = d.get("field_egress_technical_result") or {}
ok = (d.get("aggregation_error") is False and d.get("overall") == "FAIL"
      and tr.get("status") == "PASS_REAL_EGRESS_SCOPE_ONLY"
      and tr.get("production_boundary_accepted") is False
      and tr.get("independent_pass_promoted") is False)
sys.exit(0 if ok else 1)
PY
  then
    if [[ -f "$REPORT" ]] && python3 -c 'import json,sys; sys.exit(0 if json.load(open(sys.argv[1], encoding="utf-8")).get("aggregation_error") else 1)' "$REPORT" 2>/dev/null; then
      finish_probe_state "PROBE_ABORTED_AGGREGATION_FAILED"
    else
      finish_probe_state "$FINISH_OUTCOME"
    fi
    exit "$AGG_RC"
  fi
fi

# verify the report we just wrote cross-checks against the raw results
set +e
VERIFY_OUT="$(run_aggregator "$REPORT" "$RESULTS" "$MODE" "$STAGE" "$EXPECTED_MANIFEST" "-" 1 "$EVIDENCE_OUT" "$WORK/report-context.json" "$ENVIRONMENT_CLASS" "$CASE_ID" "$WORK_ID" "$PACKAGE_ID" 2>&1)"
VERIFY_RC=$?
set -e
printf '%s\n' "$VERIFY_OUT"
if [[ "$VERIFY_RC" -eq 0 ]]; then
  # valid report (cross-check passed): preserve the RAW aggregation rc (a
  # scoped non-DART technical PASS over a raw FAIL still returns non-zero).
  finish_probe_state "$FINISH_OUTCOME"
  exit "$AGG_RC"
fi
# A scoped technical PASS over a raw FAIL report is still a valid report:
# cross-check passed but the raw boundary is FAIL (preserved). Return the raw
# aggregation rc so PASS/FAIL callers keep the raw-boundary semantics.
if [[ "$AGG_RC" -ne 0 ]]; then finish_probe_state "$FINISH_OUTCOME"; exit "$AGG_RC"; fi
finish_probe_state "PROBE_ABORTED_REPORT_CROSSCHECK_FAILED"
exit "$VERIFY_RC"
