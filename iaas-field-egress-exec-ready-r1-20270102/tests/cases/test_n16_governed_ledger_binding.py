#!/usr/bin/env python3
"""FIELD-EGRESS·PILOT-READY-01 (G-FIELD-03): real negative-checks report ->
governed NEGATIVE_CHECKS_RESULT ledger binding (offline).

Exercises 05-GOVERNED-LEDGER-BINDING/iaas-governed-bind.py against the real
collector (iaas-collector.py) in the offline harness:

  * normal PASS result (build 24 / field-egress 26 checks) -> independent
    verdict recomputation -> envelope -> append -> verify -> head ->
    exportable evidence extract (stored ledger record readback);
  * a consistent FAIL result is preserved as failure evidence and never
    promoted to PASS (governed_result_classification = FAIL_EVIDENCE_PRESERVED);
  * a missing check / forged overall PASS claim is refused before append;
  * a foreign-host consumption record or another execution's apply report is
    refused (binding mismatch);
  * ledger head chaining across two governed events (build then field-egress).
"""
from __future__ import annotations

import hashlib
import json
import os
import sys

from harness import SCRIPTS, PKG, Env, DEFAULT_CASE, TEST_COMMIT, TEST_MANIFEST_SHA

BIND = os.path.join(PKG, "04-GOVERNED-LEDGER-BINDING", "iaas-governed-bind.py")
CASE = DEFAULT_CASE
DEC_ID = "HK-DEC-20270102-8101"
EXEC_ID = "EXEC-20270102-8102"
DEC_SHA = "b" * 64
ISSUED = "2099-01-01T00:00:00Z"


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
    h.write_apply_report(ev, EXEC_ID, DEC_ID, DEC_SHA, case_id=CASE, host=h.host_id,
                         consumption_file_sha256=cons_sha, commit=TEST_COMMIT, manifest_sha=TEST_MANIFEST_SHA,
                         consumed_at="2027-01-02T00:20:00Z")
    h._ev, h._intake, h._consume = ev, intake, consume
    return ev, intake, consume


FE_DEC_ID = "HK-DEC-20270102-8151"
FE_EXEC_ID = "EXEC-20270102-8152"


def setup_field_egress(h):
    """GF-R07: field-egress stage binds a SEPARATE FIELD_EGRESS_APPROVAL
    decision (field-egress-probe) and its own consumption record."""
    key = h.gen_key("hk-fe")
    scope = h.make_field_egress_scope(host=h.host_id)
    doc = h.make_decision(decision_id=FE_DEC_ID, decision_type="FIELD_EGRESS_APPROVAL",
                          host=h.host_id, field_egress_scope=scope)
    dec_path, _sig = h.sign_decision(key, doc)
    dec_sha = hashlib.sha256(open(dec_path, "rb").read()).hexdigest()
    h.last_field_egress_scope = scope
    _rec, _csha = h.write_consumption(h._consume, FE_DEC_ID, dec_sha, FE_EXEC_ID, case_id=CASE,
                                      host=h.host_id, commit=TEST_COMMIT, manifest_sha=TEST_MANIFEST_SHA,
                                      decision_type="FIELD_EGRESS_APPROVAL",
                                      verified_action="field-egress-probe",
                                      consumed_at="2027-01-02T00:21:00Z")
    h._fe_dec_path = dec_path
    h._fe_dec_sha = dec_sha
    h._fe_scope = scope
    return dec_path, dec_sha, scope


def fe_ctx(h):
    return {
        "case_id": CASE, "decision_id": DEC_ID, "decision_sha256": DEC_SHA, "execution_id": EXEC_ID,
        "measured_host": h.host_id, "target_commit": TEST_COMMIT,
        "target_manifest_sha256": TEST_MANIFEST_SHA,
        "egress_decision_id": FE_DEC_ID, "egress_decision_sha256": h._fe_dec_sha,
        "egress_execution_id": FE_EXEC_ID,
        "approved_destination_policy_sha256": h.destination_policy_sha(h._fe_scope),
        "approved_probe_script_sha256": h._fe_scope["approved_probe_script_sha256"],
        "egress_context_file_sha256": "f" * 64,
        "probe_started_at": "2027-01-02T00:25:00Z", "probe_completed_at": "2027-01-02T00:26:00Z",
    }


def envvars(h):
    return {
        "IAAS_GOVERNED_TEST": "1", "IAAS_COLLECTOR_TEST": "1",
        "IAAS_EVIDENCE_DIR": h._ev, "IAAS_INTAKE_DIR": h._intake,
        "IAAS_CONSUME_LEDGER_DIR": h._consume,
    }


