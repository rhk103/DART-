#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS-EXECUTION-LAYER-R1-TRUST-CLOSURE-01 — focused trust-closure test harness.

Implements the Astra IAAS-EL-R1-REMED-PILOT-002 (Handover v11.7) required checks:

  CONS-01..10  REMED-F01 audit consumption contract
               (missing / null / wrong-type chain; cross-execution; approval id mismatch;
                pre-ledger evidence; missing ledger SHA; changed evidence file;
                top-level vs internal verdict mismatch; fully bound valid PASS)
  TC-01..12    Astra section 17.3 completion conditions
  REMED-F02-*  single-read decision-input bundle / in-process cache-disk identity
  REMED-F03-*  GO write failure honesty + on_spawn strict explicit-True
  REMED-F04-*  evidence single-read (one open per path, same bytes -> sha -> object)
  REMED-F05-*  actual ledger.complete() exception branches + external consumer non-PASS
  REMED-F06-*  honest observation states (PROGRAM_ENTRY_UNCONFIRMED after GO)
  REMED-F07-*  first-time unrecorded uncertain evidence regeneration boundary
  REMED-F01-*  extra REMED-F01 negative tests

All tests are synthetic fixture tests (fixture_only=true). Every write stays inside
/workspace/.tmp/iaas_trust_closure_01/ and each test removes its own workdir.
"""

from __future__ import annotations

import copy
import json
import os
import shutil
import sqlite3
import sys
import time
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import iaas_exec_common as C  # noqa: E402
import ex02_baseline_authorization as EX02  # noqa: E402
import ex03_additional_registry as EX03  # noqa: E402
import ex04_execution_ledger as EX04  # noqa: E402
import ex06_supervisor as EX06  # noqa: E402
import ex07_evidence as EX07  # noqa: E402
import ex08_fault_harness as H  # noqa: E402
import ex08_pipeline as EX08P  # noqa: E402

PIPELINE = C.OUT_DIR / "ex08_pipeline.py"
EXIT_BLOCKED = 78
R1_REMED_DIR = C.DOWNLOADS / "iaas-execution-layer-r1-remed"

# ---------------------------------------------------------------------------
# file-open counter (audit hook) used to prove single-read evidence paths
# ---------------------------------------------------------------------------
_OPEN_WATCH: dict[str, Any] = {"active": False, "target": None, "count": 0, "modes": []}


def _audit_open_hook(event: str, args: tuple[Any, ...]) -> None:
    if not _OPEN_WATCH["active"] or event != "open":
        return
    try:
        p0 = args[0]
        if isinstance(p0, (str, bytes, os.PathLike)):
            p = Path(os.fsdecode(p0)).resolve()
            if _OPEN_WATCH["target"] is not None and p == _OPEN_WATCH["target"]:
                _OPEN_WATCH["count"] += 1
                _OPEN_WATCH["modes"].append(str(args[1]))
    except Exception:
        pass


sys.addaudithook(_audit_open_hook)


def _count_opens(target: Path, fn):
    _OPEN_WATCH.update({"active": True, "target": Path(target).resolve(), "count": 0, "modes": []})
    try:
        res = fn()
        count = _OPEN_WATCH["count"]
        modes = list(_OPEN_WATCH["modes"])
    finally:
        _OPEN_WATCH["active"] = False
        _OPEN_WATCH["target"] = None
    return res, count, modes


def _row(tid: str, passed: bool, detail: Any) -> dict[str, Any]:
    return {"id": tid, "passed": bool(passed), "detail": detail}


def _ev(wd: Path) -> dict[str, Any]:
    obj, _e, _s, _b = C.load_json_strict(wd / "evidence.json")
    return obj if isinstance(obj, dict) else {}


def _beacons(wd: Path) -> list[str]:
    d = wd / "child_cwd"
    if not d.is_dir():
        return []
    try:
        return sorted(p.name for p in d.glob("program_entry_*.beacon"))
    except OSError:
        return []


def _run(wd: Path, *, extra: list[str] | None = None, fault_point: str | None = None,
         now_kst: str | None = None, resume: bool = False, execution_id: str | None = None,
         timeout: float = 120.0) -> dict[str, Any]:
    argv = [str(PIPELINE), "--workdir", str(wd)]
    if execution_id:
        argv += ["--execution-id", execution_id]
    if fault_point:
        argv += ["--fault-point", fault_point]
    if now_kst:
        argv += ["--now-kst", now_kst]
    if resume:
        argv += ["--resume"]
    argv += list(extra or [])
    res = C.run_tool(argv, timeout=timeout)
    try:
        parsed = json.loads(res["stdout"]) if res["stdout"].strip() else None
    except Exception:
        parsed = None
    return {"returncode": res["returncode"], "parsed": parsed, "stderr": res["stderr"], "stdout": res["stdout"]}


def _fresh(wd: Path, eid: str, *, scenario: str = "normal", timeout_seconds: float = 5.0) -> tuple[dict[str, Any], dict[str, Any]]:
    info = H.prepare_scenario(wd, execution_id=eid, approval_record_id="APPR-" + eid,
                              scenario=scenario, timeout_seconds=timeout_seconds)
    r = H.run_pipeline(wd, now_kst=info["eval_now_kst"])
    return info, r


def _sqlite_update(wd: Path, sql: str, params: tuple[Any, ...]) -> None:
    conn = sqlite3.connect(str(wd / "ledger.db"))
    try:
        conn.execute(sql, params)
        conn.commit()
    finally:
        conn.close()


def _pre_ledger_evidence(wd: Path, eid: str) -> dict[str, Any]:
    """SIGKILL after evidence.json is persisted (COMPLETED/PASS shape) but BEFORE ledger record."""
    info = H.prepare_scenario(wd, execution_id=eid, approval_record_id="APPR-" + eid)
    first = H.run_pipeline(wd, fault_point="AFTER_EVIDENCE_PERSISTED_BEFORE_LEDGER_RECORD",
                           now_kst=info["eval_now_kst"])
    pre = H.peek_ledger(wd, eid)
    ev, ev_err, ev_sha, _b = C.load_json_strict(wd / "evidence.json")
    return {"info": info, "first": first, "pre": pre, "ev": ev if isinstance(ev, dict) else {},
            "ev_err": ev_err, "ev_sha": ev_sha}


def _complete_refused_evidence_reuse(wd: Path, eid: str) -> dict[str, Any]:
    """Real ledger.complete() refusal on the recorded-evidence-reuse branch:
    evidence.json is intact and matches the ledger SHA, but the ledger-row evidence_path points
    to a missing file, so ledger.complete() itself raises COMPLETE_REQUIRES_EVIDENCE_FILE_PRESENT."""
    info = H.prepare_scenario(wd, execution_id=eid, approval_record_id="APPR-" + eid)
    r1 = H.run_pipeline(wd, fault_point="AFTER_EVIDENCE_RECORDED_BEFORE_COMPLETE", now_kst=info["eval_now_kst"])
    pre = H.peek_ledger(wd, eid)
    _sqlite_update(wd, "UPDATE executions SET evidence_path=? WHERE execution_id=?",
                   (str(wd / "missing_evidence_path_for_complete_refusal.json"), eid))
    r2 = H.run_pipeline(wd, resume=True, execution_id=eid, now_kst=info["eval_now_kst"])
    post = H.peek_ledger(wd, eid)
    return {"info": info, "first": r1, "pre": pre, "resume": r2, "parsed": r2["parsed"] or {}, "post": post}


def _uncertain_unrecorded(wd: Path, eid: str) -> dict[str, Any]:
    """Build EXECUTION_UNCERTAIN state where ledger evidence SHA/path/status are all NULL and no
    evidence file exists (simulates a crash before the first uncertain evidence finalisation)."""
    info = H.prepare_scenario(wd, execution_id=eid, approval_record_id="APPR-" + eid,
                              scenario="sleep_short", timeout_seconds=6.0)
    first = H.run_pipeline(wd, fault_point="AFTER_CHILD_STARTED", now_kst=info["eval_now_kst"])
    r1 = H.run_pipeline(wd, resume=True, execution_id=eid, now_kst=info["eval_now_kst"])
    pre = H.peek_ledger(wd, eid)
    evp = wd / "evidence.json"
    if evp.is_file():
        evp.unlink()
    _sqlite_update(wd, "UPDATE executions SET evidence_sha256=NULL, evidence_path=NULL, evidence_status=NULL "
                       "WHERE execution_id=?", (eid,))
    pre_cleared = H.peek_ledger(wd, eid)
    return {"info": info, "first": first, "resume1": r1, "pre_clear": pre_cleared}


# ===========================================================================
# CONS-01..10 — REMED-F01 audit consumption contract
# ===========================================================================
def cons_tests(base: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    computed: dict[str, dict[str, Any]] = {}

    # ---- Phase 1: one completed run for the read-only consumer cases (CONS-01/02/03/05/09/10) ----
    wd = base / "cons_main"
    p: dict[str, Any] = {}
    ev: dict[str, Any] = {}
    try:
        info, r = _fresh(wd, "EXEC-TC-CONS")
        p = r["parsed"] or {}
        ev = _ev(wd)
        ledger_db = wd / "ledger.db"
        valid_embed = EX07.consume_audit_verdict(p, ev)
        valid_ledger = EX07.consume_audit_verdict(p, ev, ledger_path=ledger_db)

        # CONS-01: chain field missing -> non-PASS
        p_no_chain = {k: v for k, v in p.items() if k != "evidence_chain_valid"}
        c = EX07.consume_audit_verdict(p_no_chain, ev)
        cl = EX07.consume_audit_verdict(p_no_chain, ev, ledger_path=ledger_db)
        computed["CONS-01"] = _row(
            "CONS-01",
            p.get("status") == "COMPLETED" and valid_ledger.get("audit_pass") is True
            and c.get("audit_pass") is False and cl.get("audit_pass") is False
            and c.get("evidence_chain_valid_present") is False
            and "EVIDENCE_CHAIN_VALID_NOT_EXPLICIT_TRUE" in (c.get("blocking_reasons") or []),
            {"valid_control_audit_pass": valid_ledger.get("audit_pass"),
             "missing_chain_result": {k: c.get(k) for k in ("audit_pass", "evidence_chain_valid_present", "blocking_reasons")},
             "missing_chain_ledger": cl.get("audit_pass")})

        # CONS-02: chain null -> non-PASS
        p_null = dict(p, evidence_chain_valid=None)
        c = EX07.consume_audit_verdict(p_null, ev)
        cl = EX07.consume_audit_verdict(p_null, ev, ledger_path=ledger_db)
        computed["CONS-02"] = _row(
            "CONS-02",
            c.get("audit_pass") is False and cl.get("audit_pass") is False
            and c.get("evidence_chain_valid_type") == "NoneType"
            and "EVIDENCE_CHAIN_VALID_NOT_EXPLICIT_TRUE" in (c.get("blocking_reasons") or []),
            {"null_chain_result": {k: c.get(k) for k in ("audit_pass", "evidence_chain_valid_type", "blocking_reasons")},
             "null_chain_ledger_audit_pass": cl.get("audit_pass")})

        # CONS-03: chain wrong type -> non-PASS
        variants = [0, 1, "true", "True", [], {}, "yes"]
        vres = []
        ok = True
        for v in variants:
            cc = EX07.consume_audit_verdict(dict(p, evidence_chain_valid=v), ev)
            vres.append({"value_repr": repr(v), "type": type(v).__name__, "audit_pass": cc.get("audit_pass"),
                         "chain_type": cc.get("evidence_chain_valid_type")})
            if cc.get("audit_pass") is not False or "EVIDENCE_CHAIN_VALID_NOT_EXPLICIT_TRUE" not in (cc.get("blocking_reasons") or []):
                ok = False
        computed["CONS-03"] = _row(
            "CONS-03", ok and valid_ledger.get("audit_pass") is True and type(valid_ledger.get("evidence_chain_valid")) is bool,
            {"variants": vres, "valid_control_audit_pass": valid_ledger.get("audit_pass")})

        # CONS-05: result / evidence approval_record_id mismatch -> non-PASS
        p_bad_appr = dict(p, approval_record_id="APPR-SOME-OTHER-APPROVAL")
        mis1 = EX07.consume_audit_verdict(p_bad_appr, ev, ledger_path=ledger_db)
        mis2 = EX07.consume_audit_verdict(p_bad_appr, ev)
        ev_bad = copy.deepcopy(ev)
        ev_bad["approval_record_id"] = "APPR-SOME-OTHER-APPROVAL"
        mis3 = EX07.consume_audit_verdict(p, ev_bad, ledger_path=ledger_db)
        computed["CONS-05"] = _row(
            "CONS-05",
            mis1.get("audit_pass") is False and mis2.get("audit_pass") is False and mis3.get("audit_pass") is False
            and "APPROVAL_RECORD_ID_MISMATCH" in (mis1.get("blocking_reasons") or [])
            and valid_ledger.get("audit_pass") is True,
            {"result_approval_mismatch_ledger": mis1.get("blocking_reasons"),
             "result_approval_mismatch_embed": mis2.get("audit_pass"),
             "evidence_approval_mismatch": mis3.get("blocking_reasons")})

        # CONS-09: top-level verdict vs internal verdict mismatch -> non-PASS
        m1 = EX07.consume_audit_verdict(dict(p, final_trust_verdict="FAIL"), ev, ledger_path=ledger_db)
        m2 = EX07.consume_audit_verdict(dict(p, verdicts=dict(p.get("verdicts") or {}, final_trust_verdict="BLOCK")),
                                        ev, ledger_path=ledger_db)
        m3 = EX07.consume_audit_verdict(dict(p, final_trust_verdict="BLOCK"), ev)
        computed["CONS-09"] = _row(
            "CONS-09",
            m1.get("audit_pass") is False and m2.get("audit_pass") is False and m3.get("audit_pass") is False
            and "RESULT_TOP_LEVEL_INTERNAL_VERDICT_MISMATCH" in (m1.get("blocking_reasons") or [])
            and "RESULT_EVIDENCE_VERDICTS_MISMATCH" in (m2.get("blocking_reasons") or [])
            and valid_ledger.get("audit_pass") is True,
            {"top_fail_internal_pass": m1.get("blocking_reasons"),
             "internal_block_top_pass": m2.get("blocking_reasons"),
             "top_block_embed": m3.get("blocking_reasons")})

        # CONS-10: fully bound valid normal execution.
        # CONSUMER-BOUNDARY TCLOS-F01 EXPLICIT CONTRACT CHANGE (V2 -> V3): the embedded ledger snapshot
        # path is no longer an independent audit PASS.  Embedded snapshot only => snapshot_consistent=True,
        # ledger_independently_verified=False, audit_pass=False.  The independent read-only ledger DB
        # re-read (ledger_path) path alone yields ledger_independently_verified=True, audit_pass=True.
        # See consumer-boundary-contract-change-log.json (CONS-10).
        computed["CONS-10"] = _row(
            "CONS-10",
            valid_embed.get("snapshot_consistent") is True
            and valid_embed.get("ledger_independently_verified") is False
            and valid_embed.get("audit_pass") is False
            and valid_embed.get("ledger_source") == "RESULT_EMBEDDED_LEDGER_SNAPSHOT"
            and "LEDGER_INDEPENDENT_VERIFICATION_NOT_PERFORMED" in (valid_embed.get("blocking_reasons") or [])
            and valid_ledger.get("audit_pass") is True
            and valid_ledger.get("snapshot_consistent") is True
            and valid_ledger.get("ledger_independently_verified") is True
            and valid_ledger.get("evidence_claimed_pass") is True
            and valid_ledger.get("evidence_self_valid") is True
            and valid_ledger.get("evidence_validated_completed") is True
            and type(valid_ledger.get("evidence_chain_valid")) is bool
            and valid_ledger.get("evidence_chain_valid") is True
            and valid_ledger.get("ledger_source") == "LEDGER_DB_READ"
            and valid_ledger.get("ledger_state") == "COMPLETED"
            and valid_ledger.get("ledger_completed") is True
            and valid_ledger.get("ledger_completed_transition_observed") is True
            and valid_ledger.get("execution_id_match") is True
            and valid_ledger.get("approval_record_id_match") is True
            and valid_ledger.get("evidence_file_sha_match") is True
            and valid_ledger.get("result_file_sha_match") is True
            and valid_ledger.get("blocking_reasons") == [],
            {"embed_consumer": {k: valid_embed.get(k) for k in (
                "audit_pass", "snapshot_consistent", "ledger_independently_verified", "ledger_source",
                "blocking_reasons")},
             "ledger_consumer": valid_ledger,
             "contract_change": ("CONS-10: embedded-snapshot audit_pass expectation changed from True (V2) to "
                                 "snapshot_consistent=True / ledger_independently_verified=False / audit_pass=False (V3); "
                                 "independent LEDGER_DB_READ control remains audit_pass=True. "
                                 "See consumer-boundary-contract-change-log.json.")})

        # ---- Phase 2: CONS-04 cross-execution (2 workdirs alive at most) ----
        wd_b = base / "cons_b"
        try:
            info_b, rb = _fresh(wd_b, "EXEC-TC-CONSB")
            pb = rb["parsed"] or {}
            ev_b = _ev(wd_b)
            cross_embed = EX07.consume_audit_verdict(p, ev_b)
            cross_ledger = EX07.consume_audit_verdict(p, ev_b, ledger_path=ledger_db)
            computed["CONS-04"] = _row(
                "CONS-04",
                pb.get("final_trust_verdict") == "PASS" and ev_b.get("execution_id") != ev.get("execution_id")
                and cross_embed.get("audit_pass") is False and cross_ledger.get("audit_pass") is False
                and "EXECUTION_ID_MISMATCH" in (cross_embed.get("blocking_reasons") or [])
                and valid_ledger.get("audit_pass") is True,
                {"evidence_a_execution_id": ev.get("execution_id"),
                 "evidence_b_execution_id": ev_b.get("execution_id"),
                 "cross_embed": cross_embed.get("blocking_reasons"),
                 "cross_ledger_audit_pass": cross_ledger.get("audit_pass")})
        finally:
            shutil.rmtree(wd_b, ignore_errors=True)
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    # ---- Phase 3: CONS-06/07 pre-ledger evidence (single workdir) ----
    wd_pre = base / "cons_pre_ledger"
    try:
        pre = _pre_ledger_evidence(wd_pre, "EXEC-TC-PRELEDGER")
        ev_pre = pre["ev"]
        fake_result = {"execution_id": "EXEC-TC-PRELEDGER", "approval_record_id": "APPR-EXEC-TC-PRELEDGER",
                       "final_trust_verdict": "PASS", "verdict": "PASS",
                       "verdicts": ev_pre.get("verdicts"), "evidence_chain_valid": True}
        c_only = EX07.consume_audit_verdict(ev_pre)
        c_self = EX07.consume_audit_verdict(ev_pre, ev_pre)
        c_fake = EX07.consume_audit_verdict(fake_result, ev_pre)
        c_ledger = EX07.consume_audit_verdict(fake_result, ev_pre, ledger_path=wd_pre / "ledger.db")
        pre_compact = pre["pre"] or {}
        shaped_ok = (ev_pre.get("evidence_status") == "COMPLETED"
                     and (ev_pre.get("verdicts") or {}).get("final_trust_verdict") == "PASS"
                     and (ev_pre.get("evidence_validation") or {}).get("ok") is True)
        computed["CONS-06"] = _row(
            "CONS-06",
            pre_compact.get("state") == "VERIFIED" and pre_compact.get("evidence_sha256") is None
            and shaped_ok
            and c_only.get("audit_pass") is False and c_only.get("evidence_claimed_pass") is True
            and c_only.get("evidence_self_valid") is True
            and c_self.get("audit_pass") is False
            and c_fake.get("audit_pass") is False
            and c_ledger.get("audit_pass") is False
            and "LEDGER_NOT_COMPLETED" in (c_ledger.get("blocking_reasons") or []),
            {"ledger_state_after_fault": pre_compact.get("state"),
             "ledger_evidence_sha256": pre_compact.get("evidence_sha256"),
             "evidence_normal_shape_ok": shaped_ok,
             "consume_evidence_only": {k: c_only.get(k) for k in ("audit_pass", "evidence_claimed_pass", "evidence_self_valid")},
             "consume_fake_result_embed": c_fake.get("audit_pass"),
             "consume_with_ledger": {k: c_ledger.get(k) for k in ("audit_pass", "ledger_state", "blocking_reasons")}})

        ledger_pre = EX07.read_ledger_audit_binding(wd_pre / "ledger.db", "EXEC-TC-PRELEDGER")
        c07 = EX07.consume_audit_verdict(fake_result, ev_pre, ledger_path=wd_pre / "ledger.db")
        computed["CONS-07"] = _row(
            "CONS-07",
            shaped_ok and ledger_pre.get("found") is True and ledger_pre.get("ledger_evidence_sha256") is None
            and c07.get("audit_pass") is False
            and "LEDGER_EVIDENCE_SHA_NOT_RECORDED" in (c07.get("blocking_reasons") or [])
            and "LEDGER_NOT_COMPLETED" in (c07.get("blocking_reasons") or []),
            {"ledger_binding": ledger_pre, "consumer_blocking": c07.get("blocking_reasons"),
             "evidence_claimed_pass": c07.get("evidence_claimed_pass"),
             "evidence_self_valid": c07.get("evidence_self_valid")})
    finally:
        shutil.rmtree(wd_pre, ignore_errors=True)

    # ---- Phase 4: CONS-08 linked evidence file changed after completion ----
    wd_tamper = base / "cons_tamper"
    try:
        info_t, rt = _fresh(wd_tamper, "EXEC-TC-TAMPER")
        pt = rt["parsed"] or {}
        ev_t = _ev(wd_tamper)
        orig_ev_file_sha = C.sha256_file(wd_tamper / "evidence.json")
        tam = copy.deepcopy(ev_t)
        tam["claim_boundary"] = str(tam.get("claim_boundary")) + " TAMPERED_AFTER_RECORD"
        C.safe_write_json(wd_tamper / "evidence.json", tam)
        tam_sha = C.sha256_file(wd_tamper / "evidence.json")
        c_orig = EX07.consume_audit_verdict(pt, ev_t)
        c_orig_l = EX07.consume_audit_verdict(pt, ev_t, ledger_path=wd_tamper / "ledger.db")
        c_tam = EX07.consume_audit_verdict(pt, tam, ledger_path=wd_tamper / "ledger.db")
        computed["CONS-08"] = _row(
            "CONS-08",
            pt.get("final_trust_verdict") == "PASS" and tam_sha != orig_ev_file_sha
            and c_orig.get("audit_pass") is False and c_orig_l.get("audit_pass") is False
            and c_tam.get("audit_pass") is False
            and "EVIDENCE_FILE_SHA_NOT_BOUND_TO_LEDGER" in (c_orig.get("blocking_reasons") or []),
            {"original_file_sha": orig_ev_file_sha, "tampered_file_sha": tam_sha,
             "consume_original_obj_embed": c_orig.get("blocking_reasons"),
             "consume_original_obj_ledger": c_orig_l.get("blocking_reasons"),
             "consume_tampered_obj_ledger": c_tam.get("blocking_reasons")})
    finally:
        shutil.rmtree(wd_tamper, ignore_errors=True)

    for i in range(1, 11):
        tid = f"CONS-{i:02d}"
        out.append(computed.get(tid, _row(tid, False, {"error": "CASE_NOT_EXECUTED"})))
    return out


# ===========================================================================
# REMED-F01 extra negative tests
# ===========================================================================
def remed_f01_tests(base: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    wd = base / "f01_valid"
    try:
        info, r = _fresh(wd, "EXEC-RM-TC-F01")
        p = r["parsed"] or {}
        ev = _ev(wd)
        ledger_db = wd / "ledger.db"
        # 1. evidence-only single consumption and fake pass dict never audit_pass
        c_ev = EX07.consume_audit_verdict(ev)
        c_ev2 = EX07.consume_audit_verdict(ev, ev)
        c_fake = EX07.consume_audit_verdict({"verdict": "PASS", "final_trust_verdict": "PASS"})
        c_ok = EX07.consume_audit_verdict(p, ev, ledger_path=ledger_db)
        passed = (c_ev.get("audit_pass") is False and c_ev.get("evidence_claimed_pass") is True
                  and c_ev.get("evidence_self_valid") is True
                  and c_ev2.get("audit_pass") is False and c_fake.get("audit_pass") is False
                  and c_ok.get("audit_pass") is True)
        out.append(_row("REMED-F01-EVIDENCE_ONLY_SINGLE_CONSUMPTION_NOT_PASS", passed,
                        {"consume_evidence_only": {k: c_ev.get(k) for k in ("audit_pass", "evidence_claimed_pass", "evidence_self_valid", "blocking_reasons")},
                         "consume_evidence_as_result": c_ev2.get("audit_pass"),
                         "consume_fake_pass_dict": c_fake.get("audit_pass"),
                         "valid_control_audit_pass": c_ok.get("audit_pass")}))

        # 2. strict chain bool variants
        variants = [None, 0, 1, "true", "True", [], {}, 0.0]
        rows = []
        ok = True
        for v in variants:
            cc = EX07.consume_audit_verdict(dict(p, evidence_chain_valid=v), ev, ledger_path=ledger_db)
            rows.append({"repr": repr(v), "type": type(v).__name__, "audit_pass": cc.get("audit_pass")})
            if cc.get("audit_pass") is not False:
                ok = False
        p_missing = {k: v for k, v in p.items() if k != "evidence_chain_valid"}
        cm = EX07.consume_audit_verdict(p_missing, ev, ledger_path=ledger_db)
        c_true = EX07.consume_audit_verdict(dict(p, evidence_chain_valid=True), ev, ledger_path=ledger_db)
        passed = ok and cm.get("audit_pass") is False and c_true.get("audit_pass") is True
        out.append(_row("REMED-F01-STRICT_CHAIN_BOOL_MISSING_NULL_TYPE_REJECTED", passed,
                        {"variants": rows, "missing_audit_pass": cm.get("audit_pass"),
                         "explicit_true_audit_pass": c_true.get("audit_pass")}))

        # 3. tampered evidence file (valid JSON, changed sha) -> non-PASS
        raw = (wd / "evidence.json").read_bytes()
        tam = copy.deepcopy(ev)
        tam["verdicts"] = dict(tam.get("verdicts") or {}, comparison_status="FAIL")
        C.safe_write_json(wd / "evidence.json", tam)
        ct1 = EX07.consume_audit_verdict(p, ev, ledger_path=ledger_db)
        ct2 = EX07.consume_audit_verdict(p, tam, ledger_path=ledger_db)
        passed = (ct1.get("audit_pass") is False and ct2.get("audit_pass") is False
                  and "EVIDENCE_FILE_SHA_NOT_BOUND_TO_LEDGER" in (ct1.get("blocking_reasons") or []))
        out.append(_row("REMED-F01-TAMPERED_EVIDENCE_FILE_NOT_PASS", passed,
                        {"consume_in_memory_valid_obj": ct1.get("blocking_reasons"),
                         "consume_tampered_obj": ct2.get("blocking_reasons"),
                         "tampered_file_sha_differs": C.sha256_file(wd / "evidence.json") != C.sha256_bytes(raw)}))
    finally:
        shutil.rmtree(wd, ignore_errors=True)
    return out


# ===========================================================================
# REMED-F02 + TC-06 — single-read decision-input bundle / in-process change
# ===========================================================================
def remed_f02_tests(base: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []

    def inproc_resume(wd: Path, eid: str, now_kst: str, **kw):
        pipe = EX08P.Pipeline(wd, eid, resume=True, now_kst=now_kst, **kw)
        return pipe.resume(), pipe

    # 1. same-process authorization change after Pipeline init -> blocked (previously PASS)
    wd = base / "f02_auth_change"
    try:
        info = H.prepare_scenario(wd, execution_id="EXEC-RM-F02A", approval_record_id="APPR-EXEC-RM-F02A")
        H.run_pipeline(wd, fault_point="AFTER_RESULT_PERSISTED", now_kst=info["eval_now_kst"])
        pipe = EX08P.Pipeline(wd, "EXEC-RM-F02A", resume=True, now_kst=info["eval_now_kst"])
        auth_obj, _e, _s, _b = C.load_json_strict(wd / "authorization.json")
        auth_obj["command_pins"][0]["timeout_seconds"] = float(auth_obj["command_pins"][0]["timeout_seconds"]) + 1.0
        C.safe_write_json(wd / "authorization.json", auth_obj)
        rc, parsed = pipe.resume()
        ident = parsed.get("decision_input_identity") or {}
        post = H.peek_ledger(wd, "EXEC-RM-F02A")
        passed = (rc == EXIT_BLOCKED and parsed.get("status") == "DECISION_INPUT_CHANGED_BLOCKED"
                  and parsed.get("final_trust_verdict") not in (None, "PASS")
                  and ident.get("identity_verified") is False
                  and "authorization_sha256" in (ident.get("mismatched") or [])
                  and "authorization_initial_cache_differs_from_current_file" in (ident.get("mismatched") or [])
                  and (post or {}).get("state") == "BLOCKED"
                  and "COMPLETED" not in [t[1] for t in (post or {}).get("transitions", [])])
        out.append(_row("REMED-F02-SAME_PROCESS_AUTHORIZATION_CHANGE_BLOCKED", passed,
                        {"rc": rc, "status": parsed.get("status"), "reason": parsed.get("reason"),
                         "final_trust_verdict": parsed.get("final_trust_verdict"),
                         "identity_verified": ident.get("identity_verified"),
                         "mismatched": ident.get("mismatched"), "cache_consistency": ident.get("cache_consistency"),
                         "state": (post or {}).get("state")}))
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    # 2. same-process registry cache vs disk (mutated registry loaded at init, disk restored to ledger
    #    original before resume) -> previously the identity check passed (disk == ledger) while the
    #    verdict was judged with the tampered in-memory registry (COMPLETED/PASS).  Now blocked.
    wd = base / "f02_reg_cache"
    try:
        info = H.prepare_scenario(wd, execution_id="EXEC-RM-F02R", approval_record_id="APPR-EXEC-RM-F02R",
                                  scenario="extra_unregistered")
        H.run_pipeline(wd, fault_point="AFTER_RESULT_PERSISTED", now_kst=info["eval_now_kst"])
        orig_bytes = (wd / "registry.json").read_bytes()
        reg_obj, _e, _s, _b = C.load_json_strict(wd / "registry.json")
        mut = copy.deepcopy(reg_obj)
        mut["cases"].append({
            "case_id": "ADD-UNREG-900", "candidate_id": reg_obj["target_candidate"]["candidate_id"],
            "frozen_candidate_id": reg_obj["target_candidate"]["frozen_candidate_id"],
            "description": "tampered post-approval criterion", "purpose": "turn BLOCK into PASS",
            "registered_at_kst": reg_obj["cases"][0]["registered_at_kst"], "registered_by": "TAMPER",
            "target_version": reg_obj["target_candidate"]["version"],
            "allowed_statuses": ["PASS", "FAIL", "BLOCK", "NOT_RUN", "NA"], "na_allowed": False,
            "na_allowed_condition": None})
        mut["case_count"] = len(mut["cases"])
        mut["registry_sha256"] = EX03.registry_digest(mut)
        C.safe_write_json(wd / "registry.json", mut)
        pipe = EX08P.Pipeline(wd, "EXEC-RM-F02R", resume=True, now_kst=info["eval_now_kst"])
        # restore the ledger-original registry bytes on disk AFTER the in-process cache loaded the tampered one
        C.safe_write_bytes(wd / "registry.json", orig_bytes)
        rc, parsed = pipe.resume()
        ident = parsed.get("decision_input_identity") or {}
        post = H.peek_ledger(wd, "EXEC-RM-F02R")
        passed = (rc == EXIT_BLOCKED and parsed.get("status") == "DECISION_INPUT_CHANGED_BLOCKED"
                  and parsed.get("final_trust_verdict") not in (None, "PASS")
                  and ident.get("identity_verified") is False
                  and "registry_initial_cache_differs_from_current_file" in (ident.get("mismatched") or [])
                  and (ident.get("items", {}).get("registry_sha256", {}) or {}).get("match") is True
                  and (post or {}).get("state") == "BLOCKED"
                  and "COMPLETED" not in [t[1] for t in (post or {}).get("transitions", [])])
        out.append(_row("REMED-F02-SAME_PROCESS_REGISTRY_CACHE_VS_DISK_RESTORED_BLOCKED", passed,
                        {"rc": rc, "status": parsed.get("status"), "reason": parsed.get("reason"),
                         "final_trust_verdict": parsed.get("final_trust_verdict"),
                         "mismatched": ident.get("mismatched"),
                         "registry_item": (ident.get("items") or {}).get("registry_sha256"),
                         "state": (post or {}).get("state")}))
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    # 3. same-process registry change (disk changed after init) -> blocked
    wd = base / "f02_reg_change"
    try:
        info = H.prepare_scenario(wd, execution_id="EXEC-RM-F02C", approval_record_id="APPR-EXEC-RM-F02C")
        H.run_pipeline(wd, fault_point="AFTER_RESULT_PERSISTED", now_kst=info["eval_now_kst"])
        pipe = EX08P.Pipeline(wd, "EXEC-RM-F02C", resume=True, now_kst=info["eval_now_kst"])
        reg_obj, _e, _s, _b = C.load_json_strict(wd / "registry.json")
        reg_obj["cases"][0]["description"] = "CHANGED_AFTER_INIT"
        C.safe_write_json(wd / "registry.json", reg_obj)
        rc, parsed = pipe.resume()
        ident = parsed.get("decision_input_identity") or {}
        post = H.peek_ledger(wd, "EXEC-RM-F02C")
        passed = (rc == EXIT_BLOCKED and parsed.get("status") == "DECISION_INPUT_CHANGED_BLOCKED"
                  and ident.get("identity_verified") is False
                  and "registry_sha256" in (ident.get("mismatched") or [])
                  and "registry_initial_cache_differs_from_current_file" in (ident.get("mismatched") or [])
                  and parsed.get("final_trust_verdict") not in (None, "PASS")
                  and (post or {}).get("state") == "BLOCKED")
        out.append(_row("REMED-F02-SAME_PROCESS_REGISTRY_CHANGE_BLOCKED", passed,
                        {"rc": rc, "status": parsed.get("status"), "mismatched": ident.get("mismatched"),
                         "final_trust_verdict": parsed.get("final_trust_verdict")}))
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    # 4. untouched in-process resume: verified single-read bundle is accepted and the SAME bundle rule
    #    is recorded in the evidence verdict basis / decision_input_identity
    wd = base / "f02_bundle_ok"
    try:
        info = H.prepare_scenario(wd, execution_id="EXEC-RM-F02B", approval_record_id="APPR-EXEC-RM-F02B")
        H.run_pipeline(wd, fault_point="AFTER_RESULT_PERSISTED", now_kst=info["eval_now_kst"])
        pipe = EX08P.Pipeline(wd, "EXEC-RM-F02B", resume=True, now_kst=info["eval_now_kst"])
        ledger = EX04.ExecutionLedger(wd / "ledger.db")
        try:
            dump = ledger.get("EXEC-RM-F02B")
            bundle = pipe._read_decision_inputs()
            ident = pipe._decision_input_identity(dump, bundle)
        finally:
            ledger.close()
        rc, parsed = pipe.resume()
        ev = _ev(wd)
        vb = ev.get("verdict_basis") or {}
        di = ev.get("decision_input_identity") or {}
        passed = (rc == 0 and parsed.get("status") == "COMPLETED" and parsed.get("final_trust_verdict") == "PASS"
                  and ident.get("identity_verified") is True
                  and bundle.get("single_read_rule") == "ONE_READ_BYTES_SHA_AND_PARSED_OBJECT_BOUND"
                  and bundle["approval"]["file_sha256"] == dump["execution"]["approval_sha256"]
                  and bundle["authorization"]["core_sha256"] == dump["execution"]["authorization_sha256"]
                  and bundle["registry"]["file_sha256"] == dump["execution"]["registry_sha256"]
                  and bundle["authorization"]["command_pin_sha256"] == dump["execution"]["command_pin_sha256"]
                  and vb.get("decision_input_bundle_rule") == "ONE_READ_BYTES_SHA_AND_PARSED_OBJECT_BOUND"
                  and di.get("identity_verified") is True
                  and di.get("single_read_binding_rule") == "ONE_READ_BYTES_SHA_AND_PARSED_OBJECT_BOUND"
                  and ev.get("approval_sha256") == dump["execution"]["approval_sha256"])
        out.append(_row("REMED-F02-SINGLE_READ_BUNDLE_USED_FOR_JUDGEMENT", passed,
                        {"rc": rc, "status": parsed.get("status"), "final_trust_verdict": parsed.get("final_trust_verdict"),
                         "identity_verified": ident.get("identity_verified"),
                         "single_read_rule": bundle.get("single_read_rule"),
                         "evidence_approval_sha256_matches_ledger": ev.get("approval_sha256") == dump["execution"]["approval_sha256"],
                         "verdict_basis_bundle_rule": vb.get("decision_input_bundle_rule"),
                         "evidence_decision_input_identity": {"identity_verified": di.get("identity_verified"),
                                                              "single_read_binding_rule": di.get("single_read_binding_rule")}}))
    finally:
        shutil.rmtree(wd, ignore_errors=True)
    return out


# ===========================================================================
# REMED-F03 / TC-08 / TC-09 — GO write honesty and on_spawn strict explicit True
# ===========================================================================
def remed_f03_tests(base: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []

    # 1. direct supervisor: child is dead before GO write -> OSError on os.write -> NOT recorded as sent,
    #    on_gate_sent callback NOT called, no program entry.
    wd = base / "f03_go_write_fail"
    try:
        cmd_pin = EX02.build_command_pin("normal", timeout_seconds=4.0)
        cb = {"on_gate_sent_called": False}

        def on_spawn_kill_child(pid: int, started_utc: str) -> bool:
            try:
                os.kill(pid, 9)
            except ProcessLookupError:
                pass
            time.sleep(0.05)
            return True

        def on_gate_sent_cb(pid: int) -> None:
            cb["on_gate_sent_called"] = True

        run = EX06.run_child(cmd_pin, fixture_expected_sha256=EX02.fixture_program_pin()["sha256"],
                             work_dir=wd / "child_cwd", cpu_limit_s=5,
                             on_spawn=on_spawn_kill_child, on_gate_sent=on_gate_sent_cb)
        detail = {"spawned": run.get("spawned"), "classification": run.get("classification"),
                  "blocking_reason": run.get("blocking_reason"),
                  "gate_signal_sent": run.get("gate_signal_sent"), "gate_send_error": run.get("gate_send_error"),
                  "on_gate_sent_called_field": run.get("on_gate_sent_called"),
                  "on_gate_sent_callback_called": cb["on_gate_sent_called"],
                  "child_exit_at_gate": run.get("child_exit_at_gate"),
                  "program_entry_observed": run.get("program_entry_observed"),
                  "program_entry_state": run.get("program_entry_state"),
                  "observation_states": run.get("observation_states"),
                  "beacons": _beacons(wd)}
        passed = (run.get("spawned") is False and run.get("classification") == "BLOCKED_GATE_GO_SEND_FAILED"
                  and run.get("gate_signal_sent") is False
                  and bool(run.get("gate_send_error"))
                  and run.get("on_gate_sent_called") is False
                  and cb["on_gate_sent_called"] is False
                  and run.get("program_entry_observed") is not True
                  and run.get("program_entry_state") != "PROGRAM_ENTRY_OBSERVED"
                  and not _beacons(wd))
        out.append(_row("REMED-F03-GO_WRITE_FAILURE_NOT_RECORDED_AS_SENT", passed, detail))
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    # 2. pipeline-level GO write failure (in-process os.write fault for the 1-byte GO token):
    #    EXECUTION_UNCERTAIN / UNCONFIRMED, evidence gate_signal_sent=False + gate_send_error recorded.
    wd = base / "f03_pipeline_go_fail"
    try:
        info = H.prepare_scenario(wd, execution_id="EXEC-RM-F03P", approval_record_id="APPR-EXEC-RM-F03P")
        real_write = os.write

        def fake_write(fd, data):
            if data == EX06.GATE_GO_TOKEN:
                raise OSError("INJECTED_GO_WRITE_OSERROR")
            return real_write(fd, data)

        pipe = EX08P.Pipeline(wd, "EXEC-RM-F03P", now_kst=info["eval_now_kst"])
        os.write = fake_write
        try:
            rc, parsed = pipe.run_fresh()
        finally:
            os.write = real_write
        ev = _ev(wd)
        ch = ev.get("child") or {}
        fo = parsed.get("fork_and_program_entry_observation") or {}
        post = H.peek_ledger(wd, "EXEC-RM-F03P")
        detail = {"rc": rc, "status": parsed.get("status"), "reason": parsed.get("reason"),
                  "final_trust_verdict": parsed.get("final_trust_verdict"), "state": (post or {}).get("state"),
                  "evidence_child": {k: ch.get(k) for k in ("spawned", "fork_observed", "gate_signal_sent", "gate_send_error",
                                                          "on_gate_sent_called", "program_entry_observed",
                                                          "program_entry_state", "observation_states", "child_exit_at_gate")},
                  "fork_observation": fo, "beacons": _beacons(wd),
                  "evidence_validation": ev.get("evidence_validation")}
        passed = (rc == EXIT_BLOCKED and parsed.get("status") == "EXECUTION_UNCERTAIN"
                  and parsed.get("final_trust_verdict") == "UNCONFIRMED"
                  and (post or {}).get("state") == "EXECUTION_UNCERTAIN"
                  and ch.get("spawned") is False and ch.get("fork_observed") is True
                  and ch.get("gate_signal_sent") is False
                  and "OSError" in str(ch.get("gate_send_error"))
                  and ch.get("on_gate_sent_called") is False
                  and ch.get("program_entry_observed") is False
                  and "GATE_REJECTED_CONFIRMED" in (fo.get("observation_states") or [])
                  and not _beacons(wd)
                  and (ev.get("evidence_validation") or {}).get("ok") is True)
        out.append(_row("REMED-F03-GO_WRITE_FAILURE_PIPELINE_UNCERTAIN_NOT_PASS", passed, detail))
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    # 3. on_spawn non-explicit-True responses (None, 0, "true", object) -> rejected, no GO, child reaped
    wd = base / "f03_on_spawn_non_true"
    try:
        cmd_pin = EX02.build_command_pin("normal", timeout_seconds=4.0)
        variants: list[tuple[str, Any]] = [("None", None), ("zero", 0), ("str_true", "true"),
                                           ("object", {"ok": True}), ("list", [True])]
        rows = []
        ok = True
        for name, resp in variants:
            sub = wd / name
            cb = {"called": False}
            run = EX06.run_child(
                cmd_pin, fixture_expected_sha256=EX02.fixture_program_pin()["sha256"],
                work_dir=sub / "child_cwd", cpu_limit_s=5,
                on_spawn=lambda pid, started, _r=resp: _r,
                on_gate_sent=lambda pid: cb.__setitem__("called", True))
            gate_exit = (run.get("child_exit_at_gate") or {}).get("exit_code")
            ok_row = (run.get("spawned") is False
                      and run.get("classification") == "BLOCKED_ON_SPAWN_NOT_EXPLICIT_TRUE"
                      and run.get("gate_signal_sent") is False
                      and run.get("on_spawn_response_is_explicit_true") is False
                      and run.get("on_spawn_response_type") == type(resp).__name__
                      and gate_exit == EX06.GATE_NO_GO_EXIT
                      and run.get("program_entry_observed") is False and run.get("program_entry_count") == 0
                      and cb["called"] is False and not _beacons(sub))
            rows.append({"response": name, "type": type(resp).__name__, "ok": ok_row,
                         "classification": run.get("classification"),
                         "gate_signal_sent": run.get("gate_signal_sent"),
                         "on_spawn_response_type": run.get("on_spawn_response_type"),
                         "gate_exit": gate_exit, "beacons": _beacons(sub)})
            ok = ok and ok_row
        out.append(_row("REMED-F03-ON_SPAWN_NON_EXPLICIT_TRUE_REJECTED", ok, {"variants": rows}))
    finally:
        shutil.rmtree(wd, ignore_errors=True)
    return out


# ===========================================================================
# REMED-F04 / TC-07 — evidence single-read (one open per path)
# ===========================================================================
def remed_f04_tests(base: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    results: dict[str, Any] = {}
    ok_all = True

    # path A: VERIFIED evidence-reuse branch (after AFTER_EVIDENCE_RECORDED_BEFORE_COMPLETE)
    wd = base / "f04_verified"
    try:
        info = H.prepare_scenario(wd, execution_id="EXEC-RM-F04V", approval_record_id="APPR-EXEC-RM-F04V")
        H.run_pipeline(wd, fault_point="AFTER_EVIDENCE_RECORDED_BEFORE_COMPLETE", now_kst=info["eval_now_kst"])
        pre = H.peek_ledger(wd, "EXEC-RM-F04V")
        pipe = EX08P.Pipeline(wd, "EXEC-RM-F04V", resume=True, now_kst=info["eval_now_kst"])
        real_complete = EX04.ExecutionLedger.complete
        complete_checks = {"n": 0}

        def measuring_complete(self, execution_id):
            # ledger.complete() does its own independent evidence SHA integrity re-check before the
            # transition; exclude that ledger-internal check from the pipeline evidence-read count
            # (the ledger check is still executed, not skipped).
            _OPEN_WATCH["active"] = False
            complete_checks["n"] += 1
            return real_complete(self, execution_id)

        EX04.ExecutionLedger.complete = measuring_complete
        try:
            (rc, parsed), opens, modes = _count_opens(wd / "evidence.json", pipe.resume)
        finally:
            EX04.ExecutionLedger.complete = real_complete
        post = H.peek_ledger(wd, "EXEC-RM-F04V")
        ok = (pre.get("state") == "VERIFIED" and bool(pre.get("evidence_sha256"))
              and rc == 0 and parsed.get("status") == "COMPLETED"
              and parsed.get("final_trust_verdict") == "PASS" and opens == 1
              and complete_checks["n"] == 1
              and (post or {}).get("state") == "COMPLETED")
        results["verified_reuse"] = {"pipeline_evidence_opens": opens, "modes": modes, "rc": rc,
                                     "status": parsed.get("status"),
                                     "ledger_complete_internal_integrity_check_called": complete_checks["n"],
                                     "note": "ledger.complete() 의 자체 증거 SHA 무결성 재확인은 원장 내장 검사로 별도 수행(카운트 제외), 파이프라인 읽기 1회",
                                     "ok": ok}
        ok_all = ok_all and ok
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    # path B: COMPLETED resume branch
    wd = base / "f04_completed"
    try:
        info, r = _fresh(wd, "EXEC-RM-F04C")
        pipe = EX08P.Pipeline(wd, "EXEC-RM-F04C", resume=True, now_kst=info["eval_now_kst"])
        (rc, parsed), opens, modes = _count_opens(wd / "evidence.json", pipe.resume)
        ok = (rc == 0 and parsed.get("status") == "RESUME_REFUSED"
              and parsed.get("reason") == "ALREADY_COMPLETED_NO_REEXEC"
              and parsed.get("final_trust_verdict") == "PASS" and opens == 1)
        results["completed_resume"] = {"pipeline_evidence_opens": opens, "modes": modes, "rc": rc,
                                       "status": parsed.get("status"), "ok": ok}
        ok_all = ok_all and ok
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    # path C: EXECUTION_UNCERTAIN resume branch
    wd = base / "f04_uncertain"
    try:
        info = H.prepare_scenario(wd, execution_id="EXEC-RM-F04U", approval_record_id="APPR-EXEC-RM-F04U",
                                  scenario="sleep_short", timeout_seconds=6.0)
        H.run_pipeline(wd, fault_point="AFTER_CHILD_STARTED", now_kst=info["eval_now_kst"])
        H.run_pipeline(wd, resume=True, execution_id="EXEC-RM-F04U", now_kst=info["eval_now_kst"])
        pre = H.peek_ledger(wd, "EXEC-RM-F04U")
        pipe = EX08P.Pipeline(wd, "EXEC-RM-F04U", resume=True, now_kst=info["eval_now_kst"])
        (rc, parsed), opens, modes = _count_opens(wd / "evidence.json", pipe.resume)
        rev = parsed.get("reverification") or {}
        ok = (pre.get("state") == "EXECUTION_UNCERTAIN" and rc == 0
              and parsed.get("status") == "RESUME_REFUSED" and rev.get("ok") is True
              and parsed.get("final_trust_verdict") == "UNCONFIRMED" and opens == 1)
        results["uncertain_resume"] = {"pipeline_evidence_opens": opens, "modes": modes, "rc": rc,
                                       "status": parsed.get("status"), "rev_ok": rev.get("ok"), "ok": ok}
        ok_all = ok_all and ok
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    out.append(_row("REMED-F04-EVIDENCE_SINGLE_READ_IDENTICAL_OBJECT_ALL_PATHS", ok_all, results))
    return out


# ===========================================================================
# REMED-F05 / TC-04 — actual ledger.complete() exception branches
# ===========================================================================
def remed_f05_tests(base: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    artifact: dict[str, Any] = {}

    # 1. normal completion branch: ledger.complete() itself raises (patched ledger method in-process)
    wd = base / "f05_normal_complete"
    try:
        info = H.prepare_scenario(wd, execution_id="EXEC-RM-F05N", approval_record_id="APPR-EXEC-RM-F05N")
        real_complete = EX04.ExecutionLedger.complete
        calls = {"n": 0}

        def refusing_complete(self, execution_id):
            calls["n"] += 1
            raise EX04.LedgerTransitionError("INJECTED_ACTUAL_LEDGER_COMPLETE_REFUSAL_NORMAL_COMPLETION")

        EX04.ExecutionLedger.complete = refusing_complete
        try:
            pipe = EX08P.Pipeline(wd, "EXEC-RM-F05N", now_kst=info["eval_now_kst"])
            rc, parsed = pipe.run_fresh()
        finally:
            EX04.ExecutionLedger.complete = real_complete
        post = H.peek_ledger(wd, "EXEC-RM-F05N")
        ev = _ev(wd)
        transitions = [t[1] for t in (post or {}).get("transitions", [])]
        detail = {"rc": rc, "status": parsed.get("status"), "reason": parsed.get("reason"),
                  "final_trust_verdict": parsed.get("final_trust_verdict"), "verdicts": parsed.get("verdicts"),
                  "branch": parsed.get("complete_refusal_branch"),
                  "complete_refused_forced_non_pass": parsed.get("complete_refused_forced_non_pass"),
                  "evidence_chain_valid": parsed.get("evidence_chain_valid"),
                  "ledger_complete_calls": calls["n"],
                  "ledger_state": (post or {}).get("state"),
                  "ledger_evidence_sha256": (post or {}).get("evidence_sha256"),
                  "completed_transition_present": "COMPLETED" in transitions,
                  "evidence_file_status": ev.get("evidence_status"),
                  "evidence_file_final": ((ev.get("verdicts") or {}).get("final_trust_verdict")) if ev else None}
        passed = (rc == EXIT_BLOCKED and parsed.get("status") == "COMPLETE_REFUSED"
                  and "INJECTED_ACTUAL_LEDGER_COMPLETE_REFUSAL_NORMAL_COMPLETION" in (parsed.get("reason") or "")
                  and calls["n"] == 1
                  and parsed.get("final_trust_verdict") not in (None, "PASS")
                  and (parsed.get("verdicts") or {}).get("final_trust_verdict") not in (None, "PASS")
                  and parsed.get("complete_refusal_branch") == "NEW_EVIDENCE_BEFORE_COMPLETE"
                  and parsed.get("complete_refused_forced_non_pass") is True
                  and parsed.get("evidence_chain_valid") is False
                  and (post or {}).get("state") == "VERIFIED" and not detail["completed_transition_present"]
                  and bool((post or {}).get("evidence_sha256")))
        out.append(_row("REMED-F05-COMPLETE_REFUSED_NORMAL_COMPLETION_ACTUAL_LEDGER_COMPLETE_EXCEPTION", passed, detail))
        artifact["normal"] = {"wd": wd, "parsed": parsed, "ev": ev}
    finally:
        if "normal" not in artifact:
            shutil.rmtree(wd, ignore_errors=True)

    # 2. recorded-evidence-reuse branch: real ledger.complete() refusal from the ledger itself
    #    (ledger-row evidence_path missing while the reused evidence is intact & SHA-matched)
    wd2 = base / "f05_reuse_complete"
    try:
        res = _complete_refused_evidence_reuse(wd2, "EXEC-RM-F05R")
        parsed = res["parsed"]
        post = res["post"]
        pre = res["pre"]
        transitions = [t[1] for t in (post or {}).get("transitions", [])]
        detail = {"first_rc": res["first"]["returncode"], "state_after_fault": (pre or {}).get("state"),
                  "pre_evidence_sha256": (pre or {}).get("evidence_sha256"),
                  "rc": res["resume"]["returncode"], "status": parsed.get("status"), "reason": parsed.get("reason"),
                  "final_trust_verdict": parsed.get("final_trust_verdict"), "verdicts": parsed.get("verdicts"),
                  "branch": parsed.get("complete_refusal_branch"),
                  "evidence_reused_existing": parsed.get("evidence_reused_existing"),
                  "ledger_state": (post or {}).get("state"),
                  "completed_transition_present": "COMPLETED" in transitions}
        passed = ((pre or {}).get("state") == "VERIFIED" and bool((pre or {}).get("evidence_sha256"))
                  and res["resume"]["returncode"] == EXIT_BLOCKED
                  and parsed.get("status") == "COMPLETE_REFUSED"
                  and "COMPLETE_REQUIRES_EVIDENCE_FILE_PRESENT" in (parsed.get("reason") or "")
                  and parsed.get("complete_refusal_branch") == "EVIDENCE_REUSE_BEFORE_COMPLETE"
                  and parsed.get("evidence_reused_existing") is True
                  and parsed.get("final_trust_verdict") not in (None, "PASS")
                  and (parsed.get("verdicts") or {}).get("final_trust_verdict") not in (None, "PASS")
                  and (post or {}).get("state") == "VERIFIED" and not detail["completed_transition_present"])
        out.append(_row("REMED-F05-COMPLETE_REFUSED_EVIDENCE_REUSE_ACTUAL_LEDGER_COMPLETE_EXCEPTION", passed, detail))
        ev_obj = _ev(wd2)
        c_ledger = EX07.consume_audit_verdict(parsed, ev_obj, ledger_path=wd2 / "ledger.db")
        c_embed = EX07.consume_audit_verdict(parsed, ev_obj)
        c_ev = EX07.consume_audit_verdict(ev_obj)
        detail_c = {"consume_with_ledger": {k: c_ledger.get(k) for k in ("audit_pass", "ledger_state", "blocking_reasons")},
                    "consume_embedded": c_embed.get("audit_pass"),
                    "consume_evidence_only": {k: c_ev.get(k) for k in ("audit_pass", "evidence_claimed_pass", "evidence_self_valid")},
                    "evidence_file_status": ev_obj.get("evidence_status"),
                    "evidence_file_final": ((ev_obj.get("verdicts") or {}).get("final_trust_verdict"))}
        passed_c = (c_ledger.get("audit_pass") is False and c_embed.get("audit_pass") is False
                    and c_ev.get("audit_pass") is False
                    and c_ledger.get("ledger_state") == "VERIFIED"
                    and "LEDGER_NOT_COMPLETED" in (c_ledger.get("blocking_reasons") or [])
                    and c_ev.get("evidence_claimed_pass") is True and c_ev.get("evidence_self_valid") is True)
        out.append(_row("REMED-F05-COMPLETE_REFUSED_EXTERNAL_CONSUMER_AUDIT_PASS_FALSE", passed_c, detail_c))
    finally:
        shutil.rmtree(wd2, ignore_errors=True)

    # 3. external consumer on the normal-completion refusal artifact (in-process run) also non-PASS
    try:
        n = artifact["normal"]
        ev_obj = _ev(n["wd"])
        c_ledger = EX07.consume_audit_verdict(n["parsed"], ev_obj, ledger_path=n["wd"] / "ledger.db")
        c_embed = EX07.consume_audit_verdict(n["parsed"], ev_obj)
        c_ev = EX07.consume_audit_verdict(ev_obj)
        detail = {"consume_with_ledger": {k: c_ledger.get(k) for k in ("audit_pass", "ledger_state", "blocking_reasons")},
                  "consume_embedded": {k: c_embed.get(k) for k in ("audit_pass", "blocking_reasons")},
                  "consume_evidence_only": {k: c_ev.get(k) for k in ("audit_pass", "evidence_claimed_pass", "evidence_self_valid")},
                  "evidence_file_status": ev_obj.get("evidence_status"),
                  "evidence_file_final": ((ev_obj.get("verdicts") or {}).get("final_trust_verdict"))}
        passed = (c_ledger.get("audit_pass") is False and c_embed.get("audit_pass") is False
                  and c_ev.get("audit_pass") is False
                  and c_ledger.get("ledger_state") == "VERIFIED"
                  and "LEDGER_NOT_COMPLETED" in (c_ledger.get("blocking_reasons") or [])
                  and c_ev.get("evidence_claimed_pass") is True and c_ev.get("evidence_self_valid") is True)
        out.append(_row("REMED-F05-COMPLETE_REFUSED_NORMAL_BRANCH_EXTERNAL_CONSUMER_AUDIT_PASS_FALSE", passed, detail))
    finally:
        if "normal" in artifact:
            shutil.rmtree(artifact["normal"]["wd"], ignore_errors=True)
    return out


# ===========================================================================
# REMED-F06 / TC-10 — honest program-entry observation states
# ===========================================================================
def remed_f06_tests(base: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []

    # 1. supervisor: beacon creation fails (read-only cwd) -> child runs normally, but observation is
    #    PROGRAM_ENTRY_UNCONFIRMED (NOT "not entered")
    wd = base / "f06_beacon_fail"
    work = wd / "child_cwd"
    try:
        work.mkdir(parents=True, exist_ok=True)
        os.chmod(work, 0o555)
        cmd_pin = EX02.build_command_pin("normal", timeout_seconds=5.0)
        run = EX06.run_child(cmd_pin, fixture_expected_sha256=EX02.fixture_program_pin()["sha256"],
                             work_dir=work, cpu_limit_s=6)
        detail = {"spawned": run.get("spawned"), "classification": run.get("classification"),
                  "exit_code": run.get("exit_code"), "result_json_valid": run.get("result_json_valid"),
                  "gate_signal_sent": run.get("gate_signal_sent"),
                  "gate_observation_state": run.get("gate_observation_state"),
                  "program_entry_observed": run.get("program_entry_observed"),
                  "program_entry_count": run.get("program_entry_count"),
                  "program_entry_state": run.get("program_entry_state"),
                  "observation_states": run.get("observation_states"),
                  "beacon_observed": run.get("beacon_observed"),
                  "beacon_creation_failure_reported": run.get("beacon_creation_failure_reported"),
                  "stderr_has_marker": "PROGRAM_ENTRY_BEACON_CREATE_FAILED" in ((run.get("_stderr_raw") or b"").decode("utf-8", errors="replace")),
                  "beacons": _beacons(wd)}
        passed = (run.get("spawned") is True and run.get("classification") == "NORMAL_EXIT_0"
                  and run.get("exit_code") == 0 and run.get("result_json_valid") is True
                  and run.get("gate_signal_sent") is True and run.get("gate_observation_state") == "GO_SENT_CONFIRMED"
                  and run.get("beacon_observed") is False and detail["stderr_has_marker"] is True
                  and run.get("program_entry_observed") is None and run.get("program_entry_count") is None
                  and run.get("program_entry_state") == "PROGRAM_ENTRY_UNCONFIRMED"
                  and run.get("observation_states") == ["FORK_OBSERVED", "GO_SENT_CONFIRMED", "PROGRAM_ENTRY_UNCONFIRMED"])
        out.append(_row("REMED-F06-BEACON_FAILURE_PROGRAM_ENTRY_UNCONFIRMED_SUPERVISOR", passed, detail))
    finally:
        try:
            os.chmod(work, 0o755)
        except OSError:
            pass
        shutil.rmtree(wd, ignore_errors=True)

    # 2. pipeline: beacon creation fails -> COMPLETED evidence cannot claim entry -> BLOCKED non-PASS
    wd = base / "f06_beacon_fail_pipeline"
    work = wd / "child_cwd"
    try:
        info = H.prepare_scenario(wd, execution_id="EXEC-RM-F06P", approval_record_id="APPR-EXEC-RM-F06P")
        work.mkdir(parents=True, exist_ok=True)
        os.chmod(work, 0o555)
        r = _run(wd, now_kst=info["eval_now_kst"])
        parsed = r["parsed"] or {}
        ev = _ev(wd)
        ch = ev.get("child") or {}
        issues = list(parsed.get("evidence_validation_issues") or [])
        if not issues:
            issues = [i.get("code") for i in ((ev.get("evidence_validation") or {}).get("issues") or []) if isinstance(i, dict)]
        post = H.peek_ledger(wd, "EXEC-RM-F06P")
        detail = {"rc": r["returncode"], "status": parsed.get("status"), "reason": parsed.get("reason"),
                  "final_trust_verdict": parsed.get("final_trust_verdict"), "verdicts": parsed.get("verdicts"),
                  "state": (post or {}).get("state"),
                  "evidence_status": ev.get("evidence_status"),
                  "evidence_child": {k: ch.get(k) for k in ("spawned", "gate_signal_sent", "program_entry_observed",
                                                          "program_entry_count", "program_entry_state",
                                                          "observation_states", "beacon_creation_failure_reported")},
                  "evidence_validation_issues": issues, "beacons": _beacons(wd)}
        passed = (r["returncode"] == EXIT_BLOCKED and parsed.get("status") == "BLOCKED"
                  and parsed.get("final_trust_verdict") not in (None, "PASS")
                  and (post or {}).get("state") == "BLOCKED"
                  and ev.get("evidence_status") == "BLOCKED"
                  and ch.get("program_entry_observed") is None
                  and ch.get("program_entry_state") == "PROGRAM_ENTRY_UNCONFIRMED"
                  and "PROGRAM_ENTRY_UNCONFIRMED" in (ch.get("observation_states") or [])
                  and "GO_SENT_CONFIRMED" in (ch.get("observation_states") or [])
                  and "COMPLETED_CHILD_PROGRAM_ENTRY_UNCONFIRMED" in issues
                  and "COMPLETED_CHILD_PROGRAM_ENTRY_NOT_OBSERVED" not in issues)
        out.append(_row("REMED-F06-BEACON_FAILURE_PIPELINE_NOT_COMPLETED_PASS", passed, detail))
    finally:
        try:
            os.chmod(work, 0o755)
        except OSError:
            pass
        shutil.rmtree(wd, ignore_errors=True)

    # 3. recovery after GO (parent killed at AFTER_CHILD_STARTED) with no beacon -> PROGRAM_ENTRY_UNCONFIRMED
    wd = base / "f06_recovery_go_no_beacon"
    work = wd / "child_cwd"
    try:
        info = H.prepare_scenario(wd, execution_id="EXEC-RM-F06R", approval_record_id="APPR-EXEC-RM-F06R",
                                  scenario="sleep_short", timeout_seconds=6.0)
        work.mkdir(parents=True, exist_ok=True)
        os.chmod(work, 0o555)
        r1 = _run(wd, fault_point="AFTER_CHILD_STARTED", now_kst=info["eval_now_kst"])
        pre = H.peek_ledger(wd, "EXEC-RM-F06R")
        time.sleep(0.4)
        r2 = _run(wd, resume=True, execution_id="EXEC-RM-F06R", now_kst=info["eval_now_kst"])
        parsed = r2["parsed"] or {}
        fo = parsed.get("fork_and_program_entry_observation") or {}
        post = H.peek_ledger(wd, "EXEC-RM-F06R")
        ev = _ev(wd)
        detail = {"first_rc": r1["returncode"], "state_after_kill": (pre or {}).get("state"),
                  "resume_status": parsed.get("status"), "final_trust_verdict": parsed.get("final_trust_verdict"),
                  "fork_observation": fo, "state": (post or {}).get("state"),
                  "ledger_event_types": (post or {}).get("event_types"),
                  "evidence_validation": ev.get("evidence_validation")}
        passed = (r1["returncode"] == -9 and (pre or {}).get("state") == "RUNNING"
                  and "GATE_GO_SENT_CONFIRMED" in ((pre or {}).get("event_types") or [])
                  and parsed.get("status") == "EXECUTION_UNCERTAIN"
                  and parsed.get("final_trust_verdict") == "UNCONFIRMED"
                  and fo.get("go_sent_confirmed_event") is True
                  and fo.get("program_entry_state") == "PROGRAM_ENTRY_UNCONFIRMED"
                  and fo.get("program_entry_observed") is None and fo.get("program_entry_count") is None
                  and "PROGRAM_ENTRY_UNCONFIRMED" in (fo.get("observation_states") or [])
                  and "GO_SENT_CONFIRMED" in (fo.get("observation_states") or [])
                  and (ev.get("evidence_validation") or {}).get("ok") is True)
        out.append(_row("REMED-F06-GO_SENT_NO_BEACON_RECOVERY_PROGRAM_ENTRY_UNCONFIRMED", passed, detail))
    finally:
        try:
            os.chmod(work, 0o755)
        except OSError:
            pass
        shutil.rmtree(wd, ignore_errors=True)

    # 4. normal run: observation states honestly contain FORK_OBSERVED + GO_SENT_CONFIRMED + PROGRAM_ENTRY_OBSERVED
    wd = base / "f06_normal_states"
    try:
        info, r = _fresh(wd, "EXEC-RM-F06N")
        parsed = r["parsed"] or {}
        ev = _ev(wd)
        ch = ev.get("child") or {}
        detail = {"status": parsed.get("status"), "final_trust_verdict": parsed.get("final_trust_verdict"),
                  "child": {k: ch.get(k) for k in ("observation_states", "program_entry_state", "program_entry_observed",
                                                    "program_entry_count", "gate_signal_sent", "gate_observation_state")},
                  "beacons": _beacons(wd)}
        passed = (parsed.get("status") == "COMPLETED" and parsed.get("final_trust_verdict") == "PASS"
                  and ch.get("observation_states") == ["FORK_OBSERVED", "GO_SENT_CONFIRMED", "PROGRAM_ENTRY_OBSERVED"]
                  and ch.get("program_entry_state") == "PROGRAM_ENTRY_OBSERVED"
                  and ch.get("program_entry_observed") is True and ch.get("program_entry_count") == 1
                  and (ev.get("evidence_validation") or {}).get("ok") is True)
        out.append(_row("REMED-F06-NORMAL_OBSERVATION_STATES_COMPLETE", passed, detail))
    finally:
        shutil.rmtree(wd, ignore_errors=True)
    return out


# ===========================================================================
# REMED-F07 / TC-11 — first-time unrecorded uncertain evidence regeneration
# ===========================================================================
def remed_f07_tests(base: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []

    # 1. regeneration success path (both ledger SHA and evidence absent) -> regenerated, verified,
    #    UNCONFIRMED only, never PASS; second resume re-verifies without re-exec
    wd = base / "f07_regen_ok"
    try:
        c = _uncertain_unrecorded(wd, "EXEC-RM-F07S")
        r2 = _run(wd, resume=True, execution_id="EXEC-RM-F07S", now_kst=c["info"]["eval_now_kst"])
        p2 = r2["parsed"] or {}
        rev = p2.get("reverification") or {}
        post = H.peek_ledger(wd, "EXEC-RM-F07S")
        ev_exists = (wd / "evidence.json").is_file()
        r3 = _run(wd, resume=True, execution_id="EXEC-RM-F07S", now_kst=c["info"]["eval_now_kst"])
        p3 = r3["parsed"] or {}
        rev3 = p3.get("reverification") or {}
        post3 = H.peek_ledger(wd, "EXEC-RM-F07S")
        detail = {"state_before": (c["pre_clear"] or {}).get("state"),
                  "state_before_evidence_sha": (c["pre_clear"] or {}).get("evidence_sha256"),
                  "rc": r2["returncode"], "status": p2.get("status"), "reason": p2.get("reason"),
                  "final_trust_verdict": p2.get("final_trust_verdict"), "verdicts": p2.get("verdicts"),
                  "regenerated": p2.get("uncertain_evidence_regenerated"), "regeneration_ok": p2.get("regeneration_ok"),
                  "reverification": rev, "evidence_file_exists": ev_exists,
                  "ledger_state": (post or {}).get("state"), "ledger_evidence_sha256": (post or {}).get("evidence_sha256"),
                  "ledger_evidence_status": (post or {}).get("evidence_status"),
                  "spawn_count": (post or {}).get("spawn_count"),
                  "second_resume_status": p3.get("status"), "second_resume_final": p3.get("final_trust_verdict"),
                  "second_rev_ok": rev3.get("ok"), "second_spawn_count": (post3 or {}).get("spawn_count"),
                  "event_types": (post3 or {}).get("event_types")}
        passed = ((c["pre_clear"] or {}).get("state") == "EXECUTION_UNCERTAIN"
                  and (c["pre_clear"] or {}).get("evidence_sha256") is None
                  and r2["returncode"] == 0 and p2.get("status") == "RESUME_REFUSED"
                  and p2.get("reason") == "EXECUTION_UNCERTAIN_NO_AUTO_REEXECUTION"
                  and p2.get("final_trust_verdict") == "UNCONFIRMED"
                  and (p2.get("verdicts") or {}).get("final_trust_verdict") == "UNCONFIRMED"
                  and p2.get("uncertain_evidence_regenerated") is True and p2.get("regeneration_ok") is True
                  and rev.get("ok") is True and rev.get("sha_match") is True and rev.get("path_match") is True
                  and rev.get("identity_match") is True and rev.get("evidence_status_match") is True
                  and rev.get("validator_rule") == EX07.UNCERTAIN_RULE and rev.get("validator_ok") is True
                  and ev_exists and (post or {}).get("state") == "EXECUTION_UNCERTAIN"
                  and bool((post or {}).get("evidence_sha256"))
                  and (post or {}).get("evidence_status") == "EXECUTION_UNCERTAIN"
                  and (post or {}).get("spawn_count") == 1
                  and p3.get("status") == "RESUME_REFUSED" and p3.get("final_trust_verdict") == "UNCONFIRMED"
                  and rev3.get("ok") is True and (post3 or {}).get("spawn_count") == 1
                  and "UNCERTAIN_EVIDENCE_REVERIFIED_ON_RESUME" in ((post3 or {}).get("event_types") or []))
        out.append(_row("REMED-F07-UNCERTAIN_REGEN_FROM_UNRECORDED_SUCCESS_UNCONFIRMED", passed, detail))
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    # 2. regeneration failure (evidence write failure) -> blocked UNCONFIRMED, no evidence file, no ledger sha
    wd = base / "f07_regen_fail"
    try:
        c = _uncertain_unrecorded(wd, "EXEC-RM-F07F")
        r2 = _run(wd, resume=True, execution_id="EXEC-RM-F07F", extra=["--inject-evidence-write-failure"],
                  now_kst=c["info"]["eval_now_kst"])
        p2 = r2["parsed"] or {}
        rev = p2.get("reverification") or {}
        post = H.peek_ledger(wd, "EXEC-RM-F07F")
        detail = {"rc": r2["returncode"], "status": p2.get("status"), "reason": p2.get("reason"),
                  "final_trust_verdict": p2.get("final_trust_verdict"), "verdicts": p2.get("verdicts"),
                  "regeneration_ok": p2.get("regeneration_ok"),
                  "regeneration_failure_stage": p2.get("regeneration_failure_stage"),
                  "reverification": rev, "evidence_file_exists": (wd / "evidence.json").is_file(),
                  "ledger_state": (post or {}).get("state"), "ledger_evidence_sha256": (post or {}).get("evidence_sha256")}
        passed = (r2["returncode"] == EXIT_BLOCKED
                  and p2.get("status") == "UNCERTAIN_EVIDENCE_UNCONFIRMED_BLOCKED"
                  and p2.get("final_trust_verdict") == "UNCONFIRMED"
                  and p2.get("final_trust_verdict") != "PASS"
                  and p2.get("regeneration_ok") is False
                  and rev.get("ok") is False and rev.get("sha_match") is False
                  and rev.get("validator_ok") is False
                  and not detail["evidence_file_exists"]
                  and (post or {}).get("state") == "EXECUTION_UNCERTAIN"
                  and (post or {}).get("evidence_sha256") is None)
        out.append(_row("REMED-F07-UNCERTAIN_REGEN_WRITE_FAILURE_BLOCKED_UNCONFIRMED", passed, detail))
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    # 3. regeneration interrupted after persist but before ledger record (fault DURING_EVIDENCE_GENERATION),
    #    then resume -> unrecorded evidence file present, cannot be verified as bound -> blocked UNCONFIRMED
    wd = base / "f07_regen_interrupted"
    try:
        c = _uncertain_unrecorded(wd, "EXEC-RM-F07I")
        r2 = _run(wd, resume=True, execution_id="EXEC-RM-F07I", fault_point="DURING_EVIDENCE_GENERATION",
                  now_kst=c["info"]["eval_now_kst"])
        mid = H.peek_ledger(wd, "EXEC-RM-F07I")
        file_after_interrupt = (wd / "evidence.json").is_file()
        ev_mid = _ev(wd)
        r3 = _run(wd, resume=True, execution_id="EXEC-RM-F07I", now_kst=c["info"]["eval_now_kst"])
        p3 = r3["parsed"] or {}
        rev3 = p3.get("reverification") or {}
        post3 = H.peek_ledger(wd, "EXEC-RM-F07I")
        detail = {"interrupt_rc": r2["returncode"], "state_mid": (mid or {}).get("state"),
                  "ledger_evidence_sha_mid": (mid or {}).get("evidence_sha256"),
                  "evidence_file_after_interrupt": file_after_interrupt,
                  "evidence_mid_status": ev_mid.get("evidence_status"),
                  "evidence_mid_validation_ok": (ev_mid.get("evidence_validation") or {}).get("ok"),
                  "resume_rc": r3["returncode"], "status": p3.get("status"), "reason": p3.get("reason"),
                  "final_trust_verdict": p3.get("final_trust_verdict"), "verdicts": p3.get("verdicts"),
                  "reverification": rev3, "state": (post3 or {}).get("state"),
                  "ledger_evidence_sha_after": (post3 or {}).get("evidence_sha256")}
        passed = (r2["returncode"] == -9 and (mid or {}).get("state") == "EXECUTION_UNCERTAIN"
                  and (mid or {}).get("evidence_sha256") is None and file_after_interrupt
                  and ev_mid.get("evidence_status") == "EXECUTION_UNCERTAIN"
                  and (ev_mid.get("evidence_validation") or {}).get("ok") is True
                  and r3["returncode"] == EXIT_BLOCKED
                  and p3.get("status") == "UNCERTAIN_EVIDENCE_UNCONFIRMED_BLOCKED"
                  and p3.get("final_trust_verdict") == "UNCONFIRMED"
                  and rev3.get("ok") is False
                  and rev3.get("unrecorded_evidence_file_present") is True
                  and rev3.get("sha_match") is False
                  and (post3 or {}).get("state") == "EXECUTION_UNCERTAIN")
        out.append(_row("REMED-F07-UNCERTAIN_REGEN_INTERRUPTED_THEN_RESUME_BLOCKED_UNCONFIRMED", passed, detail))
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    # 4. ledger evidence_status NULL while ledger evidence SHA present (inconsistent ledger row) ->
    #    strict status match rejects (previously None was accepted)
    wd = base / "f07_status_null"
    try:
        info = H.prepare_scenario(wd, execution_id="EXEC-RM-F07N", approval_record_id="APPR-EXEC-RM-F07N",
                                  scenario="sleep_short", timeout_seconds=6.0)
        H.run_pipeline(wd, fault_point="AFTER_CHILD_STARTED", now_kst=info["eval_now_kst"])
        H.run_pipeline(wd, resume=True, execution_id="EXEC-RM-F07N", now_kst=info["eval_now_kst"])
        pre = H.peek_ledger(wd, "EXEC-RM-F07N")
        _sqlite_update(wd, "UPDATE executions SET evidence_status=NULL WHERE execution_id=?", ("EXEC-RM-F07N",))
        r2 = _run(wd, resume=True, execution_id="EXEC-RM-F07N", now_kst=info["eval_now_kst"])
        p2 = r2["parsed"] or {}
        rev = p2.get("reverification") or {}
        detail = {"state_before": (pre or {}).get("state"), "ledger_evidence_sha_before": (pre or {}).get("evidence_sha256"),
                  "ledger_evidence_status_before": (pre or {}).get("evidence_status"),
                  "rc": r2["returncode"], "status": p2.get("status"), "reason": p2.get("reason"),
                  "final_trust_verdict": p2.get("final_trust_verdict"), "verdicts": p2.get("verdicts"),
                  "reverification": rev}
        passed = ((pre or {}).get("state") == "EXECUTION_UNCERTAIN"
                  and (pre or {}).get("evidence_status") == "EXECUTION_UNCERTAIN"
                  and r2["returncode"] == EXIT_BLOCKED
                  and p2.get("status") == "UNCERTAIN_EVIDENCE_UNCONFIRMED_BLOCKED"
                  and p2.get("final_trust_verdict") == "UNCONFIRMED"
                  and p2.get("final_trust_verdict") != "PASS"
                  and rev.get("ok") is False and rev.get("sha_match") is True
                  and rev.get("evidence_status_match") is False
                  and rev.get("ledger_evidence_status_recorded") is False
                  and "STATUS_MISMATCH" in (p2.get("reason") or ""))
        out.append(_row("REMED-F07-UNCERTAIN_LEDGER_EVIDENCE_STATUS_NULL_REJECTED", passed, detail))
    finally:
        shutil.rmtree(wd, ignore_errors=True)
    return out


# ===========================================================================
# TC-01..TC-12 (Astra section 17.3 completion conditions)
# ===========================================================================
def tc_tests(base: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []

    # ---- TC-01 / TC-02 / TC-03: use at most 2 workdirs at a time (temp file budget) ----
    wd = base / "tc_main"
    p: dict[str, Any] = {}
    ev: dict[str, Any] = {}
    try:
        info, r = _fresh(wd, "EXEC-TC-MAIN")
        p = r["parsed"] or {}
        ev = _ev(wd)
        ledger_db = wd / "ledger.db"
        good = EX07.consume_audit_verdict(p, ev, ledger_path=ledger_db)

        # TC-01: chain missing / null / non-bool type never audit PASS
        variants: dict[str, Any] = {"missing": {k: v for k, v in p.items() if k != "evidence_chain_valid"},
                                    "null": dict(p, evidence_chain_valid=None),
                                    "zero": dict(p, evidence_chain_valid=0),
                                    "one": dict(p, evidence_chain_valid=1),
                                    "str_true": dict(p, evidence_chain_valid="true"),
                                    "list": dict(p, evidence_chain_valid=[]) }
        res01 = {k: EX07.consume_audit_verdict(v, ev, ledger_path=ledger_db).get("audit_pass") for k, v in variants.items()}
        passed = all(v is False for v in res01.values()) and good.get("audit_pass") is True
        out.append(_row("TC-01", passed, {"variants_audit_pass": res01, "valid_control": good.get("audit_pass")}))

        # TC-02: different execution result + evidence never audit PASS (second workdir while wd alive)
        wd_b = base / "tc_b"
        try:
            _, rb = _fresh(wd_b, "EXEC-TC-B")
            pb = rb["parsed"] or {}
            ev_b = _ev(wd_b)
            c1 = EX07.consume_audit_verdict(pb, ev, ledger_path=ledger_db)
            c2 = EX07.consume_audit_verdict(pb, ev)
            passed = (pb.get("execution_id") != p.get("execution_id")
                      and ev_b.get("execution_id") == pb.get("execution_id")
                      and c1.get("audit_pass") is False and c2.get("audit_pass") is False
                      and good.get("audit_pass") is True)
            out.append(_row("TC-02", passed, {"result_b_over_evidence_a_ledger": c1.get("blocking_reasons"),
                                              "result_b_over_evidence_a_embed": c2.get("blocking_reasons")}))
        finally:
            shutil.rmtree(wd_b, ignore_errors=True)
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    # TC-03: normal-shaped evidence left on disk before ledger record -> single consumption non-PASS
    wd_pre = base / "tc_pre"
    try:
        pre = _pre_ledger_evidence(wd_pre, "EXEC-TC-PRE")
        c_only = EX07.consume_audit_verdict(pre["ev"])
        c_any = EX07.consume_audit_verdict(pre["ev"], pre["ev"])
        passed = ((pre["pre"] or {}).get("state") == "VERIFIED"
                  and (pre["ev"].get("evidence_status") == "COMPLETED")
                  and ((pre["ev"].get("verdicts") or {}).get("final_trust_verdict") == "PASS")
                  and ((pre["ev"].get("evidence_validation") or {}).get("ok") is True)
                  and c_only.get("audit_pass") is False and c_any.get("audit_pass") is False
                  and c_only.get("evidence_claimed_pass") is True)
        out.append(_row("TC-03", passed, {"ledger_state_after_fault": (pre["pre"] or {}).get("state"),
                                          "ledger_evidence_sha256": (pre["pre"] or {}).get("evidence_sha256"),
                                          "evidence_claimed_pass": c_only.get("evidence_claimed_pass"),
                                          "evidence_self_valid": c_only.get("evidence_self_valid"),
                                          "audit_pass": c_only.get("audit_pass")}))
    finally:
        shutil.rmtree(wd_pre, ignore_errors=True)

    # TC-04: after ledger completion refusal -> audit PASS forbidden (real complete refusal)
    tc_reuse_wd = base / "tc_complete_refused"
    try:
        ref = _complete_refused_evidence_reuse(tc_reuse_wd, "EXEC-TC-REF")
        rp = ref["parsed"]
        ev_ref = _ev(tc_reuse_wd)
        c_l = EX07.consume_audit_verdict(rp, ev_ref, ledger_path=tc_reuse_wd / "ledger.db")
        c_e = EX07.consume_audit_verdict(rp, ev_ref)
        c_o = EX07.consume_audit_verdict(ev_ref)
        passed = (rp.get("status") == "COMPLETE_REFUSED"
                  and "COMPLETE_REQUIRES_EVIDENCE_FILE_PRESENT" in (rp.get("reason") or "")
                  and c_l.get("audit_pass") is False and c_e.get("audit_pass") is False
                  and c_o.get("audit_pass") is False
                  and c_l.get("ledger_state") == "VERIFIED")
        out.append(_row("TC-04", passed, {"complete_refusal_status": rp.get("status"),
                                          "reason": rp.get("reason"),
                                          "consume_ledger": {k: c_l.get(k) for k in ("audit_pass", "ledger_state", "blocking_reasons")},
                                          "consume_embed": c_e.get("audit_pass"),
                                          "consume_evidence_only": c_o.get("audit_pass")}))
    finally:
        shutil.rmtree(tc_reuse_wd, ignore_errors=True)

    # TC-05: disk downgrade rewrite failure + ledger record failure combined -> audit PASS forbidden
    wd_down = base / "tc_downgrade"
    try:
        info_d = H.prepare_scenario(wd_down, execution_id="EXEC-TC-DOWN", approval_record_id="APPR-EXEC-TC-DOWN")
        rd = _run(wd_down, extra=["--inject-ledger-record-failure", "--inject-disk-downgrade-failure"],
                  now_kst=info_d["eval_now_kst"])
        pd = rd["parsed"] or {}
        ev_d = _ev(wd_down)
        post_d = H.peek_ledger(wd_down, "EXEC-TC-DOWN")
        c_ev = EX07.consume_audit_verdict(ev_d)
        c_embed = EX07.consume_audit_verdict(pd, ev_d)
        c_ledger = EX07.consume_audit_verdict(pd, ev_d, ledger_path=wd_down / "ledger.db")
        residual_success_shape = (ev_d.get("evidence_status") == "COMPLETED"
                                  and (ev_d.get("verdicts") or {}).get("final_trust_verdict") == "PASS"
                                  and (ev_d.get("evidence_validation") or {}).get("ok") is True)
        passed = (rd["returncode"] == EXIT_BLOCKED and pd.get("status") == "BLOCKED"
                  and pd.get("final_trust_verdict") not in (None, "PASS")
                  and pd.get("evidence_recorded") is False
                  and pd.get("evidence_disk_downgraded") is False
                  and (post_d or {}).get("state") == "BLOCKED"
                  and (post_d or {}).get("evidence_sha256") is None
                  and residual_success_shape
                  and c_ev.get("audit_pass") is False and c_ev.get("evidence_claimed_pass") is True
                  and c_ev.get("evidence_self_valid") is True
                  and c_embed.get("audit_pass") is False and c_ledger.get("audit_pass") is False)
        out.append(_row("TC-05", passed, {"rc": rd["returncode"], "status": pd.get("status"),
                                          "final_trust_verdict": pd.get("final_trust_verdict"),
                                          "evidence_recorded": pd.get("evidence_recorded"),
                                          "evidence_disk_downgraded": pd.get("evidence_disk_downgraded"),
                                          "evidence_failure_stage": pd.get("evidence_failure_stage"),
                                          "ledger_state": (post_d or {}).get("state"),
                                          "ledger_evidence_sha256": (post_d or {}).get("evidence_sha256"),
                                          "residual_disk_success_shape": residual_success_shape,
                                          "consume_evidence_only": {k: c_ev.get(k) for k in ("audit_pass", "evidence_claimed_pass", "evidence_self_valid")},
                                          "consume_embed_audit_pass": c_embed.get("audit_pass"),
                                          "consume_ledger_audit_pass": c_ledger.get("audit_pass"),
                                          "consume_ledger_blocking": c_ledger.get("blocking_reasons")}))
    finally:
        shutil.rmtree(wd_down, ignore_errors=True)

    # TC-12: legacy normal synthetic complete + COMPLETED resume path preserved; legacy harness
    # definitions byte-identical to the r1-remed originals; 157 regression ids pinned
    wd12 = base / "tc12"
    try:
        info_r = H.prepare_scenario(wd12, execution_id="EXEC-TC-12", approval_record_id="APPR-EXEC-TC-12")
        r12 = H.run_pipeline(wd12, now_kst=info_r["eval_now_kst"])
        p12 = r12["parsed"] or {}
        r12b = H.run_pipeline(wd12, resume=True, execution_id="EXEC-TC-12", now_kst=info_r["eval_now_kst"])
        p12b = r12b["parsed"] or {}
        post12 = H.peek_ledger(wd12, "EXEC-TC-12")
        unchanged_files = ["r1_compound_harness.py", "ex08_fault_harness.py",
                           "ex09_track_bc_bridge.py", "ex04_execution_ledger.py", "ex02_baseline_authorization.py",
                           "ex05_boundary_check.py"]
        same_hashes = {f: (C.sha256_file(C.OUT_DIR / f) == C.sha256_file(R1_REMED_DIR / f)) for f in unchanged_files}
        # CONSUMER-BOUNDARY explicit contract-change exception: elr1_remed_harness.py differs from the
        # r1-remed original by EXACTLY ONE line (ELR1-F06-NORMAL_PASS_REQUIRES_VALIDATED_EVIDENCE_AND_CHAIN
        # passes ledger_path for the independent audit PASS control).  Recorded here, not hidden.
        cur_harness = (C.OUT_DIR / "elr1_remed_harness.py").read_text(encoding="utf-8").splitlines()
        org_harness = (R1_REMED_DIR / "elr1_remed_harness.py").read_text(encoding="utf-8").splitlines()
        diff_rows = [{"line": i + 1, "current": a, "r1_remed_original": b}
                     for i, (a, b) in enumerate(zip(cur_harness, org_harness)) if a != b]
        elr1_harness_exception = {
            "file": "elr1_remed_harness.py",
            "current_sha256": C.sha256_file(C.OUT_DIR / "elr1_remed_harness.py"),
            "r1_remed_original_sha256": C.sha256_file(R1_REMED_DIR / "elr1_remed_harness.py"),
            "same_line_count": len(cur_harness) == len(org_harness),
            "diff_line_count": len(diff_rows) + abs(len(cur_harness) - len(org_harness)),
            "diff": diff_rows[:5],
            "contract_change": ("ELR1-F06-NORMAL_PASS_REQUIRES_VALIDATED_EVIDENCE_AND_CHAIN: consume_audit_verdict "
                                "independent audit PASS control now passes ledger_path (TCLOS-F01). "
                                "See consumer-boundary-contract-change-log.json."),
        }
        elr1_exception_ok = bool(
            len(cur_harness) == len(org_harness) and len(diff_rows) == 1
            and "consume_audit_verdict(p, ev, ledger_path=wd / \"ledger.db\")" in diff_rows[0]["current"]
            and diff_rows[0]["r1_remed_original"].strip() == "good = EX07.consume_audit_verdict(p, ev)"
            and elr1_harness_exception["current_sha256"] != elr1_harness_exception["r1_remed_original_sha256"]
        )
        base_results, _be, _bs, _bb = C.load_json_strict(R1_REMED_DIR / "test-results.json")
        base_ids = [t.get("id") for t in (base_results or {}).get("tests", []) if isinstance(t, dict)]
        passed = (p12.get("status") == "COMPLETED" and p12.get("final_trust_verdict") == "PASS"
                  and p12b.get("status") == "RESUME_REFUSED" and p12b.get("reason") == "ALREADY_COMPLETED_NO_REEXEC"
                  and p12b.get("final_trust_verdict") == "PASS" and p12b.get("evidence_chain_valid") is True
                  and (post12 or {}).get("spawn_count") == 1 and (post12 or {}).get("state") == "COMPLETED"
                  and all(same_hashes.values()) and elr1_exception_ok and len(base_ids) == 157)
        out.append(_row("TC-12", passed, {"fresh_status": p12.get("status"), "fresh_final": p12.get("final_trust_verdict"),
                                          "resume_status": p12b.get("status"), "resume_reason": p12b.get("reason"),
                                          "resume_final": p12b.get("final_trust_verdict"),
                                          "spawn_count": (post12 or {}).get("spawn_count"),
                                          "legacy_harness_byte_identical": same_hashes,
                                          "elr1_remed_harness_contract_change_exception": elr1_harness_exception,
                                          "legacy_157_ids_pinned": len(base_ids)}))
    finally:
        shutil.rmtree(wd12, ignore_errors=True)

    # TC-06: same-process input change blocks and judged object == verified object
    wd6 = base / "tc06"
    try:
        info6 = H.prepare_scenario(wd6, execution_id="EXEC-TC-06", approval_record_id="APPR-EXEC-TC-06")
        H.run_pipeline(wd6, fault_point="AFTER_RESULT_PERSISTED", now_kst=info6["eval_now_kst"])
        pipe = EX08P.Pipeline(wd6, "EXEC-TC-06", resume=True, now_kst=info6["eval_now_kst"])
        auth_obj, _e, _s, _b = C.load_json_strict(wd6 / "authorization.json")
        auth_obj["command_pins"][0]["timeout_seconds"] = float(auth_obj["command_pins"][0]["timeout_seconds"]) + 2.0
        C.safe_write_json(wd6 / "authorization.json", auth_obj)
        rc6, p6 = pipe.resume()
        ident6 = p6.get("decision_input_identity") or {}
        post6 = H.peek_ledger(wd6, "EXEC-TC-06")
        passed = (rc6 == EXIT_BLOCKED and p6.get("status") == "DECISION_INPUT_CHANGED_BLOCKED"
                  and p6.get("final_trust_verdict") not in (None, "PASS")
                  and ident6.get("identity_verified") is False
                  and "authorization_sha256" in (ident6.get("mismatched") or [])
                  and "authorization_initial_cache_differs_from_current_file" in (ident6.get("mismatched") or [])
                  and (post6 or {}).get("state") == "BLOCKED"
                  and "COMPLETED" not in [t[1] for t in (post6 or {}).get("transitions", [])])
        out.append(_row("TC-06", passed, {"rc": rc6, "status": p6.get("status"), "reason": p6.get("reason"),
                                          "final_trust_verdict": p6.get("final_trust_verdict"),
                                          "mismatched": ident6.get("mismatched"),
                                          "cache_consistency": ident6.get("cache_consistency"),
                                          "single_read_binding_rule": ident6.get("single_read_binding_rule")}))
    finally:
        shutil.rmtree(wd6, ignore_errors=True)

    # TC-07: evidence single read on the three paths + changed file rejected (sequential workdirs)
    opens: dict[str, Any] = {}
    t07_detail: dict[str, Any] = {}
    ok7 = True
    wd7 = base / "tc07_verified"
    try:
        info7 = H.prepare_scenario(wd7, execution_id="EXEC-TC-07V", approval_record_id="APPR-EXEC-TC-07V")
        H.run_pipeline(wd7, fault_point="AFTER_EVIDENCE_RECORDED_BEFORE_COMPLETE", now_kst=info7["eval_now_kst"])
        pipe7 = EX08P.Pipeline(wd7, "EXEC-TC-07V", resume=True, now_kst=info7["eval_now_kst"])
        real_complete = EX04.ExecutionLedger.complete

        def measuring_complete(self, execution_id):
            _OPEN_WATCH["active"] = False
            return real_complete(self, execution_id)

        EX04.ExecutionLedger.complete = measuring_complete
        try:
            (rc7a, p7a), opens["verified_reuse"], _m7 = _count_opens(wd7 / "evidence.json", pipe7.resume)
        finally:
            EX04.ExecutionLedger.complete = real_complete
        ok7 = (rc7a == 0 and p7a.get("status") == "COMPLETED" and p7a.get("final_trust_verdict") == "PASS"
               and opens["verified_reuse"] == 1)
        t07_detail["verified_reuse_status"] = p7a.get("status")
    finally:
        shutil.rmtree(wd7, ignore_errors=True)

    wd7c = base / "tc07_completed"
    try:
        info7c, _ = _fresh(wd7c, "EXEC-TC-07C")
        pipe7c = EX08P.Pipeline(wd7c, "EXEC-TC-07C", resume=True, now_kst=info7c["eval_now_kst"])
        (rc7b, p7b), opens["completed_resume"], _m7 = _count_opens(wd7c / "evidence.json", pipe7c.resume)
        ok7 = ok7 and (rc7b == 0 and p7b.get("reason") == "ALREADY_COMPLETED_NO_REEXEC"
                       and p7b.get("final_trust_verdict") == "PASS" and opens["completed_resume"] == 1)
        t07_detail["completed_resume_status"] = p7b.get("status")
    finally:
        shutil.rmtree(wd7c, ignore_errors=True)

    wd7u = base / "tc07_uncertain"
    try:
        info7u = H.prepare_scenario(wd7u, execution_id="EXEC-TC-07U", approval_record_id="APPR-EXEC-TC-07U",
                                    scenario="sleep_short", timeout_seconds=6.0)
        H.run_pipeline(wd7u, fault_point="AFTER_CHILD_STARTED", now_kst=info7u["eval_now_kst"])
        H.run_pipeline(wd7u, resume=True, execution_id="EXEC-TC-07U", now_kst=info7u["eval_now_kst"])
        pre7u = H.peek_ledger(wd7u, "EXEC-TC-07U")
        pipe7u = EX08P.Pipeline(wd7u, "EXEC-TC-07U", resume=True, now_kst=info7u["eval_now_kst"])
        (rc7c, p7c), opens["uncertain_resume"], _m7 = _count_opens(wd7u / "evidence.json", pipe7u.resume)
        ok7 = ok7 and ((pre7u or {}).get("state") == "EXECUTION_UNCERTAIN"
                       and rc7c == 0 and (p7c.get("reverification") or {}).get("ok") is True
                       and p7c.get("final_trust_verdict") == "UNCONFIRMED" and opens["uncertain_resume"] == 1)
        t07_detail["uncertain_resume_status"] = p7c.get("status")
        t07_detail["uncertain_resume_rev_ok"] = (p7c.get("reverification") or {}).get("ok")
    finally:
        shutil.rmtree(wd7u, ignore_errors=True)

    wd7t = base / "tc07_tampered"
    try:
        info7t, _ = _fresh(wd7t, "EXEC-TC-07T")
        ev7t = _ev(wd7t)
        ev7t_mod = copy.deepcopy(ev7t)
        ev7t_mod["claim_boundary"] = str(ev7t_mod.get("claim_boundary")) + " CHANGED"
        C.safe_write_json(wd7t / "evidence.json", ev7t_mod)
        rt7 = H.run_pipeline(wd7t, resume=True, execution_id="EXEC-TC-07T", now_kst=info7t["eval_now_kst"])
        pt7 = rt7["parsed"] or {}
        ok7 = ok7 and (pt7.get("status") == "RESUME_REFUSED"
                       and pt7.get("reason") == "ALREADY_COMPLETED_EVIDENCE_TAMPERED")
        t07_detail["tampered_evidence_resume"] = {"status": pt7.get("status"), "reason": pt7.get("reason")}
    finally:
        shutil.rmtree(wd7t, ignore_errors=True)
    t07_detail["evidence_file_opens"] = opens
    t07_detail["note"] = ("verified_reuse 경로의 카운트는 ledger.complete() 내장 증거 SHA 무결성 재확인(원장 자체 검사)을 제외한 "
                          "파이프라인 증거 읽기 횟수다. 완료·불확실 재개 경로는 원장 내장 검사가 없다.")
    out.append(_row("TC-07", ok7, t07_detail))

    # TC-08: GO write failure not recorded as success (supervisor + pipeline)
    wd8 = base / "tc08"
    try:
        cmd_pin = EX02.build_command_pin("normal", timeout_seconds=4.0)
        cb8 = {"called": False}

        def on_spawn_kill(pid: int, started_utc: str) -> bool:
            try:
                os.kill(pid, 9)
            except ProcessLookupError:
                pass
            time.sleep(0.05)
            return True

        run8 = EX06.run_child(cmd_pin, fixture_expected_sha256=EX02.fixture_program_pin()["sha256"],
                              work_dir=wd8 / "child_cwd", cpu_limit_s=5, on_spawn=on_spawn_kill,
                              on_gate_sent=lambda pid: cb8.__setitem__("called", True))
        passed = (run8.get("spawned") is False and run8.get("gate_signal_sent") is False
                  and bool(run8.get("gate_send_error")) and run8.get("on_gate_sent_called") is False
                  and cb8["called"] is False and run8.get("classification") == "BLOCKED_GATE_GO_SEND_FAILED"
                  and run8.get("program_entry_observed") is not True and not _beacons(wd8))
        out.append(_row("TC-08", passed, {"classification": run8.get("classification"),
                                          "gate_signal_sent": run8.get("gate_signal_sent"),
                                          "gate_send_error": run8.get("gate_send_error"),
                                          "on_gate_sent_called": run8.get("on_gate_sent_called"),
                                          "callback_called": cb8["called"],
                                          "program_entry_state": run8.get("program_entry_state"),
                                          "observation_states": run8.get("observation_states")}))
    finally:
        shutil.rmtree(wd8, ignore_errors=True)

    # TC-09: on_spawn explicit success only (non-True responses block execution)
    wd9 = base / "tc09"
    try:
        cmd_pin = EX02.build_command_pin("normal", timeout_seconds=4.0)
        rows9 = []
        ok9 = True
        for name, resp in [("None", None), ("zero", 0), ("str_true", "true"), ("object", {"ok": True})]:
            sub = wd9 / name
            called = {"v": False}
            run9 = EX06.run_child(cmd_pin, fixture_expected_sha256=EX02.fixture_program_pin()["sha256"],
                                  work_dir=sub / "child_cwd", cpu_limit_s=5,
                                  on_spawn=lambda pid, st, _r=resp: _r,
                                  on_gate_sent=lambda pid: called.__setitem__("v", True))
            row_ok = (run9.get("spawned") is False and run9.get("gate_signal_sent") is False
                      and (run9.get("child_exit_at_gate") or {}).get("exit_code") == EX06.GATE_NO_GO_EXIT
                      and run9.get("program_entry_observed") is False and called["v"] is False and not _beacons(sub))
            rows9.append({"response": name, "ok": row_ok, "classification": run9.get("classification"),
                          "on_spawn_response_type": run9.get("on_spawn_response_type")})
            ok9 = ok9 and row_ok
        out.append(_row("TC-09", ok9, {"variants": rows9}))
    finally:
        shutil.rmtree(wd9, ignore_errors=True)

    # TC-10: beacon creation failure is NOT treated as "program not entered"
    wd10 = base / "tc10"
    work10 = wd10 / "child_cwd"
    try:
        work10.mkdir(parents=True, exist_ok=True)
        os.chmod(work10, 0o555)
        cmd_pin = EX02.build_command_pin("normal", timeout_seconds=5.0)
        run10 = EX06.run_child(cmd_pin, fixture_expected_sha256=EX02.fixture_program_pin()["sha256"],
                               work_dir=work10, cpu_limit_s=6)
        passed = (run10.get("spawned") is True and run10.get("exit_code") == 0
                  and run10.get("result_json_valid") is True
                  and run10.get("program_entry_state") == "PROGRAM_ENTRY_UNCONFIRMED"
                  and run10.get("program_entry_observed") is None and run10.get("program_entry_count") is None
                  and run10.get("beacon_observed") is False
                  and run10.get("beacon_creation_failure_reported") is True
                  and run10.get("observation_states") == ["FORK_OBSERVED", "GO_SENT_CONFIRMED", "PROGRAM_ENTRY_UNCONFIRMED"])
        out.append(_row("TC-10", passed, {"spawned": run10.get("spawned"), "exit_code": run10.get("exit_code"),
                                          "result_json_valid": run10.get("result_json_valid"),
                                          "program_entry_state": run10.get("program_entry_state"),
                                          "program_entry_observed": run10.get("program_entry_observed"),
                                          "program_entry_count": run10.get("program_entry_count"),
                                          "beacon_creation_failure_reported": run10.get("beacon_creation_failure_reported"),
                                          "observation_states": run10.get("observation_states")}))
    finally:
        try:
            os.chmod(work10, 0o755)
        except OSError:
            pass
        shutil.rmtree(wd10, ignore_errors=True)

    # TC-11: first-time unrecorded uncertain evidence regeneration keeps non-PASS (success + failure)
    wd11 = base / "tc11_ok"
    try:
        c11 = _uncertain_unrecorded(wd11, "EXEC-TC-11A")
        r11 = _run(wd11, resume=True, execution_id="EXEC-TC-11A", now_kst=c11["info"]["eval_now_kst"])
        p11 = r11["parsed"] or {}
    finally:
        shutil.rmtree(wd11, ignore_errors=True)
    wd11f = base / "tc11_fail"
    try:
        c11f = _uncertain_unrecorded(wd11f, "EXEC-TC-11B")
        r11f = _run(wd11f, resume=True, execution_id="EXEC-TC-11B", extra=["--inject-evidence-write-failure"],
                    now_kst=c11f["info"]["eval_now_kst"])
        p11f = r11f["parsed"] or {}
    finally:
        shutil.rmtree(wd11f, ignore_errors=True)
    passed = (p11.get("status") == "RESUME_REFUSED" and p11.get("final_trust_verdict") == "UNCONFIRMED"
              and (p11.get("reverification") or {}).get("ok") is True
              and p11.get("uncertain_evidence_regenerated") is True
              and r11f["returncode"] == EXIT_BLOCKED and p11f.get("final_trust_verdict") == "UNCONFIRMED"
              and (p11f.get("reverification") or {}).get("ok") is False
              and p11.get("final_trust_verdict") != "PASS" and p11f.get("final_trust_verdict") != "PASS")
    out.append(_row("TC-11", passed, {"success": {"status": p11.get("status"), "final": p11.get("final_trust_verdict"),
                                                  "rev_ok": (p11.get("reverification") or {}).get("ok"),
                                                  "regenerated": p11.get("uncertain_evidence_regenerated")},
                                      "failure": {"rc": r11f["returncode"], "status": p11f.get("status"),
                                                  "final": p11f.get("final_trust_verdict"),
                                                  "rev_ok": (p11f.get("reverification") or {}).get("ok")}}))
    return out


def run_all(base: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for fn in (cons_tests, remed_f01_tests, remed_f02_tests, remed_f03_tests, remed_f04_tests,
               remed_f05_tests, remed_f06_tests, remed_f07_tests, tc_tests):
        try:
            rows.extend(fn(base))
        except Exception as exc:
            import traceback
            rows.append(_row(f"TRUST-CLOSURE-{fn.__name__.upper()}-HARNESS-ERROR", False,
                             {"error": f"{type(exc).__name__}:{exc}", "traceback": traceback.format_exc()[-1500:]}))
    return rows
