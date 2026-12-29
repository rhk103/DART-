#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""READINESS-01-R4 — 교정 전 실패 재현 (pre-fix-repro-r4.json, 2건).

Astra Pilot-009 Round 4 필수 반례 2종 (RDR4-M01):
  PRE-R4-01  RDR4-N01: results_dir 의 _evidence_file_kind() 가 error:<Type> 을 반환하는 상태에서
             → R3 래퍼(0.4.0-r3 / 0.3.0-r3) verify_final_evidence 는 accepted=true (BUG: 재측정 전체 생략)
             → R4 래퍼(0.5.0-r4 / 0.4.0-r4) 는 accepted=false, FAIL_RESULTS_DIR_INVALID +
               RESULTS_DIR_STATE_UNVERIFIABLE:error:PermissionError, raw_remeasurement_completed=false
  PRE-R4-02  RDR4-N02: 필수 원시 파일 1개가 실제로 누락된 상태에서 호출자가 축소된 allowed_output_names 를 전달
             → R3 래퍼는 검증 범위 자체를 축소해 누락을 탐지하지 않고 accepted=true (BUG)
             → R4 래퍼는 FAIL_ALLOWED_OUTPUT_SET_MISMATCH + REQUIRED_OUTPUT_MISSING:<파일> 로 명시 거부

기존 R1 7건·R2 6건·R3 5건 재현 자료는 byte 동일 사본으로 별도 보존한다.
모든 재현은 합성 fixture 와 임시 디렉터리(/workspace/.tmp/iaas_readiness_r4/work)에서만 수행한다.
R3 래퍼·R3 자료는 읽기 전용으로만 불러온다(수정 없음). 실제 제품 663건·361/26/19/R1/R2/R3 변조는 없다.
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

R4_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(R4_DIR))

import r4_harness as H  # noqa: E402

R1_DIR = Path("/workspace/downloads/iaas-independent-execution-readiness-01-r1")
R2_DIR = Path("/workspace/downloads/iaas-independent-execution-readiness-01-r2")
R3_DIR = Path("/workspace/downloads/iaas-independent-execution-readiness-01-r3")
R1_PRE_FIX = R1_DIR / "pre-fix-repro.json"
R2_PRE_FIX = R2_DIR / "pre-fix-repro-r2.json"
R3_PRE_FIX = R3_DIR / "pre-fix-repro-r3.json"
R3_E2E_WRAPPER = R3_DIR / "e2e_109_collector_wrapper.py"
R3_MAILBOX_WRAPPER = R3_DIR / "mailbox_130_collector_wrapper.py"
R4_E2E_WRAPPER = R4_DIR / "e2e_109_collector_wrapper.py"
R4_MAILBOX_WRAPPER = R4_DIR / "mailbox_130_collector_wrapper.py"

_LOAD_SEQ = 0


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def out_dir_of(sc: dict, kind: str) -> Path:
    return Path(sc["slots"]["out_dir"]) if kind == "e2e" else Path(sc["slots"]["results_file"]).parent


def mr_names(kind: str) -> tuple[str, str]:
    return (("e2e-collector-manifest.json", "e2e-collector-final-receipt.json") if kind == "e2e"
            else ("mailbox-collector-manifest.json", "mailbox-collector-final-receipt.json"))


def required_raw(kind: str) -> list[str]:
    if kind == "e2e":
        return ["e2e-test-results.json", "e2e-trace.json", "e2e-fault-point-results.json",
                "e2e-recovery-invariant-results.json"]
    return ["mailbox-test-results.json", "mailbox-e2e-demo-trace.json"]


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


def run_scenario(kind: str, name: str, wrapper: Path):
    sc = H.e2e_scenario(name) if kind == "e2e" else H.mailbox_scenario(name)
    r = H.run(cmd_e2e(wrapper, sc) if kind == "e2e" else cmd_mb(wrapper, sc))
    return sc, r


def load_wrapper(wrapper_path: Path, tag: str):
    global _LOAD_SEQ
    _LOAD_SEQ += 1
    return load_module(wrapper_path, f"pre_r4_{tag}_{wrapper_path.stem}_{_LOAD_SEQ}")


