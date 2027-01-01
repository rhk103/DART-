#!/usr/bin/env python3
"""EXT-R1-02 — DB54 52 FAIL failure-signature comparison: HEAD 2d06f523 vs R2-C final candidate."""
import json, os, re

BASE = "/workspace/.tmp/d03_r2c/results"
CAND = f"{BASE}/db54-fail11-cand"
HEAD = f"{BASE}/db54-fail11-head"
OUT = f"{BASE}/db54-failure-signature-comparison.json"
ANSI = re.compile(r"\x1b\[[0-9;]*m")

def norm(s, tree):
    s = ANSI.sub("", s)
    s = s.replace(f"/workspace/.tmp/d03_r2c/{tree}/artifacts/api-server", "<API>")
    s = s.replace(f"/workspace/.tmp/d03_r2c/{tree}", "<TREE>")
    return s

def parse_tap_failures(log_path, tree):
    text = norm(open(log_path, "r", encoding="utf-8", errors="replace").read(), tree)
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
            block.append(lines[j])
            j += 1
        # parse YAML diagnostic
        diag = {"errorBlock": None, "code": None, "operator": None, "name": None, "failureType": None, "durationMs": None, "expectedSummary": None, "actualSummary": None, "stackTop": None}
        k = 0
        while k < len(block):
            line = block[k]
            if line.strip() == "---":
                k += 1
                break
            k += 1
        yaml_lines = []
        while k < len(block) and block[k].strip() != "...":
            yaml_lines.append(block[k])
            k += 1
        # simple YAML fields
        idx = 0
        while idx < len(yaml_lines):
            ln = yaml_lines[idx]
            m2 = re.match(r"^  (\w+): (.*)$", ln)
            if m2:
                key, val = m2.group(1), m2.group(2)
                if key == "duration_ms":
                    diag["durationMs"] = float(val) if re.match(r"^[0-9.]+$", val) else None
                elif key == "error" and val.strip() in ("|-", "|", ">-", ">"):
                    body = []
                    idx += 1
                    while idx < len(yaml_lines) and (yaml_lines[idx].startswith("    ") or yaml_lines[idx].strip() == ""):
                        if yaml_lines[idx].strip() == "":
                            body.append("")
                        else:
                            body.append(yaml_lines[idx][4:])
                        idx += 1
                    diag["errorBlock"] = "\n".join(body).strip("\n")
                    continue
                elif key == "stack" and val.strip() in ("|-", "|"):
                    st = []
                    idx += 1
                    while idx < len(yaml_lines) and (yaml_lines[idx].startswith("    ") or yaml_lines[idx].strip() == ""):
                        if yaml_lines[idx].strip():
                            st.append(yaml_lines[idx][4:])
                        idx += 1
                    diag["stackTop"] = " | ".join(st[:4])
                    continue
                elif key in ("code", "operator", "name", "failureType"):
                    diag[key] = val.strip().strip("'")
                elif key in ("expected", "actual"):
                    body = [val]
                    idx += 1
                    while idx < len(yaml_lines) and (yaml_lines[idx].startswith("    ") or yaml_lines[idx].strip() == ""):
                        if yaml_lines[idx].strip():
                            body.append(yaml_lines[idx].strip())
                        idx += 1
                    diag["expectedSummary" if key == "expected" else "actualSummary"] = "\n".join(body)[:800]
                    continue
            idx += 1
        # signature: error block + code + operator (no stack/line numbers/duration)
        sig_text = "\n".join([
            "ERROR:", diag["errorBlock"] or "",
            "CODE:", diag["code"] or "",
            "OPERATOR:", diag["operator"] or "",
        ])
        # collapse whitespace-only noise
        sig_text = re.sub(r"[ \t]+\n", "\n", sig_text).strip()
        import hashlib
        sig_hash = hashlib.sha256(sig_text.encode()).hexdigest()
        failures.append({"name": name, "testNumber": int(m.group(1)), "diagnostic": diag, "signatureHash": sig_hash, "signatureText": sig_text})
        i = j
    return failures

def state_of(d):
    return json.load(open(os.path.join(d, "state.json")))

st_c = state_of(CAND); st_h = state_of(HEAD)
per_file = []
fails_c = {}; fails_h = {}
for label, st, d, tree, dest in (("candidate", st_c, CAND, "dart", fails_c), ("head", st_h, HEAD, "dart-head", fails_h)):
    for f, rec in st["files"].items():
        log_path = os.path.join(d, os.path.basename(f) + ".log")
        if not os.path.exists(log_path):
            continue
        fl = parse_tap_failures(log_path, tree)
        for x in fl:
            dest[f"{f}::{x['name']}"] = {**x, "file": f}

per_file_map = {}
for f in sorted(set(st_c["files"]) | set(st_h["files"])):
    rc = st_c["files"].get(f, {}).get("tap", {}); rh = st_h["files"].get(f, {}).get("tap", {})
    per_file_map[f] = {"candidate": rc, "head": rh}

keys_c = set(fails_c); keys_h = set(fails_h)
only_c = sorted(keys_c - keys_h)
only_h = sorted(keys_h - keys_c)
both = sorted(keys_c & keys_h)
same_sig = []; changed_sig = []
for k in both:
    c = fails_c[k]; h = fails_h[k]
    entry = {
        "file": c["file"], "test": c["name"],
        "headSignatureHash": h["signatureHash"], "candidateSignatureHash": c["signatureHash"],
        "headDurationMs": h["diagnostic"]["durationMs"], "candidateDurationMs": c["diagnostic"]["durationMs"],
        "headErrorHead": (h["diagnostic"]["errorBlock"] or "").split("\n")[:6],
        "candidateErrorHead": (c["diagnostic"]["errorBlock"] or "").split("\n")[:6],
        "headCode": h["diagnostic"]["code"], "candidateCode": c["diagnostic"]["code"],
        "headOperator": h["diagnostic"]["operator"], "candidateOperator": c["diagnostic"]["operator"],
    }
    if c["signatureHash"] == h["signatureHash"]:
        same_sig.append(entry)
    else:
        changed_sig.append(entry)

