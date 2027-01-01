#!/usr/bin/env python3
"""D-03 P2-R5-A 신규 방어선 변이 시험 — 교정 방어선별 변이를 넣어 신규/지정 시험이 실패(KILLED)하는지 확인하고 원복한다.
Usage: python3 run_r5a_mutations.py <out.json>
"""
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys

TREE = "/workspace/.tmp/d03_r10g/dart"
API = os.path.join(TREE, "artifacts/api-server")
NODE = "/workspace/.tools/node22/bin/node"
ART = "/workspace/downloads/d03-p2r5-g-final-integrated-20261229"
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ART, "results/mutations-r5a.json")
R5A = "test/d03-r5a-financial-cell-authority.test.mjs"
ZC = "test/d03-r4a-attribution-zc.test.mjs"
P2A = "test/d03-p2a-price-regression.test.mjs"
FIXTURE_SCRIPT = "/workspace/.tmp/d03_r10g/scripts/m1-m18-equivalent-fixtures.mjs"

FILES = {
    "attr": "src/dart-bot/parse/table-event-attribution.ts",
    "doc": "src/dart-bot/parse/document-attribution.ts",
    "issuance": "src/dart-bot/parse/structured-fields/issuance.ts",
    "funding": "src/dart-bot/parse/structured-fields/funding.ts",
    "conversion": "src/dart-bot/parse/structured-fields/conversion.ts",
    "assemble": "src/dart-bot/parse/structured-assemble.ts",
}

