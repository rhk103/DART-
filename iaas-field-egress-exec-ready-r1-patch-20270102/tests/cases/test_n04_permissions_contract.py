#!/usr/bin/env python3
"""EB-N04 (R1-D): dedicated-user permissions matrix and verifier->collector contract."""
from __future__ import annotations

import hashlib
import json
import os
import shutil

from harness import (SCRIPTS, Env, DEFAULT_CASE, TEST_COMMIT, TEST_MANIFEST_SHA,
                     BLOCKED_V4, APPROVED_HOST)

VERIFY = os.path.join(SCRIPTS, "verify-boundary-negatives.sh")
MANIFEST = os.path.join(SCRIPTS, "expected-ids.manifest.json")
APPLY = os.path.join(SCRIPTS, "apply-option-b.sh")
NOW = "2027-01-02T00:30:00+00:00"


def canon(o):
    return hashlib.sha256(json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def checks(rep):
    return {c["id"]: c for c in rep["checks"]}


def run_verify(h, report=None):
    report = report or os.path.join(h.root, "report.json")
    r = h.run(["bash", VERIFY, "--mode", "option-b", "--stage", "build", "--run-root", h.run_root,
               "--input-dir", h.input_dir, "--runner", h.runner, "--expected-manifest", MANIFEST,
               "--report", report, "--blocked-probe-ip", BLOCKED_V4], who="iaas-audit")
    rep = json.load(open(report, encoding="utf-8")) if os.path.exists(report) else None
    return r, rep


def apply_exec(h, decision_id="HK-DEC-20270102-2000", execution_id="EXEC-20270102-2001"):
    key = h.gen_key()
    doc = h.make_decision(decision_id=decision_id)
    p, s = h.sign_decision(key, doc)
    rev = h.make_revocation_ledger(os.path.join(h.root, "revocations"))
    args = ["bash", APPLY, "--execute", "--confirm-token", "APPLY-IAAS-ENV-BOUNDARY-01-B",
            "--hk-decision", p, "--hk-signature", s, "--hk-allowed-signers", key["signers"],
            "--hk-revocations-dir", rev, "--hk-consume-ledger", h.consume_dir,
            "--execution-id", execution_id, "--expected-case", DEFAULT_CASE,
            "--expected-commit", TEST_COMMIT, "--expected-manifest-sha256", TEST_MANIFEST_SHA,
            "--expected-host", h.host_id, "--hk-now", NOW]
    return h.run(args, who="opc")


def own(h, path):
    db = h.read_fake_json("ownership.json")
    return db.get(path)


# ---------------------------------------------------------------------------
def compliant_permission_matrix_passes(h):
    h.install_boundary_state()
    r, rep = run_verify(h)
    assert r.returncode == 0, (r.stdout[-400:], r.stderr[-300:])
    ck = checks(rep)
    for cid in ("host_audit_run_dir_rwx", "host_audit_input_dir_readonly", "host_audit_etc_iaas_traverse",
                "host_audit_denied_prestate", "host_audit_denied_sudoers", "host_original_auth_unreadable"):
        assert ck[cid]["status"] == "PASS", (cid, ck[cid])
    return "compliant permission matrix: all six access-matrix checks PASS"


def broken_permissions_detected(h):
    cases = [
        ("etc_iaas_0700_root", lambda hh: hh.set_owner(hh.etc_iaas, "root", "root", "700"),
         "host_audit_etc_iaas_traverse"),
        ("run_root_group_readable", lambda hh: hh.set_owner(hh.run_root, "iaas-audit", "iaas-audit", "750"),
         "host_audit_run_dir_rwx"),
        ("input_group_writable", lambda hh: hh.set_owner(hh.input_dir, "root", "iaas-audit", "770"),
         "host_audit_input_dir_readonly"),
        ("prestate_group_traversable", lambda hh: hh.set_owner(hh.prestate, "root", "iaas-audit", "750"),
         "host_audit_denied_prestate"),
        ("opc_auth_world_readable", lambda hh: (hh.set_owner(hh.home_opc, "opc", "opc", "755"), hh.set_owner(os.path.join(hh.home_opc, ".codex", "auth.json"), "opc", "opc", "644")),
         "host_original_auth_unreadable"),
    ]
    for label, mutate, cid in cases:
        hh = Env(os.path.join(h.root, label))
        hh.install_boundary_state()
        mutate(hh)
        r, rep = run_verify(hh)
        if rep is None:
            # the verifier itself refuses a run root that is not mode 700 (fail-closed)
            assert cid == "host_audit_run_dir_rwx" and r.returncode == 5 and "E_RUNROOT" in r.stderr, (label, r.returncode, r.stderr[-200:])
            continue
        c = checks(rep)[cid]
        assert c["status"] == "FAIL", (label, cid, c)
        assert rep["overall"] != "PASS" and r.returncode != 0
    return "misconfigurations (etc/iaas 0700, run 0750, input 0770, prestate 0750, opc auth 0644) each FAIL"


def apply_sets_exact_permissions(h):
    h.remove_audit_identity()
    r = apply_exec(h)
    assert r.returncode == 0, (r.stdout[-500:], r.stderr[-800:])
    expected = {
        os.path.join(h.host, "srv", "iaas"): ("root", "iaas-audit", "750"),
        h.input_dir: ("root", "iaas-audit", "750"),
        h.run_root: ("iaas-audit", "iaas-audit", "700"),
        h.intake_dir: ("root", "iaas-audit", "1730"),
        h.etc_iaas: ("root", "iaas-audit", "750"),
        h.egress_conf: ("root", "iaas-audit", "640"),
        h.evidence: ("root", "iaas-audit", "750"),
        h.prestate: ("root", "root", "700"),
        h.consume_dir: ("root", "root", "700"),
        os.path.join(h.host, "usr", "local", "sbin", "iaas-collector"): ("root", "root", "755"),
        os.path.join(h.host, "etc", "sudoers.d", "90-iaas-collector"): ("root", "root", "440"),
        os.path.join(h.host, "usr", "local", "lib", "iaas", "expected-ids.manifest.json"): ("root", "root", "644"),
    }
    udb = h.read_fake_json("users.json")
    names = {v["uid"]: k for k, v in udb["users"].items()}
    gnames = {v: k for k, v in udb["groups"].items()}
    for path, (owner, group, mode) in expected.items():
        e = own(h, path)
        assert e is not None, "no ownership recorded for %s" % path
        assert names.get(e["uid"]) == owner and gnames.get(e["gid"]) == group and e["mode"] == mode, (path, e, owner, group, mode)
    return "apply installed exact owner/group/mode (parents traversable, etc+iaas 750/640, run 700, intake 1730, evidence 750, prestate 700)"


def apply_refuses_non_traversable_parent(h):
    h.remove_audit_identity()
    h.set_owner(os.path.join(h.host, "srv"), "root", "root", "750")
    r = apply_exec(h)
    assert r.returncode == 21 and "E_PARENT" in r.stderr, (r.returncode, r.stderr[-400:])
    assert not os.path.exists(os.path.join(h.host, "srv", "iaas"))
    return "non-traversable parent (/srv 0750) => preflight E_PARENT rc21, zero changes"


# ---------------------------------------------------------------------------
# verifier output -> collector input contract
# ---------------------------------------------------------------------------
def raw_report_without_envelope_rejected_then_envelope_accepted(h):
    h.install_boundary_state()
    case = DEFAULT_CASE
    evdir = os.path.join(h.root, "evidence")
    os.makedirs(evdir, mode=0o700, exist_ok=True)
    consume_dir = os.path.join(h.root, "iaas-decisions", "consumed")
    exec_id = "EXEC-20270102-2001"
    did = "HK-DEC-20270102-2000"
    dsha = "a" * 64
    _rec, cons_sha = h.write_consumption(consume_dir, did, dsha, exec_id)
    # apply-prep-01 (EB-P03): the collector binds the envelope host to the
    # installer's apply report (root-only prestate evidence) + measured host.
    h.write_apply_report(evdir, exec_id, did, dsha, consumption_file_sha256=cons_sha)
    # GF-R05: the report is generated inside this bound execution (probe-time
    # execution context published by the installer) so the report itself
    # carries decision/execution/host/target/raw-results identity.
    ctx_doc = {
        "schema": "iaas.execution_context.1", "case_id": case, "decision_id": did,
        "decision_sha256": dsha, "execution_id": exec_id, "target_commit": TEST_COMMIT,
        "target_manifest_sha256": TEST_MANIFEST_SHA, "target_host": h.host_id,
        "consumption_file_sha256": cons_sha, "consumed_at_utc": _rec["consumed_at"],
        "installed_at_utc": "2027-01-02T00:20:30Z",
    }
    h.write_file(os.path.join(h.etc_iaas, "execution-context.json"), json.dumps(ctx_doc, indent=2) + "\n",
                 "root", "root", "644")
    r, rep = run_verify(h)
    assert r.returncode == 0
    envvars = {"IAAS_EVIDENCE_DIR": evdir, "IAAS_INTAKE_DIR": h.intake_dir, "IAAS_COLLECTOR_TEST": "1"}
    # (1) the raw negative-check report (no envelope) is rejected by the collector
    raw_path = os.path.join(h.intake_dir, "raw-report.json")
    shutil.copyfile(os.path.join(h.root, "report.json"), raw_path)
    os.chmod(raw_path, 0o600)
    r_raw = h.run(["sudo", "-n", h.collector, "append", case, raw_path], who="iaas-audit", env=envvars)
    assert r_raw.returncode != 0, "raw report without envelope must be rejected: %s" % r_raw.stdout
    # (2) wrapped in the standard event envelope bound to the ACTUAL report,
    # its aggregate and the REAL consumption record -> accepted
    raw_result = rep
    aggregate = {
        "expected": rep["counts"]["expected"], "actual": rep["counts"]["actual"],
        "pass": rep["counts"]["PASS"], "fail": rep["counts"]["FAIL"],
        "skip": rep["counts"]["SKIP"], "probe_error": rep["counts"]["PROBE_ERROR"],
        "incomplete": rep["counts"]["INCOMPLETE"],
        "overall": rep["overall"], "verdict": rep["verdict"], "evidence_complete": rep["evidence_complete"],
    }
    env = {
        "schema": "iaas.event_envelope.1", "event_id": "EVT-N04-E2E-0001",
        "event": "NEGATIVE_CHECKS_RESULT", "evidence_kind": "SUBMITTER_ASSERTED_EVENT",
        "case_id": case, "run_id": "neg-e2e", "execution_ref": exec_id,
        "approval_ref": {"decision_id": did, "decision_sha256": dsha, "execution_id": exec_id},
        "target_version": {"package": "iaas-env-boundary-01-os-val-prep-20270102", "manifest_sha256": TEST_MANIFEST_SHA, "commit": TEST_COMMIT},
        "target_host": h.host_id,
        "raw_result_sha256": canon(raw_result), "aggregate_sha256": canon(aggregate),
        "ledger_head_sha256": "0" * 64, "issuer": {"role": "iaas-audit", "uid": 1001},
        "issued_at": "2099-01-01T00:00:00Z", "payload": {"raw_result": raw_result, "aggregate": aggregate},
    }
    envp = os.path.join(h.intake_dir, "envelope.json")
    with open(envp, "w", encoding="utf-8") as fh:
        json.dump(env, fh, ensure_ascii=False)
    os.chmod(envp, 0o600)
    r_env = h.run(["sudo", "-n", h.collector, "append", case, envp], who="iaas-audit", env=envvars)
    assert r_env.returncode == 0, r_env.stdout + r_env.stderr
    out = json.loads(r_env.stdout)
    assert out["ok"] is True and out["seq"] == 1 and out["readback_verified"] is True
    # (3) post-append readback: verify ledger and confirm original result binding
    r_ver = h.run([h.collector, "verify", case], who="iaas-audit", env=envvars)
    assert r_ver.returncode == 0
    v = json.loads(r_ver.stdout)
    assert v["ok"] is True and v["count"] == 1 and v["head_sha256"] == out["sha256"]
    ledger = open(os.path.join(evdir, case + ".jsonl"), encoding="utf-8").read().strip().splitlines()
    rec = json.loads(ledger[0])
    assert rec["data"]["raw_result_sha256"] == canon(raw_result)
    assert rec["data"]["payload"]["raw_result"]["verdict"] == "OFFLINE_BOUNDARY_TEST_PASS"
    return "raw report rejected (no envelope); enveloped result bound to real consumption record accepted seq=1 readback ok; ledger binds report sha"


def apply_then_verify_then_collect_e2e(h):
    """R1-PATCH-01 (EB-R1-01 / EB-R1-04): the ACTUAL approval-card command flow
    end to end, with NO test-only environment variable:
      apply (opc) -> root-only consumption -> installed
      iaas-verify-boundary-negatives (iaas-audit, card args)
      -> envelope derived from the real decision/consumption/report
      -> sudo -n /usr/local/sbin/iaas-collector append (iaas-audit via sudoers)
      -> collector verify + head against the root-only consumption ledger."""
    h.remove_audit_identity()
    r = apply_exec(h)
    assert r.returncode == 0, (r.stdout[-400:], r.stderr[-800:])
    decision_path = os.path.join(h.root, "decisions", "HK-DEC-20270102-2000", "decision.json")
    decision_sha = hashlib.sha256(open(decision_path, "rb").read()).hexdigest()
    cons_path = os.path.join(h.consume_dir, "HK-DEC-20270102-2000.consumed.json")
    assert os.path.isfile(cons_path)
    assert json.load(open(cons_path))["consumed_by_uid"] == 0, "consumption must be performed as root"
    # card step 2: installed verifier, card arguments only
    installed_verify = os.path.join(h.host, "usr", "local", "sbin", "iaas-verify-boundary-negatives")
    report = os.path.join(h.root, "negative-report.json")
    rv = h.run([installed_verify, "--mode", "option-b", "--stage", "build",
                "--blocked-probe-ip", BLOCKED_V4, "--report", report], who="iaas-audit")
    assert rv.returncode == 0, (rv.stdout[-600:], rv.stderr[-800:])
    rep = json.load(open(report, encoding="utf-8"))
    assert rep["overall"] == "PASS" and rep["counts"]["PASS"] == 24 and rep["counts"]["expected"] == 24, rep["counts"]
    # build the envelope from the ACTUAL artifacts of this execution
    exec_id = "EXEC-20270102-2001"
    aggregate = {
        "expected": rep["counts"]["expected"], "actual": rep["counts"]["actual"],
        "pass": rep["counts"]["PASS"], "fail": rep["counts"]["FAIL"],
        "skip": rep["counts"]["SKIP"], "probe_error": rep["counts"]["PROBE_ERROR"],
        "incomplete": rep["counts"]["INCOMPLETE"],
        "overall": rep["overall"], "verdict": rep["verdict"], "evidence_complete": rep["evidence_complete"],
    }
    env = {
        "schema": "iaas.event_envelope.1", "event_id": "EVT-N04-APPLY-0001",
        "event": "NEGATIVE_CHECKS_RESULT", "evidence_kind": "SUBMITTER_ASSERTED_EVENT",
        "case_id": DEFAULT_CASE, "run_id": "neg-after-apply", "execution_ref": exec_id,
        "approval_ref": {"decision_id": "HK-DEC-20270102-2000", "decision_sha256": decision_sha, "execution_id": exec_id},
        "target_version": {"package": "iaas-env-boundary-01-os-val-prep-20270102", "manifest_sha256": TEST_MANIFEST_SHA, "commit": TEST_COMMIT},
        "target_host": h.host_id,
        "raw_result_sha256": canon(rep), "aggregate_sha256": canon(aggregate),
        "ledger_head_sha256": "0" * 64, "issuer": {"role": "iaas-audit", "uid": 1001},
        "issued_at": "2099-01-01T00:00:00Z", "payload": {"raw_result": rep, "aggregate": aggregate},
    }
    envp = os.path.join(h.intake_dir, "envelope-after-apply.json")
    with open(envp, "w", encoding="utf-8") as fh:
        json.dump(env, fh)
    h.set_owner(envp, "iaas-audit", "iaas-audit", "600")
    # card step 3: the collector is invoked through sudo as iaas-audit (the
    # sudoers fragment allows exactly `/usr/local/sbin/iaas-collector append *`).
    # NO IAAS_COLLECTOR_TEST / NO path override: real identity checks apply.
    rc = h.run(["sudo", "-n", h.collector, "append", DEFAULT_CASE, envp], who="iaas-audit")
    assert rc.returncode == 0, rc.stdout + rc.stderr
    outj = json.loads(rc.stdout)
    assert outj["ok"] is True and outj["seq"] == 1 and outj["readback_verified"] is True
    assert outj.get("governed_result_classification") == "PASS_CLAIM_INDEPENDENTLY_VERIFIED", outj
    # EB-P02: the audit user cannot run verify/head directly against the
    # root-only consumption ledger; the card uses `sudo -n ... verify|head`.
    rn = h.run([h.collector, "verify", DEFAULT_CASE], who="iaas-audit")
    assert rn.returncode == 3 and "ROOT_REQUIRED" in rn.stdout, (rn.returncode, rn.stdout)
    rv2 = h.run(["sudo", "-n", h.collector, "verify", DEFAULT_CASE], who="iaas-audit")
    assert rv2.returncode == 0, rv2.stdout + rv2.stderr
    vj = json.loads(rv2.stdout)
    assert vj["ok"] is True and vj["head_sha256"] == outj["sha256"]
    assert vj["independent_pass_promoted"] is False
    rh = h.run(["sudo", "-n", h.collector, "head", DEFAULT_CASE], who="iaas-audit")
    assert rh.returncode == 0 and json.loads(rh.stdout)["head_sha256"] == outj["sha256"], rh.stdout
    ledger = open(os.path.join(h.evidence, DEFAULT_CASE + ".jsonl"), encoding="utf-8").read().strip().splitlines()
    assert json.loads(ledger[0])["data"]["raw_result_sha256"] == canon(rep)
    return "card-flow E2E without test env: apply->root consume->installed verify 24/24->envelope from real artifacts->sudo collector append+verify+head; direct unprivileged verify refused ROOT_REQUIRED"


TESTS = [
    ("compliant_permission_matrix_passes", compliant_permission_matrix_passes),
    ("broken_permissions_detected", broken_permissions_detected),
    ("apply_sets_exact_permissions", apply_sets_exact_permissions),
    ("apply_refuses_non_traversable_parent", apply_refuses_non_traversable_parent),
    ("raw_report_without_envelope_rejected_then_envelope_accepted", raw_report_without_envelope_rejected_then_envelope_accepted),
    ("apply_then_verify_then_collect_e2e", apply_then_verify_then_collect_e2e),
]
