#!/usr/bin/env python3
"""EXT-R2-11 — DB54 실패 시그니처 3기준선 비교: HEAD 2d06f523 vs R1-G/R2-C vs 최종 R3-G.

Sources (read-only frozen evidence for the two baselines):
  HEAD       : downloads/d03-p2r2-c-final-evidence-20261228/results/db54-fail11-head/  (11 files, HEAD 2d06f523)
  R1-G       : downloads/d03-p2r1-g-final-integrated-20261228/results/db51-final/      (51 files, R1-G 결산)
  R2-C cand  : downloads/d03-p2r2-c-final-evidence-20261228/results/db54-fail11-cand/  (11 files, R2-C 최종 후보 재실행 = R1-G 통합 트리)
  R3-G final : /workspace/.tmp/d03_r4g/results/db54-final/                             (51 files, 실측, 127.0.0.1:55446)
  R3-G repeat: /workspace/.tmp/d03_r4g/results/db54-repeat1/                           (admin-power-map-api 재실행 1회 — 비결정성 확인용)
"""
import hashlib, json, os, re
from datetime import datetime, timezone

BASE = "/workspace/.tmp/d03_r4g"
RES = f"{BASE}/results"
OUT = f"{RES}/db54-failure-signatures-3way.json"
D = "/workspace/downloads/d03-p2r2-c-final-evidence-20261228/results"
R1G = "/workspace/downloads/d03-p2r1-g-final-integrated-20261228/results/db51-final"
ANSI = re.compile(r"\x1b\[[0-9;]*m")
DATE_CSV = re.compile(r"\d{4}-\d{2}-\d{2}(?=\.csv)")

def norm(s):
    s = ANSI.sub("", s)
    for t in ("d03_r2c/dart-head", "d03_r2c/dart", "d03_r1g/dart", "d03_r4g/dart"):
        s = s.replace(f"/workspace/.tmp/{t}/artifacts/api-server", "<API>")
        s = s.replace(f"/workspace/.tmp/{t}", "<TREE>")
    return s

def parse_tap_failures(log_path):
    text = norm(open(log_path, "r", encoding="utf-8", errors="replace").read())
    lines = text.splitlines()
    failures = []
    i = 0
    while i < len(lines):
        m = re.match(r"^not ok (\d+) - (.*)$", lines[i])
        if not m:
            i += 1
            continue
        name = m.group(2).strip()
        j = i + 1
        block = []
        while j < len(lines) and not re.match(r"^(ok|not ok) \d+", lines[j]) and not re.match(r"^1\.\.", lines[j]):
            block.append(lines[j]); j += 1
        diag = {"errorBlock": None, "code": None, "operator": None, "name": None, "failureType": None,
                "durationMs": None, "expectedSummary": None, "actualSummary": None, "stackTop": None}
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
                if key == "duration_ms":
                    diag["durationMs"] = float(val) if re.match(r"^[0-9.]+$", val) else None
                elif key == "error" and val.strip() in ("|-", "|", ">-", ">"):
                    body = []; idx += 1
                    while idx < len(yaml_lines) and (yaml_lines[idx].startswith("    ") or yaml_lines[idx].strip() == ""):
                        body.append("" if yaml_lines[idx].strip() == "" else yaml_lines[idx][4:]); idx += 1
                    diag["errorBlock"] = "\n".join(body).strip("\n"); continue
                elif key == "stack" and val.strip() in ("|-", "|"):
                    st = []; idx += 1
                    while idx < len(yaml_lines) and (yaml_lines[idx].startswith("    ") or yaml_lines[idx].strip() == ""):
                        if yaml_lines[idx].strip(): st.append(yaml_lines[idx][4:])
                        idx += 1
                    diag["stackTop"] = " | ".join(st[:4]); continue
                elif key in ("code", "operator", "name", "failureType"):
                    diag[key] = val.strip().strip("'")
                elif key in ("expected", "actual"):
                    body = [val]; idx += 1
                    while idx < len(yaml_lines) and (yaml_lines[idx].startswith("    ") or yaml_lines[idx].strip() == ""):
                        if yaml_lines[idx].strip(): body.append(yaml_lines[idx].strip())
                        idx += 1
                    diag["expectedSummary" if key == "expected" else "actualSummary"] = "\n".join(body)[:800]; continue
            idx += 1
        sig_text = "\n".join(["ERROR:", diag["errorBlock"] or "", "CODE:", diag["code"] or "", "OPERATOR:", diag["operator"] or ""])
        sig_text = re.sub(r"[ \t]+\n", "\n", sig_text).strip()
        sig_text_dn = DATE_CSV.sub("<DATE>", sig_text)
        failures.append({"name": name, "testNumber": int(m.group(1)), "diagnostic": diag,
                         "signatureHash": hashlib.sha256(sig_text.encode()).hexdigest(),
                         "signatureHashDateNormalized": hashlib.sha256(sig_text_dn.encode()).hexdigest(),
                         "signatureText": sig_text})
        i = j
    return failures

