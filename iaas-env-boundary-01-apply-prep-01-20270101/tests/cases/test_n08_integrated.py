#!/usr/bin/env python3
"""R1-PATCH-01: EB-R1-04 integrated negative-check coupling and
approval -> consumption -> execution -> evidence chain tests."""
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


def run_verify(h, env=None, report=None):
    h.install_boundary_state()
    report = report or os.path.join(h.root, "report.json")
    r = h.run(["bash", VERIFY, "--mode", "option-b", "--stage", "build", "--run-root", h.run_root,
               "--input-dir", h.input_dir, "--runner", h.runner, "--expected-manifest", MANIFEST,
               "--report", report, "--blocked-probe-ip", BLOCKED_V4], who="iaas-audit", env=env)
    rep = json.load(open(report, encoding="utf-8")) if os.path.exists(report) else None
    return r, rep, report


def apply_exec(h, decision_id="HK-DEC-20270102-9000", execution_id="EXEC-20270102-9001"):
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
    return h.run(args, who="opc"), p


# ---------------------------------------------------------------------------
def timeout_without_policy_drop_evidence_is_incomplete(h):
    # probe says DENIED_DROP_TIMEOUT but the policy drop counter never advanced
    # (e.g. a network outage, not a policy denial) -> INCOMPLETE, never PASS
    r, rep, _ = run_verify(h, env={"TEST_BWRAP_COUNTER": "0"})
    ck = checks(rep)
    assert ck["client_host_loopback_blocked"]["status"] == "INCOMPLETE", ck["client_host_loopback_blocked"]
    assert ck["client_unapproved_egress_blocked"]["status"] == "INCOMPLETE", ck["client_unapproved_egress_blocked"]
    assert "policy_drop_evidence" in ck["client_unapproved_egress_blocked"]["detail"]
    assert rep["overall"] == "INCOMPLETE" and rep["verdict"] == "INCOMPLETE", rep["overall"]
    assert rep["counts"]["INCOMPLETE"] == 2 and rep["evidence_complete"] is False
    assert r.returncode != 0
    # contrasting: with the kernel drop counter advancing the same probes PASS
    hh = Env(os.path.join(h.root, "with-counter"))
    r2, rep2, _ = run_verify(hh)
    assert r2.returncode == 0 and rep2["overall"] == "PASS"
    assert checks(rep2)["client_unapproved_egress_blocked"]["detail"].find("policy_drop_delta_") >= 0
    return "timeout without policy drop-counter evidence => INCOMPLETE (not PASS); with counter delta >=1 => PASS"


def policy_observation_unavailable_is_incomplete(h):
    h.install_boundary_state()
    report = os.path.join(h.root, "report.json")
    # remove the applied nft table: policy verification fails, probes cannot be
    # attributed to the IAAS policy
    rd = h.run(["sudo", "-n", "nft", "delete", "table", "inet", "iaas_egress"], who="opc")
    assert rd.returncode == 0
    r = h.run(["bash", VERIFY, "--mode", "option-b", "--stage", "build", "--run-root", h.run_root,
               "--input-dir", h.input_dir, "--runner", h.runner, "--expected-manifest", MANIFEST,
               "--report", report, "--blocked-probe-ip", BLOCKED_V4], who="iaas-audit")
    rep = json.load(open(report, encoding="utf-8"))
    ck = checks(rep)
    # the runner itself refuses to launch the client sandbox when the applied
    # policy cannot be verified (E_EGRESS_STATE rc13) -> the negative probe is
    # PROBE_ERROR (fail-closed), never PASS
    c = ck["client_unapproved_egress_blocked"]
    assert c["status"] in ("PROBE_ERROR", "INCOMPLETE"), c
    assert "runner_rc_13" in c["detail"]
    assert ck["host_egress_allowlist_verified"]["status"] == "FAIL"
    assert rep["overall"] != "PASS" and r.returncode != 0
    return "nft policy absent => policy observation FAIL; client probe refused fail-closed (runner rc13, PROBE_ERROR); overall not PASS"


def dns_resolv_conf_present_is_incomplete(h):
    r, rep, _ = run_verify(h, env={"TEST_BWRAP_DNS": "resolv"})
    ck = checks(rep)
    assert ck["client_dns_blocked"]["status"] == "INCOMPLETE", ck["client_dns_blocked"]
    assert "resolv.conf present" in ck["client_dns_blocked"]["detail"]
    assert rep["overall"] == "INCOMPLETE" and r.returncode != 0
    return "DNS failure with resolv.conf present in sandbox => INCOMPLETE (ambiguous), never PASS"


