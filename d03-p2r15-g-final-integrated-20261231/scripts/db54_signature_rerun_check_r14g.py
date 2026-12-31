#!/usr/bin/env python3
"""D-03 P2-R14-G — isolated re-run confirmation for the single DB54 failure whose detail
signature differed between the R14-G batch run and the R13-G baseline.

The failing test name set is 52/52 identical. One pre-existing failing test
(admin-power-map-api.test.mjs — '세력지도 대량 응답은 근거 전문을 생략하고 선택 시 전체 근거를 복원한다')
produced a different assertion detail in the batch run (line 595 assert.ok(edge)) than in
R11-G..R13-G (line 598 preview title '100' vs '501'). Re-running the same file on the same
R14-G tree with the same runner produced the baseline detail again. The compared code path
(power-map route) does not include the R14-A changed functions (the R14-A diff only touches
the financial-consistency ownership-cover block in routes/admin/shared.ts; power-map.ts
imports only unrelated shared helpers).
"""
import hashlib, json, re

BASE = "/workspace/.tmp/d03_r15g"
NAME = "세력지도 대량 응답은 근거 전문을 생략하고 선택 시 전체 근거를 복원한다"
BASE_LOG = "/workspace/downloads/d03-p2r14-g-final-integrated-20261231/results/db54-final/admin-power-map-api.test.mjs.log"
BASE_LOG_R13G = "/workspace/downloads/d03-p2r13-g-final-integrated-20261231/results/db54-final/admin-power-map-api.test.mjs.log"
OUR_BATCH_LOG = f"{BASE}/results/db54-batch2/admin-power-map-api.test.mjs.log"
RERUN_LOG = f"{BASE}/results/verify-power-map-rerun/admin-power-map-api.test.mjs.log"

ANSI = re.compile(r"\x1b\[[0-9;]*m")
DATE_CSV = re.compile(r"\d{4}-\d{2}-\d{2}(?=\.csv)")

def norm(s):
    s = ANSI.sub("", s)
    for t in ("d03_r11g/dart", "d03_r12g/dart", "d03_r13g/dart", "d03_r14g/dart", "d03_r15g/dart"):
        s = s.replace(f"/workspace/.tmp/{t}/artifacts/api-server", "<API>")
        s = s.replace(f"/workspace/.tmp/{t}", "<TREE>")
    return s

def signature(log_path, name):
    text = norm(open(log_path, "r", encoding="utf-8", errors="replace").read())
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        m = re.match(r"^not ok (\d+) - (.*)$", lines[i])
        if not m:
            i += 1; continue
        if m.group(2).strip() != name:
            i += 1; continue
        j = i + 1
        block = []
        while j < len(lines) and not re.match(r"^(ok|not ok) \d+", lines[j]) and not re.match(r"^1\.\.", lines[j]):
            block.append(lines[j]); j += 1
        diag = {"errorBlock": None, "code": None, "operator": None}
        k = 0
        while k < len(block):
            if block[k].strip() == "---": k += 1; break
            k += 1
        yaml_lines = []
        while k < len(block) and block[k].strip() != "...":
            yaml_lines.append(block[k]); k += 1
        idx = 0
        while idx < len(yaml_lines):
            ln = yaml_lines[idx]
            m2 = re.match(r"^  (\w+): (.*)$", ln)
            if m2:
                key, val = m2.group(1), m2.group(2)
                if key == "error" and val.strip() in ("|-", "|", ">-", ">"):
                    body = []; idx += 1
                    while idx < len(yaml_lines) and (yaml_lines[idx].startswith("    ") or yaml_lines[idx].strip() == ""):
                        body.append("" if yaml_lines[idx].strip() == "" else yaml_lines[idx][4:]); idx += 1
                    diag["errorBlock"] = "\n".join(body).strip("\n"); continue
                elif key in ("code", "operator"):
                    diag[key] = val.strip().strip("'")
            idx += 1
        sig = "\n".join(["ERROR:", diag["errorBlock"] or "", "CODE:", diag["code"] or "", "OPERATOR:", diag["operator"] or ""])
        sig = re.sub(r"[ \t]+\n", "\n", sig).strip()
        return {"found": True, "signatureText": sig, "signatureHash": hashlib.sha256(sig.encode()).hexdigest(),
                "signatureHashDateNormalized": hashlib.sha256(DATE_CSV.sub("<DATE>", sig).encode()).hexdigest()}
    return {"found": False}

out = {
    "schema": "d03-r15g-db54-transient-signature-confirmation-v1",
    "failingTestName": NAME,
    "baseline": {"source": BASE_LOG, **signature(BASE_LOG, NAME)},
    "baselineR13G": {"source": BASE_LOG_R13G, **signature(BASE_LOG_R13G, NAME)},
    "r15gBatchRun": {"source": OUR_BATCH_LOG, **signature(OUR_BATCH_LOG, NAME)},
    "r15gIsolatedRerun": {"source": RERUN_LOG, **signature(RERUN_LOG, NAME)},
    "note": ("R15-G 배치 실행에서 이 기존 실패 1건의 단언 상세가 R14-G 배치 기록과 달랐다. "
             "같은 R15-G 트리에서 같은 파일을 단독 재실행하면 baseline(R14-G 배치 기록)과 같은 상세가 재현된다. "
             "실패 이름 집합은 52/52 동일하고 총계도 계약과 일치한다. power-map 라우트는 R14-A 변경 함수(assessFinancialConsistency 계열)를 "
             "호출하지 않으며 shared.ts 에서 가져오는 것은 변경되지 않은 보조 함수뿐이다. DB 행 순회 순서에 의존하는 기존 실패의 비결정적 상세 차이로 판정한다."),
}
out["isolatedRerunMatchesBaseline"] = (
    out["baseline"].get("found") and out["r15gIsolatedRerun"].get("found")
    and out["baseline"]["signatureHashDateNormalized"] == out["r15gIsolatedRerun"]["signatureHashDateNormalized"])
out["batchRunDiffersFromBaseline"] = not (
    out["baseline"].get("found") and out["r15gBatchRun"].get("found")
    and out["baseline"]["signatureHashDateNormalized"] == out["r15gBatchRun"]["signatureHashDateNormalized"])
out["r13gBaselineMatchesR15gBatch"] = bool(
    out["baselineR13G"].get("found") and out["r15gBatchRun"].get("found")
    and out["baselineR13G"]["signatureHashDateNormalized"] == out["r15gBatchRun"]["signatureHashDateNormalized"])
out["isolatedRerunMatchesR15gBatch"] = bool(
    out["r15gBatchRun"].get("found") and out["r15gIsolatedRerun"].get("found")
    and out["r15gBatchRun"]["signatureHashDateNormalized"] == out["r15gIsolatedRerun"]["signatureHashDateNormalized"])
out["isolatedRerunMatchesR13GBaseline"] = bool(
    out["baselineR13G"].get("found") and out["r15gIsolatedRerun"].get("found")
    and out["baselineR13G"]["signatureHashDateNormalized"] == out["r15gIsolatedRerun"]["signatureHashDateNormalized"])
json.dump(out, open(f"{BASE}/results/db54-signature-transient-confirmation.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({"isolatedRerunMatchesBaseline": out["isolatedRerunMatchesBaseline"],
                  "batchRunDiffersFromBaseline": out["batchRunDiffersFromBaseline"],
                  "baseline": out["baseline"].get("signatureHash", "")[:16],
                  "batch": out["r15gBatchRun"].get("signatureHash", "")[:16],
                  "rerun": out["r15gIsolatedRerun"].get("signatureHash", "")[:16]}, ensure_ascii=False))
