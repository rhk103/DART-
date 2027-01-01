#!/usr/bin/env python3
"""R2-C — 승인 결과 슬롯 직접 legacy precheck 호출 0건 기계 검사 (C1R1-N09).

무엇을 검사하나:
  R2-C 패키지의 모든 텍스트 산출물(JSON 문자열 leaf, MD/스크립트/워크플로 행)을 단위(unit)로 삼아
  동결 readonly_precheck.py로 향하는 legacy 직접 호출 패턴이 0건인지 검사한다.

금지 패턴(단위별):
  L1  --out / --probe-dir 대상이 승인 결과 슬롯·승인 probe 슬롯(placeholder 포함)을 가리킴
  L2  --out / --probe-dir 뒤 60자 내 첫 절대경로가 전용 일회성 scratch(/workspace/.tmp/iaas_real_exec_02/c1_precheck/) 밖
  L3  python3 ... readonly_precheck.py 명령 형태이면서 전용 일회성 scratch 경로가 없음
  L4  readonly_precheck.py와 후보 결과 루트(/workspace/downloads/iaas-real-exec-02/results)가 같은 단위에 공존
긍정 요구(#01):
  measurement_method에 c1_precheck_runner.py · 전용 일회성 scratch 경로 · c1_output_guard.py ·
  O_CREAT|O_EXCL|O_NOFOLLOW · 'runner 내부에서만' · raw_exit_code가 있고,
  의미 불변조건 4종이 정확히 기대값이다.

양성 대조(R1 원문): 같은 검사로 R1 체크리스트(JSON·MD)에서 금지 패턴이 검출돼야 검사기 민감도가 입증된다.

읽기 전용: 파일 쓰기는 --out JSON 1개뿐.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

WORKSPACE = Path("/workspace")
PKG = WORKSPACE / "downloads/iaas-c1-r2-c-manifest-prea-20261231"
R1_DIR = WORKSPACE / "downloads/iaas-c1-remediation-design-r1-20261231"
R1_JSON = R1_DIR / "01-PRE-A-28-CHECKLIST-R1.json"
R1_MD = R1_DIR / "01-PRE-A-28-CHECKLIST-R1.md"
OUT = PKG / "evidence/pre-a-direct-legacy-call-check-result.json"
SELF_REL = "scripts/check_no_direct_legacy_precheck_call.py"
OUT_REL = "evidence/pre-a-direct-legacy-call-check-result.json"

SCRATCH_PREFIX = "/workspace/.tmp/iaas_real_exec_02/c1_precheck/"
RESULT_SLOT_MARKERS = ("/workspace/downloads/iaas-real-exec-02/results",)
TEXT_EXTS = {".json", ".md", ".py", ".yml", ".yaml", ".txt"}

EXPECTED_INVARIANTS = {
    "PRE_A_ITEM_01_USES_C1_PRECHECK_RUNNER": True,
    "DIRECT_LEGACY_CLI_TO_APPROVED_RESULT_SLOT": False,
    "RAW_PRECHECK_PATH_IS_DISPOSABLE_SCRATCH": True,
    "FINAL_RESULT_CREATOR_IS_C1_GUARD": True,
}

RE_L1 = re.compile(
    r"--(?:out|probe-dir)[`\"']?\s*(?:=|→|->|으로|로|을|를)?\s*[`\"']?"
    r"(?:<[^>\n]*승인[^>\n]*>|승인\s*(?:결과|probe)?\s*슬롯|approved[_ ]?(?:result|slot))"
)
RE_L2 = re.compile(r"--(?:out|probe-dir)(?![/\w-])[^.\n]{0,60}?(/[^\s`\"',;)]+)")
RE_L3 = re.compile(r"python3(?:\.\d+)?[^\n]{0,200}readonly_precheck\.py[^\n]{0,200}")
RE_L4 = re.compile(r"readonly_precheck\.py")


def kst_now() -> str:
    return datetime.now(timezone(timedelta(hours=9))).isoformat(timespec="seconds")


def iter_json_strings(obj, path="$"):
    if isinstance(obj, str):
        yield path, obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield from iter_json_strings(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from iter_json_strings(v, f"{path}[{i}]")


def units_for_file(p: Path):
    """(unit_id, text) 목록."""
    if p.suffix == ".json":
        try:
            doc = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            for i, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                yield f"line:{i}", line
            return
        for jp, s in iter_json_strings(doc):
            yield jp, s
    else:
        for i, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            yield f"line:{i}", line


def check_unit(text: str) -> list[dict]:
    hits: list[dict] = []
    # L1
    for m in RE_L1.finditer(text):
        hits.append({"rule": "L1_APPROVED_SLOT_TARGET", "match": m.group(0)[:120]})
    # L2
    for m in RE_L2.finditer(text):
        target = m.group(1)
        if not target.startswith(SCRATCH_PREFIX):
            hits.append({"rule": "L2_FLAG_TARGET_NOT_SCRATCH", "match": m.group(0)[:160], "target": target[:160]})
    # L3
    for m in RE_L3.finditer(text):
        if SCRATCH_PREFIX not in m.group(0):
            hits.append({"rule": "L3_PYTHON_LEGACY_COMMAND_WITHOUT_SCRATCH", "match": m.group(0)[:200]})
    # L4
    if RE_L4.search(text):
        for marker in RESULT_SLOT_MARKERS:
            if marker in text:
                hits.append({"rule": "L4_PRECHECK_WITH_CANDIDATE_RESULT_ROOT", "match": marker})
    return hits


def scan_file(p: Path) -> list[dict]:
    out = []
    for uid, text in units_for_file(p):
        for h in check_unit(text):
            out.append({"file": p.relative_to(PKG).as_posix(), "unit": uid, **h})
    return out


def positive_control_r1() -> dict:
    """같은 규칙을 R1 체크리스트에 적용해 검출되는지 확인."""
    hits = []
    for p in (R1_JSON, R1_MD):
        if p.exists():
            for uid, text in units_for_file(p):
                for h in check_unit(text):
                    hits.append({"file": p.name, "unit": uid, **h})
    return {"r1_files": [R1_JSON.name, R1_MD.name], "hits": len(hits), "sample": hits[:5],
            "detected": len(hits) > 0}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args(argv)

    files = sorted(p for p in PKG.rglob("*") if p.is_file() and p.suffix in TEXT_EXTS)
    scanned = []
    hits = []
    for p in files:
        rel = p.relative_to(PKG).as_posix()
        if rel in (SELF_REL, OUT_REL):
            continue
        scanned.append(rel)
        hits.extend(scan_file(p))

    # positive requirements on checklist item 01 and invariants
    cj = json.loads((PKG / "01-PRE-A-28-CHECKLIST-R2.json").read_text(encoding="utf-8"))
    item1 = cj["items"][0]
    mm = item1["measurement_method"]
    req_terms = ["c1_precheck_runner.py", SCRATCH_PREFIX, "c1_output_guard.py", "O_CREAT|O_EXCL|O_NOFOLLOW",
                 "runner 내부에서만", "raw_exit_code"]
    req_checks = {t: (t in mm) for t in req_terms}
    inv_ok = item1.get("semantic_invariants") == EXPECTED_INVARIANTS
    top_inv_ok = cj.get("semantic_invariants") == EXPECTED_INVARIANTS
    md_text = (PKG / "01-PRE-A-28-CHECKLIST-R2.md").read_text(encoding="utf-8")
    md_inv_ok = all(f"`{k}={str(v).lower()}`" in md_text for k, v in EXPECTED_INVARIANTS.items())
    md_runner_ok = "c1_precheck_runner.py" in md_text and SCRATCH_PREFIX in md_text

    pc = positive_control_r1()
    result = {
        "record_type": "IAAS_C1_R2C_DIRECT_LEGACY_PRECHECK_CALL_CHECK_RESULT",
        "schema": "iaas-c1-r2c.direct-legacy-call-check.1",
        "generated_at_kst": kst_now(),
        "checker": SELF_REL,
        "addressed_findings": ["C1R1-N09"],
        "scope": {
            "package": str(PKG),
            "scanned_files": len(scanned),
            "scanned_file_list": scanned,
            "excluded": [SELF_REL, OUT_REL],
            "unit_definition": "JSON: 모든 문자열 leaf(JSON path). 그 밖: 각 행",
            "scratch_prefix": SCRATCH_PREFIX,
        },
        "rules": {
            "L1_APPROVED_SLOT_TARGET": "--out/--probe-dir 대상이 승인 결과 슬롯·승인 probe 슬롯 placeholder",
            "L2_FLAG_TARGET_NOT_SCRATCH": "--out/--probe-dir 뒤 60자 내 첫 절대경로가 전용 일회성 scratch 밖",
            "L3_PYTHON_LEGACY_COMMAND_WITHOUT_SCRATCH": "python3 ... readonly_precheck.py 명령 형태 + scratch 경로 부재",
            "L4_PRECHECK_WITH_CANDIDATE_RESULT_ROOT": "readonly_precheck.py와 후보 결과 루트(results) 공존",
        },
        "forbidden_hits": len(hits),
        "hits": hits[:100],
        "positive_control_r1": pc,
        "positive_requirements_item01": {
            "terms": req_checks,
            "all_terms_present": all(req_checks.values()),
            "semantic_invariants_item01_exact": inv_ok,
            "semantic_invariants_top_level_exact": top_inv_ok,
            "semantic_invariants_md_present": md_inv_ok,
            "md_mentions_runner_and_scratch": md_runner_ok,
        },
        "all_passed": (len(hits) == 0 and all(req_checks.values()) and inv_ok and top_inv_ok
                       and md_inv_ok and md_runner_ok and pc["detected"]),
        "boundary": {"approval_issued": False, "pre_a": "NOT_RUN", "real_663": "NOT_RUN",
                     "d03_isolated": True, "d03_mixed": False},
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"forbidden_hits": len(hits), "positive_control_r1_hits": pc["hits"],
                      "all_terms_present": all(req_checks.values()), "inv_ok": inv_ok,
                      "all_passed": result["all_passed"]}, ensure_ascii=False))
    if hits:
        for h in hits[:20]:
            print(json.dumps(h, ensure_ascii=False))
    return 0 if result["all_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