def collector_cmd(h):
    return "%s %s" % (sys.executable, h.collector_src)


def write_report(h, rep, name):
    p = os.path.join(h.root, name)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(rep, fh, ensure_ascii=False, indent=1)
    return p


def bind(h, report_path, event_id, result_name="bind-result.json", extra=None, decision_id=DEC_ID):
    result_out = os.path.join(h.root, result_name)
    extract_out = os.path.join(h.root, result_name + ".extract.json")
    args = [sys.executable, BIND, "--report", report_path, "--decision-id", decision_id,
            "--package", "iaas-env-boundary-01-os-val-r6r9-20270102",
            "--collector-cmd", collector_cmd(h), "--issued-at", ISSUED,
            "--event-id", event_id, "--run-id", "neg-gov-%s" % event_id.lower(),
            "--result-out", result_out, "--extract-out", extract_out]
    if extra:
        args += extra
    r = h.run(args, who="opc", env=envvars(h))
    out = None
    for line in reversed(r.stdout.strip().splitlines()):
        if line.strip().startswith("{"):
            out = json.loads(line)
            break
    return r, out, result_out, extract_out


def ledger_path(h):
    return os.path.join(h._ev, CASE + ".jsonl")


def col(h, *args):
    r = h.run([sys.executable, h.collector_src] + list(args), who="iaas-audit", env=envvars(h))
    out = json.loads(r.stdout.strip().splitlines()[-1])
    return r, out


