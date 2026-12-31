#!/usr/bin/env python3
"""D-03 P2-R9-G — final-single-fingerprint 매니페스트 4종 계약 검증 (first/final/normalized/pathstamp-normalized)."""
import hashlib, json, os, re, subprocess

BASE = "/workspace/.tmp/d03_r13g"
TREE = f"{BASE}/dart"
RES = f"{BASE}/results"
LINE_RE = re.compile(rb"^([0-9a-f]{64})  (.+)$")
EXPECT_LINES = 1801
EXPECT_PREFIX = {"api-dist/": 194, "admin-dist/": 104, "source(no-prefix)": 1503}

def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()

def parse_manifest_bytes(data):
    info = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
            "has_bom": data.startswith(b"\xef\xbb\xbf"), "cr_count": data.count(b"\r"),
            "lf_count": data.count(b"\n"), "ends_with_single_lf": data.endswith(b"\n") and not data.endswith(b"\n\n")}
    errors = []
    if info["has_bom"]: errors.append("BOM present")
    if info["cr_count"]: errors.append("CR present")
    if not info["ends_with_single_lf"]: errors.append("EOF newline != single LF")
    lines = data.split(b"\n")[:-1]
    info["line_count"] = len(lines)
    paths = []
    for i, ln in enumerate(lines):
        m = LINE_RE.match(ln)
        if not m: errors.append(f"line {i+1} fails record grammar"); continue
        paths.append(m.group(2).decode("utf-8"))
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
    return info, errors

def parse_component(path):
    d = {}
    for ln in open(path, encoding="utf-8").read().splitlines():
        h, rel = ln.split("  ", 1)
        d[rel] = h
    return d

def build_entries(tag):
    src = parse_component(f"{RES}/source-files-{tag}.sha256")
    api = parse_component(f"{RES}/api-dist-files-{tag}.sha256")
    adm = parse_component(f"{RES}/admin-dist-files-{tag}.sha256")
    lines = [f"{h}  {rel}\n" for rel, h in src.items()]
    lines += [f"{h}  api-dist/{rel}\n" for rel, h in api.items()]
    lines += [f"{h}  admin-dist/{rel}\n" for rel, h in adm.items()]
    lines.sort(key=lambda s: s.encode())
    return "".join(lines).encode(), src, api, adm

out = {"schema": "d03-r13g-manifest-contract-check-v1", "manifests": {}, "errors": []}
for role in ("first", "final", "normalized", "pathstamp-normalized"):
    p = f"{RES}/final-single-fingerprint-{role}.manifest.sha256"
    data = open(p, "rb").read()
    info, errors = parse_manifest_bytes(data)
    out["manifests"][role] = {"file": os.path.basename(p), **info, "errors": errors}
    out["errors"] += [f"{role}: {e}" for e in errors]
    if info["line_count"] != EXPECT_LINES: out["errors"].append(f"{role}: line_count {info['line_count']} != {EXPECT_LINES}")
    if info["prefixCounts"] != EXPECT_PREFIX: out["errors"].append(f"{role}: prefix counts {info['prefixCounts']}")

for tag in ("first", "final"):
    blob, src, api, adm = build_entries(tag)
    rp = f"{RES}/final-single-fingerprint-{tag}.manifest.sha256"
    same = hashlib.sha256(blob).hexdigest() == sha_file(rp)
    out["manifests"][tag]["reconstructedFromComponentsMatches"] = same
    if not same: out["errors"].append(f"{tag}: component reconstruction mismatch")
    out.setdefault("componentManifests", {})[tag] = {
        "source": {"count": len(src), "sha256": sha_file(f"{RES}/source-files-{tag}.sha256")},
        "apiDist": {"count": len(api), "sha256": sha_file(f"{RES}/api-dist-files-{tag}.sha256")},
        "adminDist": {"count": len(adm), "sha256": sha_file(f"{RES}/admin-dist-files-{tag}.sha256")}}

# independent re-hash from tree equals final
src_files = sorted(set(subprocess.check_output(["git", "-C", TREE, "ls-files"]).decode().splitlines()), key=lambda s: s.encode())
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
out["independentTreeRebuild"] = {"files": len(lines), "bytes": len(rebuilt), "sha256": hashlib.sha256(rebuilt).hexdigest(),
                                 "equalsFinalManifest": hashlib.sha256(rebuilt).hexdigest() == sha_file(f"{RES}/final-single-fingerprint-final.manifest.sha256")}
