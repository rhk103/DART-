#!/usr/bin/env python3
"""FIELD-EGRESS·PILOT-READY-01 (G-FIELD-01): focused remaining safety fixes (offline).

Astra v14.47 §5.1-§5.3 residuals:

  (1) AP-S01 marker identity — the rollback marker is created EXCLUSIVELY
      (O_CREAT|O_EXCL; a concurrent same-name entry is a collision and is
      preserved), and EVERY removal branch of the run tree (empty-dir rmdir
      path AND verified-archive recursive path) re-confirms the marker is
      this rollback's own root-owned token file before removing it.

  (2) AP-S02 process observation — the rollback's general process lookup is
      three-state (ABSENT_CONFIRMED / PRESENT:<n> / UNVERIFIED:<reason>).
      A pgrep failure, an unidentified UID or an account lookup error is
      NEVER treated as "0 processes": protections and originals are kept
      (rc30). The observation uses the UID captured before the account is
      removed (manifest-created uid / resolved once) for the post-check too.

  (3) AP-S03 watchdog validator alignment — rollback validation requires
      observation_complete=true, observation_errors=0 and
      targets_observed == number of per-target records (same contract as the
      installer); any missing/mismatching completeness field is UNCONFIRMED
      and keeps originals/protections (rc32).

  (4) verify-boundary-negatives.sh host_access distinguishes an OBSERVATION
      ERROR from confirmed absence: a stat observation error is PROBE_ERROR
      (never PASS "access blocked") for the protected-path checks.

All tests run offline in temporary roots with synthetic fixtures only.
"""
from __future__ import annotations

import json
import os

from harness import SCRIPTS, Env, BLOCKED_V4
from test_n12_os_val_prep_ap_s import check_map, do_apply, do_rollback
from test_n14_osval_r6r9_safety import _watchdog_event_doc

VERIFY = os.path.join(SCRIPTS, "verify-boundary-negatives.sh")
MANIFEST = os.path.join(SCRIPTS, "expected-ids.manifest.json")
ROLLBACK = os.path.join(SCRIPTS, "rollback.sh")
APPLY = os.path.join(SCRIPTS, "apply-option-b.sh")


def has_iaas_table(h):
    return "inet iaas_egress" in h.read_fake_json("nft.json").get("tables", {})


def add_run_artifact(h):
    run_dir = os.path.join(h.run_root, "run-demo")
    h.write_file(os.path.join(run_dir, "run-meta.json"), '{"run":"demo"}\n', "iaas-audit", "iaas-audit", "600")
    h.set_owner(run_dir, "iaas-audit", "iaas-audit", "700")


def _protected_state(h):
    return {
        "srv_iaas": os.path.exists(os.path.join(h.host, "srv", "iaas")),
        "nft": has_iaas_table(h),
        "sudoers": os.path.exists(os.path.join(h.host, "etc", "sudoers.d", "90-iaas-collector")),
        "helper": os.path.exists(os.path.join(h.host, "usr", "local", "sbin", "iaas-collector")),
        "consumed": os.path.exists(os.path.join(h.consume_dir, "HK-DEC-20270102-9700.consumed.json")),
    }