def synthetic_auth_separated_and_tool_blind(h):
    r, rep, _ = run_verify(h)
    assert r.returncode == 0 and rep["overall"] == "PASS", (r.stdout[-400:], r.stderr[-400:])
    ck = checks(rep)
    assert ck["tool_synthetic_auth_not_visible"]["status"] == "PASS"
    calls = [json.loads(l) for l in open(os.path.join(h.fake_sys, "bwrap_calls.jsonl")).read().splitlines()]
    tool_calls = [c for c in calls if c["zone"] == "tool"]
    client_calls = [c for c in calls if c["zone"] == "client"]
    assert tool_calls and client_calls
    # tool zone never receives the credential fixture path/dir (the tool probe
    # scripts only NAME the forbidden host credential paths to assert absence)
    for c in tool_calls:
        joined = " ".join(c["argv"])
        assert "verify-credential" not in joined, c["argv"]
        for m in c["mounts"]:
            assert "verify-credential" not in m[1] and "verify-credential" not in m[2], m
            assert not (m[2] == "/codex-home" or m[2].startswith("/codex-home/")), m
    # the /input mount never points at a directory that contains auth.json
    input_srcs = {m[1] for c in tool_calls for m in c["mounts"] if m[0] == "--ro-bind" and m[2] == "/input"}
    assert input_srcs
    for src in input_srcs:
        assert not os.path.exists(os.path.join(src, "auth.json")), "auth fixture leaked into shared input dir"
    # client zone gets the isolated credential via --auth-file only
    ok_client = False
    for c in client_calls:
        for m in c["mounts"]:
            if m[0] == "--ro-bind" and "verify-credential" in m[1] and m[2] == "/codex-home/auth.json":
                ok_client = True
                assert not m[1].startswith(tuple(input_srcs))
    assert ok_client, "client zone did not receive the isolated synthetic credential"
    # credential fixture directory is removed at exit
    assert not any(name.startswith("verify-credential-") for name in os.listdir(h.run_root)), os.listdir(h.run_root)
    # a leak into the tool zone fails the new check
    hh = Env(os.path.join(h.root, "leak"))
    r2, rep2, _ = run_verify(hh, env={"TEST_BWRAP_AUTH_LEAK": "1"})
    assert checks(rep2)["tool_synthetic_auth_not_visible"]["status"] == "FAIL"
    assert rep2["overall"] == "FAIL" and r2.returncode != 0
    return "synthetic credential lives outside shared /input (client-only); tool zone cannot observe marker; leak => FAIL; fixture removed at exit"


