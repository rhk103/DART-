#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS-EXECUTION-LAYER-CONSUMER-BOUNDARY-01 — pre-fix counterexample reproduction (TCLOS-F01..F03).

Runs against a BYTE COPY of the Trust-Closure v1.2.1 originals
(downloads/iaas-execution-layer-trust-closure-01/, 41 files, untouched) placed under the
consumer-boundary temp root, with ONLY the folder/temp-root constants adapted in the copy's
iaas_exec_common.py and fixture_synthetic_child.py.  The pre-fix copy is never written except
that constant adaptation; the 41 originals stay byte-identical.

Reproduces:
  TCLOS-F01  consume_audit_verdict(p, ev) (embedded snapshot only) returns audit_pass=True and
             exposes no snapshot_consistent / ledger_independently_verified separation; it still
             returns True after the real ledger row is changed so it disagrees with the snapshot.
  TCLOS-F02  read_ledger_audit_binding() calls the writable ExecutionLedger constructor:
             (a) it AUTO-REPAIRS a missing trigger, (b) it AUTO-RE-INSERTS missing ledger_meta
             metadata, (c) it FAILS on a normal ledger in a 0444-file / 0555-directory store.
  TCLOS-F03  consume_audit_verdict() raises an uncaught PermissionError when the evidence file or
             the result file cannot be read (no structured audit_pass=False result).

Usage: python3 -I -B -S consumer_boundary_pre_fix_repro.py --out <path>
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sqlite3
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

REAL_WORKSPACE = Path("/workspace")
REAL_TMP_ROOT = REAL_WORKSPACE / ".tmp" / "iaas_consumer_boundary_01"
TRUST_CLOSURE_DIR = REAL_WORKSPACE / "downloads" / "iaas-execution-layer-trust-closure-01"
REAL_OUT_DIR = REAL_WORKSPACE / "downloads" / "iaas-execution-layer-consumer-boundary-01"
WORK = REAL_TMP_ROOT / "prefix_tmp"
COPY_DIR = REAL_TMP_ROOT / "prefix_copy"