def verify_plain(wrapper_path: Path, kind: str, sc: dict, rc, tag: str) -> dict:
    w = load_wrapper(wrapper_path, tag)
    outd = out_dir_of(sc, kind)
    mn, rn = mr_names(kind)
    return w.verify_final_evidence(str(outd / mn), str(outd / rn), rc, results_dir=str(outd))


def verify_with_results_dir_kind_error(wrapper_path: Path, kind: str, sc: dict, rc, tag: str,
                                       error_kind: str = "error:PermissionError") -> dict:
    """시험용 주입: results_dir 경로의 lstat 측정만 error:<Type> 을 반환(실제 파일·동결 원본 무변경)."""
    w = load_wrapper(wrapper_path, tag)
    outd = out_dir_of(sc, kind)
    mn, rn = mr_names(kind)
    orig = w._evidence_file_kind
    target = os.path.realpath(str(outd))

    def patched(p):
        try:
            if os.path.realpath(str(p)) == target:
                return error_kind
        except Exception:  # noqa: BLE001
            pass
        return orig(p)

    w._evidence_file_kind = patched
    try:
        return w.verify_final_evidence(str(outd / mn), str(outd / rn), rc, results_dir=str(outd))
    finally:
        w._evidence_file_kind = orig


def verify_with_shrunk_allowed_output_names(wrapper_path: Path, kind: str, sc: dict, rc, tag: str) -> dict:
    w = load_wrapper(wrapper_path, tag)
    outd = out_dir_of(sc, kind)
    mn, rn = mr_names(kind)
    req = required_raw(kind)
    return w.verify_final_evidence(str(outd / mn), str(outd / rn), rc, results_dir=str(outd),
                                   allowed_output_names=list(req[:-1]))


def _compact(v: dict) -> dict:
    ev = v.get("evidence") or {}
    return {
        "accepted": v.get("accepted"),
        "reasons": v.get("reasons"),
        "results_dir_kind": ev.get("results_dir_kind"),
        "directory_state_verified": ev.get("directory_state_verified"),
        "raw_remeasurement_completed": ev.get("raw_remeasurement_completed"),
        "remeasured_output_names": ev.get("remeasured_output_names"),
        "allowed_output_set_verified": ev.get("allowed_output_set_verified"),
        "required_raw_output_files": ev.get("required_raw_output_files"),
        "results_dir_missing_files": ev.get("results_dir_missing_files"),
        "acceptance_conditions": v.get("acceptance_conditions") or ev.get("acceptance_conditions"),
    }


# --------------------------------------------------------------------------- #
# PRE-R4-01  RDR4-N01: results_dir 측정 예외(error:<Type>) — R3 통과(BUG) / R4 명시 거부
# --------------------------------------------------------------------------- #
def repro_01():
    out = {}
    for kind in ("e2e", "mailbox"):
        req = required_raw(kind)
        r3w = R3_E2E_WRAPPER if kind == "e2e" else R3_MAILBOX_WRAPPER
        r4w = R4_E2E_WRAPPER if kind == "e2e" else R4_MAILBOX_WRAPPER
        sc3, r3 = run_scenario(kind, f"pre_r4_01_r3_{kind}_dir_error", r3w)
        base3 = _compact(verify_plain(r3w, kind, sc3, r3["rc"], f"r3base_{kind}"))
        v3 = _compact(verify_with_results_dir_kind_error(r3w, kind, sc3, r3["rc"], f"r3err_{kind}"))
        sc4, r4 = run_scenario(kind, f"pre_r4_01_r4_{kind}_dir_error", r4w)
        base4 = _compact(verify_plain(r4w, kind, sc4, r4["rc"], f"r4base_{kind}"))
        v4 = _compact(verify_with_results_dir_kind_error(r4w, kind, sc4, r4["rc"], f"r4err_{kind}"))
        out[kind] = {
            "required_raw_output_files": req,
            "injected_results_dir_kind": "error:PermissionError",
            "r3_pre_fix": {"run_rc": r3["rc"], "baseline_accepted": base3["accepted"],
                           "after_kind_error": v3},
            "r4_post_fix": {"run_rc": r4["rc"], "baseline_accepted": base4["accepted"],
                            "after_kind_error": v4},
        }
    reproduced = all(
        out[k]["r3_pre_fix"]["run_rc"] == 0 and out[k]["r3_pre_fix"]["baseline_accepted"] is True
        and out[k]["r3_pre_fix"]["after_kind_error"]["accepted"] is True
        and out[k]["r3_pre_fix"]["after_kind_error"]["results_dir_kind"] == "error:PermissionError"
        for k in out)
    fixed = all(
        out[k]["r4_post_fix"]["run_rc"] == 0 and out[k]["r4_post_fix"]["baseline_accepted"] is True
        and out[k]["r4_post_fix"]["after_kind_error"]["accepted"] is False
        and "FAIL_RESULTS_DIR_INVALID" in out[k]["r4_post_fix"]["after_kind_error"]["reasons"]
        and "RESULTS_DIR_STATE_UNVERIFIABLE:error:PermissionError" in out[k]["r4_post_fix"]["after_kind_error"]["reasons"]
        and out[k]["r4_post_fix"]["after_kind_error"]["directory_state_verified"] is False
        and out[k]["r4_post_fix"]["after_kind_error"]["raw_remeasurement_completed"] is False
        and out[k]["r4_post_fix"]["after_kind_error"]["remeasured_output_names"] == []
        for k in out)
    return {"id": "PRE-R4-01", "defect": "RDR4-N01",
            "title": "results_dir 상태 측정 오류(error:<Type>)에서 R3 최종 검증기는 재측정 전체를 생략하고 성공 수락",
            "method": "정상 합성 봉인 직후 verify_final_evidence(results_dir=out_dir) 의 _evidence_file_kind(results_dir) 만 "
                      "error:PermissionError 를 반환하도록 시험용 주입(파일 무변경) — R3(0.4.0-r3/0.3.0-r3)는 accepted=true, "
                      "R4(0.5.0-r4/0.4.0-r4)는 FAIL_RESULTS_DIR_INVALID + RESULTS_DIR_STATE_UNVERIFIABLE 로 거부하고 "
                      "directory_state_verified=false·raw_remeasurement_completed=false·remeasured_output_names=[]",
            "reproduced": bool(reproduced), "fixed_in_r4": bool(fixed), "observed": out}


