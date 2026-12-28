#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS-EXECUTION-LAYER-CB-FINAL-01 — FCB-01..07 consumer-boundary final patch tests.

Implements the Astra IAAS-EL-R1-CONSUMER-BOUNDARY-PILOT-004 (Handover v11.9) closing conditions:

  CBOUND-F01 (High)  ex07_evidence.py ledger file observation handling
      FCB-01  main DB normal + WAL unreadable -> ledger_independently_verified False, audit_pass False
      FCB-02  identical WAL observation error before/after -> NEVER promoted to unchanged=True
      FCB-03  latest state committed ONLY in the WAL -> reflected by the shadow-copy read
              (state marker AND a WAL-only COMPLETED commit -> audit PASS)
      FCB-04  unobservable sidecar (WAL exists-unreadable / WAL existence-unknown / SHM / DB)
              -> state + cause structured (observed=False, error) and audit blocked
  CBOUND-F02 (Medium)  FCB-05  negative evidence tests WITH the normal independent ledger_path given
              -> non-PASS comes from the evidence-validation blocking reason, not ledger absence
  FCB-06  existing V3 contract preserved (embedded snapshot only -> consistency only; ledger_path -> PASS)
  FCB-07  final report/raw-JSON hash citation errata (built with this run's CB-07 raw detail and the
              pre-fix repro JSON; see fcb_07_and_errata())

