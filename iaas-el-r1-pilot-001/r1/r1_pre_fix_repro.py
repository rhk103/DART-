#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS-EXECUTION-LAYER-INTEGRATED-R1 — pre-fix counterexample reproduction (read-only on v1.0.0).

Reproduces the EL-01..EL-08 core defects against the FROZEN v1.0.0 execution
control layer WITHOUT modifying any v1.0.0 file.  The v1.0.0 modules are
imported read-only (python3 -I -B -S => no bytecode written).  The only
in-memory adjustment is `iaas_exec_common.TMP_ROOT` redirected to this R1
track's own temporary root, because writing into the v1.0.0 layer's old temp
root would borrow another track's temporary space (forbidden).  No v1.0.0
deliverable or frozen baseline file is written or altered.

Usage:
  parent: python3 -I -B -S r1_pre_fix_repro.py --out <path>
  worker: python3 -I -B -S r1_pre_fix_repro.py --worker --mode <mode> --workdir <dir> --repro-tmp <dir> ...
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import re
import shutil
import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.dont_write_bytecode = True

WORKSPACE = Path("/workspace")
DOWNLOADS = WORKSPACE / "downloads"
V100_DIR = DOWNLOADS / "iaas-execution-layer-01"
R1_DIR = DOWNLOADS / "iaas-execution-layer-r1"
R1_TMP = WORKSPACE / ".tmp" / "iaas_execution_layer_r1"
KST = timezone(timedelta(hours=9))
PY = os.path.realpath(sys.executable)


def _load_v100(repro_tmp: str):
    """Import v1.0.0 modules read-only; patch TMP_ROOT in memory only."""
    if str(V100_DIR) in sys.path:
        sys.path.remove(str(V100_DIR))
    sys.path.insert(0, str(V100_DIR))
    import iaas_exec_common as VC  # noqa: E402
    VC.TMP_ROOT = Path(repro_tmp)
    import ex01_approval_contract as V1  # noqa: E402
    import ex02_baseline_authorization as V2  # noqa: E402
    import ex03_additional_registry as V3  # noqa: E402
    import ex04_execution_ledger as V4  # noqa: E402
    import ex06_supervisor as V6  # noqa: E402
    import ex07_evidence as V7  # noqa: E402
    import ex08_pipeline as V8  # noqa: E402
    return VC, V1, V2, V3, V4, V6, V7, V8


def _kst_plus(kst_iso: str, seconds: int) -> str:
    dt = datetime.fromisoformat(kst_iso.replace("Z", "+00:00"))
    return (dt + timedelta(seconds=seconds)).astimezone(KST).isoformat(timespec="seconds")


def worker_prepare(args) -> int:
    VC, V1, V2, V3, V4, V6, V7, V8 = _load_v100(args.repro_tmp)
    wd = Path(args.workdir)
    wd.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    reg_at = (now + timedelta(seconds=1)).astimezone(KST).isoformat(timespec="seconds")
    cand = {"candidate_id": V2.FIXTURE_CANDIDATE["candidate_id"],
            "frozen_candidate_id": V2.FIXTURE_CANDIDATE["frozen_candidate_id"],
            "version": V2.FIXTURE_CANDIDATE["version"]}
    cases = [
        {"case_id": "ADD-FIX-001", "description": "synthetic additional case 1 (fixture candidate)",
         "purpose": "verify synthetic additional PASS path", "na_allowed": False,
         "allowed_statuses": ["PASS", "FAIL", "BLOCK", "NOT_RUN"]},
        {"case_id": "ADD-FIX-002", "description": "synthetic additional case 2 (fixture candidate)",
         "purpose": "verify synthetic additional FAIL path", "na_allowed": False,
         "allowed_statuses": ["PASS", "FAIL", "BLOCK", "NOT_RUN"]},
        {"case_id": "ADD-FIX-003", "description": "synthetic additional case 3 (fixture candidate)",
         "purpose": "verify NA allowed condition path", "na_allowed": True,
         "na_allowed_condition": "fixture_only synthetic NA allowed when observation row carries na_reason",
         "allowed_statuses": ["PASS", "FAIL", "BLOCK", "NOT_RUN", "NA"]},
    ]
    reg = V3.build_registry(registry_id=f"REG-{args.execution_id}", execution_id=args.execution_id,
                            approval_record_id=args.approval_id, candidate=cand, cases=cases,
                            registered_at_kst=reg_at)
    VC.safe_write_json(wd / "registry.json", reg)
    reg_sha = VC.sha256_file(wd / "registry.json")
    approval_now = now + timedelta(seconds=2)
    appr, _t = V2.make_fixture_approval(
        approval_record_id=args.approval_id, execution_id=args.execution_id,
        actions=["FIXTURE_SYNTHETIC_EXECUTION"], fixture_only=True,
        now_dt=approval_now, ttl_minutes=args.ttl_minutes,
        additional_registry_sha256=reg_sha)
    VC.safe_write_json(wd / "approval.json", appr)
    auth = V2.build_authorization(approval_path=wd / "approval.json", execution_id=args.execution_id,
                                  additional_registry_sha256=reg_sha, scenario=args.scenario,
                                  timeout_seconds=args.timeout_seconds)
    VC.safe_write_json(wd / "authorization.json", auth)
    eval_now = approval_now + timedelta(seconds=2)
    print(json.dumps({"eval_now_kst": eval_now.astimezone(KST).isoformat(timespec="seconds"),
                      "approval_now_kst": approval_now.astimezone(KST).isoformat(timespec="seconds")}))
    return 0


