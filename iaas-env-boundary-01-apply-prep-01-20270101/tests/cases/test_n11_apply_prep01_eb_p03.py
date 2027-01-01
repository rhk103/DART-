#!/usr/bin/env python3
"""APPLY-PREP-01 (EB-P03): independent host binding and substantive PASS
verdict validation in the collector.

Pre-fix counterexamples reproduce R1-PATCH-01 (993bbce9):
  * validate_approval_binding compared consumption.target_host with itself
    (a mismatch with the event host was undetectable);
  * semantic_event_reasons derived overall/verdict/expected from the
    submitted raw report, so a forged PASS whose raw+aggregate were mutually
    consistent was accepted.

Post-fix tests prove:
  * consumption.target_host == collector-measured host == envelope target_host
    == apply-report host_measured (with the apply report bound to the
    consumption record sha);
  * the verdict/completeness/counts/aggregate are independently recomputed
    from the actual checks against the trusted stage-specific expected-ID
    manifest (build 24 / field-egress 26);
  * forged/empty/missing/failed/skipped PASS claims are rejected;
  * a consistent FAIL/INCOMPLETE submission is preserved as failure evidence
    and never promoted to PASS (independent_pass_promoted stays false).
"""
from __future__ import annotations

import hashlib
import json
import os

from harness import Env, DEFAULT_CASE, TEST_COMMIT, TEST_MANIFEST_SHA

CASE = DEFAULT_CASE
GENESIS = "0" * 64
DEC_ID = "HK-DEC-20270102-0001"
EXEC_ID = "EXEC-20270102-0001"
DEC_SHA = "a" * 64


