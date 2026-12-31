#!/usr/bin/env python3
"""R2-C — PRE-A 28 체크리스트 의미상 정합성 검사 (C1R1-N09 · R2-MR-04).

단순 JSON↔MD 문자열 일치가 아니라, 체크리스트의 의미 조건을 기계 검사한다:
  - 동결 bridge_phase_evidence.PRE_A_ITEMS(28)·관측 계약 metric과의 일치
  - 상태·담당·HK 결정 참조·blocks_* 의미(SUMMARY와 실제 일치, SATISFIED 0)
  - #01 신규 래퍼 경유 의미 불변조건(4종)·경계·금지 호출 부재
  - #25·#26 Mailbox 복원 의미, 기준선 aggregate 핀 의미
  - R1 대비 변경 항목이 #01·#06 두 개뿐이라는 의미(나머지 26개 동일)
  - MD 미러의 의미 정합(28항목 헤딩·표·#01 내용)

읽기 전용: 파일 쓰기는 --out JSON 1개뿐.
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

WORKSPACE = Path("/workspace")
PKG = WORKSPACE / "downloads/iaas-c1-r2-c-manifest-prea-20261231"
R1_DIR = WORKSPACE / "downloads/iaas-c1-remediation-design-r1-20261231"
R1_JSON = R1_DIR / "01-PRE-A-28-CHECKLIST-R1.json"
R2_JSON = PKG / "01-PRE-A-28-CHECKLIST-R2.json"
R2_MD = PKG / "01-PRE-A-28-CHECKLIST-R2.md"
OUT = PKG / "pre-a-semantic-consistency-results.json"
PHE_DIR = WORKSPACE / "downloads/iaas-real-execution-bridge-01-r8-1"

SCRATCH_PREFIX = "/workspace/.tmp/iaas_real_exec_02/c1_precheck/"
EXPECTED_INVARIANTS = {
    "PRE_A_ITEM_01_USES_C1_PRECHECK_RUNNER": True,
    "DIRECT_LEGACY_CLI_TO_APPROVED_RESULT_SLOT": False,
    "RAW_PRECHECK_PATH_IS_DISPOSABLE_SCRATCH": True,
    "FINAL_RESULT_CREATOR_IS_C1_GUARD": True,
}
ALLOWED_OWNERS = {"실행자", "HK", "Astra"}
ALLOWED_STATUS = {"NOT_RUN", "VERIFIED_READONLY"}


def kst_now() -> str:
    return datetime.now(timezone(timedelta(hours=9))).isoformat(timespec="seconds")


def frozen_contract() -> dict:
    code = r"""
import json, sys
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
import bridge_phase_evidence as P
print(json.dumps({"pre_a_items": list(P.PRE_A_ITEMS), "pre_b_items": list(P.PRE_B_ITEMS),
                  "contract_metrics": [P.PRE_A_ITEM_OBSERVATION_CONTRACTS[k]["expected_metric"] for k in P.PRE_A_ITEMS]}))
