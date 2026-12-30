import re
ANSI = re.compile(r"\x1b\[[0-9;]*m")
DATE_CSV = re.compile(r"\d{4}-\d{2}-\d{2}(?=\.csv)")
def norm(s):
    s = ANSI.sub("", s)
    for t in ("d03_r2c/dart-head", "d03_r2c/dart", "d03_r1g/dart", "d03_r4g/dart", "d03_r5g/dart"):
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


import json, os, hashlib
BASE = "/workspace/.tmp/d03_r10g"
OURS = f"{BASE}/results/db54-final"
R3G = "/workspace/downloads/d03-p2r4-g-final-integrated-20261229/results/db54-final"
st_o = json.load(open(f"{OURS}/state.json")); st_b = json.load(open(f"{R3G}/state.json"))
failing = sorted([f for f, v in st_o["files"].items() if v["tap"].get("fail", 0) > 0])
def load(d):
    out = {}
    for f in failing:
        p = os.path.join(d, os.path.basename(f) + ".log")
        if os.path.exists(p):
            for x in parse_tap_failures(p):
                out[f"{f}::{x['name']}"] = x
    return out
cur = load(OURS); base = load(R3G)
both = sorted(set(cur) & set(base))
same = [k for k in both if cur[k]["signatureHashDateNormalized"] == base[k]["signatureHashDateNormalized"]]
changed = [k for k in both if cur[k]["signatureHashDateNormalized"] != base[k]["signatureHashDateNormalized"]]
same_strict = [k for k in both if cur[k]["signatureHash"] == base[k]["signatureHash"]]
res = {
  "schema": "d03-r5g-db54-signature-vs-r4g-v1",
  "baseline": "d03-p2r4-g-final-integrated-20261229/results/db54-final (R4-G 51 files)",
  "current": "d03_r5g/results/db54-final (R5-G 51 files)",
  "failingFiles": failing,
  "currentFailures": len(cur), "baselineFailures": len(base),
  "newFailingNames": sorted(set(cur) - set(base)),
  "resolvedFailingNames": sorted(set(base) - set(cur)),
  "sameNameTotal": len(both),
  "sameSignatureDateNormalized": len(same), "changedSignatureDateNormalized": len(changed),
  "sameSignatureStrict": len(same_strict),
  "changed": [{"key": k,
               "baselineErrorHead": (base[k]["diagnostic"]["errorBlock"] or "").split("\n")[:4],
               "currentErrorHead": (cur[k]["diagnostic"]["errorBlock"] or "").split("\n")[:4],
               "baselineCode": base[k]["diagnostic"]["code"], "currentCode": cur[k]["diagnostic"]["code"],
               "baselineOperator": base[k]["diagnostic"]["operator"], "currentOperator": cur[k]["diagnostic"]["operator"]} for k in changed],
  "strictChanged": [k for k in both if cur[k]["signatureHash"] != base[k]["signatureHash"]],
}
json.dump(res, open(f"{BASE}/results/db54-failure-signatures-vs-r4g.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({k: res[k] for k in ("currentFailures","baselineFailures","sameNameTotal","sameSignatureDateNormalized","changedSignatureDateNormalized","sameSignatureStrict")}))
print("new:", len(res["newFailingNames"]), "resolved:", len(res["resolvedFailingNames"]))
for c in res["changed"]: print("CHANGED", c["key"], c["baselineErrorHead"][:2], "->", c["currentErrorHead"][:2], c["baselineCode"], c["currentCode"])
print("strictChanged:", res["strictChanged"])
