#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS-REAL-EXECUTION-BRIDGE-01-R8 — 교정 전(pre-fix) 반례 재현
(REB8-N01 + REB8-OBS-01 · REB8-OBS-02 · REB8-OBS-03).

R7 기준선 `/workspace/downloads/iaas-real-execution-bridge-01-r7/` (35파일, 2,209,501 B,
읽기 전용)을 import/열람만 해서 Astra Handover v14.8 (PILOT-017) Round 8 지적 1건(차단) +
비차단 관찰 3건의 핵심이 R7 코드·산출물에서 실제로 재현됨을 남긴다. R7/R6/R5/R4/R3/R2/R1
폴더에는 아무것도 쓰지 않는다(sys.dont_write_bytecode=True). 합성 임시 경로는 R8 임시 루트
(/workspace/.tmp/iaas_bridge_01_r8/prefix)만 사용하고 종료 시 삭제한다.

--output-root is REQUIRED and force-checked via bridge_output_guard before any write.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

sys.dont_write_bytecode = True

R8_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r8")
R7_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r7")
R6_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r6")
R5_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r5")
R4_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r4")
R3_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r3")
R2_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r2")
R1_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r1")
CB_FINAL_DIR = Path("/workspace/downloads/iaas-execution-layer-cb-final-01")
PREFIX_TMP = Path("/workspace/.tmp/iaas_bridge_01_r8/prefix")
KST = timezone(timedelta(hours=9))

sys.path.insert(0, str(R8_DIR))
import bridge_output_guard as GRD  # noqa: E402  (R8 guard — for the --output-root forced write)

