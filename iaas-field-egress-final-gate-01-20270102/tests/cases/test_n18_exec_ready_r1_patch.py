#!/usr/bin/env python3
"""IAAS-FIELD-EGRESS-EXEC-READY-R1-PATCH (Astra v14.49 R1-B01~B05 + R1-M01/M02).

Each test first reproduces the pre-patch counterexample and then asserts the
patched PASS / fail-closed refusal. The card-driven offline end-to-end
rehearsal (card_driven_offline_e2e_rehearsal) uses the SHIPPED unsigned
templates (06-DECISION-A-APPLY-TEMPLATE.unsigned.json,
06-DECISION-B-FIELD-EGRESS-TEMPLATE.unsigned.json) filled only with synthetic
values, through: schema -> sign -> consume -> apply -> egress consume ->
single probe start claim -> 26-check raw run (24P/2F preserved) -> counted
probe evidence -> report -> binder -> collector append/verify/head -> ledger
readback -> probe finish.

Everything runs offline in temporary roots (synthetic fixtures, ephemeral
Ed25519 keys, no VM, no external network, no real credential, $0).
"""
from __future__ import annotations

import hashlib
import ipaddress
import json
import os
import re
import socket
import ssl
import subprocess
import sys
import threading
import time
from datetime import datetime, timedelta, timezone

from harness import (SCRIPTS, PKG, Env, DEFAULT_CASE, TEST_COMMIT, TEST_MANIFEST_SHA,
                     TEST_PROBE_SCRIPT_SHA, BLOCKED_V4, APPROVED_HOST, APPROVED_V4)
from test_n12_os_val_prep_ap_s import apply_args, make_decision_files
from test_n16_governed_ledger_binding import (setup as n16_setup, setup_field_egress, fe_ctx,
                                              bind as n16_bind,
                                              write_report as n16_write_report,
                                              envvars as n16_envvars, DEC_ID, EXEC_ID, DEC_SHA,
                                              FE_DEC_ID)

VERIFY = os.path.join(SCRIPTS, "verify-boundary-negatives.sh")
MANIFEST = os.path.join(SCRIPTS, "expected-ids.manifest.json")
POLICY_FILE = os.path.join(SCRIPTS, "field-egress-probe-policy.json")
SCHEMA_FILE = os.path.join(SCRIPTS, "hk-decision.schema.json")
APPLY = os.path.join(SCRIPTS, "apply-option-b.sh")
TMPL_A = os.path.join(PKG, "06-DECISION-A-APPLY-TEMPLATE.unsigned.json")
TMPL_B = os.path.join(PKG, "06-DECISION-B-FIELD-EGRESS-TEMPLATE.unsigned.json")
MANIFEST_SHA = hashlib.sha256(open(MANIFEST, "rb").read()).hexdigest()
WORK_ID = "IAAS-FIELD-EGRESS-FINAL-GATE-01"
OLD_CARD_CASE = "IAAS-FIELD-EGRESS-EXEC-READY-R1"
LOOPBACK = str(ipaddress.ip_address(0x7F000001))
OTHER_PIN = str(ipaddress.ip_address(0xCB007109))


def canon(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def csha(o):
    return hashlib.sha256(canon(o).encode("utf-8")).hexdigest()


def write_probe_input(h, name, doc):
    """FINAL-GATE-01 (PATCH-G02): probe-claim / probe-finish input files must be
    regular non-symlink 0600 files inside the approved intake directory."""
    p = os.path.join(h.intake_dir, name)
    fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, sort_keys=True)
    return p


def non_dart_env():
    return {
        "TEST_FAKE_SYSTEMCTL_DOWN": "dart-monitor,dart-collab,codex-watch,actions.runner.rhk103-dart.oracle-dart2",
        "TEST_FAKE_SS_PORTS": "22",
    }


# ---------------------------------------------------------------------------
# minimal JSON-Schema (subset used by hk-decision.schema.json) validator
# ---------------------------------------------------------------------------
def _type_ok(v, t):
    if t == "object":
        return isinstance(v, dict)
    if t == "array":
        return isinstance(v, list)
    if t == "string":
        return isinstance(v, str)
    if t == "integer":
        return isinstance(v, int) and not isinstance(v, bool)
    if t == "boolean":
        return isinstance(v, bool)
    return True


def validate_schema(inst, schema, path="$", errs=None):
    if errs is None:
        errs = []
    if "const" in schema and inst != schema["const"]:
        errs.append("%s: const != %r" % (path, schema["const"]))
    if "enum" in schema and inst not in schema["enum"]:
        errs.append("%s: not in enum %r" % (path, schema["enum"]))
    t = schema.get("type")
    if t is not None and not _type_ok(inst, t):
        errs.append("%s: expected %s" % (path, t))
        return errs
    if isinstance(inst, dict):
        for req in schema.get("required", []):
            if req not in inst:
                errs.append("%s: missing required %s" % (path, req))
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            for k in inst:
                if k not in props:
                    errs.append("%s: additional property %s" % (path, k))
        for k, v in inst.items():
            if k in props:
                validate_schema(v, props[k], "%s.%s" % (path, k), errs)
    if isinstance(inst, list):
        if "minItems" in schema and len(inst) < schema["minItems"]:
            errs.append("%s: minItems %s" % (path, schema["minItems"]))
        if "maxItems" in schema and len(inst) > schema["maxItems"]:
            errs.append("%s: maxItems %s" % (path, schema["maxItems"]))
        if "items" in schema:
            for i, it in enumerate(inst):
                validate_schema(it, schema["items"], "%s[%d]" % (path, i), errs)
    if isinstance(inst, str):
        if "minLength" in schema and len(inst) < schema["minLength"]:
            errs.append("%s: minLength" % path)
        if "pattern" in schema and not re.search(schema["pattern"], inst):
            errs.append("%s: pattern mismatch %r" % (path, schema["pattern"]))
    if isinstance(inst, int) and not isinstance(inst, bool):
        if "minimum" in schema and inst < schema["minimum"]:
            errs.append("%s: < minimum" % path)
        if "maximum" in schema and inst > schema["maximum"]:
            errs.append("%s: > maximum" % path)
    return errs


def _now_iso(delta_seconds=0):
    return (datetime.now(timezone.utc) + timedelta(seconds=delta_seconds)).strftime("%Y-%m-%dT%H:%M:%SZ")


def run_verify(h, stage="field-egress", extra=None, env=None, report=None, results=None,
               who="iaas-audit", case_id=None, approved_host=None):
    report = report or os.path.join(h.root, "report-%s.json" % stage)
    results = results or os.path.join(h.root, "results-%s.ndjson" % stage)
    args = ["bash", VERIFY, "--mode", "option-b", "--stage", stage, "--run-root", h.run_root,
            "--input-dir", h.input_dir, "--runner", h.runner, "--expected-manifest", MANIFEST,
            "--report", report, "--results", results, "--blocked-probe-ip", BLOCKED_V4]
    if case_id:
        args += ["--case-id", case_id]
    if stage == "field-egress":
        args += ["--approved-host", approved_host or APPROVED_HOST, "--approved-port", "443"]
    if extra:
        args += extra
    r = h.run(args, who=who, env=env, timeout=200)
    rep = json.load(open(report, encoding="utf-8")) if os.path.exists(report) else None
    return r, rep, report, results


def probe_calls(h):
    p = os.path.join(h.fake_sys, "bwrap_calls.jsonl")
    if not os.path.exists(p):
        return []
    out = []
    for ln in open(p, encoding="utf-8"):
        ln = ln.strip()
        if not ln:
            continue
        try:
            out.append(json.loads(ln))
        except Exception:
            pass
    return out


def egress_probe_call_count(h):
    return sum(1 for c in probe_calls(h) if any(str(x).endswith("field_egress_probe.py") for x in c.get("cmd", [])))


def write_apply_ctx(h, did="HK-DEC-20270102-7301", dsha="1" * 64, exec_id="EXEC-20270102-7302",
                    cons_sha="2" * 64, consumed_at="2027-01-02T00:19:00Z"):
    doc = {
        "schema": "iaas.execution_context.1", "case_id": DEFAULT_CASE, "decision_id": did,
        "decision_sha256": dsha, "execution_id": exec_id, "target_commit": TEST_COMMIT,
        "target_manifest_sha256": TEST_MANIFEST_SHA, "target_host": h.host_id,
        "consumption_file_sha256": cons_sha, "consumed_at_utc": consumed_at,
        "installed_at_utc": "2027-01-02T00:19:30Z",
    }
    p = os.path.join(h.etc_iaas, "execution-context.json")
    h.write_file(p, json.dumps(doc, indent=2) + "\n", "root", "root", "644")
    return p, doc


def write_egress_ctx(h, scope, fe_did="HK-DEC-20270102-7311", fe_dsha="3" * 64,
                     fe_exec="EXEC-20270102-7312", policy_sha=None, valid_from=None,
                     valid_until=None, script_sha=None, write_consumption=True):
    if write_consumption:
        _rec, cons_sha = h.write_consumption(
            h.consume_dir, fe_did, fe_dsha, fe_exec, case_id=DEFAULT_CASE, host=h.host_id,
            commit=TEST_COMMIT, manifest_sha=TEST_MANIFEST_SHA, decision_type="FIELD_EGRESS_APPROVAL",
            verified_action="field-egress-probe", consumed_at="2027-01-02T00:19:30Z")
    else:
        cons_sha = "4" * 64
    psha = policy_sha or h.destination_policy_sha(scope)
    doc = {
        "schema": "iaas.egress_approval_context.1", "case_id": DEFAULT_CASE,
        "decision_id": fe_did, "decision_sha256": fe_dsha, "decision_type": "FIELD_EGRESS_APPROVAL",
        "verified_action": "field-egress-probe", "execution_id": fe_exec, "target_host": h.host_id,
        "target_commit": TEST_COMMIT, "target_manifest_sha256": TEST_MANIFEST_SHA,
        "package": WORK_ID, "consumption_file_sha256": cons_sha, "field_egress_scope": scope,
        "approved_destination_policy_sha256": psha, "approved_probe_policy_sha256": psha,
        "approved_probe_script_sha256": script_sha or scope["approved_probe_script_sha256"],
    }
    if valid_from is not None:
        doc["valid_from"] = valid_from
    if valid_until is not None:
        doc["valid_until"] = valid_until
    p = os.path.join(h.etc_iaas, "egress-approval-context.json")
    h.write_file(p, json.dumps(doc, indent=2) + "\n", "root", "root", "644")
    return p, doc


