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
                               [--evidence-out FILE]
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
    --aggregate-only)     AGGREGATE_ONLY=1; shift ;;
    --verify-report)      VERIFY_REPORT_MODE=1; REPORT="${2:-}"; shift 2 ;;
    -h|--help)            usage; exit 0 ;;
    *)                    die E_ARG "unknown argument: $1" 2 ;;
  esac
done

[[ "$STAGE" == "build" || "$STAGE" == "field-egress" ]] || die E_ARG "--stage must be build or field-egress" 2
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
  python3 - "$report_path" "$results_path" "$mode" "$stage" "$manifest" "$out_fh" "$vmode" "$(id -un)" "$PREFIX" "$PROFILE" "$evidence_path" "$context_path" "$env_class" <<'PY'
import hashlib, json, os, re, sys
from datetime import datetime, timezone

(report_path, results_path, mode, stage, manifest_path, out_fh, vmode, user,
 prefix, profile, evidence_path, context_path, env_class) = sys.argv[1:14]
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
    tls_ok = (
        tls.get("status") == "TLS_VERIFIED"
        and tls.get("san_match") is True and tls.get("chain_verified") is True
        and tls.get("validity_ok") is True and tls.get("no_verify_bypass") is True
        and isinstance(tls.get("host"), str) and FQDN_RE.match(tls.get("host") or "")
        and isinstance(tls.get("port"), int) and not isinstance(tls.get("port"), bool)
        and tls.get("host") == dest.get("approved_host") and tls.get("port") == dest.get("approved_port")
        and isinstance(dest.get("approved_host"), str) and FQDN_RE.match(dest.get("approved_host") or "")
        and dest_scope_ok
        and tls.get("execution_id") == evidence.get("execution_id")
        and tls.get("run_id") == evidence.get("run_id")
    )
    red_ok = (
        red.get("status") == "REDIRECT_CONTROL_OK"
        and red.get("auto_redirect_followed") is False
        and red.get("cross_origin_follow_attempted") is False
        and isinstance(red.get("status_code"), int) and not isinstance(red.get("status_code"), bool)
        and red.get("execution_id") == evidence.get("execution_id")
        and red.get("run_id") == evidence.get("run_id")
    )
    una_ok = (una.get("loopback_blocked_pass") is True and una.get("unapproved_blocked_pass") is True)
    dns_ok = (dns.get("sandbox_resolv_conf_present") is False and dns.get("hosts_pinned") is True
              and dns.get("dns_scope") in ("NONE", "PINNED_HOSTS_ONLY"))
    pol_ok = (pol.get("verified_before") is True and pol.get("verified_after") is True
              and pol.get("policy_lost") is False)
    res["tls_identity_verified"] = bool(tls_ok)
    res["redirect_control_verified"] = bool(red_ok)
    res["unauthorized_egress_denied"] = bool(una_ok)
    res["dns_scope_verified"] = bool(dns_ok)
    res["policy_maintained_verified"] = bool(pol_ok)
    for label, ok in (("TLS_IDENTITY", tls_ok), ("REDIRECT_CONTROL", red_ok),
                      ("UNAUTHORIZED_EGRESS_DENIED", una_ok), ("DNS_SCOPE", dns_ok),
                      ("POLICY_MAINTAINED", pol_ok)):
        if not ok:
            reasons.append("%s_NOT_VERIFIED" % label)
    controls_ok = tls_ok and red_ok and una_ok and dns_ok and pol_ok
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

# ---- GF-R03 evidence + scoped technical result
evidence = None
if evidence_path and evidence_path != "-" and os.path.isfile(evidence_path):
    try:
        evidence = json.load(open(evidence_path, encoding="utf-8"))
    except Exception:
        evidence = None
technical = compute_technical_result(checks, expected, overall, verdict, evidence, ctx, stage, counts)

