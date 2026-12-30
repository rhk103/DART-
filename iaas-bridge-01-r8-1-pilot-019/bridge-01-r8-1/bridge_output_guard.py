#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""REB-R8.1 (REB9-N01) + REB-R8-A (REB7-N01 + REB7-N02) + REB-R6-A/B + REB-E — output-root force guard + exclusive file-object writes.

R8.1 (Astra Round 9, PILOT-018, REB9-N01 Medium): the current work unit is R8.1 and the
R8 deliverables + scratch root are PROTECTED_ROOTS (870-entry baseline); no policy change.

R7 (Astra Handover v14.6, PILOT-016, REB7-N01 High + REB7-N02 High) keeps the R6 guard
structure and closes the two residual authority / deletion gaps:

  * `--output-root` is a REQUIRED argument; only the current work-unit output root
        /workspace/downloads/iaas-real-execution-bridge-01-r8-1   (deliverables)
    or the R8.1 scratch root
        /workspace/.tmp/iaas_bridge_01_r8_1                       (synthetic sandbox)
    and their descendants are accepted (realpath, separator-aware prefix);
  * every protected path — including the R6 deliverables (35 files) and the R6 scratch roots,
    the 870-entry managed snapshot roots, R5/R4/R3/R2/R1 deliverables and roots,
    CB-FINAL, READINESS R1~R4, EXEC-PRE R1, C1, original bridge-01, /workspace/dart, ... — is
    hard-refused BEFORE any mkdir/open/delete/overwrite;
  * every single write target is re-checked with assert_write_target();
  * NEW artifacts are created EXCLUSIVELY (O_CREAT|O_EXCL|O_NOFOLLOW) and the opened
    file object is verified (regular file, fstat dev/ino == stat(path), /proc/self/fd
    link resolves to the validated path) before any byte is written (REB4-N04);
  * REB7-N01 (R7-A): the ACTIVE work unit is pinned INSIDE the guard — `_ACTIVE_WORK_UNIT_ANCHOR`
    is created at module import with a per-import activation token; its object identity and
    token are the only authority.  A caller-supplied `work_unit_id` argument or
    `work_unit_anchor` object is a CLAIM ONLY: it can cause a refusal, never grant authority.
      - creating or replacing with a claim for a non-active work unit id is refused
        (`WORK_UNIT_CLAIM_NOT_ACTIVE` / `WRITE_REPLACE_OWNERSHIP_OTHER_WORK_UNIT`);
      - an INACTIVE anchor object that repeats the SAME active id string is still refused
        (`WORK_UNIT_CLAIM_INACTIVE_ANCHOR` / `WRITE_REPLACE_OWNERSHIP_INACTIVE_ANCHOR`);
      - the ownership registry record binds `(path, dev, ino, work_unit_id, activation_token)`
        to the ACTIVE anchor; a record whose `work_unit_id` string equals the active id but whose
        activation token belongs to another/inactive anchor is refused;
      - registry record lifetime: process-local, bound to the anchor token; module reload / new
        process / new activation invalidates every record;
  * REB7-N02 (R7-B, option A — fail-safe): failure cleanup never deletes.  A name-based
    unlink operation cannot be atomically bound to the verified file object, so automatic
    deletion of a failed-creation artifact is ABANDONED; the artifact is PRESERVED and reported:
      - `_cleanup_created_file()` closes the creation fd (single owner of FD lifetime) and
        performs a READ-ONLY observation of the path through a pinned parent dirfd
        (O_DIRECTORY|O_NOFOLLOW + lstat relative to dirfd; no rename, no unlink);
      - result classification follows the REB7-N02 recommended status set:
        `DELETE_NOT_ATTEMPTED` (always, in this fail-safe), `PRESERVED_UNCERTAIN`,
        `DELETE_FAILED`, `DELETE_RESULT_UNCONFIRMED`, `REMOVED_VERIFIED` (classifier only;
        removal is never claimed unless post-delete observation proves exactly this object gone
        with a link-count drop of one);
      - link-count anomalies are never promoted to removal success;
      - quarantine / restore renames are NOT performed at all, so no existing object can be
        overwritten or restored over;
      - the residual and `independent_confirmation_required=True` are recorded in the raised
        exception's `.cleanup` / `.cleanup_record` and in `_CLEANUP_EVENTS`;
      - isolated test-area cleanup is a separate policy: the synthetic sandbox root is removed
        as a whole by the test runner (Z-01), never by this guard;
  * the guard never modifies, restores or deletes anything under a protected path.

Exit-code contract (REB4-OBS-01):
  * rc 0  : allowed / OK
  * rc 2  : CLI usage error — required `--output-root` argument missing (argparse); no
            write is attempted
  * rc 78 : policy denial — protected root, disallowed root, prefix confusion, symlink
            escape, traversal, protected/existing write target, file-object mismatch,
            work-unit claim not active, replace ownership unconfirmed/mismatch/inactive anchor

This module performs no writes by itself (the guarded_* functions write only when
explicitly called).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat as _stat
import sys
import time

sys.dont_write_bytecode = True

R8_1_OUTPUT_ROOT = "/workspace/downloads/iaas-real-execution-bridge-01-r8-1"
R8_1_TMP_ROOT = "/workspace/.tmp/iaas_bridge_01_r8_1"
R8_1_ALLOWED_ROOTS: tuple[str, ...] = (R8_1_OUTPUT_ROOT, R8_1_TMP_ROOT)
WORK_UNIT_ID = "IAAS-REAL-EXECUTION-BRIDGE-01-R8.1"
WORK_UNIT_GENERATION = "R8.1"
PREVIOUS_WORK_UNIT_IDS: tuple[str, ...] = ("IAAS-REAL-EXECUTION-BRIDGE-01-R8",
                                          "IAAS-REAL-EXECUTION-BRIDGE-01-R7",
                                          "IAAS-REAL-EXECUTION-BRIDGE-01-R6",
                                          "IAAS-REAL-EXECUTION-BRIDGE-01-R5",
                                          "IAAS-REAL-EXECUTION-BRIDGE-01-R4",
                                          "IAAS-REAL-EXECUTION-BRIDGE-01-R3")

EXIT_OK = 0
EXIT_CLI_USAGE_ERROR = 2       # argparse: missing required --output-root / bad CLI args
EXIT_POLICY_DENIED = 78        # guard refusal (protected / disallowed / unsafe target)
EXIT_CODE_CONTRACT: dict = {
    "contract_id": "REB4-OBS-01-EXIT-CODE-CONTRACT",
    "codes": {
        "0": {"meaning": "OK", "when": "allowed output root / allowed write"},
        "2": {"meaning": "CLI_USAGE_ERROR",
              "when": "required CLI argument missing (e.g. --output-root) or unknown CLI option; "
                      "argparse exits 2 before any guard check and before any write"},
        "78": {"meaning": "POLICY_DENIED",
               "when": "guard refusal: protected root, disallowed root, prefix confusion, "
                       "symlink escape, traversal, protected/existing write target, "
                       "file-object identity mismatch, replace ownership unconfirmed/mismatch"},
    },
    "policy": "A serialized handler must treat ONLY rc 78 as policy denial and rc 2 as a CLI usage "
              "error; both exit non-zero without writing.",
}

# REB7-N02 / REB7-N01 — declared cleanup / replace ownership policy (machine-readable for R7 tests).
# -------------------------------------------------------------------------------------------------
CLEANUP_STATUS_DELETE_NOT_ATTEMPTED = "DELETE_NOT_ATTEMPTED"
CLEANUP_STATUS_DELETE_FAILED = "DELETE_FAILED"
CLEANUP_STATUS_DELETE_RESULT_UNCONFIRMED = "DELETE_RESULT_UNCONFIRMED"
CLEANUP_STATUS_REMOVED_VERIFIED = "REMOVED_VERIFIED"
CLEANUP_STATUS_PRESERVED_UNCERTAIN = "PRESERVED_UNCERTAIN"
CLEANUP_RESULT_STATUS_SET: tuple[str, ...] = (
    CLEANUP_STATUS_PRESERVED_UNCERTAIN, CLEANUP_STATUS_DELETE_NOT_ATTEMPTED,
    CLEANUP_STATUS_DELETE_FAILED, CLEANUP_STATUS_DELETE_RESULT_UNCONFIRMED,
    CLEANUP_STATUS_REMOVED_VERIFIED)

