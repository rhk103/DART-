#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""REB-R6-A (REB6-N01, REB6-N02) + REB-R5-A + REB4-N04 + REB4-OBS-01 — output-root force guard + exclusive file-object writes.

R6 (Astra Handover v14.5, PILOT-015, REB6-N01 High + REB6-N02 Medium) keeps the R5 guard structure
and closes the residual ownership and cleanup consistency gaps:

  * `--output-root` is a REQUIRED argument; only the current work-unit output root
        /workspace/downloads/iaas-real-execution-bridge-01-r6   (deliverables)
    or the R6 scratch root
        /workspace/.tmp/iaas_bridge_01_r6                       (synthetic sandbox)
    and their descendants are accepted (realpath, separator-aware prefix);
  * every protected path — including the R5 deliverables (37 files) and the R5 scratch roots,
    the 765-entry managed snapshot roots, R4/R3/R2/R1 deliverables and roots,
    CB-FINAL, READINESS R1~R4, EXEC-PRE R1, C1, original bridge-01, /workspace/dart, ... — is
    hard-refused BEFORE any mkdir/open/delete/overwrite;
  * every single write target is re-checked with assert_write_target();
  * NEW artifacts are created EXCLUSIVELY (O_CREAT|O_EXCL|O_NOFOLLOW) and the opened
    file object is verified (regular file, fstat dev/ino == stat(path), /proc/self/fd
    link resolves to the validated path) before any byte is written (REB4-N04);
  * REB5-N02: when creation fails after open (verification failure, write failure, any
    exception), the failure cleanup is ONE helper `_cleanup_created_file()` which owns both the
    FD lifetime and the cleanup decision:
      - the identity (dev, ino) of the file object we opened is captured with fstat right after
        os.open (O_EXCL guarantees the path did not exist before that open);
      - the path is unlinked ONLY when lstat(path) is a regular non-symlink file whose (dev, ino)
        equals that captured opened identity;
      - otherwise (identity unavailable, path now a symlink / non-regular / a different object)
        the object is PRESERVED and the residual is reported in the raised exception's
        `.cleanup` record (`residual_preserved=True`) — unresolved residue is never removed to
        make the count zero (residue 0 is not prioritized over safety);
  * REB6-N01 (R6-A): replacing an existing file (`guarded_replace_text`) is restricted to
    objects whose ownership is established INDEPENDENTLY by the guard's own work-unit ownership
    registry: a creation record `(path, dev, ino, work_unit_id)` captured when this guard
    exclusively created the path in THIS work unit. A caller-supplied `(dev, ino)` token is
    NEVER ownership evidence; it is at most an auxiliary expectation and is checked only after
    the registry record matched. An existing regular file with no registry record for this work
    unit is never modified (`WRITE_REPLACE_OWNERSHIP_UNCONFIRMED`); a record of another/previous
    work unit is refused (`WRITE_REPLACE_OWNERSHIP_OTHER_WORK_UNIT`); a (dev, ino) mismatch
    between the registry record and the current object is refused (`WRITE_REPLACE_OWNERSHIP_MISMATCH`);
    protected roots (all prior generations and originals) are already refused before any open;
  * REB6-N02 (R6-A): failure cleanup pins the parent directory with a dirfd (O_DIRECTORY|
    O_NOFOLLOW), re-opens the entry with O_NOFOLLOW relative to that dirfd and compares the opened
    object's (dev, ino) to the creation identity, quarantines the entry inside the same dirfd and
    verifies the quarantined object through an fd before unlinking that exact entry (unlinkat via
    dir_fd). If any step is unavailable or uncertain the object is PRESERVED and reported — never
    deleted to make residue zero;
  * the guard never modifies, restores or deletes anything under a protected path.

Exit-code contract (REB4-OBS-01):
  * rc 0  : allowed / OK
  * rc 2  : CLI usage error — required `--output-root` argument missing (argparse); no
            write is attempted
  * rc 78 : policy denial — protected root, disallowed root, prefix confusion, symlink
            escape, traversal, protected/existing write target, file-object mismatch,
            replace ownership unconfirmed/mismatch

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

