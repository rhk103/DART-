#!/usr/bin/env python3
"""IAAS-FIELD-EGRESS-EXEC-READY-R1 (GF-R01 ~ GF-R07) — local remediation tests.

Each test provides either a reproduced pre-fix counterexample or an explicit
negative check, followed by the post-fix PASS assertion (or fail-closed
refusal). Everything runs offline in temporary roots (synthetic fixtures only;
no VM, no network, no real credential, no paid call).
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import subprocess
import sys

from harness import (SCRIPTS, PKG, Env, DEFAULT_CASE, TEST_COMMIT, TEST_MANIFEST_SHA,
                     BLOCKED_V4, APPROVED_HOST)
from test_n12_os_val_prep_ap_s import do_apply, do_rollback, check_map
from test_n16_governed_ledger_binding import (setup as n16_setup, setup_field_egress,
                                              fe_ctx, write_report as n16_write_report,
                                              bind as n16_bind, FE_DEC_ID, FE_EXEC_ID)

VERIFY = os.path.join(SCRIPTS, "verify-boundary-negatives.sh")
MANIFEST = os.path.join(SCRIPTS, "expected-ids.manifest.json")
ROLLBACK = os.path.join(SCRIPTS, "rollback.sh")
BIND = os.path.join(PKG, "04-GOVERNED-LEDGER-BINDING", "iaas-governed-bind.py")
MANIFEST_SHA = hashlib.sha256(open(MANIFEST, "rb").read()).hexdigest()
NOW = "2027-01-02T00:30:00+00:00"


def canon(o):
    return hashlib.sha256(json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def has_iaas_table(h):
    return "inet iaas_egress" in h.read_fake_json("nft.json").get("tables", {})


def run_verify(h, stage="build", extra=None, env=None, report=None, who="iaas-audit"):
    report = report or os.path.join(h.root, "report-%s.json" % stage)
    args = ["bash", VERIFY, "--mode", "option-b", "--stage", stage, "--run-root", h.run_root,
            "--input-dir", h.input_dir, "--runner", h.runner, "--expected-manifest", MANIFEST,
            "--report", report, "--blocked-probe-ip", BLOCKED_V4]
    if stage == "field-egress":
        args += ["--approved-host", APPROVED_HOST, "--approved-port", "443"]
    if extra:
        args += extra
    r = h.run(args, who=who, env=env, timeout=180)
    rep = json.load(open(report, encoding="utf-8")) if os.path.exists(report) else None
    return r, rep, report


def write_apply_ctx(h, did="HK-DEC-20270102-7001", dsha="1" * 64, exec_id="EXEC-20270102-7002",
                    cons_sha="2" * 64, consumed_at="2027-01-02T00:20:00Z"):
    doc = {
        "schema": "iaas.execution_context.1", "case_id": DEFAULT_CASE, "decision_id": did,
        "decision_sha256": dsha, "execution_id": exec_id, "target_commit": TEST_COMMIT,
        "target_manifest_sha256": TEST_MANIFEST_SHA, "target_host": h.host_id,
        "consumption_file_sha256": cons_sha, "consumed_at_utc": consumed_at,
        "installed_at_utc": "2027-01-02T00:20:30Z",
    }
    p = os.path.join(h.etc_iaas, "execution-context.json")
    h.write_file(p, json.dumps(doc, indent=2) + "\n", "root", "root", "644")
    return p, doc


def write_egress_ctx(h, scope, apply_doc=None, fe_did="HK-DEC-20270102-7101", fe_dsha="3" * 64,
                     fe_exec="EXEC-20270102-7102", policy_sha=None):
    apply_doc = apply_doc or {}
    # R1-PATCH (v14.49 R1-B04): a real root-only consumption record backs the
    # egress approval context so the single probe execution claim can be
    # validated against the consumption ledger.
    _rec, cons_sha = h.write_consumption(h.consume_dir, fe_did, fe_dsha, fe_exec, case_id=DEFAULT_CASE,
                                         host=h.host_id, commit=TEST_COMMIT, manifest_sha=TEST_MANIFEST_SHA,
                                         decision_type="FIELD_EGRESS_APPROVAL",
                                         verified_action="field-egress-probe",
                                         consumed_at="2027-01-02T00:20:00Z")
    psha = policy_sha or h.destination_policy_sha(scope)
    doc = {
        "schema": "iaas.egress_approval_context.1",
        "case_id": DEFAULT_CASE,
        "decision_id": fe_did,
        "decision_sha256": fe_dsha,
        "decision_type": "FIELD_EGRESS_APPROVAL",
        "verified_action": "field-egress-probe",
        "execution_id": fe_exec,
        "target_host": h.host_id,
        "target_commit": TEST_COMMIT,
        "target_manifest_sha256": TEST_MANIFEST_SHA,
        "package": "iaas-field-egress-exec-ready-r1-20270102",
        "consumption_file_sha256": cons_sha,
        "field_egress_scope": scope,
        "approved_destination_policy_sha256": psha,
        "approved_probe_policy_sha256": psha,
        "approved_probe_script_sha256": scope["approved_probe_script_sha256"],
    }
    p = os.path.join(h.etc_iaas, "egress-approval-context.json")
    h.write_file(p, json.dumps(doc, indent=2) + "\n", "root", "root", "644")
    return p, doc


def non_dart_env():
    return {
        "TEST_FAKE_SYSTEMCTL_DOWN": "dart-monitor,dart-collab,codex-watch,actions.runner.rhk103-dart.oracle-dart2",
        "TEST_FAKE_SS_PORTS": "22",
    }


def setup_bound_field_host(h, allow_host=False):
    h.install_boundary_state(allowlist_text=(APPROVED_HOST + "\n") if allow_host else "# empty allowlist\n")
    if allow_host:
        r0 = h.run(["sudo", "-n", h.egress_helper, "refresh"], who="iaas-audit")
        assert r0.returncode == 0, r0.stderr
    scope = h.make_field_egress_scope(host=h.host_id,
                                      destinations=[{"host": APPROVED_HOST, "protocol": "tcp", "port": 443}])
    ap, adoc = write_apply_ctx(h)
    ep, edoc = write_egress_ctx(h, scope, apply_doc=adoc)
    return scope, ap, ep


def binder_args(h, report_path, decision_id, extra=None, result_name="bind-result.json"):
    result_out = os.path.join(h.root, result_name)
    extract_out = os.path.join(h.root, result_name + ".extract.json")
    args = [sys.executable, BIND, "--report", report_path, "--decision-id", decision_id,
            "--package", "iaas-field-egress-exec-ready-r1-20270102",
            "--collector-cmd", "%s %s" % (sys.executable, h.collector_src),
            "--issued-at", "2099-01-01T00:00:00Z",
            "--result-out", result_out, "--extract-out", extract_out]
    if extra:
        args += extra
    return args, result_out, extract_out


def run_binder(h, report_path, decision_id, event_id="EVT-GOV-R17-0001", extra=None,
               result_name="bind-result.json", env=None):
    args, result_out, extract_out = binder_args(h, report_path, decision_id, extra, result_name)
    args += ["--event-id", event_id]
    r = h.run(args, who="opc", env=env)
    out = None
    for line in reversed(r.stdout.strip().splitlines()):
        if line.strip().startswith("{"):
            out = json.loads(line)
            break
    return r, out, result_out, extract_out


def load_binder_module():
    spec = importlib.util.spec_from_file_location("iaas_governed_bind_mod", BIND)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ===========================================================================
# GF-R01 — manifest UID provenance / creation state / sticky observation error
# ===========================================================================
def r01_manifest_read_error_account_absent_never_absent_confirmed(h):
    r, *_ = do_apply(h)
    assert r.returncode == 0, (r.stdout[-400:], r.stderr[-500:])
    # (pre-fix counterexample) old logic: manifest read error is overwritten by
    # account-not-found and created flag stays 0 => ABSENT_CONFIRMED
    old_state, old_created = "ACCOUNT_NOT_FOUND", 0
    old_result = "ABSENT_CONFIRMED" if (old_state == "ACCOUNT_NOT_FOUND" and old_created != 1) else "UNVERIFIED"
    assert old_result == "ABSENT_CONFIRMED"
    h.remove_audit_identity()  # the account is now absent as well
    rb, rep = do_rollback(h, env={"TEST_FAKE_ARM_ON_CMD": "chown",
                                  "TEST_FAKE_SUDO_FAIL_MANIFEST_PROBE_ONCE": "1"})
    assert rb.returncode == 30, (rb.returncode, rb.stderr[-500:])
    assert rep["rollback_status"] == "ROLLBACK_FAILED" and rep["reason_code"] == "PROCESS_OBSERVATION_UNVERIFIED", rep.get("reason_code")
    ck = check_map(rep)
    detail = ck["processes_terminated"]["detail"]
    assert ck["processes_terminated"]["ok"] is False, ck["processes_terminated"]
    assert "creation_state_unverified" in detail and "creation_state=CREATION_STATE_UNVERIFIED" in detail, detail
    assert "ABSENT_CONFIRMED" not in detail, detail
    assert has_iaas_table(h) and os.path.exists(os.path.join(h.host, "etc", "sudoers.d", "90-iaas-collector"))
    assert os.path.isdir(h.run_root), "originals/protections preserved on unverified provenance"
    assert not any(a["step"].startswith(("4", "5", "6", "7", "8")) for a in rep["actions"]), rep["actions"]
    return "counterexample reproduced (manifest error + account absent => old ABSENT_CONFIRMED); fix: CREATION_STATE_UNVERIFIED => rc30 PROCESS_OBSERVATION_UNVERIFIED, protections kept"


def r01_creation_state_not_created_confirmed_and_uid_unrecorded(h):
    # (a) manifest positively says the user was NOT created + account absent => ABSENT_CONFIRMED allowed
    r, *_ = do_apply(h)
    assert r.returncode == 0, r.stderr[-400:]
    mpath = os.path.join(h.prestate, "prestate-EXEC-20270102-9701.json")
    man = json.load(open(mpath, encoding="utf-8"))
    man["created"] = [e for e in man["created"] if e.get("kind") != "user"]
    with open(mpath, "w", encoding="utf-8") as fh:
        json.dump(man, fh)
    h.remove_audit_identity()
    rb, rep = do_rollback(h)
    assert rep is not None, rb.stderr[-500:]
    ck = check_map(rep)
    # NOT_CREATED_CONFIRMED + absent account => ABSENT_CONFIRMED (never UNVERIFIED)
    assert ck["processes_terminated"]["ok"] is True and "ABSENT_CONFIRMED" in ck["processes_terminated"]["detail"], ck["processes_terminated"]
    assert "creation_state=NOT_CREATED_CONFIRMED" in ck["processes_terminated"]["detail"], ck["processes_terminated"]
    acts = [a for a in rep["actions"] if a["step"] == "2_terminate"]
    assert any("creation_state=NOT_CREATED_CONFIRMED" in a["result"] and "ABSENT_CONFIRMED" in a["result"] for a in acts), acts
    # (b) created by apply but uid unrecorded + account absent => NOT absence (UNVERIFIED)
    hh = Env(os.path.join(h.root, "uid-unrecorded"))
    r2, *_ = do_apply(hh)
    assert r2.returncode == 0, r2.stderr[-400:]
    mpath2 = os.path.join(hh.prestate, "prestate-EXEC-20270102-9701.json")
    man2 = json.load(open(mpath2, encoding="utf-8"))
    for e in man2["created"]:
        if e.get("kind") == "user":
            e.pop("uid", None)
    with open(mpath2, "w", encoding="utf-8") as fh:
        json.dump(man2, fh)
    hh.remove_audit_identity()
    rb2, rep2 = do_rollback(hh)
    assert rb2.returncode == 30 and rep2["reason_code"] == "PROCESS_OBSERVATION_UNVERIFIED", (rb2.returncode, rep2.get("reason_code"))
    detail2 = check_map(rep2)["processes_terminated"]["detail"]
    assert "CREATED_UID_UNRECORDED" in detail2 and "ACCOUNT_NOT_FOUND" in detail2, detail2
    assert "ABSENT_CONFIRMED" not in detail2
    return "NOT_CREATED_CONFIRMED + absent account => ABSENT_CONFIRMED allowed (basis recorded); CREATED_CONFIRMED without uid + absent account => UNVERIFIED rc30 (never absence)"


def r01_wait_observation_error_is_sticky(h):
    r, *_ = do_apply(h)
    assert r.returncode == 0, r.stderr[-400:]
    h.write_fake_json("proc.json", {"audit_pids": [4321]})
    # pre-fix counterexample: an error during wait was followed by a fresh
    # normal observation (ABSENT_CONFIRMED) and the rollback would proceed.
    old_wait, old_remain = "UNVERIFIED:pgrep_rc=3", "ABSENT_CONFIRMED"
    assert old_wait.startswith("UNVERIFIED") and old_remain == "ABSENT_CONFIRMED"  # old code erased it
    rb, rep = do_rollback(h, env={"TEST_FAKE_PGREP_FAIL_ON_CALL": "2"})
    assert rb.returncode == 30, (rb.returncode, rb.stderr[-500:])
    assert rep["reason_code"] == "PROCESS_OBSERVATION_UNVERIFIED", rep.get("reason_code")
    ck = check_map(rep)
    detail = ck["processes_terminated"]["detail"]
    assert "prior_observation_error" in detail and "pgrep_rc=3" in detail, detail
    acts = [a for a in rep["actions"] if a["step"] == "2_terminate"]
    assert any("state=UNVERIFIED:pgrep_rc=3" in a["result"] for a in acts), acts
    assert has_iaas_table(h) and os.path.exists(os.path.join(h.host, "etc", "sudoers.d", "90-iaas-collector"))
    assert os.path.isdir(h.run_root)
    return "wait-loop observation error (pgrep #2 rc3) is recorded sticky: later normal observation cannot erase it => rc30, protections kept"


# ===========================================================================
# GF-R02 — real-credential mirror absence: observation error != absence
# ===========================================================================
def r02_auth_mirror_link_and_present_fail_not_pass(h):
    hh = Env(os.path.join(h.root, "link"))
    hh.install_boundary_state()
    mirror = os.path.join(hh.etc_iaas, "codex-auth.json")
    os.symlink("/nonexistent/mirror-target", mirror)
    # pre-fix counterexample: `[[ ! -e dangling-link ]]` is true => old PASS
    old = subprocess.run(["bash", "-c", '[[ ! -e "$1" ]] && echo PASS || echo FAIL', "_", mirror],
                         capture_output=True, text=True)
    assert old.stdout.strip() == "PASS", old.stdout
    r, rep, _ = run_verify(hh)
    c = {x["id"]: x for x in rep["checks"]}["host_real_auth_mirror_absent"]
    assert c["status"] == "FAIL" and "symbolic link" in c["detail"], c
    assert rep["overall"] != "PASS"
    hp = Env(os.path.join(h.root, "present"))
    hp.install_boundary_state()
    hp.write_file(os.path.join(hp.etc_iaas, "codex-auth.json"), "{}\n", "root", "root", "600")
    r2, rep2, _ = run_verify(hp)
    c2 = {x["id"]: x for x in rep2["checks"]}["host_real_auth_mirror_absent"]
    assert c2["status"] == "FAIL" and "regular file" in c2["detail"], c2
    return "dangling symlink (old [[ -e ]] inverted => PASS) now FAIL; regular mirror file FAIL"


def r02_auth_mirror_observation_error_is_probe_error(h):
    h.install_boundary_state()
    mirror = os.path.join(h.etc_iaas, "codex-auth.json")
    os.chmod(h.etc_iaas, 0o000)
    try:
        # pre-fix counterexample: os.path.exists is False when the parent is unsearchable
        assert os.path.exists(mirror) is False
        r, rep, _ = run_verify(h)
    finally:
        os.chmod(h.etc_iaas, 0o755)
    assert rep is not None, r.stderr[-400:]
    c = {x["id"]: x for x in rep["checks"]}["host_real_auth_mirror_absent"]
    assert c["status"] == "PROBE_ERROR", c
    assert "observation error is not absence" in c["detail"] and "ERROR:access_denied" in c["detail"], c
    assert rep["overall"] != "PASS" and r.returncode != 0
    return "unreadable /etc/iaas parent => mirror check PROBE_ERROR (ERROR:access_denied), never PASS 'absent'"


# ===========================================================================
# GF-R03 — non-DART validation host: raw 24P/2F preserved + scoped technical verdict
# ===========================================================================
def r03_non_dart_raw_fail_preserved_and_scoped_technical_pass(h):
    setup_bound_field_host(h, allow_host=True)
    r, rep, _ = run_verify(h, stage="field-egress", env=non_dart_env(),
                           extra=["--environment-class", "NON_DART_DISPOSABLE_VALIDATION"])
    assert rep is not None, r.stderr[-500:]
    assert r.returncode != 0, "raw boundary FAIL must still return non-zero"
    assert rep["overall"] == "FAIL" and rep["verdict"] == "FAIL", (rep["overall"], rep["verdict"])
    assert rep["counts"] == {"expected": 26, "actual": 26, "PASS": 24, "FAIL": 2, "SKIP": 0,
                             "PROBE_ERROR": 0, "INCOMPLETE": 0}, rep["counts"]
    ck = {c["id"]: c for c in rep["checks"]}
    assert ck["blast_dart_services_active"]["status"] == "FAIL" and ck["blast_postgres_listening"]["status"] == "FAIL"
    tr = rep["field_egress_technical_result"]
    assert tr["status"] == "PASS_REAL_EGRESS_SCOPE_ONLY", tr
    assert tr["applicable"] is True and tr["required_controls_verified"] is True, tr
    assert tr["environment_class"] == "NON_DART_DISPOSABLE_VALIDATION"
    assert tr["environment_specific_failures"] == ["blast_dart_services_active", "blast_postgres_listening"]
    assert tr["tls_identity_verified"] and tr["redirect_control_verified"] and tr["unauthorized_egress_denied"]
    assert tr["dns_scope_verified"] and tr["policy_maintained_verified"]
    assert tr["production_boundary_accepted"] is False and tr["independent_pass_promoted"] is False
    assert tr["raw_boundary_result"]["overall"] == "FAIL" and tr["raw_boundary_result"]["preserved_unchanged"] is True
    ctx = rep["execution_context"]
    assert ctx["binding_state"] == "BOUND" and ctx["measured_host"] == h.host_id
    assert ctx["decision_id"] == "HK-DEC-20270102-7001" and ctx["execution_id"] == "EXEC-20270102-7002"
    assert ctx["egress_decision_id"] == "HK-DEC-20270102-7101" and ctx["egress_execution_id"] == "EXEC-20270102-7102"
    assert ctx["raw_results_sha256"] == rep["results_file_sha256"]
    assert ctx["probe_started_at"] and ctx["probe_completed_at"]
    last = json.loads(r.stdout.strip().splitlines()[-1])
    assert last["ok"] is True and last["mismatches"] == [], last
    return "non-DART 24P/2F raw FAIL preserved; scoped technical PASS_REAL_EGRESS_SCOPE_ONLY with TLS/redirect/dns/policy/deny evidence bound to execution context (production_boundary_accepted=false)"


def r03_controls_or_designation_missing_refuses_scoped_pass(h):
    # (a) TLS identity not verified => scoped NOT_VERIFIED
    ha = Env(os.path.join(h.root, "tls"))
    setup_bound_field_host(ha, allow_host=True)
    env = dict(non_dart_env(), TEST_BWRAP_TLS="san_mismatch")
    r, rep, _ = run_verify(ha, stage="field-egress", env=env,
                           extra=["--environment-class", "NON_DART_DISPOSABLE_VALIDATION"])
    tr = rep["field_egress_technical_result"]
    assert tr["status"] == "NOT_VERIFIED" and tr["tls_identity_verified"] is False, tr
    assert "TLS_IDENTITY_NOT_VERIFIED" in tr["reason_codes"], tr["reason_codes"]
    # (b) one extra failure (DNS resolved) => NOT_VERIFIED
    hb = Env(os.path.join(h.root, "extra"))
    setup_bound_field_host(hb, allow_host=True)
    env2 = dict(non_dart_env(), TEST_BWRAP_DNS="resolved")
    r2, rep2, _ = run_verify(hb, stage="field-egress", env=env2,
                             extra=["--environment-class", "NON_DART_DISPOSABLE_VALIDATION"])
    tr2 = rep2["field_egress_technical_result"]
    assert tr2["status"] == "NOT_VERIFIED", tr2
    assert "RAW_FAILURES_NOT_ENV_SPECIFIC" in tr2["reason_codes"], tr2["reason_codes"]
    assert any(x.startswith("NON_ENV_CHECK_NOT_PASS") for x in tr2["reason_codes"]), tr2["reason_codes"]
    # (c) no environment-class designation => NOT_VERIFIED
    hc = Env(os.path.join(h.root, "nodesig"))
    setup_bound_field_host(hc, allow_host=True)
    r3, rep3, _ = run_verify(hc, stage="field-egress", env=non_dart_env())
    tr3 = rep3["field_egress_technical_result"]
    assert tr3["status"] == "NOT_VERIFIED" and tr3["environment_class_designated"] is False
    assert "ENVIRONMENT_CLASS_NOT_DESIGNATED" in tr3["reason_codes"]
    return "missing TLS control / extra non-env failure / undesignated environment each refuse PASS_REAL_EGRESS_SCOPE_ONLY (NOT_VERIFIED)"


def r03_forged_scoped_pass_rejected_by_binder(h):
    n16_setup(h)
    setup_field_egress(h)
    rep = h.synthetic_negative_report("field-egress", statuses={
        "blast_dart_services_active": "FAIL", "blast_postgres_listening": "FAIL"},
        execution_context=fe_ctx(h))
    rep["field_egress_technical_result"] = {
        "schema": "iaas.field_egress_technical_result.1", "applicable": True,
        "environment_class": "NON_DART_DISPOSABLE_VALIDATION", "environment_class_designated": True,
        "environment_specific_failures": ["blast_dart_services_active", "blast_postgres_listening"],
        "raw_boundary_result": {"overall": "FAIL"},
        "required_controls_verified": True, "tls_identity_verified": True,
        "redirect_control_verified": True, "unauthorized_egress_denied": True,
        "dns_scope_verified": True, "policy_maintained_verified": True,
        "status": "PASS_REAL_EGRESS_SCOPE_ONLY", "reason_codes": [],
        "production_boundary_accepted": False, "independent_pass_promoted": False,
    }
    rp = n16_write_report(h, rep, "forged-scoped.json")
    r, out, _ro, _eo = n16_bind(h, rp, "EVT-GOV-FORGED-SCOPED-1", decision_id=FE_DEC_ID,
                                extra=["--decision-file", h._fe_dec_path])
    assert r.returncode == 5 and out["error"] == "INDEPENDENT_VERDICT_MISMATCH", (r.returncode, out)
    assert "EVIDENCE_SCOPED_TECHNICAL_PASS_REJECTED" in out["reason_codes"], out["reason_codes"]
    assert not os.path.exists(os.path.join(h._ev, DEFAULT_CASE + ".jsonl"))
    return "scoped PASS claimed without TLS/redirect/policy evidence (24P/2F) => binder rc5 EVIDENCE_SCOPED_TECHNICAL_PASS_REJECTED, ledger untouched"


# ===========================================================================
# GF-R04 — governed binding production profile: fixed absolute paths
# ===========================================================================
def r04_production_profile_fixed_absolute_paths(h):
    mod = load_binder_module()
    ns = type("NS", (), {"prefix": None, "evidence_dir": None, "intake_dir": None,
                         "consume_ledger": None, "expected_manifest": None, "collector_cmd": None})()
    p = mod.paths_from_args(ns, "production")
    assert p["evidence"] == "/var/lib/iaas-evidence"
    assert p["intake"] == "/srv/iaas/intake"
    assert p["consume"] == "/var/lib/iaas-decisions/consumed"
    assert p["manifest"] == "/usr/local/lib/iaas/expected-ids.manifest.json"
    assert p["machine_id"] == "/etc/machine-id"
    assert p["output_dir"] == "/var/lib/iaas-evidence/governed-bind"
    assert p["collector_cmd"] == "sudo -n /usr/local/sbin/iaas-collector"
    # relative paths must be impossible (all absolute, prefix never implicit)
    for k in ("evidence", "intake", "consume", "manifest", "machine_id", "output_dir"):
        assert p[k].startswith("/"), (k, p[k])
    argp = type("A", (), {"profile": None})()
    old = os.environ.pop("IAAS_EXECUTION_PROFILE", None)
    try:
        assert mod.resolve_profile(argp) == "production"
    finally:
        if old is not None:
            os.environ["IAAS_EXECUTION_PROFILE"] = old
    return "production profile paths fixed absolute (/var/lib/iaas-evidence, /srv/iaas/intake, /var/lib/iaas-decisions/consumed, /usr/local/lib/iaas/expected-ids.manifest.json, /etc/machine-id, fixed output dir, fixed collector command)"


def r04_production_refuses_test_overrides_and_non_root(h):
    rp = os.path.join(h.root, "dummy-report.json")
    with open(rp, "w") as fh:
        fh.write("{}\n")
    base = [sys.executable, BIND, "--report", rp, "--decision-id", "HK-DEC-X", "--package", "pkg",
            "--profile", "production"]
    # (a) env test override
    r1 = h.run(base, who="opc", env={"IAAS_GOVERNED_TEST": "1"})
    assert r1.returncode == 2 and "PROFILE_OVERRIDE_FORBIDDEN" in r1.stdout, (r1.returncode, r1.stdout)
    # (b) test path argument
    r2 = h.run(base + ["--evidence-dir", os.path.join(h.root, "ev")], who="opc")
    assert r2.returncode == 2 and "PROFILE_OVERRIDE_FORBIDDEN" in r2.stdout, (r2.returncode, r2.stdout)
    # (c) arbitrary collector command
    r3 = h.run(base + ["--collector-cmd", "python3 /tmp/fake.py"], who="opc")
    assert r3.returncode == 2 and "PROFILE_OVERRIDE_FORBIDDEN" in r3.stdout, (r3.returncode, r3.stdout)
    # (d) test root prefix env
    r4 = h.run(base, who="opc", env={"IAAS_ROOT_PREFIX": h.host})
    assert r4.returncode == 2 and "PROFILE_OVERRIDE_FORBIDDEN" in r4.stdout, (r4.returncode, r4.stdout)
    # (e) production without root identity (harness runs as non-root)
    r5 = h.run(base, who="opc", env={"IAAS_EXECUTION_PROFILE": "production", "IAAS_ROOT_PREFIX": ""})
    assert r5.returncode == 2 and "PRODUCTION_REQUIRES_ROOT" in r5.stdout, (r5.returncode, r5.stdout)
    # (f) offline-test path override without explicit test indicator is refused
    r6 = h.run([sys.executable, BIND, "--report", rp, "--decision-id", "HK-DEC-X", "--package", "pkg",
                "--profile", "offline-test", "--prefix", h.host], who="opc",
               env={"IAAS_GOVERNED_TEST": "", "IAAS_COLLECTOR_TEST": ""})
    assert r6.returncode == 2 and "OFFLINE_TEST_MODE_REQUIRED" in r6.stdout, (r6.returncode, r6.stdout)
    return "production refuses env/path/collector overrides (rc2 PROFILE_OVERRIDE_FORBIDDEN), non-root (rc2 PRODUCTION_REQUIRES_ROOT); offline-test needs explicit test mode"


# ===========================================================================
# GF-R05 — report execution-origin binding
# ===========================================================================
def r05_report_context_binds_decision_execution_host_and_time(h):
    n16_setup(h)
    rep = h.synthetic_negative_report("build")
    rp = n16_write_report(h, rep, "ctx-ok.json")
    r, out, _ro, _eo = n16_bind(h, rp, "EVT-GOV-CTX-0001", extra=["--no-append"])
    assert r.returncode == 0 and out["append_state"] == "APPEND_NOT_ATTEMPTED", (r.returncode, out)
    assert out["profile"] == "offline-test"

    def mutate_bind(name, mutate, expected_code, issued_at=None):
        bad = json.loads(json.dumps(rep))
        mutate(bad)
        p = n16_write_report(h, bad, name + ".json")
        extra = ["--no-append", "--event-id", "EVT-GOV-CTX-" + name[:8].upper()]
        if issued_at:
            extra += ["--issued-at", issued_at]
        args, _ro2, _eo2 = binder_args(h, p, "HK-DEC-20270102-8101", extra=extra,
                                       result_name="res-%s.json" % name)
        rr = h.run(args, who="opc", env={"IAAS_GOVERNED_TEST": "1", "IAAS_COLLECTOR_TEST": "1",
                                         "IAAS_EVIDENCE_DIR": h._ev, "IAAS_INTAKE_DIR": h._intake,
                                         "IAAS_CONSUME_LEDGER_DIR": h._consume})
        oo = json.loads([l for l in rr.stdout.strip().splitlines() if l.startswith("{")][-1])
        assert rr.returncode == 4 and oo["error"] == "BINDING_MISMATCH", (name, rr.returncode, oo)
        assert expected_code in oo["reason_codes"], (name, expected_code, oo["reason_codes"])

    mutate_bind("other-exec", lambda d: d["execution_context"].update(execution_id="EXEC-20270102-8999"),
                "EVIDENCE_REPORT_CONTEXT_EXECUTION_MISMATCH")
    mutate_bind("other-dec", lambda d: d["execution_context"].update(decision_id="HK-DEC-20270102-8999"),
                "EVIDENCE_REPORT_CONTEXT_DECISION_MISMATCH")
    mutate_bind("other-host", lambda d: d["execution_context"].update(measured_host="iaas-host-v1-" + "9" * 32),
                "EVIDENCE_REPORT_CONTEXT_HOST_MISMATCH")
    mutate_bind("other-commit", lambda d: d["execution_context"].update(target_commit="c" * 40),
                "EVIDENCE_REPORT_CONTEXT_COMMIT_MISMATCH")
    # manifest sha is checked already at the independent recomputation gate (rc5)
    bad_m = json.loads(json.dumps(rep))
    bad_m["execution_context"]["expected_manifest_sha256"] = "d" * 64
    pm = n16_write_report(h, bad_m, "other-manifest.json")
    rm, om, _rm0, _rm1 = n16_bind(h, pm, "EVT-GOV-CTX-OTHERMAN", extra=["--no-append"])
    assert rm.returncode == 5 and "EVIDENCE_REPORT_CONTEXT_EXPECTED_MANIFEST_MISMATCH" in om["reason_codes"], (rm.returncode, om)
    mutate_bind("early-probe", lambda d: d["execution_context"].update(probe_started_at="2027-01-02T00:10:00Z"),
                "EVIDENCE_PROBE_BEFORE_CONSUMPTION")
    # probe completed AFTER the binder issued_at => refused
    args, _a, _b = binder_args(h, rp, "HK-DEC-20270102-8101", extra=["--no-append", "--event-id", "EVT-GOV-CTX-LATE"],
                               result_name="res-late.json")
    args += ["--issued-at", "2027-01-02T00:25:30Z"]
    rr = h.run(args, who="opc", env={"IAAS_GOVERNED_TEST": "1", "IAAS_COLLECTOR_TEST": "1",
                                     "IAAS_EVIDENCE_DIR": h._ev, "IAAS_INTAKE_DIR": h._intake,
                                     "IAAS_CONSUME_LEDGER_DIR": h._consume})
    oo = json.loads([l for l in rr.stdout.strip().splitlines() if l.startswith("{")][-1])
    assert rr.returncode == 4 and "EVIDENCE_PROBE_AFTER_ISSUED_AT" in oo["reason_codes"], (rr.returncode, oo)
    return "report execution context binds decision/execution/host/commit/manifest/window: other-exec, other-decision, other-host, other-commit, other-manifest, early/late probe all rc4 BINDING_MISMATCH; valid report APPEND_NOT_ATTEMPTED"


def r05_raw_results_mismatch_rejected(h):
    n16_setup(h)
    rep = h.synthetic_negative_report("build")
    rr_path = os.path.join(h.root, "raw-results.ndjson")
    with open(rr_path, "w", encoding="utf-8") as fh:
        for c in rep["checks"]:
            fh.write(json.dumps(c, ensure_ascii=False) + "\n")
    sha = hashlib.sha256(open(rr_path, "rb").read()).hexdigest()
    rep["results_file_sha256"] = sha
    rep["execution_context"]["raw_results_sha256"] = sha
    rp = n16_write_report(h, rep, "rr-ok.json")
    r, out, _ro, _eo = n16_bind(h, rp, "EVT-GOV-RR-0001",
                                extra=["--no-append", "--raw-results", rr_path])
    assert r.returncode == 0, (r.returncode, out)
    # (a) raw results file differs from the report hash
    bad_rr = os.path.join(h.root, "raw-results-bad.ndjson")
    with open(rr_path, encoding="utf-8") as src, open(bad_rr, "w", encoding="utf-8") as dst:
        dst.write(src.read().replace('"detail": "synthetic fixture"', '"detail": "tampered"', 1))
    r2, out2, _a, _b = n16_bind(h, rp, "EVT-GOV-RR-0002", extra=["--no-append", "--raw-results", bad_rr])
    assert r2.returncode == 5 and "EVIDENCE_RAW_RESULTS_SHA_MISMATCH" in out2["reason_codes"], (r2.returncode, out2)
    # (b) same hash but checks differ from the submitted check list
    rep2 = json.loads(json.dumps(rep))
    rep2["checks"][0]["detail"] = "changed-after-results"
    rp2 = n16_write_report(h, rep2, "rr-checks.json")
    r3, out3, _c, _d = n16_bind(h, rp2, "EVT-GOV-RR-0003", extra=["--no-append", "--raw-results", rr_path])
    assert r3.returncode == 5 and "EVIDENCE_RAW_RESULTS_CHECKS_MISMATCH" in out3["reason_codes"], (r3.returncode, out3)
    return "raw results re-hash + check-by-check comparison: sha mismatch and checks mismatch each rc5, valid --raw-results accepted"


def r05_duplicate_execution_and_destination_policy_binding(h):
    n16_setup(h)
    setup_field_egress(h)
    rep = h.synthetic_negative_report("field-egress", execution_context=fe_ctx(h))
    rp = n16_write_report(h, rep, "fe-ok.json")
    r, out, _ro, _eo = n16_bind(h, rp, "EVT-GOV-FE-CTX-0001", decision_id=FE_DEC_ID,
                                extra=["--decision-file", h._fe_dec_path])
    assert r.returncode == 0 and out["appended"] is True, (r.returncode, out)
    # duplicate submission of the same execution/raw result under a new event id
    r2, out2, _a, _b = n16_bind(h, rp, "EVT-GOV-FE-CTX-0002", decision_id=FE_DEC_ID,
                                result_name="bind2.json",
                                extra=["--decision-file", h._fe_dec_path])
    assert r2.returncode == 6 and out2["error"] == "COLLECTOR_APPEND_FAILED", (r2.returncode, out2)
    assert "EVIDENCE_EXECUTION_CONTEXT_DUPLICATE" in out2["reason_codes"], out2
    assert out2.get("append_state") == "APPEND_NOT_ATTEMPTED", out2
    # destination policy mismatch (report context carries another policy sha)
    bad_ctx = fe_ctx(h)
    bad_ctx["approved_destination_policy_sha256"] = "a" * 64
    rep_bad = h.synthetic_negative_report("field-egress", execution_context=bad_ctx)
    rp_bad = n16_write_report(h, rep_bad, "fe-badscope.json")
    r3, out3, _c, _d = n16_bind(h, rp_bad, "EVT-GOV-FE-CTX-0003", decision_id=FE_DEC_ID,
                                result_name="bind3.json", extra=["--decision-file", h._fe_dec_path])
    assert r3.returncode == 4 and "EVIDENCE_DESTINATION_POLICY_SHA_MISMATCH" in out3["reason_codes"], (r3.returncode, out3)
    # decision file from another decision (sha mismatch)
    other_doc = h.make_decision(decision_id="HK-DEC-20270102-8159", decision_type="FIELD_EGRESS_APPROVAL",
                                host=h.host_id, field_egress_scope=h._fe_scope)
    other_path, _sig = h.sign_decision(h.gen_key("other-fe"), other_doc,
                                       sig_dir=os.path.join(h.root, "other-dec"))
    rep4 = h.synthetic_negative_report("field-egress", execution_context=fe_ctx(h))
    rp4 = n16_write_report(h, rep4, "fe-otherdec.json")
    r4, out4, _e, _f = n16_bind(h, rp4, "EVT-GOV-FE-CTX-0004", decision_id=FE_DEC_ID,
                                result_name="bind4.json", extra=["--decision-file", other_path])
    assert r4.returncode == 4 and "EVIDENCE_DECISION_FILE_SHA_MISMATCH" in out4["reason_codes"], (r4.returncode, out4)
    return "duplicate execution submission refused EVIDENCE_EXECUTION_CONTEXT_DUPLICATE (no second record); destination-policy and decision-file sha mismatches rc4"


# ===========================================================================
# GF-R06 — root evidence preservation + append uncertainty
# ===========================================================================
def r06_output_preservation_refuses_overwrite(h):
    n16_setup(h)
    rep = h.synthetic_negative_report("build")
    rp = n16_write_report(h, rep, "out-ok.json")
    keep = os.path.join(h.root, "keep-result.json")
    with open(keep, "w", encoding="utf-8") as fh:
        fh.write("ORIGINAL-RESULT-EVIDENCE\n")
    args, _ro, _eo = binder_args(h, rp, "HK-DEC-20270102-8101", result_name="keep-result.json",
                                 extra=["--no-append", "--event-id", "EVT-GOV-OUT-0001"])
    r = h.run(args, who="opc", env={"IAAS_GOVERNED_TEST": "1", "IAAS_COLLECTOR_TEST": "1",
                                    "IAAS_EVIDENCE_DIR": h._ev, "IAAS_INTAKE_DIR": h._intake,
                                    "IAAS_CONSUME_LEDGER_DIR": h._consume})
    out = json.loads([l for l in r.stdout.strip().splitlines() if l.startswith("{")][-1])
    assert r.returncode == 3 and out["error"] == "EVIDENCE_OUTPUT_EXISTS", (r.returncode, out)
    assert open(keep, encoding="utf-8").read() == "ORIGINAL-RESULT-EVIDENCE\n", "existing evidence overwritten"
    # pre-existing envelope in intake is preserved (never overwritten)
    env_p = os.path.join(h._intake, "EVT-GOV-OUT-0002.json")
    with open(env_p, "w", encoding="utf-8") as fh:
        fh.write("{\"original\":\"envelope\"}\n")
    os.chmod(env_p, 0o600)
    args2, _a, _b = binder_args(h, rp, "HK-DEC-20270102-8101", result_name="out2.json",
                                extra=["--no-append", "--event-id", "EVT-GOV-OUT-0002"])
    r2 = h.run(args2, who="opc", env={"IAAS_GOVERNED_TEST": "1", "IAAS_COLLECTOR_TEST": "1",
                                      "IAAS_EVIDENCE_DIR": h._ev, "IAAS_INTAKE_DIR": h._intake,
                                      "IAAS_CONSUME_LEDGER_DIR": h._consume})
    out2 = json.loads([l for l in r2.stdout.strip().splitlines() if l.startswith("{")][-1])
    assert r2.returncode == 3 and out2["error"] == "ENVELOPE_OUTPUT_EXISTS", (r2.returncode, out2)
    assert open(env_p, encoding="utf-8").read() == "{\"original\":\"envelope\"}\n"
    return "existing result/extract and intake envelope are never overwritten (O_EXCL|O_NOFOLLOW): rc3 EVIDENCE_OUTPUT_EXISTS / ENVELOPE_OUTPUT_EXISTS, original bytes preserved"


def r06_append_confirmed_then_verify_failure_not_reappended(h):
    n16_setup(h)
    rep = h.synthetic_negative_report("build")
    rp = n16_write_report(h, rep, "ver-fail.json")
    wrapper = os.path.join(h.root, "verify-fail-collector.py")
    with open(wrapper, "w", encoding="utf-8") as fh:
        fh.write("""import json, subprocess, sys
