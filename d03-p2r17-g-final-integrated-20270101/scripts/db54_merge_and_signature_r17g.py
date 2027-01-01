#!/usr/bin/env python3
"""D-03 P2-R17-G — merge DB54 per-batch results into db54-final and compare failure
signatures against the R16-G baseline (results/db54-final)."""
import os, json, shutil, re, hashlib, collections

BASE = "/workspace/.tmp/d03_r17g"
RES = f"{BASE}/results"
FINAL = f"{RES}/db54-final"
OURS_DIRS = [f"{RES}/db54-batch{b}" for b in (1, 2, 3)]
REF = "/workspace/downloads/d03-p2r16-g-final-integrated-20270101/results/db54-final"

# ---- merge state/logs ----
os.makedirs(FINAL, exist_ok=True)
merged = {"files": {}, "order": []}
for d in OURS_DIRS:
    st = json.load(open(f"{d}/state.json"))
    for f in st["order"]:
        merged["files"][f] = st["files"][f]
        merged["order"].append(f)
    for fn in os.listdir(d):
        if fn.endswith((".log", ".jsonl")):
            shutil.copyfile(f"{d}/{fn}", f"{FINAL}/{fn}")
json.dump(merged, open(f"{FINAL}/state.json", "w"), ensure_ascii=False, indent=1)
last = json.load(open(f"{RES}/db54-batch3/last-run.json"))
last["mergedBatches"] = ["db54-batch1", "db54-batch2", "db54-batch3"]
last["mergedFiles"] = len(merged["files"])
json.dump(last, open(f"{FINAL}/last-run.json", "w"), ensure_ascii=False, indent=1)

# ---- failure signature compare ----
ANSI = re.compile(r"\x1b\[[0-9;]*m")
DATE_CSV = re.compile(r"\d{4}-\d{2}-\d{2}(?=\.csv)")

def norm(s):
    s = ANSI.sub("", s)
    for t in ("d03_r8g/dart", "d03_r10g/dart", "d03_r9b/dart", "d03_r9c/dart", "d03_r12g/dart", "d03_r13g/dart",
              "d03_r15g/dart", "d03_r16g/dart", "d03_r17g/dart", "d03_r11b/dart", "d03_r11a/dart", "d03_r12a/dart", "d03_r12b/dart"):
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
            i += 1; continue
        name = m.group(2).strip()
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
        sig_text = "\n".join(["ERROR:", diag["errorBlock"] or "", "CODE:", diag["code"] or "", "OPERATOR:", diag["operator"] or ""])
        sig_text = re.sub(r"[ \t]+\n", "\n", sig_text).strip()
        sig_text_dn = DATE_CSV.sub("<DATE>", sig_text)
        failures.append({"name": name, "signatureHash": hashlib.sha256(sig_text.encode()).hexdigest(),
                         "signatureHashDateNormalized": hashlib.sha256(sig_text_dn.encode()).hexdigest(),
                         "signatureText": sig_text})
        i = j
    return failures

def collect(d):
    st = json.load(open(f"{d}/state.json"))
    out = []
    for f, v in st["files"].items():
        lp = f"{d}/{f.split('/')[-1]}.log"
        out.extend(parse_tap_failures(lp))
    return out

new = collect(FINAL); old = collect(REF)
n_names = collections.Counter(x["name"] for x in new)
o_names = collections.Counter(x["name"] for x in old)
new_only = sorted((n_names - o_names).elements())
resolved = sorted((o_names - n_names).elements())
by_name_new = collections.defaultdict(list)
for x in new: by_name_new[x["name"]].append(x)
by_name_old = collections.defaultdict(list)
for x in old: by_name_old[x["name"]].append(x)
same_strict = 0; same_dn = 0; changed = []
for n in sorted(set(n_names) & set(o_names)):
    ns = sorted(x["signatureHash"] for x in by_name_new[n])
    os_ = sorted(x["signatureHash"] for x in by_name_old[n])
    nd = sorted(x["signatureHashDateNormalized"] for x in by_name_new[n])
    od = sorted(x["signatureHashDateNormalized"] for x in by_name_old[n])
    if ns == os_: same_strict += 1
    if nd == od: same_dn += 1
    if nd != od: changed.append(n)
out = {"baseline": REF, "current": FINAL, "newFailures": len(new), "baselineFailures": len(old),
       "newOnlyNames": new_only, "resolvedNames": resolved,
       "sameStrictCount": same_strict, "sameDateNormalizedCount": same_dn, "changedSignatures": changed,
       "failures": new}
json.dump(out, open(f"{RES}/db54-failure-signatures-vs-r16g.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({k: out[k] for k in ("newFailures", "baselineFailures", "newOnlyNames", "resolvedNames", "sameStrictCount", "sameDateNormalizedCount", "changedSignatures")}, ensure_ascii=False))
