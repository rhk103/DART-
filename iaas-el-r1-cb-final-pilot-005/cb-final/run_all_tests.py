#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS-EXECUTION-LAYER-INTEGRATED-R1 — full machine test runner.

Runs EX-01..EX-10 (v1.0.0 regression purposes/expectations preserved) PLUS the
new R1 compound counterexample harness (r1_compound_harness), under
python3 -I -B -S, captures stdout/stderr in memory, writes only to the
approved R1 temp root during tests and to this deliverables folder at the end.
Tracks peak temp usage with a sampler thread, snapshots the protected 142
files (112 frozen baseline + 30 original v1.0.0 layer files) before/after and
cleans the temp root to 0.
"""

from __future__ import annotations

import json
import shutil
import sys
import threading
import time
import traceback
from datetime import timedelta
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import iaas_exec_common as C  # noqa: E402
import ex01_approval_contract as EX01  # noqa: E402
import ex02_baseline_authorization as EX02  # noqa: E402
import ex03_additional_registry as EX03  # noqa: E402
import ex04_execution_ledger as EX04  # noqa: E402
import ex05_boundary_check as EX05  # noqa: E402
import ex07_evidence as EX07  # noqa: E402
import ex08_fault_harness as EX08H  # noqa: E402
import ex09_track_bc_bridge as EX09  # noqa: E402
import ex10_approval_package as EX10  # noqa: E402
import r1_compound_harness as R1  # noqa: E402
import elr1_remed_harness as REMED  # noqa: E402
import trust_closure_harness as TC  # noqa: E402
import consumer_boundary_harness as CB  # noqa: E402
import cb_final_harness as FCB  # noqa: E402
import frozen_310_snapshot as F310  # noqa: E402


class ResourceSampler(threading.Thread):
    def __init__(self) -> None:
        super().__init__(daemon=True)
        self._stop_event = threading.Event()
        self.peak_files = 0
        self.peak_bytes = 0
        self._baseline_files = 0
        self._baseline_bytes = 0
        self._had_baseline = False
        self.samples = 0

    def run(self) -> None:
        while not self._stop_event.is_set():
            u = C.temp_usage()
            if not self._had_baseline:
                self._baseline_files, self._baseline_bytes = u["files"], u["bytes"]
                self._had_baseline = True
            delta_files = max(0, u["files"] - self._baseline_files) if self._baseline_files else u["files"]
            delta_bytes = max(0, u["bytes"] - self._baseline_bytes) if self._baseline_bytes else u["bytes"]
            self.peak_files = max(self.peak_files, delta_files)
            self.peak_bytes = max(self.peak_bytes, delta_bytes)
            self.samples += 1
            time.sleep(0.005)

    def stop(self) -> None:
        self._stop_event.set()


def test_record(tid: str, group: str, passed: bool, detail: Any = None) -> dict[str, Any]:
    return {"id": tid, "group": group, "passed": bool(passed), "detail": detail}


def write_json_temp(path: Path, obj: Any) -> Path:
    return C.safe_write_json(path, obj)


def main() -> int:
    started = time.monotonic()
    tests: list[dict[str, Any]] = []
    raw_logs: dict[str, Any] = {}

    # keep the frozen-265 --before snapshot (written before any consumer-boundary write) across the run
    before_preserve = C.TMP_ROOT / "frozen_310_before.json"
    base_files, base_bytes = C.temp_usage()["files"], C.temp_usage()["bytes"]
    if base_files:
        for entry in list(C.TMP_ROOT.iterdir()):
            if entry.name == "frozen_310_before.json":
                continue
            if entry.is_dir() and not entry.is_symlink():
                shutil.rmtree(entry, ignore_errors=True)
            else:
                try:
                    entry.unlink()
                except FileNotFoundError:
                    pass
    sampler = ResourceSampler()
    sampler.start()

    snapshot_before = C.frozen_baseline_snapshot()
    v100_before = C.layer_v100_snapshot()

    tdir = C.TMP_ROOT / "unit"
    tdir.mkdir(parents=True, exist_ok=True)
    try:
        # ------------------------------------------------------------------
        # EX-01 (v1.0.0 regression: same ID / purpose / expectation)
        # ------------------------------------------------------------------
        now = C.utc_now()
        reg_at = (now + timedelta(seconds=1)).astimezone(C.KST).isoformat(timespec="seconds")
        cand_virtual = {"candidate_id": EX02.FIXTURE_CANDIDATE["candidate_id"],
                        "frozen_candidate_id": EX02.FIXTURE_CANDIDATE["frozen_candidate_id"],
                        "version": EX02.FIXTURE_CANDIDATE["version"]}
        reg = EX03.build_registry(registry_id="REG-EX01", execution_id="EXEC-EX01-01",
                                  approval_record_id="APPR-EX01-01", candidate=cand_virtual,
                                  cases=EX08H.DEFAULT_REGISTRY_CASES, registered_at_kst=reg_at)
        reg_path = write_json_temp(tdir / "ex01_registry.json", reg)
        reg_sha = C.sha256_file(reg_path)
        appr, appr_now = EX02.make_fixture_approval(approval_record_id="APPR-EX01-01", execution_id="EXEC-EX01-01",
                                                    actions=["FIXTURE_SYNTHETIC_EXECUTION"], fixture_only=True,
                                                    now_dt=now + timedelta(seconds=2),
                                                    additional_registry_sha256=reg_sha)
        appr_path = write_json_temp(tdir / "ex01_approval.json", appr)
        eval_time = appr_now + timedelta(seconds=2)
        measured = {"manifest_sha256": C.sha256_file(C.REF_MANIFEST),
                    "baseline_pins_sha256": C.sha256_file(C.REF_BASELINE_PINS),
                    "expected_ids_sha256": C.sha256_file(C.REF_EXPECTED_IDS),
                    "additional_registry_sha256": reg_sha}
        rep = EX01.evaluate_approval(str(appr_path), now_utc=eval_time, fixture_eval=True,
                                     request_action="FIXTURE_SYNTHETIC_EXECUTION",
                                     request_candidate_ids=[cand_virtual["candidate_id"]],
                                     expected_pins=measured)
        schema = EX01.load_schema()
        required16 = schema.get("x-contract-required-16", [])
        tests.append(test_record(
            "EX01-01", "EX-01",
            rep["schema_valid"] and rep["decision"] == "ALLOW_FIXTURE_SYNTHETIC_EXECUTION"
            and all(k in appr for k in required16) and len(required16) == 16,
            {"schema_valid": rep["schema_valid"], "decision": rep["decision"],
             "required16_present": [k for k in required16 if k in appr], "blocking": rep["blocking_reasons"]}))

        pins = C.load_baseline_pins()
        rt_pin = [c for c in pins["frozen_candidates"] if c["candidate_id"] == "runtime_v0284"][0]
        compat_appr, compat_now = EX02.make_fixture_approval(
            approval_record_id="APPR-EX01-COMPAT-01", execution_id="EXEC-EX01-COMPAT-01",
            actions=["FIXTURE_SYNTHETIC_EXECUTION"], fixture_only=True, now_dt=now + timedelta(seconds=2),
            additional_registry_sha256=C.REF_EMPTY_ADDITIONAL_SHA256,
            candidates=[{"candidate_id": "runtime_v0284", "version": rt_pin["version"],
                         "aggregate_sha256": rt_pin["aggregate_sha256"]}])
        compat_path = write_json_temp(tdir / "ex01_approval_compat.json", compat_appr)
        request = {"record_type": "IAAS_INDEPENDENT_EXECUTION_REQUEST", "request_id": "REQ-FIX-COMPAT-01",
                   "requested_action": "FIXTURE_SYNTHETIC_EXECUTION",
                   "requested_candidate_ids": ["runtime_v0284"], "fixture_only": True}
        request_path = write_json_temp(tdir / "ex01_request_compat.json", request)
        compat_eval_time = compat_now + timedelta(seconds=2)
        compat_rep = EX01.evaluate_approval(
            str(compat_path), now_utc=compat_eval_time, fixture_eval=True,
            request_action="FIXTURE_SYNTHETIC_EXECUTION", request_candidate_ids=["runtime_v0284"],
            expected_pins={"manifest_sha256": C.REF_MANIFEST_SHA256,
                           "baseline_pins_sha256": C.REF_BASELINE_PINS_SHA256,
                           "expected_ids_sha256": C.REF_EXPECTED_IDS_SHA256,
                           "additional_registry_sha256": C.REF_EMPTY_ADDITIONAL_SHA256})
        guard = EX01.run_r1_guard_compat(str(compat_path), str(request_path),
                                         now_kst=compat_eval_time.astimezone(C.KST).isoformat(timespec="seconds"))
        raw_logs["ex01_r1_guard_compat"] = {"returncode": guard["returncode"], "guard_decision": guard["guard_decision"],
                                            "blocking_reasons": guard["blocking_reasons"],
                                            "exit_code": guard["exit_code"]}
        tests.append(test_record(
            "EX01-02", "EX-01",
            compat_rep["schema_valid"] and compat_rep["decision"] == "ALLOW_FIXTURE_SYNTHETIC_EXECUTION"
            and guard["returncode"] == 0 and guard["guard_decision"] == "ALLOW_PLAN_ONLY",
            {"v1_1_schema_valid": compat_rep["schema_valid"], "v1_1_decision": compat_rep["decision"],
             "r1_guard_decision": guard["guard_decision"], "r1_guard_exit": guard["returncode"],
             "r1_guard_blocking": guard["blocking_reasons"],
             "note": "동일 승인 JSON 이 v1.1 검증기·동결 R1 가드·계층 supervisor 승인 계약을 모두 통과. 실제 제품 후보는 실행하지 않음(fixture_only 합성)."}))

        request_virtual = dict(request, requested_candidate_ids=[cand_virtual["candidate_id"]])
        request_virtual_path = write_json_temp(tdir / "ex01_request_virtual.json", request_virtual)
        guard_virtual = EX01.run_r1_guard_compat(str(appr_path), str(request_virtual_path),
                                                 now_kst=eval_time.astimezone(C.KST).isoformat(timespec="seconds"))
        tests.append(test_record(
            "EX01-03", "EX-01",
            guard_virtual["returncode"] == 78 and guard_virtual["guard_decision"] == "BLOCKED"
            and any("CANDIDATE_NOT_IN_MANIFEST" in str(x) for x in (guard_virtual["blocking_reasons"] or [])),
            {"guard_decision": guard_virtual["guard_decision"], "blocking": guard_virtual["blocking_reasons"]}))

        real_appr, real_now = EX02.make_fixture_approval(
            approval_record_id="APPR-EX01-REAL-01", execution_id="EXEC-EX01-REAL-01",
            actions=["INDEPENDENT_OFFLINE_EXECUTION"], fixture_only=False, now_dt=now + timedelta(seconds=2),
            additional_registry_sha256=C.REF_EMPTY_ADDITIONAL_SHA256,
            candidates=[{"candidate_id": "runtime_v0284", "version": rt_pin["version"],
                         "aggregate_sha256": rt_pin["aggregate_sha256"]}])
        real_path = write_json_temp(tdir / "ex01_approval_real.json", real_appr)
        real_rep = EX01.evaluate_approval(str(real_path), now_utc=real_now + timedelta(seconds=2), fixture_eval=True,
                                          request_action="INDEPENDENT_OFFLINE_EXECUTION",
                                          request_candidate_ids=["runtime_v0284"])
        tests.append(test_record(
            "EX01-04", "EX-01",
            real_rep["schema_valid"] and real_rep["decision"] == "BLOCKED"
            and "NON_FIXTURE_APPROVAL_ALWAYS_REJECTED_IN_FIXTURE_LAYER" in real_rep["blocking_reasons"]
            and "REAL_EXECUTION_DISABLED_NO_INDEPENDENT_EXECUTOR" in real_rep["blocking_reasons"],
            {"schema_valid": real_rep["schema_valid"], "decision": real_rep["decision"],
             "blocking": real_rep["blocking_reasons"]}))

        plan_appr, plan_now = EX02.make_fixture_approval(
            approval_record_id="APPR-EX01-PLAN-01", execution_id="EXEC-EX01-PLAN-01",
            actions=["PLAN_ONLY_VALIDATION"], fixture_only=True, now_dt=now + timedelta(seconds=2),
            additional_registry_sha256=reg_sha)
        plan_path = write_json_temp(tdir / "ex01_approval_plan.json", plan_appr)
        plan_ok = EX01.evaluate_approval(str(plan_path), now_utc=plan_now + timedelta(seconds=2), fixture_eval=True)
        plan_exec = EX01.evaluate_approval(str(plan_path), now_utc=plan_now + timedelta(seconds=2), fixture_eval=True,
                                           request_action="FIXTURE_SYNTHETIC_EXECUTION",
                                           request_candidate_ids=[cand_virtual["candidate_id"]])
        tests.append(test_record(
            "EX01-05", "EX-01",
            plan_ok["decision"] == "ALLOW_PLAN_ONLY" and plan_ok["plan_allowed"] is True
            and plan_ok["execution_permitted_by_layer"] is False
            and plan_exec["decision"] == "BLOCKED"
            and "EXECUTION_NOT_AUTHORIZED_PLAN_ONLY" in plan_exec["blocking_reasons"],
            {"plan_decision": plan_ok["decision"], "plan_allowed": plan_ok["plan_allowed"],
             "exec_with_plan_only": plan_exec["decision"], "blocking": plan_exec["blocking_reasons"]}))

        neg_cases: list[tuple[str, dict[str, Any], str]] = []
        m1 = json.loads(json.dumps(appr)); m1.pop("manifest_sha256"); neg_cases.append(("missing_manifest", m1, "SCHEMA_REQUIRED"))
        m2 = json.loads(json.dumps(appr)); m2["unexpected_extra"] = 1; neg_cases.append(("additional_property", m2, "SCHEMA_ADDITIONAL_PROPERTY"))
        m3 = json.loads(json.dumps(appr)); m3["expires_at_kst"] = None; neg_cases.append(("null_expires", m3, "SCHEMA_TYPE"))
        m4 = json.loads(json.dumps(appr)); m4["fixture_only"] = "yes"; neg_cases.append(("fixture_only_string", m4, "SCHEMA_TYPE"))
        m5 = json.loads(json.dumps(appr)); m5["manifest_sha256"] = "not-a-sha"; neg_cases.append(("bad_sha_pattern", m5, "SCHEMA_PATTERN"))
        m6 = json.loads(json.dumps(appr)); m6["authorized_actions"] = ["FIXTURE_SYNTHETIC_EXECUTION", "FIXTURE_SYNTHETIC_EXECUTION"]
        neg_cases.append(("duplicate_action_unique", m6, "SCHEMA_UNIQUE_ITEMS"))
        neg_results = []
        for name, obj, code in neg_cases:
            p = write_json_temp(tdir / f"ex01_neg_{name}.json", obj)
            r = EX01.evaluate_approval(str(p), now_utc=eval_time, fixture_eval=True,
                                       request_action="FIXTURE_SYNTHETIC_EXECUTION",
                                       request_candidate_ids=[cand_virtual["candidate_id"]])
            codes = [i["code"] for i in r["schema_issues"]]
            neg_results.append({"name": name, "blocked": r["decision"] == "BLOCKED", "has_code": code in codes})
        tests.append(test_record("EX01-06", "EX-01",
                                 all(x["blocked"] and x["has_code"] for x in neg_results), neg_results))

        ov = json.loads(json.dumps(appr)); ov["prohibited_actions"] = ["FIXTURE_SYNTHETIC_EXECUTION"]
        ov_path = write_json_temp(tdir / "ex01_overlap.json", ov)
        ov_rep = EX01.evaluate_approval(str(ov_path), now_utc=eval_time, fixture_eval=True,
                                        request_action="FIXTURE_SYNTHETIC_EXECUTION",
                                        request_candidate_ids=[cand_virtual["candidate_id"]])
        exp_appr, exp_now = EX02.make_fixture_approval(
            approval_record_id="APPR-EX01-EXP-01", execution_id="EXEC-EX01-EXP-01",
            actions=["FIXTURE_SYNTHETIC_EXECUTION"], fixture_only=True, now_dt=now,
            ttl_minutes=1, additional_registry_sha256=reg_sha)
        exp_path = write_json_temp(tdir / "ex01_expired.json", exp_appr)
        exp_rep = EX01.evaluate_approval(str(exp_path), now_utc=exp_now + timedelta(minutes=10), fixture_eval=True,
                                         request_action="FIXTURE_SYNTHETIC_EXECUTION",
                                         request_candidate_ids=[cand_virtual["candidate_id"]])
        tests.append(test_record(
            "EX01-07", "EX-01",
            ov_rep["decision"] == "BLOCKED" and "APPROVAL_ACTION_CONFLICT_PROHIBITED_WINS" in ov_rep["blocking_reasons"]
            and exp_rep["decision"] == "BLOCKED" and "APPROVAL_EXPIRED" in exp_rep["blocking_reasons"],
            {"overlap_blocking": ov_rep["blocking_reasons"], "expired_blocking": exp_rep["blocking_reasons"]}))

        # ------------------------------------------------------------------
        # EX-02
        # ------------------------------------------------------------------
        refs = EX02.verify_frozen_references()
        tests.append(test_record("EX02-01", "EX-02", refs["ok"],
                                 {"failure_count": refs["failure_count"], "failures": refs["failures"],
                                  "checks": [c["check"] for c in refs["checks"]]}))
        pins_now = C.load_baseline_pins()
        tests.append(test_record(
            "EX02-02", "EX-02",
            C.sha256_file(C.REF_BASELINE_PINS) == C.REF_BASELINE_PINS_SHA256
            and pins_now.get("approved_execution_ids") == [],
            {"pins_sha256": C.sha256_file(C.REF_BASELINE_PINS), "approved_execution_ids": pins_now.get("approved_execution_ids")}))

        auth = EX02.build_authorization(approval_path=appr_path, execution_id="EXEC-EX01-01",
                                        additional_registry_sha256=reg_sha, scenario="normal", timeout_seconds=5.0)
        auth_path = write_json_temp(tdir / "ex02_authorization.json", auth)
        auth_rep = EX02.verify_authorization_link(auth, approval_path=appr_path)
        tests.append(test_record("EX02-03", "EX-02", auth_rep["ok"],
                                 {"blocking": auth_rep["blocking_reasons"], "check_count": len(auth_rep["checks"])}))

        derived_path = tdir / "derived-pins.fixture.json"
        derived = EX02.create_derived_pins("EXEC-EX01-01", auth, derived_path)
        auth_derived = json.loads(json.dumps(auth)); auth_derived["derived_pins"] = derived
        rep_derived = EX02.verify_authorization_link(auth_derived, approval_path=appr_path)
        outside_ok = False
        try:
            EX02.create_derived_pins("EXEC-EX01-01", auth, C.OUT_DIR / "should-not-write-derived.json")
        except C.WriteBoundaryError:
            outside_ok = True
        original_still_empty = C.load_baseline_pins().get("approved_execution_ids") == [] \
            and C.sha256_file(C.REF_BASELINE_PINS) == C.REF_BASELINE_PINS_SHA256
        d_obj, _e, _s, _b = C.load_json_strict(derived_path)
        bad_d = json.loads(json.dumps(d_obj)); bad_d["manifest"]["sha256"] = "0" * 64
        bad_issues = EX02.verify_derived_pins(pins_now, bad_d)
        tests.append(test_record(
            "EX02-04", "EX-02",
            rep_derived["ok"] and outside_ok and original_still_empty
            and any("DERIVED_PINS_DISALLOWED_CHANGE:manifest" in x for x in bad_issues),
            {"derived_verify_ok": rep_derived["ok"], "blocking": rep_derived["blocking_reasons"],
             "outside_temp_refused": outside_ok, "original_unchanged": original_still_empty,
             "tamper_issues": bad_issues}))

        t1 = json.loads(json.dumps(auth)); t1["approval_record_sha256"] = "a" * 64
        t2 = json.loads(json.dumps(auth)); t2["command_pins"][0]["argv"] = [C.PYTHON_EXECUTABLE, "-c", "import os"]
        t3 = json.loads(json.dumps(auth)); t3["manifest"]["sha256"] = "b" * 64
        r1 = EX02.verify_authorization_link(t1, approval_path=appr_path)
        r2 = EX02.verify_authorization_link(t2, approval_path=appr_path)
        r3 = EX02.verify_authorization_link(t3, approval_path=appr_path)
        tests.append(test_record(
            "EX02-05", "EX-02",
            (not r1["ok"]) and "AUTH_APPROVAL_SHA_MATCH" in r1["blocking_reasons"]
            and (not r2["ok"]) and any("AUTH_COMMAND_PIN_FIXED" in b for b in r2["blocking_reasons"])
            and (not r3["ok"]) and "AUTH_MANIFEST_SHA_MATCHES_APPROVAL" in r3["blocking_reasons"],
            {"approval_sha_tamper": r1["blocking_reasons"], "argv_injection": r2["blocking_reasons"],
             "manifest_pin_tamper": r3["blocking_reasons"]}))

        # ------------------------------------------------------------------
        # EX-03
        # ------------------------------------------------------------------
        reg_obj, _e, _s, _b = C.load_json_strict(reg_path)
        val = EX03.validate_registry(reg_obj)
        bind = EX03.verify_registry_binding(reg_path, appr)
        tests.append(test_record(
            "EX03-01", "EX-03",
            val["ok"] and bind["ok"] and C.sha256_file(C.REF_EMPTY_ADDITIONAL) == C.REF_EMPTY_ADDITIONAL_SHA256
            and len(C.load_json_strict(C.REF_EMPTY_ADDITIONAL)[0].get("cases", [])) == 0,
            {"registry_valid": val["ok"], "binding_ok": bind["ok"], "empty_frozen_registry_unchanged": True,
             "case_count": reg_obj["case_count"], "registry_sha256": reg_obj["registry_sha256"]}))

        import copy as _copy
        base_snap = _copy.deepcopy(reg_obj)
        missing_obj = _copy.deepcopy(reg_obj); missing_obj["cases"] = missing_obj["cases"][:2]; missing_obj["case_count"] = 2
        replaced_obj = _copy.deepcopy(reg_obj); replaced_obj["cases"][0]["description"] = "REPLACED"
        shrunk_obj = _copy.deepcopy(reg_obj); shrunk_obj["case_count"] = 1
        added_obj = _copy.deepcopy(reg_obj); added_obj["cases"].append(_copy.deepcopy(added_obj["cases"][0])); added_obj["cases"][-1]["case_id"] = "ADD-FIX-999"; added_obj["case_count"] = 4
        d_missing = EX03.compare_registry_snapshot(base_snap, missing_obj)
        d_replaced = EX03.compare_registry_snapshot(base_snap, replaced_obj)
        d_shrunk = EX03.compare_registry_snapshot(base_snap, shrunk_obj)
        d_added = EX03.compare_registry_snapshot(base_snap, added_obj)
        tests.append(test_record(
            "EX03-02", "EX-03",
            bool(d_missing["missing"]) and not d_missing["unchanged"]
            and bool(d_replaced["replaced"]) and not d_replaced["unchanged"]
            and bool(d_shrunk["shrunk"]) and not d_shrunk["unchanged"]
            and bool(d_added["added"]) and not d_added["unchanged"],
            {"missing": d_missing["missing"], "replaced": d_replaced["replaced"],
             "shrunk": d_shrunk["shrunk"], "added": d_added["added"]}))

        tampered_path = write_json_temp(tdir / "ex03_registry_tampered.json", replaced_obj)
        bind_tamper = EX03.verify_registry_binding(tampered_path, appr, pinned_registry=base_snap)
        tests.append(test_record(
            "EX03-03", "EX-03",
            (not bind_tamper["ok"]) and any("REGISTRY_SHA_MISMATCH_APPROVAL_PIN" in b for b in bind_tamper["blocking_reasons"])
            and any("REGISTRY_TAMPER_REPLACED" in b for b in bind_tamper["blocking_reasons"]),
            {"blocking": bind_tamper["blocking_reasons"], "delta": bind_tamper["delta"]}))

        late_reg_at = (appr_now + timedelta(minutes=5)).astimezone(C.KST).isoformat(timespec="seconds")
        late_reg = EX03.build_registry(registry_id="REG-LATE", execution_id="EXEC-LATE-01",
                                       approval_record_id="APPR-LATE-01", candidate=cand_virtual,
                                       cases=EX08H.DEFAULT_REGISTRY_CASES, registered_at_kst=late_reg_at)
        late_path = write_json_temp(tdir / "ex03_registry_late.json", late_reg)
        late_sha = C.sha256_file(late_path)
        late_appr, late_now = EX02.make_fixture_approval(
            approval_record_id="APPR-LATE-01", execution_id="EXEC-LATE-01",
            actions=["FIXTURE_SYNTHETIC_EXECUTION"], fixture_only=True, now_dt=now + timedelta(seconds=2),
            additional_registry_sha256=late_sha)
        bind_late = EX03.verify_registry_binding(late_path, late_appr)
        tests.append(test_record(
            "EX03-04", "EX-03",
            (not bind_late["ok"]) and "REGISTRY_NOT_PRE_REGISTERED" in bind_late["blocking_reasons"],
            {"blocking": bind_late["blocking_reasons"]}))

        obs_rows = [{"id": "FIX-001", "status": "PASS"}, {"id": "FIX-002", "status": "PASS"}, {"id": "FIX-003", "status": "PASS"},
                    {"id": "ADD-FIX-001", "status": "PASS"}, {"id": "ADD-FIX-002", "status": "FAIL"},
                    {"id": "ADD-FIX-003", "status": "NA", "na_reason": "ok reason"}]
        obs_obj = {"observation_state": "COMPLETE", "observations": obs_rows}
        reg_for_na = _copy.deepcopy(base_snap)
        reg_for_na["cases"][1]["na_allowed"] = False
        reg_for_na["registry_sha256"] = EX03.registry_digest(reg_for_na)
        obs_na_on_not_allowed = _copy.deepcopy(obs_obj)
        obs_na_on_not_allowed["observations"][4] = {"id": "ADD-FIX-002", "status": "NA", "na_reason": "synthetic reason"}
        ev1 = EX03.evaluate_additional_cases(reg_for_na, obs_na_on_not_allowed, ["FIX-001", "FIX-002", "FIX-003"])
        na_not_allowed = [r for r in ev1["results"] if r["id"] == "ADD-FIX-002"][0]
        obs_no_reason = _copy.deepcopy(obs_obj)
        obs_no_reason["observations"][5] = {"id": "ADD-FIX-003", "status": "NA"}
        ev2 = EX03.evaluate_additional_cases(base_snap, obs_no_reason, ["FIX-001", "FIX-002", "FIX-003"])
        na_no_reason = [r for r in ev2["results"] if r["id"] == "ADD-FIX-003"][0]
        obs_unreg = _copy.deepcopy(obs_obj)
        obs_unreg["observations"].append({"id": "ADD-UNREG-1", "status": "PASS"})
        ev3 = EX03.evaluate_additional_cases(base_snap, obs_unreg, ["FIX-001", "FIX-002", "FIX-003"])
        bad_reg = _copy.deepcopy(base_snap); bad_reg["cases"][0]["purpose"] = " "
        bad_reg["registry_sha256"] = EX03.registry_digest(bad_reg)
        ev4 = EX03.evaluate_additional_cases(bad_reg, obs_obj, ["FIX-001", "FIX-002", "FIX-003"])
        reg_fail_row = [r for r in ev4["results"] if r["id"] == "ADD-FIX-001"][0]
        ev5 = EX03.evaluate_additional_cases(base_snap, None, ["FIX-001", "FIX-002", "FIX-003"])
        tests.append(test_record(
            "EX03-05", "EX-03",
            na_not_allowed["classification"] == "BLOCK" and na_not_allowed["rule"] == "ADDITIONAL_CASE_NA_NOT_APPROVED"
            and na_no_reason["classification"] == "BLOCK" and na_no_reason["rule"] == "ADDITIONAL_CASE_NA_WITHOUT_REASON"
            and ev3["unregistered_ids"] == ["ADD-UNREG-1"] and ev3["counts"]["BLOCK"] >= 1
            and reg_fail_row["classification"] == "FAIL" and reg_fail_row["rule"] == "ADDITIONAL_CASE_REGISTRATION_FAILURE"
            and ev5["counts"]["NOT_RUN"] == 3,
            {"na_not_allowed": na_not_allowed, "na_no_reason": na_no_reason,
             "unregistered": ev3["unregistered_ids"], "reg_fail": reg_fail_row, "not_run_counts": ev5["counts"]}))

        # ------------------------------------------------------------------
        # EX-05
        # ------------------------------------------------------------------
        probe = EX05.probe_os_protection()
        readiness = EX05.assess_readiness(probe, True)
        tests.append(test_record(
            "EX05-01", "EX-05",
            probe["statuses"]["os_readonly_enforcement"] == "UNSUPPORTED_UNCONFIRMED"
            and readiness["real_candidate_readiness"] == "BLOCK"
            and "OS_READONLY_ENFORCEMENT_UNCONFIRMED" in readiness["real_candidate_blocking_reasons"],
            {"os_protection_statuses": probe["statuses"], "readiness": readiness}))
        pre = EX05.preflight(auth=auth, check_snapshot=False)
        bad_write = "/".join(["", "tmp", "iaas_probe_should_fail.txt"])
        blocked_write = False
        try:
            C.safe_write_bytes(bad_write, b"x")
        except C.WriteBoundaryError:
            blocked_write = True
        blocked_write2 = False
        try:
            C.safe_write_bytes("/workspace/iaas_probe_should_fail.txt", b"x")
        except C.WriteBoundaryError:
            blocked_write2 = True
        tests.append(test_record(
            "EX05-02", "EX-05",
            pre["ok"] and pre["static_self_audit"]["ok"] and blocked_write and blocked_write2
            and not EX05.check_path_allowlist("/workspace/downloads/iaas-runtime-build-v0284/probe.txt", "write")["ok"],
            {"preflight_ok": pre["ok"], "preflight_blocking": pre["blocking_reasons"],
             "self_audit": pre["static_self_audit"], "tmp_write_refused": blocked_write,
             "parent_write_refused": blocked_write2}))

        # ------------------------------------------------------------------
        # EX-08 / EX-06 / EX-04 / EX-07 via R1 harness
        # ------------------------------------------------------------------
        shutil.rmtree(tdir, ignore_errors=True)
        ex08_out = EX08H.run_all()
        C.safe_write_json(C.OUT_DIR / "ex08-fault-matrix-results.json", ex08_out)
        fm = ex08_out["fault_matrix"]
        for r in fm["results"]:
            tests.append(test_record(
                f"EX08-FAULT-{r['boundary']}", "EX-08", r["passed"],
                {"state_after_kill": r["state_after_kill"], "resume_status": r["resume_status"],
                 "final_state": r["final_state"], "final_spawn_count": r["final_spawn_count"],
                 "spawn_receipt_count": r["spawn_receipt_count"],
                 "consumption_count": r["consumption_count"], "checks": r["checks"],
                 "failed_checks": r["failed_checks"]}))
        tests.append(test_record(
            "EX08-FAULT-MATRIX-SUMMARY", "EX-08",
            fm["all_passed"] and fm["v100_8_covered"] and fm["new_r1_4_covered"] and fm["violation_count"] == 0,
            {"boundaries_tested": fm["boundaries_tested"], "v100_8_covered": fm["v100_8_covered"],
             "new_r1_4_covered": fm["new_r1_4_covered"], "violation_count": fm["violation_count"]}))
        for r in ex08_out["scenario_matrix"]["rows"]:
            tid = "EX06-" + r["case"] if r["case"].startswith("CHILD_") else "EX08-GATE-" + r["case"]
            grp = "EX-06" if r["case"].startswith("CHILD_") else "EX-08"
            tests.append(test_record(tid, grp, r["passed"],
                                     {k: r.get(k) for k in ("status", "verdict", "final_trust_verdict", "classification",
                                                            "exit_code", "signal", "timed_out", "reason", "checks",
                                                            "failed_checks")}))
        for r in ex08_out["ledger_failure_matrix"]["rows"]:
            tests.append(test_record("EX04-" + r["case"], "EX-04", r["passed"],
                                     {"checks": r["checks"], "failed_checks": r["failed_checks"]}))
        tests.append(test_record(
            "EX04-CONCURRENCY-SINGLE_CONSUMPTION", "EX-04", ex08_out["concurrency"]["passed"],
            {k: ex08_out["concurrency"][k] for k in ("workers", "winner_execution_id", "checks", "failed_checks")}))
        states_ok = len(EX04.STATES) == 11 and set(EX04.STATES) == {
            "REQUESTED", "VALIDATED", "AUTHORIZED", "DISPATCH_MARKED", "RUNNING", "RESULT_CAPTURED",
            "VERIFIED", "COMPLETED", "BLOCKED", "ABORTED", "EXECUTION_UNCERTAIN"}
        tests.append(test_record("EX04-STATES-11", "EX-04", states_ok, {"states": list(EX04.STATES)}))

        # ------------------------------------------------------------------
        # EX-07 evidence validation on saved samples
        # ------------------------------------------------------------------
        ev_normal, e1, _s1, _b1 = C.load_json_strict(C.OUT_DIR / "evidence-sample-fixture-normal.json")
        ev_uncertain, e2, _s2, _b2 = C.load_json_strict(C.OUT_DIR / "evidence-sample-execution-uncertain.json")
        v1 = EX07.validate_evidence(ev_normal) if isinstance(ev_normal, dict) else {"ok": False, "issues": [e1]}
        v2 = EX07.validate_evidence_uncertain(ev_uncertain) if isinstance(ev_uncertain, dict) else {"ok": False, "issues": [e2]}
        unc_child = (ev_uncertain or {}).get("child", {})
        ev_normal_transitions = ev_normal.get("state_transitions", [])
        tests.append(test_record(
            "EX07-EVIDENCE-SAMPLE-NORMAL", "EX-07",
            v1["ok"] and ev_normal.get("fixture_only") is True and ev_normal.get("independent_execution") is False
            and ev_normal.get("real_candidate_executed") is False
            and bool(ev_normal.get("chain_of_custody")) and len(ev_normal_transitions) == 7
            and ev_normal_transitions[-1].get("to_state") == "VERIFIED"
            and "COMPLETED" not in [t.get("to_state") for t in ev_normal_transitions]
            and ((ev_normal.get("verdicts") or {}).get("final_trust_verdict") == "PASS"),
            {"valid": v1, "markers": {"fixture_only": ev_normal.get("fixture_only"),
                                      "independent_execution": ev_normal.get("independent_execution"),
                                      "real_candidate_executed": ev_normal.get("real_candidate_executed")},
             "transition_count": len(ev_normal_transitions),
             "transition_last_to_state": ev_normal_transitions[-1].get("to_state") if ev_normal_transitions else None,
             "chain_len": len(ev_normal.get("chain_of_custody", [])),
             "verdicts": ev_normal.get("verdicts"),
             "r1_el04_note": ("EL-04 교정으로 증거는 VERIFIED 이후·COMPLETED 전에 영속화·검증·기록된다. 따라서 증거 내부 전이 목록은 "
                              "VERIFIED 까지 7건(COMPLETED 전이 포함 불가)이며, COMPLETED 전이는 증거 SHA 원장 기록 뒤에 추가된다. "
                              "목적(정상 증거 유효·마커·인과사슬·전이 이력) 유지, 기대값 8→7은 완료 순서 교정의 직접 결과.")}))
        tests.append(test_record(
            "EX07-EVIDENCE-SAMPLE-UNCERTAIN", "EX-07",
            v2["ok"] and unc_child.get("spawned") is None and unc_child.get("exit_code") is None
            and unc_child.get("wall_ms") is None
            and "child_exit_code_unknown_after_parent_killed" in ev_uncertain.get("unobserved_items", [])
            and v2.get("rule") == EX07.UNCERTAIN_RULE,
            {"valid": v2, "child_spawned": unc_child.get("spawned"), "exit_code": unc_child.get("exit_code"),
             "unobserved": ev_uncertain.get("unobserved_items"),
             "verdicts": ev_uncertain.get("verdicts")}))

        # ------------------------------------------------------------------
        # EX-09
        # ------------------------------------------------------------------
        cr1 = EX09.run_scenarios()
        b_check = EX09.track_b_readonly_check()
        C.safe_write_json(C.OUT_DIR / "ex09-track-bc-bridge-results.json",
                          {"track_c_r1_bridge": cr1, "track_b_r1_readonly": b_check,
                           "all_passed": cr1["all_passed"] and b_check["passed"]})
        for s in cr1["scenarios"]:
            tests.append(test_record(
                "EX09-CR1-" + s["case"], "EX-09", s["passed"],
                {"comparator_exit_code": s["comparator_exit_code"], "exit_reasons": s["exit_reasons"],
                 "classification_counts": s["classification_counts"],
                 "additional_classification_counts": s["additional_classification_counts"],
                 "ex03_counts": s["ex03_counts"], "failed_checks": s["failed_checks"]}))
        for k, v in cr1["rule_mapping"].items():
            tests.append(test_record("EX09-RULE-" + k, "EX-09", v))
        tests.append(test_record(
            "EX09-TRACK-B-R1-READONLY-REUSE", "EX-09", b_check["passed"],
            {"verdict": b_check["verifier_verdict"], "failure_count": b_check["failure_count"],
             "block_count": b_check["block_count"], "input_files_unchanged": b_check["input_files_unchanged"],
             "checks": b_check["checks"]}))
        tests.append(test_record(
            "EX09-COST-DISPLAY-SEPARATION", "EX-09",
            b_check["passed"] and b_check["cost_display_separation"]["display_schema_issues"] == [],
            {"cost_display_fields_track_b_r1": b_check["cost_display_fields_track_b_r1"],
             "actual_charge_measurement": False}))
        # NEW R1: EX-03 BLOCK vs comparator exit 0 conflict -> combined final verdict must not be PASS
        s7 = [s for s in cr1["scenarios"] if s["case"] == "S7_NA_WITHOUT_REASON"][0]
        s1 = [s for s in cr1["scenarios"] if s["case"] == "S1_ALL_PASS"][0]
        conflict_v = EX07.make_verdicts("PASS", "PASS", "PASS", "PASS", "BLOCK", "PASS", raw_evidence_status="COMPLETED")
        tests.append(test_record(
            "EX09-R1-CONFLICT-FINAL-VERDICT-NOT-PASS", "EX-09",
            s7["comparator_exit_code"] == 0 and (s7["ex03_counts"] or {}).get("BLOCK") == 1
            and conflict_v["final_trust_verdict"] == "BLOCK"
            and conflict_v["final_trust_verdict"] != "PASS"
            and s1["comparator_exit_code"] == 0,
            {"s7_comparator_exit": s7["comparator_exit_code"], "s7_ex03_counts": s7["ex03_counts"],
             "combined_verdicts": conflict_v,
             "note": "비교기 exit 0 이라도 EX-03 BLOCK 이 있으면 final_trust_verdict 는 BLOCK 이며 PASS 가 아니다."}))

        # ------------------------------------------------------------------
        # EX-10 (R1 draft)
        # ------------------------------------------------------------------
        pkg = EX10.build_package()
        C.safe_write_json(EX10.OUT_JSON, pkg)
        C.safe_write_bytes(EX10.OUT_MD, EX10.build_markdown(pkg).encode("utf-8"))
        C.safe_write_json(C.OUT_DIR / "el08-readonly-analysis.json",
                          {"record_type": "IAAS_EXECUTION_LAYER_R1_EL08_READONLY_ANALYSIS",
                           "generated_at_utc": C.iso_utc(),
                           "fixture_only": True, "independent_execution": False, "real_candidate_executed": False,
                           **pkg["el08_readonly_analysis"]})
        template = pkg["approval_record_template"]
        tpl_schema = EX01.validate_schema_subset(template, EX01.load_schema())
        tpl_rep = EX01.evaluate_approval(EX10.OUT_JSON, fixture_eval=True)
        tdir2 = C.TMP_ROOT / "unit2"
        tdir2.mkdir(parents=True, exist_ok=True)
        tpl_path = write_json_temp(tdir2 / "ex10_template.json", template)
        tpl_eval = EX01.evaluate_approval(str(tpl_path), now_utc=C.utc_now(), fixture_eval=True,
                                          request_action="INDEPENDENT_OFFLINE_EXECUTION")
        try:
            tpl_path.unlink()
        except OSError:
            pass
        shutil.rmtree(tdir2, ignore_errors=True)
        r14 = [c for c in pkg["targets"] if c["candidate_id"] == "runtime"][0]
        tests.append(test_record(
            "EX10-01", "EX-10",
            pkg["fixed_regression_total"] == 663 and len(pkg["targets"]) == 4
            and [c["expected_count"] for c in pkg["targets"]] == [296, 128, 130, 109]
            and all(c["aggregate_matches_pin"] for c in pkg["targets"])
            and pkg["draft_status"] == "NOT_READY" and pkg["overall_status"] == "BLOCKED",
            {"total": pkg["fixed_regression_total"], "targets": [c["frozen_candidate_id"] for c in pkg["targets"]],
             "counts": [c["expected_count"] for c in pkg["targets"]],
             "status": pkg["draft_status"], "overall": pkg["overall_status"]}))
        tests.append(test_record(
            "EX10-02", "EX-10",
            r14["existing_resource_measurement"]["record_type"] == "BUILD_WORK_RECORD_NOT_TEST_RUN_MAX"
            and "test_run_temp_stats (test-results.json 에 temp_stats 없음)" in r14["unobserved_resource_items"]
            and "TR-GATE" not in r14["temp_root_hazard"],
            {"runtime_record_type": r14["existing_resource_measurement"]["record_type"],
             "runtime_unobserved": r14["unobserved_resource_items"]}))
        tests.append(test_record(
            "EX10-03", "EX-10",
            len(pkg["tr_gates"]) == 5 and all(g["blocking"] and g["status"] != "CONFIRMED" for g in pkg["tr_gates"])
            and pkg["tr_gates_confirmed"] == "0/5" and len(pkg["open_items_before_execution"]) >= 5
            and len(pkg["independent_executor_confirmation_items"]) >= 3,
            {"tr_gates": [{"gate": g["gate"], "status": g["status"]} for g in pkg["tr_gates"]],
             "confirmed": pkg["tr_gates_confirmed"]}))
        tests.append(test_record(
            "EX10-04", "EX-10",
            len(tpl_schema) == 0 and tpl_eval["schema_valid"] is True and tpl_eval["decision"] == "BLOCKED"
            and "NON_FIXTURE_APPROVAL_ALWAYS_REJECTED_IN_FIXTURE_LAYER" in tpl_eval["blocking_reasons"]
            and tpl_eval["execution_permitted_by_layer"] is False,
            {"template_schema_issues": tpl_schema, "template_decision": tpl_eval["decision"],
             "template_blocking": tpl_eval["blocking_reasons"]}))

        # ------------------------------------------------------------------
        # NEW R1 compound counterexample tests (R1-09)
        # ------------------------------------------------------------------
        cbase = C.TMP_ROOT / "r1_compound"
        if cbase.exists():
            shutil.rmtree(cbase)
        cbase.mkdir(parents=True)
        try:
            comp_rows = R1.run_all(cbase)
        finally:
            shutil.rmtree(cbase, ignore_errors=True)
        for r in comp_rows:
            tests.append(test_record(r["id"], "R1-COMPOUND", r["passed"], r["detail"]))

        # ------------------------------------------------------------------
        # ELR1-F01..F07 focused remediation tests (independent negative tests)
        # ------------------------------------------------------------------
        rbase = C.TMP_ROOT / "remed"
        if rbase.exists():
            shutil.rmtree(rbase)
        rbase.mkdir(parents=True)
        try:
            remed_rows = REMED.run_all(rbase)
        finally:
            shutil.rmtree(rbase, ignore_errors=True)
        for r in remed_rows:
            tests.append(test_record(r["id"], "ELR1-REMED", r["passed"], r["detail"]))

        # ------------------------------------------------------------------
        # TRUST-CLOSURE: CONS-01..10 / TC-01..12 / REMED-F01..F07 focused tests
        # ------------------------------------------------------------------
        tbase = C.TMP_ROOT / "trust_closure"
        if tbase.exists():
            shutil.rmtree(tbase)
        tbase.mkdir(parents=True)
        try:
            tc_rows = TC.run_all(tbase)
        finally:
            shutil.rmtree(tbase, ignore_errors=True)
        for r in tc_rows:
            tests.append(test_record(r["id"], "TRUST-CLOSURE", r["passed"], r["detail"]))

        # ------------------------------------------------------------------
        # CONSUMER-BOUNDARY: CB-01..10 (TCLOS-F01..F03 focused negative/positive tests)
        # ------------------------------------------------------------------
        cbbase = C.TMP_ROOT / "consumer_boundary"
        if cbbase.exists():
            shutil.rmtree(cbbase)
        cbbase.mkdir(parents=True)
        try:
            cb_rows = CB.run_all(cbbase)
        finally:
            shutil.rmtree(cbbase, ignore_errors=True)
        for r in cb_rows:
            tests.append(test_record(r["id"], "CONSUMER-BOUNDARY", r["passed"], r["detail"]))

        # ------------------------------------------------------------------
        # CB-FINAL: FCB-01..06 (CBOUND-F01/F02 final patch focused tests)
        # ------------------------------------------------------------------
        fcbbase = C.TMP_ROOT / "cb_final"
        if fcbbase.exists():
            shutil.rmtree(fcbbase)
        fcbbase.mkdir(parents=True)
        try:
            fcb_rows = FCB.run_all(fcbbase)
        finally:
            shutil.rmtree(fcbbase, ignore_errors=True)
        for r in fcb_rows:
            tests.append(test_record(r["id"], "CB-FINAL", r["passed"], r["detail"]))

    except Exception:
        tests.append(test_record("RUNNER-ERROR", "RUNNER", False, traceback.format_exc()[-2000:]))
    finally:
        sampler.stop()
        sampler.join(timeout=1.0)

    # ------------------------------------------------------------------
    # CB-FINAL FCB-07 — hash citation errata (CBOUND-F03) from THIS run's raw JSON
    # ------------------------------------------------------------------
    cb07_detail: dict[str, Any] = {}
    for t in tests:
        if t.get("id") == "CB-07" and t.get("group") == "CONSUMER-BOUNDARY":
            cb07_detail = t.get("detail") or {}
            break
    pref_path = C.OUT_DIR / "pre-fix-cb-final-repro.json"
    pre_fix_obj: Any = {}
    if pref_path.is_file():
        _po, _pe, _ps2, _pb2 = C.load_json_strict(pref_path)
        if _pe is None and isinstance(_po, dict):
            pre_fix_obj = _po
    try:
        fcb07_row, errata_obj = FCB.fcb_07_and_errata(cb07_detail=cb07_detail, pre_fix_obj=pre_fix_obj)
        C.safe_write_json(C.OUT_DIR / "hash-citation-errata.json", errata_obj)
    except Exception:
        fcb07_row = {"id": "FCB-07", "passed": False, "detail": {"error": traceback.format_exc()[-1500:]}}
    tests.append(test_record(fcb07_row["id"], "CB-FINAL", fcb07_row["passed"], fcb07_row["detail"]))

    # ------------------------------------------------------------------
    # protected 142 files before/after + cleanup + results
    # ------------------------------------------------------------------
    snapshot_after = C.frozen_baseline_snapshot()
    snap_cmp = C.compare_snapshots(snapshot_before, snapshot_after)
    v100_after = C.layer_v100_snapshot()
    v100_cmp = C.compare_file_snapshots(v100_before, v100_after)
    pycache_files = []
    for p in C.OUT_DIR.rglob("__pycache__"):
        pycache_files.append(str(p))
    for p in C.OUT_DIR.rglob("*.pyc"):
        pycache_files.append(str(p))
    frozen_pycache = []
    for mapping in (C.FROZEN_PRODUCT_DIRS, C.FROZEN_TOOL_DIRS):
        for d in mapping:
            for p in (C.DOWNLOADS / d).rglob("__pycache__"):
                frozen_pycache.append(str(p))
            for p in (C.DOWNLOADS / d).rglob("*.pyc"):
                frozen_pycache.append(str(p))
    for p in C.V100_DIR.rglob("__pycache__"):
        frozen_pycache.append(str(p))
    for p in C.V100_DIR.rglob("*.pyc"):
        frozen_pycache.append(str(p))
    # frozen 265-file (142 + R1 35 + Track A 9 + R1-REMED 38 + Trust-Closure 41) before/after proof,
    # then temp cleanup to zero
    frozen_310_proof = None
    if (C.TMP_ROOT / "frozen_310_before.json").is_file():
        try:
            frozen_310_proof = F310.run_after()
        except Exception as exc:
            frozen_310_proof = {"unchanged": False, "error": f"{type(exc).__name__}:{exc}"}
    cleanup_remaining = C.clean_temp_root()
    duration_s = round(time.monotonic() - started, 2)
    telemetry = C.write_telemetry_snapshot()

    global_checks = {
        "frozen_112_unchanged": snap_cmp["identical"] and snapshot_before["file_count"] == 112
                                and snapshot_after["aggregate_sha256"] == C.FROZEN_AGGREGATE_SHA256,
        "v100_30_unchanged": v100_cmp["identical"] and v100_before["file_count"] == 30
                             and v100_before["aggregate_sha256"] == C.V100_EXPECTED_AGGREGATE_SHA256
                             and v100_after["aggregate_sha256"] == C.V100_EXPECTED_AGGREGATE_SHA256,
        "protected_142_unchanged": False,
        "temp_cleanup_zero_remaining": cleanup_remaining["files"] == 0 and cleanup_remaining["bytes"] == 0,
        "temp_peak_files_within_30": sampler.peak_files <= 30,
        "temp_peak_bytes_within_50MB": sampler.peak_bytes <= 50_000_000,
        "duration_within_300s": duration_s <= 300,
        "no_pycache_in_deliverables": not pycache_files,
        "no_pycache_in_frozen_dirs": not frozen_pycache,
    }
    global_checks["protected_142_unchanged"] = (global_checks["frozen_112_unchanged"]
                                                and global_checks["v100_30_unchanged"])
    for k, v in global_checks.items():
        if not v:
            tests.append(test_record("GLOBAL-" + k, "GLOBAL", False))
    tests.append(test_record("GLOBAL-FROZEN-112-UNCHANGED", "GLOBAL", global_checks["frozen_112_unchanged"],
                             {"before_file_count": snapshot_before["file_count"],
                              "after_file_count": snapshot_after["file_count"],
                              "before_aggregate": snapshot_before["aggregate_sha256"],
                              "after_aggregate": snapshot_after["aggregate_sha256"],
                              "changed": snap_cmp["changed"], "missing": snap_cmp["missing"],
                              "added": snap_cmp["added"]}))
    tests.append(test_record("GLOBAL-V100-30-UNCHANGED", "GLOBAL", global_checks["v100_30_unchanged"],
                             {"before_file_count": v100_before["file_count"],
                              "after_file_count": v100_after["file_count"],
                              "before_aggregate": v100_before["aggregate_sha256"],
                              "after_aggregate": v100_after["aggregate_sha256"],
                              "changed": v100_cmp["changed"], "missing": v100_cmp["missing"],
                              "added": v100_cmp["added"]}))
    tests.append(test_record("GLOBAL-TEMP-CLEANUP-ZERO", "GLOBAL", global_checks["temp_cleanup_zero_remaining"],
                             cleanup_remaining))
    tests.append(test_record("GLOBAL-TEMP-PEAK-LIMITS", "GLOBAL",
                             global_checks["temp_peak_files_within_30"] and global_checks["temp_peak_bytes_within_50MB"],
                             {"peak_files": sampler.peak_files, "peak_bytes": sampler.peak_bytes,
                              "sample_count": sampler.samples}))
    tests.append(test_record("GLOBAL-DURATION-300S", "GLOBAL", global_checks["duration_within_300s"],
                             {"duration_s": duration_s}))
    tests.append(test_record(
        "GLOBAL-FROZEN-224-UNCHANGED", "GLOBAL",
        bool(frozen_310_proof
             and ((frozen_310_proof.get("before") or {}).get("frozen_224_aggregate_sha256")
                  == (frozen_310_proof.get("after") or {}).get("frozen_224_aggregate_sha256")
                  == "52630a24fc2406cb343d14256bb4f037c673a5221cde9632d12dab885626b3b0")),
        ({"before_frozen_224_aggregate": (frozen_310_proof.get("before") or {}).get("frozen_224_aggregate_sha256"),
          "after_frozen_224_aggregate": (frozen_310_proof.get("after") or {}).get("frozen_224_aggregate_sha256"),
          "prior_pin": "52630a24fc2406cb343d14256bb4f037c673a5221cde9632d12dab885626b3b0",
          "groups": (frozen_310_proof.get("after") or {}).get("groups")}
         if frozen_310_proof else {"error": "frozen 265 before snapshot missing"})))
    tests.append(test_record(
        "GLOBAL-FROZEN-186-UNCHANGED", "GLOBAL",
        bool(frozen_310_proof
             and ((frozen_310_proof.get("before") or {}).get("frozen_186_aggregate_sha256")
                  == (frozen_310_proof.get("after") or {}).get("frozen_186_aggregate_sha256")
                  == "6902d04bd80a552c507b3906197f2f6acb56d14e6d738e4e6e1263b583158066")),
        ({"before_frozen_186_aggregate": (frozen_310_proof.get("before") or {}).get("frozen_186_aggregate_sha256"),
          "after_frozen_186_aggregate": (frozen_310_proof.get("after") or {}).get("frozen_186_aggregate_sha256"),
          "prior_pin": "6902d04bd80a552c507b3906197f2f6acb56d14e6d738e4e6e1263b583158066",
          "note": "186-file frozen set is a strict subset of the 265-file proof; its aggregate is recomputed before/after"}
         if frozen_310_proof else {"error": "frozen 265 proof missing"})))
    tests.append(test_record(
        "GLOBAL-FROZEN-TRUST-CLOSURE-41-UNCHANGED", "GLOBAL",
        bool(frozen_310_proof
             and ((frozen_310_proof.get("before") or {}).get("groups", {}).get("TRUST_CLOSURE_41", {}).get("aggregate_sha256")
                  == (frozen_310_proof.get("after") or {}).get("groups", {}).get("TRUST_CLOSURE_41", {}).get("aggregate_sha256")
                  == "2e187f1fd02b3c93d81161191c0177da50e1137e25eae62b175f80f2c7f97960")),
        ({"before_trust_closure_41_aggregate": (frozen_310_proof.get("before") or {}).get("groups", {}).get("TRUST_CLOSURE_41", {}).get("aggregate_sha256"),
          "after_trust_closure_41_aggregate": (frozen_310_proof.get("after") or {}).get("groups", {}).get("TRUST_CLOSURE_41", {}).get("aggregate_sha256"),
          "prior_pin": "2e187f1fd02b3c93d81161191c0177da50e1137e25eae62b175f80f2c7f97960",
          "trust_closure_41": (frozen_310_proof.get("after") or {}).get("groups", {}).get("TRUST_CLOSURE_41")}
         if frozen_310_proof else {"error": "frozen 265 proof missing"})))
    tests.append(test_record(
        "GLOBAL-FROZEN-265-UNCHANGED", "GLOBAL",
        bool(frozen_310_proof
             and ((frozen_310_proof.get("before") or {}).get("frozen_265_aggregate_sha256")
                  == (frozen_310_proof.get("after") or {}).get("frozen_265_aggregate_sha256")
                  == "e06030d2618404a33cc9c61637eb65e3d1b9ddb1367c89881e9ac2ccbd73ea52")),
        ({"before_frozen_265_aggregate": (frozen_310_proof.get("before") or {}).get("frozen_265_aggregate_sha256"),
          "after_frozen_265_aggregate": (frozen_310_proof.get("after") or {}).get("frozen_265_aggregate_sha256"),
          "prior_pin": "e06030d2618404a33cc9c61637eb65e3d1b9ddb1367c89881e9ac2ccbd73ea52"}
         if frozen_310_proof else {"error": "frozen 310 before snapshot missing"})))
    tests.append(test_record(
        "GLOBAL-FROZEN-CONSUMER-BOUNDARY-45-UNCHANGED", "GLOBAL",
        bool(frozen_310_proof
             and ((frozen_310_proof.get("before") or {}).get("consumer_boundary_45_aggregate_sha256")
                  == (frozen_310_proof.get("after") or {}).get("consumer_boundary_45_aggregate_sha256")
                  == "a5b80d21ab92077a9810b14da7b7a2a365fffba7ad5d045feb9842d6663a4993")
             and ((frozen_310_proof.get("after") or {}).get("groups", {}).get("CONSUMER_BOUNDARY_45", {}).get("count") == 45)),
        ({"before_consumer_boundary_45_aggregate": (frozen_310_proof.get("before") or {}).get("consumer_boundary_45_aggregate_sha256"),
          "after_consumer_boundary_45_aggregate": (frozen_310_proof.get("after") or {}).get("consumer_boundary_45_aggregate_sha256"),
          "prior_pin": "a5b80d21ab92077a9810b14da7b7a2a365fffba7ad5d045feb9842d6663a4993",
          "consumer_boundary_45": (frozen_310_proof.get("after") or {}).get("groups", {}).get("CONSUMER_BOUNDARY_45")}
         if frozen_310_proof else {"error": "frozen 310 proof missing"})))
    tests.append(test_record(
        "GLOBAL-FROZEN-310-UNCHANGED", "GLOBAL",
        bool(frozen_310_proof and frozen_310_proof.get("unchanged") is True
             and ((frozen_310_proof.get("before") or {}).get("total_files") == 310)
             and ((frozen_310_proof.get("after") or {}).get("total_files") == 310)
             and ((frozen_310_proof.get("after") or {}).get("aggregate_sha256")
                  == "d8d7673a6b1e27493dc3cef1a77e30edc12f21937ce57849016f15fe7bd640d3")),
        ({"unchanged": frozen_310_proof.get("unchanged"),
          "comparison": frozen_310_proof.get("comparison"),
          "before_total_files": (frozen_310_proof.get("before") or {}).get("total_files"),
          "after_total_files": (frozen_310_proof.get("after") or {}).get("total_files"),
          "before": (frozen_310_proof.get("before") or {}).get("aggregate_sha256"),
          "after": (frozen_310_proof.get("after") or {}).get("aggregate_sha256"),
          "group_count_checks": frozen_310_proof.get("after_group_count_checks")}
         if frozen_310_proof else {"error": "frozen 310 before snapshot missing"})))

    # TRUST-CLOSURE required IDs (CONS-01..10, TC-01..12) all present and PASS
    required_tc_ids = ([f"CONS-{i:02d}" for i in range(1, 11)] + [f"TC-{i:02d}" for i in range(1, 13)])
    by_id_now = {t["id"]: t for t in tests}
    missing_tc_ids = [i for i in required_tc_ids if i not in by_id_now]
    failed_tc_ids = [i for i in required_tc_ids if i in by_id_now and not by_id_now[i]["passed"]]
    tests.append(test_record(
        "GLOBAL-TRUST-CLOSURE-CONS-TC-PRESENT-AND-PASS", "GLOBAL",
        not missing_tc_ids and not failed_tc_ids,
        {"required_count": len(required_tc_ids), "missing_ids": missing_tc_ids,
         "failed_ids": failed_tc_ids,
         "trust_closure_group_count": sum(1 for t in tests if t["group"] == "TRUST-CLOSURE")}))

    # CONSUMER-BOUNDARY required IDs (CB-01..CB-10) all present and PASS
    required_cb_ids = [f"CB-{i:02d}" for i in range(1, 11)]
    cb_by_id = {t["id"]: t for t in tests}
    missing_cb_ids = [i for i in required_cb_ids if i not in cb_by_id]
    failed_cb_ids = [i for i in required_cb_ids if i in cb_by_id and not cb_by_id[i]["passed"]]
    tests.append(test_record(
        "GLOBAL-CONSUMER-BOUNDARY-CB-PRESENT-AND-PASS", "GLOBAL",
        not missing_cb_ids and not failed_cb_ids,
        {"required_count": len(required_cb_ids), "missing_ids": missing_cb_ids,
         "failed_ids": failed_cb_ids,
         "consumer_boundary_group_count": sum(1 for t in tests if t["group"] == "CONSUMER-BOUNDARY")}))

    # v1.0.0 74-test regression pin: every original ID must exist and pass with its purpose
    v100_results, _verr, _vs, _vb = C.load_json_strict(C.V100_DIR / "test-results.json")
    v100_ids = [t["id"] for t in (v100_results or {}).get("tests", [])]
    r1_by_id = {t["id"]: t for t in tests}
    missing_ids = [i for i in v100_ids if i not in r1_by_id]
    failed_regression = [i for i in v100_ids if i in r1_by_id and not r1_by_id[i]["passed"]]
    regression_ok = (len(v100_ids) == 74 and not missing_ids and not failed_regression)
    tests.append(test_record("GLOBAL-V100-74-REGRESSION-IDS-PRESENT-AND-PASS", "GLOBAL", regression_ok,
                             {"v100_total": len(v100_ids), "missing_ids": missing_ids,
                              "failed_regression_ids": failed_regression}))

    # observation-structured resource record (EL-05) + observation metrics
    resource_record = C.build_resource_usage_record(
        temp_root=str(C.TMP_ROOT), limits=C.RESOURCE_LIMITS, peak_files=sampler.peak_files,
        peak_bytes=sampler.peak_bytes, samples=sampler.samples, cleanup_remaining=cleanup_remaining,
        duration_seconds=duration_s, telemetry=telemetry)
    C.safe_write_json(C.OUT_DIR / "resource-usage.json", resource_record)
    C.safe_write_json(C.OUT_DIR / "observation-metrics.json", {
        "record_type": "IAAS_EXECUTION_LAYER_R1_OBSERVATION_METRICS",
        "generated_at_utc": C.iso_utc(),
        "runner_process_write_telemetry": telemetry,
        "note": ("파이프라인 자식 프로세스의 쓰기 텔레메트리는 각 실행 evidence.boundary_observation.write_observation 에 "
                 "프로세스별로 기록된다(프로세스 경계를 넘어 합산되지 않음). 외부(OS 수준) 전수 쓰기 관측과 실제 과금은 미관측(null)이다."),
        "observation_methods": resource_record["observations"],
    })
    obs_ok = (all(set(v.keys()) >= {"policy_limit", "observed_value", "observation_method", "coverage"}
                  for v in resource_record["observations"].values())
              and resource_record["observations"]["additional_charge_microusd"]["observed_value"] is None
              and resource_record["observations"]["outside_allowed_roots_writes"]["observed_value"] is None
              and isinstance(resource_record["observations"]["refused_write_attempts"]["observed_value"], int)
              and resource_record["observations"]["refused_write_attempts"]["observed_value"] >= 1)
    tests.append(test_record("GLOBAL-OBSERVATION-STRUCTURED-NULL-UNOBSERVED", "GLOBAL", obs_ok, {
        "charge_observed": resource_record["observations"]["additional_charge_microusd"]["observed_value"],
        "outside_roots_observed": resource_record["observations"]["outside_allowed_roots_writes"]["observed_value"],
        "refused_write_attempts_observed": resource_record["observations"]["refused_write_attempts"]["observed_value"],
        "allowed_root_writes_observed": resource_record["observations"]["allowed_root_writes"]["observed_value"],
        "telemetry_retries": telemetry["retry_attempts_executed"],
    }))

    # legacy 157 regression IDs from the r1-remed baseline: every original ID must exist and PASS
    # (evaluated AFTER every global test has been appended)
    by_id_final = {t["id"]: t for t in tests}
    legacy_results, _lerr, _ls, _lb = C.load_json_strict(
        C.DOWNLOADS / "iaas-execution-layer-r1-remed" / "test-results.json")
    legacy_ids = [t["id"] for t in (legacy_results or {}).get("tests", []) if isinstance(t, dict)]
    legacy_missing = [i for i in legacy_ids if i not in by_id_final]
    legacy_failed = [i for i in legacy_ids if i in by_id_final and not by_id_final[i]["passed"]]
    tests.append(test_record(
        "GLOBAL-LEGACY-157-REGRESSION-IDS-PRESENT-AND-PASS", "GLOBAL",
        len(legacy_ids) == 157 and not legacy_missing and not legacy_failed,
        {"legacy_total": len(legacy_ids), "missing_ids": legacy_missing,
         "failed_ids": legacy_failed}))

    # TRUST-CLOSURE required IDs final check (after all tests appended)
    required_tc_ids_2 = ([f"CONS-{i:02d}" for i in range(1, 11)] + [f"TC-{i:02d}" for i in range(1, 13)])
    by_id_final2 = {t["id"]: t for t in tests}
    missing_tc_ids_2 = [i for i in required_tc_ids_2 if i not in by_id_final2]
    failed_tc_ids_2 = [i for i in required_tc_ids_2 if i in by_id_final2 and not by_id_final2[i]["passed"]]
    tests.append(test_record(
        "GLOBAL-TRUST-CLOSURE-CONS-TC-ALL-PASS", "GLOBAL",
        not missing_tc_ids_2 and not failed_tc_ids_2,
        {"required_count": len(required_tc_ids_2), "missing_ids": missing_tc_ids_2,
         "failed_ids": failed_tc_ids_2}))

    # CONSUMER-BOUNDARY required IDs final check (after all tests appended)
    cb_by_id_2 = {t["id"]: t for t in tests}
    missing_cb_ids_2 = [i for i in required_cb_ids if i not in cb_by_id_2]
    failed_cb_ids_2 = [i for i in required_cb_ids if i in cb_by_id_2 and not cb_by_id_2[i]["passed"]]
    tests.append(test_record(
        "GLOBAL-CONSUMER-BOUNDARY-CB-ALL-PASS", "GLOBAL",
        not missing_cb_ids_2 and not failed_cb_ids_2,
        {"required_count": len(required_cb_ids), "missing_ids": missing_cb_ids_2,
         "failed_ids": failed_cb_ids_2}))

    # CB-FINAL required IDs (FCB-01..FCB-07) all present and PASS
    required_fcb_ids = [f"FCB-{i:02d}" for i in range(1, 8)]
    fcb_by_id = {t["id"]: t for t in tests}
    missing_fcb_ids = [i for i in required_fcb_ids if i not in fcb_by_id]
    failed_fcb_ids = [i for i in required_fcb_ids if i in fcb_by_id and not fcb_by_id[i]["passed"]]
    tests.append(test_record(
        "GLOBAL-CB-FINAL-FCB-PRESENT-AND-PASS", "GLOBAL",
        not missing_fcb_ids and not failed_fcb_ids,
        {"required_count": len(required_fcb_ids), "missing_ids": missing_fcb_ids,
         "failed_ids": failed_fcb_ids,
         "cb_final_group_count": sum(1 for t in tests if t["group"] == "CB-FINAL")}))

    # CB-FINAL pre-fix repro (CBOUND-F01) + hash citation errata (FCB-07) written and consistent
    pf_obj, pf_err, _pfs, _pfb = C.load_json_strict(C.OUT_DIR / "pre-fix-cb-final-repro.json")
    pf_f01 = (((pf_obj or {}).get("results") or {}).get("CBOUND-F01")) or {}
    pref_ok = bool(pf_err is None and isinstance(pf_obj, dict)
                   and pf_obj.get("all_reproduced") is True
                   and pf_f01.get("reproduced") is True
                   and pf_obj.get("consumer_boundary_45_originals_unchanged") is True
                   and pf_obj.get("trust_closure_41_originals_unchanged") is True
                   and pf_obj.get("copy_source_unchanged_during_repro") is True)
    tests.append(test_record(
        "GLOBAL-CB-FINAL-PRE-FIX-REPRO", "GLOBAL", pref_ok,
        {"path": str(C.OUT_DIR / "pre-fix-cb-final-repro.json"),
         "all_reproduced": (pf_obj or {}).get("all_reproduced") if isinstance(pf_obj, dict) else None,
         "subcases": {k: v.get("reproduced") for k, v in (pf_f01.get("subcases") or {}).items()},
         "consumer_boundary_45_originals_unchanged": (pf_obj or {}).get("consumer_boundary_45_originals_unchanged") if isinstance(pf_obj, dict) else None,
         "trust_closure_41_originals_unchanged": (pf_obj or {}).get("trust_closure_41_originals_unchanged") if isinstance(pf_obj, dict) else None}))

    errata_obj, er_err, _es, _eb = C.load_json_strict(C.OUT_DIR / "hash-citation-errata.json")
    er_items = (errata_obj or {}).get("items") or [] if isinstance(errata_obj, dict) else []
    cb07_now = {t["id"]: t for t in tests}.get("CB-07", {}).get("detail") or {}
    this_cb07_sha = cb07_now.get("ledger_db_sha256") or cb07_now.get("read_binding", {}).get("db_sha256_before")
    this_tc = ((((pf_obj or {}).get("results") or {}).get("TCLOS-F02_HASH_REMEASURE") or {}).get("missing_trigger") or {})
    er_cb = (er_items[0].get("corrected_citation_from_this_round_raw_json") if len(er_items) > 0 else {}) or {}
    er_tc = (er_items[1].get("corrected_citation_from_this_round_raw_json") if len(er_items) > 1 else {}) or {}
    errata_ok = bool(
        er_err is None and isinstance(errata_obj, dict)
        and errata_obj.get("finding") == "CBOUND-F03" and errata_obj.get("fcb_id") == "FCB-07"
        and len(er_items) == 2
        and all(i.get("classification") == "DIFFERENT_EXECUTION_CITATION" and i.get("cause") for i in er_items)
        and er_cb.get("sha256_before") == this_cb07_sha and er_cb.get("sha256_after") == this_cb07_sha
        and er_cb.get("all_cb07_fields_consistent") is True
        and er_tc.get("sha256_before") == this_tc.get("file_sha_before")
        and er_tc.get("sha256_after") == this_tc.get("file_sha_after")
        and er_tc.get("before_differs_from_after") is True
        and ((errata_obj.get("dynamic_hash_evidence") or {}).get("same_procedure_different_execution_different_sha") is True)
    )
    tests.append(test_record(
        "GLOBAL-CB-FINAL-HASH-CITATION-ERRATA-WRITTEN", "GLOBAL", errata_ok,
        {"path": str(C.OUT_DIR / "hash-citation-errata.json"),
         "item_count": len(er_items),
         "this_round_cb07_sha256": this_cb07_sha,
         "this_round_tclos_f02_sha256": this_tc,
         "dynamic_hash_different": ((errata_obj or {}).get("dynamic_hash_evidence") or {}).get("same_procedure_different_execution_different_sha")
         if isinstance(errata_obj, dict) else None}))

    # existing V3 consumption contract preserved (FCB-06 detail)
    fcb06_row = fcb_by_id.get("FCB-06", {})
    v3_ok = bool(fcb06_row.get("passed") is True
                 and (fcb06_row.get("detail") or {}).get("contract_id")
                 == "IAAS-VERDICT-CONSUMPTION-CONTRACT-CONSUMER-BOUNDARY-V3"
                 and ((fcb06_row.get("detail") or {}).get("embedded_only") or {}).get("audit_pass") is False
                 and ((fcb06_row.get("detail") or {}).get("embedded_only") or {}).get("snapshot_consistent") is True
                 and ((fcb06_row.get("detail") or {}).get("independent_ledger") or {}).get("audit_pass") is True)
    tests.append(test_record(
        "GLOBAL-CB-FINAL-CONTRACT-V3-PRESERVED", "GLOBAL", v3_ok,
        {"contract_id": (fcb06_row.get("detail") or {}).get("contract_id"),
         "fcb06_passed": fcb06_row.get("passed")}))

    # legacy 206 test IDs from the trust-closure-01 baseline: every original ID must exist and PASS.
    # NOTE: two internal expectations changed explicitly (CONS-10, ELR1-F06-NORMAL...) and are logged in
    # consumer-boundary-contract-change-log.json; the other 204 legacy expectations are untouched.
    by_id_final3 = {t["id"]: t for t in tests}
    legacy206_results, _l2err, _l2s, _l2b = C.load_json_strict(
        C.DOWNLOADS / "iaas-execution-layer-trust-closure-01" / "test-results.json")
    legacy206_ids = [t["id"] for t in (legacy206_results or {}).get("tests", []) if isinstance(t, dict)]
    legacy206_missing = [i for i in legacy206_ids if i not in by_id_final3]
    legacy206_failed = [i for i in legacy206_ids if i in by_id_final3 and not by_id_final3[i]["passed"]]
    tests.append(test_record(
        "GLOBAL-LEGACY-206-REGRESSION-IDS-PRESENT-AND-PASS", "GLOBAL",
        len(legacy206_ids) == 206 and not legacy206_missing and not legacy206_failed,
        {"legacy206_total": len(legacy206_ids), "missing_ids": legacy206_missing,
         "failed_ids": legacy206_failed,
         "explicit_contract_change_ids": ["CONS-10", "ELR1-F06-NORMAL_PASS_REQUIRES_VALIDATED_EVIDENCE_AND_CHAIN"],
         "unchanged_legacy_expectation_count": 204}))

    # explicit contract-change records (transparent, not hidden): CONS-10 + ELR1-F06-NORMAL...
    cons10_row = by_id_final3.get("CONS-10") or {}
    elr1f06_id = "ELR1-F06-NORMAL_PASS_REQUIRES_VALIDATED_EVIDENCE_AND_CHAIN"
    elr1f06_row = by_id_final3.get(elr1f06_id) or {}
    tc12_row = by_id_final3.get("TC-12") or {}
    elr1_exc = ((tc12_row.get("detail") or {}).get("elr1_remed_harness_contract_change_exception") or {})
    cons10_change_ok = bool(cons10_row.get("passed") is True
                            and "contract_change" in (cons10_row.get("detail") or {}))
    elr1f06_change_ok = bool(elr1f06_row.get("passed") is True
                             and elr1_exc.get("diff_line_count") == 1
                             and elr1_exc.get("same_line_count") is True
                             and elr1_exc.get("current_sha256") != elr1_exc.get("r1_remed_original_sha256"))
    tests.append(test_record(
        "GLOBAL-CONSUMER-BOUNDARY-CONTRACT-CHANGE-CONS10", "GLOBAL", cons10_change_ok,
        {"test_id": "CONS-10", "passed": cons10_row.get("passed"),
         "before_v2": "embedded snapshot consumption audit_pass is True",
         "after_v3": "embedded snapshot consumption: snapshot_consistent=True, ledger_independently_verified=False, audit_pass=False; independent LEDGER_DB_READ: audit_pass=True",
         "detail_contract_change": (cons10_row.get("detail") or {}).get("contract_change")}))
    tests.append(test_record(
        "GLOBAL-CONSUMER-BOUNDARY-CONTRACT-CHANGE-ELR1-F06", "GLOBAL", elr1f06_change_ok,
        {"test_id": elr1f06_id, "passed": elr1f06_row.get("passed"),
         "before_v2": "good = EX07.consume_audit_verdict(p, ev)  (embedded snapshot -> audit_pass True expected)",
         "after_v3": "good = EX07.consume_audit_verdict(p, ev, ledger_path=wd / \"ledger.db\")  (independent read-only ledger -> audit_pass True expected)",
         "elr1_remed_harness_diff": elr1_exc}))
    contract_change_log = {
        "record_type": "IAAS_EXECUTION_LAYER_CONSUMER_BOUNDARY_CONTRACT_CHANGE_LOG",
        "generated_at_utc": C.iso_utc(),
        "layer": C.LAYER_ID, "layer_version": C.LAYER_VERSION,
        "authority": "main agent 승인(steering: 추천안 그대로 확정) — TCLOS-F01 핵심 불변조건은 완화하지 않음",
        "summary": ("TCLOS-F01에 따라 결과 내장 원장 스냅샷 단독 소비는 독립 감사 PASS가 아니다(snapshot_consistent만). "
                    "이에 따라 내장 스냅샷 경로에서 audit_pass=True를 기대하던 기존 시험 2건(CONS-10, "
                    "ELR1-F06-NORMAL_PASS_REQUIRES_VALIDATED_EVIDENCE_AND_CHAIN)의 기대값을 명시적으로 변경했다. "
                    "기존 206건 중 나머지 204건의 시험 ID·기대값은 무수정이며, 레거시 하니스 7개 중 6개는 r1-remed 원본과 바이트 동일하다."),
        "contract_id_before": "IAAS-VERDICT-CONSUMPTION-CONTRACT-TRUST-CLOSURE-V2",
        "contract_id_after": (by_id_final3.get("CONS-10", {}).get("detail", {}) or {}).get("ledger_consumer", {}).get("contract_id"),
        "changes": [
            {
                "test_id": "CONS-10", "file": "trust_closure_harness.py", "kind": "EXPECTATION_CHANGE",
                "before_v2": ("valid_embed = consume_audit_verdict(p, ev) (ledger_path 없음) → audit_pass is True, "
                              "ledger_source == RESULT_EMBEDDED_LEDGER_SNAPSHOT (valid_ledger 와 동등한 감사 성공 취급)"),
                "after_v3": ("valid_embed → snapshot_consistent=True, ledger_independently_verified=False, audit_pass=False, "
                             "blocking 에 LEDGER_INDEPENDENT_VERIFICATION_NOT_PERFORMED; valid_ledger(ledger_path) → "
                             "audit_pass=True, ledger_independently_verified=True, snapshot_consistent=True"),
                "rationale": "TCLOS-F01/CB-01/CB-02: 내장 스냅샷의 내부 일관성과 독립 원장 기반 감사 PASS를 분리. 핵심 독립 감사 PASS 조건 자체는 강화됨.",
                "expected_result_passed": True,
                "observed_result": {"passed": cons10_row.get("passed"),
                                     "detail": cons10_row.get("detail")},
            },
            {
                "test_id": elr1f06_id, "file": "elr1_remed_harness.py", "kind": "ONE_LINE_TEST_CALL_CHANGE",
                "before_v2": "good = EX07.consume_audit_verdict(p, ev)  → 내장 스냅샷 경로 audit_pass is True 기대",
                "after_v3": "good = EX07.consume_audit_verdict(p, ev, ledger_path=wd / \"ledger.db\")  → 독립 원장 경로 audit_pass is True 기대",
                "before_sha256": elr1_exc.get("r1_remed_original_sha256"),
                "after_sha256": elr1_exc.get("current_sha256"),
                "exact_diff": elr1_exc.get("diff"),
                "diff_line_count": elr1_exc.get("diff_line_count"),
                "test_purpose_preserved": ("normal PASS requires validated COMPLETED evidence and chain_valid not False — "
                                           "시험 ID·목적·나머지 단언 모두 동일, 소비 호출에 독립 원장 ledger_path 1개 인자만 추가"),
                "tc12_byte_identity_exception": {
                    "excluded_file": "elr1_remed_harness.py",
                    "reason": "위 1행 계약 변경뿐이며 TC-12 가 diff_line_count==1 및 정확한 변경 문구를 기계 검증",
                    "remaining_6_harnesses_byte_identical": (tc12_row.get("detail") or {}).get("legacy_harness_byte_identical"),
                },
                "rationale": "TCLOS-F01: 내장 스냅샷 단독 audit_pass=True 기대는 V3 계약과 충돌하므로, 같은 시험 목적을 유지하며 독립 원장 대조 경로를 명시.",
                "expected_result_passed": True,
                "observed_result": {"passed": elr1f06_row.get("passed"),
                                     "detail": {k: (elr1f06_row.get("detail") or {}).get(k) for k in (
                                         "status", "legacy_verdict", "final_trust_verdict", "good")}},
            },
        ],
        "not_changed": [
            "나머지 기존 204건 시험 ID·기대값",
            "레거시 하니스 6개(r1_compound_harness.py, ex08_fault_harness.py, ex09_track_bc_bridge.py, ex04_execution_ledger.py, ex02_baseline_authorization.py, ex05_boundary_check.py) r1-remed 원본 바이트 동일",
            "동결 265파일 원본(224 + Trust-Closure 41) 바이트 무변경",
            "TCLOS-F01 독립 감사 PASS 불변조건(내장 스냅샷 단독 audit_pass 금지) — 완화 없음",
        ],
        "references": ["TCLOS-F01", "TCLOS-F02", "TCLOS-F03", "CB-01", "CB-02",
                       "Astra IAAS-EL-R1-TRUST-CLOSURE-PILOT-003 (Handover v11.8) §20.3"],
    }
    C.safe_write_json(C.OUT_DIR / "consumer-boundary-contract-change-log.json", contract_change_log)
    log_obj, log_err, _lgs, _lgb = C.load_json_strict(C.OUT_DIR / "consumer-boundary-contract-change-log.json")
    tests.append(test_record(
        "GLOBAL-CONSUMER-BOUNDARY-CONTRACT-CHANGE-LOG-WRITTEN", "GLOBAL",
        bool(log_err is None and isinstance(log_obj, dict) and len(log_obj.get("changes") or []) == 2),
        {"path": str(C.OUT_DIR / "consumer-boundary-contract-change-log.json"),
         "change_count": len((log_obj or {}).get("changes") or []) if isinstance(log_obj, dict) else None}))

    # legacy 224 test IDs from the consumer-boundary-01 baseline: every original ID must exist and PASS
    by_id_final4 = {t["id"]: t for t in tests}
    legacy224_results, _l3err, _l3s, _l3b = C.load_json_strict(
        C.DOWNLOADS / "iaas-execution-layer-consumer-boundary-01" / "test-results.json")
    legacy224_ids = [t["id"] for t in (legacy224_results or {}).get("tests", []) if isinstance(t, dict)]
    legacy224_missing = [i for i in legacy224_ids if i not in by_id_final4]
    legacy224_failed = [i for i in legacy224_ids if i in by_id_final4 and not by_id_final4[i]["passed"]]
    tests.append(test_record(
        "GLOBAL-LEGACY-224-REGRESSION-IDS-PRESENT-AND-PASS", "GLOBAL",
        len(legacy224_ids) == 224 and not legacy224_missing and not legacy224_failed,
        {"legacy224_total": len(legacy224_ids), "missing_ids": legacy224_missing,
         "failed_ids": legacy224_failed}))


    passed = sum(1 for t in tests if t["passed"])
    failed = sum(1 for t in tests if not t["passed"])
    by_group: dict[str, dict[str, int]] = {}
    for t in tests:
        g = by_group.setdefault(t["group"], {"total": 0, "passed": 0, "failed": 0})
        g["total"] += 1
        g["passed" if t["passed"] else "failed"] += 1

    results = {
        "record_type": "IAAS_EXECUTION_LAYER_CB_FINAL_TEST_RESULTS",
        "layer": C.LAYER_ID,
        "layer_version": C.LAYER_VERSION,
        "generated_at_utc": C.iso_utc(),
        "fixture_only": True,
        "independent_execution": False,
        "real_candidate_executed": False,
        "summary": {"total": len(tests), "passed": passed, "failed": failed,
                    "all_passed": failed == 0, "by_group": by_group,
                    "failed_test_ids": [t["id"] for t in tests if not t["passed"]]},
        "regression_v100_74": {"v100_total": len(v100_ids), "missing_ids": missing_ids,
                               "failed_regression_ids": failed_regression, "all_present_and_passed": regression_ok,
                               "v100_test_ids": v100_ids},
        "global_checks": global_checks,
        "tests": tests,
        "raw_logs": raw_logs,
        "claim_boundary": ("합성 fixture 자식 프로그램과 오류 주입으로 수행한 실행 제어 계층 R1 기계시험이다. "
                           "합성 PASS를 실제 독립 검증 완료로 승격하지 않는다. 실제 제품 663건 재실행 없음."),
    }
    C.safe_write_json(C.OUT_DIR / "test-results.json", results)
    C.safe_write_json(C.OUT_DIR / "frozen-baseline-142-sha256.json", {
        "record_type": "IAAS_EXECUTION_LAYER_R1_PROTECTED_142_BASELINE_PROOF",
        "generated_at_utc": C.iso_utc(),
        "protected_total": C.PROTECTED_142_TOTAL,
        "pins": {
            "frozen_112_aggregate_sha256": C.FROZEN_AGGREGATE_SHA256,
            "v100_30_aggregate_sha256": C.V100_EXPECTED_AGGREGATE_SHA256,
            "v100_30_file_count": C.V100_EXPECTED_FILES,
            "v100_30_total_bytes": C.V100_EXPECTED_BYTES,
        },
        "before": {"frozen_112": snapshot_before, "v100_30": v100_before},
        "after": {"frozen_112": snapshot_after, "v100_30": v100_after},
        "comparison": {"frozen_112": snap_cmp, "v100_30": v100_cmp},
        "unchanged": global_checks["protected_142_unchanged"],
    })
    print(json.dumps({"total": len(tests), "passed": passed, "failed": failed,
                      "failed_test_ids": results["summary"]["failed_test_ids"],
                      "by_group": by_group, "global_checks": global_checks,
                      "peak_files": sampler.peak_files, "peak_bytes": sampler.peak_bytes,
                      "duration_s": duration_s}, ensure_ascii=False, indent=2))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
