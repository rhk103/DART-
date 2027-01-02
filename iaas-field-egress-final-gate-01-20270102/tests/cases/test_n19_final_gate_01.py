#!/usr/bin/env python3
"""IAAS-FIELD-EGRESS-FINAL-GATE-01 (Astra v14.50 PATCH-G01 / PATCH-G02).

Counterexample -> patched refusal tests, all offline in temporary roots
(synthetic fixtures + ephemeral Ed25519 keys, no VM, no external network, $0).

PATCH-G01 (approval execution order / destination preparation / limits /
restoration):
  * non-empty allowlist preparation is refused before decision B is consumed;
  * it succeeds only after consumption, for the approved scope only;
  * a non-global/unresolved/unapplicable destination keeps default-deny;
  * verify refuses to probe when destination preparation fails;
  * post-run restore returns the default block state with fsynced evidence.

PATCH-G02 (finish evidence final integrity / state durability / least privilege):
  * start-state durability failure blocks probe start (0 probe connections);
  * finish-state durability failure leaves recovery_required and blocks PASS;
  * binder directly crosschecks protected finish state vs actual report bytes
    and counters/outcome/limit_abort (tamper => binding refusal);
  * aborted/failed evidence is preserved raw and never promoted to PASS;
  * claim/finish input paths restricted to the approved intake area; probe-state
    returns minimal fields only;
  * no automatic re-run and no automatic re-append.
"""
from __future__ import annotations

import hashlib
import ipaddress
import json
import os
import sys

from harness import (SCRIPTS, PKG, Env, DEFAULT_CASE, TEST_COMMIT, TEST_MANIFEST_SHA,
                     TEST_PROBE_SCRIPT_SHA, APPROVED_HOST, APPROVED_V4, APPROVED_V6,
                     PRIVATE_V4, BLOCKED_V4)
from test_n18_exec_ready_r1_patch import (non_dart_env, run_verify, write_apply_ctx,
                                          write_egress_ctx, write_probe_input,
                                          egress_probe_call_count, probe_calls)

BIND = os.path.join(PKG, "04-GOVERNED-LEDGER-BINDING", "iaas-governed-bind.py")
WORK_ID = "IAAS-FIELD-EGRESS-FINAL-GATE-01"
OTHER_GLOBAL_V4 = str(ipaddress.ip_address(0x5DB8D823))
FE_DEC = "HK-DEC-20270102-1901"
FE_EXEC = "EXEC-20270102-1903"
APPLY_DEC = "HK-DEC-20270102-1900"
APPLY_EXEC = "EXEC-20270102-1902"
APPLY_DEC_SHA = "1" * 64
WIN_FROM = "2027-01-01T00:00:00Z"
WIN_UNTIL = "2027-01-03T00:00:00Z"
CONSUMED_AT = "2027-01-01T00:00:00Z"