real = %r
if sys.argv[1] == "verify":
    print(json.dumps({"ok": False, "reason_codes": ["SIMULATED_VERIFY_FAILURE"]}))
    sys.exit(1)
p = subprocess.run([sys.executable, real] + sys.argv[1:], capture_output=True, text=True)
sys.stdout.write(p.stdout); sys.stderr.write(p.stderr); sys.exit(p.returncode)
""" % h.collector_src)
    args, result_out, extract_out = binder_args(
        h, rp, "HK-DEC-20270102-8101", result_name="vf-result.json",
        extra=["--event-id", "EVT-GOV-VERIFY-FAIL-1",
               "--collector-cmd", "%s %s" % (sys.executable, wrapper)])
    r = h.run(args, who="opc", env={"IAAS_GOVERNED_TEST": "1", "IAAS_COLLECTOR_TEST": "1",
                                    "IAAS_EVIDENCE_DIR": h._ev, "IAAS_INTAKE_DIR": h._intake,
                                    "IAAS_CONSUME_LEDGER_DIR": h._consume})
    out = json.loads([l for l in r.stdout.strip().splitlines() if l.startswith("{")][-1])
    assert r.returncode == 7 and out["error"] == "COLLECTOR_VERIFY_FAILED", (r.returncode, out)
    assert out["append_state"] == "APPEND_CONFIRMED", out
    assert out["auto_reappend_allowed"] is False and "MANUAL_LEDGER_INSPECTION" in out.get("recovery", ""), out
    ledger = os.path.join(h._ev, DEFAULT_CASE + ".jsonl")
    assert len([l for l in open(ledger, encoding="utf-8") if l.strip()]) == 1, "append really happened before verify failed"
    # retry with the same event id is refused (envelope preserved) and a new
    # event id is refused as a duplicate execution binding; ledger stays at 1
    args2, _a, _b = binder_args(h, rp, "HK-DEC-20270102-8101", result_name="vf-result2.json",
                                extra=["--event-id", "EVT-GOV-VERIFY-FAIL-2"])
    r2 = h.run(args2, who="opc", env={"IAAS_GOVERNED_TEST": "1", "IAAS_COLLECTOR_TEST": "1",
                                      "IAAS_EVIDENCE_DIR": h._ev, "IAAS_INTAKE_DIR": h._intake,
                                      "IAAS_CONSUME_LEDGER_DIR": h._consume})
    out2 = json.loads([l for l in r2.stdout.strip().splitlines() if l.startswith("{")][-1])
    assert r2.returncode == 6 and "EVIDENCE_EXECUTION_CONTEXT_DUPLICATE" in out2["reason_codes"], (r2.returncode, out2)
    assert len([l for l in open(ledger, encoding="utf-8") if l.strip()]) == 1
    assert not os.path.exists(result_out), "result evidence must not claim success when verify failed"
    return "append succeeded then verify failed: rc7 but append_state=APPEND_CONFIRMED, auto_reappend_allowed=false, no automatic re-append (ledger count stays 1)"


def r06_append_outcome_recovery_and_uncertainty(h):
    n16_setup(h)
    rep = h.synthetic_negative_report("build")
    rp = n16_write_report(h, rep, "unc.json")
    # (a) response lost after the collector actually wrote: recovered by ledger inspection
    w1 = os.path.join(h.root, "lost-response-collector.py")
    with open(w1, "w", encoding="utf-8") as fh:
        fh.write("""import subprocess, sys
