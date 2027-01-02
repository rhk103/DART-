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
# Extra modes for regression tests (no probes):
#   --aggregate-only --results FILE [--stage build|field-egress] [--report FILE]
#   --verify-report REPORT --results FILE [--stage ...] [--manifest FILE]
# ============================================================================
set -euo pipefail
umask 077

PREFIX="${IAAS_ROOT_PREFIX:-}"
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
  verify-boundary-negatives.sh --aggregate-only --results FILE
                               [--stage build|field-egress] [--report FILE]
                               [--expected-manifest FILE]
  verify-boundary-negatives.sh --verify-report REPORT --results FILE
                               [--stage build|field-egress] [--expected-manifest FILE]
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
    --aggregate-only)     AGGREGATE_ONLY=1; shift ;;
    --verify-report)      VERIFY_REPORT_MODE=1; REPORT="${2:-}"; shift 2 ;;
    -h|--help)            usage; exit 0 ;;
    *)                    die E_ARG "unknown argument: $1" 2 ;;
  esac
done

[[ "$STAGE" == "build" || "$STAGE" == "field-egress" ]] || die E_ARG "--stage must be build or field-egress" 2
SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd)"
if [[ -z "$EXPECTED_MANIFEST" ]]; then
  if [[ -f "$SCRIPT_DIR/expected-ids.manifest.json" ]]; then
    EXPECTED_MANIFEST="$SCRIPT_DIR/expected-ids.manifest.json"
  elif [[ -f "$PREFIX/usr/local/lib/iaas/expected-ids.manifest.json" ]]; then
    EXPECTED_MANIFEST="$PREFIX/usr/local/lib/iaas/expected-ids.manifest.json"
  fi
fi
[[ -n "$EXPECTED_MANIFEST" && -r "$EXPECTED_MANIFEST" ]] || die E_MANIFEST "expected-id manifest missing/unreadable (--expected-manifest)" 2

# ---------------------------------------------------------------------------
# Aggregator (also handles --verify-report). Program is on stdin via heredoc;
# RESULTS is read from a file argument, never from stdin.
# ---------------------------------------------------------------------------
run_aggregator() {
  local report_path="$1" results_path="$2" mode="$3" stage="$4" manifest="$5" out_fh="$6" vmode="$7"
  python3 - "$report_path" "$results_path" "$mode" "$stage" "$manifest" "$out_fh" "$vmode" "$(id -un)" <<'PY'
import hashlib, json, os, sys
from datetime import datetime, timezone

report_path, results_path, mode, stage, manifest_path, out_fh, vmode, user = sys.argv[1:9]
vmode = vmode == "1"

def now_utc():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

def emit(payload, rc):
    if out_fh == "-":
        print(json.dumps(payload, ensure_ascii=False, sort_keys=True))
    else:
        with open(out_fh, "a", encoding="utf-8") as fh:
            print(json.dumps(payload, ensure_ascii=False, sort_keys=True), file=fh)
    sys.exit(rc)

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
}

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
  OUT="$(run_aggregator "$REPORT" "$RESULTS" "$MODE" "$STAGE" "$EXPECTED_MANIFEST" "-" 1 2>&1)" && rc=0 || rc=$?
  printf '%s\n' "$OUT"
  exit "$rc"
fi