All tests are synthetic fixture tests (fixture_only=true).  Every write stays inside
/workspace/.tmp/iaas_cb_final_01/ and each test removes its own workdir.
"""

from __future__ import annotations

import copy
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

FROZEN_CB_DIR = C.DOWNLOADS / "iaas-execution-layer-consumer-boundary-01"
FROZEN_REPORT = FROZEN_CB_DIR / "00-CONSUMER-BOUNDARY-01-REPORT.md"
FROZEN_TEST_RESULTS = FROZEN_CB_DIR / "test-results.json"
FROZEN_PRE_FIX_REPRO = FROZEN_CB_DIR / "pre-fix-consumer-boundary-repro.json"

# Citations exactly as printed in the FROZEN round-4 report / audit request (CBOUND-F03 evidence)
FROZEN_CITED_CB07_DB_SHA_ABBR = "0d4e7f00\u2026e8fd"
FROZEN_CITED_TCLOS_F02_SHA_BEFORE_ABBR = "10a8ce\u2026"
FROZEN_CITED_TCLOS_F02_SHA_AFTER_ABBR = "315827\u2026"


def _row(tid: str, passed: bool, detail: Any) -> dict[str, Any]:
    return {"id": tid, "passed": bool(passed), "detail": detail}


def _ev(wd: Path) -> dict[str, Any]:
    obj, _e, _s, _b = C.load_json_strict(wd / "evidence.json")
    return obj if isinstance(obj, dict) else {}


def _fresh(wd: Path, eid: str):
    info = H.prepare_scenario(wd, execution_id=eid, approval_record_id="APPR-" + eid)
    r = H.run_pipeline(wd, now_kst=info["eval_now_kst"])
    return info, r


def _file_state(p: Path) -> dict[str, Any]:
    if not p.is_file():
        return {"exists": False, "bytes": 0, "sha256": None}
    raw = p.read_bytes()
    return {"exists": True, "bytes": len(raw), "sha256": C.sha256_bytes(raw)}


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


def _mutate_db_copy(src_db: Path, dst_db: Path, statements: list[tuple[str, tuple[Any, ...]]]) -> None:
    shutil.copyfile(src_db, dst_db)
    conn = sqlite3.connect(str(dst_db), isolation_level=None, timeout=10.0)
    try:
        conn.execute("PRAGMA busy_timeout=10000")
        for sql, params in statements:
            conn.execute(sql, params)
    finally:
        conn.close()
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


def _main_db_only_state(src_db: Path, oracle_path: Path, execution_id: str) -> dict[str, Any]:
    """Read ONLY the main DB file (no -wal/-shm sidecars) with immutable=1 -> the stale-state oracle."""
    if oracle_path.exists():
        oracle_path.unlink()
    shutil.copyfile(src_db, oracle_path)
    uri = "file:" + urllib.parse.quote(str(oracle_path.resolve())) + "?mode=ro&immutable=1"
    conn = sqlite3.connect(uri, uri=True, timeout=5.0)
    try:
        row = conn.execute("SELECT state FROM executions WHERE execution_id=?", (execution_id,)).fetchone()
        comp = conn.execute(
            "SELECT count(*) FROM state_transitions WHERE execution_id=? AND to_state='COMPLETED'",
            (execution_id,)).fetchone()
    finally:
        conn.close()
    return {"state": row[0] if row else None, "completed_transition_count": comp[0] if comp else None}


def _with_read_bytes_fail_after_first(target: Path, fn):
    """Let the first read_bytes(target) succeed (before-state) and make the second one fail (after-state)."""
    orig = pathlib.Path.read_bytes
    target_str = str(target.resolve())
    calls = {"n": 0}

    def fake_read_bytes(self):
        try:
            same = str(self.resolve()) == target_str
        except Exception:
            same = False
        if same:
            calls["n"] += 1
            if calls["n"] >= 2:
                raise OSError(5, "Input/output error")
        return orig(self)

    pathlib.Path.read_bytes = fake_read_bytes
    try:
        return fn(), calls
    finally:
        pathlib.Path.read_bytes = orig


def _with_stat_error(target: Path, fn):
    """Make os.stat(target) raise PermissionError while every other stat passes through."""
    orig = os.stat
    target_str = str(target)

    def fake_stat(path, *args, **kwargs):
        try:
            same = os.fspath(path) == target_str
        except Exception:
            same = False
        if same:
            raise PermissionError(13, "Permission denied")
        return orig(path, *args, **kwargs)

    os.stat = fake_stat
    try:
        return fn()
    finally:
        os.stat = orig


def _prepare_live_wal_copy(ledger_db: Path, dst_db: Path, execution_id: str, new_state: str):
    """Copy a COMPLETED ledger and commit a state change ONLY into its WAL (autocheckpoint off).

    Returns the open writer connection (kept open by the caller until assertions finish).
    """
    shutil.copyfile(ledger_db, dst_db)
    writer = sqlite3.connect(str(dst_db), isolation_level=None, timeout=10.0)
    writer.execute("PRAGMA busy_timeout=10000")
    writer.execute("PRAGMA journal_mode=WAL")
    writer.execute("PRAGMA wal_autocheckpoint=0")
    writer.execute("UPDATE executions SET state=? WHERE execution_id=?", (new_state, execution_id))
    return writer


def _close_writer(writer: sqlite3.Connection | None) -> None:
    if writer is not None:
        try:
            writer.close()
        except Exception:
            pass


def _wal_unreadable_scenario(base: Path, name: str, eid: str) -> dict[str, Any]:
    """Main DB normal (COMPLETED) + genuine live WAL with a WAL-only state change, -wal chmod 000."""
    wd = base / name
    res: dict[str, Any] = {"wd": wd}
    try:
        _info, r = _fresh(wd, eid)
        p = r["parsed"] or {}
        ev = _ev(wd)
        ledger_db = wd / "ledger.db"
        res["control"] = EX07.consume_audit_verdict(p, ev, ledger_path=ledger_db)
        wal_db = wd / "ledger_wal.db"
        writer = _prepare_live_wal_copy(ledger_db, wal_db, eid, "VERIFIED")
        res["writer"] = writer
        wal_path = Path(str(wal_db) + "-wal")
        res["wal_path"] = wal_path
        res["wal_bytes_live"] = wal_path.stat().st_size
        res["main_db_only_state"] = _main_db_only_state(wal_db, wd / "oracle_main.db", eid)
        os.chmod(wal_path, 0o000)
        try:
            res["read"] = EX07.read_ledger_audit_binding(wal_db, eid)
            res["consume"] = EX07.consume_audit_verdict(p, ev, ledger_path=wal_db)
        finally:
            os.chmod(wal_path, 0o644)
        res["p"] = p
        res["ev"] = ev
        res["ledger_db"] = ledger_db
        return res
    except Exception:
        _close_writer(res.get("writer"))
        raise


# ===========================================================================
# FCB-01 / FCB-02 — WAL unreadable; identical before/after observation error
# ===========================================================================
def fcb_01_02_tests(base: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []

    # ---------- FCB-01: main DB normal + WAL unreadable -> independent False / audit False ----------
    try:
        s = _wal_unreadable_scenario(base, "fcb01", "EXEC-FCB-01")
        try:
            rb = s["read"]
            cb = s["consume"]
            ctrl = s["control"]
            wal_before = rb.get("sidecar_before", {}).get("wal", {})
            wal_after = rb.get("sidecar_after", {}).get("wal", {})
            passed01 = bool(
                ctrl.get("audit_pass") is True
                and s["wal_bytes_live"] > 0
                and s["main_db_only_state"].get("state") == "COMPLETED"
                and rb.get("found") is False
                and str(rb.get("error") or "").startswith("LEDGER_WAL_UNOBSERVED:EXISTS_BUT_UNREADABLE:")
                and "PermissionError" in str(rb.get("error") or "")
                and rb.get("read_strategy") is None
                and rb.get("observation_complete") is False
                and rb.get("db_observed") is True
                and rb.get("wal_observed") is False
                and rb.get("shm_observed") is True
                and rb.get("ledger_files_unchanged") is None
                and wal_before.get("observed") is False and wal_before.get("exists") is True
                and wal_before.get("bytes") is None and wal_before.get("sha256") is None
                and "PermissionError" in str(wal_before.get("error") or "")
                and wal_after.get("observed") is False
                and "wal:before" in (rb.get("unobserved_files") or [])
                and "wal:after" in (rb.get("unobserved_files") or [])
                and cb.get("audit_pass") is False
                and cb.get("ledger_independently_verified") is False
                and "LEDGER_WAL_UNOBSERVED" in (cb.get("blocking_reasons") or [])
                and "LEDGER_UNAVAILABLE_OR_EXECUTION_NOT_FOUND" in (cb.get("blocking_reasons") or [])
                and "LEDGER_FILES_UNCHANGED_UNVERIFIED" in (cb.get("blocking_reasons") or [])
                and "LEDGER_FILE_OBSERVATION_INCOMPLETE" in (cb.get("blocking_reasons") or [])
                and str(cb.get("ledger_error") or "").startswith("LEDGER_WAL_UNOBSERVED")
                and cb.get("ledger_wal_observed") is False
                and cb.get("ledger_db_observed") is True
                and cb.get("ledger_observation_complete") is False
            )
            out.append(_row("FCB-01", passed01, {
                "scenario": "main DB normal (COMPLETED) + genuine live WAL (WAL-only commit state=VERIFIED) + -wal chmod 000",
                "wal_bytes_live": s["wal_bytes_live"],
                "main_db_only_state_before_read": s["main_db_only_state"],
                "control_audit_pass": ctrl.get("audit_pass"),
                "read_binding": {k: rb.get(k) for k in (
                    "found", "error", "read_strategy", "observation_complete", "db_observed", "wal_observed",
                    "shm_observed", "ledger_files_unchanged", "unobserved_files", "observation_errors")},
                "wal_state_before": wal_before, "wal_state_after": wal_after,
                "consumer": {k: cb.get(k) for k in (
                    "audit_pass", "ledger_independently_verified", "ledger_error", "ledger_wal_observed",
                    "ledger_db_observed", "ledger_observation_complete", "ledger_files_unchanged",
                    "ledger_unobserved_files", "blocking_reasons")},
            }))
        finally:
            _close_writer(s.get("writer"))
            shutil.rmtree(s["wd"], ignore_errors=True)
    except Exception as exc:
        import traceback
        out.append(_row("FCB-01", False, {"error": f"{type(exc).__name__}:{exc}",
                                          "traceback": traceback.format_exc()[-1200:]}))

    # ---------- FCB-02: identical before/after observation error -> NEVER promoted to unchanged ----------
    try:
        s = _wal_unreadable_scenario(base, "fcb02a", "EXEC-FCB-02A")
        try:
            rb = s["read"]
            cb = s["consume"]
            wal_before = rb.get("sidecar_before", {}).get("wal", {})
            wal_after = rb.get("sidecar_after", {}).get("wal", {})
            same_error_before_after = bool(wal_before == wal_after and wal_before.get("observed") is False
                                           and "PermissionError" in str(wal_before.get("error") or ""))
            sub_a_ok = bool(
                same_error_before_after
                and rb.get("ledger_files_unchanged") is None
                and rb.get("sidecar_files_unchanged") is None
                and rb.get("sidecar_unchanged") == {"wal": None, "shm": True}
                and rb.get("observation_complete") is False
                and cb.get("audit_pass") is False
                and cb.get("ledger_independently_verified") is False
                and "LEDGER_FILES_UNCHANGED_UNVERIFIED" in (cb.get("blocking_reasons") or [])
                and cb.get("ledger_files_unchanged") is None
            )
        finally:
            _close_writer(s.get("writer"))
            shutil.rmtree(s["wd"], ignore_errors=True)

        # sub-case (b): before-state observed (0-byte WAL), after-state observation fails (EIO)
        wd = base / "fcb02b"
        sub_b_ok = False
        detail_b: dict[str, Any] = {}
        try:
            _info, r = _fresh(wd, "EXEC-FCB-02B")
            p = r["parsed"] or {}
            ev = _ev(wd)
            ledger_db = wd / "ledger.db"
            db2 = wd / "ledger_after_fail.db"
            shutil.copyfile(ledger_db, db2)
            wal2 = Path(str(db2) + "-wal")
            wal2.write_bytes(b"")
            rb_ok = EX07.read_ledger_audit_binding(db2, "EXEC-FCB-02B")
            c_ok = EX07.consume_audit_verdict(p, ev, ledger_path=db2)
            rb_fail = _with_read_bytes_fail_after_first(wal2, lambda: EX07.read_ledger_audit_binding(db2, "EXEC-FCB-02B"))[0]
            c_fail = _with_read_bytes_fail_after_first(wal2, lambda: EX07.consume_audit_verdict(p, ev, ledger_path=db2))[0]
            sub_b_ok = bool(
                rb_ok.get("found") is True and rb_ok.get("ledger_files_unchanged") is True
                and rb_ok.get("observation_complete") is True and c_ok.get("audit_pass") is True
                and rb_fail.get("found") is True and rb_fail.get("ledger_state") == "COMPLETED"
                and rb_fail["sidecar_before"]["wal"].get("observed") is True
                and rb_fail["sidecar_before"]["wal"].get("bytes") == 0
                and rb_fail["sidecar_after"]["wal"].get("observed") is False
                and rb_fail["sidecar_after"]["wal"].get("exists") is True
                and "OSError" in str(rb_fail["sidecar_after"]["wal"].get("error") or "")
                and rb_fail.get("ledger_files_unchanged") is None
                and rb_fail.get("sidecar_files_unchanged") is None
                and rb_fail.get("observation_complete") is False
                and rb_fail.get("unobserved_files") == ["wal:after"]
                and rb_fail.get("error") is None
                and c_fail.get("audit_pass") is False
                and c_fail.get("ledger_independently_verified") is False
                and "LEDGER_WAL_UNOBSERVED" in (c_fail.get("blocking_reasons") or [])
                and "LEDGER_FILE_OBSERVATION_INCOMPLETE" in (c_fail.get("blocking_reasons") or [])
                and "LEDGER_FILES_UNCHANGED_UNVERIFIED" in (c_fail.get("blocking_reasons") or [])
                and c_fail.get("ledger_files_unchanged") is None
                and c_fail.get("ledger_error") is None
            )
            detail_b = {
                "control": {"found": rb_ok.get("found"), "ledger_files_unchanged": rb_ok.get("ledger_files_unchanged"),
                            "observation_complete": rb_ok.get("observation_complete"), "audit_pass": c_ok.get("audit_pass")},
                "injected_after_state_error": {
                    "found": rb_fail.get("found"), "ledger_state": rb_fail.get("ledger_state"),
                    "wal_before": rb_fail.get("sidecar_before", {}).get("wal"),
                    "wal_after": rb_fail.get("sidecar_after", {}).get("wal"),
                    "ledger_files_unchanged": rb_fail.get("ledger_files_unchanged"),
                    "sidecar_files_unchanged": rb_fail.get("sidecar_files_unchanged"),
                    "observation_complete": rb_fail.get("observation_complete"),
                    "unobserved_files": rb_fail.get("unobserved_files"), "error": rb_fail.get("error")},
                "consumer": {k: c_fail.get(k) for k in (
                    "audit_pass", "ledger_independently_verified", "ledger_files_unchanged", "ledger_error",
                    "blocking_reasons")},
            }
        finally:
            if wd.exists():
                _chmod_restore(wd)
                shutil.rmtree(wd, ignore_errors=True)

        out.append(_row("FCB-02", bool(sub_a_ok and sub_b_ok), {
            "sub_a_same_wal_observation_error_before_after": {
                "ok": sub_a_ok, "identical_error_states": same_error_before_after,
                "wal_state": wal_before,
                "ledger_files_unchanged": rb.get("ledger_files_unchanged"),
                "sidecar_files_unchanged": rb.get("sidecar_files_unchanged"),
                "sidecar_unchanged": rb.get("sidecar_unchanged"),
                "audit_pass": cb.get("audit_pass"),
                "blocking_reasons": cb.get("blocking_reasons")},
            "sub_b_observed_before_unobserved_after": {"ok": sub_b_ok, **detail_b},
        }))
    except Exception as exc:
        import traceback
        out.append(_row("FCB-02", False, {"error": f"{type(exc).__name__}:{exc}",
                                          "traceback": traceback.format_exc()[-1200:]}))
    return out


# ===========================================================================
# FCB-03 — latest state committed ONLY in the WAL is actually reflected (shadow copy read)
# ===========================================================================
def fcb_03_tests(base: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    wd = base / "fcb03"
    writer = None
    writer2 = None
    try:
        eid = "EXEC-FCB-03"
        _info, r = _fresh(wd, eid)
        p = r["parsed"] or {}
        ev = _ev(wd)
        ledger_db = wd / "ledger.db"

        # ---- Case A: WAL-only state change (COMPLETED -> VERIFIED) is what the read returns ----
        wal_state_db = wd / "wal_state.db"
        writer = _prepare_live_wal_copy(ledger_db, wal_state_db, eid, "VERIFIED")
        wal_a = Path(str(wal_state_db) + "-wal")
        main_a = _main_db_only_state(wal_state_db, wd / "oracle_a.db", eid)
        wal_a_bytes = wal_a.stat().st_size if wal_a.is_file() else None
        rb_a = EX07.read_ledger_audit_binding(wal_state_db, eid)
        c_a = EX07.consume_audit_verdict(p, ev, ledger_path=wal_state_db)
        shadow_root = C.TMP_ROOT / "ledger_ro_shadow"
        shadow_leftover_a = sorted(x.name for x in shadow_root.iterdir()) if shadow_root.is_dir() else []
        ok_a = bool(
            wal_a.is_file() and (wal_a_bytes or 0) > 0
            and main_a.get("state") == "COMPLETED"
            and rb_a.get("read_strategy") == "READ_ONLY_SHADOW_COPY_WITH_WAL"
            and rb_a.get("shadow_copy_used") is True
            and rb_a.get("found") is True
            and rb_a.get("ledger_state") == "VERIFIED"        # the WAL-only latest committed state
            and rb_a.get("ledger_completed") is False
            and rb_a.get("observation_complete") is True
            and rb_a.get("wal_observed") is True
            and rb_a.get("ledger_files_unchanged") is True
            and rb_a.get("error") is None
            and (rb_a["sidecar_before"]["wal"].get("bytes") or 0) > 0
            and rb_a["sidecar_before"]["wal"].get("sha256") is not None
            and c_a.get("audit_pass") is False
            and c_a.get("ledger_independently_verified") is False
            and c_a.get("ledger_state") == "VERIFIED"
            and c_a.get("ledger_read_strategy") == "READ_ONLY_SHADOW_COPY_WITH_WAL"
            and "LEDGER_NOT_COMPLETED" in (c_a.get("blocking_reasons") or [])
            and shadow_leftover_a == []
        )
        _close_writer(writer)
        writer = None

        # ---- Case B: WAL-only COMPLETED commit turns the stale main-DB state (VERIFIED) into audit PASS ----
        eid_b = "EXEC-FCB-03B"
        wd_b = base / "fcb03b"
        _info_b, r_b = _fresh(wd_b, eid_b)
        p_b = r_b["parsed"] or {}
        ev_b = _ev(wd_b)
        ledger_b = wd_b / "ledger.db"
        db_b = wd_b / "wal_complete.db"
        shutil.copyfile(ledger_b, db_b)
        conn = sqlite3.connect(str(db_b), isolation_level=None, timeout=10.0)
        try:
            conn.execute("PRAGMA busy_timeout=10000")
            conn.execute("DROP TRIGGER state_transitions_no_delete")
            conn.execute("DELETE FROM state_transitions WHERE execution_id=? AND to_state='COMPLETED'", (eid_b,))
            conn.execute("UPDATE executions SET state='VERIFIED' WHERE execution_id=?", (eid_b,))
            conn.execute("CREATE TRIGGER state_transitions_no_delete BEFORE DELETE ON state_transitions "
                         "BEGIN SELECT RAISE(ABORT, 'STATE_TRANSITIONS_APPEND_ONLY'); END")
        finally:
            conn.close()
        for suf in ("-wal", "-shm"):
            q = Path(str(db_b) + suf)
            if q.is_file():
                q.unlink()
        # control: main DB alone = VERIFIED, no COMPLETED transition -> non-PASS
        rb_b_base = EX07.read_ledger_audit_binding(db_b, eid_b)
        c_b_base = EX07.consume_audit_verdict(p_b, ev_b, ledger_path=db_b)
        # WAL-only commit: COMPLETED state + COMPLETED transition (autocheckpoint off, writer kept open)
        writer2 = sqlite3.connect(str(db_b), isolation_level=None, timeout=10.0)
        writer2.execute("PRAGMA busy_timeout=10000")
        writer2.execute("PRAGMA journal_mode=WAL")
        writer2.execute("PRAGMA wal_autocheckpoint=0")
        writer2.execute("BEGIN")
        writer2.execute("UPDATE executions SET state='COMPLETED' WHERE execution_id=?", (eid_b,))
        writer2.execute(
            "INSERT INTO state_transitions(execution_id, from_state, to_state, at_utc, reason, detail) "
            "VALUES (?,?,?,?,?,?)", (eid_b, "VERIFIED", "COMPLETED", C.iso_utc(), "COMPLETED", None))
        writer2.execute("COMMIT")
        wal_b = Path(str(db_b) + "-wal")
        shm_b = Path(str(db_b) + "-shm")
        wal_b_bytes = wal_b.stat().st_size if wal_b.is_file() else None
        files_pre = {x.name: _file_state(x) for x in (db_b, wal_b, shm_b) if x.is_file()}
        main_b = _main_db_only_state(db_b, wd_b / "oracle_b.db", eid_b)
        rb_b = EX07.read_ledger_audit_binding(db_b, eid_b)
        c_b = EX07.consume_audit_verdict(p_b, ev_b, ledger_path=db_b)
        files_post = {x.name: _file_state(x) for x in (db_b, wal_b, shm_b) if x.is_file()}
        shadow_leftover_b = sorted(x.name for x in shadow_root.iterdir()) if shadow_root.is_dir() else []
        ok_b = bool(
            rb_b_base.get("found") is True and rb_b_base.get("ledger_state") == "VERIFIED"
            and rb_b_base.get("ledger_completed_transition_observed") is False
            and c_b_base.get("audit_pass") is False
            and "LEDGER_NOT_COMPLETED" in (c_b_base.get("blocking_reasons") or [])
            and wal_b.is_file() and wal_b.stat().st_size > 0
            and main_b.get("state") == "VERIFIED" and main_b.get("completed_transition_count") == 0
            and rb_b.get("read_strategy") == "READ_ONLY_SHADOW_COPY_WITH_WAL"
            and rb_b.get("shadow_copy_used") is True
            and rb_b.get("found") is True
            and rb_b.get("ledger_state") == "COMPLETED"
            and rb_b.get("ledger_completed") is True
            and rb_b.get("ledger_completed_transition_observed") is True
            and rb_b.get("observation_complete") is True
            and rb_b.get("ledger_files_unchanged") is True
            and rb_b.get("error") is None
            and c_b.get("audit_pass") is True
            and c_b.get("ledger_independently_verified") is True
            and c_b.get("ledger_read_strategy") == "READ_ONLY_SHADOW_COPY_WITH_WAL"
            and c_b.get("ledger_state") == "COMPLETED"
            and c_b.get("blocking_reasons") == []
            and files_pre == files_post
            and shadow_leftover_b == []
        )
        out.append(_row("FCB-03", bool(ok_a and ok_b), {
            "case_a_wal_only_state_marker": {
                "ok": ok_a,
                "main_db_only_state": main_a,
                "wal_bytes": wal_a_bytes,
                "read_binding": {k: rb_a.get(k) for k in (
                    "read_strategy", "shadow_copy_used", "found", "ledger_state", "ledger_completed",
                    "observation_complete", "wal_observed", "ledger_files_unchanged", "error")},
                "consumer": {k: c_a.get(k) for k in (
                    "audit_pass", "ledger_independently_verified", "ledger_state",
                    "ledger_read_strategy", "blocking_reasons")},
                "shadow_leftover": shadow_leftover_a,
            },
            "case_b_wal_only_completed_commit": {
                "ok": ok_b,
                "control_main_db_state_before_wal_commit": {
                    "state": rb_b_base.get("ledger_state"),
                    "completed_transition_observed": rb_b_base.get("ledger_completed_transition_observed"),
                    "audit_pass": c_b_base.get("audit_pass"),
                    "blocking_reasons": c_b_base.get("blocking_reasons")},
                "main_db_only_state_after_wal_commit": main_b,
                "wal_bytes": wal_b_bytes,
                "read_binding": {k: rb_b.get(k) for k in (
                    "read_strategy", "shadow_copy_used", "found", "ledger_state", "ledger_completed",
                    "ledger_completed_transition_observed", "observation_complete",
                    "ledger_files_unchanged", "error")},
                "consumer": {k: c_b.get(k) for k in (
                    "audit_pass", "ledger_independently_verified", "snapshot_consistent", "ledger_state",
                    "ledger_read_strategy", "blocking_reasons")},
                "files_unchanged_during_read": files_pre == files_post,
                "shadow_leftover": shadow_leftover_b,
            },
        }))
    except Exception as exc:
        import traceback
        out.append(_row("FCB-03", False, {"error": f"{type(exc).__name__}:{exc}",
                                          "traceback": traceback.format_exc()[-1200:]}))
    finally:
        _close_writer(writer)
        _close_writer(writer2)
        for d in (wd, base / "fcb03b"):
            if d.exists():
                _chmod_restore(d)
                shutil.rmtree(d, ignore_errors=True)
    return out


# ===========================================================================
# FCB-04 — unobservable sidecar files: state and error cause explicitly reported
# ===========================================================================
def fcb_04_tests(base: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    wd = base / "fcb04"
    writer = None
    try:
        eid = "EXEC-FCB-04"
        _info, r = _fresh(wd, eid)
        p = r["parsed"] or {}
        ev = _ev(wd)
        ledger_db = wd / "ledger.db"

        # ---- (a) WAL exists but unreadable (chmod 000) ----
        wal_db = wd / "wal_unreadable.db"
        writer = _prepare_live_wal_copy(ledger_db, wal_db, eid, "VERIFIED")
        wal_path = Path(str(wal_db) + "-wal")
        os.chmod(wal_path, 0o000)
        try:
            rb_a = EX07.read_ledger_audit_binding(wal_db, eid)
            c_a = EX07.consume_audit_verdict(p, ev, ledger_path=wal_db)
        finally:
            os.chmod(wal_path, 0o644)
        _close_writer(writer)
        writer = None
        wb_a = rb_a["sidecar_before"]["wal"]
        errs_a = rb_a.get("observation_errors") or []
        ok_a = bool(
            wb_a.get("observed") is False and wb_a.get("exists") is True
            and wb_a.get("bytes") is None and wb_a.get("sha256") is None
            and "PermissionError" in str(wb_a.get("error") or "")
            and rb_a.get("wal_observed") is False and rb_a.get("db_observed") is True
            and rb_a.get("shm_observed") is True
            and rb_a.get("observation_complete") is False
            and "wal:before" in (rb_a.get("unobserved_files") or [])
            and any(e.get("file") == "wal" and e.get("phase") == "before" and e.get("exists") is True
                    and "PermissionError" in str(e.get("error") or "") for e in errs_a)
            and str(rb_a.get("error") or "").startswith("LEDGER_WAL_UNOBSERVED:")
            and "PermissionError" in str(rb_a.get("error") or "")
            and c_a.get("audit_pass") is False
            and "LEDGER_WAL_UNOBSERVED" in (c_a.get("blocking_reasons") or [])
            and any(e.get("file") == "wal" for e in (c_a.get("ledger_observation_errors") or []))
            and "wal:before" in (c_a.get("ledger_unobserved_files") or [])
        )

        # ---- (b) WAL existence itself unknown (os.stat raises PermissionError) ----
        stat_db = wd / "wal_stat_error.db"
        shutil.copyfile(ledger_db, stat_db)
        stat_wal = Path(str(stat_db) + "-wal")
        rb_b = _with_stat_error(stat_wal, lambda: EX07.read_ledger_audit_binding(stat_db, eid))
        c_b = _with_stat_error(stat_wal, lambda: EX07.consume_audit_verdict(p, ev, ledger_path=stat_db))
        wb_b = rb_b["sidecar_before"]["wal"]
        ok_b = bool(
            str(rb_b.get("error") or "").startswith("LEDGER_WAL_UNOBSERVED:EXISTENCE_UNKNOWN:")
            and "PermissionError" in str(rb_b.get("error") or "")
            and wb_b.get("observed") is False and wb_b.get("exists") is None
            and wb_b.get("bytes") is None and wb_b.get("sha256") is None
            and "PermissionError" in str(wb_b.get("error") or "")
            and rb_b.get("wal_observed") is False and rb_b.get("observation_complete") is False
            and rb_b.get("unobserved_files") == ["wal:before", "wal:after"]
            and rb_b.get("ledger_files_unchanged") is None
            and c_b.get("audit_pass") is False and c_b.get("ledger_independently_verified") is False
            and "LEDGER_WAL_UNOBSERVED" in (c_b.get("blocking_reasons") or [])
            and "LEDGER_FILES_UNCHANGED_UNVERIFIED" in (c_b.get("blocking_reasons") or [])
        )

        # ---- (c) SHM exists but unreadable: read proceeds, SHM observed=False, unchanged NOT claimed ----
        shm_db = wd / "shm_unreadable.db"
        shutil.copyfile(ledger_db, shm_db)
        shm_path = Path(str(shm_db) + "-shm")
        shm_path.write_bytes(b"\x00" * 4096)
        # control: readable SHM -> observed True, unchanged True, audit PASS
        rb_c_ok = EX07.read_ledger_audit_binding(shm_db, eid)
        c_c_ok = EX07.consume_audit_verdict(p, ev, ledger_path=shm_db)
        os.chmod(shm_path, 0o000)
        try:
            rb_c = EX07.read_ledger_audit_binding(shm_db, eid)
            c_c = EX07.consume_audit_verdict(p, ev, ledger_path=shm_db)
        finally:
            os.chmod(shm_path, 0o644)
        wb_c = rb_c["sidecar_before"]["shm"]
        ok_c = bool(
            rb_c_ok.get("found") is True and rb_c_ok.get("shm_observed") is True
            and rb_c_ok.get("observation_complete") is True and rb_c_ok.get("ledger_files_unchanged") is True
            and c_c_ok.get("audit_pass") is True
            and rb_c.get("found") is True and rb_c.get("ledger_state") == "COMPLETED"
            and rb_c.get("shm_observed") is False and rb_c.get("db_observed") is True
            and rb_c.get("wal_observed") is True
            and rb_c.get("observation_complete") is False
            and wb_c.get("observed") is False and wb_c.get("exists") is True
            and wb_c.get("bytes") is None and wb_c.get("sha256") is None
            and "PermissionError" in str(wb_c.get("error") or "")
            and rb_c.get("ledger_files_unchanged") is None
            and rb_c.get("sidecar_files_unchanged") is None
            and rb_c.get("sidecar_unchanged") == {"wal": True, "shm": None}
            and "shm:before" in (rb_c.get("unobserved_files") or [])
            and "shm:after" in (rb_c.get("unobserved_files") or [])
            and c_c.get("audit_pass") is False and c_c.get("ledger_independently_verified") is False
            and "LEDGER_SHM_UNOBSERVED" in (c_c.get("blocking_reasons") or [])
            and "LEDGER_FILE_OBSERVATION_INCOMPLETE" in (c_c.get("blocking_reasons") or [])
            and "LEDGER_FILES_UNCHANGED_UNVERIFIED" in (c_c.get("blocking_reasons") or [])
            and c_c.get("ledger_error") is None
            and c_c.get("ledger_shm_observed") is False
        )

        # ---- (d) DB unreadable: DB observation state + cause structured ----
        db_a = wd / "db_unreadable.db"
        shutil.copyfile(ledger_db, db_a)
        os.chmod(db_a, 0o000)
        try:
            rb_d = EX07.read_ledger_audit_binding(db_a, eid)
            c_d = EX07.consume_audit_verdict(p, ev, ledger_path=db_a)
        finally:
            os.chmod(db_a, 0o644)
        dbd = rb_d.get("db_before") or {}
        ok_d = bool(
            str(rb_d.get("error") or "").startswith("LEDGER_DB_UNREADABLE:")
            and "PermissionError" in str(rb_d.get("error") or "")
            and dbd.get("observed") is False and dbd.get("exists") is True
            and dbd.get("bytes") is None and dbd.get("sha256") is None
            and rb_d.get("db_observed") is False and rb_d.get("observation_complete") is False
            and rb_d.get("unobserved_files") == ["db:before", "db:after"]
            and c_d.get("audit_pass") is False and c_d.get("ledger_independently_verified") is False
            and "LEDGER_DB_OBSERVATION_FAILED" in (c_d.get("blocking_reasons") or [])
            and "LEDGER_FILE_OBSERVATION_INCOMPLETE" in (c_d.get("blocking_reasons") or [])
        )

        out.append(_row("FCB-04", bool(ok_a and ok_b and ok_c and ok_d), {
            "a_wal_exists_unreadable": {
                "ok": ok_a, "wal_state_before": wb_a, "observation_errors": errs_a,
                "unobserved_files": rb_a.get("unobserved_files"),
                "error": rb_a.get("error"),
                "consumer_blocking": c_a.get("blocking_reasons")},
            "b_wal_existence_unknown": {
                "ok": ok_b, "wal_state_before": wb_b, "error": rb_b.get("error"),
                "unobserved_files": rb_b.get("unobserved_files"),
                "ledger_files_unchanged": rb_b.get("ledger_files_unchanged"),
                "consumer_blocking": c_b.get("blocking_reasons")},
            "c_shm_unreadable": {
                "ok": ok_c, "shm_state_before": wb_c,
                "control_shm_observed": rb_c_ok.get("shm_observed"),
                "control_audit_pass": c_c_ok.get("audit_pass"),
                "found": rb_c.get("found"), "ledger_state": rb_c.get("ledger_state"),
                "shm_observed": rb_c.get("shm_observed"),
                "observation_complete": rb_c.get("observation_complete"),
                "ledger_files_unchanged": rb_c.get("ledger_files_unchanged"),
                "sidecar_unchanged": rb_c.get("sidecar_unchanged"),
                "unobserved_files": rb_c.get("unobserved_files"),
                "consumer_blocking": c_c.get("blocking_reasons")},
            "d_db_unreadable": {
                "ok": ok_d, "db_state_before": dbd, "error": rb_d.get("error"),
                "unobserved_files": rb_d.get("unobserved_files"),
                "consumer_blocking": c_d.get("blocking_reasons")},
        }))
    except Exception as exc:
        import traceback
        out.append(_row("FCB-04", False, {"error": f"{type(exc).__name__}:{exc}",
                                          "traceback": traceback.format_exc()[-1200:]}))
    finally:
        _close_writer(writer)
        if wd.exists():
            _chmod_restore(wd)
            shutil.rmtree(wd, ignore_errors=True)
    return out


# ===========================================================================
# FCB-05 — negative evidence cases WITH the normal independent ledger_path given
# ===========================================================================
def fcb_05_tests(base: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    wd = base / "fcb05"
    try:
        eid = "EXEC-FCB-05"
        _info, r = _fresh(wd, eid)
        p = r["parsed"] or {}
        ev = _ev(wd)
        ledger_db = wd / "ledger.db"
        ev_path = wd / "evidence.json"
        orig_ev_bytes = ev_path.read_bytes()

        c_control = EX07.consume_audit_verdict(p, ev, ledger_path=ledger_db)

        def _run_variant(name: str, mutated_ev: dict[str, Any]) -> dict[str, Any]:
            # make the mutated evidence record the ledger-bound file: rewrite evidence.json and
            # point the ledger copy's evidence_sha256 (+ embedded snapshot sha) at the new file
            raw = (json.dumps(mutated_ev, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
            ev_path.write_bytes(raw)
            new_sha = C.sha256_bytes(raw)
            db_v = wd / f"ledger_{name}.db"
            _mutate_db_copy(ledger_db, db_v,
                            [("UPDATE executions SET evidence_sha256=? WHERE execution_id=?", (new_sha, eid))])
            p_v = copy.deepcopy(p)
            p_v["ledger_audit_binding"]["ledger_evidence_sha256"] = new_sha
            res = EX07.consume_audit_verdict(p_v, mutated_ev, ledger_path=db_v)
            res["_new_evidence_sha256"] = new_sha
            return res

        ledger_missing_codes = ("LEDGER_UNAVAILABLE_OR_EXECUTION_NOT_FOUND",
                                "LEDGER_INDEPENDENT_VERIFICATION_NOT_PERFORMED",
                                "LEDGER_COMPLETION_BINDING_MISSING", "LEDGER_DB_MISSING",
                                "LEDGER_WAL_UNOBSERVED", "LEDGER_FILES_UNCHANGED_UNVERIFIED")

        # (1) evidence validation ATTESTATION flag fails (evidence_validation.ok=False)
        ev_att = copy.deepcopy(ev)
        ev_att["evidence_validation"]["ok"] = False
        c_att = _run_variant("attestation", ev_att)
        bl_att = c_att.get("blocking_reasons") or []
        ok_att = bool(
            c_att.get("audit_pass") is False
            and c_att.get("ledger_independently_verified") is True
            and c_att.get("ledger_error") is None
            and c_att.get("evidence_file_sha_match") is True
            and c_att.get("ledger_observation_complete") is True
            and c_att.get("evidence_validated_completed") is False
            and "EVIDENCE_VALIDATION_ATTESTATION_NOT_OK" in bl_att
            and "EVIDENCE_SELF_VALIDATION_FAILED" in bl_att
            and "EVIDENCE_OBJECT_DIFFERS_FROM_BOUND_FILE" not in bl_att
            and not any(x in bl_att for x in ledger_missing_codes)
        )
        ev_path.write_bytes(orig_ev_bytes)

        # (2) evidence ACTUALLY fails validation (fixture_only=False -> FIXTURE_ONLY_NOT_TRUE issue)
        ev_self = copy.deepcopy(ev)
        ev_self["fixture_only"] = False
        c_self = _run_variant("self_validation", ev_self)
        bl_self = c_self.get("blocking_reasons") or []
        self_val = EX07.validate_evidence(ev_self, require_attestation=True)
        ok_self = bool(
            self_val.get("ok") is False
            and any(i.get("code") == "FIXTURE_ONLY_NOT_TRUE" for i in self_val.get("issues", []))
            and c_self.get("audit_pass") is False
            and c_self.get("ledger_independently_verified") is True
            and c_self.get("ledger_error") is None
            and c_self.get("evidence_file_sha_match") is True
            and c_self.get("evidence_validated_completed") is True   # attestation flag itself still ok
            and "EVIDENCE_SELF_VALIDATION_FAILED" in bl_self
            and "EVIDENCE_VALIDATION_ATTESTATION_NOT_OK" not in bl_self
            and "EVIDENCE_OBJECT_DIFFERS_FROM_BOUND_FILE" not in bl_self
            and not any(x in bl_self for x in ledger_missing_codes)
        )
        ev_path.write_bytes(orig_ev_bytes)

        # (3) evidence verdict mismatch (comparison_status FAIL while final claims PASS)
        ev_verd = copy.deepcopy(ev)
        ev_verd["verdicts"]["comparison_status"] = "FAIL"
        c_verd = _run_variant("verdict_mismatch", ev_verd)
        bl_verd = c_verd.get("blocking_reasons") or []
        ok_verd = bool(
            c_verd.get("audit_pass") is False
            and c_verd.get("ledger_independently_verified") is True
            and c_verd.get("ledger_error") is None
            and c_verd.get("evidence_file_sha_match") is True
            and "EVIDENCE_SELF_VALIDATION_FAILED" in bl_verd
            and "EVIDENCE_VERDICT_NOT_ALL_PASS_CONSISTENT" in bl_verd
            and "EVIDENCE_OBJECT_DIFFERS_FROM_BOUND_FILE" not in bl_verd
            and not any(x in bl_verd for x in ledger_missing_codes)
        )
        ev_path.write_bytes(orig_ev_bytes)

        # control restored -> PASS
        c_after = EX07.consume_audit_verdict(p, ev, ledger_path=ledger_db)
        ok_control = bool(c_control.get("audit_pass") is True and c_control.get("blocking_reasons") == []
                          and c_after.get("audit_pass") is True)

        out.append(_row("FCB-05", bool(ok_att and ok_self and ok_verd and ok_control), {
            "method": ("normal independent ledger_path supplied in every case; mutated evidence.json is the "
                       "ledger-bound file (ledger copy evidence_sha256 + embedded snapshot sha updated)."),
            "control": {"audit_pass": c_control.get("audit_pass"),
                        "ledger_independently_verified": c_control.get("ledger_independently_verified"),
                        "blocking_reasons": c_control.get("blocking_reasons"),
                        "control_after_restore_audit_pass": c_after.get("audit_pass")},
            "attestation_flag_failed": {
                "ok": ok_att, "audit_pass": c_att.get("audit_pass"),
                "ledger_independently_verified": c_att.get("ledger_independently_verified"),
                "ledger_error": c_att.get("ledger_error"),
                "evidence_file_sha_match": c_att.get("evidence_file_sha_match"),
                "evidence_self_valid": c_att.get("evidence_self_valid"),
                "evidence_validated_completed": c_att.get("evidence_validated_completed"),
                "blocking_reasons": bl_att},
            "actual_validation_failed": {
                "ok": ok_self, "validation_issues": [i.get("code") for i in self_val.get("issues", [])],
                "audit_pass": c_self.get("audit_pass"),
                "ledger_independently_verified": c_self.get("ledger_independently_verified"),
                "ledger_error": c_self.get("ledger_error"),
                "evidence_file_sha_match": c_self.get("evidence_file_sha_match"),
                "evidence_self_valid": c_self.get("evidence_self_valid"),
                "evidence_validated_completed": c_self.get("evidence_validated_completed"),
                "blocking_reasons": bl_self},
            "verdict_mismatch_failed": {
                "ok": ok_verd, "audit_pass": c_verd.get("audit_pass"),
                "ledger_independently_verified": c_verd.get("ledger_independently_verified"),
                "blocking_reasons": bl_verd},
        }))
    except Exception as exc:
        import traceback
        out.append(_row("FCB-05", False, {"error": f"{type(exc).__name__}:{exc}",
                                          "traceback": traceback.format_exc()[-1200:]}))
    finally:
        if wd.exists():
            _chmod_restore(wd)
            shutil.rmtree(wd, ignore_errors=True)
    return out


# ===========================================================================
# FCB-06 — existing V3 contract preserved (embedded-only vs independent ledger)
# ===========================================================================
def fcb_06_tests(base: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    wd = base / "fcb06"
    try:
        eid = "EXEC-FCB-06"
        _info, r = _fresh(wd, eid)
        p = r["parsed"] or {}
        ev = _ev(wd)
        ledger_db = wd / "ledger.db"
        c_embed = EX07.consume_audit_verdict(p, ev)                       # no ledger_path -> embedded snapshot
        c_ledger = EX07.consume_audit_verdict(p, ev, ledger_path=ledger_db)
        c_ledger_noev = EX07.consume_audit_verdict(p, ledger_path=ledger_db)
        contract_id = EX07.VERDICT_CONSUMPTION_CONTRACT.get("contract_id")
        passed = bool(
            contract_id == "IAAS-VERDICT-CONSUMPTION-CONTRACT-CONSUMER-BOUNDARY-V3"
            and c_embed.get("snapshot_consistent") is True
            and c_embed.get("ledger_independently_verified") is False
            and c_embed.get("audit_pass") is False
            and c_embed.get("ledger_source") == "RESULT_EMBEDDED_LEDGER_SNAPSHOT"
            and "LEDGER_INDEPENDENT_VERIFICATION_NOT_PERFORMED" in (c_embed.get("blocking_reasons") or [])
            and c_embed.get("evidence_claimed_pass") is True and c_embed.get("evidence_self_valid") is True
            and c_ledger.get("audit_pass") is True
            and c_ledger.get("ledger_independently_verified") is True
            and c_ledger.get("snapshot_consistent") is True
            and c_ledger.get("ledger_source") == "LEDGER_DB_READ"
            and c_ledger.get("ledger_read_strategy") == "READ_ONLY_URI_MODE_RO_IMMUTABLE_1"
            and c_ledger.get("ledger_observation_complete") is True
            and c_ledger.get("blocking_reasons") == []
            and c_ledger_noev.get("audit_pass") is True
        )
        out.append(_row("FCB-06", passed, {
            "contract_id": contract_id,
            "embedded_only": {k: c_embed.get(k) for k in (
                "snapshot_consistent", "ledger_independently_verified", "audit_pass", "ledger_source",
                "evidence_claimed_pass", "evidence_self_valid", "blocking_reasons")},
            "independent_ledger": {k: c_ledger.get(k) for k in (
                "audit_pass", "ledger_independently_verified", "snapshot_consistent", "ledger_source",
                "ledger_read_strategy", "ledger_observation_complete", "blocking_reasons")},
            "independent_without_evidence_obj_audit_pass": c_ledger_noev.get("audit_pass"),
        }))
    except Exception as exc:
        import traceback
        out.append(_row("FCB-06", False, {"error": f"{type(exc).__name__}:{exc}",
                                          "traceback": traceback.format_exc()[-1200:]}))
    finally:
        if wd.exists():
            _chmod_restore(wd)
            shutil.rmtree(wd, ignore_errors=True)
    return out


def run_all(base: Path) -> list[dict[str, Any]]:
    """Run FCB-01..06 (FCB-07 is assembled by run_all_tests from this run's CB-07 raw detail)."""
    rows: list[dict[str, Any]] = []
    for fn in (fcb_01_02_tests, fcb_03_tests, fcb_04_tests, fcb_05_tests, fcb_06_tests):
        try:
            rows.extend(fn(base))
        except Exception as exc:
            import traceback
            rows.append(_row(f"CB-FINAL-{fn.__name__.upper()}-HARNESS-ERROR", False,
                             {"error": f"{type(exc).__name__}:{exc}", "traceback": traceback.format_exc()[-1500:]}))
    return rows


# ===========================================================================
# FCB-07 — CBOUND-F03 hash citation errata (built from this run's raw JSON)
# ===========================================================================
def fcb_07_and_errata(*, cb07_detail: dict[str, Any], pre_fix_obj: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Compare frozen report/request citations with frozen raw JSON, record cause, and emit
    corrections based on THIS run's final raw JSON artifacts."""
    report_text = FROZEN_REPORT.read_text(encoding="utf-8")
    frozen_results, ferr, _fs, _fb = C.load_json_strict(FROZEN_TEST_RESULTS)
    frozen_pre, fperr, _fps, _fpb = C.load_json_strict(FROZEN_PRE_FIX_REPRO)
    frozen_cb07 = next((t for t in (frozen_results or {}).get("tests", []) if t.get("id") == "CB-07"), None)
    f07 = (frozen_cb07 or {}).get("detail") or {}
    f_tc_f02 = (((frozen_pre or {}).get("results") or {}).get("TCLOS-F02") or {}).get("missing_trigger") or {}

    frozen_cb07_sha = f07.get("ledger_db_sha256") or f07.get("read_binding", {}).get("db_sha256_before")
    frozen_cb07_before = f07.get("read_binding", {}).get("db_sha256_before") or f07.get("ledger_db_sha256_before")
    frozen_cb07_after = f07.get("read_binding", {}).get("db_sha256_after") or f07.get("ledger_db_sha256_after")
    frozen_tc_before = f_tc_f02.get("file_sha_before")
    frozen_tc_after = f_tc_f02.get("file_sha_after")

    this_cb07_before = cb07_detail.get("ledger_db_sha256_before") or cb07_detail.get("read_binding", {}).get("db_sha256_before")
    this_cb07_after = cb07_detail.get("ledger_db_sha256_after") or cb07_detail.get("read_binding", {}).get("db_sha256_after")
    this_cb07_same_fields = {
        "detail.ledger_db_sha256": cb07_detail.get("ledger_db_sha256"),
        "detail.read_binding.db_sha256_before": (cb07_detail.get("read_binding") or {}).get("db_sha256_before"),
        "detail.read_binding.db_sha256_after": (cb07_detail.get("read_binding") or {}).get("db_sha256_after"),
        "detail.consumer.ledger_db_sha256_before": (cb07_detail.get("consumer") or {}).get("ledger_db_sha256_before"),
        "detail.consumer.ledger_db_sha256_after": (cb07_detail.get("consumer") or {}).get("ledger_db_sha256_after"),
    }
    this_cb07_all_same = (len(set(this_cb07_same_fields.values())) == 1 and this_cb07_before == this_cb07_after
                          and isinstance(this_cb07_before, str) and len(this_cb07_before) == 64)

    pre_tc_f02 = (((pre_fix_obj or {}).get("results") or {}).get("TCLOS-F02_HASH_REMEASURE") or {}).get("missing_trigger") or {}
    this_tc_before = pre_tc_f02.get("file_sha_before")
    this_tc_after = pre_tc_f02.get("file_sha_after")
    this_tc_valid = (isinstance(this_tc_before, str) and isinstance(this_tc_after, str)
                     and len(this_tc_before) == 64 and len(this_tc_after) == 64 and this_tc_before != this_tc_after)
    pre_cbound_f01 = ((pre_fix_obj or {}).get("results") or {}).get("CBOUND-F01") or {}

    frozen_report_cites_cb07 = FROZEN_CITED_CB07_DB_SHA_ABBR in report_text
    frozen_report_cites_tc_before = FROZEN_CITED_TCLOS_F02_SHA_BEFORE_ABBR in report_text
    frozen_report_cites_tc_after = FROZEN_CITED_TCLOS_F02_SHA_AFTER_ABBR in report_text
    frozen_cb07_prefix_ok = bool(isinstance(frozen_cb07_sha, str) and frozen_cb07_sha.startswith("f2bde926")
                                 and frozen_cb07_sha.endswith("c7fc"))
    frozen_tc_prefix_ok = bool(isinstance(frozen_tc_before, str) and frozen_tc_before.startswith("d4030335")
                               and frozen_tc_before.endswith("8144")
                               and isinstance(frozen_tc_after, str) and frozen_tc_after.startswith("d02b04f0")
                               and frozen_tc_after.endswith("4df5"))
    cited_matches_frozen_raw = bool(
        isinstance(frozen_cb07_sha, str) and frozen_cb07_sha.startswith("0d4e7f00")) or False
    # the frozen cited abbreviations do not match the frozen raw JSON values (the CBOUND-F03 discrepancy)
    discrepancy_confirmed = bool(
        frozen_report_cites_cb07 and frozen_report_cites_tc_before and frozen_report_cites_tc_after
        and frozen_cb07_prefix_ok and frozen_tc_prefix_ok
        and frozen_cb07_sha[:8] != "0d4e7f00"
        and frozen_tc_before[:6] != "10a8ce" and frozen_tc_after[:6] != "315827"
    )

    cause = (
        "합성 원장 DB/파일은 실행마다 새로 생성되며 created_at_utc·updated_at_utc·state_transitions.at_utc·"
        "ledger_events.at_utc 등 타임스탬프(및 실행 식별자)가 행 내용에 포함되어 바이트가 매 실행 달라진다. "
        "동결 라운드에서 보고서/요청서는 먼저 완료된 실행의 출력에서 SHA를 인용해 작성됐고, 그 뒤 "
        "'before 스냅샷·전체 시험·교정 전 재현'을 다시 실행하면서 test-results.json 과 "
        "pre-fix-consumer-boundary-repro.json 이 새 실행 결과로 덮어써졌다(보고서의 문구는 갱신되지 않음). "
        "따라서 인용된 0d4e7f00…e8fd 및 10a8ce…/315827… 은 최종 원시 JSON과 다른 실행(덮어써져 보존되지 않은 이전 실행)의 "
        "값이다. 이번 라운드에서 같은 TCLOS-F02 절차를 다시 실행해도 해시가 또 달라짐을 직접 확인했다(아래 dynamic_hash_evidence)."
    )

    errata = {
        "record_type": "IAAS_EXECUTION_LAYER_CB_FINAL_HASH_CITATION_ERRATA",
        "finding": "CBOUND-F03",
        "fcb_id": "FCB-07",
        "generated_at_utc": C.iso_utc(),
        "layer": C.LAYER_ID, "layer_version": C.LAYER_VERSION,
        "authority": "Astra IAAS-EL-R1-CONSUMER-BOUNDARY-PILOT-004 (Handover v11.9) CBOUND-F03 / FCB-07",
        "frozen_originals_untouched": True,
        "frozen_original_paths": {
            "report": "downloads/iaas-execution-layer-consumer-boundary-01/00-CONSUMER-BOUNDARY-01-REPORT.md",
            "raw_test_results": "downloads/iaas-execution-layer-consumer-boundary-01/test-results.json",
            "raw_pre_fix_repro": "downloads/iaas-execution-layer-consumer-boundary-01/pre-fix-consumer-boundary-repro.json",
        },
        "cause_summary": cause,
        "items": [
            {
                "item": "CB-07 ledger DB SHA-256",
                "cited_in_frozen_report_and_request": {"abbreviated": FROZEN_CITED_CB07_DB_SHA_ABBR,
                                                       "present_in_frozen_report": frozen_report_cites_cb07},
                "frozen_raw_json_value": {"path": "downloads/iaas-execution-layer-consumer-boundary-01/test-results.json",
                                          "field": "tests[id=CB-07].detail.ledger_db_sha256 / read_binding.db_sha256_before|after",
                                          "sha256_before": frozen_cb07_before, "sha256_after": frozen_cb07_after,
                                          "before_equals_after": frozen_cb07_before == frozen_cb07_after},
                "matches": False if discrepancy_confirmed else bool(cited_matches_frozen_raw),
                "classification": "DIFFERENT_EXECUTION_CITATION",
                "cause": cause,
                "frozen_evidence_of_same_execution": (
                    "동결 원시 JSON의 CB-07 detail은 그 실행 안에서 before==after(f2bde926…c7fc)로 일관되며 "
                    "8,272B 라이브 WAL 등 다른 서술은 보고서와 일치한다. 즉 보고서의 CB-07 서술 중 DB SHA 인용값만 "
                    "이전 실행 값으로 남았다."),
                "corrected_citation_from_this_round_raw_json": {
                    "raw_artifact": "downloads/iaas-execution-layer-cb-final-01/test-results.json",
                    "field": "tests[id=CB-07].detail.ledger_db_sha256 & read_binding.db_sha256_before|after & consumer.ledger_db_sha256_before|after",
                    "sha256_before": this_cb07_before, "sha256_after": this_cb07_after,
                    "all_cb07_fields_consistent": this_cb07_all_same,
                    "note": "이번 라운드 최종 실행의 원시 JSON에서 자동 추출한 값이다(새 실행이므로 이전 실행 값과 다르다).",
                },
            },
            {
                "item": "교정 전 TCLOS-F02 ledger file SHA-256 (이전 라운드 pre-fix repro)",
                "cited_in_frozen_report_and_request": {"abbreviated_before": FROZEN_CITED_TCLOS_F02_SHA_BEFORE_ABBR,
                                                       "abbreviated_after": FROZEN_CITED_TCLOS_F02_SHA_AFTER_ABBR,
                                                       "present_in_frozen_report": bool(frozen_report_cites_tc_before
                                                                                        and frozen_report_cites_tc_after)},
                "frozen_raw_json_value": {"path": "downloads/iaas-execution-layer-consumer-boundary-01/pre-fix-consumer-boundary-repro.json",
                                          "field": "results.TCLOS-F02.missing_trigger.file_sha_before|after",
                                          "sha256_before": frozen_tc_before, "sha256_after": frozen_tc_after,
                                          "direction_preserved": "auto-repair changed the ledger file (before != after)"},
                "matches": False if discrepancy_confirmed else False,
                "classification": "DIFFERENT_EXECUTION_CITATION",
                "cause": cause,
                "corrected_citation_from_this_round_raw_json": {
                    "raw_artifact": "downloads/iaas-execution-layer-cb-final-01/pre-fix-cb-final-repro.json",
                    "field": "results.TCLOS-F02_HASH_REMEASURE.missing_trigger.file_sha_before|after",
                    "sha256_before": this_tc_before, "sha256_after": this_tc_after,
                    "before_differs_from_after": this_tc_before != this_tc_after,
                    "note": "이번 라운드에서 동일 절차(trust-closure-01 바이트 사본, 누락 트리거 자동 재생성)를 다시 실측한 값이다.",
                },
            },
        ],
        "dynamic_hash_evidence": {
            "same_procedure_different_execution_different_sha": bool(
                frozen_tc_before != this_tc_before and frozen_tc_after != this_tc_after),
            "prior_round_raw_json_tclos_f02": {"before": frozen_tc_before, "after": frozen_tc_after},
            "this_round_raw_json_tclos_f02": {"before": this_tc_before, "after": this_tc_after},
            "why_values_change_per_run": (
                "fixture 실행은 매번 새 원장 DB를 만들고 created_at_utc/updated_at_utc/at_utc 등 현재 시각 문자열이 "
                "행에 기록되므로, 같은 시험 절차라도 실행 시각에 따라 DB 파일 SHA-256이 달라진다."),
        },
        "this_round_pre_fix_repro_cbound_f01": {
            "raw_artifact": "downloads/iaas-execution-layer-cb-final-01/pre-fix-cb-final-repro.json",
            "all_reproduced": (pre_fix_obj or {}).get("all_reproduced"),
            "cbound_f01_reproduced": pre_cbound_f01.get("reproduced"),
        },
        "final_report_citation_rule": (
            "이번 라운드 최종 보고서 00-CB-FINAL-01-REPORT.md 는 위 corrected_citation_from_this_round_raw_json "
            "값만 현재 값으로 인용한다. 동결 보고서/요청서의 값은 이 errata에서만 역사적 인용으로 나타난다. "
            "보고서 인용 일치 여부는 report-citation-check.json 으로 사후 기계 검증한다."),
    }

    passed = bool(
        ferr is None and fperr is None
        and discrepancy_confirmed
        and this_cb07_all_same and this_tc_valid
        and errata["dynamic_hash_evidence"]["same_procedure_different_execution_different_sha"] is True
        and pre_cbound_f01.get("reproduced") is True
    )
    row = _row("FCB-07", passed, {
        "discrepancy_confirmed_in_frozen_materials": discrepancy_confirmed,
        "frozen_report_cites_0d4e7f00": frozen_report_cites_cb07,
        "frozen_report_cites_10a8ce_315827": bool(frozen_report_cites_tc_before and frozen_report_cites_tc_after),
        "frozen_raw_cb07_sha256": frozen_cb07_sha,
        "frozen_raw_tclos_f02_sha256": {"before": frozen_tc_before, "after": frozen_tc_after},
        "this_round_cb07_sha256": {"before": this_cb07_before, "after": this_cb07_after,
                                   "all_fields_consistent": this_cb07_all_same},
        "this_round_tclos_f02_sha256": {"before": this_tc_before, "after": this_tc_after,
                                        "before_differs_from_after": this_tc_before != this_tc_after},
        "classification": "DIFFERENT_EXECUTION_CITATION",
        "cause_recorded": True,
        "errata_path": str(C.OUT_DIR / "hash-citation-errata.json"),
    })
    return row, errata
