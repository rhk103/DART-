#!/usr/bin/env python3
"""EB-N01 (R1-A): result integrity / false-PASS prevention."""
from __future__ import annotations

import json
import os
import subprocess
import sys

from harness import SCRIPTS, BLOCKED_V4, APPROVED_HOST, Env, TEST_MANIFEST_SHA

VERIFY = os.path.join(SCRIPTS, "verify-boundary-negatives.sh")
MANIFEST = os.path.join(SCRIPTS, "expected-ids.manifest.json")


def manifest_ids(stage="build"):
    m = json.load(open(MANIFEST, encoding="utf-8"))
    return list(m["sets"]["option-b|" + stage])


def write_results(path, items):
    with open(path, "w", encoding="utf-8") as fh:
        for it in items:
            if isinstance(it, str):
                fh.write(it + "\n")
            else:
                fh.write(json.dumps(it, ensure_ascii=False) + "\n")
    return path


def good_items(stage="build"):
    return [{"id": i, "status": "PASS", "detail": "synthetic"} for i in manifest_ids(stage)]


def aggregate(h, results, stage="build", report=None, who="opc", env=None):
    report = report or results + ".report.json"
    r = h.run(["bash", VERIFY, "--aggregate-only", "--results", results, "--stage", stage,
               "--report", report, "--expected-manifest", MANIFEST], who=who, env=env)
    rep = None
    if os.path.exists(report):
        rep = json.load(open(report, encoding="utf-8"))
    return r, rep, report


def verify_report(h, report, results, stage="build"):
    return h.run(["bash", VERIFY, "--verify-report", report, "--results", results, "--stage", stage,
                  "--expected-manifest", MANIFEST], who="opc")


def run_full(h, stage="build", extra=None, env=None, report=None):
    h.install_boundary_state()
    report = report or os.path.join(h.root, "report.json")
    args = ["bash", VERIFY, "--mode", "option-b", "--stage", stage, "--run-root", h.run_root,
            "--input-dir", h.input_dir, "--runner", h.runner, "--expected-manifest", MANIFEST,
            "--report", report, "--blocked-probe-ip", BLOCKED_V4]
    if stage == "field-egress":
        args += ["--approved-host", APPROVED_HOST]
    if extra:
        args += extra
    r = h.run(args, who="iaas-audit", env=env)
    rep = json.load(open(report, encoding="utf-8")) if os.path.exists(report) else None
    return r, rep, report


def _checks(rep):
    return {c["id"]: c for c in rep["checks"]}


# ---------------------------------------------------------------------------
# pre-fix counterexamples (baseline 241c8b02 code paths)
# ---------------------------------------------------------------------------
def prefix_baseline_stdin_collision_false_pass(h):
    """Reproduce the baseline aggregation block verbatim: the RESULTS array is
    piped into stdin while the Python program is ALSO on stdin (heredoc), so
    `checks` is empty and overall becomes PASS even though a FAIL was recorded."""
    report = os.path.join(h.root, "baseline.json")
    # exact construction of baseline lines 269-298 (pipe + heredoc on stdin)
    cmd = r'''
RESULTS=("tool_net_loopback_only|PASS|ok" "client_unapproved_egress_blocked|FAIL|allowed")
REPORT="$1"
printf '%s\n' "${RESULTS[@]}" | python3 - "$REPORT" <<'PY'
import json, sys
report = sys.argv[1]
checks = []
for line in sys.stdin:
    line = line.rstrip("\n")
    if not line:
        continue
    cid, status, detail = (line.split("|", 2) + ["", ""])[:3]
    checks.append({"id": cid, "status": status, "detail": detail})
counts = {"PASS": 0, "FAIL": 0, "SKIP": 0}
for c in checks:
    counts[c["status"]] = counts.get(c["status"], 0) + 1
overall = "PASS" if counts.get("FAIL", 0) == 0 else "FAIL"
doc = {"overall": overall, "counts": counts, "checks": checks}
json.dump(doc, open(report, "w"))
print(json.dumps({"overall": overall, "counts": counts}))
sys.exit(0 if overall == "PASS" else 1)
PY
'''
    r = subprocess.run(["bash", "-c", cmd, "baseline", report], text=True, capture_output=True)
    doc = json.load(open(report))
    assert doc["checks"] == [], "baseline counterexample did not reproduce empty checks: %r" % doc
    assert doc["overall"] == "PASS", "baseline counterexample did not reproduce false PASS: %r" % doc
    assert r.returncode == 0
    return "baseline pipe+heredoc: FAIL in RESULTS dropped -> checks=[] -> overall=PASS (false PASS reproduced)"


