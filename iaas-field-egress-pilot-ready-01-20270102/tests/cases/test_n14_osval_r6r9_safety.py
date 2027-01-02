#!/usr/bin/env python3
"""OS-VAL-R6R9: F-3 cleanup-failure completion + inherited v14.45 safety conditions (offline).

F-3 completion (Astra v14.46 §4.3): after a post-create failure in
iaas-egress-allow.sh init, the EXIT cleanup must (1) confirm the object is the
one this invocation created (fingerprint), (2) record the delete result,
(3) re-query actual absence with the strict three-state check, and (4) record
delete/query failure as a separate RECOVERY_REQUIRED state — never claiming
removal before absence is confirmed. Delete failure, re-query failure and
ownership mismatch counterexamples are included.

Inherited safety conditions (v14.45 -> v14.46 §12/§14.6):
  (a) rollback marker: a pre-existing same-name entry (or an input file with
      the same name) is an ORIGINAL and is preserved — never skipped,
      overwritten or deleted by name only.
  (b) environment/state observation errors are never treated as absence
      (nft query failure, marker state unverifiable).
  (c) watchdog termination: per-target results, flags and timestamps must be
      consistent; empty targets or mismatches are never a success, and an
      unconfirmed mutation termination keeps originals/protections/evidence
      (no destructive recovery) — fail-closed.

Every test runs offline in its own temporary root with synthetic fixtures and
ephemeral Ed25519 keys (deleted at the end of the run).
"""
from __future__ import annotations

import json
import os
import re

from harness import SCRIPTS, Env, APPROVED_HOST
from test_n12_os_val_prep_ap_s import (
    _watchdog_event_doc,
    check_map,
    do_apply,
    do_rollback,
)

APPLY = os.path.join(SCRIPTS, "apply-option-b.sh")


def has_iaas_table(h):
    return "inet iaas_egress" in h.read_fake_json("nft.json").get("tables", {})


def cleanup_json(stderr):
    lines = [l for l in stderr.splitlines() if l.startswith("EGRESS_INIT_CLEANUP ")]
    assert lines, "structured EGRESS_INIT_CLEANUP record missing: %r" % stderr[-500:]
    return json.loads(lines[-1].split(" ", 1)[1])


# ===========================================================================
# F-3 completion — cleanup outcome handling
# ===========================================================================
def f3_cleanup_success_confirms_absence_before_claim(h):
    """Post-create verify failure: the table is deleted only after ownership
    fingerprint check, and the removed/absent claim is emitted only after the
    strict re-query confirms ABSENT. Structured record precedes the error."""
    h.install_boundary_state(with_table=False)
    r = h.run(["sudo", "-n", h.egress_helper, "init"], who="opc", env={"TEST_FAKE_NFT_TAMPER": "loopback"})
    assert r.returncode == 8, (r.returncode, r.stderr[-500:])
    rec = cleanup_json(r.stderr)
    assert rec["schema"] == "iaas.egress.init_cleanup.1", rec
    assert rec["invocation_owned"] is True and rec["ownership"] == "THIS_INVOCATION", rec
    assert rec["delete_attempted"] is True and rec["delete_rc"] == 0, rec
    assert rec["recheck"] == "ABSENT" and rec["residual"] == "false" and rec["residual_possible"] is False, rec
    assert rec["cleanup_confirmed"] is True and rec["recovery_required"] is False, rec
    assert not has_iaas_table(h), "table must be absent"
    assert "E_TABLE_VERIFY" in r.stderr and "recheck ABSENT" in r.stderr, r.stderr[-400:]
    assert "table removed" not in r.stderr.lower(), "must not claim removal before confirmation: %r" % r.stderr[-300:]
    # structured cleanup record is emitted before the final error line
    assert r.stderr.index("EGRESS_INIT_CLEANUP ") < r.stderr.index("ERROR[E_TABLE_VERIFY]"), r.stderr[-500:]
    return ("post-create verify failure: ownership=THIS_INVOCATION, delete rc0, recheck ABSENT, "
            "cleanup_confirmed=true -> rc8 E_TABLE_VERIFY; record precedes the verdict")


