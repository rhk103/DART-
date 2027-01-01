#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS-REAL-EXECUTION-BRIDGE-01-R8.1 — 교정 전(pre-fix) 반례 재현 (REB9-N01).

R8 기준선 `/workspace/downloads/iaas-real-execution-bridge-01-r8/` (35파일, 2,332,973 B,
읽기 전용)을 import/열람만 해서 Astra Handover v14.9 (PILOT-018) Round 9 지적
REB9-N01(Medium, 유일 차단)의 5개 권고 하위 사례가 R8 코드에서 실제로 재현됨을 남긴다:

  1. nullable_required_field_missing_from_separate_record  — 주 레코드에 nullable 필수 필드가
     None으로 존재하고 별도 행에는 키 자체가 없는데도 R8 `.get()` 비교가 일치로 평가
  2. additional_null_valued_field                          — 별도 행에 값이 None인 추가 키가
     있는데도 R8 `.get()` 비교가 일치로 평가
  3. explicit_null_present_in_both_records                 — 양쪽 모두 명시적 null인 필드는
     원래 계약상 유효(수용 유지) — R8/수정 후 모두 수용
  4. strict_confirmation_event_seq_type_equality            — confirmation_event_seq int vs
     float 11.0 / int vs bool(1 vs True)의 자료형 차이가 R8 값 비교에서 동일시
  5. normal_equal_record_acceptance_retained                — 정상 동일 레코드는 수용 유지

R8/R7/R6/R5/R4/R3/R2/R1 폴더에는 아무것도 쓰지 않는다(sys.dont_write_bytecode=True).
합성 임시 경로는 R8.1 임시 루트(/workspace/.tmp/iaas_bridge_01_r8_1/prefix)만 사용하고
종료 시 삭제한다.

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

R8_1_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r8-1")
R8_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r8")
R7_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r7")
R6_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r6")
R5_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r5")
R4_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r4")
R3_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r3")
R2_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r2")
R1_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r1")
CB_FINAL_DIR = Path("/workspace/downloads/iaas-execution-layer-cb-final-01")
PREFIX_TMP = Path("/workspace/.tmp/iaas_bridge_01_r8_1/prefix")
KST = timezone(timedelta(hours=9))

sys.path.insert(0, str(R8_1_DIR))
import bridge_output_guard as GRD  # noqa: E402  (R8.1 guard — for the --output-root forced write)

EXPECTED_R8_AGG = "e838860d3f0164c0d035cac88b86fd21097f4c8104c6e165da9897563c08eefb"
EXPECTED_R8_SUMS_SHA = "cec5c1e1b67e073f6a78d7d90e0f1bc04b3aa5af2313fe176f8609f190ee5802"
TARGET_SUBCASES = (
    "nullable_required_field_missing_from_separate_record",
    "additional_null_valued_field",
    "explicit_null_present_in_both_records",
    "strict_confirmation_event_seq_type_equality",
    "normal_equal_record_acceptance_retained",
)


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


