#!/usr/bin/env python3
"""D-03 R3-B 신규 방어선 변이 검증 — 방어선별 1곳 치환 → 재빌드 → r3b_verify 실 PG18.7+HTTP → 원복 → 재빌드 → 지문 대조."""
import hashlib, json, os, re, subprocess, sys

BASE = "/workspace/.tmp/d03_r3b"
TREE = f"{BASE}/dart"
API = f"{TREE}/artifacts/api-server"
SRC = f"{API}/src/routes/admin/shared.ts"
OUT = f"{BASE}/results/r3b-mutations"
NODE = "/workspace/.tools/node22/bin/node"
os.makedirs(OUT, exist_ok=True)


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def walk(dir_path):
    out = []
    for root, dirs, files in os.walk(dir_path):
        dirs.sort()
        for name in sorted(files):
            full = os.path.join(root, name)
            if os.path.islink(full):
                continue
            out.append(os.path.relpath(full, dir_path))
    return sorted(out)


def normalized_dist_fingerprint():
    dist = f"{API}/dist"
    manifest = []
    for rel in walk(dist):
        with open(os.path.join(dist, rel), "rb") as f:
            buf = f.read()
        if re.search(r"\.m?js$", rel):
            text = buf.decode("utf-8", "replace")
            text = re.sub(r"version=\d{8}-\d{4} commit=[0-9a-f]+ buildTime=[^\"'\n]+", "STAMP", text)
            text = re.sub(r"20\d{2}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+09:00", "TIME", text)
            text = re.sub(r"commit=[0-9a-f]{7,40}", "commit=SHA", text)
            text = re.sub(r"20\d{2}\d{2}\d{2}-\d{4}", "VERSION", text)
            buf = text.encode("utf-8")
        manifest.append(f"{hashlib.sha256(buf).hexdigest()}  {rel}")
    return hashlib.sha256(("\n".join(manifest) + "\n").encode("utf-8")).hexdigest()


def build():
    r = subprocess.run([NODE, "./build.mjs"], cwd=API, capture_output=True, text=True, timeout=180)
    if r.returncode != 0:
        raise RuntimeError("build failed: " + (r.stderr or r.stdout)[-800:])


def run_verify(tag):
    env = dict(os.environ)
    env["R3B_PHASE"] = "post"
    r = subprocess.run([sys.executable, f"{BASE}/scripts/r2g_run.py", "script", "--tag", tag, "--file", "r3b_verify.mjs", "--timeout", "150"],
                       cwd=BASE, env=env, capture_output=True, text=True, timeout=240)
    with open(f"{OUT}/{tag}.run.log", "w") as f:
        f.write(r.stdout + "\n" + r.stderr)
    res_path = f"{BASE}/results/{tag}/r3b-verify.json"
    if not os.path.exists(res_path):
        return {"exitCode": r.returncode, "error": "no r3b-verify.json"}
    d = json.load(open(res_path))
    s = d.get("summary") or {}
    return {"exitCode": r.returncode, "total": s.get("total"), "pass": s.get("pass"), "fail": s.get("fail"),
            "checks": s.get("checks"), "checksPass": s.get("checksPass"), "failedCases": s.get("failedCases", [])}


A = "  if (previousVersion !== undefined) return correctionJsonMatches(storedExtracted, previousVersion);"
B = "  if (displayExtracted !== undefined && correctionJsonMatches(displayExtracted, previousExtracted)) return true;"
C = "  if (input.previousVersion !== undefined && isPlainJsonObject(input.previousExtracted)) {\n    return input.previousExtracted;\n  }"
D = "  const finalExtracted = input.storedOriginal !== undefined\n    ? applyIntentionalExtractionChanges(input.storedOriginal, deltaBaseline, extracted)\n    : extracted;"
E = "      if (Array.isArray(baseValue) && Array.isArray(draftValue) && Array.isArray(storedValue)"