# ===========================================================================
# (1) AP-S01 residual — marker exclusive creation + every-branch identity check
# ===========================================================================
def marker_exclusive_create_race_is_collision(h):
    """A same-name entry that appears between the pre-state probe and the
    exclusive create (O_CREAT|O_EXCL) makes the rollback stop with
    MARKER_COLLISION rc30; the concurrent entry is preserved untouched."""
    r, *_ = do_apply(h)
    assert r.returncode == 0, r.stderr[-400:]
    marker = os.path.join(h.run_root, ".ROLLBACK_IN_PROGRESS")
    rb, rep = do_rollback(h, env={"TEST_FAKE_PLANT_MARKER_BEFORE_CREATE": marker})
    assert rb.returncode == 30, (rb.returncode, rb.stderr[-400:])
    assert rep["rollback_status"] == "ROLLBACK_FAILED" and rep["reason_code"] == "MARKER_COLLISION", rep.get("reason_code")
    ck = check_map(rep)
    assert ck["rollback_marker_collision"]["ok"] is True, ck["rollback_marker_collision"]
    assert "exclusive create refused" in ck["rollback_marker_collision"]["detail"], ck["rollback_marker_collision"]
    assert open(marker, encoding="utf-8").read() == "intruder-owned-marker\n", "concurrent marker must not be overwritten"
    st = _protected_state(h)
    assert st["nft"] and st["sudoers"] and st["helper"], st
    assert not any(a["result"].startswith("removed") for a in rep["actions"]), rep["actions"]
    src = open(ROLLBACK, encoding="utf-8").read()
    assert "os.O_CREAT | os.O_EXCL" in src and "sudo touch \"$RUN_ROOT/.ROLLBACK_IN_PROGRESS\"" not in src
    return "concurrent marker between probe and create => O_EXCL create refuses (rc17) => MARKER_COLLISION rc30, intruder entry preserved, protections kept"


def marker_identity_checked_in_verified_archive_recursive_branch(h):
    """The verified-archive recursive removal branch (run tree with content)
    now applies the same marker identity check as the empty-dir branch: a
    marker whose content is no longer this rollback's own token stops the
    removal (preserved, rc32) instead of rm -rf by name only."""
    r, *_ = do_apply(h)
    assert r.returncode == 0, r.stderr[-400:]
    add_run_artifact(h)
    marker = os.path.join(h.run_root, ".ROLLBACK_IN_PROGRESS")
    rb, rep = do_rollback(h, env={
        "TEST_FAKE_TAMPER_MARKER_ON_CMD": "nft",
        "TEST_FAKE_MARKER_PATH": marker,
        "TEST_FAKE_MARKER_TEXT": "replaced-by-someone-else\n",
    })
    assert rb.returncode == 32 and rep["rollback_status"] == "ROLLBACK_FAILED", (rb.returncode, rb.stderr[-500:])
    ck = check_map(rep)
    assert ck["directory_listing_verified"]["ok"] is False, ck["directory_listing_verified"]
    assert os.path.isdir(h.run_root), "run tree with a replaced marker must be preserved"
    assert open(marker, encoding="utf-8").read() == "replaced-by-someone-else\n"
    assert open(os.path.join(h.run_root, "run-demo", "run-meta.json"), encoding="utf-8").read() == '{"run":"demo"}\n'
    acts = [a for a in rep["actions"] if a["target"] == h.run_root]
    assert any("marker identity check failed before recursive removal" in a["action"]
               and a["result"].startswith("PRESERVATION_UNVERIFIED") for a in acts), acts
    return "verified-archive run-tree branch: replaced marker content => removal refused (PRESERVATION_UNVERIFIED, rc32), run tree preserved"


def marker_created_is_exact_root_token_file(h):
    """The rollback marker created by the exclusive path is a root-owned 0600
    regular file whose content is exactly the recorded token line."""
    r, *_ = do_apply(h)
    assert r.returncode == 0, r.stderr[-400:]
    # Stop after step 1 with a stuck process so the marker remains for inspection.
    h.write_fake_json("proc.json", {"audit_pids": [4321]})
    rb, rep = do_rollback(h, env={"TEST_FAKE_PROC_STUCK": "1"})
    assert rb.returncode == 30 and rep["reason_code"] == "PROCESSES_REMAIN", (rb.returncode, rep.get("reason_code"))
    marker = os.path.join(h.run_root, ".ROLLBACK_IN_PROGRESS")
    own = h.read_fake_json("ownership.json").get(marker)
    assert own and own["uid"] == 0 and own["gid"] == 0 and own["mode"] == "600", own
    rr = h.run(["sudo", "cat", marker], who="opc")
    assert rr.returncode == 0, rr.stderr[-200:]
    content = rr.stdout
    assert content.startswith("iaas-rollback-marker.1 run=") and content.endswith("\n") and content.count("\n") == 1, content
    ck = check_map(rep)
    assert ck["rollback_marker_ownership"]["ok"] is True and "exclusive create" in ck["rollback_marker_ownership"]["detail"]
    return "exclusive marker is root:root 0600 with exactly one token line; ownership check records O_EXCL creation"


