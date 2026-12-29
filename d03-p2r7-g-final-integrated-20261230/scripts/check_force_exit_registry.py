#!/usr/bin/env python3
"""D-03 P2-R5-D / EXT-R4-M02 — `--test-force-exit` 누락 방지 '시험 등록 목록' 검사 스크립트.

용도: 전체 `node --test` 로그(TAP)와 시험 소스 트리를 대조해, force-exit 등으로 등록·실행되지 않은
시험이 있는지 검사한다. R4-G 실측 로그로 자체 검증도 수행한다.

사용:
  python3 check_force_exit_registry.py [--logs DIR] [--tree DIR] [--summary JSON] [--out JSON]
기본값은 R4-G 로그/재구성 트리(R5-D 실행 시). R5-G 에서는 --logs/--tree/--summary 를 바꿔 그대로 재사용.

검사 항목:
  C1  그룹 TAP 계획 `1..N` == 파싱된 `ok/not ok` 결과 수 == `# tests N` == summary counts.tests
  C2  4개 그룹 합계 == summary totals (tests/pass/fail/skip)
  C3  그룹별 등록 시험 파일 수(meta) 합 == 트리의 test/*.test.mjs 파일 수
  C4  정적 스캔: 최상위 `await import(` 를 가진 시험 파일 목록(= --test-force-exit 취약 파일)
  C5  취약 파일의 `test("...")` 선언 이름 전부가 로그 결과 이름에 존재(누락 0) —
      누락이 있으면 FORCE_EXIT_OR_REGISTRATION_OMISSION 으로 FAIL
  C6  (있으면) force-exit 비교 로그와 최종 로그의 시험 이름 multiset 차이를 기록
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

TAP_RESULT = re.compile(r"^(ok|not ok) (\d+) - (.+)$")
PLAN = re.compile(r"^1\.\.(\d+)$")
HASH_TESTS = re.compile(r"^# tests (\d+)$")
HASH_PASS = re.compile(r"^# pass (\d+)$")
HASH_FAIL = re.compile(r"^# fail (\d+)$")
META = re.compile(r"^group (\d+): (\d+) files \(of (\d+)\)$")
TOP_AWAIT_IMPORT = re.compile(r"^[^\s/#].*\bawait\s+import\(")
TEST_NAME = re.compile(r'^test\(\s*"((?:[^"\\]|\\.)+)"')


def parse_log(p: Path):
    names = []
    file_outcomes = {}
    plan = hash_tests = hash_pass = hash_fail = None
    nums = []
    for ln in p.read_text(encoding="utf-8", errors="replace").splitlines():
        m = TAP_RESULT.match(ln)
        if m:
            names.append(m.group(3).strip())
            nums.append(int(m.group(2)))
            if re.match(r"^test/.+\.test\.mjs$", m.group(3).strip()):
                file_outcomes[m.group(3).strip()] = (m.group(1) == "ok")
            continue
        m = PLAN.match(ln)
        if m:
            plan = int(m.group(1))
            continue
        m = HASH_TESTS.match(ln)
        if m:
            hash_tests = int(m.group(1))
            continue
        m = HASH_PASS.match(ln)
        if m:
            hash_pass = int(m.group(1))
            continue
        m = HASH_FAIL.match(ln)
        if m:
            hash_fail = int(m.group(1))
            continue
    ok = sum(1 for l in p.read_text(encoding="utf-8", errors="replace").splitlines() if l.startswith("ok "))
    notok = sum(1 for l in p.read_text(encoding="utf-8", errors="replace").splitlines() if l.startswith("not ok "))
    seq_ok = nums == list(range(1, len(nums) + 1))
    return {
        "plan": plan,
        "hashTests": hash_tests,
        "hashPass": hash_pass,
        "hashFail": hash_fail,
        "parsedCount": len(names),
        "ok": ok,
        "notOk": notok,
        "numberingSequential": seq_ok,
        "fileOutcomes": file_outcomes,
        "names": names,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--logs", default="/workspace/downloads/d03-p2r4-g-final-integrated-20261229/logs")
    ap.add_argument("--summary", default="/workspace/downloads/d03-p2r4-g-final-integrated-20261229/results/full-node-test-summary.json")
    ap.add_argument("--tree", default="/workspace/.tmp/d03_r5d/dart/artifacts/api-server")
    ap.add_argument("--out", default="/workspace/downloads/d03-p2r5-d-evidence-lineage-20261229/results/force-exit-registry-check.json")
    a = ap.parse_args()
    logs = Path(a.logs)
    tree = Path(a.tree)
    summary = json.loads(Path(a.summary).read_text(encoding="utf-8"))

    res = {"schema": "d03-p2r5d-ext-r4-m02-force-exit-registry-check-v1", "logs": str(logs), "tree": str(tree), "errors": [], "groups": []}
    total = Counter()
    all_names = []
    file_outcomes = {}
    for g in summary["groups"]:
        p = logs / Path(g["log"]).name
        pr = parse_log(p)
        exp = g["counts"]
        checks = {
            "planEqualsParsed": pr["plan"] == pr["parsedCount"],
            "parsedEqualsHashTests": pr["parsedCount"] == pr["hashTests"],
            "hashTestsEqualsSummary": pr["hashTests"] == exp["tests"],
            "passMatches": pr["hashPass"] == exp["pass"],
            "failMatches": pr["hashFail"] == exp["fail"],
        }
        if not all(checks.values()):
            res["errors"].append(f"group {g['group']}: {checks}")
        total.update({"tests": pr["parsedCount"], "pass": pr["hashPass"] or 0, "fail": pr["hashFail"] or 0, "skipped": exp["skipped"]})
        all_names += pr["names"]
        file_outcomes.update(pr["fileOutcomes"])
        res["groups"].append({"group": g["group"], "log": p.name, "plan": pr["plan"], "parsed": pr["parsedCount"], "hashTests": pr["hashTests"], "hashPass": pr["hashPass"], "hashFail": pr["hashFail"], "summaryCounts": exp, "checks": checks, "fileLevelSubtestResults": len(pr["fileOutcomes"])})

    t = summary["totals"]
    res["totals"] = {
        "tests": total["tests"], "pass": total["pass"], "fail": total["fail"], "skipped": total["skipped"],
        "equalsSummary": total["tests"] == t["tests"] and total["pass"] == t["pass"] and total["fail"] == t["fail"],
    }
    if not res["totals"]["equalsSummary"]:
        res["errors"].append("totals != summary totals")

    # C3 등록 시험 파일 수
    test_dir = tree / "test"
    test_files = sorted(p.name for p in test_dir.glob("*.test.mjs"))
    meta_files = 0
    meta_of = None
    for m in sorted(logs.glob("full-node-test-group_*.meta.txt")):
        mm = META.match(m.read_text(encoding="utf-8", errors="replace").strip())
        if mm:
            meta_files += int(mm.group(2))
            meta_of = int(mm.group(3))
    res["registry"] = {"testFilesOnDisk": len(test_files), "metaSum": meta_files, "metaOf": meta_of, "match": len(test_files) == meta_files == meta_of}
    if not res["registry"]["match"]:
        res["errors"].append(f"registry file count mismatch: disk={len(test_files)} metaSum={meta_files} of={meta_of}")

    # C4 정적 스캔
    flagged = []
    for p in sorted(test_dir.glob("*.test.mjs")):
        txt = p.read_text(encoding="utf-8", errors="replace").splitlines()
        if any(TOP_AWAIT_IMPORT.search(l) for l in txt):
            names = [m.group(1) for l in txt if (m := TEST_NAME.match(l))]
            flagged.append({"file": p.name, "declaredTestNames": len(names), "names": names})
    res["topLevelAwaitImportFiles"] = [f["file"] for f in flagged]

    # C5 취약 파일의 선언 시험이 로그에 모두 존재하는가
    #    파일 자체가 로드 실패(파일 수준 서브테스트 not ok, 예: DATABASE_URL 미설정)인 경우는
    #    시험 미등록이 아니라 모듈 로드 실패로 구분한다.
    name_counter = Counter(all_names)
    for f in flagged:
        key = "test/" + f["file"]
        load_failed = key in file_outcomes and file_outcomes[key] is False
        missing = [n for n in f["names"] if n not in name_counter]
        f["fileLevelOutcome"] = "not ok" if (key in file_outcomes and file_outcomes[key] is False) else ("ok" if key in file_outcomes else "absent")
        f["fileLoadFailed"] = bool(load_failed)
        f["missingFromLogs"] = missing
        f["allDeclaredSeen"] = len(missing) == 0
        if missing and not load_failed:
            res["errors"].append(f"declared tests missing from logs in {f['file']}: {len(missing)}")
    res["flaggedFileChecks"] = flagged
    res["fileLoadFailedFiles"] = sorted(k for k, v in file_outcomes.items() if v is False)
    res["fileLevelSubtestFiles"] = len(file_outcomes)

    # C6 force-exit 비교 로그
    fe = logs / "full-node-test-group_03.presplit-forceexit.log"
    if fe.exists():
        a1 = parse_log(logs / "full-node-test-group_03.log")
        a2 = parse_log(fe)
        c1, c2 = Counter(a1["names"]), Counter(a2["names"])
        missing = sorted((c1 - c2).elements())
        res["forceExitComparison"] = {
            "finalLogTests": a1["parsedCount"],
            "forceExitLogTests": a2["parsedCount"],
            "droppedCount": a1["parsedCount"] - a2["parsedCount"],
            "droppedTestNames": missing,
            "detected": a1["parsedCount"] != a2["parsedCount"],
        }
    res["ok"] = not res["errors"]
    Path(a.out).write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"ok": res["ok"], "errors": res["errors"], "totals": res["totals"], "registry": res["registry"], "topLevelAwaitImportFiles": res["topLevelAwaitImportFiles"]}, ensure_ascii=False))
    if "forceExitComparison" in res:
        print("forceExit", {k: v for k, v in res["forceExitComparison"].items() if k != "droppedTestNames"})
        for n in res["forceExitComparison"]["droppedTestNames"]:
            print("  dropped:", n)
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
