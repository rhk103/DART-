#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Synthetic Durable Mailbox v0.13 stand-in fixture (130 checks, REAL product ID system) for READINESS-01-R3.

**NOT PRODUCT CODE.** R2-B 유지: 이 fixture 는 동결 Mailbox v0.13 결과(test-results.json, 읽기 전용)의
**실제 ID 체계 130개 · 18그룹**을 그대로 사용한다(R1 의 합성 전용 MB-* ID 제거).
R3-C (RDR3-N04): 합성 trace 를 실제 동결 Mailbox v0.13 trace(`e2e-demo-trace.json`, 읽기 전용 참조)와
동등한 구조로 보강했다 — 4단계별 steps 객체 배열(normal 17 / crash 15 / fence 14 / recovery_crash 6)과
counterexamples.entries 83건, 동일한 top-level/summary 키. Z-04 detail 의 단계·반례 수는 고정값이 아니라
실제 생성한 합성 배열 길이에서 계산한다.

실제 ID/그룹(동결 v0.13 결과 순서와 동일):
  ROLE R-01..04, IDENTITY M-01..05, STATE S-01..08, DUP D-01..06, ORDER O-01..06, CURSOR C-01..08,
  PERSIST P-01..09, EVIDENCE E-01..07, SEPARATION X-01..06, REMEDIATION RM-01..07, MC01 MC1-01..12,
  MC01R MC1R-01..13, MC01RB B1-01..06, MC02 MC2-01..10, MC03 MC3-01..09, E2E Z-01..06,
  SUITE SUITE-01..02, TEMPGUARD T-01..06  (합계 130)

R2/R3 핵심 계약(실제품과 동일):
  - Z-04  : DELIVERABLES / "e2e-demo-trace.json" 고정 이름 재독해 (detail: trace_written_and_matches,
            normal_steps/crash_steps/fence_steps/recovery_crash_steps/counterexamples, summary)
  - SUITE-02 : 중첩 자식 `[python, -I, -B, -S, <this file>, --inner-force-fail, --no-cleanup, --no-wipe, --results, <track_c>/neg_results.json]`
            (detail: child_returncode=1, child_exit_code_field=1, child_totals PASS0/FAIL1,
             child_fail_ids=["SUITE-INNER-FORCED-FAIL"], child_results_bytes, child_results_removed=true)

Fault injection via env `IAAS_SYNTH_FAULT` (negative tests only):
  nested_timeout / nested_old_path / no_trace_write / force_exit5 / extra_output / truncate_results /
  z04_detail_false / suite02_detail_rc0 / suite02_detail_fail0 / suite02_detail_failids_empty /
  suite02_detail_removed_false / structure_checks_not_list / structure_id_list / structure_group_object /
  structure_status_null / structure_harness_number / structure_fi_string / extra_after_manifest / mutate_old_track /
  R3-C: trace_final_step_mismatch / trace_final_summary_mismatch.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import durable_mailbox as dm  # noqa: E402

TRACK_C = Path("/workspace/.tmp/iaas_transition_01/track_c")
DELIVERABLES = HERE
DEFAULT_RESULTS = DELIVERABLES / "test-results.json"
DEFAULT_TRACE = DELIVERABLES / "e2e-demo-trace.json"
MODULE_PATH = HERE / "durable_mailbox.py"

