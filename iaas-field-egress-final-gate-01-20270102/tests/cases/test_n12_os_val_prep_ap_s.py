#!/usr/bin/env python3
"""OS-VAL-PREP-01 (AP-S01 / AP-S03): focused offline tests.

AP-S01 (Critical): rollback directory traversal/listing errors are never
swallowed or treated as an empty/complete listing; recursive removal of an
unarchived original tree is blocked; archive failure reporting separates
ORIGINAL_PATH_PRESENT from ORIGINAL_CONTENT_VERIFIED / PRESERVATION_UNVERIFIED.

AP-S03 (High): watchdog triggers at the exact execution deadline, records
apply_started / deadline / watchdog_triggered / mutation_stopped / rollback
timestamps separately, proves blocked child termination (PID gone or zombie),
and fails closed when termination is unconfirmed. The archived APPLY-PREP-01
report claimed "10.3s" while the raw test log recorded 19.05s; the new test
measures each phase explicitly and reconciles the whole-test wall clock.

Every test runs offline in its own temporary root with synthetic fixtures and
ephemeral Ed25519 keys (deleted at the end of the run).
"""
from __future__ import annotations

import json
import os
import shutil
import stat as statmod
import subprocess
import time

from harness import SCRIPTS, Env, DEFAULT_CASE, TEST_COMMIT, TEST_MANIFEST_SHA, DEFAULT_LIMITS

APPLY = os.path.join(SCRIPTS, "apply-option-b.sh")
ROLLBACK = os.path.join(SCRIPTS, "rollback.sh")
NOW = "2027-01-02T00:30:00+00:00"


def make_decision_files(h, decision_id="HK-DEC-20270102-9700", limits=None, key=None, **kw):
    key = key or h.gen_key()
    doc = h.make_decision(decision_id=decision_id, limits=limits, **kw)
    p, s = h.sign_decision(key, doc)
    rev = h.make_revocation_ledger(os.path.join(h.root, "revocations"))
    return key, doc, p, s, rev


def apply_args(h, key, p, s, rev, execution_id="EXEC-20270102-9701", execute=True, extra=None):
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


def do_apply(h, decision_id="HK-DEC-20270102-9700", execution_id="EXEC-20270102-9701",
             limits=None, env=None, remove_identity=True):
    if remove_identity:
        h.remove_audit_identity()
    key, doc, p, s, rev = make_decision_files(h, decision_id=decision_id, limits=limits)
    r = h.run(apply_args(h, key, p, s, rev, execution_id=execution_id), who="opc", env=env)
    return r, key, p, s, rev


def prestate_path(h, execution_id="EXEC-20270102-9701"):
    return os.path.join(h.prestate, "prestate-%s.json" % execution_id)


def rollback_report_path(h, execution_id="EXEC-20270102-9701"):
    return os.path.join(h.prestate, "rollback-report-%s.json" % execution_id)


def rollback_args(h, execution_id="EXEC-20270102-9701", report=None, extra=None):
    report = report or os.path.join(h.root, "rollback-report.json")
    args = ["bash", ROLLBACK, "--execute", "--confirm-token", "ROLLBACK-IAAS-ENV-BOUNDARY-01",
            "--mode", "option-b", "--prestate-manifest", prestate_path(h, execution_id),
            "--grace-seconds", "1", "--report", report]
    if extra:
        args += extra
    return args, report


def do_rollback(h, execution_id="EXEC-20270102-9701", report=None, extra=None, env=None, timeout=90):
    args, report = rollback_args(h, execution_id, report, extra)
    r = h.run(args, who="opc", env=env, timeout=timeout)
    rep = json.load(open(report, encoding="utf-8")) if os.path.exists(report) else None
    return r, rep


def check_map(rep):
    return {c["check"]: c for c in rep["checks"]}


