#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS-EXECUTION-LAYER-CONSUMER-BOUNDARY-01 — CB-01..10 consumer-boundary tests.

Implements the Astra IAAS-EL-R1-TRUST-CLOSURE-PILOT-003 (Handover v11.8) required checks for
the three residual consumer-boundary findings:

  TCLOS-F01  embedded ledger snapshot consistency vs independent ledger verification
             -> fields: evidence_claimed_pass / evidence_self_valid / snapshot_consistent /
                ledger_independently_verified / audit_pass
  TCLOS-F02  read-only ledger inspection (no writable ExecutionLedger constructor; no schema /
             trigger / metadata repair; DB + WAL/SHM unchanged)
  TCLOS-F03  structured non-PASS on evidence/result file read errors (OSError / PermissionError)

All tests are synthetic fixture tests (fixture_only=true).  Every write stays inside
/workspace/.tmp/iaas_consumer_boundary_01/ and each test removes its own workdir.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import pathlib
import shutil
import sqlite3
import sys
import urllib.parse
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import iaas_exec_common as C  # noqa: E402
import ex07_evidence as EX07  # noqa: E402
import ex08_fault_harness as H  # noqa: E402


def _row(tid: str, passed: bool, detail: Any) -> dict[str, Any]:
    return {"id": tid, "passed": bool(passed), "detail": detail}


def _ev(wd: Path) -> dict[str, Any]:
    obj, _e, _s, _b = C.load_json_strict(wd / "evidence.json")
    return obj if isinstance(obj, dict) else {}


def _fresh(wd: Path, eid: str, *, scenario: str = "normal", timeout_seconds: float = 5.0):
    info = H.prepare_scenario(wd, execution_id=eid, approval_record_id="APPR-" + eid,
                              scenario=scenario, timeout_seconds=timeout_seconds)
    r = H.run_pipeline(wd, now_kst=info["eval_now_kst"])
    return info, r


def _sidecars(db: Path) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for suf in ("-wal", "-shm"):
        p = Path(str(db) + suf)
        if p.is_file():
            raw = p.read_bytes()
            out[suf] = {"exists": True, "bytes": len(raw), "sha256": C.sha256_bytes(raw)}
        else:
            out[suf] = {"exists": False, "bytes": 0, "sha256": None}
    return out


def _file_state(p: Path) -> dict[str, Any]:
    if not p.is_file():
        return {"exists": False, "bytes": 0, "sha256": None}
    raw = p.read_bytes()
    return {"exists": True, "bytes": len(raw), "sha256": C.sha256_bytes(raw)}


def _readonly_connect(db: Path) -> sqlite3.Connection:
    """Read-only inspection connection for TEST SIDE verification (immutable=1, no writes)."""
    uri = "file:" + urllib.parse.quote(str(db.resolve())) + "?mode=ro&immutable=1"
    return sqlite3.connect(uri, uri=True, timeout=5.0)


def _ro_ledger_snapshot(db: Path) -> dict[str, Any]:
    """Content + required structure snapshot read strictly read-only (test-side oracle).

    Tolerates missing tables/columns so a purposely broken ledger (CB-06) can be snapshotted
    before and after without auto-repair.
    """
    conn = _readonly_connect(db)
    try:
        schema = [list(r) for r in conn.execute(
            "SELECT type,name,tbl_name,sql FROM sqlite_master ORDER BY type,name")]
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        triggers = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='trigger'")}

        def _sel(table: str, sql: str) -> list[Any]:
            if table not in tables:
                return []
            try:
                return [list(r) for r in conn.execute(sql)]
            except sqlite3.DatabaseError as exc:
                return [{"query_error": f"{type(exc).__name__}:{exc}"}]

        meta = _sel("ledger_meta", "SELECT key,value FROM ledger_meta ORDER BY key")
        executions = _sel("executions", "SELECT * FROM executions ORDER BY execution_id")
        trans = _sel("state_transitions",
                     "SELECT seq,execution_id,from_state,to_state,at_utc,reason,detail FROM state_transitions ORDER BY seq")
        events = _sel("ledger_events",
                      "SELECT seq,execution_id,event_type,at_utc,detail FROM ledger_events ORDER BY seq")
        cons = _sel("approval_consumption",
                    "SELECT approval_record_id,execution_id,approval_sha256,consumed_at_utc,consumer_pid "
                    "FROM approval_consumption ORDER BY approval_record_id")
    finally:
        conn.close()
    snap = {"tables": sorted(tables), "triggers": sorted(triggers), "schema": schema, "meta": meta,
            "executions": executions, "transitions": trans, "events": events,
            "approval_consumption": cons}
    snap["structure_sha256"] = C.canonical_sha256(schema)
    snap["content_sha256"] = C.canonical_sha256(snap)
    return snap


def _mutate_db_copy(src_db: Path, dst_db: Path, statements: list[tuple[str, tuple[Any, ...]]]) -> dict[str, Any]:
    """Copy a ledger DB and run test-side mutations (on the COPY only) to construct a broken/mismatched DB."""
    shutil.copyfile(src_db, dst_db)
    conn = sqlite3.connect(str(dst_db), isolation_level=None, timeout=10.0)
    try:
        conn.execute("PRAGMA busy_timeout=10000")
        applied = []
        for sql, params in statements:
            cur = conn.execute(sql, params)
            applied.append({"sql": sql, "rowcount": cur.rowcount})
    finally:
        conn.close()
    # If a clean close left any WAL/SHM sidecar on the copy, fold it into the main file (test-side only)
    # so the copy starts from a single-file state like every completed pipeline ledger.
    wal = Path(str(dst_db) + "-wal")
    if wal.is_file() and wal.stat().st_size > 0:
        conn = sqlite3.connect(str(dst_db), isolation_level=None, timeout=10.0)
        try:
            conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        finally:
            conn.close()
    for suf in ("-wal", "-shm"):
        p = Path(str(dst_db) + suf)
        if p.is_file():
            try:
                p.unlink()
            except OSError:
                pass
    return {"applied": applied}