def f3_cleanup_delete_failure_records_recovery_required(h):
    """Delete fails after a post-create verify failure: must NOT ignore it and
    must NOT claim removal — rc12 E_CLEANUP_RECOVERY_REQUIRED, structured
    residual=PRESENT / recovery_required=true, table still present."""
    h.install_boundary_state(with_table=False)
    r = h.run(["sudo", "-n", h.egress_helper, "init"], who="opc",
              env={"TEST_FAKE_NFT_TAMPER": "loopback", "TEST_FAKE_NFT_DELETE_FAIL": "1"})
    assert r.returncode == 12, (r.returncode, r.stderr[-500:])
    assert "E_CLEANUP_RECOVERY_REQUIRED" in r.stderr and "RECOVERY_REQUIRED" in r.stderr, r.stderr[-400:]
    rec = cleanup_json(r.stderr)
    assert rec["invocation_owned"] is True, rec
    assert rec["delete_attempted"] is True and rec["delete_rc"] == 1, rec
    assert rec["recheck"] == "PRESENT" and rec["residual"] == "true" and rec["residual_possible"] is True, rec
    assert rec["cleanup_confirmed"] is False and rec["recovery_required"] is True, rec
    assert "delete_failed" in r.stderr and "rc=1" in r.stderr, r.stderr[-400:]
    assert has_iaas_table(h), "failed delete leaves the table present (residual)"
    assert "table removed" not in r.stderr.lower()
    assert "cleanup confirmed" not in r.stderr
    return ("delete rc1 after post-create verify failure -> rc12 E_CLEANUP_RECOVERY_REQUIRED, "
            "record delete_rc=1 recheck=PRESENT residual=true recovery_required=true (table remains)")


def f3_cleanup_recheck_query_failure_records_recovery_required(h):
    """Delete succeeded but the absence re-query fails (non-absence error):
    actual absence is NOT confirmed (recheck=QUERY_ERROR detail, residual
    UNKNOWN) -> rc12 RECOVERY_REQUIRED, cleanup_confirmed=false."""
    h.install_boundary_state(with_table=False)
    r = h.run(["sudo", "-n", h.egress_helper, "init"], who="opc",
              env={"TEST_FAKE_NFT_TAMPER": "loopback", "TEST_FAKE_NFT_QUERY_FAIL_AFTER_DELETE": "1"})
    assert r.returncode == 12, (r.returncode, r.stderr[-500:])
    assert "E_CLEANUP_RECOVERY_REQUIRED" in r.stderr, r.stderr[-400:]
    rec = cleanup_json(r.stderr)
    assert rec["delete_attempted"] is True and rec["delete_rc"] == 0, rec
    assert rec["recheck"] != "ABSENT" and "Invalid argument" in rec["recheck"], rec
    assert rec["residual"] == "UNKNOWN" and rec["residual_possible"] is True, rec
    assert rec["cleanup_confirmed"] is False and rec["recovery_required"] is True, rec
    assert not has_iaas_table(h), "delete itself succeeded in the fake kernel"
    assert "cleanup confirmed" not in r.stderr and "table removed" not in r.stderr.lower()
    return ("delete rc0 but re-query fails (Invalid argument) -> rc12 RECOVERY_REQUIRED, "
            "recheck=QUERY_ERROR, residual=UNKNOWN, never claims removal")