FILE_OBJECT_CLEANUP_POLICY: dict = {
    "policy_id": "REB7-N02-FAILSAFE-PRESERVE-AND-REPORT-POLICY",
    "prefer_preserve_and_report_over_unproven_automatic_deletion": True,
    "automatic_deletion_of_failed_artifact": "ABANDONED_NEVER_PERFORMED (name-based unlink cannot be bound atomically to the verified file object)",
    "delete_mechanism": "NONE — NO_RENAME_NO_UNLINK_NO_CHMOD (read-only dirfd observation only)",
    "quarantine_restore_performed": False,
    "quarantine_restore_conflict_protection": "NO_RENAME_AT_ALL (existing objects can never be overwritten or restored over)",
    "target_integrity_proof": "UNPROVEN_BY_POLICY: fd identity vs name-based unlink are different identifiers; no atomic same-object unlink available in this environment",
    "unlink_precondition": ("NOT_APPLICABLE_IN_R7_FAILSAFE: automatic unlink is not attempted; "
                           "read-only observation = dirfd(O_DIRECTORY|O_NOFOLLOW) pinned parent + "
                           "lstat(name, dir_fd=dirfd, follow_symlinks=False) comparing (dev, ino) with the opened identity"),
    "unlink_mechanism": "NO_AUTOMATIC_DELETION_R7_FAILSAFE (prefer preserve and report; no unlink, no rename)",
    "unconfirmed_identity": "PRESERVE_AND_REPORT (delete not attempted; independent_confirmation_required=True)",
    "symlink_or_non_regular_at_path": "PRESERVE_AND_REPORT (delete not attempted)",
    "different_object_at_path": "PRESERVE_OTHER_OBJECT_AND_REPORT (never rename, never unlink)",
    "dirfd_or_recheck_unavailable": "PRESERVE_AND_REPORT (delete not attempted; observation unavailable recorded)",
    "residue_zero_prioritized_over_safety": False,
    "single_cleanup_owner": "_cleanup_created_file (closes fd and decides the cleanup outcome in one place)",
    "replace_requires_ownership": ("GUARD_WORK_UNIT_OWNERSHIP_REGISTRY record (path, dev, ino, work_unit_id, "
                                   "activation_token) created by this guard under the ACTIVE internal anchor; "
                                   "caller (dev, ino) is auxiliary only"),
    "cleanup_status_classifier": "classify_cleanup_status (DELETE_NOT_ATTEMPTED / DELETE_FAILED / DELETE_RESULT_UNCONFIRMED / REMOVED_VERIFIED / PRESERVED_UNCERTAIN)",
    "isolated_test_area_cleanup": "SEPARATE_POLICY: synthetic sandbox root removed as a whole by the runner (Z-01), never by the guard",
}

REPLACE_OWNERSHIP_POLICY: dict = {
    "policy_id": "REB7-N01-ACTIVE-ANCHOR-OWNERSHIP-POLICY",
    "final_deliverables": "EXCLUSIVE_CREATE_FIRST (guarded_create_text / guarded_create_bytes)",
    "explicit_replace_scope": ("ONLY objects whose guard ownership registry record "
                               "(path, dev, ino, work_unit_id, activation_token) matches the ACTIVE "
                               "guard-internal work-unit anchor of THIS process/module instance"),
    "ownership_registry_key": "(path, dev, ino, work_unit_id)",
    "ownership_record_binding_fields": "(path, dev, ino, work_unit_id, activation_token)",
    "current_work_unit_id": WORK_UNIT_ID,
    "current_work_unit_generation": WORK_UNIT_GENERATION,
    "active_work_unit_source": "GUARD_INTERNAL_CONSTANT_ANCHOR (module import); never a caller argument",
    "caller_work_unit_argument_role": "CLAIM_ONLY_NEVER_AUTHORIZES",
    "caller_supplied_identity": "NEVER_OWNERSHIP_EVIDENCE; AUXILIARY_EXPECTATION_ONLY",
    "prior_generations_and_originals": "PROTECTED_ROOTS refused before any open; never replaceable",
    "ownership_unconfirmed_existing_object": "REFUSE_WITHOUT_MODIFY (WRITE_REPLACE_OWNERSHIP_UNCONFIRMED)",
    "ownership_record_of_other_work_unit": "REFUSE_WITHOUT_MODIFY (WRITE_REPLACE_OWNERSHIP_OTHER_WORK_UNIT)",
    "ownership_record_of_inactive_anchor_same_id": "REFUSE_WITHOUT_MODIFY (WRITE_REPLACE_OWNERSHIP_INACTIVE_ANCHOR)",
    "ownership_dev_ino_mismatch": "REFUSE_WITHOUT_MODIFY (WRITE_REPLACE_OWNERSHIP_MISMATCH)",
    "ownership_record_scope": "process-local guard module instance; bound to the ACTIVE anchor identity + activation token",
    "ownership_record_invalidation": ("module reload / new process / new activation token invalidates every record; "
                                      "records never transfer between anchors even with the same work_unit_id string; "
                                      "a record stays valid while the same active anchor instance is loaded"),
    "ownership_record_expiry": "NONE_WHILE_ACTIVE_ANCHOR_LOADED",
    "test_only_fixture_boundary": "_fixture_register_inactive_anchor_ownership_record (TEST_ONLY; refuses paths outside the R8.1 scratch root)",
}


class WorkUnitAnchor:
    """Guard-internal trust anchor for a work unit (REB7-N01).

    The ACTIVE anchor is instantiated INSIDE this module at import time.  Its object identity
    and its per-import random activation token are the authority; the `work_unit_id` string is
    only a label.  A caller cannot construct, pass, or claim an anchor that authorizes anything:
    an anchor object that is not the guard's own active instance is refused even when it repeats
    the same work_unit_id string.
    """
    __slots__ = ("work_unit_id", "generation", "activation_token", "source", "_active")

    def __init__(self, work_unit_id: str, generation: str, *, source: str):
        self.work_unit_id = work_unit_id
        self.generation = generation
        self.activation_token = os.urandom(16).hex()
        self.source = source
        self._active = True

    @property
    def active(self) -> bool:
        return bool(self._active)

    def describe(self) -> dict:
        return {"work_unit_id": self.work_unit_id, "generation": self.generation,
                "activation_token": self.activation_token, "source": self.source,
                "active": self.active}


# The ONE active anchor of this process/module instance (guard-internal, never settable by callers).
_ACTIVE_WORK_UNIT_ANCHOR = WorkUnitAnchor(WORK_UNIT_ID, WORK_UNIT_GENERATION,
                                          source="GUARD_INTERNAL_CONSTANT_MODULE_IMPORT")
ACTIVE_WORK_UNIT_ID = _ACTIVE_WORK_UNIT_ANCHOR.work_unit_id
ACTIVE_WORK_UNIT_ACTIVATION_TOKEN = _ACTIVE_WORK_UNIT_ANCHOR.activation_token

WORK_UNIT_ANCHOR_POLICY: dict = {
    "policy_id": "REB7-N01-GUARD_INTERNAL_ACTIVE_WORK_UNIT_ANCHOR",
    "active_anchor_source": "GUARD_INTERNAL_CONSTANT_MODULE_IMPORT",
    "active_work_unit_id": ACTIVE_WORK_UNIT_ID,
    "active_work_unit_generation": WORK_UNIT_GENERATION,
    "authority_basis": "anchor object identity + per-import activation token (NOT the id string)",
    "caller_work_unit_string_role": "CLAIM_ONLY: mismatch refused; a matching string adds no authority",
    "caller_work_unit_anchor_role": "CLAIM_ONLY: any object that is not the guard's ACTIVE anchor instance refused",
    "inactive_same_id_string_claim": "REFUSED_INDEPENDENTLY_OF_STRING_EQUALITY",
    "ownership_registry_binding": "(path, dev, ino, work_unit_id, activation_token, anchor_active=True)",
    "ownership_record_scope": "process-local guard module instance",
    "ownership_record_invalidation": "module reload / new process / new activation token invalidates every record",
    "test_only_fixture_boundary": "_fixture_register_inactive_anchor_ownership_record / _fixture_inactive_work_unit_anchor (TEST_ONLY)",
    "recommended_codes": {
        "create_claim_not_active": "WORK_UNIT_CLAIM_NOT_ACTIVE",
        "create_claim_inactive_anchor": "WORK_UNIT_CLAIM_INACTIVE_ANCHOR",
        "replace_claim_other_work_unit": "WRITE_REPLACE_OWNERSHIP_OTHER_WORK_UNIT",
        "replace_record_or_claim_inactive_anchor": "WRITE_REPLACE_OWNERSHIP_INACTIVE_ANCHOR",
    },
}