def setup_field_host(h, allow_host=True, scope_kwargs=None):
    h.install_boundary_state(allowlist_text=(APPROVED_HOST + "\n") if allow_host else "# empty allowlist\n")
    if allow_host:
        r0 = h.run(["sudo", "-n", h.egress_helper, "refresh"], who="iaas-audit")
        assert r0.returncode == 0, r0.stderr
    scope = h.make_field_egress_scope(host=h.host_id, **(scope_kwargs or {}))
    apply_p, apply_doc = write_apply_ctx(h)
    eg_p, eg_doc = write_egress_ctx(h, scope)
    return scope, apply_p, eg_p


# ===========================================================================
# R1-B01 — governed case id vs work/package id + signable unsigned templates
# ===========================================================================
def b01_case_id_split_refused_and_unsigned_templates_schema_valid(h):
    schema = json.load(open(SCHEMA_FILE, encoding="utf-8"))
    tmpl_a = json.load(open(TMPL_A, encoding="utf-8"))
    tmpl_b = json.load(open(TMPL_B, encoding="utf-8"))
    # shipped templates pass hk-decision.schema.json as-is
    assert validate_schema(tmpl_a, schema) == [], validate_schema(tmpl_a, schema)
    assert validate_schema(tmpl_b, schema) == [], validate_schema(tmpl_b, schema)
    # governed case is one value everywhere; package/work id is a separate value
    assert tmpl_a["case_id"] == tmpl_b["case_id"] == DEFAULT_CASE
    assert tmpl_a["target"]["package"] == tmpl_b["target"]["package"] == WORK_ID
    assert OLD_CARD_CASE not in tmpl_a["case_id"] and OLD_CARD_CASE not in tmpl_b["case_id"]
    assert tmpl_a["decision_type"] == "EXECUTION_APPROVAL" and "apply-option-b" in tmpl_a["decision_scope"]["allowed_actions"]
    assert "field-egress-probe" not in tmpl_a["decision_scope"]["allowed_actions"]
    assert tmpl_b["decision_type"] == "FIELD_EGRESS_APPROVAL"
    fs = tmpl_b["decision_scope"]["field_egress_scope"]
    assert fs["allowed_action"] == "field-egress-probe"
    assert fs["approved_egress_destinations"] == [{"host": "chatgpt.com", "protocol": "tcp", "port": 443}]
    assert fs["dns_resolution_scope"] == "PINNED_HOSTS_ONLY"
    assert (fs["model_requests"], fs["credential_accesses"], fs["paid_usage_microusd"]) == (0, 0, 0)
    assert (fs["max_connection_attempts"], fs["max_transfer_bytes"], fs["max_elapsed_seconds"],
            fs["max_http_requests"], fs["automatic_retry_count"]) == (6, 262144, 600, 1, 0)
    # required machine fields of the schema are present (no HK hand-fill)
    for req in ("schema", "decision_id", "decision_type", "action", "case_id", "authority",
                "issued_by_non_hk", "issued_at", "valid_from", "valid_until", "revoked",
                "single_use", "evidence_refs"):
        assert req in tmpl_a and req in tmpl_b, req
    assert tmpl_a["target"]["target_manifest_sha256"] == TEST_MANIFEST_SHA == tmpl_b["target"]["target_manifest_sha256"]
    # probe policy document reproduces the signed policy hash
    pol = json.load(open(POLICY_FILE, encoding="utf-8"))
    assert csha(pol) == fs["approved_probe_policy_sha256"]
    assert fs["approved_probe_script_sha256"] == TEST_PROBE_SCRIPT_SHA
    # pre-patch counterexample: a report bound to the OLD card case id is refused
    n16_setup(h)
    rep = h.synthetic_negative_report("build")
    rep["case_id"] = OLD_CARD_CASE
    rp = n16_write_report(h, rep, "old-case.json")
    r, out, _ro, _eo = n16_bind(h, rp, "EVT-GOV-B01-OLD-1")
    assert r.returncode == 3 and out["error"] == "EVIDENCE_RAW_CASE_MISMATCH", (r.returncode, out)
    # field-egress verify refuses a --case-id that differs from the bound context
    hh = Env(os.path.join(h.root, "verify-case"))
    setup_field_host(hh)
    rv, repv, _rp, _rs = run_verify(hh, stage="field-egress", env=non_dart_env(), case_id=OLD_CARD_CASE,
                                    extra=["--environment-class", "NON_DART_DISPOSABLE_VALIDATION"])
    assert rv.returncode == 4 and "E_CASE_ID_MISMATCH" in rv.stderr, (rv.returncode, rv.stderr[-400:])
    assert egress_probe_call_count(hh) == 0, "no probe connection may start when the case id mismatches"
    assert not os.path.exists(os.path.join(hh.evidence, "probe-executions")), "no start claim on case mismatch"
    return ("templates pass schema v4; governed case %s unified (package/work id %s separate); old card case "
            "refused by binder rc3 and by verify rc4 before any probe" % (DEFAULT_CASE, WORK_ID))


