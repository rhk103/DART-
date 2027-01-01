#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS-REAL-EXECUTION-BRIDGE-01-R7 — 교정 전(pre-fix) 반례 재현
(REB7-N01 · REB7-N02 · REB7-N03 + REB7-OBS-01 · REB7-OBS-02).

R6 기준선 `/workspace/downloads/iaas-real-execution-bridge-01-r6/` (35파일, 2,059,765 B,
읽기 전용)을 import/열람만 해서 Astra Handover v14.6 (PILOT-016) Round 7 지적 3건(+비차단
관찰 2건)의 핵심이 R6 코드·산출물에서 실제로 재현됨을 남긴다. R6/R5/R4/R3/R2/R1 폴더에는
아무것도 쓰지 않는다(sys.dont_write_bytecode=True). 합성 임시 경로는 R7 임시 루트
(/workspace/.tmp/iaas_bridge_01_r7/prefix)만 사용하고 종료 시 삭제한다.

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

R7_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r7")
R6_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r6")
R5_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r5")
R4_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r4")
R3_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r3")
R2_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r2")
R1_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r1")
CB_FINAL_DIR = Path("/workspace/downloads/iaas-execution-layer-cb-final-01")
PREFIX_TMP = Path("/workspace/.tmp/iaas_bridge_01_r7/prefix")
KST = timezone(timedelta(hours=9))

sys.path.insert(0, str(R7_DIR))
import bridge_output_guard as GRD  # noqa: E402  (R7 guard — for the --output-root forced write)

EXPECTED_R6_SUMS_SHA = hashlib.sha256((R6_DIR / "SHA256SUMS.txt").read_bytes()).hexdigest()
EXPECTED_R6_AGG = "0e4c8e7f21b54f405eb7ee443465c49472fb60c38bcffb4d6a35693a35debc4c"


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