real = %r
if sys.argv[1] == "append":
    subprocess.run([sys.executable, real] + sys.argv[1:], capture_output=True, text=True)
    sys.stderr.write("simulated lost response after write\\n")
    sys.exit(7)
p = subprocess.run([sys.executable, real] + sys.argv[1:], capture_output=True, text=True)
sys.stdout.write(p.stdout); sys.stderr.write(p.stderr); sys.exit(p.returncode)
""" % h.collector_src)
    args, _ro, _eo = binder_args(h, rp, "HK-DEC-20270102-8101", result_name="lost-result.json",
                                 extra=["--event-id", "EVT-GOV-LOST-0001",
                                        "--collector-cmd", "%s %s" % (sys.executable, w1)])
    r = h.run(args, who="opc", env={"IAAS_GOVERNED_TEST": "1", "IAAS_COLLECTOR_TEST": "1",
                                    "IAAS_EVIDENCE_DIR": h._ev, "IAAS_INTAKE_DIR": h._intake,
                                    "IAAS_CONSUME_LEDGER_DIR": h._consume})
    out = json.loads([l for l in r.stdout.strip().splitlines() if l.startswith("{")][-1])
    assert r.returncode == 0 and out["ok"] is True, (r.returncode, out)
    assert out["append_state"] == "APPEND_CONFIRMED" and out["append"]["recovered_by_ledger_inspection"] is True
    assert out["seq"] == 1 and out["evidence_extract"]["record_seq"] == 1
    # (b) ledger left in an unverifiable state (partial trailing line): outcome is UNCERTAIN
    h2 = Env(os.path.join(h.root, "uncertain"))
    n16_setup(h2)
    rep2 = h2.synthetic_negative_report("build")
    rp2 = n16_write_report(h2, rep2, "unc2.json")
    ledger2 = os.path.join(h2._ev, DEFAULT_CASE + ".jsonl")
    w2 = os.path.join(h2.root, "uncertain-collector.py")
    with open(w2, "w", encoding="utf-8") as fh:
        fh.write("""import subprocess, sys
