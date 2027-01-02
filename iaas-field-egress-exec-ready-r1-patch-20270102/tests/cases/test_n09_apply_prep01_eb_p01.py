#!/usr/bin/env python3
"""APPLY-PREP-01 (EB-P01): protected prestate access for auto-rollback and
output-volume measurement; manifest-update uncertainty; hard wall-clock cap.

Pre-fix counterexamples reproduce the R1-PATCH-01 (993bbce9) code paths:
  * rollback_on_failure `[[ ! -f "$MANIFEST" ]]` as the unprivileged opc
    caller cannot see a root-only prestate manifest and reports "no mutation
    performed";
  * output_bytes() silently converted an unreadable protected file to 0 bytes.
Post-fix tests prove the protected paths are probed/measured through `sudo
-n` with explicit ABSENT / ACCESS_DENIED / ERROR / MEASUREMENT_ERROR
classification and fail-closed behaviour.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import time

from harness import SCRIPTS, Env, DEFAULT_CASE, TEST_COMMIT, TEST_MANIFEST_SHA, DEFAULT_LIMITS

APPLY = os.path.join(SCRIPTS, "apply-option-b.sh")
ROLLBACK = os.path.join(SCRIPTS, "rollback.sh")
NOW = "2027-01-02T00:30:00+00:00"


def make_decision_files(h, decision_id="HK-DEC-20270102-9500", limits=None, key=None, **kw):
    key = key or h.gen_key()
    doc = h.make_decision(decision_id=decision_id, limits=limits, **kw)
    p, s = h.sign_decision(key, doc)
    rev = h.make_revocation_ledger(os.path.join(h.root, "revocations"))
    return key, doc, p, s, rev


def apply_args(h, key, p, s, rev, execution_id="EXEC-20270102-9501", execute=True, extra=None):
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


def do_apply(h, decision_id="HK-DEC-20270102-9500", execution_id="EXEC-20270102-9501", limits=None, env=None, remove_identity=True):
    if remove_identity:
        h.remove_audit_identity()
    key, doc, p, s, rev = make_decision_files(h, decision_id=decision_id, limits=limits)
    r = h.run(apply_args(h, key, p, s, rev, execution_id=execution_id), who="opc", env=env)
    return r, key, p, s, rev


def prestate_path(h, execution_id="EXEC-20270102-9501"):
    return os.path.join(h.prestate, "prestate-%s.json" % execution_id)


def report_path(h, execution_id="EXEC-20270102-9501"):
    return os.path.join(h.prestate, "apply-report-%s.json" % execution_id)


def rollback_report_path(h, execution_id="EXEC-20270102-9501"):
    return os.path.join(h.prestate, "rollback-report-%s.json" % execution_id)


def stdout_value(text, key):
    for line in text.splitlines():
        if line.startswith(key + "="):
            return line.split("=", 1)[1].strip()
    return None


# ===========================================================================
# PRE-FIX COUNTEREXAMPLES (R1-PATCH-01 code paths)
# ===========================================================================
def prefix_eb_p01_manifest_blind_no_mutation_and_zero_measurement(h):
    # A root-only prestate tree (0700) with the manifest inside is invisible
    # to the unprivileged caller: the R1-PATCH-01 rollback_on_failure used
    # `[[ ! -f "$MANIFEST" ]]` and declared "no mutation performed".
    root = os.path.join(h.root, "counterexample")
    prestate = os.path.join(root, "prestate")
    os.makedirs(prestate)
    manifest = os.path.join(prestate, "prestate-EXEC-1.json")
    with open(manifest, "w", encoding="utf-8") as fh:
        fh.write(json.dumps({"schema": "iaas.env_boundary.prestate_manifest.1"}) + "\n")
    size = os.path.getsize(manifest)
    assert size > 0
    os.chmod(prestate, 0o000)
    try:
        # the manifest truly exists (root sees it), the unprivileged caller does not
        env = h.base_env("opc")
        old_check = subprocess.run(["bash", "-c", 'if [[ ! -f "$1" ]]; then echo NO_MUTATION_BRANCH; else echo FOUND; fi', "_", manifest],
                                   capture_output=True, text=True, env=env)
        assert old_check.returncode == 0
        assert old_check.stdout.strip() == "NO_MUTATION_BRANCH", old_check.stdout
        # R1-PATCH-01 output_bytes(): OSError -> skipped -> total 0
        old_measure = subprocess.run(
            ["python3", "-c",
             "import os,sys\nn=0\nfor p in sys.argv[1:]:\n    try: n+=os.path.getsize(p)\n    except OSError: pass\nprint(n)",
             manifest], capture_output=True, text=True, env=env)
        assert old_measure.stdout.strip() == "0", old_measure.stdout
    finally:
        os.chmod(prestate, 0o700)
    assert os.path.getsize(manifest) == size, "manifest was present the whole time"
    return "R1-PATCH-01 counterexample reproduced: unprivileged `[[ -f manifest ]]` in a 0700 prestate dir is false (=> 'no mutation performed') and output_bytes() yields 0 for the unreadable protected file"


# ===========================================================================
# POST-FIX: output accounting
# ===========================================================================
def output_accounting_is_root_measured_and_self_inclusive(h):
    r, *_ = do_apply(h)
    assert r.returncode == 0, (r.stdout[-500:], r.stderr[-1000:])
    mp = prestate_path(h)
    rp = report_path(h)
    msize = os.path.getsize(mp)
    rsize = os.path.getsize(rp)
    total = msize + rsize
    rep = json.load(open(rp, encoding="utf-8"))
    assert rep["enforcement"]["output_bytes_used"] == total, (rep["enforcement"]["output_bytes_used"], total)
    acc = rep["output_bytes_accounting"]
    assert acc["measurement_mode"] == "SUDO_ROOT_MEASURED_SELF_INCLUSIVE"
    assert acc["report_self_bytes"] == rsize, (acc["report_self_bytes"], rsize)
    assert acc["manifest_bytes_after_status"] == msize, (acc["manifest_bytes_after_status"], msize)
    assert acc["output_bytes_used"] == total
    assert acc["output_bytes_projected_final"] == total
    assert stdout_value(r.stdout, "OUTPUT_BYTES_PROJECTED_FINAL") == str(total)
    assert stdout_value(r.stdout, "OUTPUT_BYTES_FINAL_MEASURED") == str(total)
    return "success: output_bytes_used == manifest+report bytes (self-inclusive), projected final == post-install measured == %d" % total


def output_measurement_failure_before_mutation_refuses_success(h):
    h.remove_audit_identity()
    r, *_ = do_apply(h, env={"TEST_FAKE_SUDO_DENY_MATCH": "--iaas-output-measure"}, remove_identity=False)
    assert r.returncode == 27 and "E_EVIDENCE_MEASUREMENT" in r.stderr, (r.returncode, r.stderr[-600:])
    assert "MEASUREMENT_ERROR" in r.stderr
    assert "EXECUTION LIMIT EXCEEDED" not in r.stderr
    assert "APPLY_STATE=APPLIED" not in r.stdout
    assert not os.path.exists(h.evidence) or not os.listdir(h.evidence), "pre-mutation failure must clean prestate evidence"
    assert not os.path.exists(os.path.join(h.consume_dir, "HK-DEC-20270102-9500.consumed.json"))
    return "measurement failure (sudo denied) before mutation => rc27 E_EVIDENCE_MEASUREMENT, never treated as 0 bytes, zero changes, no consumption"


def output_measurement_failure_after_mutation_triggers_rollback(h):
    h.remove_audit_identity()
    r, *_ = do_apply(h, env={"TEST_FAKE_SUDO_DENY_MATCH": "--iaas-output-measure", "TEST_FAKE_ARM_ON_CMD": "useradd"},
                     remove_identity=False)
    assert r.returncode == 24, (r.returncode, r.stderr[-800:])
    assert "EVIDENCE MEASUREMENT FAILED" in r.stderr, r.stderr[-600:]
    rep = json.load(open(rollback_report_path(h), encoding="utf-8"))
    assert rep["rollback_status"] == "ROLLBACK_VERIFIED", rep["rollback_status"]
    assert "measurement" in rep["failure_reason"], rep["failure_reason"]
    assert "inet iaas_egress" not in h.read_fake_json("nft.json")["tables"]
    assert not os.path.exists(os.path.join(h.host, "srv", "iaas"))
    assert os.path.exists(os.path.join(h.consume_dir, "HK-DEC-20270102-9500.consumed.json")), "consumption must be preserved"
    return "measurement failure after mutation (armed at useradd) => rc24 rollback ROLLBACK_VERIFIED, failure_reason records measurement, resources removed, consumption preserved"


def final_output_limit_including_report_triggers_rollback(h):
    # deterministic size: run A with a 5-digit limit to observe the final
    # self-inclusive total F, then run B (equal-length root path) with F-1.
    ha = Env(os.path.join(h.root, "a"))
    lim_a = dict(DEFAULT_LIMITS, max_output_volume_bytes=99999)
    ra, *_ = do_apply(ha, decision_id="HK-DEC-20270102-9600", execution_id="EXEC-20270102-9601", limits=lim_a)
    assert ra.returncode == 0, (ra.stdout[-400:], ra.stderr[-800:])
    F = int(stdout_value(ra.stdout, "OUTPUT_BYTES_FINAL_MEASURED"))
    assert F < 99999, F
    lim_b = dict(DEFAULT_LIMITS, max_output_volume_bytes=F - 1)
    assert len(str(F - 1)) == len(str(99999)), "same digit width required for a deterministic size comparison"
    hb = Env(os.path.join(h.root, "b"))
    rb, *_ = do_apply(hb, decision_id="HK-DEC-20270102-9602", execution_id="EXEC-20270102-9601", limits=lim_b)
    assert rb.returncode == 24, (rb.returncode, rb.stderr[-800:])
    assert "max_output_volume_bytes" in rb.stderr and "projected_final" in rb.stderr, rb.stderr[-600:]
    rep = json.load(open(rollback_report_path(hb, "EXEC-20270102-9601"), encoding="utf-8"))
    assert rep["rollback_status"] == "ROLLBACK_VERIFIED", rep["rollback_status"]
    assert "max_output_volume_bytes" in rep["failure_reason"]
    assert not os.path.exists(os.path.join(hb.host, "srv", "iaas"))
    assert os.path.exists(os.path.join(hb.consume_dir, "HK-DEC-20270102-9602.consumed.json"))
    return "final evidence limit F-1 (includes the final apply report; F=%d) => rc24 rollback VERIFIED, max_output_volume_bytes projected_final, resources removed" % F


# ===========================================================================
# POST-FIX: protected prestate auto-rollback / uncertainty
# ===========================================================================
def protected_prestate_auto_rollback_when_opc_blind(h):
    # After the initial manifest install the prestate dir is chmod 000 so the
    # unprivileged caller cannot see it (real OS ACL model); visudo then fails
    # and auto-rollback must still run via the privileged manifest check.
    h.remove_audit_identity()
    env = {"TEST_FAKE_INSTALL_PROTECT_MATCH": "prestate-", "TEST_FAKE_VISUDO_FAIL": "1"}
    r, *_ = do_apply(h, env=env, remove_identity=False)
    assert r.returncode == 24, (r.returncode, r.stderr[-900:])
    assert "no mutation performed" not in r.stderr, "must never report no-mutation when the protected manifest exists"
    assert "root-verified PRESENT" in r.stderr or "rollback rc=0" in r.stderr, r.stderr[-600:]
    rep = json.load(open(rollback_report_path(h), encoding="utf-8"))
    assert rep["rollback_status"] == "ROLLBACK_VERIFIED", rep["rollback_status"]
    assert "visudo" in rep["failure_reason"]
    assert not os.path.exists(os.path.join(h.host, "srv", "iaas"))
    assert not os.path.exists(os.path.join(h.host, "etc", "sudoers.d", "90-iaas-collector"))
    assert not any(k == "iaas-audit" for k in h.read_fake_json("users.json")["users"])
    assert os.path.exists(os.path.join(h.consume_dir, "HK-DEC-20270102-9500.consumed.json")), "consumption preserved"
    return "root-only prestate (dir 000, invisible to opc) + visudo failure => auto-rollback reads manifest via sudo, ROLLBACK_VERIFIED, no false no-mutation claim"


def unverifiable_manifest_state_is_uncertain_not_no_mutation(h):
    h.remove_audit_identity()
    # sudo manifest-state probe denied + visudo failure: rollback cannot trust
    # the manifest state => MUTATION_STATE_UNCERTAIN (rc29), never "no mutation".
    env = {"TEST_FAKE_SUDO_DENY_MATCH": "--iaas-manifest-state", "TEST_FAKE_VISUDO_FAIL": "1"}
    r, *_ = do_apply(h, env=env, remove_identity=False)
    assert r.returncode == 29, (r.returncode, r.stderr[-800:])
    for token in ("MUTATION_STATE_UNCERTAIN", "RECOVERY_REQUIRED", "AUTOMATIC_RETRY_FORBIDDEN"):
        assert token in r.stderr, (token, r.stderr[-500:])
    assert "no mutation performed" not in r.stderr
    assert "APPLY_STATE=APPLIED" not in r.stdout
    assert os.path.exists(os.path.join(h.consume_dir, "HK-DEC-20270102-9500.consumed.json")), "consumption preserved"
    assert not os.path.exists(rollback_report_path(h)), "no rollback-complete claim when the manifest cannot be verified"
    un = os.path.join(h.evidence, "state-uncertain-EXEC-20270102-9501.json")
    assert os.path.isfile(un), "uncertain state record must be persisted"
    ud = json.load(open(un, encoding="utf-8"))
    assert ud["state"] == "MUTATION_STATE_UNCERTAIN" and ud["automatic_rollback_attempted"] is False
    return "manifest state unverifiable => rc29 MUTATION_STATE_UNCERTAIN/RECOVERY_REQUIRED/AUTOMATIC_RETRY_FORBIDDEN, consumption preserved, never reported as no-change"


def manifest_update_failure_after_mutation_is_uncertain(h):
    h.remove_audit_identity()
    # arm the install failure after useradd: the user is created but its
    # manifest record cannot be persisted (stale manifest on disk).
    env = {"TEST_FAKE_INSTALL_FAIL_MATCH": "prestate-", "TEST_FAKE_ARM_ON_CMD": "useradd"}
    r, *_ = do_apply(h, env=env, remove_identity=False)
    assert r.returncode == 29, (r.returncode, r.stderr[-800:])
    for token in ("MUTATION_STATE_UNCERTAIN", "RECOVERY_REQUIRED", "AUTOMATIC_RETRY_FORBIDDEN"):
        assert token in r.stderr, (token, r.stderr[-400:])
    assert "no mutation performed" not in r.stderr
    assert "APPLY_STATE=APPLIED" not in r.stdout
    # the resource really exists while the on-disk manifest does not record it
    assert any(k == "iaas-audit" for k in h.read_fake_json("users.json")["users"])
    mp = prestate_path(h)
    m = json.load(open(mp, encoding="utf-8"))
    assert m["status"] == "APPLY_IN_PROGRESS"
    kinds = [e.get("kind") for e in m["created"]]
    assert "user" not in kinds, "stale manifest lacks the created user (uncertainty is real)"
    assert os.path.exists(os.path.join(h.consume_dir, "HK-DEC-20270102-9500.consumed.json"))
    assert not os.path.exists(rollback_report_path(h))
    return "manifest update failure after useradd => rc29 MUTATION_STATE_UNCERTAIN (stale manifest lacks user, consumption preserved, no auto retry/rollback claim)"


# ===========================================================================
# POST-FIX: rollback protected-path probing & hard wall-clock cap
# ===========================================================================
def rollback_protected_paths_invisible_to_opc(h):
    r, *_ = do_apply(h)
    assert r.returncode == 0, r.stderr[-600:]
    # a runtime artifact in the run dir so the archive path is exercised too
    h.write_file(os.path.join(h.run_root, "run-demo", "run-meta.json"), '{"run":"demo"}\n', "iaas-audit", "iaas-audit", "600")
    h.set_owner(os.path.join(h.run_root, "run-demo"), "iaas-audit", "iaas-audit", "700")
    sudoers_dir = os.path.join(h.host, "etc", "sudoers.d")
    sudoers_file = os.path.join(sudoers_dir, "90-iaas-collector")
    # make protected trees invisible to the unprivileged caller (real chmod)
    os.chmod(h.evidence, 0o000)
    os.chmod(sudoers_dir, 0o000)
    # unprivileged bash cannot see them; the privileged probe can
    probe = subprocess.run(["bash", "-c", 'if [[ -e "$1" ]]; then echo VISIBLE; else echo BLIND; fi', "_", sudoers_file],
                           capture_output=True, text=True, env=h.base_env("opc"))
    assert probe.stdout.strip() == "BLIND", probe.stdout
    rep_path = os.path.join(h.root, "rb-protected.json")
    rb = h.run(["bash", ROLLBACK, "--execute", "--confirm-token", "ROLLBACK-IAAS-ENV-BOUNDARY-01",
                "--mode", "option-b", "--prestate-manifest", prestate_path(h),
                "--grace-seconds", "1", "--report", rep_path], who="opc")
    os.chmod(sudoers_dir, 0o750)
    os.chmod(h.evidence, 0o700)
    assert rb.returncode == 0, (rb.stdout[-500:], rb.stderr[-800:])
    rep = json.load(open(rep_path, encoding="utf-8"))
    assert rep["rollback_status"] == "ROLLBACK_VERIFIED", rep["rollback_status"]
    ck = {c["check"]: c for c in rep["checks"]}
    assert ck["sudoers_absent"]["ok"] is True and ck["protected_probe_complete"]["ok"] is True
    assert not os.path.exists(sudoers_file), "sudoers must be removed even though its parent was invisible to opc"
    assert not os.path.exists(os.path.join(h.host, "srv", "iaas"))
    assert not os.path.exists(os.path.join(h.host, "etc", "iaas"))
    assert "inet iaas_egress" not in h.read_fake_json("nft.json")["tables"]
    assert os.path.exists(os.path.join(h.consume_dir, "HK-DEC-20270102-9500.consumed.json"))
    arch = os.path.join(h.evidence, "rollback-archive")
    found = []
    for root, _d, files in os.walk(arch):
        found += files
    assert any(f.endswith("run-meta.json") for f in found), found
    return "protected trees (evidence 0700, sudoers.d) invisible to opc => rollback probes via sudo, removes sudoers/srv/etc, archives run artifact, ROLLBACK_VERIFIED"


def watchdog_enforces_wall_clock_on_blocked_step(h):
    h.remove_audit_identity()
    limits = dict(DEFAULT_LIMITS, max_elapsed_seconds=10)
    t0 = time.time()
    r, *_ = do_apply(h, limits=limits, env={"TEST_FAKE_NFT_SLEEP": "30"}, remove_identity=False)
    elapsed = time.time() - t0
    assert elapsed < 25, "wall-clock limit was not enforced while the step blocked (elapsed %.1fs)" % elapsed
    assert r.returncode == 24, (r.returncode, r.stderr[-800:])
    assert "max_elapsed_seconds" in r.stderr, r.stderr[-600:]
    rep = json.load(open(rollback_report_path(h), encoding="utf-8"))
    assert rep["rollback_status"] == "ROLLBACK_VERIFIED", rep["rollback_status"]
    assert "max_elapsed_seconds" in rep["failure_reason"], rep["failure_reason"]
    assert "inet iaas_egress" not in h.read_fake_json("nft.json")["tables"]
    assert not os.path.exists(os.path.join(h.host, "srv", "iaas"))
    return ("blocked 30s nft step under max_elapsed_seconds=10 => watchdog terminates the step, rc24 rollback VERIFIED; whole-test wall-clock %.1fs (includes key generation/fixture + 10s deadline + termination grace + recovery; per-phase timestamps recorded in the rollback report timing block)" % elapsed)


TESTS = [
    ("prefix_eb_p01_manifest_blind_no_mutation_and_zero_measurement", prefix_eb_p01_manifest_blind_no_mutation_and_zero_measurement),
    ("output_accounting_is_root_measured_and_self_inclusive", output_accounting_is_root_measured_and_self_inclusive),
    ("output_measurement_failure_before_mutation_refuses_success", output_measurement_failure_before_mutation_refuses_success),
    ("output_measurement_failure_after_mutation_triggers_rollback", output_measurement_failure_after_mutation_triggers_rollback),
    ("final_output_limit_including_report_triggers_rollback", final_output_limit_including_report_triggers_rollback),
    ("protected_prestate_auto_rollback_when_opc_blind", protected_prestate_auto_rollback_when_opc_blind),
    ("unverifiable_manifest_state_is_uncertain_not_no_mutation", unverifiable_manifest_state_is_uncertain_not_no_mutation),
    ("manifest_update_failure_after_mutation_is_uncertain", manifest_update_failure_after_mutation_is_uncertain),
    ("rollback_protected_paths_invisible_to_opc", rollback_protected_paths_invisible_to_opc),
    ("watchdog_enforces_wall_clock_on_blocked_step", watchdog_enforces_wall_clock_on_blocked_step),
]