# ===========================================================================
# R1-B02 — observation-derived DNS/policy/pin evidence + tamper counterexamples
# ===========================================================================
def b02_dns_observation_counterexample_and_evidence_tamper_refused(h):
    # (a) real run with DNS resolved instead of blocked: evidence is NOT fixed success
    hh = Env(os.path.join(h.root, "dns"))
    setup_field_host(hh)
    env = dict(non_dart_env(), TEST_BWRAP_DNS="resolved")
    r, rep, _rp, _rs = run_verify(hh, stage="field-egress", env=env,
                                  extra=["--environment-class", "NON_DART_DISPOSABLE_VALIDATION"])
    assert rep is not None, r.stderr[-500:]
    ev = rep["field_egress_evidence"]
    assert ev["schema"] == "iaas.field_egress_evidence.2"
    assert ev["dns_scope"]["dns_probe_observation"] == "DNS_RESOLVED", ev["dns_scope"]
    assert ev["dns_scope"]["dns_observation_status"] == "NOT_VERIFIED"
    assert ev["dns_scope"]["hosts_probe_observation"] == "HOSTS_PINNED"
    assert ev["dns_scope"]["resolv_conf_observation"]["present"] is None, "resolv.conf observation is unknown when DNS resolved (never fixed False)"
    tr = rep["field_egress_technical_result"]
    assert tr["dns_scope_verified"] is False and tr["status"] == "NOT_VERIFIED", tr
    assert "DNS_SCOPE_NOT_VERIFIED" in tr["reason_codes"], tr["reason_codes"]
    # pre-patch counterexample: fixed values always said sandbox_resolv_conf_present=False/hosts_pinned=True
    assert "sandbox_resolv_conf_present" not in ev["dns_scope"] and "hosts_pinned" not in ev["dns_scope"]
    assert ev["policy_maintenance"]["policy_observation_status"] == "POLICY_VERIFIED_BEFORE_AND_AFTER"
    assert ev["policy_maintenance"]["policy_lost_observed"] is False
    assert ev["policy_maintenance"]["continuous_policy_monitoring"] == "CONTINUOUS_POLICY_MONITORING_NOT_VERIFIED"
    assert "policy_lost" not in ev["policy_maintenance"]
    # (b) tamper counterexamples: recomputation refuses forged fixed-success / changed policy evidence
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "bind_mod_b02", os.path.join(PKG, "04-GOVERNED-LEDGER-BINDING", "iaas-governed-bind.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    ev_ok = json.loads(json.dumps(ev))
    ev_ok["dns_scope"].update({"dns_probe_observation": "DNS_BLOCKED",
                               "dns_observation_status": "OBSERVED_PINNED_ONLY",
                               "resolv_conf_observation": {"present": False}})
    tr_ok = mod.compute_technical_result(rep["checks"], rep["expected_ids"], rep["overall"], rep["verdict"],
                                         ev_ok, rep["execution_context"], "field-egress", rep["counts"],
                                         mod.ENV_CLASS_DESIGNATED)
    assert tr_ok["dns_scope_verified"] is True, tr_ok["reason_codes"]
    for name, mutate, key in (
        ("policy_changed", lambda e: e["policy_maintenance"].update(
            {"policy_after_sha256": "f" * 64, "policy_observation_status": "POLICY_CHANGED_DURING_PROBE",
             "policy_lost_observed": True}), "policy_maintained_verified"),
        ("policy_unavailable", lambda e: e["policy_maintenance"].update(
            {"policy_before_sha256": None, "policy_after_sha256": None,
             "policy_observation_status": "POLICY_OBSERVATION_UNAVAILABLE",
             "policy_lost_observed": None}), "policy_maintained_verified"),
        ("peer_not_pinned", lambda e: e["tls_identity"].update(
            {"peer_ip_in_approved_pin_set": False}), "tls_identity_verified"),
        ("pin_set_mismatch", lambda e: e["dns_scope"].update(
            {"approved_pin_set_sha256": "e" * 64}), "dns_scope_verified"),
    ):
        bad = json.loads(json.dumps(ev_ok))
        mutate(bad)
        trb = mod.compute_technical_result(rep["checks"], rep["expected_ids"], rep["overall"], rep["verdict"],
                                           bad, rep["execution_context"], "field-egress", rep["counts"],
                                           mod.ENV_CLASS_DESIGNATED)
        assert trb[key] is False and trb["status"] == "NOT_VERIFIED", (name, trb["status"], trb["reason_codes"])
    return ("DNS resolved counterexample => observation-derived evidence DNS_RESOLVED / NOT_VERIFIED (no fixed "
            "success values); policy/pin tampering recomputed to NOT_VERIFIED")


# ===========================================================================
# R1-B03 — integrated limits enforced (connection attempts / transfer / elapsed)
# ===========================================================================
def b03_connection_attempt_limit_refuses_before_connect(h):
    # pre-patch counterexample: a policy max_connection_attempts=1 allowed the
    # probe to open 2+ approved-destination connections regardless of the limit.
    hh = Env(os.path.join(h.root, "connlimit"))
    setup_field_host(hh, scope_kwargs={"max_connection_attempts": 1})
    r, rep, _rp, _rs = run_verify(hh, stage="field-egress", env=non_dart_env(),
                                  extra=["--environment-class", "NON_DART_DISPOSABLE_VALIDATION"])
    assert rep is not None, r.stderr[-500:]
    ev = rep["field_egress_evidence"]
    lim = ev["limits"]
    assert lim["max_connection_attempts"] == 1, lim
    assert lim["connection_attempts_used"] == 1, lim
    assert lim["probe_connection_attempts"] == 0, "the counted probe must not have connected"
    assert lim["limit_enforcement"] == "LIMIT_EXCEEDED:max_connection_attempts", lim
    assert ev["tls_identity"]["status"] == "TLS_FAILED" and "limit_refused" in (ev["tls_identity"]["reason"] or "")
    assert egress_probe_call_count(hh) == 0, "no second approved connection attempt may be launched"
    checks = {c["id"]: c for c in rep["checks"]}
    assert checks["client_approved_host_reachable"]["status"] == "PASS", checks["client_approved_host_reachable"]
    assert rep["overall"] == "FAIL" and rep["verdict"] == "FAIL"
    assert rep["field_egress_technical_result"]["probe_limits_verified"] is False
    assert rep["field_egress_technical_result"]["status"] == "NOT_VERIFIED"
    assert r.returncode != 0
    status = json.load(open(os.path.join(hh.evidence, "probe-executions",
                                         "EXEC-20270102-7312.state.json"), encoding="utf-8"))
    assert status["state"] == "PROBE_FINISHED" and status["outcome"] == "PROBE_ABORTED_LIMIT_EXCEEDED", status
    return "max_connection_attempts=1: one approved attempt used, the second refused before sandbox launch (0 counted probe calls), LIMIT_EXCEEDED, raw overall FAIL, state PROBE_ABORTED_LIMIT_EXCEEDED"


def b03_transfer_and_elapsed_limit_counterexamples(h):
    # (a) probe-reported transfer limit exceeded => LIMIT_EXCEEDED:max_transfer_bytes
    ha = Env(os.path.join(h.root, "xfer"))
    setup_field_host(ha)
    env = dict(non_dart_env(), TEST_BWRAP_EGRESS_PROBE="transfer_limit")
    r, rep, _rp, _rs = run_verify(ha, stage="field-egress", env=env,
                                  extra=["--environment-class", "NON_DART_DISPOSABLE_VALIDATION"])
    lim = rep["field_egress_evidence"]["limits"]
    assert lim["limit_enforcement"] == "LIMIT_EXCEEDED:max_transfer_bytes", lim
    assert lim["transfer_bytes_used"] > lim["max_transfer_bytes"] and lim["max_transfer_bytes"] == 262144
    assert rep["overall"] == "FAIL" and rep["field_egress_technical_result"]["probe_limits_verified"] is False
    assert rep["field_egress_technical_result"]["status"] == "NOT_VERIFIED"
    # (b) probe-reported elapsed limit exceeded => LIMIT_EXCEEDED:max_elapsed_seconds
    hb = Env(os.path.join(h.root, "elapsed"))
    setup_field_host(hb)
    env2 = dict(non_dart_env(), TEST_BWRAP_EGRESS_PROBE="elapsed_limit")
    r2, rep2, _rp2, _rs2 = run_verify(hb, stage="field-egress", env=env2,
                                      extra=["--environment-class", "NON_DART_DISPOSABLE_VALIDATION"])
    lim2 = rep2["field_egress_evidence"]["limits"]
    assert lim2["limit_enforcement"] == "LIMIT_EXCEEDED:max_elapsed_seconds", lim2
    assert lim2["limit_exceeded"] == "max_elapsed_seconds" and lim2["max_elapsed_seconds"] == 600
    assert rep2["field_egress_evidence"]["probe_observation"]["elapsed_seconds"] > 600
    assert rep2["overall"] == "FAIL" and rep2["field_egress_technical_result"]["status"] == "NOT_VERIFIED"
    # (c) HTTP request cap / retry zero are part of the enforced policy
    pol = json.load(open(POLICY_FILE, encoding="utf-8"))
    assert pol["max_http_requests"] == 1 and pol["automatic_retry_count"] == 0
    return "transfer (300000 > 262144) and elapsed (999 > 600) exceedances each abort evidence to LIMIT_EXCEEDED + NOT_VERIFIED; policy fixes GET/=1 and retry=0"


def b03_real_counted_probe_enforces_limits_and_peer_pin(h):
    """Runs the EXACT shipped counted probe program (extracted from
    verify-boundary-negatives.sh) against a local synthetic TLS server on
    loopback: real socketpair byte counting, real deadline, real GET /,
    redirect not followed, peer pin membership. No external network."""
    src = open(VERIFY, encoding="utf-8").read()
    m = re.search(r"cat > \"\$FIXTURE/field_egress_probe\.py\" <<'PY'\n(.*?)\nPY\n", src, re.S)
    assert m, "embedded probe script not found"
    probe_src = m.group(1)
    probe_path = os.path.join(h.root, "field_egress_probe.py")
    open(probe_path, "w", encoding="utf-8").write(probe_src)

    from cryptography import x509
    from cryptography.x509.oid import NameOID
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa

    def _key():
        return rsa.generate_private_key(public_exponent=65537, key_size=2048)

    now = datetime.now(timezone.utc)
    ca_key = _key()
    ca_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "iaas synthetic test CA")])
    ca_cert = (x509.CertificateBuilder().subject_name(ca_name).issuer_name(ca_name)
               .public_key(ca_key.public_key()).serial_number(x509.random_serial_number())
               .not_valid_before(now - timedelta(days=1)).not_valid_after(now + timedelta(days=2))
               .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
               .sign(ca_key, hashes.SHA256()))
    srv_key = _key()
    srv_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, APPROVED_HOST)])
    srv_cert = (x509.CertificateBuilder().subject_name(srv_name).issuer_name(ca_name)
                .public_key(srv_key.public_key()).serial_number(x509.random_serial_number())
                .not_valid_before(now - timedelta(days=1)).not_valid_after(now + timedelta(days=2))
                .add_extension(x509.SubjectAlternativeName([x509.DNSName(APPROVED_HOST)]), critical=False)
                .sign(ca_key, hashes.SHA256()))
    ca_pem = os.path.join(h.root, "ca.pem")
    open(ca_pem, "wb").write(ca_cert.public_bytes(serialization.Encoding.PEM))
    chain_pem = os.path.join(h.root, "server-chain.pem")
    with open(chain_pem, "wb") as fh:
        fh.write(srv_cert.public_bytes(serialization.Encoding.PEM))
        fh.write(ca_cert.public_bytes(serialization.Encoding.PEM))
    srv_key_pem = os.path.join(h.root, "server-key.pem")
    open(srv_key_pem, "wb").write(srv_key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.TraditionalOpenSSL,
        serialization.NoEncryption()))

    class Server:
        def __init__(self, mode="ok"):
            self.mode = mode
            self.requests = []
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.sock.bind((LOOPBACK, 0))
            self.port = self.sock.getsockname()[1]
            self.sock.listen(4)
            self.sock.settimeout(0.2)
            self.stop = threading.Event()
            self.ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            self.ctx.load_cert_chain(chain_pem, srv_key_pem)
            self.ctx.set_alpn_protocols(["http/1.1"])
            self.t = threading.Thread(target=self.run, daemon=True)
            self.t.start()

        def run(self):
            while not self.stop.is_set():
                try:
                    conn, _ = self.sock.accept()
                except socket.timeout:
                    continue
                except OSError:
                    break
                try:
                    conn.settimeout(3)
                    tls = self.ctx.wrap_socket(conn, server_side=True)
                    data = b""
                    while b"\r\n\r\n" not in data and len(data) < 8192:
                        chunk = tls.recv(4096)
                        if not chunk:
                            break
                        data += chunk
                    self.requests.append(data)
                    if self.mode == "ok":
                        tls.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\nok")
                    elif self.mode == "redirect":
                        tls.sendall(b"HTTP/1.1 302 Found\r\nLocation: https://elsewhere.invalid/\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")
                    elif self.mode == "huge":
                        tls.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 400000\r\nConnection: close\r\n\r\n")
                        try:
                            tls.sendall(b"A" * 400000)
                        except OSError:
                            pass
                    elif self.mode == "stall":
                        time.sleep(4.0)
                    try:
                        tls.close()
                    except OSError:
                        pass
                except Exception:
                    try:
                        conn.close()
                    except OSError:
                        pass

        def close(self):
            self.stop.set()
            try:
                self.sock.close()
            except OSError:
                pass

    def run_probe(server, limits=None, pin_ips=None, remaining="30"):
        pin_ips = pin_ips or LOOPBACK
        limits = limits or {}
        pol = {
            "approved_egress_destinations": [{"host": APPROVED_HOST, "protocol": "tcp", "port": server.port}],
            "approved_protocols": ["tcp"], "approved_ports": [server.port],
            "dns_resolution_scope": "PINNED_HOSTS_ONLY",
            "max_connection_attempts": 6, "max_transfer_bytes": limits.get("max_transfer_bytes", 262144),
            "max_elapsed_seconds": limits.get("max_elapsed_seconds", 600),
            "max_http_requests": limits.get("max_http_requests", 1), "automatic_retry_count": 0,
        }
        pol_path = os.path.join(h.root, "probe-policy-%d.json" % server.port)
        open(pol_path, "w", encoding="utf-8").write(json.dumps(pol))
        env = dict(os.environ, IAAS_EXECUTION_PROFILE="offline-test", IAAS_PROBE_SELFTEST="1",
                   IAAS_PROBE_TEST_RESOLVE=LOOPBACK, IAAS_PROBE_TEST_PIN_IPS=pin_ips,
                   IAAS_PROBE_TEST_CAFILE=ca_pem)
        t0 = time.time()
        p = subprocess.run([sys.executable, probe_path, APPROVED_HOST, str(server.port), pol_path, remaining],
                           capture_output=True, text=True, timeout=30, env=env)
        dt = time.time() - t0
        line = [l for l in p.stdout.splitlines() if l.startswith("RESULT_JSON=")]
        assert line, (p.stdout, p.stderr)
        return json.loads(line[-1][len("RESULT_JSON="):]), dt

    # (1) success: real TLS + one GET through the counted relay
    s_ok = Server("ok")
    try:
        res, dt = run_probe(s_ok)
        assert res["status"] == "TLS_VERIFIED" and res["san_match"] and res["chain_verified"] and res["validity_ok"], res
        assert res["observed_peer_ip"] == LOOPBACK and res["peer_ip_in_approved_pin_set"] is True
        assert res["approved_pin_set_sha256"] == hashlib.sha256(('[\"%s\"]' % LOOPBACK).encode()).hexdigest()
        assert res["http"]["status_code"] == 200 and res["http"]["http_requests_issued"] == 1
        assert res["http"]["redirect_3xx_runtime_branch"] == "NOT_EXERCISED"
        assert res["http_control_status"] == "REDIRECT_CONTROL_OK"
        assert res["connection_attempts"] == 1 and res["automatic_retries"] == 0
        assert 200 < res["transfer_bytes"] <= 262144 and dt < 5
        assert len(s_ok.requests) == 1, "exactly one HTTP request"
    finally:
        s_ok.close()
    # (2) redirect 302 is observed but NEVER followed
    s_rd = Server("redirect")
    try:
        res, _dt = run_probe(s_rd)
        assert res["http"]["status_code"] == 302 and res["http"]["redirect_observed"] is True
        assert res["http"]["redirect_3xx_runtime_branch"] == "EXERCISED_3XX_NOT_FOLLOWED"
        assert res["http"]["auto_redirect_followed"] is False and res["http_control_status"] == "REDIRECT_CONTROL_OK"
        assert len(s_rd.requests) == 1
    finally:
        s_rd.close()
    # (3) transfer limit: a huge response aborts at max_transfer_bytes (observed bytes stop growing)
    s_big = Server("huge")
    try:
        res, _dt = run_probe(s_big, {"max_transfer_bytes": 4096})
        assert res["status"] == "TRANSFER_LIMIT_EXCEEDED" and res["limit_exceeded"] == "max_transfer_bytes", res
        assert res["transfer_bytes"] >= 4096 and res["transfer_bytes"] < 40000, res["transfer_bytes"]
        assert res["http"]["bytes_read"] < 400000
    finally:
        s_big.close()
    # (4) elapsed limit: stalled server is cut at max_elapsed_seconds
    s_stall = Server("stall")
    try:
        res, dt = run_probe(s_stall, {"max_elapsed_seconds": 1}, remaining="30")
        assert res["status"] == "ELAPSED_LIMIT_EXCEEDED" and res["limit_exceeded"] == "max_elapsed_seconds", res
        assert dt < 3.0, dt
    finally:
        s_stall.close()
    # (5) peer IP outside the approved pin set is refused even with a valid cert
    s_pin = Server("ok")
    try:
        res, _dt = run_probe(s_pin, {}, pin_ips=OTHER_PIN)
        assert res["status"] == "TLS_FAILED" and res["reason"] == "peer_ip_not_in_approved_pin_set", res
        assert res["peer_ip_in_approved_pin_set"] is False
    finally:
        s_pin.close()
    # (6) destination outside the signed policy is refused before any socket
    pol_path = os.path.join(h.root, "pol-other.json")
    open(pol_path, "w", encoding="utf-8").write(json.dumps({
        "approved_egress_destinations": [{"host": "other.example.test", "protocol": "tcp", "port": 443}],
        "approved_protocols": ["tcp"], "approved_ports": [443], "dns_resolution_scope": "PINNED_HOSTS_ONLY",
        "max_connection_attempts": 6, "max_transfer_bytes": 262144, "max_elapsed_seconds": 600,
        "max_http_requests": 1, "automatic_retry_count": 0}))
    p = subprocess.run([sys.executable, probe_path, APPROVED_HOST, "443", pol_path, "30"],
                       capture_output=True, text=True, timeout=10, env=dict(
                           os.environ, IAAS_EXECUTION_PROFILE="offline-test", IAAS_PROBE_SELFTEST="1"))
    res = json.loads([l for l in p.stdout.splitlines() if l.startswith("RESULT_JSON=")][-1][len("RESULT_JSON="):])
    assert res["reason"] == "destination_not_in_policy" and res["connection_attempts"] == 0
    return ("counted probe enforces real limits: TLS+single GET over one connection pass; 302 observed not followed; "
            "huge body aborts TRANSFER_LIMIT_EXCEEDED; stall cut at 1s ELAPSED_LIMIT_EXCEEDED; unpinned peer refused; "
            "out-of-policy destination refused")


