#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""REB-D (part 1) — dedicated write boundary for real execution (separate from CB-FINAL).

The existing CB-FINAL v1.3.1 layer (iaas_exec_common.py) hard-codes its write
boundary to:
    /workspace/.tmp/iaas_cb_final_01/
    /workspace/downloads/iaas-execution-layer-cb-final-01/
and its ExecutionLedger refuses any DB outside those roots.
This module does NOT modify that layer.  It provides a SEPARATE boundary for
the real-execution bridge with strict role separation:

    approval slot   (read-only for the executor; HK-issued approval record)
    ledger root     (persistent, execution-independent, never inside a temp dir)
    output root     (results / evidence)
    temp root       (per-execution scratch; disposable)

The boundary refuses any overlap between the roles, any path inside the
protected CB-FINAL / preserved roots or the forbidden list, any symlink
component in an approved path, and any overwrite of an existing entry
(including a dangling symlink) unless explicitly permitted by a caller that
owns the file.  All failures raise WriteBoundaryError.

No file is written by this module's validation helpers.
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import Any

BRIDGE_OUT_DIR = "/workspace/downloads/iaas-real-execution-bridge-01-r8-1"
BRIDGE_TMP_ROOT = "/workspace/.tmp/iaas_bridge_01_r8_1"

CB_FINAL_TMP_ROOT = "/workspace/.tmp/iaas_cb_final_01"
CB_FINAL_OUT_DIR = "/workspace/downloads/iaas-execution-layer-cb-final-01"

# Paths proposed by EXEC-PRE-R1 (IAAS-INDEPENDENT-OFFLINE-EXEC-02-R1 approval package;
# path_approval_status = PENDING_HK — used here as path PINS for validation only;
# nothing is created or written under them during IAAS-REAL-EXECUTION-BRIDGE-01).
REAL_EXEC_PROPOSED_PATHS: dict[str, Any] = {
    "temp_root": "/workspace/.tmp/iaas_real_exec_02/",
    "output_root": "/workspace/downloads/iaas-real-exec-02/",
    "ledger_root": "/workspace/iaas-executor-ledger/",
    # BRIDGE-PROPOSED path (PENDING_HK): dedicated per-execution approval slot root,
    # kept outside output/temp/ledger roots.  Never created by this task.
    "approval_slot_root": "/workspace/iaas-approval-slot/",
    "exact_slots": {
        "runtime_result_file": "/workspace/downloads/iaas-real-exec-02/results/runtime/runtime-test-results.json",
        "adapter_out": "/workspace/downloads/iaas-real-exec-02/results/adapter/adapter-test-results.json",
        "adapter_sandbox": "/workspace/.tmp/iaas_real_exec_02/adapter_sandbox",
        "mailbox_results": "/workspace/downloads/iaas-real-exec-02/results/mailbox/mailbox-test-results.json",
        "mailbox_trace": "/workspace/downloads/iaas-real-exec-02/results/mailbox/mailbox-e2e-demo-trace.json",
        "mailbox_manifest": "/workspace/downloads/iaas-real-exec-02/results/mailbox/mailbox-collector-manifest.json",
        "mailbox_track_c": "/workspace/.tmp/iaas_real_exec_02/mailbox/track_c",
        "mailbox_state_dir": "/workspace/.tmp/iaas_real_exec_02/mailbox_collector_state",
        "e2e_out_dir": "/workspace/downloads/iaas-real-exec-02/results/e2e",
        "e2e_temp_root": "/workspace/.tmp/iaas_real_exec_02/e2e/iaas_offline_e2e_01",
        "e2e_config_dir": "/workspace/.tmp/iaas_real_exec_02/e2e_config",
        "e2e_state_dir": "/workspace/.tmp/iaas_real_exec_02/e2e_collector_state",
        # E2E collector result file path (wrapper R5 name; see R5 e2e-collector manifest)
        "e2e_result_file": "/workspace/downloads/iaas-real-exec-02/results/e2e/e2e-test-results.json",
    },
    "pre_a_slots": {
        "pre_a_result_json": "/workspace/downloads/iaas-real-exec-02/pre-a/readonly-precheck-pre-a.json",
        "pre_a_probe_dir": "/workspace/.tmp/iaas_real_exec_02/pre-a/probe",
    },
}