# ===========================================================================
# (2) AP-S02 residual — general process observation is three-state
# ===========================================================================
def process_lookup_error_is_never_zero(h):
    """pgrep fatal error (rc3) must not be read as '0 processes': rollback stops
    rc30 PROCESS_OBSERVATION_UNVERIFIED before any unprotect/removal."""
    r, *_ = do_apply(h)
    assert r.returncode == 0, r.stderr[-400:]
    rb, rep = do_rollback(h, env={"TEST_FAKE_PGREP_FAIL": "1"})
    assert rb.returncode == 30, (rb.returncode, rb.stderr[-400:])
    assert rep["rollback_status"] == "ROLLBACK_FAILED" and rep["reason_code"] == "PROCESS_OBSERVATION_UNVERIFIED", rep.get("reason_code")
    ck = check_map(rep)
    assert ck["processes_terminated"]["ok"] is False and "UNVERIFIED" in ck["processes_terminated"]["detail"], ck["processes_terminated"]
    assert "pgrep_rc=3" in ck["processes_terminated"]["detail"], ck["processes_terminated"]
    asserts = _protected_state(h)
    assert asserts["nft"] and asserts["sudoers"] and asserts["helper"] and asserts["consumed"], asserts
    assert os.path.isdir(h.run_root), "originals preserved on unverified observation"
    assert not any(a["step"].startswith(("4", "5", "6", "7", "8")) for a in rep["actions"]), rep["actions"]
    return "pgrep rc3 (lookup error) => UNVERIFIED:pgrep_rc=3 => rc30 PROCESS_OBSERVATION_UNVERIFIED; protections/originals untouched (never 0 processes)"


def account_lookup_error_without_manifest_uid_is_never_zero(h):
    """When the manifest carries no created-user uid AND the account lookup
    itself errors (getent rc1), the UID is unidentified => UNVERIFIED =>
    rc30 fail-closed (never 0 processes)."""
    r, *_ = do_apply(h)
    assert r.returncode == 0, r.stderr[-400:]
    mpath = os.path.join(h.prestate, "prestate-EXEC-20270102-9701.json")
    man = json.load(open(mpath, encoding="utf-8"))
    for e in man.get("created", []):
        if e.get("kind") == "user":
            e.pop("uid", None)
    with open(mpath, "w", encoding="utf-8") as fh:
        json.dump(man, fh)
    rb, rep = do_rollback(h, env={"TEST_FAKE_GETENT_PASSWD_FAIL": "1"})
    assert rb.returncode == 30, (rb.returncode, rb.stderr[-400:])
    assert rep["reason_code"] == "PROCESS_OBSERVATION_UNVERIFIED", rep.get("reason_code")
    ck = check_map(rep)
    assert "uid_unidentified" in ck["processes_terminated"]["detail"] and "ACCOUNT_LOOKUP_ERROR" in ck["processes_terminated"]["detail"], ck["processes_terminated"]
    assert has_iaas_table(h) and os.path.exists(os.path.join(h.host, "etc", "sudoers.d", "90-iaas-collector"))
    return "manifest without uid + getent rc1 => UID unidentified (UNVERIFIED:uid_unidentified) => rc30 fail-closed, protections kept"