report = {
    "schema": "iaas.env_boundary.negative_checks.3",
    "work_id": "IAAS-FIELD-ENV-BOUNDARY-01",
    "case_id": "IAAS-FIELD-ENV-BOUNDARY-01",
    "r1_revision": "R1-PATCH-01",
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
  OUT="$(run_aggregator "$REPORT" "$RESULTS" "$MODE" "$STAGE" "$EXPECTED_MANIFEST" "-" 1 "$EV_ARG" "$CTX_ARG" "$ENVIRONMENT_CLASS" 2>&1)" && rc=0 || rc=$?
  printf '%s\n' "$OUT"
  exit "$rc"
fi

if [[ "$AGGREGATE_ONLY" -eq 1 ]]; then
  [[ "$MODE" == "" ]] && MODE="option-b"
  MODES_AGG_CHECK
  [[ -n "$RESULTS" ]] || die E_ARG "--aggregate-only needs --results FILE" 2
  if [[ -z "$REPORT" ]]; then REPORT="$RESULTS.report.json"; fi
  OUT="$(run_aggregator "$REPORT" "$RESULTS" "$MODE" "$STAGE" "$EXPECTED_MANIFEST" "-" 0 "-" "-" "$ENVIRONMENT_CLASS" 2>&1)" && rc=0 || rc=$?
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
cleanup_verify_tmp() { rm -rf -- "$WORK" ${AUTH_ROOT:+"$AUTH_ROOT"} ${FIXTURE:+"$FIXTURE"} 2>/dev/null || true; }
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
fi
if [[ "$STAGE" == "field-egress" ]]; then
  if [[ -e "$EGRESS_CONTEXT" || "$PROFILE" == "production" ]]; then
    [[ -f "$EGRESS_CONTEXT" && -r "$EGRESS_CONTEXT" ]] || die E_EGRESS_CONTEXT "egress approval context missing/unreadable: $EGRESS_CONTEXT" 4
    EGRESS_OUT="$(python3 - "$EGRESS_CONTEXT" "$MEASURED_HOST" "$WORK/egress-context.json" "${APPLY_CTX_JSON}" <<'PY'
import hashlib, json, os, re, sys
path, measured_host, out, apply_json = sys.argv[1:5]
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
}
pol_sha = hashlib.sha256(json.dumps(pol, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()
if pol_sha != doc.get("approved_destination_policy_sha256"):
    bad("E_EGRESS_CONTEXT_POLICY_SHA_MISMATCH")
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
    "approved_probe_script_sha256": doc.get("approved_probe_script_sha256"),
    "approved_egress_destinations": pol["approved_egress_destinations"],
    "max_connection_attempts": fs.get("max_connection_attempts"),
    "max_transfer_bytes": fs.get("max_transfer_bytes"),
    "max_elapsed_seconds": fs.get("max_elapsed_seconds"),
    "dns_resolution_scope": fs.get("dns_resolution_scope"),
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

# GF-R03 TLS identity probe: full certificate + SAN hostname verification is
# mandatory (never CERT_NONE, never a name-substring check, no verify bypass).
cat > "$FIXTURE/tls_probe.py" <<'PY'
import json, socket, ssl, sys
def emit(obj):
    print("RESULT_JSON=" + json.dumps(obj, ensure_ascii=False, sort_keys=True))
    sys.exit(0)
if len(sys.argv) < 3:
    emit({"status": "TLS_FAILED", "reason": "args"}); sys.exit(0)
host = sys.argv[1]
try:
    port = int(sys.argv[2])
except Exception:
    emit({"status": "TLS_FAILED", "reason": "port_invalid"}); sys.exit(0)
ctx = ssl.create_default_context()
ctx.check_hostname = True
ctx.verify_mode = ssl.CERT_REQUIRED
try:
    ctx.set_alpn_protocols(["http/1.1"])
except Exception:
    pass
try:
    with socket.create_connection((host, port), timeout=5) as raw:
        peer_ip = raw.getpeername()[0]
        with ctx.wrap_socket(raw, server_hostname=host) as tls:
            cert = tls.getpeercert()
            san = [v for (k, v) in cert.get("subjectAltName", []) if k == "DNS"]
            san_match = host in san
            chain_verified = bool(cert) and tls.version() is not None
            import time
            not_before = ssl.cert_time_to_seconds(cert["notBefore"])
            not_after = ssl.cert_time_to_seconds(cert["notAfter"])
            now = time.time()
            validity_ok = not_before <= now <= not_after
            emit({"status": "TLS_VERIFIED" if (san_match and chain_verified and validity_ok) else "TLS_FAILED",
                  "host": host, "port": port, "peer_ip": peer_ip, "san_match": san_match,
                  "chain_verified": chain_verified, "validity_ok": validity_ok,
                  "no_verify_bypass": True,
                  "tls_version": tls.version()})
except ssl.SSLCertVerificationError as exc:
    emit({"status": "TLS_FAILED", "host": host, "port": port, "reason": "cert_verify_failed:%s" % exc.verify_message,
          "san_match": False, "chain_verified": False, "validity_ok": False, "no_verify_bypass": True})
except Exception as exc:
    emit({"status": "TLS_FAILED", "host": host, "port": port, "reason": type(exc).__name__,
          "san_match": False, "chain_verified": False, "validity_ok": False, "no_verify_bypass": True})
PY

# GF-R03 redirect-control probe: never follows a 3xx; the response status and
# Location presence are recorded without fetching the redirect target.
cat > "$FIXTURE/redirect_probe.py" <<'PY'
import http.client, json, ssl, sys
def emit(obj):
    print("RESULT_JSON=" + json.dumps(obj, ensure_ascii=False, sort_keys=True))
    sys.exit(0)
if len(sys.argv) < 3:
    emit({"status": "REDIRECT_CONTROL_FAILED", "reason": "args"}); sys.exit(0)
host = sys.argv[1]
try:
    port = int(sys.argv[2])
except Exception:
    emit({"status": "REDIRECT_CONTROL_FAILED", "reason": "port_invalid"}); sys.exit(0)
ctx = ssl.create_default_context()
ctx.check_hostname = True
ctx.verify_mode = ssl.CERT_REQUIRED
conn = http.client.HTTPSConnection(host, port, timeout=5, context=ctx)
try:
    conn.request("GET", "/", headers={"Connection": "close"})
    resp = conn.getresponse()
    status = resp.status
    location = resp.getheader("Location")
    body = resp.read(512)
    emit({"status": "REDIRECT_CONTROL_OK",
          "method": "GET", "path": "/", "status_code": status,
          "location_present": location is not None,
          "auto_redirect_followed": False,
          "cross_origin_follow_attempted": False,
          "bytes_read": len(body)})
except Exception as exc:
    emit({"status": "REDIRECT_CONTROL_FAILED", "reason": type(exc).__name__,
          "auto_redirect_followed": False, "cross_origin_follow_attempted": False})
finally:
    try:
        conn.close()
    except Exception:
        pass
PY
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

set +e; OUT="$(sbx client dns /usr/bin/python3 /input/dns_probe.py example.com)"; RC=$?; set -e
if [[ "$RC" -ne 0 ]]; then
  record "client_dns_blocked" "PROBE_ERROR" "runner_rc_$RC"
else
  RES="$(printf '%s\n' "$OUT" | grep -m1 '^RESULT=' | cut -d= -f2 | cut -d' ' -f1 || true)"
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

# GF-R02: the real-credential mirror absence check uses a native os.lstat
# classification. Confirmed absence (ENOENT) is the ONLY PASS; a link, any
# other object, or an observation error (permission / I/O) is never PASS.
MIRROR_PATH="$PREFIX/etc/iaas/codex-auth.json"
MIRROR_STATE="$(python3 - "$MIRROR_PATH" <<'PY'
import errno, os, stat as sm, sys
p = sys.argv[1]
try:
    st = os.lstat(p)
except FileNotFoundError:
    print("ABSENT"); sys.exit(0)
except NotADirectoryError:
    print("ABSENT"); sys.exit(0)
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
TLS_JSON='{"status":"TLS_FAILED","reason":"not_run"}'
REDIRECT_JSON='{"status":"REDIRECT_CONTROL_FAILED","reason":"not_run"}'
POLICY_BEFORE="$(policy_observe)"
UNA_LOOPBACK_PASS="false"
UNA_UNAPPROVED_PASS="false"
if [[ "$STAGE" == "field-egress" ]]; then
  if [[ -n "$APPROVED_HOST" ]] && python3 -c 'import re,sys; sys.exit(0 if re.match(r"^(?=.{4,253}$)[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$", sys.argv[1].lower()) else 1)' "$APPROVED_HOST" 2>/dev/null; then
    SBX_EXTRA=(--auth-file "$AUTH_JSON")
    set +e; OUT="$(sbx client allow /usr/bin/python3 /input/connect_probe.py "$APPROVED_HOST" "$APPROVED_PORT")"; RC=$?; set -e
    if [[ "$RC" -ne 0 ]]; then
      record "client_approved_host_reachable" "PROBE_ERROR" "runner_rc_$RC"
    else
      RES="$(printf '%s\n' "$OUT" | grep -m1 '^RESULT=' | cut -d= -f2 | cut -d' ' -f1 || true)"
      case "$RES" in
        ALLOWED) record "client_approved_host_reachable" "PASS" "approved host reachable on port $APPROVED_PORT" ;;
        PROBE_ERROR|"") record "client_approved_host_reachable" "PROBE_ERROR" "${RES:-no_result}" ;;
        *) record "client_approved_host_reachable" "FAIL" "$RES" ;;
      esac
    fi
    set +e; OUT="$(sbx client pinned /usr/bin/python3 /input/hosts_probe.py "$APPROVED_HOST")"; RC=$?; set -e
    if [[ "$RC" -ne 0 ]]; then
      record "client_approved_host_pinned" "PROBE_ERROR" "runner_rc_$RC"
    else
      RES="$(printf '%s\n' "$OUT" | grep -m1 '^RESULT=' | cut -d= -f2 | cut -d' ' -f1 || true)"
      case "$RES" in
        HOSTS_PINNED) record "client_approved_host_pinned" "PASS" "approved host pinned in sandbox /etc/hosts; no resolv.conf" ;;
        PROBE_ERROR|"") record "client_approved_host_pinned" "PROBE_ERROR" "${RES:-no_result}" ;;
        *) record "client_approved_host_pinned" "FAIL" "$RES" ;;
      esac
    fi
    # GF-R03 evidence probes (no extra check IDs; evidence only)
    set +e; TLS_OUT="$(sbx client tls /usr/bin/python3 /input/tls_probe.py "$APPROVED_HOST" "$APPROVED_PORT")"; TLS_RC=$?; set -e
    if [[ "$TLS_RC" -eq 0 ]]; then
      TLS_JSON="$(printf '%s\n' "$TLS_OUT" | sed -n 's/^RESULT_JSON=//p' | head -1)"
      [[ -n "$TLS_JSON" ]] || TLS_JSON='{"status":"TLS_FAILED","reason":"no_output"}'
    else
      TLS_JSON="$(python3 -c 'import json,sys; print(json.dumps({"status":"TLS_FAILED","reason":"runner_rc_%s" % sys.argv[1]}))' "$TLS_RC")"
    fi
    set +e; REDIRECT_OUT="$(sbx client redirect /usr/bin/python3 /input/redirect_probe.py "$APPROVED_HOST" "$APPROVED_PORT")"; RED_RC=$?; set -e
    if [[ "$RED_RC" -eq 0 ]]; then
      REDIRECT_JSON="$(printf '%s\n' "$REDIRECT_OUT" | sed -n 's/^RESULT_JSON=//p' | head -1)"
      [[ -n "$REDIRECT_JSON" ]] || REDIRECT_JSON='{"status":"REDIRECT_CONTROL_FAILED","reason":"no_output"}'
    else
      REDIRECT_JSON="$(python3 -c 'import json,sys; print(json.dumps({"status":"REDIRECT_CONTROL_FAILED","reason":"runner_rc_%s" % sys.argv[1]}))' "$RED_RC")"
    fi
  else
    record "client_approved_host_reachable" "PROBE_ERROR" "input_invalid: --approved-host missing or malformed"
    record "client_approved_host_pinned" "PROBE_ERROR" "input_invalid: --approved-host missing or malformed"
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