def evaluate_work_unit_claim(*, claimed_work_unit_id: str | None = None,
                             work_unit_anchor: object | None = None) -> dict:
    """REB7-N01 — evaluate a caller claim against the guard-internal ACTIVE anchor.

    The claim NEVER authorizes: the returned dict only records whether the claim is
    compatible with the ACTIVE anchor.  `compatible=False` means the action must be refused.
    """
    out: dict = {"compatible": True, "reason": None, "claimed_work_unit_id": claimed_work_unit_id,
                 "anchor_supplied": work_unit_anchor is not None,
                 "anchor_is_active_instance": work_unit_anchor is _ACTIVE_WORK_UNIT_ANCHOR,
                 "active_work_unit_id": ACTIVE_WORK_UNIT_ID}
    if claimed_work_unit_id is not None:
        if not isinstance(claimed_work_unit_id, str) or claimed_work_unit_id != ACTIVE_WORK_UNIT_ID:
            out.update(compatible=False, reason="WORK_UNIT_CLAIM_NOT_ACTIVE")
            return out
    if work_unit_anchor is not None and work_unit_anchor is not _ACTIVE_WORK_UNIT_ANCHOR:
        # same id string does NOT help: identity is the authority
        out.update(compatible=False, reason="WORK_UNIT_CLAIM_INACTIVE_ANCHOR")
        return out
    return out


def _fixture_inactive_work_unit_anchor(work_unit_id: str = WORK_UNIT_ID) -> WorkUnitAnchor:
    """TEST-ONLY FIXTURE BOUNDARY (REB7-N01 recommendation 4).

    Builds an INACTIVE anchor object that repeats `work_unit_id` (default: the active id string)
    but is a different object with a different activation token.  Production code never calls
    this; tests use it to prove that a matching id string alone grants nothing.
    """
    a = WorkUnitAnchor(work_unit_id, "INACTIVE_FIXTURE", source="TEST_ONLY_INACTIVE_FIXTURE_ANCHOR")
    a._active = False
    return a


# REB6-N01 — independently established work-unit ownership registry (this process):
#   norm_real_path -> {"path", "dev", "ino", "work_unit_id", "activation_token", "anchor_active",
#                      "generation", "recorded_epoch", "source"}
# Populated ONLY after a successful exclusive create (O_EXCL) under the ACTIVE anchor. Replacing a
# path requires an entry with the SAME (path, dev, ino, work_unit_id) bound to the ACTIVE anchor's
# activation token. Caller-supplied dev/ino and caller claims never create or upgrade an entry.
_OWNED_FILE_IDENTITIES: dict[str, dict] = {}
# Bounded telemetry of failure-cleanup outcomes (every _cleanup_created_file() call appends).
_CLEANUP_EVENTS: list[dict] = []


def _fixture_register_inactive_anchor_ownership_record(path: str, *,
                                                       work_unit_id: str = WORK_UNIT_ID) -> dict:
    """TEST-ONLY FIXTURE BOUNDARY (REB7-N01 recommendation 4).

    Registers an ownership record whose work_unit_id string equals the supplied id (default: the
    ACTIVE id string) but which is bound to an INACTIVE fixture activation token.  Tests use it
    to prove that a matching registered value alone never replaces active authority.
    Refuses any path outside the R8.1 scratch root; never called by production paths.
    """
    p = _norm(os.path.realpath(os.fspath(path)))
    if not is_under(p, _real(R8_1_TMP_ROOT)):
        raise OutputRootGuardError("TEST_FIXTURE_OUTSIDE_R8_1_TMP_ROOT", p)
    try:
        st = os.lstat(p)
    except OSError as exc:
        raise OutputRootGuardError("TEST_FIXTURE_TARGET_UNREADABLE", f"{p}:{type(exc).__name__}")
    token = "inactive-fixture-" + os.urandom(8).hex()
    rec = {"path": p, "dev": int(st.st_dev), "ino": int(st.st_ino),
           "work_unit_id": work_unit_id, "generation": "INACTIVE_FIXTURE",
           "activation_token": token, "anchor_active": False,
           "anchor_source": "TEST_ONLY_INACTIVE_FIXTURE_ANCHOR", "recorded_epoch": time.time(),
           "source": "TEST_ONLY_INACTIVE_ANCHOR_OWNERSHIP_FIXTURE"}
    _OWNED_FILE_IDENTITIES[p] = dict(rec)
    return dict(rec)


def classify_cleanup_status(*, delete_attempted: bool, delete_call_failed: bool = False,
                            delete_result_known: bool = True, post_verify_error: bool = False,
                            path_present_after: bool | None = None,
                            pre_nlink: int | None = None, post_nlink_after: int | None = None) -> str:
    """REB7-N02 — pure status classifier for a cleanup attempt (recommended status set).

    * delete_attempted False                      -> DELETE_NOT_ATTEMPTED
    * delete call raised                          -> DELETE_FAILED
    * delete result/observation unavailable       -> DELETE_RESULT_UNCONFIRMED
    * path still present after or link count did not drop by exactly one (anomaly) ->
      DELETE_RESULT_UNCONFIRMED (NEVER promoted to removal success)
    * path confirmed absent and post_nlink == pre_nlink - 1 -> REMOVED_VERIFIED
    * anything else                                -> PRESERVED_UNCERTAIN
    """
    if not delete_attempted:
        return CLEANUP_STATUS_DELETE_NOT_ATTEMPTED
    if delete_call_failed:
        return CLEANUP_STATUS_DELETE_FAILED
    if post_verify_error or not delete_result_known:
        return CLEANUP_STATUS_DELETE_RESULT_UNCONFIRMED
    if path_present_after is not False:
        return CLEANUP_STATUS_DELETE_RESULT_UNCONFIRMED
    # removal is confirmed ONLY for the normal case: pre link count exactly 1 dropping to exactly 0.
    # any anomalous link count (e.g. pre=2) is NEVER promoted to removal success.
    if (isinstance(pre_nlink, int) and not isinstance(pre_nlink, bool) and pre_nlink == 1
            and isinstance(post_nlink_after, int) and not isinstance(post_nlink_after, bool)
            and post_nlink_after == 0):
        return CLEANUP_STATUS_REMOVED_VERIFIED
    return CLEANUP_STATUS_DELETE_RESULT_UNCONFIRMED


# Everything that must stay read-only for R5 (the 728-entry managed snapshot roots included:
# existing 693 = 598 + R1 28 + R2 32 + R3 35, plus the R4 deliverables 35).
PROTECTED_ROOTS: tuple[str, ...] = (
    "/workspace/downloads/iaas-execution-layer-cb-final-01",
    "/workspace/.tmp/iaas_cb_final_01",
    "/workspace/downloads/iaas-execution-layer-01",
    "/workspace/downloads/iaas-execution-layer-r1",
    "/workspace/downloads/iaas-execution-layer-r1-remed",
    "/workspace/downloads/iaas-execution-layer-consumer-boundary-01",
    "/workspace/downloads/iaas-execution-layer-trust-closure-01",
    "/workspace/downloads/iaas-independent-execution-readiness-01",
    "/workspace/downloads/iaas-independent-execution-readiness-01-r1",
    "/workspace/downloads/iaas-independent-execution-readiness-01-r2",
    "/workspace/downloads/iaas-independent-execution-readiness-01-r3",
    "/workspace/downloads/iaas-independent-execution-readiness-01-r4",
    "/workspace/downloads/iaas-exec-02-r1-prereq-package-20261229",
    "/workspace/downloads/iaas-exec-02-r1-prereq-package-r1-20261229",
    "/workspace/downloads/iaas-c1-feasibility-check-20261229",
    "/workspace/downloads/iaas-real-execution-bridge-01",
    "/workspace/downloads/iaas-real-execution-bridge-01-r1",
    "/workspace/downloads/iaas-real-execution-bridge-01-r2",
    "/workspace/downloads/iaas-real-execution-bridge-01-r3",
    "/workspace/downloads/iaas-real-execution-bridge-01-r4",
    "/workspace/downloads/iaas-real-execution-bridge-01-r5",
    "/workspace/downloads/iaas-real-execution-bridge-01-r6",
    "/workspace/downloads/iaas-real-execution-bridge-01-r7",
    "/workspace/downloads/iaas-real-execution-bridge-01-r8",
    "/workspace/.tmp/iaas_bridge_01",
    "/workspace/.tmp/iaas_bridge_01_r5",
    "/workspace/.tmp/iaas_bridge_01_r5_pilot015_stage",
    "/workspace/.tmp/iaas_bridge_01_r6",
    "/workspace/.tmp/iaas_bridge_01_r6_pilot016_stage",
    "/workspace/.tmp/iaas_bridge_01_r7",
    "/workspace/.tmp/iaas_bridge_01_r7_pilot017_stage",
    "/workspace/.tmp/iaas_bridge_01_r8",
    "/workspace/.tmp/iaas_bridge_01_r8_pilot018_stage",
    "/workspace/.tmp/iaas_bridge_01_r1",
    "/workspace/.tmp/iaas_bridge_01_r2",
    "/workspace/.tmp/iaas_bridge_01_r2_trial",
    "/workspace/.tmp/iaas_bridge_01_r2_prefix",
    "/workspace/.tmp/iaas_bridge_01_r3",
    "/workspace/.tmp/iaas_bridge_01_r3_trial",
    "/workspace/.tmp/iaas_bridge_01_r3_prefix",
    "/workspace/.tmp/iaas_bridge_01_r4",
    "/workspace/.tmp/iaas_bridge_01_r4_trial",
    "/workspace/.tmp/iaas_bridge_01_r4_prefix",
    "/workspace/.tmp/iaas_transition_01",
    "/workspace/.tmp/iaas_offline_e2e_01",
    "/workspace/.tmp/iaas_consumer_boundary_01",
    "/workspace/.tmp/iaas_trust_closure_01",
    "/workspace/.tmp/iaas_el_r1_remed",
    "/workspace/.tmp/iaas_execution_layer_01",
    "/workspace/.tmp/iaas_execution_layer_r1",
    "/workspace/.tmp/iaas_verify_prep_01",
    "/workspace/dart",
    "/workspace/iaas-interop",
    "/tmp",
)