def prefix_baseline_skip_promoted_to_pass(h):
    """Baseline overall = PASS iff FAIL==0: SKIP of a mandatory check is PASS."""
    counts = {"PASS": 5, "FAIL": 0, "SKIP": 4}
    overall = "PASS" if counts.get("FAIL", 0) == 0 else "FAIL"
    assert overall == "PASS"
    return "baseline overall = (FAIL==0): 4 mandatory SKIPs still yield PASS (reproduced)"


def prefix_baseline_probe_exception_as_blocked(h):
    """Baseline connect_probe caught every Exception and printed CONNECT_BLOCKED,
    so an invalid host input or program error looked like a firewall block."""
    probe = r'''
import socket, sys
host = sys.argv[1]
port = int(sys.argv[2]) if len(sys.argv) > 2 else 443
fam = socket.AF_INET6 if ":" in host else socket.AF_INET
s = socket.socket(fam, socket.SOCK_STREAM)
s.settimeout(0.2)
try:
    s.connect((host, port))
except Exception:
    print("CONNECT_BLOCKED")
    sys.exit(0)
print("CONNECT_ALLOWED")
sys.exit(1)
'''
    r = subprocess.run([sys.executable, "-c", probe, "not a valid host !!", "443"], text=True, capture_output=True)
    assert "CONNECT_BLOCKED" in r.stdout and r.returncode == 0, r.stdout + r.stderr
    return "baseline probe on malformed host prints CONNECT_BLOCKED rc=0 (probe error indistinguishable from deny)"


# ---------------------------------------------------------------------------
# post-fix positive paths
# ---------------------------------------------------------------------------
def build_stage_full_pass(h):
    r, rep, report = run_full(h, "build")
    assert r.returncode == 0, (r.stdout[-400:], r.stderr[-400:])
    assert rep["overall"] == "PASS" and rep["verdict"] == "OFFLINE_BOUNDARY_TEST_PASS", rep["verdict"]
    # R1-PATCH-01 (EB-R1-04): expected-ID manifest adds
    # tool_synthetic_auth_not_visible -> build stage is 24 checks.
    assert rep["counts"] == {"expected": 24, "actual": 24, "PASS": 24, "FAIL": 0, "SKIP": 0, "PROBE_ERROR": 0, "INCOMPLETE": 0}, rep["counts"]
    assert rep["evidence_complete"] is True and rep["aggregation_error"] is False
    # cross-check line printed after aggregation
    last = json.loads(r.stdout.strip().splitlines()[-1])
    assert last["ok"] is True and last["mismatches"] == []
    return "24/24 PASS, verdict OFFLINE_BOUNDARY_TEST_PASS, report cross-check ok"


def field_stage_full_pass(h):
    h.install_boundary_state(allowlist_text=APPROVED_HOST + "\n")
    r0 = h.run(["sudo", "-n", h.egress_helper, "refresh"], who="iaas-audit")
    assert r0.returncode == 0, r0.stderr
    report = os.path.join(h.root, "report-field.json")
    r = h.run(["bash", VERIFY, "--mode", "option-b", "--stage", "field-egress", "--run-root", h.run_root,
               "--input-dir", h.input_dir, "--runner", h.runner, "--expected-manifest", MANIFEST,
               "--report", report, "--blocked-probe-ip", BLOCKED_V4, "--approved-host", APPROVED_HOST],
              who="iaas-audit")
    rep = json.load(open(report, encoding="utf-8"))
    assert r.returncode == 0, (r.stdout[-400:], r.stderr[-400:])
    assert rep["overall"] == "PASS" and rep["verdict"] == "FIELD_EGRESS_VERIFIED"
    assert rep["counts"]["expected"] == 26 and rep["counts"]["actual"] == 26
    return "field-egress 26/26 PASS, verdict FIELD_EGRESS_VERIFIED (separate from build verdict)"


# ---------------------------------------------------------------------------
# aggregator contract tests
# ---------------------------------------------------------------------------
def aggregator_empty_results_incomplete(h):
    res = write_results(os.path.join(h.root, "r.ndjson"), [])
    r, rep, _ = aggregate(h, res)
    assert r.returncode == 1
    assert rep["overall"] == "INCOMPLETE" and rep["evidence_complete"] is False
    assert rep["integrity"]["results_empty"] is True
    return "empty results => INCOMPLETE (never PASS)"