MUTANTS = [
    {
        "id": "MUT-R5A-01",
        "defense": "EXT-R4-02 정정 후 열 왼쪽(반전) 표의 물리 열 선택",
        "file": "attr",
        "old": '        : ["AFTER", "BEFORE"];',
        "new": '        : ["BEFORE", "AFTER"];',
        "tests": [R5A, ZC],
        "expect": ["ZD-01", "ZD-07", "ZC-07"],
    },
    {
        "id": "MUT-R5A-02",
        "defense": "EXT-R4-02 물리 셀 정정 전/후 리비전 귀속",
        "file": "attr",
        "old": 'revisionSide: side === "BEFORE" ? "BEFORE" : "AFTER",',
        "new": 'revisionSide: "AFTER",',
        "tests": [R5A],
        "expect": ["ZD-02", "ZD-05"],
    },
    {
        "id": "MUT-R5A-03",
        "defense": "EXT-R4-02 newShares 공급원을 물리 셀 증거로 고정(텍스트 마지막 숫자 재선택 금지)",
        "file": "issuance",
        "old": "      if (confirmedShareCells.length > 0) {",
        "new": "      if (false && confirmedShareCells.length > 0) {",
        "tests": [R5A, ZC],
        "expect": ["ZD-01", "ZD-11", "ZC-07"],
    },
    {
        "id": "MUT-R5A-04",
        "defense": "EXT-R4-02 fundingAmount 공급원을 물리 셀 증거로 고정(비고·정정 전 승격 금지)",
        "file": "funding",
        "old": "      if (purposeEvidence) {\n        if (purposeEvidence.total !== null && purposeEvidence.total > 0) return { value: purposeEvidence.total, index: -1, role: \"purpose_table\" as const };\n        return null;\n      }",
        "new": "      if (false && purposeEvidence) {\n        if (purposeEvidence.total !== null && purposeEvidence.total > 0) return { value: purposeEvidence.total, index: -1, role: \"purpose_table\" as const };\n        return null;\n      }",
        "tests": [R5A],
        "expect": ["ZD-03", "ZD-09", "ZD-10"],
    },
    {
        "id": "MUT-R5A-05",
        "defense": "EXT-R4-02 비고 열(데이터 그룹 밖 잔여 셀) AFTER 승격 금지",
        "file": "attr",
        "edits": [
            ["        if (inRemark && !inBefore && !inAfter) continue;", "        if (false && inRemark && !inBefore && !inAfter) continue;"],
            ["        const side: EventRevisionSide | null = inAfter && !inBefore ? \"AFTER\" : inBefore && !inAfter ? \"BEFORE\" : null;", "        const side: EventRevisionSide | null = inAfter && !inBefore ? \"AFTER\" : inBefore && !inAfter ? \"BEFORE\" : inRemark ? \"AFTER\" : null;"],
        ],
        "tests": [R5A, ZC],
        "fixtureCheck": True,
        "expect": ["ZD-03", "ZC-08", "M18-REMARK"],
    },
    {
        "id": "MUT-R5A-06",
        "defense": "EXT-R4-03 가격 전용 후보(priceCandidate)는 금융정보 공급 권한 없음(PRICE_CONFLICT_ONLY)",
        "file": "attr",
        "old": '  if (priceCandidate) return "PRICE_CONFLICT_ONLY";',
        "new": '  if (priceCandidate) return "CONFIRMED";',
        "tests": [R5A],
        "expect": ["PA-01", "PA-03", "PA-05"],
    },
    {
        "id": "MUT-R5A-07",
        "defense": "EXT-R4-03 금융 공급 구역은 CONFIRMED 표만(후보·역할 미상 제외)",
        "file": "doc",
        "old": '  if (authority !== undefined) return authority !== "CONFIRMED";',
        "new": "  if (authority !== undefined) return false;",
        "tests": [R5A],
        "expect": ["PA-02", "PA-06"],
    },
    {
        "id": "MUT-R5A-08",
        "defense": "EXT-R4-03 가격 충돌 검사에만 후보 표 근거를 결합(PR-Conflict 보류 유지)",
        "file": "assemble",
        "old": "      ...collectConflictOnlyTablePriceEvidence(state.mainDoc, state.attribution, state.scopeIdentity, { equityRightsIssue: true }),",
        "new": "      // mutated: conflict-only evidence removed",
        "tests": [R5A, P2A],
        "expect": ["PA-05", "PR-Conflict"],
    },
    {
        "id": "MUT-R5A-09",
        "defense": "EXT-R4-04 단일 수치 일치만으로 동일 사건 확정 금지(SAME_EVENT_UNPROVEN_NUMERIC)",
        "file": "attr",
        "old": '    return "SAME_EVENT_UNPROVEN_NUMERIC";',
        "new": '    return "SAME_EVENT_PROVEN";',
        "tests": [R5A],
        "expect": ["R4-04-A", "R4-04-B", "C1C2-04"],
    },
    {
        "id": "MUT-R5A-10",
        "defense": "EXT-R4-04 주식수 단독 일치는 산술 교차검증이 있을 때만 입증",
        "file": "attr",
        "old": '      if (corroborated) return "SAME_EVENT_PROVEN";',
        "new": '      if (false && corroborated) return "SAME_EVENT_PROVEN";',
        "tests": [R5A],
        "expect": ["C1C2-06", "ZD-01"],
    },
    {
        "id": "MUT-R5A-11",
        "defense": "EXT-R4-06 C1 같은 절 표도 C2 와 같은 사건 그룹 검증을 거침",
        "file": "attr",
        "old": "      if (c1Group && !c1Group.ok) {",
        "new": "      if (false && c1Group && !c1Group.ok) {",
        "tests": [R5A],
        "expect": ["C1C2-02", "C1C2-04"],
    },
    {
        "id": "MUT-R5A-12",
        "defense": "EXT-R4-06 정정사항 절 식별자(같은 절끼리만 그룹 검증, 다른 절 과잉 충돌 금지)",
        "file": "attr",
        "old": '      return { sectionId: `heading-line:${i}`, via: "heading" };',
        "new": '      return { sectionId: "heading-line:0", via: "heading" };',
        "tests": [R5A],
        "expect": ["C1C2-01"],
    },
    {
        "id": "MUT-R5A-13",
        "defense": "EXT-R4-06 표 내부 `정정사항` 문자열은 비교 머리글 앞줄에서만 절 연결 인정",
        "file": "attr",
        "old": "  if (firstRevisionLine >= 0) {\n    for (let i = startLine; i < firstRevisionLine; i += 1) {\n      const text = lines[i]!.text;\n      if (REVISION_ROW_TOKEN_RE.test(text)) continue;",
        "new": "  if (firstRevisionLine >= 0) {\n    for (let i = startLine; i <= endLine; i += 1) {\n      const text = lines[i]!.text;\n      if (false && REVISION_ROW_TOKEN_RE.test(text)) continue;",
        "tests": [R5A],
        "expect": ["C1C2-03"],
    },
    {
        "id": "MUT-R5A-14",
        "defense": "EXT-R4-02 반전 정정표의 newShares 를 텍스트 휴리스틱으로 뒤집지 않음",
        "file": "conversion",
        "old": "    if (hasConfirmedShareEvidence) return shares;",
        "new": "    if (false && hasConfirmedShareEvidence) return shares;",
        "tests": [R5A],
        "expect": ["ZD-01", "ZD-07", "ZD-11"],
    },
    {
        "id": "MUT-R5A-15",
        "defense": "M1-MUT 통화·원화 환산 근거 연결(fundingValue = amount × exchangeRate)",
        "file": "funding",
        "old": "fundingValue = Math.round(amount * exchangeRate);",
        "new": "fundingValue = amount;",
        "tests": [],
        "fixtureCheck": True,
        "expect": ["M1-CURRENT"],
    },
]


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def norm_dist_file(path):
    data = open(path, "rb").read()
    data = re.sub(rb"\d{8}-\d{4}", b"BUILDVER", data)
    data = re.sub(rb"20\d{2}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+09:00", b"BUILDTIME", data)
    return hashlib.sha256(data).hexdigest()