def proc_state(pid):
    """Return GONE | ZOMBIE | ALIVE | UNKNOWN for a PID."""
    try:
        with open("/proc/%d/stat" % pid, "r", encoding="utf-8") as fh:
            s = fh.read()
    except FileNotFoundError:
        return "GONE"
    except OSError:
        return "UNKNOWN"
    rp = s.rfind(")")
    try:
        st = s[rp + 2:].split()[0]
    except Exception:
        return "UNKNOWN"
    return "ZOMBIE" if st == "Z" else "ALIVE"


# ===========================================================================
# AP-S01
# ===========================================================================
def prefix_ap_s01_oswalk_and_ls_swallow_listing_errors(h):
    """APPLY-PREP-01 code paths: os.walk() without onerror silently returns a
    partial/empty list on a listing error, and `ls -A 2>/dev/null | grep ... ||
    true` treats a failed listing as "directory is empty" -> the old code then
    entered `sudo rm -rf` on an unarchived original tree."""
    pre = os.path.join(h.root, "ap_s01_prefix", "run")
    os.makedirs(pre)
    keep = os.path.join(pre, "keep-original.txt")
    with open(keep, "w", encoding="utf-8") as fh:
        fh.write("original-data\n")
    os.chmod(pre, 0o000)
    try:
        # (a) old manifest: os.walk without onerror hides the listing error
        old_manifest = {}
        for root, dirs, files in os.walk(pre):
            for f in files:
                old_manifest[os.path.relpath(os.path.join(root, f), pre)] = True
        assert old_manifest == {}, "old os.walk must hide the unreadable dir (counterexample)"
        # (b) old empty check: ls fails, stderr suppressed, `|| true` -> empty
        p = subprocess.run(["bash", "-c",
                            'if [[ -n "$(ls -A "$1" 2>/dev/null | grep -v "^(\\.ROLLBACK_IN_PROGRESS)$" || true)" ]]; then echo CONTENT; else echo EMPTY; fi',
                            "_", pre],
                           capture_output=True, text=True)
        assert p.returncode == 0 and p.stdout.strip() == "EMPTY", (p.returncode, p.stdout, p.stderr)
    finally:
        os.chmod(pre, 0o700)
    # (c) the old code would then reach `sudo rm -rf` and destroy the original
    assert open(keep, encoding="utf-8").read() == "original-data\n"
    shutil.rmtree(pre)
    assert not os.path.exists(keep)
    return "counterexample reproduced: os.walk() without onerror hides the unreadable dir ({}), old `ls -A 2>/dev/null || true` classifies it EMPTY, and rm -rf would delete the original"


def archive_traversal_error_stops_before_deletion(h):
    r, *_ = do_apply(h)
    assert r.returncode == 0, (r.stdout[-400:], r.stderr[-600:])
    # untracked nested dir in input_dir (not in the ownership db, so the
    # rollback's own chmod of run root does not touch it); unreadable listing
    sealed = os.path.join(h.input_dir, "sealed-dir")
    os.makedirs(sealed)
    keep = os.path.join(sealed, "keep-original.txt")
    with open(keep, "w", encoding="utf-8") as fh:
        fh.write("original-must-survive\n")
    os.chmod(keep, 0o600)
    os.chmod(sealed, 0o000)
    try:
        rb, rep = do_rollback(h)
    finally:
        os.chmod(sealed, 0o700)
    assert rb.returncode == 33, (rb.returncode, rb.stderr[-600:])
    assert rep is not None and rep["rollback_status"] == "ROLLBACK_FAILED"
    assert rep["reason_code"] == "ARCHIVE_PRESERVATION_FAILED"
    assert "manifest_src_failed:input:LIST_FAIL:sealed-dir" in rb.stderr, rb.stderr[-400:]
    ck = check_map(rep)
    assert ck["archive_preserved"]["ok"] is False
    assert ck["originals_preserved_on_archive_failure"]["ok"] is True
    assert "ORIGINAL_PATH_PRESENT=true" in ck["originals_preserved_on_archive_failure"]["detail"]
    assert ck["originals_content_verified_on_archive_failure"]["ok"] is False, \
        "traversal failure before baseline must NEVER claim content verified"
    assert "PRESERVATION_STATE=PRESERVATION_UNVERIFIED" in ck["originals_content_verified_on_archive_failure"]["detail"]
    # originals untouched, deletion never started, protections kept
    assert open(keep, encoding="utf-8").read() == "original-must-survive\n"
    assert os.path.isdir(h.input_dir) and os.path.isdir(h.run_root)
    assert "inet iaas_egress" in h.read_fake_json("nft.json")["tables"]
    assert os.path.exists(os.path.join(h.host, "etc", "sudoers.d", "90-iaas-collector"))
    assert os.path.exists(os.path.join(h.consume_dir, "HK-DEC-20270102-9700.consumed.json"))
    assert not any(a["result"].startswith("removed") for a in rep["actions"]), "no deletion may run after archive failure"
    return "traversal error (LIST_FAIL) in archive manifest => rc33, originals path-present but content PRESERVATION_UNVERIFIED, deletion never starts, protections kept"