def canon(o):
    return hashlib.sha256(json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def setup(h):
    ev = os.path.join(h.root, "evidence")
    intake = os.path.join(h.root, "intake")
    os.makedirs(ev, mode=0o700, exist_ok=True)
    os.makedirs(intake, mode=0o700, exist_ok=True)
    consume = os.path.join(h.root, "iaas-decisions", "consumed")
    _rec, cons_sha = h.write_consumption(consume, DEC_ID, DEC_SHA, EXEC_ID, case_id=CASE,
                                         host=h.host_id, commit=TEST_COMMIT, manifest_sha=TEST_MANIFEST_SHA,
                                         consumed_at="2027-01-02T00:20:00Z")
    h.install_trusted_expected_manifest()
    _doc, report_path = h.write_apply_report(
        ev, EXEC_ID, DEC_ID, DEC_SHA, case_id=CASE, host=h.host_id,
        consumption_file_sha256=cons_sha, commit=TEST_COMMIT, manifest_sha=TEST_MANIFEST_SHA,
        consumed_at="2027-01-02T00:20:00Z")
    h._ev = ev
    h._intake = intake
    h._consume = consume
    h._cons_path = os.path.join(consume, DEC_ID + ".consumed.json")
    h._report_path = report_path
    h._cons_sha = cons_sha
    return ev, intake


def envvars(h):
    return {"IAAS_EVIDENCE_DIR": h._ev, "IAAS_INTAKE_DIR": h._intake, "IAAS_COLLECTOR_TEST": "1"}


def envelope(h, raw, agg, event_id="EVT-EBP03-0001", head=GENESIS, host=None, event="NEGATIVE_CHECKS_RESULT", mutate=None):
    env = {
        "schema": "iaas.event_envelope.1", "event_id": event_id, "event": event,
        "evidence_kind": "SUBMITTER_ASSERTED_EVENT", "case_id": CASE, "run_id": "neg-eb-p03",
        "execution_ref": EXEC_ID,
        "approval_ref": {"decision_id": DEC_ID, "decision_sha256": DEC_SHA, "execution_id": EXEC_ID},
        "target_version": {"package": "iaas-env-boundary-01-apply-prep-01-20270101",
                           "manifest_sha256": TEST_MANIFEST_SHA, "commit": TEST_COMMIT},
        "target_host": host if host is not None else h.host_id,
        "raw_result_sha256": canon(raw), "aggregate_sha256": canon(agg),
        "ledger_head_sha256": head, "issuer": {"role": "iaas-audit", "uid": 1001},
        "issued_at": "2027-01-02T00:40:00Z", "payload": {"raw_result": raw, "aggregate": agg},
    }
    if mutate:
        mutate(env)
    return env


def write_env(h, env, name):
    p = os.path.join(h._intake, name)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(env, fh)
    os.chmod(p, 0o600)
    return p


def col(h, *args):
    return h.run(["python3", h.collector_src] + list(args), who="iaas-audit", env=envvars(h))


def jout(r):
    return json.loads(r.stdout.strip().splitlines()[-1])


def append_event(h, env, name):
    r = col(h, "append", CASE, write_env(h, env, name))
    return r, jout(r)


def forge_overall_pass(rep):
    rep = json.loads(json.dumps(rep))
    rep["overall"] = "PASS"
    rep["verdict"] = "OFFLINE_BOUNDARY_TEST_PASS" if rep.get("stage") == "build" else "FIELD_EGRESS_VERIFIED"
    rep["evidence_complete"] = True
    return rep


def old_semantic_event_reasons(raw, agg):
    """Verbatim logic of the R1-PATCH-01 semantic check: it compares the raw
    report's own fields with the aggregate and trusts the raw overall/verdict."""
    reasons = []
    tally = {s: 0 for s in ("PASS", "FAIL", "SKIP", "PROBE_ERROR", "INCOMPLETE")}
    skips = []
    ids = set()
    for c in raw["checks"]:
        if c["id"] in ids:
            return ["EVIDENCE_RAW_RESULT_SCHEMA_INVALID"]
        ids.add(c["id"])
        tally[c["status"]] += 1
    counts = raw["counts"]
    for s in tally:
        if counts.get(s, 0) != tally[s]:
            reasons.append("EVIDENCE_RAW_COUNTS_SEMANTIC_MISMATCH:%s" % s)
    if counts.get("actual", 0) != len(raw["checks"]):
        reasons.append("EVIDENCE_RAW_COUNTS_SEMANTIC_MISMATCH:actual")
    expect = {
        "expected": counts.get("expected"), "actual": len(raw["checks"]),
        "pass": tally["PASS"], "fail": tally["FAIL"], "skip": tally["SKIP"],
        "probe_error": tally["PROBE_ERROR"], "incomplete": tally["INCOMPLETE"],
        "overall": raw["overall"], "verdict": raw["verdict"],
    }
    for k, v in expect.items():
        if agg.get(k) != v:
            reasons.append("EVIDENCE_AGGREGATE_SEMANTIC_MISMATCH:%s" % k)
    if agg.get("evidence_complete") is not (raw["overall"] == "PASS"):
        reasons.append("EVIDENCE_AGGREGATE_SEMANTIC_MISMATCH:evidence_complete")
    return reasons


# ===========================================================================
def prefix_eb_p03_self_host_compare_and_forged_pass(h):
    setup(h)
    # (a) self-comparison: consumption.target_host != consumption.target_host
    rec = {"target_host": h.host_id}
    forged_host = "iaas-host-v1-" + "9" * 32
    old_detects = (rec["target_host"] != rec["target_host"])
    assert old_detects is False, "self-comparison can never detect a foreign host"
    # (b) forged PASS accepted by the old semantic check when raw+aggregate agree
    raw = h.synthetic_negative_report("build", statuses={"tool_net_loopback_only": "FAIL"})
    raw = forge_overall_pass(raw)
    agg = h.aggregate_from_raw_report(raw)
    assert old_semantic_event_reasons(raw, agg) == [], "R1 semantic check accepted the forged PASS"
    # the new collector rejects the same forged PASS
    r, out = append_event(h, envelope(h, raw, agg), "forged.json")
    codes = out["reason_codes"]
    assert r.returncode == 9 and "EVIDENCE_PASS_CLAIM_REJECTED" in codes, (r.returncode, codes)
    assert any(c.startswith("EVIDENCE_CLAIMED_OVERALL_MISMATCH") for c in codes), codes
    # and rejects a foreign host reference on an otherwise valid envelope
    good = h.synthetic_negative_report("build")
    good_agg = h.aggregate_from_raw_report(good)
    r2, out2 = append_event(h, envelope(h, good, good_agg, host=forged_host, event_id="EVT-FOREIGN-0001"), "foreign.json")
    assert r2.returncode == 9 and "EVIDENCE_EVENT_TARGET_HOST_MISMATCH" in out2["reason_codes"], (r2.returncode, out2["reason_codes"])
    assert not os.path.exists(os.path.join(h._ev, CASE + ".jsonl"))
    return "R1 counterexample reproduced: target_host self-compare never detects a foreign host; forged raw+agg PASS accepted by old semantic check. Post-fix collector rejects PASS_CLAIM_REJECTED and foreign host"


def host_binding_is_independent_three_way(h):
    setup(h)
    raw = h.synthetic_negative_report("build")
    agg = h.aggregate_from_raw_report(raw)
    r, out = append_event(h, envelope(h, raw, agg), "valid.json")
    assert r.returncode == 0 and out["seq"] == 1, (r.stdout, r.stderr)
    head = out["sha256"]
    other = "iaas-host-v1-" + "1" * 32
    cons_raw = open(h._cons_path, "rb").read()
    rep_raw = open(h._report_path, "rb").read()
    mid = os.path.join(h.host, "etc", "machine-id")
    mid_raw = open(mid, "rb").read()

    def try_env(name, env):
        rr, oo = append_event(h, env, name)
        assert rr.returncode == 9, (name, rr.returncode, rr.stdout, rr.stderr)
        return oo["reason_codes"]

    # (a) envelope target_host foreign
    codes = try_env("bad-env-host.json", envelope(h, raw, agg, event_id="EVT-HOST-0001", head=head, host=other))
    assert "EVIDENCE_EVENT_TARGET_HOST_MISMATCH" in codes, codes
    # (b) envelope target_host missing
    e2 = envelope(h, raw, agg, event_id="EVT-HOST-0002", head=head)
    del e2["target_host"]
    e2["raw_result_sha256"] = canon(raw)
    codes = try_env("missing-env-host.json", e2)
    assert "EVIDENCE_TARGET_HOST_MISSING" in codes, codes
    # (c) consumption ledger host mismatched (record rewritten with other host)
    rec = json.loads(cons_raw.decode("utf-8"))
    with open(h._cons_path, "w", encoding="utf-8") as fh:
        json.dump(dict(rec, target_host=other), fh, sort_keys=True)
    codes = try_env("bad-cons-host.json", envelope(h, raw, agg, event_id="EVT-HOST-0003", head=head))
    assert "EVIDENCE_CONSUME_HOST_MISMATCH" in codes, codes
    with open(h._cons_path, "wb") as fh:
        fh.write(cons_raw)
    # (d) apply report host mismatched
    rep = json.loads(rep_raw.decode("utf-8"))
    with open(h._report_path, "w", encoding="utf-8") as fh:
        json.dump(dict(rep, host_measured=other), fh)
    codes = try_env("bad-report-host.json", envelope(h, raw, agg, event_id="EVT-HOST-0004", head=head))
    assert "EVIDENCE_APPLY_REPORT_HOST_MISMATCH" in codes, codes
    # (e) apply report execution id tampered
    with open(h._report_path, "w", encoding="utf-8") as fh:
        json.dump(dict(rep, execution_id="EXEC-2099-0001"), fh)
    codes = try_env("bad-report-exec.json", envelope(h, raw, agg, event_id="EVT-HOST-0005", head=head))
    assert "EVIDENCE_APPLY_REPORT_MISMATCH:execution_id" in codes, codes
    # (f) apply report missing
    os.remove(h._report_path)
    codes = try_env("missing-report.json", envelope(h, raw, agg, event_id="EVT-HOST-0006", head=head))
    assert "EVIDENCE_APPLY_REPORT_MISSING" in codes, codes
    with open(h._report_path, "wb") as fh:
        fh.write(rep_raw)
    # (g) the measured host itself changed (/etc/machine-id differs)
    os.chmod(mid, 0o644)
    with open(mid, "w", encoding="utf-8") as fh:
        fh.write("fedcba9876543210fedcba9876543210\n")
    codes = try_env("changed-host.json", envelope(h, raw, agg, event_id="EVT-HOST-0007", head=head))
    assert "EVIDENCE_CONSUME_HOST_MISMATCH" in codes and "EVIDENCE_APPLY_REPORT_HOST_MISMATCH" in codes, codes
    with open(mid, "wb") as fh:
        fh.write(mid_raw)
    # valid event still verifies; ledger has exactly 1 record
    assert jout(col(h, "head", CASE))["count"] == 1
    assert jout(col(h, "verify", CASE))["ok"] is True
    return "host bound consumption==measured==envelope==apply-report; foreign/missing envelope host, tampered consumption/report host, tampered report exec, missing report, changed machine-id all rejected (ledger stays 1)"


def forged_pass_claims_rejected_by_independent_recompute(h):
    setup(h)
    man = json.load(open(os.path.join(h.install_trusted_expected_manifest()), encoding="utf-8"))
    build_ids = list(man["sets"]["option-b|build"])
    field_ids = list(man["sets"]["option-b|field-egress"])
    assert len(build_ids) == 24 and len(field_ids) == 26

    def check_case(name, raw, expect_codes):
        agg = h.aggregate_from_raw_report(raw)
        env = envelope(h, raw, agg, event_id="EVT-" + name.upper().replace("-", "_") + "-0001", head=GENESIS)
        rr, oo = append_event(h, env, name + ".json")
        assert rr.returncode == 9, (name, rr.returncode, rr.stdout)
        codes = oo["reason_codes"]
        for code in expect_codes:
            assert any(c == code or c.startswith(code + ":") for c in codes), (name, code, codes)

    # (a) one required check missing, PASS claimed
    raw_missing = forge_overall_pass(h.synthetic_negative_report("build", check_ids=build_ids[:-1]))
    check_case("missing-id", raw_missing, ["EVIDENCE_REQUIRED_CHECKS_MISSING", "EVIDENCE_CHECK_COUNT_MISMATCH", "EVIDENCE_PASS_CLAIM_REJECTED"])

    # (b) empty check list, PASS claimed
    raw_empty = forge_overall_pass(h.synthetic_negative_report("build", check_ids=[]))
    check_case("empty-checks", raw_empty, ["EVIDENCE_REQUIRED_CHECKS_MISSING", "EVIDENCE_PASS_CLAIM_REJECTED"])

    # (c) a real FAIL included, PASS claimed (raw counts say FAIL=1)
    raw_fail = forge_overall_pass(h.synthetic_negative_report("build", statuses={build_ids[0]: "FAIL"}))
    assert raw_fail["counts"]["FAIL"] == 1
    check_case("fail-as-pass", raw_fail, ["EVIDENCE_PASS_CLAIM_REJECTED", "EVIDENCE_CLAIMED_OVERALL_MISMATCH"])

    # (d) stage build but verdict FIELD_EGRESS_VERIFIED
    raw_stage = h.synthetic_negative_report("build")
    raw_stage["verdict"] = "FIELD_EGRESS_VERIFIED"
    check_case("stage-verdict", raw_stage, ["EVIDENCE_CLAIMED_VERDICT_MISMATCH", "EVIDENCE_AGGREGATE_SEMANTIC_MISMATCH:verdict"])

    # (e) arbitrary 20-ID "expected" set instead of the trusted build set
    fake_ids = ["fabricated_%02d" % i for i in range(20)]
    raw_arb = h.synthetic_negative_report(
        "build", check_ids=fake_ids,
        counts={"expected": 20, "actual": 20, "PASS": 20, "FAIL": 0, "SKIP": 0, "PROBE_ERROR": 0, "INCOMPLETE": 0})
    raw_arb = forge_overall_pass(raw_arb)
    raw_arb["expected_ids"] = fake_ids
    check_case("arbitrary-expected", raw_arb, ["EVIDENCE_REQUIRED_CHECKS_MISSING", "EVIDENCE_UNEXPECTED_CHECKS", "EVIDENCE_PASS_CLAIM_REJECTED", "EVIDENCE_EXPECTED_IDS_MISMATCH"])

    # (f) field-egress requires 26 checks: a 24-check build report relabelled
    raw_fe = h.synthetic_negative_report("build")
    raw_fe["stage"] = "field-egress"
    check_case("field-egress-24", raw_fe, ["EVIDENCE_REQUIRED_CHECKS_MISSING", "EVIDENCE_PASS_CLAIM_REJECTED"])

    # (g) unknown check status is a schema violation
    raw_unknown = h.synthetic_negative_report("build")
    raw_unknown["checks"][0]["status"] = "MAYBE"
    raw_unknown = forge_overall_pass(raw_unknown)
    check_case("unknown-status", raw_unknown, ["EVIDENCE_RAW_RESULT_SCHEMA_INVALID"])

    # nothing was written by any rejected claim; a valid control append succeeds
    assert not os.path.exists(os.path.join(h._ev, CASE + ".jsonl"))
    good = h.synthetic_negative_report("build")
    r, out = append_event(h, envelope(h, good, h.aggregate_from_raw_report(good), event_id="EVT-CONTROL-0001"), "control.json")
    assert r.returncode == 0 and out["seq"] == 1 and out.get("governed_result_classification") == "PASS_CLAIM_INDEPENDENTLY_VERIFIED", (r.stdout, r.stderr)
    return "forged PASS claims (missing/empty/failed check, stage-verdict mismatch, arbitrary 20-ID expected set, 24-check field-egress, unknown status) all rejected; valid control accepted"


def valid_failure_evidence_preserved_not_promoted(h):
    setup(h)
    man = json.load(open(os.path.join(h.install_trusted_expected_manifest()), encoding="utf-8"))
    build_ids = list(man["sets"]["option-b|build"])
    # a consistent FAIL result is preserved as failure evidence
    raw_fail = h.synthetic_negative_report("build", statuses={build_ids[0]: "FAIL"})
    assert raw_fail["overall"] == "FAIL" and raw_fail["verdict"] == "FAIL" and raw_fail["evidence_complete"] is False
    r1, out1 = append_event(h, envelope(h, raw_fail, h.aggregate_from_raw_report(raw_fail), event_id="EVT-FAIL-0001"), "fail.json")
    assert r1.returncode == 0, r1.stdout + r1.stderr
    assert out1["seq"] == 1 and out1["independent_pass_promoted"] is False
    assert out1.get("governed_result_classification") == "FAIL_EVIDENCE_PRESERVED", out1
    # a consistent INCOMPLETE result (mandatory SKIP) is also preserved
    raw_inc = h.synthetic_negative_report("build", statuses={build_ids[1]: "SKIP"})
    assert raw_inc["overall"] == "INCOMPLETE" and raw_inc["verdict"] == "INCOMPLETE"
    r2, out2 = append_event(h, envelope(h, raw_inc, h.aggregate_from_raw_report(raw_inc), event_id="EVT-INC-0001", head=out1["sha256"]), "inc.json")
    assert r2.returncode == 0, r2.stdout + r2.stderr
    assert out2["seq"] == 2 and out2["independent_pass_promoted"] is False
    assert out2.get("governed_result_classification") == "INCOMPLETE_EVIDENCE_PRESERVED", out2
    # the same failing checks claiming PASS are rejected (never promoted)
    forged = forge_overall_pass(raw_fail)
    r3, out3 = append_event(h, envelope(h, forged, h.aggregate_from_raw_report(forged), event_id="EVT-FORGED-0001", head=out2["sha256"]), "forged.json")
    assert r3.returncode == 9 and "EVIDENCE_PASS_CLAIM_REJECTED" in out3["reason_codes"], (r3.returncode, out3["reason_codes"])
    hd = jout(col(h, "head", CASE))
    assert hd["ok"] is True and hd["count"] == 2 and hd["independent_pass_promoted"] is False
    vj = jout(col(h, "verify", CASE))
    assert vj["ok"] is True and vj["count"] == 2 and vj["independent_pass_promoted"] is False
    # the stored evidence stays SUBMITTER_ASSERTED_EVENT (never an observation)
    lines = open(os.path.join(h._ev, CASE + ".jsonl"), encoding="utf-8").read().strip().splitlines()
    assert len(lines) == 2
    for ln in lines:
        d = json.loads(ln)["data"]
        assert d["evidence_kind"] == "SUBMITTER_ASSERTED_EVENT"
        assert d["payload"]["raw_result"]["overall"] in ("FAIL", "INCOMPLETE")
    return "consistent FAIL and INCOMPLETE results preserved (FAIL_EVIDENCE_PRESERVED / INCOMPLETE_EVIDENCE_PRESERVED), forged PASS from the same checks rejected, independent_pass_promoted stays false"


TESTS = [
    ("prefix_eb_p03_self_host_compare_and_forged_pass", prefix_eb_p03_self_host_compare_and_forged_pass),
    ("host_binding_is_independent_three_way", host_binding_is_independent_three_way),
    ("forged_pass_claims_rejected_by_independent_recompute", forged_pass_claims_rejected_by_independent_recompute),
    ("valid_failure_evidence_preserved_not_promoted", valid_failure_evidence_preserved_not_promoted),
]