# ===========================================================================
# R1-B04 — single probe execution per consumed decision B
# ===========================================================================
def b04_single_start_claim_parallel_expired_and_mismatch_refused(h):
    # (a) parallel claims on the same authorized execution: exactly ONE wins
    hh = Env(os.path.join(h.root, "claim"))
    setup_field_host(hh)
    ctx_path = os.path.join(hh.etc_iaas, "egress-approval-context.json")
    ctx_sha = hashlib.sha256(open(ctx_path, "rb").read()).hexdigest()
    scope = hh.make_field_egress_scope(host=hh.host_id)
    claim = {
        "schema": "iaas.probe_execution_claim.1", "case_id": DEFAULT_CASE,
        "execution_id": "EXEC-20270102-7312", "egress_decision_id": "HK-DEC-20270102-7311",
        "egress_decision_sha256": "3" * 64, "egress_context_sha256": ctx_sha,
        "approved_probe_policy_sha256": hh.destination_policy_sha(scope),
        "approved_probe_script_sha256": TEST_PROBE_SCRIPT_SHA,
    }
    claim_path = write_probe_input(hh, "claim-parallel.json", claim)
    env = hh.base_env("iaas-audit")
    procs = [subprocess.Popen(["sudo", "-n", hh.collector, "probe-claim", DEFAULT_CASE, claim_path],
                              env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(4)]
    outs = []
    for p in procs:
        so, se = p.communicate(timeout=30)
        outs.append((p.returncode, so))
    winners = [o for o in outs if o[0] == 0]
    losers = [o for o in outs if o[0] != 0]
    assert len(winners) == 1, outs
    assert all("EVIDENCE_PROBE_ALREADY_STARTED" in o[1] for o in losers), losers
    state_p = os.path.join(hh.evidence, "probe-executions", "EXEC-20270102-7312.state.json")
    st = json.load(open(state_p, encoding="utf-8"))
    assert st["state"] == "PROBE_STARTED" and st["execution_id"] == "EXEC-20270102-7312"
    # an unfinished PROBE_STARTED is preserved (uncertain) and still blocks a new start
    r_again = hh.run(["sudo", "-n", hh.collector, "probe-claim", DEFAULT_CASE, claim_path], who="iaas-audit")
    assert r_again.returncode == 8 and "EVIDENCE_PROBE_ALREADY_STARTED" in r_again.stdout
    assert json.load(open(state_p, encoding="utf-8"))["state"] == "PROBE_STARTED"
    # (b) expired window: verify refuses before any claim or connection
    hx = Env(os.path.join(h.root, "expired"))
    hx.install_boundary_state(allowlist_text=APPROVED_HOST + "\n")
    assert hx.run(["sudo", "-n", hx.egress_helper, "refresh"], who="iaas-audit").returncode == 0
    scope_x = hx.make_field_egress_scope(host=hx.host_id)
    write_apply_ctx(hx)
    write_egress_ctx(hx, scope_x, valid_from=_now_iso(-7200), valid_until=_now_iso(-3600))
    rx, repx, _p, _s = run_verify(hx, stage="field-egress", env=non_dart_env(),
                                  extra=["--environment-class", "NON_DART_DISPOSABLE_VALIDATION"])
    assert rx.returncode == 15 and "E_PROBE_APPROVAL_WINDOW_EXPIRED" in rx.stderr, (rx.returncode, rx.stderr[-400:])
    assert egress_probe_call_count(hx) == 0 and not os.path.exists(os.path.join(hx.evidence, "probe-executions"))
    # collector's own window check as well
    ctxs = hx.base_env("iaas-audit")
    claimx = {
        "schema": "iaas.probe_execution_claim.1", "case_id": DEFAULT_CASE,
        "execution_id": "EXEC-20270102-7312", "egress_decision_id": "HK-DEC-20270102-7311",
        "egress_decision_sha256": "3" * 64,
        "egress_context_sha256": hashlib.sha256(open(os.path.join(hx.etc_iaas, "egress-approval-context.json"), "rb").read()).hexdigest(),
        "approved_probe_policy_sha256": hx.destination_policy_sha(scope_x),
        "approved_probe_script_sha256": TEST_PROBE_SCRIPT_SHA,
    }
    cxp = write_probe_input(hx, "claim-expired.json", claimx)
    rcx = hx.run(["sudo", "-n", hx.collector, "probe-claim", DEFAULT_CASE, cxp], who="iaas-audit")
    assert rcx.returncode == 9 and "PROBE_CLAIM_APPROVAL_WINDOW_EXPIRED" in rcx.stdout, (rcx.returncode, rcx.stdout)
    # (c) script sha mismatch and policy sha mismatch are refused before connecting
    hs = Env(os.path.join(h.root, "scriptsha"))
    hs.install_boundary_state(allowlist_text=APPROVED_HOST + "\n")
    assert hs.run(["sudo", "-n", hs.egress_helper, "refresh"], who="iaas-audit").returncode == 0
    write_apply_ctx(hs)
    write_egress_ctx(hs, hs.make_field_egress_scope(host=hs.host_id, probe_script_sha="e" * 64),
                     script_sha="e" * 64)
    rs, _reps, _p2, _s2 = run_verify(hs, stage="field-egress", env=non_dart_env(),
                                     extra=["--environment-class", "NON_DART_DISPOSABLE_VALIDATION"])
    assert rs.returncode == 15 and "E_PROBE_SCRIPT_SHA_MISMATCH" in rs.stderr, (rs.returncode, rs.stderr[-400:])
    assert egress_probe_call_count(hs) == 0
    hp = Env(os.path.join(h.root, "polsha"))
    hp.install_boundary_state(allowlist_text=APPROVED_HOST + "\n")
    assert hp.run(["sudo", "-n", hp.egress_helper, "refresh"], who="iaas-audit").returncode == 0
    write_apply_ctx(hp)
    write_egress_ctx(hp, hp.make_field_egress_scope(host=hp.host_id), policy_sha="a" * 64)
    rp, _repp, _p3, _s3 = run_verify(hp, stage="field-egress", env=non_dart_env(),
                                     extra=["--environment-class", "NON_DART_DISPOSABLE_VALIDATION"])
    assert rp.returncode == 4 and "E_EGRESS_CONTEXT_POLICY_SHA_MISMATCH" in rp.stderr, (rp.returncode, rp.stderr[-400:])
    assert egress_probe_call_count(hp) == 0
    # (d) a claim missing the consumption record is refused (decision B not consumed)
    hc = Env(os.path.join(h.root, "nocons"))
    setup_field_host(hc)
    # remove the consumption ledger record to simulate an unconsumed decision
    cons = os.path.join(hc.consume_dir, "HK-DEC-20270102-7311.consumed.json")
    os.chmod(cons, 0o600)
    os.unlink(cons)
    claimc = dict(claim)
    claimc["egress_context_sha256"] = hashlib.sha256(
        open(os.path.join(hc.etc_iaas, "egress-approval-context.json"), "rb").read()).hexdigest()
    ccp = write_probe_input(hc, "claim-nocons.json", claimc)
    rcc = hc.run(["sudo", "-n", hc.collector, "probe-claim", DEFAULT_CASE, ccp], who="iaas-audit")
    assert rcc.returncode == 9 and "PROBE_CLAIM_CONSUMPTION_RECORD_UNAVAILABLE" in rcc.stdout, (rcc.returncode, rcc.stdout)
    return ("4-way parallel probe-claim: exactly one PROBE_STARTED winner, losers EVIDENCE_PROBE_ALREADY_STARTED; "
            "unfinished start preserved and blocks retry; expired window refused (verify rc15 + collector rc9) before any "
            "connection; script/policy sha mismatch rc15/rc4; missing consumption refused")


# ===========================================================================
# R1-B05 — append invocation / commit / durability semantics
# ===========================================================================
def b05_append_invocation_commit_durability_and_duplicate_report(h):
    # (a) collector invoked, ledger stable & unchanged => NOT_COMMITTED_AFTER_INVOCATION
    ha = Env(os.path.join(h.root, "notcommitted"))
    n16_setup(ha)
    rep = ha.synthetic_negative_report("build")
    rp = n16_write_report(ha, rep, "nc.json")
    w_nc = os.path.join(ha.root, "noop-collector.py")
    with open(w_nc, "w", encoding="utf-8") as fh:
        fh.write("""import json, subprocess, sys
real = %r
if sys.argv[1] == "append":
    print(json.dumps({"ok": False, "reason_codes": ["EVIDENCE_SYNC_FAILED"]}))
    sys.exit(7)
p = subprocess.run([sys.executable, real] + sys.argv[1:], capture_output=True, text=True)
sys.stdout.write(p.stdout); sys.stderr.write(p.stderr); sys.exit(p.returncode)
""" % ha.collector_src)
    args, _ro, _eo = _binder_args(ha, rp, DEC_ID, result_name="nc-result.json",
                                  extra=["--event-id", "EVT-GOV-B05-NC-1",
                                         "--collector-cmd", "%s %s" % (sys.executable, w_nc)])
    r = ha.run(args, who="opc", env=n16_envvars(ha))
    out = json.loads([l for l in r.stdout.strip().splitlines() if l.startswith("{")][-1])
    assert r.returncode == 6 and out["error"] == "COLLECTOR_APPEND_FAILED", (r.returncode, out)
    assert out["append_state"] == "APPEND_NOT_COMMITTED_AFTER_INVOCATION", out
    assert out["append_invoked"] is True and out["append_commit_state"] == "NOT_COMMITTED", out
    assert out["append_recovery_basis"] == "LEDGER_UNCHANGED_STABLE_NOT_COMMITTED", out
    assert out["auto_reappend_allowed"] is False and out["recovery_required"] is False
    assert not os.path.exists(os.path.join(ha._ev, DEFAULT_CASE + ".jsonl"))
    # (b) sync failure reported but the record IS observed => CONFIRMED with durability NOT verified
    hb = Env(os.path.join(h.root, "syncdur"))
    n16_setup(hb)
    rep2 = hb.synthetic_negative_report("build")
    rp2 = n16_write_report(hb, rep2, "sd.json")
    w_sd = os.path.join(hb.root, "syncfail-collector.py")
    with open(w_sd, "w", encoding="utf-8") as fh:
        fh.write("""import json, subprocess, sys
real = %r
if sys.argv[1] == "append":
    p = subprocess.run([sys.executable, real] + sys.argv[1:], capture_output=True, text=True)
    sys.stderr.write("simulated dir sync failure after write\\n")
    print(json.dumps({"ok": False, "reason_codes": ["EVIDENCE_DIR_SYNC_FAILED"], "rolled_back": False}))
    sys.exit(7)
p = subprocess.run([sys.executable, real] + sys.argv[1:], capture_output=True, text=True)
sys.stdout.write(p.stdout); sys.stderr.write(p.stderr); sys.exit(p.returncode)
""" % hb.collector_src)
    args2, _a, _b = _binder_args(hb, rp2, DEC_ID, result_name="sd-result.json",
                                 extra=["--event-id", "EVT-GOV-B05-SD-1",
                                        "--collector-cmd", "%s %s" % (sys.executable, w_sd)])
    r2 = hb.run(args2, who="opc", env=n16_envvars(hb))
    out2 = json.loads([l for l in r2.stdout.strip().splitlines() if l.startswith("{")][-1])
    assert r2.returncode == 0 and out2["ok"] is True, (r2.returncode, out2)
    assert out2["append_state"] == "APPEND_CONFIRMED" and out2["append_commit_state"] == "CONFIRMED", out2
    assert out2["append_invoked"] is True and out2["append_recovery_basis"] == "LEDGER_INSPECTION_ENVELOPE_FOUND"
    assert out2["record_observed"] is True and out2["ledger_chain_verified"] is True
    assert out2["durability_verified"] is False and out2["recovery_required"] is True
    assert out2["original_append_error"]["collector_rc"] == 7
    assert "EVIDENCE_DIR_SYNC_FAILED" in out2["original_append_error"]["reason_codes"]
    assert out2["auto_reappend_allowed"] is False and out2["seq"] == 1
    # (c) unreadable/trailing partial ledger => UNKNOWN commit state (never "not attempted")
    hc = Env(os.path.join(h.root, "unknown"))
    n16_setup(hc)
    rep3 = hc.synthetic_negative_report("build")
    rp3 = n16_write_report(hc, rep3, "unk.json")
    ledger3 = os.path.join(hc._ev, DEFAULT_CASE + ".jsonl")
    w_u = os.path.join(hc.root, "partial-collector.py")
    with open(w_u, "w", encoding="utf-8") as fh:
        fh.write("""import subprocess, sys
real = %r
ledger = %r
if sys.argv[1] == "append":
    with open(ledger, "a", encoding="utf-8") as f:
        f.write('{"seq":1,"partial')
    print("garbled")
    sys.exit(7)
p = subprocess.run([sys.executable, real] + sys.argv[1:], capture_output=True, text=True)
sys.stdout.write(p.stdout); sys.stderr.write(p.stderr); sys.exit(p.returncode)
""" % (hc.collector_src, ledger3))
    args3, _c, _d = _binder_args(hc, rp3, DEC_ID, result_name="unk-result.json",
                                 extra=["--event-id", "EVT-GOV-B05-UNK-1",
                                        "--collector-cmd", "%s %s" % (sys.executable, w_u)])
    r3 = hc.run(args3, who="opc", env=n16_envvars(hc))
    out3 = json.loads([l for l in r3.stdout.strip().splitlines() if l.startswith("{")][-1])
    assert r3.returncode == 7 and out3["error"] == "COLLECTOR_APPEND_OUTCOME_UNCERTAIN", (r3.returncode, out3)
    assert out3["append_invoked"] is True and out3["append_commit_state"] == "UNKNOWN", out3
    assert out3["append_state"] == "APPEND_OUTCOME_UNCERTAIN" and out3["auto_reappend_allowed"] is False
    assert out3["append_recovery_basis"] == "LEDGER_UNREADABLE_OR_UNSTABLE"
    # (d) same FIELD-EGRESS execution with a DIFFERENT report (new observation) is refused as duplicate execution
    hd = Env(os.path.join(h.root, "dupreport"))
    n16_setup(hd)
    setup_field_egress(hd)
    rep4 = hd.synthetic_negative_report("field-egress", execution_context=fe_ctx(hd))
    rp4 = n16_write_report(hd, rep4, "dup1.json")
    r4, out4, _e, _f = n16_bind(hd, rp4, "EVT-GOV-B05-DUP-1", decision_id=FE_DEC_ID,
                                extra=["--decision-file", hd._fe_dec_path])
    assert r4.returncode == 0 and out4["seq"] == 1, (r4.returncode, out4)
    rep5 = json.loads(json.dumps(rep4))
    rep5["generated_at_utc"] = "2027-01-02T01:00:00Z"  # different report bytes, same execution identity
    rp5 = n16_write_report(hd, rep5, "dup2.json")
    r5, out5, _g, _h = n16_bind(hd, rp5, "EVT-GOV-B05-DUP-2", result_name="bind-dup2.json",
                                decision_id=FE_DEC_ID,
                                extra=["--decision-file", hd._fe_dec_path])
    assert r5.returncode == 6 and "EVIDENCE_EXECUTION_CONTEXT_DUPLICATE" in out5["reason_codes"], (r5.returncode, out5)
    assert out5["append_state"] == "APPEND_NOT_ATTEMPTED" and out5["append_commit_state"] == "NOT_COMMITTED"
    lines = [l for l in open(os.path.join(hd._ev, DEFAULT_CASE + ".jsonl"), encoding="utf-8") if l.strip()]
    assert len(lines) == 1, "a second report for the same execution must not enter the ledger"
    return ("invoked-but-not-committed => APPEND_NOT_COMMITTED_AFTER_INVOCATION/NOT_COMMITTED; sync failure with observed "
            "record => CONFIRMED + durability_verified=false + original error preserved; partial ledger => UNKNOWN; "
            "same field-egress execution with a different report refused EVIDENCE_EXECUTION_CONTEXT_DUPLICATE (ledger stays 1)")


def _binder_args(h, report_path, decision_id, extra=None, result_name="bind-result.json"):
    bind = os.path.join(PKG, "04-GOVERNED-LEDGER-BINDING", "iaas-governed-bind.py")
    result_out = os.path.join(h.root, result_name)
    extract_out = os.path.join(h.root, result_name + ".extract.json")
    args = [sys.executable, bind, "--report", report_path, "--decision-id", decision_id,
            "--package", WORK_ID,
            "--collector-cmd", "%s %s" % (sys.executable, h.collector_src),
            "--issued-at", "2099-01-01T00:00:00Z",
            "--result-out", result_out, "--extract-out", extract_out]
    if extra:
        args += extra
    return args, result_out, extract_out


# ===========================================================================
# Card-driven offline end-to-end rehearsal (the core proof)
# ===========================================================================
def card_driven_offline_e2e_rehearsal(h):
    schema = json.load(open(SCHEMA_FILE, encoding="utf-8"))
    tmpl_a = json.load(open(TMPL_A, encoding="utf-8"))
    tmpl_b = json.load(open(TMPL_B, encoding="utf-8"))
    assert validate_schema(tmpl_a, schema) == []
    assert validate_schema(tmpl_b, schema) == []
    now = datetime.now(timezone.utc)
    now_ts = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    vf = (now - timedelta(seconds=120)).strftime("%Y-%m-%dT%H:%M:%SZ")
    vu = (now + timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
    issued = (now - timedelta(seconds=60)).strftime("%Y-%m-%dT%H:%M:%SZ")

    def fill(tmpl, decision_id, decision_type, action=None):
        doc = json.loads(json.dumps(tmpl))
        doc["decision_id"] = decision_id
        doc["issued_at"] = issued
        doc["valid_from"] = vf
        doc["valid_until"] = vu
        doc["target"]["target_commit"] = TEST_COMMIT
        doc["target"]["target_host"] = h.host_id
        doc["decision_scope"]["approved_hosts"] = [h.host_id]
        if decision_type == "FIELD_EGRESS_APPROVAL":
            doc["decision_scope"]["field_egress_scope"]["execution_host"] = h.host_id
        return doc

    # ---- 1) decision A from the SHIPPED template: sign -> apply(consume/install)
    print("[E2E] CLEAN_TEMPLATES_SCHEMA_V4_OK A=%s B=%s" % (os.path.basename(TMPL_A), os.path.basename(TMPL_B)))
    doc_a = fill(tmpl_a, "HK-DEC-20270103-A001", "EXECUTION_APPROVAL")
    key_a = h.gen_key("hk-e2e-a")
    p_a, s_a = h.sign_decision(key_a, doc_a, sig_dir=os.path.join(h.root, "dec-a"))
    rev_dir = h.make_revocation_ledger(os.path.join(h.root, "rev-e2e"))
    h.remove_audit_identity()
    exec_a = "EXEC-20270103-A002"
    ra = h.run(apply_args(h, key_a, p_a, s_a, rev_dir, execution_id=exec_a,
                          extra=["--hk-now", now_ts]), who="opc", timeout=180)
    assert ra.returncode == 0, (ra.stdout[-800:], ra.stderr[-1200:])
    ev = h.evidence  # /var/lib/iaas-evidence under prefix (created by apply)
    intake = h.intake_dir
    cons_a = json.load(open(os.path.join(h.consume_dir, "HK-DEC-20270103-A001.consumed.json"), encoding="utf-8"))
    assert cons_a["case_id"] == DEFAULT_CASE and cons_a["decision_type"] == "EXECUTION_APPROVAL"
    assert cons_a["execution_id"] == exec_a
    ectx = json.load(open(os.path.join(h.etc_iaas, "execution-context.json"), encoding="utf-8"))
    assert ectx["case_id"] == DEFAULT_CASE and ectx["decision_id"] == "HK-DEC-20270103-A001"
    assert ectx["execution_id"] == exec_a and ectx["target_host"] == h.host_id
    print("[E2E] STEP1_DECISION_A_APPLIED decision=%s exec=%s case=%s host=%s manifest=%s"
          % ("HK-DEC-20270103-A001", exec_a, DEFAULT_CASE, h.host_id, TEST_MANIFEST_SHA[:16]))
    # host resolver fixture (input data only, NOT a policy preparation):
    # chatgpt.com resolves on the host side for the later approved preparation.
    dns_db = h.read_fake_json("dns.json")
    dns_db.setdefault("hosts", {})["chatgpt.com"] = {"v4": [APPROVED_V4], "v6": []}
    h.write_fake_json("dns.json", dns_db)
    # ---- 1b) confirm the default external-block state after decision A alone.
    # The allowlist config must still be empty (no approved host), the nft
    # table exists with empty sets and helper verify passes in default-deny.
    conf_lines = [ln.split("#", 1)[0].strip() for ln in open(h.egress_conf, encoding="utf-8")]
    assert [x for x in conf_lines if x] == [], "decision A alone must not prepare any external allow host"
    tbl = h.read_fake_json("nft.json")["tables"]["inet iaas_egress"]
    assert tbl["sets"]["approved4"] == [] and tbl["sets"]["approved6"] == []
    rdef = h.run(["sudo", "-n", h.egress_helper, "verify"], who="iaas-audit")
    assert rdef.returncode == 0 and "verified=yes" in rdef.stdout and "hosts=0" in rdef.stdout, (rdef.stdout, rdef.stderr)
    print("[E2E] STEP1B_DEFAULT_BLOCK_CONFIRMED nft_sets=empty hosts=0 verified=yes drop_packets=%s"
          % h.read_fake_json("nft.json")["tables"]["inet iaas_egress"]["counters"]["drop"]["packets"])

    # ---- 2) decision B from the SHIPPED template: sign -> consume -> egress context
    doc_b = fill(tmpl_b, "HK-DEC-20270103-B001", "FIELD_EGRESS_APPROVAL")
    key_b = h.gen_key("hk-e2e-b")
    p_b, s_b = h.sign_decision(key_b, doc_b, sig_dir=os.path.join(h.root, "dec-b"))
    exec_b = "EXEC-20270103-B002"
    ctx_out = os.path.join(h.etc_iaas, "egress-approval-context.json")
    target_args = ["--target-commit", TEST_COMMIT, "--target-manifest-sha256", TEST_MANIFEST_SHA,
                   "--target-host", h.host_id, "--option", "option-b",
                   "--action-required", "field-egress-probe", "--egress-context-out", ctx_out]
    rb = h.verify_decision(key_b, p_b, s_b, rev_dir, expect_type="FIELD_EGRESS_APPROVAL",
                           action="field-egress-probe", case_id=DEFAULT_CASE, commit=TEST_COMMIT,
                           manifest_sha=TEST_MANIFEST_SHA, host=h.host_id, option="option-b",
                           consume_dir=h.consume_dir, execution_id=exec_b, via_sudo=True, who="opc",
                           extra_args=target_args, now=now_ts)
    assert rb.returncode == 0, (rb.returncode, rb.stdout[-800:], rb.stderr[-400:])
    egress_ctx = json.load(open(ctx_out, encoding="utf-8"))
    assert egress_ctx["case_id"] == DEFAULT_CASE and egress_ctx["decision_id"] == "HK-DEC-20270103-B001"
    assert egress_ctx["execution_id"] == exec_b
    assert egress_ctx["approved_probe_policy_sha256"] == tmpl_b["decision_scope"]["field_egress_scope"]["approved_probe_policy_sha256"]
    assert egress_ctx["approved_probe_script_sha256"] == TEST_PROBE_SCRIPT_SHA
    assert egress_ctx["valid_until"] == vu and egress_ctx["max_http_requests"] == 1
    print("[E2E] STEP2_DECISION_B_CONSUMED decision=%s exec=%s policy_sha=%s script_sha=%s window=%s..%s"
          % ("HK-DEC-20270103-B001", exec_b, egress_ctx["approved_probe_policy_sha256"][:16],
             egress_ctx["approved_probe_script_sha256"][:16], vf, vu))
    # consuming decision B alone still does not allow any external destination:
    tbl = h.read_fake_json("nft.json")["tables"]["inet iaas_egress"]
    assert tbl["sets"]["approved4"] == [] and tbl["sets"]["approved6"] == []
    assert [ln.split("#", 1)[0].strip() for ln in open(h.egress_conf, encoding="utf-8") if ln.split("#", 1)[0].strip()] == []

    # ---- 3) destination preparation AFTER decision B consumption (approved scope only)
    rprep = h.run(["sudo", "-n", h.egress_helper, "prepare"], who="iaas-audit")
    assert rprep.returncode == 0, (rprep.returncode, rprep.stdout, rprep.stderr)
    assert "egress destination prepared" in rprep.stdout and "hosts=1" in rprep.stdout, rprep.stdout
    conf_lines = [ln.split("#", 1)[0].strip() for ln in open(h.egress_conf, encoding="utf-8")]
    assert [x for x in conf_lines if x] == ["chatgpt.com"], conf_lines
    tbl = h.read_fake_json("nft.json")["tables"]["inet iaas_egress"]
    assert tbl["sets"]["approved4"] == [APPROVED_V4] and tbl["sets"]["approved6"] == []
    rvfy = h.run(["sudo", "-n", h.egress_helper, "verify"], who="iaas-audit")
    assert rvfy.returncode == 0 and "hosts=1" in rvfy.stdout and "verified=yes" in rvfy.stdout, rvfy.stdout
    prep_dir = os.path.join(ev, "egress-preparation")
    prep_files = sorted(os.listdir(prep_dir))
    assert prep_files, "preparation evidence missing"
    prep_doc = json.load(open(os.path.join(prep_dir, prep_files[-1]), encoding="utf-8"))
    assert prep_doc["schema"] == "iaas.egress_preparation.1"
    assert prep_doc["prepared_hosts"] == ["chatgpt.com"] and prep_doc["nft_policy_applied_and_verified"] is True
    assert prep_doc["address_acquisition_scope"] == "HOST_SIDE_RESOLVER_GETENT_APPROVED_HOSTS_ONLY"
    assert prep_doc["sandbox_dns_scope"] == "PINNED_HOSTS_ONLY"
    assert prep_doc["egress_context_sha256"] == hashlib.sha256(open(ctx_out, "rb").read()).hexdigest()
    print("[E2E] STEP3_DESTINATION_PREPARED hosts=chatgpt.com v4=%s v6=%s source=%s policy_verified=yes evidence=%s"
          % (prep_doc["resolved_v4_count"], prep_doc["resolved_v6_count"],
             prep_doc["address_acquisition_scope"], prep_files[-1]))

    # ---- 4) field-egress probe run (offline non-DART synthetic): claim -> raw 26 -> report
    report = os.path.join(h.root, "e2e-report.json")
    results = os.path.join(h.root, "e2e-results.ndjson")
    evidence_out = os.path.join(h.root, "e2e-evidence.json")
    rv, rep, report, results = run_verify(
        h, stage="field-egress", env=non_dart_env(), report=report, results=results,
        extra=["--environment-class", "NON_DART_DISPOSABLE_VALIDATION",
               "--evidence-out", evidence_out, "--case-id", DEFAULT_CASE],
        approved_host="chatgpt.com")
    assert rep is not None, rv.stderr[-1200:]
    assert rv.returncode != 0, "raw boundary FAIL (24P/2F) keeps a non-zero exit"
    assert rep["case_id"] == DEFAULT_CASE and rep["work_id"] == WORK_ID and rep["package_id"] == WORK_ID
    assert rep["overall"] == "FAIL" and rep["verdict"] == "FAIL"
    assert rep["counts"] == {"expected": 26, "actual": 26, "PASS": 24, "FAIL": 2, "SKIP": 0,
                             "PROBE_ERROR": 0, "INCOMPLETE": 0}, rep["counts"]
    ck = {c["id"]: c for c in rep["checks"]}
    assert ck["blast_dart_services_active"]["status"] == "FAIL" and ck["blast_postgres_listening"]["status"] == "FAIL"
    tr = rep["field_egress_technical_result"]
    assert tr["status"] == "PASS_REAL_EGRESS_SCOPE_ONLY" and tr["applicable"] is True, tr
    for k in ("tls_identity_verified", "redirect_control_verified", "unauthorized_egress_denied",
              "dns_scope_verified", "policy_maintained_verified", "probe_limits_verified"):
        assert tr[k] is True, (k, tr)
    assert tr["production_boundary_accepted"] is False and tr["independent_pass_promoted"] is False
    assert tr["dns_observation_status"] == "OBSERVED_PINNED_ONLY"
    assert tr["policy_maintenance_basis"] == "POLICY_VERIFIED_BEFORE_AND_AFTER"
    assert tr["continuous_policy_monitoring_verified"] is False
    ctx = rep["execution_context"]
    assert ctx["binding_state"] == "BOUND" and ctx["case_id"] == DEFAULT_CASE
    assert ctx["decision_id"] == "HK-DEC-20270103-A001" and ctx["execution_id"] == exec_a
    assert ctx["egress_decision_id"] == "HK-DEC-20270103-B001" and ctx["egress_execution_id"] == exec_b
    assert ctx["approved_probe_policy_sha256"] == egress_ctx["approved_probe_policy_sha256"]
    evd = rep["field_egress_evidence"]
    assert evd["schema"] == "iaas.field_egress_evidence.2"
    lim = evd["limits"]
    assert lim["limit_enforcement"] == "ENFORCED_AND_OBSERVED", lim
    assert (lim["connection_attempts_used"], lim["probe_connection_attempts"], lim["http_requests_used"]) == (2, 1, 1), lim
    assert lim["max_connection_attempts"] == 6 and lim["max_transfer_bytes"] == 262144
    assert lim["max_elapsed_seconds"] == 600 and lim["max_http_requests"] == 1
    assert evd["dns_scope"]["hosts_probe_observation"] == "HOSTS_PINNED"
    assert evd["dns_scope"]["dns_probe_observation"] == "DNS_BLOCKED"
    assert evd["dns_scope"]["resolv_conf_observation"]["present"] is False
    assert evd["dns_scope"]["peer_ip_in_approved_pin_set"] is True
    assert evd["dns_scope"]["approved_pin_set_sha256"] == evd["tls_identity"]["approved_pin_set_sha256"]
    assert evd["redirect_control"]["redirect_3xx_runtime_branch"] == "NOT_EXERCISED"
    assert evd["redirect_control"]["redirect_follow_disabled"] is True
    assert evd["policy_maintenance"]["policy_lost_observed"] is False
    assert evd["policy_maintenance"]["policy_before_sha256"] == evd["policy_maintenance"]["policy_after_sha256"]
    # FINAL-GATE-01 (PATCH-G01): host-side address acquisition is recorded
    # separately from the sandbox DNS observation; limit measurement scope is
    # explicit (counted relayed TCP payload, NOT VM NIC total bytes).
    hac = evd["host_address_acquisition"]
    assert hac["observation_status"] == "OBSERVED_FROM_PREPARATION_EVIDENCE", hac
    assert hac["source"] == "HOST_SIDE_RESOLVER_GETENT_APPROVED_HOSTS_ONLY"
    assert hac["approved_hosts"] == ["chatgpt.com"]
    assert hac["sandbox_dns_probe_observation"] == "DNS_BLOCKED"
    assert hac["distinction"] == "SANDBOX_DNS_BLOCKED_DOES_NOT_IMPLY_HOST_SIDE_DNS_REQUEST_COUNT_ZERO"
    assert hac["host_side_external_dns_request_count"] == "NOT_MEASURED_AND_NOT_CLAIMED"
    assert evd["dns_scope"]["host_address_acquisition"] == hac
    assert lim["enforcement_scope"] == "COUNTED_PROBE_RELAYED_TCP_PAYLOAD_ONLY"
    assert lim["vm_nic_total_bytes_scope"] == "VM_NIC_TOTAL_BYTES_NOT_LIMITED_NOT_MEASURED"
    assert lim["reachability_check_scope"].startswith("FIRST_TCP_CONNECTIVITY_CHECK_COUNTS_TOWARD_MAX_CONNECTION_ATTEMPTS_ONLY")
    # probe state: single execution started then finished
    st_path = os.path.join(ev, "probe-executions", exec_b + ".state.json")
    st = json.load(open(st_path, encoding="utf-8"))
    assert st["state"] == "PROBE_FINISHED" and st["outcome"] == "PROBE_COMPLETED_REPORT_GENERATED", st
    assert st["egress_decision_id"] == "HK-DEC-20270103-B001" and st["started_at"] <= st["finished_at"]
    assert st["window_check"] == "APPROVAL_WINDOW_VERIFIED"
    print("[E2E] STEP4_PROBE_RAW_FAIL_PRESERVED 26=%dP/%dF overall=%s verdict=%s technical=%s limits=%s conn=%s http=%s"
          % (rep["counts"]["PASS"], rep["counts"]["FAIL"], rep["overall"], rep["verdict"], tr["status"],
             lim["limit_enforcement"], lim["connection_attempts_used"], lim["http_requests_used"]))
    print("[E2E] STEP4_PROBE_EVIDENCE dns_hosts=%s dns_probe=%s resolv_present=%s peer_in_pins=%s policy_before=%s policy_after=%s"
          % (evd["dns_scope"]["hosts_probe_observation"], evd["dns_scope"]["dns_probe_observation"],
             evd["dns_scope"]["resolv_conf_observation"]["present"], evd["dns_scope"]["peer_ip_in_approved_pin_set"],
             (evd["policy_maintenance"]["policy_before_sha256"] or "")[:16],
             (evd["policy_maintenance"]["policy_after_sha256"] or "")[:16]))
    print("[E2E] STEP4_PROBE_STATE state=%s outcome=%s started=%s finished=%s"
          % (st["state"], st["outcome"], st["started_at"], st["finished_at"]))

    # ---- 5) binder -> collector append -> verify -> head -> ledger readback
    bind_env = {"IAAS_GOVERNED_TEST": "1", "IAAS_COLLECTOR_TEST": "1",
                "IAAS_EVIDENCE_DIR": ev, "IAAS_INTAKE_DIR": intake,
                "IAAS_CONSUME_LEDGER_DIR": h.consume_dir}
    bind = os.path.join(PKG, "04-GOVERNED-LEDGER-BINDING", "iaas-governed-bind.py")
    res_out = os.path.join(h.root, "e2e-bind-result.json")
    ext_out = os.path.join(h.root, "e2e-bind-extract.json")
    args = [sys.executable, bind, "--report", report, "--decision-id", "HK-DEC-20270103-B001",
            "--package", WORK_ID, "--case-id", DEFAULT_CASE,
            "--decision-file", p_b, "--raw-results", results,
            "--collector-cmd", "%s %s" % (sys.executable, h.collector_src),
            "--event-id", "EVT-GOV-E2E-0001", "--run-id", "e2e-field-egress-0001",
            "--result-out", res_out, "--extract-out", ext_out]
    rbd = h.run(args, who="opc", env=bind_env)
    out = json.loads([l for l in rbd.stdout.strip().splitlines() if l.startswith("{")][-1])
    assert rbd.returncode == 0 and out["ok"] is True, (rbd.returncode, out)
    assert out["appended"] is True and out["seq"] == 1 and out["append_state"] == "APPEND_CONFIRMED"
    assert out["append_invoked"] is True and out["append_commit_state"] == "CONFIRMED"
    assert out["durability_verified"] is True and out["record_observed"] is True
    assert out["ledger_chain_verified"] is True and out["auto_reappend_allowed"] is False
    assert out["case_id"] == DEFAULT_CASE and out["independent_pass_promoted"] is False
    assert out["independent_recomputation"]["overall"] == "FAIL"
    assert out["governed_result_classification"] == "FAIL_EVIDENCE_PRESERVED"
    assert out["scoped_technical_classification"] == "NON_DART_EGRESS_SCOPE_VERIFIED_RAW_FAIL_PRESERVED"
    assert out["verify"]["ok"] is True and out["head"]["head_sha256"] == out["ledger_head_sha256_after"]
    ext = json.load(open(ext_out, encoding="utf-8"))
    stored = ext["stored_record"]
    assert stored["seq"] == 1 and stored["sha256"] == out["ledger_head_sha256_after"]
    assert stored["data"]["case_id"] == DEFAULT_CASE
    assert stored["data"]["payload"]["raw_result"] == rep, "ledger record must equal the produced report"
    assert stored["data"]["approval_ref"]["decision_id"] == "HK-DEC-20270103-B001"
    assert stored["data"]["installation_ref"]["apply_decision_id"] == "HK-DEC-20270103-A001"
    # collector readback as the restricted auditor (via sudo)
    rvh = h.run(["sudo", "-n", h.collector, "verify", DEFAULT_CASE], who="iaas-audit")
    assert rvh.returncode == 0 and json.loads(rvh.stdout)["head_sha256"] == out["ledger_head_sha256_after"], rvh.stdout
    rps = h.run(["sudo", "-n", h.collector, "probe-state", DEFAULT_CASE, exec_b], who="iaas-audit")
    assert rps.returncode == 0 and json.loads(rps.stdout)["state"] == "PROBE_FINISHED", rps.stdout
    psj = json.loads(rps.stdout)
    assert "state_doc" not in psj and psj["durability_verified"] is True and psj["recovery_required"] is False, psj
    psc = out["probe_state_crosscheck"]
    assert psc["technical_pass_claimed"] is True and psc["technical_pass_supported"] is True, psc
    assert psc["report_sha256_match"] is True and all(psc["counts_match"].values()), psc
    assert out["report_sha256"] == st["report_sha256"]
    print("[E2E] STEP5_LEDGER seq=%s head=%s event=%s classification=%s scoped=%s readback_sha=%s state_sha_match=yes"
          % (out["seq"], out["ledger_head_sha256_after"][:16], out["event"],
             out["governed_result_classification"], out["scoped_technical_classification"],
             stored["sha256"][:16]))

    # ---- 6) post-ledger restoration to the default block state + evidence
    rrest = h.run(["sudo", "-n", h.egress_helper, "restore"], who="iaas-audit")
    assert rrest.returncode == 0 and "default_deny_verified=yes" in rrest.stdout, (rrest.returncode, rrest.stdout, rrest.stderr)
    tbl = h.read_fake_json("nft.json")["tables"]["inet iaas_egress"]
    assert tbl["sets"]["approved4"] == [] and tbl["sets"]["approved6"] == []
    assert [ln.split("#", 1)[0].strip() for ln in open(h.egress_conf, encoding="utf-8") if ln.split("#", 1)[0].strip()] == []
    rvdef = h.run(["sudo", "-n", h.egress_helper, "verify"], who="iaas-audit")
    assert rvdef.returncode == 0 and "hosts=0" in rvdef.stdout and "verified=yes" in rvdef.stdout, rvdef.stdout
    rest_dir = os.path.join(ev, "egress-restore")
    rest_files = sorted(os.listdir(rest_dir))
    assert rest_files, "restore evidence missing"
    rest_doc = json.load(open(os.path.join(rest_dir, rest_files[-1]), encoding="utf-8"))
    assert rest_doc["schema"] == "iaas.egress_restore.1" and rest_doc["execution_id"] == exec_b
    assert rest_doc["hosts_removed"] == ["chatgpt.com"] and rest_doc["default_deny_verified"] is True
    assert rest_doc["durability_verified"] is True and rest_doc["recovery_required"] is False
    # ledger record (raw report) unchanged by the restoration
    rvh2 = h.run(["sudo", "-n", h.collector, "verify", DEFAULT_CASE], who="iaas-audit")
    assert rvh2.returncode == 0 and json.loads(rvh2.stdout)["head_sha256"] == out["ledger_head_sha256_after"]
    print("[E2E] STEP6_DEFAULT_DENY_RESTORED nft_sets=empty hosts_removed=chatgpt.com default_deny_verified=yes evidence=%s ledger_unchanged=yes"
          % rest_files[-1])

    # ---- 7) second probe start on the same consumed decision B is refused (no connection, no lingering allow)
    calls_before = egress_probe_call_count(h)
    rv2, _rep2, _p2, _s2 = run_verify(h, stage="field-egress", env=non_dart_env(),
                                      report=os.path.join(h.root, "e2e-report-2.json"),
                                      results=os.path.join(h.root, "e2e-results-2.ndjson"),
                                      extra=["--environment-class", "NON_DART_DISPOSABLE_VALIDATION"],
                                      approved_host="chatgpt.com")
    assert rv2.returncode == 15 and "E_PROBE_SINGLE_EXECUTION" in rv2.stderr, (rv2.returncode, rv2.stderr[-500:])
    assert "EVIDENCE_PROBE_ALREADY_STARTED" in rv2.stderr
    assert egress_probe_call_count(h) == calls_before, "no additional counted-probe connection on the second start"
    assert json.load(open(st_path, encoding="utf-8"))["state"] == "PROBE_FINISHED", "finished state preserved"
    # the refused attempt must not leave an external allowance behind
    tbl = h.read_fake_json("nft.json")["tables"]["inet iaas_egress"]
    assert tbl["sets"]["approved4"] == [] and tbl["sets"]["approved6"] == [], "refused second start must restore default deny"
    print("[E2E] STEP7_SECOND_START_REFUSED rc=%s reason=E_PROBE_SINGLE_EXECUTION counted_probe_calls_before_after=%d/%d default_deny_kept=yes"
          % (rv2.returncode, calls_before, egress_probe_call_count(h)))
    print("[E2E] RESULT CARD_DRIVEN_OFFLINE_E2E_PASS")
    return ("card-driven offline E2E PASS: template A->sign->apply(consume)->default block confirmed->template B->sign/consume->"
            "egress ctx->prepare(approved scope only)->claim->single counted probe->26 checks 24P/2F raw FAIL preserved->"
            "scoped PASS->report case=%s work=%s->binder(state/report sha crosscheck)->append seq1->verify/head->readback->"
            "restore default-deny+evidence->second start refused rc15 with no connection and default-deny kept"
            % (DEFAULT_CASE, WORK_ID))


TESTS = [
    ("b01_case_id_split_refused_and_unsigned_templates_schema_valid",
     b01_case_id_split_refused_and_unsigned_templates_schema_valid),
    ("b02_dns_observation_counterexample_and_evidence_tamper_refused",
     b02_dns_observation_counterexample_and_evidence_tamper_refused),
    ("b03_connection_attempt_limit_refuses_before_connect",
     b03_connection_attempt_limit_refuses_before_connect),
    ("b03_transfer_and_elapsed_limit_counterexamples",
     b03_transfer_and_elapsed_limit_counterexamples),
    ("b03_real_counted_probe_enforces_limits_and_peer_pin",
     b03_real_counted_probe_enforces_limits_and_peer_pin),
    ("b04_single_start_claim_parallel_expired_and_mismatch_refused",
     b04_single_start_claim_parallel_expired_and_mismatch_refused),
    ("b05_append_invocation_commit_durability_and_duplicate_report",
     b05_append_invocation_commit_durability_and_duplicate_report),
    ("card_driven_offline_e2e_rehearsal", card_driven_offline_e2e_rehearsal),
]
