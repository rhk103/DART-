#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS-EXECUTION-LAYER-CB-FINAL-01 — pre-fix reproduction for CBOUND-F01 (+ TCLOS-F02 hash re-measure).

Runs against a BYTE COPY of the frozen Consumer-Boundary v1.3.0 originals
(downloads/iaas-execution-layer-consumer-boundary-01/, 45 files, untouched) placed under the
cb-final temp root, with ONLY the folder/temp-root constants adapted in the copy's
iaas_exec_common.py and fixture_synthetic_child.py.

Reproduces CBOUND-F01 (High, Astra Pilot-004 Handover v11.9):
  1. main DB normal + genuine live WAL (WAL-only state change COMPLETED -> VERIFIED) whose
     -wal file is chmod 000:
       pre-fix `_ledger_path_state()` records bytes=None, `wal_nonempty` computes False
       (`(bytes or 0) > 0`), the read falls through to `mode=ro&immutable=1` on the main DB,
       `sidecar_before["wal"] == sidecar_after["wal"]` (identical PermissionError dict) is
       compared as `sidecar_files_unchanged=True` / `ledger_files_unchanged=True`, and
       `consume_audit_verdict()` returns ledger_independently_verified=True, audit_pass=True
       from the STALE main-DB state (COMPLETED) while the unobserved WAL holds the latest
       committed state (VERIFIED).  State dicts carry no `observed` flag.
  2. before/after read_bytes on the WAL both raise OSError(EIO) (0-byte -wal present):
       same identical-error promotion -> ledger_files_unchanged=True, audit_pass=True.
  3. WAL existence check itself fails (is_file raises PermissionError -> exists=None):
       same promotion -> ledger_files_unchanged=True, audit_pass=True.

Also re-measures the TCLOS-F02 auto-repair ledger hash on a BYTE COPY of the frozen
Trust-Closure v1.2.1 originals (41 files) — for the CBOUND-F03 hash-citation errata (FCB-07):
the same procedure in a new execution produces a different SHA-256 than the frozen raw JSON.