def aggregator_single_fail_fails(h):
    items = good_items()
    items[3]["status"] = "FAIL"
    res = write_results(os.path.join(h.root, "r.ndjson"), items)
    r, rep, _ = aggregate(h, res)
    assert r.returncode == 1 and rep["overall"] == "FAIL" and rep["counts"]["FAIL"] == 1
    return "1 FAIL => FAIL"


def aggregator_all_fail_fails(h):
    items = [dict(i, status="FAIL") for i in good_items()]
    res = write_results(os.path.join(h.root, "r.ndjson"), items)
    r, rep, _ = aggregate(h, res)
    assert r.returncode == 1 and rep["overall"] == "FAIL" and rep["counts"]["FAIL"] == 24
    return "all FAIL => FAIL"


def aggregator_missing_id_incomplete(h):
    items = good_items()
    items = [i for i in items if i["id"] != "tool_no_sudo_escalation"]
    res = write_results(os.path.join(h.root, "r.ndjson"), items)
    r, rep, _ = aggregate(h, res)
    assert r.returncode == 1 and rep["overall"] == "INCOMPLETE"
    assert rep["integrity"]["missing_count"] == 1
    assert rep["integrity"]["missing_ids"] == ["tool_no_sudo_escalation"]
    assert rep["integrity"]["count_mismatch"] is True
    return "missing required ID => INCOMPLETE with missing_ids reported"


def aggregator_duplicate_id_incomplete(h):
    items = good_items()
    items[2] = {"id": items[0]["id"], "status": "PASS", "detail": "duplicate of first id"}
    res = write_results(os.path.join(h.root, "r.ndjson"), items)
    r, rep, _ = aggregate(h, res)
    assert r.returncode == 1 and rep["overall"] == "INCOMPLETE"
    assert rep["integrity"]["duplicate_count"] == 1
    assert rep["integrity"]["duplicate_ids"] == [items[0]["id"]]
    return "duplicate ID => INCOMPLETE (duplicate_ids reported)"


def aggregator_unexpected_id_fail(h):
    items = good_items() + [{"id": "extra_unexpected_check", "status": "PASS", "detail": "x"}]
    res = write_results(os.path.join(h.root, "r.ndjson"), items)
    r, rep, _ = aggregate(h, res)
    assert r.returncode == 1 and rep["overall"] == "FAIL"
    assert rep["integrity"]["unexpected_count"] == 1
    return "unexpected ID => FAIL (not silently ignored)"


def aggregator_required_skip_incomplete(h):
    items = good_items()
    items[5]["status"] = "SKIP"
    res = write_results(os.path.join(h.root, "r.ndjson"), items)
    r, rep, _ = aggregate(h, res)
    assert r.returncode == 1 and rep["overall"] == "INCOMPLETE"
    assert rep["integrity"]["required_skip_count"] == 1
    return "mandatory SKIP => INCOMPLETE"


def aggregator_unknown_status_fail(h):
    items = good_items()
    items[0]["status"] = "WARN"
    res = write_results(os.path.join(h.root, "r.ndjson"), items)
    r, rep, _ = aggregate(h, res)
    assert r.returncode == 1 and rep["overall"] != "PASS" and rep["verdict"] != "OFFLINE_BOUNDARY_TEST_PASS"
    assert rep["integrity"]["unknown_status_count"] == 1
    return "unknown status => FAIL/unknown_status_count=1"


def aggregator_probe_error_incomplete(h):
    items = good_items()
    items[10]["status"] = "PROBE_ERROR"
    res = write_results(os.path.join(h.root, "r.ndjson"), items)
    r, rep, _ = aggregate(h, res)
    assert r.returncode == 1 and rep["overall"] == "INCOMPLETE"
    assert rep["integrity"]["probe_error_count"] == 1
    return "PROBE_ERROR is never PASS (INCOMPLETE)"


def aggregator_aggregation_error_no_pass_and_stale_replaced(h):
    res = write_results(os.path.join(h.root, "r.ndjson"), good_items())
    r, rep, report = aggregate(h, res)
    assert r.returncode == 0 and rep["overall"] == "PASS"
    # corrupt a results line -> aggregation error; report must become INCOMPLETE
    with open(res, "a", encoding="utf-8") as fh:
        fh.write("{not-json\n")
    r2, rep2, _ = aggregate(h, res, report=report)
    assert r2.returncode == 1
    assert rep2["overall"] == "INCOMPLETE" and rep2["aggregation_error"] is True
    assert rep2["verdict"] != "OFFLINE_BOUNDARY_TEST_PASS"
    return "corrupt results line => aggregation_error, stale PASS report replaced by INCOMPLETE"