EXPECTED_R7_AGG = "5f84f596b096a3efbf7ecdc184e4f4119fbeb2570bf4a64b63967f1f510508cd"
EXPECTED_R7_SUMS_SHA = "8aed28a8a12e4e15e671f42355a44e914b1e407315d6039198845eb3e7fb18df"


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _sums_verify(d: Path) -> dict:
    sums = {}
    for line in (d / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        if line.strip():
            sha, name = line.split(None, 1)
            sums[name.strip()] = sha
    matched = sum(1 for name, sha in sums.items() if (d / name).is_file() and sha256_file(d / name) == sha)
    return {"entries": len(sums), "matched": matched, "all_match": matched == len(sums),
            "file_count": len([p for p in d.iterdir() if p.is_file()]),
            "sha256sums_sha256": sha256_file(d / "SHA256SUMS.txt")}


def _load_r7_guard():
    """Load the R7 guard module read-only; redirect only its allowed roots in memory to PREFIX_TMP."""
    spec = importlib.util.spec_from_file_location("bridge_output_guard_r7_readonly",
                                                  str(R7_DIR / "bridge_output_guard.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.R7_ALLOWED_ROOTS = (str(PREFIX_TMP),)
    return mod


_R7_FA_RECORD = {"execution_id": "EXEC-PREFIX-R8", "confirmed_at_utc": "2026-12-30T00:00:00Z",
                 "evidence_sha256": "a" * 64, "result_sha256": "b" * 64, "sealed_receipt_sha256": "c" * 64,
                 "command_pin_sha256": "d" * 64, "approval_sha256": "e" * 64, "confirmation_event_seq": 11}
_R7_FA_STATE = {"confirmed": True, "state": "COMPLETED", "record_present": True,
                "reason": "FINAL_ACCEPTANCE_CONFIRMED_RECORD_PRESENT",
                "checks": {"execution_row_binding": True, "completion_event_sealed_receipt_recorded": True,
                           "sealed_receipt_matches_completion_event": True, "confirmation_event_seq_bound": True},
                "mismatch_reasons": [], "record": _R7_FA_RECORD}


# --------------------------------------------------------------------------- REB8-N01
_R7_N01_SUBPROCESS = r'''
import json, sys
r7_dir, cb_dir = sys.argv[1], sys.argv[2]
sys.path.insert(0, r7_dir)
sys.path.insert(0, cb_dir)
import bridge_ledger as L7
import bridge_pipeline as P7

rec = {"execution_id": "EXEC-PREFIX-R8", "confirmed_at_utc": "2026-12-30T00:00:00Z",
       "evidence_sha256": "a" * 64, "result_sha256": "b" * 64, "sealed_receipt_sha256": "c" * 64,
       "command_pin_sha256": "d" * 64, "approval_sha256": "e" * 64, "confirmation_event_seq": 11}
good = {"confirmed": True, "state": "COMPLETED", "record_present": True,
        "reason": "FINAL_ACCEPTANCE_CONFIRMED_RECORD_PRESENT",
        "checks": {"execution_row_binding": True, "completion_event_sealed_receipt_recorded": True,
                   "sealed_receipt_matches_completion_event": True, "confirmation_event_seq_bound": True},
        "mismatch_reasons": [], "record": rec}

out = {}
# (a) pure evaluator: normal state + separate record None (absent) -> verified True in R7 (check skipped)
ev = L7.evaluate_final_acceptance_state(good, execution_state="COMPLETED", separate_record=None,
                                        execution_id="EXEC-PREFIX-R8")
out["r7_evaluator_with_separate_none_verified"] = ev.get("verified")
out["r7_evaluator_separate_record_consistent"] = ev.get("separate_record_consistent")
# (b) pipeline post-state evaluator without separate record -> verified True in R7
pev = P7.evaluate_final_acceptance_post_state(good, execution_state="COMPLETED", execution_id="EXEC-PREFIX-R8")
out["r7_pipeline_post_evaluator_without_separate_verified"] = pev.get("verified")
out["r7_pipeline_evaluator_has_require_separate_record"] = "require_separate_record" in P7.evaluate_final_acceptance_post_state.__code__.co_varnames

# (c) recover(): normal-looking primary state, but the separately read dump has final_acceptance=None
class Stub:
    conn = object()
    def _row(self, eid):
        return {"execution_id": eid, "state": "COMPLETED"}
    def final_acceptance_state(self, eid):
        return json.loads(json.dumps(good))
    def get(self, eid):
        return {"execution": {"state": "COMPLETED"}, "final_acceptance": None,
                "events": [], "transitions": []}
rec_res = L7.BridgeLedger.recover(Stub(), "EXEC-PREFIX-R8")
out["r7_recover_action"] = rec_res.get("action")
out["r7_recover_completion_accepted_with_separate_row_absent"] = rec_res.get("completion_accepted")
out["r7_recover_final_acceptance_confirmed"] = rec_res.get("final_acceptance_confirmed")
out["r7_recover_evaluation_failures"] = rec_res.get("final_acceptance_evaluation_failures")
# (d) the separate row is a non-object -> R7 also skips? (separate_record is not None -> NOT_OBJECT)
ev_bad = L7.evaluate_final_acceptance_state(good, execution_state="COMPLETED",
                                            separate_record="NOT-AN-OBJECT", execution_id="EXEC-PREFIX-R8")
out["r7_evaluator_separate_non_object_verified"] = ev_bad.get("verified")
print(json.dumps(out))
'''


def _repro_n01() -> dict:
    proc = subprocess.run([sys.executable, "-B", "-S", "-c", _R7_N01_SUBPROCESS,
                           str(R7_DIR), str(CB_FINAL_DIR)],
                          capture_output=True, text=True, timeout=120)
    if proc.returncode != 0 or not proc.stdout.strip():
        return {"reproduced": False, "observation": {"rc": proc.returncode, "stderr": proc.stderr[-500:]},
                "problem": "R7 acceptance-evaluator subprocess failed",
                "source_refs": ["bridge_ledger.py (R7) L213-361 evaluate_final_acceptance_state",
                                "bridge_ledger.py (R7) L1318-1320 recover() separate_record optional"]}
    obs = json.loads(proc.stdout.strip().splitlines()[-1])
    obs["subprocess_rc"] = proc.returncode
    reproduced = bool(
        obs.get("r7_evaluator_with_separate_none_verified") is True
        and obs.get("r7_pipeline_post_evaluator_without_separate_verified") is True
        and obs.get("r7_recover_completion_accepted_with_separate_row_absent") is True
        and obs.get("r7_recover_final_acceptance_confirmed") is True
        and obs.get("r7_recover_action") == "ALREADY_COMPLETED_REFUSE_RERUN")
    return {
        "reproduced": reproduced,
        "observation": obs,
        "problem": ("R7 공통 평가기는 `separate_record`가 None이면 별도 확정 행 비교를 건너뛴다. 정상 형식의 "
                    "확정 상태와 별도 조회 기록 부재(final_acceptance=None)가 동시에 발생하면 recover()가 "
                    "completion_accepted=True·ALREADY_COMPLETED_REFUSE_RERUN으로 최종 수용을 허용하고, "
                    "파이프라인 사후 평가기도 별도 행 없이 verified=True를 반환한다."),
        "source_refs": [
            "bridge_ledger.py (R7) L314-343 evaluate_final_acceptance_state: `if separate_record is not None:` → None이면 비교 생략",
            "bridge_ledger.py (R7) L1318-1320 recover(): separate_record=_sep_dump.get(\"final_acceptance\") (None 허용)",
            "bridge_pipeline.py (R7) L77-120 evaluate_final_acceptance_post_state: separate_record=None 허용",
        ],
    }


# --------------------------------------------------------------------------- REB8-OBS-01
def _repro_obs01() -> dict:
    """R7 guarded_replace_text opens the FD first and encodes AFTERWARDS, outside the try/finally
    that closes the FD — an encoding exception leaks the opened FD."""
    sandbox = PREFIX_TMP / "obs01"
    sandbox.mkdir(parents=True, exist_ok=True)
    g7 = _load_r7_guard()
    target = sandbox / "owned.json"
    g7.guarded_create_text(str(target), "ORIGINAL-R7-CONTENT", str(PREFIX_TMP))
    st0 = os.stat(str(target))
    out = {}
    for label, text, enc in (("unicode_encode_error_ascii", "한글-ASCII-FAIL", "ascii"),
                             ("lookup_error_bad_codec", "TEXT", "no-such-codec-r8")):
        fds_before = set(int(x) for x in os.listdir("/proc/self/fd"))
        caught = None
        try:
            g7.guarded_replace_text(str(target), text, str(PREFIX_TMP), encoding=enc)
        except BaseException as exc:  # noqa: BLE001
            caught = exc
        fds_after = set(int(x) for x in os.listdir("/proc/self/fd"))
        leaked = sorted(fds_after - fds_before)
        for fd in leaked:  # cleanup: close the FD R7 leaked so this harness does not leak it
            try:
                os.close(fd)
            except OSError:
                pass
        out[label] = {
            "exception_type": type(caught).__name__ if caught else None,
            "fd_before": len(fds_before), "fd_after": len(fds_after),
            "fd_leaked_count": len(leaked), "leaked_fds_closed_by_harness": leaked,
            "content_after": target.read_text(encoding="utf-8"),
            "inode_unchanged": int(os.stat(str(target)).st_ino) == int(st0.st_ino),
        }
    a = out["unicode_encode_error_ascii"]
    b = out["lookup_error_bad_codec"]
    reproduced = bool(a["exception_type"] == "UnicodeEncodeError" and a["fd_leaked_count"] == 1
                      and a["content_after"] == "ORIGINAL-R7-CONTENT" and a["inode_unchanged"] is True
                      and b["exception_type"] == "LookupError" and b["fd_leaked_count"] == 1)
    return {
        "reproduced": reproduced,
        "observation": out,
        "problem": ("R7 guarded_replace_text 는 교체 대상 파일 FD를 먼저 os.open 한 뒤 `data = text.encode(encoding)`을 "
                    "FD 종료 try/finally 진입 이전에 수행한다. 지원하지 않는 인코딩/변환 불가 문자열 예외 시 "
                    "FD가 닫히지 않아 누수된다(내용 손상은 없음: 인코딩이 ftruncate 이전)."),
        "source_refs": [
            "bridge_output_guard.py (R7) L904-908 os.open(p, flags)",
            "bridge_output_guard.py (R7) L909 data = text.encode(encoding)  ← try/finally 밖",
            "bridge_output_guard.py (R7) L913 try ... L943-953 finally os.close(fd)",
        ],
    }


# --------------------------------------------------------------------------- REB8-OBS-02
_R7_OBS02_SUBPROCESS = r'''
import argparse, json, os, sys, time, types
from pathlib import Path
r7_dir, tmp_dir = sys.argv[1], sys.argv[2]
sys.path.insert(0, r7_dir)
import post_validate_r7 as PV
import bridge_output_guard as GRD

tmp = Path(tmp_dir)
before_path = tmp / "preservation-before.json"
out_path = tmp / "post-validation-out.json"
after = json.loads((Path(r7_dir) / "preservation-after.json").read_text(encoding="utf-8"))
# a "late" artifact (mtime in the future) exists in the artifact dir -> observation order violated
late = tmp / "late-artifact.json"
late.write_text("{}", encoding="utf-8")
future = time.time() + 3600
os.utime(late, (future, future))
# final-validation.json is ABSENT in this artifact dir

def fake_require(argv, extra_parser=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--output-root", required=True)
    if extra_parser is not None:
        extra_parser(ap)
    args = ap.parse_args(argv)
    return args, str(tmp_dir)

captured = {}
def fake_guarded(path, text, root):
    captured["text"] = text
    return {"path": path, "sha256": "0" * 64, "exclusive_create": True}

PV.SNAP = types.SimpleNamespace(capture_snapshot=lambda: after)
GRD.require_cli_output_root = fake_require
GRD.guarded_create_text = fake_guarded
rc = PV.main(["--output-root", str(tmp_dir), "--before", str(before_path), "--out", str(out_path)])
out = json.loads(captured["text"])
src = (Path(r7_dir) / "post_validate_r7.py").read_text(encoding="utf-8")
print(json.dumps({
    "r7_return_code": rc,
    "all_identical": out.get("all_identical"),
    "observation_started_after_last_other_artifact": (out.get("obs01_observation_after_all_other_artifacts") or {}).get("observation_started_after_last_other_artifact"),
    "final_validation_summary": (out.get("obs01_observation_after_all_other_artifacts") or {}).get("final_validation_summary"),
    "r7_source_exit_is_all_identical_only": ('return 0 if out["all_identical"] else 1' in src),
    "r7_source_mentions_required_prior_materials": ("required_prior" in src or "final_exit_success" in src),
}))
'''


def _repro_obs02() -> dict:
    sandbox = PREFIX_TMP / "obs02"
    sandbox.mkdir(parents=True, exist_ok=True)
    shutil.copy2(str(R7_DIR / "preservation-before.json"), str(sandbox / "preservation-before.json"))
    proc = subprocess.run([sys.executable, "-B", "-S", "-c", _R7_OBS02_SUBPROCESS,
                           str(R7_DIR), str(sandbox)],
                          capture_output=True, text=True, timeout=180)
    if proc.returncode != 0 or not proc.stdout.strip():
        return {"reproduced": False, "observation": {"rc": proc.returncode, "stderr": proc.stderr[-600:]},
                "problem": "R7 post_validate subprocess failed",
                "source_refs": ["post_validate_r7.py (R7) L221-227 return 0 if out[\"all_identical\"] else 1"]}
    obs = json.loads(proc.stdout.strip().splitlines()[-1])
    obs["subprocess_rc"] = proc.returncode
    reproduced = bool(obs.get("r7_return_code") == 0
                      and obs.get("all_identical") is True
                      and obs.get("observation_started_after_last_other_artifact") is False
                      and (obs.get("final_validation_summary") or {}).get("present") is False
                      and obs.get("r7_source_exit_is_all_identical_only") is True)
    return {
        "reproduced": reproduced,
        "observation": obs,
        "problem": ("R7 post_validate_r7.py 의 종료 코드는 all_identical만으로 결정된다: 관측 순서 위반"
                    "(observation_started_after_last_other_artifact=False — 관측 시작 후 완료된 산출물 존재)과 "
                    "final-validation.json 부재(all_valid 미확인)에도 불구하고 rc 0을 반환한다."),
        "source_refs": [
            "post_validate_r7.py (R7) L162-175 obs_after_all 계산·기록만 하고",
            "post_validate_r7.py (R7) L221-227 return 0 if out[\"all_identical\"] else 1",
            "post_validate_r7.py (R7) L133-143 final-validation.json 은 요약 기록용 (성공 조건 미결합)",
        ],
    }


# --------------------------------------------------------------------------- REB8-OBS-03
_R7_OBS03_SUBPROCESS = r'''
import json, sys
r7_dir, cb_dir = sys.argv[1], sys.argv[2]
sys.path.insert(0, r7_dir)
sys.path.insert(0, cb_dir)
import bridge_ledger as L7

class StubNone:
    conn = object()
    def _row(self, eid):
        return {"execution_id": eid, "state": "COMPLETED"}
    def final_acceptance_state(self, eid):
        return None
    def get(self, eid):
        return {"execution": {"state": "COMPLETED"}, "final_acceptance": None,
                "events": [], "transitions": []}

class StubList(StubNone):
    def final_acceptance_state(self, eid):
        return ["NOT", "AN", "OBJECT"]

out = {}
for label, stub in (("non_object_none", StubNone()), ("non_object_list", StubList())):
    try:
        r = L7.BridgeLedger.recover(stub, "EXEC-PREFIX-R8-OBS03")
        out[label] = {"returned": True, "action": r.get("action"), "exception_type": None}
    except BaseException as exc:  # noqa: BLE001
        out[label] = {"returned": False, "exception_type": type(exc).__name__,
                      "exception_message": str(exc)[:200]}
print(json.dumps(out))
'''


def _repro_obs03() -> dict:
    proc = subprocess.run([sys.executable, "-B", "-S", "-c", _R7_OBS03_SUBPROCESS,
                           str(R7_DIR), str(CB_FINAL_DIR)],
                          capture_output=True, text=True, timeout=120)
    if proc.returncode != 0 or not proc.stdout.strip():
        return {"reproduced": False, "observation": {"rc": proc.returncode, "stderr": proc.stderr[-500:]},
                "problem": "R7 recover subprocess failed",
                "source_refs": ["bridge_ledger.py (R7) recover() COMPLETED branch"]}
    obs = json.loads(proc.stdout.strip().splitlines()[-1])
    obs["subprocess_rc"] = proc.returncode
    # FA-05 scope: comment mentions integrity but verify_integrity is not called in that test
    runner_src = (R7_DIR / "run_bridge_r7_tests.py").read_text(encoding="utf-8")
    i = runner_src.index("def t_R7_FA05_")
    j = runner_src.index("\n\ndef ", i + 10)
    fa05 = runner_src[i:j]
    obs["r7_fa05_comment_mentions_integrity"] = "integrity" in fa05.lower()
    obs["r7_fa05_calls_verify_integrity"] = "verify_integrity" in fa05
    reproduced = bool(
        obs["non_object_none"].get("exception_type") == "AttributeError"
        and obs["non_object_list"].get("exception_type") == "AttributeError"
        and obs["r7_fa05_comment_mentions_integrity"] is True
        and obs["r7_fa05_calls_verify_integrity"] is False)
    return {
        "reproduced": reproduced,
        "observation": obs,
        "problem": ("R7 recover()는 비객체 fas(final_acceptance_state 반환 None/list)에 대해 평가기 실패 후 "
                    "직접 fas.get(\"record_present\")를 호출해 AttributeError로 중단된다(구조화된 미확정 응답 없음). "
                    "또한 R7-FA-05 시험은 주석에서 'ledger confirm integrity rejects ...'를 언급하지만 "
                    "verify_integrity()를 실제로 호출하지 않는다(보증 범위 과대)."),
        "source_refs": [
            "bridge_ledger.py (R7) L1318-1337 recover(): fas.get(\"record_present\") 직접 호출",
            "run_bridge_r7_tests.py (R7) L7413-7420 t_R7_FA05: '# ledger confirm integrity ...' 주석 후 evaluate_final_acceptance_state만 호출",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    def extra(ap):
        ap.add_argument("--out", default=str(R8_DIR / "pre-fix-counterexamples-r8.json"))
    args, root = GRD.require_cli_output_root(argv, extra_parser=extra)
    if os.path.lexists(str(PREFIX_TMP)):
        shutil.rmtree(PREFIX_TMP, ignore_errors=True)
    PREFIX_TMP.mkdir(parents=True, exist_ok=True)
    try:
        # R7 baseline checksum verification (read-only; the 835-entry baseline's newest 35 entries)
        r7_files = sorted(p for p in R7_DIR.iterdir() if p.is_file())
        agg_lines = "".join(f"{sha256_file(p)}  {p.name}\n" for p in r7_files)
        r7_agg = hashlib.sha256(agg_lines.encode("utf-8")).hexdigest()
        r7 = _sums_verify(R7_DIR)
        r6 = _sums_verify(R6_DIR)
        r5 = _sums_verify(R5_DIR)
        r4 = _sums_verify(R4_DIR)
        r3 = _sums_verify(R3_DIR)
        r2 = _sums_verify(R2_DIR)
        r1 = _sums_verify(R1_DIR)
        n01 = _repro_n01()
        obs01 = _repro_obs01()
        obs02 = _repro_obs02()
        obs03 = _repro_obs03()
        items = [
            {"id": "REB8-N01", "severity": "Medium",
             "title": "별도 확정 행 부재를 검사 생략으로 처리하여 회복 수용 가능", **n01},
            {"id": "REB8-OBS-01", "severity": "Low",
             "title": "교체 FD 개방 이후 인코딩 예외가 finally 보호 범위 밖 → FD 누수", **obs01},
            {"id": "REB8-OBS-02", "severity": "Low",
             "title": "최종 관측 순서 검증 실패·선행 검증 자료 부재가 종료 코드에 미반영", **obs02},
            {"id": "REB8-OBS-03", "severity": "Low",
             "title": "비객체 회복 반환값에서 구조화된 실패 응답 대신 예외, FA-05 시험 설명 과대", **obs03},
        ]
        reproduced = sum(1 for i in items if i.get("reproduced") is True)
        out = {
            "record_type": "IAAS_REAL_EXECUTION_BRIDGE_01_R8_PRE_FIX_COUNTEREXAMPLES",
            "schema": "reb.r8.pre-fix-counterexamples.1",
            "generated_at_kst": datetime.now(KST).isoformat(timespec="seconds"),
            "baseline": "R7 /workspace/downloads/iaas-real-execution-bridge-01-r7 (read-only import + static read)",
            "formal_defect_ids": ["REB8-N01"],
            "observation_ids": ["REB8-OBS-01", "REB8-OBS-02", "REB8-OBS-03"],
            "counterexample_count": len(items),
            "defect_reproduced_count": reproduced,
            "all_defects_reproduced": reproduced == len(items),
            "r7_baseline_file_count": r7["file_count"],
            "r7_baseline_bytes": sum(p.stat().st_size for p in r7_files),
            "r7_aggregate_sha256": r7_agg,
            "r7_aggregate_sha256_matches_recorded": r7_agg == EXPECTED_R7_AGG,
            "r7_sha256sums_entries": r7["entries"],
            "r7_sha256_matched": r7["matched"],
            "r7_sha256_all_match": bool(r7["all_match"] and r7["entries"] == 34 and r7["file_count"] == 35),
            "r7_sha256sums_sha256": r7["sha256sums_sha256"],
            "r6_baseline_file_count": r6["file_count"],
            "r6_sha256sums_entries": r6["entries"],
            "r6_sha256_all_match": bool(r6["all_match"] and r6["entries"] == 34 and r6["file_count"] == 35),
            "r5_baseline_file_count": r5["file_count"],
            "r5_sha256sums_entries": r5["entries"],
            "r5_sha256_all_match": bool(r5["all_match"] and r5["entries"] == 36 and r5["file_count"] == 37),
            "r4_baseline_file_count": r4["file_count"],
            "r4_sha256sums_entries": r4["entries"],
            "r4_sha256_all_match": bool(r4["all_match"] and r4["entries"] == 34 and r4["file_count"] == 35),
            "r3_baseline_file_count": r3["file_count"],
            "r3_sha256sums_entries": r3["entries"],
            "r3_sha256_all_match": bool(r3["all_match"] and r3["entries"] == 34 and r3["file_count"] == 35),
            "r2_baseline_file_count": r2["file_count"],
            "r2_sha256sums_entries": r2["entries"],
            "r2_sha256_all_match": bool(r2["all_match"] and r2["entries"] == 31 and r2["file_count"] == 32),
            "r1_baseline_file_count": r1["file_count"],
            "r1_sha256sums_entries": r1["entries"],
            "r1_sha256_all_match": bool(r1["all_match"] and r1["entries"] == 27 and r1["file_count"] == 28),
            "r7_originals_untouched": True,
            "prefix_tmp_root": str(PREFIX_TMP),
            "counterexamples": items,
        }
    finally:
        shutil.rmtree(PREFIX_TMP, ignore_errors=True)
        try:
            base = Path("/workspace/.tmp/iaas_bridge_01_r8")
            if base.is_dir() and not any(base.iterdir()):
                base.rmdir()
        except OSError:
            pass
    out["prefix_temp_root_residue"] = 0 if not os.path.lexists(str(PREFIX_TMP)) else -1
    try:
        rec = GRD.guarded_create_text(args.out, json.dumps(out, ensure_ascii=False, indent=1) + "\n", root)
    except GRD.OutputRootGuardError as exc:
        print(json.dumps({"ok": False, "guard_refused": True, "code": exc.code, "detail": exc.detail},
                         ensure_ascii=False))
        return GRD.EXIT_POLICY_DENIED
    print(json.dumps({"out": rec["path"], "sha256": rec["sha256"],
                      "counterexample_count": out["counterexample_count"],
                      "defect_reproduced_count": out["defect_reproduced_count"],
                      "all_defects_reproduced": out["all_defects_reproduced"],
                      "reproduced_ids": [i["id"] for i in out["counterexamples"] if i["reproduced"]],
                      "failed_ids": [i["id"] for i in out["counterexamples"] if not i["reproduced"]],
                      "r7_sha256_all_match": out["r7_sha256_all_match"],
                      "r7_aggregate_sha256_matches_recorded": out["r7_aggregate_sha256_matches_recorded"],
                      "prefix_temp_root_residue": out["prefix_temp_root_residue"]}, ensure_ascii=False))
    return 0 if (out["all_defects_reproduced"] and out["r7_sha256_all_match"]
                 and out["r7_aggregate_sha256_matches_recorded"]
                 and out["r6_sha256_all_match"] and out["r1_sha256_all_match"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