"""
    proc = subprocess.run([sys.executable, "-I", "-B", "-S", "-c", code, str(PHE_DIR)],
                          capture_output=True, text=True, timeout=60, cwd="/tmp")
    if proc.returncode != 0:
        return {"error": proc.stderr[-1000:]}
    return json.loads(proc.stdout.strip().splitlines()[-1])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args(argv)

    c = json.loads(R2_JSON.read_text(encoding="utf-8"))
    r1 = json.loads(R1_JSON.read_text(encoding="utf-8"))
    md = R2_MD.read_text(encoding="utf-8")
    fz = frozen_contract()
    items = c["items"]
    S = c["summary"]

    checks: list[dict] = []

    def add(cid: str, ok: bool, detail=None, desc: str = ""):
        checks.append({"id": cid, "desc": desc, "ok": bool(ok), "detail": detail})

    # ---------- A. structure / identity ----------
    add("A1_items_total_28", len(items) == 28, len(items))
    ids = [it["item_id"] for it in items]
    add("A2_item_ids_equal_frozen_pre_a_items_in_order",
        ids == fz.get("pre_a_items"), {"match": sum(1 for a, b in zip(ids, fz.get("pre_a_items", [])) if a == b), "frozen": len(fz.get("pre_a_items", []))},
        "동결 bridge_phase_evidence.PRE_A_ITEMS 28개와 ID·순서 완전 일치")
    add("A3_pre_b_items_excluded", not (set(ids) & set(fz.get("pre_b_items", []))), fz.get("pre_b_items"))
    add("A4_index_sequential_1_28", [it["index"] for it in items] == list(range(1, 29)))
    add("A5_metric_matches_frozen_contract",
        [it["pre_a_metric"] for it in items] == [f"pre_a_item_{i:02d}_measurement" for i in range(1, 29)]
        and [it["pre_a_metric"] for it in items] == fz.get("contract_metrics"),
        "metric 28/28 == PRE_A_ITEM_OBSERVATION_CONTRACTS keys")
    add("A6_gate_id_is_item_id_prefix", all(it["item_id"].startswith(it["gate_id"]) for it in items))
    add("A7_unique_item_ids", len(set(ids)) == 28, len(set(ids)))

    # ---------- B. status semantics ----------
    st = collections.Counter(it["current_status"] for it in items)
    add("B1_status_values_subset_and_counts",
        set(st) <= ALLOWED_STATUS and st.get("NOT_RUN") == 24 and st.get("VERIFIED_READONLY") == 4, dict(st))
    add("B2_summary_status_counts_match", S["status_counts"] == {"NOT_RUN": 24, "VERIFIED_READONLY": 4}, S["status_counts"])
    add("B3_pre_a_not_run_and_satisfied_zero",
        c.get("pre_a_status") == "NOT_RUN" and S.get("counts_as_pre_a_satisfied") == 0
        and S.get("pre_a_satisfied_total") == 0 and S.get("pre_a_satisfied_count", 0) == 0)
    add("B4_boundary_status_fields",
        c.get("approval_issued") is False and c.get("real_execution_layer_ready") is False
        and c.get("execution") == "BLOCKED" and c.get("real_product_execution_count") == 0
        and c.get("real_product_expected_total") == 663,
        {"approval_issued": c.get("approval_issued"), "execution": c.get("execution")})
    add("B5_all_block_dispatch_and_final_acceptance",
        all(it["blocks_dispatch"] is True and it["blocks_final_acceptance"] is True for it in items)
        and S.get("all_blocks_dispatch") is True)
    add("B6_all_phase_pre_exec_pre_a",
        all(it["phase"] == "PRE_EXEC" and it["pre_subphase"] == "PRE-A" for it in items))
    add("B7_no_item_claims_satisfied",
        all(it["current_status"] not in ("SATISFIED", "PASS", "COMPLETED") for it in items)
        and all("SATISFIED" not in (it.get("status_scope") or "") for it in items))
    ver = [it for it in items if it["current_status"] == "VERIFIED_READONLY"]
    add("B8_verified_readonly_has_evidence", len(ver) == 4 and all(len(it["status_evidence"]) > 0 for it in ver),
        [it["index"] for it in ver])
    own = collections.Counter(it["owner"] for it in items)
    add("B9_owner_counts_17_7_4",
        own == collections.Counter({"실행자": 17, "HK": 7, "Astra": 4}) and S["owner_counts_primary"] == {"실행자": 17, "Astra": 4, "HK": 7}
        and set(own) <= ALLOWED_OWNERS,
        dict(own))

    # ---------- C. HK decision refs ----------
    hk = collections.Counter(x for it in items for x in it["hk_decision_refs"])
    add("C1_hk_refs_only_d1_d6_no_d7",
        set(hk) <= {"HK-D1", "HK-D2", "HK-D3", "HK-D4", "HK-D5", "HK-D6"} and hk.get("HK-D7", 0) == 0
        and sum(hk.values()) == 23, dict(hk))
    add("C2_hk_ref_counts_match_summary", dict(hk) == S["hk_decision_refs_counts"], S["hk_decision_refs_counts"])

    # ---------- D. content semantics ----------
    req_fields = ("check", "measurement_method", "expected_value_or_meaning", "stop_if_unmet",
                  "rollback_or_recovery", "c1_remediation_note", "verification_method", "status_scope")
    empty = [(it["index"], f) for it in items for f in req_fields if not (isinstance(it.get(f), str) and it[f].strip())]
    add("D1_required_fields_non_empty", not empty, empty[:10])
    add("D2_verification_method_all_static_or_measured",
        all(it["verification_method"] == "STATIC_OR_MEASURED" for it in items))

    it25 = next(it for it in items if it["item_id"] == "TR-GATE-04-PR-01")
    it26 = next(it for it in items if it["item_id"] == "TR-GATE-04-PR-02")
    t25 = json.dumps(it25, ensure_ascii=False)
    t26 = json.dumps(it26, ensure_ascii=False)
    add("D3_item25_mailbox_target",
        all(k in t25 for k in ("mailbox_track_c", "track_c", "durable_mailbox", "Mailbox"))
        and ("아니다" in t25 or "무관" in t25 or "아니" in t25))
    add("D4_item26_mailbox_scope_limits",
        all(k in t26 for k in ("MBL-06", "MBL-04", "v0.13", "Mailbox"))
        and ("아니" in t26))

    it1 = items[0]
    add("D5_item01_semantic_invariants_exact", it1.get("semantic_invariants") == EXPECTED_INVARIANTS,
        it1.get("semantic_invariants"))
    add("D6_top_level_semantic_invariants_exact", c.get("semantic_invariants") == EXPECTED_INVARIANTS)
    mm = it1["measurement_method"]
    mm_terms = {
        "c1_precheck_runner.py": "c1_precheck_runner.py" in mm,
        "scratch_prefix": SCRATCH_PREFIX in mm,
        "c1_output_guard.py": "c1_output_guard.py" in mm,
        "O_CREAT|O_EXCL|O_NOFOLLOW": "O_CREAT|O_EXCL|O_NOFOLLOW" in mm,
        "runner 내부에서만": "runner 내부에서만" in mm,
        "raw_exit_code": "raw_exit_code" in mm,
        "agg_361": "fddf421e02477a7ca1e5a7cc898fb898719f425e3dd539080574cf82f92df2c3" in json.dumps(it1, ensure_ascii=False),
        "agg_26": "e9591cc2d7d047ab85956004f816e485eb3ede140430905ce5ea8105c6353319" in json.dumps(it1, ensure_ascii=False),
        "changed_missing_added_zero": "changed/missing/added = 0" in json.dumps(it1, ensure_ascii=False),
    }
    add("D7_item01_measurement_method_terms", all(mm_terms.values()), mm_terms)
    l1 = re.compile(r"--(?:out|probe-dir)[`\"']?\s*(?:=|→|->|으로|로|을|를)?\s*[`\"']?(?:<[^>\n]*승인[^>\n]*>|승인\s*(?:결과|probe)?\s*슬롯)")
    add("D8_item01_no_approved_slot_flag_target",
        not any(l1.search(it1.get(f, "") or "") for f in ("check", "measurement_method", "expected_value_or_meaning",
                                                           "acceptance_criterion_source_text", "stop_if_unmet", "c1_remediation_note")),
        [m.group(0) for f in ("measurement_method",) for m in l1.finditer(it1.get(f) or "")])
    it6 = items[5]
    add("D9_item06_adds_precheck_scratch",
        SCRATCH_PREFIX in it6["measurement_method"] and SCRATCH_PREFIX in it6["expected_value_or_meaning"],
        "ELR1-F07-G2-PR-01 경로 레이아웃 승인 범위에 일회성 scratch 포함")
    it16 = next(it for it in items if it["item_id"] == "ELR1-F07-G5-PR-01")
    it17 = next(it for it in items if it["item_id"] == "ELR1-F07-G5-PR-02")
    it20 = next(it for it in items if it["item_id"] == "TR-GATE-01-PR-03")
    add("D10_baseline_pins_present",
        "e9591cc2" in json.dumps(it16, ensure_ascii=False) and "e9591cc2" in json.dumps(it17, ensure_ascii=False)
        and "708d637b" in json.dumps(it20, ensure_ascii=False) and "773f7a6f" in json.dumps(it20, ensure_ascii=False))
    ps = c.get("precheck_safe_call_path_contract", {})
    add("D11_stage_boundary_8_steps",
        len(ps.get("stage_boundary", [])) == 8
        and ps["stage_boundary"][0]["actor"].startswith("C1 precheck runner")
        and "output guard" in ps["stage_boundary"][6]["actor"]
        and ps.get("semantic_invariants") == EXPECTED_INVARIANTS,
        [b["stage"] for b in ps.get("stage_boundary", [])])

    # ---------- E. MD semantic mirror ----------
    heads = re.findall(r"^### (\d{2})\. `([^`]+)`", md, flags=re.M)
    add("E1_md_detail_headings_28_match_json",
        len(heads) == 28 and [h[1] for h in heads] == ids, len(heads))
    md_rows = re.findall(r"^\| (\d+) \| `([^`]+)` \|", md, flags=re.M)
    add("E2_md_summary_table_28_match_json",
        len(md_rows) == 28 and [r[1] for r in md_rows] == ids, len(md_rows))
    add("E3_md_has_invariants_and_required_terms",
        all(f"`{k}={str(v).lower()}`" in md for k, v in EXPECTED_INVARIANTS.items())
        and "c1_precheck_runner.py" in md and SCRATCH_PREFIX in md and "c1_output_guard.py" in md)
    add("E4_md_item01_no_forbidden_flag_target",
        not any(l1.search(line) for line in md.splitlines() if "ELR1-F07-G1-PR-01" in line or "--out" in line))

    # ---------- F. R1 diff semantics ----------
    changed = []
    for a, b in zip(r1["items"], items):
        if a != b:
            changed.append(b["index"])
    add("F1_only_item01_and_item06_changed_vs_r1", changed == [1, 6], changed)
    add("F2_item_ids_and_order_unchanged_vs_r1", [x["item_id"] for x in r1["items"]] == ids)

    failed = [x["id"] for x in checks if not x["ok"]]
    result = {
        "record_type": "IAAS_C1_R2C_PRE_A_SEMANTIC_CONSISTENCY_RESULTS",
        "schema": "iaas-c1-r2c.pre-a-semantic-consistency.1",
        "generated_at_kst": kst_now(),
        "checker": "scripts/check_checklist_semantic_integrity.py",
        "addressed_findings": ["C1R1-N09", "C1R1-N06"],
        "inputs": {
            "checklist_json": "01-PRE-A-28-CHECKLIST-R2.json",
            "checklist_md": "01-PRE-A-28-CHECKLIST-R2.md",
            "r1_checklist_json": "downloads/iaas-c1-remediation-design-r1-20261231/01-PRE-A-28-CHECKLIST-R1.json",
            "frozen_contract_module": "downloads/iaas-real-execution-bridge-01-r8-1/bridge_phase_evidence.py",
        },
        "checks_total": len(checks),
        "checks_passed": len(checks) - len(failed),
        "failed_checks": failed,
        "checks": checks,
        "all_passed": not failed,
        "boundary": {"approval_issued": False, "pre_a": "NOT_RUN", "real_663": "NOT_RUN",
                     "d03_isolated": True, "d03_mixed": False},
    }
    out = Path(args.out)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"checks_total": len(checks), "passed": len(checks) - len(failed), "failed": failed,
                      "all_passed": result["all_passed"]}, ensure_ascii=False))
    return 0 if result["all_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
