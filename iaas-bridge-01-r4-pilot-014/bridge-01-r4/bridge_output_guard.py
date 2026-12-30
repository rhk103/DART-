#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""REB-R4-F / REB4-N04 + REB4-OBS-01 — output-root force guard + exclusive file-object writes.

R4 (Astra Handover v14.3, PILOT-013) keeps the R3 guard structure (write-before-block)
and adds the file-object protection contract requested by REB4-N04:

  * `--output-root` is a REQUIRED argument; only the current work-unit output root
        /workspace/downloads/iaas-real-execution-bridge-01-r4   (deliverables)
    or the R4 scratch root
        /workspace/.tmp/iaas_bridge_01_r4                       (synthetic sandbox)
    and their descendants are accepted (realpath, separator-aware prefix);
  * every protected path — including the R3 deliverables (35 files) and R3 scratch
    root, the 658-entry managed snapshot roots, R1/R2 deliverables, CB-FINAL,
    READINESS R1~R4, EXEC-PRE R1, C1, original bridge-01, /workspace/dart, ... — is
    hard-refused BEFORE any mkdir/open/delete/overwrite;
  * every single write target is re-checked with assert_write_target();
  * NEW artifacts are created EXCLUSIVELY (O_CREAT|O_EXCL|O_NOFOLLOW) and the opened
    file object is verified (regular file, fstat dev/ino == stat(path), /proc/self/fd
    link resolves to the validated path) before any byte is written — closing the
    check-then-open gap (REB4-N04);
  * replacing an existing artifact is possible only through guarded_replace_text(),
    which refuses symlinks / non-regular files and re-verifies the open file object;
  * the guard never modifies, restores or deletes anything under a protected path.

Exit-code contract (REB4-OBS-01):
  * rc 0  : allowed / OK
  * rc 2  : CLI usage error — required `--output-root` argument missing (argparse); no
            write is attempted
  * rc 78 : policy denial — protected root, disallowed root, prefix confusion, symlink
            escape, traversal, protected/existing write target, file-object mismatch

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

sys.dont_write_bytecode = True

R4_OUTPUT_ROOT = "/workspace/downloads/iaas-real-execution-bridge-01-r4"
R4_TMP_ROOT = "/workspace/.tmp/iaas_bridge_01_r4"
R4_ALLOWED_ROOTS: tuple[str, ...] = (R4_OUTPUT_ROOT, R4_TMP_ROOT)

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
                       "file-object identity mismatch"},
    },
    "policy": "A serialized handler must treat ONLY rc 78 as policy denial and rc 2 as a CLI usage "
              "error; both exit non-zero without writing.",
}

# Everything that must stay read-only for R4 (the 693-entry managed snapshot roots included).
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
    "/workspace/.tmp/iaas_bridge_01",
    "/workspace/.tmp/iaas_bridge_01_r1",
    "/workspace/.tmp/iaas_bridge_01_r2",
    "/workspace/.tmp/iaas_bridge_01_r2_trial",
    "/workspace/.tmp/iaas_bridge_01_r2_prefix",
    "/workspace/.tmp/iaas_bridge_01_r3",
    "/workspace/.tmp/iaas_bridge_01_r3_trial",
    "/workspace/.tmp/iaas_bridge_01_r3_prefix",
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
                             "R4 OUT-01~10",
    "r3_new_protected_write_incidents_reported": 0,
    "r4_new_protected_write_incidents_reported": 0,
}

# R3 new protected-write incident record status (carried forward, not an incident).
R3_INCIDENT_STATUS_NOTE = (
    "R3 reported 0 new protected-write incidents (0/0/0 before/after and post-validation); "
    "the historical R2 08:49 KST incident record above is preserved unchanged in violation status."
)

# REB4-OBS-02 — R3 report start-time errata.  The R3 originals are NOT modified; the correction
# is stated here and in 00-BRIDGE-01-R4-REPORT.md (errata section) on the basis of the raw records.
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


class OutputRootGuardError(PermissionError):
    """Hard-fail guard error (rc 78 by convention)."""

    def __init__(self, code: str, detail: str = ""):
        self.code = code
        self.detail = detail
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
    allowed_real = [os.path.realpath(a) for a in R4_ALLOWED_ROOTS]
    allowed_lit = [_norm(a) for a in R4_ALLOWED_ROOTS]
    if not any(is_under(real, a) for a in allowed_real):
        # distinguish separator-less prefix confusion from a plain disallowed path
        if any(real.startswith(a) and not is_under(real, a) for a in allowed_real + allowed_lit):
            return {"ok": False, "code": "OUTPUT_ROOT_PREFIX_CONFUSION", "detail": f"{lit} -> {real}",
                    "output_root": None}
        return {"ok": False, "code": "OUTPUT_ROOT_NOT_ALLOWED",
                "detail": f"{lit} -> {real}; allowed={list(R4_ALLOWED_ROOTS)}", "output_root": None}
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


