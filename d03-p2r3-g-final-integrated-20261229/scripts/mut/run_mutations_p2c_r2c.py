#!/usr/bin/env python3
import json, os, subprocess, hashlib, shutil, sys

ROOT = "/workspace/.tmp/d03_r3g/dart/artifacts/api-server"
ENV = dict(os.environ, PATH="/workspace/.tools/node22/bin:" + os.environ.get("PATH", ""), NODE_ENV="test",
           DATABASE_URL="postgres://p2c:p2c@127.0.0.1:5498/p2c")

MUTATIONS = [
    {
        "id": "P2C-MUT-01", "target": "EXT-P1-04", "file": "src/dart-bot/service.ts",
        "desc": "보류 회차 부분 일치(포함) 시 발행명칭 전체 삭제로 되돌림",
        "old": "      const strippedName = stripWithheldRoundFromIssuanceName(extracted.exactIssuanceName, roundToken);",
        "new": "      const strippedName = extracted.exactIssuanceName.includes(roundToken) ? null : extracted.exactIssuanceName;",
    },
    {
        "id": "P2C-MUT-02", "target": "EXT-P1-05", "file": "src/dart-bot/parse/recipient-projection-authority.ts",
        "desc": "SAME_EVENT_REFRESH 미입증 회차 자기강화 차단 무력화",
        "old": "    if (!incomingProven && !storedProven && (incomingConcrete || storedConcrete)) {",
        "new": "    if (false && !incomingProven && !storedProven && (incomingConcrete || storedConcrete)) {",
    },
    {
        "id": "P2C-MUT-03", "target": "EXT-P1-05", "file": "src/dart-bot/service.ts",
        "desc": "새 판독 미입증 회차가 저장본 정본(PROVEN) 근거를 격하하도록 되돌림",
        "old": "      ...(incomingRoundEvidence.value !== null ? {\n        roundEvidence: incomingRoundEvidence.confidence !== \"PROVEN\" && storedRoundEvidenceForAuthority.confidence === \"PROVEN\"\n          ? storedRoundEvidenceForAuthority\n          : incomingRoundEvidence,\n        roundAuthority: incomingRoundEvidence.confidence !== \"PROVEN\" && storedRoundEvidenceForAuthority.confidence === \"PROVEN\"\n          ? deriveRoundAuthority(storedRoundEvidenceForAuthority)\n          : incomingRoundAuthority,",
        "new": "      ...(incomingRoundEvidence.value !== null ? {\n        roundEvidence: incomingRoundEvidence,\n        roundAuthority: incomingRoundAuthority,",
    },
    {
        "id": "P2C-MUT-04", "target": "EXT-P1-05", "file": "src/dart-bot/attachment-inheritance.ts",
        "desc": "[첨부정정] 상속 미입증 회차 가드 제거",
        "old": "    if (sourceRoundUnproven && field === \"issueRound\") continue;\n    if (sourceRoundUnproven && field === \"exactIssuanceName\" && typeof value === \"string\") {\n      value = stripWithheldRoundFromIssuanceName(value, sourceRoundEvidence.value);\n    }",
        "new": "",
    },
    {
        "id": "P2C-MUT-05", "target": "EXT-P1-06", "file": "src/dart-bot/parse/recipient-projection-authority.ts",
        "desc": "물리 행 키 불일치를 index·이름 fallback 으로 되살리도록 되돌림",
        "old": "    if (candidateKey !== null && anyRowKeyed) {",
        "new": "    if (false && candidateKey !== null && anyRowKeyed) {",
    },
    {
        "id": "P2C-MUT-06", "target": "EXT-P1-06", "file": "src/dart-bot/parse/recipient-projection-authority.ts",
        "desc": "그룹·사건 총액 소유권 공개 상태(HELD) 검사 제거",
        "old": "    if ((ownership === \"GROUP_TOTAL\" || ownership === \"EVENT_TOTAL\") && c.amountStatus !== \"HELD\") {",
        "new": "    if (false && (ownership === \"GROUP_TOTAL\" || ownership === \"EVENT_TOTAL\") && c.amountStatus !== \"HELD\") {",
    },
    {
        "id": "P2C-MUT-07", "target": "EXT-P1-06", "file": "src/dart-bot/parse/recipient-projection-authority.ts",
        "desc": "물리 키 일치 시 이름 독립 근거 충돌 검사 제거",
        "old": "      if (cName && rowName && compactName(cName) !== compactName(rowName)) {",
        "new": "      if (false && cName && rowName && compactName(cName) !== compactName(rowName)) {",
    },
    {
        "id": "P2C-MUT-08", "target": "EXT-P1-07", "file": "src/dart-bot/power-map-backfill.ts",
        "desc": "내부 재저장 경로 상태·후보 쌍 정합(reconcile) 제거",
        "old": "  return reconcileInternalAmountEvidence(merged);\n}",
        "new": "  return merged;\n}",
    },
    {
        "id": "P2C-MUT-09", "target": "EXT-P1-07", "file": "src/dart-bot/parse/recipient-projection-authority.ts",
        "desc": "내부 재저장 보존 헬퍼(preserveInternalAmountEvidence) 무력화",
        "old": "  if (targetRecord.amountCandidates === undefined && Array.isArray(src.amountCandidates)) {\n    targetRecord.amountCandidates = JSON.parse(JSON.stringify(src.amountCandidates));\n  }",
        "new": "  if (false && targetRecord.amountCandidates === undefined && Array.isArray(src.amountCandidates)) {\n    targetRecord.amountCandidates = JSON.parse(JSON.stringify(src.amountCandidates));\n  }",
    },
    {
        "id": "P2C-MUT-10", "target": "D03-FU-03", "file": "src/dart-bot/parse/structured-context.ts",
        "desc": "표 문맥 증거 검사(termsContextIsCurrent) 무력화",
        "old": "    if (!termsContextIsCurrent(tableRoundContext, tableKind ?? tableRoundContextKind)) return false;",
        "new": "    if (false && !termsContextIsCurrent(tableRoundContext, tableKind ?? tableRoundContextKind)) return false;",
    },
]

