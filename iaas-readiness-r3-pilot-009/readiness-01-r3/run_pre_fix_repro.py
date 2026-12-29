#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""READINESS-01-R3 — 교정 전 실패 재현 (pre-fix-repro-r3.json, 5건).

Astra READINESS-01 Round 3 §10.3 필수 반례 5종:
  PRE-R3-01  정상 receipt 및 매니페스트 유지 상태에서 원시 결과 누락            → R2 수락(BUG) / R3 거부
  PRE-R3-02  동일 파일명·동일 크기 결과 내용 변경                              → R2 수락(BUG) / R3 SHA 불일치 거부
  PRE-R3-03  E2E 중첩 감사 배열 자료형 오류                                    → R2 예외·매니페스트 미기록(BUG) / R3 구조 오류 보존
  PRE-R3-04  E2E 결과 문서 종료코드 또는 integrity 자기모순                    → R2 성공(BUG) / R3 수집 실패
  PRE-R3-05  Mailbox 정상 Z-04 결과와 모순되는 trace 내용                      → R2 성공(BUG) / R3 수집 실패

기존 R1 7건·R2 6건 재현 자료는 byte 동일 사본으로 별도 보존한다.
모든 재현은 합성 fixture 와 임시 디렉터리(/workspace/.tmp/iaas_readiness_r3/work)에서만 수행한다.
R2 래퍼·R2 자료는 읽기 전용으로만 불러온다(수정 없음). 실제 제품 663건·361/26/19/R1/R2 변조는 없다.
"""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

R3_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(R3_DIR))

import r3_harness as H  # noqa: E402

R1_DIR = Path("/workspace/downloads/iaas-independent-execution-readiness-01-r1")
R2_DIR = Path("/workspace/downloads/iaas-independent-execution-readiness-01-r2")
R1_MAILBOX_WRAPPER = R1_DIR / "mailbox_130_collector_wrapper.py"
R1_E2E_WRAPPER = R1_DIR / "e2e_109_collector_wrapper.py"
R2_MAILBOX_WRAPPER = R2_DIR / "mailbox_130_collector_wrapper.py"
R2_E2E_WRAPPER = R2_DIR / "e2e_109_collector_wrapper.py"
R1_PRE_FIX = R1_DIR / "pre-fix-repro.json"
R2_PRE_FIX = R2_DIR / "pre-fix-repro-r2.json"


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def scenario_manifest(sc: dict, kind: str):
    if kind == "e2e":
        mp = Path(sc["slots"]["out_dir"]) / "e2e-collector-manifest.json"
    else:
        mp = Path(sc["slots"]["results_file"]).parent / "mailbox-collector-manifest.json"
    try:
        return json.loads(mp.read_text(encoding="utf-8")) if mp.is_file() else None
    except Exception:  # noqa: BLE001
        return None


def out_dir_of(sc: dict, kind: str) -> Path:
    return Path(sc["slots"]["out_dir"]) if kind == "e2e" else Path(sc["slots"]["results_file"]).parent


def mr_names(kind: str) -> tuple[str, str]:
    return (("e2e-collector-manifest.json", "e2e-collector-final-receipt.json") if kind == "e2e"
            else ("mailbox-collector-manifest.json", "mailbox-collector-final-receipt.json"))


def result_name(kind: str) -> str:
    return "e2e-test-results.json" if kind == "e2e" else "mailbox-test-results.json"


def cmd_e2e(wrapper: Path, sc: dict) -> list[str]:
    s = sc["slots"]
    return [H.PY, "-I", "-B", "-S", str(wrapper), "--pin-set", str(sc["pin_set_path"]),
            "--frozen-dir", s["frozen_dir"], "--out-dir", s["out_dir"], "--temp-root", s["temp_root"],
            "--config-dir", s["config_dir"], "--state-dir", s["state_dir"],
            "--expected-ids-file", s["expected_ids_file"]]


def cmd_mb(wrapper: Path, sc: dict) -> list[str]:
    s = sc["slots"]
    return [H.PY, "-I", "-B", "-S", str(wrapper), "--pin-set", str(sc["pin_set_path"]),
            "--frozen-dir", s["frozen_dir"], "--track-c", s["track_c"],
            "--results", s["results_file"], "--trace", s["trace_file"],
            "--state-dir", s["state_dir"], "--expected-ids-file", s["expected_ids_file"]]


def run_scenario(kind: str, name: str, wrapper: Path, fault: str | None = None):
    sc = H.e2e_scenario(name) if kind == "e2e" else H.mailbox_scenario(name)
    env = {"IAAS_SYNTH_FAULT": fault} if fault else {}
    r = H.run(cmd_e2e(wrapper, sc) if kind == "e2e" else cmd_mb(wrapper, sc), env_extra=env)
    return sc, r


def verify(kind: str, sc: dict, rc, wrapper_path: Path, results_dir=None):
    w = load_module(wrapper_path, f"verify_{wrapper_path.stem.replace('.', '_')}_{kind}_{abs(hash(sc['dir'].name)) % 100000}")
    outd = out_dir_of(sc, kind)
    mn, rn = mr_names(kind)
    if results_dir is None:
        results_dir = outd
    return w.verify_final_evidence(outd / mn, outd / rn, rc, results_dir=results_dir)


# --------------------------------------------------------------------------- #
# PRE-R3-01  정상 봉인 후 원시 결과 누락 (RDR3-N01)
# --------------------------------------------------------------------------- #
def repro_01():
    out = {}
    for kind in ("e2e", "mailbox"):
        # pre-fix: R2 wrapper + R2 verifier
        sc2, r2 = run_scenario(kind, f"repro01_r2_{kind}_missing_result", R2_E2E_WRAPPER if kind == "e2e" else R2_MAILBOX_WRAPPER)
        outd2 = out_dir_of(sc2, kind)
        base2 = verify(kind, sc2, r2["rc"], R2_E2E_WRAPPER if kind == "e2e" else R2_MAILBOX_WRAPPER)
        os.unlink(outd2 / result_name(kind))
        v2 = verify(kind, sc2, r2["rc"], R2_E2E_WRAPPER if kind == "e2e" else R2_MAILBOX_WRAPPER)
        # post-fix: R3 wrapper + R3 verifier
        sc3, r3 = run_scenario(kind, f"repro01_r3_{kind}_missing_result", H.E2E_WRAPPER if kind == "e2e" else H.MAILBOX_WRAPPER)
        outd3 = out_dir_of(sc3, kind)
        base3 = verify(kind, sc3, r3["rc"], H.E2E_WRAPPER if kind == "e2e" else H.MAILBOX_WRAPPER)
        os.unlink(outd3 / result_name(kind))
        v3 = verify(kind, sc3, r3["rc"], H.E2E_WRAPPER if kind == "e2e" else H.MAILBOX_WRAPPER)
        out[kind] = {
            "r2_pre_fix": {"run_rc": r2["rc"], "baseline_accepted": base2["accepted"],
                           "after_result_deleted_accepted": v2["accepted"], "reasons": v2["reasons"]},
            "r3_post_fix": {"run_rc": r3["rc"], "baseline_accepted": base3["accepted"],
                            "after_result_deleted_accepted": v3["accepted"], "reasons": v3["reasons"],
                            "required_output_missing_reason": f"REQUIRED_OUTPUT_MISSING:{result_name(kind)}"},
        }
    reproduced = all(out[k]["r2_pre_fix"]["baseline_accepted"] is True
                     and out[k]["r2_pre_fix"]["after_result_deleted_accepted"] is True for k in out)
    fixed = all(out[k]["r3_post_fix"]["baseline_accepted"] is True
                and out[k]["r3_post_fix"]["after_result_deleted_accepted"] is False
                and out[k]["r3_post_fix"]["required_output_missing_reason"] in out[k]["r3_post_fix"]["reasons"]
                for k in out)
    return {"id": "PRE-R3-01", "defect": "RDR3-N01",
            "title": "정상 receipt·manifest 유지 상태에서 원시 결과 파일 누락 — R2 검증기는 성공 수락",
            "method": "정상 합성 봉인 직후 결과 JSON 을 삭제하고 verify_final_evidence(results_dir=out_dir) 호출 — R2(0.3.0-r2/0.2.0-r2)는 accepted=true, R3(0.4.0-r3/0.3.0-r3)는 REQUIRED_OUTPUT_MISSING 로 거부",
            "reproduced": bool(reproduced), "fixed_in_r3": bool(fixed), "observed": out}


# --------------------------------------------------------------------------- #
# PRE-R3-02  동일 파일명·동일 크기 내용 변경 (RDR3-N01)
# --------------------------------------------------------------------------- #
def repro_02():
    out = {}
    for kind in ("e2e", "mailbox"):
        sc2, r2 = run_scenario(kind, f"repro02_r2_{kind}_same_size", R2_E2E_WRAPPER if kind == "e2e" else R2_MAILBOX_WRAPPER)
        outd2 = out_dir_of(sc2, kind)
        base2 = verify(kind, sc2, r2["rc"], R2_E2E_WRAPPER if kind == "e2e" else R2_MAILBOX_WRAPPER)
        fp2 = outd2 / result_name(kind)
        raw2 = fp2.read_bytes()
        mut2 = raw2.replace(b'"fixture": true', b'"fixture": TRUE', 1)
        fp2.write_bytes(mut2)
        v2 = verify(kind, sc2, r2["rc"], R2_E2E_WRAPPER if kind == "e2e" else R2_MAILBOX_WRAPPER)
        sc3, r3 = run_scenario(kind, f"repro02_r3_{kind}_same_size", H.E2E_WRAPPER if kind == "e2e" else H.MAILBOX_WRAPPER)
        outd3 = out_dir_of(sc3, kind)
        base3 = verify(kind, sc3, r3["rc"], H.E2E_WRAPPER if kind == "e2e" else H.MAILBOX_WRAPPER)
        fp3 = outd3 / result_name(kind)
        raw3 = fp3.read_bytes()
        mut3 = raw3.replace(b'"fixture": true', b'"fixture": TRUE', 1)
        fp3.write_bytes(mut3)
        v3 = verify(kind, sc3, r3["rc"], H.E2E_WRAPPER if kind == "e2e" else H.MAILBOX_WRAPPER)
        ro3 = (v3.get("evidence", {}).get("reverified_outputs") or {}).get(result_name(kind), {})
        out[kind] = {
            "same_size_mutation": {"original_bytes": len(raw2), "mutated_bytes": len(mut2),
                                   "same_size": len(raw2) == len(mut2),
                                   "pre_sha256": H.sha256_bytes(raw2), "post_sha256": H.sha256_bytes(mut2)},
            "r2_pre_fix": {"run_rc": r2["rc"], "baseline_accepted": base2["accepted"],
                           "after_same_size_change_accepted": v2["accepted"], "reasons": v2["reasons"]},
            "r3_post_fix": {"run_rc": r3["rc"], "baseline_accepted": base3["accepted"],
                            "after_same_size_change_accepted": v3["accepted"], "reasons": v3["reasons"],
                            "bytes_match": ro3.get("bytes_match"), "sha256_match": ro3.get("sha256_match"),
                            "required_sha_mismatch_reason": f"REQUIRED_OUTPUT_SHA256_MISMATCH:{result_name(kind)}"},
        }
    reproduced = all(out[k]["same_size_mutation"]["same_size"] is True
                     and out[k]["r2_pre_fix"]["baseline_accepted"] is True
                     and out[k]["r2_pre_fix"]["after_same_size_change_accepted"] is True for k in out)
    fixed = all(out[k]["r3_post_fix"]["baseline_accepted"] is True
                and out[k]["r3_post_fix"]["after_same_size_change_accepted"] is False
                and out[k]["r3_post_fix"]["required_sha_mismatch_reason"] in out[k]["r3_post_fix"]["reasons"]
                and out[k]["r3_post_fix"]["bytes_match"] is True and out[k]["r3_post_fix"]["sha256_match"] is False
                for k in out)
    return {"id": "PRE-R3-02", "defect": "RDR3-N01",
            "title": "동일 파일명·동일 크기 결과 내용 변경 — R2 검증기는 SHA 재측정 없이 성공 수락",
            "method": "봉인 후 결과 JSON 의 내용을 같은 바이트 수로 변경(\\\"fixture\\\": true → TRUE) — R2 는 accepted=true, R3 는 바이트 일치·SHA 불일치로 거부",
            "reproduced": bool(reproduced), "fixed_in_r3": bool(fixed), "observed": out}


# --------------------------------------------------------------------------- #
# PRE-R3-03  E2E 중첩 감사 배열 자료형 오류 (RDR3-N02)
# --------------------------------------------------------------------------- #
def repro_03():
    fault = "audit_approved_paths_null"
    sc2, r2 = run_scenario("e2e", "repro03_r2_e2e_nested_audit_type", R2_E2E_WRAPPER, fault=fault)
    m2 = scenario_manifest(sc2, "e2e")
    outd2 = out_dir_of(sc2, "e2e")
    raw2 = (outd2 / "e2e-test-results.json").read_bytes() if (outd2 / "e2e-test-results.json").is_file() else b""
    sc3, r3 = run_scenario("e2e", "repro03_r3_e2e_nested_audit_type", H.E2E_WRAPPER, fault=fault)
    m3 = scenario_manifest(sc3, "e2e")
    outd3 = out_dir_of(sc3, "e2e")
    raw3 = (outd3 / "e2e-test-results.json").read_bytes() if (outd3 / "e2e-test-results.json").is_file() else b""
    errs3 = [x.get("error") for x in ((m3 or {}).get("collection_contract_109", {}).get("result_structure_validation") or {}).get("errors", [])]
    obs = {
        "fault": "resources.parent_audit_after_outputs.approved_output_unique_paths = null",
        "r2_pre_fix": {"run_rc": r2["rc"], "manifest_written": m2 is not None,
                       "crash_typeerror": ("TypeError" in r2["stderr"]),
                       "stderr_tail": r2["stderr"][-300:],
                       "original_result_preserved_bytes": len(raw2)},
        "r3_post_fix": {"run_rc": r3["rc"], "manifest_written": m3 is not None,
                        "manifest_ok": (m3 or {}).get("manifest_ok"),
                        "collector_status": (m3 or {}).get("outcome", {}).get("collector_validation_status"),
                        "first_error_field": ((m3 or {}).get("collection_contract_109", {}).get("result_structure_validation") or {}).get("first_error_field"),
                        "structure_errors": errs3,
                        "original_result_preserved_bytes": len(raw3),
                        "original_file_sha_matches_manifest": bool(m3 and m3["evidence_outcome"]["original_results_file"]["sha256"] == H.sha256_bytes(raw3)),
                        "receipt_exists": (outd3 / "e2e-collector-final-receipt.json").is_file(),
                        "re_execution_allowed": (m3 or {}).get("outcome", {}).get("re_execution_allowed"),
                        "automatic_retry": (m3 or {}).get("outcome", {}).get("automatic_retry")},
    }
    reproduced = bool(m2 is None and r2["rc"] != 0 and obs["r2_pre_fix"]["crash_typeerror"]
                      and len(raw2) > 0)
    fixed = bool(m3 is not None and r3["rc"] != 0 and m3["manifest_ok"] is False
                 and m3["outcome"]["collector_validation_status"] == "FAIL_STRUCTURE_ERROR"
                 and "AUDIT_STRING_LIST_FIELD_NOT_LIST" in errs3
                 and obs["r3_post_fix"]["original_file_sha_matches_manifest"]
                 and obs["r3_post_fix"]["receipt_exists"] is True
                 and obs["r3_post_fix"]["re_execution_allowed"] is False
                 and obs["r3_post_fix"]["automatic_retry"] is False)
    return {"id": "PRE-R3-03", "defect": "RDR3-N02",
            "title": "E2E 중첩 감사 배열 자료형 오류(null) — R2 래퍼 예외로 실패 매니페스트 미기록",
            "method": "합성 fixture 가 resources.parent_audit_after_outputs.approved_output_unique_paths=null 인 유효 JSON 을 생성 — R2 래퍼는 set(None) TypeError 로 중단(매니페스트 없음), R3 래퍼는 FAIL_STRUCTURE_ERROR 매니페스트·원본 보존·영수증 기록",
            "reproduced": reproduced, "fixed_in_r3": fixed, "observed": obs}


# --------------------------------------------------------------------------- #
# PRE-R3-04  E2E 원시 문서 exit_code / integrity 자기모순 (RDR3-N03)
# --------------------------------------------------------------------------- #
def repro_04():
    cases = {}
    for fault in ("doc_exit_code_1", "raw_integrity_false"):
        sc2, r2 = run_scenario("e2e", f"repro04_r2_e2e_{fault}", R2_E2E_WRAPPER, fault=fault)
        m2 = scenario_manifest(sc2, "e2e")
        sc3, r3 = run_scenario("e2e", f"repro04_r3_e2e_{fault}", H.E2E_WRAPPER, fault=fault)
        m3 = scenario_manifest(sc3, "e2e")
        cases[fault] = {
            "r2_pre_fix": {"run_rc": r2["rc"], "manifest_ok": (m2 or {}).get("manifest_ok"),
                           "collector_status": (m2 or {}).get("outcome", {}).get("collector_validation_status"),
                           "doc_exit_code": ((m2 or {}).get("collection_contract_109") or {}).get("doc_exit_code"),
                           "doc_integrity_ok": ((m2 or {}).get("collection_contract_109") or {}).get("doc_integrity_ok"),
                           "recomputed_integrity_ok": ((m2 or {}).get("collection_contract_109") or {}).get("recomputed_integrity_ok")},
            "r3_post_fix": {"run_rc": r3["rc"], "manifest_ok": (m3 or {}).get("manifest_ok"),
                            "collector_status": (m3 or {}).get("outcome", {}).get("collector_validation_status"),
                            "final_exit_code": (m3 or {}).get("outcome", {}).get("final_exit_code"),
                            "original_exit_code": (m3 or {}).get("outcome", {}).get("original_exit_code"),
                            "doc_exit_code": ((m3 or {}).get("collection_contract_109") or {}).get("doc_exit_code"),
                            "doc_integrity_ok": ((m3 or {}).get("collection_contract_109") or {}).get("doc_integrity_ok"),
                            "bad_conditions": [k for k, v in ((m3 or {}).get("manifest_ok_conditions") or {}).items() if not v]},
        }
    reproduced = all(v["r2_pre_fix"]["run_rc"] == 0 and v["r2_pre_fix"]["manifest_ok"] is True
                     for v in cases.values())
    fixed = all(v["r3_post_fix"]["run_rc"] != 0 and v["r3_post_fix"]["manifest_ok"] is False
                and v["r3_post_fix"]["bad_conditions"] for v in cases.values())
    return {"id": "PRE-R3-04", "defect": "RDR3-N03",
            "title": "E2E 결과 문서 exit_code=1·integrity.ok=false 자기모순 — R2 래퍼는 정상 수집·manifest_ok=true 로 통과",
            "method": "합성 fixture 가 readback 후 유효 JSON 문서의 exit_code=1 또는 integrity.ok=false 로 재기록(외부 관측 rc=0) — R2 는 manifest_ok=true·rc 0, R3 는 doc_exit_code/integrity 결합 조건으로 수집 실패",
            "reproduced": bool(reproduced), "fixed_in_r3": bool(fixed), "observed": {"cases": cases}}


# --------------------------------------------------------------------------- #
# PRE-R3-05  Mailbox 정상 Z-04 결과와 모순되는 trace 내용 (RDR3-N04)
# --------------------------------------------------------------------------- #
def repro_05():
    cases = {}
    for fault in ("trace_final_step_mismatch", "trace_final_summary_mismatch"):
        sc2, r2 = run_scenario("mailbox", f"repro05_r2_mailbox_{fault}", R2_MAILBOX_WRAPPER, fault=fault)
        m2 = scenario_manifest(sc2, "mailbox")
        sc3, r3 = run_scenario("mailbox", f"repro05_r3_mailbox_{fault}", H.MAILBOX_WRAPPER, fault=fault)
        m3 = scenario_manifest(sc3, "mailbox")
        cases[fault] = {
            "r2_pre_fix": {"run_rc": r2["rc"], "manifest_ok": (m2 or {}).get("manifest_ok"),
                           "collector_status": (m2 or {}).get("outcome", {}).get("collector_validation_status"),
                           "z04_row_pass": ((m2 or {}).get("collection_contract_130", {}).get("trace") or {}).get("z04_row_pass")},
            "r3_post_fix": {"run_rc": r3["rc"], "manifest_ok": (m3 or {}).get("manifest_ok"),
                            "collector_status": (m3 or {}).get("outcome", {}).get("collector_validation_status"),
                            "final_exit_code": (m3 or {}).get("outcome", {}).get("final_exit_code"),
                            "z04_row_pass": ((m3 or {}).get("collection_contract_130", {}).get("trace") or {}).get("z04_row_pass"),
                            "trace_schema_valid": (((m3 or {}).get("collection_contract_130", {}).get("trace") or {}).get("schema_validation") or {}).get("ok"),
                            "z04_trace_consistency_ok": ((m3 or {}).get("collection_contract_130", {}).get("trace") or {}).get("z04_trace_consistency_ok"),
                            "trace_schema_errors_sample": ((((m3 or {}).get("collection_contract_130", {}).get("trace") or {}).get("schema_validation") or {}).get("errors") or [])[:4],
                            "bad_conditions": [k for k, v in ((m3 or {}).get("manifest_ok_conditions") or {}).items() if not v][:8]},
        }
    reproduced = all(v["r2_pre_fix"]["run_rc"] == 0 and v["r2_pre_fix"]["manifest_ok"] is True
                     and v["r2_pre_fix"]["z04_row_pass"] is True for v in cases.values())
    fixed = all(v["r3_post_fix"]["run_rc"] != 0 and v["r3_post_fix"]["manifest_ok"] is False
                and v["r3_post_fix"]["z04_row_pass"] is True
                and v["r3_post_fix"]["trace_schema_valid"] is False
                and v["r3_post_fix"]["z04_trace_consistency_ok"] is False
                and v["r3_post_fix"]["bad_conditions"] for v in cases.values())
    return {"id": "PRE-R3-05", "defect": "RDR3-N04",
            "title": "Mailbox Z-04 행은 PASS 이나 최종 trace 파일의 단계 수/summary 가 모순 — R2 래퍼는 정상 수집",
            "method": "합성 fixture 가 Z-04 검사 이후 최종 trace 의 normal_session.steps 를 1개 제거하거나 summary·counterexamples 카운트를 82/False 로 변경 — R2 는 trace 내용 대조 없이 manifest_ok=true·rc 0, R3 는 trace 스키마·Z-04 일관성 검증 실패로 수집 실패",
            "reproduced": bool(reproduced), "fixed_in_r3": bool(fixed), "observed": {"cases": cases}}


def main() -> int:
    items = []
    for fn in (repro_01, repro_02, repro_03, repro_04, repro_05):
        try:
            items.append(fn())
        except Exception as exc:  # noqa: BLE001
            items.append({"id": fn.__name__, "reproduced": False, "fixed_in_r3": False,
                          "error": f"{type(exc).__name__}:{exc}", "traceback": traceback.format_exc(limit=5)})
    # 기존 R1 7건 · R2 6건 재현은 byte 동일 사본으로 병렬 보존
    ev = R3_DIR / "evidence"
    ev.mkdir(parents=True, exist_ok=True)
    preserved = {}
    for key, src, dst_name in (("r1_pre_fix_repro_7", R1_PRE_FIX, "pre-fix-repro-r1-preserved.json"),
                               ("r2_pre_fix_repro_6", R2_PRE_FIX, "pre-fix-repro-r2-preserved.json")):
        dst = ev / dst_name
        shutil.copyfile(src, dst)
        preserved[key] = {"source": str(src), "preserved_copy": str(dst),
                          "bytes": dst.stat().st_size, "sha256": H.sha256_file(dst),
                          "source_sha256": H.sha256_file(src),
                          "byte_identical": H.sha256_file(dst) == H.sha256_file(src)}
    out = {
        "record_type": "IAAS_READINESS_01_R3_PRE_FIX_REPRO",
        "schema": "r3.0",
        "generated_at_utc": now_utc(),
        "product_execution_count": 0,
        "synthetic_and_static_only": True,
        "items": items,
        "summary": {"total": len(items),
                    "reproduced": sum(1 for x in items if x.get("reproduced")),
                    "fixed_in_r3": sum(1 for x in items if x.get("fixed_in_r3"))},
        "prior_repro_preserved": preserved,
    }
    (R3_DIR / "pre-fix-repro-r3.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"summary": out["summary"],
                      "preserved": {k: {"bytes": v["bytes"], "sha256": v["sha256"], "byte_identical": v["byte_identical"]}
                                    for k, v in preserved.items()}}, ensure_ascii=False))
    return 0 if out["summary"]["reproduced"] == len(items) and out["summary"]["fixed_in_r3"] == len(items) else 1


if __name__ == "__main__":
    raise SystemExit(main())