def worker_run(args) -> int:
    VC, V1, V2, V3, V4, V6, V7, V8 = _load_v100(args.repro_tmp)
    wd = Path(args.workdir)
    pipe = V8.Pipeline(wd, args.execution_id, fault_point=args.fault_point, now_kst=args.now_kst,
                       inject_result_write_failure=False, resume=bool(args.resume))
    if args.patch_evidence_failure:
        def _boom(*a, **k):
            raise OSError("INJECTED_EVIDENCE_WRITE_FAILURE_FOR_PREFIX_REPRO")
        pipe._write_evidence = _boom
    try:
        if args.resume:
            rc, out = pipe.resume()
        else:
            rc, out = pipe.run_fresh()
        print(json.dumps({"worker_ok": True, "rc": rc, "out": out}, ensure_ascii=False))
    except Exception as exc:
        print(json.dumps({"worker_ok": False, "error": f"{type(exc).__name__}:{exc}"}, ensure_ascii=False))
    return 0


def worker_el02_branch(args) -> int:
    """v1.0.0: _execute_from_dispatch with state already DISPATCH_MARKED still spawns a child."""
    VC, V1, V2, V3, V4, V6, V7, V8 = _load_v100(args.repro_tmp)
    wd = Path(args.workdir)
    ledger = V4.ExecutionLedger(wd / "ledger.db")
    ledger.create_execution(args.execution_id, args.approval_id,
                            approval_sha256=VC.sha256_file(wd / "approval.json"))
    ledger.mark_validated(args.execution_id)
    ledger.mark_authorized(args.execution_id)
    ledger.consume_approval(args.execution_id)
    ledger.mark_dispatch(args.execution_id)  # ownership held by an earlier owner
    pipe = V8.Pipeline(wd, args.execution_id, resume=True)
    out = pipe._execute_from_dispatch(ledger, skip_consume=True)
    dump = ledger.get(args.execution_id)
    ledger.close()
    spawn = sum(1 for e in dump["events"] if e.get("event_type") == "CHILD_SPAWNED")
    print(json.dumps({"out": out, "final_state": dump["execution"]["state"], "spawn_events": spawn},
                     ensure_ascii=False))
    return 0


def worker_el07_mask(args) -> int:
    """v1.0.0: verdict PASS from NORMAL_EXIT_0 + valid JSON even when a check FAILED."""
    VC, V1, V2, V3, V4, V6, V7, V8 = _load_v100(args.repro_tmp)
    wd = Path(args.workdir)
    pipe = V8.Pipeline(wd, args.execution_id, resume=True)
    fake_run = {
        "spawned": True, "child_pid": 999999, "child_started_utc": VC.iso_utc(),
        "child_finished_utc": VC.iso_utc(), "exit_code": 0, "signaled": False,
        "signal_number": None, "signal_name": None, "classification": "NORMAL_EXIT_0",
        "wall_ms": 1.0, "timed_out": False, "output_limit_exceeded": False,
        "result_json_valid": True, "result_json_error": None,
        "child_limits": {}, "resource_observed": {"observed": False, "ru_maxrss_kib": None,
                                                    "ru_utime_s": None, "ru_stime_s": None},
        "exited": True, "wait_status_observed": True, "child_process_error": False,
        "stdout_sha256": "0" * 64, "stderr_sha256": "0" * 64, "stdout_bytes": 1, "stderr_bytes": 0,
        "partial_output_preserved": True, "fixture_sha256_verified": True,
        "_stdout_raw": b'{"checks":[{"id":"FIX-001","status":"FAIL"}]}', "_stderr_raw": b"",
        "_parsed_json": {"fixture_only": True, "checks": [
            {"id": "FIX-001", "status": "FAIL"}, {"id": "FIX-002", "status": "PASS"}]},
    }
    pipe.snapshot_before_cache = None
    res = pipe._build_result_obj(fake_run)
    print(json.dumps({"verdict": res.get("verdict"), "observations": res.get("observations")}, ensure_ascii=False))
    return 0


def worker_el07_cpe(args) -> int:
    """v1.0.0: supervisor substitutes ChildProcessError with exit status 0 -> NORMAL_EXIT_0."""
    VC, V1, V2, V3, V4, V6, V7, V8 = _load_v100(args.repro_tmp)
    wd = Path(args.workdir)
    cmd_pin = V2.build_command_pin("sleep_short", timeout_seconds=3.0)
    real_wait4 = os.wait4

    def fake_wait4(pid, opts):
        raise ChildProcessError("INJECTED_WAIT_FAILURE_PROBE")

    os.wait4 = fake_wait4
    try:
        run = V6.run_child(cmd_pin, fixture_expected_sha256=V2.fixture_program_pin()["sha256"],
                           work_dir=wd / "child_cwd", cpu_limit_s=5)
    finally:
        os.wait4 = real_wait4
        cpid = run.get("child_pid") if isinstance(run, dict) else None
        if cpid:
            import time
            for _ in range(100):
                try:
                    wpid, _st, _ru = real_wait4(cpid, os.WNOHANG)
                    if wpid == cpid:
                        break
                except ChildProcessError:
                    break
                time.sleep(0.02)
    print(json.dumps({"classification": run.get("classification"), "exit_code": run.get("exit_code"),
                      "exited": run.get("exited"), "wait_status_note": "v1.0.0 has no wait_status_observed field",
                      "child_process_error_note": "v1.0.0 has no child_process_error field"}, ensure_ascii=False))
    return 0