def snapshot_dist():
    out = {}
    dist = os.path.join(API, "dist")
    for root, _dirs, files in os.walk(dist):
        for name in sorted(files):
            p = os.path.join(root, name)
            out[os.path.relpath(p, dist)] = norm_dist_file(p)
    return out


def build():
    env = dict(os.environ, PATH="/workspace/.tools/node22/bin:" + os.environ.get("PATH", ""))
    r = subprocess.run([NODE, "./build.mjs"], cwd=API, env=env, capture_output=True, text=True, timeout=240)
    if r.returncode != 0:
        raise RuntimeError("build failed: " + (r.stdout + r.stderr)[-1000:])


def run_tests(test_files):
    env = dict(os.environ, PATH="/workspace/.tools/node22/bin:" + os.environ.get("PATH", ""), NODE_ENV="test",
               DATABASE_URL="postgres://r5g:r5g@127.0.0.1:5499/r5g")
    r = subprocess.run([NODE, "--experimental-strip-types", "--test", *test_files],
                       cwd=API, env=env, capture_output=True, text=True, timeout=240)
    text = r.stdout + r.stderr
    failed = []
    for m in re.finditer(r"^not ok \d+ - (.+)$", text, re.M):
        failed.append(m.group(1).strip())
    return r.returncode, failed


def run_fixture_script():
    env = dict(os.environ, PATH="/workspace/.tools/node22/bin:" + os.environ.get("PATH", ""), NODE_ENV="test",
               DATABASE_URL="postgres://r5g:r5g@127.0.0.1:5499/r5g")
    out_tmp = "/workspace/.tmp/d03_r10g/run/mutation-fixture-check.json"
    r = subprocess.run([NODE, FIXTURE_SCRIPT, TREE, out_tmp], cwd=API, env=env, capture_output=True, text=True, timeout=240)
    text = r.stdout + r.stderr
    failed = []
    for m in re.finditer(r"^not ok - (\S+) - (.+)$", text, re.M):
        failed.append(f"{m.group(1)}: {m.group(2)}")
    return r.returncode, failed