def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()

def build():
    r = subprocess.run(["node", "./build.mjs"], cwd=ROOT, env=ENV, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("build failed: " + r.stderr[-500:])

def run_tests():
    r = subprocess.run(["node", "--test", "test/d03-p2c-identity-evidence.test.mjs"], cwd=ROOT, env=ENV, capture_output=True, text=True)
    out = r.stdout + r.stderr
    fails = [l.split(" - ", 1)[1] for l in out.splitlines() if l.startswith("not ok ")]
    import re
    m = re.search(r"^# pass (\d+)", out, re.M); p = int(m.group(1)) if m else None
    m = re.search(r"^# fail (\d+)", out, re.M); f = int(m.group(1)) if m else None
    return p, f, fails

build()
base_client = sha(os.path.join(ROOT, "dist/dart-bot/dart-client.mjs"))
base_service = sha(os.path.join(ROOT, "dist/dart-bot/service.mjs"))
base_auth = sha(os.path.join(ROOT, "dist/dart-bot/parse/recipient-projection-authority.mjs"))
results = []
for m in MUTATIONS:
    path = os.path.join(ROOT, m["file"])
    orig = open(path, "r", encoding="utf-8").read()
    orig_sha = hashlib.sha256(orig.encode()).hexdigest()
    if m["old"] not in orig:
        raise RuntimeError(f"{m['id']}: old string not found")
    mutated = orig.replace(m["old"], m["new"], 1)
    try:
        open(path, "w", encoding="utf-8").write(mutated)
        build()
        p, f, fails = run_tests()
        killed = (f is not None and f > 0)
        results.append({**m, "pass": p, "fail": f, "killed": killed,
                        "killedBy": fails[:5], "restoreOk": None,
                        "origSha256": orig_sha})
    finally:
        open(path, "w", encoding="utf-8").write(orig)
    restore_sha = hashlib.sha256(open(path, "rb").read()).hexdigest()
    results[-1]["restoreOk"] = restore_sha == orig_sha
    build()
    results[-1]["distRestored"] = (
        sha(os.path.join(ROOT, "dist/dart-bot/dart-client.mjs")) == base_client
        and sha(os.path.join(ROOT, "dist/dart-bot/service.mjs")) == base_service
        and sha(os.path.join(ROOT, "dist/dart-bot/parse/recipient-projection-authority.mjs")) == base_auth
    )
p, f, fails = run_tests()
print(json.dumps({"baselineRun": {"pass": p, "fail": f}, "results": results}, ensure_ascii=False, indent=2))
json.dump({"baselineRun": {"pass": p, "fail": f}, "results": results}, open("/workspace/.tmp/d03_r3g/results/p2c-mutations/p2c-mutations-final.json", "w"), ensure_ascii=False, indent=2)