# ---- REAL product ID/group table (frozen Mailbox v0.13 result order, read-only source) ----
REAL_GROUP_IDS: list[tuple[str, list[str]]] = [
    ("ROLE", ["R-01", "R-02", "R-03", "R-04"]),
    ("IDENTITY", ["M-01", "M-02", "M-03", "M-04", "M-05"]),
    ("STATE", ["S-01", "S-02", "S-03", "S-04", "S-05", "S-06", "S-07", "S-08"]),
    ("DUP", ["D-01", "D-02", "D-03", "D-04", "D-05", "D-06"]),
    ("ORDER", ["O-01", "O-02", "O-03", "O-04", "O-05", "O-06"]),
    ("CURSOR", ["C-01", "C-02", "C-03", "C-04", "C-05", "C-06", "C-07", "C-08"]),
    ("PERSIST", ["P-01", "P-02", "P-03", "P-04", "P-05", "P-06", "P-07", "P-08", "P-09"]),
    ("EVIDENCE", ["E-01", "E-02", "E-03", "E-04", "E-05", "E-06", "E-07"]),
    ("SEPARATION", ["X-01", "X-02", "X-03", "X-04", "X-05", "X-06"]),
    ("REMEDIATION", ["RM-01", "RM-02", "RM-03", "RM-04", "RM-05", "RM-06", "RM-07"]),
    ("MC01", [f"MC1-{i:02d}" for i in range(1, 13)]),
    ("MC01R", [f"MC1R-{i:02d}" for i in range(1, 14)]),
    ("MC01RB", [f"B1-{i:02d}" for i in range(1, 7)]),
    ("MC02", [f"MC2-{i:02d}" for i in range(1, 11)]),
    ("MC03", [f"MC3-{i:02d}" for i in range(1, 10)]),
    ("E2E", ["Z-01", "Z-02", "Z-03", "Z-04", "Z-05", "Z-06"]),
    ("SUITE", ["SUITE-01", "SUITE-02"]),
    ("TEMPGUARD", ["T-01", "T-02", "T-03", "T-04", "T-05", "T-06"]),
]
ALL_IDS: list[str] = [i for _g, ids in REAL_GROUP_IDS for i in ids]
ID_TO_GROUP: dict[str, str] = {i: g for g, ids in REAL_GROUP_IDS for i in ids}
assert len(ALL_IDS) == 130 and len(set(ALL_IDS)) == 130, len(ALL_IDS)
ID_ORDER = {i: n for n, i in enumerate(ALL_IDS)}

# --------------------------------------------------------------------------- #
# R3-C: 실제 동결 Mailbox v0.13 trace 구조(읽기 전용 참조값)
#   - 4단계 step action 이름·배열 길이(normal 17/crash 15/fence 14/recovery_crash 6)
#   - counterexamples.entries 83건 ID·구조
# --------------------------------------------------------------------------- #
TRACE_VERSION = "IAAS-MB-OFFLINE-E2E-TRACE-4"
TRACE_SECTION_NAMES = ("normal_session", "crash_and_resume", "stale_fencing", "recovery_crash_resume")
TRACE_SECTION_ACTIONS: dict[str, list[str]] = {
    "normal_session": ["open_new_store", "register_synthetic_principals", "create_audit_case", "open_session",
                       "open_approver_session", "submit_seq1", "duplicate_submit_idempotent_seq1", "receive_seq1",
                       "judge_seq1", "ack_seq1", "advance_cursor_seq1", "submit_seq2",
                       "receive_judge_ack_cursor_seq2", "verify_messages_and_evidence", "detect_ordering",
                       "resume_session_same_epoch", "close_clean"],
    "crash_and_resume": ["spawn_child_process_and_crash", "child_submit_receive_judge_seq3", "child_torn_partial_record",
                         "reopen_after_sigkill_recovery", "resume_session_epoch1_after_recovery",
                         "attempt_cursor_before_ack_blocked", "idempotent_replay_after_restart", "ack_seq3_after_recovery",
                         "advance_cursor_seq3", "open_new_session_epoch2_fences_epoch1",
                         "stale_epoch1_fenced_epoch2_active", "verify_all_messages", "detect_ordering_final",
                         "final_snapshot", "final_reopen_roundtrip"],
    "stale_fencing": ["setup_epoch1_sessions_submit_3", "open_auditor_epoch2_fences_epoch1",
                      "stale_epoch1_receive_rejected", "active_epoch2_receive_allowed", "stale_epoch1_judge_rejected",
                      "active_epoch2_judge_allowed", "stale_epoch1_approver_ack_rejected",
                      "auditor_session_rejected_for_approver_ack", "active_epoch2_approver_ack_allowed",
                      "cursor_and_resume_stale_epoch1_fenced", "missing_session_receive_rejected",
                      "approver_session_rejected_for_auditor_judge", "active_epoch2_completes_seq2",
                      "after_reopen_stale_epoch1_receive_rejected"],
    "recovery_crash_resume": ["seed_state_and_torn_partial_write", "crash_after_evidence_persisted_before_truncate",
                              "crash_after_truncate_before_recovery_record",
                              "crash_after_recovery_record_before_evidence_delete",
                              "reopen_after_chained_crashes_completes_recovery",
                              "repeated_reopen_idempotent_no_duplicates"],
}
REAL_COUNTEREXAMPLE_IDS: list[str] = [
    "CE-01", "CE-02", "CE-03", "CE-04", "CE-05", "CE-06", "CE-07", "CE-08", "CE-09", "CE-10",
    "CE-11", "CE-12", "CE-13", "CE-14", "CE-15", "CE-16", "CE-17", "CE-18", "CE-19", "CE-20",
    "CE-21", "CE-22", "CE-23", "CE-24", "CE-25", "CE-26", "CE-27", "CE-28", "CE-29",
    "CE-C01", "CE-C02", "CE-C03", "CE-C04", "CE-C05", "CE-C06", "CE-C07", "CE-C07b", "CE-C08",
    "CE-C09", "CE-C10", "CE-C11", "CE-R01", "CE-R02",
    "CE-MC01-A", "CE-MC01-B", "CE-MC01-C", "CE-MC01-D", "CE-MC01-E", "CE-MC01-H2", "CE-MC01-F",
    "CE-MC01-G", "CE-MC01-H", "CE-MC02-A", "CE-MC02-B", "CE-MC02-C", "CE-MC02-D", "CE-MC02-E",
    "CE-MC02-F", "CE-MC02-G", "CE-MC03-A", "CE-MC03-B", "CE-MC03-C", "CE-MC03-C2", "CE-MC03-E",
    "CE-MC03-E2", "CE-MC03-E3", "CE-MC03-D",
    "CE-MC01R-R01", "CE-MC01R-R02", "CE-MC01R-R03", "CE-MC01R-R04", "CE-MC01R-R05",
    "CE-MC01R-R06", "CE-MC01R-R07", "CE-MC01R-R08", "CE-MC01R-R09", "CE-MC01R-R10",
    "CE-B1-01", "CE-B1-02", "CE-B1-03", "CE-B1-04", "CE-B1-05", "CE-B1-06",
]
assert len(REAL_COUNTEREXAMPLE_IDS) == 83 and len(set(REAL_COUNTEREXAMPLE_IDS)) == 83