# ===========================================================================
def governed_pass_result_appends_verifies_and_extracts(h):
    """Normal field-egress result (26 checks PASS): independent verdict
    recomputation, envelope build, append -> verify -> head, and an
    exportable extract whose stored record equals the submitted envelope."""
    setup(h)
    setup_field_egress(h)
    rep = h.synthetic_negative_report("field-egress", execution_context=fe_ctx(h))
    rp = write_report(h, rep, "report-pass.json")
    r, out, result_out, extract_out = bind(h, rp, "EVT-GOV-FE-PASS-0001", decision_id=FE_DEC_ID,
                                            extra=["--decision-file", h._fe_dec_path])
    assert r.returncode == 0, (r.returncode, r.stdout[-400:], r.stderr[-400:])
    assert out["ok"] is True and out["appended"] is True, out
    assert out["event"] == "NEGATIVE_CHECKS_RESULT" and out["evidence_kind"] == "SUBMITTER_ASSERTED_EVENT"
    assert out["independent_recomputation"]["overall"] == "PASS"
    assert out["independent_recomputation"]["verdict"] == "FIELD_EGRESS_VERIFIED"
    assert out["independent_recomputation"]["expected"] == 26 and out["independent_recomputation"]["pass"] == 26
    assert out["governed_result_classification"] == "PASS_CLAIM_INDEPENDENTLY_VERIFIED"
    assert out["seq"] == 1 and out["append"]["readback_verified"] is True
    assert out["append"]["independent_pass_promoted"] is False
    assert out["verify"]["ok"] is True and out["verify"]["count"] == 1
    assert out["head"]["head_sha256"] == out["ledger_head_sha256_after"] == out["append"]["ledger_head_sha256_after"]
    ext = json.load(open(extract_out, encoding="utf-8"))
    assert ext["record_seq"] == 1 and ext["record_sha256"] == out["ledger_head_sha256_after"]
    assert ext["stored_record"]["data"]["event_id"] == "EVT-GOV-FE-PASS-0001"
    assert ext["stored_record"]["data"]["payload"]["raw_result"] == rep
    assert ext["independent_pass_promoted"] is False
    # the ledger line itself is hash-chained and holds the exact envelope
    lines = [json.loads(l) for l in open(ledger_path(h), encoding="utf-8") if l.strip()]
    assert len(lines) == 1 and lines[0]["event"] == "NEGATIVE_CHECKS_RESULT"
    assert hashlib.sha256(json.dumps(lines[0]["data"], sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest() == out["envelope_sha256"]
    # collector verify as the restricted auditor agrees
    rv, vout = col(h, "verify", CASE)
    assert rv.returncode == 0 and vout["ok"] is True and vout["head_sha256"] == out["ledger_head_sha256_after"]
    return ("field-egress 26-check PASS report -> independent recompute PASS -> append(seq1) -> verify ok -> head %s..; extract stored record == submitted envelope"
            % out["ledger_head_sha256_after"][:12])


def consistent_fail_result_is_preserved_not_promoted(h):
    """A consistent FAIL report (the real build's 22P/2F shape) is accepted and
    preserved as failure evidence; classification is FAIL_EVIDENCE_PRESERVED
    and independent_pass_promoted stays false."""
    setup(h)
    rep = h.synthetic_negative_report("build", statuses={
        "blast_dart_services_active": "FAIL", "blast_postgres_listening": "FAIL"})
    assert rep["overall"] == "FAIL" and rep["evidence_complete"] is False
    rp = write_report(h, rep, "report-fail.json")
    r, out, _ro, _eo = bind(h, rp, "EVT-GOV-BUILD-FAIL-0001")
    assert r.returncode == 0, (r.returncode, r.stdout[-400:], r.stderr[-400:])
    assert out["independent_recomputation"]["overall"] == "FAIL"
    assert out["independent_recomputation"]["fail"] == 2 and out["independent_recomputation"]["pass"] == 22
    assert out["governed_result_classification"] == "FAIL_EVIDENCE_PRESERVED"
    assert out["append"]["governed_result_classification"] == "FAIL_EVIDENCE_PRESERVED"
    assert out["append"]["independent_pass_promoted"] is False
    assert out["verify"]["ok"] is True
    lines = [json.loads(l) for l in open(ledger_path(h), encoding="utf-8") if l.strip()]
    assert lines[0]["data"]["payload"]["raw_result"]["overall"] == "FAIL"
    return "consistent FAIL (22P/2F) report -> accepted as FAIL_EVIDENCE_PRESERVED, ledger preserved, never promoted"


def forged_pass_and_missing_check_rejected_before_append(h):
    """(a) a report whose PASS claim is inconsistent with its checks (one check
    removed, overall left PASS) and (b) a forged PASS over a FAIL check are
    both refused (rc5), and nothing is written to the ledger."""
    setup(h)
    good = h.synthetic_negative_report("build")
    missing = json.loads(json.dumps(good))
    missing["checks"] = missing["checks"][:-1]  # one required check missing, PASS claimed
    assert missing["overall"] == "PASS"
    rp = write_report(h, missing, "report-missing.json")
    r, out, _ro, _eo = bind(h, rp, "EVT-GOV-MISSING-0001")
    assert r.returncode == 5 and out["ok"] is False and out["error"] == "INDEPENDENT_VERDICT_MISMATCH", (r.returncode, out)
    assert "EVIDENCE_REQUIRED_CHECKS_MISSING:1" in out["reason_codes"], out["reason_codes"]
    assert "EVIDENCE_PASS_CLAIM_REJECTED" in out["reason_codes"], out["reason_codes"]

    forged = h.synthetic_negative_report("build", statuses={"client_dns_blocked": "FAIL"},
                                         overall="PASS", verdict="OFFLINE_BOUNDARY_TEST_PASS", evidence_complete=True)
    rp2 = write_report(h, forged, "report-forged.json")
    r2, out2, _ro2, _eo2 = bind(h, rp2, "EVT-GOV-FORGED-0001")
    assert r2.returncode == 5 and out2["error"] == "INDEPENDENT_VERDICT_MISMATCH", (r2.returncode, out2)
    assert "EVIDENCE_PASS_CLAIM_REJECTED" in out2["reason_codes"] and "EVIDENCE_CLAIMED_OVERALL_MISMATCH" in out2["reason_codes"], out2["reason_codes"]
    assert not os.path.exists(ledger_path(h)), "no ledger record may be written for a refused claim"
    assert os.listdir(h._intake) == [], "no envelope left in intake for a refused claim"
    # even if such an envelope were crafted by hand, the collector still rejects it
    return "missing-check PASS claim and forged PASS-over-FAIL are both refused (rc5, PASS_CLAIM_REJECTED), ledger/intake untouched"


def foreign_host_or_other_execution_reference_rejected(h):
    """(a) a consumption record bound to another host and (b) an apply report
    belonging to another decision/execution are refused (rc4) before append."""
    ev, intake, consume = setup(h)
    rep = h.synthetic_negative_report("build")
    rp = write_report(h, rep, "report-bind.json")
    # (a) foreign host consumption record
    ha = Env(os.path.join(h.root, "foreign-host"))
    setup(ha)
    # overwrite the consumption record with a foreign target_host
    foreign = "iaas-host-v1-" + "9" * 32
    ha.write_consumption(ha._consume, DEC_ID, DEC_SHA, EXEC_ID, case_id=CASE, host=foreign,
                         commit=TEST_COMMIT, manifest_sha=TEST_MANIFEST_SHA)
    r, out, _ro, _eo = bind(ha, write_report(ha, rep, "report-bind.json"), "EVT-GOV-HOST-0001")
    assert r.returncode == 4 and out["error"] == "BINDING_MISMATCH", (r.returncode, out)
    assert "EVIDENCE_CONSUME_HOST_MISMATCH" in out["reason_codes"], out["reason_codes"]
    assert "EVIDENCE_APPLY_REPORT_MISMATCH:consumption_file_sha256" in out["reason_codes"], out["reason_codes"]
    assert not os.path.exists(ledger_path(ha))
    # (b) apply report from another decision (other execution reference)
    hb = Env(os.path.join(h.root, "other-exec"))
    setup(hb)
    other_dec = "HK-DEC-20270102-8999"
    hb.write_apply_report(hb._ev, EXEC_ID, other_dec, "c" * 64, case_id=CASE, host=hb.host_id,
                          commit=TEST_COMMIT, manifest_sha=TEST_MANIFEST_SHA)
    r2, out2, _ro2, _eo2 = bind(hb, write_report(hb, rep, "report-bind.json"), "EVT-GOV-DEC-0001")
    assert r2.returncode == 4 and out2["error"] == "BINDING_MISMATCH", (r2.returncode, out2)
    assert "EVIDENCE_APPLY_REPORT_MISMATCH:decision_id" in out2["reason_codes"], out2["reason_codes"]
    assert "EVIDENCE_APPLY_REPORT_MISMATCH:decision_sha256" in out2["reason_codes"], out2["reason_codes"]
    assert not os.path.exists(ledger_path(hb))
    return "foreign-host consumption record and apply report of another decision are refused rc4 BINDING_MISMATCH before append"


def two_governed_events_chain_on_the_ledger_head(h):
    """A build FAIL event followed by a field-egress event chain on the ledger
    head (seq1 -> seq2) and the third bind reports the current head."""
    setup(h)
    setup_report = h.synthetic_negative_report("build", statuses={"blast_dart_services_active": "FAIL",
                                                                  "blast_postgres_listening": "FAIL"})
    r1, o1, _a, _b = bind(h, write_report(h, setup_report, "r1.json"), "EVT-GOV-CHAIN-0001",
                          result_name="res1.json")
    assert r1.returncode == 0 and o1["seq"] == 1, (r1.returncode, o1)
    setup_field_egress(h)
    fe = h.synthetic_negative_report("field-egress", execution_context=fe_ctx(h))
    r2, o2, _c, _d = bind(h, write_report(h, fe, "r2.json"), "EVT-GOV-CHAIN-0002",
                          result_name="res2.json", decision_id=FE_DEC_ID,
                          extra=["--decision-file", h._fe_dec_path])
    assert r2.returncode == 0 and o2["seq"] == 2, (r2.returncode, o2)
    assert o2["ledger_head_sha256_before"] == o1["ledger_head_sha256_after"], "second event must chain on seq1 head"
    assert o2["ledger_head_sha256_after"] != o1["ledger_head_sha256_after"]
    r3, o3, _e, _f = bind(h, write_report(h, fe, "r3.json"), "EVT-GOV-CHAIN-0003",
                          result_name="res3.json", decision_id=FE_DEC_ID,
                          extra=["--decision-file", h._fe_dec_path, "--no-append"])
    assert r3.returncode == 0 and o3["appended"] is False
    assert o3["ledger_head_sha256_before"] == o2["ledger_head_sha256_after"]
    rv, vout = col(h, "verify", CASE)
    assert rv.returncode == 0 and vout["count"] == 2 and vout["head_sha256"] == o2["ledger_head_sha256_after"]
    return "seq1 (build FAIL preserved) -> seq2 (field-egress PASS) chained on head; --no-append build reads current head without writing"


TESTS = [
    ("governed_pass_result_appends_verifies_and_extracts", governed_pass_result_appends_verifies_and_extracts),
    ("consistent_fail_result_is_preserved_not_promoted", consistent_fail_result_is_preserved_not_promoted),
    ("forged_pass_and_missing_check_rejected_before_append", forged_pass_and_missing_check_rejected_before_append),
    ("foreign_host_or_other_execution_reference_rejected", foreign_host_or_other_execution_reference_rejected),
    ("two_governed_events_chain_on_the_ledger_head", two_governed_events_chain_on_the_ledger_head),
]