def _dir_hashes(root: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for p in sorted(root.rglob("*")):
        if p.is_file():
            out[p.relative_to(root).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def _prepare_copy() -> dict[str, Any]:
    """Copy the 41 trust-closure originals into the temp work area and patch ONLY path constants."""
    if WORK.exists():
        shutil.rmtree(WORK)
    if COPY_DIR.exists():
        shutil.rmtree(COPY_DIR)
    WORK.mkdir(parents=True)
    COPY_DIR.mkdir(parents=True)
    copied = 0
    for src in sorted(TRUST_CLOSURE_DIR.iterdir()):
        if src.is_file():
            shutil.copy2(src, COPY_DIR / src.name)
            copied += 1
    common_path = COPY_DIR / "iaas_exec_common.py"
    text = common_path.read_text(encoding="utf-8")
    old_out = 'OUT_DIR = DOWNLOADS / "iaas-execution-layer-trust-closure-01"'
    new_out = 'OUT_DIR = WORKSPACE / ".tmp" / "iaas_consumer_boundary_01" / "prefix_copy"'
    old_tmp = 'TMP_ROOT = WORKSPACE / ".tmp" / "iaas_trust_closure_01"'
    new_tmp = 'TMP_ROOT = WORKSPACE / ".tmp" / "iaas_consumer_boundary_01" / "prefix_tmp"'
    patched = (old_out in text and old_tmp in text)
    text = text.replace(old_out, new_out).replace(old_tmp, new_tmp)
    common_path.write_text(text, encoding="utf-8")
    fixture_path = COPY_DIR / "fixture_synthetic_child.py"
    ftext = fixture_path.read_text(encoding="utf-8")
    ftext = ftext.replace("/workspace/.tmp/iaas_trust_closure_01/fixture_write_attempt.tmp",
                          "/workspace/.tmp/iaas_consumer_boundary_01/prefix_tmp/fixture_write_attempt.tmp")
    fixture_path.write_text(ftext, encoding="utf-8")
    return {"copied_files": copied, "path_constants_patched": bool(patched),
            "patched_files": ["iaas_exec_common.py", "fixture_synthetic_child.py"]}


def _sqlite_exec(db: Path, statements: list[tuple[str, tuple[Any, ...]]]) -> None:
    conn = sqlite3.connect(str(db), isolation_level=None, timeout=10.0)
    try:
        conn.execute("PRAGMA busy_timeout=10000")
        for sql, params in statements:
            conn.execute(sql, params)
    finally:
        conn.close()
    for suf in ("-wal", "-shm"):
        p = Path(str(db) + suf)
        if p.is_file():
            try:
                p.unlink()
            except OSError:
                pass


def _file_sha(p: Path) -> str | None:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def _triggers_and_meta(db: Path) -> dict[str, Any]:
    uri = "file:" + str(db.resolve()).replace("?", "%3F").replace("#", "%23") + "?mode=ro&immutable=1"
    conn = sqlite3.connect(uri, uri=True, timeout=5.0)
    try:
        triggers = sorted(r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='trigger'"))
        try:
            meta = [list(r) for r in conn.execute("SELECT key,value FROM ledger_meta ORDER BY key")]
        except sqlite3.DatabaseError as exc:
            meta = [{"query_error": f"{type(exc).__name__}:{exc}"}]
    finally:
        conn.close()
    return {"triggers": triggers, "ledger_meta": meta}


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


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="pre-fix TCLOS-F01..F03 reproduction on the trust-closure copy")
    ap.add_argument("--out", default=str(REAL_OUT_DIR / "pre-fix-consumer-boundary-repro.json"))
    args = ap.parse_args(argv)

    tc_before = _dir_hashes(TRUST_CLOSURE_DIR)
    prep = _prepare_copy()
    sys.path.insert(0, str(COPY_DIR))
    import iaas_exec_common as C  # noqa: E402  (pre-fix copy module with patched constants)
    import ex07_evidence as EX07  # noqa: E402
    import ex08_fault_harness as H  # noqa: E402

    copy_src_before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                       for p in sorted(COPY_DIR.glob("*.py"))}
    ex07_src = (COPY_DIR / "ex07_evidence.py").read_text(encoding="utf-8")
    results: dict[str, Any] = {}

    def fresh(wd: Path, eid: str):
        info = H.prepare_scenario(wd, execution_id=eid, approval_record_id="APPR-" + eid)
        r = H.run_pipeline(wd, now_kst=info["eval_now_kst"])
        p = r["parsed"] or {}
        ev, _e, _s, _b = C.load_json_strict(wd / "evidence.json")
        return info, r, p, (ev if isinstance(ev, dict) else {})

    # ------------------------------------------------------------------ TCLOS-F01
    wd = WORK / "f01_main"
    try:
        info, r, p, ev = fresh(wd, "EXEC-PRE-CB-F01")
        ledger_db = wd / "ledger.db"
        c_embed = EX07.consume_audit_verdict(p, ev)                     # embedded snapshot only
        c_ledger_before = EX07.consume_audit_verdict(p, ev, ledger_path=ledger_db)
        missing_fields = [k for k in ("snapshot_consistent", "ledger_independently_verified") if k not in c_embed]
        # change the REAL ledger row so it disagrees with the delivered snapshot
        orig_sha = (p.get("ledger_audit_binding") or {}).get("ledger_evidence_sha256")
        flipped = (orig_sha[:-1] + ("0" if orig_sha[-1] != "0" else "1")) if isinstance(orig_sha, str) else None
        _sqlite_exec(ledger_db, [("UPDATE executions SET evidence_sha256=? WHERE execution_id=?",
                                  (flipped, "EXEC-PRE-CB-F01"))])
        c_embed_after_db_change = EX07.consume_audit_verdict(p, ev)     # still True: DB never consulted
        c_ledger_after = EX07.consume_audit_verdict(p, ev, ledger_path=ledger_db)
        f01 = {
            "id": "TCLOS-F01",
            "defect": ("consume_audit_verdict() with only the result-embedded ledger_audit_binding treats the "
                       "snapshot as an independent audit PASS: audit_pass=True, ledger_source="
                       "RESULT_EMBEDDED_LEDGER_SNAPSHOT, and no snapshot_consistent / "
                       "ledger_independently_verified distinction.  It still returns audit_pass=True after the "
                       "real ledger row is changed to disagree with the delivered snapshot (the DB is never read)."),
            "completed_run_status": p.get("status"),
            "completed_run_final_verdict": p.get("final_trust_verdict"),
            "embedded_only_audit_pass": c_embed.get("audit_pass"),
            "embedded_only_ledger_source": c_embed.get("ledger_source"),
            "embedded_only_valid_audit_pass_control": c_ledger_before.get("audit_pass"),
            "missing_new_separation_fields": missing_fields,
            "db_changed_evidence_sha256": {"original": orig_sha, "changed_to": flipped},
            "embedded_only_audit_pass_after_real_ledger_changed": c_embed_after_db_change.get("audit_pass"),
            "ledger_db_read_audit_pass_after_change": c_ledger_after.get("audit_pass"),
            "expected_if_fixed": ("embedded snapshot only => snapshot_consistent=True, "
                                  "ledger_independently_verified=False, audit_pass=False; "
                                  "independent LEDGER_DB_READ + all bindings => audit_pass=True"),
        }
        f01["reproduced"] = bool(
            c_embed.get("audit_pass") is True
            and c_embed.get("ledger_source") == "RESULT_EMBEDDED_LEDGER_SNAPSHOT"
            and set(missing_fields) == {"snapshot_consistent", "ledger_independently_verified"}
            and c_embed_after_db_change.get("audit_pass") is True
            and c_ledger_after.get("audit_pass") is False
            and c_ledger_before.get("audit_pass") is True
        )
        results["TCLOS-F01"] = f01
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    # ------------------------------------------------------------------ TCLOS-F02
    wd = WORK / "f02_main"
    f02: dict[str, Any] = {
        "id": "TCLOS-F02",
        "defect": ("read_ledger_audit_binding(), declared read-only, calls the writable ExecutionLedger "
                   "constructor: it auto-recreates missing triggers and re-inserts missing ledger_meta "
                   "metadata (INSERT OR IGNORE) on the audited ledger, and fails on a normal ledger in a "
                   "0444-file / 0555-directory read-only store."),
        "read_ledger_audit_binding_source_uses_ExecutionLedger_constructor":
            ("ledger = EX04.ExecutionLedger(db)" in ex07_src),
    }
    try:
        info, r, p, ev = fresh(wd, "EXEC-PRE-CB-F02")
        ledger_db = wd / "ledger.db"

        # (a) missing trigger -> auto-repaired by the pre-fix read-only function?
        db_trig = wd / "ledger_missing_trigger.db"
        shutil.copyfile(ledger_db, db_trig)
        _sqlite_exec(db_trig, [("DROP TRIGGER ledger_events_no_delete", ())])
        trig_pre = _triggers_and_meta(db_trig)
        sha_pre = _file_sha(db_trig)
        rb_trig = EX07.read_ledger_audit_binding(db_trig, "EXEC-PRE-CB-F02")
        trig_post = _triggers_and_meta(db_trig)
        sha_post = _file_sha(db_trig)
        auto_repair_trigger = ("ledger_events_no_delete" not in trig_pre["triggers"]
                               and "ledger_events_no_delete" in trig_post["triggers"])

        # (b) missing ledger_meta row -> auto-re-inserted (INSERT OR IGNORE)?
        db_meta = wd / "ledger_missing_meta.db"
        shutil.copyfile(ledger_db, db_meta)
        _sqlite_exec(db_meta, [("DELETE FROM ledger_meta WHERE key='schema_version'", ())])
        meta_pre = _triggers_and_meta(db_meta)
        rb_meta = EX07.read_ledger_audit_binding(db_meta, "EXEC-PRE-CB-F02")
        meta_post = _triggers_and_meta(db_meta)
        pre_has_meta = any(isinstance(m, list) and m and m[0] == "schema_version" for m in meta_pre["ledger_meta"])
        post_has_meta = any(isinstance(m, list) and m and m[0] == "schema_version" for m in meta_post["ledger_meta"])
        auto_repair_meta = (not pre_has_meta and post_has_meta)

        # (c) normal (non-WAL) ledger in a read-only 0444 / 0555 store -> pre-fix read fails
        ro_dir = wd / "ro_store"
        ro_dir.mkdir(parents=True, exist_ok=True)
        db_ro = ro_dir / "ledger_ro.db"
        shutil.copyfile(ledger_db, db_ro)
        conn = sqlite3.connect(str(db_ro), isolation_level=None, timeout=10.0)
        try:
            conn.execute("PRAGMA journal_mode=DELETE")
        finally:
            conn.close()
        for suf in ("-wal", "-shm"):
            p_side = Path(str(db_ro) + suf)
            if p_side.is_file():
                p_side.unlink()
        os.chmod(db_ro, 0o444)
        os.chmod(ro_dir, 0o555)
        try:
            rb_ro = EX07.read_ledger_audit_binding(db_ro, "EXEC-PRE-CB-F02")
            ro_post_files = sorted(x.name for x in ro_dir.iterdir())
        finally:
            os.chmod(ro_dir, 0o755)
            os.chmod(db_ro, 0o644)

        f02.update({
            "completed_run_status": p.get("status"),
            "missing_trigger_auto_repaired": auto_repair_trigger,
            "missing_trigger": {
                "triggers_before": trig_pre["triggers"], "triggers_after": trig_post["triggers"],
                "file_sha_before": sha_pre, "file_sha_after": sha_post,
                "file_changed": sha_pre != sha_post,
                "read_found": rb_trig.get("found"), "read_error": rb_trig.get("error"),
            },
            "missing_metadata_auto_reinserted": auto_repair_meta,
            "missing_metadata": {
                "ledger_meta_before": meta_pre["ledger_meta"], "ledger_meta_after": meta_post["ledger_meta"],
                "read_found": rb_meta.get("found"), "read_error": rb_meta.get("error"),
            },
            "readonly_store_normal_ledger": {
                "file_mode": "0444", "dir_mode": "0555",
                "read_found": rb_ro.get("found"), "read_error": rb_ro.get("error"),
                "files_after": ro_post_files,
            },
            "expected_if_fixed": ("pure read-only SQLite (mode=ro [+ immutable=1 when no -wal]); missing "
                                  "structure returned as explicit blocking reason with NO auto-repair; "
                                  "0444/0555 store read succeeds and files stay unchanged"),
        })
        f02["reproduced"] = bool(
            f02["read_ledger_audit_binding_source_uses_ExecutionLedger_constructor"]
            and auto_repair_trigger and auto_repair_meta
            and rb_ro.get("found") is False and bool(rb_ro.get("error"))
            and sha_pre != sha_post
        )
        results["TCLOS-F02"] = f02
    finally:
        if wd.exists():
            _chmod_restore(wd)
            shutil.rmtree(wd, ignore_errors=True)

    # ------------------------------------------------------------------ TCLOS-F03
    wd = WORK / "f03_main"
    try:
        info, r, p, ev = fresh(wd, "EXEC-PRE-CB-F03")
        ledger_db = wd / "ledger.db"
        ev_path = wd / "evidence.json"
        res_path = wd / "result.json"

        os.chmod(ev_path, 0o000)
        try:
            try:
                c_ev = EX07.consume_audit_verdict(p, ev, ledger_path=ledger_db)
                ev_failure = {"raised": False, "result_type": type(c_ev).__name__,
                              "audit_pass": c_ev.get("audit_pass") if isinstance(c_ev, dict) else None}
            except BaseException as exc:  # noqa: BLE001 - reproduce the uncaught pre-fix exception
                ev_failure = {"raised": True, "exception_type": type(exc).__name__, "exception": str(exc)[:200]}
        finally:
            os.chmod(ev_path, 0o644)

        os.chmod(res_path, 0o000)
        try:
            try:
                c_res = EX07.consume_audit_verdict(p, ev, ledger_path=ledger_db)
                res_failure = {"raised": False, "result_type": type(c_res).__name__,
                               "audit_pass": c_res.get("audit_pass") if isinstance(c_res, dict) else None}
            except BaseException as exc:  # noqa: BLE001
                res_failure = {"raised": True, "exception_type": type(exc).__name__, "exception": str(exc)[:200]}
        finally:
            os.chmod(res_path, 0o644)

        f03 = {
            "id": "TCLOS-F03",
            "defect": ("consume_audit_verdict() read_bytes() on the evidence / result file has no structured "
                       "OSError handling: a read permission failure raises an uncaught PermissionError to the "
                       "caller instead of returning audit_pass=False with an explicit blocking reason."),
            "completed_run_status": p.get("status"),
            "evidence_read_permission_denied": ev_failure,
            "result_read_permission_denied": res_failure,
            "expected_if_fixed": ("no exception escapes; audit_pass=False, ledger_independently_verified=False, "
                                  "blocking_reasons includes EVIDENCE_READ_ERROR:... / RESULT_READ_ERROR:..."),
        }
        f03["reproduced"] = bool(ev_failure.get("raised") is True and ev_failure.get("exception_type") == "PermissionError"
                                 and res_failure.get("raised") is True
                                 and res_failure.get("exception_type") == "PermissionError")
        results["TCLOS-F03"] = f03
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    copy_src_after = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                      for p in sorted(COPY_DIR.glob("*.py"))}
    tc_after = _dir_hashes(TRUST_CLOSURE_DIR)
    # cleanup temp work area so the consumer-boundary temp root is left empty
    shutil.rmtree(WORK, ignore_errors=True)
    shutil.rmtree(COPY_DIR, ignore_errors=True)

    reproduced_n = sum(1 for v in results.values() if v.get("reproduced") is True)
    out = {
        "record_type": "IAAS_EXECUTION_LAYER_CONSUMER_BOUNDARY_PRE_FIX_REPRO",
        "generated_at_utc": C.iso_utc(),
        "layer": "IAAS-EXECUTION-LAYER-CONSUMER-BOUNDARY",
        "layer_version": "1.3.0-consumer-boundary",
        "target_baseline": "downloads/iaas-execution-layer-trust-closure-01 (v1.2.1-trust-closure, 41 files, byte copy)",
        "fixture_only": True,
        "independent_execution": False,
        "real_candidate_executed": False,
        "copy_preparation": prep,
        "copy_source_unchanged_during_repro": copy_src_before == copy_src_after,
        "trust_closure_41_originals_unchanged": tc_before == tc_after,
        "trust_closure_41_original_file_count": len(tc_before),
        "reproduced_count": reproduced_n,
        "all_reproduced": reproduced_n == 3,
        "results": results,
    }
    out_path = Path(args.out)
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out_path), "all_reproduced": out["all_reproduced"],
                      "reproduced_count": reproduced_n,
                      "trust_closure_41_originals_unchanged": out["trust_closure_41_originals_unchanged"],
                      "copy_source_unchanged_during_repro": out["copy_source_unchanged_during_repro"]},
                     ensure_ascii=False, indent=2))
    return 0 if out["all_reproduced"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