# --------------------------------------------------------------------------- #
# PRE-R4-02  RDR4-N02: 축소 allowed_output_names — R3 검증 범위 축소(BUG) / R4 명시 거부
# --------------------------------------------------------------------------- #
def repro_02():
    out = {}
    for kind in ("e2e", "mailbox"):
        req = required_raw(kind)
        r3w = R3_E2E_WRAPPER if kind == "e2e" else R3_MAILBOX_WRAPPER
        r4w = R4_E2E_WRAPPER if kind == "e2e" else R4_MAILBOX_WRAPPER
        # R3: 필수 원시 파일 1개 삭제 + 축소 목록 전달 → 누락 미탐지·accepted=true
        sc3, r3 = run_scenario(kind, f"pre_r4_02_r3_{kind}_shrink", r3w)
        outd3 = out_dir_of(sc3, kind)
        os.unlink(outd3 / req[-1])
        v3 = _compact(verify_with_shrunk_allowed_output_names(r3w, kind, sc3, r3["rc"], f"r3shrink_{kind}"))
        # R4: 동일 입력 → 고정 집합 기준 누락 탐지 + 목록 불일치 거부
        sc4, r4 = run_scenario(kind, f"pre_r4_02_r4_{kind}_shrink", r4w)
        outd4 = out_dir_of(sc4, kind)
        base4 = _compact(verify_plain(r4w, kind, sc4, r4["rc"], f"r4base2_{kind}"))
        os.unlink(outd4 / req[-1])
        v4 = _compact(verify_with_shrunk_allowed_output_names(r4w, kind, sc4, r4["rc"], f"r4shrink_{kind}"))
        out[kind] = {
            "required_raw_output_files": req,
            "deleted_required_file": req[-1],
            "allowed_output_names_passed": req[:-1],
            "r3_pre_fix": {"run_rc": r3["rc"], "after_shrink_plus_missing": v3},
            "r4_post_fix": {"run_rc": r4["rc"], "baseline_accepted": base4["accepted"],
                            "after_shrink_plus_missing": v4},
        }
    reproduced = all(
        out[k]["r3_pre_fix"]["run_rc"] == 0
        and out[k]["r3_pre_fix"]["after_shrink_plus_missing"]["accepted"] is True
        and out[k]["deleted_required_file"] not in (out[k]["r3_pre_fix"]["after_shrink_plus_missing"]["required_raw_output_files"] or [])
        for k in out)
    fixed = all(
        out[k]["r4_post_fix"]["run_rc"] == 0 and out[k]["r4_post_fix"]["baseline_accepted"] is True
        and out[k]["r4_post_fix"]["after_shrink_plus_missing"]["accepted"] is False
        and "FAIL_ALLOWED_OUTPUT_SET_MISMATCH" in out[k]["r4_post_fix"]["after_shrink_plus_missing"]["reasons"]
        and f"REQUIRED_OUTPUT_MISSING:{out[k]['deleted_required_file']}" in out[k]["r4_post_fix"]["after_shrink_plus_missing"]["reasons"]
        and out[k]["r4_post_fix"]["after_shrink_plus_missing"]["required_raw_output_files"] == out[k]["required_raw_output_files"]
        and out[k]["r4_post_fix"]["after_shrink_plus_missing"]["raw_remeasurement_completed"] is False
        and out[k]["r4_post_fix"]["after_shrink_plus_missing"]["allowed_output_set_verified"] is False
        for k in out)
    return {"id": "PRE-R4-02", "defect": "RDR4-N02",
            "title": "호출자 지정 allowed_output_names 축소가 후보별 필수 출력 집합을 대체해 검증 범위와 누락 탐지 기준을 축소",
            "method": "정상 봉인 후 필수 원시 파일 1개를 삭제하고 축소된 allowed_output_names(필수 집합 − 1)를 전달 — "
                      "R3(0.4.0-r3/0.3.0-r3)는 재측정·누락 검사 대상을 호출자 목록으로 삼아 accepted=true, "
                      "R4(0.5.0-r4/0.4.0-r4)는 고정 REQUIRED_OUTPUT_NAMES 를 유지해 FAIL_ALLOWED_OUTPUT_SET_MISMATCH + "
                      "REQUIRED_OUTPUT_MISSING 로 거부",
            "reproduced": bool(reproduced), "fixed_in_r4": bool(fixed), "observed": out}