def _load_r6_guard():
    """Load the R6 guard module read-only; redirect only its allowed roots in memory to PREFIX_TMP."""
    spec = importlib.util.spec_from_file_location("bridge_output_guard_r6_readonly",
                                                  str(R6_DIR / "bridge_output_guard.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.R6_ALLOWED_ROOTS = (str(PREFIX_TMP),)
    return mod


# --------------------------------------------------------------------------- REB7-N01
def _repro_n01() -> dict:
    """R6: the active work unit is NOT pinned inside the guard — the caller-supplied work_unit_id
    argument decides creation/replace authority, and there is no internal anchor at all."""
    sandbox = PREFIX_TMP / "n01"
    sandbox.mkdir(parents=True, exist_ok=True)
    g6 = _load_r6_guard()
    target = sandbox / "created_with_caller_claimed_work_unit.json"
    claimed = "IAAS-REAL-EXECUTION-BRIDGE-01-R5"
    create_res = g6.guarded_create_text(str(target), "R6-CALLER-CLAIMED", str(PREFIX_TMP),
                                        work_unit_id=claimed)
    replace_res = g6.guarded_replace_text(str(target), "R6-CALLER-REPLACED", str(PREFIX_TMP),
                                          work_unit_id=claimed)
    content_after = target.read_text(encoding="utf-8")
    recorded = g6._OWNED_FILE_IDENTITIES.get(os.path.normpath(os.path.realpath(str(target))), {})
    has_anchor = (hasattr(g6, "_ACTIVE_WORK_UNIT_ANCHOR") and hasattr(g6, "WORK_UNIT_ANCHOR_POLICY"))
    observation = {
        "r6_create_ok": create_res.get("ok"),
        "r6_create_echoed_work_unit_id": create_res.get("work_unit_id"),
        "r6_caller_claimed_other_work_unit_accepted": bool(create_res.get("ok") is True
                                                           and create_res.get("work_unit_id") == claimed),
        "r6_registry_record_work_unit_id": recorded.get("work_unit_id"),
        "r6_has_activation_token_binding": "activation_token" in recorded,
        "r6_replace_with_caller_claim_ok": replace_res.get("ok"),
        "r6_content_after_replace": content_after,
        "r6_guard_has_internal_active_anchor": has_anchor,
    }
    reproduced = bool(observation["r6_caller_claimed_other_work_unit_accepted"]
                      and observation["r6_replace_with_caller_claim_ok"] is True
                      and content_after == "R6-CALLER-REPLACED"
                      and observation["r6_has_activation_token_binding"] is False
                      and has_anchor is False)
    return {
        "reproduced": reproduced,
        "observation": observation,
        "problem": ("R6 가드는 활성 작업 단위를 내부에 고정하지 않는다: 호출자가 전달한 work_unit_id 인자가 "
                    "생성·교체 권한의 근거로 쓰인다(레지스트리 기록의 work_unit_id도 호출자 주장값)."),
        "source_refs": [
            "bridge_output_guard.py (R6) L655-709 _create_guarded(work_unit_id=WORK_UNIT_ID 인자 기록)",
            "bridge_output_guard.py (R6) L735-749 recorded.work_unit_id != work_unit_id 비교",
            "bridge_output_guard.py (R6) L789-792 교체 후 호출자 work_unit_id로 기록 갱신",
        ],
    }


# --------------------------------------------------------------------------- REB7-N02
def _repro_n02() -> dict:
    """R6: the quarantined object was verified through an fd, but the final deletion is still a
    NAME-based unlinkat(qname).  A swap at that name between verify and unlink makes R6 delete a
    FOREIGN object by name while reporting removed=True."""
    sandbox = PREFIX_TMP / "n02"
    sandbox.mkdir(parents=True, exist_ok=True)
    target = sandbox / "artifact.json"
    g6 = _load_r6_guard()
    orig_write = g6._write_all
    orig_unlink = g6._unlink_quarantined
    holder: dict = {}

    def swapping_unlink(dirfd, qname):
        # race at the FINAL NAME-based unlink: detach our verified object, put a FOREIGN object
        # at the quarantined name, then let R6 unlink by name.
        moved = qname + ".ours-moved"
        os.rename(qname, moved, src_dir_fd=dirfd, dst_dir_fd=dirfd)
        fd = os.open(qname, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644, dir_fd=dirfd)
        os.write(fd, b"FOREIGN-OBJECT-AT-QUARANTINE-NAME")
        os.close(fd)
        holder["qname"] = qname
        holder["moved"] = moved
        return orig_unlink(dirfd, qname)

    g6._write_all = lambda fd, data: (_ for _ in ()).throw(OSError("INJECTED_PREFIX_R7_WRITE_FAILURE"))
    g6._unlink_quarantined = swapping_unlink
    cleanup = None
    caught = None
    try:
        try:
            g6.guarded_create_text(str(target), "OUR-DATA", str(PREFIX_TMP))
        except BaseException as exc:  # noqa: BLE001
            caught = exc
            cleanup = getattr(exc, "cleanup_record", None) or getattr(exc, "cleanup", None)
    finally:
        g6._write_all = orig_write
        g6._unlink_quarantined = orig_unlink

    moved_path = sandbox / Path(holder.get("moved", "missing")).name
    our_object_survived = moved_path.is_file()
    our_object_bytes = moved_path.read_bytes() if our_object_survived else None
    foreign_left = (sandbox / Path(holder.get("qname", "missing")).name).exists() if holder else None
    _our_bytes_decoded = (our_object_bytes.decode() if our_object_bytes is not None else None)
    observation = {
        "r6_cleanup_outcome": (cleanup or {}).get("outcome"),
        "r6_cleanup_removed": (cleanup or {}).get("removed"),
        "r6_cleanup_residual_preserved": (cleanup or {}).get("residual_preserved"),
        "r6_cleanup_mechanism": (cleanup or {}).get("cleanup_mechanism"),
        "r6_pre_unlink_nlink": (cleanup or {}).get("pre_unlink_nlink"),
        "r6_post_unlink_nlink": (cleanup or {}).get("post_unlink_nlink"),
        "foreign_object_still_present_at_qname": foreign_left,
        "foreign_object_deleted_by_name_unlink": bool(holder and foreign_left is False),
        "our_verified_object_survived_as": moved_path.name if our_object_survived else None,
        "our_object_bytes": _our_bytes_decoded,
        "r6_unlink_mechanism_policy": g6.FILE_OBJECT_CLEANUP_POLICY.get("unlink_mechanism"),
        "r6_quarantine_restore_present": hasattr(g6, "_quarantine_entry"),
    }
    reproduced = bool(observation["r6_cleanup_removed"] is True
                      and observation["foreign_object_deleted_by_name_unlink"] is True
                      and our_object_survived is True
                      and our_object_bytes == b""          # our verified object survives in the moved name (0-byte partial)
                      and observation["r6_cleanup_residual_preserved"] is False)
    return {
        "reproduced": reproduced,
        "observation": observation,
        "problem": ("R6는 격리 파일 FD 신원 검증 후 최종 삭제를 '이름(qname) 기반 unlinkat'으로 수행한다: "
                    "검증(fd)과 삭제(이름)가 서로 다른 식별 수단이어서, 그 사이 qname이 바뀌면 다른 객체가 삭제된다."),
        "source_refs": [
            "bridge_output_guard.py (R6) L535-570 격리 객체 FD 확인",
            "bridge_output_guard.py (R6) L574 _unlink_quarantined(dirfd, qname) 이름 기반 삭제",
            "bridge_output_guard.py (R6) L441-443 os.unlink(qname, dir_fd=dirfd)",
        ],
    }


# --------------------------------------------------------------------------- REB7-N03
_R6_N03_SUBPROCESS = r'''
import json, sys
r6_dir, cb_dir = sys.argv[1], sys.argv[2]
sys.path.insert(0, r6_dir)
sys.path.insert(0, cb_dir)
import bridge_pipeline as P6
import bridge_ledger as L6

rec = {"execution_id": "EXEC-PREFIX-R7-N03", "confirmed_at_utc": "2026-12-30T00:00:00Z",
       "evidence_sha256": "a" * 64, "result_sha256": "b" * 64, "sealed_receipt_sha256": "c" * 64,
       "command_pin_sha256": "d" * 64, "approval_sha256": "e" * 64, "confirmation_event_seq": 11}
base = {"confirmed": True, "state": "COMPLETED", "record_present": True,
        "reason": "FINAL_ACCEPTANCE_CONFIRMED_RECORD_PRESENT",
        "checks": {"execution_row_binding": True, "completion_event_sealed_receipt_recorded": True,
                   "sealed_receipt_matches_completion_event": True, "confirmation_event_seq_bound": True},
        "mismatch_reasons": [], "record": rec}

def ev(mod):
    out = {}
    c1 = dict(base); c1["record_present"] = False
    out["record_present_false_confirmed_true"] = P6.evaluate_final_acceptance_post_state(c1).get("verified")
    c2 = dict(base); c2["mismatch_reasons"] = "none"
    out["mismatch_reasons_str_normalized_to_empty"] = P6.evaluate_final_acceptance_post_state(c2).get("verified")
    c3 = dict(base); c3["state"] = "FINAL_ACCEPTANCE_UNCONFIRMED"
    out["state_not_completed_accepted"] = P6.evaluate_final_acceptance_post_state(c3).get("verified")
    c4 = dict(base); c4["reason"] = "FINAL_ACCEPTANCE_RECORD_CONTENT_MISMATCH"
    out["reason_content_mismatch_accepted"] = P6.evaluate_final_acceptance_post_state(c4).get("verified")
    c5 = dict(base); c5["record"] = {"execution_id": "EXEC-PREFIX-R7-N03"}
    out["record_structure_broken_accepted"] = P6.evaluate_final_acceptance_post_state(c5).get("verified")

    class Stub:
        conn = object()
        def _row(self, eid):
            return {"execution_id": eid, "state": "COMPLETED"}
        def final_acceptance_state(self, eid):
            return dict(c1, record=None)
        def get(self, eid):
            return {"execution": {"state": "COMPLETED"}, "final_acceptance": None,
                    "events": [], "transitions": []}
    rec_res = L6.BridgeLedger.recover(Stub(), "EXEC-PREFIX-R7-N03")
    out["ledger_recover_action"] = rec_res.get("action")
    out["ledger_recover_completion_accepted"] = rec_res.get("completion_accepted")
    out["ledger_recover_final_acceptance_confirmed"] = rec_res.get("final_acceptance_confirmed")
    out["r6_ledger_has_semantic_evaluator"] = hasattr(L6, "evaluate_final_acceptance_state")
    return out


print(json.dumps(ev(None)))
'''


def _repro_n03() -> dict:
    proc = subprocess.run([sys.executable, "-B", "-S", "-c", _R6_N03_SUBPROCESS,
                           str(R6_DIR), str(CB_FINAL_DIR)],
                          capture_output=True, text=True, timeout=120)
    if proc.returncode != 0 or not proc.stdout.strip():
        return {"reproduced": False, "observation": {"rc": proc.returncode,
                                                     "stderr": proc.stderr[-500:]},
                "problem": "R6 evaluator subprocess failed",
                "source_refs": ["bridge_pipeline.py (R6) L77-93 evaluate_final_acceptance_post_state"]}
    obs = json.loads(proc.stdout.strip().splitlines()[-1])
    obs["subprocess_rc"] = proc.returncode
    reproduced = bool(
        obs.get("record_present_false_confirmed_true") is True
        and obs.get("mismatch_reasons_str_normalized_to_empty") is True
        and obs.get("state_not_completed_accepted") is True
        and obs.get("reason_content_mismatch_accepted") is True
        and obs.get("record_structure_broken_accepted") is True
        and obs.get("ledger_recover_completion_accepted") is True
        and obs.get("r6_ledger_has_semantic_evaluator") is False)
    return {
        "reproduced": reproduced,
        "observation": obs,
        "problem": ("R6 평가기는 confirmed와 checks만 보고 성공을 판정한다: record_present=False·비완료 상태·"
                    "비정상 사유·깨진 record 구조를 VERIFIED로 승격하고, 비-list mismatch_reasons를 빈 배열로 "
                    "정규화하며, ledger.recover는 confirmed=True만으로 completion_accepted=True를 반환한다."),
        "source_refs": [
            "bridge_pipeline.py (R6) L77-93 evaluate_final_acceptance_post_state",
            "bridge_ledger.py (R6) L1074-1086 recover() COMPLETED 분기 (confirmed is True 즉시 수용)",
        ],
    }


# --------------------------------------------------------------------------- REB7-OBS-01
def _repro_obs01() -> dict:
    pv = json.loads((R6_DIR / "post-validation.json").read_text(encoding="utf-8"))
    after_kst = pv.get("after_captured_at_kst")
    after_epoch = datetime.fromisoformat(after_kst).timestamp()
    later = []
    for p in sorted(R6_DIR.iterdir(), key=lambda x: x.name):
        if not p.is_file():
            continue
        m = p.stat().st_mtime
        if m > after_epoch and p.name != "post-validation.json":
            later.append({"name": p.name,
                          "mtime_kst": datetime.fromtimestamp(m, KST).isoformat(timespec="seconds")})
    observation = {
        "r6_post_validation_after_captured_at_kst": after_kst,
        "r6_artifacts_completed_after_post_validation": later,
        "r6_later_artifact_count": len(later),
    }
    reproduced = bool(later and any(x["name"] == "final-validation.json" for x in later))
    return {
        "reproduced": reproduced,
        "observation": observation,
        "problem": ("R6 최종 보존 대조(post-validation.json, 19:13:15)가 합성 trial(19:13:16)·반례(19:13:19)·"
                    "보고서(19:14:57)·final-validation(19:15:13)·SHA256SUMS(19:15:21)보다 먼저 끝났다."),
        "source_refs": [
            "post-validation.json (R6) after_captured_at_kst=2026-12-30T19:13:15+09:00",
            "R6 산출물 mtime: synthetic-pipeline-trial.json 19:13:16, pre-fix-counterexamples-r6.json 19:13:19, "
            "00-BRIDGE-01-R6-REPORT.md 19:14:57, final-validation.json 19:15:13, SHA256SUMS.txt 19:15:21",
        ],
    }


# --------------------------------------------------------------------------- REB7-OBS-02
def _repro_obs02() -> dict:
    tr = json.loads((R6_DIR / "test-results.json").read_text(encoding="utf-8"))
    out09 = next((t for t in tr.get("tests", []) if t.get("id") == "OUT-09"), {})
    desc = out09.get("desc", "")
    log_lines = (R6_DIR / "test-log.txt").read_text(encoding="utf-8").splitlines()
    log_hits = [ln for ln in log_lines if "OUT-09" in ln and "post_validate_r5" in ln]
    static = ((out09.get("detail") or {}).get("static") or {})
    actual_targets = [k for k in static.keys() if k.startswith("post_validate")]
    observation = {
        "r6_out09_registered_description": desc,
        "r6_out09_description_mentions_post_validate_r5": "post_validate_r5" in desc,
        "r6_out09_log_line_mentions_post_validate_r5": bool(log_hits),
        "r6_out09_log_line": log_hits[0][:200] if log_hits else None,
        "r6_out09_actual_checked_script": actual_targets,
        "r6_out09_actual_target_is_post_validate_r6": "post_validate_r6.py" in actual_targets,
    }
    reproduced = bool(observation["r6_out09_description_mentions_post_validate_r5"]
                      and observation["r6_out09_log_line_mentions_post_validate_r5"]
                      and observation["r6_out09_actual_target_is_post_validate_r6"])
    return {
        "reproduced": reproduced,
        "observation": observation,
        "problem": ("R6 OUT-09의 실제 검사 대상은 post_validate_r6.py인데 등록 설명과 test-log에는 "
                    "post_validate_r5가 남아 있다(설명 미최신화)."),
        "source_refs": [
            "run_bridge_r6_tests.py L5406 scripts=('post_validate_r6.py', ...)",
            "run_bridge_r6_tests.py L7041 register('OUT-09', ..., '... post_validate_r5 exclusive write', ...)",
            "test-log.txt L187 'PASS OUT-09 ... post_validate_r5 exclusive write'",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    def extra(ap):
        ap.add_argument("--out", default=str(R7_DIR / "pre-fix-counterexamples-r7.json"))
    args, root = GRD.require_cli_output_root(argv, extra_parser=extra)
    if os.path.lexists(str(PREFIX_TMP)):
        shutil.rmtree(PREFIX_TMP, ignore_errors=True)
    PREFIX_TMP.mkdir(parents=True, exist_ok=True)
    try:
        # R6 baseline checksum verification (read-only; the 800-entry baseline's newest 35 entries)
        r6_files = sorted(p for p in R6_DIR.iterdir() if p.is_file())
        agg_lines = "".join(f"{sha256_file(p)}  {p.name}\n" for p in r6_files)
        r6_agg = hashlib.sha256(agg_lines.encode("utf-8")).hexdigest()
        r6 = _sums_verify(R6_DIR)
        r5 = _sums_verify(R5_DIR)
        r4 = _sums_verify(R4_DIR)
        r3 = _sums_verify(R3_DIR)
        r2 = _sums_verify(R2_DIR)
        r1 = _sums_verify(R1_DIR)
        n01 = _repro_n01()
        n02 = _repro_n02()
        n03 = _repro_n03()
        obs01 = _repro_obs01()
        obs02 = _repro_obs02()
        items = [
            {"id": "REB7-N01", "severity": "High",
             "title": "활성 작업 단위가 가드 내부에 고정되지 않고 호출자 인자로 결정됨", **n01},
            {"id": "REB7-N02", "severity": "High",
             "title": "격리 FD 검증과 최종 이름 기반 삭제 사이 대상 일체성 결함", **n02},
            {"id": "REB7-N03", "severity": "Medium",
             "title": "비정상 사후 조회 반환값의 성공 승격(의미적 일치 미강제)", **n03},
            {"id": "REB7-OBS-01", "severity": "Low",
             "title": "최종 보존 대조가 후속 산출물 생성보다 먼저 종료", **obs01},
            {"id": "REB7-OBS-02", "severity": "Low",
             "title": "OUT-09 시험 설명·로그에 구형 명칭 post_validate_r5 잔존", **obs02},
        ]
        reproduced = sum(1 for i in items if i.get("reproduced") is True)
        out = {
            "record_type": "IAAS_REAL_EXECUTION_BRIDGE_01_R7_PRE_FIX_COUNTEREXAMPLES",
            "schema": "reb.r7.pre-fix-counterexamples.1",
            "generated_at_kst": datetime.now(KST).isoformat(timespec="seconds"),
            "baseline": "R6 /workspace/downloads/iaas-real-execution-bridge-01-r6 (read-only import + static read)",
            "formal_defect_ids": ["REB7-N01", "REB7-N02", "REB7-N03"],
            "observation_ids": ["REB7-OBS-01", "REB7-OBS-02"],
            "counterexample_count": len(items),
            "defect_reproduced_count": reproduced,
            "all_defects_reproduced": reproduced == len(items),
            "r6_baseline_file_count": r6["file_count"],
            "r6_baseline_bytes": sum(p.stat().st_size for p in r6_files),
            "r6_aggregate_sha256": r6_agg,
            "r6_aggregate_sha256_matches_recorded": r6_agg == EXPECTED_R6_AGG,
            "r6_sha256sums_entries": r6["entries"],
            "r6_sha256_matched": r6["matched"],
            "r6_sha256_all_match": bool(r6["all_match"] and r6["entries"] == 34 and r6["file_count"] == 35),
            "r6_sha256sums_sha256": r6["sha256sums_sha256"],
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
            "r6_originals_untouched": True,
            "prefix_tmp_root": str(PREFIX_TMP),
            "counterexamples": items,
        }
    finally:
        shutil.rmtree(PREFIX_TMP, ignore_errors=True)
        try:
            base = Path("/workspace/.tmp/iaas_bridge_01_r7")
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
                      "r6_sha256_all_match": out["r6_sha256_all_match"],
                      "prefix_temp_root_residue": out["prefix_temp_root_residue"]}, ensure_ascii=False))
    return 0 if (out["all_defects_reproduced"] and out["r6_sha256_all_match"]
                 and out["r6_aggregate_sha256_matches_recorded"]
                 and out["r5_sha256_all_match"] and out["r1_sha256_all_match"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