# --------------------------------------------------------------------------- REB9-N01 (R8 pre-fix)
_R8_N01_SUBPROCESS = r'''
import copy, json, sys
r8_dir, cb_dir = sys.argv[1], sys.argv[2]
sys.path.insert(0, r8_dir)
sys.path.insert(0, cb_dir)
import bridge_ledger as L8

REC = {"execution_id": "EXEC-PREFIX-R8-1", "confirmed_at_utc": "2026-12-30T00:00:00Z",
       "evidence_sha256": "a" * 64, "result_sha256": "b" * 64, "sealed_receipt_sha256": "c" * 64,
       "command_pin_sha256": "d" * 64, "approval_sha256": "e" * 64, "confirmation_event_seq": 11}

def state_for(rec):
    return {"confirmed": True, "state": "COMPLETED", "record_present": True,
            "reason": "FINAL_ACCEPTANCE_CONFIRMED_RECORD_PRESENT",
            "checks": {"execution_row_binding": True, "completion_event_sealed_receipt_recorded": True,
                       "sealed_receipt_matches_completion_event": True,
                       "confirmation_event_seq_bound": True},
            "mismatch_reasons": [], "record": rec}

def ev(rec, sep):
    return L8.evaluate_final_acceptance_for_acceptance(
        state_for(rec), execution_state="COMPLETED", separate_record=sep,
        execution_id=rec["execution_id"], separate_lookup_state="SEPARATE_ROW_PRESENT")

out = {}

# 1) nullable required field present as None in primary record, key MISSING from separate row
rec1 = copy.deepcopy(REC); rec1["command_pin_sha256"] = None
sep1 = copy.deepcopy(rec1); sep1.pop("command_pin_sha256")
e1 = ev(rec1, sep1)
out["nullable_required_field_missing_from_separate_record"] = {
    "r8_verified": e1.get("verified"),
    "r8_separate_record_consistent": e1.get("separate_record_consistent"),
    "r8_record_field_diffs": e1.get("record_field_diffs"),
    "r8_failure_codes": e1.get("failure_codes"),
    "primary_has_command_pin_key_value_none": ("command_pin_sha256" in rec1 and rec1["command_pin_sha256"] is None),
    "separate_lacks_command_pin_key": "command_pin_sha256" not in sep1,
}

# 2) separate row has an ADDITIONAL key whose value is None (key absent in primary)
rec2 = copy.deepcopy(REC)
sep2 = copy.deepcopy(REC); sep2["unexpected_null_field"] = None
e2 = ev(rec2, sep2)
out["additional_null_valued_field"] = {
    "r8_verified": e2.get("verified"),
    "r8_separate_record_consistent": e2.get("separate_record_consistent"),
    "r8_record_field_diffs": e2.get("record_field_diffs"),
    "r8_failure_codes": e2.get("failure_codes"),
    "separate_extra_key_value_none": (sep2.get("unexpected_null_field") is None
                                      and "unexpected_null_field" not in rec2),
}

# 3) explicit null present in BOTH records -> valid per original contract (acceptance retained)
rec3 = copy.deepcopy(REC); rec3["command_pin_sha256"] = None
sep3 = copy.deepcopy(rec3)
e3 = ev(rec3, sep3)
out["explicit_null_present_in_both_records"] = {
    "r8_verified": e3.get("verified"),
    "r8_separate_record_consistent": e3.get("separate_record_consistent"),
    "r8_record_field_diffs": e3.get("record_field_diffs"),
    "both_have_key_value_none": (rec3.get("command_pin_sha256") is None
                                 and "command_pin_sha256" in sep3
                                 and sep3["command_pin_sha256"] is None),
}

# 4) strict confirmation_event_seq type equality: int 11 vs float 11.0 / int 1 vs bool True
rec4 = copy.deepcopy(REC)
sep4_float = copy.deepcopy(REC); sep4_float["confirmation_event_seq"] = 11.0
e4f = ev(rec4, sep4_float)
rec4b = copy.deepcopy(REC); rec4b["confirmation_event_seq"] = 1
sep4b = copy.deepcopy(REC); sep4b["confirmation_event_seq"] = True
e4b = ev(rec4b, sep4b)
out["strict_confirmation_event_seq_type_equality"] = {
    "int_vs_float_r8_verified": e4f.get("verified"),
    "int_vs_float_r8_separate_record_consistent": e4f.get("separate_record_consistent"),
    "int_vs_float_r8_record_field_diffs": e4f.get("record_field_diffs"),
    "int_vs_bool_r8_verified": e4b.get("verified"),
    "int_vs_bool_r8_separate_record_consistent": e4b.get("separate_record_consistent"),
    "int_vs_bool_r8_record_field_diffs": e4b.get("record_field_diffs"),
    "values_equal_in_python": (11 == 11.0 and 1 == True),  # noqa: E712
    "types": {"rec": type(rec4["confirmation_event_seq"]).__name__,
              "sep_float": type(sep4_float["confirmation_event_seq"]).__name__,
              "sep_bool": type(sep4b["confirmation_event_seq"]).__name__},
}

# 5) normal equal record -> accepted (negative control; must stay accepted after the fix)
e5 = ev(copy.deepcopy(REC), copy.deepcopy(REC))
out["normal_equal_record_acceptance_retained"] = {
    "r8_verified": e5.get("verified"),
    "r8_separate_record_consistent": e5.get("separate_record_consistent"),
    "r8_record_field_diffs": e5.get("record_field_diffs"),
    "r8_failure_codes": e5.get("failure_codes"),
}
print(json.dumps(out))
'''