def sha_file(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def conf_hosts(h):
    return [ln.split("#", 1)[0].strip() for ln in open(h.egress_conf, encoding="utf-8")
            if ln.split("#", 1)[0].strip()]


def nft_table(h):
    return h.read_fake_json("nft.json")["tables"].get("inet iaas_egress")


def nft_sets(h):
    t = nft_table(h)
    return (t or {}).get("sets", {})


def install_decision_b(h, scope, decision_id=FE_DEC, exec_id=FE_EXEC,
                       decision_sha=None, consumption=True):
    """Write a root-only consumption record for a FIELD_EGRESS_APPROVAL decision B
    and its fixed egress approval context (no real HK signature is claimed here;
    the binder decision-file test signs a real fixture decision)."""
    dsha = decision_sha or "3" * 64
    if consumption:
        rec = {
            "schema": "iaas.hk_decision_consumption.2",
            "decision_id": decision_id, "decision_sha256": dsha,
            "decision_type": "FIELD_EGRESS_APPROVAL", "verified_action": "field-egress-probe",
            "case_id": DEFAULT_CASE, "execution_id": exec_id,
            "target_host": h.host_id, "target_commit": TEST_COMMIT,
            "target_manifest_sha256": TEST_MANIFEST_SHA,
            "consumed_by_uid": 0, "consumed_at": CONSUMED_AT,
        }
        payload = (json.dumps(rec, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
        os.makedirs(h.consume_dir, mode=0o700, exist_ok=True)
        h.set_owner(h.consume_dir, "root", "root", "700")
        p = os.path.join(h.consume_dir, decision_id + ".consumed.json")
        with open(p, "wb") as fh:
            fh.write(payload)
        h.set_owner(p, "root", "root", "600")
        cons_sha = hashlib.sha256(payload).hexdigest()
    else:
        cons_sha = "4" * 64
    psha = h.destination_policy_sha(scope)
    ctx = {
        "schema": "iaas.egress_approval_context.1", "case_id": DEFAULT_CASE,
        "decision_id": decision_id, "decision_sha256": dsha,
        "decision_type": "FIELD_EGRESS_APPROVAL", "verified_action": "field-egress-probe",
        "execution_id": exec_id, "target_host": h.host_id,
        "target_commit": TEST_COMMIT, "target_manifest_sha256": TEST_MANIFEST_SHA,
        "package": WORK_ID, "consumption_file_sha256": cons_sha,
        "field_egress_scope": scope,
        "approved_destination_policy_sha256": psha, "approved_probe_policy_sha256": psha,
        "approved_probe_script_sha256": scope["approved_probe_script_sha256"],
        "valid_from": WIN_FROM, "valid_until": WIN_UNTIL,
        "max_http_requests": 1, "automatic_retry_count": 0,
    }
    cp = os.path.join(h.etc_iaas, "egress-approval-context.json")
    h.write_file(cp, json.dumps(ctx, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
                 "root", "root", "644")
    return cp, ctx, cons_sha


def setup_bound_fixture(h, scope_kwargs=None, destinations=None):
    """Empty allowlist + table (default deny) + synthetic consumed decision B
    whose approved destination scope is the given/derived scope. No allowlist
    host is prepared here: destination preparation must happen after consumption."""
    h.install_boundary_state(allowlist_text="# empty allowlist\n", approval_fixture=False)
    _rec, acons = h.write_consumption(
        h.consume_dir, APPLY_DEC, APPLY_DEC_SHA, APPLY_EXEC, case_id=DEFAULT_CASE,
        host=h.host_id, commit=TEST_COMMIT, manifest_sha=TEST_MANIFEST_SHA,
        decision_type="EXECUTION_APPROVAL", verified_action="apply-option-b",
        consumed_at=CONSUMED_AT)
    h.write_apply_report(h.evidence, APPLY_EXEC, APPLY_DEC, APPLY_DEC_SHA, case_id=DEFAULT_CASE,
                         host=h.host_id, consumption_file_sha256=acons, consumed_at=CONSUMED_AT)
    write_apply_ctx(h, did=APPLY_DEC, dsha=APPLY_DEC_SHA, exec_id=APPLY_EXEC,
                    cons_sha=acons, consumed_at=CONSUMED_AT)
    kw = dict(scope_kwargs or {})
    if destinations is not None:
        kw["destinations"] = destinations
    scope = h.make_field_egress_scope(host=h.host_id, **kw)
    key = h.gen_key("hk-fe19")
    doc = h.make_decision(decision_id=FE_DEC, decision_type="FIELD_EGRESS_APPROVAL",
                          host=h.host_id, field_egress_scope=scope,
                          valid_from="2027-01-01T00:00:00+00:00",
                          valid_until="2027-01-03T00:00:00+00:00",
                          now_iso="2027-01-01T00:00:00+00:00")
    dec_path, _sig = h.sign_decision(key, doc)
    dsha = sha_file(dec_path)
    cp, ctx, cons_sha = install_decision_b(h, scope, decision_sha=dsha)
    return {"scope": scope, "dec_path": dec_path, "dec_sha": dsha, "dec_id": FE_DEC,
            "exec_id": FE_EXEC, "ctx_path": cp, "ctx": ctx, "cons_sha": cons_sha,
            "apply_dec": APPLY_DEC, "apply_exec": APPLY_EXEC}


def bind_env(h):
    return {"IAAS_GOVERNED_TEST": "1", "IAAS_COLLECTOR_TEST": "1",
            "IAAS_EVIDENCE_DIR": h.evidence, "IAAS_INTAKE_DIR": h.intake_dir,
            "IAAS_CONSUME_LEDGER_DIR": h.consume_dir}


def bind_n19(h, fx, report, results, event_id, extra=None, decision_id=None, name="bind"):
    res_out = os.path.join(h.root, name + "-result.json")
    ext_out = os.path.join(h.root, name + "-extract.json")
    args = [sys.executable, BIND, "--report", report, "--decision-id", decision_id or fx["dec_id"],
            "--package", WORK_ID, "--case-id", DEFAULT_CASE, "--decision-file", fx["dec_path"],
            "--raw-results", results,
            "--collector-cmd", "%s %s" % (sys.executable, h.collector_src),
            "--event-id", event_id, "--run-id", "n19-" + event_id.lower(),
            "--result-out", res_out, "--extract-out", ext_out]
    if extra:
        args += extra
    r = h.run(args, who="opc", env=bind_env(h))
    out = None
    for line in reversed(r.stdout.strip().splitlines()):
        if line.strip().startswith("{"):
            out = json.loads(line)
            break
    return r, out, res_out, ext_out


def claim_doc_from_ctx(h, fx):
    return {
        "schema": "iaas.probe_execution_claim.1", "case_id": DEFAULT_CASE,
        "execution_id": fx["exec_id"], "egress_decision_id": fx["dec_id"],
        "egress_decision_sha256": fx["dec_sha"],
        "egress_context_sha256": sha_file(fx["ctx_path"]),
        "approved_probe_policy_sha256": fx["ctx"]["approved_probe_policy_sha256"],
        "approved_probe_script_sha256": fx["ctx"]["approved_probe_script_sha256"],
    }


def finish_doc_from_ctx(fx, outcome="PROBE_COMPLETED_REPORT_GENERATED", report_sha=None,
                        conn=1, transfer=100, http=1, limit_abort=None):
    return {
        "schema": "iaas.probe_execution_finish.1", "case_id": DEFAULT_CASE,
        "execution_id": fx["exec_id"], "egress_decision_id": fx["dec_id"],
        "egress_context_sha256": sha_file(fx["ctx_path"]), "outcome": outcome,
        "connection_attempts_used": conn, "transfer_bytes_used": transfer,
        "http_requests_used": http, "limit_abort": limit_abort, "report_sha256": report_sha,
    }


def run_full_verify(h, fx, report_name="n19-report.json", env=None, extra_env=None):
    report = os.path.join(h.root, report_name)
    results = os.path.join(h.root, report_name + ".ndjson")
    evid = os.path.join(h.root, report_name + ".evidence.json")
    env2 = dict(non_dart_env())
    if env:
        env2.update(env)
    if extra_env:
        env2.update(extra_env)
    extra = ["--environment-class", "NON_DART_DISPOSABLE_VALIDATION",
             "--evidence-out", evid, "--case-id", DEFAULT_CASE]
    rv, rep, report, results = run_verify(
        h, stage="field-egress", env=env2, report=report, results=results, extra=extra,
        approved_host=fx["scope"]["approved_egress_destinations"][0]["host"])
    return rv, rep, report, results, evid


# ===========================================================================
# PATCH-G01
# ===========================================================================
def g01_destination_preparation_blocked_before_decision_b_and_allowed_after(h):
    """Pre-patch: a root-written allowlist host could be refreshed without any
    consumed decision B. Patched: refresh/verify/init refuse rc13; prepare
    refuses rc13 before consumption; after decision B consumption prepare
    succeeds for the approved scope only and an extra host is refused."""
    h.install_boundary_state(allowlist_text="# empty allowlist\n", approval_fixture=False)
    # (a) before decision B: config tries to allow the (otherwise approved) host
    h.write_file(h.egress_conf, APPROVED_HOST + "\n", "root", "iaas-audit", "640")
    r1 = h.run(["sudo", "-n", h.egress_helper, "refresh"], who="iaas-audit")
    assert r1.returncode == 13 and "E_ALLOWLIST_NOT_APPROVED_BY_DECISION_B" in r1.stderr, (r1.returncode, r1.stderr[-400:])
    assert "DECISION_B_EGRESS_CONTEXT_MISSING" in r1.stderr, r1.stderr[-400:]
    r2 = h.run(["sudo", "-n", h.egress_helper, "verify"], who="iaas-audit")
    assert r2.returncode == 13 and "E_ALLOWLIST_NOT_APPROVED_BY_DECISION_B" in r2.stderr, (r2.returncode, r2.stderr[-400:])
    assert nft_sets(h) == {"approved4": [], "approved6": []}, nft_sets(h)
    # prepare without any consumed decision B is refused too (and does not resolve/write)
    r3 = h.run(["sudo", "-n", h.egress_helper, "prepare"], who="iaas-audit")
    assert r3.returncode == 13 and "E_ALLOWLIST_NOT_APPROVED_BY_DECISION_B" in r3.stderr, (r3.returncode, r3.stderr[-400:])
    assert nft_sets(h) == {"approved4": [], "approved6": []}, nft_sets(h)
    assert not os.path.exists(os.path.join(h.evidence, "egress-preparation"))
    # a consumption record alone without the fixed egress context is not enough
    h.write_file(h.egress_conf, "# empty allowlist\n", "root", "iaas-audit", "640")
    fx_scope = h.make_field_egress_scope(host=h.host_id)
    install_decision_b(h, fx_scope)  # context exists now, consumption exists
    # (b) after decision B consumption: prepare succeeds for approved scope only
    r4 = h.run(["sudo", "-n", h.egress_helper, "prepare"], who="iaas-audit")
    assert r4.returncode == 0 and "egress destination prepared" in r4.stdout, (r4.returncode, r4.stdout, r4.stderr)
    assert "verified=yes" in r4.stdout and "hosts=1" in r4.stdout, r4.stdout
    assert conf_hosts(h) == [APPROVED_HOST], conf_hosts(h)
    assert nft_sets(h)["approved4"] == [APPROVED_V4] and nft_sets(h)["approved6"] == [APPROVED_V6], nft_sets(h)
    r5 = h.run(["sudo", "-n", h.egress_helper, "verify"], who="iaas-audit")
    assert r5.returncode == 0 and "hosts=1" in r5.stdout and "verified=yes" in r5.stdout, r5.stdout
    prep_dir = os.path.join(h.evidence, "egress-preparation")
    pfiles = sorted(os.listdir(prep_dir))
    assert pfiles, "preparation evidence missing"
    pdoc = json.load(open(os.path.join(prep_dir, pfiles[-1]), encoding="utf-8"))
    assert pdoc["schema"] == "iaas.egress_preparation.1" and pdoc["prepared_hosts"] == [APPROVED_HOST]
    assert pdoc["address_acquisition_scope"] == "HOST_SIDE_RESOLVER_GETENT_APPROVED_HOSTS_ONLY"
    assert pdoc["sandbox_dns_scope"] == "PINNED_HOSTS_ONLY"
    assert pdoc["nft_policy_applied_and_verified"] is True
    assert pdoc["consumption_file_sha256"] == sha_file(os.path.join(h.consume_dir, FE_DEC + ".consumed.json"))
    # (c) destination expansion within the same consumed decision B is refused
    dns_db = h.read_fake_json("dns.json")
    dns_db["hosts"]["other.example.test"] = {"v4": [OTHER_GLOBAL_V4], "v6": []}
    h.write_fake_json("dns.json", dns_db)
    h.write_file(h.egress_conf, APPROVED_HOST + "\nother.example.test\n", "root", "iaas-audit", "640")
    r6 = h.run(["sudo", "-n", h.egress_helper, "refresh"], who="iaas-audit")
    assert r6.returncode == 13 and "E_ALLOWLIST_NOT_APPROVED_BY_DECISION_B" in r6.stderr, (r6.returncode, r6.stderr[-400:])
    assert "HOST_SET_MISMATCH" in r6.stderr, r6.stderr[-400:]
    assert nft_sets(h)["approved4"] == [APPROVED_V4], "table sets must stay at the approved scope"
    return ("before decision B: refresh/verify/prepare all refused rc13 E_ALLOWLIST_NOT_APPROVED_BY_DECISION_B "
            "(sets empty); after consumption: prepare rc0 approved host only, approved4 has exactly 1 resolved address, "
            "evidence=%s; extra host refused rc13 HOST_SET_MISMATCH with table unchanged" % pfiles[-1])


def g01_prepare_failure_keeps_default_deny_and_verify_refuses_probe(h):
    # (a) approved host resolves to a non-global address => rc10, nothing applied
    ha = Env(os.path.join(h.root, "nonglobal"))
    ha.install_boundary_state(allowlist_text="# empty allowlist\n", approval_fixture=False)
    scope_a = ha.make_field_egress_scope(host=ha.host_id,
                                         destinations=[{"host": "private.example.test", "protocol": "tcp", "port": 443}])
    install_decision_b(ha, scope_a)
    ra = ha.run(["sudo", "-n", ha.egress_helper, "prepare"], who="iaas-audit")
    assert ra.returncode == 10 and "E_ALLOWLIST_NON_GLOBAL" in ra.stderr, (ra.returncode, ra.stderr[-400:])
    assert conf_hosts(ha) == [] and nft_sets(ha) == {"approved4": [], "approved6": []}
    assert ha.run(["sudo", "-n", ha.egress_helper, "verify"], who="iaas-audit").returncode == 0

    # (b) approved host cannot be resolved => rc11, default deny preserved
    hb = Env(os.path.join(h.root, "unresolved"))
    hb.install_boundary_state(allowlist_text="# empty allowlist\n", approval_fixture=False)
    scope_b = hb.make_field_egress_scope(host=hb.host_id,
                                         destinations=[{"host": "missing.example.test", "protocol": "tcp", "port": 443}])
    install_decision_b(hb, scope_b)
    rb = hb.run(["sudo", "-n", hb.egress_helper, "prepare"], who="iaas-audit")
    assert rb.returncode == 11 and "E_ALLOWLIST_UNRESOLVED" in rb.stderr, (rb.returncode, rb.stderr[-400:])
    assert conf_hosts(hb) == [] and nft_sets(hb) == {"approved4": [], "approved6": []}

    # (c) nft apply/verify failure during prepare => rc14, previous empty config restored
    hc = Env(os.path.join(h.root, "applyfail"))
    hc.install_boundary_state(allowlist_text="# empty allowlist\n", approval_fixture=False)
    fx_c = setup_bound_fixture(hc)
    rc = hc.run(["sudo", "-n", hc.egress_helper, "prepare"], who="iaas-audit",
                env={"TEST_FAKE_NFT_FAIL_ON_APPLY": "1"})
    assert rc.returncode == 14 and "E_DESTINATION_PREPARE_FAILED" in rc.stderr, (rc.returncode, rc.stderr[-400:])
    assert conf_hosts(hc) == [], ("failed prepare must restore the previous default-deny config", conf_hosts(hc))
    assert nft_sets(hc) == {"approved4": [], "approved6": []}
    rvc = hc.run(["sudo", "-n", hc.egress_helper, "verify"], who="iaas-audit")
    assert rvc.returncode == 0 and "hosts=0" in rvc.stdout and "verified=yes" in rvc.stdout, rvc.stdout

    # (d) bound verify refuses to probe when destination preparation fails (rc16, 0 probe calls, no claim)
    hd = Env(os.path.join(h.root, "verifypreparefail"))
    fx_d = setup_bound_fixture(hd, destinations=[{"host": "missing.example.test", "protocol": "tcp", "port": 443}])
    rv, rep, _report, _results, _ev = run_full_verify(hd, fx_d)
    assert rv.returncode == 16 and "E_DESTINATION_PREPARE_FAILED" in rv.stderr, (rv.returncode, rv.stderr[-500:])
    assert egress_probe_call_count(hd) == 0, "no probe connection after failed destination preparation"
    assert not os.path.exists(os.path.join(hd.evidence, "probe-executions")), "no start claim on prepare failure"
    assert nft_sets(hd) == {"approved4": [], "approved6": []} and conf_hosts(hd) == []
    return ("non-global rc10 / unresolved rc11 / nft-apply fail rc14 each keep default-deny (empty sets, config "
            "unchanged); verify with failed prepare rc16 E_DESTINATION_PREPARE_FAILED, 0 probe calls, no claim")


def g01_restore_after_finish_returns_default_deny_with_evidence(h):
    h.install_boundary_state(allowlist_text="# empty allowlist\n", approval_fixture=True)
    rp = h.run(["sudo", "-n", h.egress_helper, "prepare"], who="iaas-audit")
    assert rp.returncode == 0, (rp.returncode, rp.stdout, rp.stderr)
    assert nft_sets(h)["approved4"] == [APPROVED_V4] and conf_hosts(h) == [APPROVED_HOST]
    # restore: empties both approved sets + config, verifies default-deny, writes evidence
    rr = h.run(["sudo", "-n", h.egress_helper, "restore"], who="iaas-audit")
    assert rr.returncode == 0 and "default_deny_verified=yes" in rr.stdout, (rr.returncode, rr.stdout, rr.stderr)
    assert nft_sets(h) == {"approved4": [], "approved6": []}, nft_sets(h)
    assert conf_hosts(h) == [], conf_hosts(h)
    rv = h.run(["sudo", "-n", h.egress_helper, "verify"], who="iaas-audit")
    assert rv.returncode == 0 and "hosts=0" in rv.stdout and "verified=yes" in rv.stdout, rv.stdout
    rdir = os.path.join(h.evidence, "egress-restore")
    files = sorted(os.listdir(rdir))
    assert files, "restore evidence missing"
    doc = json.load(open(os.path.join(rdir, files[-1]), encoding="utf-8"))
    assert doc["schema"] == "iaas.egress_restore.1"
    assert doc["hosts_removed"] == [APPROVED_HOST]
    assert doc["approved_sets_flushed"] is True and doc["default_deny_verified"] is True
    assert doc["nft_structure_verified"] is True and doc["durability_verified"] is True
    assert doc["recovery_required"] is False
    assert doc["execution_id"] == "EXEC-20270102-F0002" and doc["case_id"] == DEFAULT_CASE
    assert doc["decision_id"] == "HK-DEC-20270102-F0001"
    assert doc["egress_context_sha256"] == sha_file(os.path.join(h.etc_iaas, "egress-approval-context.json"))
    # idempotent second restore succeeds and records another evidence file
    rr2 = h.run(["sudo", "-n", h.egress_helper, "restore"], who="iaas-audit")
    assert rr2.returncode == 0 and "default_deny_verified=yes" in rr2.stdout, (rr2.returncode, rr2.stdout)
    assert nft_sets(h) == {"approved4": [], "approved6": []}
    # nft failure during restore must not be reported as a successful restore
    hh = Env(os.path.join(h.root, "restorefail"))
    hh.install_boundary_state(allowlist_text="# empty allowlist\n", approval_fixture=True)
    assert hh.run(["sudo", "-n", hh.egress_helper, "prepare"], who="iaas-audit").returncode == 0
    rf = hh.run(["sudo", "-n", hh.egress_helper, "restore"], who="iaas-audit",
                env={"TEST_FAKE_NFT_FAIL_ON_APPLY": "1"})
    assert rf.returncode == 15 and "E_EGRESS_RESTORE_FAILED" in rf.stderr, (rf.returncode, rf.stderr[-400:])
    assert "default_deny_verified=yes" not in rf.stdout
    return ("restore rc0: approved sets flushed empty, config emptied, verify hosts=0 verified=yes, fsynced evidence "
            "%s (hosts_removed=[%s], default_deny_verified=true, durability_verified=true); second restore idempotent; "
            "nft failure => rc15 E_EGRESS_RESTORE_FAILED (no success claim)" % (files[-1], APPROVED_HOST))


# ===========================================================================
# PATCH-G02
# ===========================================================================
def g02_start_state_durability_unverified_blocks_probe_start(h):
    # (a) direct probe-claim with injected state file fsync failure
    ha = Env(os.path.join(h.root, "claimfilefail"))
    fx_a = setup_bound_fixture(ha)
    claim_path = write_probe_input(ha, "claim-a.json", claim_doc_from_ctx(ha, fx_a))
    env_fault = {"IAAS_COLLECTOR_TEST": "1", "IAAS_COLLECTOR_TEST_PROBE_CLAIM_FILE_FSYNC_FAIL": "1"}
    ra = ha.run(["sudo", "-n", ha.collector, "probe-claim", DEFAULT_CASE, claim_path], who="iaas-audit",
                env=env_fault)
    out_a = json.loads(ra.stdout.strip().splitlines()[-1])
    assert ra.returncode == 13 and out_a["ok"] is False, (ra.returncode, out_a)
    assert any("PROBE_CLAIM_DURABILITY_UNVERIFIED" in c for c in out_a["reason_codes"]), out_a
    assert out_a["durability_verified"] is False and out_a["recovery_required"] is True
    marker_a = os.path.join(ha.evidence, "probe-executions", FE_EXEC + ".recovery_required.json")
    assert os.path.exists(marker_a)
    state_a = os.path.join(ha.evidence, "probe-executions", FE_EXEC + ".state.json")
    assert os.path.exists(state_a), "uncertain start state preserved"
    # no automatic retry: a second claim is refused as already started
    r_again = ha.run(["sudo", "-n", ha.collector, "probe-claim", DEFAULT_CASE, claim_path], who="iaas-audit")
    assert r_again.returncode == 8 and "EVIDENCE_PROBE_ALREADY_STARTED" in r_again.stdout, (r_again.returncode, r_again.stdout)

    # (b) direct probe-claim with injected state dir fsync failure
    hb = Env(os.path.join(h.root, "claimdirfail"))
    fx_b = setup_bound_fixture(hb)
    claim_b = write_probe_input(hb, "claim-b.json", claim_doc_from_ctx(hb, fx_b))
    rb = hb.run(["sudo", "-n", hb.collector, "probe-claim", DEFAULT_CASE, claim_b], who="iaas-audit",
                env={"IAAS_COLLECTOR_TEST": "1", "IAAS_COLLECTOR_TEST_PROBE_CLAIM_DIR_FSYNC_FAIL": "1"})
    out_b = json.loads(rb.stdout.strip().splitlines()[-1])
    assert rb.returncode == 13 and any("PROBE_CLAIM_DIR_DURABILITY_UNVERIFIED" in c for c in out_b["reason_codes"]), (rb.returncode, out_b)
    assert out_b["durability_verified"] is False and out_b["recovery_required"] is True

    # (c) verify script: claim durability fault => NO probe connection is attempted
    hc = Env(os.path.join(h.root, "verifyclaimfail"))
    fx_c = setup_bound_fixture(hc)
    rv, rep, _report, _results, _ev = run_full_verify(
        hc, fx_c,
        extra_env={"IAAS_COLLECTOR_TEST": "1", "IAAS_COLLECTOR_TEST_PROBE_CLAIM_FILE_FSYNC_FAIL": "1"})
    assert rv.returncode == 15 and "E_PROBE_SINGLE_EXECUTION" in rv.stderr, (rv.returncode, rv.stderr[-500:])
    assert "PROBE_CLAIM_DURABILITY_UNVERIFIED" in rv.stderr, rv.stderr[-500:]
    assert egress_probe_call_count(hc) == 0, "no external probe call when start state durability is unverified"
    assert not os.path.exists(os.path.join(hc.root, "n19-report.json")), "no report on refused start"
    # prepared policy was rolled back to default-deny by the verify cleanup
    assert nft_sets(hc) == {"approved4": [], "approved6": []}, nft_sets(hc)
    return ("claim file/dir fsync failure => rc13 durability_verified=false recovery_required=true, uncertain state kept "
            "and retry refused rc8; verify run refuses rc15 before any probe (probe calls 0, no report) and restores "
            "default-deny")


def g02_finish_state_durability_unverified_requires_recovery_and_blocks_pass(h):
    # (a) direct finish with injected state file fsync failure leaves PROBE_STARTED unchanged
    ha = Env(os.path.join(h.root, "finishfilefail"))
    fx_a = setup_bound_fixture(ha)
    claim_a = write_probe_input(ha, "claim-a.json", claim_doc_from_ctx(ha, fx_a))
    rca = ha.run(["sudo", "-n", ha.collector, "probe-claim", DEFAULT_CASE, claim_a], who="iaas-audit")
    assert rca.returncode == 0, rca.stdout
    fin_a = write_probe_input(ha, "finish-a.json", finish_doc_from_ctx(fx_a))
    rfa = ha.run(["sudo", "-n", ha.collector, "probe-finish", DEFAULT_CASE, fin_a], who="iaas-audit",
                 env={"IAAS_COLLECTOR_TEST": "1", "IAAS_COLLECTOR_TEST_PROBE_FINISH_FILE_FSYNC_FAIL": "1"})
    out_a = json.loads(rfa.stdout.strip().splitlines()[-1])
    assert rfa.returncode == 13 and any("PROBE_FINISH_DURABILITY_UNVERIFIED" in c for c in out_a["reason_codes"]), (rfa.returncode, out_a)
    assert out_a["durability_verified"] is False and out_a["recovery_required"] is True
    assert out_a["state"] == "PROBE_STARTED" and out_a["state_unchanged"] == "PROBE_STARTED"
    st_a = json.load(open(os.path.join(ha.evidence, "probe-executions", FE_EXEC + ".state.json"), encoding="utf-8"))
    assert st_a["state"] == "PROBE_STARTED", "prior start state must remain unchanged"
    rps_a = ha.run(["sudo", "-n", ha.collector, "probe-state", DEFAULT_CASE, FE_EXEC], who="iaas-audit")
    psj_a = json.loads(rps_a.stdout)
    assert psj_a["state"] == "PROBE_STARTED" and psj_a["durability_verified"] is False and psj_a["recovery_required"] is True

    # (b) full verify run with injected finish dir fsync failure: state finishes but
    # durability is unverified, recovery marker is recorded, technical PASS is refused by binder
    hb = Env(os.path.join(h.root, "finishdirfail"))
    fx_b = setup_bound_fixture(hb)
    rv, rep, report, results, _ev = run_full_verify(
        hb, fx_b, extra_env={"IAAS_COLLECTOR_TEST": "1",
                             "IAAS_COLLECTOR_TEST_PROBE_FINISH_DIR_FSYNC_FAIL": "1"})
    assert rep is not None, rv.stderr[-800:]
    assert rep["field_egress_technical_result"]["status"] == "PASS_REAL_EGRESS_SCOPE_ONLY"
    sp = os.path.join(hb.evidence, "probe-executions", FE_EXEC + ".state.json")
    st_b = json.load(open(sp, encoding="utf-8"))
    assert st_b["state"] == "PROBE_FINISHED" and st_b["outcome"] == "PROBE_COMPLETED_REPORT_GENERATED"
    assert os.path.exists(os.path.join(hb.evidence, "probe-executions", FE_EXEC + ".recovery_required.json"))
    assert "PROBE_FINISH_DURABILITY_UNVERIFIED" in rv.stderr, rv.stderr[-800:]
    rps_b = hb.run(["sudo", "-n", hb.collector, "probe-state", DEFAULT_CASE, FE_EXEC], who="iaas-audit")
    psj_b = json.loads(rps_b.stdout)
    assert psj_b["state"] == "PROBE_FINISHED" and psj_b["durability_verified"] is False and psj_b["recovery_required"] is True
    # binder must refuse the technical PASS for this non-durable finish state
    rb, out_b, _ro, _eo = bind_n19(hb, fx_b, report, results, "EVT-N19-DUR-FIN-1")
    assert rb.returncode == 4 and out_b["error"] == "BINDING_MISMATCH", (rb.returncode, out_b)
    assert "EVIDENCE_PROBE_FINISH_DURABILITY_UNVERIFIED" in out_b["reason_codes"], out_b["reason_codes"]
    assert not os.path.exists(os.path.join(hb.evidence, DEFAULT_CASE + ".jsonl")), "ledger untouched on refusal"
    return ("finish file fsync fail => rc13, prior PROBE_STARTED unchanged; finish dir fsync fail => state "
            "PROBE_FINISHED but durability_verified=false recovery_required=true (marker), probe-state reports recovery; "
            "binder refuses technical PASS rc4 EVIDENCE_PROBE_FINISH_DURABILITY_UNVERIFIED, ledger untouched")


def g02_binder_report_sha_and_state_crosscheck_rejects_tampered_pass(h):
    fx = setup_bound_fixture(h)
    rv, rep, report, results, _ev = run_full_verify(h, fx)
    assert rep is not None and rep["field_egress_technical_result"]["status"] == "PASS_REAL_EGRESS_SCOPE_ONLY", rv.stderr[-800:]
    sp = os.path.join(h.evidence, "probe-executions", FE_EXEC + ".state.json")
    state_raw = open(sp, "rb").read()
    st0 = json.loads(state_raw.decode("utf-8"))
    assert st0["state"] == "PROBE_FINISHED" and st0["report_sha256"] == sha_file(report)
    marker = os.path.join(h.evidence, "probe-executions", FE_EXEC + ".recovery_required.json")

    def set_state(doc):
        with open(sp, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

    def flip_hex(v):
        return ("0" if v[0] != "0" else "1") + v[1:]

    muts = [
        ("report_sha_mismatch", lambda d: d.update({"report_sha256": flip_hex(st0["report_sha256"])}),
         "EVIDENCE_PROBE_REPORT_SHA256_MISMATCH"),
        ("report_sha_null", lambda d: d.update({"report_sha256": None}), "EVIDENCE_PROBE_REPORT_SHA256_MISSING"),
        ("conn_mismatch", lambda d: d.update({"connection_attempts_used": int(st0["connection_attempts_used"]) + 1}),
         "EVIDENCE_PROBE_STATE_COUNT_MISMATCH:connection_attempts_used"),
        ("transfer_mismatch", lambda d: d.update({"transfer_bytes_used": int(st0["transfer_bytes_used"]) + 1}),
         "EVIDENCE_PROBE_STATE_COUNT_MISMATCH:transfer_bytes_used"),
        ("http_mismatch", lambda d: d.update({"http_requests_used": int(st0["http_requests_used"]) + 1}),
         "EVIDENCE_PROBE_STATE_COUNT_MISMATCH:http_requests_used"),
        ("limit_abort_present", lambda d: d.update({"limit_abort": "max_transfer_bytes"}),
         "EVIDENCE_PROBE_LIMIT_ABORT_PRESENT"),
        ("outcome_aborted", lambda d: d.update({"outcome": "PROBE_ABORTED_LIMIT_EXCEEDED"}),
         "EVIDENCE_PROBE_OUTCOME_NOT_COMPLETED"),
        ("state_not_finished", lambda d: d.update({"state": "PROBE_STARTED"}),
         "EVIDENCE_PROBE_STATE_NOT_FINISHED"),
    ]
    for label, mutate, needle in muts:
        doc = json.loads(json.dumps(st0))
        mutate(doc)
        set_state(doc)
        if os.path.exists(marker):
            os.unlink(marker)
        r, out, _a, _b = bind_n19(h, fx, report, results, "EVT-N19-TAMPER-%s" % label.upper().replace("_", "-"))
        assert r.returncode == 4 and out["error"] == "BINDING_MISMATCH", (label, r.returncode, out)
        assert any(needle in c for c in out["reason_codes"]), (label, needle, out["reason_codes"])
        assert not os.path.exists(os.path.join(h.evidence, DEFAULT_CASE + ".jsonl")), (label, "ledger must stay untouched")

    # recovery marker present with the original finished state blocks PASS too
    open(sp, "wb").write(state_raw)
    with open(marker, "w", encoding="utf-8") as fh:
        fh.write('{"schema":"iaas.probe_execution_recovery.1"}\n')
    r, out, _a, _b = bind_n19(h, fx, report, results, "EVT-N19-TAMPER-MARKER")
    assert r.returncode == 4 and "EVIDENCE_PROBE_FINISH_DURABILITY_UNVERIFIED" in out["reason_codes"], (r.returncode, out)
    os.unlink(marker)

    # state missing entirely blocks the technical PASS (never tolerated for PASS)
    hidden = sp + ".hidden"
    os.rename(sp, hidden)
    try:
        r, out, _a, _b = bind_n19(h, fx, report, results, "EVT-N19-TAMPER-NOSTATE")
        assert r.returncode == 4 and "EVIDENCE_PROBE_STATE_MISSING_FOR_TECHNICAL_PASS" in out["reason_codes"], (r.returncode, out)
    finally:
        os.rename(hidden, sp)

    # control: the untampered state binds normally and exposes the crosscheck
    r, out, _a, _b = bind_n19(h, fx, report, results, "EVT-N19-CONTROL-1")
    assert r.returncode == 0 and out["ok"] is True, (r.returncode, out)
    psc = out["probe_state_crosscheck"]
    assert psc["technical_pass_claimed"] is True and psc["technical_pass_supported"] is True, psc
    assert psc["report_sha256_match"] is True and all(psc["counts_match"].values()), psc
    assert out["scoped_technical_classification"] == "NON_DART_EGRESS_SCOPE_VERIFIED_RAW_FAIL_PRESERVED"
    return ("tampered finish state (report sha mismatch/null, connection/transfer/http counter mismatch, limit_abort, "
            "aborted outcome, not finished, recovery marker, missing state) each refused rc4 BINDING_MISMATCH with the "
            "specific reason code and ledger untouched; untampered state passes crosscheck and binds seq=%s" % out["seq"])


def g02_aborted_limit_evidence_preserved_and_not_promoted(h):
    fx = setup_bound_fixture(h, scope_kwargs={"max_connection_attempts": 1})
    rv, rep, report, results, _ev = run_full_verify(h, fx)
    assert rep is not None, rv.stderr[-800:]
    assert rv.returncode != 0 and rep["overall"] == "FAIL" and rep["verdict"] == "FAIL"
    assert rep["counts"] == {"expected": 26, "actual": 26, "PASS": 24, "FAIL": 2, "SKIP": 0,
                             "PROBE_ERROR": 0, "INCOMPLETE": 0}, rep["counts"]
    ck = {c["id"]: c for c in rep["checks"]}
    assert ck["blast_dart_services_active"]["status"] == "FAIL" and ck["blast_postgres_listening"]["status"] == "FAIL"
    tr = rep["field_egress_technical_result"]
    assert tr["status"] == "NOT_VERIFIED" and tr["probe_limits_verified"] is False, tr
    lim = rep["field_egress_evidence"]["limits"]
    assert lim["limit_enforcement"] == "LIMIT_EXCEEDED:max_connection_attempts", lim
    sp = os.path.join(h.evidence, "probe-executions", FE_EXEC + ".state.json")
    st = json.load(open(sp, encoding="utf-8"))
    assert st["state"] == "PROBE_FINISHED" and st["outcome"] == "PROBE_ABORTED_LIMIT_EXCEEDED", st
    assert st["limit_abort"] == "max_connection_attempts" and st["report_sha256"] == sha_file(report)
    # the aborted evidence is preserved raw in the governed ledger, not promoted
    r, out, _a, _b = bind_n19(h, fx, report, results, "EVT-N19-ABORT-1")
    assert r.returncode == 0 and out["ok"] is True, (r.returncode, out)
    assert out["governed_result_classification"] == "FAIL_EVIDENCE_PRESERVED"
    assert out["scoped_technical_classification"] is None
    assert out["independent_pass_promoted"] is False
    assert out["independent_recomputation"]["overall"] == "FAIL"
    psc = out["probe_state_crosscheck"]
    assert psc["technical_pass_claimed"] is False and psc["technical_pass_supported"] is False
    assert psc["outcome"] == "PROBE_ABORTED_LIMIT_EXCEEDED" and psc["limit_abort"] == "max_connection_attempts"
    assert psc["report_sha256_match"] is True
    ext = json.load(open(_b, encoding="utf-8"))
    stored = ext["stored_record"]
    assert stored["data"]["payload"]["raw_result"] == rep, "raw aborted report preserved byte-for-byte in payload"
    return ("aborted (max_connection_attempts=1) run: raw 24P/2F FAIL preserved, technical NOT_VERIFIED, finish state "
            "PROBE_ABORTED_LIMIT_EXCEEDED with report sha; binder appends as FAIL_EVIDENCE_PRESERVED, scoped pass None, "
            "independent_pass_promoted=false, raw_result unchanged")


def g02_probe_input_path_least_privilege_and_state_minimal_fields(h):
    fx = setup_bound_fixture(h)
    claim = claim_doc_from_ctx(h, fx)
    # (1) claim file outside the approved intake area -> refused
    outside = os.path.join(h.root, "claim-outside.json")
    with open(outside, "w", encoding="utf-8") as fh:
        json.dump(claim, fh)
    os.chmod(outside, 0o600)
    r1 = h.run(["sudo", "-n", h.collector, "probe-claim", DEFAULT_CASE, outside], who="iaas-audit")
    assert r1.returncode == 4 and "PROBE_CLAIM_PATH_NOT_APPROVED" in r1.stdout, (r1.returncode, r1.stdout)
    # (2) symlink inside the intake area -> refused
    inside = write_probe_input(h, "claim-ok.json", claim)
    link = os.path.join(h.intake_dir, "claim-link.json")
    os.symlink(inside, link)
    r2 = h.run(["sudo", "-n", h.collector, "probe-claim", DEFAULT_CASE, link], who="iaas-audit")
    assert r2.returncode == 4 and "PROBE_CLAIM_PATH_SYMLINK_REFUSED" in r2.stdout, (r2.returncode, r2.stdout)
    # (3) world-accessible file -> refused
    world = write_probe_input(h, "claim-world.json", claim)
    os.chmod(world, 0o644)
    r3 = h.run(["sudo", "-n", h.collector, "probe-claim", DEFAULT_CASE, world], who="iaas-audit")
    assert r3.returncode == 4 and "PROBE_CLAIM_FILE_WORLD_ACCESSIBLE" in r3.stdout, (r3.returncode, r3.stdout)
    # (4) unprivileged direct calls (no sudo) are refused before anything else
    r4 = h.run([h.collector, "probe-claim", DEFAULT_CASE, inside], who="iaas-audit")
    assert r4.returncode == 3 and "ROOT_REQUIRED" in r4.stdout, (r4.returncode, r4.stdout)
    # (5) valid claim inside the intake area succeeds
    r5 = h.run(["sudo", "-n", h.collector, "probe-claim", DEFAULT_CASE, inside], who="iaas-audit")
    assert r5.returncode == 0 and "PROBE_STARTED" in r5.stdout, (r5.returncode, r5.stdout)
    # (6) finish input path restrictions
    finish = finish_doc_from_ctx(fx, report_sha="a" * 64)
    f_out = os.path.join(h.root, "finish-outside.json")
    with open(f_out, "w", encoding="utf-8") as fh:
        json.dump(finish, fh)
    os.chmod(f_out, 0o600)
    rf1 = h.run(["sudo", "-n", h.collector, "probe-finish", DEFAULT_CASE, f_out], who="iaas-audit")
    assert rf1.returncode == 4 and "PROBE_FINISH_PATH_NOT_APPROVED" in rf1.stdout, (rf1.returncode, rf1.stdout)
    f_in = write_probe_input(h, "finish-ok.json", finish)
    f_link = os.path.join(h.intake_dir, "finish-link.json")
    os.symlink(f_in, f_link)
    rf2 = h.run(["sudo", "-n", h.collector, "probe-finish", DEFAULT_CASE, f_link], who="iaas-audit")
    assert rf2.returncode == 4 and "PROBE_FINISH_PATH_SYMLINK_REFUSED" in rf2.stdout, (rf2.returncode, rf2.stdout)
    rf3 = h.run([h.collector, "probe-finish", DEFAULT_CASE, f_in], who="iaas-audit")
    assert rf3.returncode == 3 and "ROOT_REQUIRED" in rf3.stdout, (rf3.returncode, rf3.stdout)
    rf4 = h.run(["sudo", "-n", h.collector, "probe-finish", DEFAULT_CASE, f_in], who="iaas-audit")
    assert rf4.returncode == 0 and "PROBE_FINISHED" in rf4.stdout, (rf4.returncode, rf4.stdout)
    # (7) probe-state returns only minimal fields (no raw state document / hashes)
    rps = h.run(["sudo", "-n", h.collector, "probe-state", DEFAULT_CASE, FE_EXEC], who="iaas-audit")
    psj = json.loads(rps.stdout)
    assert rps.returncode == 0 and psj["ok"] is True and psj["state"] == "PROBE_FINISHED", psj
    assert set(psj.keys()) == {"ok", "case_id", "state", "execution_id", "started_at", "finished_at",
                               "outcome", "window_check", "durability_verified", "recovery_required"}, sorted(psj.keys())
    assert "state_doc" not in psj and "report_sha256" not in rps.stdout and "egress_context_sha256" not in rps.stdout
    assert psj["durability_verified"] is True and psj["recovery_required"] is False
    # (8) probe-state is root-only, case-scoped and validates ids
    rd = h.run([h.collector, "probe-state", DEFAULT_CASE, FE_EXEC], who="iaas-audit")
    assert rd.returncode == 3 and "ROOT_REQUIRED" in rd.stdout, (rd.returncode, rd.stdout)
    rcase = h.run(["sudo", "-n", h.collector, "probe-state", "IAAS-", FE_EXEC], who="iaas-audit")
    assert rcase.returncode == 2 and "CASE_ID_INVALID" in rcase.stdout, (rcase.returncode, rcase.stdout)
    rbad = h.run(["sudo", "-n", h.collector, "probe-state", DEFAULT_CASE, "bad id"], who="iaas-audit")
    assert rbad.returncode == 2 and "PROBE_STATE_EXECUTION_ID_INVALID" in rbad.stdout, (rbad.returncode, rbad.stdout)
    return ("claim/finish input: outside-intake rc4, symlink rc4, world-accessible rc4, unprivileged rc3; valid intake "
            "files succeed; probe-state returns only 10 minimal fields (no state_doc/hashes), root-only, case/id validated")


def g02_no_rerun_and_no_auto_reappend(h):
    fx = setup_bound_fixture(h)
    rv, rep, report, results, _ev = run_full_verify(h, fx)
    assert rep is not None and rep["field_egress_technical_result"]["status"] == "PASS_REAL_EGRESS_SCOPE_ONLY", rv.stderr[-800:]
    calls0 = egress_probe_call_count(h)
    assert calls0 == 1, calls0
    r, out, _a, _b = bind_n19(h, fx, report, results, "EVT-N19-NORERUN-1")
    assert r.returncode == 0 and out["ok"] is True and out["seq"] == 1, (r.returncode, out)
    head = out["ledger_head_sha256_after"]
    ledger = os.path.join(h.evidence, DEFAULT_CASE + ".jsonl")
    lines = [l for l in open(ledger, encoding="utf-8") if l.strip()]
    assert len(lines) == 1
    st_path = os.path.join(h.evidence, "probe-executions", FE_EXEC + ".state.json")
    # (1) re-run of the same consumed decision B: refused before any connection
    rv2, _rep2, _r2, _s2, _e2 = run_full_verify(h, fx, report_name="n19-report-2.json")
    assert rv2.returncode == 15 and "E_PROBE_SINGLE_EXECUTION" in rv2.stderr, (rv2.returncode, rv2.stderr[-500:])
    assert "EVIDENCE_PROBE_ALREADY_STARTED" in rv2.stderr
    assert egress_probe_call_count(h) == calls0, "no additional counted probe on re-run"
    assert json.load(open(st_path, encoding="utf-8"))["state"] == "PROBE_FINISHED"
    assert nft_sets(h) == {"approved4": [], "approved6": []}, "refused re-run keeps default-deny"
    # (2) direct second claim is refused
    claim_path = write_probe_input(h, "claim-again.json", claim_doc_from_ctx(h, fx))
    r_c = h.run(["sudo", "-n", h.collector, "probe-claim", DEFAULT_CASE, claim_path], who="iaas-audit")
    assert r_c.returncode == 8 and "EVIDENCE_PROBE_ALREADY_STARTED" in r_c.stdout, (r_c.returncode, r_c.stdout)
    # (3) re-binding the same execution/report never auto-re-appends
    r2, out2, _c, _d = bind_n19(h, fx, report, results, "EVT-N19-NORERUN-2", name="bind2")
    assert r2.returncode == 6 and out2["ok"] is False, (r2.returncode, out2)
    assert "EVIDENCE_EXECUTION_CONTEXT_DUPLICATE" in out2["reason_codes"], out2["reason_codes"]
    assert out2["append_state"] == "APPEND_NOT_ATTEMPTED" and out2["append_invoked"] is True
    assert out2["append_commit_state"] == "NOT_COMMITTED" and out2["auto_reappend_allowed"] is False
    lines2 = [l for l in open(ledger, encoding="utf-8") if l.strip()]
    assert len(lines2) == 1, "ledger must stay at one record (no auto re-append)"
    rvh = h.run(["sudo", "-n", h.collector, "verify", DEFAULT_CASE], who="iaas-audit")
    assert rvh.returncode == 0 and json.loads(rvh.stdout)["head_sha256"] == head
    return ("second start on the same decision B refused rc15 E_PROBE_SINGLE_EXECUTION (probe calls 1->1, state "
            "PROBE_FINISHED kept, default-deny restored); direct claim rc8; re-bind rc6 "
            "EVIDENCE_EXECUTION_CONTEXT_DUPLICATE append_state=APPEND_NOT_ATTEMPTED, auto_reappend_allowed=false, "
            "ledger stays 1 line with identical head")


TESTS = [
    ("g01_destination_preparation_blocked_before_decision_b_and_allowed_after",
     g01_destination_preparation_blocked_before_decision_b_and_allowed_after),
    ("g01_prepare_failure_keeps_default_deny_and_verify_refuses_probe",
     g01_prepare_failure_keeps_default_deny_and_verify_refuses_probe),
    ("g01_restore_after_finish_returns_default_deny_with_evidence",
     g01_restore_after_finish_returns_default_deny_with_evidence),
    ("g02_start_state_durability_unverified_blocks_probe_start",
     g02_start_state_durability_unverified_blocks_probe_start),
    ("g02_finish_state_durability_unverified_requires_recovery_and_blocks_pass",
     g02_finish_state_durability_unverified_requires_recovery_and_blocks_pass),
    ("g02_binder_report_sha_and_state_crosscheck_rejects_tampered_pass",
     g02_binder_report_sha_and_state_crosscheck_rejects_tampered_pass),
    ("g02_aborted_limit_evidence_preserved_and_not_promoted",
     g02_aborted_limit_evidence_preserved_and_not_promoted),
    ("g02_probe_input_path_least_privilege_and_state_minimal_fields",
     g02_probe_input_path_least_privilege_and_state_minimal_fields),
    ("g02_no_rerun_and_no_auto_reappend", g02_no_rerun_and_no_auto_reappend),
]