def aggregator_missing_results_file(h):
    r, rep, report = aggregate(h, os.path.join(h.root, "does-not-exist.ndjson"))
    assert r.returncode == 1
    assert rep is not None and rep["overall"] == "INCOMPLETE" and rep["integrity"]["results_missing"] is True
    assert rep["aggregation_error"] is True
    return "missing results file => INCOMPLETE report written + aggregation_error"


def verify_report_mismatch_detected(h):
    res = write_results(os.path.join(h.root, "r.ndjson"), good_items())
    r, rep, report = aggregate(h, res)
    assert r.returncode == 0
    ok = verify_report(h, report, res)
    assert ok.returncode == 0, ok.stdout
    # tamper the raw results after the report was produced
    items = good_items()
    items[0]["status"] = "FAIL"
    write_results(res, items)
    bad = verify_report(h, report, res)
    assert bad.returncode == 1
    out = json.loads(bad.stdout.strip().splitlines()[-1])
    assert out["ok"] is False and "REPORT_RESULTS_MISMATCH" in out["reason_codes"]
    assert "REPORT_RESULTS_SHA_MISMATCH" in out["mismatches"]
    return "report vs raw results mismatch detected (REPORT_RESULTS_SHA_MISMATCH)"


# ---------------------------------------------------------------------------
# probe classification / runtime failure modes through the real verifier
# ---------------------------------------------------------------------------
def probe_execution_error_vs_policy_denial(h):
    # loopback scenario: drop -> PASS; allowed -> FAIL; refused -> FAIL; error -> PROBE_ERROR
    outcomes = {}
    for scen, expect in (("drop", "PASS"), ("allowed", "FAIL"), ("refused", "FAIL"), ("error", "PROBE_ERROR")):
        root = os.path.join(h.root, "s_" + scen)
        hh = Env(root)
        r, rep, _ = run_full(hh, "build", env={"TEST_BWRAP_LOOPBACK": scen})
        got = _checks(rep)["client_host_loopback_blocked"]["status"]
        assert got == expect, (scen, got, expect)
        outcomes[scen] = got
    return "loopback probe classification: " + json.dumps(outcomes)


def blocked_probe_classification(h):
    # blocked target: allowed -> FAIL, error -> PROBE_ERROR, drop -> PASS
    res = {}
    for scen, expect in (("allowed", "FAIL"), ("error", "PROBE_ERROR"), ("drop", "PASS")):
        hh = Env(os.path.join(h.root, "b_" + scen))
        r, rep, _ = run_full(hh, "build", env={"TEST_BWRAP_BLOCKED": scen})
        got = _checks(rep)["client_unapproved_egress_blocked"]["status"]
        assert got == expect, (scen, got, expect)
        res[scen] = got
    return "blocked-egress probe classification: " + json.dumps(res)


def invalid_blocked_probe_ip_is_probe_error(h):
    h.install_boundary_state()
    report = os.path.join(h.root, "rep.json")
    r = h.run(["bash", VERIFY, "--mode", "option-b", "--stage", "build", "--run-root", h.run_root,
               "--input-dir", h.input_dir, "--runner", h.runner, "--expected-manifest", MANIFEST,
               "--report", report, "--blocked-probe-ip", "not-an-address"], who="iaas-audit")
    rep = json.load(open(report, encoding="utf-8"))
    c = _checks(rep)["client_unapproved_egress_blocked"]
    assert c["status"] == "PROBE_ERROR" and "input_invalid" in c["detail"], c
    assert rep["overall"] != "PASS" and r.returncode != 0
    return "malformed --blocked-probe-ip => PROBE_ERROR (never PASS)"


def dns_resolved_fails(h):
    r, rep, _ = run_full(h, "build", env={"TEST_BWRAP_DNS": "resolved"})
    assert _checks(rep)["client_dns_blocked"]["status"] == "FAIL"
    assert rep["overall"] == "FAIL" and r.returncode != 0
    return "DNS resolution inside sandbox => FAIL"


def sandbox_leak_fails_checks(h):
    r, rep, _ = run_full(h, "build", env={"TEST_BWRAP_TOOL_NET": "leak", "TEST_BWRAP_AUTH_LEAK": "1",
                                          "TEST_BWRAP_DART_LEAK": "1", "TEST_BWRAP_SUDO_ALLOWED": "1"})
    ck = _checks(rep)
    for cid in ("tool_net_loopback_only", "tool_auth_path_absent", "tool_dart_paths_absent", "tool_no_sudo_escalation"):
        assert ck[cid]["status"] == "FAIL", (cid, ck[cid])
    assert rep["overall"] == "FAIL"
    return "tool-zone leaks (net/auth/dart/sudo) each FAIL"