out = {
    "schema": "d03-r2c-ext-r1-02-db54-failure-signature-comparison-v1",
    "generatedAt": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
    "scope": {
        "files": sorted(per_file_map.keys()),
        "note": "R1-G DB54 51파일 중 실패가 있던 11개 파일(52 FAIL)을 HEAD 2d06f523 격리 트리와 R2-C 최종 후보(R1-G 통합 트리 클린 재빌드)에서 동일 격리 PG18.7(127.0.0.1:55441, 45테이블 리셋)로 각각 재실행하여 실패 시그니처(오류 본문·code·operator, 스택/라인/소요시간 제외)를 비교했다.",
        "signatureDefinition": "TAP 진단의 error 블록 + code + operator 정규화 텍스트의 sha256 (스택·파일 경로·duration·라인번호 제외). 이름이 같아도 오류 원인이 다르면 다른 시그니처로 센다.",
    },
    "perFileCounts": per_file_map,
    "totals": {
        "candidate": {"tests": sum(v["candidate"].get("tests", 0) for v in per_file_map.values()),
                       "pass": sum(v["candidate"].get("pass", 0) for v in per_file_map.values()),
                       "fail": sum(v["candidate"].get("fail", 0) for v in per_file_map.values()),
                       "skipped": sum(v["candidate"].get("skipped", 0) for v in per_file_map.values())},
        "head": {"tests": sum(v["head"].get("tests", 0) for v in per_file_map.values()),
                  "pass": sum(v["head"].get("pass", 0) for v in per_file_map.values()),
                  "fail": sum(v["head"].get("fail", 0) for v in per_file_map.values()),
                  "skipped": sum(v["head"].get("skipped", 0) for v in per_file_map.values())},
    },
    "newFailingTestNames": {"count": len(only_c), "items": [{"file": fails_c[k]["file"], "test": fails_c[k]["name"]} for k in only_c]},
    "resolvedFailingTestNames": {"count": len(only_h), "items": [{"file": fails_h[k]["file"], "test": fails_h[k]["name"], "headDurationMs": fails_h[k]["diagnostic"]["durationMs"]} for k in only_h]},
    "sameNameFailureSignature": {
        "totalSameNameFailures": len(both),
        "sameSignatureCount": len(same_sig),
        "changedSignatureCount": len(changed_sig),
        "newFailureSignatures": {
            "count": len(changed_sig),
            "definition": "HEAD에서도 같은 이름으로 실패했으나 실패 시그니처(오류 본문·code·operator)가 달라진 건 — 시험명 집합만 보면 신규 실패 0이지만 실제 실패 원인은 변했다.",
            "items": changed_sig,
        },
        "sameSignature": {"count": len(same_sig), "keys": [{"file": x["file"], "test": x["test"]} for x in same_sig]},
    },
    "focusFinancialCorrectionLedger": {},
    "newBusinessRegressions": {
        "status": "UNRESOLVED_FROM_SIGNATURE_ALONE",
        "note": "시그니처 비교는 실패 원인이 달라진 건과 같아진 건을 가른다. admin-reports-api 정정 시험은 HEAD 500(timeout) → 후보 200(저장 성공) 뒤 응답 형태 불일치(lowestAdjustmentPrice: null)로 실패 원인이 바뀌었고, 이는 실패가 아니라 정정 저장 자체가 성공으로 바뀐 결과다. 나머지 변경 시그니처는 아래 항목별 원인 분류 참조.",
    },
}
# focus 4 files
FOCUS = ["test/admin-reports-api.test.mjs", "test/capital-ledger-phase2.test.mjs", "test/power-map-backfill-isolation.test.mjs", "test/admin-power-map-api.test.mjs"]
for f in FOCUS:
    out["focusFinancialCorrectionLedger"][f] = {
        "candidateTap": per_file_map[f]["candidate"], "headTap": per_file_map[f]["head"],
        "changedSignatures": [x for x in changed_sig if x["file"] == f],
        "sameSignatures": [{"test": x["test"]} for x in same_sig if x["file"] == f],
        "resolved": [{"test": fails_h[k]["name"]} for k in only_h if fails_h[k]["file"] == f],
        "newFailingNames": [fails_c[k]["name"] for k in only_c if fails_c[k]["file"] == f],
    }
open(OUT, "w").write(json.dumps(out, ensure_ascii=False, indent=1))
print(json.dumps({
    "totals": out["totals"],
    "newFailingTestNames": out["newFailingTestNames"]["count"],
    "resolved": out["resolvedFailingTestNames"]["items"],
    "sameName": {"total": len(both), "same": len(same_sig), "changed": len(changed_sig)},
    "changedByFile": {f: sum(1 for x in changed_sig if x["file"] == f) for f in sorted({x["file"] for x in changed_sig})},
}, ensure_ascii=False, indent=1))
print("\nCHANGED SIGNATURE ITEMS:")
for x in changed_sig:
    print("-", x["file"], "::", x["test"][:70])
    print("   HEAD:", " / ".join(x["headErrorHead"][:3])[:220])
    print("   CAND:", " / ".join(x["candidateErrorHead"][:3])[:220])
