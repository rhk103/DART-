#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""READINESS-01-R4 — RR-01~76 필수 합성·정적 검증 매트릭스 실행기.

- RR-01~44 (R1 유지) + RR-45~60 (R2 유지) + RR-61~72 (R3 유지) + RR-73~76 (R4 신규: RDR4-N01/N02/OBS-01 — results_dir 상태 오류·재측정 완료 결합·고정 필수 출력 집합·시험 집합 완전성).
- RR 등록·결과·추적표·필수 6그룹·제품 계약 동등성 상태를 실행기 자체가 검증하며 누락·중복·생성 오류 시 rc != 0 으로 비정상 종료한다(RDR4-OBS-01).
- 제품 663건은 실행하지 않는다(product_execution_count = 0). 모든 합성 실행은 실제품 ID 체계를 쓰는
  전용 fixture(109-ID E2E, 130-ID Mailbox)와 시나리오별 임시 디렉터리(/workspace/.tmp/iaas_readiness_r4/work)에서만 수행한다.
- 산출물: rr-01-76-results.json, rr-traceability.json, final-evidence-acceptance-negative-results.json, evidence/*.json
"""
from __future__ import annotations

import copy
import importlib.util
import json
import os
import shutil
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

R4_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(R4_DIR))

import candidate_validator as V  # noqa: E402
import r4_harness as H  # noqa: E402
import hash_verify_r4 as HV  # noqa: E402
import product_contract_parity as PCP  # noqa: E402

OLD_DIR = Path("/workspace/downloads/iaas-independent-execution-readiness-01")
OLD_CANDIDATE_PATH = OLD_DIR / "real-execution-approval-candidate.json"
OLD_WRAPPER = OLD_DIR / "e2e_109_collector_wrapper.draft.py"
R1_DIR = Path("/workspace/downloads/iaas-independent-execution-readiness-01-r1")
R1_E2E_WRAPPER = R1_DIR / "e2e_109_collector_wrapper.py"
R1_MAILBOX_WRAPPER = R1_DIR / "mailbox_130_collector_wrapper.py"
CANDIDATE_PATH = R4_DIR / "real-execution-approval-candidate.r4.json"
ADAPTER_RESULTS = Path("/workspace/downloads/iaas-exec-adapter-v011/test-results.json")
E2E_FROZEN_SCRIPT = Path("/workspace/downloads/iaas-offline-e2e-integration-01-v012/e2e_integration_tests.py")
EVIDENCE_DIR = R4_DIR / "evidence"

CAND = json.loads(CANDIDATE_PATH.read_text(encoding="utf-8"))
OLD_CAND = json.loads(OLD_CANDIDATE_PATH.read_text(encoding="utf-8"))
TESTS: list[dict] = []

# ---- RDR4-OBS-01: 기대 RR ID 집합 상수화(총 76개) + 실행기 자체 완전성 검증 ----
EXPECTED_RR_TOTAL = 76
EXPECTED_RR_IDS: list[str] = [f"RR-{i:02d}" for i in range(1, EXPECTED_RR_TOTAL + 1)]
EXPECTED_FINAL_EVIDENCE_GROUPS: list[str] = ["RR-61", "RR-62", "RR-63", "RR-64", "RR-65", "RR-72"]


def evaluate_suite_integrity(*, registered_ids, result_ids, trace_ids, final_evidence_groups,
                             parity_status=None) -> list[str]:
    """RDR4-OBS-01: 시험 등록·결과·추적표·필수 6그룹·제품 계약 동등성 상태의 완전성 검증.

    누락·중복·불일치·생성 오류가 있으면 오류 코드 목록을 반환한다(빈 목록 = 정상).
    """
    errors: list[str] = []
    reg = list(registered_ids or [])
    res = list(result_ids or [])
    trc = list(trace_ids or [])
    groups = list(final_evidence_groups or [])

    def _dups(seq):
        seen = set()
        out = []
        for x in seq:
            if x in seen and x not in out:
                out.append(x)
            seen.add(x)
        return out

    for x in _dups(reg):
        errors.append(f"REGISTERED_DUPLICATE:{x}")
    for x in _dups(res):
        errors.append(f"RESULT_DUPLICATE:{x}")
    for x in _dups(trc):
        errors.append(f"TRACE_DUPLICATE:{x}")
    reg_set, exp_set = set(reg), set(EXPECTED_RR_IDS)
    for x in sorted(exp_set - reg_set):
        errors.append(f"REGISTERED_MISSING:{x}")
    for x in sorted(reg_set - exp_set):
        errors.append(f"REGISTERED_UNEXPECTED:{x}")
    res_set, trc_set = set(res), set(trc)
    for x in sorted(reg_set - res_set):
        errors.append(f"RESULT_MISSING:{x}")
    for x in sorted(res_set - reg_set):
        errors.append(f"RESULT_UNEXPECTED:{x}")
    for x in sorted(reg_set - trc_set):
        errors.append(f"TRACE_MISSING:{x}")
    for x in sorted(trc_set - reg_set):
        errors.append(f"TRACE_UNEXPECTED:{x}")
    for g in EXPECTED_FINAL_EVIDENCE_GROUPS:
        if g not in groups:
            errors.append(f"FINAL_EVIDENCE_GROUP_MISSING:{g}")
    if parity_status is not None and parity_status != "PASS":
        errors.append(f"PARITY_STATUS_NOT_PASS:{parity_status}")
    return errors


def _suite_integrity_spec_mode(spec_path: str) -> int:
    """RR-76 자체 검증용 CLI: 시뮬레이션 스펙으로 실행기 완전성 판정만 수행하고 rc 로 반환한다."""
    spec = json.loads(Path(spec_path).read_text(encoding="utf-8"))
    errs = evaluate_suite_integrity(
        registered_ids=spec.get("registered_ids"), result_ids=spec.get("result_ids"),
        trace_ids=spec.get("trace_ids"), final_evidence_groups=spec.get("final_evidence_groups"),
        parity_status=spec.get("parity_status"))
    print(json.dumps({"ok": not errs, "errors": errs}, ensure_ascii=False))
    return 0 if not errs else 1


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def test(rr_id: str, title: str, requirement: str, related: list[str], evidence_refs: list[str] | None = None):
    def deco(fn):
        TESTS.append({"rr_id": rr_id, "title": title, "requirement": requirement,
                      "related_findings": related, "evidence_refs": evidence_refs or [], "fn": fn})
        return fn
    return deco


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def scenario_manifest(sc: dict, kind: str = "e2e"):
    if kind == "e2e":
        mp = Path(sc["slots"]["out_dir"]) / "e2e-collector-manifest.json"
    else:
        mp = Path(sc["slots"]["results_file"]).parent / "mailbox-collector-manifest.json"
    if not mp.is_file():
        return None
    return json.loads(mp.read_text(encoding="utf-8"))


# ---- cached normal runs ----
_NORMAL = {}


def e2e_normal() -> tuple[dict, dict, dict]:
    if "e2e" not in _NORMAL:
        sc = H.e2e_scenario("rr_e2e_normal")
        r = H.run(H.e2e_cmd(sc))
        m = scenario_manifest(sc, "e2e")
        _NORMAL["e2e"] = (sc, r, m)
    return _NORMAL["e2e"]


def mb_normal() -> tuple[dict, dict, dict]:
    if "mailbox" not in _NORMAL:
        sc = H.mailbox_scenario("rr_mb_normal")
        r = H.run(H.mailbox_cmd(sc))
        m = scenario_manifest(sc, "mailbox")
        _NORMAL["mailbox"] = (sc, r, m)
    return _NORMAL["mailbox"]


def e2e_run(name: str, fault: str | None = None, *, extra_cli=None, frozen_args=None, override=None,
            env_extra=None, prepare=None, post_override=None):
    sc = H.e2e_scenario(name)
    if prepare:
        prepare(sc)
    env = {"IAAS_SYNTH_FAULT": fault} if fault else {}
    if env_extra:
        env.update(env_extra)
    r = H.run(H.e2e_cmd(sc, extra_cli=extra_cli, frozen_args=frozen_args, override=override), env_extra=env)
    m = scenario_manifest(sc, "e2e")
    return sc, r, m


def mb_run(name: str, fault: str | None = None, *, extra_cli=None, frozen_args=None, override=None,
           env_extra=None, prepare=None):
    sc = H.mailbox_scenario(name)
    if prepare:
        prepare(sc)
    env = {"IAAS_SYNTH_FAULT": fault} if fault else {}
    if env_extra:
        env.update(env_extra)
    r = H.run(H.mailbox_cmd(sc, extra_cli=extra_cli, frozen_args=frozen_args, override=override), env_extra=env)
    m = scenario_manifest(sc, "mailbox")
    return sc, r, m


def err_of(r: dict):
    j = H.last_json_line(r["stderr"])
    return (j or {}).get("error"), (j or {})


def cond_false(m: dict) -> list[str]:
    return [k for k, v in (m or {}).get("manifest_ok_conditions", {}).items() if not v]


# =========================================================================== #
# RR-01 .. RR-10  (E2E 내부 재진입 및 실패 전달)
# =========================================================================== #
@test("RR-01", "합성 전용 핀을 이용한 실제 정책 분기", "합성 전용 fixture pin-set 으로 실제 핀 검사·금지 인수·경로 경계 분기를 동일 통과", ["RDR1-N04"])
def rr01():
    sc, r, m = e2e_normal()
    synth_pin = json.loads(Path(sc["pin_set_path"]).read_text(encoding="utf-8"))
    # (a) 실 제품 경로를 가리키는 합성 pin-set 은 거부되어야 한다
    sc2 = H.e2e_scenario("rr01_realpath_pinset")
    ps = json.loads(Path(sc2["pin_set_path"]).read_text(encoding="utf-8"))
    ps["slots"]["frozen_dir"] = "/workspace/downloads/iaas-offline-e2e-integration-01-v012"
    ps["slots"]["expected_ids_file"] = "/workspace/downloads/iaas-verify-prep-track-c-independent-prep/expected-test-ids.json"
    H.write_json(Path(sc2["pin_set_path"]), ps)
    r2 = H.run(H.e2e_cmd(sc2))
    e2, _ = err_of(r2)
    obs = {
        "pin_set_mode": synth_pin.get("mode"),
        "pins_ok": m["pins_ok"], "all_pin_match": all(v.get("pin_match") for k, v in m["frozen_pins"].items()),
        "synthetic_validation_mode": m["wrapper"]["synthetic_validation_mode"],
        "top_level_forbidden_arg_branch_enforced": m["manifest_ok_conditions"]["original_exit_code_zero"] is True,
        "real_product_path_pin_set_rc": r2["rc"], "real_product_path_pin_set_error": e2,
        "real_product_path_pin_set_refused": bool(r2["rc"] == 64 and e2 == "SYNTHETIC_PIN_SET_TARGETS_REAL_PRODUCT_PATH"),
        "no_unpinned_flag_option": True,
    }
    mod = load_module(H.E2E_WRAPPER, "e2e_wrapper_rr01")
    cli_opts = [o for a in mod.build_parser()._actions for o in a.option_strings]
    obs["cli_options"] = cli_opts
    obs["no_unpinned_flag_option"] = ("--allow-unpinned-source-for-synthetic-validation" not in cli_opts)
    obs["pin_set_option_requires_synthetic_mode"] = ("--pin-set" in cli_opts)
    ok = (m["pins_ok"] is True and obs["all_pin_match"] and obs["synthetic_validation_mode"] is True
          and obs["real_product_path_pin_set_refused"] and obs["no_unpinned_flag_option"])
    return ok, obs


@test("RR-02", "정상 최상위 요청", "허용된 합성 범위에서 최상위 정상 요청이 성공", ["RDR1-N01", "RDR1-N04"])
def rr02():
    sc, r, m = e2e_normal()
    obs = {"rc": r["rc"], "manifest_ok": m["manifest_ok"], "collector_status": m["outcome"]["collector_validation_status"],
           "final_exit_code": m["outcome"]["final_exit_code"], "collected": m["collection_contract_109"]["collected"],
           "set_equal": m["collection_contract_109"]["set_equal"], "all_pass": m["collection_contract_109"]["all_pass"],
           "top_level_frozen_args": m["frozen_args"]}
    ok = (r["rc"] == 0 and m["manifest_ok"] is True and obs["collector_status"] == "PASS"
          and obs["collected"] == 109 and obs["set_equal"] and obs["all_pass"])
    return ok, obs


@test("RR-03", "최상위 --no-out", "최상위 요청의 --no-out 은 항상 차단", ["RDR1-N01"])
def rr03():
    sc, r, m = e2e_run("rr03_top_no_out", frozen_args=["--no-out"])
    e, j = err_of(r)
    files = sorted(os.listdir(sc["slots"]["out_dir"]))
    obs = {"rc": r["rc"], "error": e, "out_dir_files": files, "manifest_written": m is not None}
    ok = (r["rc"] == 64 and e == "FORBIDDEN_FROZEN_ARGS_NO_OUT_OR_SIMULATE_FAIL_AT_TOP_LEVEL" and files == [] and m is None)
    return ok, obs


@test("RR-04", "최상위 --simulate-fail", "최상위 요청의 --simulate-fail 은 항상 차단", ["RDR1-N01"])
def rr04():
    sc, r, m = e2e_run("rr04_top_simfail", frozen_args=["--simulate-fail"])
    e, _ = err_of(r)
    files = sorted(os.listdir(sc["slots"]["out_dir"]))
    obs = {"rc": r["rc"], "error": e, "out_dir_files": files, "manifest_written": m is not None}
    ok = (r["rc"] == 64 and e == "FORBIDDEN_FROZEN_ARGS_NO_OUT_OR_SIMULATE_FAIL_AT_TOP_LEVEL" and files == [] and m is None)
    return ok, obs


@test("RR-05", "정상 SUITE-02 내부 재진입", "구조적 토큰 계약으로 내부 재진입이 허용되고 자식 종료코드 1 이 관측됨", ["RDR1-N01"])
def rr05():
    sc, r, m = e2e_normal()
    nested = m["nested_invocations"]
    state_dir = Path(sc["slots"]["state_dir"])
    child_pid = nested["child_pids"][0] if nested["child_pids"] else None
    child_state_file = state_dir / f"e2e_nested_child_{child_pid}.json" if child_pid else None
    child_state = json.loads(child_state_file.read_text(encoding="utf-8")) if child_state_file and child_state_file.is_file() else None
    cond = m["collection_contract_109"]["order_equal_to_expected"]
    obs = {"attempts": nested["attempts"], "spawned": nested["spawned"], "exited": nested["exited"],
           "child_pids": nested["child_pids"], "child_returncodes": nested["child_returncodes"],
           "child_state_file_exists": bool(child_state_file and child_state_file.is_file()),
           "child_state_original_exit_code": (child_state or {}).get("original_exit_code"),
           "event_types": [e["event"] for e in nested["events"]],
           "consumed_file_exists": m["reentry_contract"]["consumed_file_exists"],
           "suite02_row_pass": m["manifest_ok_conditions"]["nested_suite02_row_pass"],
           "reentry_token_sha_only_recorded": "token_sha256" in m["reentry_contract"] and "token" not in m["reentry_contract"]}
    ok = (nested["attempts"] == 1 and nested["spawned"] == 1 and nested["exited"] == 1
          and nested["child_returncodes"] == [1] and obs["child_state_file_exists"]
          and obs["child_state_original_exit_code"] == 1 and obs["consumed_file_exists"]
          and obs["suite02_row_pass"] is True and obs["reentry_token_sha_only_recorded"])
    return ok, obs


def craft_e2e_reentry_contract(sc: dict, token: str) -> float:
    state = Path(sc["slots"]["state_dir"])
    state.mkdir(parents=True, exist_ok=True)
    pin_sha = H.sha256_file(Path(sc["pin_set_path"]))
    rec = {
        "record_type": "IAAS_E2E_INTERNAL_REENTRY_CONTRACT",
        "token_sha256": H.sha256_bytes(token.encode("utf-8")),
        "parent_pid": os.getpid(),
        "allowed_frozen_args": ["--simulate-fail", "--no-out"],
        "paths": {k: sc["slots"][k] for k in ("frozen_dir", "out_dir", "temp_root", "config_dir", "state_dir", "expected_ids_file")},
        "pin_set_identity": pin_sha, "pin_set_sha256": pin_sha,
        "wrapper_sha256": H.sha256_file(H.E2E_WRAPPER), "created_at_utc": now_utc(),
    }
    H.write_json(state / "e2e_reentry_contract.json", rec)
    return 1


@test("RR-06", "잘못된 내부 재진입 인수", "허용된 정확 조합이 아니면 내부 재진입 차단(구조적 계약)", ["RDR1-N01", "RDR1-N04"])
def rr06():
    token = "a" * 64
    # (a) 계약은 유효하지만 인수 조합이 틀림 → exit 64, 쓰기 0
    sc = H.e2e_scenario("rr06_bad_internal_args")
    craft_e2e_reentry_contract(sc, token)
    env = {"IAAS_E2E_INTERNAL_REENTRY": "1", "IAAS_E2E_INTERNAL_REENTRY_TOKEN": token}
    r1 = H.run(H.e2e_cmd(sc, frozen_args=["--simulate-fail"]), env_extra=env)
    e1, _ = err_of(r1)
    r2 = H.run(H.e2e_cmd(sc, frozen_args=["--simulate-fail", "--no-out", "--extra"]), env_extra=env)
    e2, _ = err_of(r2)
    consumed = (Path(sc["slots"]["state_dir"]) / "e2e_reentry_consumed.json").exists()
    out_files = sorted(os.listdir(sc["slots"]["out_dir"]))
    # (b) 프록시 단위: 동결 스크립트 호출 중 잘못된 인수 → DENY, real.run 호출 0
    mod = load_module(H.E2E_WRAPPER, "e2e_wrapper_rr06")

    class FakeReal:
        def __init__(self):
            self.run_calls = 0
        def run(self, *a, **k):
            self.run_calls += 1
            return "SHOULD_NOT_RUN"
    fake = FakeReal()
    rec = {"attempts": 0, "spawned": 0, "exited": 0, "child_pids": [], "child_returncodes": [], "timeouts": 0,
           "spawn_failures": 0, "uncertain": 0, "denied": 0, "passthrough_calls": 0,
           "fallback_original_execution_count": 0, "events": []}
    proxy = mod._SubprocessProxy(fake, E2E_FROZEN_SCRIPT, ["REDIRECTED"], "tok", rec)
    denied = False
    try:
        proxy.run(["python3", "-I", "-B", "-S", str(E2E_FROZEN_SCRIPT), "--simulate-fail"])
    except PermissionError as exc:
        denied = "WRAPPER_NESTED_INVOCATION_DENIED" in str(exc)
    obs = {"case_a_missing_no_out": {"rc": r1["rc"], "error": e1},
           "case_b_extra_arg": {"rc": r2["rc"], "error": e2},
           "consumed_claimed": consumed, "out_files": out_files,
           "proxy_malformed_denied": denied, "proxy_real_run_calls": fake.run_calls,
           "proxy_denied_count": rec["denied"],
           "proxy_event": [e["event"] for e in rec["events"]]}
    ok = (r1["rc"] == 64 and e1 == "INVALID_INTERNAL_REENTRY_ARGS"
          and r2["rc"] == 64 and e2 == "INVALID_INTERNAL_REENTRY_ARGS"
          and not consumed and out_files == [] and denied and fake.run_calls == 0 and rec["denied"] == 1)
    return ok, obs


@test("RR-07", "중첩 실행 시간 초과", "timeout 시 EXECUTION_UNCERTAIN 보존·원본 추가 실행 0", ["RDR1-N02"])
def rr07():
    sc, r, m = e2e_run("rr07_nested_timeout", fault="nested_timeout")
    nested = m["nested_invocations"]
    timeout_events = [e for e in nested["events"] if e["event"] == "NESTED_REENTRY_TIMEOUT"]
    obs = {"rc": r["rc"], "manifest_ok": m["manifest_ok"], "collector_status": m["outcome"]["collector_validation_status"],
           "execution_uncertain": m["outcome"]["execution_uncertain"], "final_exit_code": m["outcome"]["final_exit_code"],
           "timeouts": nested["timeouts"], "attempts": nested["attempts"], "spawned": nested["spawned"],
           "child_pids": nested["child_pids"], "timeout_event": timeout_events[:1],
           "fallback_original_execution_count": nested["fallback_original_execution_count"],
           "bad_conditions": cond_false(m)}
    ok = (m["manifest_ok"] is False and obs["collector_status"] == "FAIL_EXECUTION_UNCERTAIN"
          and nested["timeouts"] == 1 and nested["attempts"] == 1 and nested["spawned"] == 1
          and len(nested["child_pids"]) == 1 and nested["child_pids"][0] > 0
          and nested["fallback_original_execution_count"] == 0
          and obs["final_exit_code"] != 0 and timeout_events and timeout_events[0]["execution_state"] == "EXECUTION_UNCERTAIN")
    return ok, obs


@test("RR-08", "프로세스 생성 오류", "재진입 명령 spawn 오류 시 원본 fallback 0", ["RDR1-N02"])
def rr08():
    mod = load_module(H.E2E_WRAPPER, "e2e_wrapper_rr08")

    class FakeReal:
        def __init__(self):
            self.run_calls = 0
            self.popen_calls = 0
        class TimeoutExpired(Exception):
            pass
        class CalledProcessError(Exception):
            pass
        def Popen(self, *a, **k):
            self.popen_calls += 1
            raise OSError("simulated process spawn failure")
        def run(self, *a, **k):
            self.run_calls += 1
            return "ORIGINAL_EXECUTED"
    fake = FakeReal()
    rec = {"attempts": 0, "spawned": 0, "exited": 0, "child_pids": [], "child_returncodes": [], "timeouts": 0,
           "spawn_failures": 0, "uncertain": 0, "denied": 0, "passthrough_calls": 0,
           "fallback_original_execution_count": 0, "events": []}
    proxy = mod._SubprocessProxy(fake, E2E_FROZEN_SCRIPT, ["REDIRECTED"], "tok", rec)
    raised = None
    try:
        proxy.run(["python3", "-I", "-B", "-S", str(E2E_FROZEN_SCRIPT), "--simulate-fail", "--no-out"])
    except OSError as exc:
        raised = str(exc)
    obs = {"raised": raised, "attempts": rec["attempts"], "spawn_failures": rec["spawn_failures"],
           "fallback_original_execution_count": rec["fallback_original_execution_count"],
           "fake_run_calls_original": fake.run_calls, "fake_popen_calls": fake.popen_calls,
           "events": [e["event"] for e in rec["events"]]}
    ok = (raised is not None and rec["spawn_failures"] == 1 and rec["fallback_original_execution_count"] == 0
          and fake.run_calls == 0 and fake.popen_calls == 1 and "NESTED_REENTRY_SPAWN_FAILED" in obs["events"])
    return ok, obs


@test("RR-09", "중첩 자식 잘못된 실패 수", "자식이 잘못된 실패 수(fail=0) 보고 시 수집기 성공 불인정", ["RDR1-N01"])
def rr09():
    sc, r, m = e2e_run("rr09_child_bad_summary", fault="child_bad_summary")
    obs = {"rc": r["rc"], "manifest_ok": m["manifest_ok"], "final_exit_code": m["outcome"]["final_exit_code"],
           "nested_child_rc": m["nested_invocations"]["child_returncodes"],
           "nested_suite02_row_pass": m["manifest_ok_conditions"]["nested_suite02_row_pass"],
           "checks_rows_fields_ok": m["manifest_ok_conditions"]["checks_rows_fields_ok"],
           "bad_conditions": cond_false(m)}
    ok = (m["manifest_ok"] is False and obs["nested_suite02_row_pass"] is False
          and obs["final_exit_code"] != 0 and obs["rc"] != 0)
    return ok, obs


@test("RR-10", "manifest_ok=false, 원본 rc=0", "원본 종료코드 0 이어도 manifest_ok=false 이면 최종 실패 종료", ["RDR1-N03"])
def rr10():
    sc, r, m = e2e_run("rr10_rc0_manifest_false", fault="fake_readback")
    obs = {"rc": r["rc"], "original_exit_code": m["outcome"]["original_exit_code"],
           "manifest_ok": m["manifest_ok"], "final_exit_code": m["outcome"]["final_exit_code"],
           "collector_status": m["outcome"]["collector_validation_status"],
           "bad_conditions": cond_false(m)}
    ok = (obs["original_exit_code"] == 0 and m["manifest_ok"] is False and obs["final_exit_code"] != 0
          and obs["collector_status"] == "FAIL")
    return ok, obs


# =========================================================================== #
# RR-11 .. RR-24  (결과 무결성 및 관측)
# =========================================================================== #
@test("RR-11", "기대 ID 파일 미존재", "기대 ID 파일 미존재 시 실행 전 차단(exit 78, 쓰기 0)", ["RDR1-N07"])
def rr11():
    sc, r, m = e2e_run("rr11_expected_ids_missing", prepare=lambda sc: os.unlink(sc["exp_path"]))
    e, _ = err_of(r)
    obs = {"rc": r["rc"], "error": e, "out_dir_files": sorted(os.listdir(sc["slots"]["out_dir"])),
           "manifest_written": m is not None, "config_dir_exists": Path(sc["slots"]["config_dir"]).exists(),
           "state_dir_exists": Path(sc["slots"]["state_dir"]).exists()}
    ok = (r["rc"] == 78 and e == "EXPECTED_IDS_FILE_MISSING" and obs["out_dir_files"] == []
          and m is None and not obs["config_dir_exists"] and not obs["state_dir_exists"])
    return ok, obs


@test("RR-12", "기대 ID 파일 핀 불일치", "기대 ID 파일 핀 불일치 시 실행 전 차단(exit 78, 쓰기 0)", ["RDR1-N07"])
def rr12():
    def prep(sc):
        p = Path(sc["exp_path"])
        first = H.e2e_expected_ids()[0]
        p.write_text(p.read_text(encoding="utf-8").replace(first, first + "-X"), encoding="utf-8")
    sc, r, m = e2e_run("rr12_expected_ids_mismatch", prepare=prep)
    e, _ = err_of(r)
    obs = {"rc": r["rc"], "error": e, "out_dir_files": sorted(os.listdir(sc["slots"]["out_dir"])),
           "manifest_written": m is not None}
    ok = (r["rc"] == 78 and e == "EXPECTED_IDS_FILE_PIN_MISMATCH" and obs["out_dir_files"] == [] and m is None)
    return ok, obs


@test("RR-13", "109개 구조의 합성 ID 정상 수집", "109개 합성 ID 전수 수집·집합/상태/상세 확인", ["RDR1-N03", "RDR1-N06"])
def rr13():
    sc, r, m = e2e_normal()
    c = m["collection_contract_109"]
    obs = {"collected": c["collected"], "expected_total": c["expected_total"], "set_equal": c["set_equal"],
           "missing": c["missing"], "unexpected": c["unexpected"], "duplicates": c["duplicates"],
           "status_counts": c["status_counts"], "all_pass": c["all_pass"],
           "checks_rows_fields_ok": c["checks_rows_fields_ok"],
           "recomputed_integrity_ok": c["recomputed_integrity_ok"],
           "recomputed_summary_matches": c["recomputed_summary_matches"],
           "readback_ok": c["readback"]["ok"], "integrity_ok_after_readback": c["integrity_ok_after_readback"],
           "outputs_exist": {k: v["exists"] for k, v in m["outputs"].items()},
           "loaded_obs_count": len(c["observed_ids"] or [])}
    ok = (c["collected"] == 109 and c["expected_total"] == 109 and c["set_equal"] is True
          and c["missing"] == [] and c["unexpected"] == [] and c["duplicates"] == []
          and c["status_counts"] == {"PASS": 109} and c["all_pass"] is True
          and c["checks_rows_fields_ok"] is True and c["recomputed_integrity_ok"] is True
          and c["recomputed_summary_matches"] is True and c["readback"]["ok"] is True
          and c["integrity_ok_after_readback"] is True and all(obs["outputs_exist"].values())
          and obs["loaded_obs_count"] == 109)
    return ok, obs


@test("RR-14", "개수 유지·중복 ID", "중복 ID(개수 유지) 차단", ["RDR1-N06"])
def rr14():
    sc, r, m = e2e_run("rr14_duplicate_id", fault="dup_id")
    c = m["collection_contract_109"]
    obs = {"manifest_ok": m["manifest_ok"], "final_exit_code": m["outcome"]["final_exit_code"],
           "collected": c["collected"], "duplicates": c["duplicates"], "set_equal": c["set_equal"],
           "missing": c["missing"], "bad_conditions": cond_false(m)}
    dup_id = H.e2e_expected_ids()[1]
    ok = (m["manifest_ok"] is False and c["duplicates"] and dup_id in c["duplicates"]
          and c["set_equal"] is False and obs["final_exit_code"] != 0)
    return ok, obs


@test("RR-15", "누락·예상 밖 ID", "누락 ID / 예상 밖 ID 차단", ["RDR1-N06"])
def rr15():
    sc_m, r_m, m_m = e2e_run("rr15_missing_id", fault="missing_id")
    sc_u, r_u, m_u = e2e_run("rr15_unexpected_id", fault="unexpected_id")
    cm, cu = m_m["collection_contract_109"], m_u["collection_contract_109"]
    obs = {"missing_case": {"manifest_ok": m_m["manifest_ok"], "missing": cm["missing"], "final": m_m["outcome"]["final_exit_code"]},
           "unexpected_case": {"manifest_ok": m_u["manifest_ok"], "unexpected": cu["unexpected"], "missing": cu["missing"],
                               "final": m_u["outcome"]["final_exit_code"]}}
    dropped = H.e2e_expected_ids()[3]
    ok = (m_m["manifest_ok"] is False and dropped in cm["missing"]
          and m_u["manifest_ok"] is False and "UNEXPECTED-ID-999" in cu["unexpected"]
          and obs["missing_case"]["final"] != 0 and obs["unexpected_case"]["final"] != 0)
    return ok, obs


@test("RR-16", "순서 차이", "관측 순서 원형 보존 + 순서 차이 별도 기록(판정은 집합 기준)", ["RDR1-N06"])
def rr16():
    sc, r, m = e2e_normal()
    c = m["collection_contract_109"]
    exp_ids = H.e2e_expected_ids()
    registration_order = exp_ids[1:108] + [exp_ids[0], "SUITE-01-EXPECTED-IDS-AND-RESULT-INTEGRITY"]
    obs = {"order_equal_to_expected": c["order_equal_to_expected"],
           "observed_ids_preserved_verbatim": c["observed_ids"] == registration_order,
           "observed_first_3": c["observed_ids"][:3], "observed_last_2": c["observed_ids"][-2:],
           "expected_first_3": H.e2e_expected_ids()[:3],
           "order_difference_positions_count": c["order_difference"]["positions_count"],
           "order_difference_first_positions": c["order_difference"]["first_positions"][:3],
           "manifest_ok_still_true": m["manifest_ok"], "set_equal": c["set_equal"]}
    ok = (c["order_equal_to_expected"] is False and obs["observed_ids_preserved_verbatim"] is True
          and c["observed_ids"] != H.e2e_expected_ids() and c["order_difference"]["positions_count"] > 0
          and len(c["order_difference"]["first_positions"]) > 0 and m["manifest_ok"] is True and c["set_equal"] is True)
    return ok, obs


@test("RR-17", "detail 누락", "PASS 행 detail 누락 차단", ["RDR1-N06"])
def rr17():
    sc, r, m = e2e_run("rr17_detail_missing", fault="detail_missing")
    rv = m["collection_contract_109"]["rows_validation"]
    obs = {"manifest_ok": m["manifest_ok"], "checks_rows_fields_ok": m["manifest_ok_conditions"]["checks_rows_fields_ok"],
           "rows_errors_sample": rv["errors"][:5], "final_exit_code": m["outcome"]["final_exit_code"],
           "bad_conditions": cond_false(m)}
    ok = (m["manifest_ok"] is False and m["manifest_ok_conditions"]["checks_rows_fields_ok"] is False
          and any("pass_row_detail_missing" in e for e in rv["errors"]) and obs["final_exit_code"] != 0)
    return ok, obs


@test("RR-18", "truncated=true", "행 truncated=true 차단", ["RDR1-N06"])
def rr18():
    sc, r, m = e2e_run("rr18_truncated", fault="truncated")
    rv = m["collection_contract_109"]["rows_validation"]
    obs = {"manifest_ok": m["manifest_ok"], "truncated_rows": rv["truncated_rows"],
           "checks_no_truncated": m["manifest_ok_conditions"]["checks_no_truncated"],
           "final_exit_code": m["outcome"]["final_exit_code"]}
    ok = (m["manifest_ok"] is False and rv["truncated_rows"] and
          m["manifest_ok_conditions"]["checks_no_truncated"] is False and obs["final_exit_code"] != 0)
    return ok, obs


@test("RR-19", "허위 readback 성공 표시", "artifact_readback.ok=true 허위 표시를 독립 재계산으로 검출", ["RDR1-N06"])
def rr19():
    sc, r, m = e2e_run("rr19_fake_readback", fault="fake_readback")
    doc = None
    rp = Path(sc["slots"]["out_dir"]) / "e2e-test-results.json"
    try:
        doc = json.loads(rp.read_text(encoding="utf-8"))
    except Exception:
        pass
    c = m["collection_contract_109"]
    obs = {"file_artifact_readback_ok": (doc or {}).get("artifact_readback", {}).get("ok"),
           "file_summary_pass": (doc or {}).get("summary", {}).get("pass"),
           "manifest_recomputed_summary_matches": c["recomputed_summary_matches"],
           "manifest_condition_recomputed_summary_matches": m["manifest_ok_conditions"]["recomputed_summary_matches"],
           "manifest_ok": m["manifest_ok"], "final_exit_code": m["outcome"]["final_exit_code"],
           "bad_conditions": cond_false(m)}
    ok = (obs["file_artifact_readback_ok"] is True and obs["manifest_recomputed_summary_matches"] is False
          and m["manifest_ok_conditions"]["recomputed_summary_matches"] is False
          and m["manifest_ok"] is False and obs["final_exit_code"] != 0)
    return ok, obs


@test("RR-20", "첫 trace 해시와 최종 trace 불일치", "trace 최초↔최종 해시 불일치 차단(test-results.json 과 구분)", ["RDR1-N06"])
def rr20():
    sc, r, m = e2e_run("rr20_trace_hash_mismatch", fault="trace_hash_mismatch")
    c = m["collection_contract_109"]
    obs = {"trace_first_equals_final": c["trace"]["first_equals_final"],
           "first_write_trace_sha256": c["trace"].get("first_write_trace_sha256"),
           "final_disk_sha256": c["trace"].get("final_disk_sha256"),
           "results_file_rewritten_expected": c["results_file"]["final_equals_first"] is False,
           "manifest_ok": m["manifest_ok"], "final_exit_code": m["outcome"]["final_exit_code"],
           "bad_conditions": cond_false(m)}
    ok = (c["trace"]["first_equals_final"] is False and m["manifest_ok_conditions"]["trace_first_equals_final_sha256"] is False
          and m["manifest_ok"] is False and obs["final_exit_code"] != 0 and obs["results_file_rewritten_expected"] is True)
    return ok, obs


@test("RR-21", "결과 JSON 마지막 부분 잘림", "결과 JSON 잘림 시 불완전 증거·실패 매니페스트 보존(재실행 금지)", ["RDR1-N07"])
def rr21():
    sc, r, m = e2e_run("rr21_truncate_results", fault="truncate_results")
    rp = Path(sc["slots"]["out_dir"]) / "e2e-test-results.json"
    raw = rp.read_bytes()
    parse_failed = False
    try:
        json.loads(raw.decode("utf-8"))
    except Exception:
        parse_failed = True
    obs = {"parse_failed": parse_failed, "result_file_preserved_bytes": len(raw),
           "manifest_written": m is not None, "manifest_ok": m["manifest_ok"] if m else None,
           "collector_status": m["outcome"]["collector_validation_status"] if m else None,
           "evidence_complete": m["outcome"]["evidence_complete"] if m else None,
           "parse_error_recorded": (m["collection_contract_109"].get("parse_error") if m else None),
           "result_sha_matches_manifest": (m["outputs"]["e2e-test-results.json"]["sha256"] == H.sha256_bytes(raw)) if m else False,
           "re_execution_allowed": m["outcome"]["re_execution_allowed"] if m else None,
           "automatic_retry": m["outcome"]["automatic_retry"] if m else None,
           "final_exit_code": m["outcome"]["final_exit_code"] if m else None}
    ok = (parse_failed and m is not None and m["manifest_ok"] is False
          and obs["collector_status"] == "FAIL_EVIDENCE_INCOMPLETE" and obs["evidence_complete"] is False
          and obs["result_sha_matches_manifest"] and obs["re_execution_allowed"] is False
          and obs["automatic_retry"] is False and obs["final_exit_code"] != 0)
    return ok, obs


@test("RR-22", "보조 산출물 누락", "보조 산출물 누락 시 실패 종료", ["RDR1-N03"])
def rr22():
    sc, r, m = e2e_run("rr22_missing_aux", fault="missing_aux")
    obs = {"manifest_ok": m["manifest_ok"], "missing_outputs": m["approved_output_policy"]["missing_outputs"],
           "outputs_all_exist": m["manifest_ok_conditions"]["outputs_all_exist"],
           "final_exit_code": m["outcome"]["final_exit_code"], "original_exit_code": m["outcome"]["original_exit_code"],
           "bad_conditions": cond_false(m)}
    ok = (m["manifest_ok"] is False and "e2e-fault-point-results.json" in obs["missing_outputs"]
          and obs["outputs_all_exist"] is False and obs["final_exit_code"] != 0)
    return ok, obs


@test("RR-23", "동결 더미 파일 변경", "동결 더미 파일 변경 시 실패 종료", ["RDR1-N03"])
def rr23():
    sc, r, m = e2e_run("rr23_mutate_frozen", fault="mutate_frozen")
    fu = m["frozen_dir_unchanged"]
    obs = {"manifest_ok": m["manifest_ok"], "frozen_unchanged": fu["unchanged"], "changed": fu["changed"],
           "final_exit_code": m["outcome"]["final_exit_code"], "original_exit_code": m["outcome"]["original_exit_code"],
           "bad_conditions": cond_false(m)}
    ok = (m["manifest_ok"] is False and fu["unchanged"] is False and "e2e_child_runner.py" in fu["changed"]
          and obs["final_exit_code"] != 0)
    return ok, obs


@test("RR-24", "승인 외 예상하지 않은 출력", "승인 외 예상 밖 출력 파일 위반 검출", ["RDR1-N05"])
def rr24():
    sc, r, m = e2e_run("rr24_extra_output", fault="extra_output")
    ap = m["approved_output_policy"]
    obs = {"manifest_ok": m["manifest_ok"], "unexpected_output_files": ap["unexpected_output_files"],
           "observed_output_files": ap["observed_output_files"], "exact_allowlist_ok": ap["exact_allowlist_ok"],
           "unexpected_output_violations_zero": m["manifest_ok_conditions"]["unexpected_output_violations_zero"],
           "final_exit_code": m["outcome"]["final_exit_code"]}
    ok = (m["manifest_ok"] is False and "e2e-unexpected-extra.json" in ap["unexpected_output_files"]
          and ap["exact_allowlist_ok"] is False and obs["final_exit_code"] != 0)
    return ok, obs


# =========================================================================== #
# RR-25 .. RR-36  (경로 및 후보 인터페이스)
# =========================================================================== #
@test("RR-25", "승인되지 않은 config 경로", "승인되지 않은 config 경로는 쓰기 전 차단", ["RDR1-N05"])
def rr25():
    sc = H.e2e_scenario("rr25_bad_config")
    rogue = str(sc["dir"] / "rogue_config")
    r = H.run(H.e2e_cmd(sc, override={"config_dir": rogue}))
    e, _ = err_of(r)
    obs = {"rc": r["rc"], "error": e, "rogue_created": os.path.exists(rogue),
           "out_dir_files": sorted(os.listdir(sc["slots"]["out_dir"]))}
    ok = (r["rc"] == 64 and e in ("APPROVED_SLOT_EXACT_MATCH_FAILED", "TEMP_AREA_PATH_NOT_UNDER_APPROVED_ROOT")
          and not obs["rogue_created"] and obs["out_dir_files"] == [])
    return ok, obs


@test("RR-26", "승인되지 않은 state 경로", "승인되지 않은 state 경로는 쓰기 전 차단", ["RDR1-N05"])
def rr26():
    sc = H.e2e_scenario("rr26_bad_state")
    rogue = str(sc["dir"] / "rogue_state")
    r = H.run(H.e2e_cmd(sc, override={"state_dir": rogue}))
    e, _ = err_of(r)
    obs = {"rc": r["rc"], "error": e, "rogue_created": os.path.exists(rogue),
           "out_dir_files": sorted(os.listdir(sc["slots"]["out_dir"]))}
    ok = (r["rc"] == 64 and e in ("APPROVED_SLOT_EXACT_MATCH_FAILED", "TEMP_AREA_PATH_NOT_UNDER_APPROVED_ROOT")
          and not obs["rogue_created"] and obs["out_dir_files"] == [])
    return ok, obs


@test("RR-27", "이미 존재하는 이전 결과 파일", "기존 결과 파일 덮어쓰기 금지", ["RDR1-N05"])
def rr27():
    sc = H.e2e_scenario("rr27_existing_result")
    fp = Path(sc["slots"]["out_dir"]) / "e2e-test-results.json"
    fp.write_text("PREEXISTING_RESULT_CONTENT", encoding="utf-8")
    before_sha = H.sha256_file(fp)
    r = H.run(H.e2e_cmd(sc))
    e, _ = err_of(r)
    obs = {"rc": r["rc"], "error": e, "content_unchanged": fp.read_text(encoding="utf-8") == "PREEXISTING_RESULT_CONTENT",
           "sha_unchanged": H.sha256_file(fp) == before_sha,
           "extra_files": sorted(os.listdir(sc["slots"]["out_dir"]))}
    ok = (r["rc"] == 64 and e == "EXISTING_OUTPUT_FILE_OVERWRITE_REFUSED" and obs["content_unchanged"]
          and obs["sha_unchanged"] and obs["extra_files"] == ["e2e-test-results.json"])
    return ok, obs


@test("RR-28", "서로 다른 후보 슬롯 침범", "타 후보 슬롯 침범 차단", ["RDR1-N05"])
def rr28():
    sc = H.e2e_scenario("rr28_other_slot")
    other = str(sc["out_root"] / "results" / "adapter")
    r = H.run(H.e2e_cmd(sc, override={"out_dir": other}))
    e, _ = err_of(r)
    obs = {"rc": r["rc"], "error": e, "other_slot_files": sorted(os.listdir(other))}
    ok = (r["rc"] == 64 and e == "FORBIDDEN_ROOT_OR_OTHER_CANDIDATE_SLOT_INTRUSION" and obs["other_slot_files"] == [])
    return ok, obs


@test("RR-29", "Runtime 루트 잘못 지정", "Runtime 루트(=/candidate 누락) 지정 시 정적 계약 검증 실패", ["RDR1-N08"])
def rr29():
    bad = copy.deepcopy(CAND)
    rt = next(t for t in bad["targets"] if t["candidate_id"] == "runtime")
    rt["result_capture"]["command_draft"][-1] = "/workspace/downloads/iaas-runtime-build-v0284"
    res = V.validate_candidate(bad, R4_DIR, check_wrapper_files=False)
    old_res = V.validate_candidate(OLD_CAND, OLD_DIR, check_wrapper_files=False)
    obs = {"mutated_r1_ok": res["ok"], "mutated_errors": res["errors"][:6],
           "mutated_candidate_contracts_consistent": res["checks"].get("candidate_contracts_consistent"),
           "old_candidate_contracts_consistent": old_res["checks"].get("candidate_contracts_consistent"),
           "old_candidate_errors": [e for e in old_res["errors"] if "runtime" in e][:3]}
    ok = (res["ok"] is False and res["checks"].get("candidate_contracts_consistent") is False
          and any("runtime:positional_target_must_be_candidate_dir" in x for x in res["errors"]))
    return ok, obs


@test("RR-30", "Runtime candidate 지정", "Runtime candidate 지정 시 정적 계약 검증 통과", ["RDR1-N08"])
def rr30():
    res = V.validate_candidate(CAND, R4_DIR)
    rt = next(t for t in CAND["targets"] if t["candidate_id"] == "runtime")
    sit = rt["result_capture"]["static_import_target_verification"]
    obs = {"validation_ok": res["ok"], "errors": res["errors"], "checks": res["checks"],
           "runtime_positional_target": rt["result_capture"]["command_draft"][-1],
           "static_import_target_dir": sit["target_dir"],
           "static_import_pins_ok": sit["files_exist_and_pin_match"]}
    ok = (res["ok"] is True and obs["runtime_positional_target"] == V.RUNTIME_CANDIDATE_DIR
          and obs["static_import_pins_ok"] is True)
    return ok, obs


@test("RR-31", "Adapter results[] 입력", "Adapter results[] 입력 128개 구조 정상 변환(원시 형식 보존)", ["RDR1-N09"])
def rr31():
    raw = json.loads(ADAPTER_RESULTS.read_text(encoding="utf-8"))
    conv = V.convert_raw_results(CAND, "adapter", raw)
    bad = copy.deepcopy(CAND)
    ad = next(t for t in bad["targets"] if t["candidate_id"] == "adapter")
    ad["result_capture"]["raw_result_array_key"] = "checks"
    conv_bad = V.convert_raw_results(bad, "adapter", raw)
    ids = [r["id"] for r in conv["rows"]]
    obs = {"source_key": conv["source_key"], "count": conv["count"], "expected_count": conv["expected_count"],
           "all_rows_have_id_group_status": all(r["id"] and r["group"] and r["status"] for r in conv["rows"]),
           "unique_ids": len(set(ids)), "raw_preserved": conv["raw_preserved"],
           "raw_file_has_results_128": len(raw.get("results") or []) == 128,
           "mutated_checks_key_ok": conv_bad["ok"], "mutated_error": conv_bad.get("error")}
    ok = (conv["ok"] is True and conv["source_key"] == "results" and conv["count"] == 128
          and obs["all_rows_have_id_group_status"] and obs["unique_ids"] == 128
          and conv_bad["ok"] is False and conv_bad["count"] == 0)
    return ok, obs


@test("RR-32", "Adapter readback=false·rc=0", "Adapter readback=false 인데 rc=0 이면 차단", ["RDR1-N09", "RDR1-F06"])
def rr32():
    raw_bytes = ADAPTER_RESULTS.read_bytes()
    raw = json.loads(raw_bytes.decode("utf-8"))
    stdout_good = copy.deepcopy(raw["summary"])
    good = V.evaluate_adapter_final_success(CAND, stdout_good, raw, len(raw_bytes), True)
    stdout_bad = copy.deepcopy(raw["summary"])
    stdout_bad["artifact_readback_ok"] = False
    bad = V.evaluate_adapter_final_success(CAND, stdout_bad, raw, len(raw_bytes), True)
    disk_bad = copy.deepcopy(raw)
    disk_bad["summary"]["artifact_readback_ok"] = False
    bad2 = V.evaluate_adapter_final_success(CAND, stdout_good, disk_bad, len(raw_bytes), True)
    obs = {"frozen_adapter_summary_artifact_readback_ok": raw["summary"].get("artifact_readback_ok"),
           "frozen_adapter_artifact_bytes": raw["summary"].get("artifact_bytes"),
           "file_bytes": len(raw_bytes),
           "good_ok": good["ok"], "good_errors": good["errors"],
           "stdout_readback_false_rc0_rejected": bad["ok"] is False, "stdout_errors": bad["errors"],
           "disk_readback_false_rejected": bad2["ok"] is False, "disk_errors": bad2["errors"]}
    ok = (good["ok"] is True and bad["ok"] is False and "stdout_artifact_readback_ok_not_true" in bad["errors"]
          and bad2["ok"] is False)
    return ok, obs


@test("RR-33", "Mailbox 신규 trace 정상 재독해", "Mailbox 신규 trace 정상 재독해·130건 결합 성공", ["RDR1-N10"])
def rr33():
    sc, r, m = mb_normal()
    c = m["collection_contract_130"]
    obs = {"rc": r["rc"], "manifest_ok": m["manifest_ok"], "collected": c["collected"],
           "set_equal": c["set_equal"], "all_pass": c["all_pass"],
           "trace_z04_row_pass": c["trace"]["z04_row_pass"],
           "trace_combined_with_results": c["trace"]["combined_with_results"],
           "trace_is_new_trace_not_frozen": c["trace"]["is_new_trace_not_frozen"],
           "trace_path": c["trace"]["path"], "frozen_trace_used": m["frozen_trace"]["used_as_z04_target"],
           "frozen_trace_unchanged": m["frozen_trace"]["unchanged"],
           "final_results_integrity_ok": c["final_results_integrity_ok"],
           "nested_child_rc": m["nested_invocations"]["child_returncodes"],
           "audit_external_write_events": m["audit_classification"].get("external_write_events"),
           "approved_output_write_events": m["audit_classification"].get("approved_output_write_events"),
           "raw_original_external_write_events": m["audit_classification"].get("raw_original_external_write_events")}
    ok = (r["rc"] == 0 and m["manifest_ok"] is True and c["collected"] == 130 and c["set_equal"] is True
          and c["all_pass"] is True and obs["trace_z04_row_pass"] is True and obs["trace_combined_with_results"] is True
          and obs["trace_is_new_trace_not_frozen"] is True and obs["frozen_trace_used"] is False
          and obs["frozen_trace_unchanged"] is True and obs["final_results_integrity_ok"] is True
          and obs["nested_child_rc"] == [1] and obs["audit_external_write_events"] == 0
          and obs["approved_output_write_events"] >= 1 and obs["raw_original_external_write_events"] >= 1)
    return ok, obs


@test("RR-34", "기존 trace만 존재", "기존 동결 trace 만 존재하면 신규 증거 불인정", ["RDR1-N10"])
def rr34():
    sc, r, m = mb_run("rr34_only_frozen_trace", fault="no_trace_write")
    c = m["collection_contract_130"]
    frozen_trace = Path(sc["slots"]["frozen_dir"]) / "e2e-demo-trace.json"
    obs = {"rc": r["rc"], "manifest_ok": m["manifest_ok"],
           "new_trace_exists": c["trace"]["exists"], "trace_parse_ok": c["trace"]["parse_ok"],
           "frozen_trace_exists": frozen_trace.is_file(),
           "frozen_trace_unchanged": m["frozen_trace"]["unchanged"],
           "frozen_trace_used_as_z04_target": m["frozen_trace"]["used_as_z04_target"],
           "z04_row_pass": c["trace"]["z04_row_pass"],
           "trace_is_new_trace_not_frozen": c["trace"]["is_new_trace_not_frozen"],
           "bad_conditions": cond_false(m), "final_exit_code": m["outcome"]["final_exit_code"]}
    ok = (m["manifest_ok"] is False and obs["new_trace_exists"] is False and obs["frozen_trace_exists"] is True
          and obs["frozen_trace_used_as_z04_target"] is False and obs["frozen_trace_unchanged"] is True
          and obs["z04_row_pass"] is False and obs["final_exit_code"] != 0)
    return ok, obs


@test("RR-35", "Mailbox 중첩 자식 이전 경로 접근 시도", "이전 TRACK_C 경로로의 중첩 자식 접근 차단", ["RDR1-N10"])
def rr35():
    old_track = Path("/workspace/.tmp/iaas_transition_01/track_c")
    existed_before = old_track.exists()
    sc, r, m = mb_run("rr35_nested_old_path", fault="nested_old_path")
    nested = m["nested_invocations"]
    denied_events = [e for e in nested["events"] if e["event"] == "NESTED_INVOCATION_DENIED"]
    obs = {"rc": r["rc"], "manifest_ok": m["manifest_ok"], "denied": nested["denied"],
           "attempts": nested["attempts"], "spawned": nested["spawned"],
           "spawn_failures": nested["spawn_failures"], "timeouts": nested["timeouts"], "uncertain": nested["uncertain"],
           "fallback_original_execution_count": nested["fallback_original_execution_count"],
           "denied_events": [{"event": e["event"], "reason": e.get("reason")} for e in denied_events],
           "old_track_existed_before": existed_before, "old_track_exists_after": old_track.exists(),
           "old_track_neg_results_exists": (old_track / "neg_results.json").exists(),
           "collector_status": m["outcome"]["collector_validation_status"],
           "execution_uncertain": m["outcome"]["execution_uncertain"], "final_exit_code": m["outcome"]["final_exit_code"]}
    ok = (m["manifest_ok"] is False and nested["denied"] >= 1 and nested["spawned"] == 0
          and any(e.get("reason") == "NESTED_CHILD_RESULTS_OUTSIDE_APPROVED_TRACK_C" for e in denied_events)
          and nested["fallback_original_execution_count"] == 0
          and obs["old_track_exists_after"] == existed_before and not obs["old_track_neg_results_exists"]
          and obs["final_exit_code"] != 0)
    return ok, obs


@test("RR-36", "Mailbox 기존 영역 비어 있지 않음", "전용 영역(track_c)이 비어 있지 않으면 실행 전 차단(삭제 금지)", ["RDR1-N10"])
def rr36():
    sc = H.mailbox_scenario("rr36_track_c_not_empty")
    tc = Path(sc["slots"]["track_c"])
    tc.mkdir(parents=True, exist_ok=True)
    keep = tc / "existing_evidence.txt"
    keep.write_text("DO NOT DELETE (existing area evidence)", encoding="utf-8")
    r = H.run(H.mailbox_cmd(sc))
    e, _ = err_of(r)
    obs = {"rc": r["rc"], "error": e, "existing_file_kept": keep.is_file(),
           "existing_file_content": keep.read_text(encoding="utf-8") if keep.is_file() else None,
           "results_exists": Path(sc["slots"]["results_file"]).exists(),
           "state_dir_created": Path(sc["slots"]["state_dir"]).exists()}
    ok = (r["rc"] == 64 and e == "TRACK_C_SLOT_NOT_EMPTY_EXISTING_AREA_PROTECTED"
          and obs["existing_file_kept"] is True and obs["results_exists"] is False
          and obs["existing_file_content"] == "DO NOT DELETE (existing area evidence)")
    return ok, obs


# =========================================================================== #
# RR-37 .. RR-44  (게이트 및 승인 후보)
# =========================================================================== #
@test("RR-37", "G1~G5 단계 배열 누락", "G1~G5 phase_split 배열 공란은 기계 계약 검증 실패", ["RDR1-N11"])
def rr37():
    old_res = V.validate_candidate(OLD_CAND, OLD_DIR, check_wrapper_files=False)
    new_res = V.validate_candidate(CAND, R4_DIR)
    obs = {"old_ok": old_res["ok"], "old_empty_phase_arrays": old_res["checks"]["empty_readiness_phase_arrays"],
           "old_phase_complete": old_res["checks"]["readiness_gates_phase_arrays_complete"],
           "old_errors_sample": [e for e in old_res["errors"] if "GATE_PHASE_ARRAYS" in e][:1],
           "r1_empty_phase_arrays": new_res["checks"]["empty_readiness_phase_arrays"],
           "r1_phase_complete": new_res["checks"]["readiness_gates_phase_arrays_complete"],
           "r1_ok": new_res["ok"]}
    ok = (obs["old_ok"] is False and obs["old_empty_phase_arrays"] == 15
          and obs["old_phase_complete"] is False and obs["r1_empty_phase_arrays"] == 0
          and obs["r1_phase_complete"] is True and obs["r1_ok"] is True)
    return ok, obs


@test("RR-38", "POST 증거가 실행 전 필수 완료 조건에 포함", "POST/IN 증거가 dispatch 차단 조건에 포함되면 순환 검출", ["RDR1-OBS-03"])
def rr38():
    old_res = V.validate_candidate(OLD_CAND, OLD_DIR, check_wrapper_files=False)
    new_res = V.validate_candidate(CAND, R4_DIR)
    mut = copy.deepcopy(CAND)
    oi = mut["open_items_before_execution"]
    for x in oi:
        if x["required_phase"] == "POST_EXEC":
            x["blocks_dispatch"] = True
            break
    mut_res = V.validate_candidate(mut, R4_DIR, check_wrapper_files=False)
    g1 = next(g for g in CAND["readiness_gates"] if g["gate_id"] == "ELR1-F07-G1")
    mut2 = copy.deepcopy(CAND)
    for g in mut2["readiness_gates"]:
        if g["gate_id"] == "ELR1-F07-G1":
            g["phase_split"]["POST_EXEC"][0]["blocks_dispatch"] = True
    mut2_res = V.validate_candidate(mut2, R4_DIR, check_wrapper_files=False)
    obs = {"old_cycle_removed": old_res["checks"]["cycle_removed_no_post_item_blocks_dispatch"],
           "old_errors_sample": [e for e in old_res["errors"] if "CYCLE" in e][:1],
           "r1_cycle_removed": new_res["checks"]["cycle_removed_no_post_item_blocks_dispatch"],
           "r1_post_or_in_items_blocking_dispatch": new_res["checks"]["post_or_in_items_blocking_dispatch"],
           "r1_dispatch_blocking_item_count": CAND["dispatch_gate_contract"]["dispatch_blocking_item_count"],
           "r1_final_acceptance_only_item_count": CAND["dispatch_gate_contract"]["final_acceptance_only_item_count"],
           "mutated_open_item_post_blocks_dispatch_detected": mut_res["checks"]["cycle_removed_no_post_item_blocks_dispatch"] is False,
           "mutated_errors_sample": [e for e in mut_res["errors"] if "CYCLE" in e][:1],
           "mutated_gate_post_blocks_dispatch_detected": mut2_res["checks"]["cycle_removed_no_post_item_blocks_dispatch"] is False}
    ok = (obs["old_cycle_removed"] is False and obs["r1_cycle_removed"] is True
          and obs["r1_post_or_in_items_blocking_dispatch"] == 0
          and mut_res["checks"]["cycle_removed_no_post_item_blocks_dispatch"] is False
          and mut2_res["checks"]["cycle_removed_no_post_item_blocks_dispatch"] is False)
    return ok, obs


@test("RR-39", "미확인 게이트의 자동 PASS", "미확인 게이트를 근거 없이 PASS/CONFIRMED 로 올리면 차단", ["RDR1-OBS-03"])
def rr39():
    new_res = V.validate_candidate(CAND, R4_DIR)
    mut = copy.deepcopy(CAND)
    for g in mut["readiness_gates"]:
        if g["gate_id"] == "ELR1-F07-G1":
            g["status"] = "CONFIRMED"  # 확인 기록 없음
    mut_res = V.validate_candidate(mut, R4_DIR, check_wrapper_files=False)
    mut2 = copy.deepcopy(CAND)
    mut2["auto_promotion_allowed"] = True
    mut2["gate_phase_policy"]["pre_pass_means_gate_complete"] = True
    mut2_res = V.validate_candidate(mut2, R4_DIR, check_wrapper_files=False)
    obs = {"r1_auto_pass_blocked": new_res["checks"]["unconfirmed_gate_auto_pass_blocked"],
           "r1_gate_statuses": {g["gate_id"]: g["status"] for g in CAND["readiness_gates"]},
           "r1_confirmed": CAND["readiness_gates_confirmed"],
           "mut_gate_confirmed_without_hk_detected": mut_res["checks"]["unconfirmed_gate_auto_pass_blocked"] is False,
           "mut_errors_sample": [e for e in mut_res["errors"] if "AUTO_PASS" in e][:1],
           "mut_auto_promotion_detected": mut2_res["checks"]["unconfirmed_gate_auto_pass_blocked"] is False,
           "r1_ok": new_res["ok"]}
    ok = (obs["r1_auto_pass_blocked"] is True and obs["r1_confirmed"] == "0/5"
          and all(v == "UNCONFIRMED" for v in obs["r1_gate_statuses"].values())
          and mut_res["checks"]["unconfirmed_gate_auto_pass_blocked"] is False
          and mut2_res["checks"]["unconfirmed_gate_auto_pass_blocked"] is False)
    return ok, obs


@test("RR-40", "L0+L1+L2만 존재하고 OS 강제 PASS 표시", "L0+L1+L2 만으로 OS 강제 PASS 표시 거부(OBS-01)", ["RDR1-OBS-01"])
def rr40():
    new_res = V.validate_candidate(CAND, R4_DIR)
    mut = copy.deepcopy(CAND)
    mut["os_readonly_enforcement"] = {"status": "UNCONFIRMED", "measured": False,
                                      "os_readonly_enforcement_verified": True,
                                      "l0_l1_l2_defense_in_depth_only": True,
                                      "l0_l1_l2_equivalent_to_l3": True,
                                      "hk_risk_acceptance_separate_from_technical_pass": False,
                                      "hk_risk_acceptance_equals_technical_pass": True}
    mut_res = V.validate_candidate(mut, R4_DIR, check_wrapper_files=False)
    oe = CAND["os_readonly_enforcement"]
    obs = {"r1_os_claim_blocked": new_res["checks"]["os_readonly_not_auto_equivalent_to_l0_l1_l2"],
           "r1_os_enforcement": oe,
           "mutated_detected": mut_res["checks"]["os_readonly_not_auto_equivalent_to_l0_l1_l2"] is False,
           "mutated_errors": [e for e in mut_res["errors"] if "OS_ENFORCEMENT" in e][:1]}
    ok = (obs["r1_os_claim_blocked"] is True and oe["status"] == "UNCONFIRMED"
          and oe["l0_l1_l2_equivalent_to_l3"] is False and oe["os_readonly_enforcement_verified"] is False
          and mut_res["checks"]["os_readonly_not_auto_equivalent_to_l0_l1_l2"] is False)
    return ok, obs


@test("RR-41", "미발급 승인 후보의 실행 요청", "미발급 승인 후보에 대한 실행 요청 거부", ["RDR1-OBS-04"])
def rr41():
    new_res = V.validate_candidate(CAND, R4_DIR)
    mut = copy.deepcopy(CAND)
    mut["approval_issued"] = True
    mut_res = V.validate_candidate(mut, R4_DIR, check_wrapper_files=False)
    obs = {"request_decision": V.request_execution(CAND),
           "r1_boundary_ok": new_res["checks"]["not_issued_candidate_execution_refused"],
           "r1_approval_issued": CAND["approval_issued"], "r1_draft_status": CAND["draft_status"],
           "r1_overall_status": CAND["overall_status"],
           "r1_template_ok": new_res["checks"]["approval_template_not_issued_separated"],
           "r1_template_approved_by": CAND["approval_record_skeleton_not_issued"]["approved_by"],
           "r1_template_required_approver": CAND["approval_record_skeleton_not_issued"]["required_approver"],
           "mutated_approved_without_record_detected": mut_res["checks"]["not_issued_candidate_execution_refused"] is False,
           "mutated_request_decision": V.request_execution(mut)}
    ok = (obs["request_decision"] == "REFUSED_APPROVAL_NOT_ISSUED" and obs["r1_boundary_ok"] is True
          and CAND["approval_issued"] is False and obs["r1_template_ok"] is True
          and obs["r1_template_approved_by"] is None and obs["r1_template_required_approver"] == "HK"
          and mut_res["checks"]["not_issued_candidate_execution_refused"] is False)
    return ok, obs


@test("RR-42", "변경된 래퍼 핀과 기존 승인 후보 결합", "래퍼 핀 불일치(변경된 래퍼)와 기존 승인 후보 결합 거부", ["RDR1-OBS-05"])
def rr42():
    new_res = V.validate_candidate(CAND, R4_DIR)
    mut = copy.deepcopy(CAND)
    mut["wrapper_pins"]["e2e_109_collector_wrapper.py"]["sha256"] = "10dd8ed94a3a994223ada5357fd91fb41634bdbd570da1de3c17b35c1e20767c"
    mut_res = V.validate_candidate(mut, R4_DIR)
    mut2 = copy.deepcopy(CAND)
    mut2["wrapper_pins"]["mailbox_130_collector_wrapper.py"]["bytes"] += 1
    mut2_res = V.validate_candidate(mut2, R4_DIR)
    obs = {"r1_wrapper_pins_match": new_res["checks"]["wrapper_pins_match_actual_files"],
           "r1_wrapper_pins": {k: {"sha256": v["sha256"], "bytes": v["bytes"], "version": v["version"]}
                               for k, v in CAND["wrapper_pins"].items()},
           "mutated_e2e_draft_pin_detected": mut_res["checks"]["wrapper_pins_match_actual_files"] is False,
           "mutated_errors_sample": [e for e in mut_res["errors"] if "WRAPPER_PIN" in e][:1],
           "mutated_mailbox_bytes_detected": mut2_res["checks"]["wrapper_pins_match_actual_files"] is False}
    ok = (obs["r1_wrapper_pins_match"] is True and mut_res["checks"]["wrapper_pins_match_actual_files"] is False
          and mut2_res["checks"]["wrapper_pins_match_actual_files"] is False
          and any("e2e_109_collector_wrapper.py" in e for e in mut_res["errors"]))
    return ok, obs


@test("RR-43", "후보별 명령·파일명·결과 키 불일치", "후보별 명령·파일명·결과 키 불일치 시 기계 계약 검증 실패", ["RDR1-N08", "RDR1-N09", "RDR1-N10", "RDR1-OBS-05"])
def rr43():
    new_res = V.validate_candidate(CAND, R4_DIR)
    old_res = V.validate_candidate(OLD_CAND, OLD_DIR, check_wrapper_files=False)
    m1 = copy.deepcopy(CAND)
    next(t for t in m1["targets"] if t["candidate_id"] == "adapter")["result_capture"]["raw_result_array_key"] = "checks"
    r1 = V.validate_candidate(m1, R4_DIR, check_wrapper_files=False)
    m2 = copy.deepcopy(CAND)
    e2 = next(t for t in m2["targets"] if t["candidate_id"] == "e2e")
    e2["result_capture"]["command_draft"][4] = "<APPROVED_E2E_WRAPPER>"
    r2 = V.validate_candidate(m2, R4_DIR, check_wrapper_files=False)
    m3 = copy.deepcopy(CAND)
    mb = next(t for t in m3["targets"] if t["candidate_id"] == "mailbox")
    mb["result_capture"]["wrapper_pin_ref"] = "mailbox_temp_remap_wrapper"
    r3 = V.validate_candidate(m3, R4_DIR, check_wrapper_files=False)
    m4 = copy.deepcopy(CAND)
    m4["wrapper_pins"]["e2e_collector_wrapper.draft.py"] = m4["wrapper_pins"].pop("e2e_109_collector_wrapper.py")
    r4 = V.validate_candidate(m4, R4_DIR, check_wrapper_files=False)
    m5 = copy.deepcopy(CAND)
    mb5 = next(t for t in m5["targets"] if t["candidate_id"] == "mailbox")
    mb5["result_capture"]["required_role_ids"] = {"E2E_TRACE_REREAD": "MB-Z04", "FAILURE_INJECTION_EXIT_CODE": "MB-SUITE-02"}
    r5 = V.validate_candidate(m5, R4_DIR, check_wrapper_files=False)
    obs = {"r1_candidate_contracts_consistent": new_res["checks"]["candidate_contracts_consistent"],
           "r2_required_role_id_contract_consistent": new_res["checks"]["required_role_id_contract_consistent"],
           "r2_final_seal_receipt_contract_declared": new_res["checks"]["final_seal_receipt_contract_declared"],
           "synthetic_role_ids_MB_detected": (r5["checks"]["required_role_id_contract_consistent"] is False
                                              and any("required_role_ids" in e or "synthetic" in e for e in r5["errors"])),
           "old_candidate_contracts_consistent": old_res["checks"]["candidate_contracts_consistent"],
           "adapter_checks_key_detected": r1["checks"]["candidate_contracts_consistent"] is False,
           "e2e_placeholder_detected": r2["checks"]["candidate_contracts_consistent"] is False,
           "mailbox_wrapper_ref_detected": r3["checks"]["candidate_contracts_consistent"] is False,
           "wrapper_alias_detected": (r4["checks"]["wrapper_pins_match_actual_files"] is False
                                      and r4["checks"]["candidate_contracts_consistent"] is False),
           "sample_errors": r1["errors"][:2] + r2["errors"][:2]}
    ok = (obs["r1_candidate_contracts_consistent"] is True and obs["old_candidate_contracts_consistent"] is False
          and obs["adapter_checks_key_detected"] and obs["e2e_placeholder_detected"]
          and obs["mailbox_wrapper_ref_detected"] and obs["wrapper_alias_detected"]
          and obs["r2_required_role_id_contract_consistent"] is True
          and obs["r2_final_seal_receipt_contract_declared"] is True
          and obs["synthetic_role_ids_MB_detected"])
    return ok, obs


@test("RR-44", "원장 또는 증거 미완료 상태", "증거 미완료 상태를 불확실로 보존하고 재실행 금지", ["RDR1-N03", "RDR1-N07"])
def rr44():
    sc, r, m = e2e_run("rr44_e2e_evidence_incomplete", fault="truncate_results")
    scm, rm, mm = mb_run("rr44_mb_evidence_incomplete", fault="truncate_results")
    e2e_ok = (m["outcome"]["evidence_complete"] is False
              and m["outcome"]["collector_validation_status"] == "FAIL_EVIDENCE_INCOMPLETE"
              and m["outcome"]["re_execution_allowed"] is False and m["outcome"]["automatic_retry"] is False
              and m["outcome"]["final_exit_code"] != 0 and m["manifest_ok"] is False)
    mb_ok = (mm["outcome"]["evidence_complete"] is False
             and mm["outcome"]["collector_validation_status"] == "FAIL_EVIDENCE_INCOMPLETE"
             and mm["outcome"]["re_execution_allowed"] is False and mm["outcome"]["automatic_retry"] is False
             and mm["outcome"]["final_exit_code"] != 0 and mm["manifest_ok"] is False)
    manifests_in_dir = [n for n in os.listdir(Path(sc["slots"]["out_dir"])) if n.endswith("manifest.json")]
    obs = {"e2e": {"outcome": m["outcome"], "manifest_ok": m["manifest_ok"], "parse_error": m["collection_contract_109"].get("parse_error"),
                   "manifest_files_in_out_dir": manifests_in_dir},
           "mailbox": {"outcome": mm["outcome"], "manifest_ok": mm["manifest_ok"],
                       "parse_error": mm["collection_contract_130"].get("parse_error")},
           "e2e_preserved_incomplete_ok": e2e_ok, "mailbox_preserved_incomplete_ok": mb_ok}
    ok = e2e_ok and mb_ok and len(manifests_in_dir) == 1
    return ok, obs


# =========================================================================== #
# RR-45 .. RR-60  (R2-A..R2-F 신규 회귀시험 — Astra READINESS-01 Round 2 §10)
# =========================================================================== #
def _mb_cmd_for(wrapper_path: Path, sc: dict) -> list[str]:
    s = sc["slots"]
    return [H.PY, "-I", "-B", "-S", str(wrapper_path), "--pin-set", str(sc["pin_set_path"]),
            "--frozen-dir", s["frozen_dir"], "--track-c", s["track_c"],
            "--results", s["results_file"], "--trace", s["trace_file"],
            "--state-dir", s["state_dir"], "--expected-ids-file", s["expected_ids_file"]]


def _e2e_cmd_for(wrapper_path: Path, sc: dict) -> list[str]:
    s = sc["slots"]
    return [H.PY, "-I", "-B", "-S", str(wrapper_path), "--pin-set", str(sc["pin_set_path"]),
            "--frozen-dir", s["frozen_dir"], "--out-dir", s["out_dir"], "--temp-root", s["temp_root"],
            "--config-dir", s["config_dir"], "--state-dir", s["state_dir"],
            "--expected-ids-file", s["expected_ids_file"]]


def _out_dir_mb(sc: dict) -> str:
    return os.path.dirname(sc["slots"]["results_file"])


@test("RR-45", "실제 130개 기대 ID 기반 합성 정상 결과", "Z-04/SUITE-02 인식·정상 수집; 동일 입력이 R1 수집기에서는 실패해야 한다(RDR2-N01 반례)", ["RDR2-N01", "R2-A", "R2-B"])
def rr45():
    sc, r, m = mb_normal()
    c = m["collection_contract_130"]
    # pre-fix: R1 wrapper on the same real-ID fixture/expected ids
    sc1 = H.mailbox_scenario("rr45_r1_wrapper_same_real_ids")
    r1 = H.run(_mb_cmd_for(R1_MAILBOX_WRAPPER, sc1))
    m1 = scenario_manifest(sc1, "mailbox")
    c1 = m1["collection_contract_130"] if m1 else {}
    obs = {"r2": {"rc": r["rc"], "manifest_ok": m["manifest_ok"], "collected": c["collected"],
                  "set_equal": c["set_equal"], "all_pass": c["all_pass"],
                  "role_row_counts": c["required_role_row_counts"],
                  "z04_row_pass": c["trace"]["z04_row_pass"], "suite02_semantics_ok": c["core_detail_semantics"]["SUITE-02"]["ok"],
                  "core_detail_semantics_ok": c["core_detail_semantics_ok"]},
           "r1_wrapper_same_input": {"rc": r1["rc"], "manifest_ok": m1["manifest_ok"] if m1 else None,
                                     "collected": c1.get("collected"), "set_equal": c1.get("set_equal"),
                                     "all_pass": c1.get("all_pass"),
                                     "z04_row_pass": c1.get("trace", {}).get("z04_row_pass"),
                                     "nested_suite02_row_pass": (m1 or {}).get("manifest_ok_conditions", {}).get("nested_suite02_row_pass"),
                                     "final_exit_code": (m1 or {}).get("outcome", {}).get("final_exit_code")}}
    ok = (r["rc"] == 0 and m["manifest_ok"] is True and c["collected"] == 130 and c["set_equal"] is True
          and c["all_pass"] is True and c["trace"]["z04_row_pass"] is True
          and c["required_role_row_counts"]["E2E_TRACE_REREAD"]["count"] == 1
          and c["required_role_row_counts"]["FAILURE_INJECTION_EXIT_CODE"]["count"] == 1
          and c["core_detail_semantics_ok"] is True
          and m1 is not None and m1["manifest_ok"] is False and r1["rc"] != 0
          and c1.get("set_equal") is True and c1.get("all_pass") is True
          and c1.get("trace", {}).get("z04_row_pass") is False
          and (m1.get("manifest_ok_conditions", {}).get("nested_suite02_row_pass") is False))
    return ok, obs


@test("RR-46", "실제 기대 ID 계약에 MB-Z04 혼입", "합성 전용 MB-Z04 가 기대 목록에 혼입되면 사전 계약 검증 실패(제품 호출 전)", ["RDR2-N01", "RDR2-N07", "R2-A"])
def rr46():
    ids = H.mailbox_expected_ids()
    assert ids.count("Z-04") == 1
    mut = ["MB-Z04" if x == "Z-04" else x for x in ids]
    sc = H.mailbox_scenario("rr46_mb_z04_in_expected", expected_ids=mut)
    r = H.run(H.mailbox_cmd(sc))
    e, j = err_of(r)
    outd = _out_dir_mb(sc)
    obs = {"rc": r["rc"], "error": e, "product_called": False, "results_dir_files": sorted(os.listdir(outd)),
           "role_contract_errors": [x.get("error") for x in (j.get("detail") or {}).get("role_contract_errors", [])],
           "synthetic_alias_ids_found": (j.get("detail") or {}).get("synthetic_alias_ids_found")}
    ok = (r["rc"] == 78 and e == "REQUIRED_ROLE_ID_CONTRACT_MISMATCH" and obs["results_dir_files"] == []
          and "SYNTHETIC_ALIAS_ID_IN_EXPECTED_IDS" in obs["role_contract_errors"]
          and "MB-Z04" in (obs["synthetic_alias_ids_found"] or []))
    return ok, obs


@test("RR-47", "실제 기대 ID 계약에 MB-SUITE-02 혼입", "합성 전용 MB-SUITE-02 가 기대 목록에 혼입되면 사전 계약 검증 실패(제품 호출 전)", ["RDR2-N01", "RDR2-N07", "R2-A"])
def rr47():
    ids = H.mailbox_expected_ids()
    mut = ["MB-SUITE-02" if x == "SUITE-02" else x for x in ids]
    sc = H.mailbox_scenario("rr47_mb_suite02_in_expected", expected_ids=mut)
    r = H.run(H.mailbox_cmd(sc))
    e, j = err_of(r)
    outd = _out_dir_mb(sc)
    obs = {"rc": r["rc"], "error": e, "results_dir_files": sorted(os.listdir(outd)),
           "role_contract_errors": [x.get("error") for x in (j.get("detail") or {}).get("role_contract_errors", [])],
           "synthetic_alias_ids_found": (j.get("detail") or {}).get("synthetic_alias_ids_found")}
    ok = (r["rc"] == 78 and e == "REQUIRED_ROLE_ID_CONTRACT_MISMATCH" and obs["results_dir_files"] == []
          and "SYNTHETIC_ALIAS_ID_IN_EXPECTED_IDS" in obs["role_contract_errors"]
          and "MB-SUITE-02" in (obs["synthetic_alias_ids_found"] or []))
    return ok, obs


@test("RR-48", "래퍼 필수 역할 ID와 기대 목록 불일치", "역할 ID 부재·중복 등 기대 목록 불일치 시 제품 호출 전 거부 + 후보 계약도 합성 역할 ID 거부", ["RDR2-N01", "R2-A"])
def rr48():
    ids = H.mailbox_expected_ids()
    dup = ["SUITE-02" if x == "T-06" else x for x in ids]          # SUITE-02 2회 → 기대 목록 중복으로 PRE 거부
    missing = ["SUITE-02-ALT" if x == "SUITE-02" else x for x in ids]  # SUITE-02 0회 → 역할 계약 불일치로 PRE 거부
    sc_a = H.mailbox_scenario("rr48_duplicate_role", expected_ids=dup)
    ra = H.run(H.mailbox_cmd(sc_a)); ea, ja = err_of(ra)
    sc_b = H.mailbox_scenario("rr48_missing_role", expected_ids=missing)
    rb = H.run(H.mailbox_cmd(sc_b)); eb, jb = err_of(rb)
    mut = copy.deepcopy(CAND)
    mb = next(t for t in mut["targets"] if t["candidate_id"] == "mailbox")
    mb["result_capture"]["required_role_ids"] = {"E2E_TRACE_REREAD": "MB-Z04", "FAILURE_INJECTION_EXIT_CODE": "MB-SUITE-02"}
    vr = V.validate_candidate(mut, R4_DIR, check_wrapper_files=False)
    obs = {"duplicate_case": {"rc": ra["rc"], "error": ea,
                              "errors": [x.get("error") for x in (ja.get("detail") or {}).get("role_contract_errors", [])],
                              "results_dir_files": sorted(os.listdir(_out_dir_mb(sc_a)))},
           "missing_case": {"rc": rb["rc"], "error": eb,
                            "errors": [x.get("error") for x in (jb.get("detail") or {}).get("role_contract_errors", [])],
                            "role_counts": (jb.get("detail") or {}).get("role_counts"),
                            "results_dir_files": sorted(os.listdir(_out_dir_mb(sc_b)))},
           "candidate_with_mb_role_ids_rejected": vr["checks"]["required_role_id_contract_consistent"] is False}
    ok = (ra["rc"] == 78 and ea == "EXPECTED_IDS_CONTAIN_DUPLICATES"
          and obs["duplicate_case"]["results_dir_files"] == []
          and rb["rc"] == 78 and eb == "REQUIRED_ROLE_ID_CONTRACT_MISMATCH"
          and obs["missing_case"]["results_dir_files"] == []
          and "REQUIRED_ROLE_ID_NOT_EXACTLY_ONCE_IN_EXPECTED_IDS" in obs["missing_case"]["errors"]
          and obs["missing_case"]["role_counts"]["FAILURE_INJECTION_EXIT_CODE"]["count_in_expected_ids"] == 0
          and obs["candidate_with_mb_role_ids_rejected"])
    return ok, obs


@test("RR-49", "실제 Mailbox 동결 결과 읽기 전용 구조 대조", "필수 역할 ID 각각 정확히 1건 + 상세 의미·ID 체계·그룹이 수집기/fixture 계약과 일치(동결 원본 무수정)", ["RDR2-N01", "RDR2-N07", "R2-B"])
def rr49():
    frozen = Path("/workspace/downloads/iaas-mailbox-offline-v013/test-results.json")
    before = {"bytes": frozen.stat().st_size, "sha256": H.sha256_file(frozen)}
    parity = PCP.run_parity()
    after = {"bytes": frozen.stat().st_size, "sha256": H.sha256_file(frozen)}
    mbw = load_module(H.MAILBOX_WRAPPER, "mb_wrapper_rr49")
    doc = json.loads(frozen.read_text(encoding="utf-8"))
    rows = {c["id"]: c for c in doc["checks"]}
    z04 = mbw.check_z04_detail(rows.get("Z-04"))
    s02 = mbw.check_suite02_detail(rows.get("SUITE-02"))
    obs = {"frozen_file_unchanged": before == after, "frozen_sha256": before["sha256"],
           "parity_ok": parity["ok"],
           "role_counts_in_frozen": parity["mailbox"]["role_id_counts_in_product_result"],
           "wrapper_z04_detail_check_on_product_result": z04,
           "wrapper_suite02_detail_check_on_product_result": s02,
           "fixture_id_set_equals_product": parity["mailbox"]["fixture_id_set_equals_product"],
           "fixture_groups_equal_product": parity["mailbox"]["fixture_groups_equal_product"]}
    ok = (obs["frozen_file_unchanged"] and parity["ok"]
          and all(v == 1 for v in parity["mailbox"]["role_id_counts_in_product_result"].values())
          and z04["ok"] and s02["ok"]
          and parity["mailbox"]["fixture_id_set_equals_product"]
          and parity["mailbox"]["fixture_groups_equal_product"])
    return ok, obs


@test("RR-50", "E2E SUITE-02 상태 PASS·상세 fail=0 모순", "상태 PASS 와 상세 증거 모순 시 수집 실패(상세 독립 의미 대조)", ["RDR2-N02", "R2-C"])
def rr50():
    sc, r, m = e2e_run("rr50_e2e_detail_fail0", fault="suite02_detail_fail0")
    c = m["collection_contract_109"]
    sem = c["core_detail_semantics"]["SUITE-02-FAILURE-INJECTION-EXIT-NONZERO"]
    # contrast: R1 wrapper misses this contradiction (status-only judgement)
    sc1 = H.e2e_scenario("rr50_e2e_detail_fail0_r1")
    r1 = H.run(_e2e_cmd_for(R1_E2E_WRAPPER, sc1), env_extra={"IAAS_SYNTH_FAULT": "suite02_detail_fail0"})
    m1 = scenario_manifest(sc1, "e2e")
    obs = {"r2": {"rc": r["rc"], "manifest_ok": m["manifest_ok"], "final_exit_code": m["outcome"]["final_exit_code"],
                  "row_status": sem.get("status"), "detail_errors": sem["errors"],
                  "core_detail_semantics_ok": c["core_detail_semantics_ok"]},
           "r1_wrapper_same_fault": {"rc": r1["rc"], "manifest_ok": m1["manifest_ok"] if m1 else None,
                                     "nested_suite02_row_pass": (m1 or {}).get("manifest_ok_conditions", {}).get("nested_suite02_row_pass")}}
    ok = (r["rc"] != 0 and m["manifest_ok"] is False and m["outcome"]["final_exit_code"] != 0
          and sem.get("status") == "PASS" and "SUITE02_NESTED_FAIL_NOT_1" in sem["errors"]
          and c["core_detail_semantics_ok"] is False
          and m1 is not None and m1["manifest_ok"] is True and r1["rc"] == 0)
    return ok, obs


@test("RR-51", "E2E 실패 주입 존재 여부 false·상태 PASS", "simulated_fail_present=false 인데 상태 PASS 인 모순 시 수집 실패", ["RDR2-N02", "R2-C"])
def rr51():
    sc, r, m = e2e_run("rr51_e2e_simulated_missing", fault="suite02_simulated_missing")
    c = m["collection_contract_109"]
    sem = c["core_detail_semantics"]["SUITE-02-FAILURE-INJECTION-EXIT-NONZERO"]
    obs = {"rc": r["rc"], "manifest_ok": m["manifest_ok"], "final_exit_code": m["outcome"]["final_exit_code"],
           "row_status": sem.get("status"), "detail_errors": sem["errors"],
           "nested_simulated_fail_present": (sem.get("observed") or {}).get("nested_summary", {}).get("simulated_fail_present"),
           "core_detail_semantics_ok": c["core_detail_semantics_ok"]}
    ok = (r["rc"] != 0 and m["manifest_ok"] is False and m["outcome"]["final_exit_code"] != 0
          and sem.get("status") == "PASS" and "SUITE02_NESTED_SIMULATED_FAIL_PRESENT_NOT_TRUE" in sem["errors"]
          and c["core_detail_semantics_ok"] is False)
    return ok, obs


@test("RR-52", "Mailbox SUITE-02 PASS 이나 child rc/FAIL/detail 모순", "child_returncode·child_totals.FAIL·child_fail_ids·child_results_removed 모순 시 수집 실패", ["RDR2-N01", "RDR2-N02", "R2-C"])
def rr52():
    results = {}
    for fault in ("suite02_detail_rc0", "suite02_detail_fail0", "suite02_detail_removed_false", "suite02_detail_failids_empty"):
        sc, r, m = mb_run("rr52_mb_" + fault, fault=fault)
        c = m["collection_contract_130"]
        sem = c["core_detail_semantics"]["SUITE-02"]
        results[fault] = {"rc": r["rc"], "manifest_ok": m["manifest_ok"], "final_exit_code": m["outcome"]["final_exit_code"],
                          "row_status": sem.get("status"), "detail_errors": sem["errors"],
                          "suite02_detail_semantics_ok": m["manifest_ok_conditions"]["suite02_detail_semantics_ok"]}
    expect = {"suite02_detail_rc0": "SUITE02_CHILD_RETURNCODE_NOT_1",
              "suite02_detail_fail0": "SUITE02_CHILD_TOTALS_FAIL_LT_1",
              "suite02_detail_removed_false": "SUITE02_CHILD_RESULTS_REMOVED_NOT_TRUE",
              "suite02_detail_failids_empty": "SUITE02_CHILD_FAIL_IDS_INVALID"}
    ok = all(v["rc"] != 0 and v["manifest_ok"] is False and v["row_status"] == "PASS"
             and v["suite02_detail_semantics_ok"] is False and expect[k] in v["detail_errors"]
             for k, v in results.items())
    return ok, {"cases": results}


@test("RR-53", "checks가 배열 아닌 유효 JSON", "구조 오류에서도 정상 실패 매니페스트·원본 보존·재실행 금지(E2E·Mailbox)", ["RDR2-N03", "R2-D"])
def rr53():
    sc, r, m = e2e_run("rr53_e2e_checks_not_list", fault="structure_checks_not_list")
    rp = Path(sc["slots"]["out_dir"]) / "e2e-test-results.json"
    raw = rp.read_bytes()
    valid_json = True
    try:
        json.loads(raw.decode("utf-8"))
    except Exception:
        valid_json = False
    c = m["collection_contract_109"]
    e_out = m["evidence_outcome"]
    obs = {"e2e": {"rc": r["rc"], "result_file_is_valid_json": valid_json,
                   "result_file_preserved_bytes": len(raw),
                   "result_sha_matches_manifest": e_out["original_results_file"]["sha256"] == H.sha256_bytes(raw),
                   "manifest_ok": m["manifest_ok"], "collector_status": m["outcome"]["collector_validation_status"],
                   "error_class": c.get("error_class"),
                   "first_error_field": (c.get("result_structure_validation") or {}).get("first_error_field"),
                   "structure_errors_sample": [x.get("error") for x in (c.get("result_structure_validation") or {}).get("errors", [])[:4]],
                   "re_execution_allowed": m["outcome"]["re_execution_allowed"],
                   "automatic_retry": m["outcome"]["automatic_retry"],
                   "final_exit_code": m["outcome"]["final_exit_code"]}}
    scm, rm, mm = mb_run("rr53_mb_checks_not_list", fault="structure_checks_not_list")
    cm = mm["collection_contract_130"]
    obs["mailbox"] = {"rc": rm["rc"], "manifest_ok": mm["manifest_ok"],
                      "collector_status": mm["outcome"]["collector_validation_status"],
                      "error_class": cm.get("error_class"),
                      "first_error_field": (cm.get("result_structure_validation") or {}).get("first_error_field"),
                      "re_execution_allowed": mm["outcome"]["re_execution_allowed"],
                      "automatic_retry": mm["outcome"]["automatic_retry"],
                      "final_exit_code": mm["outcome"]["final_exit_code"]}
    ok = (obs["e2e"]["rc"] != 0 and valid_json and obs["e2e"]["manifest_ok"] is False
          and obs["e2e"]["result_sha_matches_manifest"]
          and obs["e2e"]["collector_status"] == "FAIL_STRUCTURE_ERROR"
          and obs["e2e"]["error_class"] == "STRUCTURE_ERROR" and obs["e2e"]["first_error_field"] == "checks"
          and "CHECKS_NOT_A_LIST" in obs["e2e"]["structure_errors_sample"]
          and obs["e2e"]["re_execution_allowed"] is False and obs["e2e"]["automatic_retry"] is False
          and obs["mailbox"]["rc"] != 0 and obs["mailbox"]["manifest_ok"] is False
          and obs["mailbox"]["collector_status"] == "FAIL_STRUCTURE_ERROR"
          and obs["mailbox"]["first_error_field"] == "checks"
          and obs["mailbox"]["re_execution_allowed"] is False and obs["mailbox"]["automatic_retry"] is False)
    return ok, obs


@test("RR-54", "비문자열 ID 또는 잘못된 group/status 자료형", "구조 오류 기록·자동 재실행 금지·실패 매니페스트 정상 기록", ["RDR2-N03", "R2-D"])
def rr54():
    cases = {}
    spec = (("e2e", "structure_id_list", "ID_NOT_NONEMPTY_STRING"),
            ("e2e", "structure_status_null", "STATUS_INVALID"),
            ("mailbox", "structure_group_object", "GROUP_NOT_NONEMPTY_STRING"),
            ("mailbox", "structure_status_null", "STATUS_INVALID"))
    for i, (kind, fault, want_err) in enumerate(spec):
        name = f"rr54_{kind}_{fault}_{i}"
        if kind == "e2e":
            sc, r, m = e2e_run(name, fault=fault)
            c = m["collection_contract_109"]
        else:
            sc, r, m = mb_run(name, fault=fault)
            c = m["collection_contract_130"]
        errs = [x.get("error") for x in (c.get("result_structure_validation") or {}).get("errors", [])]
        cases[f"{kind}:{fault}"] = {"rc": r["rc"], "manifest_ok": m["manifest_ok"],
                                    "collector_status": m["outcome"]["collector_validation_status"],
                                    "want_error_present": want_err in errs,
                                    "first_error_field": (c.get("result_structure_validation") or {}).get("first_error_field"),
                                    "re_execution_allowed": m["outcome"]["re_execution_allowed"],
                                    "automatic_retry": m["outcome"]["automatic_retry"],
                                    "final_exit_code": m["outcome"]["final_exit_code"]}
    ok = all(v["rc"] != 0 and v["manifest_ok"] is False and v["collector_status"] == "FAIL_STRUCTURE_ERROR"
             and v["want_error_present"] and v["re_execution_allowed"] is False and v["automatic_retry"] is False
             for v in cases.values())
    return ok, {"cases": cases}


@test("RR-55", "readback/harness 자료형 오류", "원본 결과 파일과 실패 증거(매니페스트·영수증) 보존", ["RDR2-N03", "RDR2-N05", "R2-D"])
def rr55():
    sc, r, m = e2e_run("rr55_e2e_readback_string", fault="structure_readback_string")
    rp = Path(sc["slots"]["out_dir"]) / "e2e-test-results.json"
    raw = rp.read_bytes()
    c = m["collection_contract_109"]
    e_errs = [x.get("error") for x in (c.get("result_structure_validation") or {}).get("errors", [])]
    rp_mb = None
    scm, rm, mm = mb_run("rr55_mb_fi_string", fault="structure_fi_string")
    rp_mb = Path(scm["slots"]["results_file"]).read_bytes()
    cm = mm["collection_contract_130"]
    m_errs = [x.get("error") for x in (cm.get("result_structure_validation") or {}).get("errors", [])]
    outd = Path(sc["slots"]["out_dir"])
    receipt_exists = (outd / "e2e-collector-final-receipt.json").is_file()
    obs = {"e2e": {"rc": r["rc"], "manifest_ok": m["manifest_ok"],
                   "collector_status": m["outcome"]["collector_validation_status"],
                   "first_error_field": (c.get("result_structure_validation") or {}).get("first_error_field"),
                   "structure_errors": e_errs, "original_file_preserved_bytes": len(raw),
                   "original_file_preserved_sha_matches": m["evidence_outcome"]["original_results_file"]["sha256"] == H.sha256_bytes(raw),
                   "first_error_field_ok": "ARTIFACT_READBACK_NOT_OBJECT" in e_errs,
                   "receipt_exists": receipt_exists, "final_exit_code": m["outcome"]["final_exit_code"]},
           "mailbox": {"rc": rm["rc"], "manifest_ok": mm["manifest_ok"],
                       "collector_status": mm["outcome"]["collector_validation_status"],
                       "first_error_field": (cm.get("result_structure_validation") or {}).get("first_error_field"),
                       "structure_errors": m_errs,
                       "original_file_preserved_bytes": len(rp_mb),
                       "original_file_preserved_sha_matches": mm["evidence_outcome"]["original_results_file"]["sha256"] == H.sha256_bytes(rp_mb),
                       "receipt_exists": (Path(scm["slots"]["results_file"]).parent / "mailbox-collector-final-receipt.json").is_file()}}
    ok = (obs["e2e"]["rc"] != 0 and obs["e2e"]["manifest_ok"] is False
          and obs["e2e"]["collector_status"] == "FAIL_STRUCTURE_ERROR"
          and obs["e2e"]["first_error_field"] == "artifact_readback"
          and obs["e2e"]["first_error_field_ok"]
          and obs["e2e"]["original_file_preserved_sha_matches"] and obs["e2e"]["receipt_exists"]
          and obs["mailbox"]["rc"] != 0 and obs["mailbox"]["manifest_ok"] is False
          and obs["mailbox"]["collector_status"] == "FAIL_STRUCTURE_ERROR"
          and obs["mailbox"]["first_error_field"] == "harness.final_results_integrity"
          and "FINAL_RESULTS_INTEGRITY_NOT_OBJECT" in obs["mailbox"]["structure_errors"]
          and obs["mailbox"]["original_file_preserved_sha_matches"] and obs["mailbox"]["receipt_exists"])
    return ok, obs


@test("RR-56", "기존 영역 동일 파일명·내용 변경 합성 사례", "허용 범위 내용 해시 대조로 불일치 검출, 범위 밖은 UNCONFIRMED 로 정직 표기", ["RDR2-N04", "R2-E"])
def rr56():
    cases = {}
    for kind in ("e2e", "mailbox"):
        name = f"rr56_old_track_{kind}"
        ot = H.WORK_ROOT / name / "tmp_base" / "old_track"
        sc = (H.e2e_scenario(name, old_track_temp_root=str(ot)) if kind == "e2e"
              else H.mailbox_scenario(name, old_track_temp_root=str(ot)))
        ot.mkdir(parents=True, exist_ok=True)
        (ot / "evidence.txt").write_bytes(b"ORIGINAL-CONTENT-1")
        cmd = H.e2e_cmd(sc) if kind == "e2e" else H.mailbox_cmd(sc)
        r = H.run(cmd, env_extra={"IAAS_SYNTH_FAULT": "mutate_old_track", "IAAS_SYNTH_OLD_TRACK": str(ot)})
        m = scenario_manifest(sc, kind)
        o = m["old_track_observation"]
        cases[kind] = {"rc": r["rc"], "manifest_ok": m["manifest_ok"],
                       "existence_unchanged": o["existence_unchanged"],
                       "directory_entries_unchanged": o["directory_entries_unchanged"],
                       "content_snapshot_status": o["content_snapshot_status"],
                       "content_snapshot_unchanged": o["content_snapshot_unchanged"],
                       "content_changed_files": o["content_changed_files"],
                       "observed_scope_unchanged": o["observed_scope_unchanged"],
                       "condition_old_track_observed_scope_unchanged": m["manifest_ok_conditions"]["old_track_observed_scope_unchanged"],
                       "transient_writes_status": o["transient_writes_status"],
                       "os_readonly_enforcement": o["os_readonly_enforcement"],
                       "full_untouched_certified": o["full_untouched_certified"]}
    # out-of-scope honesty: normal run (old track path outside approved temp area)
    _, _, me = e2e_normal()
    o_norm = me["old_track_observation"]
    out_scope = {"content_snapshot_scope": o_norm["content_snapshot_scope"],
                 "content_snapshot_unchanged": o_norm["content_snapshot_unchanged"],
                 "content_snapshot_status": o_norm["content_snapshot_status"],
                 "content_snapshot_before": o_norm["content_snapshot_before"],
                 "transient_writes_during_execution": o_norm["transient_writes_during_execution"],
                 "transient_writes_status": o_norm["transient_writes_status"],
                 "os_readonly_enforcement": o_norm["os_readonly_enforcement"],
                 "full_untouched_certified": o_norm["full_untouched_certified"],
                 "existence_unchanged": o_norm["existence_unchanged"],
                 "directory_entries_unchanged": o_norm["directory_entries_unchanged"]}
    ok = all(v["rc"] != 0 and v["manifest_ok"] is False
             and v["existence_unchanged"] is True and v["directory_entries_unchanged"] is True
             and v["content_snapshot_status"] == "MISMATCH" and v["content_snapshot_unchanged"] is False
             and v["content_changed_files"] == ["evidence.txt"] and v["observed_scope_unchanged"] is False
             and v["condition_old_track_observed_scope_unchanged"] is False
             and v["transient_writes_status"] == "UNCONFIRMED" and v["os_readonly_enforcement"] == "UNCONFIRMED"
             and v["full_untouched_certified"] is False for v in cases.values())
    ok = ok and (out_scope["content_snapshot_unchanged"] is None
                 and out_scope["content_snapshot_status"] == "UNCONFIRMED_OUT_OF_APPROVED_OBSERVATION_SCOPE"
                 and out_scope["content_snapshot_before"] is None
                 and out_scope["transient_writes_status"] == "UNCONFIRMED"
                 and out_scope["os_readonly_enforcement"] == "UNCONFIRMED"
                 and out_scope["full_untouched_certified"] is False)
    return ok, {"cases": cases, "out_of_approved_scope": out_scope}


@test("RR-57", "manifest 작성 이후 추가 출력 합성 사례", "성공 상태 최종 소비 차단 — 봉인 영수증 불일치·conflict 기록·상위 수락 거부", ["RDR2-N05", "R2-E"])
def rr57():
    out = {}
    for kind in ("e2e", "mailbox"):
        name = f"rr57_after_manifest_{kind}"
        sc = H.e2e_scenario(name) if kind == "e2e" else H.mailbox_scenario(name)
        r = H.run(H.e2e_cmd(sc) if kind == "e2e" else H.mailbox_cmd(sc),
                  env_extra={"IAAS_SYNTH_FAULT": "extra_after_manifest"})
        outd = Path(sc["slots"]["out_dir"]) if kind == "e2e" else Path(_out_dir_mb(sc))
        mname = "e2e-collector-manifest.json" if kind == "e2e" else "mailbox-collector-manifest.json"
        rname = "e2e-collector-final-receipt.json" if kind == "e2e" else "mailbox-collector-final-receipt.json"
        cname = "e2e-collector-final-receipt-conflict.json" if kind == "e2e" else "mailbox-collector-final-receipt-conflict.json"
        m = json.loads((outd / mname).read_text(encoding="utf-8"))
        rc = json.loads((outd / rname).read_text(encoding="utf-8"))
        wrapper = load_module(H.E2E_WRAPPER if kind == "e2e" else H.MAILBOX_WRAPPER, f"w_rr57_{kind}")
        v_actual = wrapper.verify_final_evidence(outd / mname, outd / rname, r["rc"], results_dir=outd)
        v_zero = wrapper.verify_final_evidence(outd / mname, outd / rname, 0, results_dir=outd)
        out[kind] = {"rc": r["rc"],
                     "provisional_manifest_role": m.get("record_role"),
                     "manifest_ok": m["manifest_ok"], "manifest_final_exit_code": m["outcome"]["final_exit_code"],
                     "manifest_collector_status": m["outcome"]["collector_validation_status"],
                     "manifest_alone_insufficient": m["provisional_manifest_contract"]["manifest_alone_insufficient_for_acceptance"],
                     "receipt_process_exit_code": rc["process_exit_code"], "receipt_final_decision": rc["final_decision"],
                     "receipt_final_consistent": rc["final_consistent"],
                     "receipt_extra_after_manifest": rc["post_manifest_observation"]["extra_after_manifest"],
                     "conflict_file_exists": (outd / cname).is_file(),
                     "verify_actual_rc": {"accepted": v_actual["accepted"], "reasons": v_actual["reasons"]},
                     "verify_with_zero_rc": {"accepted": v_zero["accepted"], "reasons": v_zero["reasons"]}}
    ok = all(v["rc"] != 0 and v["provisional_manifest_role"] == "PROVISIONAL_COLLECTOR_MANIFEST"
             and v["manifest_ok"] is True and v["manifest_final_exit_code"] == 0
             and v["manifest_collector_status"] == "PASS" and v["manifest_alone_insufficient"] is True
             and v["receipt_process_exit_code"] == 1
             and v["receipt_final_decision"] == "FAIL_EXTRA_OUTPUT_AFTER_MANIFEST"
             and v["receipt_final_consistent"] is False
             and len(v["receipt_extra_after_manifest"]) == 1 and v["conflict_file_exists"]
             and v["verify_actual_rc"]["accepted"] is False and v["verify_with_zero_rc"]["accepted"] is False
             for v in out.values())
    return ok, out


@test("RR-58", "성공 manifest와 실제 비정상 반환코드 충돌", "최종 수락 거부 및 불일치 증거 보존(반환코드 충돌·manifest 변조)", ["RDR2-N05", "R2-E"])
def rr58():
    sc, r, m = e2e_normal()
    outd = Path(sc["slots"]["out_dir"])
    mn, rn = outd / "e2e-collector-manifest.json", outd / "e2e-collector-final-receipt.json"
    w = load_module(H.E2E_WRAPPER, "e2e_wrapper_rr58")
    v_ok = w.verify_final_evidence(mn, rn, r["rc"], results_dir=outd)
    v_rc = w.verify_final_evidence(mn, rn, 1, results_dir=outd)
    # tamper copy: manifest bytes changed after receipt → sha mismatch
    copy_dir = H.WORK_ROOT / "rr58_tampered_copy"
    if copy_dir.exists():
        shutil.rmtree(copy_dir)
    shutil.copytree(outd, copy_dir)
    cm, cr = copy_dir / "e2e-collector-manifest.json", copy_dir / "e2e-collector-final-receipt.json"
    raw = cm.read_bytes()
    cm.write_bytes(raw.replace(b'"manifest_ok": true', b'"manifest_ok": true ', 1))
    v_sha = w.verify_final_evidence(cm, cr, r["rc"], results_dir=copy_dir)
    obs = {"normal_run_rc": r["rc"], "verify_normal": {"accepted": v_ok["accepted"], "reasons": v_ok["reasons"]},
           "success_manifest_with_rc_1": {"accepted": v_rc["accepted"], "reasons": v_rc["reasons"],
                                          "evidence": v_rc["evidence"]},
           "tampered_manifest_copy": {"accepted": v_sha["accepted"], "reasons": v_sha["reasons"]}}
    ok = (v_ok["accepted"] is True and v_rc["accepted"] is False
          and "PROCESS_RETURNCODE_RECEIPT_MISMATCH" in v_rc["reasons"]
          and v_rc["evidence"]["caller_process_returncode"] == 1
          and v_rc["evidence"]["receipt_process_exit_code"] == 0
          and v_sha["accepted"] is False and "MANIFEST_SHA256_RECEIPT_MISMATCH" in v_sha["reasons"])
    return ok, obs


@test("RR-59", "합성 기준선 파일 내용만 변경", "changed 에 실제 변경 대상과 전후 바이트·SHA 를 정확히 표시(합성 복제본만)", ["RDR2-N06", "R2-F"])
def rr59():
    root = H.WORK_ROOT / "rr59_synth_baseline"
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)
    (root / "a.txt").write_bytes(b"alpha-000")
    (root / "b.txt").write_bytes(b"bravo-000")
    (root / "sub").mkdir()
    (root / "sub" / "c.txt").write_bytes(b"charlie")
    pre = HV.snapshot_dir_tree(root)
    (root / "b.txt").write_bytes(b"bravo-999")   # same length, different content
    post = HV.snapshot_dir_tree(root)
    diag = HV.diagnose_maps(pre, post)
    obs = {"pre_count": len(pre), "post_count": len(post), "changed": diag["changed"],
           "changed_count": diag["changed_count"], "missing_count": diag["missing_count"],
           "added_count": diag["added_count"], "unchanged_count": diag["unchanged_count"]}
    ok = (diag["changed_count"] == 1 and diag["changed"][0]["rel"] == "b.txt"
          and diag["changed"][0]["pre_bytes"] == diag["changed"][0]["post_bytes"] == len(b"bravo-000")
          and diag["changed"][0]["pre_sha256"] == H.sha256_bytes(b"bravo-000")
          and diag["changed"][0]["post_sha256"] == H.sha256_bytes(b"bravo-999")
          and diag["missing_count"] == 0 and diag["added_count"] == 0 and diag["unchanged_count"] == 2)
    return ok, obs


@test("RR-60", "합성 기준선 파일 누락·추가", "승인된 관측 범위(디렉터리 열거)에서 missing/added 를 정확히 구분(합성 복제본만)", ["RDR2-N06", "R2-F"])
def rr60():
    root = H.WORK_ROOT / "rr60_synth_baseline"
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)
    (root / "a.txt").write_bytes(b"alpha-000")
    (root / "b.txt").write_bytes(b"bravo-000")
    pre = HV.snapshot_dir_tree(root)
    (root / "b.txt").unlink()
    (root / "c.txt").write_bytes(b"charlie-new")
    post = HV.snapshot_dir_tree(root)
    diag = HV.diagnose_maps(pre, post)
    obs = {"changed_count": diag["changed_count"], "unchanged_count": diag["unchanged_count"],
           "missing": diag["missing"], "added": diag["added"],
           "missing_rels": [x["rel"] for x in diag["missing"]], "added_rels": [x["rel"] for x in diag["added"]],
           "scope": "FULL_DIRECTORY_ENUMERATION (synthetic clone directory only)"}
    ok = (diag["changed_count"] == 0 and diag["unchanged_count"] == 1
          and [x["rel"] for x in diag["missing"]] == ["b.txt"] and [x["rel"] for x in diag["added"]] == ["c.txt"]
          and diag["missing"][0]["pre_sha256"] == H.sha256_bytes(b"bravo-000")
          and diag["added"][0]["post_sha256"] == H.sha256_bytes(b"charlie-new"))
    return ok, obs


# =========================================================================== #
# RR-61 .. RR-72  (R3-A..R3-D 신규 회귀시험 — Astra READINESS-01 Round 3 §10.2)
# =========================================================================== #
_WRAPPER_MODS: dict[str, object] = {}


def _wrap(kind: str):
    if kind not in _WRAPPER_MODS:
        _WRAPPER_MODS[kind] = load_module(H.E2E_WRAPPER if kind == "e2e" else H.MAILBOX_WRAPPER,
                                          f"r4_wrapper_{kind}")
    return _WRAPPER_MODS[kind]


def _out_dir(sc: dict, kind: str) -> str:
    return sc["slots"]["out_dir"] if kind == "e2e" else os.path.dirname(sc["slots"]["results_file"])


def _mr_names(kind: str) -> tuple[str, str, str]:
    if kind == "e2e":
        return ("e2e-collector-manifest.json", "e2e-collector-final-receipt.json",
                "e2e-collector-final-receipt-conflict.json")
    return ("mailbox-collector-manifest.json", "mailbox-collector-final-receipt.json",
            "mailbox-collector-final-receipt-conflict.json")


def _result_name(kind: str) -> str:
    return "e2e-test-results.json" if kind == "e2e" else "mailbox-test-results.json"


def _trace_name(kind: str) -> str:
    return "e2e-trace.json" if kind == "e2e" else "mailbox-e2e-demo-trace.json"


def _run_normal(kind: str, name: str):
    sc = H.e2e_scenario(name) if kind == "e2e" else H.mailbox_scenario(name)
    r = H.run(H.e2e_cmd(sc) if kind == "e2e" else H.mailbox_cmd(sc))
    return sc, r


def _verify(kind: str, sc: dict, rc, *, results_dir="__default__"):
    outd = _out_dir(sc, kind)
    mn, rn, _cn = _mr_names(kind)
    w = _wrap(kind)
    if results_dir == "__default__":
        results_dir = outd
    return w.verify_final_evidence(os.path.join(outd, mn), os.path.join(outd, rn), rc, results_dir=results_dir)


def _verify_paths(kind: str, outd: str, rc, *, results_dir="__default__"):
    mn, rn, _cn = _mr_names(kind)
    w = _wrap(kind)
    if results_dir == "__default__":
        results_dir = outd
    return w.verify_final_evidence(os.path.join(outd, mn), os.path.join(outd, rn), rc, results_dir=results_dir)


def _neg_compact(v: dict, extra: dict | None = None) -> dict:
    ev = v.get("evidence") or {}
    re_m = ev.get("reverified_outputs") or {}
    compact_outputs = {}
    for k, x in re_m.items():
        cur = x.get("measured") or {}
        compact_outputs[k] = {
            "recorded_bytes": x.get("recorded_bytes"), "recorded_sha256": x.get("recorded_sha256"),
            "measured_kind": cur.get("kind"), "measured_bytes": cur.get("bytes"), "measured_sha256": cur.get("sha256"),
            "bytes_match": x.get("bytes_match"), "sha256_match": x.get("sha256_match"),
        }
    d = {"accepted": v.get("accepted"), "reasons": v.get("reasons"),
         "results_dir": ev.get("results_dir"), "results_dir_kind": ev.get("results_dir_kind"),
         "required_evidence_files": ev.get("required_evidence_files"),
         "results_dir_listing": ev.get("results_dir_listing"),
         "results_dir_missing_files": ev.get("results_dir_missing_files"),
         "results_dir_extra_files": ev.get("results_dir_extra_files"),
         "receipt_conflict_file_present": ev.get("receipt_conflict_file_present"),
         "reverified_outputs": compact_outputs,
         "manifest_actual_sha256": ev.get("manifest_actual_sha256"),
         "manifest_sha256_in_receipt": ev.get("manifest_sha256_in_receipt"),
         "manifest_record_role": ev.get("manifest_record_role"),
         "manifest_final_exit_code": ev.get("manifest_final_exit_code"),
         "manifest_final_exit_code_type": ev.get("manifest_final_exit_code_type"),
         "receipt_process_exit_code": ev.get("receipt_process_exit_code"),
         "receipt_process_exit_code_type": ev.get("receipt_process_exit_code_type"),
         "caller_process_returncode": ev.get("caller_process_returncode"),
         # R4-A/RDR4-N01·N02: 고정 필수 출력 집합·재측정 완료 AND 조건 필드
         "required_raw_output_files": ev.get("required_raw_output_files"),
         "allowed_output_set_verified": ev.get("allowed_output_set_verified"),
         "allowed_output_names_argument_present": ev.get("allowed_output_names_argument_present"),
         "allowed_output_names_argument_type": ev.get("allowed_output_names_argument_type"),
         "allowed_output_names_argument_violation": ev.get("allowed_output_names_argument_violation"),
         "directory_state_verified": ev.get("directory_state_verified"),
         "directory_boundary_verified": ev.get("directory_boundary_verified"),
         "listing_verified": ev.get("listing_verified"),
         "raw_remeasurement_completed": ev.get("raw_remeasurement_completed"),
         "remeasured_output_names": ev.get("remeasured_output_names"),
         "all_required_outputs_match_recorded": ev.get("all_required_outputs_match_recorded"),
         "acceptance_conditions": v.get("acceptance_conditions")}
    if extra:
        d.update(extra)
    return d


@test("RR-61", "정상 봉인 이후 필수 결과 파일 누락",
      "최종 수락 거부 — 결과 JSON 재측정 실패·REQUIRED_OUTPUT_MISSING(E2E·Mailbox)",
      ["RDR3-N01", "RDR3-N05", "RDR2-N05", "R3-A", "EX-C01"])
def rr61():
    out = {}
    for kind in ("e2e", "mailbox"):
        sc, r = _run_normal(kind, f"rr61_{kind}_missing_result")
        base = _verify(kind, sc, r["rc"])
        outd = _out_dir(sc, kind)
        tgt = os.path.join(outd, _result_name(kind))
        os.unlink(tgt)
        v = _verify(kind, sc, r["rc"])
        out[kind] = {"normal_run_rc": r["rc"], "baseline_accepted": base["accepted"],
                     "baseline_reasons": base["reasons"], "deleted_file": _result_name(kind),
                     "post_delete": _neg_compact(v)}
    ok = all(out[k]["normal_run_rc"] == 0 and out[k]["baseline_accepted"] is True
             and out[k]["post_delete"]["accepted"] is False
             and f"REQUIRED_OUTPUT_MISSING:{_result_name(k)}" in out[k]["post_delete"]["reasons"]
             and "RESULTS_DIR_REQUIRED_FILES_MISSING" in out[k]["post_delete"]["reasons"]
             and out[k]["post_delete"]["reverified_outputs"][_result_name(k)]["measured_kind"] == "missing"
             for k in out)
    return ok, out


@test("RR-62", "정상 봉인 이후 trace 또는 보조 출력 누락",
      "최종 수락 거부 — 필수 trace·보조 산출물 재측정 실패(E2E 2파일·Mailbox trace)",
      ["RDR3-N01", "RDR2-N05", "R3-A", "EX-C01", "EX-C02"])
def rr62():
    out = {}
    sc, r = _run_normal("e2e", "rr62_e2e_missing_aux")
    base = _verify("e2e", sc, r["rc"])
    outd = _out_dir(sc, "e2e")
    deleted = ["e2e-trace.json", "e2e-fault-point-results.json"]
    for n in deleted:
        os.unlink(os.path.join(outd, n))
    v = _verify("e2e", sc, r["rc"])
    out["e2e"] = {"normal_run_rc": r["rc"], "baseline_accepted": base["accepted"],
                  "baseline_reasons": base["reasons"], "deleted_files": deleted, "post_delete": _neg_compact(v)}
    scm, rm = _run_normal("mailbox", "rr62_mailbox_missing_trace")
    basem = _verify("mailbox", scm, rm["rc"])
    outdm = _out_dir(scm, "mailbox")
    os.unlink(os.path.join(outdm, "mailbox-e2e-demo-trace.json"))
    vm = _verify("mailbox", scm, rm["rc"])
    out["mailbox"] = {"normal_run_rc": rm["rc"], "baseline_accepted": basem["accepted"],
                      "baseline_reasons": basem["reasons"], "deleted_files": ["mailbox-e2e-demo-trace.json"],
                      "post_delete": _neg_compact(vm)}
    ok_e2e = (out["e2e"]["normal_run_rc"] == 0 and out["e2e"]["baseline_accepted"] is True
              and out["e2e"]["post_delete"]["accepted"] is False
              and "REQUIRED_OUTPUT_MISSING:e2e-trace.json" in out["e2e"]["post_delete"]["reasons"]
              and "REQUIRED_OUTPUT_MISSING:e2e-fault-point-results.json" in out["e2e"]["post_delete"]["reasons"]
              and out["e2e"]["post_delete"]["reverified_outputs"]["e2e-trace.json"]["measured_kind"] == "missing"
              and out["e2e"]["post_delete"]["reverified_outputs"]["e2e-fault-point-results.json"]["measured_kind"] == "missing")
    ok_mb = (out["mailbox"]["normal_run_rc"] == 0 and out["mailbox"]["baseline_accepted"] is True
             and out["mailbox"]["post_delete"]["accepted"] is False
             and "REQUIRED_OUTPUT_MISSING:mailbox-e2e-demo-trace.json" in out["mailbox"]["post_delete"]["reasons"]
             and out["mailbox"]["post_delete"]["reverified_outputs"]["mailbox-e2e-demo-trace.json"]["measured_kind"] == "missing")
    return bool(ok_e2e and ok_mb), out


@test("RR-63", "정상 봉인 이후 동일 파일명·같은 크기 내용 변경",
      "SHA 불일치 거부 — 바이트 수는 같으나 내용 변조(전후 해시 직접 재측정)",
      ["RDR3-N01", "RDR2-N05", "R3-A", "EX-C02"])
def rr63():
    out = {}
    for kind in ("e2e", "mailbox"):
        sc, r = _run_normal(kind, f"rr63_{kind}_same_size_change")
        base = _verify(kind, sc, r["rc"])
        outd = _out_dir(sc, kind)
        fp = os.path.join(outd, _result_name(kind))
        raw = open(fp, "rb").read()
        old_tok = b'"fixture": true'
        new_tok = b'"fixture": TRUE'
        assert len(old_tok) == len(new_tok) and old_tok in raw, "fixture token for same-size mutation not found"
        mutated = raw.replace(old_tok, new_tok, 1)
        assert len(mutated) == len(raw)
        open(fp, "wb").write(mutated)
        v = _verify(kind, sc, r["rc"])
        ro = (_neg_compact(v)["reverified_outputs"] or {}).get(_result_name(kind), {})
        out[kind] = {"normal_run_rc": r["rc"], "baseline_accepted": base["accepted"],
                     "baseline_reasons": base["reasons"],
                     "mutated_file": _result_name(kind), "original_bytes": len(raw), "mutated_bytes": len(mutated),
                     "same_size": len(raw) == len(mutated), "pre_sha256": H.sha256_bytes(raw),
                     "post_sha256": H.sha256_bytes(mutated),
                     "post_change": _neg_compact(v)}
        out[kind]["bytes_match"] = ro.get("bytes_match")
        out[kind]["sha256_match"] = ro.get("sha256_match")
    ok = all(out[k]["normal_run_rc"] == 0 and out[k]["baseline_accepted"] is True
             and out[k]["same_size"] is True and out[k]["post_change"]["accepted"] is False
             and f"REQUIRED_OUTPUT_SHA256_MISMATCH:{_result_name(k)}" in out[k]["post_change"]["reasons"]
             and out[k]["bytes_match"] is True and out[k]["sha256_match"] is False
             for k in out)
    return ok, out


@test("RR-64", "결과 디렉터리 미제공·부재·다른 후보 디렉터리",
      "최종 수락 거부 — results_dir 필수·존재·승인 경계 일치 확인",
      ["RDR3-N01", "RDR2-N05", "R3-A", "EX-C02"])
def rr64():
    out = {}
    for kind in ("e2e", "mailbox"):
        sc, r = _run_normal(kind, f"rr64_{kind}_dir_cases")
        outd = _out_dir(sc, kind)
        mn, rn, _cn = _mr_names(kind)
        w = _wrap(kind)
        mp, rp = os.path.join(outd, mn), os.path.join(outd, rn)
        base = w.verify_final_evidence(mp, rp, r["rc"], results_dir=outd)
        v_omit = w.verify_final_evidence(mp, rp, r["rc"])  # results_dir 미제공
        absent = os.path.join(outd, "nonexistent_subdir_for_rr64")
        v_absent = w.verify_final_evidence(mp, rp, r["rc"], results_dir=absent)
        other = os.path.join(sc["out_root"], "results", "adapter" if kind == "e2e" else "runtime")
        os.makedirs(other, exist_ok=True)
        v_other = w.verify_final_evidence(mp, rp, r["rc"], results_dir=other)
        notdir = os.path.join(sc["dir"], "not_a_directory_rr64.txt")
        with open(notdir, "w", encoding="utf-8") as fh:
            fh.write("x")
        v_file = w.verify_final_evidence(mp, rp, r["rc"], results_dir=notdir)
        out[kind] = {"normal_run_rc": r["rc"], "baseline_accepted": base["accepted"],
                     "omitted_results_dir": _neg_compact(v_omit),
                     "absent_results_dir": _neg_compact(v_absent),
                     "other_candidate_dir": {**_neg_compact(v_other), "other_dir": other},
                     "file_not_dir": _neg_compact(v_file)}
    ok = all(out[k]["normal_run_rc"] == 0 and out[k]["baseline_accepted"] is True
             and out[k]["omitted_results_dir"]["accepted"] is False
             and "RESULTS_DIR_REQUIRED" in out[k]["omitted_results_dir"]["reasons"]
             and out[k]["absent_results_dir"]["accepted"] is False
             and "RESULTS_DIR_MISSING" in out[k]["absent_results_dir"]["reasons"]
             and out[k]["other_candidate_dir"]["accepted"] is False
             and "MANIFEST_OUTSIDE_RESULTS_DIR" in out[k]["other_candidate_dir"]["reasons"]
             and "RESULTS_DIR_NOT_APPROVED_CANDIDATE_DIR" in out[k]["other_candidate_dir"]["reasons"]
             and out[k]["file_not_dir"]["accepted"] is False
             and "RESULTS_DIR_NOT_DIRECTORY" in out[k]["file_not_dir"]["reasons"]
             for k in out)
    return ok, out


@test("RR-65", "잘린 manifest·비객체 manifest·잘못된 종료코드 자료형·record 계약 불일치",
      "명시적 거부 및 오류 분류(예외 없음) — bool/float 종료코드·record_type/record_role·중복 성공 필드",
      ["RDR3-N05", "RDR3-N01", "RDR1-N07", "R3-A", "EX-C04"])
def rr65():
    out = {}
    for kind in ("e2e", "mailbox"):
        cases = {}
        sc, r = _run_normal(kind, f"rr65_{kind}_truncated_manifest")
        outd = _out_dir(sc, kind)
        mn, rn, _cn = _mr_names(kind)
        mp, rp = os.path.join(outd, mn), os.path.join(outd, rn)
        base = _wrap(kind).verify_final_evidence(mp, rp, r["rc"], results_dir=outd)
        # (a) 잘린 manifest
        raw = open(mp, "rb").read()
        open(mp, "wb").write(raw[: max(1, len(raw) // 2)])
        try:
            v_t = _wrap(kind).verify_final_evidence(mp, rp, r["rc"], results_dir=outd)
            cases["truncated_manifest"] = _neg_compact(v_t)
        except Exception as exc:  # noqa: BLE001
            cases["truncated_manifest"] = {"raised_exception": f"{type(exc).__name__}:{exc}"}
        # (b) 비객체 manifest
        sc, r = _run_normal(kind, f"rr65_{kind}_nonobject_manifest")
        outd = _out_dir(sc, kind); mp, rp = os.path.join(outd, mn), os.path.join(outd, rn)
        open(mp, "w", encoding="utf-8").write("[1, 2, 3]\n")
        try:
            v_n = _wrap(kind).verify_final_evidence(mp, rp, r["rc"], results_dir=outd)
            cases["nonobject_manifest"] = _neg_compact(v_n)
        except Exception as exc:  # noqa: BLE001
            cases["nonobject_manifest"] = {"raised_exception": f"{type(exc).__name__}:{exc}"}
        # (c) receipt process_exit_code = false (bool)
        sc, r = _run_normal(kind, f"rr65_{kind}_receipt_bool_exit")
        outd = _out_dir(sc, kind); mp, rp = os.path.join(outd, mn), os.path.join(outd, rn)
        rdoc = json.load(open(rp, encoding="utf-8")); rdoc["process_exit_code"] = False
        open(rp, "w", encoding="utf-8").write(json.dumps(rdoc, ensure_ascii=False, indent=1) + "\n")
        v_b = _wrap(kind).verify_final_evidence(mp, rp, 0, results_dir=outd)
        cases["receipt_bool_exit_code"] = _neg_compact(v_b)
        # (d) receipt process_exit_code = 0.0 (float)
        sc, r = _run_normal(kind, f"rr65_{kind}_receipt_float_exit")
        outd = _out_dir(sc, kind); mp, rp = os.path.join(outd, mn), os.path.join(outd, rn)
        rdoc = json.load(open(rp, encoding="utf-8")); rdoc["process_exit_code"] = 0.0
        open(rp, "w", encoding="utf-8").write(json.dumps(rdoc, ensure_ascii=False, indent=1) + "\n")
        v_f = _wrap(kind).verify_final_evidence(mp, rp, 0, results_dir=outd)
        cases["receipt_float_exit_code"] = _neg_compact(v_f)
        # (e) manifest outcome.final_exit_code = false (bool)
        sc, r = _run_normal(kind, f"rr65_{kind}_manifest_bool_final_exit")
        outd = _out_dir(sc, kind); mp, rp = os.path.join(outd, mn), os.path.join(outd, rn)
        mdoc = json.load(open(mp, encoding="utf-8")); mdoc["outcome"]["final_exit_code"] = False
        open(mp, "w", encoding="utf-8").write(json.dumps(mdoc, ensure_ascii=False, indent=1) + "\n")
        v_m = _wrap(kind).verify_final_evidence(mp, rp, r["rc"], results_dir=outd)
        cases["manifest_bool_final_exit_code"] = _neg_compact(v_m)
        # (f) record_role / record_type 불일치
        sc, r = _run_normal(kind, f"rr65_{kind}_record_mismatch")
        outd = _out_dir(sc, kind); mp, rp = os.path.join(outd, mn), os.path.join(outd, rn)
        mdoc = json.load(open(mp, encoding="utf-8")); mdoc["record_role"] = "TAMPERED_MANIFEST_ROLE"
        open(mp, "w", encoding="utf-8").write(json.dumps(mdoc, ensure_ascii=False, indent=1) + "\n")
        rdoc = json.load(open(rp, encoding="utf-8")); rdoc["record_type"] = "TAMPERED_RECEIPT_TYPE"
        open(rp, "w", encoding="utf-8").write(json.dumps(rdoc, ensure_ascii=False, indent=1) + "\n")
        v_r = _wrap(kind).verify_final_evidence(mp, rp, r["rc"], results_dir=outd)
        cases["record_role_and_type_mismatch"] = _neg_compact(v_r)
        # (g) 중복 성공 필드 불일치 (top-level manifest_ok=true vs outcome.manifest_ok=false)
        sc, r = _run_normal(kind, f"rr65_{kind}_duplicate_manifest_ok")
        outd = _out_dir(sc, kind); mp, rp = os.path.join(outd, mn), os.path.join(outd, rn)
        mdoc = json.load(open(mp, encoding="utf-8")); mdoc["outcome"]["manifest_ok"] = False
        open(mp, "w", encoding="utf-8").write(json.dumps(mdoc, ensure_ascii=False, indent=1) + "\n")
        v_d = _wrap(kind).verify_final_evidence(mp, rp, r["rc"], results_dir=outd)
        cases["duplicate_manifest_ok_inconsistent"] = _neg_compact(v_d)
        out[kind] = {"normal_run_rc": r["rc"], "baseline_accepted": base["accepted"], "cases": cases}

    def _no_raise(c: dict) -> bool:
        return "raised_exception" not in c

    ok = True
    for k in ("e2e", "mailbox"):
        c = out[k]["cases"]
        ok = ok and out[k]["baseline_accepted"] is True
        ok = ok and _no_raise(c["truncated_manifest"]) and c["truncated_manifest"]["accepted"] is False
        ok = ok and any(r.startswith("MANIFEST_UNREADABLE:") for r in c["truncated_manifest"]["reasons"])
        ok = ok and _no_raise(c["nonobject_manifest"]) and c["nonobject_manifest"]["accepted"] is False
        ok = ok and "MANIFEST_NOT_OBJECT" in c["nonobject_manifest"]["reasons"]
        ok = ok and c["receipt_bool_exit_code"]["accepted"] is False
        ok = ok and "RECEIPT_PROCESS_EXIT_CODE_NOT_INT" in c["receipt_bool_exit_code"]["reasons"]
        ok = ok and c["receipt_float_exit_code"]["accepted"] is False
        ok = ok and "RECEIPT_PROCESS_EXIT_CODE_NOT_INT" in c["receipt_float_exit_code"]["reasons"]
        ok = ok and c["manifest_bool_final_exit_code"]["accepted"] is False
        ok = ok and "MANIFEST_FINAL_EXIT_CODE_NOT_INT" in c["manifest_bool_final_exit_code"]["reasons"]
        ok = ok and c["record_role_and_type_mismatch"]["accepted"] is False
        ok = ok and "MANIFEST_RECORD_ROLE_INVALID" in c["record_role_and_type_mismatch"]["reasons"]
        ok = ok and "FINAL_RECEIPT_RECORD_TYPE_INVALID" in c["record_role_and_type_mismatch"]["reasons"]
        ok = ok and c["duplicate_manifest_ok_inconsistent"]["accepted"] is False
        ok = ok and "MANIFEST_DUPLICATE_MANIFEST_OK_INCONSISTENT" in c["duplicate_manifest_ok_inconsistent"]["reasons"]
    return bool(ok), out


@test("RR-66", "E2E 승인 출력 경로 배열의 null·객체·혼합 자료형",
      "구조 실패 증거 보존(FAIL_STRUCTURE_ERROR 매니페스트·원본 보존·재실행 금지)",
      ["RDR3-N02", "RDR2-N03", "RDR1-N07", "R3-B", "EX-C04"])
def rr66():
    faults = ("audit_approved_paths_null", "audit_approved_paths_obj_elem",
              "audit_approved_paths_mixed", "audit_approved_paths_not_array")
    cases = {}
    for fault in faults:
        sc, r, m = e2e_run(f"rr66_{fault}", fault=fault)
        outd = Path(sc["slots"]["out_dir"])
        res_path = outd / "e2e-test-results.json"
        raw = res_path.read_bytes() if res_path.is_file() else b""
        c = m["collection_contract_109"] if m else {}
        errs = [x.get("error") for x in (c.get("result_structure_validation") or {}).get("errors", [])]
        cases[fault] = {"rc": r["rc"], "manifest_written": m is not None,
                        "manifest_ok": m["manifest_ok"] if m else None,
                        "collector_status": m["outcome"]["collector_validation_status"] if m else None,
                        "error_class": c.get("error_class"),
                        "first_error_field": (c.get("result_structure_validation") or {}).get("first_error_field"),
                        "structure_errors": errs,
                        "original_file_preserved_bytes": len(raw),
                        "original_file_sha_matches_manifest": (
                            (m["evidence_outcome"]["original_results_file"]["sha256"] == H.sha256_bytes(raw)) if m else False),
                        "receipt_exists": (outd / "e2e-collector-final-receipt.json").is_file(),
                        "re_execution_allowed": m["outcome"]["re_execution_allowed"] if m else None,
                        "automatic_retry": m["outcome"]["automatic_retry"] if m else None,
                        "final_exit_code": m["outcome"]["final_exit_code"] if m else None,
                        "receipt_process_exit_code": (json.loads((outd / "e2e-collector-final-receipt.json").read_text(encoding="utf-8"))["process_exit_code"] if (outd / "e2e-collector-final-receipt.json").is_file() else None)}
    want_codes = {"audit_approved_paths_null": "AUDIT_STRING_LIST_FIELD_NOT_LIST",
                  "audit_approved_paths_obj_elem": "AUDIT_STRING_LIST_ELEMENT_NOT_STRING",
                  "audit_approved_paths_mixed": "AUDIT_STRING_LIST_ELEMENT_NOT_STRING",
                  "audit_approved_paths_not_array": "AUDIT_STRING_LIST_FIELD_NOT_LIST"}
    ok = all(v["manifest_written"] and v["rc"] != 0 and v["manifest_ok"] is False
             and v["collector_status"] == "FAIL_STRUCTURE_ERROR" and v["error_class"] == "STRUCTURE_ERROR"
             and v["first_error_field"] == "resources.parent_audit_after_outputs.approved_output_unique_paths"
             and want_codes[f] in v["structure_errors"]
             and v["original_file_preserved_bytes"] > 0 and v["original_file_sha_matches_manifest"]
             and v["receipt_exists"] and v["receipt_process_exit_code"] != 0
             and v["re_execution_allowed"] is False and v["automatic_retry"] is False
             for f, v in cases.items())
    return bool(ok), {"cases": cases}


@test("RR-67", "E2E 예상 밖 쓰기 목록의 비배열 자료형",
      "구조 실패 증거 보존 — unexpected_external_writes·child_external_write_violations 자료형 오류",
      ["RDR3-N02", "RDR2-N03", "RDR1-N07", "R3-B", "EX-C04"])
def rr67():
    faults = {"audit_unexpected_writes_not_array": "AUDIT_WRITE_LIST_FIELD_NOT_LIST",
              "audit_unexpected_writes_null": "AUDIT_WRITE_LIST_FIELD_NOT_LIST",
              "audit_unexpected_writes_obj": "AUDIT_WRITE_LIST_FIELD_NOT_LIST",
              "audit_child_violations_string": "CHILD_EXTERNAL_WRITE_VIOLATIONS_NOT_INT"}
    cases = {}
    for fault, want in faults.items():
        sc, r, m = e2e_run(f"rr67_{fault}", fault=fault)
        outd = Path(sc["slots"]["out_dir"])
        res_path = outd / "e2e-test-results.json"
        raw = res_path.read_bytes() if res_path.is_file() else b""
        c = m["collection_contract_109"] if m else {}
        errs = [x.get("error") for x in (c.get("result_structure_validation") or {}).get("errors", [])]
        cases[fault] = {"rc": r["rc"], "manifest_written": m is not None,
                        "manifest_ok": m["manifest_ok"] if m else None,
                        "collector_status": m["outcome"]["collector_validation_status"] if m else None,
                        "error_class": c.get("error_class"),
                        "first_error_field": (c.get("result_structure_validation") or {}).get("first_error_field"),
                        "structure_errors": errs,
                        "want_error_present": want in errs,
                        "original_file_preserved_bytes": len(raw),
                        "original_file_sha_matches_manifest": (
                            (m["evidence_outcome"]["original_results_file"]["sha256"] == H.sha256_bytes(raw)) if m else False),
                        "receipt_exists": (outd / "e2e-collector-final-receipt.json").is_file(),
                        "final_exit_code": m["outcome"]["final_exit_code"] if m else None}
    ok = all(v["manifest_written"] and v["rc"] != 0 and v["manifest_ok"] is False
             and v["collector_status"] == "FAIL_STRUCTURE_ERROR" and v["error_class"] == "STRUCTURE_ERROR"
             and v["want_error_present"] and v["original_file_preserved_bytes"] > 0
             and v["original_file_sha_matches_manifest"] and v["receipt_exists"] and v["final_exit_code"] != 0
             for v in cases.values())
    return bool(ok), {"cases": cases}


@test("RR-68", "E2E process rc=0, 원시 문서 exit_code=1",
      "수집 실패 — 원시 문서 exit_code 와 외부 관측 종료코드 직접 불일치 검출",
      ["RDR3-N03", "RDR1-N06", "R3-B", "EX-C05"])
def rr68():
    sc, r, m = e2e_run("rr68_doc_exit_code_1", fault="doc_exit_code_1")
    c = m["collection_contract_109"]
    cond = m["manifest_ok_conditions"]
    outd = Path(sc["slots"]["out_dir"])
    rec = json.loads((outd / "e2e-collector-final-receipt.json").read_text(encoding="utf-8"))
    obs = {"wrapper_rc": r["rc"], "original_exit_code": m["outcome"]["original_exit_code"],
           "doc_exit_code": c.get("doc_exit_code"), "expected_doc_exit_code": c.get("expected_doc_exit_code"),
           "manifest_ok": m["manifest_ok"], "collector_status": m["outcome"]["collector_validation_status"],
           "final_exit_code": m["outcome"]["final_exit_code"],
           "cond_doc_exit_code_matches_original_rc": cond.get("doc_exit_code_matches_original_rc"),
           "cond_doc_exit_code_consistent_with_summary_integrity": cond.get("doc_exit_code_consistent_with_summary_integrity"),
           "cond_doc_exit_code_is_int": cond.get("doc_exit_code_is_int"),
           "receipt_process_exit_code": rec.get("process_exit_code"),
           "receipt_final_decision": rec.get("final_decision"),
           "receipt_final_consistent": rec.get("final_consistent")}
    ok = (r["rc"] != 0 and obs["original_exit_code"] == 0 and obs["doc_exit_code"] == 1
          and obs["manifest_ok"] is False and obs["collector_status"] == "FAIL"
          and obs["cond_doc_exit_code_matches_original_rc"] is False
          and obs["cond_doc_exit_code_consistent_with_summary_integrity"] is False
          and obs["cond_doc_exit_code_is_int"] is True
          and obs["receipt_process_exit_code"] != 0
          and obs["receipt_final_decision"] == "FAIL" and obs["receipt_final_consistent"] is True)
    return ok, obs


@test("RR-69", "E2E 재계산 integrity 정상, 원시 integrity 모순",
      "수집 실패 — 원시 문서 integrity.ok·세부 필드와 독립 재계산 integrity 동등성 직접 결합",
      ["RDR3-N03", "RDR1-N06", "R3-B", "EX-C05"])
def rr69():
    cases = {}
    for fault in ("raw_integrity_false", "raw_integrity_fields_mismatch"):
        sc, r, m = e2e_run(f"rr69_{fault}", fault=fault)
        c = m["collection_contract_109"]
        cond = m["manifest_ok_conditions"]
        cases[fault] = {"wrapper_rc": r["rc"], "manifest_ok": m["manifest_ok"],
                        "collector_status": m["outcome"]["collector_validation_status"],
                        "final_exit_code": m["outcome"]["final_exit_code"],
                        "original_exit_code": m["outcome"]["original_exit_code"],
                        "recomputed_integrity_ok": c.get("recomputed_integrity_ok"),
                        "recomputed_summary_matches": c.get("recomputed_summary_matches"),
                        "doc_integrity_ok": c.get("doc_integrity_ok"),
                        "doc_integrity": c.get("doc_integrity"),
                        "integrity_field_mismatches": c.get("integrity_field_mismatches"),
                        "cond_doc_integrity_ok_is_true": cond.get("doc_integrity_ok_is_true"),
                        "cond_doc_integrity_matches_recomputed": cond.get("doc_integrity_matches_recomputed"),
                        "cond_recomputed_integrity_ok": cond.get("recomputed_integrity_ok")}
    a = cases["raw_integrity_false"]
    b = cases["raw_integrity_fields_mismatch"]
    ok = (a["wrapper_rc"] != 0 and a["manifest_ok"] is False and a["original_exit_code"] == 0
          and a["recomputed_integrity_ok"] is True and a["recomputed_summary_matches"] is True
          and a["doc_integrity_ok"] is False and a["cond_doc_integrity_ok_is_true"] is False
          and a["cond_doc_integrity_matches_recomputed"] is False and a["final_exit_code"] != 0
          and b["wrapper_rc"] != 0 and b["manifest_ok"] is False
          and b["recomputed_integrity_ok"] is True and b["doc_integrity_ok"] is True
          and b["cond_doc_integrity_matches_recomputed"] is False
          and bool(b["integrity_field_mismatches"]) and b["final_exit_code"] != 0)
    return bool(ok), {"cases": cases}


@test("RR-70", "Mailbox 실제 trace 구조 기반 합성 정상 자료",
      "단계·summary·83건 결합 성공 — 4단계 steps 17/15/14/6 객체 배열 + counterexamples.entries 83",
      ["RDR3-N04", "RDR2-N07", "RDR1-N10", "R3-C", "EX-C06"])
def rr70():
    sc, r, m = mb_normal()
    c = m["collection_contract_130"]
    tr = c["trace"]
    outd = Path(sc["slots"]["results_file"]).parent
    trace_path = outd / "mailbox-e2e-demo-trace.json"
    tdoc = json.loads(trace_path.read_text(encoding="utf-8"))
    obs = {"rc": r["rc"], "manifest_ok": m["manifest_ok"], "collected": c["collected"],
           "z04_row_pass": tr.get("z04_row_pass"), "trace_schema_valid": tr.get("schema_validation", {}).get("ok"),
           "z04_trace_consistency_ok": tr.get("z04_trace_consistency_ok"),
           "section_steps": tr.get("section_steps"), "counterexamples_total": tr.get("counterexamples_total"),
           "trace_top_keys": sorted(tdoc.keys()),
           "trace_section_lens": {k: len(tdoc[k]["steps"]) for k in ("normal_session", "crash_and_resume", "stale_fencing", "recovery_crash_resume")},
           "trace_step_keys": sorted(tdoc["normal_session"]["steps"][0].keys()),
           "trace_entries_count": len(tdoc["counterexamples"]["entries"]),
           "trace_summary": tdoc["summary"],
           "z04_detail": c["core_detail_semantics"]["Z-04"].get("observed"),
           "cond_trace_schema_valid": m["manifest_ok_conditions"].get("trace_schema_valid"),
           "cond_trace_z04_consistent": m["manifest_ok_conditions"].get("trace_z04_detail_consistent_with_trace")}
    ok = (r["rc"] == 0 and m["manifest_ok"] is True and tr.get("z04_row_pass") is True
          and obs["trace_schema_valid"] is True and obs["z04_trace_consistency_ok"] is True
          and obs["trace_section_lens"] == {"normal_session": 17, "crash_and_resume": 15,
                                           "stale_fencing": 14, "recovery_crash_resume": 6}
          and obs["trace_entries_count"] == 83 and obs["counterexamples_total"] == 83
          and obs["trace_summary"]["counterexamples_total"] == 83
          and obs["trace_summary"]["counterexamples_all_expected_match"] is True
          and obs["trace_step_keys"] == ["action", "input", "observed", "ok", "step"]
          and obs["cond_trace_schema_valid"] is True and obs["cond_trace_z04_consistent"] is True)
    return ok, obs


@test("RR-71", "Mailbox Z-04 정상이나 trace summary·단계 수 모순",
      "수집 실패 — Z-04 행 PASS 라도 최종 trace 파일 구조·내용 모순 검출",
      ["RDR3-N04", "RDR2-N07", "RDR1-N10", "R3-C", "EX-C06"])
def rr71():
    cases = {}
    for fault in ("trace_final_step_mismatch", "trace_final_summary_mismatch"):
        sc, r, m = mb_run(f"rr71_{fault}", fault=fault)
        c = m["collection_contract_130"]
        tr = c["trace"]
        cases[fault] = {"rc": r["rc"], "manifest_ok": m["manifest_ok"],
                        "collector_status": m["outcome"]["collector_validation_status"],
                        "final_exit_code": m["outcome"]["final_exit_code"],
                        "z04_row_pass": tr.get("z04_row_pass"),
                        "z04_detail_semantics_ok": c["core_detail_semantics"]["Z-04"].get("ok"),
                        "trace_schema_valid": tr.get("schema_validation", {}).get("ok"),
                        "trace_schema_errors": (tr.get("schema_validation") or {}).get("errors"),
                        "z04_trace_consistency_ok": tr.get("z04_trace_consistency_ok"),
                        "z04_trace_consistency_errors": (tr.get("z04_detail_consistency") or {}).get("errors"),
                        "cond_trace_schema_valid": m["manifest_ok_conditions"].get("trace_schema_valid"),
                        "cond_trace_z04_consistent": m["manifest_ok_conditions"].get("trace_z04_detail_consistent_with_trace")}
    ok = all(v["rc"] != 0 and v["manifest_ok"] is False and v["collector_status"] == "FAIL"
             and v["final_exit_code"] != 0 and v["z04_row_pass"] is True and v["z04_detail_semantics_ok"] is True
             and v["trace_schema_valid"] is False and v["trace_schema_errors"]
             and v["z04_trace_consistency_ok"] is False and v["z04_trace_consistency_errors"]
             and v["cond_trace_schema_valid"] is False and v["cond_trace_z04_consistent"] is False
             for v in cases.values())
    return bool(ok), {"cases": cases}


@test("RR-72", "정상 전체 증거 및 최종 수락 통합 양성 시험",
      "E2E 4파일·Mailbox 2파일 재측정 후 성공 — verify_final_evidence accepted=true",
      ["RDR3-N01", "R3-A", "R3-D", "EX-C02", "EX-C03"])
def rr72():
    out = {}
    for kind, normal in (("e2e", e2e_normal), ("mailbox", mb_normal)):
        sc, r, m = normal()
        outd = _out_dir(sc, kind)
        mn, rn, cn = _mr_names(kind)
        w = _wrap(kind)
        v = w.verify_final_evidence(os.path.join(outd, mn), os.path.join(outd, rn), r["rc"], results_dir=outd)
        ev = v.get("evidence") or {}
        re_m = ev.get("reverified_outputs") or {}
        expected_raw = ["e2e-test-results.json", "e2e-trace.json", "e2e-fault-point-results.json",
                        "e2e-recovery-invariant-results.json"] if kind == "e2e" else ["mailbox-test-results.json", "mailbox-e2e-demo-trace.json"]
        independent = {}
        for name in expected_raw:
            p = os.path.join(outd, name)
            actual_bytes = os.path.getsize(p)
            actual_sha = H.sha256_file(Path(p))
            rec = re_m.get(name, {})
            independent[name] = {"disk_bytes": actual_bytes, "disk_sha256": actual_sha,
                                 "equals_measured": (rec.get("measured") or {}).get("bytes") == actual_bytes
                                                     and (rec.get("measured") or {}).get("sha256") == actual_sha,
                                 "equals_recorded": rec.get("recorded_bytes") == actual_bytes
                                                    and rec.get("recorded_sha256") == actual_sha,
                                 "measured_equals_recorded": rec.get("measured_equals_recorded")}
        expected_listing = sorted(expected_raw + [mn, rn])
        out[kind] = {"run_rc": r["rc"], "manifest_ok": m["manifest_ok"], "accepted": v["accepted"],
                     "reasons": v["reasons"], "required_raw_output_files": ev.get("required_raw_output_files"),
                     "required_evidence_files": ev.get("required_evidence_files"),
                     "results_dir_listing": ev.get("results_dir_listing"),
                     "results_dir_extra_files": ev.get("results_dir_extra_files"),
                     "results_dir_missing_files": ev.get("results_dir_missing_files"),
                     "receipt_conflict_file_present": ev.get("receipt_conflict_file_present"),
                     "reverified_outputs": {k: {"recorded_bytes": x.get("recorded_bytes"), "recorded_sha256": x.get("recorded_sha256"),
                                                "measured_bytes": (x.get("measured") or {}).get("bytes"),
                                                "measured_sha256": (x.get("measured") or {}).get("sha256"),
                                                "measured_kind": (x.get("measured") or {}).get("kind"),
                                                "bytes_match": x.get("bytes_match"), "sha256_match": x.get("sha256_match"),
                                                "measured_equals_recorded": x.get("measured_equals_recorded")}
                                            for k, x in re_m.items()},
                     "independent_disk_remeasure": independent,
                     "duplicate_output_field_check": ev.get("duplicate_output_field_check")}
        out[kind]["ok_case"] = bool(
            r["rc"] == 0 and m["manifest_ok"] is True and v["accepted"] is True and v["reasons"] == []
            and sorted(re_m.keys()) == sorted(expected_raw)
            and ev.get("results_dir_listing") == expected_listing
            and ev.get("results_dir_extra_files") == [] and ev.get("results_dir_missing_files") == []
            and ev.get("receipt_conflict_file_present") is False
            and all(x["measured_equals_recorded"] and x["bytes_match"] and x["sha256_match"]
                    and x["measured"].get("kind") == "regular" for x in re_m.values())
            and all(vv["equals_measured"] and vv["equals_recorded"] for vv in independent.values())
            and all(dd.get("consistent") is True for dd in (ev.get("duplicate_output_field_check") or {}).values()))
    ok = bool(out["e2e"]["ok_case"] and out["mailbox"]["ok_case"])
    return ok, out


# =========================================================================== #
# RR-73 .. RR-76  (R4-A/R4-C 신규 회귀시험 — Astra Pilot-009 Round 4 RDR4-N01·N02·OBS-01)
# =========================================================================== #
def _required_raw(kind: str) -> list[str]:
    if kind == "e2e":
        return ["e2e-test-results.json", "e2e-trace.json", "e2e-fault-point-results.json",
                "e2e-recovery-invariant-results.json"]
    return ["mailbox-test-results.json", "mailbox-e2e-demo-trace.json"]


def _inject_file_kind_error(w, target_path: str, error_kind: str = "error:PermissionError"):
    """RDR4-N01 반례 주입: 결과 디렉터리 lstat 측정만 error:<Type> 을 반환하도록 시험용 패치(파일 무변경)."""
    orig = w._evidence_file_kind
    target_real = os.path.realpath(target_path)

    def patched(p):
        try:
            if os.path.realpath(str(p)) == target_real:
                return error_kind
        except Exception:  # noqa: BLE001
            pass
        return orig(p)

    w._evidence_file_kind = patched
    return lambda: setattr(w, "_evidence_file_kind", orig)


def _inject_measure_error(w, target_path: str):
    """재측정 미완료 반례 주입: 특정 원시 파일의 현재 디스크 측정만 실패(측정 불가)로 반환."""
    orig = w._measure_evidence_file
    target_real = os.path.realpath(target_path)

    def patched(p):
        rec = orig(p)
        try:
            if os.path.realpath(str(p)) == target_real:
                rec = dict(rec)
                rec["kind"] = "error:OSError"
                rec["exists"] = False
                rec["is_regular_file"] = False
                rec["bytes"] = None
                rec["sha256"] = None
                rec["measure_error"] = "OSError:injected_measurement_failure"
        except Exception:  # noqa: BLE001
            pass
        return rec

    w._measure_evidence_file = patched
    return lambda: setattr(w, "_measure_evidence_file", orig)


@test("RR-73", "results_dir 상태 측정 오류·비디렉터리 상태와 재측정 미완료 거부",
      "RDR4-N01 — _evidence_file_kind != dir(error:<Type>·symlink·file) 전건 FAIL_RESULTS_DIR_INVALID 명시 거부 + 재측정 미완료는 accepted=false",
      ["RDR4-N01", "RDR3-N01", "R4-A", "EX-C01", "EX-C02", "EX-C04"])
def rr73():
    out = {}
    for kind in ("e2e", "mailbox"):
        req = _required_raw(kind)
        sc, r = _run_normal(kind, f"rr73_{kind}_dir_state")
        base = _verify(kind, sc, r["rc"])
        outd = _out_dir(sc, kind)
        w = _wrap(kind)
        cases = {}
        # (1) lstat 측정 예외(error:<Type>) 주입 — dir 가 아니므로 무조건 명시 거부 + 재측정 단계 미수행
        restore = _inject_file_kind_error(w, outd)
        try:
            v_err = _verify(kind, sc, r["rc"])
        finally:
            restore()
        cases["results_dir_kind_error"] = _neg_compact(v_err)
        # (2) 결과 디렉터리 심볼릭 링크
        link = os.path.join(sc["dir"], f"rr73_{kind}_results_symlink")
        os.symlink(outd, link)
        v_link = _verify(kind, sc, r["rc"], results_dir=link)
        cases["results_dir_symlink"] = _neg_compact(v_link)
        # (3) 디렉터리 대신 파일 경로
        notdir = os.path.join(sc["dir"], f"rr73_{kind}_results_notdir.txt")
        with open(notdir, "w", encoding="utf-8") as fh:
            fh.write("x")
        v_file = _verify(kind, sc, r["rc"], results_dir=notdir)
        cases["results_dir_file"] = _neg_compact(v_file)
        # (4) 재측정 미완료 — 정상 증거에서 필수 원시 파일 1개의 현재 디스크 측정 실패 주입(별도 시나리오)
        sc2, r2 = _run_normal(kind, f"rr73_{kind}_remeasure_incomplete")
        outd2 = _out_dir(sc2, kind)
        base2 = _verify(kind, sc2, r2["rc"])
        target = os.path.join(outd2, req[-1])
        restore2 = _inject_measure_error(w, target)
        try:
            v_inc = _verify(kind, sc2, r2["rc"])
        finally:
            restore2()
        cases["raw_remeasurement_incomplete"] = _neg_compact(v_inc, {"target_file": req[-1]})
        out[kind] = {"normal_run_rc": r["rc"], "baseline": _neg_compact(base),
                     "incomplete_scenario_baseline_accepted": base2["accepted"], "cases": cases}
    ok = True
    for kind in ("e2e", "mailbox"):
        req = _required_raw(kind)
        o = out[kind]
        c = o["cases"]
        ok = ok and o["normal_run_rc"] == 0 and o["baseline"]["accepted"] is True
        ok = ok and o["incomplete_scenario_baseline_accepted"] is True
        # error:<Type>
        e = c["results_dir_kind_error"]
        ok = ok and e["accepted"] is False and e["results_dir_kind"] == "error:PermissionError"
        ok = ok and "FAIL_RESULTS_DIR_INVALID" in e["reasons"]
        ok = ok and "RESULTS_DIR_STATE_UNVERIFIABLE:error:PermissionError" in e["reasons"]
        ok = ok and e["directory_state_verified"] is False and e["raw_remeasurement_completed"] is False
        ok = ok and e["remeasured_output_names"] == []
        ok = ok and (e["acceptance_conditions"] or {}).get("results_dir_kind_is_dir") is False
        # symlink
        lk = c["results_dir_symlink"]
        ok = ok and lk["accepted"] is False and "RESULTS_DIR_SYMLINK_REJECTED" in lk["reasons"]
        ok = ok and "FAIL_RESULTS_DIR_INVALID" in lk["reasons"]
        ok = ok and lk["directory_state_verified"] is False and lk["raw_remeasurement_completed"] is False
        # file
        fl = c["results_dir_file"]
        ok = ok and fl["accepted"] is False and "RESULTS_DIR_NOT_DIRECTORY" in fl["reasons"]
        ok = ok and "FAIL_RESULTS_DIR_INVALID" in fl["reasons"]
        ok = ok and fl["directory_state_verified"] is False and fl["raw_remeasurement_completed"] is False
        # remeasurement incomplete
        inc = c["raw_remeasurement_incomplete"]
        ok = ok and inc["accepted"] is False
        ok = ok and inc["raw_remeasurement_completed"] is False
        ok = ok and inc["remeasured_output_names"] == req[:-1]
        ok = ok and f"REQUIRED_OUTPUT_NOT_REGULAR_FILE:{req[-1]}" in inc["reasons"]
        ok = ok and (inc["acceptance_conditions"] or {}).get("raw_remeasurement_completed") is False
        ok = ok and (inc["acceptance_conditions"] or {}).get("remeasured_output_names_equal_required") is False
    return bool(ok), out


@test("RR-74", "allowed_output_names 축소·확장·중복·오타·자료형 오류 거부",
      "RDR4-N02 — 고정 필수 출력 집합(E2E 4·Mailbox 2)과 정확 일치만 허용, 불일치·비목록 자료형은 FAIL_ALLOWED_OUTPUT_SET_MISMATCH",
      ["RDR4-N02", "RDR3-N01", "R4-A", "EX-C01", "EX-C02"])
def rr74():
    out = {}
    for kind in ("e2e", "mailbox"):
        req = _required_raw(kind)
        sc, r = _run_normal(kind, f"rr74_{kind}_allowed_names")
        outd = _out_dir(sc, kind)
        w = _wrap(kind)
        mp, rp = os.path.join(outd, _mr_names(kind)[0]), os.path.join(outd, _mr_names(kind)[1])
        base = w.verify_final_evidence(mp, rp, r["rc"], results_dir=outd)
        v_exact_list = w.verify_final_evidence(mp, rp, r["rc"], results_dir=outd, allowed_output_names=list(req))
        cases = {"exact_list_positive": _neg_compact(v_exact_list)}
        bad_inputs = {
            "subset_shrink": list(req[:-1]),
            "superset_expand": list(req) + ["extra-unapproved-output.json"],
            "duplicate": list(req[:-1]) + [req[0]],
            "typo": list(req[:-1]) + [req[-1].replace(".json", ".JSON")],
            "wrong_type_string": ",".join(req),
            "wrong_type_int": len(req),
            "wrong_type_dict": {"names": list(req)},
            "wrong_type_mixed_list": [req[0], 7, None, False],
        }
        for cname, val in bad_inputs.items():
            v = w.verify_final_evidence(mp, rp, r["rc"], results_dir=outd, allowed_output_names=val)
            cases[cname] = _neg_compact(v)
        # RDR4-N02 정적 반례: 필수 원시 파일 1개 삭제 + 축소 목록 전달 → 고정 집합 기준 누락 검출 유지
        sc2, r2 = _run_normal(kind, f"rr74_{kind}_shrink_missing")
        outd2 = _out_dir(sc2, kind)
        os.unlink(os.path.join(outd2, req[-1]))
        mp2, rp2 = os.path.join(outd2, _mr_names(kind)[0]), os.path.join(outd2, _mr_names(kind)[1])
        v_shrink_missing = w.verify_final_evidence(mp2, rp2, r2["rc"], results_dir=outd2,
                                                   allowed_output_names=list(req[:-1]))
        cases["shrink_plus_missing_file"] = _neg_compact(v_shrink_missing, {"deleted_file": req[-1]})
        out[kind] = {"normal_run_rc": r["rc"], "baseline": _neg_compact(base),
                     "required_raw_output_files_expected": req, "cases": cases}
    ok = True
    for kind in ("e2e", "mailbox"):
        req = _required_raw(kind)
        c = out[kind]["cases"]
        ok = ok and out[kind]["normal_run_rc"] == 0 and out[kind]["baseline"]["accepted"] is True
        ok = ok and c["exact_list_positive"]["accepted"] is True
        ok = ok and c["exact_list_positive"]["allowed_output_set_verified"] is True
        for name in ("subset_shrink", "superset_expand", "duplicate", "typo", "wrong_type_string",
                     "wrong_type_int", "wrong_type_dict", "wrong_type_mixed_list"):
            v = c[name]
            ok = ok and v["accepted"] is False
            ok = ok and "FAIL_ALLOWED_OUTPUT_SET_MISMATCH" in v["reasons"]
            ok = ok and v["allowed_output_set_verified"] is False
            # 호출자 목록이 검증 대상 집합을 바꾸지 못한다(항상 고정 집합 4/2).
            ok = ok and v["required_raw_output_files"] == req
            ok = ok and (v["acceptance_conditions"] or {}).get("allowed_output_set_fixed_and_verified") is False
        sm = c["shrink_plus_missing_file"]
        ok = ok and sm["accepted"] is False
        ok = ok and "FAIL_ALLOWED_OUTPUT_SET_MISMATCH" in sm["reasons"]
        ok = ok and f"REQUIRED_OUTPUT_MISSING:{req[-1]}" in sm["reasons"]
        ok = ok and sm["required_raw_output_files"] == req
        ok = ok and sm["raw_remeasurement_completed"] is False
        ok = ok and sm["remeasured_output_names"] == req[:-1]
    return bool(ok), out


@test("RR-75", "실제 재측정 완료 집합 E2E 4개·Mailbox 2개 정확 일치 양성/부정",
      "RDR4-N01·N02 — raw_remeasurement_completed=true 및 remeasured_output_names == 고정 집합이 accepted AND 조건",
      ["RDR4-N01", "RDR4-N02", "R4-A", "EX-C01", "EX-C02", "EX-C03"])
def rr75():
    out = {}
    for kind in ("e2e", "mailbox"):
        req = _required_raw(kind)
        cases = {}
        # 양성: 정상 증거 독립 실행 → 완료 집합 정확 일치 + 모든 수락 AND 조건 true
        sc, r = _run_normal(kind, f"rr75_{kind}_controlled_positive")
        v_pos = _verify(kind, sc, r["rc"])
        cases["positive_exact_set"] = _neg_compact(v_pos)
        # 부정 1: 필수 원시 파일 1개 삭제 → 완료 집합 != 고정 집합
        sc_a, r_a = _run_normal(kind, f"rr75_{kind}_missing_member")
        outd_a = _out_dir(sc_a, kind)
        os.unlink(os.path.join(outd_a, req[-1]))
        v_missing = _verify(kind, sc_a, r_a["rc"])
        cases["negative_missing_member"] = _neg_compact(v_missing, {"deleted_file": req[-1]})
        # 부정 2: 필수 원시 파일 1개를 디렉터리로 교체 → 일반 파일 측정 불가
        sc_b, r_b = _run_normal(kind, f"rr75_{kind}_dir_replaces_output")
        outd_b = _out_dir(sc_b, kind)
        os.unlink(os.path.join(outd_b, req[-1]))
        os.mkdir(os.path.join(outd_b, req[-1]))
        v_dir = _verify(kind, sc_b, r_b["rc"])
        cases["negative_output_replaced_by_dir"] = _neg_compact(v_dir, {"replaced_file": req[-1]})
        # 부정 3: 추가 파일 존재 → listing_verified=false 로 accepted=false (재측정은 완료)
        sc_c, r_c = _run_normal(kind, f"rr75_{kind}_extra_file")
        outd_c = _out_dir(sc_c, kind)
        with open(os.path.join(outd_c, "unexpected-extra-output.json"), "w", encoding="utf-8") as fh:
            fh.write("{}\n")
        v_extra = _verify(kind, sc_c, r_c["rc"])
        cases["negative_extra_file_listing"] = _neg_compact(v_extra)
        out[kind] = {"normal_run_rc": r["rc"], "required_raw_output_files_expected": req, "cases": cases}
    ok = True
    for kind in ("e2e", "mailbox"):
        req = _required_raw(kind)
        c = out[kind]["cases"]
        p = c["positive_exact_set"]
        ok = ok and out[kind]["normal_run_rc"] == 0
        ok = ok and p["accepted"] is True and p["reasons"] == []
        ok = ok and p["raw_remeasurement_completed"] is True
        ok = ok and p["remeasured_output_names"] == req
        ok = ok and len(req) == (4 if kind == "e2e" else 2)
        ok = ok and p["allowed_output_set_verified"] is True
        ok = ok and p["directory_state_verified"] is True and p["directory_boundary_verified"] is True
        ok = ok and p["listing_verified"] is True and p["all_required_outputs_match_recorded"] is True
        ok = ok and all(v is True for v in (p["acceptance_conditions"] or {}).values())
        m = c["negative_missing_member"]
        ok = ok and m["accepted"] is False and m["raw_remeasurement_completed"] is False
        ok = ok and m["remeasured_output_names"] == req[:-1]
        ok = ok and (m["acceptance_conditions"] or {}).get("remeasured_output_names_equal_required") is False
        ok = ok and (m["acceptance_conditions"] or {}).get("raw_remeasurement_completed") is False
        d = c["negative_output_replaced_by_dir"]
        ok = ok and d["accepted"] is False and d["raw_remeasurement_completed"] is False
        ok = ok and d["remeasured_output_names"] == req[:-1]
        ok = ok and d["reverified_outputs"][req[-1]]["measured_kind"] == "dir"
        ok = ok and f"REQUIRED_OUTPUT_NOT_REGULAR_FILE:{req[-1]}" in d["reasons"]
        x = c["negative_extra_file_listing"]
        ok = ok and x["accepted"] is False and x["raw_remeasurement_completed"] is True
        ok = ok and x["listing_verified"] is False and "RESULTS_DIR_EXTRA_FILES_PRESENT" in x["reasons"]
        ok = ok and (x["acceptance_conditions"] or {}).get("listing_verified") is False
    return bool(ok), out


@test("RR-76", "RR 등록·결과·추적표·필수 6그룹·동등성 상태 누락·중복 시 실행기 비정상 종료",
      "RDR4-OBS-01 — EXPECTED_RR_IDS(RR-01~76) 상수 대비 집합 일치·중복 0·필수 6그룹 존재·동등성 생성 오류 별도 실패, 실행기 자체 rc != 0",
      ["RDR4-OBS-01", "R4-C", "RDR4-N01", "RDR4-N02"])
def rr76():
    registered = [t["rr_id"] for t in TESTS]
    expected = list(EXPECTED_RR_IDS)
    unique_ok = len(registered) == len(set(registered)) == EXPECTED_RR_TOTAL
    registered_equals = set(registered) == set(expected)
    groups = list(EXPECTED_FINAL_EVIDENCE_GROUPS)
    sim_positive = evaluate_suite_integrity(registered_ids=registered, result_ids=registered, trace_ids=registered,
                                            final_evidence_groups=groups, parity_status="PASS")
    sim = {
        "missing_rr": evaluate_suite_integrity(registered_ids=[x for x in registered if x != "RR-05"],
                                               result_ids=[x for x in registered if x != "RR-05"],
                                               trace_ids=[x for x in registered if x != "RR-05"],
                                               final_evidence_groups=groups, parity_status="PASS"),
        "duplicate_rr": evaluate_suite_integrity(registered_ids=registered + ["RR-01"], result_ids=registered,
                                                 trace_ids=registered, final_evidence_groups=groups, parity_status="PASS"),
        "unexpected_rr": evaluate_suite_integrity(registered_ids=registered + ["RR-77"], result_ids=registered,
                                                  trace_ids=registered, final_evidence_groups=groups, parity_status="PASS"),
        "result_mismatch": evaluate_suite_integrity(registered_ids=registered,
                                                    result_ids=[x for x in registered if x != "RR-76"],
                                                    trace_ids=registered, final_evidence_groups=groups, parity_status="PASS"),
        "trace_mismatch": evaluate_suite_integrity(registered_ids=registered, result_ids=registered,
                                                   trace_ids=[x for x in registered if x != "RR-60"],
                                                   final_evidence_groups=groups, parity_status="PASS"),
        "group_missing": evaluate_suite_integrity(registered_ids=registered, result_ids=registered,
                                                  trace_ids=registered,
                                                  final_evidence_groups=[g for g in groups if g != "RR-72"],
                                                  parity_status="PASS"),
        "parity_error": evaluate_suite_integrity(registered_ids=registered, result_ids=registered,
                                                 trace_ids=registered, final_evidence_groups=groups,
                                                 parity_status="PARITY_GENERATION_ERROR:OSError"),
    }
    # 실제 실행기 CLI 를 시뮬레이션 스펙으로 서브프로세스 실행해 rc 로 확인(누락·중복 등 비정상 종료)
    sc = H.fresh_scenario("rr76_suite_integrity_specs")
    cli_cases = {}
    valid_spec = {"registered_ids": registered, "result_ids": registered, "trace_ids": registered,
                  "final_evidence_groups": groups, "parity_status": "PASS"}
    specs = {"valid": valid_spec}
    specs["missing_rr"] = {**valid_spec, "registered_ids": [x for x in registered if x != "RR-05"],
                           "result_ids": [x for x in registered if x != "RR-05"],
                           "trace_ids": [x for x in registered if x != "RR-05"]}
    specs["duplicate_rr"] = {**valid_spec, "registered_ids": registered + ["RR-01"]}
    specs["result_mismatch"] = {**valid_spec, "result_ids": [x for x in registered if x != "RR-76"]}
    specs["trace_mismatch"] = {**valid_spec, "trace_ids": [x for x in registered if x != "RR-60"]}
    specs["group_missing"] = {**valid_spec, "final_evidence_groups": [g for g in groups if g != "RR-72"]}
    specs["parity_error"] = {**valid_spec, "parity_status": "PARITY_GENERATION_ERROR:OSError"}
    for name, spec in specs.items():
        sp = sc / f"spec_{name}.json"
        sp.write_text(json.dumps(spec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        rr = H.run([H.PY, "-I", "-B", str(R4_DIR / "run_rr_tests.py"), "--suite-integrity-spec", str(sp)])
        parsed = H.last_json_line(rr["stdout"]) or {}
        cli_cases[name] = {"rc": rr["rc"], "ok": parsed.get("ok"), "errors_sample": (parsed.get("errors") or [])[:4]}
    obs = {"expected_total": EXPECTED_RR_TOTAL, "expected_ids_first_last": [expected[0], expected[-1]],
           "registered_count": len(registered), "registered_unique": len(set(registered)),
           "all_registered_ids_unique": len(registered) == len(set(registered)),
           "registered_equals_expected_set": registered_equals,
           "required_final_evidence_groups": groups,
           "in_process_sim_positive_errors": sim_positive,
           "in_process_simulations": sim, "cli_cases": cli_cases}
    ok = (unique_ok and registered_equals and EXPECTED_RR_TOTAL == 76 and len(expected) == 76
          and sim_positive == []
          and "REGISTERED_MISSING:RR-05" in sim["missing_rr"]
          and "REGISTERED_DUPLICATE:RR-01" in sim["duplicate_rr"]
          and "REGISTERED_UNEXPECTED:RR-77" in sim["unexpected_rr"]
          and "RESULT_MISSING:RR-76" in sim["result_mismatch"]
          and "TRACE_MISSING:RR-60" in sim["trace_mismatch"]
          and "FINAL_EVIDENCE_GROUP_MISSING:RR-72" in sim["group_missing"]
          and any(e.startswith("PARITY_STATUS_NOT_PASS:") for e in sim["parity_error"])
          and cli_cases["valid"]["rc"] == 0 and cli_cases["valid"]["ok"] is True
          and all(cli_cases[n]["rc"] != 0 and cli_cases[n]["ok"] is False
                  for n in ("missing_rr", "duplicate_rr", "result_mismatch", "trace_mismatch",
                            "group_missing", "parity_error"))
          and cli_cases["missing_rr"]["rc"] != 0 and cli_cases["duplicate_rr"]["rc"] != 0)
    return bool(ok), obs


# =========================================================================== #
# runner
# =========================================================================== #
def main() -> int:
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    results = []
    for t in TESTS:
        t0 = now_utc()
        try:
            ok, observed = t["fn"]()
            err = None
        except Exception as exc:  # noqa: BLE001
            ok, observed, err = False, {}, f"{type(exc).__name__}:{exc}\n{traceback.format_exc(limit=5)}"
        results.append({
            "rr_id": t["rr_id"], "title": t["title"], "requirement": t["requirement"],
            "related_findings": t["related_findings"], "status": "PASS" if ok else "FAIL",
            "observed": observed, "error": err, "executed_at_utc": t0, "evidence_refs": t["evidence_refs"],
        })
        print(f"{t['rr_id']} {'PASS' if ok else 'FAIL'}" + ("" if ok else f" :: {err or observed}"))

    # ---- evidence: 정상 합성 매니페스트·pin-set 저장 ----
    sc, r, m = e2e_normal()
    scm, rm, mm = mb_normal()
    ev_files = {}
    for src, name in ((Path(sc["slots"]["out_dir"]) / "e2e-collector-manifest.json", "e2e-collector-manifest.synthetic-normal.json"),
                      (Path(scm["slots"]["results_file"]).parent / "mailbox-collector-manifest.json", "mailbox-collector-manifest.synthetic-normal.json"),
                      (Path(sc["slots"]["out_dir"]) / "e2e-collector-final-receipt.json", "e2e-collector-final-receipt.synthetic-normal.json"),
                      (Path(scm["slots"]["results_file"]).parent / "mailbox-collector-final-receipt.json", "mailbox-collector-final-receipt.synthetic-normal.json"),
                      (Path(sc["pin_set_path"]), "pin-set.synthetic.e2e.normal.json"),
                      (Path(scm["pin_set_path"]), "pin-set.synthetic.mailbox.normal.json")):
        dst = EVIDENCE_DIR / name
        if src.is_file():
            shutil.copyfile(src, dst)
            ev_files[name] = {"bytes": dst.stat().st_size, "sha256": H.sha256_file(dst)}
    synth_val = {
        "record_type": "IAAS_READINESS_01_R4_SYNTHETIC_VALIDATION",
        "generated_at_utc": now_utc(),
        "synthetic_fixture_only": True, "product_execution_count": 0,
        "e2e": {"wrapper_sha256": m["wrapper"]["sha256"], "wrapper_version": m["wrapper"]["version"],
                "fixture_ids": 109, "manifest_ok": m["manifest_ok"], "collector_status": m["outcome"]["collector_validation_status"],
                "original_exit_code": m["outcome"]["original_exit_code"], "collected": m["collection_contract_109"]["collected"],
                "nested_child_returncodes": m["nested_invocations"]["child_returncodes"],
                "approved_output_write_events": (m["audit_classification"].get("parent_audit_after_outputs") or {}).get("approved_output_write_events"),
                "core_detail_semantics_ok": m["collection_contract_109"]["core_detail_semantics_ok"],
                "required_role_row_counts": m["collection_contract_109"]["required_role_row_counts"],
                "final_receipt_present": (Path(sc["slots"]["out_dir"]) / "e2e-collector-final-receipt.json").is_file(),
                "manifest_file": "evidence/e2e-collector-manifest.synthetic-normal.json",
                "final_receipt_file": "evidence/e2e-collector-final-receipt.synthetic-normal.json"},
        "mailbox": {"wrapper_sha256": mm["wrapper"]["sha256"], "wrapper_version": mm["wrapper"]["version"],
                    "fixture_ids": 130, "manifest_ok": mm["manifest_ok"], "collector_status": mm["outcome"]["collector_validation_status"],
                    "original_exit_code": mm["outcome"]["original_exit_code"], "collected": mm["collection_contract_130"]["collected"],
                    "nested_child_returncodes": mm["nested_invocations"]["child_returncodes"],
                    "trace_z04_row_pass": mm["collection_contract_130"]["trace"]["z04_row_pass"],
                    "trace_schema_valid": mm["collection_contract_130"]["trace"].get("schema_validation", {}).get("ok"),
                    "trace_z04_consistency_ok": mm["collection_contract_130"]["trace"].get("z04_trace_consistency_ok"),
                    "trace_section_steps": mm["collection_contract_130"]["trace"].get("section_steps"),
                    "trace_counterexamples_total": mm["collection_contract_130"]["trace"].get("counterexamples_total"),
                    "core_detail_semantics_ok": mm["collection_contract_130"]["core_detail_semantics_ok"],
                    "required_role_row_counts": mm["collection_contract_130"]["required_role_row_counts"],
                    "fixture_ids_are_real_product_ids": True,
                    "frozen_trace_unchanged": mm["frozen_trace"]["unchanged"],
                    "final_receipt_present": (Path(scm["slots"]["results_file"]).parent / "mailbox-collector-final-receipt.json").is_file(),
                    "manifest_file": "evidence/mailbox-collector-manifest.synthetic-normal.json",
                    "final_receipt_file": "evidence/mailbox-collector-final-receipt.synthetic-normal.json"},
        "evidence_files": ev_files,
    }
    (EVIDENCE_DIR / "synthetic-validation-r4.json").write_text(json.dumps(synth_val, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    # ---- R2-B/R4: 실제품 계약 동등성 대조 결과 저장 — 생성 오류를 별도 실패 상태로 명시 ---- #
    parity_status = "NOT_RUN"
    parity_ok = False
    try:
        parity = PCP.run_parity(write_path=R4_DIR / "product-contract-parity-results.json")
        parity_ok = bool(parity.get("ok"))
        parity_status = "PASS" if parity_ok else "PARITY_RESULT_NOT_OK"
        synth_val["product_contract_parity_ok"] = parity_ok
        synth_val["product_contract_parity_status"] = parity_status
        (EVIDENCE_DIR / "synthetic-validation-r4.json").write_text(json.dumps(synth_val, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    except Exception as exc:  # noqa: BLE001
        parity_status = f"PARITY_GENERATION_ERROR:{type(exc).__name__}"
        synth_val["product_contract_parity_ok"] = False
        synth_val["product_contract_parity_status"] = parity_status
        (EVIDENCE_DIR / "synthetic-validation-r4.json").write_text(json.dumps(synth_val, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print("PARITY_ERROR", exc)

    summary = {"total": len(results), "pass": sum(1 for x in results if x["status"] == "PASS"),
               "fail": sum(1 for x in results if x["status"] == "FAIL"),
               "parity_status": parity_status}

    trace = {
        "record_type": "IAAS_READINESS_01_R4_RR_TRACEABILITY",
        "generated_at_utc": now_utc(),
        "map": [{"rr_id": x["rr_id"], "requirement": x["requirement"], "test": f"run_rr_tests.py::rr{x['rr_id'][3:]}",
                 "related_findings": x["related_findings"], "status": x["status"], "evidence_refs": x["evidence_refs"]}
                for x in results],
        "findings_to_rr": {},
    }
    f2r: dict[str, list[str]] = {}
    for x in results:
        for f in x["related_findings"]:
            f2r.setdefault(f, []).append(x["rr_id"])
    trace["findings_to_rr"] = f2r

    # ---- R4-A: final-evidence-acceptance-negative-results.json (RR-61..65·72 유지 + RR-73..75) ---- #
    _by = {x["rr_id"]: x for x in results}
    case_group_order = ("RR-61", "RR-62", "RR-63", "RR-64", "RR-65", "RR-72", "RR-73", "RR-74", "RR-75")
    fv_neg = {
        "record_type": "IAAS_READINESS_01_R4_FINAL_EVIDENCE_ACCEPTANCE_NEGATIVE_RESULTS",
        "schema": "r4.0",
        "generated_at_utc": now_utc(),
        "purpose": "R4-A / RDR4-N01·N02·M01 — 정상 합성 증거의 독립 실행 복제본에 results_dir 상태 측정 오류·"
                   "비디렉터리·고정 필수 출력 집합 축소/확대/중복/오타/자료형 오류·재측정 미완료를 적용한 최종 수락 거부. "
                   "R3 부정 시험(RR-61~65·72) 유지 + R3↔R4 동일 반례 교정 전후 비교 수록",
        "scope": "synthetic fixture normal scenarios only; frozen products and 361/26/19/R1/R2/R3 untouched; product_execution_count=0",
        "product_execution_count": 0,
        "cases": {rid: {"rr_id": rid, "title": _by[rid]["title"], "status": _by[rid]["status"],
                        "observed": _by[rid]["observed"], "error": _by[rid].get("error")}
                  for rid in case_group_order if rid in _by},
        "summary": {"case_groups": [r for r in case_group_order if r in _by],
                    "required_case_groups": list(EXPECTED_FINAL_EVIDENCE_GROUPS),
                    "required_case_groups_present": all(g in _by for g in EXPECTED_FINAL_EVIDENCE_GROUPS),
                    "all_pass": all(_by[r]["status"] == "PASS" for r in case_group_order if r in _by)},
    }
    pre_fix_path = R4_DIR / "pre-fix-repro-r4.json"
    if pre_fix_path.is_file():
        pf = json.loads(pre_fix_path.read_text(encoding="utf-8"))
        fv_neg["pre_fix_repro"] = {
            "source_file": str(pre_fix_path),
            "sha256": H.sha256_file(pre_fix_path),
            "summary": pf.get("summary"),
            "items": [{"id": it.get("id"), "defect": it.get("defect"), "title": it.get("title"),
                       "reproduced": it.get("reproduced"), "fixed_in_r4": it.get("fixed_in_r4"),
                       "observed": it.get("observed")} for it in (pf.get("items") or [])],
        }
    else:
        fv_neg["pre_fix_repro"] = {"source_file": str(pre_fix_path), "present": False}
    (R4_DIR / "final-evidence-acceptance-negative-results.json").write_text(
        json.dumps(fv_neg, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (R4_DIR / "rr-traceability.json").write_text(json.dumps(trace, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    # ---- RDR4-OBS-01: 실행기 자체 완전성 검증 (누락·중복·불일치·필수 6그룹·동등성 생성 오류 => rc != 0) ---- #
    registered_ids = [t["rr_id"] for t in TESTS]
    result_ids = [x["rr_id"] for x in results]
    trace_ids = [m["rr_id"] for m in trace["map"]]
    fv_groups = fv_neg["summary"]["case_groups"]
    integrity_errors = evaluate_suite_integrity(
        registered_ids=registered_ids, result_ids=result_ids, trace_ids=trace_ids,
        final_evidence_groups=fv_groups, parity_status=parity_status)
    out = {
        "record_type": "IAAS_READINESS_01_R4_RR_TEST_RESULTS",
        "generated_at_utc": now_utc(),
        "verification_matrix": "RR-01..RR-76 (RR-01..72 retained + RR-73..76 added per Astra Pilot-009 Round 4 RDR4-N01/N02/OBS-01)",
        "product_execution_count": 0,
        "candidate_sha256": H.sha256_file(CANDIDATE_PATH) if CANDIDATE_PATH.is_file() else None,
        "wrapper_sha256": {"e2e_109_collector_wrapper.py": H.sha256_file(H.E2E_WRAPPER),
                           "mailbox_130_collector_wrapper.py": H.sha256_file(H.MAILBOX_WRAPPER)},
        "parity_status": parity_status,
        "suite_integrity": {
            "expected_total": EXPECTED_RR_TOTAL,
            "expected_rr_ids_source": "EXPECTED_RR_IDS constant (RR-01..RR-76)",
            "registered_count": len(registered_ids),
            "registered_unique_count": len(set(registered_ids)),
            "registered_equals_expected": set(registered_ids) == set(EXPECTED_RR_IDS),
            "result_equals_registered": set(result_ids) == set(registered_ids),
            "trace_equals_result": set(trace_ids) == set(result_ids),
            "required_final_evidence_groups": list(EXPECTED_FINAL_EVIDENCE_GROUPS),
            "final_evidence_groups_present": all(g in fv_groups for g in EXPECTED_FINAL_EVIDENCE_GROUPS),
            "parity_status": parity_status,
            "integrity_errors": integrity_errors,
            "integrity_ok": not integrity_errors,
        },
        "summary": summary,
        "results": results,
    }
    (R4_DIR / "rr-01-76-results.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    print(json.dumps({"summary": summary, "suite_integrity_errors": integrity_errors,
                      "rr_results": str(R4_DIR / "rr-01-76-results.json")}, ensure_ascii=False))
    return 0 if (summary["fail"] == 0 and not integrity_errors) else 1


if __name__ == "__main__":
    _argv = sys.argv[1:]
    if len(_argv) >= 2 and _argv[0] == "--suite-integrity-spec":
        raise SystemExit(_suite_integrity_spec_mode(_argv[1]))
    raise SystemExit(main())
