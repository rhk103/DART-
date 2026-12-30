#!/usr/bin/env python3
"""D-03 P2-R6-C — 신규 변이 시험(EXT-R5-11~14·롤백). 변이 적용→api 빌드→단위 시험→원복·sha 확인."""
import hashlib, json, os, re, subprocess, sys

BASE = "/workspace/.tmp/d03_r11g"
TREE = f"{BASE}/dart"
API = f"{TREE}/artifacts/api-server"
SRC = f"{API}/src/lib/correction-history-snapshot.ts"
DIST = f"{API}/dist/lib/correction-history-snapshot.mjs"
RESULTS = f"{BASE}/results"
NODE = "/workspace/.tools/node22/bin/node"
ENV = dict(os.environ)
ENV["PATH"] = "/workspace/.tools/node22/bin:" + ENV.get("PATH", "")

MUTATIONS = [
    {
        "id": "MUT-R6C-01", "ext": "EXT-R5-11",
        "desc": "연산-대상 링크 검증을 무조건 통과",
        "old": 'export function validCorrectionHistoryOperationLink(operation: unknown, restoreOfCorrectionId: unknown): boolean {\n  if (operation === "EDIT") return restoreOfCorrectionId === null;',
        "new": 'export function validCorrectionHistoryOperationLink(operation: unknown, restoreOfCorrectionId: unknown): boolean {\n  return true;\n  if (operation === "EDIT") return restoreOfCorrectionId === null;',
    },
    {
        "id": "MUT-R6C-02", "ext": "EXT-R5-11",
        "desc": "EDIT 에서 restoreOfCorrectionId 를 무시",
        "old": '  if (operation === "EDIT") return restoreOfCorrectionId === null;',
        "new": '  if (operation === "EDIT") return true;',
    },
    {
        "id": "MUT-R6C-03", "ext": "EXT-R5-11",
        "desc": "RESTORE 에서 대상 ID 검증을 통과(null 허용)",
        "old": '  if (operation === "RESTORE") {\n    return typeof restoreOfCorrectionId === "number"\n      && Number.isSafeInteger(restoreOfCorrectionId)\n      && restoreOfCorrectionId > 0;\n  }',
        "new": '  if (operation === "RESTORE") {\n    return true;\n  }',
    },
    {
        "id": "MUT-R6C-04", "ext": "EXT-R5-11",
        "desc": "RESTORE 대상의 자기·미래 참조(선행성) 검사 제거",
        "old": '    if (rowId !== null && operation === "RESTORE" && typeof restoreOf === "number" && restoreOf >= rowId) {\n      return malformed("RESTORE_TARGET_NOT_PRECEDING");\n    }',
        "new": '    if (false) {\n      return malformed("RESTORE_TARGET_NOT_PRECEDING");\n    }',
    },
    {
        "id": "MUT-R6C-05", "ext": "EXT-R5-12",
        "desc": "봉투 무결성 씰 불일치 검사 제거(변조 승인)",
        "old": '    if (integrity !== expected) {\n      return malformed("ENVELOPE_INTEGRITY_MISMATCH");\n    }',
        "new": '    if (false) {\n      return malformed("ENVELOPE_INTEGRITY_MISMATCH");\n    }',
    },
    {
        "id": "MUT-R6C-06", "ext": "EXT-R5-12",
        "desc": "씰 누락 검사 제거(무씰 동형 초안 허용)",
        "old": '    if (typeof integrity !== "string" || integrity.length === 0) {\n      return malformed("ENVELOPE_INTEGRITY_MISSING");\n    }',
        "new": '    if (false) {\n      return malformed("ENVELOPE_INTEGRITY_MISSING");\n    }',
    },
    {
        "id": "MUT-R6C-07", "ext": "EXT-R5-12",
        "desc": "봉투 허용 외 키 검사 제거",
        "old": '    for (const key of Object.keys(envelope)) {\n      if (!ENVELOPE_ALLOWED_KEYS.includes(key)) return malformed("UNEXPECTED_ENVELOPE_KEY");\n    }',
        "new": '    // mutation: extra-key guard removed',
    },
    {
        "id": "MUT-R6C-08", "ext": "EXT-R5-12",
        "desc": "예약 키가 있지만 버전 값이 2 가 아니면 레거시로 되돌려 읽음",
        "old": '  if (hasReservedCorrectionHistoryMarker(raw)) {',
        "new": '  if (hasReservedCorrectionHistoryMarker(raw) && (raw as Record<string, unknown>).__d03CorrectionHistory === 2) {',
    },
    {
        "id": "MUT-R6C-09", "ext": "EXT-R5-13",
        "desc": "describe 의 원천 불일치 restorable=false 무력화",
        "old": '    const restorable = direct && (context.expectedSource === null || decoded.source === context.expectedSource);',
        "new": '    const restorable = direct;',
    },
    {
        "id": "MUT-R6C-10", "ext": "EXT-R5-13",
        "desc": "resolve 복원의 원천 불일치 거부 제거",
        "old": '    if (decoded.source !== context.expectedSource) {\n      return { kind: "source_mismatch", snapshotSource: decoded.source, expectedSource: context.expectedSource };\n    }',
        "new": '    if (false) {\n      return { kind: "source_mismatch", snapshotSource: decoded.source, expectedSource: context.expectedSource };\n    }',
    },
    {
        "id": "MUT-R6C-11", "ext": "EXT-R5-12·롤백",
        "desc": "비신뢰 봉투를 rollback 분류에서 차단이 아니라 유지로 처리",
        "old": '  return {\n    kind: "block_untrusted",\n    rowId,\n    issue: decoded.kind === "malformed" ? decoded.issue : "UNVERIFIED_ENVELOPE",\n    fallbackDraft: isPlainJsonObject(envelope.submittedDraft) ? envelope.submittedDraft : null,\n  };',
        "new": '  return {\n    kind: "keep_legacy",\n    rowId,\n  };',
    },
    {
        "id": "MUT-R6C-12", "ext": "EXT-R5-12",
        "desc": "encode 가 고정 가짜 integrity 를 기록",
        "old": '    integrity: computeEnvelopeIntegrity(core),',
        "new": '    integrity: `${CORRECTION_HISTORY_INTEGRITY_PREFIX}${"0".repeat(64)}`,',
    },
]