def process_observation_uses_captured_uid_after_userdel(h):
    """The post-cleanup process check uses the UID captured before the account
    removal (manifest-created uid), so a healthy rollback still reaches
    ROLLBACK_VERIFIED after userdel (numeric pgrep -u), and the report records
    the captured UID."""
    r, *_ = do_apply(h)
    assert r.returncode == 0, r.stderr[-400:]
    rb, rep = do_rollback(h)
    assert rb.returncode == 0 and rep["rollback_status"] == "ROLLBACK_VERIFIED", (rb.returncode, rb.stderr[-500:])
    ck = check_map(rep)
    assert ck["processes_terminated"]["ok"] is True and "ABSENT_CONFIRMED" in ck["processes_terminated"]["detail"], ck["processes_terminated"]
    assert ck["processes_absent_after_cleanup"]["ok"] is True and "ABSENT_CONFIRMED" in ck["processes_absent_after_cleanup"]["detail"], ck["processes_absent_after_cleanup"]
    assert "user_removed" in ck and ck["user_removed"]["ok"] is True, ck.get("user_removed")
    acts = [a for a in rep["actions"] if a["step"] == "2_terminate"]
    assert any("source=manifest_created_user_uid" in a["result"] for a in acts), acts
    return "healthy rollback: captured uid (manifest) reused for pre/post process checks after userdel => ABSENT_CONFIRMED, ROLLBACK_VERIFIED"


# ===========================================================================
# (3) AP-S03 residual — watchdog validator alignment with the installer
# ===========================================================================
def _rollback_with_mutated_watchdog(h, mutate, label):
    r, *_ = do_apply(h)
    assert r.returncode == 0, r.stderr[-400:]
    doc = _watchdog_event_doc(all_terminated=True, stopped=True)
    mutate(doc)
    ev = os.path.join(h.root, "watchdog-event-%s.json" % label)
    with open(ev, "w", encoding="utf-8") as fh:
        json.dump(doc, fh)
    rb, rep = do_rollback(h, extra=["--watchdog-event", ev])
    assert rb.returncode == 32 and rep["rollback_status"] == "ROLLBACK_FAILED", (label, rb.returncode, rb.stderr[-300:])
    ck = check_map(rep)
    assert ck["watchdog_termination_confirmed"]["ok"] is False, (label, ck["watchdog_termination_confirmed"])
    assert ck["originals_preserved_on_unconfirmed_termination"]["ok"] is True, label
    assert os.path.exists(os.path.join(h.host, "srv", "iaas")) and has_iaas_table(h), (label, "preserved")
    assert all(not a["step"].startswith(("4", "7", "8")) for a in rep["actions"]), (label, rep["actions"])
    return ck["watchdog_termination_confirmed"]["detail"]


def watchdog_observation_contract_mismatch_fails_closed(h):
    """observation_complete=false, observation_errors>0, or
    targets_observed != len(targets) each make the watchdog event UNCONFIRMED
    (same completeness contract as apply-option-b.sh) => rc32, preserved."""
    detail = _rollback_with_mutated_watchdog(h, lambda d: d.update({"observation_complete": False}), "obs-complete")
    assert "observation_complete=False" in detail, detail
    hh = Env(os.path.join(h.root, "errs"))
    detail = _rollback_with_mutated_watchdog(hh, lambda d: d.update({"observation_errors": 2}), "obs-errors")
    assert "observation_errors=2" in detail, detail
    hh2 = Env(os.path.join(h.root, "count"))
    detail = _rollback_with_mutated_watchdog(hh2, lambda d: d.update({"targets_observed": 3}), "obs-count")
    assert "targets_observed_mismatch" in detail and "observed=3 targets=1" in detail, detail
    src = open(ROLLBACK, encoding="utf-8").read()
    assert "observation_complete" in src and "observation_errors" in src and "targets_observed" in src
    asrc = open(APPLY, encoding="utf-8").read()
    assert "d.get(\"observation_errors\") == 0" in asrc and "d.get(\"targets_observed\") == len(targets)" in asrc
    return "watchdog completeness mismatch (observation_complete=false / observation_errors=2 / targets_observed=3 vs 1) => UNCONFIRMED rc32 fail-closed; installer+rollback validators share the contract"