def archive_non_regular_entry_fails_closed_without_hang(h):
    r, *_ = do_apply(h)
    assert r.returncode == 0, r.stderr[-500:]
    fifo = os.path.join(h.input_dir, "pipe.fifo")
    os.mkfifo(fifo, 0o600)
    assert statmod.S_ISFIFO(os.lstat(fifo).st_mode)
    t0 = time.time()
    rb, rep = do_rollback(h, timeout=40)
    elapsed = time.time() - t0
    assert elapsed < 20, "rollback must fail closed on a special entry quickly (not block opening it): %.1fs" % elapsed
    assert rb.returncode == 33, (rb.returncode, rb.stderr[-400:])
    assert "UNSUPPORTED_ENTRY_TYPE:pipe.fifo" in rb.stderr, rb.stderr[-400:]
    ck = check_map(rep)
    assert ck["archive_preserved"]["ok"] is False
    assert ck["originals_preserved_on_archive_failure"]["ok"] is True
    assert ck["originals_content_verified_on_archive_failure"]["ok"] is False
    assert statmod.S_ISFIFO(os.lstat(fifo).st_mode), "special entry must be preserved"
    assert os.path.isdir(h.input_dir)
    return "FIFO in run tree => manifest fails closed (UNSUPPORTED_ENTRY_TYPE), rc33 in %.1fs without opening/blocking, entry preserved" % elapsed


def archive_copy_failure_reports_original_content_verified(h):
    r, *_ = do_apply(h)
    assert r.returncode == 0, r.stderr[-500:]
    run_dir = os.path.join(h.run_root, "run-demo")
    h.write_file(os.path.join(run_dir, "run-meta.json"), '{"run":"demo"}\n', "iaas-audit", "iaas-audit", "600")
    h.set_owner(run_dir, "iaas-audit", "iaas-audit", "700")
    rb, rep = do_rollback(h, env={"TEST_FAKE_CP_FAIL_MATCH": "rollback-archive"})
    assert rb.returncode == 33, (rb.returncode, rb.stderr[-400:])
    ck = check_map(rep)
    assert ck["archive_preserved"]["ok"] is False
    assert ck["originals_preserved_on_archive_failure"]["ok"] is True
    assert ck["originals_content_verified_on_archive_failure"]["ok"] is True, ck["originals_content_verified_on_archive_failure"]
    assert "PRESERVATION_STATE=ORIGINAL_CONTENT_VERIFIED" in ck["originals_content_verified_on_archive_failure"]["detail"]
    assert open(os.path.join(run_dir, "run-meta.json"), encoding="utf-8").read() == '{"run":"demo"}\n'
    assert "inet iaas_egress" in h.read_fake_json("nft.json")["tables"]
    return "archive copy failure after baseline => PRESERVATION_STATE=ORIGINAL_CONTENT_VERIFIED (path + content verified), originals intact, protections kept"


