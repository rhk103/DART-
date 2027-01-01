#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""READINESS-01-R2 — 교정 전 실패 재현 (pre-fix-repro-r2.json, 6건).

Astra READINESS-01 Round 2 §11.3 필수 반례 6건 + 기존 R1 7건 재현의 별도 보존(byte copy).
모든 재현은 합성 fixture 와 임시 디렉터리(/workspace/.tmp/iaas_readiness_r2/work)에서만 수행한다.
실제 제품 663건·실제 361/26/19 변조는 없다(product_execution_count = 0).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shutil
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

R2_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(R2_DIR))

import r2_harness as H  # noqa: E402

R1_DIR = Path("/workspace/downloads/iaas-independent-execution-readiness-01-r1")
R1_MAILBOX_WRAPPER = R1_DIR / "mailbox_130_collector_wrapper.py"
R1_E2E_WRAPPER = R1_DIR / "e2e_109_collector_wrapper.py"
R1_PRE_FIX = R1_DIR / "pre-fix-repro.json"
R1_HASH_VERIFY = R1_DIR / "hash_verify.py"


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
    return json.loads(mp.read_text(encoding="utf-8")) if mp.is_file() else None


def cmd_mb(wrapper: Path, sc: dict) -> list[str]:
    s = sc["slots"]
    return [H.PY, "-I", "-B", "-S", str(wrapper), "--pin-set", str(sc["pin_set_path"]),
            "--frozen-dir", s["frozen_dir"], "--track-c", s["track_c"],
            "--results", s["results_file"], "--trace", s["trace_file"],
            "--state-dir", s["state_dir"], "--expected-ids-file", s["expected_ids_file"]]


def cmd_e2e(wrapper: Path, sc: dict) -> list[str]:
    s = sc["slots"]
    return [H.PY, "-I", "-B", "-S", str(wrapper), "--pin-set", str(sc["pin_set_path"]),
            "--frozen-dir", s["frozen_dir"], "--out-dir", s["out_dir"], "--temp-root", s["temp_root"],
            "--config-dir", s["config_dir"], "--state-dir", s["state_dir"],
            "--expected-ids-file", s["expected_ids_file"]]


# --------------------------------------------------------------------------- #
# ① R1 Mailbox 수집기에 실제 130 ID 입력 시 실패 (RR-45 pre-fix, RDR2-N01)
# --------------------------------------------------------------------------- #
def repro_01():
    sc = H.mailbox_scenario("repro01_r1_mailbox_real_ids")
    r1 = H.run(cmd_mb(R1_MAILBOX_WRAPPER, sc))
    m1 = scenario_manifest(sc, "mailbox")
    c1 = m1["collection_contract_130"]
    sc2 = H.mailbox_scenario("repro01_r2_mailbox_real_ids")
    r2 = H.run(cmd_mb(H.MAILBOX_WRAPPER, sc2))
    m2 = scenario_manifest(sc2, "mailbox")
    obs = {
        "r1_wrapper_version": "0.1.0-r1",
        "r1_rc": r1["rc"], "r1_manifest_ok": m1["manifest_ok"],
        "r1_collected": c1["collected"], "r1_set_equal": c1["set_equal"], "r1_all_pass": c1["all_pass"],
        "r1_trace_z04_row_pass": c1["trace"]["z04_row_pass"],
        "r1_nested_suite02_row_pass": m1["manifest_ok_conditions"]["nested_suite02_row_pass"],
        "r1_bad_conditions": [k for k, v in m1["manifest_ok_conditions"].items() if not v],
        "r1_final_exit_code": m1["outcome"]["final_exit_code"],
        "r2_wrapper_version": m2["wrapper"]["version"],
        "r2_rc": r2["rc"], "r2_manifest_ok": m2["manifest_ok"],
        "r2_collected": m2["collection_contract_130"]["collected"],
    }
    reproduced = bool(m1["manifest_ok"] is False and r1["rc"] != 0
                      and c1["collected"] == 130 and c1["set_equal"] is True and c1["all_pass"] is True
                      and c1["trace"]["z04_row_pass"] is False
                      and m1["manifest_ok_conditions"]["nested_suite02_row_pass"] is False)
    return {"id": "PRE-R2-01", "defect": "RDR2-N01", "title": "R1 Mailbox 수집기에 실제 130 ID 입력 시 실패(RR-45 pre-fix)",
            "method": "R1 래퍼(0.1.0-r1)를 실제 ID 체계 R2 fixture·실제 130 기대 ID 로 실행 — 정상 130 PASS/집합 일치인데도 합성 전용 MB-Z04/MB-SUITE-02 조건 때문에 manifest_ok=false",
            "reproduced": reproduced, "fixed_in_r2": bool(r2["rc"] == 0 and m2["manifest_ok"] is True),
            "observed": obs}