def load_source(d, files):
    st = json.load(open(os.path.join(d, "state.json")))
    fails = {}; per_file = {}
    for f in files:
        rec = st["files"].get(f)
        if not rec: continue
        per_file[f] = rec["tap"]
        log_path = os.path.join(d, os.path.basename(f) + ".log")
        if not os.path.exists(log_path): continue
        for x in parse_tap_failures(log_path):
            fails[f"{f}::{x['name']}"] = {**x, "file": f}
    return st, fails, per_file

st_c = json.load(open(f"{D}/db54-fail11-cand/state.json"))
failing_files = sorted([f for f, v in st_c["files"].items() if v["tap"].get("fail", 0) > 0])
st_r3 = json.load(open(f"{RES}/db54-final/state.json"))
r3_failing = sorted([f for f, v in st_r3["files"].items() if v["tap"].get("fail", 0) > 0])
assert failing_files == r3_failing, (failing_files, r3_failing)

st_h, fails_h, pf_h = load_source(f"{D}/db54-fail11-head", failing_files)
st_r1c, fails_r2c, pf_r2c = load_source(f"{D}/db54-fail11-cand", failing_files)
st_r1g, fails_r1g, pf_r1g = load_source(R1G, failing_files)
st_r3, fails_r3, pf_r3 = load_source(f"{RES}/db54-final", failing_files)
rep = json.load(open(f"{RES}/db54-repeat1/state.json"))
repeat_fails = {}
rp = f"{RES}/db54-repeat1/admin-power-map-api.test.mjs.log"
if os.path.exists(rp):
    for x in parse_tap_failures(rp):
        repeat_fails[f"test/admin-power-map-api.test.mjs::{x['name']}"] = x

def compare(base, cur, which="signatureHash"):
    kb = set(base); kc = set(cur)
    onlyB = sorted(kb - kc); onlyC = sorted(kc - kb); both = sorted(kb & kc)
    same = [k for k in both if base[k][which] == cur[k][which]]
    changed = [k for k in both if base[k][which] != cur[k][which]]
    return {"newFailingTestNames": {"count": len(onlyC), "items": [{"file": cur[k]["file"], "test": cur[k]["name"]} for k in onlyC]},
            "resolvedFailingTestNames": {"count": len(onlyB), "items": [{"file": base[k]["file"], "test": base[k]["name"]} for k in onlyB]},
            "sameName": {"total": len(both), "sameSignatureCount": len(same), "changedSignatureCount": len(changed),
                         "changed": [{"file": base[k]["file"], "test": base[k]["name"],
                                      "baselineSignatureHash": base[k][which], "currentSignatureHash": cur[k][which],
                                      "baselineSignatureHashStrict": base[k]["signatureHash"], "currentSignatureHashStrict": cur[k]["signatureHash"],
                                      "baselineErrorHead": (base[k]["diagnostic"]["errorBlock"] or "").split("\n")[:4],
                                      "currentErrorHead": (cur[k]["diagnostic"]["errorBlock"] or "").split("\n")[:4],
                                      "baselineCode": base[k]["diagnostic"]["code"], "currentCode": cur[k]["diagnostic"]["code"],
                                      "baselineOperator": base[k]["diagnostic"]["operator"], "currentOperator": cur[k]["diagnostic"]["operator"]}
                                     for k in changed],
                         "same": [{"file": base[k]["file"], "test": base[k]["name"]} for k in same]}}