def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()

def run(cmd, cwd, timeout=120):
    p = subprocess.run(cmd, cwd=cwd, env=ENV, capture_output=True, text=True, timeout=timeout)
    return p.returncode, p.stdout + p.stderr

orig = open(SRC, "r", encoding="utf-8").read()
orig_sha = sha(SRC)
os.makedirs(RESULTS, exist_ok=True)
records = []
try:
    for m in MUTATIONS:
        if m["old"] not in orig:
            print("PATTERN NOT FOUND", m["id"], flush=True)
            sys.exit(2)
        mutated = orig.replace(m["old"], m["new"], 1)
        open(SRC, "w", encoding="utf-8").write(mutated)
        try:
            brc, bout = run([NODE, "./build.mjs"], API, timeout=120)
            trc, tout = run([NODE, "--test", "--test-reporter=tap", "test/d03-r6c-history-trust.test.mjs", "test/d03-r5c-history-restore.test.mjs"], API, timeout=120)
            notok = re.findall(r"^not ok \d+ - (.*)$", tout, flags=re.M)
            summary = {}
            for k in ("tests", "pass", "fail"):
                mm = re.search(rf"^# {k} (\d+)$", tout, flags=re.M)
                summary[k] = int(mm.group(1)) if mm else None
            killed = (brc != 0) or (trc != 0)
            rec = {"id": m["id"], "ext": m["ext"], "desc": m["desc"], "buildRc": brc, "unitRc": trc,
                   "summary": summary, "killed": killed, "failingTests": notok[:10],
                   "failingCount": len(notok)}
            with open(f"{RESULTS}/mut-{m['id']}.log", "w", encoding="utf-8") as fh:
                fh.write("=== BUILD ===\n" + bout[-4000:] + "\n=== TEST ===\n" + tout[-12000:])
        finally:
            open(SRC, "w", encoding="utf-8").write(orig)
        rec["restoredShaMatches"] = sha(SRC) == orig_sha
        records.append(rec)
        print(json.dumps({k: rec[k] for k in ("id", "buildRc", "unitRc", "killed", "failingCount", "restoredShaMatches")}, ensure_ascii=False), flush=True)
finally:
    open(SRC, "w", encoding="utf-8").write(orig)

# 원복 후 최종 빌드·시험
brc, bout = run([NODE, "./build.mjs"], API, timeout=120)
trc, tout = run([NODE, "--test", "--test-reporter=tap", "test/d03-r6c-history-trust.test.mjs", "test/d03-r5c-history-restore.test.mjs"], API, timeout=120)
summary_final = {}
for k in ("tests", "pass", "fail"):
    mm = re.search(rf"^# {k} (\d+)$", tout, flags=re.M)
    summary_final[k] = int(mm.group(1)) if mm else None
out = {
    "source": SRC, "sourceShaBefore": orig_sha, "sourceShaAfter": sha(SRC),
    "total": len(records), "killed": sum(1 for r in records if r["killed"]),
    "survived": [r["id"] for r in records if not r["killed"]],
    "allRestored": all(r["restoredShaMatches"] for r in records),
    "finalBuildRc": brc, "finalUnitRc": trc, "finalSummary": summary_final,
    "mutations": records,
}
with open(f"{RESULTS}/mutations-r6c.json", "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, indent=1)
print("TOTAL", json.dumps({k: out[k] for k in ("total", "killed", "survived", "allRestored", "finalBuildRc", "finalUnitRc", "finalSummary", "sourceShaBefore", "sourceShaAfter")}, ensure_ascii=False))