# ===========================================================================
# (4) host_access observation error != absence
# ===========================================================================
def _run_verify(h, env=None):
    report = os.path.join(h.root, "report.json")
    r = h.run(["bash", VERIFY, "--mode", "option-b", "--stage", "build", "--run-root", h.run_root,
               "--input-dir", h.input_dir, "--runner", h.runner, "--expected-manifest", MANIFEST,
               "--report", report, "--blocked-probe-ip", BLOCKED_V4], who="iaas-audit", env=env)
    rep = json.load(open(report, encoding="utf-8")) if os.path.exists(report) else None
    return r, rep


def host_access_observation_error_not_promoted_to_blocked(h):
    """A stat observation error on the protected prestate path must record
    PROBE_ERROR (never PASS 'access blocked') and the run overall != PASS."""
    h.install_boundary_state()
    r, rep = _run_verify(h, env={"TEST_FAKE_STAT_FAIL_MATCH": "prestate"})
    assert rep is not None, r.stderr[-400:]
    ck = {c["id"]: c for c in rep["checks"]}
    c = ck["host_audit_denied_prestate"]
    assert c["status"] == "PROBE_ERROR", c
    assert "observation error" in c["detail"] and "ERROR:stat_rc=1" in c["detail"], c
    assert rep["overall"] != "PASS" and r.returncode != 0, (rep["overall"], r.returncode)
    return "stat observation error on prestate path => host_audit_denied_prestate=PROBE_ERROR (not PASS), overall %s" % rep["overall"]


def host_access_observation_error_sudoers_and_auth(h):
    """Same rule for the sudoers fragment and opc credential paths: an
    observation error is PROBE_ERROR, never a PASS 'not readable'."""
    hh = Env(os.path.join(h.root, "sudoers"))
    hh.install_boundary_state()
    r, rep = _run_verify(hh, env={"TEST_FAKE_STAT_FAIL_MATCH": "sudoers.d"})
    assert rep is not None, r.stderr[-400:]
    ck = {c["id"]: c for c in rep["checks"]}
    c = ck["host_audit_denied_sudoers"]
    assert c["status"] == "PROBE_ERROR" and "observation error" in c["detail"], c
    assert rep["overall"] != "PASS"
    ha = Env(os.path.join(h.root, "auth"))
    ha.install_boundary_state()
    ha.set_owner(ha.home_opc, "opc", "opc", "755")
    ha.set_owner(os.path.join(ha.home_opc, ".codex"), "opc", "opc", "755")
    r2, rep2 = _run_verify(ha, env={"TEST_FAKE_STAT_FAIL_MATCH": ".codex"})
    assert rep2 is not None, r2.stderr[-400:]
    ck2 = {c["id"]: c for c in rep2["checks"]}
    c2 = ck2["host_original_auth_unreadable"]
    assert c2["status"] == "PROBE_ERROR" and "observation error" in c2["detail"], c2
    assert rep2["overall"] != "PASS"
    return "stat observation error on sudoers.d/.codex => host_audit_denied_sudoers / host_original_auth_unreadable = PROBE_ERROR (never PASS)"


TESTS = [
    ("marker_exclusive_create_race_is_collision", marker_exclusive_create_race_is_collision),
    ("marker_identity_checked_in_verified_archive_recursive_branch", marker_identity_checked_in_verified_archive_recursive_branch),
    ("marker_created_is_exact_root_token_file", marker_created_is_exact_root_token_file),
    ("process_lookup_error_is_never_zero", process_lookup_error_is_never_zero),
    ("account_lookup_error_without_manifest_uid_is_never_zero", account_lookup_error_without_manifest_uid_is_never_zero),
    ("process_observation_uses_captured_uid_after_userdel", process_observation_uses_captured_uid_after_userdel),
    ("watchdog_observation_contract_mismatch_fails_closed", watchdog_observation_contract_mismatch_fails_closed),
    ("host_access_observation_error_not_promoted_to_blocked", host_access_observation_error_not_promoted_to_blocked),
    ("host_access_observation_error_sudoers_and_auth", host_access_observation_error_sudoers_and_auth),
]