def _repro_n01() -> list[dict]:
    proc = subprocess.run([sys.executable, "-B", "-S", "-c", _R8_N01_SUBPROCESS,
                           str(R8_DIR), str(CB_FINAL_DIR)],
                          capture_output=True, text=True, timeout=120)
    if proc.returncode != 0 or not proc.stdout.strip():
        return [{"id": s, "reproduced": False,
                 "observation": {"rc": proc.returncode, "stderr": proc.stderr[-500:]},
                 "problem": "R8 acceptance-evaluator subprocess failed",
                 "source_refs": ["bridge_ledger.py (R8) evaluate_final_acceptance_state"]}
                for s in TARGET_SUBCASES]
    obs = json.loads(proc.stdout.strip().splitlines()[-1])
    o1 = obs["nullable_required_field_missing_from_separate_record"]
    o2 = obs["additional_null_valued_field"]
    o3 = obs["explicit_null_present_in_both_records"]
    o4 = obs["strict_confirmation_event_seq_type_equality"]
    o5 = obs["normal_equal_record_acceptance_retained"]
    return [
        {"id": "nullable_required_field_missing_from_separate_record",
         "kind": "PRE_FIX_DEFECT",
         "reproduced": bool(o1.get("r8_verified") is True and o1.get("r8_separate_record_consistent") is True
                            and o1.get("primary_has_command_pin_key_value_none") is True
                            and o1.get("separate_lacks_command_pin_key") is True),
         "observation": o1,
         "pre_fix_behavior": "R8 verified=True (키 부재를 명시적 None과 동일시)",
         "expected_post_fix": "verified=False, record_field_diffs에 command_pin_sha256 포함",
         "source_refs": ["bridge_ledger.py (R8) L393-396 `separate_record.get(f) != rec.get(f)`",
                         "bridge_ledger.py (R8) L187-193 command_pin_sha256은 필수 키·nullable 값"]},
        {"id": "additional_null_valued_field",
         "kind": "PRE_FIX_DEFECT",
         "reproduced": bool(o2.get("r8_verified") is True and o2.get("r8_separate_record_consistent") is True
                            and o2.get("separate_extra_key_value_none") is True),
         "observation": o2,
         "pre_fix_behavior": "R8 verified=True (별도 행의 null 값 추가 키를 부재 키와 동일시)",
         "expected_post_fix": "verified=False, record_field_diffs에 unexpected_null_field 포함",
         "source_refs": ["bridge_ledger.py (R8) L393-396 `separate_record.get(f) != rec.get(f)`"]},
        {"id": "explicit_null_present_in_both_records",
         "kind": "POST_FIX_ACCEPTANCE_RETAINED",
         "reproduced": bool(o3.get("r8_verified") is True and o3.get("r8_separate_record_consistent") is True
                            and o3.get("both_have_key_value_none") is True),
         "observation": o3,
         "pre_fix_behavior": "R8 verified=True (양쪽 모두 키 존재 + 명시적 null → 원래 계약상 유효)",
         "expected_post_fix": "verified=True 유지 (명시적 null 양쪽 존재는 유효)",
         "source_refs": ["bridge_ledger.py (R8) L393-396"]},
        {"id": "strict_confirmation_event_seq_type_equality",
         "kind": "PRE_FIX_DEFECT",
         "reproduced": bool(o4.get("int_vs_float_r8_verified") is True
                            and o4.get("int_vs_float_r8_separate_record_consistent") is True
                            and o4.get("int_vs_bool_r8_verified") is True
                            and o4.get("int_vs_bool_r8_separate_record_consistent") is True),
         "observation": o4,
         "pre_fix_behavior": "R8 verified=True (int 11 vs float 11.0, int 1 vs bool True를 값 비교로 동일시)",
         "expected_post_fix": "verified=False, type 불일치로 confirmation_event_seq diff",
         "source_refs": ["bridge_ledger.py (R8) L393-396 (`!=`는 11 == 11.0, 1 == True를 참으로 평가)"]},
        {"id": "normal_equal_record_acceptance_retained",
         "kind": "NORMAL_ACCEPTANCE_RETAINED",
         "reproduced": bool(o5.get("r8_verified") is True and o5.get("r8_separate_record_consistent") is True
                            and o5.get("r8_record_field_diffs") == []),
         "observation": o5,
         "pre_fix_behavior": "R8 verified=True, diffs=[] (정상 동일 레코드)",
         "expected_post_fix": "verified=True 유지 (정상 동일 레코드 수용 보존)",
         "source_refs": ["bridge_ledger.py (R8) L393-396"]},
    ]


