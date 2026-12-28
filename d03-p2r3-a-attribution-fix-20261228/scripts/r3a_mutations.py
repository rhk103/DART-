#!/usr/bin/env python3
"""D-03 P2-R3-A 방어선 변이 시험 — 신규 교정 방어선별 변이를 넣어 지정 시험이 실패(KILLED)하는지 확인하고 원복한다."""
import hashlib, json, os, re, shutil, subprocess, sys

TREE = "/workspace/.tmp/d03_r3a/dart"
API = os.path.join(TREE, "artifacts/api-server")
NODE = "/workspace/.tools/node22/bin/node"
OUT = sys.argv[1] if len(sys.argv) > 1 else "/workspace/.tmp/d03_r3a/mutations.json"

FILES = {
    "attr": "src/dart-bot/parse/table-event-attribution.ts",
    "doc": "src/dart-bot/parse/document-attribution.ts",
    "align": "src/dart-bot/parse/structured-align.ts",
    "issuance": "src/dart-bot/parse/structured-fields/issuance.ts",
}

MUTANTS = [
    {
        "id": "MUT-R3A-01",
        "defense": "EXT-R2-02 C1 직접 연결(in-correction-section) 필수",
        "file": "attr",
        "old": "const directCurrentCorrectionLink = correctionReport && inCorrectionSection;",
        "new": "const directCurrentCorrectionLink = correctionReport;",
        "expect": ["ZB-01", "ZB-05", "ZB-16"],
    },
    {
        "id": "MUT-R3A-02",
        "defense": "EXT-R2-03 C2 사건 그룹 유일성 검사",
        "file": "attr",
        "old": "      if (c2EventGroups > 1) {",
        "new": "      if (c2EventGroups > 999) {",
        "expect": ["ZB-06"],
    },
    {
        "id": "MUT-R3A-03",
        "defense": "EXT-R2-03 사건 그룹 판정(다른 사건 충돌 분리)",
        "file": "attr",
        "old": "  if (identityConflict || conflicts > 1) return false; // 명백히 다른 사건",
        "new": "  if (identityConflict || conflicts > 1) return true; // MUT: 충돌해도 같은 사건",
        "expect": ["ZB-06"],
    },
    {
        "id": "MUT-R3A-04",
        "defense": "EXT-R2-02 mixed 역할 차단(직접 연결 있어도 확정 금지)",
        "file": "attr",
        "old": "    if (candidate.securityRole === \"mixed\") {",
        "new": "    if (candidate.securityRole === \"mixed\" && !directCurrentCorrectionLink) {",
        "expect": ["ZB-03"],
    },
    {
        "id": "MUT-R3A-05",
        "defense": "EXT-R2-04 줄 매핑 실패 물리 표 차단(excluded/maySupply)",
        "file": "attr",
        "old": "        evidence,\n        excluded: true,\n        lineRangeKnown: false,\n        physicalRangeKnown: true,\n        currentEventProven: false,\n        maySupplyFinancialFields: false,",
        "new": "        evidence,\n        excluded: false,\n        lineRangeKnown: false,\n        physicalRangeKnown: true,\n        currentEventProven: false,\n        maySupplyFinancialFields: true,",
        "expect": ["ZB-10"],
    },
    {
        "id": "MUT-R3A-06",
        "defense": "EXT-R2-04 HTML 물리 범위 차단(buildCurrentScopeHtml)",
        "file": "doc",
        "old": "    .filter((entry) => entry.maySupplyFinancialFields === false || entry.excluded === true)\n    .map((entry) => ({ start: entry.outerStart, end: entry.outerEnd }))",
        "new": "    .filter((entry) => false)\n    .map((entry) => ({ start: entry.outerStart, end: entry.outerEnd }))",
        "expect": ["ZB-10"],
    },
    {
        "id": "MUT-R3A-07",
        "defense": "EXT-R2-05 CURRENT_SHARE_PRICE_STRUCTURE_RE '의' 허용",
        "file": "attr",
        "old": "const CURRENT_SHARE_PRICE_STRUCTURE_RE = /^(?:\\|\\s*)?(?:\\d+(?:-\\d+)?\\.\\s*)?신주의?\\s*발행가액\\s*(?:\\||$|\\()|^\\|.*신주의?\\s*발행가액/;",
        "new": "const CURRENT_SHARE_PRICE_STRUCTURE_RE = /^(?:\\|\\s*)?(?:\\d+(?:-\\d+)?\\.\\s*)?신주\\s*발행가액\\s*(?:\\||$|\\()|^\\|.*신주\\s*발행가액/;",
        "expect": ["ZB-12"],
    },
    {
        "id": "MUT-R3A-08",
        "defense": "EXT-R2-06 전체 문서 폴백 스코프 텍스트(현재 사건 구역만)",
        "file": "align",
        "old": "  const evidenceText = options.scopeText ?? documentText;",
        "new": "  const evidenceText = documentText;",
        "expect": ["FB-02", "FB-05"],
    },
    {
        "id": "MUT-R3A-09",
        "defense": "EXT-R2-02·ZB-09·ZB-14 정정 신호 인용 구역 격리",
        "file": "attr",
        "old": "  for (const line of lines) {\n    if (baseSpans.some((span) => line.index >= span.startLine && line.index <= span.endLine)) continue;\n    const text = line.text;\n    if (CORRECTION_DOCUMENT_SIGNAL_RE.test(text)) return true;",
        "new": "  for (const line of lines) {\n    const text = line.text;\n    if (CORRECTION_DOCUMENT_SIGNAL_RE.test(text)) return true;",
        "expect": ["ZB-09", "ZB-14"],
    },
    {
        "id": "MUT-R3A-10",
        "defense": "EXT-R2-02 비발행 사건 정정문서 차단(E1)",
        "file": "attr",
        "old": "    } else if (docEvent === \"other\") {\n      // (E1) 문서가 증권 발행이 아닌 다른 사건(분할·합병 등)이고 직접 정정 연결도 없다.\n      decision = \"OTHER_EVENT\";",
        "new": "    } else if (docEvent === \"other\" && correctionReport) {\n      decision = \"CURRENT_EVENT\";\n      reasons.push(\"mut-other-event-promoted\");\n    } else if (docEvent === \"other\") {\n      // (E1) 문서가 증권 발행이 아닌 다른 사건(분할·합병 등)이고 직접 정정 연결도 없다.\n      decision = \"OTHER_EVENT\";",
        "expect": ["ZB-02"],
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
    r = subprocess.run([NODE, "./build.mjs"], cwd=API, env=env, capture_output=True, text=True, timeout=180)
    if r.returncode != 0:
        raise RuntimeError("build failed: " + (r.stdout + r.stderr)[-1000:])

def run_tests():
    env = dict(os.environ, PATH="/workspace/.tools/node22/bin:" + os.environ.get("PATH", ""), NODE_ENV="test",
               DATABASE_URL="postgres://r3a:r3a@127.0.0.1:5497/r3a")
    r = subprocess.run([NODE, "--test", "test/d03-r3a-attribution-fallback.test.mjs"],
                       cwd=API, env=env, capture_output=True, text=True, timeout=180)
    text = r.stdout + r.stderr
    failed = []
    for m in re.finditer(r"^not ok \d+ - ((?:ZB|FB)-\d+)", text, re.M):
        failed.append(m.group(1))
    return r.returncode, sorted(set(failed))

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
        rc, failed = run_tests()
        killed = rc != 0 and len(failed) > 0
        results.append({
            "id": m["id"], "defense": m["defense"], "file": FILES[m["file"]],
            "mutation": {"old": m["old"], "new": m["new"]},
            "expectedFailures": m["expect"], "testExitCode": rc, "failedTests": failed,
            "status": "KILLED" if killed else "SURVIVED",
        })
    finally:
        open(path, "wb").write(backups[m["file"]])

# 원복 확인 — 소스·dist 지문이 변이 전과 완전히 같아야 한다.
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
    print(r["id"], r["status"], r.get("failedTests"))