# ---------------------------------------------------------------------------
# parent orchestration
# ---------------------------------------------------------------------------
def _sha(path: Path) -> str | None:
    if not path.is_file():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _worker(script: Path, args: list[str], timeout: float = 90.0) -> dict:
    import subprocess
    argv = [PY, "-I", "-B", "-S", str(script)] + args
    p = subprocess.run(argv, shell=False, capture_output=True, timeout=timeout)
    out = (p.stdout or b"").decode("utf-8", errors="replace").strip()
    err = (p.stderr or b"").decode("utf-8", errors="replace").strip()
    parsed = None
    for ln in reversed(out.splitlines()):
        try:
            parsed = json.loads(ln)
            break
        except Exception:
            continue
    return {"returncode": p.returncode, "parsed": parsed, "stdout_tail": out[-500:], "stderr_tail": err[-800:]}


def _peek_ledger(wd: Path, ei: str) -> dict:
    db = wd / "ledger.db"
    if not db.is_file():
        return {}
    conn = sqlite3.connect(str(db))
    conn.row_factory = sqlite3.Row
    try:
        row = conn.execute("SELECT * FROM executions WHERE execution_id=?", (ei,)).fetchone()
        if row is None:
            return {}
        events = [dict(r) for r in conn.execute("SELECT event_type FROM ledger_events WHERE execution_id=? ORDER BY seq", (ei,))]
        cols = [r[1] for r in conn.execute("PRAGMA table_info(executions)")]
        cons = conn.execute("SELECT COUNT(*) c FROM approval_consumption WHERE execution_id=?", (ei,)).fetchone()["c"]
        return {"row": dict(row), "columns": cols,
                "spawn_events": sum(1 for e in events if e["event_type"] == "CHILD_SPAWNED"),
                "consumptions": cons}
    finally:
        conn.close()


def _prepare(script: Path, wd: Path, repro_tmp: Path, ei: str, ap: str, **kw) -> dict:
    args = ["--worker", "--mode", "prepare", "--workdir", str(wd), "--repro-tmp", str(Path(wd).parent),
            "--execution-id", ei, "--approval-id", ap]
    for k, v in kw.items():
        args += [f"--{k.replace('_', '-')}", str(v)]
    return _worker(script, args)["parsed"]


def _run(script: Path, wd: Path, repro_tmp: Path, ei: str, **kw) -> dict:
    args = ["--worker", "--mode", "run", "--workdir", str(wd), "--repro-tmp", str(Path(wd).parent),
            "--execution-id", ei]
    for k, v in kw.items():
        flag = f"--{k.replace('_', '-')}"
        if isinstance(v, bool):
            if v:
                args += [flag]
        elif v is not None:
            args += [flag, str(v)]
    return _worker(script, args)


