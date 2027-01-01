#!/usr/bin/env python3
"""D-03 P2-R4-G — final-single-fingerprint 매니페스트 계약 검증 (EXT-R3-01 계약 그대로, R4-G 산출물 대상)."""
import hashlib, json, os, re, subprocess

BASE = "/workspace/.tmp/d03_r4g"
TREE = f"{BASE}/dart"
RES = f"{BASE}/results"
LINE_RE = re.compile(rb"^([0-9a-f]{64})  (.+)$")

def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()

def parse_manifest_bytes(data):
    info = {
        "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
        "has_bom": data.startswith(b"\xef\xbb\xbf"), "cr_count": data.count(b"\r"),
        "lf_count": data.count(b"\n"), "ends_with_single_lf": data.endswith(b"\n") and not data.endswith(b"\n\n"),
    }
    errors = []
    if info["has_bom"]: errors.append("BOM present")
    if info["cr_count"]: errors.append("CR present")
    if not info["ends_with_single_lf"]: errors.append("EOF newline != single LF")
    lines = data.split(b"\n")[:-1]
    info["line_count"] = len(lines)
    paths = []; entries = []
    for i, ln in enumerate(lines):
        m = LINE_RE.match(ln)
        if not m: errors.append(f"line {i+1} fails record grammar"); continue
        h, path = m.group(1).decode(), m.group(2).decode("utf-8")
        paths.append(path); entries.append((h, path, ln.decode("utf-8") + "\n"))
    info["unique_paths"] = len(set(paths))
    if len(set(paths)) != len(paths): errors.append("duplicate paths")
    sorted_ok = all(lines[i] <= lines[i+1] for i in range(len(lines)-1))
    info["sortedByWholeLineBytesAsc"] = sorted_ok
    if not sorted_ok: errors.append("not sorted by whole line bytes")
    prefixes = {"api-dist/": 0, "admin-dist/": 0, "source(no-prefix)": 0}
    for p in paths:
        if p.startswith("api-dist/"): prefixes["api-dist/"] += 1
        elif p.startswith("admin-dist/"): prefixes["admin-dist/"] += 1
        else: prefixes["source(no-prefix)"] += 1
    info["prefixCounts"] = prefixes
    info["allPathsAscii"] = all(all(ord(ch) < 128 for ch in p) for p in paths)
    return info, errors, entries

def parse_component(path):
    d = {}
    for ln in open(path, encoding="utf-8").read().splitlines():
        h, rel = ln.split("  ", 1)
        d[rel] = h
    return d

def build_entries(tree, tag):
    src = parse_component(f"{RES}/source-files-{tag}.sha256")
    api = parse_component(f"{RES}/api-dist-files-{tag}.sha256")
    adm = parse_component(f"{RES}/admin-dist-files-{tag}.sha256")
    lines = [f"{h}  {rel}\n" for rel, h in src.items()]
    lines += [f"{h}  api-dist/{rel}\n" for rel, h in api.items()]
    lines += [f"{h}  admin-dist/{rel}\n" for rel, h in adm.items()]
    lines.sort(key=lambda s: s.encode())
    return "".join(lines).encode(), src, api, adm

out = {"schema": "d03-r4g-manifest-contract-check-v1", "manifests": {}, "errors": []}
# 1) contract check on three combined manifests
for role in ("first", "final", "normalized"):
    p = f"{RES}/final-single-fingerprint-{role}.manifest.sha256"
    data = open(p, "rb").read()
    info, errors, entries = parse_manifest_bytes(data)
    out["manifests"][role] = {"file": os.path.basename(p), **info, "errors": errors}
    out["errors"] += [f"{role}: {e}" for e in errors]
    if info["line_count"] != 1779: out["errors"].append(f"{role}: line_count {info['line_count']} != 1779")
    if info["prefixCounts"] != {"api-dist/": 192, "admin-dist/": 104, "source(no-prefix)": 1483}:
        out["errors"].append(f"{role}: prefix counts {info['prefixCounts']}")