def main() -> int:
    items = []
    for fn in (repro_01, repro_02):
        try:
            items.append(fn())
        except Exception as exc:  # noqa: BLE001
            items.append({"id": fn.__name__, "reproduced": False, "fixed_in_r4": False,
                          "error": f"{type(exc).__name__}:{exc}", "traceback": traceback.format_exc(limit=5)})
    # 기존 R1 7건 · R2 6건 · R3 5건 재현은 byte 동일 사본으로 병렬 보존
    ev = R4_DIR / "evidence"
    ev.mkdir(parents=True, exist_ok=True)
    preserved = {}
    for key, src, dst_name in (("r1_pre_fix_repro_7", R1_PRE_FIX, "pre-fix-repro-r1-preserved.json"),
                               ("r2_pre_fix_repro_6", R2_PRE_FIX, "pre-fix-repro-r2-preserved.json"),
                               ("r3_pre_fix_repro_5", R3_PRE_FIX, "pre-fix-repro-r3-preserved.json")):
        dst = ev / dst_name
        shutil.copyfile(src, dst)
        preserved[key] = {"source": str(src), "preserved_copy": str(dst),
                          "bytes": dst.stat().st_size, "sha256": H.sha256_file(dst),
                          "source_sha256": H.sha256_file(src),
                          "byte_identical": H.sha256_file(dst) == H.sha256_file(src)}
    out = {
        "record_type": "IAAS_READINESS_01_R4_PRE_FIX_REPRO",
        "schema": "r4.0",
        "generated_at_utc": now_utc(),
        "product_execution_count": 0,
        "synthetic_and_static_only": True,
        "items": items,
        "summary": {"total": len(items),
                    "reproduced": sum(1 for x in items if x.get("reproduced")),
                    "fixed_in_r4": sum(1 for x in items if x.get("fixed_in_r4"))},
        "prior_repro_preserved": preserved,
    }
    (R4_DIR / "pre-fix-repro-r4.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"summary": out["summary"],
                      "preserved": {k: {"bytes": v["bytes"], "sha256": v["sha256"], "byte_identical": v["byte_identical"]}
                                    for k, v in preserved.items()}}, ensure_ascii=False))
    return 0 if out["summary"]["reproduced"] == len(items) and out["summary"]["fixed_in_r4"] == len(items) else 1


if __name__ == "__main__":
    raise SystemExit(main())
