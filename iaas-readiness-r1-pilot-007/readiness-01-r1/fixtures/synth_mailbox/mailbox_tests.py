#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Synthetic Durable Mailbox v0.13 stand-in fixture (130 checks) for READINESS-01-R1.

**NOT PRODUCT CODE.** Mirrors the frozen mailbox_tests.py structure the R1 wrapper depends on:
  HERE / TRACK_C(path constant) / DELIVERABLES(=HERE) / DEFAULT_RESULTS / DEFAULT_TRACE / MODULE_PATH,
  audit hook + classify_audit_writes (TRACK_C / DELIVERABLES / external),
  Z-04 re-read of DELIVERABLES/"e2e-demo-trace.json" (fixed name, NOT args.trace),
  SUITE-02 nested `[python, -I, -B, -S, <this file>, --inner-force-fail, --no-cleanup, --no-wipe, --results, <node>]`,
  T-05 audit classification, T-06 cleanup (TRACK_C removed, /tmp unchanged),
  final results readback + rewrite + exit 5 on integrity failure,
  130 checks: MB-001..MB-117 (CORE), MB-Z04 (E2E), MB-SUITE-01/02 (SUITE), MB-T01..MB-T10 (TEMP).

Fault injection via env `IAAS_SYNTH_FAULT` for negative tests only:
  nested_timeout / nested_old_path / no_trace_write / force_exit5 / extra_output / truncate_results.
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

GROUP_ORDER = ["CORE", "E2E", "SUITE", "TEMP"]
CHECKS: list[dict] = []
GUARD = None

_WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND
_AUDIT = {"events": [], "truncated": False, "max_events": 50000}
_AUDIT_INSTALLED = False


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
    global GUARD
    ap = argparse.ArgumentParser(description="IAAS synthetic mailbox fixture (NOT product)")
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

    # ---- CORE: MB-001..MB-117 ----
    for i in range(1, 118):
        def core(i=i):
            slot = f"core_slot_{i:03d}.dat"
            p = TRACK_C / slot
            p.write_bytes(f"synth-{i:03d}".encode())
            GUARD.sample()
            data = p.read_bytes()
            p.unlink()
            GUARD.sample()
            return {"slot": slot, "bytes": len(data), "roundtrip_ok": data == f"synth-{i:03d}".encode()}
        check(f"MB-{i:03d}", "CORE", f"synthetic mailbox core check {i:03d}", core)

    # ---- E2E demo + trace ----
    demo = {"summary": {"normal_session_ok": True, "counterexamples_all_expected_match": True, "fixture": True},
            "steps": [{"step": "submit", "ok": True}, {"step": "receive", "ok": True}]}
    trace = {"summary": demo["summary"], "steps": demo["steps"], "fixture": True}
    trace_path = Path(args.trace).resolve()
    if fault != "no_trace_write":
        with open(trace_path, "wb") as fh:
            fh.write(json.dumps(trace, ensure_ascii=False, indent=1).encode("utf-8"))
            fh.flush()
            os.fsync(fh.fileno())

    def z04():
        on_disk = json.loads((DELIVERABLES / "e2e-demo-trace.json").read_text(encoding="utf-8"))
        assert on_disk["summary"] == demo["summary"]
        assert on_disk["steps"] == demo["steps"]
        return {"trace_written_and_matches": True, "steps": len(demo["steps"]), "trace_path_resolved": str(on_disk.get("fixture"))}

    check("MB-Z04", "E2E", "e2e-demo-trace.json 기록 완전성·요약 일치(고정 재독해 경로)", z04)

    # ---- SUITE-02 nested inner-force-fail child ----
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
            [sys.executable, "-I", "-B", "-S", str(Path(__file__).resolve()), "--inner-force-fail",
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
        assert any(c["status"] == "FAIL" for c in child_res["checks"])
        return {"child_returncode": proc.returncode, "child_exit_code_field": child_res["exit_code"],
                "child_totals": child_res["totals"], "child_results_bytes": neg_bytes, "child_results_removed": True}

    check("MB-SUITE-02", "SUITE", "실패 주입 시 비정상 종료코드 1 실측", suite02)

    def suite01():
        total_chars = sum(len(json.dumps(c, ensure_ascii=False)) for c in CHECKS)
        assert all(c.get("truncated") is False for c in CHECKS)
        return {"checks_serialized": len(CHECKS), "truncated_items": 0, "serialized_chars": total_chars}

    check("MB-SUITE-01", "SUITE", "결과 직렬화 절단 0건", suite01)

    # ---- TEMP checks T-01..T-05 ----
    def t01():
        before = GUARD.metrics()["samples"]
        p = GUARD.create_slot_bytes("cap_probe.dat", b"x")
        assert p.exists()
        p.unlink()
        GUARD.sample()
        return {"samples_before": before, "samples_after": GUARD.metrics()["samples"], "slot_created_and_removed": True}

    check("MB-T01", "TEMP", "TempAreaGuard 슬롯 생성·샘플링", t01)

    def t02():
        try:
            GUARD.before_write("/tmp/iaas_trackc_escape_probe.txt", 1)
            raise AssertionError("outside write not blocked")
        except dm.MailboxError as e:
            assert e.code == "TEMP_PATH_OUTSIDE_ROOT"
            return {"code": e.code, "blocked_outside_writes": GUARD.blocked_outside_writes}

    check("MB-T02", "TEMP", "track_c 밖 쓰기 경로 거부", t02)

    def t03():
        m = GUARD.metrics()
        assert m["max_concurrent_files"] <= 11
        assert m["max_total_bytes"] <= 20_000_000
        return m

    check("MB-T03", "TEMP", "임시 자원 실측 상한 이내", t03)

    def t04():
        assert sorted(os.listdir("/tmp")) == []
        return {"tmp_entries": [], "tmp_entries_before": tmp_before}

    check("MB-T04", "TEMP", "/tmp 디렉터리 항목 0 확인", t04)

    def t05():
        cls = classify_audit_writes()
        assert cls["external_write_events"] == 0, cls["external_writes"]
        assert cls["audit_truncated"] is False
        track_prefix = str(TRACK_C.resolve()) + os.sep
        assert all(p.startswith(track_prefix) for p in cls["track_c_unique_paths"])
        assert cls["track_c_write_events"] > 0
        assert sorted(os.listdir("/tmp")) == []
        return cls

    check("MB-T05", "TEMP", "외부 임시 파일 생성 0건 (audit hook 쓰기 이벤트 전수 분류)", t05)

    # ---- cleanup (track_c 완전 삭제) + T-06 ----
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

        check("MB-T06", "TEMP", "종료 후 track_c 완전 삭제·/tmp 무변화 확인", t06)

    def t07():
        return {"resource_caps": {"file_hard_cap": dm.TEMP_FILE_HARD_CAP, "create_threshold": dm.TEMP_FILE_CREATE_THRESHOLD,
                                  "bytes_cap": dm.TEMP_BYTES_CAP}}

    check("MB-T07", "TEMP", "자원 상한 상수 기록", t07)

    def t08():
        assert trace_path == Path(args.trace).resolve()
        return {"trace_path": str(trace_path), "results_path": str(Path(args.results).resolve())}

    check("MB-T08", "TEMP", "결과·추적 경로 기록", t08)

    def t09():
        digest = dm.sha256_hex(MODULE_PATH.read_bytes())
        assert len(digest) == 64
        return {"module_sha256": digest, "module_bytes": MODULE_PATH.stat().st_size}

    check("MB-T09", "TEMP", "모듈 지문 기록", t09)

    def t10():
        assert all(c["truncated"] is False for c in CHECKS)
        return {"checked": len(CHECKS), "truncated_items": 0}

    check("MB-T10", "TEMP", "절단 항목 0", t10)

    order = {g: i for i, g in enumerate(GROUP_ORDER)}
    CHECKS.sort(key=lambda c: (order.get(c["group"], 99), c["id"]))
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
        "package": "IAAS-MB-OFFLINE-BUILD-01", "revision": "v0.13-offline-synth-fixture", "mode": "FULL",
        "exit_code": exit_code, "started_at_utc": started_at, "duration_ms": round((time.time() - t0) * 1000, 2),
        "python": sys.version.split()[0], "stdlib_only": True, "fixture": True,
        "disclaimer": "SYNTHETIC FIXTURE ONLY — NOT the product Mailbox v0.13.",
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
    print(f"checks={len(CHECKS)} PASS={totals['PASS']} FAIL={totals['FAIL']} exit_code={exit_code} "
          f"results_bytes={written} trace_bytes={(trace_path).stat().st_size if trace_path.exists() else 0} "
          f"final_integrity_ok={fi_ok} on_disk_checks={fi['on_disk_checks']}")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
