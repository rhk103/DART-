#!/usr/bin/env python3
"""D-03 P2-R4-A 방어선 변이 시험 — 신규 교정 방어선별 변이를 넣어 지정 시험이 실패(KILLED)하는지 확인하고 원복한다."""
import hashlib, json, os, re, subprocess, sys

TREE = "/workspace/.tmp/d03_r4g/dart"
API = os.path.join(TREE, "artifacts/api-server")
NODE = "/workspace/.tools/node22/bin/node"
OUT = sys.argv[1] if len(sys.argv) > 1 else "/workspace/.tmp/d03_r4g/results/mutations-r4a.json"
ZC = "test/d03-r4a-attribution-zc.test.mjs"
P2A = "test/d03-p2a-price-regression.test.mjs"

FILES = {
    "attr": "src/dart-bot/parse/table-event-attribution.ts",
    "doc": "src/dart-bot/parse/document-attribution.ts",
    "align": "src/dart-bot/parse/structured-align.ts",
}

MUTANTS = [
    {
        "id": "MUT-R4A-01",
        "defense": "EXT-R3-02 그룹 내부 명시적 충돌 쌍(A⊥C) 차단",
        "file": "attr",
        "old": "        if (rel === \"DIFFERENT_EVENT_PROVEN\") contradiction = true;",
        "new": "        if (false && rel === \"DIFFERENT_EVENT_PROVEN\") contradiction = true;",
        "tests": [ZC],
        "expect": ["ZC-01", "ZC-03", "ZC-14"],
    },
    {
        "id": "MUT-R4A-02",
        "defense": "EXT-R3-02 직접 근거 없는 중간 교량 표 차단(clique)",
        "file": "attr",
        "old": "        else if (rel !== \"SAME_EVENT_PROVEN\") bridge = true;",
        "new": "        else if (false && rel !== \"SAME_EVENT_PROVEN\") bridge = true;",
        "tests": [ZC],
        "expect": ["ZC-01 교량"],
    },
    {
        "id": "MUT-R4A-03",
        "defense": "EXT-R3-02 가격 충돌만으로 사건 동일성 확정 금지(COMPATIBLE_BUT_UNPROVEN)",
        "file": "attr",
        "old": "    if (b.price.has(key)) return \"COMPATIBLE_BUT_UNPROVEN\";",
        "new": "    if (b.price.has(key)) return \"SAME_EVENT_PROVEN\";",
        "tests": [ZC],
        "expect": ["ZC-04"],
    },
    {
        "id": "MUT-R4A-04",
        "defense": "EXT-R3-02/04 동일 라벨 다중 값 부분 겹침의 잔여 충돌 확인",
        "file": "attr",
        "old": "    if (setsEqual(aValues, bValues)) match = true;",
        "new": "    if (setsEqual(aValues, bValues) || [...aValues].some((value) => bValues.has(value))) match = true;",
        "tests": [ZC],
        "expect": ["ZC-09"],
    },
    {
        "id": "MUT-R4A-05",
        "defense": "EXT-R3-04 단위·통화 신원 분리(typed key)",
        "file": "attr",
        "old": "    const key = `${fieldRole}|${unit ?? \"\"}|${currency ?? \"\"}`;",
        "new": "    const key = `${fieldRole}`;",
        "tests": [ZC],
        "expect": ["ZC-06"],
    },
    {
        "id": "MUT-R4A-06",
        "defense": "EXT-R3-04 정정 후 열이 왼쪽인 표의 물리 열 값 사용",
        "file": "attr",
        "old": "    const afterIdx = afterIsRight ? valueCols[valueCols.length - 1]! : valueCols[0]!;",
        "new": "    const afterIdx = valueCols[valueCols.length - 1]!;",
        "tests": [ZC],
        "expect": ["ZC-07"],
    },
    {
        "id": "MUT-R4A-07",
        "defense": "EXT-R3-04 마지막 숫자 셀(비고 열) 대신 정정 후 물리 열 값 사용",
        "file": "attr",
        "old": "        pushFact(label, cells[afterCol] ?? \"\", \"AFTER\", r, afterCol);",
        "new": "        pushFact(label, cells[cells.length - 1] ?? \"\", \"AFTER\", r, afterCol);",
        "tests": [ZC],
        "expect": ["ZC-08"],
    },
    {
        "id": "MUT-R4A-08",
        "defense": "EXT-R3-03 실제 절 제목 경계로 정정사항 절 종료 판정(권한 전이 금지)",
        "file": "attr",
        "old": "    if (heading.correction) return !between.some((other) => headingClosesSection(other, heading));",
        "new": "    if (heading.correction) return true;",
        "tests": [ZC],
        "expect": ["ZC-11"],
    },
    {
        "id": "MUT-R4A-09",
        "defense": "EXT-R3-03 40줄 거리 휴리스틱 제거(절 안이면 40·41줄 동일)",
        "file": "attr",
        "old": "  for (let i = startLine - 1; i >= 0; i -= 1) {\n    if (lineInSpans(citationSpans, i)) continue;",
        "new": "  for (let i = startLine - 1; i >= Math.max(0, startLine - 40); i -= 1) {\n    if (lineInSpans(citationSpans, i)) continue;",
        "tests": [ZC],
        "expect": ["ZC-12"],
    },
    {
        "id": "MUT-R4A-10",
        "defense": "EXT-R3-03 unknown 증권 역할의 C1 금융 필드 공급 권한 우회 차단",
        "file": "attr",
        "old": "    const maySupplyFinancialFields = !excluded && candidate.securityRole !== \"unknown\";",
        "new": "    const maySupplyFinancialFields = !excluded;",
        "tests": [ZC],
        "expect": ["ZC-13"],
    },
    {
        "id": "MUT-R4A-11",
        "defense": "EXT-R3-03 C1 직접 연결도 사건 충돌 검사를 우회하지 않음",
        "file": "attr",
        "old": "      if (candidate.securityRole !== \"unknown\" && c1Conflict.has(candidate)) {",
        "new": "      if (false && candidate.securityRole !== \"unknown\" && c1Conflict.has(candidate)) {",
        "tests": [ZC],
        "expect": ["ZC-14"],
    },
    {
        "id": "MUT-R4A-12",
        "defense": "EXT-R3-03 문서 제목 일치만으로 인용 구역 해제 금지(정정사항 절 제목 인접 요구)",
        "file": "attr",
        "old": "  for (let i = span.startLine + 1; i <= Math.min(lines.length - 1, span.startLine + 8); i += 1) {\n    if (sectionHeadingOf(lines[i]?.text ?? \"\")?.correction === true) return true;\n  }\n  return false;",
        "new": "  return true;",
        "tests": [ZC],
        "expect": ["ZC-15"],
    },
    {
        "id": "MUT-R4A-13",
        "defense": "EXT-R3-05 물리 제거 표의 줄을 재매핑에서 제외(동일 행 문자열 보존)",
        "file": "doc",
        "old": "    if (removedLine.has(line.index)) return;",
        "new": "    if (false && removedLine.has(line.index)) return;",
        "tests": [ZC],
        "expect": ["ZC-16"],
    },
    {
        "id": "MUT-R4A-14",
        "defense": "EXT-R3-05 가격 정렬 현재 구역 인자 필수(전체 문서 폴백 금지)",
        "file": "align",
        "old": "  if (!issuePriceScope\n    || typeof issuePriceScope.scopeHtml !== \"string\"\n    || typeof issuePriceScope.scopeText !== \"string\"\n    || typeof issuePriceScope.scopeFullText !== \"string\") {\n    throw new Error(\"alignIssuePriceWithFunding: current-scope inputs (scopeHtml·scopeText·scopeFullText) are required — full-document fallback is forbidden (EXT-R3-05)\");\n  }",
        "new": "  if (!issuePriceScope || typeof issuePriceScope.scopeHtml !== \"string\") {\n    issuePriceScope = { scopeHtml: \"\", scopeText: \"\", scopeFullText: \"\" };\n  }",
        "tests": [ZC],
        "expect": ["ZC-17"],
    },
    {
        "id": "MUT-R4A-15",
        "defense": "EXT-R3-02 정체성 있는 클러스터에 대한 가격 전용 표의 가격 후보 결합(PR-Conflict 유지)",
        "file": "attr",
        "old": "    if (candidates.length === 1) cluster.attachedTo = candidates[0]!;",
        "new": "    if (false && candidates.length === 1) cluster.attachedTo = candidates[0]!;",
        "tests": [P2A],
        "expect": ["PR-Conflict"],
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
               DATABASE_URL="postgres://r4a:r4a@127.0.0.1:5497/r4a")
    r = subprocess.run([NODE, "--experimental-strip-types", "--test", *test_files],
                       cwd=API, env=env, capture_output=True, text=True, timeout=240)
    text = r.stdout + r.stderr
    failed = []
    for m in re.finditer(r"^not ok \d+ - (.+)$", text, re.M):
        failed.append(m.group(1).strip())
    return r.returncode, failed


build()
baseline_src = {k: sha(os.path.join(API, rel)) for k, rel in FILES.items()}
baseline_dist = snapshot_dist()
backups = {k: open(os.path.join(API, rel), "rb").read() for k, rel in FILES.items()}

results = []
for m in MUTANTS:
    path = os.path.join(API, FILES[m["file"]])
    text = open(path, encoding="utf-8").read()
    count = text.count(m["old"])
    if count != 1:
        results.append({"id": m["id"], "defense": m["defense"], "file": FILES[m["file"]], "status": "NOT_APPLIED",
                        "detail": f"old string occurrences={count}"})
        continue
    mutated = text.replace(m["old"], m["new"])
    open(path, "w", encoding="utf-8").write(mutated)
    try:
        build()
        rc, failed = run_tests(m["tests"])
        killed = rc != 0 and len(failed) > 0
        results.append({
            "id": m["id"], "defense": m["defense"], "file": FILES[m["file"]],
            "mutation": {"old": m["old"], "new": m["new"]},
            "tests": m["tests"], "expectedFailures": m["expect"],
            "testExitCode": rc, "failedTests": failed,
            "status": "KILLED" if killed else "SURVIVED",
        })
    finally:
        open(path, "wb").write(backups[m["file"]])

build()
restored_src = {k: sha(os.path.join(API, rel)) for k, rel in FILES.items()}
restored_dist = snapshot_dist()
restore = {
    "sourceRestored": restored_src == baseline_src,
    "distRestored": restored_dist == baseline_dist,
    "sourceHashes": restored_src,
    "distFileCount": len(restored_dist),
    "distManifestSha256": hashlib.sha256("".join(f"{k}:{v}\n" for k, v in sorted(restored_dist.items())).encode()).hexdigest(),
}
summary = {
    "total": len(results),
    "killed": sum(1 for r in results if r["status"] == "KILLED"),
    "survived": sum(1 for r in results if r["status"] == "SURVIVED"),
    "notApplied": sum(1 for r in results if r["status"] == "NOT_APPLIED"),
}
json.dump({"phase": "post-fix", "tree": TREE, "generatedAt": __import__("datetime").datetime.utcnow().isoformat() + "Z",
           "summary": summary, "restore": restore, "mutants": results}, open(OUT, "w"), ensure_ascii=False, indent=1)
print(json.dumps(summary, ensure_ascii=False), json.dumps({"sourceRestored": restore["sourceRestored"], "distRestored": restore["distRestored"]}))
for r in results:
    print(r["id"], r["status"], r.get("detail", ""), r.get("failedTests", "")[:4])