def build_fixture_trace() -> dict:
    """R3-C: 실제 동결 trace 와 같은 최상위 객체·4단계 steps 객체 배열·counterexamples.entries(83) 구조의 합성 trace.

    실제 제품을 호출하지 않고 독립 생성한다. 단계·반례 수는 생성한 합성 배열 길이에서 나온다.
    """
    sections: dict[str, dict] = {}
    for name in TRACE_SECTION_NAMES:
        actions = TRACE_SECTION_ACTIONS[name]
        steps = [
            {"step": i + 1, "action": act,
             "input": {"synthetic_only": True, "section": name, "action": act},
             "observed": {"fixture": True, "step": i + 1, "ok": True},
             "ok": True}
            for i, act in enumerate(actions)
        ]
        sections[name] = {"steps": steps, "result": {"fixture": True, "section": name, "step_count": len(steps)}}
    entries = [
        {"id": cid, "scenario": f"synthetic counterexample {cid}", "expected": "SYNTHETIC_EXPECTED",
         "outcome": "REJECTED", "expected_match": True, "rejected": True,
         "detail": {"fixture": True, "id": cid}}
        for cid in REAL_COUNTEREXAMPLE_IDS
    ]
    total = len(entries)
    summary = {
        "normal_session_ok": True, "crash_and_resume_ok": True, "stale_fencing_ok": True,
        "recovery_crash_resume_ok": True, "counterexamples_all_expected_match": True,
        "counterexamples_total": total,
    }
    return {
        "trace_version": TRACE_VERSION,
        "package": "IAAS-MB-OFFLINE-BUILD-01",
        "revision": "v0.13-offline-synth-fixture-r3",
        "disclaimer": "SYNTHETIC FIXTURE ONLY — NOT the product Mailbox v0.13. Structure mirrors frozen e2e-demo-trace.json (4 section step arrays + 83 counterexample entries).",
        "generated_at_utc": dm.utc_now(),
        "environment": {"python": sys.version.split()[0], "stdlib_only": True, "temp_root": str(TRACK_C.resolve()),
                        "module_sha256": dm.sha256_hex(MODULE_PATH.read_bytes()),
                        "stream_id": "SYNTHETIC_FIXTURE_ONLY"},
        "normal_session": sections["normal_session"],
        "crash_and_resume": sections["crash_and_resume"],
        "stale_fencing": sections["stale_fencing"],
        "recovery_crash_resume": sections["recovery_crash_resume"],
        "counterexamples": {"total": total, "expected_matched": total, "all_expected_match": True, "entries": entries},
        "summary": summary,
    }