def stale_pass_report_replaced_on_failure(h):
    h.install_boundary_state()
    report = os.path.join(h.root, "rep.json")
    args = ["bash", VERIFY, "--mode", "option-b", "--stage", "build", "--run-root", h.run_root,
            "--input-dir", h.input_dir, "--runner", h.runner, "--expected-manifest", MANIFEST,
            "--report", report, "--blocked-probe-ip", BLOCKED_V4]
    r1 = h.run(args, who="iaas-audit")
    assert r1.returncode == 0 and json.load(open(report))["overall"] == "PASS"
    r2 = h.run(args, who="iaas-audit", env={"TEST_BWRAP_DNS": "resolved"})
    assert r2.returncode != 0
    assert json.load(open(report))["overall"] == "FAIL"
    return "previous PASS report overwritten with FAIL after a failing rerun (no stale PASS)"


def runner_missing_is_error_not_pass(h):
    h.install_boundary_state()
    report = os.path.join(h.root, "rep.json")
    r = h.run(["bash", VERIFY, "--mode", "option-b", "--stage", "build", "--run-root", h.run_root,
               "--input-dir", h.input_dir, "--runner", os.path.join(h.root, "no-such-runner"),
               "--expected-manifest", MANIFEST, "--report", report, "--blocked-probe-ip", BLOCKED_V4],
              who="iaas-audit")
    assert r.returncode != 0
    assert not os.path.exists(report), "no report should be produced when the runner is missing"
    return "missing runner => non-zero exit, no PASS report"


def build_stage_does_not_claim_field_verdict(h):
    r, rep, _ = run_full(h, "build")
    assert rep["verdict"] == "OFFLINE_BOUNDARY_TEST_PASS"
    assert rep["verdict"] != "FIELD_EGRESS_VERIFIED"
    assert "client_approved_host_reachable" not in _checks(rep)
    return "build stage verdict is OFFLINE_BOUNDARY_TEST_PASS, not FIELD_EGRESS_VERIFIED"


TESTS = [
    ("prefix_baseline_stdin_collision_false_pass", prefix_baseline_stdin_collision_false_pass),
    ("prefix_baseline_skip_promoted_to_pass", prefix_baseline_skip_promoted_to_pass),
    ("prefix_baseline_probe_exception_as_blocked", prefix_baseline_probe_exception_as_blocked),
    ("build_stage_full_pass", build_stage_full_pass),
    ("field_stage_full_pass", field_stage_full_pass),
    ("aggregator_empty_results_incomplete", aggregator_empty_results_incomplete),
    ("aggregator_single_fail_fails", aggregator_single_fail_fails),
    ("aggregator_all_fail_fails", aggregator_all_fail_fails),
    ("aggregator_missing_id_incomplete", aggregator_missing_id_incomplete),
    ("aggregator_duplicate_id_incomplete", aggregator_duplicate_id_incomplete),
    ("aggregator_unexpected_id_fail", aggregator_unexpected_id_fail),
    ("aggregator_required_skip_incomplete", aggregator_required_skip_incomplete),
    ("aggregator_unknown_status_fail", aggregator_unknown_status_fail),
    ("aggregator_probe_error_incomplete", aggregator_probe_error_incomplete),
    ("aggregator_aggregation_error_no_pass_and_stale_replaced", aggregator_aggregation_error_no_pass_and_stale_replaced),
    ("aggregator_missing_results_file", aggregator_missing_results_file),
    ("verify_report_mismatch_detected", verify_report_mismatch_detected),
    ("probe_execution_error_vs_policy_denial", probe_execution_error_vs_policy_denial),
    ("blocked_probe_classification", blocked_probe_classification),
    ("invalid_blocked_probe_ip_is_probe_error", invalid_blocked_probe_ip_is_probe_error),
    ("dns_resolved_fails", dns_resolved_fails),
    ("sandbox_leak_fails_checks", sandbox_leak_fails_checks),
    ("stale_pass_report_replaced_on_failure", stale_pass_report_replaced_on_failure),
    ("runner_missing_is_error_not_pass", runner_missing_is_error_not_pass),
    ("build_stage_does_not_claim_field_verdict", build_stage_does_not_claim_field_verdict),
]