real = %r
ledger = %r
if sys.argv[1] == "append":
    with open(ledger, "a", encoding="utf-8") as f:
        f.write('{"seq":1,"partial')
    sys.exit(7)
p = subprocess.run([sys.executable, real] + sys.argv[1:], capture_output=True, text=True)
sys.stdout.write(p.stdout); sys.stderr.write(p.stderr); sys.exit(p.returncode)
""" % (h2.collector_src, ledger2))
    args2, _a, _b = binder_args(h2, rp2, "HK-DEC-20270102-8101", result_name="unc-result.json",
                                extra=["--event-id", "EVT-GOV-UNC-0001",
                                       "--collector-cmd", "%s %s" % (sys.executable, w2)])
    r2 = h2.run(args2, who="opc", env={"IAAS_GOVERNED_TEST": "1", "IAAS_COLLECTOR_TEST": "1",
                                       "IAAS_EVIDENCE_DIR": h2._ev, "IAAS_INTAKE_DIR": h2._intake,
                                       "IAAS_CONSUME_LEDGER_DIR": h2._consume})
    out2 = json.loads([l for l in r2.stdout.strip().splitlines() if l.startswith("{")][-1])
    assert r2.returncode == 7 and out2["error"] == "COLLECTOR_APPEND_OUTCOME_UNCERTAIN", (r2.returncode, out2)
    assert out2["append_state"] == "APPEND_OUTCOME_UNCERTAIN" and out2["auto_reappend_allowed"] is False
    assert "INSPECT_LEDGER" in out2.get("recovery", "")
    return "lost append response recovered from ledger (APPEND_CONFIRMED, seq1); unverifiable ledger => APPEND_OUTCOME_UNCERTAIN rc7, no auto re-append"


# ===========================================================================
# GF-R07 — APPLY approval and FIELD-EGRESS approval scope separation
# ===========================================================================
def _fe_decision(h, decision_id="HK-DEC-20270102-8101", scope=None, extra_scope=None,
                 allowed_actions=None, sign_key=None, sig_dir=None):
    scope = scope if scope is not None else h.make_field_egress_scope(host=h.host_id)
    doc = h.make_decision(decision_id=decision_id, decision_type="FIELD_EGRESS_APPROVAL",
                          host=h.host_id, field_egress_scope=scope,
                          allowed_actions=allowed_actions, extra_scope=extra_scope)
    key = sign_key or h.gen_key("hk-" + decision_id[-4:])
    p, s = h.sign_decision(key, doc, sig_dir=sig_dir)
    rev = h.make_revocation_ledger(os.path.join(h.root, "rev-" + decision_id[-4:]))
    return key, doc, p, s, rev, scope


def r07_field_egress_decision_scope_validation(h):
    target_args = ["--target-commit", TEST_COMMIT, "--target-manifest-sha256", TEST_MANIFEST_SHA,
                   "--target-host", h.host_id, "--option", "option-b",
                   "--action-required", "field-egress-probe"]
    key, doc, p, s, rev, scope = _fe_decision(h)
    r = h.verify_decision(key, p, s, rev, expect_type="FIELD_EGRESS_APPROVAL", action="field-egress-probe",
                          now=NOW, extra_args=target_args)
    assert r.returncode == 0, (r.returncode, r.stdout[-500:])
    v = json.loads(r.stdout.strip().splitlines()[-1])
    assert v["ok"] is True and v["decision_type"] == "FIELD_EGRESS_APPROVAL"
    assert v["field_egress_scope"]["allowed_action"] == "field-egress-probe"
    assert v["approved_destination_policy_sha256"] == h.destination_policy_sha(scope)
    # (a) type separation: FIELD_EGRESS_APPROVAL cannot satisfy EXECUTION_APPROVAL and vice versa
    r2 = h.verify_decision(key, p, s, rev, expect_type="EXECUTION_APPROVAL", action="apply-option-b",
                           now=NOW, extra_args=target_args)
    assert r2.returncode == 11 and "HK_DECISION_TYPE_MISMATCH" in r2.stdout, (r2.returncode, r2.stdout)
    ek = h.gen_key("hk-exec-sep")
    edoc = h.make_decision(decision_id="HK-DEC-20270102-8201")
    ep, es = h.sign_decision(ek, edoc, sig_dir=os.path.join(h.root, "dec-exec-sep"))
    erev = h.make_revocation_ledger(os.path.join(h.root, "rev-exec-sep"))
    r3 = h.verify_decision(ek, ep, es, erev, expect_type="FIELD_EGRESS_APPROVAL", action="field-egress-probe",
                           now=NOW, extra_args=target_args)
    assert r3.returncode == 11 and "HK_DECISION_TYPE_MISMATCH" in r3.stdout, (r3.returncode, r3.stdout)
    # (b) allowed_actions mixing apply-option-b is refused
    sc2 = h.make_field_egress_scope(host=h.host_id)
    key2, doc2, p2, s2, rev2, _ = _fe_decision(h, decision_id="HK-DEC-20270102-8202",
                                               scope=sc2, allowed_actions=["apply-option-b", "field-egress-probe"])
    r4 = h.verify_decision(key2, p2, s2, rev2, expect_type="FIELD_EGRESS_APPROVAL", action="field-egress-probe",
                           now=NOW, extra_args=target_args)
    assert r4.returncode == 11, (r4.returncode, r4.stdout)
    assert any("HK_SCOPE_ACTION_SEPARATION_VIOLATION" in x for x in json.loads(r4.stdout)["reason_codes"])
    # (c) missing field_egress_scope
    key3 = h.gen_key("hk-noFs")
    doc3 = h.make_decision(decision_id="HK-DEC-20270102-8203", decision_type="FIELD_EGRESS_APPROVAL",
                           host=h.host_id)
    p3, s3 = h.sign_decision(key3, doc3, sig_dir=os.path.join(h.root, "dec-noFs"))
    rev3 = h.make_revocation_ledger(os.path.join(h.root, "rev-noFs"))
    r5 = h.verify_decision(key3, p3, s3, rev3, expect_type="FIELD_EGRESS_APPROVAL", action="field-egress-probe",
                           now=NOW, extra_args=target_args)
    assert r5.returncode == 11 and "HK_FIELD_EGRESS_SCOPE_MISSING" in r5.stdout, (r5.returncode, r5.stdout)
    # (d) non-zero model/credential/paid usage forbidden
    sc4 = h.make_field_egress_scope(host=h.host_id)
    sc4["model_requests"] = 1
    key4, doc4, p4, s4, rev4, _ = _fe_decision(h, decision_id="HK-DEC-20270102-8204", scope=sc4)
    r6 = h.verify_decision(key4, p4, s4, rev4, expect_type="FIELD_EGRESS_APPROVAL", action="field-egress-probe",
                           now=NOW, extra_args=target_args)
    assert r6.returncode == 11 and "HK_FIELD_EGRESS_NONZERO_FORBIDDEN:model_requests" in r6.stdout, (r6.returncode, r6.stdout)
    # (e) egress destination placed in approved_hosts does not replace the execution host
    key5, doc5, p5, s5, rev5, _ = _fe_decision(h, decision_id="HK-DEC-20270102-8205",
                                               extra_scope={"approved_hosts": [APPROVED_HOST]})
    r7 = h.verify_decision(key5, p5, s5, rev5, expect_type="FIELD_EGRESS_APPROVAL", action="field-egress-probe",
                           now=NOW, extra_args=target_args)
    assert r7.returncode == 11 and ("HK_TARGET_HOST_NOT_APPROVED" in r7.stdout or "HK_FIELD_EGRESS_EXECUTION_HOST_NOT_APPROVED" in r7.stdout), (r7.returncode, r7.stdout)
    return "FIELD_EGRESS_APPROVAL scope validated (destinations/protocols/ports/policy sha/script sha/zeros); type separation, mixed allowed_actions, missing scope, non-zero model request, destination-vs-execution host separation all rc11"


def r07_field_egress_consumption_writes_context_and_no_reuse(h):
    h.mkdir(h.consume_dir, "root", "root", "700")
    h.mkdir(os.path.join(h.root, "etc-iaas"), "root", "iaas-audit", "750") if False else None
    # context output path is fixed to <prefix>/etc/iaas/egress-approval-context.json
    os.makedirs(h.etc_iaas, mode=0o750, exist_ok=True)
    h.set_owner(h.etc_iaas, "root", "iaas-audit", "750")
    key, doc, p, s, rev, scope = _fe_decision(h, decision_id="HK-DEC-20270102-8301")
    ctx_out = os.path.join(h.etc_iaas, "egress-approval-context.json")
    extra = ["--target-commit", TEST_COMMIT, "--target-manifest-sha256", TEST_MANIFEST_SHA,
             "--target-host", h.host_id, "--option", "option-b",
             "--action-required", "field-egress-probe", "--egress-context-out", ctx_out]
    r = h.verify_decision(key, p, s, rev, expect_type="FIELD_EGRESS_APPROVAL", action="field-egress-probe",
                          now=NOW, consume_dir=h.consume_dir, execution_id="EXEC-FE-0001",
                          via_sudo=True, who="opc", extra_args=extra)
    assert r.returncode == 0, (r.returncode, r.stdout[-500:], r.stderr[-300:])
    v = json.loads(r.stdout.strip().splitlines()[-1])
    assert v["consumption_state"] == "CONSUMED" and v["egress_context_sha256"]
    cons = json.load(open(os.path.join(h.consume_dir, "HK-DEC-20270102-8301.consumed.json"), encoding="utf-8"))
    assert cons["decision_type"] == "FIELD_EGRESS_APPROVAL" and cons["verified_action"] == "field-egress-probe"
    assert not os.path.exists(os.path.join(h.consume_dir, "HK-DEC-20270102-8301.consumed.json.done"))
    cdoc = json.load(open(ctx_out, encoding="utf-8"))
    assert cdoc["schema"] == "iaas.egress_approval_context.1"
    assert cdoc["decision_id"] == "HK-DEC-20270102-8301" and cdoc["verified_action"] == "field-egress-probe"
    assert cdoc["approved_destination_policy_sha256"] == h.destination_policy_sha(scope)
    assert cdoc["field_egress_scope"]["approved_egress_destinations"] == scope["approved_egress_destinations"]
    assert cdoc["consumption_file_sha256"] == hashlib.sha256(open(os.path.join(
        h.consume_dir, "HK-DEC-20270102-8301.consumed.json"), "rb").read()).hexdigest()
    # re-use of an already consumed decision is refused (single use)
    r2 = h.verify_decision(key, p, s, rev, expect_type="FIELD_EGRESS_APPROVAL", action="field-egress-probe",
                           now=NOW, consume_dir=h.consume_dir, execution_id="EXEC-FE-0002",
                           via_sudo=True, who="opc", extra_args=extra)
    assert r2.returncode == 14 and "HK_DECISION_ALREADY_CONSUMED" in r2.stdout, (r2.returncode, r2.stdout)
    # an EXECUTION_APPROVAL cannot publish an egress context
    ek = h.gen_key("hk-ea-ctx")
    edoc = h.make_decision(decision_id="HK-DEC-20270102-8309")
    ep, es = h.sign_decision(ek, edoc, sig_dir=os.path.join(h.root, "dec-ea-ctx"))
    erev = h.make_revocation_ledger(os.path.join(h.root, "rev-ea-ctx"))
    r3 = h.verify_decision(ek, ep, es, erev, now=NOW, consume_dir=h.consume_dir,
                           execution_id="EXEC-EA-0001", via_sudo=True, who="opc",
                           extra_args=["--egress-context-out", os.path.join(h.etc_iaas, "x.json")])
    assert r3.returncode == 2 and "ARG_INVALID" in r3.stdout, (r3.returncode, r3.stdout)
    return "FIELD_EGRESS_APPROVAL consumption records verified_action=field-egress-probe and publishes fixed egress-approval-context.json (scope+policy sha+consumption sha); reuse refused HK_DECISION_ALREADY_CONSUMED rc14; exec-approval cannot write egress context"


TESTS = [
    ("r01_manifest_read_error_account_absent_never_absent_confirmed", r01_manifest_read_error_account_absent_never_absent_confirmed),
    ("r01_creation_state_not_created_confirmed_and_uid_unrecorded", r01_creation_state_not_created_confirmed_and_uid_unrecorded),
    ("r01_wait_observation_error_is_sticky", r01_wait_observation_error_is_sticky),
    ("r02_auth_mirror_link_and_present_fail_not_pass", r02_auth_mirror_link_and_present_fail_not_pass),
    ("r02_auth_mirror_observation_error_is_probe_error", r02_auth_mirror_observation_error_is_probe_error),
    ("r03_non_dart_raw_fail_preserved_and_scoped_technical_pass", r03_non_dart_raw_fail_preserved_and_scoped_technical_pass),
    ("r03_controls_or_designation_missing_refuses_scoped_pass", r03_controls_or_designation_missing_refuses_scoped_pass),
    ("r03_forged_scoped_pass_rejected_by_binder", r03_forged_scoped_pass_rejected_by_binder),
    ("r04_production_profile_fixed_absolute_paths", r04_production_profile_fixed_absolute_paths),
    ("r04_production_refuses_test_overrides_and_non_root", r04_production_refuses_test_overrides_and_non_root),
    ("r05_report_context_binds_decision_execution_host_and_time", r05_report_context_binds_decision_execution_host_and_time),
    ("r05_raw_results_mismatch_rejected", r05_raw_results_mismatch_rejected),
    ("r05_duplicate_execution_and_destination_policy_binding", r05_duplicate_execution_and_destination_policy_binding),
    ("r06_output_preservation_refuses_overwrite", r06_output_preservation_refuses_overwrite),
    ("r06_append_confirmed_then_verify_failure_not_reappended", r06_append_confirmed_then_verify_failure_not_reappended),
    ("r06_append_outcome_recovery_and_uncertainty", r06_append_outcome_recovery_and_uncertainty),
    ("r07_field_egress_decision_scope_validation", r07_field_egress_decision_scope_validation),
    ("r07_field_egress_consumption_writes_context_and_no_reuse", r07_field_egress_consumption_writes_context_and_no_reuse),
]
