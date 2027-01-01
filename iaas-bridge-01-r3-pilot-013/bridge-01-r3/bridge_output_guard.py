#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""REB-R3-A / REB3-N07 — output-root force guard (write-before-block).

Context (Astra Handover v14.2, REB3-N07 High):
  During R2 an initial test runner kept the R1 output path constant and overwrote
  4 protected R1 files at 08:49 KST (later restored byte-for-byte from the public
  bundle).  Byte restoration does not undo the write-prohibition violation.  The
  structural fix required by R3 is a guard that runs BEFORE the first write of any
  runner/test script:

    * `--output-root` is a REQUIRED argument;
    * only the current work-unit output root
        /workspace/downloads/iaas-real-execution-bridge-01-r3   (deliverables)
      or the R3 scratch root
        /workspace/.tmp/iaas_bridge_01_r3                       (synthetic sandbox)
      and their descendants are accepted (realpath, separator-aware prefix);
    * any protected path (the 658 preserved entries, R1/R2 deliverables, CB-FINAL,
      READINESS R1~R4, EXEC-PRE R1, C1, original bridge-01, /workspace/dart, ...)
      and any path outside the allowed roots is hard-refused (exit != 0)
      BEFORE any mkdir/open/delete/overwrite is attempted;
    * every single write target is re-checked with assert_write_target() so a
      wrong path constant fails closed even after the root check;
    * the guard never modifies, restores or deletes anything under a protected
      path.

This module performs no writes by itself.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.dont_write_bytecode = True

R3_OUTPUT_ROOT = "/workspace/downloads/iaas-real-execution-bridge-01-r3"
R3_TMP_ROOT = "/workspace/.tmp/iaas_bridge_01_r3"
R3_ALLOWED_ROOTS: tuple[str, ...] = (R3_OUTPUT_ROOT, R3_TMP_ROOT)

# Everything that must stay read-only for R3 (658-entry managed snapshot roots included).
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
    "recurrence_prevention": "R3 bridge_output_guard.assert_output_root/assert_write_target "
                             "(hard fail before first write; dummy-protected counterexample tests OUT-01~06)",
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
    allowed_real = [os.path.realpath(a) for a in R3_ALLOWED_ROOTS]
    allowed_lit = [_norm(a) for a in R3_ALLOWED_ROOTS]
    if not any(is_under(real, a) for a in allowed_real):
        # distinguish separator-less prefix confusion from a plain disallowed path
        if any(real.startswith(a) and not is_under(real, a) for a in allowed_real + allowed_lit):
            return {"ok": False, "code": "OUTPUT_ROOT_PREFIX_CONFUSION", "detail": f"{lit} -> {real}",
                    "output_root": None}
        return {"ok": False, "code": "OUTPUT_ROOT_NOT_ALLOWED",
                "detail": f"{lit} -> {real}; allowed={list(R3_ALLOWED_ROOTS)}", "output_root": None}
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


def guarded_write_text(path: str | os.PathLike[str], text: str, output_root: str, *,
                       protected_extra: tuple[str, ...] = ()) -> str:
    """Guard + write (never used for protected paths; fails before open)."""
    real = assert_write_target(path, output_root, protected_extra=protected_extra)
    p = _norm(os.fspath(path))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(text)
    return p


def require_cli_output_root(argv: list[str] | None, *, extra_parser=None,
                            protected_extra: tuple[str, ...] = ()) -> tuple[argparse.Namespace, str]:
    """Common CLI entry: parse --output-root (required) and hard-fail before any write."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--output-root", required=True)
    if extra_parser is not None:
        extra_parser(ap)
    args = ap.parse_args(argv)
    try:
        root = assert_output_root(args.output_root, protected_extra=protected_extra)
    except OutputRootGuardError as exc:
        print(json.dumps({"ok": False, "guard_refused": True, "code": exc.code,
                          "detail": exc.detail, "output_root": args.output_root}, ensure_ascii=False))
        raise SystemExit(78)
    return args, root


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="REB3-N07 output-root force guard CLI (no writes)")
    ap.add_argument("--output-root", required=True)
    ap.add_argument("--check-write", default=None)
    ap.add_argument("--protected-extra", action="append", default=[])
    args = ap.parse_args(argv)
    extra = tuple(args.protected_extra)
    root_res = check_output_root(args.output_root, protected_extra=extra)
    out = {"output_root_check": root_res, "incident_record": R2_WRITE_INCIDENT_RECORD}
    if args.check_write is not None:
        out["write_check"] = check_write_target(args.check_write, args.output_root, protected_extra=extra)
    ok = bool(root_res.get("ok")) and (args.check_write is None or out["write_check"].get("ok"))
    out["ok"] = ok
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0 if ok else 78


if __name__ == "__main__":
    raise SystemExit(main())