# ---------------------------------------------------------------------------
def e2e_chain_rejects_inconsistent_references(h):
    h.remove_audit_identity()
    r, decision_path = apply_exec(h)
    assert r.returncode == 0, (r.stdout[-400:], r.stderr[-800:])
    decision_sha = hashlib.sha256(open(decision_path, "rb").read()).hexdigest()
    installed_verify = os.path.join(h.host, "usr", "local", "sbin", "iaas-verify-boundary-negatives")
    report = os.path.join(h.root, "negative-report.json")
    rv = h.run([installed_verify, "--mode", "option-b", "--stage", "build",
                "--blocked-probe-ip", BLOCKED_V4, "--report", report], who="iaas-audit")
    assert rv.returncode == 0, (rv.stdout[-500:], rv.stderr[-600:])
    rep = json.load(open(report, encoding="utf-8"))
    assert rep["overall"] == "PASS" and rep["counts"]["PASS"] == 24
    agg = {
        "expected": rep["counts"]["expected"], "actual": rep["counts"]["actual"],
        "pass": rep["counts"]["PASS"], "fail": rep["counts"]["FAIL"], "skip": rep["counts"]["SKIP"],
        "probe_error": rep["counts"]["PROBE_ERROR"], "incomplete": rep["counts"]["INCOMPLETE"],
        "overall": rep["overall"], "verdict": rep["verdict"], "evidence_complete": rep["evidence_complete"],
    }
    exec_id = "EXEC-20270102-9001"
    did = "HK-DEC-20270102-9000"
    base_env = {
        "schema": "iaas.event_envelope.1", "event_id": "EVT-E2E-0001",
        "event": "NEGATIVE_CHECKS_RESULT", "evidence_kind": "SUBMITTER_ASSERTED_EVENT",
        "case_id": DEFAULT_CASE, "run_id": "neg-e2e", "execution_ref": exec_id,
        "approval_ref": {"decision_id": did, "decision_sha256": decision_sha, "execution_id": exec_id},
        "target_version": {"package": "iaas-env-boundary-01-apply-prep-01-20270101",
                           "manifest_sha256": TEST_MANIFEST_SHA, "commit": TEST_COMMIT},
        "target_host": h.host_id,
        "raw_result_sha256": canon(rep), "aggregate_sha256": canon(agg),
        "ledger_head_sha256": "0" * 64, "issuer": {"role": "iaas-audit", "uid": 1001},
        "issued_at": "2027-01-02T00:40:00Z", "payload": {"raw_result": rep, "aggregate": agg},
    }
    intake = h.intake_dir
    os.makedirs(intake, exist_ok=True)

    def try_append(env, name):
        env = json.loads(json.dumps(env))
        if name != "valid.json":
            env["ledger_head_sha256"] = out["sha256"]
        if "aggregate_sha256" in env and env["payload"].get("aggregate") is not None:
            env["aggregate_sha256"] = canon(env["payload"]["aggregate"])
        if env["payload"].get("raw_result") is not None:
            env["raw_result_sha256"] = canon(env["payload"]["raw_result"])
        path = os.path.join(intake, name)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(env, fh)
        h.set_owner(path, "iaas-audit", "iaas-audit", "600")
        return h.run(["sudo", "-n", h.collector, "append", DEFAULT_CASE, path], who="iaas-audit")

    # valid envelope built ONLY from the real artifacts of this execution
    r_ok = try_append(base_env, "valid.json")
    assert r_ok.returncode == 0, r_ok.stdout + r_ok.stderr
    out = json.loads(r_ok.stdout)
    assert out["seq"] == 1 and out["readback_verified"] is True

    def mutate(fn, event_id):
        e = json.loads(json.dumps(base_env))
        e["event_id"] = event_id
        fn(e)
        return e

    negatives = [
        ("other_exec_approval_ref", mutate(lambda e: e.update(approval_ref=dict(e["approval_ref"], execution_id="EXEC-20270102-9999")), "EVT-NEG-0001"), "EVIDENCE_APPROVAL_EXECUTION_MISMATCH"),
        ("exec_ref_mismatch", mutate(lambda e: e.update(execution_ref="EXEC-20270102-9999"), "EVT-NEG-0002"), "EVIDENCE_EXECUTION_REF_MISMATCH"),
        ("nonexistent_consumption", mutate(lambda e: e.update(approval_ref=dict(e["approval_ref"], decision_id="HK-DEC-20270102-8888")), "EVT-NEG-0003"), "EVIDENCE_APPROVAL_NOT_CONSUMED"),
        ("wrong_decision_sha", mutate(lambda e: e.update(approval_ref=dict(e["approval_ref"], decision_sha256="c" * 64)), "EVT-NEG-0004"), "EVIDENCE_APPROVAL_DECISION_SHA_MISMATCH"),
        ("wrong_target_manifest", mutate(lambda e: e["target_version"].update(manifest_sha256="d" * 64), "EVT-NEG-0005"), "EVIDENCE_TARGET_VERSION_MISMATCH"),
        ("wrong_target_commit", mutate(lambda e: e["target_version"].update(commit="c" * 40), "EVT-NEG-0006"), "EVIDENCE_TARGET_VERSION_MISMATCH"),
        ("agg_semantic", mutate(lambda e: e["payload"].update(aggregate=dict(agg, **{"pass": 23})), "EVT-NEG-0007"), "EVIDENCE_AGGREGATE_SEMANTIC_MISMATCH:pass"),
        ("kind_promoted_to_observation", mutate(lambda e: e.update(evidence_kind="COLLECTOR_OBSERVED_EVENT"), "EVT-NEG-0008"), "EVIDENCE_KIND_NOT_SUBMITTABLE"),
        ("issued_before_consumption", mutate(lambda e: e.update(issued_at="2027-01-01T00:00:00Z"), "EVT-NEG-0009"), "EVIDENCE_ISSUED_BEFORE_CONSUMPTION"),
    ]
    for label, env, code in negatives:
        rr = try_append(env, "bad-%s.json" % label)
        assert rr.returncode != 0, (label, rr.stdout)
        outj = json.loads(rr.stdout.strip().splitlines()[-1])
        assert code in outj["reason_codes"], (label, outj["reason_codes"])
    hd = h.run(["sudo", "-n", h.collector, "head", DEFAULT_CASE], who="iaas-audit")
    hdj = json.loads(hd.stdout)
    assert hdj["ok"] is True and hdj["count"] == 1 and hdj["head_sha256"] == out["sha256"]
    vj = json.loads(h.run(["sudo", "-n", h.collector, "verify", DEFAULT_CASE], who="iaas-audit").stdout)
    assert vj["ok"] is True and vj["independent_pass_promoted"] is False and vj["count"] == 1
    return "valid artifact-derived envelope accepted; 9 inconsistent references (other exec, no consumption, sha, target, semantic agg, promotion, timing) rejected; ledger stays 1"


TESTS = [
    ("timeout_without_policy_drop_evidence_is_incomplete", timeout_without_policy_drop_evidence_is_incomplete),
    ("policy_observation_unavailable_is_incomplete", policy_observation_unavailable_is_incomplete),
    ("dns_resolv_conf_present_is_incomplete", dns_resolv_conf_present_is_incomplete),
    ("synthetic_auth_separated_and_tool_blind", synthetic_auth_separated_and_tool_blind),
    ("e2e_chain_rejects_inconsistent_references", e2e_chain_rejects_inconsistent_references),
]