# R1 files overwritten by the R2 runner at 2026-12-30 08:49 KST (incident record — kept).
R2_WRITE_INCIDENT_RECORD: dict = {
    "occurred_at_kst": "2026-12-30T08:49:00+09:00",
    "stage": "R2 initial runner output path constant still pointed to R1 folder",
    "affected_root": "/workspace/downloads/iaas-real-execution-bridge-01-r1",
    "affected_files": ["test-results.json", "test-log.txt", "requirements-trace.json",
                       "trace-consistency-check.json"],
    "affected_count": 4,
    "byte_restore_reported": True,
    "original_write_prohibition_complied": False,
    "incident_disclosed": True,
    "recurrence_prevention": "bridge_output_guard.assert_output_root/assert_write_target + "
                             "guarded_create_text (O_EXCL + file object identity); R3 OUT-01~06, "
                             "R4 OUT-01~10, R5 OUT-11~15, R6 OUT-14~15 + R6-OWN/CLN, "
                             "R7 OUT-14~15 + R7-OWN/CLN (active anchor + fail-safe preserve), "
                             "R8 R8-FA/R8-REC/R8-OWN/R8-POST (acceptance contract: mandatory separate row), "
                             "R8.1 R8-FA-02 strict field comparison subcases (key presence/type/value)",
    "r3_new_protected_write_incidents_reported": 0,
    "r4_new_protected_write_incidents_reported": 0,
    "r5_new_protected_write_incidents_reported": 0,
    "r6_new_protected_write_incidents_reported": 0,
    "r7_new_protected_write_incidents_reported": 0,
    "r8_new_protected_write_incidents_reported": 0,
    "r8_1_new_protected_write_incidents_reported": 0,
}

# R3 new protected-write incident record status (carried forward, not an incident).
R3_INCIDENT_STATUS_NOTE = (
    "R3 reported 0 new protected-write incidents (0/0/0 before/after and post-validation); "
    "the historical R2 08:49 KST incident record above is preserved unchanged in violation status."
)
# R4 new protected-write incident record status (carried forward, not an incident).
R4_INCIDENT_STATUS_NOTE = (
    "R4 reported 0 new protected-write incidents (0/0/0 before/after and post-validation); "
    "the R4 cleanup-path defect (REB5-N02) was a static code finding, not an observed incident."
)
# R5 new protected-write incident record status (carried forward, not an incident).
R5_INCIDENT_STATUS_NOTE = (
    "R5 reported 0 new protected-write incidents (0/0/0 before/after and post-validation); "
    "the R6-N01/N02 ownership and cleanup findings were static code findings, not observed incidents."
)
# R6 new protected-write incident record status (carried forward, not an incident).
R6_INCIDENT_STATUS_NOTE = (
    "R6 reported 0 new protected-write incidents (0/0/0 before/after and post-validation); "
    "the REB7-N01/N02/N03 findings were static code / evaluation-contract findings, not observed incidents."
)
# R7 new protected-write incident record status (carried forward, not an incident).
R7_INCIDENT_STATUS_NOTE = (
    "R7 reported 0 new protected-write incidents (0/0/0 before/after and final post-validation); "
    "REB7-N01/N02/N03 are closed by code correction with pre-fix reproduction evidence, not observed incidents."
)
# R8 new protected-write incident record status (carried forward, not an incident).
R8_INCIDENT_STATUS_NOTE = (
    "R8 reported 0 new protected-write incidents (0/0/0 before/after and final 835-entry post-validation); "
    "REB8-N01 and REB8-OBS-01~03 are closed by limited code correction with pre-fix reproduction evidence, "
    "not observed incidents."
)
# R8.1 new protected-write incident record status (carried forward, not an incident).
R8_1_INCIDENT_STATUS_NOTE = (
    "R8.1 reported 0 new protected-write incidents (0/0/0 before/after and final 870-entry post-validation); "
    "REB9-N01 is closed by the minimal strict comparison correction with pre-fix reproduction evidence, "
    "and REB9-OBS-01~03 are corrected in the same bundle — not observed incidents."
)

# REB4-OBS-02 — R3 report start-time errata.  The R3 originals are NOT modified; the correction
# is stated here and in 00-BRIDGE-01-R5-REPORT.md (errata section) on the basis of the raw records.
R3_START_TIME_ERRATA: dict = {
    "finding": "REB4-OBS-02",
    "subject": "IAAS-REAL-EXECUTION-BRIDGE-01-R3 synthetic test start time",
    "r3_report_stated_kst": "13:01:15",
    "raw_record_stated_kst": "13:01:11",
    "r3_test_results_started_at_kst": "2026-12-30T13:01:11+09:00",
    "r3_test_log_first_line_prefix": "13:01:11.408",
    "end_kst_agreed": "13:02:09",
    "corrected_value_kst": "13:01:11",
    "basis": "R3 test-results.json started_at_kst and test-log.txt first line (raw records); "
             "R3 report line 124 (13:01:15) is a typographical error only",
    "r3_originals_modified": False,
    "errata_scope": "REPORT_ONLY_CORRECTION_RAW_RECORDS_UNCHANGED",
}

# REB5-OBS-02 — R4 pre-fix counterexample N06 field-meaning errata (R4 originals NOT modified).
# The R4 counterexample JSON field `uncertainty_transition_failed` was computed as
# `"INJECTED_PREFIX_R4_UNCERTAIN_RECORD_FAILURE" in json.dumps(summary)` — i.e. it reported whether
# the failure string was EXPOSED in the returned summary (the R3 pipeline swallowed the exception,
# so the string never appeared -> false), not whether the transition failure was injected/occurred.
R4_N06_COUNTEREXAMPLE_FIELD_ERRATA: dict = {
    "finding": "REB5-OBS-02",
    "subject": "R4 pre-fix counterexample REB4-N06 (pre-fix-counterexamples-r4.json L138-167) field meaning",
    "r4_record_file": "/workspace/downloads/iaas-real-execution-bridge-01-r4/pre-fix-counterexamples-r4.json",
    "r4_record_field": "observation.uncertainty_transition_failed",
    "r4_record_value": False,
    "what_the_r4_field_actually_measured": "FAILURE_STRING_EXPOSED_IN_RETURNED_SUMMARY",
    "separated_observations": {
        "transition_failure_injected": True,
        "transition_failure_injection": "wrapper mark_uncertain raised RuntimeError('INJECTED_PREFIX_R4_UNCERTAIN_RECORD_FAILURE')",
        "transition_attempts": 1,
        "transition_failure_directly_observed": True,
        "failure_string_exposed_in_returned_summary": False,
        "reread_persistent_state_after": "RUNNING",
        "r3_explicitly_terminated_reported": True,
    },
    "validity_note": ("N06 반례 자체는 유효하다: 반환 explicitly_terminated=true ↔ 영속 상태 RUNNING의 직접 모순. "
                      "다만 uncertainty_transition_failed=false 는 전이 성공이 아니라 오류 문자열 미노출을 뜻한다."),
    "recording_method": "NEW_SEPARATE_RECORD (r4-counterexample-field-errata.json); R4 원본 JSON 무수정",
    "r4_original_modified": False,
}