def empty_unarchived_dirs_removed_with_rmdir_only(h):
    r, *_ = do_apply(h)
    assert r.returncode == 0, r.stderr[-500:]
    rec = os.path.join(h.root, "rm-calls.jsonl")
    rb, rep = do_rollback(h, env={"TEST_FAKE_RECORD_RM_CALLS": rec})
    assert rb.returncode == 0 and rep["rollback_status"] == "ROLLBACK_VERIFIED", (rb.returncode, rb.stderr[-400:], rep["rollback_status"])
    calls = [json.loads(ln) for ln in open(rec, encoding="utf-8") if ln.strip()]
    run_abs = os.path.abspath(h.run_root)
    input_abs = os.path.abspath(h.input_dir)
    rec_rm = []
    for c in calls:
        if c["op"] == "rm":
            flags = [a for a in c["args"] if a.startswith("-")]
            recursive = any(("r" in f.lower()) for f in flags)
            paths = [a for a in c["args"] if not a.startswith("-")]
            if recursive:
                rec_rm.append((flags, paths))
    # recursive rm for run/input is forbidden without a verified archive; only
    # the rollback WORK temp dir may be removed recursively
    bad = [x for x in rec_rm if any((p == run_abs or p.startswith(run_abs + "/") or p == input_abs or p.startswith(input_abs + "/")) for p in x[1])]
    assert bad == [], ("recursive rm on unarchived run/input is forbidden", bad)
    rmdir_targets = [a for c in calls if c["op"] == "rmdir" for a in c["args"]]
    assert run_abs in rmdir_targets and input_abs in rmdir_targets, ("rmdir must be used for confirmed-empty unarchived dirs", rmdir_targets)
    assert not os.path.exists(h.run_root) and not os.path.exists(h.input_dir)
    assert os.path.exists(os.path.join(h.consume_dir, "HK-DEC-20270102-9700.consumed.json"))
    return "empty unarchived run/input removed with rmdir only (no recursive rm on run/input), rollback VERIFIED, evidence preserved"


def unverified_archive_listing_failure_preserves_and_fails_closed(h):
    r, *_ = do_apply(h)
    assert r.returncode == 0, r.stderr[-500:]
    # run/input were empty at archive time; the fake nft delete hook plants a
    # late file in input_dir and the armed probe-failure hook makes the
    # privileged listing for input_dir fail (rc1) at step 8.
    late = os.path.join(h.input_dir, "late-arrival.txt")
    env = {
        "TEST_FAKE_ARM_ON_CMD": "nft",
        "TEST_FAKE_SUDO_FAIL_PY_PROBE_MATCH": h.input_dir,
        "TEST_FAKE_PLANT_FILE": late,
    }
    rb, rep = do_rollback(h, env=env)
    assert rb.returncode == 32, (rb.returncode, rb.stderr[-600:])
    assert rep["rollback_status"] == "ROLLBACK_FAILED"
    ck = check_map(rep)
    assert ck["directory_listing_verified"]["ok"] is False, ck["directory_listing_verified"]
    assert os.path.isdir(h.input_dir), "listing failure must preserve the unverified tree"
    assert open(late, encoding="utf-8").read() == "late-arrival-original\n"
    acts = [a for a in rep["actions"] if a["target"] == h.input_dir]
    assert any("listing failed" in a["action"] and a["result"].startswith("PRESERVATION_UNVERIFIED") for a in acts), acts
    return "failed directory listing on unarchived input tree => preserved + directory_listing_verified=false (rc32 ROLLBACK_FAILED), late original intact"