R6_OUTPUT_ROOT = "/workspace/downloads/iaas-real-execution-bridge-01-r6"
R6_TMP_ROOT = "/workspace/.tmp/iaas_bridge_01_r6"
R6_ALLOWED_ROOTS: tuple[str, ...] = (R6_OUTPUT_ROOT, R6_TMP_ROOT)
WORK_UNIT_ID = "IAAS-REAL-EXECUTION-BRIDGE-01-R6"
PREVIOUS_WORK_UNIT_IDS: tuple[str, ...] = ("IAAS-REAL-EXECUTION-BRIDGE-01-R5",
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

# REB6-N01 / REB6-N02 — declared cleanup / replace ownership policy (machine-readable for R6 tests).
FILE_OBJECT_CLEANUP_POLICY: dict = {
    "policy_id": "REB6-N02-FILE-OBJECT-OWNERSHIP-CLEANUP-POLICY",
    "opened_identity_source": "fstat(fd) immediately after os.open(O_CREAT|O_EXCL|O_NOFOLLOW)",
    "unlink_precondition": ("dirfd(O_DIRECTORY|O_NOFOLLOW) pinned parent; entry re-opened with O_NOFOLLOW relative "
                           "to dirfd; opened fd (st_dev, st_ino) == opened identity (dev, ino); entry quarantined "
                           "inside the same dirfd and re-verified through an fd before unlinkat(dir_fd, qname)"),
    "unlink_mechanism": "DIRFD_O_NOFOLLOW_RECHECK + SAME_DIRFD_QUARANTINE_FD_VERIFY + UNLINKAT_DIR_FD",
    "unconfirmed_identity": "PRESERVE_AND_REPORT_RESIDUAL (never unlink)",
    "symlink_or_non_regular_at_path": "PRESERVE_AND_REPORT_RESIDUAL (never unlink)",
    "different_object_at_path": "PRESERVE_OTHER_OBJECT_AND_REPORT_RESIDUAL (never unlink)",
    "dirfd_or_recheck_unavailable": "PRESERVE_AND_REPORT_RESIDUAL (give up deletion; never unlink)",
    "residue_zero_prioritized_over_safety": False,
    "single_cleanup_owner": "_cleanup_created_file (closes fd and decides unlink in one place)",
    "replace_requires_ownership": ("GUARD_WORK_UNIT_OWNERSHIP_REGISTRY record (path, dev, ino, work_unit_id) "
                                   "created by this guard in THIS work unit; caller (dev, ino) is auxiliary only"),
}
REPLACE_OWNERSHIP_POLICY: dict = {
    "policy_id": "REB6-N01-EXPLICIT-REPLACE-OWNERSHIP-POLICY",
    "final_deliverables": "EXCLUSIVE_CREATE_FIRST (guarded_create_text / guarded_create_bytes)",
    "explicit_replace_scope": ("ONLY objects whose guard work-unit ownership registry record "
                               "(path, dev, ino, work_unit_id) matches the current work unit"),
    "ownership_registry_key": "(path, dev, ino, work_unit_id)",
    "current_work_unit_id": WORK_UNIT_ID,
    "caller_supplied_identity": "NEVER_OWNERSHIP_EVIDENCE; AUXILIARY_EXPECTATION_ONLY",
    "prior_generations_and_originals": "PROTECTED_ROOTS refused before any open; never replaceable",
    "ownership_unconfirmed_existing_object": "REFUSE_WITHOUT_MODIFY (WRITE_REPLACE_OWNERSHIP_UNCONFIRMED)",
    "ownership_record_of_other_work_unit": "REFUSE_WITHOUT_MODIFY (WRITE_REPLACE_OWNERSHIP_OTHER_WORK_UNIT)",
    "ownership_dev_ino_mismatch": "REFUSE_WITHOUT_MODIFY (WRITE_REPLACE_OWNERSHIP_MISMATCH)",
}

# REB6-N01 — independently established work-unit ownership registry (this process):
#   norm_real_path -> {"path", "dev", "ino", "work_unit_id", "recorded_epoch", "source"}
# Populated ONLY after a successful exclusive create (O_EXCL) in a given work unit. Replacing a
# path requires an entry with the SAME (path, dev, ino, work_unit_id). Caller-supplied dev/ino never
# creates or upgrades an entry.
_OWNED_FILE_IDENTITIES: dict[str, dict] = {}
# Bounded telemetry of failure-cleanup outcomes (every _cleanup_created_file() call appends).
_CLEANUP_EVENTS: list[dict] = []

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
    "/workspace/.tmp/iaas_bridge_01",
    "/workspace/.tmp/iaas_bridge_01_r5",
    "/workspace/.tmp/iaas_bridge_01_r5_pilot015_stage",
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
                             "R4 OUT-01~10, R5 OUT-11~15",
    "r3_new_protected_write_incidents_reported": 0,
    "r4_new_protected_write_incidents_reported": 0,
    "r5_new_protected_write_incidents_reported": 0,
    "r6_new_protected_write_incidents_reported": 0,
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

    def __init__(self, code: str, detail: str = "", *, cleanup: dict | None = None):
        self.code = code
        self.detail = detail
        self.cleanup = cleanup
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
    allowed_real = [os.path.realpath(a) for a in R6_ALLOWED_ROOTS]
    allowed_lit = [_norm(a) for a in R6_ALLOWED_ROOTS]
    if not any(is_under(real, a) for a in allowed_real):
        # distinguish separator-less prefix confusion from a plain disallowed path
        if any(real.startswith(a) and not is_under(real, a) for a in allowed_real + allowed_lit):
            return {"ok": False, "code": "OUTPUT_ROOT_PREFIX_CONFUSION", "detail": f"{lit} -> {real}",
                    "output_root": None}
        return {"ok": False, "code": "OUTPUT_ROOT_NOT_ALLOWED",
                "detail": f"{lit} -> {real}; allowed={list(R6_ALLOWED_ROOTS)}", "output_root": None}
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
    """Pin the parent directory object with O_DIRECTORY|O_NOFOLLOW (REB6-N02)."""
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    return os.open(parent, flags)


def _quarantine_entry(dirfd: int, name: str, qname: str) -> None:
    """Atomically detach `name` to `qname` INSIDE the pinned dirfd (same directory object)."""
    os.rename(name, qname, src_dir_fd=dirfd, dst_dir_fd=dirfd)


def _unlink_quarantined(dirfd: int, qname: str) -> None:
    """Unlink the quarantined entry relative to the same pinned dirfd (unlinkat via dir_fd)."""
    os.unlink(qname, dir_fd=dirfd)


def _cleanup_created_file(*, fd: int | None, path: str, opened_identity: dict | None) -> dict:
    """REB6-N02 — the SINGLE owner of failure-path FD lifetime and cleanup decision.

    Compare<->delete consistency is enforced with dirfd-pinned operations:
      1. open the parent directory with O_DIRECTORY|O_NOFOLLOW -> dirfd;
      2. lstat the entry relative to dirfd (follow_symlinks=False) and compare dev/ino;
      3. re-open the entry with O_NOFOLLOW relative to dirfd and compare fstat(fd) dev/ino;
      4. quarantine the entry inside the SAME dirfd to a unique name, re-open the quarantined
         entry with O_NOFOLLOW and verify its fd identity;
      5. only then unlink that quarantined entry via unlinkat(dir_fd) and verify the link count of
         the held fd dropped.
    If ANY step is unavailable/unsupported/uncertain (dirfd open failure, O_NOFOLLOW recheck
    failure, identity mismatch at any point, quarantine failure) the object is PRESERVED and the
    residual is reported — an unconfirmed object is never deleted to make the residue count zero.
    """
    cleanup: dict = {
        "performed": True, "path": path, "opened_identity": opened_identity,
        "observed_identity": None, "fd_closed_in_cleanup": False,
        "outcome": None, "removed": False, "residual_preserved": False,
        "policy": "REB6-N02-UNCONFIRMED_OBJECT_NEVER_DELETED",
        "cleanup_mechanism": "DIRFD_O_NOFOLLOW_RECHECK_AND_QUARANTINE_FD_VERIFY_THEN_UNLINKAT",
        "dirfd_opened": False, "recheck_opened_fd_verified": False,
        "quarantined": False, "quarantine_name": None, "quarantine_fd_verified": False,
        "quarantine_restored": None, "pre_unlink_nlink": None, "post_unlink_nlink": None,
    }
    ident_ok = (isinstance(opened_identity, dict)
                and isinstance(opened_identity.get("dev"), int)
                and isinstance(opened_identity.get("ino"), int)
                and opened_identity.get("regular") is True)
    dirfd = verify_fd = qfd = None
    try:
        if not ident_ok:
            cleanup.update(outcome="PRESERVED_OPENED_IDENTITY_UNAVAILABLE", removed=False,
                           residual_preserved=True)
            return cleanup
        parent = os.path.dirname(path)
        name = os.path.basename(path)
        if not parent or name in ("", ".", ".."):
            cleanup.update(outcome="PRESERVED_CLEANUP_PATH_INVALID", removed=False, residual_preserved=True)
            return cleanup
        try:
            dirfd = _open_parent_dirfd(parent)
            cleanup["dirfd_opened"] = True
        except FileNotFoundError:
            cleanup.update(outcome="ALREADY_ABSENT", removed=False, residual_preserved=False)
            return cleanup
        except OSError as exc:
            cleanup.update(outcome=f"PRESERVED_DIRFD_OPEN_FAILED:{type(exc).__name__}", removed=False,
                           residual_preserved=True)
            return cleanup
        try:
            lst = os.stat(name, dir_fd=dirfd, follow_symlinks=False)
        except FileNotFoundError:
            cleanup.update(outcome="ALREADY_ABSENT", removed=False, residual_preserved=False)
            return cleanup
        except OSError as exc:
            cleanup.update(outcome=f"PRESERVED_LSTAT_FAILED:{type(exc).__name__}", removed=False,
                           residual_preserved=True)
            return cleanup
        cleanup["observed_identity"] = {
            "dev": int(lst.st_dev), "ino": int(lst.st_ino),
            "regular": bool(_stat.S_ISREG(lst.st_mode)), "symlink": bool(_stat.S_ISLNK(lst.st_mode)),
        }
        if _stat.S_ISLNK(lst.st_mode):
            cleanup.update(outcome="PRESERVED_PATH_NOW_SYMLINK", removed=False, residual_preserved=True)
            return cleanup
        if not _stat.S_ISREG(lst.st_mode):
            cleanup.update(outcome="PRESERVED_PATH_NOT_REGULAR_FILE", removed=False, residual_preserved=True)
            return cleanup
        if (int(lst.st_dev), int(lst.st_ino)) != (opened_identity["dev"], opened_identity["ino"]):
            cleanup.update(outcome="PRESERVED_OBJECT_IDENTITY_MISMATCH", removed=False, residual_preserved=True)
            return cleanup
        # (3) O_NOFOLLOW re-open relative to the same dirfd and compare the OPENED object identity
        try:
            verify_fd = os.open(name, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0), dir_fd=dirfd)
        except OSError as exc:
            cleanup.update(outcome=f"PRESERVED_DIRFD_RECHECK_OPEN_FAILED:{type(exc).__name__}",
                           removed=False, residual_preserved=True)
            return cleanup
        try:
            vst = os.fstat(verify_fd)
        except OSError as exc:
            cleanup.update(outcome=f"PRESERVED_RECHECK_FSTAT_FAILED:{type(exc).__name__}",
                           removed=False, residual_preserved=True)
            return cleanup
        if (not _stat.S_ISREG(vst.st_mode)
                or (int(vst.st_dev), int(vst.st_ino)) != (opened_identity["dev"], opened_identity["ino"])):
            cleanup.update(outcome="PRESERVED_OBJECT_IDENTITY_MISMATCH_AT_RECHECK", removed=False,
                           residual_preserved=True)
            return cleanup
        cleanup["recheck_opened_fd_verified"] = True
        # (4) quarantine inside the SAME dirfd, then verify the quarantined object through an fd
        qname = None
        for _ in range(8):
            cand = f".iaas-r6-cleanup-{os.getpid()}-{os.urandom(6).hex()}.tmp"
            try:
                os.stat(cand, dir_fd=dirfd, follow_symlinks=False)
                continue
            except FileNotFoundError:
                qname = cand
                break
            except OSError:
                qname = None
                break
        if qname is None:
            cleanup.update(outcome="PRESERVED_QUARANTINE_NAME_UNAVAILABLE", removed=False, residual_preserved=True)
            return cleanup
        try:
            _quarantine_entry(dirfd, name, qname)
            cleanup["quarantined"] = True
            cleanup["quarantine_name"] = qname
        except OSError as exc:
            cleanup.update(outcome=f"PRESERVED_QUARANTINE_RENAME_FAILED:{type(exc).__name__}",
                           removed=False, residual_preserved=True)
            return cleanup
        try:
            qfd = os.open(qname, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0), dir_fd=dirfd)
            qst = os.fstat(qfd)
        except OSError as exc:
            restored = False
            try:
                os.stat(name, dir_fd=dirfd, follow_symlinks=False)
            except FileNotFoundError:
                try:
                    _quarantine_entry(dirfd, qname, name)
                    restored = True
                except OSError:
                    restored = False
            cleanup.update(outcome=f"PRESERVED_QUARANTINE_REOPEN_FAILED:{type(exc).__name__}",
                           quarantine_restored=restored, removed=False, residual_preserved=True)
            return cleanup
        if (not _stat.S_ISREG(qst.st_mode)
                or (int(qst.st_dev), int(qst.st_ino)) != (opened_identity["dev"], opened_identity["ino"])):
            # The entry renamed to quarantine is NOT our object (race). Never unlink it: restore it.
            restored = False
            try:
                os.stat(name, dir_fd=dirfd, follow_symlinks=False)
                name_free = False
            except FileNotFoundError:
                name_free = True
            except OSError:
                name_free = False
            if name_free:
                try:
                    _quarantine_entry(dirfd, qname, name)
                    restored = True
                except OSError:
                    restored = False
            cleanup.update(outcome="PRESERVED_OBJECT_IDENTITY_MISMATCH_AT_QUARANTINE",
                           quarantine_restored=restored, removed=False, residual_preserved=True)
            return cleanup
        cleanup["quarantine_fd_verified"] = True
        try:
            pre_nlink = int(qst.st_nlink)
            cleanup["pre_unlink_nlink"] = pre_nlink
            _unlink_quarantined(dirfd, qname)
            post_nlink = int(os.fstat(qfd).st_nlink)
            cleanup["post_unlink_nlink"] = post_nlink
            try:
                os.stat(name, dir_fd=dirfd, follow_symlinks=False)
                still_present = True
            except FileNotFoundError:
                still_present = False
            if still_present:
                cleanup.update(outcome="POST_UNLINK_ORIGINAL_PATH_STILL_PRESENT", removed=True,
                               residual_preserved=True)
            elif post_nlink == pre_nlink:
                cleanup.update(outcome="POST_UNLINK_LINK_COUNT_UNCHANGED", removed=True,
                               residual_preserved=False)
            else:
                cleanup.update(outcome="REMOVED_OWN_CREATED_OBJECT", removed=True, residual_preserved=False)
            return cleanup
        except OSError as exc:
            # unlink of the verified quarantine entry failed: try to restore it to the original
            # name so the incomplete artifact is preserved in place; if restore is impossible the
            # quarantined object remains preserved under quarantine_name (never delete to hide it).
            restored = False
            try:
                os.stat(name, dir_fd=dirfd, follow_symlinks=False)
                name_free = False
            except FileNotFoundError:
                name_free = True
            except OSError:
                name_free = False
            if name_free:
                try:
                    _quarantine_entry(dirfd, qname, name)
                    restored = True
                except OSError:
                    restored = False
            cleanup.update(outcome=f"PRESERVED_UNLINK_FAILED:{type(exc).__name__}", removed=False,
                           quarantine_restored=restored, residual_preserved=True)
            return cleanup
    finally:
        for f in (verify_fd, qfd, dirfd):
            if f is not None:
                try:
                    os.close(f)
                except OSError:
                    pass
        if fd is not None:
            try:
                os.close(fd)
                cleanup["fd_closed_in_cleanup"] = True
            except OSError:
                cleanup["fd_closed_in_cleanup"] = False
        _CLEANUP_EVENTS.append(dict(cleanup))