class OutputRootGuardError(PermissionError):
    """Hard-fail guard error (rc 78 by convention).

    `.cleanup` carries the failure-cleanup record (REB5-N02) when the error was raised from a
    guarded create/replace failure path.
    """

    def __init__(self, code: str, detail: str = "", *, cleanup: dict | None = None,
                 claim_evaluation: dict | None = None):
        self.code = code
        self.detail = detail
        self.cleanup = cleanup
        self.claim_evaluation = claim_evaluation
        super().__init__(f"{code}:{detail}" if detail else code)


def _norm(path: str) -> str:
    return os.path.normpath(os.path.abspath(path))


def _real(path: str) -> str:
    return os.path.realpath(_norm(path))


def is_under(path: str, root: str) -> bool:
    p = os.path.normpath(path)
    r = os.path.normpath(root)
    if p == r:
        return True
    return p.startswith(r.rstrip("/") + "/")


def _protected_hits(real_path: str, extra: tuple[str, ...] = ()) -> list[str]:
    roots = list(PROTECTED_ROOTS) + [os.path.realpath(x) for x in extra] + list(extra)
    return [r for r in roots if is_under(real_path, os.path.realpath(r)) or is_under(real_path, r)]


def check_output_root(path: str | None, *, protected_extra: tuple[str, ...] = ()) -> dict:
    """Validate an output root without touching the filesystem (no mkdir)."""
    if path is None or not str(path).strip():
        return {"ok": False, "code": "OUTPUT_ROOT_REQUIRED", "detail": "--output-root is mandatory",
                "output_root": None}
    raw = str(path)
    if not os.path.isabs(raw):
        return {"ok": False, "code": "OUTPUT_ROOT_NOT_ABSOLUTE", "detail": raw, "output_root": None}
    lit = _norm(raw)
    real = _real(raw)
    # lexical or resolved path inside a protected root -> fail
    hits = _protected_hits(real, protected_extra)
    if hits or any(is_under(lit, p) for p in list(PROTECTED_ROOTS) + list(protected_extra)):
        return {"ok": False, "code": "OUTPUT_ROOT_IS_PROTECTED", "detail": f"{lit} -> {real}",
                "protected_hit": (hits[0] if hits else lit), "output_root": None}
    allowed_real = [os.path.realpath(a) for a in R8_1_ALLOWED_ROOTS]
    allowed_lit = [_norm(a) for a in R8_1_ALLOWED_ROOTS]
    if not any(is_under(real, a) for a in allowed_real):
        # distinguish separator-less prefix confusion from a plain disallowed path
        if any(real.startswith(a) and not is_under(real, a) for a in allowed_real + allowed_lit):
            return {"ok": False, "code": "OUTPUT_ROOT_PREFIX_CONFUSION", "detail": f"{lit} -> {real}",
                    "output_root": None}
        return {"ok": False, "code": "OUTPUT_ROOT_NOT_ALLOWED",
                "detail": f"{lit} -> {real}; allowed={list(R8_1_ALLOWED_ROOTS)}", "output_root": None}
    if not any(is_under(lit, a) for a in allowed_lit):
        # lexical path started inside allowed root but realpath escaped via a symlink
        return {"ok": False, "code": "OUTPUT_ROOT_SYMLINK_ESCAPE", "detail": f"{lit} -> {real}",
                "output_root": None}
    return {"ok": True, "code": "OUTPUT_ROOT_ALLOWED", "output_root": real, "lexical": lit}


def assert_output_root(path: str | None, *, protected_extra: tuple[str, ...] = ()) -> str:
    res = check_output_root(path, protected_extra=protected_extra)
    if not res["ok"]:
        raise OutputRootGuardError(res["code"], str(res.get("detail", "")))
    return res["output_root"]


def check_write_target(target: str | os.PathLike[str], output_root: str,
                       *, protected_extra: tuple[str, ...] = ()) -> dict:
    """Validate ONE write/delete/overwrite target against an already-validated output root."""
    try:
        root_real = assert_output_root(output_root, protected_extra=protected_extra)
    except OutputRootGuardError as exc:
        return {"ok": False, "code": f"OUTPUT_ROOT_INVALID:{exc.code}", "target": str(target)}
    raw = os.fspath(target)
    if not raw or not os.path.isabs(raw):
        return {"ok": False, "code": "WRITE_TARGET_NOT_ABSOLUTE", "target": raw}
    lit = _norm(raw)
    real = _real(raw)
    if ".." in raw.split("/"):
        return {"ok": False, "code": "WRITE_TARGET_TRAVERSAL", "target": raw}
    hits = _protected_hits(real, protected_extra)
    if hits or any(is_under(lit, p) for p in list(PROTECTED_ROOTS) + list(protected_extra)):
        return {"ok": False, "code": "WRITE_TARGET_PROTECTED", "target": lit,
                "resolved": real, "protected_hit": (hits[0] if hits else lit)}
    if not is_under(real, root_real) or not is_under(lit, _norm(output_root)):
        return {"ok": False, "code": "WRITE_TARGET_OUTSIDE_OUTPUT_ROOT", "target": lit,
                "resolved": real, "output_root": root_real}
    return {"ok": True, "code": "WRITE_TARGET_ALLOWED", "target": lit, "resolved": real}


def assert_write_target(target: str | os.PathLike[str], output_root: str,
                        *, protected_extra: tuple[str, ...] = ()) -> str:
    res = check_write_target(target, output_root, protected_extra=protected_extra)
    if not res["ok"]:
        raise OutputRootGuardError(res["code"], f"{res.get('target')} -> {res.get('resolved', '')}")
    return res["resolved"]


def verify_open_file_object(fd: int, validated_resolved_path: str) -> dict:
    """REB4-N04 — verify the OPENED file object is the regular file at the validated path.

    Checks: (1) fstat is a regular file; (2) fstat (dev, ino) == stat(validated path)
    (dev, ino); (3) when /proc/self/fd is readable, the opened fd link resolves to the
    validated path.  Returns {"ok", "codes", "dev", "ino", "proc_fd_path"}.
    """
    codes: list[str] = []
    try:
        fst = os.fstat(fd)
    except OSError as exc:
        return {"ok": False, "codes": [f"FSTAT_FAILED:{type(exc).__name__}:{exc}"], "dev": None, "ino": None,
                "proc_fd_path": None}
    if not _stat.S_ISREG(fst.st_mode):
        codes.append("WRITE_TARGET_NOT_REGULAR_FILE")
    proc_fd_path = None
    try:
        proc_fd_path = os.readlink(f"/proc/self/fd/{fd}")
    except OSError:
        proc_fd_path = None
    if proc_fd_path is not None:
        if _norm(proc_fd_path) != _norm(validated_resolved_path):
            codes.append("FILE_OBJECT_IDENTITY_MISMATCH:PROC_FD_PATH")
    else:
        codes.append("FILE_OBJECT_IDENTITY_PROC_FD_UNAVAILABLE")
    try:
        pst = os.stat(validated_resolved_path)
        if (pst.st_dev, pst.st_ino) != (fst.st_dev, fst.st_ino):
            codes.append("FILE_OBJECT_IDENTITY_MISMATCH:DEV_INO")
    except OSError as exc:
        codes.append(f"FILE_OBJECT_STAT_PATH_FAILED:{type(exc).__name__}")
    return {"ok": not codes, "codes": codes, "dev": int(fst.st_dev), "ino": int(fst.st_ino),
            "proc_fd_path": proc_fd_path}


def _write_all(fd: int, data: bytes) -> None:
    view = memoryview(data)
    while view:
        n = os.write(fd, view)
        if n <= 0:
            raise OSError("SHORT_WRITE")
        view = view[n:]


def _capture_opened_identity(fd: int) -> dict | None:
    """REB5-N02 — identity of the file object we just opened (O_EXCL => it is ours)."""
    try:
        fst = os.fstat(fd)
    except OSError:
        return None
    return {"dev": int(fst.st_dev), "ino": int(fst.st_ino),
            "regular": bool(_stat.S_ISREG(fst.st_mode))}


def _open_parent_dirfd(parent: str) -> int:
    """Pin the parent directory object with O_DIRECTORY|O_NOFOLLOW (REB7-N02 read-only observation)."""
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    return os.open(parent, flags)