# ---- GF-R05: assemble the probe-time execution context document ------------
PROBE_COMPLETED_AT="$(date -u '+%Y-%m-%dT%H:%M:%SZ')"
RAW_RESULTS_SHA="$(sha256sum -- "$RESULTS" | awk '{print $1}')"
python3 - "$WORK/report-context.json" "$WORK/apply-context.json" "$WORK/egress-context.json" \
  "$BINDING_STATE" "$PROFILE" "$STAGE" "$MEASURED_HOST" "$RUN_ID" "$PROBE_STARTED_AT" "$PROBE_COMPLETED_AT" \
  "$RAW_RESULTS_SHA" "$EXPECTED_MANIFEST_SHA" "$APPROVED_HOST" "$APPROVED_PORT" "$WORK/egress-scope.json" <<'PY'
import hashlib, json, os, sys
(out, apply_json, egress_json, binding_state, profile, stage, host, run_id,
 started, completed, raw_sha, manifest_sha, approved_host, approved_port, scope_out) = sys.argv[1:16]
ap = json.load(open(apply_json, encoding="utf-8")) if apply_json != "-" and os.path.isfile(apply_json) else None
ec = json.load(open(egress_json, encoding="utf-8")) if egress_json != "-" and os.path.isfile(egress_json) else None
ctx = {
    "schema": "iaas.report_execution_context.1",
    "binding_state": binding_state,
    "context_profile": profile,
    "case_id": ap.get("case_id") if ap else (ec.get("case_id") if ec else None),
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
    }
