#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EX-09 — read-only integration with frozen Track C-R1 comparator and Track B-R1 verifier.

* Track C-R1 compare_results.py runs read-only in FIXTURE_ONLY mode on a
  virtual synthetic candidate (fixture_candidate_alpha / fixture_frozen_alpha)
  with this layer's per-execution additional-case registry.  Fixed synthetic
  regression ids and synthetic additional cases are separate sets.
  PASS / FAIL / NOT_RUN / BLOCK / NA are separated and also compared with the
  stricter EX-03 rules (unapproved NA or NA without reason -> BLOCK).
* Track B-R1 evidence_verifier.py is reused READ-ONLY on the frozen E2E v0.1.2
  evidence for contract validation only.  No product compound-failure test is
  re-executed.  Track B-R1 cost display fields (expected / discovered /
  observed_valid) are separated into cost_display_reference and never merged
  with this layer's resource_observation fields.
"""

from __future__ import annotations

import copy
import json
import shutil
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import iaas_exec_common as C  # noqa: E402
import ex01_approval_contract as EX01  # noqa: E402
import ex02_baseline_authorization as EX02  # noqa: E402
import ex03_additional_registry as EX03  # noqa: E402

COMPARATOR = C.REF_TRACK_C_R1 / "compare_results.py"
B_VERIFIER = C.REF_TRACK_B_R1 / "evidence_verifier.py"
E2E_V012_DIR = C.DOWNLOADS / "iaas-offline-e2e-integration-01-v012"
DISPLAY_SCHEMA = C.OUT_DIR / "execution-layer-display-v1.schema.json"

FIXED_IDS = ["FIX-001", "FIX-002", "FIX-003"]
CANDIDATE_ID = EX02.FIXTURE_CANDIDATE["candidate_id"]
FROZEN_CANDIDATE_ID = EX02.FIXTURE_CANDIDATE["frozen_candidate_id"]
CANDIDATE_VERSION = EX02.FIXTURE_CANDIDATE["version"]


def build_synthetic_expected(submitted_sha256: str, submitted_bytes: int) -> dict[str, Any]:
    ids = list(FIXED_IDS)
    canonical = json.dumps(ids, ensure_ascii=False, separators=(",", ":"))
    return {
        "schema_version": "1.0",
        "record_type": "IAAS_TRACK_C_EXPECTED_TEST_IDS",
        "package": "IAAS-INDEPENDENT-EXECUTION-LAYER-BUILD-01-FIXTURE-ONLY",
        "approval_basis": "fixture_only synthetic expected ids (virtual candidate; NOT a real baseline)",
        "created_at_kst": C.iso_kst(),
        "derivation": "가상 합성 후보(fixture_candidate_alpha)의 합성 고정 회귀 3건. 실제 동결 후보 663건과 무관.",
        "claim_boundary": "FIXTURE_ONLY 비교기 시험용 합성 기대 목록. 실제 독립 검증 결과가 아니다.",
        "totals": {"candidates": 1, "expected_ids": len(ids), "by_candidate": {CANDIDATE_ID: len(ids)}},
        "candidates": [{
            "id": CANDIDATE_ID,
            "frozen_candidate_id": FROZEN_CANDIDATE_ID,
            "title": "SYNTHETIC FIXTURE CANDIDATE (virtual, not a frozen product)",
            "version": CANDIDATE_VERSION,
            "source_results_path": "fixture://synthetic-submitted",
            "source_results_bytes": submitted_bytes,
            "source_results_sha256": submitted_sha256,
            "source_results_integrity_ok": True,
            "expected_count": len(ids),
            "expected_id_list_sha256": C.sha256_bytes(canonical.encode("utf-8")),
            "id_list_hash_algorithm": "sha256(canonical json of ids)",
            "baseline_submitted_status_counts": {"PASS": 3, "FAIL": 0, "NA": 0},
            "baseline_na_ids": [],
            "baseline_fail_ids": [],
            "group_count": 1,
            "groups": {"FIXED_FIXTURE": {"ids": ids, "count": len(ids)}},
            "ids": ids,
        }],
    }


def build_submitted() -> dict[str, Any]:
    return {
        "package": "IAAS-EXECUTION-LAYER-FIXTURE-SUBMITTED",
        "fixture_only": True,
        "checks": [{"id": tid, "status": "PASS"} for tid in FIXED_IDS],
    }


def build_observation(rows: list[dict[str, Any]], *, state: str = "COMPLETE",
                      fixture_only: bool = True, block_reason: str | None = None,
                      execution_id: str = "EXEC-FIX-EX09") -> dict[str, Any]:
    obs: dict[str, Any] = {
        "record_type": "IAAS_INDEPENDENT_TEST_OBSERVATION",
        "schema_version": "1.0",
        "candidate_id": CANDIDATE_ID,
        "candidate_version": CANDIDATE_VERSION,
        "observation_state": state,
        "fixture_only": fixture_only,
        "execution_id": execution_id,
        "observation_source": "EXECUTION_LAYER_SYNTHETIC_FIXTURE_SUPERVISOR_CLAIM_ONLY",
        "verification_id": f"VERIFY-{execution_id}",
        "executed_at_kst": C.iso_kst(),
        "code_identity_verified": True if state == "COMPLETE" else None,
        "code_identity_note": "claim only, not proof of in-memory code identity (TR-GATE-01 unconfirmed)",
        "evidence_refs": ["fixture://evidence-sample-fixture-normal.json"],
    }
    if state == "COMPLETE":
        obs["observations"] = rows
    if block_reason:
        obs["block_reason"] = block_reason
    return obs


def registry_fixture(execution_id: str, approval_record_id: str,
                     cases: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    from ex08_fault_harness import DEFAULT_REGISTRY_CASES
    reg_at = (C.utc_now()).astimezone(C.KST).isoformat(timespec="seconds")
    return EX03.build_registry(
        registry_id=f"REG-{execution_id}", execution_id=execution_id,
        approval_record_id=approval_record_id,
        candidate={"candidate_id": CANDIDATE_ID, "frozen_candidate_id": FROZEN_CANDIDATE_ID, "version": CANDIDATE_VERSION},
        cases=DEFAULT_REGISTRY_CASES if cases is None else cases,
        registered_at_kst=reg_at,
    )


def run_comparator(expected_path: Path, submitted_path: Path, independent_path: Path | None,
                   additional_path: Path) -> dict[str, Any]:
    argv = [str(COMPARATOR), "--mode", "FIXTURE_ONLY", "--expected", str(expected_path),
            "--candidate", CANDIDATE_ID, "--submitted", str(submitted_path),
            "--additional-cases", str(additional_path), "--no-cases"]
    if independent_path is not None:
        argv += ["--independent", str(independent_path)]
    res = C.run_tool(argv, timeout=60)
    parsed = None
    try:
        parsed = json.loads(res["stdout"]) if res["stdout"].strip() else None
    except Exception:
        parsed = None
    return {"returncode": res["returncode"], "parsed": parsed, "stderr": res["stderr"][:400],
            "stdout_sha256": res["stdout_sha256"]}


def run_scenarios(base: Path | None = None) -> dict[str, Any]:
    base = base or (C.TMP_ROOT / "ex09_cr1")
    if base.exists():
        shutil.rmtree(base)
    base.mkdir(parents=True)
    try:
        submitted = build_submitted()
        sub_path = base / "submitted.json"
        C.safe_write_json(sub_path, submitted)
        sub_sha = C.sha256_file(sub_path)
        expected = build_synthetic_expected(sub_sha, sub_path.stat().st_size)
        exp_path = base / "expected-fixture.json"
        C.safe_write_json(exp_path, expected)
        # sanity: validate synthetic expected with frozen comparator's own validator
        r_exp = C.run_tool([str(COMPARATOR), "--expected", str(exp_path), "--validate-expected"])
        exp_valid = json.loads(r_exp["stdout"]) if r_exp["stdout"].strip() else {}

        reg = registry_fixture("EXEC-FIX-EX09", "APPR-FIX-EX09")
        reg_path = base / "registry-fixture.json"
        C.safe_write_json(reg_path, reg)

        all_pass_rows = [
            {"id": "FIX-001", "status": "PASS"}, {"id": "FIX-002", "status": "PASS"},
            {"id": "FIX-003", "status": "PASS"},
            {"id": "ADD-FIX-001", "status": "PASS"}, {"id": "ADD-FIX-002", "status": "PASS"},
            {"id": "ADD-FIX-003", "status": "NA", "na_reason": "synthetic fixture NA reason (registered condition)"},
        ]

        def rows_from(overrides: dict[str, Any] | None = None, drop: tuple[str, ...] = (),
                      add: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
            out = []
            for r in all_pass_rows:
                if r["id"] in drop:
                    continue
                nr = dict(r)
                if overrides and r["id"] in overrides:
                    ov = overrides[r["id"]]
                    if ov is None:
                        continue
                    if isinstance(ov, dict):
                        nr = ov
                    else:
                        nr["status"] = ov
                out.append(nr)
            out.extend(add or [])
            return out

        scenarios: list[dict[str, Any]] = []

        def run_case(name: str, obs: dict[str, Any] | None, *,
                     expect_exit: int, expect_fixed: dict[str, int] | None = None,
                     expect_add: dict[str, int] | None = None,
                     expect_ex03_add: dict[str, int] | None = None,
                     expect_ex03_rule: str | None = None,
                     expect_integrity_reason: str | None = None) -> None:
            ind_path = None
            if obs is not None:
                ind_path = base / f"{name}_observation.json"
                C.safe_write_json(ind_path, obs)
            comp = run_comparator(exp_path, sub_path, ind_path, reg_path)
            parsed = comp["parsed"] or {}
            ex03 = EX03.evaluate_additional_cases(reg, obs, FIXED_IDS)
            checks: dict[str, bool] = {
                "comparator_exit_expected": comp["returncode"] == expect_exit,
                "comparator_parsed": bool(parsed),
            }
            if expect_fixed:
                fc = parsed.get("classification_counts", {})
                checks["fixed_counts_expected"] = all(fc.get(k) == v for k, v in expect_fixed.items() if v > 0 or True)
            if expect_add:
                ac = parsed.get("additional_classification_counts", {})
                checks["additional_counts_expected"] = all(ac.get(k) == v for k, v in expect_add.items() if v > 0 or True)
            if expect_ex03_add:
                checks["ex03_additional_counts_expected"] = all(
                    ex03["counts"].get(k) == v for k, v in expect_ex03_add.items() if v > 0 or True)
            if expect_ex03_rule:
                checks["ex03_rule_expected"] = any(r["rule"] == expect_ex03_rule for r in ex03["results"])
            if expect_integrity_reason:
                reasons = " ".join(parsed.get("exit_reasons", [])) + " " + \
                          json.dumps(parsed.get("independent_integrity", {}).get("integrity_reasons", []))
                checks["integrity_reason_expected"] = expect_integrity_reason in reasons
            if name == "S1_ALL_PASS":
                sep = parsed.get("set_separation", {})
                checks["set_separation"] = (sep.get("fixed_regression_count") == 3
                                            and sep.get("registered_additional_count") == 3
                                            and sep.get("mixed") is False)
                checks["fixture_only_not_result"] = parsed.get("emits_independent_verification_result") is False
            checks["ex03_registry_valid"] = ex03["registry_valid"] is True
            failed = [k for k, v in checks.items() if not v]
            scenarios.append({
                "case": name,
                "comparator_exit_code": comp["returncode"],
                "comparator_ok": parsed.get("ok"),
                "exit_reasons": parsed.get("exit_reasons"),
                "classification_counts": parsed.get("classification_counts"),
                "additional_classification_counts": parsed.get("additional_classification_counts"),
                "ex03_counts": ex03["counts"],
                "ex03_rules": [{"id": r["id"], "classification": r["classification"], "rule": r["rule"]} for r in ex03["results"]],
                "checks": checks, "passed": not failed, "failed_checks": failed,
            })

        # S1 all pass (fixed 3 PASS; additional 2 PASS + 1 approved NA)
        run_case("S1_ALL_PASS", build_observation(rows_from()),
                 expect_exit=0,
                 expect_fixed={"PASS": 3, "FAIL": 0, "BLOCK": 0, "NOT_RUN": 0},
                 expect_add={"PASS": 2, "NA": 1, "FAIL": 0, "BLOCK": 0, "NOT_RUN": 0},
                 expect_ex03_add={"PASS": 2, "NA": 1, "FAIL": 0, "BLOCK": 0, "NOT_RUN": 0})
        # S2 fixed regression FAIL
        run_case("S2_FIXED_FAIL", build_observation(rows_from({"FIX-002": "FAIL"})),
                 expect_exit=1, expect_fixed={"FAIL": 1, "PASS": 2})
        # S3 registered additional FAIL
        run_case("S3_ADDITIONAL_FAIL", build_observation(rows_from({"ADD-FIX-002": "FAIL"})),
                 expect_exit=1, expect_add={"FAIL": 1}, expect_ex03_add={"FAIL": 1})
        # S4 observation absent -> NOT_RUN
        run_case("S4_NOT_RUN", None, expect_exit=3,
                 expect_fixed={"NOT_RUN": 3}, expect_add={"NOT_RUN": 3}, expect_ex03_add={"NOT_RUN": 3})
        # S5 observation BLOCKED -> BLOCK
        run_case("S5_BLOCKED_OBSERVATION",
                 build_observation([], state="BLOCKED", block_reason="SYNTHETIC_OBSERVATION_BLOCKED"),
                 expect_exit=2, expect_fixed={"BLOCK": 3}, expect_ex03_add={"BLOCK": 3})
        # S6 unregistered additional result id -> comparator integrity BLOCK; EX-03 unregistered BLOCK
        run_case("S6_UNREGISTERED_ID",
                 build_observation(rows_from(add=[{"id": "ADD-UNREG-999", "status": "PASS"}])),
                 expect_exit=2, expect_integrity_reason="UNREGISTERED_UNEXPECTED_ID",
                 expect_ex03_add={"BLOCK": 1})
        # S7 NA without reason on NA-allowed case: comparator says NA, EX-03 BLOCK
        run_case("S7_NA_WITHOUT_REASON",
                 build_observation(rows_from({"ADD-FIX-003": {"id": "ADD-FIX-003", "status": "NA"}})),
                 expect_exit=0, expect_add={"NA": 1},
                 expect_ex03_add={"BLOCK": 1}, expect_ex03_rule="ADDITIONAL_CASE_NA_WITHOUT_REASON")
        # S8 NA on a case that does not allow NA: comparator NA, EX-03 BLOCK
        run_case("S8_NA_NOT_APPROVED",
                 build_observation(rows_from({"ADD-FIX-002": {"id": "ADD-FIX-002", "status": "NA", "na_reason": "synthetic reason"}})),
                 expect_exit=0, expect_add={"NA": 2},
                 expect_ex03_add={"BLOCK": 1}, expect_ex03_rule="ADDITIONAL_CASE_NA_NOT_APPROVED")
        # S9 missing registered additional row: comparator additional NOT_RUN, EX-03 NOT_RUN
        run_case("S9_REGISTERED_CASE_MISSING",
                 build_observation(rows_from(drop=("ADD-FIX-002",))),
                 expect_exit=3, expect_add={"NOT_RUN": 1}, expect_ex03_add={"NOT_RUN": 1})
        # S10 fixture flag false in FIXTURE_ONLY mode -> integrity BLOCK
        run_case("S10_NON_FIXTURE_OBSERVATION_IN_FIXTURE_MODE",
                 build_observation(rows_from(), fixture_only=False),
                 expect_exit=2, expect_integrity_reason="NON_FIXTURE_OBSERVATION_IN_FIXTURE_ONLY_MODE")
        # S11 observation COMPLETE claiming missing fixed rows -> comparator COMPLETE claim incomplete (exit 3)
        run_case("S11_CLAIMED_COMPLETE_MISSING_ROWS",
                 build_observation(rows_from(drop=("FIX-003",))),
                 expect_exit=3, expect_fixed={"NOT_RUN": 1})

        # Rule mapping evidence: unregistered result -> BLOCK; registration failure -> FAIL; not run -> NOT_RUN; NA w/o reason -> BLOCK
        bad_reg = copy.deepcopy(reg)
        bad_reg["cases"][0]["purpose"] = " "  # empty purpose -> registration failure (schema minLength fails)
        bad_reg["registry_sha256"] = EX03.registry_digest(bad_reg)
        ex03_reg_fail = EX03.evaluate_additional_cases(
            bad_reg, build_observation(rows_from()), FIXED_IDS)
        rule_map = {
            "unregistered_result_to_BLOCK": any(r["classification"] == "BLOCK" and r["rule"] == "UNREGISTERED_ADDITIONAL_RESULT_BLOCK"
                                                for r in EX03.evaluate_additional_cases(
                                                    reg, build_observation(rows_from(add=[{"id": "X-UNREG", "status": "PASS"}])), FIXED_IDS)["results"]),
            "registration_failure_to_FAIL": any(r["classification"] == "FAIL" and r["rule"] == "ADDITIONAL_CASE_REGISTRATION_FAILURE"
                                                for r in ex03_reg_fail["results"]),
            "not_run_to_NOT_RUN": EX03.evaluate_additional_cases(reg, None, FIXED_IDS)["counts"]["NOT_RUN"] == 3,
            "na_without_reason_to_BLOCK": any(r["classification"] == "BLOCK" and r["rule"] in
                                              ("ADDITIONAL_CASE_NA_WITHOUT_REASON", "ADDITIONAL_CASE_NA_NOT_APPROVED")
                                              for r in EX03.evaluate_additional_cases(
                                                  reg, build_observation(rows_from({"ADD-FIX-002": {"id": "ADD-FIX-002", "status": "NA"}})), FIXED_IDS)["results"]),
        }

        return {
            "record_type": "IAAS_EXECUTION_LAYER_EX09_TRACK_C_BRIDGE_RESULTS",
            "generated_at_utc": C.iso_utc(),
            "comparator": str(COMPARATOR),
            "mode": "FIXTURE_ONLY",
            "virtual_candidate": {"candidate_id": CANDIDATE_ID, "frozen_candidate_id": FROZEN_CANDIDATE_ID,
                                  "version": CANDIDATE_VERSION},
            "synthetic_expected_validation": {"returncode": r_exp["returncode"], "ok": exp_valid.get("ok"),
                                              "issues": exp_valid.get("issues")},
            "scenarios": scenarios,
            "rule_mapping": rule_map,
            "all_passed": all(s["passed"] for s in scenarios) and all(rule_map.values())
                          and r_exp["returncode"] == 0 and exp_valid.get("ok") is True,
        }
    finally:
        shutil.rmtree(base, ignore_errors=True)


def dir_snapshot(root: Path) -> dict[str, Any]:
    files = {}
    for dp, _dn, fn in os_walk(root):
        import os
        for f in fn:
            fp = Path(dp) / f
            files[fp.relative_to(root).as_posix()] = C.sha256_file(fp)
    return {"file_count": len(files), "aggregate_sha256": C.canonical_sha256(files), "files": files}


def os_walk(root: Path):
    import os
    return os.walk(root)


def track_b_readonly_check() -> dict[str, Any]:
    before = dir_snapshot(E2E_V012_DIR)
    res = C.run_tool([str(B_VERIFIER), "--input-dir", str(E2E_V012_DIR)], timeout=120)
    after = dir_snapshot(E2E_V012_DIR)
    parsed = None
    try:
        parsed = json.loads(res["stdout"])
    except Exception:
        parsed = None
    changed = sorted(k for k in before["files"] if after["files"].get(k) != before["files"][k])
    summary = (parsed or {}).get("summary", {}) if isinstance(parsed, dict) else {}
    c10 = {}
    if isinstance(parsed, dict):
        c10 = parsed.get("ei_v01_mandatory_counters", {}).get("counters", {}).get("additional_cost_usd", {}) or {}
    display_record = {
        "record_type": "IAAS_EXECUTION_LAYER_DISPLAY_RECORD",
        "resource_observation": {
            "source": "EXECUTION_LAYER_SUPERVISOR_RUSAGE_AND_TEMP_MONITOR",
            "observed": False,
            "wall_ms": None,
            "ru_maxrss_kib": None,
            "ru_utime_s": None,
            "ru_stime_s": None,
            "temp_files_peak": 0,
            "temp_bytes_peak": 0,
            "unobserved_items": ["no_synthetic_child_run_in_this_bridge_record (Track B-R1 read-only reuse only)"],
        },
        "cost_display_reference": {
            "source": "TRACK_B_R1_FROZEN_EVIDENCE_VERIFIER_READ_ONLY",
            "is_actual_charge_measurement": False,
            "expected": {"value": int(c10.get("applicable_count", -1)),
                         "meaning": "Track B-R1 비용 관측 단위 기대 건수(registry/applicable units), 실제 청구액 아님"},
            "discovered": {
                "value": int(c10.get("synthetic_execution_report_claims_discovered", 0))
                         + int(c10.get("synthetic_input_cost_parameters_discovered", 0)),
                "detail": {
                    "synthetic_execution_report_claims_discovered": c10.get("synthetic_execution_report_claims_discovered"),
                    "synthetic_input_cost_parameters_discovered": c10.get("synthetic_input_cost_parameters_discovered"),
                    "registry_unit_count": c10.get("registry_unit_count"),
                },
            },
            "observed_valid": {"value": int(c10.get("observed_ok_count", -1)),
                               "meaning": "관측 가능한 유효 관측 건수(observed_ok_count). 실제 과금 관측 단위 1개는 UNOBSERVED로 정상 0 대체 금지."},
            "note": (c10.get("scope_limitation") or
                     "Track B-R1 비용 표시 필드는 읽기 전용 참조이며 이 실행 계층의 resource_observation과 분리한다."),
        },
    }
    display_schema_obj, derr, _s, _b = C.load_json_strict(DISPLAY_SCHEMA)
    display_issues = [] if (derr or not isinstance(display_schema_obj, dict)) else \
        EX01.validate_schema_subset(display_record, display_schema_obj)
    cost_fields = {
        "applicable_count": c10.get("applicable_count"),
        "registry_unit_count": c10.get("registry_unit_count"),
        "observed_count": c10.get("observed_count"),
        "observed_ok_count": c10.get("observed_ok_count"),
        "unobservable_count": c10.get("unobservable_count"),
        "synthetic_execution_report_claims_discovered": c10.get("synthetic_execution_report_claims_discovered"),
        "synthetic_input_cost_parameters_discovered": c10.get("synthetic_input_cost_parameters_discovered"),
        "aggregation_result": c10.get("aggregation_result"),
    }
    checks = {
        "verifier_returncode_0": res["returncode"] == 0,
        "verdict_pass": (parsed or {}).get("verdict") == "PASS",
        "failure_count_0": (parsed or {}).get("failure_count") == 0,
        "block_count_0": (parsed or {}).get("block_count") == 0,
        "read_only_input_unchanged": not changed and before["aggregate_sha256"] == after["aggregate_sha256"],
        "no_product_reexecution": True,
        "display_schema_valid": not display_issues,
        "cost_fields_separated_from_resource": True,
    }
    return {
        "record_type": "IAAS_EXECUTION_LAYER_EX09_TRACK_B_READONLY_CHECK",
        "generated_at_utc": C.iso_utc(),
        "verifier": str(B_VERIFIER),
        "input_dir": str(E2E_V012_DIR),
        "verifier_returncode": res["returncode"],
        "verifier_verdict": (parsed or {}).get("verdict"),
        "failure_count": (parsed or {}).get("failure_count"),
        "block_count": (parsed or {}).get("block_count"),
        "summary": summary,
        "input_files_unchanged": not changed and before["aggregate_sha256"] == after["aggregate_sha256"],
        "input_dir_before_aggregate_sha256": before["aggregate_sha256"],
        "input_dir_after_aggregate_sha256": after["aggregate_sha256"],
        "changed_files": changed,
        "cost_display_fields_track_b_r1": cost_fields,
        "cost_display_separation": {
            "display_record": display_record,
            "display_schema_issues": display_issues,
            "rule": "resource_observation(실행 계층 자체 wall/rusage/temp 관측) ↔ cost_display_reference(Track B-R1 비용 표시: expected/discovered/observed_valid) 완전 분리, 실제 청구액 아님",
        },
        "checks": checks,
        "passed": all(checks.values()),
        "note": "Track B-R1은 읽기 전용 결과 재사용·계약 검증만 수행. 실제 제품 복합 장애 재실행 없음.",
    }


def main(argv: list[str] | None = None) -> int:
    cr1 = run_scenarios()
    b = track_b_readonly_check()
    out = {"track_c_r1_bridge": cr1, "track_b_r1_readonly": b, "all_passed": cr1["all_passed"] and b["passed"]}
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if out["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