# ===========================================================================
# AP-S03
# ===========================================================================
def _watchdog_event_doc(all_terminated=True, stopped=True, triggered=True):
    start = 1000000
    deadline = start + 10000
    trig = deadline + 120
    stop = trig + 1100 if stopped else None
    return {
        "schema": "iaas.env_boundary.watchdog_event.1",
        "triggered": triggered,
        "policy_limit_seconds": 10,
        "apply_started_at_utc": "2027-01-02T00:00:00Z",
        "apply_started_at_epoch_ms": start,
        "deadline_at_utc": "2027-01-02T00:00:10Z",
        "deadline_at_epoch_ms": deadline,
        "watchdog_triggered_at_utc": "2027-01-02T00:00:10Z",
        "watchdog_triggered_at_epoch_ms": trig,
        "mutation_stopped_at_utc": "2027-01-02T00:00:11Z" if stopped else None,
        "mutation_stopped_at_epoch_ms": stop,
        "all_terminated": all_terminated,
        "termination_confirmed": all_terminated and stopped is not None,
        "targets_observed": 1,
        "observation_errors": 0,
        "observation_complete": True,
        "termination_note": "ALL_OBSERVED_TARGETS_GONE_OR_ZOMBIE" if all_terminated else "TARGETS_REMAIN_ALIVE",
        "termination_grace_ms": 1000,
        "kill_confirm_wait_ms": 2000,
        "targets": [{"pid": 424242, "uid": 1001, "term_sent": True, "kill_sent": False,
                     "exited": all_terminated, "terminated": all_terminated,
                     "confirmed_at_epoch_ms": stop if all_terminated else None,
                     "final_proc_state": "GONE" if all_terminated else "ALIVE"}],
    }


def rollback_watchdog_termination_unconfirmed_fails_closed(h):
    # (a) unconfirmed termination: FAIL-CLOSED and NO destructive recovery.
    # v14.45→v14.46 inherited condition: when the mutation phase termination is
    # not confirmed, evidence, originals and protections are kept (no archive,
    # no removal, no unprotect) and success is NOT claimed.
    hh = Env(os.path.join(h.root, "unconfirmed"))
    r, *_ = do_apply(hh)
    assert r.returncode == 0, r.stderr[-500:]
    ev = os.path.join(hh.root, "watchdog-event.json")
    with open(ev, "w", encoding="utf-8") as fh:
        json.dump(_watchdog_event_doc(all_terminated=False, stopped=False), fh)
    rb, rep = do_rollback(hh, extra=["--watchdog-event", ev])
    assert rb.returncode == 32 and rep["rollback_status"] == "ROLLBACK_FAILED", (rb.returncode, rb.stderr[-400:], rep["rollback_status"])
    ck = check_map(rep)
    assert ck["watchdog_event_valid"]["ok"] is True
    assert ck["watchdog_termination_confirmed"]["ok"] is False
    assert "fail-closed" in ck["watchdog_termination_confirmed"]["detail"]
    assert ck["originals_preserved_on_unconfirmed_termination"]["ok"] is True
    assert ck["protections_kept_on_unconfirmed_termination"]["ok"] is True
    # originals + protections + evidence preserved (nothing destructive ran)
    assert os.path.exists(os.path.join(hh.host, "srv", "iaas")), "originals must be preserved"
    assert os.path.exists(os.path.join(hh.host, "usr", "local", "sbin", "iaas-collector")), "helpers must be preserved"
    assert "inet iaas_egress" in hh.read_fake_json("nft.json")["tables"], "nft table must be preserved"
    assert os.path.exists(os.path.join(hh.host, "etc", "sudoers.d", "90-iaas-collector")), "sudoers must be preserved"
    assert os.path.exists(os.path.join(hh.consume_dir, "HK-DEC-20270102-9700.consumed.json")), "evidence/consumption preserved"
    assert all(not a["step"].startswith(("4", "7", "8")) for a in rep["actions"]), rep["actions"]
    timing = rep["timing"]
    assert timing["execution_deadline_exceeded"] is True
    assert timing["termination_confirmed"] is False
    assert timing["watchdog_targets"][0]["pid"] == 424242
    # (b) confirmed control: VERIFIED with decomposed timing
    hc = Env(os.path.join(h.root, "confirmed"))
    r2, *_ = do_apply(hc)
    assert r2.returncode == 0, r2.stderr[-500:]
    ev2 = os.path.join(hc.root, "watchdog-event.json")
    with open(ev2, "w", encoding="utf-8") as fh:
        json.dump(_watchdog_event_doc(all_terminated=True, stopped=True), fh)
    rb2, rep2 = do_rollback(hc, extra=["--watchdog-event", ev2])
    assert rb2.returncode == 0 and rep2["rollback_status"] == "ROLLBACK_VERIFIED", (rb2.returncode, rb2.stderr[-400:], rep2["rollback_status"])
    ck2 = check_map(rep2)
    assert ck2["watchdog_termination_confirmed"]["ok"] is True
    t2 = rep2["timing"]
    assert t2["apply_started_at_epoch_ms"] == 1000000
    assert t2["deadline_at_epoch_ms"] == 1010000
    assert t2["watchdog_triggered_at_epoch_ms"] == 1010120
    assert t2["mutation_stopped_at_epoch_ms"] == 1011220
    assert t2["mutation_phase_ms"] == 11220
    assert t2["rollback_started_at_epoch_ms"] <= t2["rollback_completed_at_epoch_ms"]
    assert t2["rollback_duration_ms"] >= 0
    assert t2["total_elapsed_to_rollback_complete_ms"] >= t2["mutation_phase_ms"]
    return "unconfirmed watchdog termination => rc32 ROLLBACK_FAILED, fail-closed: originals+protections+evidence PRESERVED (no destructive recovery); confirmed event => VERIFIED with decomposed timings"