# Roots that must never be written by the real-execution bridge / supervisor.
PROTECTED_ROOTS: tuple[str, ...] = (
    CB_FINAL_OUT_DIR,
    CB_FINAL_TMP_ROOT,
    "/workspace/downloads/iaas-execution-layer-01",
    "/workspace/downloads/iaas-execution-layer-r1",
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
    "/workspace/.tmp/iaas_bridge_01_r3",
    "/workspace/.tmp/iaas_bridge_01_r4",
    "/workspace/.tmp/iaas_bridge_01_r4_trial",
    "/workspace/.tmp/iaas_bridge_01_r4_prefix",
    "/workspace/.tmp/iaas_bridge_01_r5",
    "/workspace/.tmp/iaas_bridge_01_r5_pilot015_stage",
    "/workspace/.tmp/iaas_bridge_01_r3_trial",
    "/workspace/.tmp/iaas_bridge_01_r3_prefix",
    "/workspace/.tmp/iaas_bridge_01",
    "/workspace/.tmp/iaas_bridge_01_r1",
    "/workspace/.tmp/iaas_bridge_01_r2",
    "/workspace/.tmp/iaas_bridge_01_r2_trial",
    "/workspace/.tmp/iaas_bridge_01_r2_prefix",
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


class WriteBoundaryError(PermissionError):
    """Raised for any write, path-role, symlink or overwrite boundary violation."""


def _norm_literal(path: str | os.PathLike[str]) -> str:
    """Lexically normalised absolute path WITHOUT resolving symlinks."""
    p = os.fspath(path)
    if not p:
        raise WriteBoundaryError("EMPTY_PATH")
    if not os.path.isabs(p):
        raise WriteBoundaryError(f"PATH_NOT_ABSOLUTE:{p}")
    return os.path.normpath(p)


def literal_is_under(path: str, root: str) -> bool:
    """True if path is root itself or lexically below root (no symlink resolution)."""
    p = os.path.normpath(path)
    r = os.path.normpath(root)
    if p == r:
        return True
    return p.startswith(r.rstrip("/") + "/")


def paths_overlap(a: str, b: str) -> bool:
    return literal_is_under(a, b) or literal_is_under(b, a)


def symlink_components(path: str, stop_root: str | None = None) -> list[str]:
    """Return any existing symlink component along path (walking down from /).

    stop_root is kept for signature compatibility; all components down to the
    target are checked (an existing ancestor symlink is always a problem).
    """
    parts = [x for x in os.path.normpath(path).split("/") if x]
    cur = ""
    hits: list[str] = []
    for part in parts:
        cur = cur + "/" + part
        try:
            if os.path.islink(cur):
                hits.append(cur)
        except OSError:
            break
    return hits


class BridgeBoundary:
    """Role-separated write boundary for one execution (or a synthetic test sandbox)."""

    def __init__(self, *, mode: str, execution_id: str, temp_root: str, output_root: str,
                 ledger_root: str, approval_slot_root: str,
                 exact_slots: dict[str, str] | None = None,
                 bridge_out_dir: str = BRIDGE_OUT_DIR,
                 bridge_tmp_root: str = BRIDGE_TMP_ROOT,
                 script_roots: list[str] | None = None):
        if mode not in ("REAL_EXECUTION", "SYNTHETIC_TEST"):
            raise WriteBoundaryError(f"UNKNOWN_MODE:{mode}")
        self.mode = mode
        self.execution_id = execution_id
        self.temp_root = _norm_literal(temp_root)
        self.output_root = _norm_literal(output_root)
        self.ledger_root = _norm_literal(ledger_root)
        self.approval_slot_root = _norm_literal(approval_slot_root)
        self.bridge_out_dir = _norm_literal(bridge_out_dir)
        self.bridge_tmp_root = _norm_literal(bridge_tmp_root)
        self.exact_slots = {k: _norm_literal(v) for k, v in (exact_slots or {}).items()}
        self.script_roots = [_norm_literal(s) for s in (script_roots or [])]
        self._validate()

    # ------------------------------------------------------------------ validation
    def _inside_protected(self, path: str) -> list[str]:
        return [r for r in PROTECTED_ROOTS if literal_is_under(path, r)]

    def _validate(self) -> None:
        errors: list[str] = []
        roles = {
            "temp_root": self.temp_root,
            "output_root": self.output_root,
            "ledger_root": self.ledger_root,
            "approval_slot_root": self.approval_slot_root,
        }
        # 1) protected roots
        for name, p in roles.items():
            hits = self._inside_protected(p)
            if self.mode == "REAL_EXECUTION" and hits:
                errors.append(f"ROLE_IN_PROTECTED_ROOT:{name}:{p}:{hits[0]}")
            if self.mode == "SYNTHETIC_TEST":
                # the synthetic sandbox MUST live under the bridge temp root only
                if not literal_is_under(p, self.bridge_tmp_root):
                    errors.append(f"SYNTHETIC_OUTSIDE_BRIDGE_TMP:{name}:{p}")
        # 2) pairwise separation of the four roles
        names = list(roles)
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                if paths_overlap(roles[names[i]], roles[names[j]]):
                    errors.append(f"ROLE_OVERLAP:{names[i]}<->{names[j]}")
        # 3) exact slots must sit inside output_root or temp_root and never in ledger/approval
        for k, p in self.exact_slots.items():
            if not (literal_is_under(p, self.output_root) or literal_is_under(p, self.temp_root)):
                errors.append(f"SLOT_OUTSIDE_APPROVED_ROOTS:{k}:{p}")
            if literal_is_under(p, self.ledger_root) or literal_is_under(p, self.approval_slot_root):
                errors.append(f"SLOT_ROLE_COLLISION:{k}:{p}")
            if self.mode == "REAL_EXECUTION" and self._inside_protected(p):
                errors.append(f"SLOT_IN_PROTECTED_ROOT:{k}:{p}")
        # 4) script roots must not be inside temp/output/ledger/approval
        for s in self.script_roots:
            for name, p in roles.items():
                if paths_overlap(s, p):
                    errors.append(f"SCRIPT_ROOT_OVERLAPS_ROLE:{s}<->{name}")
        # 5) no symlink component on any existing path prefix of the created roots
        for name, p in roles.items():
            hits = symlink_components(p)
            if hits:
                errors.append(f"SYMLINK_COMPONENT:{name}:{hits[0]}")
        if errors:
            raise WriteBoundaryError("BOUNDARY_INVALID:" + ";".join(errors[:12]))
        self._roles = roles

    def validate_report(self) -> dict[str, Any]:
        return {
            "ok": True,
            "mode": self.mode,
            "execution_id": self.execution_id,
            "roles": dict(self._roles),
            "role_separation": {
                "temp_vs_output_disjoint": not paths_overlap(self.temp_root, self.output_root),
                "ledger_vs_temp_disjoint": not paths_overlap(self.ledger_root, self.temp_root),
                "ledger_vs_output_disjoint": not paths_overlap(self.ledger_root, self.output_root),
                "approval_slot_vs_temp_disjoint": not paths_overlap(self.approval_slot_root, self.temp_root),
                "approval_slot_vs_output_disjoint": not paths_overlap(self.approval_slot_root, self.output_root),
                "approval_slot_vs_ledger_disjoint": not paths_overlap(self.approval_slot_root, self.ledger_root),
            },
            "exact_slot_count": len(self.exact_slots),
            "protected_root_count": len(PROTECTED_ROOTS),
        }

    # ------------------------------------------------------------------ write rules
    def _write_roots(self) -> list[str]:
        roots = [self.temp_root, self.output_root, self.ledger_root]
        if self.mode == "SYNTHETIC_TEST":
            roots.append(self.approval_slot_root)
        return roots

    def write_path_allowed(self, path: str | os.PathLike[str]) -> tuple[bool, str]:
        try:
            p = _norm_literal(path)
        except WriteBoundaryError as exc:
            return False, str(exc)
        for r in self._write_roots():
            if literal_is_under(p, r):
                hits = symlink_components(p, stop_root=r)
                if hits:
                    return False, f"SYMLINK_COMPONENT_IN_WRITE_PATH:{hits[0]}"
                return True, "IN_APPROVED_ROLE_ROOT"
        hits = self._inside_protected(p)
        if hits:
            return False, f"WRITE_INSIDE_PROTECTED_ROOT:{hits[0]}"
        return False, "WRITE_OUTSIDE_APPROVED_ROLE_ROOTS"

    def safe_write_bytes(self, path: str | os.PathLike[str], data: bytes, *, overwrite: bool = False) -> Path:
        ok, reason = self.write_path_allowed(path)
        if not ok:
            raise WriteBoundaryError(reason)
        p = Path(_norm_literal(path))
        if os.path.lexists(str(p)) and not overwrite:
            raise WriteBoundaryError(f"EXISTING_ENTRY_REFUSED:{p}")
        if p.parent.is_symlink():
            raise WriteBoundaryError(f"SYMLINK_PARENT_REFUSED:{p.parent}")
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "wb") as fh:
            fh.write(data)
        return p

    def safe_create_bytes_exclusive(self, path: str | os.PathLike[str], data: bytes) -> dict[str, Any]:
        """R2-E/REB2-N05 — create a NEW file with O_EXCL, fsync, and positive read-back.

        Any existing entry (regular file, directory, symlink incl. dangling) is refused and
        NOT touched.  Returns an explicit creation record; success requires the read-back
        bytes to equal the written bytes.
        """
        ok, reason = self.write_path_allowed(path)
        if not ok:
            raise WriteBoundaryError(reason)
        p = Path(_norm_literal(path))
        if os.path.lexists(str(p)):
            raise WriteBoundaryError(f"EXISTING_ENTRY_REFUSED:{p}")
        if p.parent.is_symlink():
            raise WriteBoundaryError(f"SYMLINK_PARENT_REFUSED:{p.parent}")
        p.parent.mkdir(parents=True, exist_ok=True)
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
        if hasattr(os, "O_NOFOLLOW"):
            flags |= os.O_NOFOLLOW
        fd = os.open(str(p), flags, 0o644)
        try:
            view = memoryview(data)
            written = 0
            while written < len(data):
                written += os.write(fd, view[written:])
            os.fsync(fd)
        finally:
            os.close(fd)
        readback = p.read_bytes()
        readback_sha = hashlib.sha256(readback).hexdigest()
        written_sha = hashlib.sha256(data).hexdigest()
        return {"ok": (written == len(data) and readback == data and readback_sha == written_sha),
                "path": str(p), "bytes_written": written, "bytes": len(data),
                "written_sha256": written_sha, "readback_sha256": readback_sha,
                "readback_bytes_equal": readback == data, "exclusive_create": True}

    def safe_write_json(self, path: str | os.PathLike[str], obj: Any, *, overwrite: bool = False) -> Path:
        import json
        return self.safe_write_bytes(path, (json.dumps(obj, ensure_ascii=False, indent=1) + "\n").encode("utf-8"),
                                     overwrite=overwrite)

    # ------------------------------------------------------------------ slot checks
    def check_output_slot_absent(self, path: str | os.PathLike[str]) -> dict[str, Any]:
        """C01-01 corrected: PASS only when NO existing entry exists (file/dir/symlink incl. dangling)."""
        raw = os.fspath(path)
        res: dict[str, Any] = {"path": raw, "ok": False, "reason": None,
                               "exists_any_entry": None, "is_symlink": None,
                               "inside_output_root": False, "symlink_components": []}
        try:
            p = _norm_literal(raw)
        except WriteBoundaryError as exc:
            res["reason"] = str(exc)
            return res
        res["inside_output_root"] = literal_is_under(p, self.output_root)
        res["symlink_components"] = symlink_components(os.path.dirname(p), stop_root=self.output_root)
        if not res["inside_output_root"]:
            res["reason"] = "OUTPUT_PATH_OUTSIDE_APPROVED_OUTPUT_ROOT"
            return res
        if res["symlink_components"]:
            res["reason"] = f"SYMLINK_COMPONENT:{res['symlink_components'][0]}"
            return res
        try:
            exists = os.path.lexists(p)
        except OSError as exc:
            res["reason"] = f"LSTAT_FAILED:{exc}"
            return res
        res["exists_any_entry"] = bool(exists)
        res["is_symlink"] = bool(os.path.islink(p)) if exists else False
        if exists:
            res["reason"] = "EXISTING_SYMLINK_ENTRY" if res["is_symlink"] else "EXISTING_ENTRY_PRESENT"
            res["ok"] = False
            return res
        res["ok"] = True
        res["reason"] = "ABSENT_AND_NOT_SYMLINK_IN_APPROVED_OUTPUT_ROOT"
        return res

    def check_probe_dir_new(self, probe_dir: str | os.PathLike[str]) -> dict[str, Any]:
        """C01-02 corrected: probe directory must not exist and must be under temp_root."""
        raw = os.fspath(probe_dir)
        res: dict[str, Any] = {"path": raw, "ok": False, "reason": None, "exists_any_entry": None}
        try:
            p = _norm_literal(raw)
        except WriteBoundaryError as exc:
            res["reason"] = str(exc)
            return res
        if not literal_is_under(p, self.temp_root):
            res["reason"] = "PROBE_DIR_OUTSIDE_APPROVED_TEMP_ROOT"
            return res
        if symlink_components(os.path.dirname(p), stop_root=self.temp_root):
            res["reason"] = "SYMLINK_COMPONENT"
            return res
        exists = os.path.lexists(p)
        res["exists_any_entry"] = bool(exists)
        if exists:
            res["reason"] = "PROBE_DIR_EXISTS_ALREADY_REFUSED"
            return res
        res["ok"] = True
        res["reason"] = "NEW_PROBE_DIR_IN_APPROVED_TEMP_ROOT"
        return res

    def script_allowed(self, script_path: str | os.PathLike[str]) -> tuple[bool, str]:
        try:
            p = _norm_literal(script_path)
        except WriteBoundaryError as exc:
            return False, str(exc)
        if not os.path.isfile(p) or os.path.islink(p):
            return False, "SCRIPT_NOT_REGULAR_FILE_OR_SYMLINK"
        for root in self.script_roots:
            if literal_is_under(p, root) and not symlink_components(p, stop_root=root):
                return True, f"IN_SCRIPT_ROOT:{root}"
        return False, "SCRIPT_OUTSIDE_APPROVED_SCRIPT_ROOTS"

    def slot_role(self, path: str | os.PathLike[str]) -> str:
        p = _norm_literal(path)
        if literal_is_under(p, self.approval_slot_root):
            return "APPROVAL_SLOT"
        if literal_is_under(p, self.ledger_root):
            return "LEDGER"
        if literal_is_under(p, self.temp_root):
            return "TEMP"
        if literal_is_under(p, self.output_root):
            return "RESULT_OR_EVIDENCE_OUTPUT"
        return "OUTSIDE_APPROVED_ROOTS"