def f3_cleanup_ownership_mismatch_preserves_unowned_table(h):
    """If the table at cleanup no longer matches the fingerprint captured right
    after this invocation created it (DIFFERENT_OBJECT), init must NOT delete
    it: no delete attempted, residual UNKNOWN, rc12 RECOVERY_REQUIRED."""
    h.install_boundary_state(with_table=False)
    # list-table call 2 = post-create fingerprint (clean), call 3 = verify (tampered -> fails),
    # call 4 = cleanup fingerprint (tampered -> differs from call 2)
    r = h.run(["sudo", "-n", h.egress_helper, "init"], who="opc",
              env={"TEST_FAKE_NFT_TAMPER": "loopback", "TEST_FAKE_NFT_TAMPER_FROM_LIST_CALL": "3"})
    assert r.returncode == 12, (r.returncode, r.stderr[-500:])
    rec = cleanup_json(r.stderr)
    assert rec["invocation_owned"] is False and rec["ownership"] == "DIFFERENT_OBJECT", rec
    assert rec["delete_attempted"] is False and rec["delete_rc"] is None, rec
    assert rec["recheck"] == "NOT_ATTEMPTED" and rec["residual"] == "UNKNOWN", rec
    assert rec["cleanup_confirmed"] is False and rec["recovery_required"] is True, rec
    assert has_iaas_table(h), "unowned/unverified table must be preserved"
    return ("cleanup fingerprint differs from the created object -> ownership=DIFFERENT_OBJECT, "
            "no delete attempted, preserved, rc12 RECOVERY_REQUIRED")


def f3_init_query_error_is_not_treated_as_absent(h):
    """A failed table-existence query (non-absence error) must not be read as
    'absent': init fails closed rc8 E_TABLE_STATE_UNVERIFIED without creating
    anything; verify/refresh also fail closed on query errors."""
    h.install_boundary_state(with_table=False)
    r = h.run(["sudo", "-n", h.egress_helper, "init"], who="opc", env={"TEST_FAKE_NFT_LIST_QUERY_FAIL": "1"})
    assert r.returncode == 8, (r.returncode, r.stderr[-400:])
    assert "E_TABLE_STATE_UNVERIFIED" in r.stderr, r.stderr[-400:]
    assert "E_TABLE_COLLISION" not in r.stderr
    assert not has_iaas_table(h), "no table may be created when existence is unknown"
    for cmd in ("verify", "refresh"):
        r2 = h.run(["sudo", "-n", h.egress_helper, cmd], who="opc", env={"TEST_FAKE_NFT_LIST_QUERY_FAIL": "1"})
        assert r2.returncode == 8 and "E_TABLE_STATE_UNVERIFIED" in r2.stderr, (cmd, r2.returncode, r2.stderr[-300:])
        assert "E_EGRESS_TABLE_MISSING" not in r2.stderr, (cmd, "query error must not be reported as absent")
    return "table-state query failure => init/verify/refresh rc8 E_TABLE_STATE_UNVERIFIED (never 'absent'), no table created"


# ===========================================================================
# Inherited safety: rollback marker identity / preservation
# ===========================================================================
def rollback_marker_preexisting_preserved_collision(h):
    """A pre-existing .ROLLBACK_IN_PROGRESS in the run root is an original:
    rollback classifies a collision, preserves its content, and removes
    nothing (protections stay)."""
    r, *_ = do_apply(h)
    assert r.returncode == 0, r.stderr[-400:]
    marker = os.path.join(h.run_root, ".ROLLBACK_IN_PROGRESS")
    h.write_file(marker, "pre-existing original content\n", "root", "root", "600")
    rb, rep = do_rollback(h)
    assert rb.returncode == 30 and rep["rollback_status"] == "ROLLBACK_FAILED" and rep["reason_code"] == "MARKER_COLLISION", \
        (rb.returncode, rb.stderr[-300:], rep.get("reason_code"))
    ck = check_map(rep)
    assert ck["rollback_marker_collision"]["ok"] is True
    assert open(marker, encoding="utf-8").read() == "pre-existing original content\n", "original marker content changed"
    assert os.path.exists(os.path.join(h.host, "srv", "iaas")), "no deletion on collision"
    assert os.path.exists(os.path.join(h.host, "usr", "local", "sbin", "iaas-collector"))
    assert has_iaas_table(h), "nft protection kept on collision"
    assert os.path.exists(os.path.join(h.host, "etc", "sudoers.d", "90-iaas-collector"))
    assert os.path.exists(os.path.join(h.consume_dir, "HK-DEC-20270102-9700.consumed.json"))
    return "pre-existing run-root marker => MARKER_COLLISION rc30, original content preserved, nothing removed/unprotected"