Usage: python3 -I -B -S cb_final_pre_fix_repro.py --out <path>
"""

from __future__ import annotations

import argparse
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

REAL_WORKSPACE = Path("/workspace")
REAL_TMP_ROOT = REAL_WORKSPACE / ".tmp" / "iaas_cb_final_01"
CB_FROZEN_DIR = REAL_WORKSPACE / "downloads" / "iaas-execution-layer-consumer-boundary-01"
TC_FROZEN_DIR = REAL_WORKSPACE / "downloads" / "iaas-execution-layer-trust-closure-01"
REAL_OUT_DIR = REAL_WORKSPACE / "downloads" / "iaas-execution-layer-cb-final-01"
WORK = REAL_TMP_ROOT / "prefix_work"
COPY_DIR = REAL_TMP_ROOT / "prefix_copy"
TC_WORK = REAL_TMP_ROOT / "prefix_tc_work"
TC_COPY_DIR = REAL_TMP_ROOT / "prefix_tc_copy"


def _dir_hashes(root: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for p in sorted(root.rglob("*")):
        if p.is_file():
            out[p.relative_to(root).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def _prepare_copy(src_dir: Path, copy_dir: Path, work_dir: Path, old_out: str, new_out: str,
                  old_tmp: str, new_tmp: str, old_fixture: str, new_fixture: str) -> dict[str, Any]:
    if copy_dir.exists():
        shutil.rmtree(copy_dir)
    if work_dir.exists():
        shutil.rmtree(work_dir)
    work_dir.mkdir(parents=True)
    copy_dir.mkdir(parents=True)
    copied = 0
    for src in sorted(src_dir.iterdir()):
        if src.is_file():
            shutil.copy2(src, copy_dir / src.name)
            copied += 1
    common_path = copy_dir / "iaas_exec_common.py"
    text = common_path.read_text(encoding="utf-8")
    patched = (old_out in text and old_tmp in text)
    text = text.replace(old_out, new_out).replace(old_tmp, new_tmp)
    common_path.write_text(text, encoding="utf-8")
    fixture_path = copy_dir / "fixture_synthetic_child.py"
    ftext = fixture_path.read_text(encoding="utf-8")
    fixture_patched = old_fixture in ftext
    ftext = ftext.replace(old_fixture, new_fixture)
    fixture_path.write_text(ftext, encoding="utf-8")
    return {"copied_files": copied, "path_constants_patched": bool(patched),
            "fixture_path_patched": bool(fixture_patched),
            "patched_files": ["iaas_exec_common.py", "fixture_synthetic_child.py"]}


def _purge_modules(names: set[str]) -> None:
    for name in list(sys.modules):
        if name in names:
            del sys.modules[name]


def _file_sha(p: Path) -> str | None:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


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


def _main_db_only_state(db: Path, oracle: Path, eid: str) -> str | None:
    if oracle.exists():
        oracle.unlink()
    shutil.copyfile(db, oracle)
    uri = "file:" + urllib.parse.quote(str(oracle.resolve())) + "?mode=ro&immutable=1"
    conn = sqlite3.connect(uri, uri=True, timeout=5.0)
    try:
        row = conn.execute("SELECT state FROM executions WHERE execution_id=?", (eid,)).fetchone()
    finally:
        conn.close()
    return row[0] if row else None


def _with_read_bytes_error(target: Path, fn):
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


def _with_is_file_error(target: Path, fn):
    orig = pathlib.Path.is_file
    target_str = str(target)

    def fake_is_file(self):
        if str(self) == target_str:
            raise PermissionError(13, "Permission denied")
        return orig(self)

    pathlib.Path.is_file = fake_is_file
    try:
        return fn()
    finally:
        pathlib.Path.is_file = orig


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="pre-fix CBOUND-F01 reproduction on the consumer-boundary v1.3.0 copy")
    ap.add_argument("--out", default=str(REAL_OUT_DIR / "pre-fix-cb-final-repro.json"))
    args = ap.parse_args(argv)

    cb_before = _dir_hashes(CB_FROZEN_DIR)
    tc_before = _dir_hashes(TC_FROZEN_DIR)
    prep_cb = _prepare_copy(
        CB_FROZEN_DIR, COPY_DIR, WORK,
        old_out='OUT_DIR = DOWNLOADS / "iaas-execution-layer-consumer-boundary-01"',
        new_out=f'OUT_DIR = WORKSPACE / ".tmp" / "iaas_cb_final_01" / "prefix_copy"',
        old_tmp='TMP_ROOT = WORKSPACE / ".tmp" / "iaas_consumer_boundary_01"',
        new_tmp='TMP_ROOT = WORKSPACE / ".tmp" / "iaas_cb_final_01" / "prefix_work"',
        old_fixture="/workspace/.tmp/iaas_trust_closure_01/fixture_write_attempt.tmp",
        new_fixture="/workspace/.tmp/iaas_cb_final_01/prefix_work/fixture_write_attempt.tmp",
    )
    copy_src_before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                       for p in sorted(COPY_DIR.glob("*.py"))}

    results: dict[str, Any] = {}
    sys.path.insert(0, str(COPY_DIR))
    import iaas_exec_common as C  # noqa: E402
    import ex07_evidence as EX07  # noqa: E402
    import ex08_fault_harness as H  # noqa: E402

    ex07_src = (COPY_DIR / "ex07_evidence.py").read_text(encoding="utf-8")
    wal_observed_flag_present_in_pre_fix_source = ("\"observed\"" in ex07_src)

    def fresh(wd: Path, eid: str):
        info = H.prepare_scenario(wd, execution_id=eid, approval_record_id="APPR-" + eid)
        r = H.run_pipeline(wd, now_kst=info["eval_now_kst"])
        p = r["parsed"] or {}
        ev, _e, _s, _b = C.load_json_strict(wd / "evidence.json")
        return info, r, p, (ev if isinstance(ev, dict) else {})

    # =====================================================================
    # CBOUND-F01 — pre-fix reproduction
    # =====================================================================
    f01: dict[str, Any] = {
        "id": "CBOUND-F01",
        "defect": ("WAL observation failure is not distinguished from WAL absence/zero-byte: "
                   "`(sidecar_before['wal'].get('bytes') or 0) > 0` treats bytes=None as 0, falls back to "
                   "the immutable main-DB read, and identical before/after observation-error dicts compare "
                   "equal so ledger_files_unchanged becomes True -> audit_pass=True despite an unobserved "
                   "WAL holding the latest committed state."),
        "pre_fix_source_has_observed_flag": wal_observed_flag_present_in_pre_fix_source,
        "subcases": {},
    }

    # ---- subcase A: genuine live WAL (WAL-only state change) + -wal chmod 000 ----
    wd = WORK / "f01_a"
    writer = None
    try:
        eid = "EXEC-PRE-CBF01-A"
        _i, _r, p, ev = fresh(wd, eid)
        ledger_db = wd / "ledger.db"
        wal_db = wd / "ledger_wal.db"
        shutil.copyfile(ledger_db, wal_db)
        writer = sqlite3.connect(str(wal_db), isolation_level=None, timeout=10.0)
        writer.execute("PRAGMA busy_timeout=10000")
        writer.execute("PRAGMA journal_mode=WAL")
        writer.execute("PRAGMA wal_autocheckpoint=0")
        writer.execute("UPDATE executions SET state='VERIFIED' WHERE execution_id=?", (eid,))
        wal_path = Path(str(wal_db) + "-wal")
        wal_bytes = wal_path.stat().st_size
        main_state = _main_db_only_state(wal_db, wd / "oracle_main.db", eid)
        os.chmod(wal_path, 0o000)
        try:
            rb = EX07.read_ledger_audit_binding(wal_db, eid)
            cons = EX07.consume_audit_verdict(p, ev, ledger_path=wal_db)
        finally:
            os.chmod(wal_path, 0o644)
        _writer_close = writer.close()
        writer = None
        wal_before = (rb.get("sidecar_before") or {}).get("wal") or {}
        wal_after = (rb.get("sidecar_after") or {}).get("wal") or {}
        sub_a = {
            "scenario": "main DB COMPLETED + genuine live WAL (WAL-only commit state=VERIFIED) + -wal chmod 000",
            "wal_bytes_live": wal_bytes,
            "wal_only_committed_state": "VERIFIED",
            "main_db_only_state": main_state,
            "pre_fix_sidecar_state_has_observed_key": "observed" in wal_before,
            "wal_state_before": wal_before,
            "wal_state_after": wal_after,
            "identical_before_after_error_states": wal_before == wal_after and "error" in wal_before,
            "read_strategy_selected": rb.get("read_strategy"),
            "read_found": rb.get("found"),
            "read_ledger_state": rb.get("ledger_state"),
            "read_error": rb.get("error"),
            "ledger_files_unchanged": rb.get("ledger_files_unchanged"),
            "db_file_unchanged": rb.get("db_file_unchanged"),
            "sidecar_files_unchanged": rb.get("sidecar_files_unchanged"),
            "consume_ledger_independently_verified": cons.get("ledger_independently_verified"),
            "consume_audit_pass": cons.get("audit_pass"),
            "consume_ledger_state": cons.get("ledger_state"),
            "consume_blocking_reasons": cons.get("blocking_reasons"),
            "expected_if_fixed": ("found=False / error LEDGER_WAL_UNOBSERVED:..., read_strategy None, "
                                  "sidecar_before.wal.observed=False with error cause, ledger_files_unchanged is None "
                                  "(not True), ledger_independently_verified=False, audit_pass=False"),
        }
        sub_a["reproduced"] = bool(
            wal_bytes > 0 and main_state == "COMPLETED"
            and "observed" not in wal_before
            and "PermissionError" in str(wal_before.get("error") or "")
            and wal_before.get("bytes") is None
            and wal_before == wal_after
            and rb.get("read_strategy") == "READ_ONLY_URI_MODE_RO_IMMUTABLE_1"
            and rb.get("found") is True
            and rb.get("ledger_state") == "COMPLETED"
            and rb.get("ledger_files_unchanged") is True
            and rb.get("sidecar_files_unchanged") is True
            and cons.get("ledger_independently_verified") is True
            and cons.get("audit_pass") is True
            and cons.get("ledger_state") == "COMPLETED"
        )
        f01["subcases"]["A_wal_chmod_000_live_wal"] = sub_a
    finally:
        if writer is not None:
            try:
                writer.close()
            except Exception:
                pass
        if wd.exists():
            _chmod_restore(wd)
            shutil.rmtree(wd, ignore_errors=True)

    # ---- subcase B: read_bytes EIO on the WAL both before and after ----
    wd = WORK / "f01_b"
    try:
        eid = "EXEC-PRE-CBF01-B"
        _i, _r, p, ev = fresh(wd, eid)
        ledger_db = wd / "ledger.db"
        db2 = wd / "ledger_eio.db"
        shutil.copyfile(ledger_db, db2)
        wal2 = Path(str(db2) + "-wal")
        wal2.write_bytes(b"")
        rb_b = _with_read_bytes_error(wal2, lambda: EX07.read_ledger_audit_binding(db2, eid))
        cons_b = _with_read_bytes_error(wal2, lambda: EX07.consume_audit_verdict(p, ev, ledger_path=db2))
        wb_b = (rb_b.get("sidecar_before") or {}).get("wal") or {}
        wa_b = (rb_b.get("sidecar_after") or {}).get("wal") or {}
        sub_b = {
            "scenario": "0-byte -wal present; read_bytes on -wal raises OSError(EIO) both before and after",
            "wal_state_before": wb_b, "wal_state_after": wa_b,
            "identical_before_after_error_states": wb_b == wa_b and "error" in wb_b,
            "read_strategy_selected": rb_b.get("read_strategy"),
            "read_found": rb_b.get("found"),
            "ledger_files_unchanged": rb_b.get("ledger_files_unchanged"),
            "sidecar_files_unchanged": rb_b.get("sidecar_files_unchanged"),
            "consume_ledger_independently_verified": cons_b.get("ledger_independently_verified"),
            "consume_audit_pass": cons_b.get("audit_pass"),
            "consume_blocking_reasons": cons_b.get("blocking_reasons"),
        }
        sub_b["reproduced"] = bool(
            "OSError" in str(wb_b.get("error") or "") and wb_b.get("bytes") is None
            and wb_b == wa_b
            and rb_b.get("found") is True
            and rb_b.get("ledger_files_unchanged") is True
            and cons_b.get("ledger_independently_verified") is True
            and cons_b.get("audit_pass") is True
        )
        f01["subcases"]["B_wal_eio_before_after"] = sub_b
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    # ---- subcase C: WAL existence check itself fails (is_file raises PermissionError -> exists=None) ----
    wd = WORK / "f01_c"
    try:
        eid = "EXEC-PRE-CBF01-C"
        _i, _r, p, ev = fresh(wd, eid)
        ledger_db = wd / "ledger.db"
        db3 = wd / "ledger_stat_error.db"
        shutil.copyfile(ledger_db, db3)
        wal3 = Path(str(db3) + "-wal")
        rb_c = _with_is_file_error(wal3, lambda: EX07.read_ledger_audit_binding(db3, eid))
        cons_c = _with_is_file_error(wal3, lambda: EX07.consume_audit_verdict(p, ev, ledger_path=db3))
        wb_c = (rb_c.get("sidecar_before") or {}).get("wal") or {}
        wa_c = (rb_c.get("sidecar_after") or {}).get("wal") or {}
        sub_c = {
            "scenario": "WAL Path.is_file() raises PermissionError -> exists=None (existence unknown)",
            "wal_state_before": wb_c, "wal_state_after": wa_c,
            "identical_before_after_error_states": wb_c == wa_c and "error" in wb_c,
            "read_strategy_selected": rb_c.get("read_strategy"),
            "read_found": rb_c.get("found"),
            "ledger_files_unchanged": rb_c.get("ledger_files_unchanged"),
            "consume_ledger_independently_verified": cons_c.get("ledger_independently_verified"),
            "consume_audit_pass": cons_c.get("audit_pass"),
        }
        sub_c["reproduced"] = bool(
            wb_c.get("exists") is None and "PermissionError" in str(wb_c.get("error") or "")
            and wb_c == wa_c
            and rb_c.get("found") is True
            and rb_c.get("ledger_files_unchanged") is True
            and cons_c.get("ledger_independently_verified") is True
            and cons_c.get("audit_pass") is True
        )
        f01["subcases"]["C_wal_existence_unknown"] = sub_c
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    f01["reproduced"] = bool(all(s.get("reproduced") is True for s in f01["subcases"].values())
                             and len(f01["subcases"]) == 3)
    results["CBOUND-F01"] = f01

    copy_src_after = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                      for p in sorted(COPY_DIR.glob("*.py"))}
    _purge_modules({p.stem for p in list(COPY_DIR.glob("*.py")) + list(TC_COPY_DIR.glob("*.py"))})

    # =====================================================================
    # Supplementary: TCLOS-F02 ledger auto-repair hash re-measurement (for CBOUND-F03 errata)
    # =====================================================================
    prep_tc = _prepare_copy(
        TC_FROZEN_DIR, TC_COPY_DIR, TC_WORK,
        old_out='OUT_DIR = DOWNLOADS / "iaas-execution-layer-trust-closure-01"',
        new_out='OUT_DIR = WORKSPACE / ".tmp" / "iaas_cb_final_01" / "prefix_tc_copy"',
        old_tmp='TMP_ROOT = WORKSPACE / ".tmp" / "iaas_trust_closure_01"',
        new_tmp='TMP_ROOT = WORKSPACE / ".tmp" / "iaas_cb_final_01" / "prefix_tc_work"',
        old_fixture="/workspace/.tmp/iaas_trust_closure_01/fixture_write_attempt.tmp",
        new_fixture="/workspace/.tmp/iaas_cb_final_01/prefix_tc_work/fixture_write_attempt.tmp",
    )
    sys.path.insert(0, str(TC_COPY_DIR))
    import iaas_exec_common as TC_C  # noqa: E402
    import ex07_evidence as TC_EX07  # noqa: E402
    import ex08_fault_harness as TC_H  # noqa: E402

    tc_f02: dict[str, Any] = {
        "id": "TCLOS-F02_HASH_REMEASURE",
        "purpose": ("CBOUND-F03 errata을 위한 이번 라운드 원시 재실측: 동결 trust-closure-01 v1.2.1 원본의 "
                    "교정 전 read_ledger_audit_binding 이 누락 트리거를 자동 재생성하며 원장 파일 SHA를 바꾸는 절차."),
        "baseline": "downloads/iaas-execution-layer-trust-closure-01 (41 files, byte copy)",
    }
    wd = TC_WORK / "tc_f02"
    try:
        eid = "EXEC-PRE-TC-F02-NEW"
        info = TC_H.prepare_scenario(wd, execution_id=eid, approval_record_id="APPR-" + eid)
        r = TC_H.run_pipeline(wd, now_kst=info["eval_now_kst"])
        ledger_db = wd / "ledger.db"
        db_trig = wd / "ledger_missing_trigger.db"
        shutil.copyfile(ledger_db, db_trig)
        conn = sqlite3.connect(str(db_trig), isolation_level=None, timeout=10.0)
        try:
            conn.execute("PRAGMA busy_timeout=10000")
            conn.execute("DROP TRIGGER ledger_events_no_delete")
        finally:
            conn.close()
        for suf in ("-wal", "-shm"):
            p_side = Path(str(db_trig) + suf)
            if p_side.is_file():
                p_side.unlink()

        def _triggers(db: Path) -> list[str]:
            uri = "file:" + urllib.parse.quote(str(db.resolve())) + "?mode=ro&immutable=1"
            c = sqlite3.connect(uri, uri=True, timeout=5.0)
            try:
                return sorted(x[0] for x in c.execute("SELECT name FROM sqlite_master WHERE type='trigger'"))
            finally:
                c.close()

        trig_pre = _triggers(db_trig)
        sha_pre = _file_sha(db_trig)
        rb = TC_EX07.read_ledger_audit_binding(db_trig, eid)
        sha_post = _file_sha(db_trig)
        trig_post = _triggers(db_trig)
        tc_f02["missing_trigger"] = {
            "triggers_before": trig_pre, "triggers_after": trig_post,
            "auto_repair_trigger_observed": ("ledger_events_no_delete" not in trig_pre
                                             and "ledger_events_no_delete" in trig_post),
            "file_sha_before": sha_pre, "file_sha_after": sha_post,
            "file_changed_by_auto_repair": sha_pre != sha_post,
            "read_found": rb.get("found"), "read_error": rb.get("error"),
            "completed_run_status": (r.get("parsed") or {}).get("status"),
        }
        tc_f02["reproduced"] = bool(tc_f02["missing_trigger"]["auto_repair_trigger_observed"]
                                    and sha_pre != sha_post)
    except Exception as exc:  # noqa: BLE001
        tc_f02["error"] = f"{type(exc).__name__}:{exc}"
        tc_f02["reproduced"] = False
    finally:
        if wd.exists():
            _chmod_restore(wd)
            shutil.rmtree(wd, ignore_errors=True)
    results["TCLOS-F02_HASH_REMEASURE"] = tc_f02

    # frozen prior-round comparison for the dynamic-hash cause (CBOUND-F03)
    frozen_pre, _fe, _fs, _fb = (None, None, None, None)
    try:
        frozen_pre = json.loads((CB_FROZEN_DIR / "pre-fix-consumer-boundary-repro.json").read_text(encoding="utf-8"))
    except Exception:
        frozen_pre = None
    frozen_trig = (((frozen_pre or {}).get("results") or {}).get("TCLOS-F02") or {}).get("missing_trigger") or {}
    prior_before = frozen_trig.get("file_sha_before")
    prior_after = frozen_trig.get("file_sha_after")
    rem = tc_f02.get("missing_trigger") or {}
    dynamic = {
        "same_procedure_two_executions_differ": bool(
            isinstance(prior_before, str) and isinstance(rem.get("file_sha_before"), str)
            and prior_before != rem.get("file_sha_before") and prior_after != rem.get("file_sha_after")),
        "prior_round_frozen_raw_json": {"before": prior_before, "after": prior_after},
        "this_round_raw_json": {"before": rem.get("file_sha_before"), "after": rem.get("file_sha_after")},
        "finding": ("동일 절차를 새로 실행하면 원장 DB 행의 타임스탬프(created_at_utc/updated_at_utc/at_utc)가 "
                    "달라 파일 SHA-256이 매 실행 달라진다 -> 동결 보고서의 SHA 인용 불일치는 서로 다른 실행의 인용."),
    }

    # hash the TCLOS copy after the run (copy source unchanged during repro)
    tc_copy_src_after = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                         for p in sorted(TC_COPY_DIR.glob("*.py"))}

    # cleanup of all temp work/copy dirs (leave TMP_ROOT clean; frozen_310_before.json is not ours)
    for d in (WORK, COPY_DIR, TC_WORK, TC_COPY_DIR):
        if d.exists():
            _chmod_restore(d)
            shutil.rmtree(d, ignore_errors=True)

    cb_after = _dir_hashes(CB_FROZEN_DIR)
    tc_after = _dir_hashes(TC_FROZEN_DIR)
    copy_unchanged = copy_src_before == copy_src_after

    out = {
        "record_type": "IAAS_EXECUTION_LAYER_CB_FINAL_PRE_FIX_REPRO",
        "generated_at_utc": C.iso_utc(),
        "layer": "IAAS-EXECUTION-LAYER-CB-FINAL",
        "layer_version": "1.3.1-cb-final-patch",
        "target_baseline": ("downloads/iaas-execution-layer-consumer-boundary-01 "
                            "(v1.3.0-consumer-boundary, 45 files, byte copy)"),
        "fixture_only": True,
        "independent_execution": False,
        "real_candidate_executed": False,
        "copy_preparation": {"consumer_boundary": prep_cb, "trust_closure_for_hash_remeasure": prep_tc},
        "copy_source_unchanged_during_repro": bool(copy_unchanged),
        "consumer_boundary_45_originals_unchanged": cb_before == cb_after,
        "consumer_boundary_45_original_file_count": len(cb_before),
        "trust_closure_41_originals_unchanged": tc_before == tc_after,
        "trust_closure_41_original_file_count": len(tc_before),
        "reproduced_count": 1 if f01.get("reproduced") else 0,
        "all_reproduced": bool(f01.get("reproduced") is True),
        "dynamic_hash_evidence": dynamic,
        "results": results,
    }
    out_path = Path(args.out)
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "out": str(out_path),
        "all_reproduced": out["all_reproduced"],
        "cbound_f01_subcase_reproduced": {k: v.get("reproduced") for k, v in f01["subcases"].items()},
        "consumer_boundary_45_originals_unchanged": out["consumer_boundary_45_originals_unchanged"],
        "trust_closure_41_originals_unchanged": out["trust_closure_41_originals_unchanged"],
        "copy_source_unchanged_during_repro": out["copy_source_unchanged_during_repro"],
        "tclos_f02_remeasure_reproduced": tc_f02.get("reproduced"),
        "dynamic_hash_differ": dynamic["same_procedure_two_executions_differ"],
    }, ensure_ascii=False, indent=2))
    return 0 if out["all_reproduced"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