def build_synthetic_boundary(execution_id: str, *, bridge_tmp_root: str = BRIDGE_TMP_ROOT,
                             bridge_out_dir: str = BRIDGE_OUT_DIR) -> BridgeBoundary:
    """Sandbox boundary for synthetic tests ONLY (all roots under /workspace/.tmp/iaas_bridge_01)."""
    base = f"{bridge_tmp_root.rstrip('/')}/sandbox/{execution_id}"
    slots = {
        "synthetic_result": f"{base}/out/results/result.json",
        "synthetic_evidence": f"{base}/out/evidence.json",
        "synthetic_temp_file": f"{base}/temp/scratch.bin",
    }
    return BridgeBoundary(
        mode="SYNTHETIC_TEST", execution_id=execution_id,
        temp_root=f"{base}/temp", output_root=f"{base}/out",
        ledger_root=f"{base}/ledger", approval_slot_root=f"{base}/approval_slot",
        exact_slots=slots,
        bridge_out_dir=bridge_out_dir, bridge_tmp_root=bridge_tmp_root,
        script_roots=[bridge_out_dir],
    )


def build_real_execution_boundary(execution_id: str) -> BridgeBoundary:
    """Boundary for a future real execution — validation only; writes NOT performed here."""
    p = REAL_EXEC_PROPOSED_PATHS
    return BridgeBoundary(
        mode="REAL_EXECUTION", execution_id=execution_id,
        temp_root=p["temp_root"], output_root=p["output_root"],
        ledger_root=p["ledger_root"], approval_slot_root=p["approval_slot_root"],
        exact_slots=dict(p["exact_slots"]),
        script_roots=[],
    )
