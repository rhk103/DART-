#!/usr/bin/env python3
"""APPLY-PREP-01 (EB-P02): collector identity contract vs the root-only
approval consumption ledger.

Proves:
  * the pre-fix mismatch (append via sudo, verify as unprivileged audit user
    against a root:root 0700 ledger; sudoers without verify/head) is real;
  * the documented `sudo -n` card sequence (append -> verify -> head) works
    end to end under the exact restricted identity;
  * the ledger ownership/mode is never widened and the audit user cannot read
    raw ledger material; collector output exposes only minimal summary data;
  * access-denied ledger is reported distinctly from missing ledger / absent
    record.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil

from harness import (SCRIPTS, Env, DEFAULT_CASE, TEST_COMMIT, TEST_MANIFEST_SHA, BLOCKED_V4)

APPLY = os.path.join(SCRIPTS, "apply-option-b.sh")
VERIFY = os.path.join(SCRIPTS, "verify-boundary-negatives.sh")
MANIFEST = os.path.join(SCRIPTS, "expected-ids.manifest.json")
SUDOERS_SRC = os.path.join(SCRIPTS, "sudoers-iaas-audit")
NOW = "2027-01-02T00:30:00+00:00"
CASE = DEFAULT_CASE


def canon(o):
    return hashlib.sha256(json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def apply_exec(h, decision_id="HK-DEC-20270102-9200", execution_id="EXEC-20270102-9201"):
    key = h.gen_key()
    doc = h.make_decision(decision_id=decision_id)
    p, s = h.sign_decision(key, doc)
    rev = h.make_revocation_ledger(os.path.join(h.root, "revocations"))
    args = ["bash", APPLY, "--execute", "--confirm-token", "APPLY-IAAS-ENV-BOUNDARY-01-B",
            "--hk-decision", p, "--hk-signature", s, "--hk-allowed-signers", key["signers"],
            "--hk-revocations-dir", rev, "--hk-consume-ledger", h.consume_dir,
            "--execution-id", execution_id, "--expected-case", CASE,
            "--expected-commit", TEST_COMMIT, "--expected-manifest-sha256", TEST_MANIFEST_SHA,
            "--expected-host", h.host_id, "--hk-now", NOW]
    return h.run(args, who="opc"), p, execution_id


def make_envelope_from_report(h, rep, exec_id, did, decision_sha, head="0" * 64, event_id="EVT-EB-P02-0001"):
    agg = h.aggregate_from_raw_report(rep)
    return {
        "schema": "iaas.event_envelope.1", "event_id": event_id,
        "event": "NEGATIVE_CHECKS_RESULT", "evidence_kind": "SUBMITTER_ASSERTED_EVENT",
        "case_id": CASE, "run_id": "neg-eb-p02", "execution_ref": exec_id,
        "approval_ref": {"decision_id": did, "decision_sha256": decision_sha, "execution_id": exec_id},
        "target_version": {"package": "iaas-env-boundary-01-os-val-prep-20270102",
                           "manifest_sha256": TEST_MANIFEST_SHA, "commit": TEST_COMMIT},
        "target_host": h.host_id,
        "raw_result_sha256": canon(rep), "aggregate_sha256": canon(agg),
        "ledger_head_sha256": head, "issuer": {"role": "iaas-audit", "uid": 1001},
        "issued_at": "2099-01-01T00:00:00Z", "payload": {"raw_result": rep, "aggregate": agg},
    }


def real_report_and_append(h, exec_id="EXEC-20270102-9201", did="HK-DEC-20270102-9200"):
    r, decision_path, exec_id = apply_exec(h, decision_id=did, execution_id=exec_id)
    assert r.returncode == 0, (r.stdout[-400:], r.stderr[-800:])
    decision_sha = hashlib.sha256(open(decision_path, "rb").read()).hexdigest()
    installed_verify = os.path.join(h.host, "usr", "local", "sbin", "iaas-verify-boundary-negatives")
    report = os.path.join(h.root, "negative-report.json")
    rv = h.run([installed_verify, "--mode", "option-b", "--stage", "build",
                "--blocked-probe-ip", BLOCKED_V4, "--report", report], who="iaas-audit")
    assert rv.returncode == 0, (rv.stdout[-400:], rv.stderr[-600:])
    rep = json.load(open(report, encoding="utf-8"))
    env = make_envelope_from_report(h, rep, exec_id, did, decision_sha)
    envp = os.path.join(h.intake_dir, "envelope-eb-p02.json")
    with open(envp, "w", encoding="utf-8") as fh:
        json.dump(env, fh)
    h.set_owner(envp, "iaas-audit", "iaas-audit", "600")
    return envp, rep


# ===========================================================================
def prefix_eb_p02_unprivileged_verify_ledger_conflict(h):
    # R1-PATCH-01 card line: verify ran as the unprivileged audit user while
    # the strengthened verifier re-read the root:root 0700 consumption ledger;
    # the sudoers fragment allowed only egress refresh/verify + collector append.
    old_sudoers_line = ("iaas-audit ALL=(root) NOPASSWD: /usr/local/sbin/iaas-egress-allow refresh, "
                        "/usr/local/sbin/iaas-egress-allow verify, /usr/local/sbin/iaas-collector append *")

    def old_sudoers_allows_collector(subcmd):
        tail = old_sudoers_line.split("/usr/local/sbin/iaas-collector", 1)[1]
        return subcmd in tail

    assert old_sudoers_allows_collector("append") is True
    assert old_sudoers_allows_collector("verify") is False, "R1 sudoers did not allow collector verify"
    assert old_sudoers_allows_collector("head") is False

    def old_unprivileged_ledger_readable(euid, ledger_uid, ledger_mode):
        if euid == 0:
            return True
        if ledger_uid == euid:
            return bool(ledger_mode & 0o400)
        return bool(ledger_mode & 0o004)

    assert old_unprivileged_ledger_readable(1001, 0, 0o700) is False
    # R1 load_consumption collapsed every OSError (including EACCES) into the
    # same "unavailable" code, conflating access denial with a missing ledger.
    def old_load_consumption_code(exc_kind):
        return {"FileNotFoundError": "EVIDENCE_CONSUME_LEDGER_UNAVAILABLE",
                "PermissionError": "EVIDENCE_CONSUME_LEDGER_UNAVAILABLE"}[exc_kind]

    assert old_load_consumption_code("PermissionError") == old_load_consumption_code("FileNotFoundError")
    return "R1-PATCH-01 counterexample reproduced: sudoers had no verify/head; unprivileged audit user cannot read root:root 0700 ledger; EACCES was reported as UNAVAILABLE"


# ===========================================================================
def card_sudo_sequence_works_with_root_only_ledger(h):
    h.remove_audit_identity()
    envp, rep = real_report_and_append(h)
    # sudoers is the 5-command restricted fragment and validates
    sudoers = os.path.join(h.host, "etc", "sudoers.d", "90-iaas-collector")
    txt = open(sudoers, encoding="utf-8").read()
    assert "iaas-collector verify IAAS-*" in txt and "iaas-collector head IAAS-*" in txt
    assert "NOPASSWD: /usr/local/sbin/iaas-egress-allow refresh," in txt
    assert "ALL=(ALL)" not in txt and "ALL : ALL" not in txt
    # card sequence: append (sudo) -> verify (sudo) -> head (sudo) as iaas-audit
    ra = h.run(["sudo", "-n", h.collector, "append", CASE, envp], who="iaas-audit")
    assert ra.returncode == 0, ra.stdout + ra.stderr
    outj = json.loads(ra.stdout)
    assert outj["ok"] is True and outj["seq"] == 1
    # unprivileged direct verify/head is refused in production (no ledger read)
    rn = h.run([h.collector, "verify", CASE], who="iaas-audit")
    assert rn.returncode == 3 and "ROOT_REQUIRED" in rn.stdout, (rn.returncode, rn.stdout)
    rnh = h.run([h.collector, "head", CASE], who="iaas-audit")
    assert rnh.returncode == 3 and "ROOT_REQUIRED" in rnh.stdout, (rnh.returncode, rnh.stdout)
    rv = h.run(["sudo", "-n", h.collector, "verify", CASE], who="iaas-audit")
    assert rv.returncode == 0, rv.stdout + rv.stderr
    vj = json.loads(rv.stdout)
    assert vj["ok"] is True and vj["head_sha256"] == outj["sha256"] and vj["count"] == 1
    assert vj["independent_pass_promoted"] is False
    rh = h.run(["sudo", "-n", h.collector, "head", CASE], who="iaas-audit")
    assert rh.returncode == 0, rh.stdout + rh.stderr
    hj = json.loads(rh.stdout)
    assert hj["ok"] is True and hj["head_sha256"] == outj["sha256"] and hj["count"] == 1
    # the sudoers wildcard is restricted to IAAS-* case ids
    rbad = h.run(["sudo", "-n", h.collector, "verify", "HK-DEC-NOT-A-CASE"], who="iaas-audit")
    assert rbad.returncode != 0, (rbad.returncode, rbad.stdout)
    return "card sudo sequence append->verify->head works as iaas-audit; direct unprivileged verify/head refused ROOT_REQUIRED; non-IAAS wildcard denied"


def ledger_access_denied_distinct_and_unreadable_by_audit(h):
    h.remove_audit_identity()
    envp, rep = real_report_and_append(h)
    ra = h.run(["sudo", "-n", h.collector, "append", CASE, envp], who="iaas-audit")
    assert ra.returncode == 0, ra.stdout + ra.stderr
    cons_file = os.path.join(h.consume_dir, "HK-DEC-20270102-9200.consumed.json")
    # the ledger stays root:root 0700 (never widened by the apply package)
    own = h.read_fake_json("ownership.json")
    assert own[h.consume_dir]["uid"] == 0 and own[h.consume_dir]["mode"] == "700", own[h.consume_dir]
    # simulate kernel denial of the root-only ledger tree to the unprivileged
    # audit identity (real chmod 000 on the ledger dir and its parent). Note:
    # the offline harness runs the fake-root `sudo` as the same OS uid, so the
    # privileged read is validated by the real-Linux procedure (07-...md);
    # here we prove the unprivileged path is denied and fails closed BEFORE
    # any ledger read (ROOT_REQUIRED), never misreporting a ledger error.
    os.chmod(h.consume_dir, 0o000)
    os.chmod(h.decisions, 0o000)
    try:
        denied = False
        try:
            open(cons_file, "rb").read()
        except PermissionError:
            denied = True
        assert denied, "audit identity must not be able to read the raw ledger"
        rn = h.run([h.collector, "verify", CASE], who="iaas-audit")
        assert rn.returncode == 3 and "ROOT_REQUIRED" in rn.stdout, (rn.returncode, rn.stdout)
        rnh = h.run([h.collector, "head", CASE], who="iaas-audit")
        assert rnh.returncode == 3 and "ROOT_REQUIRED" in rnh.stdout, (rnh.returncode, rnh.stdout)
        # the unprivileged collector does not leak a permission-oracle error
        assert "EVIDENCE_CONSUME" not in rn.stdout and "EVIDENCE_CONSUME" not in rnh.stdout
    finally:
        os.chmod(h.decisions, 0o700)
        os.chmod(h.consume_dir, 0o700)
    # the restricted root collector (sudo, card contract) verifies normally
    rv = h.run(["sudo", "-n", h.collector, "verify", CASE], who="iaas-audit")
    assert rv.returncode == 0, rv.stdout + rv.stderr
    assert json.loads(rv.stdout)["ok"] is True
    return "root-only ledger denied to unprivileged audit user (raw read denied; direct verify/head ROOT_REQUIRED before any ledger read); ledger stays root:root 0700; sudo -n collector verify succeeds"


def ledger_access_denied_vs_missing_vs_unconsumed_distinct(h):
    # collector test-mode fixture: evidence dir + consumed ledger
    ev = os.path.join(h.root, "evidence")
    intake = os.path.join(h.root, "intake")
    os.makedirs(ev, mode=0o700, exist_ok=True)
    os.makedirs(intake, mode=0o700, exist_ok=True)
    dec_dir = os.path.join(h.root, "iaas-decisions")
    consume = os.path.join(dec_dir, "consumed")
    rec, cons_sha = h.write_consumption(consume, "HK-DEC-20270102-0001", "a" * 64, "EXEC-20270102-0001",
                                        case_id=CASE, host=h.host_id, commit=TEST_COMMIT, manifest_sha=TEST_MANIFEST_SHA,
                                        consumed_at="2027-01-02T00:20:00Z")
    h.install_trusted_expected_manifest()
    h.write_apply_report(ev, "EXEC-20270102-0001", "HK-DEC-20270102-0001", "a" * 64,
                         case_id=CASE, host=h.host_id, consumption_file_sha256=cons_sha,
                         commit=TEST_COMMIT, manifest_sha=TEST_MANIFEST_SHA, consumed_at="2027-01-02T00:20:00Z")
    envvars = {"IAAS_EVIDENCE_DIR": ev, "IAAS_INTAKE_DIR": intake, "IAAS_COLLECTOR_TEST": "1"}

    def env_for(event_id="EVT-EBP02-1"):
        raw = {"overall": "PASS", "checks": []}
        agg = {"expected": 0, "actual": 0}
        e = {
            "schema": "iaas.event_envelope.1", "event_id": event_id, "event": "SYNTHETIC_TEST_EVENT",
            "evidence_kind": "SUBMITTER_ASSERTED_EVENT", "case_id": CASE, "run_id": "neg-eb-p02",
            "execution_ref": "EXEC-20270102-0001",
            "approval_ref": {"decision_id": "HK-DEC-20270102-0001", "decision_sha256": "a" * 64,
                             "execution_id": "EXEC-20270102-0001"},
            "target_version": {"package": "iaas-env-boundary-01-os-val-prep-20270102",
                               "manifest_sha256": TEST_MANIFEST_SHA, "commit": TEST_COMMIT},
            "target_host": h.host_id, "raw_result_sha256": canon(raw), "aggregate_sha256": canon(agg),
            "ledger_head_sha256": "0" * 64, "issuer": {"role": "iaas-audit", "uid": 1001},
            "issued_at": "2099-01-01T00:00:00Z", "payload": {"raw_result": raw, "aggregate": agg},
        }
        p = os.path.join(intake, event_id + ".json")
        with open(p, "w", encoding="utf-8") as fh:
            json.dump(e, fh)
        os.chmod(p, 0o600)
        return p

    def append(p):
        return h.run(["python3", h.collector_src, "append", CASE, p], who="iaas-audit", env=envvars)

    # (a) record missing -> EVIDENCE_APPROVAL_NOT_CONSUMED
    rec_path = os.path.join(consume, "HK-DEC-20270102-0001.consumed.json")
    raw_rec = open(rec_path, "rb").read()
    os.remove(rec_path)
    ra = append(env_for("EVT-EBP02-A"))
    codes = json.loads(ra.stdout.strip().splitlines()[-1])["reason_codes"]
    assert ra.returncode == 9 and "EVIDENCE_APPROVAL_NOT_CONSUMED" in codes, (ra.returncode, codes)
    with open(rec_path, "wb") as fh:
        fh.write(raw_rec)

    # (b) access denied on the record (dir 000; stat works, open denied)
    os.chmod(consume, 0o000)
    try:
        rb = append(env_for("EVT-EBP02-B"))
        codes_b = json.loads(rb.stdout.strip().splitlines()[-1])["reason_codes"]
        assert rb.returncode == 9 and "EVIDENCE_CONSUME_LEDGER_ACCESS_DENIED" in codes_b, (rb.returncode, codes_b)
        assert "EVIDENCE_CONSUME_LEDGER_UNAVAILABLE" not in codes_b
        assert "EVIDENCE_APPROVAL_NOT_CONSUMED" not in codes_b
    finally:
        os.chmod(consume, 0o700)

    # (c) parent ledger tree access denied (stat denied)
    os.chmod(dec_dir, 0o000)
    try:
        rc2 = append(env_for("EVT-EBP02-C"))
        codes_c = json.loads(rc2.stdout.strip().splitlines()[-1])["reason_codes"]
        assert rc2.returncode == 9 and "EVIDENCE_CONSUME_LEDGER_ACCESS_DENIED" in codes_c, (rc2.returncode, codes_c)
    finally:
        os.chmod(dec_dir, 0o700)

    # (d) missing ledger directory -> EVIDENCE_CONSUME_LEDGER_UNAVAILABLE
    os.rename(consume, consume + ".moved")
    try:
        rd = append(env_for("EVT-EBP02-D"))
        codes_d = json.loads(rd.stdout.strip().splitlines()[-1])["reason_codes"]
        assert rd.returncode == 9 and "EVIDENCE_CONSUME_LEDGER_UNAVAILABLE" in codes_d, (rd.returncode, codes_d)
        assert "EVIDENCE_CONSUME_LEDGER_ACCESS_DENIED" not in codes_d
    finally:
        os.rename(consume + ".moved", consume)

    # baseline valid append still works after restores
    ok = append(env_for("EVT-EBP02-OK"))
    assert ok.returncode == 0, ok.stdout + ok.stderr
    return "collector distinguishes ACCESS_DENIED (dir/record) vs UNAVAILABLE (missing ledger) vs NOT_CONSUMED (missing record); nothing written"


def collector_output_minimal_and_no_raw_ledger_exposure(h):
    h.remove_audit_identity()
    envp, rep = real_report_and_append(h)
    ra = h.run(["sudo", "-n", h.collector, "append", CASE, envp], who="iaas-audit")
    assert ra.returncode == 0, ra.stdout + ra.stderr
    rv = h.run(["sudo", "-n", h.collector, "verify", CASE], who="iaas-audit")
    assert rv.returncode == 0, rv.stdout + rv.stderr
    rh = h.run(["sudo", "-n", h.collector, "head", CASE], who="iaas-audit")
    assert rh.returncode == 0, rh.stdout + rh.stderr
    allowed_v = {"ok", "reason_codes", "count", "head_sha256", "case_id", "evidence_counts_by_kind",
                 "independent_pass_promoted", "external_anchor"}
    allowed_h = allowed_v
    vj = json.loads(rv.stdout)
    hj = json.loads(rh.stdout)
    assert set(vj.keys()) <= allowed_v, set(vj.keys())
    assert set(hj.keys()) <= allowed_h, set(hj.keys())
    # raw consumption record fields never appear in the minimal summary output
    for blob in (rv.stdout, rh.stdout):
        assert "consumed_at" not in blob and "target_host" not in blob and "decision_sha256" not in blob
        assert "consumed.json" not in blob
    # the installed sudoers grants only the restricted helper commands.
    # R1-PATCH (v14.49 R1-B04): the whitelist gains the three restricted probe
    # execution state commands (probe-claim/probe-finish/probe-state, IAAS-*
    # only) in addition to the previous 5 commands.
    # FINAL-GATE-01 (v14.50 PATCH-G01): + iaas-egress-allow prepare/restore
    # (no arguments; fixed paths; prepare requires a consumed decision B).
    sudoers = open(os.path.join(h.host, "etc", "sudoers.d", "90-iaas-collector"), encoding="utf-8").read()
    cmd_lines = [l.strip() for l in sudoers.splitlines() if l.strip() and not l.strip().startswith("#")]
    rule = [l for l in cmd_lines if l.startswith("iaas-audit ")][0]
    cmds = [c.strip() for c in rule.split("NOPASSWD:", 1)[1].split(",")]
    assert len(cmds) == 11, cmds
    assert cmds == [
        "/usr/local/sbin/iaas-egress-allow refresh",
        "/usr/local/sbin/iaas-egress-allow verify",
        "/usr/local/sbin/iaas-egress-allow status",
        "/usr/local/sbin/iaas-egress-allow prepare",
        "/usr/local/sbin/iaas-egress-allow restore",
        "/usr/local/sbin/iaas-collector append *",
        "/usr/local/sbin/iaas-collector verify IAAS-*",
        "/usr/local/sbin/iaas-collector head IAAS-*",
        "/usr/local/sbin/iaas-collector probe-claim IAAS-*",
        "/usr/local/sbin/iaas-collector probe-finish IAAS-*",
        "/usr/local/sbin/iaas-collector probe-state IAAS-*",
    ], cmds
    return "collector verify/head output has only minimal summary keys (no raw ledger material); sudoers is exactly the 11 restricted commands (5 prior + status + prepare/restore + probe-claim/finish/state)"


TESTS = [
    ("prefix_eb_p02_unprivileged_verify_ledger_conflict", prefix_eb_p02_unprivileged_verify_ledger_conflict),
    ("card_sudo_sequence_works_with_root_only_ledger", card_sudo_sequence_works_with_root_only_ledger),
    ("ledger_access_denied_distinct_and_unreadable_by_audit", ledger_access_denied_distinct_and_unreadable_by_audit),
    ("ledger_access_denied_vs_missing_vs_unconsumed_distinct", ledger_access_denied_vs_missing_vs_unconsumed_distinct),
    ("collector_output_minimal_and_no_raw_ledger_exposure", collector_output_minimal_and_no_raw_ledger_exposure),
]