def _cleanup_created_file(*, fd: int | None, path: str, opened_identity: dict | None) -> dict:
    """REB7-N02 (option A fail-safe) — SINGLE owner of failure-path FD lifetime and cleanup outcome.

    Automatic deletion is ABANDONED: a name-based unlink cannot be atomically bound to the
    verified file object (fd identity and name are different identifiers), so this helper NEVER
    renames, NEVER unlinks and NEVER restores.  It only performs a READ-ONLY observation of the
    path through a pinned parent dirfd (O_DIRECTORY|O_NOFOLLOW + lstat relative to dirfd),
    records the observed state, and reports:

      * outcome = PRESERVED_UNCERTAIN
      * delete_status / delete_attempted = DELETE_NOT_ATTEMPTED / False
      * deletion / rename / chmod: none (automatic_deletion_performed = False)
      * link_count_observation / link_count_anomaly (an anomaly is never removal success)
      * independent_confirmation_required = True

    The creation fd is closed here (single owner of FD lifetime) — including when the path was
    swapped by another process: the foreign object at the path is untouched.
    """
    cleanup: dict = {
        "performed": True,
        "cleanup_policy_id": FILE_OBJECT_CLEANUP_POLICY["policy_id"],
        "prefer_preserve_and_report_over_unproven_automatic_deletion": True,
        "path": path,
        "opened_identity": opened_identity,
        "observed_identity": None,
        "fd_closed_in_cleanup": False,
        "outcome": CLEANUP_STATUS_PRESERVED_UNCERTAIN,
        "delete_status": CLEANUP_STATUS_DELETE_NOT_ATTEMPTED,
        "delete_attempted": False,
        "delete_call_error": None,
        "removed": False,
        "residual_preserved": False,
        "link_count_observation": None,
        "link_count_anomaly": None,
        "independent_confirmation_required": True,
        "policy": "REB7-N02-PRESERVE_AND_REPORT_OVER_UNPROVEN_AUTOMATIC_DELETION",
        "cleanup_mechanism": "READ_ONLY_DIRFD_OBSERVATION_ONLY_NO_RENAME_NO_UNLINK",
        "quarantine_restore_performed": False,
        "automatic_deletion_performed": False,
        "target_integrity_proven_safe_for_auto_deletion": False,
        "dirfd_opened": False,
        "preservation_observation": None,
        "observation_error": None,
    }
    ident_ok = (isinstance(opened_identity, dict)
                and isinstance(opened_identity.get("dev"), int) and not isinstance(opened_identity.get("dev"), bool)
                and isinstance(opened_identity.get("ino"), int) and not isinstance(opened_identity.get("ino"), bool)
                and opened_identity.get("regular") is True)
    dirfd = None
    try:
        # link count of the file object we opened (before close) — anomaly is recorded, never success
        if fd is not None:
            try:
                hst = os.fstat(fd)
                cleanup["link_count_observation"] = int(hst.st_nlink)
                cleanup["link_count_anomaly"] = bool(int(hst.st_nlink) != 1)
            except OSError:
                cleanup["link_count_observation"] = None
                cleanup["link_count_anomaly"] = None
        if not ident_ok:
            cleanup["preservation_observation"] = "OPENED_IDENTITY_UNAVAILABLE"
            cleanup["observation_error"] = "OPENED_IDENTITY_UNAVAILABLE"
            cleanup["residual_preserved"] = bool(os.path.lexists(path))
            return cleanup
        parent = os.path.dirname(path)
        name = os.path.basename(path)
        if not parent or name in ("", ".", ".."):
            cleanup["preservation_observation"] = "CLEANUP_PATH_INVALID"
            cleanup["residual_preserved"] = bool(os.path.lexists(path))
            return cleanup
        try:
            dirfd = _open_parent_dirfd(parent)
            cleanup["dirfd_opened"] = True
        except FileNotFoundError:
            cleanup["preservation_observation"] = "PARENT_DIRECTORY_MISSING"
            cleanup["observation_error"] = "FileNotFoundError"
            cleanup["residual_preserved"] = False
            return cleanup
        except OSError as exc:
            cleanup["preservation_observation"] = "OBSERVATION_UNAVAILABLE"
            cleanup["observation_error"] = f"DIRFD_OPEN_FAILED:{type(exc).__name__}"
            cleanup["residual_preserved"] = bool(os.path.lexists(path))
            return cleanup
        try:
            lst = os.stat(name, dir_fd=dirfd, follow_symlinks=False)
        except FileNotFoundError:
            cleanup["preservation_observation"] = "PATH_MISSING_NOT_REMOVED_BY_THIS_CLEANUP"
            cleanup["residual_preserved"] = False
            return cleanup
        except OSError as exc:
            cleanup["preservation_observation"] = "OBSERVATION_UNAVAILABLE"
            cleanup["observation_error"] = f"DIRFD_LSTAT_FAILED:{type(exc).__name__}"
            cleanup["residual_preserved"] = bool(os.path.lexists(path))
            return cleanup
        obs = {"dev": int(lst.st_dev), "ino": int(lst.st_ino), "nlink": int(lst.st_nlink),
               "regular": bool(_stat.S_ISREG(lst.st_mode)), "symlink": bool(_stat.S_ISLNK(lst.st_mode))}
        cleanup["observed_identity"] = obs
        if obs["symlink"]:
            obs_code = "PATH_NOW_SYMLINK"
        elif not obs["regular"]:
            obs_code = "PATH_NOT_REGULAR_FILE"
        elif (obs["dev"], obs["ino"]) == (opened_identity["dev"], opened_identity["ino"]):
            obs_code = "PATH_HOLDS_OUR_OPENED_OBJECT"
        else:
            obs_code = "PATH_HOLDS_OTHER_OBJECT"
        cleanup["preservation_observation"] = obs_code
        cleanup["residual_preserved"] = True  # an entry remains at the path (never removed by cleanup)
        if cleanup["link_count_anomaly"]:
            cleanup["preservation_observation"] = obs_code + "|LINK_COUNT_ANOMALY_OBSERVED"
        return cleanup
    finally:
        if dirfd is not None:
            try:
                os.close(dirfd)
            except OSError:
                pass
        if fd is not None:
            try:
                os.close(fd)
                cleanup["fd_closed_in_cleanup"] = True
            except OSError:
                cleanup["fd_closed_in_cleanup"] = False
        _CLEANUP_EVENTS.append(dict(cleanup))


def _active_claim_guard(work_unit_id: str | None, work_unit_anchor: object | None, *, where: str,
                        p: str | None = None) -> dict:
    """REB7-N01 — refuse a caller claim that is not compatible with the ACTIVE internal anchor."""
    claim = evaluate_work_unit_claim(claimed_work_unit_id=work_unit_id, work_unit_anchor=work_unit_anchor)
    if claim["compatible"]:
        return claim
    reason = claim["reason"]
    if where == "replace":
        code = ("WRITE_REPLACE_OWNERSHIP_INACTIVE_ANCHOR"
                if reason == "WORK_UNIT_CLAIM_INACTIVE_ANCHOR"
                else "WRITE_REPLACE_OWNERSHIP_OTHER_WORK_UNIT")
    else:
        code = reason if reason in ("WORK_UNIT_CLAIM_NOT_ACTIVE", "WORK_UNIT_CLAIM_INACTIVE_ANCHOR") else "WORK_UNIT_CLAIM_NOT_ACTIVE"
    raise OutputRootGuardError(code, f"{p}:claim={work_unit_id!r} active={ACTIVE_WORK_UNIT_ID} "
                                     f"anchor_is_active_instance={claim['anchor_is_active_instance']}",
                               claim_evaluation=claim)