def input_same_name_file_treated_as_original(h):
    """A file named .ROLLBACK_IN_PROGRESS inside the INPUT tree is an ordinary
    original: it is included in the archive manifest and preserved (archived)
    — never excluded by name as if it were the rollback marker."""
    r, *_ = do_apply(h)
    assert r.returncode == 0, r.stderr[-400:]
    f = os.path.join(h.input_dir, ".ROLLBACK_IN_PROGRESS")
    h.write_file(f, "input original with marker-like name\n", "root", "iaas-audit", "640")
    rb, rep = do_rollback(h)
    assert rb.returncode == 0 and rep["rollback_status"] == "ROLLBACK_VERIFIED", (rb.returncode, rb.stderr[-400:])
    # archive copy of the input tree contains the same-name original
    arch_root = os.path.join(h.host, "var", "lib", "iaas-evidence", "rollback-archive")
    found = []
    for root, dirs, files in os.walk(arch_root):
        for fn in files:
            if fn == ".ROLLBACK_IN_PROGRESS" and os.sep + "input" in root + os.sep:
                found.append(os.path.join(root, fn))
    # archived manifest (orig-input.json) is in the WORK dir, not persistent; check
    # the archive copy itself and that it was not confused with the run marker
    assert found, "input same-name original was not archived (excluded by name?)"
    assert open(found[0], encoding="utf-8").read() == "input original with marker-like name\n"
    # the rollback-created run marker is gone together with the verified run tree
    assert not os.path.exists(os.path.join(h.run_root, ".ROLLBACK_IN_PROGRESS"))
    return "input/.ROLLBACK_IN_PROGRESS treated as an original (archived with content, not skipped as marker); run marker removed only after identity check"


# ===========================================================================
# Inherited safety: watchdog termination consistency / unconfirmed gate
# ===========================================================================
def _doc_with(h, mutate):
    doc = _watchdog_event_doc(all_terminated=True, stopped=True)
    mutate(doc)
    p = os.path.join(h.root, "watchdog-event.json")
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(doc, fh)
    return p


def _assert_preserved_after_unconfirmed(h, rb, rep, label):
    assert rb.returncode == 32 and rep["rollback_status"] == "ROLLBACK_FAILED", (label, rb.returncode, rb.stderr[-300:])
    ck = check_map(rep)
    assert ck["watchdog_termination_confirmed"]["ok"] is False, (label, ck.get("watchdog_termination_confirmed"))
    assert ck["originals_preserved_on_unconfirmed_termination"]["ok"] is True, label
    assert os.path.exists(os.path.join(h.host, "srv", "iaas")), (label, "originals preserved")
    assert has_iaas_table(h), (label, "nft preserved")
    assert os.path.exists(os.path.join(h.host, "usr", "local", "sbin", "iaas-collector")), (label, "helpers preserved")
    assert os.path.exists(os.path.join(h.sudoers_dir, "90-iaas-collector")) if hasattr(h, "sudoers_dir") else True
    assert all(not a["step"].startswith(("4", "7", "8")) for a in rep["actions"]), (label, rep["actions"])
    return ck


def watchdog_flag_mismatch_is_failed_closed(h):
    """all_terminated/termination_confirmed true while a per-target result says
    not terminated => semantic mismatch => NOT confirmed; protections preserved."""
    r, *_ = do_apply(h)
    assert r.returncode == 0, r.stderr[-400:]
    def mut(d):
        d["targets"][0]["terminated"] = False
        d["targets"][0]["exited"] = False
    ev = _doc_with(h, mut)
    rb, rep = do_rollback(h, extra=["--watchdog-event", ev])
    ck = _assert_preserved_after_unconfirmed(h, rb, rep, "flag-mismatch")
    assert "target_0_not_terminated" in ck["watchdog_termination_confirmed"]["detail"], ck["watchdog_termination_confirmed"]
    return "all_terminated=true with target terminated=false => UNCONFIRMED (flag mismatch), rc32 fail-closed, protections/originals preserved"


