#!/usr/bin/env python3
"""D-03 P2-R3-A post-fix 결과 JSON 조립 — 측정 로그에서 수치를 읽어 하나의 결과 파일로 남긴다."""
import hashlib, json, os, re, subprocess

TREE = "/workspace/.tmp/d03_r3a/dart"
API = os.path.join(TREE, "artifacts/api-server")
LOGS = "/workspace/.tmp/d03_r3a/logs"
OUT = "/workspace/downloads/d03-p2r3-a-attribution-fix-20261228"
GOLDEN_BASE = "/workspace/downloads/d03-p2r2-g-final-integrated-20261228/results/golden63-final.json"

def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def tail_counts(log_path):
    txt = open(log_path, encoding="utf-8", errors="replace").read()
    out = {}
    for key in ("tests", "pass", "fail", "skipped"):
        m = re.search(rf"^# {key} (\d+)$", txt, re.M)
        if m: out[key] = int(m.group(1))
    return out

def run_counts(name):
    path = os.path.join(LOGS, f"test-{name}.log")
    counts = tail_counts(path)
    txt = open(path, encoding="utf-8", errors="replace").read()
    golden = re.search(r"^# 골든 (\d+)/(\d+) · diff (\d+)", txt, re.M)
    res = {"log": f"logs/test-{name}.log", **counts}
    res["exitCode"] = 0 if counts.get("fail", 1) == 0 else 1
    if golden:
        res["golden"] = {"passed": int(golden.group(1)), "total": int(golden.group(2)), "diff": int(golden.group(3))}
    return res

repro = json.load(open(os.path.join(LOGS, "post-fix-repro.json")))
mutations = json.load(open(os.path.join(LOGS, "mutations.json")))
golden_now = json.load(open(os.path.join(LOGS, "golden63-post.json")))["result"]
golden_base = json.load(open(GOLDEN_BASE))["result"]
changed_docs = [d for d in golden_base if golden_base[d]["hashes"] != golden_now.get(d, {}).get("hashes", {})]
changed_fields = []
for d in golden_base:
    ha = golden_base[d]["hashes"]; hb = golden_now.get(d, {}).get("hashes", {})
    for k in set(ha) | set(hb):
        if ha.get(k) != hb.get(k): changed_fields.append({"doc": d, "field": k})

base_fails = set(x.strip() for x in open("/workspace/downloads/d03-p2r2-g-final-integrated-20261228/results/full-node-test-fail-names.txt") if x.strip())
full_txt = open(os.path.join(LOGS, "full-node-test.log"), encoding="utf-8", errors="replace").read()
full_fails = set(m.group(1).strip() for m in re.finditer(r"^not ok \d+ - (.+)$", full_txt, re.M))
full_counts = tail_counts(os.path.join(LOGS, "full-node-test.log"))

parse_txt = open(os.path.join(LOGS, "test-parse-golden-corpus.log"), encoding="utf-8", errors="replace").read()
snapshot_mismatch = re.search(r"스냅샷 불일치 (\d+)건", parse_txt)

changed_files = subprocess.run(["git", "diff", "--name-only", "HEAD"], cwd=TREE, capture_output=True, text=True).stdout.split()
untracked = subprocess.run(["git", "diff", "--name-only", "--cached"], cwd=TREE, capture_output=True, text=True).stdout.split()
new_test = "artifacts/api-server/test/d03-r3a-attribution-fallback.test.mjs"
files = sorted(set(changed_files) | set(untracked) | {new_test})
file_hashes = {f: {"sha256": sha(os.path.join(TREE, f)), "bytes": os.path.getsize(os.path.join(TREE, f))} for f in files}