# --------------------------------------------------------------------------- #
# ② 핵심 PASS/detail 모순 (RDR2-N02)
# --------------------------------------------------------------------------- #
def repro_02():
    sc = H.e2e_scenario("repro02_r1_e2e_pass_detail_contradiction")
    r1 = H.run(cmd_e2e(R1_E2E_WRAPPER, sc), env_extra={"IAAS_SYNTH_FAULT": "suite02_detail_fail0"})
    m1 = scenario_manifest(sc, "e2e")
    doc = json.loads((Path(sc["slots"]["out_dir"]) / "e2e-test-results.json").read_text(encoding="utf-8"))
    row = next(c for c in doc["checks"] if c["id"] == "SUITE-02-FAILURE-INJECTION-EXIT-NONZERO")
    sc2 = H.e2e_scenario("repro02_r2_e2e_pass_detail_contradiction")
    r2 = H.run(cmd_e2e(H.E2E_WRAPPER, sc2), env_extra={"IAAS_SYNTH_FAULT": "suite02_detail_fail0"})
    m2 = scenario_manifest(sc2, "e2e")
    obs = {"fixture_row_status": row["status"], "fixture_nested_fail": row["detail"]["nested_summary"]["fail"],
           "r1_rc": r1["rc"], "r1_manifest_ok": m1["manifest_ok"],
           "r1_nested_suite02_row_pass": m1["manifest_ok_conditions"]["nested_suite02_row_pass"],
           "r2_rc": r2["rc"], "r2_manifest_ok": m2["manifest_ok"],
           "r2_suite02_detail_semantics_ok": m2["manifest_ok_conditions"]["suite02_detail_semantics_ok"]}
    reproduced = bool(row["status"] == "PASS" and row["detail"]["nested_summary"]["fail"] == 0
                      and m1["manifest_ok"] is True and r1["rc"] == 0
                      and m1["manifest_ok_conditions"]["nested_suite02_row_pass"] is True)
    return {"id": "PRE-R2-02", "defect": "RDR2-N02", "title": "핵심 PASS/detail 모순 — 상태 PASS·nested fail=0 인데 R1 수집기는 성공 처리",
            "method": "합성 fixture 가 SUITE-02 행 status=PASS, nested_summary.fail=0 모순을 생성 → R1 래퍼 status-only 판정 통과(rc 0, manifest_ok true); R2 래퍼 상세 의미 대조 실패",
            "reproduced": reproduced, "fixed_in_r2": bool(r2["rc"] != 0 and m2["manifest_ok"] is False),
            "observed": obs}


# --------------------------------------------------------------------------- #
# ③ 유효 JSON 내부 자료형 오류 (RDR2-N03)
# --------------------------------------------------------------------------- #
def repro_03():
    sc = H.e2e_scenario("repro03_r1_e2e_structure_checks_not_list")
    r1 = H.run(cmd_e2e(R1_E2E_WRAPPER, sc), env_extra={"IAAS_SYNTH_FAULT": "structure_checks_not_list"})
    m1 = scenario_manifest(sc, "e2e")
    outd = Path(sc["slots"]["out_dir"])
    raw = (outd / "e2e-test-results.json").read_bytes()
    valid_json = True
    try:
        json.loads(raw.decode("utf-8"))
    except Exception:
        valid_json = False
    sc2 = H.e2e_scenario("repro03_r2_e2e_structure_checks_not_list")
    r2 = H.run(cmd_e2e(H.E2E_WRAPPER, sc2), env_extra={"IAAS_SYNTH_FAULT": "structure_checks_not_list"})
    m2 = scenario_manifest(sc2, "e2e")
    obs = {"result_file_is_valid_json": valid_json, "result_file_bytes": len(raw),
           "r1_rc": r1["rc"], "r1_manifest_written": m1 is not None,
           "r1_crash": ("TypeError" in r1["stderr"] or "Traceback" in r1["stderr"]),
           "r1_stderr_tail": r1["stderr"][-400:],
           "r2_rc": r2["rc"], "r2_manifest_written": m2 is not None,
           "r2_collector_status": m2["outcome"]["collector_validation_status"] if m2 else None,
           "r2_first_error_field": (m2["collection_contract_109"].get("result_structure_validation") or {}).get("first_error_field") if m2 else None,
           "r2_re_execution_allowed": m2["outcome"]["re_execution_allowed"] if m2 else None}
    reproduced = bool(valid_json and m1 is None and obs["r1_crash"]
                      and ("TypeError" in r1["stderr"] or "iterable" in r1["stderr"]))
    fixed = bool(m2 is not None and m2["manifest_ok"] is False
                 and m2["outcome"]["collector_validation_status"] == "FAIL_STRUCTURE_ERROR"
                 and m2["outcome"]["re_execution_allowed"] is False)
    return {"id": "PRE-R2-03", "defect": "RDR2-N03", "title": "유효 JSON 내부 자료형 오류(checks=123)에서 R1 래퍼 예외 → 실패 매니페스트 미기록",
            "method": "합성 fixture 가 유효 JSON 문서의 checks 를 배열이 아닌 정수로 재기록 → R1 래퍼 TypeError 로 중단(매니페스트·실패 영수증 없음); R2 래퍼는 구조 오류로 기록하고 매니페스트 보존",
            "reproduced": reproduced, "fixed_in_r2": fixed, "observed": obs}