def watchdog_deadline_child_exit_proof(h):
    """Post-fix AP-S03: limit=10s, blocked nft step sleeps 30s. Asserts the
    watchdog triggers at the exact deadline, stops the blocked child well
    before 30s, records decomposed timestamps, and the child PID is proven
    gone/zombie (never completed its sleep)."""
    h.remove_audit_identity()
    limits = dict(DEFAULT_LIMITS, max_elapsed_seconds=10)
    key, doc, p, s, rev = make_decision_files(h, decision_id="HK-DEC-20270102-9750", limits=limits)
    pidfile = os.path.join(h.root, "nft-sleep-pid.json")
    t_test0 = time.time()
    t0 = time.time()
    r = h.run(apply_args(h, key, p, s, rev, execution_id="EXEC-20270102-9751"), who="opc",
              env={"TEST_FAKE_NFT_SLEEP": "30", "TEST_FAKE_NFT_SLEEP_PIDFILE": pidfile}, timeout=90)
    apply_wall = time.time() - t0
    test_wall = time.time() - t_test0
    assert r.returncode == 24, (r.returncode, r.stderr[-800:])
    assert "max_elapsed_seconds" in r.stderr, r.stderr[-600:]
    assert apply_wall < 25, "whole apply run must finish well before the 30s blocked step (%.1fs)" % apply_wall
    rep = json.load(open(rollback_report_path(h, "EXEC-20270102-9751"), encoding="utf-8"))
    assert rep["rollback_status"] == "ROLLBACK_VERIFIED", rep["rollback_status"]
    assert "max_elapsed_seconds" in rep["failure_reason"], rep["failure_reason"]
    ck = check_map(rep)
    assert ck["watchdog_event_valid"]["ok"] is True, ck["watchdog_event_valid"]
    assert ck["watchdog_termination_confirmed"]["ok"] is True, ck["watchdog_termination_confirmed"]
    assert ck["directory_listing_verified"]["ok"] is True
    t = rep["timing"]
    assert t["execution_deadline_exceeded"] is True
    assert t["policy_limit_seconds"] == 10
    start = t["apply_started_at_epoch_ms"]
    deadline = t["deadline_at_epoch_ms"]
    trig = t["watchdog_triggered_at_epoch_ms"]
    stop = t["mutation_stopped_at_epoch_ms"]
    rb_start = t["rollback_started_at_epoch_ms"]
    rb_end = t["rollback_completed_at_epoch_ms"]
    assert all(isinstance(x, int) for x in (start, deadline, trig, stop, rb_start, rb_end)), t
    assert deadline - start == 10000, (deadline - start)
    assert 0 <= trig - deadline <= 1500, ("watchdog must trigger at the deadline (poll 0.2s)", trig - deadline)
    assert 0 <= stop - trig <= 3500, ("termination must be confirmed within grace+kill wait", stop - trig)
    assert rb_start >= stop, "rollback must start after the mutation child termination is confirmed"
    assert rb_end >= rb_start
    assert t["total_elapsed_to_rollback_complete_ms"] == rb_end - start
    assert t["mutation_phase_ms"] == stop - start
    assert 10000 <= t["mutation_phase_ms"] < 20000, ("blocked 30s step must be stopped near the 10s deadline", t["mutation_phase_ms"])
    assert t["timing_note"]
    # child PID exit proof from the fake nft sleep hook
    assert os.path.exists(pidfile), "blocked child pidfile must exist"
    pd = json.load(open(pidfile, encoding="utf-8"))
    child_pid = int(pd["pid"])
    assert pd["sleep_s"] == 30.0
    assert not os.path.exists(pidfile + ".completed"), "blocked child must NOT have finished its 30s sleep naturally"
    st = proc_state(child_pid)
    assert st in ("GONE", "ZOMBIE"), ("blocked child PID must be gone/zombie after termination", child_pid, st)
    if st == "GONE":
        try:
            os.kill(child_pid, 0)
            alive = True
        except ProcessLookupError:
            alive = False
        assert alive is False, "kill(pid,0) must fail once the child PID is gone"
    assert time.time() < float(pd["started_epoch"]) + 30.0, "proof is only meaningful before the 30s sleep could finish"
    targets = {int(x["pid"]): x for x in t["watchdog_targets"]}
    assert child_pid in targets, ("blocked child PID must be in the watchdog target proof", child_pid, list(targets))
    rec = targets[child_pid]
    assert rec["terminated"] is True and rec["exited"] is True and rec["term_sent"] is True
    assert any(sg["sig"] == "SIGTERM" for sg in rec["signals"])
    assert rec["confirmed_at_epoch_ms"] == stop
    d = (lambda ms: "%.2fs" % ((ms - start) / 1000.0))
    return ("watchdog proof: limit=10s deadline=+%s triggered=+%s child_stopped=+%s rollback=+%s..+%s apply_wall=%.2fs test_wall=%.2fs; child pid %d state=%s before 30s sleep"
            % (d(deadline), d(trig), d(stop), d(rb_start), d(rb_end), apply_wall, test_wall, child_pid, st))


TESTS = [
    ("prefix_ap_s01_oswalk_and_ls_swallow_listing_errors", prefix_ap_s01_oswalk_and_ls_swallow_listing_errors),
    ("archive_traversal_error_stops_before_deletion", archive_traversal_error_stops_before_deletion),
    ("archive_non_regular_entry_fails_closed_without_hang", archive_non_regular_entry_fails_closed_without_hang),
    ("archive_copy_failure_reports_original_content_verified", archive_copy_failure_reports_original_content_verified),
    ("empty_unarchived_dirs_removed_with_rmdir_only", empty_unarchived_dirs_removed_with_rmdir_only),
    ("unverified_archive_listing_failure_preserves_and_fails_closed", unverified_archive_listing_failure_preserves_and_fails_closed),
    ("rollback_watchdog_termination_unconfirmed_fails_closed", rollback_watchdog_termination_unconfirmed_fails_closed),
    ("watchdog_deadline_child_exit_proof", watchdog_deadline_child_exit_proof),
]
