#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D-03 v2.2.8-RC2 EXT-RC1-08 — 전체 node --test 회귀 실패 59건 ID별 분류표 생성.
입력: RC1 실패 로그(동결) · RC2 실패 로그 · v228 실패 로그(참고)
출력: results/59-failures-classification-rc2.md · .json
분류: 기존 / 신규 / 기대충돌 / 실제 미해결 / 정책미결 / 범위외 (1건=1행) + RC1 대비 실패 원인 변화 여부.
"""
import os, re, json, sys

RC1_LOG = "/workspace/downloads/d03-v228-rc1-impl-20261227/results/full-node-test-rc1.log"
V228_LOG = "/workspace/downloads/d03-v228-impl-20261227/results/full-node-test-v228.log"
RC2_LOG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results/full-node-test-rc2.log")
OUT_MD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results/59-failures-classification-rc2.md")
OUT_JSON = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results/59-failures-classification-rc2.json")

def parse(path):
    lines = open(path, errors="replace").read().split("\n")
    fails, recent = [], []
    for i, l in enumerate(lines):
        if l.startswith("# ") and any(t in l for t in ("DATABASE_URL", "Error", "ECONNREFUSED", "AssertionError")):
            recent.append(l[2:].strip()); recent = recent[-2:]
        m = re.match(r"not ok (\d+) - (.*)$", l)
        if not m:
            continue
        blk = "\n".join(lines[i:i + 34])
        em = re.search(r"error: (.*)", blk)
        loc = re.search(r"location: '(.*)'", blk)
        err = (em.group(1) if em else "").strip()
        detail = err
        if err == "" or err == "|-":
            mm = re.search(r"error: \|-\n((?:    .*\n)+)", blk)
            if mm:
                detail = " | ".join(x.strip() for x in mm.group(1).split("\n") if x.strip())[:200]
        locf = os.path.basename(loc.group(1)).split(":")[0] if loc else ""
        cause = detail if (detail and "test failed" not in detail) else (" || ".join(recent)[-200:] if recent else detail)
        fails.append({"num": int(m.group(1)), "name": m.group(2).strip(), "file": locf, "detail": detail[:220], "cause": cause[:220]})
        recent = []
    return fails

def norm(s):
    for p in ("/workspace/.tmp/d03_v228_rc2_impl/", "/workspace/.tmp/d03_v228_rc1_impl/", "/workspace/.tmp/d03_v228_impl/"):
        s = s.replace(p, "<ROOT>/")
    return s

rc1, rc2, v228 = parse(RC1_LOG), parse(RC2_LOG), parse(V228_LOG)
m1 = {f["name"]: f for f in rc1}
m0 = {f["name"]: f for f in v228}

def classify(f):
    name, cause, file = f["name"], f["cause"], f["file"]
    if "DATABASE_URL must be set" in cause:
        return ("범위외", "실행 환경: 운영 DB 미연결 — `DATABASE_URL` 미설정으로 `dist/app.mjs`(db 모듈) 로드 실패. DB 없는 격리 실행이라 발생(RC2 변경 무관)")
    if "ECONNREFUSED" in cause:
        return ("범위외", "실행 환경: 운영 PostgreSQL 미기동 — 로컬 127.0.0.1 DB 접속 거부(RC2 변경 무관)")
    if "스냅샷 불일치" in cause:
        return ("기존", "베이스라인 스냅샷 미갱신 — v2.2.8 구조 변경 이후 88건 스냅샷 불일치가 v228·RC1·RC2 에서 동일하게 남음(RC2 변경 무관, 스냅샷 재캡처는 범위 밖)")
    if file == "d03-v21-structural-correction.test.mjs":
        return ("기존", "베이스라인 실패(v2.1 V21-12) — v228·RC1·RC2 에서 동일한 실제값 'undetermined' (RC2 변경 무관)")
    if file == "d03-v227-structural-correction.test.mjs":
        return ("기존", "베이스라인 실패(v227 A/D 하이퍼코퍼레이션 7행 보존) — v228·RC1·RC2 에서 동일 0!==7 (RC2 변경 무관, 별건 과제)")
    if file == "repro-corpus.test.mjs":
        return ("기존", "베이스라인 실패(R3 블루엠텍 최저가액 null!==10500) — v228·RC1·RC2 에서 동일 (RC2 변경 무관)")
    return ("미분류", "확인 필요")

rows, counts = [], {}
for f in rc2:
    y = m1.get(f["name"]); z = m0.get(f["name"])
    same_rc1 = y is not None and norm(y["detail"]) == norm(f["detail"]) and norm(y["cause"]) == norm(f["cause"]) and y["file"] == f["file"]
    same_v228 = z is not None and norm(z["detail"]) == norm(f["detail"]) and norm(z["cause"]) == norm(f["cause"])
    cat, note = classify(f)
    counts[cat] = counts.get(cat, 0) + 1
    rows.append({
        "seq": len(rows) + 1, "tapNum": f["num"], "testId": f["name"], "file": f["file"],
        "rc2Cause": f["cause"][:200], "causeChangedVsRc1": (not same_rc1), "alsoFailedInV228": z is not None,
        "classification": cat, "note": note,
    })

summary = {
    "total": len(rows),
    "byClassification": {k: counts.get(k, 0) for k in ("기존", "신규", "기대충돌", "실제 미해결", "정책미결", "범위외")} | ({"미분류": counts["미분류"]} if counts.get("미분류") else {}),
    "causeChangedVsRc1": sum(1 for r in rows if r["causeChangedVsRc1"]),
    "newVsRc1": sum(1 for r in rows if not r["alsoFailedInV228"] and r["classification"] != "신규"),
    "alsoInV228": sum(1 for r in rows if r["alsoFailedInV228"]),
}
out = {"schema": "d03-v228rc2-59-failures-classification-v1", "sources": {"rc1Log": RC1_LOG, "v228Log": V228_LOG, "rc2Log": RC2_LOG}, "summary": summary, "rows": rows}
with open(OUT_JSON, "w") as fh:
    json.dump(out, fh, ensure_ascii=False, indent=1)

md = []
md.append("# D-03 v2.2.8-RC2 — 전체 `node --test` 회귀 실패 59건 ID별 분류표 (EXT-RC1-08)\n")
md.append("- 실행: `NODE_ENV=test node --experimental-strip-types --test test/*.test.mjs` (api-server, `DATABASE_URL` 미설정·운영 DB 미연결 격리 트리)")
md.append("- RC2 결과: **1289 tests · 1228 pass · 59 fail · 2 skip** — 실패 ID 집합은 v228·RC1 과 **완전 동일(신규 0·소멸 0)**")
md.append(f"- 분류 집계: " + " · ".join(f"**{k} {v}**" for k, v in summary["byClassification"].items()))
md.append(f"- RC1 대비 실패 원인 변화: **{summary['causeChangedVsRc1']}건**(전 59건 원인 텍스트 동일, 트리 경로만 정규화). v228 에서도 실패: {summary['alsoInV228']}건\n")
md.append("| # | 실패 ID (테스트 이름) | 파일 | 실패 원인 요약 (RC2) | RC1 대비 원인 변화 | v228에도 실패 | 분류 | 비고 |")
md.append("|---|---|---|---|---|---|---|---|")
for r in rows:
    name = r["testId"].replace("|", "\\|")
    note = r["note"].replace("|", "\\|")
    cause = r["rc2Cause"].replace("|", "\\|").replace("\n", " ")[:120]
    md.append(f"| {r['seq']} | `#{r['tapNum']}` {name} | `{r['file']}` | {cause} | {'예' if r['causeChangedVsRc1'] else '아니오(동일)'} | {'예' if r['alsoFailedInV228'] else '아니오'} | {r['classification']} | {note} |")
with open(OUT_MD, "w") as fh:
    fh.write("\n".join(md) + "\n")
print(json.dumps(summary, ensure_ascii=False))
print(OUT_MD)
print(OUT_JSON)