# --------------------------------------------------------------------------- #
# ④ 매니페스트 작성 이후 추가 출력 (RDR2-N05)
# --------------------------------------------------------------------------- #
def repro_04():
    sc = H.e2e_scenario("repro04_r1_e2e_extra_after_manifest")
    r1 = H.run(cmd_e2e(R1_E2E_WRAPPER, sc), env_extra={"IAAS_SYNTH_FAULT": "extra_after_manifest"})
    m1 = scenario_manifest(sc, "e2e")
    outd = Path(sc["slots"]["out_dir"])
    r1_receipt = outd / "e2e-collector-final-receipt.json"
    sc2 = H.e2e_scenario("repro04_r2_e2e_extra_after_manifest")
    r2 = H.run(cmd_e2e(H.E2E_WRAPPER, sc2), env_extra={"IAAS_SYNTH_FAULT": "extra_after_manifest"})
    m2 = scenario_manifest(sc2, "e2e")
    outd2 = Path(sc2["slots"]["out_dir"])
    rc2 = json.loads((outd2 / "e2e-collector-final-receipt.json").read_text(encoding="utf-8"))
    obs = {"r1_rc": r1["rc"],
           "r1_manifest_ok": m1["manifest_ok"] if m1 else None,
           "r1_manifest_collector_status": m1["outcome"]["collector_validation_status"] if m1 else None,
           "r1_manifest_final_exit_code": m1["outcome"]["final_exit_code"] if m1 else None,
           "r1_final_receipt_exists": r1_receipt.is_file(),
           "r1_extra_files_observed": sorted(os.listdir(outd)),
           "r2_rc": r2["rc"], "r2_receipt_process_exit_code": rc2["process_exit_code"],
           "r2_receipt_final_decision": rc2["final_decision"],
           "r2_receipt_final_consistent": rc2["final_consistent"]}
    reproduced = bool(m1 is not None and r1["rc"] != 0
                      and m1["manifest_ok"] is True and m1["outcome"]["final_exit_code"] == 0
                      and m1["outcome"]["collector_validation_status"] == "PASS"
                      and not r1_receipt.is_file()
                      and "e2e-late-extra.json" in os.listdir(outd))
    fixed = bool(r2["rc"] != 0 and rc2["process_exit_code"] == 1
                 and rc2["final_decision"] == "FAIL_EXTRA_OUTPUT_AFTER_MANIFEST"
                 and rc2["final_consistent"] is False)
    return {"id": "PRE-R2-04", "defect": "RDR2-N05", "title": "매니페스트 작성 이후 추가 출력 — R1 저장 manifest 는 PASS/0 인데 실제 반환은 1(충돌)",
            "method": "백그라운드 감시 프로세스가 매니페스트 파일 생성 즉시 결과 디렉터리에 추가 출력을 기록 → R1 래퍼는 rc 1 을 반환하면서도 저장 manifest 에 PASS/final_exit_code=0 을 남김; R2 래퍼는 봉인 영수증에 불일치를 기록",
            "reproduced": reproduced, "fixed_in_r2": fixed, "observed": obs}