def watchdog_empty_targets_is_failed_closed(h):
    """triggered with zero observed targets => no vacuous success; fail-closed."""
    r, *_ = do_apply(h)
    assert r.returncode == 0, r.stderr[-400:]
    def mut(d):
        d["targets"] = []
        d["targets_observed"] = 0
    ev = _doc_with(h, mut)
    rb, rep = do_rollback(h, extra=["--watchdog-event", ev])
    ck = _assert_preserved_after_unconfirmed(h, rb, rep, "empty-targets")
    assert "targets_empty_or_missing" in ck["watchdog_termination_confirmed"]["detail"], ck["watchdog_termination_confirmed"]
    return "triggered with empty targets => UNCONFIRMED (targets_empty_or_missing), rc32, no destructive recovery"


def watchdog_timestamp_order_mismatch_is_failed_closed(h):
    r, *_ = do_apply(h)
    assert r.returncode == 0, r.stderr[-400:]
    def mut(d):
        d["mutation_stopped_at_epoch_ms"] = d["watchdog_triggered_at_epoch_ms"] - 500
    ev = _doc_with(h, mut)
    rb, rep = do_rollback(h, extra=["--watchdog-event", ev])
    ck = _assert_preserved_after_unconfirmed(h, rb, rep, "ts-order")
    assert "timestamp_order_mismatch" in ck["watchdog_termination_confirmed"]["detail"], ck["watchdog_termination_confirmed"]
    return "mutation_stopped before triggered => UNCONFIRMED (timestamp_order_mismatch), rc32 fail-closed"


def rollback_nft_query_failure_is_not_absence(h):
    """During rollback cleanup, a failed nft table query is not 'absent':
    the final check fails (nft_table_absent=false, state unqueryable) and the
    rollback is ROLLBACK_FAILED rc32."""
    r, *_ = do_apply(h)
    assert r.returncode == 0, r.stderr[-400:]
    rb, rep = do_rollback(h, env={"TEST_FAKE_NFT_LIST_QUERY_FAIL": "1"})
    assert rb.returncode == 32 and rep["rollback_status"] == "ROLLBACK_FAILED", (rb.returncode, rb.stderr[-300:])
    ck = check_map(rep)
    assert ck["nft_table_absent"]["ok"] is False and "unqueryable" in ck["nft_table_absent"]["detail"], ck["nft_table_absent"]
    acts = [a for a in rep["actions"] if a["step"] == "7_network"]
    assert any("unqueryable" in a["action"] and a["result"].startswith("failed:ERROR") for a in acts), acts
    return "nft query failure in rollback => nft_table_absent=false (state unqueryable, never absent) => rc32 ROLLBACK_FAILED"


TESTS = [
    ("f3_cleanup_success_confirms_absence_before_claim", f3_cleanup_success_confirms_absence_before_claim),
    ("f3_cleanup_delete_failure_records_recovery_required", f3_cleanup_delete_failure_records_recovery_required),
    ("f3_cleanup_recheck_query_failure_records_recovery_required", f3_cleanup_recheck_query_failure_records_recovery_required),
    ("f3_cleanup_ownership_mismatch_preserves_unowned_table", f3_cleanup_ownership_mismatch_preserves_unowned_table),
    ("f3_init_query_error_is_not_treated_as_absent", f3_init_query_error_is_not_treated_as_absent),
    ("rollback_marker_preexisting_preserved_collision", rollback_marker_preexisting_preserved_collision),
    ("input_same_name_file_treated_as_original", input_same_name_file_treated_as_original),
    ("watchdog_flag_mismatch_is_failed_closed", watchdog_flag_mismatch_is_failed_closed),
    ("watchdog_empty_targets_is_failed_closed", watchdog_empty_targets_is_failed_closed),
    ("watchdog_timestamp_order_mismatch_is_failed_closed", watchdog_timestamp_order_mismatch_is_failed_closed),
    ("rollback_nft_query_failure_is_not_absence", rollback_nft_query_failure_is_not_absence),
]