def _create_guarded(p: str, real: str, data: bytes, *, work_unit_id: str | None = None,
                    work_unit_anchor: object | None = None) -> dict:
    # REB7-N01: the caller claim is checked FIRST and can only refuse — authority is the ACTIVE anchor.
    _active_claim_guard(work_unit_id, work_unit_anchor, where="create", p=p)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(p, flags, 0o644)
    except FileExistsError:
        raise OutputRootGuardError("WRITE_TARGET_ALREADY_EXISTS_EXCLUSIVE_CREATE_REQUIRED", p)
    except OSError as exc:
        import errno
        if exc.errno in (errno.ELOOP, errno.EISDIR, errno.ENOTDIR):
            raise OutputRootGuardError("WRITE_TARGET_SYMLINK_OR_NON_FILE_REFUSED", f"{p}:{exc}")
        raise OutputRootGuardError("WRITE_TARGET_OPEN_FAILED", f"{p}:{type(exc).__name__}:{exc}")
    opened_identity = _capture_opened_identity(fd)
    try:
        try:
            ident = verify_open_file_object(fd, real)
            if not ident["ok"]:
                raise OutputRootGuardError("FILE_OBJECT_IDENTITY_VERIFICATION_FAILED",
                                           ";".join(ident["codes"]))
            _write_all(fd, data)
            os.fsync(fd)
            fst = os.fstat(fd)
            if fst.st_size != len(data):
                raise OutputRootGuardError("WRITE_SIZE_READBACK_MISMATCH",
                                           f"{fst.st_size}!={len(data)}")
            _OWNED_FILE_IDENTITIES[_norm(real)] = {
                "path": _norm(real), "dev": ident["dev"], "ino": ident["ino"],
                "work_unit_id": ACTIVE_WORK_UNIT_ID, "generation": WORK_UNIT_GENERATION,
                "activation_token": ACTIVE_WORK_UNIT_ACTIVATION_TOKEN, "anchor_active": True,
                "anchor_source": _ACTIVE_WORK_UNIT_ANCHOR.source,
                "recorded_epoch": time.time(),
                "source": "GUARD_EXCLUSIVE_CREATE_WORK_UNIT_REGISTRY",
            }
            return {"ok": True, "path": p, "resolved": real, "dev": ident["dev"], "ino": ident["ino"],
                    "proc_fd_path": ident["proc_fd_path"], "bytes": len(data),
                    "sha256": hashlib.sha256(data).hexdigest(),
                    "exclusive_create": True, "file_object_verified": True,
                    "work_unit_id": ACTIVE_WORK_UNIT_ID, "generation": WORK_UNIT_GENERATION,
                    "anchor_bound": True,
                    "ownership_recorded_in_work_unit_registry": True}
        except BaseException as exc:
            # REB7-N02: single cleanup owner — fd close + read-only observation + PRESERVED_UNCERTAIN.
            # No deletion/rename is attempted; the incomplete artifact is preserved and reported.
            cleanup = _cleanup_created_file(fd=fd, path=p, opened_identity=opened_identity)
            fd = None   # fd lifetime already owned/closed by the cleanup helper
            if isinstance(exc, OutputRootGuardError):
                exc.cleanup = cleanup
            else:
                try:
                    exc.cleanup_record = cleanup  # type: ignore[attr-defined]
                except Exception:
                    pass
            raise
    finally:
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass


def stat_is_regular(st: os.stat_result) -> bool:
    return _stat.S_ISREG(st.st_mode)


def guarded_create_text(path: str | os.PathLike[str], text: str, output_root: str, *,
                        protected_extra: tuple[str, ...] = (), encoding: str = "utf-8",
                        work_unit_id: str | None = None,
                        work_unit_anchor: object | None = None) -> dict:
    """REB4-N04 + REB7-N01 — exclusive create + file-object identity + ACTIVE anchor registry record."""
    _active_claim_guard(work_unit_id, work_unit_anchor, where="create", p=os.fspath(path))
    real = assert_write_target(path, output_root, protected_extra=protected_extra)
    p = _norm(os.fspath(path))
    parent = os.path.dirname(p)
    os.makedirs(parent, exist_ok=True)
    # parent must still resolve inside the validated output root
    root_real = assert_output_root(output_root, protected_extra=protected_extra)
    if not is_under(_real(parent), root_real):
        raise OutputRootGuardError("WRITE_PARENT_OUTSIDE_OUTPUT_ROOT", parent)
    if not is_under(_real(p), root_real):
        raise OutputRootGuardError("WRITE_TARGET_SYMLINK_ESCAPE", p)
    return _create_guarded(p, _real(p), text.encode(encoding), work_unit_id=work_unit_id,
                           work_unit_anchor=work_unit_anchor)


def guarded_create_bytes(path: str | os.PathLike[str], data: bytes, output_root: str, *,
                         protected_extra: tuple[str, ...] = (),
                         work_unit_id: str | None = None,
                         work_unit_anchor: object | None = None) -> dict:
    _active_claim_guard(work_unit_id, work_unit_anchor, where="create", p=os.fspath(path))
    real = assert_write_target(path, output_root, protected_extra=protected_extra)
    p = _norm(os.fspath(path))
    parent = os.path.dirname(p)
    os.makedirs(parent, exist_ok=True)
    root_real = assert_output_root(output_root, protected_extra=protected_extra)
    if not is_under(_real(parent), root_real):
        raise OutputRootGuardError("WRITE_PARENT_OUTSIDE_OUTPUT_ROOT", parent)
    if not is_under(_real(p), root_real):
        raise OutputRootGuardError("WRITE_TARGET_SYMLINK_ESCAPE", p)
    return _create_guarded(p, _real(p), data, work_unit_id=work_unit_id, work_unit_anchor=work_unit_anchor)