MUTATIONS = [
    {"id": "R3B-MUT-01", "defense": "EXT-R2-07 previousVersion 정확 일치 전용 분기",
     "description": "previousVersion 분기를 무력화해 구 호환 경로(정확 또는 표시 투영 동등성)로 낙하시킨다",
     "find": A, "replace": "  if (false && previousVersion !== undefined) return correctionJsonMatches(storedExtracted, previousVersion);"},
    {"id": "R3B-MUT-02", "defense": "EXT-R2-07 원본 버전 우선(표시 폴백 금지)",
     "description": "previousVersion 불일치 시 표시 투영 동등성으로 대체 통과시킨다",
     "find": A, "replace": "  if (previousVersion !== undefined) return correctionJsonMatches(storedExtracted, previousVersion) || (displayExtracted !== undefined && correctionJsonMatches(displayExtracted, previousExtracted));"},
    {"id": "R3B-MUT-03", "defense": "EXT-R2-07 정규화 동등성 재허용 금지",
     "description": "previousVersion 불일치 시 normalizeExtractedTerms 동등성으로 대체 통과시킨다",
     "find": A, "replace": "  if (previousVersion !== undefined) return correctionJsonMatches(storedExtracted, previousVersion) || correctionJsonMatches(normalizeExtractedTerms(storedExtracted), normalizeExtractedTerms(previousVersion));"},
    {"id": "R3B-MUT-04", "defense": "EXT-R2-08 표시 초안 ↔ 저장 원본 경계(의도 변경만 반영)",
     "description": "prepareCorrection 최종본을 표시 초안(extracted) 그대로 되돌린다(역유입 재개)",
     "find": D, "replace": "  const finalExtracted = extracted;"},
    {"id": "R3B-MUT-05", "defense": "EXT-R2-08 중첩 의도 변경 재귀 병합(배열 원소)",
     "description": "객체 배열 원소의 재귀 델타 병합을 끄고 초안 배열로 통째 대체한다",
     "find": E, "replace": "      if (false && Array.isArray(baseValue) && Array.isArray(draftValue) && Array.isArray(storedValue)"},
    {"id": "R3B-MUT-06", "defense": "EXT-R2-08 편집 기준선 = 사용자가 본 표시 초안",
     "description": "신규 편집기 기준선을 previousExtracted 대신 저장 원본(storedExtracted)으로 오용한다",
     "find": C, "replace": "  if (input.previousVersion !== undefined && isPlainJsonObject(input.previousExtracted)) {\n    return input.storedExtracted;\n  }"},
    {"id": "R3B-MUT-07", "defense": "EXT-R2-07 구 클라이언트 표시 호환 경로",
     "description": "구 클라이언트(previousVersion 없음) 표시 투영 동등성 호환 경로를 제거한다",
     "find": B, "replace": "  if (false && displayExtracted !== undefined && correctionJsonMatches(displayExtracted, previousExtracted)) return true;"},
]

original = open(SRC, encoding="utf-8").read()
baseline_source = sha(SRC)
build()
baseline_dist = normalized_dist_fingerprint()

results = []
for m in MUTATIONS:
    if m["find"] not in original:
        raise SystemExit(f"{m['id']}: 치환 대상이 없다")
    mutated = original.replace(m["find"], m["replace"], 1)
    assert mutated != original
    with open(SRC, "w", encoding="utf-8") as f:
        f.write(mutated)
    build_error = None
    try:
        build()
    except Exception as e:
        build_error = str(e)
    tag = f"r3b-mut-{m['id'].lower()}"
    run = run_verify(tag) if build_error is None else {"error": "build failed"}
    # 원복 → 재빌드 → 지문 대조
    with open(SRC, "w", encoding="utf-8") as f:
        f.write(original)
    build()
    restored_source = sha(SRC) == baseline_source
    restored_dist = normalized_dist_fingerprint() == baseline_dist
    failed = run.get("failedCases") or []
    killed = build_error is None and bool(failed)
    results.append({
        "id": m["id"], "defense": m["defense"], "description": m["description"],
        "killed": killed, "verdict": "KILLED" if killed else "SURVIVED",
        "buildError": build_error, "run": run,
        "restore": {"sourceMatch": restored_source, "distFingerprintMatch": restored_dist, "distFingerprint": baseline_dist},
    })
    print(f"{m['id']}: {'KILLED' if killed else 'SURVIVED'} failedCases={failed} checks={run.get('checksPass')}/{run.get('checks')} restored src={restored_source} dist={restored_dist}", flush=True)

summary = {"baseline": {"sourceSha256": baseline_source, "distFingerprintNormalized": baseline_dist}, "results": results,
           "allKilled": all(r["killed"] for r in results), "allRestored": all(r["restore"]["sourceMatch"] and r["restore"]["distFingerprintMatch"] for r in results)}
with open(f"{OUT}/mutation-verification.json", "w", encoding="utf-8") as f:
    json.dump(summary, f, ensure_ascii=False, indent=1)
    f.write("\n")
print(json.dumps({"allKilled": summary["allKilled"], "allRestored": summary["allRestored"], "count": len(results)}, ensure_ascii=False))