build()
baseline_src = {k: sha(os.path.join(API, rel)) for k, rel in FILES.items()}
baseline_dist = snapshot_dist()
baseline_tests_rc, baseline_tests_failed = run_tests([R5A, ZC, P2A])
baseline_fixture_rc, baseline_fixture_failed = run_fixture_script()
backups = {k: open(os.path.join(API, rel), "rb").read() for k, rel in FILES.items()}

results = []
for m in MUTANTS:
    path = os.path.join(API, FILES[m["file"]])
    text = open(path, encoding="utf-8").read()
    edits = m.get("edits") or [[m["old"], m["new"]]]
    bad = [(old, text.count(old)) for old, _new in edits if text.count(old) != 1]
    if bad:
        results.append({"id": m["id"], "defense": m["defense"], "file": FILES[m["file"]], "status": "NOT_APPLIED",
                        "detail": f"old string occurrences={bad}"})
        continue
    mutated = text
    for old, new in edits:
        mutated = mutated.replace(old, new, 1)
    open(path, "w", encoding="utf-8").write(mutated)
    try:
        build()
        rc, failed = run_tests(m["tests"]) if m["tests"] else (0, [])
        fixture_rc, fixture_failed = (run_fixture_script() if m.get("fixtureCheck") else (0, []))
        all_failed = failed + fixture_failed
        killed = (rc != 0 or fixture_rc != 0) and len(all_failed) > 0
        results.append({
            "id": m["id"], "defense": m["defense"], "file": FILES[m["file"]],
            "mutation": ({"edits": edits} if m.get("edits") else {"old": m["old"], "new": m["new"]}),
            "tests": m["tests"], "fixtureCheck": bool(m.get("fixtureCheck")),
            "expectedFailures": m["expect"],
            "testExitCode": rc, "fixtureExitCode": fixture_rc,
            "failedTests": all_failed,
            "status": "KILLED" if killed else "SURVIVED",
        })
    finally:
        open(path, "wb").write(backups[m["file"]])

build()
restored_src = {k: sha(os.path.join(API, rel)) for k, rel in FILES.items()}
restored_dist = snapshot_dist()
restored_tests_rc, restored_tests_failed = run_tests([R5A, ZC, P2A])
restored_fixture_rc, restored_fixture_failed = run_fixture_script()
restore = {
    "sourceRestored": restored_src == baseline_src,
    "distRestored": restored_dist == baseline_dist,
    "sourceHashes": restored_src,
    "distFileCount": len(restored_dist),
    "distManifestSha256": hashlib.sha256("".join(f"{k}:{v}\n" for k, v in sorted(restored_dist.items())).encode()).hexdigest(),
    "baselineTestsPass": baseline_tests_rc == 0 and not baseline_tests_failed,
    "restoredTestsPass": restored_tests_rc == 0 and not restored_tests_failed,
    "baselineFixturesPass": baseline_fixture_rc == 0 and not baseline_fixture_failed,
    "restoredFixturesPass": restored_fixture_rc == 0 and not restored_fixture_failed,
}
summary = {
    "total": len(results),
    "killed": sum(1 for r in results if r["status"] == "KILLED"),
    "survived": sum(1 for r in results if r["status"] == "SURVIVED"),
    "notApplied": sum(1 for r in results if r["status"] == "NOT_APPLIED"),
}
json.dump({"phase": "post-fix", "tree": TREE,
           "generatedAt": datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z"),
           "summary": summary, "restore": restore, "mutants": results},
          open(OUT, "w"), ensure_ascii=False, indent=1)
print(json.dumps(summary, ensure_ascii=False),
      json.dumps({"sourceRestored": restore["sourceRestored"], "distRestored": restore["distRestored"],
                  "restoredTestsPass": restore["restoredTestsPass"], "restoredFixturesPass": restore["restoredFixturesPass"]}))
for r in results:
    print(r["id"], r["status"], r.get("detail", ""), [f[:60] for f in r.get("failedTests", [])][:4])