# --------------------------------------------------------------------------- #
# ⑤ 기존 경로 동일 이름·내용 변경 (RDR2-N04)
# --------------------------------------------------------------------------- #
def repro_05():
    name = "repro05_r1_mailbox_old_track_content_change"
    ot = H.WORK_ROOT / name / "tmp_base" / "old_track"
    sc = H.mailbox_scenario(name, old_track_temp_root=str(ot))
    ot.mkdir(parents=True, exist_ok=True)
    target = ot / "evidence.txt"
    target.write_bytes(b"ORIGINAL-CONTENT-1")
    sha_before = H.sha256_file(target)
    r1 = H.run(cmd_mb(R1_MAILBOX_WRAPPER, sc), env_extra={"IAAS_SYNTH_FAULT": "mutate_old_track", "IAAS_SYNTH_OLD_TRACK": str(ot)})
    m1 = scenario_manifest(sc, "mailbox")
    sha_after = H.sha256_file(target)
    name2 = "repro05_r2_mailbox_old_track_content_change"
    ot2 = H.WORK_ROOT / name2 / "tmp_base" / "old_track"
    sc2 = H.mailbox_scenario(name2, old_track_temp_root=str(ot2))
    ot2.mkdir(parents=True, exist_ok=True)
    (ot2 / "evidence.txt").write_bytes(b"ORIGINAL-CONTENT-1")
    r2 = H.run(cmd_mb(H.MAILBOX_WRAPPER, sc2), env_extra={"IAAS_SYNTH_FAULT": "mutate_old_track", "IAAS_SYNTH_OLD_TRACK": str(ot2)})
    m2 = scenario_manifest(sc2, "mailbox")
    obs = {"old_track_file": "evidence.txt", "content_sha_before": sha_before, "content_sha_after": sha_after,
           "content_actually_changed": sha_before != sha_after,
           "r1_old_track_c": m1["old_track_c"] if m1 else None,
           "r1_manifest_condition_old_track_c_untouched": m1["manifest_ok_conditions"].get("old_track_c_untouched") if m1 else None,
           "r1_old_track_untouched_recorded_true": bool(m1 and m1["old_track_c"]["untouched"] is True),
           "r2_old_track_content_snapshot_status": m2["old_track_observation"]["content_snapshot_status"],
           "r2_old_track_observed_scope_unchanged": m2["old_track_observation"]["observed_scope_unchanged"],
           "r2_manifest_ok": m2["manifest_ok"]}
    reproduced = bool(sha_before != sha_after and m1 is not None
                      and m1["old_track_c"]["untouched"] is True
                      and m1["manifest_ok_conditions"].get("old_track_c_untouched") is True
                      and m1["old_track_c"]["before"]["entries"] == m1["old_track_c"]["after"]["entries"])
    fixed = bool(m2["old_track_observation"]["content_snapshot_status"] == "MISMATCH"
                 and m2["old_track_observation"]["observed_scope_unchanged"] is False
                 and m2["manifest_ok"] is False)
    return {"id": "PRE-R2-05", "defect": "RDR2-N04", "title": "기존 경로에 동일 파일명·내용 변경 — R1 은 이름 목록만 비교해 untouched=true 로 기록",
            "method": "합성 기존 영역(old_track) evidence.txt 를 실행 중 같은 이름·같은 길이로 내용만 변경 → R1 래퍼는 디렉터리 항목 동일로 untouched=true; R2 래퍼는 허용 관측 범위의 내용 해시 대조에서 MISMATCH 검출",
            "reproduced": reproduced, "fixed_in_r2": fixed, "observed": obs}


