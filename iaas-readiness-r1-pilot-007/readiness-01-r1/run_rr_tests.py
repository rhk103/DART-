#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""READINESS-01-R1 — RR-01~44 필수 합성·정적 검증 매트릭스 실행기.

- 제품 663건은 실행하지 않는다(product_execution_count = 0). 모든 합성 실행은 전용 fixture(109-ID E2E,
  130-ID Mailbox)와 시나리오별 임시 디렉터리(/workspace/.tmp/iaas_readiness_r1_work)에서만 수행한다.
- 산출물: rr-01-44-results.json, rr-traceability.json, evidence/*.json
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

R1_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(R1_DIR))

import candidate_validator as V  # noqa: E402
import r1_harness as H  # noqa: E402

OLD_DIR = Path("/workspace/downloads/iaas-independent-execution-readiness-01")
OLD_CANDIDATE_PATH = OLD_DIR / "real-execution-approval-candidate.json"
OLD_WRAPPER = OLD_DIR / "e2e_109_collector_wrapper.draft.py"
CANDIDATE_PATH = R1_DIR / "real-execution-approval-candidate.r1.json"
ADAPTER_RESULTS = Path("/workspace/downloads/iaas-exec-adapter-v011/test-results.json")
E2E_FROZEN_SCRIPT = Path("/workspace/downloads/iaas-offline-e2e-integration-01-v012/e2e_integration_tests.py")
EVIDENCE_DIR = R1_DIR / "evidence"

CAND = json.loads(CANDIDATE_PATH.read_text(encoding="utf-8"))
OLD_CAND = json.loads(OLD_CANDIDATE_PATH.read_text(encoding="utf-8"))
TESTS: list[dict] = []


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
        p.write_text(p.read_text(encoding="utf-8").replace("SYN-001", "SYN-0X1"), encoding="utf-8")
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
    ok = (m["manifest_ok"] is False and c["duplicates"] and "SYN-001" in c["duplicates"]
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
    ok = (m_m["manifest_ok"] is False and "SYN-107" in cm["missing"]
          and m_u["manifest_ok"] is False and "SYN-999" in cu["unexpected"]
          and obs["missing_case"]["final"] != 0 and obs["unexpected_case"]["final"] != 0)
    return ok, obs


@test("RR-16", "순서 차이", "관측 순서 원형 보존 + 순서 차이 별도 기록(판정은 집합 기준)", ["RDR1-N06"])
def rr16():
    sc, r, m = e2e_normal()
    c = m["collection_contract_109"]
    registration_order = [f"SYN-{i:03d}" for i in range(2, 108)] + [
        "SUITE-02-FAILURE-INJECTION-EXIT-NONZERO", "SYN-001", "SUITE-01-EXPECTED-IDS-AND-RESULT-INTEGRITY"]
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
    res = V.validate_candidate(bad, R1_DIR, check_wrapper_files=False)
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
    res = V.validate_candidate(CAND, R1_DIR)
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
    new_res = V.validate_candidate(CAND, R1_DIR)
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
    new_res = V.validate_candidate(CAND, R1_DIR)
    mut = copy.deepcopy(CAND)
    oi = mut["open_items_before_execution"]
    for x in oi:
        if x["required_phase"] == "POST_EXEC":
            x["blocks_dispatch"] = True
            break
    mut_res = V.validate_candidate(mut, R1_DIR, check_wrapper_files=False)
    g1 = next(g for g in CAND["readiness_gates"] if g["gate_id"] == "ELR1-F07-G1")
    mut2 = copy.deepcopy(CAND)
    for g in mut2["readiness_gates"]:
        if g["gate_id"] == "ELR1-F07-G1":
            g["phase_split"]["POST_EXEC"][0]["blocks_dispatch"] = True
    mut2_res = V.validate_candidate(mut2, R1_DIR, check_wrapper_files=False)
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
    new_res = V.validate_candidate(CAND, R1_DIR)
    mut = copy.deepcopy(CAND)
    for g in mut["readiness_gates"]:
        if g["gate_id"] == "ELR1-F07-G1":
            g["status"] = "CONFIRMED"  # 확인 기록 없음
    mut_res = V.validate_candidate(mut, R1_DIR, check_wrapper_files=False)
    mut2 = copy.deepcopy(CAND)
    mut2["auto_promotion_allowed"] = True
    mut2["gate_phase_policy"]["pre_pass_means_gate_complete"] = True
    mut2_res = V.validate_candidate(mut2, R1_DIR, check_wrapper_files=False)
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
    new_res = V.validate_candidate(CAND, R1_DIR)
    mut = copy.deepcopy(CAND)
    mut["os_readonly_enforcement"] = {"status": "UNCONFIRMED", "measured": False,
                                      "os_readonly_enforcement_verified": True,
                                      "l0_l1_l2_defense_in_depth_only": True,
                                      "l0_l1_l2_equivalent_to_l3": True,
                                      "hk_risk_acceptance_separate_from_technical_pass": False,
                                      "hk_risk_acceptance_equals_technical_pass": True}
    mut_res = V.validate_candidate(mut, R1_DIR, check_wrapper_files=False)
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
    new_res = V.validate_candidate(CAND, R1_DIR)
    mut = copy.deepcopy(CAND)
    mut["approval_issued"] = True
    mut_res = V.validate_candidate(mut, R1_DIR, check_wrapper_files=False)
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
    new_res = V.validate_candidate(CAND, R1_DIR)
    mut = copy.deepcopy(CAND)
    mut["wrapper_pins"]["e2e_109_collector_wrapper.py"]["sha256"] = "10dd8ed94a3a994223ada5357fd91fb41634bdbd570da1de3c17b35c1e20767c"
    mut_res = V.validate_candidate(mut, R1_DIR)
    mut2 = copy.deepcopy(CAND)
    mut2["wrapper_pins"]["mailbox_130_collector_wrapper.py"]["bytes"] += 1
    mut2_res = V.validate_candidate(mut2, R1_DIR)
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
    new_res = V.validate_candidate(CAND, R1_DIR)
    old_res = V.validate_candidate(OLD_CAND, OLD_DIR, check_wrapper_files=False)
    m1 = copy.deepcopy(CAND)
    next(t for t in m1["targets"] if t["candidate_id"] == "adapter")["result_capture"]["raw_result_array_key"] = "checks"
    r1 = V.validate_candidate(m1, R1_DIR, check_wrapper_files=False)
    m2 = copy.deepcopy(CAND)
    e2 = next(t for t in m2["targets"] if t["candidate_id"] == "e2e")
    e2["result_capture"]["command_draft"][4] = "<APPROVED_E2E_WRAPPER>"
    r2 = V.validate_candidate(m2, R1_DIR, check_wrapper_files=False)
    m3 = copy.deepcopy(CAND)
    mb = next(t for t in m3["targets"] if t["candidate_id"] == "mailbox")
    mb["result_capture"]["wrapper_pin_ref"] = "mailbox_temp_remap_wrapper"
    r3 = V.validate_candidate(m3, R1_DIR, check_wrapper_files=False)
    m4 = copy.deepcopy(CAND)
    m4["wrapper_pins"]["e2e_collector_wrapper.draft.py"] = m4["wrapper_pins"].pop("e2e_109_collector_wrapper.py")
    r4 = V.validate_candidate(m4, R1_DIR, check_wrapper_files=False)
    obs = {"r1_candidate_contracts_consistent": new_res["checks"]["candidate_contracts_consistent"],
           "old_candidate_contracts_consistent": old_res["checks"]["candidate_contracts_consistent"],
           "adapter_checks_key_detected": r1["checks"]["candidate_contracts_consistent"] is False,
           "e2e_placeholder_detected": r2["checks"]["candidate_contracts_consistent"] is False,
           "mailbox_wrapper_ref_detected": r3["checks"]["candidate_contracts_consistent"] is False,
           "wrapper_alias_detected": (r4["checks"]["wrapper_pins_match_actual_files"] is False
                                      and r4["checks"]["candidate_contracts_consistent"] is False),
           "sample_errors": r1["errors"][:2] + r2["errors"][:2]}
    ok = (obs["r1_candidate_contracts_consistent"] is True and obs["old_candidate_contracts_consistent"] is False
          and obs["adapter_checks_key_detected"] and obs["e2e_placeholder_detected"]
          and obs["mailbox_wrapper_ref_detected"] and obs["wrapper_alias_detected"])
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
                      (Path(sc["pin_set_path"]), "pin-set.synthetic.e2e.normal.json"),
                      (Path(scm["pin_set_path"]), "pin-set.synthetic.mailbox.normal.json")):
        dst = EVIDENCE_DIR / name
        if src.is_file():
            shutil.copyfile(src, dst)
            ev_files[name] = {"bytes": dst.stat().st_size, "sha256": H.sha256_file(dst)}
    synth_val = {
        "record_type": "IAAS_READINESS_01_R1_SYNTHETIC_VALIDATION",
        "generated_at_utc": now_utc(),
        "synthetic_fixture_only": True, "product_execution_count": 0,
        "e2e": {"wrapper_sha256": m["wrapper"]["sha256"], "wrapper_version": m["wrapper"]["version"],
                "fixture_ids": 109, "manifest_ok": m["manifest_ok"], "collector_status": m["outcome"]["collector_validation_status"],
                "original_exit_code": m["outcome"]["original_exit_code"], "collected": m["collection_contract_109"]["collected"],
                "nested_child_returncodes": m["nested_invocations"]["child_returncodes"],
                "approved_output_write_events": (m["audit_classification"].get("parent_audit_after_outputs") or {}).get("approved_output_write_events"),
                "manifest_file": "evidence/e2e-collector-manifest.synthetic-normal.json"},
        "mailbox": {"wrapper_sha256": mm["wrapper"]["sha256"], "wrapper_version": mm["wrapper"]["version"],
                    "fixture_ids": 130, "manifest_ok": mm["manifest_ok"], "collector_status": mm["outcome"]["collector_validation_status"],
                    "original_exit_code": mm["outcome"]["original_exit_code"], "collected": mm["collection_contract_130"]["collected"],
                    "nested_child_returncodes": mm["nested_invocations"]["child_returncodes"],
                    "trace_z04_row_pass": mm["collection_contract_130"]["trace"]["z04_row_pass"],
                    "frozen_trace_unchanged": mm["frozen_trace"]["unchanged"],
                    "manifest_file": "evidence/mailbox-collector-manifest.synthetic-normal.json"},
        "evidence_files": ev_files,
    }
    (EVIDENCE_DIR / "synthetic-validation-r1.json").write_text(json.dumps(synth_val, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    summary = {"total": len(results), "pass": sum(1 for x in results if x["status"] == "PASS"),
               "fail": sum(1 for x in results if x["status"] == "FAIL")}
    out = {
        "record_type": "IAAS_READINESS_01_R1_RR_TEST_RESULTS",
        "generated_at_utc": now_utc(),
        "verification_matrix": "RR-01..RR-44 (Astra READINESS-01 Round 1 §14)",
        "product_execution_count": 0,
        "candidate_sha256": H.sha256_file(CANDIDATE_PATH),
        "wrapper_sha256": {"e2e_109_collector_wrapper.py": H.sha256_file(H.E2E_WRAPPER),
                           "mailbox_130_collector_wrapper.py": H.sha256_file(H.MAILBOX_WRAPPER)},
        "summary": summary,
        "results": results,
    }
    (R1_DIR / "rr-01-44-results.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    trace = {
        "record_type": "IAAS_READINESS_01_R1_RR_TRACEABILITY",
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
    (R1_DIR / "rr-traceability.json").write_text(json.dumps(trace, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    print(json.dumps({"summary": summary, "rr_results": str(R1_DIR / "rr-01-44-results.json")}, ensure_ascii=False))
    return 0 if summary["fail"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