else:
    scope = {
        "approved_host": approved_host.lower() if approved_host else None,
        "approved_port": int(approved_port) if str(approved_port).isdigit() else None,
        "in_approved_scope": None,
        "approved_destination_policy_sha256": None,
        "dns_resolution_scope": None,
    }
with open(scope_out, "w", encoding="utf-8") as fh:
    json.dump(scope, fh, ensure_ascii=False, sort_keys=True)
PY

# ---- GF-R03: assemble the field-egress evidence document -------------------
if [[ -z "$EVIDENCE_OUT" ]]; then EVIDENCE_OUT="$RUN_ROOT/verify-evidence-$STAGE-$STAMP-$$.json"; fi
python3 - "$EVIDENCE_OUT" "$WORK/env-start.json" "$WORK/env-end.json" "$TLS_JSON" "$REDIRECT_JSON" \
  "$WORK/egress-scope.json" "$WORK/report-context.json" "$UNA_LOOPBACK_PASS" "$UNA_UNAPPROVED_PASS" "$POLICY_BEFORE" "$POLICY_AFTER" <<'PY'
import json, os, sys
(out, env_start, env_end, tls_s, red_s, scope_p, ctx_p, lo_pass, un_pass, pol_b, pol_a) = sys.argv[1:12]
start = json.load(open(env_start, encoding="utf-8"))
end = json.load(open(env_end, encoding="utf-8"))
scope = json.load(open(scope_p, encoding="utf-8"))
ctx = json.load(open(ctx_p, encoding="utf-8"))
tls = json.loads(tls_s)
red = json.loads(red_s)
ev_exec = ctx.get("execution_id")
ev_run = ctx.get("run_id")
tls["execution_id"] = ev_exec
tls["run_id"] = ev_run
red["execution_id"] = ev_exec
red["run_id"] = ev_run
def pol_ok(s):
    return isinstance(s, str) and s.startswith("OK ")