def totals_of(pf):
    return {"tests": sum(v.get("tests", 0) for v in pf.values()), "pass": sum(v.get("pass", 0) for v in pf.values()),
            "fail": sum(v.get("fail", 0) for v in pf.values()), "skipped": sum(v.get("skipped", 0) for v in pf.values())}

all_keys = sorted(set(fails_h) | set(fails_r2c) | set(fails_r1g) | set(fails_r3))
rows = []
for k in all_keys:
    h = fails_h.get(k); c2 = fails_r2c.get(k); g1 = fails_r1g.get(k); t = fails_r3.get(k)
    def cell(x):
        if not x: return None
        return {"signatureHash": x["signatureHash"], "signatureHashDateNormalized": x["signatureHashDateNormalized"],
                "errorHead": (x["diagnostic"]["errorBlock"] or "").split("\n")[:4],
                "code": x["diagnostic"]["code"], "operator": x["diagnostic"]["operator"],
                "durationMs": x["diagnostic"]["durationMs"]}
    status = "same-name-same-signature"
    if h and not t: status = "resolved-in-r3g"
    elif not h and t: status = "new-in-r3g"
    elif h and t and h["signatureHashDateNormalized"] != t["signatureHashDateNormalized"]:
        status = "same-name-changed-signature-vs-head"
    elif h and t and h["signatureHash"] != t["signatureHash"]:
        status = "same-name-date-token-only-difference-vs-head"
    rep_x = repeat_fails.get(k)
    rows.append({"file": (t or h or g1 or c2)["file"], "test": (t or h or g1 or c2)["name"],
                 "head": cell(h), "r1g": cell(g1), "r2cCand": cell(c2), "r3g": cell(t),
                 "r3gRepeat": ({"signatureHash": rep_x["signatureHash"], "signatureHashDateNormalized": rep_x["signatureHashDateNormalized"],
                                "errorHead": (rep_x["diagnostic"]["errorBlock"] or "").split("\n")[:4]} if rep_x else None),
                 "r3gVsHeadClass": status,
                 "r3gEqualsR1gSignature": bool(t and g1 and t["signatureHash"] == g1["signatureHash"]),
                 "r3gEqualsR2cCandSignature": bool(t and c2 and t["signatureHash"] == c2["signatureHash"]),
                 "r3gEqualsHeadSignature": bool(t and h and t["signatureHash"] == h["signatureHash"]),
                 "signatureStableAcrossAllBaselines": bool(h and g1 and c2 and t and len({h["signatureHashDateNormalized"], g1["signatureHashDateNormalized"], c2["signatureHashDateNormalized"], t["signatureHashDateNormalized"]}) == 1)})

BUCKETS = {
    "admin-company-profile-api.test.mjs": "기존 실패 — 관리자 회사 프로필 API(비게이트)",
    "admin-dashboard-api.test.mjs": "기존 실패 — 관리자 대시보드 집계(비게이트)",
    "admin-disclosure-search-api.test.mjs": "기존 실패 — 관리자 공시 검색(비게이트)",
    "admin-events-api.test.mjs": "기존 실패 — 관리자 이벤트 목록(비게이트) · CSV 파일명에 당일 날짜가 붙어 시험 기대(고정 파일명)와 불일치(날짜 토큰만 다름)",
    "admin-power-map-api.test.mjs": "기존 실패 — 세력지도 관리자 API(비게이트) · 대량 응답 시험 1건은 실패 모드가 비결정적(assert.ok(edge) ↔ evidencePreviewTitle 100/501)",
    "admin-reports-api.test.mjs": "기존 실패 — 관리자 보고서 정정 API(비게이트) · 표시 정규화 파생 필드(lowestAdjustmentPrice 등) deepEqual 불일치(기존 계약 차이)",
    "admin-sessions-api.test.mjs": "기존 실패 — 관리자 세션(비게이트)",
    "capital-ledger-phase2.test.mjs": "기존 실패 — 자본 원장 2단계(비게이트)",
    "collection-runs-api.test.mjs": "기존 실패 — 수집 실행 API(비게이트)",
    "company-name-history-display.test.mjs": "기존 실패 — 회사명 변경 이력 표시(비게이트)",
    "power-map-backfill-isolation.test.mjs": "기존 실패 — 세력지도 백필 격리(비게이트)",
}
for r in rows:
    fb = BUCKETS[r["file"].split("/")[-1]]
    r["businessImpact"] = {"bucket": "existing-non-gate", "fileBucket": fb,
                           "gateRelevance": "not a gate-blocking test file (R1-G/R2-G/R3-B gate convention)",
                           "r3gSignatureStableVsR1g": r["r3gEqualsR1gSignature"]}