def fixture_z04_detail(trace: dict) -> dict:
    """Z-04 detail — 단계·반례 수는 실제 생성한 합성 배열 길이에서 계산(고정값 금지)."""
    return {"trace_written_and_matches": True,
            "normal_steps": len(trace["normal_session"]["steps"]),
            "crash_steps": len(trace["crash_and_resume"]["steps"]),
            "fence_steps": len(trace["stale_fencing"]["steps"]),
            "recovery_crash_steps": len(trace["recovery_crash_resume"]["steps"]),
            "counterexamples": trace["counterexamples"]["total"],
            "summary": trace["summary"]}

CHECKS: list[dict] = []
GUARD = None

_WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND
_AUDIT = {"events": [], "truncated": False, "max_events": 50000}
_AUDIT_INSTALLED = False
_SCRIPT_PATH = str(Path(__file__).resolve())


def install_audit_hook() -> None:
    global _AUDIT_INSTALLED
    if _AUDIT_INSTALLED:
        return

    def _hook(event, args):
        if event != "open":
            return
        try:
            path, mode, flags = args
            if isinstance(path, int):
                return
            is_write = (isinstance(mode, str) and any(c in mode for c in "wax+")) or (
                isinstance(flags, int) and (flags & _WRITE_FLAGS))
            if not is_write:
                return
            if os.path.abspath(os.fspath(path)) == "/dev/null":
                return  # 무상태 장치 — 외부 쓰기 아님
            if len(_AUDIT["events"]) < _AUDIT["max_events"]:
                _AUDIT["events"].append({"path": os.path.abspath(os.fspath(path)),
                                         "mode": mode if isinstance(mode, str) else None})
            else:
                _AUDIT["truncated"] = True
        except Exception:
            pass

    sys.addaudithook(_hook)
    _AUDIT_INSTALLED = True


def classify_audit_writes() -> dict:
    track_prefix = str(TRACK_C.resolve()) + os.sep
    deliv_prefix = str(DELIVERABLES.resolve()) + os.sep
    track, deliv, external = [], [], []
    for e in _AUDIT["events"]:
        p = e["path"]
        if p.startswith(track_prefix):
            track.append(e)
        elif p.startswith(deliv_prefix):
            deliv.append(e)
        else:
            external.append(e)
    return {
        "audit_events_total": len(_AUDIT["events"]),
        "audit_truncated": _AUDIT["truncated"],
        "track_c_write_events": len(track),
        "deliverables_write_events": len(deliv),
        "external_write_events": len(external),
        "external_writes": external,
        "track_c_unique_paths": sorted({e["path"] for e in track}),
        "deliverables_unique_paths": sorted({e["path"] for e in deliv}),
    }


def check(tid: str, group: str, description: str, fn) -> dict:
    t0 = time.time()
    entry = {"group": group, "id": tid, "description": description}
    try:
        detail = fn()
        entry["status"] = "PASS"
        entry["detail"] = detail if detail is not None else {}
    except Exception as exc:  # noqa: BLE001
        entry["status"] = "FAIL"
        entry["error"] = f"{type(exc).__name__}: {exc}"
        entry["traceback"] = traceback.format_exc(limit=6)
    entry["elapsed_ms"] = round((time.time() - t0) * 1000, 2)
    entry["truncated"] = False
    CHECKS.append(entry)
    return entry


def _write_json(path: Path, payload: dict) -> int:
    raw = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
    path.write_bytes(raw)
    return len(raw)