if not out["independentTreeRebuild"]["equalsFinalManifest"]: out["errors"].append("independent tree rebuild != final manifest")

# normalized (stamp) = first raw
def stamp_of(p):
    return re.search(r"version=(\S+) commit=(\S+) buildTime=(\S+)", open(p, encoding="utf-8").read().strip().splitlines()[-1]).groups()
fver, fcommit, fbt = stamp_of(f"{BASE}/logs/build-api.log")
nver, ncommit, nbt = stamp_of(f"{BASE}/logs/build-api-final.log")
final_api = parse_component(f"{RES}/api-dist-files-final.sha256")
first_api = parse_component(f"{RES}/api-dist-files-first.sha256")
norm_ok = 0
for rel, h in final_api.items():
    b = open(f"{TREE}/artifacts/api-server/dist/{rel}", "rb").read()
    b = b.replace(nver.encode(), fver.encode()).replace(nbt.encode(), fbt.encode())
    if hashlib.sha256(b).hexdigest() == first_api.get(rel): norm_ok += 1
out["normalization"] = {"rules": ["N1 version=<final> -> version=<first>", "N2 buildTime=<final> -> buildTime=<first>"],
                        "firstStamp": {"version": fver, "commit": fcommit, "buildTime": fbt},
                        "finalStamp": {"version": nver, "commit": ncommit, "buildTime": nbt},
                        "rawDiffFiles": [k for k in sorted(set(final_api) | set(first_api)) if final_api.get(k) != first_api.get(k)],
                        "normalizedFilesMatchFirst": norm_ok, "apiDistFileCount": len(final_api),
                        "normalizedEqualsFirstRaw": sha_file(f"{RES}/final-single-fingerprint-normalized.manifest.sha256") == sha_file(f"{RES}/final-single-fingerprint-first.manifest.sha256")}
if norm_ok != len(final_api): out["errors"].append("stamp normalization mismatch")
if not out["normalization"]["normalizedEqualsFirstRaw"]: out["errors"].append("normalized != first raw")

# path+stamp normalized: reconstruct independently from tree
ROOT = TREE.encode(); PH = b"<BUILD_ROOT>"
pl = [f"{sha_file(os.path.join(TREE, r))}  {r}\n" for r in src_files]
for rel in parse_component(f"{RES}/admin-dist-files-final.sha256"):
    b = open(f"{TREE}/artifacts/dart-admin/dist/public/{rel}", "rb").read().replace(ROOT, PH)
    pl.append(f"{hashlib.sha256(b).hexdigest()}  admin-dist/{rel}\n")
path_dep = 0
for rel in final_api:
    b = open(f"{TREE}/artifacts/api-server/dist/{rel}", "rb").read()
    if ROOT in b: path_dep += 1
    b = b.replace(nver.encode(), fver.encode()).replace(nbt.encode(), fbt.encode()).replace(ROOT, PH)
    pl.append(f"{hashlib.sha256(b).hexdigest()}  api-dist/{rel}\n")
pl.sort(key=lambda s: s.encode())
pblob = "".join(pl).encode()
out["pathAndStampNormalization"] = {"rootToken": TREE, "pathDependentApiFiles": path_dep,
                                    "reconstructedSha256": hashlib.sha256(pblob).hexdigest(),
                                    "equalsPathstampManifest": hashlib.sha256(pblob).hexdigest() == sha_file(f"{RES}/final-single-fingerprint-pathstamp-normalized.manifest.sha256")}
if not out["pathAndStampNormalization"]["equalsPathstampManifest"]: out["errors"].append("pathstamp reconstruction mismatch")

out["allPass"] = len(out["errors"]) == 0
json.dump(out, open(f"{RES}/manifest-contract-check.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({"allPass": out["allPass"], "errors": out["errors"],
                  "manifests": {k: {"lines": v["line_count"], "bytes": v["bytes"], "sha256": v["sha256"]} for k, v in out["manifests"].items()},
                  "rebuild": out["independentTreeRebuild"], "norm": out["normalization"], "pathstamp": out["pathAndStampNormalization"]}, ensure_ascii=False, indent=1))