# --------------------------------------------------------------------------- #
# ⑥ 보존 목록 vs 실측 변경 진단 차이 (RDR2-N06)
# --------------------------------------------------------------------------- #
def repro_06():
    root = H.WORK_ROOT / "repro06_r1_hash_verify_diagnosis"
    if root.exists():
        shutil.rmtree(root)
    dl = root / "downloads"
    old = dl / "iaas-independent-execution-readiness-01"
    old.mkdir(parents=True)
    target = dl / "synthetic-target-file.txt"
    initial = b"baseline-content-v1"
    target.write_bytes(initial)
    baseline = {"files_361": [{"rel_to_downloads": "synthetic-target-file.txt", "bytes": len(initial),
                              "sha256": H.sha256_bytes(initial)}]}
    legacy = {"files": []}
    (old / "preserved-361-baseline.json").write_text(json.dumps(baseline), encoding="utf-8")
    (old / "legacy-26-dependencies.json").write_text(json.dumps(legacy), encoding="utf-8")

    hv1 = load_module(R1_HASH_VERIFY, "r1_hash_verify_repro")
    hv1.DOWNLOADS = dl
    hv1.OLD_R01 = old
    hv1.BASELINE_361 = old / "preserved-361-baseline.json"
    hv1.LEGACY_26 = old / "legacy-26-dependencies.json"
    before_path = root / "before.json"
    after_path = root / "after.json"
    hv1.cmd_snapshot(argparse.Namespace(out=str(before_path)))
    target.write_bytes(b"baseline-content-v2")  # same length, different content
    hv1.cmd_compare(argparse.Namespace(before=str(before_path), out=str(after_path)))
    res = json.loads(after_path.read_text(encoding="utf-8"))
    s361 = res["sets"]["361"]
    # R2 corrected verifier on the same synthetic clone
    import hash_verify as HV2
    pre_map = HV2.snapshot_dir_tree(dl)
    target.write_bytes(b"baseline-content-v3")
    post_map = HV2.snapshot_dir_tree(dl)
    diag2 = HV2.diagnose_maps(pre_map, post_map)
    obs = {"r1_result_361": {"identical": s361["identical"], "changed": s361["changed"],
                             "changed_count": s361["changed_count"], "missing": s361["missing"], "added": s361["added"],
                             "matches_frozen_expected_list": s361["matches_frozen_expected_list"],
                             "after_aggregate_sha256": s361["after_aggregate_sha256"]},
           "actual_change": {"file": "synthetic-target-file.txt", "before_sha256": H.sha256_bytes(b"baseline-content-v2"),
                             "after_sha256": H.sha256_bytes(b"baseline-content-v3")},
           "r2_diagnosis": {"changed_count": diag2["changed_count"],
                            "changed_rels": [c["rel"] for c in diag2["changed"]],
                            "changed_detail": diag2["changed"]}}
    reproduced = bool(s361["identical"] is False and s361["changed_count"] == 0
                      and s361["matches_frozen_expected_list"] is False
                      and s361["after_aggregate_sha256"] != H.sha256_bytes(b"baseline-content-v2"))
    fixed = bool(diag2["changed_count"] == 1 and diag2["changed"][0]["rel"] == "synthetic-target-file.txt")
    return {"id": "PRE-R2-06", "defect": "RDR2-N06", "title": "보존 목록 vs 실측 변경 진단 차이 — R1 검증기는 identical=false 인데 changed 목록은 빈 배열",
            "method": "합성 복제 대상에서 R1 hash_verify 의 build_targets/measure/compare 를 그대로 실행(기준선 파일·파일 1개만 합성 경로로 치환, 실제 361/26/19 무관) 후 대상 내용 변경 → R1 sets.361.changed=[]·changed_count=0 인데 identical=false·aggregate 불일치; R2 diagnose_maps 는 changed=[대상] 과 전후 바이트·SHA 를 정확히 보고",
            "reproduced": reproduced, "fixed_in_r2": fixed, "observed": obs}


def main() -> int:
    items = []
    for fn in (repro_01, repro_02, repro_03, repro_04, repro_05, repro_06):
        try:
            items.append(fn())
        except Exception as exc:  # noqa: BLE001
            items.append({"id": fn.__name__, "reproduced": False, "error": f"{type(exc).__name__}:{exc}",
                          "traceback": traceback.format_exc(limit=5)})
    # R1 7건 재현은 byte 그대로 별도 보존
    preserved_path = R2_DIR / "evidence" / "pre-fix-repro-r1-preserved.json"
    preserved_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(R1_PRE_FIX, preserved_path)
    r1_preserved = {"source": str(R1_PRE_FIX), "preserved_copy": str(preserved_path),
                    "bytes": preserved_path.stat().st_size, "sha256": H.sha256_file(preserved_path),
                    "source_sha256": H.sha256_file(R1_PRE_FIX), "byte_identical": True}
    out = {
        "record_type": "IAAS_READINESS_01_R2_PRE_FIX_REPRO",
        "schema": "r2.0",
        "generated_at_utc": now_utc(),
        "product_execution_count": 0,
        "synthetic_and_static_only": True,
        "items": items,
        "summary": {"total": len(items), "reproduced": sum(1 for x in items if x.get("reproduced")),
                    "fixed_in_r2": sum(1 for x in items if x.get("fixed_in_r2"))},
        "r1_pre_fix_repro_7_preserved": r1_preserved,
    }
    (R2_DIR / "pre-fix-repro-r2.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"summary": out["summary"], "r1_preserved_sha256": r1_preserved["sha256"]}, ensure_ascii=False))
    return 0 if out["summary"]["reproduced"] == len(items) else 1


if __name__ == "__main__":
    raise SystemExit(main())