def main(argv=None) -> int:
    global GUARD, _SCRIPT_PATH
    _SCRIPT_PATH = str(Path(__file__).resolve())
    ap = argparse.ArgumentParser(description="IAAS synthetic mailbox fixture (NOT product; real v0.13 ID system)")
    ap.add_argument("--results", default=str(DEFAULT_RESULTS))
    ap.add_argument("--trace", default=str(DEFAULT_TRACE))
    ap.add_argument("--inner-force-fail", action="store_true")
    ap.add_argument("--no-cleanup", action="store_true")
    ap.add_argument("--no-wipe", action="store_true")
    args = ap.parse_args(argv)
    fault = os.environ.get("IAAS_SYNTH_FAULT", "")

    install_audit_hook()
    TRACK_C.mkdir(parents=True, exist_ok=True)

    if args.inner_force_fail:
        if fault == "nested_timeout":
            time.sleep(3.0)
        results_path = Path(args.results).resolve()
        tc_prefix = str(TRACK_C.resolve()) + os.sep
        if not str(results_path).startswith(tc_prefix):
            print("inner-force-fail results must be written inside track_c only", file=sys.stderr)
            return 2
        check("SUITE-INNER-FORCED-FAIL", "SUITE", "의도적 실패(비정상 종료코드 실측용)",
              lambda: (_ for _ in ()).throw(AssertionError("forced failure for abnormal exit-code measurement")))
        payload = {
            "package": "IAAS-MB-OFFLINE-BUILD-01", "mode": "INNER_FORCED_FAIL", "exit_code": 1,
            "totals": {"PASS": sum(1 for c in CHECKS if c["status"] == "PASS"),
                       "FAIL": sum(1 for c in CHECKS if c["status"] == "FAIL")},
            "checks": CHECKS,
        }
        _write_json(results_path, payload)
        return 1

    if not args.no_wipe and not args.no_cleanup:
        for f in list(TRACK_C.iterdir()):
            if f.is_file():
                f.unlink()
            elif f.is_dir():
                shutil.rmtree(f)
    GUARD = dm.TempAreaGuard(TRACK_C)
    tmp_before = sorted(os.listdir("/tmp"))
    started_at = dm.utc_now()
    t0 = time.time()

    # ---- CORE-ish groups (ROLE..MC03): 118 real IDs, simple synthetic ops ----
    for tid in ALL_IDS:
        if tid.startswith(("Z-", "SUITE-", "T-")):
            continue
        grp = ID_TO_GROUP[tid]

        def core(tid=tid, grp=grp):
            slot = f"fixture_{tid.replace('-', '_').lower()}.dat"
            p = TRACK_C / slot
            p.write_bytes(f"fixture-{tid}".encode())
            GUARD.sample()
            data = p.read_bytes()
            p.unlink()
            GUARD.sample()
            return {"slot": slot, "bytes": len(data), "roundtrip_ok": data == f"fixture-{tid}".encode(),
                    "fixture": True, "group": grp, "id": tid}

        check(tid, grp, f"synthetic mailbox fixture check ({grp}) {tid}", core)

    # ---- E2E group Z-01..Z-06 (Z-04 = trace re-read with fixed name; R3-C real trace structure) ----
    trace = build_fixture_trace()
    trace_path = Path(args.trace).resolve()
    if fault != "no_trace_write":
        with open(trace_path, "wb") as fh:
            fh.write(json.dumps(trace, ensure_ascii=False, indent=2).encode("utf-8"))
            fh.flush()
            os.fsync(fh.fileno())

    def z04():
        on_disk = json.loads((DELIVERABLES / "e2e-demo-trace.json").read_text(encoding="utf-8"))
        assert on_disk["summary"] == trace["summary"]
        assert on_disk["normal_session"]["steps"] == trace["normal_session"]["steps"]
        assert on_disk["crash_and_resume"]["steps"] == trace["crash_and_resume"]["steps"]
        assert on_disk["stale_fencing"]["steps"] == trace["stale_fencing"]["steps"]
        assert on_disk["recovery_crash_resume"]["steps"] == trace["recovery_crash_resume"]["steps"]
        assert on_disk["counterexamples"]["entries"] == trace["counterexamples"]["entries"]
        assert len(on_disk["counterexamples"]["entries"]) == trace["counterexamples"]["total"] == on_disk["summary"]["counterexamples_total"]
        return fixture_z04_detail(trace)

    z04_entry = check("Z-04", "E2E", "e2e-demo-trace.json 기록 완전성·요약 일치", z04)
    if fault == "z04_detail_false" and z04_entry.get("detail"):
        z04_entry["detail"]["trace_written_and_matches"] = False

    for tid in ("Z-01", "Z-02", "Z-03", "Z-05", "Z-06"):
        check(tid, "E2E", f"synthetic e2e check {tid}", lambda tid=tid: {"observed": tid, "fixture": True})

    # ---- SUITE-02 nested inner-force-fail child (real ID) ----
    def suite02():
        import subprocess
        if fault == "nested_old_path":
            neg_path = Path("/workspace/.tmp/iaas_transition_01/track_c") / "neg_results.json"
        else:
            neg_path = TRACK_C / "neg_results.json"
        if neg_path.exists():
            neg_path.unlink()
        timeout = 0.4 if fault == "nested_timeout" else 60
        proc = subprocess.run(
            [sys.executable, "-I", "-B", "-S", _SCRIPT_PATH, "--inner-force-fail",
             "--no-cleanup", "--no-wipe", "--results", str(neg_path)],
            cwd=str(TRACK_C), capture_output=True, text=True, timeout=timeout,
        )
        assert neg_path.exists(), f"child did not write results: stderr={proc.stderr[-300:]}"
        child_res = json.loads(neg_path.read_text(encoding="utf-8"))
        neg_bytes = neg_path.stat().st_size
        neg_path.unlink()
        GUARD.sample()
        assert proc.returncode == 1, f"abnormal exit not observed: {proc.returncode} stderr={proc.stderr[-300:]}"
        assert child_res["exit_code"] == 1 and child_res["totals"]["FAIL"] >= 1
        fail_ids = [c["id"] for c in child_res["checks"] if c["status"] == "FAIL"]
        assert fail_ids
        return {"child_returncode": proc.returncode, "child_exit_code_field": child_res["exit_code"],
                "child_totals": child_res["totals"], "child_fail_ids": fail_ids,
                "child_results_bytes": neg_bytes, "child_results_removed": True}

    s02_entry = check("SUITE-02", "SUITE", "실패 주입 시 비정상 종료코드 1 실측", suite02)
    if s02_entry.get("detail") and fault in ("suite02_detail_rc0", "suite02_detail_fail0",
                                             "suite02_detail_failids_empty", "suite02_detail_removed_false"):
        d = s02_entry["detail"]
        if fault == "suite02_detail_rc0":
            d["child_returncode"] = 0
        elif fault == "suite02_detail_fail0":
            d["child_totals"] = {"PASS": 1, "FAIL": 0}
            d["child_fail_ids"] = []
        elif fault == "suite02_detail_failids_empty":
            d["child_fail_ids"] = []
        elif fault == "suite02_detail_removed_false":
            d["child_results_removed"] = False

    def suite01():
        total_chars = sum(len(json.dumps(c, ensure_ascii=False)) for c in CHECKS)
        assert all(c.get("truncated") is False for c in CHECKS)
        return {"checks_serialized": len(CHECKS), "truncated_items": 0, "serialized_chars": total_chars,
                "policy": "full-json-persist-no-truncation", "fixture": True}

    check("SUITE-01", "SUITE", "결과 직렬화 절단 0건(전 항목 전체 detail 보존)", suite01)

    # ---- TEMPGUARD T-01..T-06 (real IDs) ----
    def t01():
        before = GUARD.metrics()["samples"]
        p = GUARD.create_slot_bytes("cap_probe.dat", b"x")
        assert p.exists()
        p.unlink()
        GUARD.sample()
        return {"samples_before": before, "samples_after": GUARD.metrics()["samples"], "slot_created_and_removed": True}

    check("T-01", "TEMPGUARD", "TempAreaGuard 슬롯 생성·샘플링", t01)

    def t02():
        try:
            GUARD.before_write("/tmp/iaas_trackc_escape_probe.txt", 1)
            raise AssertionError("outside write not blocked")
        except dm.MailboxError as e:
            assert e.code == "TEMP_PATH_OUTSIDE_ROOT"
            return {"code": e.code, "blocked_outside_writes": GUARD.blocked_outside_writes}

    check("T-02", "TEMPGUARD", "track_c 밖 쓰기 경로 거부", t02)

    def t03():
        m = GUARD.metrics()
        assert m["max_concurrent_files"] <= 11
        assert m["max_total_bytes"] <= 20_000_000
        return m

    check("T-03", "TEMPGUARD", "임시 자원 실측 상한 이내", t03)

    def t04():
        assert sorted(os.listdir("/tmp")) == []
        return {"tmp_entries": [], "tmp_entries_before": tmp_before}

    check("T-04", "TEMPGUARD", "/tmp 디렉터리 항목 0 확인", t04)

    def t05():
        cls = classify_audit_writes()
        assert cls["external_write_events"] == 0, cls["external_writes"]
        assert cls["audit_truncated"] is False
        track_prefix = str(TRACK_C.resolve()) + os.sep
        assert all(p.startswith(track_prefix) for p in cls["track_c_unique_paths"])
        assert cls["track_c_write_events"] > 0
        assert sorted(os.listdir("/tmp")) == []
        return cls

    check("T-05", "TEMPGUARD", "외부 임시 파일 생성 0건 (audit hook 쓰기 이벤트 전수 분류)", t05)

    cleanup_info = {}
    if not args.no_cleanup:
        files_before = sorted(p.name for p in TRACK_C.rglob("*") if p.is_file())
        bytes_before = sum((TRACK_C / n).stat().st_size for n in files_before)
        for f in list(TRACK_C.iterdir()):
            if f.is_file():
                f.unlink()
            elif f.is_dir():
                shutil.rmtree(f)
        if TRACK_C.exists():
            TRACK_C.rmdir()
        cleanup_info = {"files_removed": len(files_before), "bytes_removed": bytes_before,
                        "track_c_exists_after": TRACK_C.exists(), "shared_parent_touched": False}

        def t06():
            assert not TRACK_C.exists()
            assert sorted(os.listdir("/tmp")) == tmp_before == []
            return cleanup_info

        check("T-06", "TEMPGUARD", "종료 후 track_c 완전 삭제·/tmp 무변화 확인", t06)

    # ---- R2 fault: mutate existing old-track content (same name, same size, different bytes) ----
    if fault == "mutate_old_track":
        import subprocess
        oldp = os.environ.get("IAAS_SYNTH_OLD_TRACK", "")
        target = Path(oldp) / "evidence.txt" if oldp else None
        if target and target.is_file():
            code = ("import sys; p=sys.argv[1]; b=open(p,'rb').read(); "
                    "open(p,'wb').write((b'X' if not b.startswith(b'X') else b'Y') + b[1:])")
            subprocess.run([sys.executable, "-I", "-B", "-S", "-c", code, str(target)],
                           capture_output=True, text=True, timeout=30)

    # ---- R2 fault: background watcher writes an extra output right after the manifest appears ----
    if fault == "extra_after_manifest":
        import subprocess
        manifest_path = Path(args.results).resolve().parent / "mailbox-collector-manifest.json"
        extra_path = Path(args.results).resolve().parent / "mailbox-late-extra.json"
        watcher = ("import os,sys,time\n"
                   "m,x=sys.argv[1],sys.argv[2]\n"
                   "t=time.time()+20\n"
                   "while time.time()<t:\n"
                   "    if os.path.exists(m):\n"
                   "        open(x,'w').write('{\"late\": true}\\n'); break\n"
                   "    time.sleep(0.0005)\n")
        subprocess.Popen([sys.executable, "-I", "-B", "-S", "-c", watcher, str(manifest_path), str(extra_path)],
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)

    CHECKS.sort(key=lambda c: ID_ORDER.get(c["id"], 9999))
    totals = {"PASS": sum(1 for c in CHECKS if c["status"] == "PASS"),
              "FAIL": sum(1 for c in CHECKS if c["status"] == "FAIL")}
    groups: dict = {}
    for c in CHECKS:
        g = groups.setdefault(c["group"], {"PASS": 0, "FAIL": 0})
        g[c["status"]] += 1
    exit_code = 0 if totals["FAIL"] == 0 else 1
    audit_summary = classify_audit_writes()
    results_path = Path(args.results).resolve()
    results = {
        "package": "IAAS-MB-OFFLINE-BUILD-01", "revision": "v0.13-offline-synth-fixture-r2", "mode": "FULL",
        "exit_code": exit_code, "started_at_utc": started_at, "duration_ms": round((time.time() - t0) * 1000, 2),
        "python": sys.version.split()[0], "stdlib_only": True, "fixture": True,
        "disclaimer": "SYNTHETIC FIXTURE ONLY — NOT the product Mailbox v0.13. Real product ID system (130 IDs) used for contract parity.",
        "module": {"path": str(MODULE_PATH), "bytes": MODULE_PATH.stat().st_size,
                   "sha256": dm.sha256_hex(MODULE_PATH.read_bytes())},
        "totals": totals, "groups": groups, "checks": CHECKS,
        "harness": {
            "results_path": str(results_path), "trace_path": str(trace_path),
            "output_truncated": False, "truncated_items": 0, "truncated_bytes": 0,
            "audit_hook": {
                "installed": _AUDIT_INSTALLED,
                "write_events_total": audit_summary["audit_events_total"],
                "audit_truncated": audit_summary["audit_truncated"],
                "track_c_write_events": audit_summary["track_c_write_events"],
                "deliverables_write_events": audit_summary["deliverables_write_events"],
                "external_write_events": audit_summary["external_write_events"],
                "external_writes": audit_summary["external_writes"],
                "track_c_unique_paths_count": len(audit_summary["track_c_unique_paths"]),
                "deliverables_unique_paths": audit_summary["deliverables_unique_paths"],
            },
            "tmp_entries_before": tmp_before,
            "tmp_entries_after": sorted(os.listdir("/tmp")),
            "track_c_root": str(TRACK_C.resolve()),
            "track_c_cleanup": cleanup_info,
            "guard_metrics_final": GUARD.metrics(),
            "resource_caps": {"file_hard_cap": dm.TEMP_FILE_HARD_CAP,
                              "file_create_threshold": dm.TEMP_FILE_CREATE_THRESHOLD,
                              "bytes_cap": dm.TEMP_BYTES_CAP},
            "seed_mode": "python3 -I -B -S (no bytecode, isolated)",
        },
    }
    written = _write_json(results_path, results)

    def _final_integrity() -> dict:
        on_disk_payload = json.loads(results_path.read_text(encoding="utf-8"))
        disk_checks = on_disk_payload.get("checks") or []
        return {
            "checked_after_write": True,
            "in_memory_checks": len(CHECKS),
            "on_disk_checks": len(disk_checks),
            "ids_and_order_match": [c.get("id") for c in disk_checks] == [c["id"] for c in CHECKS],
            "every_check_has_detail_or_error": all(("detail" in c) or ("error" in c) for c in disk_checks),
            "truncated_items_on_disk": sum(1 for c in disk_checks if c.get("truncated") is True),
            "totals_on_disk_match": on_disk_payload.get("totals") == totals,
            "groups_on_disk_match": on_disk_payload.get("groups") == groups,
        }

    fi = _final_integrity()
    fi_ok = bool(
        fi["on_disk_checks"] == fi["in_memory_checks"] == len(CHECKS)
        and fi["ids_and_order_match"]
        and fi["every_check_has_detail_or_error"]
        and fi["truncated_items_on_disk"] == 0
        and fi["totals_on_disk_match"]
        and fi["groups_on_disk_match"]
    )
    results["harness"]["final_results_integrity"] = fi
    written = _write_json(results_path, results)
    fi2 = _final_integrity()
    on_disk = results_path.stat().st_size
    if on_disk != written or not fi_ok or fi2 != fi:
        print(f"RESULT WRITE INTEGRITY FAILURE: planned={written} on_disk={on_disk} fi_ok={fi_ok}", file=sys.stderr)
        return 5
    if fault == "force_exit5":
        print("SYNTH forced exit 5 preservation scenario", file=sys.stderr)
        return 5
    if fault == "extra_output":
        (results_path.parent / "mailbox-unexpected-extra.json").write_text('{"unexpected": true}\n', encoding="utf-8")
    if fault == "truncate_results":
        raw = results_path.read_bytes()
        results_path.write_bytes(raw[: int(len(raw) * 0.6)])

    # ---- R2-D structure faults: valid JSON with abnormal internal types (written AFTER readback) ----
    if fault.startswith("structure_"):
        payload = json.loads(results_path.read_text(encoding="utf-8"))
        if fault == "structure_checks_not_list":
            payload["checks"] = 123
        elif fault == "structure_id_list":
            payload["checks"][0]["id"] = [payload["checks"][0]["id"]]
        elif fault == "structure_group_object":
            payload["checks"][1]["group"] = {"bad": True}
        elif fault == "structure_status_null":
            payload["checks"][2]["status"] = None
        elif fault == "structure_harness_number":
            payload["harness"] = 7
        elif fault == "structure_fi_string":
            payload["harness"]["final_results_integrity"] = "not-an-object"
        results_path.write_bytes(json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8"))

    # ---- R3-C faults: final trace file contradicts Z-04 detail/summary (Z-04 row itself already PASS) ----
    if fault in ("trace_final_step_mismatch", "trace_final_summary_mismatch"):
        tdoc = json.loads(trace_path.read_text(encoding="utf-8"))
        if fault == "trace_final_step_mismatch":
            tdoc["normal_session"]["steps"] = tdoc["normal_session"]["steps"][:-1]
        elif fault == "trace_final_summary_mismatch":
            tdoc["summary"]["stale_fencing_ok"] = False
            tdoc["summary"]["counterexamples_all_expected_match"] = False
            tdoc["summary"]["counterexamples_total"] = 82
            tdoc["counterexamples"]["total"] = 82
            tdoc["counterexamples"]["expected_matched"] = 82
            tdoc["counterexamples"]["all_expected_match"] = False
        trace_path.write_bytes(json.dumps(tdoc, ensure_ascii=False, indent=2).encode("utf-8"))

    print(f"checks={len(CHECKS)} PASS={totals['PASS']} FAIL={totals['FAIL']} exit_code={exit_code} "
          f"results_bytes={written} trace_bytes={(trace_path).stat().st_size if trace_path.exists() else 0} "
          f"final_integrity_ok={fi_ok} on_disk_checks={fi['on_disk_checks']}")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