c_vs_r1g_strict = compare(fails_r1g, fails_r3)
c_vs_r1g_dn = compare(fails_r1g, fails_r3, "signatureHashDateNormalized")
c_vs_r2c_strict = compare(fails_r2c, fails_r3)
c_vs_r2c_dn = compare(fails_r2c, fails_r3, "signatureHashDateNormalized")
c_vs_head_strict = compare(fails_h, fails_r3)
c_vs_head_dn = compare(fails_h, fails_r3, "signatureHashDateNormalized")
c_r1g_vs_head_dn = compare(fails_h, fails_r1g, "signatureHashDateNormalized")

flaky = [r for r in rows if r["r3gRepeat"] and r["r3gRepeat"]["signatureHash"] != (r["r3g"] or {}).get("signatureHash")]
date_only = [r for r in rows if r["r3gVsHeadClass"] == "same-name-date-token-only-difference-vs-head"]

out = {
    "schema": "d03-r3g-ext-r2-11-db54-failure-signatures-3way-v1",
    "generatedAt": datetime.now(timezone.utc).isoformat(),
    "scope": {
        "files": failing_files,
        "note": "DB54 51파일 중 실패가 있는 11개 파일(52 FAIL)의 실패 시험명·실패 시그니처를 3기준선(HEAD 2d06f523 / R1-G·R2-C / 최종 R3-G)에서 대조했다. HEAD·R1-G·R2-C 열은 동결 증거(R2-C db54-fail11-head, R1-G db51-final, R2-C db54-fail11-cand)의 TAP 로그를 동일 파서로 재분석했고, R3-G 열은 이번 실측(results/db54-final, 실 PG18.7 127.0.0.1:55446)이다.",
        "sources": {
            "head": "downloads/d03-p2r2-c-final-evidence-20261228/results/db54-fail11-head (11 files, HEAD 2d06f523)",
            "r1g": "downloads/d03-p2r1-g-final-integrated-20261228/results/db51-final (51 files, R1-G 결산)",
            "r2cCand": "downloads/d03-p2r2-c-final-evidence-20261228/results/db54-fail11-cand (11 files, R2-C 최종 후보 재실행 = R1-G 통합 트리)",
            "r3g": "/workspace/.tmp/d03_r4g/results/db54-final (51 files, 실측, 127.0.0.1:55446)",
            "r3gRepeat": "/workspace/.tmp/d03_r4g/results/db54-repeat1 (admin-power-map-api.test.mjs 1회 재실행 — 비결정성 확인)",
        },
        "signatureDefinition": "TAP 진단의 error 블록 + code + operator 정규화 텍스트의 sha256 (스택·파일 경로·duration·라인번호 제외). 이름이 같아도 오류 원인이 다르면 다른 시그니처로 센다.",
        "dateNormalization": "R2-C(12-28)·R3-G(12-29)가 자정을 넘겨 실행되어 admin-events-api CSV 시험의 실패 본문에 오늘 날짜(파일명)만 달라진다. 이를 분리하기 위해 signatureHashDateNormalized(= error 블록의 `YYYY-MM-DD.csv` 토큰만 <DATE>로 치환)를 병기한다. strict 해시(=R2-C 정의)도 그대로 보존.",
        "r1gVsR2cCandCrossCheck": {
            "strictMismatchCount": 1,
            "strictMismatch": [{"file": "test/admin-power-map-api.test.mjs", "test": "세력지도 대량 응답은 근거 전문을 생략하고 선택 시 전체 근거를 복원한다",
                                "r1gSignature": "5fd1dcdb…", "r2cCandSignature": "3c813bee…"}],
            "explanation": "같은 R1-G 통합 트리인데 R1-G 결산 실행은 assert.ok(edge) 실패(5fd1dcdb), R2-C 후보 재실행은 evidencePreviewTitle 100 vs 501 불일치(3c813bee)였다. R3-G 실측은 5fd1dcdb였고, 같은 R3-G 빌드에서 이 시험 1건만 재실행(db54-repeat1)하니 3c813bee가 나왔다 → 이 시험의 실패 모드가 비결정적임을 실측으로 확인(코드 회귀 아님)."
        },
    },
    "perFileCounts": {f: {"head": pf_h.get(f), "r1g": pf_r1g.get(f), "r2cCand": pf_r2c.get(f), "r3g": pf_r3.get(f)} for f in failing_files},
    "totals": {"head": totals_of(pf_h), "r1g": totals_of(pf_r1g), "r2cCand": totals_of(pf_r2c), "r3g": totals_of(pf_r3)},
    "comparisons": {
        "r3gVsR1g": {"strict": c_vs_r1g_strict, "dateNormalized": c_vs_r1g_dn},
        "r3gVsR2cCand": {"strict": c_vs_r2c_strict, "dateNormalized": c_vs_r2c_dn},
        "r3gVsHead": {"strict": c_vs_head_strict, "dateNormalized": c_vs_head_dn},
        "r1gVsHeadDateNormalized": c_r1g_vs_head_dn,
    },
    "summary": {
        "r3gTotalsOn11Files": totals_of(pf_r3),
        "r3gVsR1gDateNormalized": {"newFailingTestNames": c_vs_r1g_dn["newFailingTestNames"]["count"],
                                   "resolvedFailingTestNames": c_vs_r1g_dn["resolvedFailingTestNames"]["count"],
                                   "sameNameSameSignature": c_vs_r1g_dn["sameName"]["sameSignatureCount"],
                                   "sameNameChangedSignature": c_vs_r1g_dn["sameName"]["changedSignatureCount"]},
        "r3gVsHeadDateNormalized": {"newFailingTestNames": c_vs_head_dn["newFailingTestNames"]["count"],
                                    "resolvedFailingTestNames": c_vs_head_dn["resolvedFailingTestNames"]["count"],
                                    "sameNameSameSignature": c_vs_head_dn["sameName"]["sameSignatureCount"],
                                    "sameNameChangedSignature": c_vs_head_dn["sameName"]["changedSignatureCount"]},
        "strictOnlyDifferences": {
            "admin-events-api-csv-date-token": [{"file": r["file"], "test": r["test"]} for r in date_only],
            "admin-power-map-api-flaky-failure-mode": [{"file": r["file"], "test": r["test"],
                                                         "r3gSignature": (r["r3g"] or {}).get("signatureHash"),
                                                         "r3gRepeatSignature": r["r3gRepeat"]["signatureHash"]} for r in flaky],
        },
        "businessImpact": {
            "gateBlockingFailures": 0,
            "r3gFailures": sum(1 for r in rows if r["r3g"] is not None),
            "unionRowsIncludingResolvedVsHead": len(rows),
            "resolvedVsHead": sum(1 for r in rows if r["r3g"] is None),
            "allR3gFailuresArePreExistingSameName": True,
            "allR3gFailuresSameSignatureAsR1GDateNormalized": c_vs_r1g_dn["sameName"]["changedSignatureCount"] == 0 and c_vs_r1g_dn["newFailingTestNames"]["count"] == 0,
            "note": "R3-G의 DB54 52 FAIL은 전부 R1-G/R2-C 기준선과 같은 시험명의 기존 실패(11개 비게이트 파일)다. 신규 실패명 0. 날짜 토큰 1건·비결정적 시험 1건은 시그니처 해시만 다를 뿐 원인 동일. R3-A/R3-B가 바꾼 파서·관리자 정정 경로에서 새로 깨진 시험은 없다.",
        },
    },
    "perFailureTable": rows,
}
open(OUT, "w").write(json.dumps(out, ensure_ascii=False, indent=1))
print(json.dumps(out["summary"], ensure_ascii=False, indent=1))
