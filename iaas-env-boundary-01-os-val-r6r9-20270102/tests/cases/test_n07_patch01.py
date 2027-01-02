#!/usr/bin/env python3
"""R1-PATCH-01: EB-R1-01 / EB-R1-02 / EB-R1-03 focused tests + R1 pre-fix counterexamples.

Every test runs offline in its own temp root with synthetic fixtures and
ephemeral Ed25519 keys (deleted at the end of the run).
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys

from harness import (SCRIPTS, Env, DEFAULT_CASE, TEST_COMMIT, TEST_MANIFEST_SHA,
                     DEFAULT_LIMITS, SYNTHETIC_MACHINE_ID, host_id_from_machine_id)

APPLY = os.path.join(SCRIPTS, "apply-option-b.sh")
ROLLBACK = os.path.join(SCRIPTS, "rollback.sh")
VERIFY = os.path.join(SCRIPTS, "verify-hk-decision.sh")
NOW = "2027-01-02T00:30:00+00:00"


def canon(o):
    return hashlib.sha256(json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def sha_file(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def make_decision_files(h, decision_id="HK-DEC-20270102-7000", limits=None, key=None, **kw):
    key = key or h.gen_key()
    doc = h.make_decision(decision_id=decision_id, limits=limits, **kw)
    p, s = h.sign_decision(key, doc)
    rev = h.make_revocation_ledger(os.path.join(h.root, "revocations"))
    return key, doc, p, s, rev


def apply_args(h, key, p, s, rev, execution_id="EXEC-20270102-7001", execute=True, extra=None):
    args = ["bash", APPLY]
    if execute:
        args += ["--execute", "--confirm-token", "APPLY-IAAS-ENV-BOUNDARY-01-B"]
    args += ["--hk-decision", p, "--hk-signature", s, "--hk-allowed-signers", key["signers"],
             "--hk-revocations-dir", rev, "--hk-consume-ledger", h.consume_dir,
             "--execution-id", execution_id, "--expected-case", DEFAULT_CASE,
             "--expected-commit", TEST_COMMIT, "--expected-manifest-sha256", TEST_MANIFEST_SHA,
             "--expected-host", h.host_id, "--hk-now", NOW]
    if extra:
        args += extra
    return args


def apply_ok(h, decision_id="HK-DEC-20270102-7100", execution_id="EXEC-20270102-7101", limits=None, env=None, extra=None):
    h.remove_audit_identity()
    key, doc, p, s, rev = make_decision_files(h, decision_id=decision_id, limits=limits)
    r = h.run(apply_args(h, key, p, s, rev, execution_id=execution_id, extra=extra), who="opc", env=env)
    return r, key, p, s, rev, decision_id, execution_id


def manifest_path(h, execution_id="EXEC-20270102-7101"):
    return os.path.join(h.prestate, "prestate-%s.json" % execution_id)


def rollback_cmd(h, execution_id="EXEC-20270102-7101", report=None, extra=None):
    report = report or os.path.join(h.root, "rollback-report.json")
    args = ["bash", ROLLBACK, "--execute", "--confirm-token", "ROLLBACK-IAAS-ENV-BOUNDARY-01",
            "--mode", "option-b", "--prestate-manifest", manifest_path(h, execution_id),
            "--grace-seconds", "1", "--report", report]
    if extra:
        args += extra
    return args, report


def do_rollback(h, execution_id="EXEC-20270102-7101", report=None, extra=None, env=None):
    args, report = rollback_cmd(h, execution_id, report, extra)
    r = h.run(args, who="opc", env=env)
    rep = json.load(open(report, encoding="utf-8")) if os.path.exists(report) else None
    return r, rep


def check_map(rep):
    return {c["check"]: c for c in rep["checks"]}


# ===========================================================================
# PRE-FIX COUNTEREXAMPLES (R1 36340c64 code paths, reproduced verbatim/logic)
# ===========================================================================
def prefix_r1_01_opc_consume_and_rollback_manifest_contract(h):
    """R1: the opc installer called the verifier WITHOUT privilege, while the
    verifier required a non-root caller to own the root:root 0700 consumption
    ledger; and rollback required `-r` on a root:root 0600 manifest as opc."""
    # (a) R1 consume decision snippet (verify-hk-decision.sh R1 lines ~449-470)
    def r1_consume_allowed(euid, ledger_uid, ledger_mode):
        if euid == 0 and ledger_uid != 0:
            return False
        if euid != 0 and ledger_uid != euid:
            return False
        if ledger_mode & 0o022:
            return False
        return True
    # apply-option-b.sh creates consume dir root:root 0700 (R1 lines 368-375)
    # and calls the verifier as opc (euid 1000).
    r1_result = r1_consume_allowed(euid=1000, ledger_uid=0, ledger_mode=0o700)
    assert r1_result is False, "R1 counterexample: opc consume against root-owned ledger must be refused"
    # (b) R1 rollback precondition `[[ -r "$MANIFEST" ]]` for root:root 0600 as opc
    def r1_manifest_readable(euid, owner_uid, mode):
        if euid == 0:
            return True
        if owner_uid == euid:
            return bool(mode & 0o400)
        return bool(mode & 0o004)
    assert r1_manifest_readable(1000, 0, 0o600) is False
    return "R1 counterexample reproduced: opc-consume on root:root 0700 ledger refused AND opc cannot -r root:root 0600 prestate manifest"


def prefix_r1_02_signed_string_only_and_null_limits(h):
    """R1: verify-hk-decision only compared the signed target strings to the
    caller-supplied strings (no measurement of the actual artifacts/host), and
    accepted null limits (`isinstance(v, (int,float,str)) or v is None`)."""
    def r1_target_check(signed_sha, caller_sha, actual_files_sha):
        return signed_sha == caller_sha  # never looks at actual_files_sha
    actual = sha_file(os.path.join(SCRIPTS, "ARTIFACT-MANIFEST.sha256"))
    assert r1_target_check("b" * 64, "b" * 64, actual) is True, "R1 accepted an unmeasured target"

    def r1_limits_ok(limits):
        if not isinstance(limits, dict) or not limits:
            return False
        for _k, v in limits.items():
            if not isinstance(v, (int, float, str)) and v is not None:
                return False
        return True
    assert r1_limits_ok({"max_elapsed_seconds": None}) is True, "R1 accepted a null limit"
    assert r1_limits_ok({"max_elapsed_seconds": "null"}) is True, "R1 accepted a string limit"
    return "R1 counterexample reproduced: signed string == caller string accepted without measuring artifacts; null/string limit accepted"


def prefix_r1_03_archive_failure_deletes_originals(h):
    """R1 rollback.sh ignored archive copy/sync failures (`|| true`) and then
    removed the originals with `rm -rf`."""
    root = os.path.join(h.root, "r1-archive")
    run_dir = os.path.join(root, "run")
    archive = os.path.join(root, "archive")
    os.makedirs(run_dir)
    os.makedirs(archive)
    with open(os.path.join(run_dir, "run-meta.json"), "w", encoding="utf-8") as fh:
        fh.write('{"run":"original-evidence"}\n')
    # R1 lines 270-302: `sudo cp -a "$RUN_ROOT/." "$ARCHIVE_TS/run/" 2>/dev/null || true`
    # simulated with a failing cp (rc 1)
    cp = subprocess.run(["bash", "-c", 'false || true'], capture_output=True, text=True)
    assert cp.returncode == 0
    # R1 lines 394-397: `sudo rm -rf "$target" 2>/dev/null || true`
    shutil.rmtree(run_dir)
    archived = []
    for r, _d, files in os.walk(archive):
        archived += files
    assert archived == [] and not os.path.exists(run_dir)
    return "R1 counterexample reproduced: failed archive copy ignored, original rm -rf'd, archive empty => evidence lost"


def prefix_r1_04_timeout_counted_as_policy_pass(h):
    """R1 classified DENIED_DROP_TIMEOUT as PASS without any policy observation
    or kernel drop-counter evidence; and DNS gaierror as DNS_BLOCKED."""
    def r1_negative_verdict(res):
        if res in ("DENIED_DROP_TIMEOUT", "DENIED_EPERM", "DENIED_ENETUNREACH", "DENIED_EHOSTUNREACH"):
            return "PASS"
        return "FAIL/PROBE_ERROR"
    assert r1_negative_verdict("DENIED_DROP_TIMEOUT") == "PASS"
    # R1 collector validate_envelope only check the SHAPE of approval_ref
    def r1_approval_ref_shape_ok(aref):
        return isinstance(aref, dict) and isinstance(aref.get("decision_id"), str) \
            and isinstance(aref.get("decision_sha256"), str) and isinstance(aref.get("execution_id"), str)
    assert r1_approval_ref_shape_ok({"decision_id": "HK-DEC-FABRICATED", "decision_sha256": "a" * 64,
                                     "execution_id": "EXEC-2099-0001"}) is True
    return "R1 counterexample reproduced: timeout alone accepted as policy denial; fabricated approval_ref accepted by shape only"


# ===========================================================================
# EB-R1-01 — real OS identity / permission contract
# ===========================================================================
def consume_requires_root_and_root_owned_ledger(h):
    key, doc, p, s, rev = make_decision_files(h, decision_id="HK-DEC-20270102-7200")
    h.mkdir(h.consume_dir, "root", "root", "700")
    os.chmod(h.consume_dir, 0o700)
    # (1) non-root (opc) direct consume -> refused
    r = h.verify_decision(key, p, s, rev, now=NOW, consume_dir=h.consume_dir,
                          execution_id="EXEC-20270102-7201", via_sudo=False)
    assert r.returncode == 14 and "HK_CONSUME_REQUIRES_ROOT" in r.stdout, (r.returncode, r.stdout)
    assert not os.path.exists(os.path.join(h.consume_dir, "HK-DEC-20270102-7200.consumed.json"))
    # (2) root via sudo, but ledger owned by non-root -> refused
    h.set_owner(h.consume_dir, "opc", "root", "700")
    r = h.verify_decision(key, p, s, rev, now=NOW, consume_dir=h.consume_dir,
                          execution_id="EXEC-20270102-7201", via_sudo=True)
    assert r.returncode == 14 and "HK_CONSUME_LEDGER_NOT_ROOT_OWNED" in r.stdout, (r.returncode, r.stdout)
    # (3) root-owned but group/world accessible -> refused
    h.set_owner(h.consume_dir, "root", "root", "755")
    r = h.verify_decision(key, p, s, rev, now=NOW, consume_dir=h.consume_dir,
                          execution_id="EXEC-20270102-7201", via_sudo=True)
    assert r.returncode == 14 and "HK_CONSUME_LEDGER_UNSAFE_PERMS" in r.stdout, (r.returncode, r.stdout)
    # (4) root:root 0700 + real root (via sudo) -> success, record bound
    h.set_owner(h.consume_dir, "root", "root", "700")
    r = h.verify_decision(key, p, s, rev, now=NOW, consume_dir=h.consume_dir,
                          execution_id="EXEC-20270102-7201", via_sudo=True)
    assert r.returncode == 0, r.stdout + r.stderr
    out = json.loads(r.stdout.strip().splitlines()[-1])
    assert out["consumption_state"] == "CONSUMED"
    rec = json.load(open(os.path.join(h.consume_dir, "HK-DEC-20270102-7200.consumed.json"), encoding="utf-8"))
    assert rec["consumed_by_uid"] == 0 and rec["execution_id"] == "EXEC-20270102-7201"
    assert rec["decision_sha256"] == sha_file(p) and rec["target_host"] == h.host_id
    assert rec["target_manifest_sha256"] == TEST_MANIFEST_SHA and rec["verified_action"] == "apply-option-b"
    return "non-root consume refused; non-root-owned / unsafe-perm ledger refused; root:root 0700 + uid 0 consume ok with bound record"


def apply_consumes_via_sudo_and_reads_back(h):
    r, key, p, s, rev, did, exec_id = apply_ok(h, decision_id="HK-DEC-20270102-7300", execution_id="EXEC-20270102-7301")
    assert r.returncode == 0, (r.stdout[-600:], r.stderr[-800:])
    cons = os.path.join(h.consume_dir, did + ".consumed.json")
    assert os.path.isfile(cons)
    rec = json.load(open(cons, encoding="utf-8"))
    assert rec["consumed_by_uid"] == 0, "consumption must be performed as root (uid 0)"
    assert rec["decision_sha256"] == sha_file(p) and rec["target_host"] == h.host_id
    assert rec["target_manifest_sha256"] == TEST_MANIFEST_SHA
    report = json.load(open(os.path.join(h.prestate, "apply-report-%s.json" % exec_id), encoding="utf-8"))
    assert report["consumption_file_sha256"] == sha_file(cons)
    assert report["decision_sha256"] == sha_file(p)
    man = json.load(open(os.path.join(h.prestate, "prestate-%s.json" % exec_id), encoding="utf-8"))
    hk = [e for e in man["created"] if e["kind"] == "hk_consumption"]
    assert len(hk) == 1 and hk[0]["target"] == cons and hk[0]["consumption_file_sha256"] == sha_file(cons)
    return "apply consumed as root via sudo, re-read the root-only consumption record, sha bound in report+manifest"


def apply_readback_mismatch_fails_closed(h):
    h.remove_audit_identity()
    key, doc, p, s, rev = make_decision_files(h, decision_id="HK-DEC-20270102-7400")
    wrapper = os.path.join(h.root, "tamper-verifier.sh")
    with open(wrapper, "w", encoding="utf-8") as fh:
        fh.write("#!/usr/bin/env bash\n")
        fh.write('bash "%s" "$@"\n' % VERIFY)
        fh.write("rc=$?\n")
        fh.write('if printf " %s " "$*" | grep -q -- " --consume-ledger "; then\n')
        fh.write('  f="%s/HK-DEC-20270102-7400.consumed.json"\n' % h.consume_dir)
        fh.write('  if [ -f "$f" ]; then python3 - "$f" <<\'PY\'\n')
        fh.write("import json,sys\np=sys.argv[1]\nd=json.load(open(p))\nd['execution_id']='EXEC-20270102-9999'\njson.dump(d,open(p,'w'))\nPY\n")
        fh.write("  fi\nfi\nexit $rc\n")
    os.chmod(wrapper, 0o755)
    r = h.run(apply_args(h, key, p, s, rev, execution_id="EXEC-20270102-7401", extra=["--verifier", wrapper]), who="opc")
    assert r.returncode == 23 and "E_HK_CONSUME" in r.stderr, (r.returncode, r.stderr[-500:])
    assert "HK_CONSUME_READBACK_MISMATCH" in r.stderr
    assert not os.path.exists(os.path.join(h.host, "srv", "iaas"))
    return "tampered consumption record after consume => readback mismatch rc23 E_HK_CONSUME, zero resources"


def rollback_reads_root_only_manifest_via_sudo(h):
    r, *_ = apply_ok(h, decision_id="HK-DEC-20270102-7500", execution_id="EXEC-20270102-7501")
    assert r.returncode == 0, r.stderr[-600:]
    mp = manifest_path(h, "EXEC-20270102-7501")
    # simulate the real ACL: manifest is root:root 0600 and the opc identity
    # (this test process) cannot open it directly.
    h.set_owner(mp, "root", "root", "600")
    os.chmod(mp, 0o000)
    try:
        open(mp, "rb").close()
        direct_readable = True
    except PermissionError:
        direct_readable = False
    assert direct_readable is False, "test setup: manifest must be unreadable by opc"
    # dry-run reads via sudo (real root) and succeeds
    dry = h.run(["bash", ROLLBACK, "--mode", "option-b", "--prestate-manifest", mp], who="opc")
    assert dry.returncode == 0 and "DRY-RUN" in dry.stdout, (dry.returncode, dry.stderr[-300:])
    # execute rollback also reads via sudo and verifies
    rr, rep = do_rollback(h, execution_id="EXEC-20270102-7501",
                          report=os.path.join(h.root, "rb-rootonly.json"))
    assert rr.returncode == 0 and rep["rollback_status"] == "ROLLBACK_VERIFIED", (rr.returncode, rr.stderr[-400:])
    return "root:root 0600 prestate manifest unreadable by opc; rollback dry-run+execute read it via sudo and VERIFIED"


def consumption_ledger_path_fixed_and_profile_separated(h):
    h.remove_audit_identity()
    key, doc, p, s, rev = make_decision_files(h, decision_id="HK-DEC-20270102-7600")
    # IAAS_CONSUME_DIR override refused
    r = h.run(apply_args(h, key, p, s, rev, execution_id="EXEC-20270102-7601"), who="opc",
              env={"IAAS_CONSUME_DIR": os.path.join(h.root, "alt-consume")})
    assert r.returncode == 2 and "E_PROFILE" in r.stderr, (r.returncode, r.stderr[-300:])
    # --hk-consume-ledger pointing elsewhere refused
    args = apply_args(h, key, p, s, rev, execution_id="EXEC-20270102-7601")
    args[args.index("--hk-consume-ledger") + 1] = os.path.join(h.root, "alt-consume")
    r = h.run(args, who="opc")
    assert r.returncode == 20 and "E_CONSUME_LEDGER_MISMATCH" in r.stderr, (r.returncode, r.stderr[-300:])
    # production profile refuses test-only overrides on the real apply path
    for extra, label in ((["--hk-now", NOW], "hk-now"),
                         (["--scripts-dir", SCRIPTS], "scripts-dir"),
                         (["--verifier", os.path.join(SCRIPTS, "verify-hk-decision.sh")], "verifier")):
        r = h.run(apply_args(h, key, p, s, rev, execution_id="EXEC-20270102-7601", extra=extra), who="opc",
                  env={"IAAS_EXECUTION_PROFILE": "production"})
        assert r.returncode == 2 and "E_PROFILE" in r.stderr, (label, r.returncode, r.stderr[-200:])
    r = h.run(apply_args(h, key, p, s, rev, execution_id="EXEC-20270102-7601"), who="opc",
              env={"IAAS_EXECUTION_PROFILE": "production", "IAAS_ROOT_PREFIX": ""})
    assert r.returncode == 2 and "E_PROFILE" in r.stderr
    # verifier production profile refuses --now and IAAS_SSH_KEYGEN override
    r = h.run(["bash", VERIFY, "--decision", p, "--signature", s, "--allowed-signers", key["signers"],
               "--decision-type", "EXECUTION_APPROVAL", "--case", DEFAULT_CASE, "--target-commit", TEST_COMMIT,
               "--target-manifest-sha256", TEST_MANIFEST_SHA, "--target-host", h.host_id, "--option", "option-b",
               "--action-required", "apply-option-b", "--revocations-dir", rev, "--now", NOW],
              who="opc", env={"IAAS_EXECUTION_PROFILE": "production"})
    assert r.returncode == 2 and "EXECUTION_PROFILE_OVERRIDE_FORBIDDEN" in r.stdout, r.stdout
    r = h.run(["bash", VERIFY, "--decision", p, "--signature", s, "--allowed-signers", key["signers"],
               "--decision-type", "EXECUTION_APPROVAL", "--case", DEFAULT_CASE, "--target-commit", TEST_COMMIT,
               "--target-manifest-sha256", TEST_MANIFEST_SHA, "--target-host", h.host_id, "--option", "option-b",
               "--action-required", "apply-option-b", "--revocations-dir", rev],
              who="opc", env={"IAAS_EXECUTION_PROFILE": "production",
                              "IAAS_SSH_KEYGEN": os.path.join(h.root, "fake-ssh-keygen")})
    assert r.returncode == 2 and "EXECUTION_PROFILE_OVERRIDE_FORBIDDEN" in r.stdout, r.stdout
    return "consume ledger path fixed (env/arg override refused); production profile refuses --hk-now/--scripts-dir/--verifier/prefix/ssh-keygen override"


# ===========================================================================
# EB-R1-02 — measured target / host / time / limits
# ===========================================================================
def measured_artifact_tamper_rejected_before_consume(h):
    h.remove_audit_identity()
    key, doc, p, s, rev = make_decision_files(h, decision_id="HK-DEC-20270102-7700")
    # (a) one artifact byte changed in a copy of the scripts dir
    copy = os.path.join(h.root, "src-copy")
    shutil.copytree(SCRIPTS, copy)
    with open(os.path.join(copy, "iaas-collector.py"), "a", encoding="utf-8") as fh:
        fh.write("# tampered\n")
    r = h.run(apply_args(h, key, p, s, rev, execution_id="EXEC-20270102-7701", extra=["--scripts-dir", copy]), who="opc")
    assert r.returncode == 28 and "E_TARGET_MEASUREMENT" in r.stderr, (r.returncode, r.stderr[-300:])
    assert "iaas-collector.py:sha_mismatch" in r.stderr
    assert not os.path.exists(os.path.join(h.consume_dir, "HK-DEC-20270102-7700.consumed.json"))
    assert not os.path.exists(os.path.join(h.host, "srv", "iaas"))
    # (b) missing artifact + unexpected extra in manifest
    copy2 = os.path.join(h.root, "src-copy2")
    shutil.copytree(SCRIPTS, copy2)
    os.remove(os.path.join(copy2, "rollback.sh"))
    r2 = h.run(apply_args(h, key, p, s, rev, execution_id="EXEC-20270102-7702", extra=["--scripts-dir", copy2]), who="opc")
    assert r2.returncode == 5 and "E_SRC" in r2.stderr, (r2.returncode, r2.stderr[-200:])
    # (c) caller passes a wrong manifest sha (must equal measured)
    args = apply_args(h, key, p, s, rev, execution_id="EXEC-20270102-7703")
    args[args.index("--expected-manifest-sha256") + 1] = "e" * 64
    r3 = h.run(args, who="opc")
    assert r3.returncode == 28 and "E_TARGET_MEASUREMENT" in r3.stderr, (r3.returncode, r3.stderr[-200:])
    # (d) untouched dir passes measurement (sanity)
    r4 = h.run(apply_args(h, key, p, s, rev, execution_id="EXEC-20270102-7704", execute=False), who="opc")
    assert r4.returncode == 0 and TEST_MANIFEST_SHA in r4.stdout, r4.stderr[-300:]
    return "modified artifact rc28 (zero changes, no consumption); missing artifact rc5; wrong expected sha rc28; intact dry-run ok"


def measured_host_identity_rejected(h):
    h.remove_audit_identity()
    # (a) decision signed for another host
    key, doc, p, s, rev = make_decision_files(h, decision_id="HK-DEC-20270102-7800", host="iaas-host-v1-00000000000000000000000000000000")
    r = h.run(apply_args(h, key, p, s, rev, execution_id="EXEC-20270102-7801"), who="opc")
    assert r.returncode == 20 and "E_HK_DECISION" in r.stderr, (r.returncode, r.stderr[-300:])
    # (b) caller passes a different --expected-host than the measured value
    key2, doc2, p2, s2, rev2 = make_decision_files(h, decision_id="HK-DEC-20270102-7802")
    args = apply_args(h, key2, p2, s2, rev2, execution_id="EXEC-20270102-7803")
    args[args.index("--expected-host") + 1] = "iaas-host-v1-11111111111111111111111111111111"
    r = h.run(args, who="opc")
    assert r.returncode == 20 and "E_HOST_MISMATCH" in r.stderr, (r.returncode, r.stderr[-300:])
    # (c) the machine itself changed (machine-id differs from the signed host)
    key3, doc3, p3, s3, rev3 = make_decision_files(h, decision_id="HK-DEC-20270102-7804")
    mid = os.path.join(h.host, "etc", "machine-id")
    os.chmod(mid, 0o644)
    with open(mid, "w", encoding="utf-8") as fh:
        fh.write("fedcba9876543210fedcba9876543210\n")
    r = h.run(apply_args(h, key3, p3, s3, rev3, execution_id="EXEC-20270102-7805"), who="opc")
    assert r.returncode == 20 and "E_HOST_MISMATCH" in r.stderr, (r.returncode, r.stderr[-300:])
    assert not os.path.exists(os.path.join(h.host, "srv", "iaas"))
    return "signed-host mismatch rc20; caller/measured host mismatch rc20; changed /etc/machine-id rc20 (no changes)"


def execution_limits_rejected_by_verifier(h):
    key = h.gen_key()
    rev = h.make_revocation_ledger(os.path.join(h.root, "revocations"))
    cases = [
        ("empty", {}, "HK_SCOPE_EXECUTION_LIMITS_MISSING"),
        ("null_elapsed", dict(DEFAULT_LIMITS, max_elapsed_seconds=None), "HK_SCOPE_EXECUTION_LIMITS_UNSET:max_elapsed_seconds"),
        ("string_elapsed", dict(DEFAULT_LIMITS, max_elapsed_seconds="1800"), "HK_SCOPE_EXECUTION_LIMITS_INVALID:max_elapsed_seconds"),
        ("bool_output", dict(DEFAULT_LIMITS, max_output_volume_bytes=True), "HK_SCOPE_EXECUTION_LIMITS_INVALID:max_output_volume_bytes"),
        ("model_nonzero", dict(DEFAULT_LIMITS, max_model_service_requests=1), "HK_SCOPE_EXECUTION_LIMITS_NONZERO_FORBIDDEN:max_model_service_requests"),
        ("paid_nonzero", dict(DEFAULT_LIMITS, max_paid_usage_microusd=1), "HK_SCOPE_EXECUTION_LIMITS_NONZERO_FORBIDDEN:max_paid_usage_microusd"),
        ("cred_nonzero", dict(DEFAULT_LIMITS, max_real_credential_accesses=1), "HK_SCOPE_EXECUTION_LIMITS_NONZERO_FORBIDDEN:max_real_credential_accesses"),
        ("db_nonzero", dict(DEFAULT_LIMITS, max_production_db_operations=1), "HK_SCOPE_EXECUTION_LIMITS_NONZERO_FORBIDDEN:max_production_db_operations"),
        ("min_disk_low", dict(DEFAULT_LIMITS, min_free_disk_bytes=1024), "HK_SCOPE_EXECUTION_LIMITS_TOO_LOW:min_free_disk_bytes"),
        ("elapsed_high", dict(DEFAULT_LIMITS, max_elapsed_seconds=999999), "HK_SCOPE_EXECUTION_LIMITS_TOO_HIGH:max_elapsed_seconds"),
        ("unknown_key", dict(DEFAULT_LIMITS, extra_limit=1), "HK_SCOPE_EXECUTION_LIMITS_UNKNOWN:extra_limit"),
    ]
    for label, limits, code in cases:
        doc = h.make_decision(decision_id="HK-DEC-20270102-%04d" % (7900 + cases.index((label, limits, code))), limits=limits)
        p, s = h.sign_decision(key, doc)
        r = h.verify_decision(key, p, s, rev, now=NOW)
        assert r.returncode == 11, (label, r.returncode, r.stdout)
        out = json.loads(r.stdout.strip().splitlines()[-1])
        assert code in out["reason_codes"], (label, out["reason_codes"])
    # missing single key
    partial = dict(DEFAULT_LIMITS)
    del partial["max_temp_storage_bytes"]
    doc = h.make_decision(decision_id="HK-DEC-20270102-7999", limits=partial)
    p, s = h.sign_decision(key, doc)
    r = h.verify_decision(key, p, s, rev, now=NOW)
    assert r.returncode == 11 and "HK_SCOPE_EXECUTION_LIMITS_MISSING:max_temp_storage_bytes" in r.stdout
    return "11 invalid/null/typed/nonzero/out-of-range/unknown limit variants rejected rc11; missing key rejected"


def approved_hosts_must_contain_target_host(h):
    key = h.gen_key()
    rev = h.make_revocation_ledger(os.path.join(h.root, "revocations"))
    doc = h.make_decision(decision_id="HK-DEC-20270102-7950", extra_scope={"approved_hosts": ["iaas-host-v1-22222222222222222222222222222222"]})
    p, s = h.sign_decision(key, doc)
    r = h.verify_decision(key, p, s, rev, now=NOW)
    assert r.returncode == 11 and "HK_TARGET_HOST_NOT_APPROVED" in r.stdout, r.stdout
    return "signed approved_hosts not containing target_host => rc11 HK_TARGET_HOST_NOT_APPROVED"


def execution_limits_enforced_elapsed(h):
    h.remove_audit_identity()
    # APPLY-PREP-01 (EB-P01): the hard wall-clock watchdog enforces the limit
    # even while a single step blocks. The old expectation (limit 1s / sleep
    # 2s) became timing-sensitive once every protected measurement spawns a
    # real privileged probe, so the limit/sleep gap was widened while the
    # asserted semantics (exceed => rc24, rollback VERIFIED, cap enforced) is
    # unchanged; the bounded duration proves the watchdog interrupted the step.
    limits = dict(DEFAULT_LIMITS, max_elapsed_seconds=10)
    key, doc, p, s, rev = make_decision_files(h, decision_id="HK-DEC-20270102-8010", limits=limits)
    import time as _time
    t0 = _time.time()
    r = h.run(apply_args(h, key, p, s, rev, execution_id="EXEC-20270102-8011"), who="opc",
              env={"TEST_FAKE_NFT_SLEEP": "30"})
    elapsed = _time.time() - t0
    assert elapsed < 20, "the 30s blocked step was not interrupted by the wall-clock cap (%.1fs)" % elapsed
    assert r.returncode == 24 and "max_elapsed_seconds" in r.stderr, (r.returncode, r.stderr[-600:])
    rep = json.load(open(os.path.join(h.prestate, "rollback-report-EXEC-20270102-8011.json"), encoding="utf-8"))
    assert rep["rollback_status"] == "ROLLBACK_VERIFIED", rep["rollback_status"]
    assert "max_elapsed_seconds" in rep["failure_reason"]
    assert "inet iaas_egress" not in h.read_fake_json("nft.json")["tables"]
    assert not os.path.exists(os.path.join(h.host, "srv", "iaas"))
    return "max_elapsed_seconds exceeded mid-apply (blocked 30s nft step > limit 10s) => watchdog interrupts step, rollback rc24 VERIFIED in %.1fs, resources removed" % elapsed


def execution_limits_enforced_output_and_temp(h):
    h.remove_audit_identity()
    # output volume: manifest larger than the declared cap -> refusal before mutation
    limits = dict(DEFAULT_LIMITS, max_output_volume_bytes=64)
    key, doc, p, s, rev = make_decision_files(h, decision_id="HK-DEC-20270102-8020", limits=limits)
    r = h.run(apply_args(h, key, p, s, rev, execution_id="EXEC-20270102-8021"), who="opc")
    assert r.returncode == 27 and "E_LIMITS" in r.stderr and "max_output_volume_bytes" in r.stderr, (r.returncode, r.stderr[-300:])
    assert not os.path.exists(os.path.join(h.host, "srv", "iaas"))
    assert not os.path.exists(os.path.join(h.consume_dir, "HK-DEC-20270102-8020.consumed.json"))
    # temp storage: below staging worst case -> preflight refusal
    limits2 = dict(DEFAULT_LIMITS, max_temp_storage_bytes=1024)
    key2, doc2, p2, s2, rev2 = make_decision_files(h, decision_id="HK-DEC-20270102-8022", limits=limits2)
    r2 = h.run(apply_args(h, key2, p2, s2, rev2, execution_id="EXEC-20270102-8023"), who="opc")
    assert r2.returncode == 27 and "E_LIMITS" in r2.stderr, (r2.returncode, r2.stderr[-300:])
    # min free disk: declared limit raises the disk guard requirement
    limits3 = dict(DEFAULT_LIMITS, min_free_disk_bytes=2147483648 * 4)
    key3, doc3, p3, s3, rev3 = make_decision_files(h, decision_id="HK-DEC-20270102-8024", limits=limits3)
    r3 = h.run(apply_args(h, key3, p3, s3, rev3, execution_id="EXEC-20270102-8025"), who="opc",
               env={"TEST_FAKE_DF_AVAIL_KB": str(3 * 1024 * 1024 + 8192)})
    assert r3.returncode == 22 and "E_DISK" in r3.stderr, (r3.returncode, r3.stderr[-300:])
    return "output-volume limit rc27 (no consume); temp-storage preflight rc27; declared min_free_disk raises disk guard rc22"


# ===========================================================================
# EB-R1-03 — archive/evidence preservation on rollback failure
# ===========================================================================
def _apply_with_artifacts(h, did="HK-DEC-20270102-8100", eid="EXEC-20270102-8101"):
    r, *_ = apply_ok(h, decision_id=did, execution_id=eid)
    assert r.returncode == 0, (r.stdout[-400:], r.stderr[-600:])
    run_dir = os.path.join(h.run_root, "run-demo")
    h.write_file(os.path.join(run_dir, "run-meta.json"), '{"run":"demo"}\n', "iaas-audit", "iaas-audit", "600")
    h.set_owner(run_dir, "iaas-audit", "iaas-audit", "700")
    h.write_file(os.path.join(h.input_dir, "approved-input.txt"), "synthetic input\n", "root", "iaas-audit", "640")
    return eid


def _assert_originals_and_protections(h, rep, eid="EXEC-20270102-8101"):
    assert rep["rollback_status"] == "ROLLBACK_FAILED", rep["rollback_status"]
    assert rep["reason_code"] == "ARCHIVE_PRESERVATION_FAILED", rep["reason_code"]
    ck = check_map(rep)
    assert ck["archive_preserved"]["ok"] is False
    assert ck["originals_preserved_on_archive_failure"]["ok"] is True
    assert ck["protections_kept_on_archive_failure"]["ok"] is True
    # originals survive untouched
    assert open(os.path.join(h.run_root, "run-demo", "run-meta.json"), encoding="utf-8").read() == '{"run":"demo"}\n'
    assert open(os.path.join(h.input_dir, "approved-input.txt"), encoding="utf-8").read() == "synthetic input\n"
    # protections kept
    assert "inet iaas_egress" in h.read_fake_json("nft.json")["tables"]
    assert os.path.exists(os.path.join(h.host, "etc", "sudoers.d", "90-iaas-collector"))
    assert os.path.exists(os.path.join(h.host, "usr", "local", "sbin", "iaas-collector"))
    assert os.path.exists(os.path.join(h.consume_dir, "HK-DEC-20270102-8100.consumed.json"))


def archive_copy_failure_preserves_originals(h):
    eid = _apply_with_artifacts(h)
    r, rep = do_rollback(h, execution_id=eid, env={"TEST_FAKE_CP_FAIL_MATCH": "rollback-archive"})
    assert r.returncode == 33, (r.returncode, r.stderr[-400:])
    _assert_originals_and_protections(h, rep, eid)
    return "archive copy failure => rc33 ROLLBACK_FAILED ARCHIVE_PRESERVATION_FAILED; originals intact; protections kept"


def archive_partial_and_checksum_mismatch_preserve_originals(h):
    # partial copy
    hh = Env(os.path.join(h.root, "partial"))
    eid = _apply_with_artifacts(hh)
    r, rep = do_rollback(hh, execution_id=eid, env={"TEST_FAKE_CP_PARTIAL_MATCH": "rollback-archive"})
    assert r.returncode == 33 and rep["reason_code"] == "ARCHIVE_PRESERVATION_FAILED", (r.returncode, r.stderr[-300:])
    _assert_originals_and_protections(hh, rep, eid)
    # copy succeeds but archive content differs (checksum manifest mismatch)
    hh2 = Env(os.path.join(h.root, "corrupt"))
    eid2 = _apply_with_artifacts(hh2, did="HK-DEC-20270102-8102", eid="EXEC-20270102-8103")
    r2, rep2 = do_rollback(hh2, execution_id=eid2, env={"TEST_FAKE_CP_CORRUPT": "1"})
    assert r2.returncode == 33 and "checksum_manifest_mismatch" in r2.stderr, (r2.returncode, r2.stderr[-300:])
    assert rep2["reason_code"] == "ARCHIVE_PRESERVATION_FAILED"
    assert os.path.exists(os.path.join(hh2.run_root, "run-demo", "run-meta.json"))
    return "partial copy and post-copy checksum mismatch both rc33; originals preserved, deletion never starts"


def archive_sync_chown_disk_failures_preserve_originals(h):
    scenarios = [
        ("sync", {"TEST_FAKE_SYNC_FAIL": "1"}, "sync_failed"),
        ("chown", {"TEST_FAKE_CHOWN_FAIL_MATCH": "rollback-archive"}, "chown_failed"),
        ("disk", {"TEST_FAKE_DF_AVAIL_KB": "1024"}, "disk_guard_failed"),
    ]
    for label, env, marker in scenarios:
        hh = Env(os.path.join(h.root, label))
        eid = _apply_with_artifacts(hh)
        r, rep = do_rollback(hh, execution_id=eid, env=env)
        assert r.returncode == 33, (label, r.returncode, r.stderr[-300:])
        assert marker in r.stderr, (label, r.stderr[-300:])
        _assert_originals_and_protections(hh, rep, eid)
    return "sync failure / archive chown failure / disk guard failure each rc33 with originals preserved"


def manifest_binding_and_resource_identity_enforced(h):
    # (a) manifest resource outside the fixed allowed range -> refused
    r, *_ = apply_ok(h, decision_id="HK-DEC-20270102-8200", execution_id="EXEC-20270102-8201")
    assert r.returncode == 0, r.stderr[-500:]
    mp = manifest_path(h, "EXEC-20270102-8201")
    orig = json.load(open(mp, encoding="utf-8"))
    bad = json.loads(json.dumps(orig))
    bad["created"].append({"seq": 99, "kind": "dir", "target": "/tmp/not-allowed", "owner": "root", "group": "root", "mode": "0755"})
    tmp = os.path.join(h.root, "m-bad.json")
    json.dump(bad, open(tmp, "w"))
    h.run(["sudo", "install", "-m", "0600", "-o", "root", "-g", "root", tmp, mp], who="opc")
    rr = h.run(["bash", ROLLBACK, "--mode", "option-b", "--prestate-manifest", mp], who="opc")
    assert rr.returncode == 5 and "E_MANIFEST" in rr.stderr, (rr.returncode, rr.stderr[-200:])
    # (b) manifest bound to a different host -> refused
    bad2 = json.loads(json.dumps(orig))
    bad2["target_host"] = "iaas-host-v1-33333333333333333333333333333333"
    json.dump(bad2, open(tmp, "w"))
    h.run(["sudo", "install", "-m", "0600", "-o", "root", "-g", "root", tmp, mp], who="opc")
    rr = h.run(["bash", ROLLBACK, "--mode", "option-b", "--prestate-manifest", mp], who="opc")
    assert rr.returncode == 5 and "E_MANIFEST" in rr.stderr
    # restore original manifest
    json.dump(orig, open(tmp, "w"))
    h.run(["sudo", "install", "-m", "0600", "-o", "root", "-g", "root", tmp, mp], who="opc")
    # (c) created resource identity changed (owner altered) -> NOT deleted, rc32
    opt_iaas = os.path.join(h.host, "opt", "iaas")
    h.set_owner(opt_iaas, "opc", "root", "755")
    rr, rep = do_rollback(h, execution_id="EXEC-20270102-8201", report=os.path.join(h.root, "rb-id.json"))
    assert rr.returncode == 32 and rep["rollback_status"] == "ROLLBACK_FAILED", (rr.returncode, rr.stderr[-300:])
    ck = check_map(rep)
    assert ck["created_resource_identity_preserved"]["ok"] is False
    assert os.path.isdir(opt_iaas), "identity-changed resource must be preserved, not deleted"
    return "out-of-range manifest / host-mismatched manifest refused rc5; identity-changed created dir preserved (rc32)"


def unexpected_content_and_purge_and_report_failures(h):
    # (a) unexpected content in a created dir is preserved and stops
    hh = Env(os.path.join(h.root, "unexp"))
    r, *_ = apply_ok(hh, decision_id="HK-DEC-20270102-8300", execution_id="EXEC-20270102-8301")
    assert r.returncode == 0
    stray = os.path.join(hh.host, "opt", "iaas", "unexpected.bin")
    with open(stray, "w", encoding="utf-8") as fh:
        fh.write("must-survive\n")
    rr, rep = do_rollback(hh, execution_id="EXEC-20270102-8301", report=os.path.join(h.root, "rb-unexp.json"))
    assert rr.returncode == 32 and rep["rollback_status"] == "ROLLBACK_FAILED", (rr.returncode, rr.stderr[-300:])
    ck = check_map(rep)
    assert ck["unexpected_content_preserved"]["ok"] is False
    assert os.path.isfile(stray) and open(stray).read() == "must-survive\n"
    # (b) permanent evidence deletion is refused in this apply package
    hh2 = Env(os.path.join(h.root, "purge"))
    r2, *_ = apply_ok(hh2, decision_id="HK-DEC-20270102-8302", execution_id="EXEC-20270102-8303")
    assert r2.returncode == 0
    args, _ = rollback_cmd(hh2, execution_id="EXEC-20270102-8303")
    args += ["--purge-evidence", "--evidence-token", "PURGE-EVIDENCE-IAAS-ENV-BOUNDARY-01"]
    rp = hh2.run(args, who="opc")
    assert rp.returncode == 2 and "E_PURGE_NOT_ALLOWED" in rp.stderr, (rp.returncode, rp.stderr[-200:])
    assert os.path.isdir(hh2.evidence)
    # (c) final apply report install failure triggers rollback (not ignored)
    hh3 = Env(os.path.join(h.root, "reportfail"))
    hh3.remove_audit_identity()
    key, doc, p, s, rev = make_decision_files(hh3, decision_id="HK-DEC-20270102-8304")
    r3 = hh3.run(apply_args(hh3, key, p, s, rev, execution_id="EXEC-20270102-8305"), who="opc",
                 env={"TEST_FAKE_INSTALL_FAIL_MATCH": "apply-report"})
    assert r3.returncode == 24 and "rollback" in r3.stderr.lower(), (r3.returncode, r3.stderr[-400:])
    rep3 = json.load(open(os.path.join(hh3.prestate, "rollback-report-EXEC-20270102-8305.json"), encoding="utf-8"))
    assert rep3["rollback_status"] == "ROLLBACK_VERIFIED", rep3["rollback_status"]
    assert not os.path.exists(os.path.join(hh3.host, "srv", "iaas"))
    return "unexpected content preserved rc32; --purge-evidence refused rc2; apply-report install failure => rollback rc24 VERIFIED"


def dart_unaffected_gate_denies_success(h):
    for label, env in (("unit", {"TEST_FAKE_SYSTEMCTL_DOWN": "dart-monitor"}),
                       ("pg", {"TEST_FAKE_SS_MISSING": "5432"})):
        hh = Env(os.path.join(h.root, label))
        hh.remove_audit_identity()
        key, doc, p, s, rev = make_decision_files(hh, decision_id="HK-DEC-20270102-8400")
        r = hh.run(apply_args(hh, key, p, s, rev, execution_id="EXEC-20270102-8401"), who="opc", env=env)
        assert r.returncode == 28 and "E_UNAFFECTED_UNVERIFIED" in r.stderr, (label, r.returncode, r.stderr[-300:])
        assert "APPLY_STATE=APPLIED" in r.stdout and "DART_UNAFFECTED_VERIFIED=false" in r.stdout
        assert "BOUNDARY_ACCEPTED=false" in r.stdout
        rep = json.load(open(os.path.join(hh.prestate, "apply-report-EXEC-20270102-8401.json"), encoding="utf-8"))
        assert rep["dart_unaffected_verified"] is False and rep["boundary_accepted"] is False
        assert rep["apply_state"] == "APPLIED"
    return "DART unaffected gate failure (unit down / postgres missing) => rc28, APPLY_STATE=APPLIED but DART_UNAFFECTED_VERIFIED=false, no overall success"


TESTS = [
    ("prefix_r1_01_opc_consume_and_rollback_manifest_contract", prefix_r1_01_opc_consume_and_rollback_manifest_contract),
    ("prefix_r1_02_signed_string_only_and_null_limits", prefix_r1_02_signed_string_only_and_null_limits),
    ("prefix_r1_03_archive_failure_deletes_originals", prefix_r1_03_archive_failure_deletes_originals),
    ("prefix_r1_04_timeout_counted_as_policy_pass", prefix_r1_04_timeout_counted_as_policy_pass),
    ("consume_requires_root_and_root_owned_ledger", consume_requires_root_and_root_owned_ledger),
    ("apply_consumes_via_sudo_and_reads_back", apply_consumes_via_sudo_and_reads_back),
    ("apply_readback_mismatch_fails_closed", apply_readback_mismatch_fails_closed),
    ("rollback_reads_root_only_manifest_via_sudo", rollback_reads_root_only_manifest_via_sudo),
    ("consumption_ledger_path_fixed_and_profile_separated", consumption_ledger_path_fixed_and_profile_separated),
    ("measured_artifact_tamper_rejected_before_consume", measured_artifact_tamper_rejected_before_consume),
    ("measured_host_identity_rejected", measured_host_identity_rejected),
    ("execution_limits_rejected_by_verifier", execution_limits_rejected_by_verifier),
    ("approved_hosts_must_contain_target_host", approved_hosts_must_contain_target_host),
    ("execution_limits_enforced_elapsed", execution_limits_enforced_elapsed),
    ("execution_limits_enforced_output_and_temp", execution_limits_enforced_output_and_temp),
    ("archive_copy_failure_preserves_originals", archive_copy_failure_preserves_originals),
    ("archive_partial_and_checksum_mismatch_preserve_originals", archive_partial_and_checksum_mismatch_preserve_originals),
    ("archive_sync_chown_disk_failures_preserve_originals", archive_sync_chown_disk_failures_preserve_originals),
    ("manifest_binding_and_resource_identity_enforced", manifest_binding_and_resource_identity_enforced),
    ("unexpected_content_and_purge_and_report_failures", unexpected_content_and_purge_and_report_failures),
    ("dart_unaffected_gate_denies_success", dart_unaffected_gate_denies_success),
]