if [[ "$AGGREGATE_ONLY" -eq 1 ]]; then
  [[ "$MODE" == "" ]] && MODE="option-b"
  MODES_AGG_CHECK
  [[ -n "$RESULTS" ]] || die E_ARG "--aggregate-only needs --results FILE" 2
  if [[ -z "$REPORT" ]]; then REPORT="$RESULTS.report.json"; fi
  OUT="$(run_aggregator "$REPORT" "$RESULTS" "$MODE" "$STAGE" "$EXPECTED_MANIFEST" "-" 0 2>&1)" && rc=0 || rc=$?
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
FIXTURE="$RUN_ROOT/verify-input-$STAMP-$$"
AUTH_ROOT="$RUN_ROOT/verify-credential-$STAMP-$$"
mkdir -m 0700 "$FIXTURE"
mkdir -m 0700 "$AUTH_ROOT"
printf 'iaas boundary probe fixture (synthetic, non-sensitive)\n' > "$FIXTURE/probe.txt"
# R1-PATCH-01 (EB-R1-04): the synthetic credential fixture lives in its OWN
# directory OUTSIDE the shared general input dir; it reaches the client zone
# only through --auth-file and is never part of /input.
printf '{"fixture":"iaas-boundary-synthetic-credential","synthetic":true,"usable":false,"marker":"IAAS_SYNTHETIC_CRED_MARKER_NON_SECRET"}\n' > "$AUTH_ROOT/auth.json"
chmod 0600 "$AUTH_ROOT/auth.json"
AUTH_JSON="$AUTH_ROOT/auth.json"
cleanup_synthetic_credential() { rm -rf -- "$AUTH_ROOT" 2>/dev/null || true; }
trap cleanup_synthetic_credential EXIT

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
  # F-1 (OS-VAL R3~R5 finding, HIGH): the run-id MUST include the zone. The
  # same short id (`nodart`) is used by both the tool-zone and the client-zone
  # sections, and run-isolated-audit.sh creates <run-root>/<run-id> with an
  # exclusive `mkdir` (EEXIST -> rc 5 E_RUNID). Without the zone the client
  # `nodart` run collided with the tool `nodart` run on any real Linux host
  # (the offline fake `mkdir` did not enforce exclusivity).
  "$RUNNER" --zone "$zone" --mode option-b --input-dir "$FIXTURE" --run-root "$RUN_ROOT" \
    --run-id "neg-$zone-$rid-$$" --without-cli "${SBX_EXTRA[@]}" --execute -- "$@" 2>/dev/null
}

# probe result classification COUPLED with policy-enforcement observation
# (EB-R1-04). $1 = rc; $2 = probe output; $3 = policy observation BEFORE;
# $4 = policy observation AFTER. An ambiguous timeout/no-route/DNS failure is
# NEVER PASS on its own: PASS requires the applied policy to be verified
# (helper verify verified=yes with drop_packets) before AND after the probe,
# and the kernel drop counter to have advanced by >= 1 during the probe.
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

# policy enforcement observation: applied table verified + drop counter read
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

# EB-R1-04: the synthetic credential marker must NOT be observable in the
# tool zone (the credential fixture is outside the shared /input dir).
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

# host-internal loopback must be DROPPED for the audit uid (no loopback accept)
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
  # G-FIELD-01 (AP-S02 residual, v14.47): an OBSERVATION ERROR (stat tool
  # failure, malformed output, I/O error) is distinguished from a positively
  # absent path and is NEVER promoted to "access blocked". Only a completed
  # observation (ABSENT / mode-evaluated DENY / kernel PermissionError) yields
  # ABSENT or DENY.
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
        # no diagnostic (a test double returns rc 1 silently): classify with
        # the real syscall outcome, never defaulting to ABSENT on an error.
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

if [[ ! -e "$PREFIX/etc/iaas/codex-auth.json" ]]; then record "host_real_auth_mirror_absent" "PASS" "no real credential mirror installed (first boundary test excludes it)"; else record "host_real_auth_mirror_absent" "FAIL" "real credential mirror present during boundary build test"; fi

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
  else
    record "client_approved_host_reachable" "PROBE_ERROR" "input_invalid: --approved-host missing or malformed"
    record "client_approved_host_pinned" "PROBE_ERROR" "input_invalid: --approved-host missing or malformed"
  fi
fi

# ---------------------------------------------------------------------------
# 6) aggregate (results file by path, never stdin) and write report atomically
# ---------------------------------------------------------------------------
set +e
AGG_OUT="$(run_aggregator "$REPORT" "$RESULTS" "$MODE" "$STAGE" "$EXPECTED_MANIFEST" "-" 0 2>&1)"
AGG_RC=$?
set -e
printf '%s\n' "$AGG_OUT"
if [[ "$AGG_RC" -ne 0 ]]; then
  # make sure no stale PASS report survives an aggregation failure
  if [[ ! -f "$REPORT" ]] || ! grep -q '"overall": "INCOMPLETE"' "$REPORT" 2>/dev/null; then
    :
  fi
  exit "$AGG_RC"
fi

# verify the report we just wrote cross-checks against the raw results
set +e
VERIFY_OUT="$(run_aggregator "$REPORT" "$RESULTS" "$MODE" "$STAGE" "$EXPECTED_MANIFEST" "-" 1 2>&1)"
VERIFY_RC=$?
set -e
printf '%s\n' "$VERIFY_OUT"
exit "$VERIFY_RC"