def _create_guarded(p: str, real: str, data: bytes, *, work_unit_id: str = WORK_UNIT_ID) -> dict:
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
                "work_unit_id": work_unit_id, "recorded_epoch": time.time(),
                "source": "GUARD_EXCLUSIVE_CREATE_WORK_UNIT_REGISTRY",
            }
            return {"ok": True, "path": p, "resolved": real, "dev": ident["dev"], "ino": ident["ino"],
                    "proc_fd_path": ident["proc_fd_path"], "bytes": len(data),
                    "sha256": hashlib.sha256(data).hexdigest(),
                    "exclusive_create": True, "file_object_verified": True,
                    "work_unit_id": work_unit_id, "ownership_recorded_in_work_unit_registry": True}
        except BaseException as exc:
            # REB6-N02: on ANY failure after open, cleanup is delegated to the single helper —
            # dirfd O_NOFOLLOW recheck + quarantine fd verify + unlinkat; anything uncertain is
            # preserved and reported (exc.cleanup).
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
                        work_unit_id: str = WORK_UNIT_ID) -> dict:
    """REB4-N04 + REB6-N01 — exclusive create + file-object identity + work-unit registry record."""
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
    return _create_guarded(p, _real(p), text.encode(encoding), work_unit_id=work_unit_id)