def _create_guarded(p: str, real: str, data: bytes) -> dict:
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
    try:
        ident = verify_open_file_object(fd, real)
        if not ident["ok"]:
            raise OutputRootGuardError("FILE_OBJECT_IDENTITY_VERIFICATION_FAILED", ";".join(ident["codes"]))
        _write_all(fd, data)
        os.fsync(fd)
        fst = os.fstat(fd)
        if fst.st_size != len(data):
            raise OutputRootGuardError("WRITE_SIZE_READBACK_MISMATCH", f"{fst.st_size}!={len(data)}")
        return {"ok": True, "path": p, "resolved": real, "dev": ident["dev"], "ino": ident["ino"],
                "proc_fd_path": ident["proc_fd_path"], "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
                "exclusive_create": True, "file_object_verified": True}
    except OutputRootGuardError:
        try:
            os.close(fd)
        except OSError:
            pass
        # remove only the inode WE just created, never an existing/pre-existing object
        try:
            fst = os.stat(p)
            if stat_is_regular(fst):
                os.unlink(p)
        except OSError:
            pass
        raise
    except Exception:
        try:
            os.close(fd)
        except OSError:
            pass
        try:
            os.unlink(p)
        except OSError:
            pass
        raise
    finally:
        try:
            os.close(fd)
        except OSError:
            pass


def stat_is_regular(st: os.stat_result) -> bool:
    return _stat.S_ISREG(st.st_mode)


def guarded_create_text(path: str | os.PathLike[str], text: str, output_root: str, *,
                        protected_extra: tuple[str, ...] = (), encoding: str = "utf-8") -> dict:
    """REB4-N04 — exclusive create (O_EXCL|O_NOFOLLOW) + file-object identity verification."""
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
    return _create_guarded(p, _real(p), text.encode(encoding))


def guarded_create_bytes(path: str | os.PathLike[str], data: bytes, output_root: str, *,
                         protected_extra: tuple[str, ...] = ()) -> dict:
    real = assert_write_target(path, output_root, protected_extra=protected_extra)
    p = _norm(os.fspath(path))
    parent = os.path.dirname(p)
    os.makedirs(parent, exist_ok=True)
    root_real = assert_output_root(output_root, protected_extra=protected_extra)
    if not is_under(_real(parent), root_real):
        raise OutputRootGuardError("WRITE_PARENT_OUTSIDE_OUTPUT_ROOT", parent)
    if not is_under(_real(p), root_real):
        raise OutputRootGuardError("WRITE_TARGET_SYMLINK_ESCAPE", p)
    return _create_guarded(p, _real(p), data)


def guarded_replace_text(path: str | os.PathLike[str], text: str, output_root: str, *,
                         protected_extra: tuple[str, ...] = (), encoding: str = "utf-8") -> dict:
    """Overwrite an ALREADY EXISTING regular artifact file after re-validating its file object.

    Refuses symlinks, non-regular files and any protected / outside-root target.
    Used only when a caller explicitly re-writes its own artifact.
    """
    real = assert_write_target(path, output_root, protected_extra=protected_extra)
    p = _norm(os.fspath(path))
    try:
        lst = os.lstat(p)
    except FileNotFoundError:
        raise OutputRootGuardError("WRITE_REPLACE_REQUIRES_EXISTING_REGULAR_FILE", p)
    if _stat.S_ISLNK(lst.st_mode):
        raise OutputRootGuardError("WRITE_TARGET_SYMLINK_REFUSED", p)
    if not _stat.S_ISREG(lst.st_mode):
        raise OutputRootGuardError("WRITE_TARGET_NOT_REGULAR_FILE", p)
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
        os.ftruncate(fd, 0)
        os.lseek(fd, 0, os.SEEK_SET)
        _write_all(fd, data)
        os.fsync(fd)
        return {"ok": True, "path": p, "resolved": real, "dev": ident["dev"], "ino": ident["ino"],
                "proc_fd_path": ident["proc_fd_path"], "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
                "exclusive_create": False, "file_object_verified": True}
    finally:
        try:
            os.close(fd)
        except OSError:
            pass


def guarded_write_text(path: str | os.PathLike[str], text: str, output_root: str, *,
                       protected_extra: tuple[str, ...] = (), exclusive: bool = True) -> str:
    """Guard + write.  Default is EXCLUSIVE CREATE (R4); exclusive=False -> guarded replace."""
    if exclusive:
        rec = guarded_create_text(path, text, output_root, protected_extra=protected_extra)
    else:
        rec = guarded_replace_text(path, text, output_root, protected_extra=protected_extra)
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
    ap = argparse.ArgumentParser(description="R4 output-root force guard CLI (no writes)")
    ap.add_argument("--output-root", required=True)
    ap.add_argument("--check-write", default=None)
    ap.add_argument("--protected-extra", action="append", default=[])
    args = ap.parse_args(argv)
    extra = tuple(args.protected_extra)
    root_res = check_output_root(args.output_root, protected_extra=extra)
    out = {"output_root_check": root_res, "incident_record": R2_WRITE_INCIDENT_RECORD,
           "r3_incident_status_note": R3_INCIDENT_STATUS_NOTE,
           "exit_code_contract": EXIT_CODE_CONTRACT}
    if args.check_write is not None:
        out["write_check"] = check_write_target(args.check_write, args.output_root, protected_extra=extra)
    ok = bool(root_res.get("ok")) and (args.check_write is None or out["write_check"].get("ok"))
    out["ok"] = ok
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return EXIT_OK if ok else EXIT_POLICY_DENIED


if __name__ == "__main__":
    raise SystemExit(main())