# 2) component reconstruction equals combined manifest (byte-exact)
for tag in ("first", "final"):
    blob, src, api, adm = build_entries(TREE, tag)
    rp = f"{RES}/final-single-fingerprint-{tag}.manifest.sha256"
    same = hashlib.sha256(blob).hexdigest() == sha_file(rp)
    out["manifests"][tag]["reconstructedFromComponentsMatches"] = same
    if not same: out["errors"].append(f"{tag}: component reconstruction mismatch")
    out.setdefault("componentManifests", {})[tag] = {
        "source": {"count": len(src), "sha256": sha_file(f"{RES}/source-files-{tag}.sha256")},
        "apiDist": {"count": len(api), "sha256": sha_file(f"{RES}/api-dist-files-{tag}.sha256")},
        "adminDist": {"count": len(adm), "sha256": sha_file(f"{RES}/admin-dist-files-{tag}.sha256")},
    }

# 3) independent re-hash from the actual tree (final)
src_files = sorted(set(subprocess.check_output(["git", "ls-files"], cwd=TREE).decode().splitlines()), key=lambda s: s.encode())
def walk(root, prefix):
    outl = []
    for dp, _dn, fn in os.walk(root):
        for f in fn:
            p = os.path.join(dp, f)
            if os.path.islink(p) or not os.path.isfile(p): continue
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            outl.append(f"{sha_file(p)}  {prefix}{rel}\n")
    return outl
lines = [f"{sha_file(os.path.join(TREE, r))}  {r}\n" for r in src_files]
lines += walk(f"{TREE}/artifacts/api-server/dist", "api-dist/")
lines += walk(f"{TREE}/artifacts/dart-admin/dist/public", "admin-dist/")
lines.sort(key=lambda s: s.encode())
rebuilt = "".join(lines).encode()
out["independentTreeRebuild"] = {
    "files": len(lines), "bytes": len(rebuilt), "sha256": hashlib.sha256(rebuilt).hexdigest(),
    "equalsFinalManifest": hashlib.sha256(rebuilt).hexdigest() == sha_file(f"{RES}/final-single-fingerprint-final.manifest.sha256"),
}
if not out["independentTreeRebuild"]["equalsFinalManifest"]: out["errors"].append("independent tree rebuild != final manifest")

# 4) normalized: replace final stamp tokens with first stamp tokens in the 3 api files, recompute, re-sort
final_api = parse_component(f"{RES}/api-dist-files-final.sha256")
first_api = parse_component(f"{RES}/api-dist-files-first.sha256")
m = re.search(r"version=(\S+) commit=(\S+) buildTime=(\S+)", open(f"{BASE}/logs/build-api.log", encoding="utf-8").read().strip().splitlines()[-1]).groups()
fver, fcommit, fbt = m
m = re.search(r"version=(\S+) commit=(\S+) buildTime=(\S+)", open(f"{BASE}/logs/build-api-final.log", encoding="utf-8").read().strip().splitlines()[-1]).groups()
nver, ncommit, nbt = m
diff_files = [k for k in sorted(set(final_api) | set(first_api)) if final_api.get(k) != first_api.get(k)]
norm_ok = 0
for rel, h in final_api.items():
    b = open(f"{TREE}/artifacts/api-server/dist/{rel}", "rb").read()
    b = b.replace(nver.encode(), fver.encode()).replace(nbt.encode(), fbt.encode())
    if hashlib.sha256(b).hexdigest() == first_api.get(rel): norm_ok += 1
out["normalization"] = {
    "rules": ["N1 version=<final> -> version=<first>", "N2 buildTime=<final> -> buildTime=<first>"],
    "firstStamp": {"version": fver, "commit": fcommit, "buildTime": fbt},
    "finalStamp": {"version": nver, "commit": ncommit, "buildTime": nbt},
    "rawDiffFiles": diff_files, "normalizedFilesMatchFirst": norm_ok, "apiDistFileCount": len(final_api),
    "normalizedEqualsFirstRaw": sha_file(f"{RES}/final-single-fingerprint-normalized.manifest.sha256") == sha_file(f"{RES}/final-single-fingerprint-first.manifest.sha256"),
}
if norm_ok != len(final_api): out["errors"].append("normalization mismatch")
if not out["normalization"]["normalizedEqualsFirstRaw"]: out["errors"].append("normalized != first raw")

out["allPass"] = len(out["errors"]) == 0
json.dump(out, open(f"{RES}/manifest-contract-check.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({"allPass": out["allPass"], "errors": out["errors"], "manifests": {k: {"lines": v["line_count"], "bytes": v["bytes"], "sha256": v["sha256"]} for k, v in out["manifests"].items()}, "rebuild": out["independentTreeRebuild"], "norm": out["normalization"]}, ensure_ascii=False, indent=1))
