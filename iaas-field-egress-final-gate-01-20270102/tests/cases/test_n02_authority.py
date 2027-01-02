#!/usr/bin/env python3
"""EB-N02 (R1-B): HK authority binding, revocation, one-shot consumption."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys

from harness import SCRIPTS, Env, DEFAULT_CASE, TEST_COMMIT, TEST_MANIFEST_SHA

APPLY = os.path.join(SCRIPTS, "apply-option-b.sh")
VERIFY = os.path.join(SCRIPTS, "verify-hk-decision.sh")
NOW = "2027-01-02T00:30:00+00:00"


def codes(r):
    try:
        return json.loads(r.stdout.strip().splitlines()[-1]).get("reason_codes", [])
    except Exception:
        return ["<no-json>"]


def setup_decision(h, key=None, **kw):
    key = key or h.gen_key()
    doc = h.make_decision(**kw)
    p, s = h.sign_decision(key, doc)
    rev = h.make_revocation_ledger(os.path.join(h.root, "revocations"))
    return key, doc, p, s, rev


def apply_args(h, key, p, s, rev, execution_id="EXEC-20270102-0001", commit=TEST_COMMIT,
               manifest=TEST_MANIFEST_SHA, host=None):
    host = host or h.host_id
    return ["--hk-decision", p, "--hk-signature", s, "--hk-allowed-signers", key["signers"],
            "--hk-revocations-dir", rev, "--hk-consume-ledger", h.consume_dir,
            "--execution-id", execution_id, "--expected-case", DEFAULT_CASE,
            "--expected-commit", commit, "--expected-manifest-sha256", manifest,
            "--expected-host", host, "--hk-now", NOW]


def run_apply(h, key, p, s, rev, execute=True, extra=None, **kw):
    args = ["bash", APPLY] + apply_args(h, key, p, s, rev, **kw)
    if execute:
        args += ["--execute", "--confirm-token", "APPLY-IAAS-ENV-BOUNDARY-01-B"]
    if extra:
        args += extra
    return h.run(args, who="opc")


# ---------------------------------------------------------------------------
def valid_synthetic_approval(h):
    key, doc, p, s, rev = setup_decision(h)
    r = h.verify_decision(key, p, s, rev, now=NOW)
    assert r.returncode == 0, r.stdout + r.stderr
    out = json.loads(r.stdout.strip().splitlines()[-1])
    assert out["ok"] is True and out["decision_type"] == "EXECUTION_APPROVAL"
    assert out["revocation_state"] == "NOT_REVOKED" and out["consumption_state"] == "UNCONSUMED"
    return "synthetic Ed25519-signed EXECUTION_APPROVAL verified rc=0"


def signature_missing_file(h):
    key, doc, p, s, rev = setup_decision(h)
    os.remove(s)
    r = h.verify_decision(key, p, s, rev, now=NOW)
    assert r.returncode == 2 and "HK_SIGNATURE_FILE_MISSING" in codes(r)
    return "missing signature file => rc2 HK_SIGNATURE_FILE_MISSING"


def signature_invalid_tampered_record(h):
    key, doc, p, s, rev = setup_decision(h)
    with open(p, "a", encoding="utf-8") as fh:
        fh.write(" ")
    r = h.verify_decision(key, p, s, rev, now=NOW)
    assert r.returncode == 10 and "HK_SIGNATURE_INVALID" in codes(r)
    return "tampered decision bytes => rc10 HK_SIGNATURE_INVALID"


def signature_from_unknown_key(h):
    key, doc, p, s, rev = setup_decision(h)
    other = h.gen_key("attacker")
    # re-sign with attacker key, verify against HK allowed_signers
    other["mod"].sign_file(other["key"], "iaas-decision", p)
    r = h.run(["bash", VERIFY, "--decision", p, "--signature", p + ".sig",
               "--allowed-signers", key["signers"], "--decision-type", "EXECUTION_APPROVAL",
               "--case", DEFAULT_CASE, "--target-commit", TEST_COMMIT,
               "--target-manifest-sha256", TEST_MANIFEST_SHA, "--target-host", h.host_id,
               "--option", "option-b", "--action-required", "apply-option-b",
               "--revocations-dir", rev, "--now", NOW], who="opc")
    assert r.returncode == 10 and "HK_SIGNATURE_INVALID" in codes(r)
    return "signature by key not in allowed_signers => rc10"


def wrong_scope_bindings_rejected(h):
    key, doc, p, s, rev = setup_decision(h, decision_id="HK-DEC-20270102-0100")
    cases = [
        ("wrong_case", dict(case_id="IAAS-OTHER-CASE"), "HK_AUTHORITY_PROOF_CASE_MISMATCH"),
        ("wrong_commit", dict(commit="c" * 40), "HK_TARGET_COMMIT_MISMATCH"),
        ("wrong_manifest", dict(manifest_sha="d" * 64), "HK_TARGET_MANIFEST_SHA_MISMATCH"),
        ("wrong_host", dict(host="other-host"), "HK_TARGET_HOST_MISMATCH"),
        ("wrong_option", dict(option="option-a"), "HK_TARGET_OPTION_INVALID"),
    ]
    for label, kw, code in cases:
        r = h.verify_decision(key, p, s, rev, now=NOW, **kw)
        if label == "wrong_option":
            assert r.returncode == 11 and any(c.startswith("HK_TARGET_OPTION") for c in codes(r)), (label, r.returncode, codes(r))
        else:
            assert r.returncode == 11 and code in codes(r), (label, r.returncode, codes(r))
    return "case/commit/manifest/host/option mismatch each rejected rc11"


def missing_allowed_action_rejected(h):
    key, doc, p, s, rev = setup_decision(h, decision_id="HK-DEC-20270102-0101",
                                         allowed_actions=["verify-boundary-negatives"])
    r = h.verify_decision(key, p, s, rev, now=NOW, action="apply-option-b")
    assert r.returncode == 11 and "HK_ALLOWED_ACTION_MISSING" in codes(r)
    return "allowed_actions without apply-option-b => HK_ALLOWED_ACTION_MISSING"


def validity_window_enforced(h):
    key, doc, p, s, rev = setup_decision(h, decision_id="HK-DEC-20270102-0102")
    r1 = h.verify_decision(key, p, s, rev, now="2027-01-02T05:00:00+00:00")
    assert r1.returncode == 11 and "HK_AUTHORITY_PROOF_EXPIRED" in codes(r1)
    r2 = h.verify_decision(key, p, s, rev, now="2027-01-01T00:00:00+00:00")
    assert r2.returncode == 11 and "HK_AUTHORITY_PROOF_NOT_YET_VALID" in codes(r2)
    return "expired and not-yet-valid both rejected rc11"


def type_separation_acceptance_not_execution(h):
    key = h.gen_key()
    ap = {
        "schema": "iaas.hk_authority_proof.1", "authority": "HK", "issued_by_non_hk": False,
        "decision": "ACCEPT", "proof_valid": True, "revoked": False,
        "decision_id": "HK-DEC-20270102-0200", "case_id": DEFAULT_CASE,
        "record_sha256": "e" * 64, "evidence_head_sha256": "f" * 64,
        "valid_from": "2027-01-02T00:00:00+00:00", "valid_until": "2027-01-02T02:00:00+00:00",
    }
    doc = h.make_decision(decision_id="HK-DEC-20270102-0200", decision_type="ACCEPTANCE",
                          extra_top={"authority_proof": ap})
    p, s = h.sign_decision(key, doc)
    rev = h.make_revocation_ledger(os.path.join(h.root, "revocations"))
    ok = h.verify_decision(key, p, s, rev, expect_type="ACCEPTANCE", now=NOW)
    assert ok.returncode == 0, ok.stdout + ok.stderr
    bad = h.verify_decision(key, p, s, rev, expect_type="EXECUTION_APPROVAL", now=NOW)
    assert bad.returncode == 11 and "HK_DECISION_TYPE_MISMATCH" in codes(bad)
    return "signed ACCEPTANCE verifies as ACCEPTANCE only; refused as EXECUTION_APPROVAL (type separated)"


def type_separation_restoration_and_waiver(h):
    key = h.gen_key()
    rev = h.make_revocation_ledger(os.path.join(h.root, "revocations"))
    for i, t in enumerate(("RESTORATION", "POLICY_WAIVER")):
        doc = h.make_decision(decision_id="HK-DEC-20270102-02%02d" % (10 + i), decision_type=t)
        p, s = h.sign_decision(key, doc)
        ok = h.verify_decision(key, p, s, rev, expect_type=t, now=NOW)
        assert ok.returncode == 0, (t, ok.stdout)
        bad = h.verify_decision(key, p, s, rev, expect_type="EXECUTION_APPROVAL", now=NOW)
        assert bad.returncode == 11 and "HK_DECISION_TYPE_MISMATCH" in codes(bad), (t, codes(bad))
    return "RESTORATION and POLICY_WAIVER cannot satisfy an EXECUTION_APPROVAL check"


def revocation_ledger_unavailable_fail_closed(h):
    key, doc, p, s, rev = setup_decision(h)
    r1 = h.verify_decision(key, p, s, None, now=NOW)
    assert r1.returncode == 13 and "HK_REVOCATION_LEDGER_UNAVAILABLE" in codes(r1)
    r2 = h.verify_decision(key, p, s, os.path.join(h.root, "no-such-dir"), now=NOW)
    assert r2.returncode == 13
    empty_dir = os.path.join(h.root, "rev-empty")
    os.makedirs(empty_dir)
    r3 = h.verify_decision(key, p, s, empty_dir, now=NOW)
    assert r3.returncode == 13 and "HK_REVOCATION_LEDGER_UNAVAILABLE" in codes(r3)
    return "missing revocation arg/dir/ledger file all => rc13 FAIL_CLOSED"


def revocation_record_corrupt_fail_closed(h):
    key, doc, p, s, rev = setup_decision(h, decision_id="HK-DEC-20270102-0300")
    h.add_revocation(rev, key, "HK-DEC-20270102-9999")
    # (a) missing .sig for a listed revoke file
    rev2 = os.path.join(h.root, "rev2")
    h.make_revocation_ledger(rev2)
    h.add_revocation(rev2, key, "HK-DEC-20270102-9999")
    os.remove(os.path.join(rev2, "revoke-HK-DEC-20270102-9001.json.sig"))
    r = h.verify_decision(key, p, s, rev2, now=NOW)
    assert r.returncode == 13 and "HK_REVOCATION_LEDGER_CORRUPT" in codes(r), (r.returncode, codes(r))
    # (b) ledger sha mismatch after record tamper
    rev3 = os.path.join(h.root, "rev3")
    h.make_revocation_ledger(rev3)
    rf = h.add_revocation(rev3, key, "HK-DEC-20270102-9999")
    with open(rf, "a", encoding="utf-8") as fh:
        fh.write("\n")
    r = h.verify_decision(key, p, s, rev3, now=NOW)
    assert r.returncode == 13 and "HK_REVOCATION_LEDGER_CORRUPT" in codes(r)
    # (c) malformed ledger json
    rev4 = os.path.join(h.root, "rev4")
    os.makedirs(rev4)
    with open(os.path.join(rev4, "revocation-ledger.json"), "w", encoding="utf-8") as fh:
        fh.write("{broken")
    r = h.verify_decision(key, p, s, rev4, now=NOW)
    assert r.returncode == 13 and "HK_REVOCATION_LEDGER_CORRUPT" in codes(r)
    return "revocation ledger corruption (missing sig / sha mismatch / broken json) => rc13 FAIL_CLOSED"


def revoked_decision_rejected(h):
    key, doc, p, s, rev = setup_decision(h, decision_id="HK-DEC-20270102-0400")
    h.add_revocation(rev, key, "HK-DEC-20270102-0400")
    r = h.verify_decision(key, p, s, rev, now=NOW)
    assert r.returncode == 12 and "HK_DECISION_REVOKED" in codes(r), (r.returncode, codes(r))
    return "valid signed REVOKE targeting decision => rc12 HK_DECISION_REVOKED"


def revocation_record_wrong_key_fail_closed(h):
    key, doc, p, s, rev = setup_decision(h, decision_id="HK-DEC-20270102-0410")
    other = h.gen_key("attacker")
    h.add_revocation(rev, other, "HK-DEC-20270102-0410")
    r = h.verify_decision(key, p, s, rev, now=NOW)
    assert r.returncode == 13 and "HK_REVOCATION_VERIFY_FAILED" in codes(r), (r.returncode, codes(r))
    return "revoke record signed by non-HK key => rc13 HK_REVOCATION_VERIFY_FAILED (fail-closed, not ignored)"


def skip_revocation_lookup_forbidden_externally(h):
    key, doc, p, s, rev = setup_decision(h)
    r = h.run(["bash", VERIFY, "--decision", p, "--signature", s, "--allowed-signers", key["signers"],
               "--decision-type", "EXECUTION_APPROVAL", "--case", DEFAULT_CASE,
               "--target-commit", TEST_COMMIT, "--target-manifest-sha256", TEST_MANIFEST_SHA,
               "--target-host", h.host_id, "--option", "option-b",
               "--action-required", "apply-option-b", "--now", NOW,
               "--skip-revocation-lookup"], who="opc")
    assert r.returncode == 2 and "HK_REVOCATION_LOOKUP_DISABLE_FORBIDDEN" in codes(r)
    return "--skip-revocation-lookup rejected for external callers rc2"


def consumption_single_use_and_replay_rejected(h):
    key, doc, p, s, rev = setup_decision(h, decision_id="HK-DEC-20270102-0500")
    h.mkdir(h.consume_dir, "root", "root", "700")
    os.chmod(h.consume_dir, 0o700)
    r1 = h.verify_decision(key, p, s, rev, now=NOW, consume_dir=h.consume_dir, execution_id="EXEC-20270102-0501")
    assert r1.returncode == 0, r1.stdout + r1.stderr
    out1 = json.loads(r1.stdout.strip().splitlines()[-1])
    assert out1["consumption_state"] == "CONSUMED"
    r2 = h.verify_decision(key, p, s, rev, now=NOW, consume_dir=h.consume_dir, execution_id="EXEC-20270102-0502")
    assert r2.returncode == 14 and "HK_DECISION_ALREADY_CONSUMED" in codes(r2)
    consumed = json.load(open(os.path.join(h.consume_dir, "HK-DEC-20270102-0500.consumed.json")))
    assert consumed["execution_id"] == "EXEC-20270102-0501"
    return "first consume ok (CONSUMED), second rejected rc14 HK_DECISION_ALREADY_CONSUMED"


def concurrent_consumption_race_exactly_one_wins(h):
    key, doc, p, s, rev = setup_decision(h, decision_id="HK-DEC-20270102-0600")
    h.mkdir(h.consume_dir, "root", "root", "700")
    os.chmod(h.consume_dir, 0o700)
    script = os.path.join(h.root, "race.sh")
    with open(script, "w", encoding="utf-8") as fh:
        fh.write("#!/usr/bin/env bash\n")
        fh.write("sudo -n bash %s --decision %s --signature %s --allowed-signers %s --decision-type EXECUTION_APPROVAL \\\n" % (VERIFY, p, s, key["signers"]))
        fh.write("  --case %s --target-commit %s --target-manifest-sha256 %s --target-host %s \\\n" % (DEFAULT_CASE, TEST_COMMIT, TEST_MANIFEST_SHA, h.host_id))
        fh.write("  --option option-b --action-required apply-option-b --revocations-dir %s --now %s \\\n" % (rev, NOW))
        fh.write("  --consume-ledger %s --execution-id EXEC-20270102-06$1 > %s 2>&1\n" % (h.consume_dir, os.path.join(h.root, "race-$1.out")))
    os.chmod(script, 0o755)
    procs = []
    for i in range(8):
        procs.append(subprocess.Popen(["bash", script, str(i)], env=h.base_env("opc")))
    for pr in procs:
        pr.wait()
    oks = 0
    already = 0
    for i in range(8):
        out = json.load(open(os.path.join(h.root, "race-%d.out" % i)))
        if out.get("ok") is True:
            oks += 1
        elif "HK_DECISION_ALREADY_CONSUMED" in out.get("reason_codes", []):
            already += 1
    assert oks == 1 and already == 7, (oks, already)
    return "8 concurrent consumers: exactly 1 CONSUMED, 7 HK_DECISION_ALREADY_CONSUMED"


def failed_verification_does_not_consume(h):
    key, doc, p, s, rev = setup_decision(h, decision_id="HK-DEC-20270102-0700")
    h.mkdir(h.consume_dir, "root", "root", "700")
    os.chmod(h.consume_dir, 0o700)
    r = h.verify_decision(key, p, s, rev, now="2027-01-02T05:00:00+00:00",
                          consume_dir=h.consume_dir, execution_id="EXEC-20270102-0701")
    assert r.returncode == 11
    assert not os.path.exists(os.path.join(h.consume_dir, "HK-DEC-20270102-0700.consumed.json"))
    return "failed verification (expired) leaves no consumption record"


# ---------------------------------------------------------------------------
# apply-option-b direct authority binding
# ---------------------------------------------------------------------------
def apply_refuses_without_hk_arguments(h):
    h.remove_audit_identity()
    r = h.run(["bash", APPLY, "--execute", "--confirm-token", "APPLY-IAAS-ENV-BOUNDARY-01-B"], who="opc")
    assert r.returncode == 20 and "E_HK_ARGS" in r.stderr, (r.returncode, r.stderr[-300:])
    assert not os.path.exists(h.evidence) and not os.path.exists(os.path.join(h.host, "srv", "iaas"))
    return "apply --execute without HK decision args refused rc20; zero changes"


def apply_refuses_wrong_commit_revoked_and_acceptance(h):
    key, doc, p, s, rev = setup_decision(h, decision_id="HK-DEC-20270102-0800")
    h.remove_audit_identity()
    # wrong commit
    r = run_apply(h, key, p, s, rev, commit="c" * 40)
    assert r.returncode == 20 and "E_HK_DECISION" in r.stderr, (r.returncode, r.stderr[-300:])
    assert not os.path.exists(h.evidence)
    # revoked
    h.add_revocation(rev, key, "HK-DEC-20270102-0800")
    r = run_apply(h, key, p, s, rev)
    assert r.returncode == 20 and "E_HK_DECISION" in r.stderr
    assert not os.path.exists(h.evidence)
    # ACCEPTANCE record passed as the execution approval
    ap = {"schema": "iaas.hk_authority_proof.1", "authority": "HK", "issued_by_non_hk": False,
          "decision": "ACCEPT", "proof_valid": True, "revoked": False,
          "decision_id": "HK-DEC-20270102-0801", "case_id": DEFAULT_CASE,
          "record_sha256": "e" * 64, "evidence_head_sha256": "f" * 64,
          "valid_from": "2027-01-02T00:00:00+00:00", "valid_until": "2027-01-02T02:00:00+00:00"}
    doc2 = h.make_decision(decision_id="HK-DEC-20270102-0801", decision_type="ACCEPTANCE", extra_top={"authority_proof": ap})
    p2, s2 = h.sign_decision(key, doc2)
    rev_clean = h.make_revocation_ledger(os.path.join(h.root, "revclean"))
    r = run_apply(h, key, p2, s2, rev_clean)
    assert r.returncode == 20 and "E_HK_DECISION" in r.stderr
    assert not os.path.exists(h.evidence)
    return "apply refuses wrong commit / revoked / ACCEPTANCE-as-approval (rc20), zero state change"


def apply_consumes_once_and_replay_rejected(h):
    key, doc, p, s, rev = setup_decision(h, decision_id="HK-DEC-20270102-0900")
    h.remove_audit_identity()
    r = run_apply(h, key, p, s, rev)
    assert r.returncode == 0, (r.stdout[-500:], r.stderr[-800:])
    consumed = os.path.join(h.consume_dir, "HK-DEC-20270102-0900.consumed.json")
    assert os.path.exists(consumed), "consumption file missing after apply"
    r2 = run_apply(h, key, p, s, rev)
    assert r2.returncode in (21, 23), (r2.returncode, r2.stderr[-400:])
    return "apply consumes decision (consumed.json written); replay refused (collision/consumed)"


def apply_after_consumed_crash_refused(h):
    # simulate: decision consumed by a crashed execution, then a fresh apply runs
    key, doc, p, s, rev = setup_decision(h, decision_id="HK-DEC-20270102-1000")
    h.mkdir(h.consume_dir, "root", "root", "700")
    os.chmod(h.consume_dir, 0o700)
    rc = h.verify_decision(key, p, s, rev, now=NOW, consume_dir=h.consume_dir, execution_id="EXEC-20270102-1001")
    assert rc.returncode == 0, rc.stdout + rc.stderr
    h.remove_audit_identity()
    r = run_apply(h, key, p, s, rev, execution_id="EXEC-20270102-1002")
    assert r.returncode == 23 and "E_HK_CONSUME" in r.stderr, (r.returncode, r.stderr[-400:])
    # only the empty pre-created dirs were cleaned; no boundary resources remain
    assert not os.path.exists(os.path.join(h.host, "srv", "iaas"))
    assert not os.path.exists(os.path.join(h.host, "etc", "iaas"))
    assert not os.path.exists(h.evidence) or not os.listdir(h.evidence)
    return "after consumption crash, re-run refused rc23 (no automatic reuse); no resources left"


def apply_dry_run_verifies_nothing_changes(h):
    key, doc, p, s, rev = setup_decision(h, decision_id="HK-DEC-20270102-1100")
    h.remove_audit_identity()
    r = run_apply(h, key, p, s, rev, execute=False)
    assert r.returncode == 0 and "DRY-RUN" in r.stdout
    assert not os.path.exists(os.path.join(h.host, "srv", "iaas"))
    assert not os.path.exists(h.evidence)
    assert not os.path.exists(os.path.join(h.consume_dir, "HK-DEC-20270102-1100.consumed.json"))
    return "dry-run performs read-only preflight and changes nothing"


TESTS = [
    ("valid_synthetic_approval", valid_synthetic_approval),
    ("signature_missing_file", signature_missing_file),
    ("signature_invalid_tampered_record", signature_invalid_tampered_record),
    ("signature_from_unknown_key", signature_from_unknown_key),
    ("wrong_scope_bindings_rejected", wrong_scope_bindings_rejected),
    ("missing_allowed_action_rejected", missing_allowed_action_rejected),
    ("validity_window_enforced", validity_window_enforced),
    ("type_separation_acceptance_not_execution", type_separation_acceptance_not_execution),
    ("type_separation_restoration_and_waiver", type_separation_restoration_and_waiver),
    ("revocation_ledger_unavailable_fail_closed", revocation_ledger_unavailable_fail_closed),
    ("revocation_record_corrupt_fail_closed", revocation_record_corrupt_fail_closed),
    ("revoked_decision_rejected", revoked_decision_rejected),
    ("revocation_record_wrong_key_fail_closed", revocation_record_wrong_key_fail_closed),
    ("skip_revocation_lookup_forbidden_externally", skip_revocation_lookup_forbidden_externally),
    ("consumption_single_use_and_replay_rejected", consumption_single_use_and_replay_rejected),
    ("concurrent_consumption_race_exactly_one_wins", concurrent_consumption_race_exactly_one_wins),
    ("failed_verification_does_not_consume", failed_verification_does_not_consume),
    ("apply_refuses_without_hk_arguments", apply_refuses_without_hk_arguments),
    ("apply_refuses_wrong_commit_revoked_and_acceptance", apply_refuses_wrong_commit_revoked_and_acceptance),
    ("apply_consumes_once_and_replay_rejected", apply_consumes_once_and_replay_rejected),
    ("apply_after_consumed_crash_refused", apply_after_consumed_crash_refused),
    ("apply_dry_run_verifies_nothing_changes", apply_dry_run_verifies_nothing_changes),
]