def guarded_create_bytes(path: str | os.PathLike[str], data: bytes, output_root: str, *,
                         protected_extra: tuple[str, ...] = (),
                         work_unit_id: str = WORK_UNIT_ID) -> dict:
    real = assert_write_target(path, output_root, protected_extra=protected_extra)
    p = _norm(os.fspath(path))
    parent = os.path.dirname(p)
    os.makedirs(parent, exist_ok=True)
    root_real = assert_output_root(output_root, protected_extra=protected_extra)
    if not is_under(_real(parent), root_real):
        raise OutputRootGuardError("WRITE_PARENT_OUTSIDE_OUTPUT_ROOT", parent)
    if not is_under(_real(p), root_real):
        raise OutputRootGuardError("WRITE_TARGET_SYMLINK_ESCAPE", p)
    return _create_guarded(p, _real(p), data, work_unit_id=work_unit_id)


def guarded_replace_text(path: str | os.PathLike[str], text: str, output_root: str, *,
                         protected_extra: tuple[str, ...] = (), encoding: str = "utf-8",
                         owned_identity: dict | None = None,
                         work_unit_id: str = WORK_UNIT_ID) -> dict:
    """REB6-N01 — explicit replace of an existing artifact owned by THIS WORK UNIT.

    Ownership is established ONLY by the guard's independent work-unit ownership registry record
    `(path, dev, ino, work_unit_id)` written when this guard exclusively created the path in this
    work unit:
      * no registry record for the path -> WRITE_REPLACE_OWNERSHIP_UNCONFIRMED (file untouched);
      * registry record belongs to a different/previous work unit ->
        WRITE_REPLACE_OWNERSHIP_OTHER_WORK_UNIT (file untouched);
      * current object (dev, ino) != registry record -> WRITE_REPLACE_OWNERSHIP_MISMATCH.
    A caller-supplied `owned_identity` = {"dev", "ino"} is NEVER ownership evidence. It is only an
    auxiliary expectation: if supplied and it disagrees with the registry record ->
    WRITE_REPLACE_OWNERSHIP_MISMATCH. A matching (dev, ino) of the current file object alone never
    grants change authority.
    """
    real = assert_write_target(path, output_root, protected_extra=protected_extra)
    p = _norm(os.fspath(path))
    norm_real = _norm(real)
    recorded = _OWNED_FILE_IDENTITIES.get(norm_real)
    recorded_ok = (isinstance(recorded, dict)
                   and recorded.get("path") == norm_real
                   and isinstance(recorded.get("dev"), int) and not isinstance(recorded.get("dev"), bool)
                   and isinstance(recorded.get("ino"), int) and not isinstance(recorded.get("ino"), bool)
                   and isinstance(recorded.get("work_unit_id"), str))
    if not recorded_ok:
        raise OutputRootGuardError("WRITE_REPLACE_OWNERSHIP_UNCONFIRMED",
                                   f"{p}:no_guard_work_unit_registry_record")
    if recorded.get("work_unit_id") != work_unit_id:
        raise OutputRootGuardError(
            "WRITE_REPLACE_OWNERSHIP_OTHER_WORK_UNIT",
            f"{p}:record_work_unit={recorded.get('work_unit_id')} current={work_unit_id}")
    ownership = {"path": norm_real, "dev": int(recorded["dev"]), "ino": int(recorded["ino"]),
                 "work_unit_id": work_unit_id, "source": "GUARD_WORK_UNIT_OWNERSHIP_REGISTRY"}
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
    flags = os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(p, flags)
    except OSError as exc:
        raise OutputRootGuardError("WRITE_TARGET_OPEN_FAILED", f"{p}:{type(exc).__name__}:{exc}")
    data = text.encode(encoding)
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
            "work_unit_id": work_unit_id, "recorded_epoch": time.time(),
            "source": "GUARD_REPLACE_OWNED_WORK_UNIT_REGISTRY"}
        return {"ok": True, "path": p, "resolved": real, "dev": ident["dev"], "ino": ident["ino"],
                "proc_fd_path": ident["proc_fd_path"], "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
                "exclusive_create": False, "file_object_verified": True,
                "ownership_verified": True, "ownership_source": ownership["source"],
                "work_unit_id": work_unit_id,
                "ownership_registry_record": dict(recorded),
                "caller_identity_role": "AUXILIARY_ONLY_NOT_OWNERSHIP"}
    finally:
        try:
            os.close(fd)
        except OSError:
            pass


def guarded_write_text(path: str | os.PathLike[str], text: str, output_root: str, *,
                       protected_extra: tuple[str, ...] = (), exclusive: bool = True,
                       owned_identity: dict | None = None,
                       work_unit_id: str = WORK_UNIT_ID) -> str:
    """Guard + write.  Default is EXCLUSIVE CREATE; exclusive=False -> owned replace (R6)."""
    if exclusive:
        rec = guarded_create_text(path, text, output_root, protected_extra=protected_extra,
                                  work_unit_id=work_unit_id)
    else:
        rec = guarded_replace_text(path, text, output_root, protected_extra=protected_extra,
                                   owned_identity=owned_identity, work_unit_id=work_unit_id)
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
    ap = argparse.ArgumentParser(description="R6 output-root force guard CLI (no writes)")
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
           "work_unit_id": WORK_UNIT_ID,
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