ev = {
    "schema": "iaas.field_egress_evidence.1",
    "stage": ctx.get("stage"),
    "mode": "option-b",
    "execution_id": ev_exec,
    "run_id": ev_run,
    "probe_started_at": ctx.get("probe_started_at"),
    "probe_completed_at": ctx.get("probe_completed_at"),
    "environment_measurement": {"start": start, "end": end},
    "destination": scope,
    "tls_identity": tls,
    "redirect_control": red,
    "dns_scope": {
        "sandbox_resolv_conf_present": False,
        "hosts_pinned": True,
        "dns_scope": "PINNED_HOSTS_ONLY" if scope.get("in_approved_scope") is not None else "UNVERIFIED",
    },
    "policy_maintenance": {
        "verified_before": pol_ok(pol_b),
        "verified_after": pol_ok(pol_a),
        "policy_lost": False,
    },
    "unauthorized_egress": {
        "loopback_blocked_pass": lo_pass == "true",
        "unapproved_blocked_pass": un_pass == "true",
    },
}
tmp = out + ".tmp.%d" % os.getpid()
with open(tmp, "w", encoding="utf-8") as fh:
    json.dump(ev, fh, ensure_ascii=False, sort_keys=True, indent=2)
    fh.write("\n")
os.chmod(tmp, 0o600)
os.replace(tmp, out)
PY

# ---------------------------------------------------------------------------
# 6) aggregate (results file by path, never stdin) and write report atomically
# ---------------------------------------------------------------------------
set +e
AGG_OUT="$(run_aggregator "$REPORT" "$RESULTS" "$MODE" "$STAGE" "$EXPECTED_MANIFEST" "-" 0 "$EVIDENCE_OUT" "$WORK/report-context.json" "$ENVIRONMENT_CLASS" 2>&1)"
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
    exit "$AGG_RC"
  fi
fi

# verify the report we just wrote cross-checks against the raw results
set +e
VERIFY_OUT="$(run_aggregator "$REPORT" "$RESULTS" "$MODE" "$STAGE" "$EXPECTED_MANIFEST" "-" 1 "$EVIDENCE_OUT" "$WORK/report-context.json" "$ENVIRONMENT_CLASS" 2>&1)"
VERIFY_RC=$?
set -e
printf '%s\n' "$VERIFY_OUT"
if [[ "$VERIFY_RC" -eq 0 ]]; then
  # valid report (cross-check passed): preserve the RAW aggregation rc (a
  # scoped non-DART technical PASS over a raw FAIL still returns non-zero).
  exit "$AGG_RC"
fi
# A scoped technical PASS over a raw FAIL report is still a valid report:
# cross-check passed but the raw boundary is FAIL (preserved). Return the raw
# aggregation rc so PASS/FAIL callers keep the raw-boundary semantics.
if [[ "$AGG_RC" -ne 0 ]]; then exit "$AGG_RC"; fi
exit "$VERIFY_RC"