def guarded_replace_text(path: str | os.PathLike[str], text: str, output_root: str, *,
                         protected_extra: tuple[str, ...] = (), encoding: str = "utf-8",
                         owned_identity: dict | None = None,
                         work_unit_id: str | None = None,
                         work_unit_anchor: object | None = None) -> dict:
    """REB7-N01 — explicit replace of an existing artifact owned by the ACTIVE work unit anchor.

    Ownership is established ONLY by the guard's independent ownership registry record
    `(path, dev, ino, work_unit_id, activation_token)` written when this guard exclusively
    created the path under the guard-internal ACTIVE anchor:
      * any caller `work_unit_id` / `work_unit_anchor` is a CLAIM: a non-active id is refused
        (WRITE_REPLACE_OWNERSHIP_OTHER_WORK_UNIT), an inactive anchor object is refused even when
        it repeats the active id string (WRITE_REPLACE_OWNERSHIP_INACTIVE_ANCHOR);
      * no registry record for the path -> WRITE_REPLACE_OWNERSHIP_UNCONFIRMED (file untouched);
      * registry record belongs to a different work unit id -> WRITE_REPLACE_OWNERSHIP_OTHER_WORK_UNIT;
      * registry record has the same id string but an inactive/other activation token ->
        WRITE_REPLACE_OWNERSHIP_INACTIVE_ANCHOR;
      * current object (dev, ino) != registry record -> WRITE_REPLACE_OWNERSHIP_MISMATCH.
    A caller-supplied `owned_identity` = {"dev", "ino"} is NEVER ownership evidence; it is only an
    auxiliary expectation checked after the registry record matched. FD lifetime after open is
    kept in a finally block (also on exceptions after replace opened the file).
    """
    claim = _active_claim_guard(work_unit_id, work_unit_anchor, where="replace", p=os.fspath(path))
    real = assert_write_target(path, output_root, protected_extra=protected_extra)
    p = _norm(os.fspath(path))
    norm_real = _norm(real)
    recorded = _OWNED_FILE_IDENTITIES.get(norm_real)
    recorded_ok = (isinstance(recorded, dict)
                   and recorded.get("path") == norm_real
                   and isinstance(recorded.get("dev"), int) and not isinstance(recorded.get("dev"), bool)
                   and isinstance(recorded.get("ino"), int) and not isinstance(recorded.get("ino"), bool)
                   and isinstance(recorded.get("work_unit_id"), str)
                   and isinstance(recorded.get("activation_token"), str))
    if not recorded_ok:
        raise OutputRootGuardError("WRITE_REPLACE_OWNERSHIP_UNCONFIRMED",
                                   f"{p}:no_guard_work_unit_registry_record")
    if recorded.get("work_unit_id") != ACTIVE_WORK_UNIT_ID:
        raise OutputRootGuardError(
            "WRITE_REPLACE_OWNERSHIP_OTHER_WORK_UNIT",
            f"{p}:record_work_unit={recorded.get('work_unit_id')} active={ACTIVE_WORK_UNIT_ID}")
    if (recorded.get("activation_token") != ACTIVE_WORK_UNIT_ACTIVATION_TOKEN
            or recorded.get("anchor_active") is not True):
        raise OutputRootGuardError(
            "WRITE_REPLACE_OWNERSHIP_INACTIVE_ANCHOR",
            f"{p}:record activation token does not belong to the ACTIVE guard anchor "
            f"(same work_unit_id string={recorded.get('work_unit_id')!r} is not authority)")
    ownership = {"path": norm_real, "dev": int(recorded["dev"]), "ino": int(recorded["ino"]),
                 "work_unit_id": ACTIVE_WORK_UNIT_ID, "source": "GUARD_WORK_UNIT_OWNERSHIP_REGISTRY"}
    supplied = owned_identity if isinstance(owned_identity, dict) else None
    if supplied is not None and (isinstance(supplied.get("dev"), int)
                                 and isinstance(supplied.get("ino"), int)
                                 and not isinstance(supplied.get("dev"), bool)
                                 and not isinstance(supplied.get("ino"), bool)):
        if (int(supplied["dev"]), int(supplied["ino"])) != (ownership["dev"], ownership["ino"]):
            raise OutputRootGuardError(
                "WRITE_REPLACE_OWNERSHIP_MISMATCH",
                f"{p}:caller_auxiliary=({int(supplied['dev'])},{int(supplied['ino'])}) "
                f"registry=({ownership['dev']},{ownership['ino']})")
    try:
        lst = os.lstat(p)
    except FileNotFoundError:
        raise OutputRootGuardError("WRITE_REPLACE_REQUIRES_EXISTING_REGULAR_FILE", p)
    if _stat.S_ISLNK(lst.st_mode):
        raise OutputRootGuardError("WRITE_TARGET_SYMLINK_REFUSED", p)
    if not _stat.S_ISREG(lst.st_mode):
        raise OutputRootGuardError("WRITE_TARGET_NOT_REGULAR_FILE", p)
    if (int(lst.st_dev), int(lst.st_ino)) != (ownership["dev"], ownership["ino"]):
        raise OutputRootGuardError(
            "WRITE_REPLACE_OWNERSHIP_MISMATCH",
            f"{p}:current=({int(lst.st_dev)},{int(lst.st_ino)}) owned=({ownership['dev']},{ownership['ino']})")
    # REB8-OBS-01: encode BEFORE opening the FD.  An encoding failure (UnicodeEncodeError /
    # LookupError for an unsupported encoding) therefore happens with NO file descriptor open —
    # zero FD leak and the existing file content is never touched (open happens only below).
    data = text.encode(encoding)
    flags = os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(p, flags)
    except OSError as exc:
        raise OutputRootGuardError("WRITE_TARGET_OPEN_FAILED", f"{p}:{type(exc).__name__}:{exc}")
    result: dict | None = None
    replace_exc: BaseException | None = None
    fd_closed = False
    # From the instant the FD is open, everything (identity verification, write, fsync and any
    # exception) is inside try/finally: the FD is always closed on every exit path.
    try:
        ident = verify_open_file_object(fd, real)
        if not ident["ok"]:
            raise OutputRootGuardError("FILE_OBJECT_IDENTITY_VERIFICATION_FAILED", ";".join(ident["codes"]))
        if (ident["dev"], ident["ino"]) != (ownership["dev"], ownership["ino"]):
            raise OutputRootGuardError("WRITE_REPLACE_OWNERSHIP_MISMATCH_AFTER_OPEN",
                                       f"{p}:opened=({ident['dev']},{ident['ino']})")
        os.ftruncate(fd, 0)
        os.lseek(fd, 0, os.SEEK_SET)
        _write_all(fd, data)
        os.fsync(fd)
        _OWNED_FILE_IDENTITIES[norm_real] = {
            "path": norm_real, "dev": ident["dev"], "ino": ident["ino"],
            "work_unit_id": ACTIVE_WORK_UNIT_ID, "generation": WORK_UNIT_GENERATION,
            "activation_token": ACTIVE_WORK_UNIT_ACTIVATION_TOKEN, "anchor_active": True,
            "anchor_source": _ACTIVE_WORK_UNIT_ANCHOR.source,
            "recorded_epoch": time.time(),
            "source": "GUARD_REPLACE_OWNED_WORK_UNIT_REGISTRY"}
        result = {"ok": True, "path": p, "resolved": real, "dev": ident["dev"], "ino": ident["ino"],
                  "proc_fd_path": ident["proc_fd_path"], "bytes": len(data),
                  "sha256": hashlib.sha256(data).hexdigest(),
                  "exclusive_create": False, "file_object_verified": True,
                  "ownership_verified": True, "ownership_source": ownership["source"],
                  "work_unit_id": ACTIVE_WORK_UNIT_ID, "generation": WORK_UNIT_GENERATION,
                  "anchor_bound": True, "claim_evaluated": claim,
                  "ownership_registry_record": dict(recorded),
                  "caller_identity_role": "AUXILIARY_ONLY_NOT_OWNERSHIP"}
    except BaseException as exc:
        replace_exc = exc
        raise
    finally:
        try:
            os.close(fd)
            fd_closed = True
        except OSError:
            fd_closed = False
        if replace_exc is not None:
            try:
                replace_exc.replace_fd_closed_in_finally = fd_closed  # type: ignore[attr-defined]
            except Exception:
                pass
    if result is not None:
        result["fd_closed_in_finally"] = fd_closed
    return result


def guarded_write_text(path: str | os.PathLike[str], text: str, output_root: str, *,
                       protected_extra: tuple[str, ...] = (), exclusive: bool = True,
                       owned_identity: dict | None = None,
                       work_unit_id: str | None = None,
                       work_unit_anchor: object | None = None) -> str:
    """Guard + write.  Default is EXCLUSIVE CREATE; exclusive=False -> owned replace (R7)."""
    if exclusive:
        rec = guarded_create_text(path, text, output_root, protected_extra=protected_extra,
                                  work_unit_id=work_unit_id, work_unit_anchor=work_unit_anchor)
    else:
        rec = guarded_replace_text(path, text, output_root, protected_extra=protected_extra,
                                   owned_identity=owned_identity, work_unit_id=work_unit_id,
                                   work_unit_anchor=work_unit_anchor)
    return rec["path"]


def require_cli_output_root(argv: list[str] | None, *, extra_parser=None,
                            protected_extra: tuple[str, ...] = ()) -> tuple[argparse.Namespace, str]:
    """Common CLI entry: parse --output-root (required) and hard-fail before any write.

    Exit-code contract (REB4-OBS-01): missing required argument -> argparse rc 2 (no write);
    guard refusal -> rc 78.
    """
    ap = argparse.ArgumentParser()
    ap.add_argument("--output-root", required=True)
    if extra_parser is not None:
        extra_parser(ap)
    args = ap.parse_args(argv)   # argparse exits with rc 2 on missing required argument
    try:
        root = assert_output_root(args.output_root, protected_extra=protected_extra)
    except OutputRootGuardError as exc:
        print(json.dumps({"ok": False, "guard_refused": True, "code": exc.code,
                          "detail": exc.detail, "output_root": args.output_root,
                          "exit_code_contract": EXIT_CODE_CONTRACT}, ensure_ascii=False))
        raise SystemExit(EXIT_POLICY_DENIED)
    return args, root


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="R8.1 output-root force guard CLI (no writes)")
    ap.add_argument("--output-root", required=True)
    ap.add_argument("--check-write", default=None)
    ap.add_argument("--protected-extra", action="append", default=[])
    args = ap.parse_args(argv)
    extra = tuple(args.protected_extra)
    root_res = check_output_root(args.output_root, protected_extra=extra)
    out = {"output_root_check": root_res, "incident_record": R2_WRITE_INCIDENT_RECORD,
           "r3_incident_status_note": R3_INCIDENT_STATUS_NOTE,
           "r4_incident_status_note": R4_INCIDENT_STATUS_NOTE,
           "r5_incident_status_note": R5_INCIDENT_STATUS_NOTE,
           "r6_incident_status_note": R6_INCIDENT_STATUS_NOTE,
           "r7_incident_status_note": R7_INCIDENT_STATUS_NOTE,
           "r8_incident_status_note": R8_INCIDENT_STATUS_NOTE,
           "r8_1_incident_status_note": R8_1_INCIDENT_STATUS_NOTE,
           "work_unit_id": WORK_UNIT_ID,
           "work_unit_anchor": _ACTIVE_WORK_UNIT_ANCHOR.describe(),
           "work_unit_anchor_policy": WORK_UNIT_ANCHOR_POLICY,
           "file_object_cleanup_policy": FILE_OBJECT_CLEANUP_POLICY,
           "replace_ownership_policy": REPLACE_OWNERSHIP_POLICY,
           "exit_code_contract": EXIT_CODE_CONTRACT}
    if args.check_write is not None:
        out["write_check"] = check_write_target(args.check_write, args.output_root, protected_extra=extra)
    ok = bool(root_res.get("ok")) and (args.check_write is None or out["write_check"].get("ok"))
    out["ok"] = ok
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return EXIT_OK if ok else EXIT_POLICY_DENIED


if __name__ == "__main__":
    raise SystemExit(main())