def main(argv: list[str] | None = None) -> int:
    def extra(ap):
        ap.add_argument("--out", default=str(R8_1_DIR / "pre-fix-counterexamples-r8-1.json"))
    args, root = GRD.require_cli_output_root(argv, extra_parser=extra)
    if os.path.lexists(str(PREFIX_TMP)):
        shutil.rmtree(PREFIX_TMP, ignore_errors=True)
    PREFIX_TMP.mkdir(parents=True, exist_ok=True)
    try:
        # R8 baseline checksum verification (read-only; the 870-entry baseline's newest 35 entries)
        r8_files = sorted(p for p in R8_DIR.iterdir() if p.is_file())
        agg_lines = "".join(f"{sha256_file(p)}  {p.name}\n" for p in r8_files)
        r8_agg = hashlib.sha256(agg_lines.encode("utf-8")).hexdigest()
        r8 = _sums_verify(R8_DIR)
        r7 = _sums_verify(R7_DIR)
        r6 = _sums_verify(R6_DIR)
        r5 = _sums_verify(R5_DIR)
        r4 = _sums_verify(R4_DIR)
        r3 = _sums_verify(R3_DIR)
        r2 = _sums_verify(R2_DIR)
        r1 = _sums_verify(R1_DIR)
        items = _repro_n01()
        reproduced = sum(1 for i in items if i.get("reproduced") is True)
        out = {
            "record_type": "IAAS_REAL_EXECUTION_BRIDGE_01_R8_1_PRE_FIX_COUNTEREXAMPLES",
            "schema": "reb.r8_1.pre-fix-counterexamples.1",
            "generated_at_kst": datetime.now(KST).isoformat(timespec="seconds"),
            "baseline": "R8 /workspace/downloads/iaas-real-execution-bridge-01-r8 (read-only import + static read)",
            "formal_defect_ids": ["REB9-N01"],
            "observation_ids": ["REB9-OBS-01", "REB9-OBS-02", "REB9-OBS-03"],
            "targeted_subcases": list(TARGET_SUBCASES),
            "counterexample_count": len(items),
            "defect_reproduced_count": reproduced,
            "all_defects_reproduced": reproduced == len(items),
            "all_pre_fix_defects_reproduced": all(
                i["reproduced"] for i in items if i.get("kind") == "PRE_FIX_DEFECT"),
            "r8_baseline_file_count": r8["file_count"],
            "r8_baseline_bytes": sum(p.stat().st_size for p in r8_files),
            "r8_aggregate_sha256": r8_agg,
            "r8_aggregate_sha256_matches_recorded": r8_agg == EXPECTED_R8_AGG,
            "r8_sha256sums_entries": r8["entries"],
            "r8_sha256_matched": r8["matched"],
            "r8_sha256_all_match": bool(r8["all_match"] and r8["entries"] == 34 and r8["file_count"] == 35
                                        and r8["sha256sums_sha256"] == EXPECTED_R8_SUMS_SHA),
            "r8_sha256sums_sha256": r8["sha256sums_sha256"],
            "r7_baseline_file_count": r7["file_count"],
            "r7_sha256sums_entries": r7["entries"],
            "r7_sha256_all_match": bool(r7["all_match"] and r7["entries"] == 34 and r7["file_count"] == 35),
            "r6_sha256_all_match": bool(r6["all_match"] and r6["entries"] == 34 and r6["file_count"] == 35),
            "r5_sha256_all_match": bool(r5["all_match"] and r5["entries"] == 36 and r5["file_count"] == 37),
            "r4_sha256_all_match": bool(r4["all_match"] and r4["entries"] == 34 and r4["file_count"] == 35),
            "r3_sha256_all_match": bool(r3["all_match"] and r3["entries"] == 34 and r3["file_count"] == 35),
            "r2_sha256_all_match": bool(r2["all_match"] and r2["entries"] == 31 and r2["file_count"] == 32),
            "r1_sha256_all_match": bool(r1["all_match"] and r1["entries"] == 27 and r1["file_count"] == 28),
            "r8_originals_untouched": True,
            "prefix_tmp_root": str(PREFIX_TMP),
            "counterexamples": items,
        }
    finally:
        shutil.rmtree(PREFIX_TMP, ignore_errors=True)
        try:
            base = Path("/workspace/.tmp/iaas_bridge_01_r8_1")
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
                      "r8_sha256_all_match": out["r8_sha256_all_match"],
                      "r8_aggregate_sha256_matches_recorded": out["r8_aggregate_sha256_matches_recorded"],
                      "prefix_temp_root_residue": out["prefix_temp_root_residue"]}, ensure_ascii=False))
    return 0 if (out["all_defects_reproduced"] and out["r8_sha256_all_match"]
                 and out["r8_aggregate_sha256_matches_recorded"]
                 and out["r7_sha256_all_match"] and out["r1_sha256_all_match"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