def reproduce(out_path: Path) -> dict:
    import importlib.util
    script = Path(__file__).resolve()
    repro_tmp = R1_TMP / "prefix_repro"
    if repro_tmp.exists():
        shutil.rmtree(repro_tmp)
    repro_tmp.mkdir(parents=True)

    # use R1 helpers only for safe writes under R1 TMP_ROOT (read-only use of name helpers)
    spec = importlib.util.spec_from_file_location("r1_common_for_repro", str(R1_DIR / "iaas_exec_common.py"))
    RC = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(RC)

    results: dict = {}
    v100_source_hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in sorted(V100_DIR.iterdir()) if p.is_file()}

    try:
        # ---------------- EL-01 expiry on resume ----------------
        wd = repro_tmp / "el01_expiry" / "wd"
        wd.parent.mkdir(parents=True, exist_ok=True)
        prep = _prepare(script, wd, repro_tmp, "EXEC-PRE-EL01-EXP", "APPR-PRE-EL01-EXP", ttl_minutes=1)
        eval_now = prep["eval_now_kst"]
        first = _run(script, wd, repro_tmp, "EXEC-PRE-EL01-EXP", fault_point="BEFORE_APPROVAL_CONSUMPTION", now_kst=eval_now)
        pre = _peek_ledger(wd, "EXEC-PRE-EL01-EXP")
        expired_now = _kst_plus(prep["approval_now_kst"], 120)
        resumed = _run(script, wd, repro_tmp, "EXEC-PRE-EL01-EXP", resume=True, now_kst=expired_now)
        post = _peek_ledger(wd, "EXEC-PRE-EL01-EXP")
        out = (resumed.get("parsed") or {}).get("out") or {}
        results["EL-01"] = {
            "defect": "AUTHORIZED resume skips _validate_inputs(): approval expiry is not re-checked",
            "scenario": "approval ttl 1m; SIGKILL at BEFORE_APPROVAL_CONSUMPTION (state AUTHORIZED); resume after expiry (now=approval+120s)",
            "state_after_kill": (pre.get("row") or {}).get("state"),
            "first_rc": first["returncode"],
            "resume_status": out.get("status"),
            "resume_final_state": (post.get("row") or {}).get("state"),
            "spawn_count": post.get("spawn_events"),
            "expected_if_fixed": "BLOCKED before child (APPROVAL_EXPIRED)",
            "reproduced": bool((pre.get("row") or {}).get("state") == "AUTHORIZED"
                               and out.get("status") == "COMPLETED"
                               and (post.get("row") or {}).get("state") == "COMPLETED"
                               and (post.get("spawn_events") or 0) == 1),
        }

        # ---------------- EL-01 approval modified on resume ----------------
        wd = repro_tmp / "el01_appmod" / "wd"
        wd.parent.mkdir(parents=True, exist_ok=True)
        prep = _prepare(script, wd, repro_tmp, "EXEC-PRE-EL01-APPMOD", "APPR-PRE-EL01-APPMOD")
        _run(script, wd, repro_tmp, "EXEC-PRE-EL01-APPMOD", fault_point="BEFORE_APPROVAL_CONSUMPTION", now_kst=prep["eval_now_kst"])
        appr = json.loads((wd / "approval.json").read_text(encoding="utf-8"))
        appr["approval_reference"] = appr["approval_reference"] + " TAMPERED_AFTER_AUTH"
        (wd / "approval.json").write_text(json.dumps(appr, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        resumed = _run(script, wd, repro_tmp, "EXEC-PRE-EL01-APPMOD", resume=True, now_kst=prep["eval_now_kst"])
        out = (resumed.get("parsed") or {}).get("out") or {}
        post = _peek_ledger(wd, "EXEC-PRE-EL01-APPMOD")
        results["EL-01-APPROVAL_MODIFIED"] = {
            "defect": "approval.json modified after authorization is not re-compared with the ledger on resume",
            "resume_status": out.get("status"), "resume_final_state": (post.get("row") or {}).get("state"),
            "spawn_count": post.get("spawn_events"),
            "expected_if_fixed": "BLOCKED (ledger approval sha mismatch)",
            "reproduced": bool(out.get("status") == "COMPLETED" and (post.get("spawn_events") or 0) == 1),
        }

        # ---------------- EL-02 dispatch branch without ownership ----------------
        wd = repro_tmp / "el02_branch" / "wd"
        wd.parent.mkdir(parents=True, exist_ok=True)
        prep = _prepare(script, wd, repro_tmp, "EXEC-PRE-EL02-BRANCH", "APPR-PRE-EL02-BRANCH")
        wres = _worker(script, ["--worker", "--mode", "el02_branch", "--workdir", str(wd),
                                "--repro-tmp", str(wd.parent), "--execution-id", "EXEC-PRE-EL02-BRANCH",
                                "--approval-id", "APPR-PRE-EL02-BRANCH"])
        parsed = wres.get("parsed") or {}
        results["EL-02"] = {
            "defect": "_execute_from_dispatch skips mark_dispatch when state != AUTHORIZED and still spawns a child (no ownership check)",
            "scenario": "execution already in DISPATCH_MARKED (ownership held by another); call v1.0.0 _execute_from_dispatch(skip_consume=True)",
            "out_status": (parsed.get("out") or {}).get("status"),
            "final_state": parsed.get("final_state"),
            "spawn_events": parsed.get("spawn_events"),
            "expected_if_fixed": "no child created; ownership not acquired -> immediate exit",
            "reproduced": bool((parsed.get("spawn_events") or 0) == 1),
        }

        # EL-02 concurrent resume observation (v1.0.0 behaviour sample)
        wd = repro_tmp / "el02_concurrent" / "wd"
        wd.parent.mkdir(parents=True, exist_ok=True)
        prep = _prepare(script, wd, repro_tmp, "EXEC-PRE-EL02-CONC", "APPR-PRE-EL02-CONC")
        _run(script, wd, repro_tmp, "EXEC-PRE-EL02-CONC", fault_point="BEFORE_APPROVAL_CONSUMPTION", now_kst=prep["eval_now_kst"])
        from concurrent.futures import ThreadPoolExecutor

        def _conc(_i):
            return _run(script, wd, repro_tmp, "EXEC-PRE-EL02-CONC", resume=True, now_kst=prep["eval_now_kst"])

        with ThreadPoolExecutor(max_workers=3) as pool:
            conc = list(pool.map(_conc, range(3)))
        cpost = _peek_ledger(wd, "EXEC-PRE-EL02-CONC")
        results["EL-02-CONCURRENT_RESUME_OBSERVATION"] = {
            "note": "v1.0.0 동시 재개 3프로세스 관측. 구조적 결함은 위 EL-02(소유권 없는 분기) 재현으로 확정. "
                    "동시 재개의 자식 ≤1 여부는 v1.0.0에 독립 관측 수단(spawn receipt)이 없어 원장 이벤트로만 확인.",
            "workers": [{"rc": c["returncode"], "ok": (c.get("parsed") or {}).get("worker_ok"),
                         "status": ((c.get("parsed") or {}).get("out") or {}).get("status"),
                         "error": (c.get("parsed") or {}).get("error"),
                         "stderr_tail": (c.get("stderr_tail") or "")[-160:]} for c in conc],
            "final_state": (cpost.get("row") or {}).get("state"),
            "ledger_spawn_events": cpost.get("spawn_events"),
            "consumptions": cpost.get("consumptions"),
        }

        # ---------------- EL-03 result tampered after capture ----------------
        wd = repro_tmp / "el03_tamper" / "wd"
        wd.parent.mkdir(parents=True, exist_ok=True)
        prep = _prepare(script, wd, repro_tmp, "EXEC-PRE-EL03-TAMP", "APPR-PRE-EL03-TAMP")
        _run(script, wd, repro_tmp, "EXEC-PRE-EL03-TAMP", fault_point="AFTER_RESULT_PERSISTED", now_kst=prep["eval_now_kst"])
        pre = _peek_ledger(wd, "EXEC-PRE-EL03-TAMP")
        ledger_res_sha = (pre.get("row") or {}).get("result_sha256")
        res_obj = json.loads((wd / "result.json").read_text(encoding="utf-8"))
        res_obj["observations"][0]["status"] = "FAIL"
        res_obj["verdict"] = "TAMPERED_STILL_PASS"
        (wd / "result.json").write_text(json.dumps(res_obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        tampered_sha = _sha(wd / "result.json")
        resumed = _run(script, wd, repro_tmp, "EXEC-PRE-EL03-TAMP", resume=True, now_kst=prep["eval_now_kst"])
        out = (resumed.get("parsed") or {}).get("out") or {}
        post = _peek_ledger(wd, "EXEC-PRE-EL03-TAMP")
        results["EL-03"] = {
            "defect": "RESULT_CAPTURED resume does not compare current result file sha with ledger result_sha256",
            "state_after_kill": (pre.get("row") or {}).get("state"),
            "ledger_result_sha256": ledger_res_sha,
            "tampered_file_sha256": tampered_sha,
            "sha_equal": ledger_res_sha == tampered_sha,
            "resume_status": out.get("status"),
            "resume_verdict": out.get("verdict"),
            "final_state": (post.get("row") or {}).get("state"),
            "spawn_count": post.get("spawn_events"),
            "expected_if_fixed": "BLOCKED on RESULT_INTEGRITY_MISMATCH (no completion promotion)",
            "reproduced": bool(ledger_res_sha and tampered_sha and ledger_res_sha != tampered_sha
                               and out.get("status") == "COMPLETED"
                               and (post.get("row") or {}).get("state") == "COMPLETED"),
        }

        # ---------------- EL-04 uncertain evidence bypass ----------------
        wd = repro_tmp / "el04_uncertain" / "wd"
        wd.parent.mkdir(parents=True, exist_ok=True)
        prep = _prepare(script, wd, repro_tmp, "EXEC-PRE-EL04-UNC", "APPR-PRE-EL04-UNC",
                        scenario="sleep_short", timeout_seconds=6.0)
        _run(script, wd, repro_tmp, "EXEC-PRE-EL04-UNC", fault_point="AFTER_CHILD_STARTED", now_kst=prep["eval_now_kst"])
        resumed = _run(script, wd, repro_tmp, "EXEC-PRE-EL04-UNC", resume=True)
        out = (resumed.get("parsed") or {}).get("out") or {}
        ev = json.loads((wd / "evidence.json").read_text(encoding="utf-8"))
        ev_val = ev.get("evidence_validation")
        # show validator rejects a tampered uncertain evidence, yet v1.0 recorded ok without calling it
        tampered_ev = copy.deepcopy(ev)
        tampered_ev["child"]["exit_code"] = 0
        tmp_ev_path = wd.parent / "el04_tampered_evidence.json"
        tmp_ev_path.write_text(json.dumps(tampered_ev, ensure_ascii=False), encoding="utf-8")
        import subprocess
        vr = subprocess.run([PY, "-I", "-B", "-S", str(V100_DIR / "ex07_evidence.py"), "--evidence", str(tmp_ev_path)],
                            shell=False, capture_output=True, timeout=60)
        try:
            vrep = json.loads((vr.stdout or b"").decode("utf-8"))
        except Exception:
            vrep = {}
        pipe_src_txt = (V100_DIR / "ex08_pipeline.py").read_text(encoding="utf-8")
        bypass_line = next((ln.strip() for ln in pipe_src_txt.splitlines()
                            if 'evidence_status != "EXECUTION_UNCERTAIN"' in ln or
                            ('{"ok": True, "issues": []}' in ln and 'evidence_status' in ln)), None)
        results["EL-04-UNCERTAIN_BYPASS"] = {
            "defect": "EXECUTION_UNCERTAIN evidence validation replaced by hardcoded {'ok': True}",
            "evidence_status": ev.get("evidence_status"),
            "evidence_validation_recorded": ev_val,
            "validation_has_rule_field": "rule" in (ev_val or {}),
            "pipeline_bypass_code_lines": [ln.strip() for ln in pipe_src_txt.splitlines()
                                           if '{"ok": True, "issues": []}' in ln or
                                           'else {"ok": True' in ln],
            "validator_on_tampered_exit_code_0": {"ok": vrep.get("ok"),
                                                  "issues": [i.get("code") for i in (vrep.get("issues") or [])][:5],
                                                  "note": "v1.0.0 validate_evidence 는 child_process_not_started 토큰이 있을 때만 null 규칙을 적용해 이 변조도 통과시킴(검증기 자체 결함 추가 관측)."},
            "expected_if_fixed": "dedicated uncertain rule invoked; tampered evidence rejected; ok only from validator",
            "reproduced": bool(ev_val == {"ok": True, "issues": []}
                               and "rule" not in (ev_val or {})
                               and bypass_line is not None),
        }

        # ---------------- EL-04 completion before evidence ----------------
        wd = repro_tmp / "el04_order" / "wd"
        wd.parent.mkdir(parents=True, exist_ok=True)
        prep = _prepare(script, wd, repro_tmp, "EXEC-PRE-EL04-ORDER", "APPR-PRE-EL04-ORDER")
        run = _run(script, wd, repro_tmp, "EXEC-PRE-EL04-ORDER", now_kst=prep["eval_now_kst"], patch_evidence_failure=True)
        post = _peek_ledger(wd, "EXEC-PRE-EL04-ORDER")
        parsed_run = run.get("parsed") or {}
        results["EL-04-COMPLETE_BEFORE_EVIDENCE"] = {
            "defect": "ledger.completed() is called before final snapshot and evidence generation",
            "scenario": "evidence generation raises OSError after ledger.complete()",
            "final_state_without_evidence": (post.get("row") or {}).get("state"),
            "evidence_file_exists": (wd / "evidence.json").is_file(),
            "worker_error": parsed_run.get("error"),
            "expected_if_fixed": "COMPLETED impossible without persisted + validated + SHA-recorded evidence",
            "reproduced": bool((post.get("row") or {}).get("state") == "COMPLETED"
                               and not (wd / "evidence.json").is_file()),
        }

        # ---------------- EL-05 fixed zeros (static) ----------------
        pats = [r'"write_outside_allowlist_violations"\s*:\s*0\b',
                r'"external_writes_outside_allowed_roots"\s*:\s*0\b',
                r'"automatic_retries"\s*:\s*0\b',
                r'"additional_charge_microusd"\s*:\s*0\b']
        hits = {}
        for fname in ("run_all_tests.py", "ex08_pipeline.py"):
            txt = (V100_DIR / fname).read_text(encoding="utf-8")
            for pat in pats:
                for m in re.finditer(pat, txt):
                    hits.setdefault(fname, []).append({"line": txt.count("\n", 0, m.start()) + 1, "pattern": pat})
        v100_res = json.loads((V100_DIR / "resource-usage.json").read_text(encoding="utf-8"))
        v100_ev = json.loads((V100_DIR / "evidence-sample-execution-uncertain.json").read_text(encoding="utf-8"))
        results["EL-05"] = {
            "defect": "external write 0 / retries 0 / charge 0 are literal constants, not observation-linked",
            "v100_literal_zero_hits": hits,
            "v100_resource_usage_fields": {k: v100_res.get(k) for k in
                                           ("automatic_retries", "additional_charge_microusd",
                                            "external_writes_outside_allowed_roots")},
            "v100_evidence_boundary_write_field": (v100_ev.get("boundary_observation") or {}).get("write_outside_allowlist_violations"),
            "expected_if_fixed": "policy_limit / observed_value / observation_method / coverage separated; unobserved=null",
            "reproduced": bool(hits and v100_res.get("external_writes_outside_allowed_roots") == 0
                               and v100_ev.get("boundary_observation", {}).get("write_outside_allowlist_violations") == 0),
        }

        # ---------------- EL-06 partial snapshot & recovery re-read ----------------
        wd = repro_tmp / "el06_partial" / "wd"
        wd.parent.mkdir(parents=True, exist_ok=True)
        prep = _prepare(script, wd, repro_tmp, "EXEC-PRE-EL06-PART", "APPR-PRE-EL06-PART")
        _run(script, wd, repro_tmp, "EXEC-PRE-EL06-PART", fault_point="AFTER_RESULT_PERSISTED", now_kst=prep["eval_now_kst"])
        res_obj = json.loads((wd / "result.json").read_text(encoding="utf-8"))
        sb_partial = res_obj.get("snapshot_before") or {}
        # compare partial (v1.0 result shape) against a full snapshot using v1.0 compare_snapshots
        sys.path.insert(0, str(V100_DIR)) if str(V100_DIR) not in sys.path else None
        spec2 = importlib.util.spec_from_file_location("v100_common_probe", str(V100_DIR / "iaas_exec_common.py"))
        VC2 = importlib.util.module_from_spec(spec2)
        spec2.loader.exec_module(VC2)
        full_after = VC2.frozen_baseline_snapshot()
        cmp_partial = VC2.compare_snapshots(sb_partial, full_after)
        # recovery re-read fallback scenario: AFTER_CHILD_STARTED -> resume uncertain; ledger has no snapshot columns
        wd2 = repro_tmp / "el06_reread" / "wd"
        wd2.parent.mkdir(parents=True, exist_ok=True)
        prep2 = _prepare(script, wd2, repro_tmp, "EXEC-PRE-EL06-REREAD", "APPR-PRE-EL06-REREAD",
                         scenario="sleep_short", timeout_seconds=6.0)
        _run(script, wd2, repro_tmp, "EXEC-PRE-EL06-REREAD", fault_point="AFTER_CHILD_STARTED", now_kst=prep2["eval_now_kst"])
        _run(script, wd2, repro_tmp, "EXEC-PRE-EL06-REREAD", resume=True)
        post2 = _peek_ledger(wd2, "EXEC-PRE-EL06-REREAD")
        ev2 = json.loads((wd2 / "evidence.json").read_text(encoding="utf-8"))
        fs2 = ev2.get("frozen_snapshot") or {}
        src_txt = (V100_DIR / "ex08_pipeline.py").read_text(encoding="utf-8")
        fallback_line = next((ln.strip() for ln in src_txt.splitlines()
                              if "snap_before = self.snapshot_before_cache or" in ln), None)
        results["EL-06"] = {
            "defect": "result stores only file_count+aggregate (partial); recovery without cache re-reads current state as 'before'",
            "result_snapshot_before_keys": sorted(sb_partial.keys()),
            "partial_vs_full_identical": cmp_partial.get("identical"),
            "partial_vs_full_added_count": len(cmp_partial.get("added") or []),
            "partial_vs_full_missing_count": len(cmp_partial.get("missing") or []),
            "ledger_columns_have_snapshot_before": "snapshot_before_sha256" in (post2.get("columns") or []),
            "fallback_code_line": fallback_line,
            "uncertain_evidence_frozen_snapshot": fs2,
            "expected_if_fixed": "pre-dispatch full snapshot (per-file list) persisted+sha-linked; restore only; unrestorable=UNCONFIRMED",
            "reproduced": bool(sorted(sb_partial.keys()) == ["aggregate_sha256", "file_count"]
                               and cmp_partial.get("identical") is False
                               and len(cmp_partial.get("added") or []) == 112
                               and "snapshot_before_sha256" not in (post2.get("columns") or [])
                               and fallback_line is not None),
        }

        # ---------------- EL-07 masking (verdict PASS with FAIL check; CPE->0; EX-03 BLOCK vs exit 0) ----------------
        wd = repro_tmp / "el07_mask" / "wd"
        wd.parent.mkdir(parents=True, exist_ok=True)
        prep = _prepare(script, wd, repro_tmp, "EXEC-PRE-EL07-MASK", "APPR-PRE-EL07-MASK")
        wmask = _worker(script, ["--worker", "--mode", "el07_mask", "--workdir", str(wd),
                                 "--repro-tmp", str(wd.parent), "--execution-id", "EXEC-PRE-EL07-MASK"])
        mask_parsed = wmask.get("parsed") or {}
        wd = repro_tmp / "el07_cpe" / "wd"
        wd.parent.mkdir(parents=True, exist_ok=True)
        prep = _prepare(script, wd, repro_tmp, "EXEC-PRE-EL07-CPE", "APPR-PRE-EL07-CPE")
        wcpe = _worker(script, ["--worker", "--mode", "el07_cpe", "--workdir", str(wd),
                                "--repro-tmp", str(wd.parent), "--execution-id", "EXEC-PRE-EL07-CPE"])
        cpe_parsed = wcpe.get("parsed") or {}
        ex09_v100 = json.loads((V100_DIR / "ex09-track-bc-bridge-results.json").read_text(encoding="utf-8"))
        s7 = [s for s in ex09_v100["track_c_r1_bridge"]["scenarios"] if s["case"] == "S7_NA_WITHOUT_REASON"][0]
        pipe_txt = (V100_DIR / "ex08_pipeline.py").read_text(encoding="utf-8")
        sup_txt = (V100_DIR / "ex06_supervisor.py").read_text(encoding="utf-8")
        results["EL-07"] = {
            "defect": "process success and audit PASS mixed; ChildProcessError -> exit 0; EX-03 BLOCK vs comparator exit 0 not combined",
            "verdict_with_failing_check": mask_parsed.get("verdict"),
            "observations_with_failing_check": mask_parsed.get("observations"),
            "supervisor_child_process_error_substitution": cpe_parsed,
            "supervisor_code_line": next((ln.strip() for ln in sup_txt.splitlines() if "except ChildProcessError" in ln), None),
            "v100_pipeline_has_final_trust_verdict": "final_trust_verdict" in pipe_txt,
            "v100_s7_comparator_exit_code": s7.get("comparator_exit_code"),
            "v100_s7_ex03_counts": s7.get("ex03_counts"),
            "v100_s7_scenario_passed": s7.get("passed"),
            "expected_if_fixed": "7 independent verdicts; no masking; UNKNOWN_TERMINATION; EX-03 BLOCK -> final != PASS",
            "reproduced": bool(mask_parsed.get("verdict") == "PASS"
                               and cpe_parsed.get("classification") == "NORMAL_EXIT_0"
                               and cpe_parsed.get("exit_code") == 0
                               and "final_trust_verdict" not in pipe_txt
                               and s7.get("comparator_exit_code") == 0
                               and (s7.get("ex03_counts") or {}).get("BLOCK") == 1),
        }

        # ---------------- EL-08 E2E --no-out & legacy deps (static, read-only) ----------------
        e2e_src = (DOWNLOADS / "iaas-offline-e2e-integration-01-v012" / "e2e_integration_tests.py").read_text(encoding="utf-8")
        lines = e2e_src.splitlines()
        idx = next((i for i, ln in enumerate(lines) if ln.strip() == "if args.no_out:"), None)
        block = "\n".join(lines[idx:idx + 12]) if idx is not None else ""
        printed_keys = re.findall(r'"([a-z_0-9]+)":', block)
        checks_is_count = bool(re.search(r'"checks":\s*summary\["total"\]', block))
        v100_ex10 = json.loads((V100_DIR / "ex10-next-real-execution-approval-draft.json").read_text(encoding="utf-8"))
        e2e_target = [c for c in v100_ex10["targets"] if c["candidate_id"] == "e2e"][0]
        v100_frozen = json.loads((V100_DIR / "frozen-baseline-112-sha256.json").read_text(encoding="utf-8"))
        v112_rels = [f["rel_to_downloads"] for f in v100_frozen["before"]["files"]]
        legacy_dirs = ["iaas-exec-adapter-v010", "iaas-mailbox-offline-v010",
                       "iaas-mailbox-offline-v011", "iaas-mailbox-offline-v012"]
        legacy_info = {}
        for d in legacy_dirs:
            root = DOWNLOADS / d
            files = sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()) if root.is_dir() else []
            legacy_info[d] = {"exists": root.is_dir(), "file_count": len(files),
                              "in_frozen_112": any(r.startswith(d + "/") for r in v112_rels)}
        adapter_ref_lines = [i + 1 for i, ln in enumerate((DOWNLOADS / "iaas-exec-adapter-v011" / "exec_adapter_tests.py").read_text(encoding="utf-8").splitlines())
                             if "iaas-exec-adapter-v010" in ln][:5]
        mailbox_ref_lines = [i + 1 for i, ln in enumerate((DOWNLOADS / "iaas-mailbox-offline-v013" / "mailbox_tests.py").read_text(encoding="utf-8").splitlines())
                             if "iaas-mailbox-offline-v01" in ln][:8]
        results["EL-08"] = {
            "defect": "E2E --no-out prints counts only (no 109 detail rows); legacy read deps outside frozen 112 not pinned",
            "v100_e2e_command_draft": e2e_target.get("command_draft"),
            "e2e_no_out_block_line": (idx + 1) if idx is not None else None,
            "e2e_no_out_printed_keys": printed_keys,
            "e2e_no_out_checks_is_count": checks_is_count,
            "e2e_no_out_has_checks_array": bool(re.search(r'"checks":\s*CHECKS', block)),
            "legacy_dependency_dirs": legacy_info,
            "adapter_v011_reference_lines": adapter_ref_lines,
            "mailbox_v013_reference_lines": mailbox_ref_lines,
            "expected_if_fixed": "detailed 109 result collection contract + legacy dependency pin inventory",
            "reproduced": bool(checks_is_count and "--no-out" in (e2e_target.get("command_draft") or [])
                               and all(v["exists"] and not v["in_frozen_112"] for v in legacy_info.values())
                               and adapter_ref_lines and mailbox_ref_lines),
        }

        results["meta"] = {
            "record_type": "IAAS_EXECUTION_LAYER_R1_PRE_FIX_EL_REPRO",
            "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
            "v100_dir": str(V100_DIR),
            "v100_source_files_sha256_before": v100_source_hashes,
            "v100_source_files_sha256_after": {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                               for p in sorted(V100_DIR.iterdir()) if p.is_file()},
            "method": ("v1.0.0 모듈을 원본 경로에서 읽기 전용 import(python3 -I -B -S, 바이트코드 쓰기 없음). "
                       "유일한 조정은 iaas_exec_common.TMP_ROOT 를 R1 전용 임시 루트로 메모리 내에서 리다이렉트한 것 "
                       "(v1.0.0의 옛 임시 루트는 타 트랙 공간이므로 쓰기 금지). v1.0.0 원본 파일 무수정."),
            "fixture_only": True,
            "independent_execution": False,
            "real_candidate_executed": False,
            "el_summary": {k: v.get("reproduced") for k, v in results.items() if isinstance(v, dict) and "reproduced" in v},
        }
        results["meta"]["v100_source_unchanged"] = (
            results["meta"]["v100_source_files_sha256_before"] == results["meta"]["v100_source_files_sha256_after"])

        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_bytes = (json.dumps(results, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        tmp_out = out_path.with_suffix(".tmp")
        # write through R1 common safe_write_bytes (path under R1 OUT_DIR)
        RC.safe_write_bytes(out_path, out_bytes)
        return results
    finally:
        shutil.rmtree(repro_tmp, ignore_errors=True)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="R1 pre-fix EL counterexample reproduction (read-only v1.0.0)")
    ap.add_argument("--worker", action="store_true")
    ap.add_argument("--mode", default=None)
    ap.add_argument("--workdir", default=None)
    ap.add_argument("--repro-tmp", default=None)
    ap.add_argument("--execution-id", default=None)
    ap.add_argument("--approval-id", default=None)
    ap.add_argument("--scenario", default="normal")
    ap.add_argument("--timeout-seconds", type=float, default=5.0)
    ap.add_argument("--ttl-minutes", type=int, default=60)
    ap.add_argument("--fault-point", default=None)
    ap.add_argument("--now-kst", default=None)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--patch-evidence-failure", action="store_true")
    ap.add_argument("--out", default=str(R1_DIR / "pre-fix-el-repro.json"))
    args = ap.parse_args(argv)
    if args.worker:
        if args.mode == "prepare":
            return worker_prepare(args)
        if args.mode == "run":
            return worker_run(args)
        if args.mode == "el02_branch":
            return worker_el02_branch(args)
        if args.mode == "el07_mask":
            return worker_el07_mask(args)
        if args.mode == "el07_cpe":
            return worker_el07_cpe(args)
        return 64
    res = reproduce(Path(args.out))
    print(json.dumps({"out": args.out, "el_summary": res["meta"]["el_summary"],
                      "v100_source_unchanged": res["meta"]["v100_source_unchanged"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