def _make_nonwal_copy(src_db: Path, dst_db: Path) -> dict[str, Any]:
    """Copy the ledger DB and convert the COPY to journal_mode=DELETE (header 01 01)."""
    shutil.copyfile(src_db, dst_db)
    conn = sqlite3.connect(str(dst_db), isolation_level=None, timeout=10.0)
    try:
        mode = conn.execute("PRAGMA journal_mode=DELETE").fetchone()
    finally:
        conn.close()
    for suf in ("-wal", "-shm"):
        p = Path(str(dst_db) + suf)
        if p.is_file():
            try:
                p.unlink()
            except OSError:
                pass
    head = dst_db.read_bytes()[18:20]
    return {"journal_mode_result": mode[0] if mode else None, "header_bytes_18_19": head.hex()}


def _chmod_restore(root: Path) -> None:
    for dp, dn, fn in os.walk(root):
        try:
            os.chmod(dp, 0o755)
        except OSError:
            pass
        for f in fn:
            try:
                os.chmod(os.path.join(dp, f), 0o644)
            except OSError:
                pass
    try:
        os.chmod(root, 0o755)
    except OSError:
        pass


# ===========================================================================
# CB-01 .. CB-04 — embedded snapshot vs independent ledger verification
# ===========================================================================
def cb_01_04_tests(base: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    wd = base / "cb_main"
    try:
        info, r = _fresh(wd, "EXEC-CB-MAIN")
        p = r["parsed"] or {}
        ev = _ev(wd)
        ledger_db = wd / "ledger.db"
        embedded = p.get("ledger_audit_binding") or {}

        # ---------- CB-01: embedded snapshot only -> consistency OK, independent PASS forbidden ----------
        c01 = EX07.consume_audit_verdict(p, ev)  # NO ledger_path: embedded snapshot only
        passed01 = (
            p.get("status") == "COMPLETED" and p.get("final_trust_verdict") == "PASS"
            and embedded.get("source") == "LEDGER_EXECUTION_ROW_SNAPSHOT_AT_RESULT_TIME"
            and p.get("ledger_audit_binding_scope")
                == "RESULT_EMBEDDED_SNAPSHOT_CONSISTENCY_ONLY_NOT_INDEPENDENT_AUDIT_VERIFICATION"
            and p.get("audit_pass_requires_independent_ledger_read") is True
            and c01.get("snapshot_present") is True
            and c01.get("snapshot_source") == "RESULT_EMBEDDED_LEDGER_SNAPSHOT"
            and c01.get("snapshot_consistent") is True
            and c01.get("ledger_independently_verified") is False
            and c01.get("audit_pass") is False
            and c01.get("ledger_source") == "RESULT_EMBEDDED_LEDGER_SNAPSHOT"
            and c01.get("evidence_claimed_pass") is True
            and c01.get("evidence_self_valid") is True
            and "LEDGER_INDEPENDENT_VERIFICATION_NOT_PERFORMED" in (c01.get("blocking_reasons") or [])
            and c01.get("evidence_chain_valid") is True
        )
        out.append(_row("CB-01", passed01, {
            "status": p.get("status"),
            "embedded_snapshot_audit_pass": c01.get("audit_pass"),
            "snapshot_consistent": c01.get("snapshot_consistent"),
            "ledger_independently_verified": c01.get("ledger_independently_verified"),
            "ledger_source": c01.get("ledger_source"),
            "evidence_claimed_pass": c01.get("evidence_claimed_pass"),
            "evidence_self_valid": c01.get("evidence_self_valid"),
            "blocking_reasons": c01.get("blocking_reasons"),
            "result_scope_field": p.get("ledger_audit_binding_scope"),
        }))

        # ---------- CB-02: independent read-only ledger DB re-read + all bindings -> audit PASS ----------
        c02 = EX07.consume_audit_verdict(p, ev, ledger_path=ledger_db)
        c02_noev = EX07.consume_audit_verdict(p, ledger_path=ledger_db)  # auto-loads bound evidence file
        passed02 = (
            c02.get("audit_pass") is True
            and c02.get("ledger_independently_verified") is True
            and c02.get("snapshot_consistent") is True
            and c02.get("evidence_claimed_pass") is True
            and c02.get("evidence_self_valid") is True
            and c02.get("ledger_source") == "LEDGER_DB_READ"
            and c02.get("ledger_read_strategy") == "READ_ONLY_URI_MODE_RO_IMMUTABLE_1"
            and c02.get("ledger_error") is None
            and c02.get("ledger_integrity_ok") is True
            and c02.get("ledger_structure_ok") is True
            and c02.get("ledger_files_unchanged") is True
            and c02.get("ledger_state") == "COMPLETED"
            and c02.get("execution_id_match") is True
            and c02.get("approval_record_id_match") is True
            and c02.get("evidence_file_sha_match") is True
            and c02.get("result_file_sha_match") is True
            and c02.get("blocking_reasons") == []
            and c02_noev.get("audit_pass") is True
        )
        out.append(_row("CB-02", passed02, {
            "consumer": {k: c02.get(k) for k in (
                "audit_pass", "ledger_independently_verified", "snapshot_consistent", "evidence_claimed_pass",
                "evidence_self_valid", "ledger_source", "ledger_read_strategy", "ledger_integrity_ok",
                "ledger_structure_ok", "ledger_files_unchanged", "ledger_state", "blocking_reasons")},
            "consumer_without_evidence_obj_audit_pass": c02_noev.get("audit_pass"),
        }))

        # ---------- CB-03: delivered snapshot vs independent ledger state mismatch -> non-PASS ----------
        # (a) independent ledger copy disagrees with the delivered snapshot (evidence SHA changed in the copy)
        orig_ev_sha = embedded.get("ledger_evidence_sha256")
        flipped = (orig_ev_sha[:-1] + ("0" if orig_ev_sha[-1] != "0" else "1")) if isinstance(orig_ev_sha, str) else None
        db_mis = wd / "ledger_mismatch.db"
        _mutate_db_copy(ledger_db, db_mis,
                        [("UPDATE executions SET evidence_sha256=? WHERE execution_id=?", (flipped, "EXEC-CB-MAIN"))])
        c03a = EX07.consume_audit_verdict(p, ev, ledger_path=db_mis)
        # (b) delivered snapshot modified in-memory to claim a state the independent ledger does not have
        p_mod = copy.deepcopy(p)
        p_mod["ledger_audit_binding"]["ledger_state"] = "VERIFIED"
        p_mod["ledger_audit_binding"]["ledger_completed"] = False
        c03b = EX07.consume_audit_verdict(p_mod, ev, ledger_path=ledger_db)
        passed03 = (
            c03a.get("audit_pass") is False and c03a.get("ledger_independently_verified") is False
            and c03a.get("snapshot_consistent") is True
            and "EVIDENCE_FILE_SHA_NOT_BOUND_TO_LEDGER" in (c03a.get("blocking_reasons") or [])
            and "RESULT_EMBEDDED_SNAPSHOT_DIFFERS_FROM_INDEPENDENT_LEDGER" in (c03a.get("blocking_reasons") or [])
            and c03b.get("audit_pass") is False and c03b.get("ledger_independently_verified") is False
            and c03b.get("snapshot_consistent") is False
            and "RESULT_EMBEDDED_SNAPSHOT_DIFFERS_FROM_INDEPENDENT_LEDGER" in (c03b.get("blocking_reasons") or [])
            and c02.get("audit_pass") is True
        )
        out.append(_row("CB-03", passed03, {
            "independent_ledger_differs_from_snapshot": {
                "audit_pass": c03a.get("audit_pass"),
                "ledger_independently_verified": c03a.get("ledger_independently_verified"),
                "snapshot_consistent": c03a.get("snapshot_consistent"),
                "blocking_reasons": c03a.get("blocking_reasons")},
            "delivered_snapshot_tampered": {
                "audit_pass": c03b.get("audit_pass"),
                "ledger_independently_verified": c03b.get("ledger_independently_verified"),
                "snapshot_consistent": c03b.get("snapshot_consistent"),
                "blocking_reasons": c03b.get("blocking_reasons")},
            "control_audit_pass": c02.get("audit_pass"),
        }))

        # ---------- CB-04: ledger confirm unavailable / not provided -> independent non-PASS ----------
        c04_missing_db = EX07.consume_audit_verdict(p, ev, ledger_path=wd / "no_such_ledger.db")
        c04_exec_not_found = EX07.consume_audit_verdict(p, ev, ledger_path=ledger_db,
                                                        execution_id="EXEC-CB-NOT-IN-LEDGER")
        p_no_snap = {k: v for k, v in p.items() if k != "ledger_audit_binding"}
        c04_no_snapshot = EX07.consume_audit_verdict(p_no_snap, ev)
        db_unreadable = wd / "ledger_unreadable.db"
        shutil.copyfile(ledger_db, db_unreadable)
        os.chmod(db_unreadable, 0o000)
        try:
            c04_unreadable = EX07.consume_audit_verdict(p, ev, ledger_path=db_unreadable)
        finally:
            try:
                os.chmod(db_unreadable, 0o644)
            except OSError:
                pass
        passed04 = (
            c04_missing_db.get("audit_pass") is False
            and c04_missing_db.get("ledger_independently_verified") is False
            and c04_missing_db.get("snapshot_consistent") is True
            and c04_missing_db.get("ledger_error") == "LEDGER_DB_MISSING"
            and "LEDGER_UNAVAILABLE_OR_EXECUTION_NOT_FOUND" in (c04_missing_db.get("blocking_reasons") or [])
            and c04_exec_not_found.get("audit_pass") is False
            and c04_exec_not_found.get("ledger_independently_verified") is False
            and c04_exec_not_found.get("ledger_error") == "EXECUTION_NOT_FOUND"
            and c04_no_snapshot.get("audit_pass") is False
            and c04_no_snapshot.get("ledger_independently_verified") is False
            and c04_no_snapshot.get("snapshot_consistent") is False
            and "LEDGER_COMPLETION_BINDING_MISSING" in (c04_no_snapshot.get("blocking_reasons") or [])
            and c04_unreadable.get("audit_pass") is False
            and c04_unreadable.get("ledger_independently_verified") is False
            and str(c04_unreadable.get("ledger_error") or "").startswith("LEDGER_DB_UNREADABLE")
            and "LEDGER_UNAVAILABLE_OR_EXECUTION_NOT_FOUND" in (c04_unreadable.get("blocking_reasons") or [])
            and c02.get("audit_pass") is True
        )
        out.append(_row("CB-04", passed04, {
            "missing_db": {k: c04_missing_db.get(k) for k in (
                "audit_pass", "ledger_independently_verified", "snapshot_consistent", "ledger_error",
                "blocking_reasons")},
            "execution_not_found": {k: c04_exec_not_found.get(k) for k in (
                "audit_pass", "ledger_independently_verified", "ledger_error", "blocking_reasons")},
            "no_embedded_snapshot_no_ledger_path": {k: c04_no_snapshot.get(k) for k in (
                "audit_pass", "ledger_independently_verified", "snapshot_consistent", "blocking_reasons")},
            "unreadable_db": {k: c04_unreadable.get(k) for k in (
                "audit_pass", "ledger_independently_verified", "ledger_error", "blocking_reasons")},
        }))

        # ---------- CB-05: real read-only store (0444 file / 0555 dir) normal ledger ----------
        # Variant A: non-WAL (journal_mode=DELETE) copy in a 0555 directory
        ro_a = wd / "ro_store_nonwal"
        ro_a.mkdir(parents=True, exist_ok=True)
        db_a = ro_a / "ledger_ro.db"
        nonwal_info = _make_nonwal_copy(ledger_db, db_a)
        # Variant B: WAL-header copy (no -wal sidecar) in a 0555 directory
        ro_b = wd / "ro_store_wal"
        ro_b.mkdir(parents=True, exist_ok=True)
        db_b = ro_b / "ledger_wal_ro.db"
        shutil.copyfile(ledger_db, db_b)
        for suf in ("-wal", "-shm"):
            p_side = Path(str(db_b) + suf)
            if p_side.is_file():
                p_side.unlink()
        wal_header = db_b.read_bytes()[18:20].hex()

        def _ro_variant(ro_dir: Path, db_ro: Path) -> dict[str, Any]:
            os.chmod(db_ro, 0o444)
            os.chmod(ro_dir, 0o555)
            pre_files = sorted(x.name for x in ro_dir.iterdir())
            pre_state = _file_state(db_ro)   # readable (0444)
            try:
                rb = EX07.read_ledger_audit_binding(db_ro, "EXEC-CB-MAIN")
                cb = EX07.consume_audit_verdict(p, ev, ledger_path=db_ro)
            finally:
                post_state = _file_state(db_ro)
                post_files = sorted(x.name for x in ro_dir.iterdir())
                os.chmod(ro_dir, 0o755)
                os.chmod(db_ro, 0o644)
            return {
                "read_found": rb.get("found"), "integrity_ok": rb.get("integrity_ok"),
                "structure_ok": rb.get("structure_ok"),
                "ledger_state": rb.get("ledger_state"),
                "ledger_files_unchanged": rb.get("ledger_files_unchanged"),
                "read_strategy": rb.get("read_strategy"),
                "error": rb.get("error"),
                "consume_audit_pass": cb.get("audit_pass"),
                "consume_ledger_independently_verified": cb.get("ledger_independently_verified"),
                "consume_blocking_reasons": cb.get("blocking_reasons"),
                "pre_files": pre_files, "post_files": post_files,
                "files_unchanged": pre_files == post_files,
                "file_state_unchanged": pre_state == post_state,
                "pre_sha256": pre_state["sha256"], "post_sha256": post_state["sha256"],
            }

        va = _ro_variant(ro_a, db_a)
        vb = _ro_variant(ro_b, db_b)
        ok_ro = (lambda v: (
            v["read_found"] is True and v["integrity_ok"] is True and v["structure_ok"] is True
            and v["ledger_state"] == "COMPLETED" and v["ledger_files_unchanged"] is True
            and v["read_strategy"] == "READ_ONLY_URI_MODE_RO_IMMUTABLE_1" and v["error"] is None
            and v["consume_audit_pass"] is True and v["consume_ledger_independently_verified"] is True
            and v["consume_blocking_reasons"] == []
            and v["pre_files"] == v["post_files"] and v["file_state_unchanged"] is True
            and not any(n.endswith("-wal") or n.endswith("-shm") for n in v["post_files"])
        ))
        passed05 = bool(ok_ro(va) and ok_ro(vb)
                         and nonwal_info.get("header_bytes_18_19") == "0101"
                         and wal_header == "0202")
        out.append(_row("CB-05", passed05, {
            "nonwal_copy": nonwal_info, "wal_header_copy": {"header_bytes_18_19": wal_header},
            "nonwal_readonly_dir_0555": va, "wal_readonly_dir_0555": vb,
        }))

    finally:
        if wd.exists():
            _chmod_restore(wd)
            shutil.rmtree(wd, ignore_errors=True)
    return out


# ===========================================================================
# CB-06 / CB-07 — no auto-repair on missing structure; ledger unchanged across audit read
# ===========================================================================
def cb_06_07_tests(base: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    wd = base / "cb_ledger"
    try:
        info, r = _fresh(wd, "EXEC-CB-LEDGER")
        p = r["parsed"] or {}
        ev = _ev(wd)
        ledger_db = wd / "ledger.db"

        # ---------- CB-06: missing required table / trigger / metadata / version -> block, NO auto-repair ----------
        cases: list[dict[str, Any]] = [
            {"name": "missing_trigger", "sql": [("DROP TRIGGER ledger_events_no_delete", ())],
             "expect_issue": "MISSING_TRIGGER:ledger_events_no_delete"},
            {"name": "missing_table", "sql": [("DROP TABLE approval_consumption", ())],
             "expect_issue": "MISSING_TABLE:approval_consumption"},
            {"name": "missing_metadata", "sql": [("DELETE FROM ledger_meta WHERE key='schema_version'", ())],
             "expect_issue": "MISSING_METADATA:schema_version"},
            {"name": "schema_version_mismatch",
             "sql": [("UPDATE ledger_meta SET value='3' WHERE key='schema_version'", ())],
             "expect_issue": "SCHEMA_VERSION_MISMATCH:3"},
        ]
        case_details: list[dict[str, Any]] = []
        all_ok = True
        for c in cases:
            db_c = wd / f"ledger_{c['name']}.db"
            _mutate_db_copy(ledger_db, db_c, c["sql"])
            pre = _file_state(db_c)
            pre_snap = _ro_ledger_snapshot(db_c)
            res = EX07.read_ledger_audit_binding(db_c, "EXEC-CB-LEDGER")
            cons = EX07.consume_audit_verdict(p, ev, ledger_path=db_c)
            post = _file_state(db_c)
            post_snap = _ro_ledger_snapshot(db_c)
            no_repair = (pre == post and pre_snap["content_sha256"] == post_snap["content_sha256"]
                         and pre_snap["schema"] == post_snap["schema"] and post["exists"] is True)
            ok = (
                res.get("found") is False and res.get("structure_ok") is False
                and str(res.get("error") or "").startswith("LEDGER_REQUIRED_STRUCTURE_MISSING")
                and c["expect_issue"] in (res.get("structure_issues") or [])
                and cons.get("audit_pass") is False
                and cons.get("ledger_independently_verified") is False
                and cons.get("ledger_structure_ok") is False
                and "LEDGER_REQUIRED_STRUCTURE_MISSING" in (cons.get("blocking_reasons") or [])
                and no_repair
            )
            all_ok = all_ok and ok
            case_details.append({
                "case": c["name"], "ok": ok,
                "structure_issues": res.get("structure_issues"),
                "error": res.get("error"),
                "audit_pass": cons.get("audit_pass"),
                "ledger_independently_verified": cons.get("ledger_independently_verified"),
                "ledger_structure_ok": cons.get("ledger_structure_ok"),
                "blocking_reasons": cons.get("blocking_reasons"),
                "db_bytes_before": pre["bytes"], "db_bytes_after": post["bytes"],
                "db_sha256_unchanged": pre == post,
                "structure_and_content_unchanged": pre_snap["content_sha256"] == post_snap["content_sha256"],
            })
            try:
                db_c.unlink()
            except OSError:
                pass
        out.append(_row("CB-06", all_ok, {"cases": case_details,
                                          "note": "원장 사본에서 필수 구조를 제거한 뒤 소비·조회 전후 파일/구조가 그대로(자동 생성·수리 없음)."}))

        # ---------- CB-07: ledger content + required structure + byte SHA-256 unchanged across audit read ----------
        pre_listing = sorted(x.name for x in wd.iterdir() if x.name.startswith("ledger.db"))
        pre_files = {n: _file_state(wd / n) for n in pre_listing}
        pre_snap = _ro_ledger_snapshot(ledger_db)
        c07 = EX07.consume_audit_verdict(p, ev, ledger_path=ledger_db)
        rg = EX07.read_ledger_audit_binding(ledger_db, "EXEC-CB-LEDGER")
        post_listing = sorted(x.name for x in wd.iterdir() if x.name.startswith("ledger.db"))
        post_files = {n: _file_state(wd / n) for n in post_listing}
        post_snap = _ro_ledger_snapshot(ledger_db)
        passed07 = (
            c07.get("audit_pass") is True
            and rg.get("found") is True
            and rg.get("integrity_ok") is True and rg.get("structure_ok") is True
            and rg.get("db_file_unchanged") is True and rg.get("sidecar_files_unchanged") is True
            and rg.get("ledger_files_unchanged") is True
            and rg.get("db_sha256_before") == rg.get("db_sha256_after") == pre_files["ledger.db"]["sha256"]
            and c07.get("ledger_db_sha256_before") == c07.get("ledger_db_sha256_after")
                == pre_files["ledger.db"]["sha256"]
            and pre_listing == post_listing
            and pre_files == post_files
            and pre_snap["content_sha256"] == post_snap["content_sha256"]
            and pre_snap["structure_sha256"] == post_snap["structure_sha256"]
            and pre_snap["schema"] == post_snap["schema"]
            and pre_snap["executions"] == post_snap["executions"]
            and pre_snap["meta"] == post_snap["meta"]
        )
        # CB-07 supplement: live/uncheckpointed WAL (-wal sidecar non-empty) -> the read must use the
        # READ_ONLY_SHADOW_COPY_WITH_WAL path (copy inside the layer temp root) and leave the original
        # db/-wal/-shm files byte-identical / presence-identical.
        wal_live = wd / "ledger_live_wal.db"
        shutil.copyfile(ledger_db, wal_live)
        shadow_detail: dict[str, Any] = {}
        shadow_ok = False
        writer = sqlite3.connect(str(wal_live), isolation_level=None, timeout=10.0)
        try:
            writer.execute("PRAGMA journal_mode=WAL")
            writer.execute(
                "INSERT INTO ledger_events(execution_id, event_type, at_utc, detail) VALUES (?,?,?,?)",
                ("EXEC-CB-LEDGER", "CB07_LIVE_WAL_MARKER", C.iso_utc(), "{}"))
            live_pre_listing = sorted(x.name for x in wd.iterdir() if x.name.startswith("ledger_live_wal.db"))
            live_pre = {n: _file_state(wd / n) for n in live_pre_listing}
            pre_wal_bytes = live_pre.get("ledger_live_wal.db-wal", {}).get("bytes") or 0
            rb_live = EX07.read_ledger_audit_binding(wal_live, "EXEC-CB-LEDGER")
            live_post_listing = sorted(x.name for x in wd.iterdir() if x.name.startswith("ledger_live_wal.db"))
            live_post = {n: _file_state(wd / n) for n in live_post_listing}
            shadow_root = C.TMP_ROOT / "ledger_ro_shadow"
            shadow_leftover = sorted(x.name for x in shadow_root.iterdir()) if shadow_root.is_dir() else []
            shadow_ok = bool(
                pre_wal_bytes > 0
                and rb_live.get("read_strategy") == "READ_ONLY_SHADOW_COPY_WITH_WAL"
                and rb_live.get("shadow_copy_used") is True
                and rb_live.get("found") is True and rb_live.get("ledger_state") == "COMPLETED"
                and rb_live.get("ledger_files_unchanged") is True
                and live_pre_listing == live_post_listing and live_pre == live_post
                and shadow_leftover == []
            )
            shadow_detail = {
                "pre_wal_bytes": pre_wal_bytes,
                "read_strategy": rb_live.get("read_strategy"),
                "shadow_copy_used": rb_live.get("shadow_copy_used"),
                "found": rb_live.get("found"), "ledger_state": rb_live.get("ledger_state"),
                "ledger_files_unchanged": rb_live.get("ledger_files_unchanged"),
                "files_before": live_pre_listing, "files_after": live_post_listing,
                "file_states_unchanged": live_pre == live_post,
                "shadow_dir_leftover_entries": shadow_leftover,
                "ok": shadow_ok,
            }
        finally:
            writer.close()
        out.append(_row("CB-07", bool(passed07 and shadow_ok), {
            "consumer": {k: c07.get(k) for k in (
                "audit_pass", "ledger_db_sha256_before", "ledger_db_sha256_after", "ledger_files_unchanged",
                "ledger_read_strategy", "blocking_reasons")},
            "read_binding": {k: rg.get(k) for k in (
                "found", "integrity_ok", "structure_ok", "db_file_unchanged", "sidecar_files_unchanged",
                "ledger_files_unchanged", "db_sha256_before", "db_sha256_after", "sidecar_before", "sidecar_after")},
            "ledger_db_sha256": pre_files["ledger.db"]["sha256"],
            "file_listing_before": pre_listing, "file_listing_after": post_listing,
            "content_sha256_before": pre_snap["content_sha256"], "content_sha256_after": post_snap["content_sha256"],
            "structure_sha256_before": pre_snap["structure_sha256"], "structure_sha256_after": post_snap["structure_sha256"],
            "files_unchanged": pre_files == post_files,
            "live_wal_shadow_copy": shadow_detail,
        }))
    finally:
        shutil.rmtree(wd, ignore_errors=True)
    return out


# ===========================================================================
# CB-08 / CB-09 — evidence / result file read failure -> structured non-PASS
# ===========================================================================
def cb_08_09_tests(base: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []

    def _with_injected_oserror(target: Path, fn):
        orig = pathlib.Path.read_bytes
        target_str = str(target.resolve())

        def fake_read_bytes(self):
            try:
                same = str(self.resolve()) == target_str
            except Exception:
                same = False
            if same:
                raise OSError(5, "Input/output error")
            return orig(self)

        pathlib.Path.read_bytes = fake_read_bytes
        try:
            return fn()
        finally:
            pathlib.Path.read_bytes = orig

    # ---------- CB-08: evidence file read failure ----------
    wd8 = base / "cb08"
    try:
        info, r = _fresh(wd8, "EXEC-CB-08")
        p = r["parsed"] or {}
        ev = _ev(wd8)
        ledger_db = wd8 / "ledger.db"
        ev_path = wd8 / "evidence.json"
        os.chmod(ev_path, 0o000)
        try:
            c_perm = EX07.consume_audit_verdict(p, ev, ledger_path=ledger_db)
        finally:
            os.chmod(ev_path, 0o644)
        c_eio = _with_injected_oserror(ev_path, lambda: EX07.consume_audit_verdict(p, ev, ledger_path=ledger_db))
        c_ok = EX07.consume_audit_verdict(p, ev, ledger_path=ledger_db)
        passed08 = (
            c_perm.get("audit_pass") is False
            and c_perm.get("ledger_independently_verified") is False
            and bool(c_perm.get("evidence_read_error"))
            and any(str(x).startswith("EVIDENCE_READ_ERROR:") for x in (c_perm.get("blocking_reasons") or []))
            and "EVIDENCE_READ_ERROR:PermissionError" in (c_perm.get("blocking_reasons") or [])
            and c_eio.get("audit_pass") is False
            and c_eio.get("ledger_independently_verified") is False
            and bool(c_eio.get("evidence_read_error"))
            and "EVIDENCE_READ_ERROR:OSError" in (c_eio.get("blocking_reasons") or [])
            and c_ok.get("audit_pass") is True
        )
        out.append(_row("CB-08", passed08, {
            "permission_denied": {k: c_perm.get(k) for k in (
                "audit_pass", "ledger_independently_verified", "evidence_read_error", "blocking_reasons")},
            "oserror_eio": {k: c_eio.get(k) for k in (
                "audit_pass", "ledger_independently_verified", "evidence_read_error", "blocking_reasons")},
            "control_authorized": c_ok.get("audit_pass"),
        }))
    finally:
        if wd8.exists():
            _chmod_restore(wd8)
            shutil.rmtree(wd8, ignore_errors=True)

    # ---------- CB-09: result file read failure ----------
    wd9 = base / "cb09"
    try:
        info, r = _fresh(wd9, "EXEC-CB-09")
        p = r["parsed"] or {}
        ev = _ev(wd9)
        ledger_db = wd9 / "ledger.db"
        res_path = wd9 / "result.json"
        os.chmod(res_path, 0o000)
        try:
            c_perm = EX07.consume_audit_verdict(p, ev, ledger_path=ledger_db)
        finally:
            os.chmod(res_path, 0o644)
        c_eio = _with_injected_oserror(res_path, lambda: EX07.consume_audit_verdict(p, ev, ledger_path=ledger_db))
        c_ok = EX07.consume_audit_verdict(p, ev, ledger_path=ledger_db)
        passed09 = (
            c_perm.get("audit_pass") is False
            and c_perm.get("ledger_independently_verified") is False
            and bool(c_perm.get("result_read_error"))
            and "RESULT_READ_ERROR:PermissionError" in (c_perm.get("blocking_reasons") or [])
            and c_eio.get("audit_pass") is False
            and c_eio.get("ledger_independently_verified") is False
            and bool(c_eio.get("result_read_error"))
            and "RESULT_READ_ERROR:OSError" in (c_eio.get("blocking_reasons") or [])
            and c_ok.get("audit_pass") is True
        )
        out.append(_row("CB-09", passed09, {
            "permission_denied": {k: c_perm.get(k) for k in (
                "audit_pass", "ledger_independently_verified", "result_read_error", "blocking_reasons")},
            "oserror_eio": {k: c_eio.get(k) for k in (
                "audit_pass", "ledger_independently_verified", "result_read_error", "blocking_reasons")},
            "control_authorized": c_ok.get("audit_pass"),
        }))
    finally:
        if wd9.exists():
            _chmod_restore(wd9)
            shutil.rmtree(wd9, ignore_errors=True)
    return out


# ===========================================================================
# CB-10 — existing normal / deny / unconfirmed consumption paths preserved
# ===========================================================================
def cb_10_tests(base: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []

    # normal path
    wd = base / "cb10_normal"
    normal_detail: dict[str, Any] = {}
    try:
        info, r = _fresh(wd, "EXEC-CB-10N")
        p = r["parsed"] or {}
        ev = _ev(wd)
        ledger_db = wd / "ledger.db"
        c_ok = EX07.consume_audit_verdict(p, ev, ledger_path=ledger_db)          # independent PASS
        c_embed = EX07.consume_audit_verdict(p, ev)                             # snapshot only -> non-PASS
        c_ev_only = EX07.consume_audit_verdict(ev)                              # evidence only -> non-PASS
        c_chain_false = EX07.consume_audit_verdict(dict(p, evidence_chain_valid=False), ev, ledger_path=ledger_db)
        c_chain_null = EX07.consume_audit_verdict(dict(p, evidence_chain_valid=None), ev, ledger_path=ledger_db)
        c_appr_mis = EX07.consume_audit_verdict(dict(p, approval_record_id="APPR-OTHER"), ev, ledger_path=ledger_db)
        ev_other = copy.deepcopy(ev)
        ev_other["execution_id"] = "EXEC-CB-10-OTHER"
        c_cross = EX07.consume_audit_verdict(p, ev_other, ledger_path=ledger_db)
        c_verdict_fail = EX07.consume_audit_verdict(dict(p, final_trust_verdict="FAIL"), ev, ledger_path=ledger_db)
        normal_ok = (
            c_ok.get("audit_pass") is True and c_ok.get("ledger_independently_verified") is True
            and c_embed.get("audit_pass") is False and c_embed.get("snapshot_consistent") is True
            and c_embed.get("ledger_independently_verified") is False
            and c_ev_only.get("audit_pass") is False and c_ev_only.get("evidence_claimed_pass") is True
            and c_ev_only.get("evidence_self_valid") is True
            and c_chain_false.get("audit_pass") is False and c_chain_null.get("audit_pass") is False
            and "EVIDENCE_CHAIN_VALID_NOT_EXPLICIT_TRUE" in (c_chain_null.get("blocking_reasons") or [])
            and c_appr_mis.get("audit_pass") is False
            and "APPROVAL_RECORD_ID_MISMATCH" in (c_appr_mis.get("blocking_reasons") or [])
            and c_cross.get("audit_pass") is False
            and "EXECUTION_ID_MISMATCH" in (c_cross.get("blocking_reasons") or [])
            and c_verdict_fail.get("audit_pass") is False
            and "FINAL_VERDICT_NOT_PASS" in (c_verdict_fail.get("blocking_reasons") or [])
        )
        normal_detail = {
            "ok": normal_ok,
            "independent_pass_audit_pass": c_ok.get("audit_pass"),
            "embedded_only_audit_pass": c_embed.get("audit_pass"),
            "embedded_only_snapshot_consistent": c_embed.get("snapshot_consistent"),
            "evidence_only": {k: c_ev_only.get(k) for k in ("audit_pass", "evidence_claimed_pass", "evidence_self_valid")},
            "chain_false_audit_pass": c_chain_false.get("audit_pass"),
            "chain_null_audit_pass": c_chain_null.get("audit_pass"),
            "approval_mismatch_audit_pass": c_appr_mis.get("audit_pass"),
            "cross_execution_audit_pass": c_cross.get("audit_pass"),
            "verdict_fail_audit_pass": c_verdict_fail.get("audit_pass"),
        }
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    # unconfirmed path 1: pre-ledger evidence (ledger still VERIFIED, evidence SHA not recorded)
    wd_pre = base / "cb10_pre"
    pre_detail: dict[str, Any] = {}
    try:
        info_pre = H.prepare_scenario(wd_pre, execution_id="EXEC-CB-10PRE", approval_record_id="APPR-EXEC-CB-10PRE")
        H.run_pipeline(wd_pre, fault_point="AFTER_EVIDENCE_PERSISTED_BEFORE_LEDGER_RECORD",
                       now_kst=info_pre["eval_now_kst"])
        ev_pre = _ev(wd_pre)
        rg_pre = EX07.read_ledger_audit_binding(wd_pre / "ledger.db", "EXEC-CB-10PRE")
        fake_result = {"execution_id": "EXEC-CB-10PRE", "approval_record_id": "APPR-EXEC-CB-10PRE",
                       "final_trust_verdict": "PASS", "verdict": "PASS",
                       "verdicts": ev_pre.get("verdicts"), "evidence_chain_valid": True}
        c_pre = EX07.consume_audit_verdict(fake_result, ev_pre, ledger_path=wd_pre / "ledger.db")
        c_pre_embed = EX07.consume_audit_verdict(fake_result, ev_pre)
        pre_ok = (
            rg_pre.get("found") is True and rg_pre.get("ledger_state") == "VERIFIED"
            and rg_pre.get("ledger_evidence_sha256") is None
            and c_pre.get("audit_pass") is False and c_pre.get("ledger_independently_verified") is False
            and "LEDGER_NOT_COMPLETED" in (c_pre.get("blocking_reasons") or [])
            and c_pre_embed.get("audit_pass") is False
            and ev_pre.get("evidence_status") == "COMPLETED"
            and ((ev_pre.get("verdicts") or {}).get("final_trust_verdict") == "PASS")
        )
        pre_detail = {"ok": pre_ok, "ledger_state": rg_pre.get("ledger_state"),
                      "ledger_evidence_sha256": rg_pre.get("ledger_evidence_sha256"),
                      "audit_pass_ledger": c_pre.get("audit_pass"),
                      "audit_pass_embedded": c_pre_embed.get("audit_pass"),
                      "blocking_reasons": c_pre.get("blocking_reasons")}
    finally:
        shutil.rmtree(wd_pre, ignore_errors=True)

    # unconfirmed path 2: EXECUTION_UNCERTAIN (parent killed after child start, resume records
    # EXECUTION_UNCERTAIN, second resume re-verifies and stays UNCONFIRMED / non-PASS)
    wd_u = base / "cb10_uncertain"
    unc_detail: dict[str, Any] = {}
    try:
        info_u = H.prepare_scenario(wd_u, execution_id="EXEC-CB-10U", approval_record_id="APPR-EXEC-CB-10U",
                                    scenario="sleep_short", timeout_seconds=6.0)
        H.run_pipeline(wd_u, fault_point="AFTER_CHILD_STARTED", now_kst=info_u["eval_now_kst"])
        r_u1 = H.run_pipeline(wd_u, resume=True, execution_id="EXEC-CB-10U", now_kst=info_u["eval_now_kst"])
        p_u1 = r_u1["parsed"] or {}
        r_u = H.run_pipeline(wd_u, resume=True, execution_id="EXEC-CB-10U", now_kst=info_u["eval_now_kst"])
        p_u = r_u["parsed"] or {}
        ev_u = _ev(wd_u)
        c_u = EX07.consume_audit_verdict(p_u, ev_u, ledger_path=wd_u / "ledger.db")
        c_u_embed = EX07.consume_audit_verdict(p_u, ev_u)
        unc_ok = (
            p_u1.get("status") == "EXECUTION_UNCERTAIN"
            and p_u1.get("final_trust_verdict") == "UNCONFIRMED"
            and p_u.get("status") == "RESUME_REFUSED"
            and p_u.get("reason") == "EXECUTION_UNCERTAIN_NO_AUTO_REEXECUTION"
            and p_u.get("final_trust_verdict") == "UNCONFIRMED"
            and (p_u.get("reverification") or {}).get("ok") is True
            and ev_u.get("evidence_status") == "EXECUTION_UNCERTAIN"
            and c_u.get("audit_pass") is False and c_u.get("ledger_independently_verified") is False
            and c_u.get("ledger_state") == "EXECUTION_UNCERTAIN"
            and "LEDGER_NOT_COMPLETED" in (c_u.get("blocking_reasons") or [])
            and c_u_embed.get("audit_pass") is False
        )
        unc_detail = {"ok": unc_ok,
                      "first_resume_status": p_u1.get("status"),
                      "first_resume_final": p_u1.get("final_trust_verdict"),
                      "second_resume_status": p_u.get("status"),
                      "second_resume_reason": p_u.get("reason"),
                      "second_resume_final": p_u.get("final_trust_verdict"),
                      "reverification_ok": (p_u.get("reverification") or {}).get("ok"),
                      "evidence_status": ev_u.get("evidence_status"),
                      "audit_pass": c_u.get("audit_pass"), "ledger_state": c_u.get("ledger_state"),
                      "blocking_reasons": c_u.get("blocking_reasons")}
    finally:
        shutil.rmtree(wd_u, ignore_errors=True)

    passed = bool(normal_detail.get("ok") and pre_detail.get("ok") and unc_detail.get("ok"))
    out.append(_row("CB-10", passed, {
        "normal_and_denied_paths": normal_detail,
        "unconfirmed_pre_ledger": pre_detail,
        "unconfirmed_execution_uncertain": unc_detail,
        "existing_suites_note": ("기존 정상·거부·미확인 소비 경로 시험(CONS-01~09, TC-01~05, REMED-F05 외부 소비)은 "
                                 "그대로 유지되며 run_all_tests 의 GLOBAL-LEGACY-206 및 TRUST-CLOSURE 검사가 별도로 확인한다."),
    }))
    return out


def run_all(base: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for fn in (cb_01_04_tests, cb_06_07_tests, cb_08_09_tests, cb_10_tests):
        try:
            rows.extend(fn(base))
        except Exception as exc:
            import traceback
            rows.append(_row(f"CONSUMER-BOUNDARY-{fn.__name__.upper()}-HARNESS-ERROR", False,
                             {"error": f"{type(exc).__name__}:{exc}", "traceback": traceback.format_exc()[-1500:]}))
    return rows