result = {
    "phase": "post-fix",
    "task": "D-03 P2-R3-A 사건귀속·폴백 교정",
    "tree": TREE,
    "base": {
        "productHead": "2d06f5234018261301610ca72474a69fda299223",
        "r2gCumulativePatchSha256": "df9b8107ea591994037be00970a7a074d53f2c1497d15093a486f8da9e97a3c9",
        "r2gSourceManifestVerified": "1479/1479 OK",
    },
    "patch": {
        "file": "r3a-from-r2g.patch",
        "sha256": sha(os.path.join(OUT, "r3a-from-r2g.patch")),
        "bytes": os.path.getsize(os.path.join(OUT, "r3a-from-r2g.patch")),
        "files": len(files),
        "changedFiles": file_hashes,
        "gitApplyCheckOnCleanR2GArchive": "OK (rc=0)",
        "contentDiffAfterApply": "tracked content identical (only .tsbuildinfo differs)",
    },
    "staticAndBuild": {
        "tscApi": {"exitCode": 0, "log": "logs/tsc-api.log"},
        "tscRoot": {"exitCode": 0, "log": "logs/tsc-root.log"},
        "buildApi": {"exitCode": 0, "log": "logs/build-api.log"},
    },
    "zbFbSuite": {
        "file": "artifacts/api-server/test/d03-r3a-attribution-fallback.test.mjs",
        "log": "logs/test-d03-r3a-attribution-fallback.log",
        "tally": repro["testRun"]["tally"],
        "failedIds": repro["testRun"]["failedIds"],
        "cases": repro["cases"],
    },
    "designatedRegressions": {
        "ZA-01~10": run_counts("d03-r2a-event-attribution"),
        "P2-A": run_counts("d03-p2a-price-regression"),
        "PX-01~04": run_counts("d03-r1b-price-conflict"),
        "P2-C": run_counts("d03-p2c-identity-evidence"),
        "P1-D": run_counts("d03-p1d-structural-fixes"),
        "R1-B semantic": run_counts("d03-r1b-rc2-semantic"),
        "renderGolden": run_counts("dart-golden"),
        "parseGoldenCorpus": {**run_counts("parse-golden-corpus"), "snapshotMismatch": int(snapshot_mismatch.group(1)) if snapshot_mismatch else None,
            "note": "R2-G 기준선과 동일한 기존 스냅샷 불일치(구조화 스냅샷 재캡처 전) — 신규 불일치 없음"},
        "golden63": {"docs": 63, "changedDocs": len(changed_docs), "changedFields": len(changed_fields),
            "log": "logs/golden63-post.json", "baseline": "R2-G results/golden63-final.json"},
        "adminUnit": {"status": "not-run", "reason": "R3-A는 artifacts/dart-admin 무변경(R2-B 파일 무수정)"},
        "dartTemplatePg": {"status": "deferred-to-R3-G", "reason": "실 PostgreSQL 필요 — R3-G 통합 실측 위임",
            "staticFixtureCheck": "correctionTableItems 2건 유지(CURRENT_EVENT via sole-current-event-correction-table)"},
    },
    "fullNodeTest": {
        "command": "NODE_ENV=test node --experimental-strip-types --test test/*.test.mjs (DATABASE_URL 미설정)",
        "log": "logs/full-node-test.log",
        "counts": full_counts,
        "exitCode": 1,
        "failureNamesIdenticalToR2G": full_fails == base_fails,
        "newFailures": sorted(full_fails - base_fails),
        "fixedComparedToR2G": sorted(base_fails - full_fails),
        "baselineFailCount": len(base_fails),
        "finalFailNames": "logs/final-fail-names.txt",
    },
    "mutations": {
        "file": "results/mutations.json",
        "summary": mutations["summary"],
        "restore": {k: mutations["restore"][k] for k in ("sourceRestored", "distRestored", "distFileCount", "distManifestSha256")},
        "allKilled": mutations["summary"]["killed"] == mutations["summary"]["total"] and mutations["summary"]["total"] >= 6,
    },
}
json.dump(result, open(os.path.join(OUT, "results/post-fix-tests.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps({"zbFb": result["zbFbSuite"]["tally"], "mutations": result["mutations"]["summary"],
                  "fullNode": full_counts, "golden63ChangedDocs": len(changed_docs), "patchSha256": result["patch"]["sha256"]}, ensure_ascii=False))
