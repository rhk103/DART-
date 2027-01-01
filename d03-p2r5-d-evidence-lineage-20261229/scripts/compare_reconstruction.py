#!/usr/bin/env python3
"""D-03 P2-R5-D / EXT-R4-01 — 독립 재구성 트리 해시를 R4-G 결합 매니페스트와 대조.

입력: /workspace/.tmp/d03_r5d/dart (제품 HEAD archive + cumulative-r4-from-head.patch(88) + api/admin 빌드)
기준: R4-G results/{source,api-dist,admin-dist} 매니페스트 + final-single-fingerprint 3종
정규화(대조를 위한 치환 — 기록값을 바꾸지 않음):
  - 빌드 스탬프 2토큰: 우리 빌드 시각 → R4-G 최초(0828/08:28:40) 또는 최종(0910/09:10:19)
  - 빌드 경로 토큰: /workspace/.tmp/d03_r5d/dart → /workspace/.tmp/d03_r4g/dart
출력: results/reconstruction-compare.json
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

BASE = Path("/workspace/.tmp/d03_r5d")
ROOT = BASE / "dart"
G = Path("/workspace/downloads/d03-p2r4-g-final-integrated-20261229")
OUT = Path(
    "/workspace/downloads/d03-p2r5-d-evidence-lineage-20261229/results/reconstruction-compare.json"
)
OUR_ROOT = b"/workspace/.tmp/d03_r5d/dart"
REF_ROOT = b"/workspace/.tmp/d03_r4g/dart"


def digest_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def digest_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def load_manifest(path: Path):
    out = {}
    for ln in path.read_text(encoding="utf-8").splitlines():
        sha, pth = ln.split("  ", 1)
        out[pth] = sha
    return out


def main():
    res = {
        "schema": "d03-p2r5d-ext-r4-01-reconstruction-compare-v1",
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "tree": str(ROOT),
        "referenceTree": "/workspace/.tmp/d03_r4g/dart",
        "normalization": {
            "stampFirst": ["version=20261229-0828", "buildTime=2026-12-29T08:28:40+09:00"],
            "stampFinal": ["version=20261229-0910", "buildTime=2026-12-29T09:10:19+09:00"],
            "path": [OUR_ROOT.decode(), REF_ROOT.decode()],
        },
        "errors": [],
    }

    # 관측 스탬프
    stamp = None
    log = (BASE / "logs/build-api.log").read_text(encoding="utf-8", errors="replace")
    m = re.search(r"빌드 스탬프: version=(\S+) commit=(\S+) buildTime=(\S+)", log)
    if m:
        stamp = m.groups()
    res["observedStamp"] = {"version": stamp[0], "commit": stamp[1], "buildTime": stamp[2]} if stamp else None
    if not stamp:
        res["errors"].append("build stamp not found in build log")

    # 1) 소스 1,483
    src_manifest = load_manifest(G / "results/source-files-final.sha256")
    tracked = set(subprocess.check_output(["git", "-C", str(ROOT), "ls-files"], text=True).splitlines())
    untracked = set()
    for l in subprocess.check_output(["git", "-C", str(ROOT), "status", "--porcelain"], text=True).splitlines():
        if l.startswith("?? "):
            untracked.add(l[3:])
    # status --porcelain may collapse untracked dirs; expand them
    if any(not (ROOT / u).is_file() for u in untracked):
        untracked = set()
        for p in ROOT.rglob("*"):
            if not p.is_file():
                continue
            rel = p.relative_to(ROOT).as_posix()
            if "/node_modules/" in rel or rel.startswith("node_modules/") or any(
                part == "node_modules" for part in Path(rel).parts
            ):
                continue
            if rel.startswith("artifacts/api-server/dist/") or rel.startswith("artifacts/dart-admin/dist/") or rel.startswith("artifacts/dart-admin/node_modules/"):
                continue
            if rel not in tracked:
                untracked.add(rel)
    all_paths = sorted(tracked | untracked)
    res["source"] = {
        "tracked": len(tracked),
        "untrackedNewFromPatch": len(untracked),
        "all": len(all_paths),
        "manifest": len(src_manifest),
        "pathSetsEqual": set(all_paths) == set(src_manifest),
        "pathDiff": sorted(set(all_paths) ^ set(src_manifest))[:20],
    }
    match = mismatch = 0
    mism = []
    for rel, exp in src_manifest.items():
        p = ROOT / rel
        if not p.is_file():
            mism.append({"path": rel, "why": "missing"})
            mismatch += 1
            continue
        got = digest_file(p)
        if got == exp:
            match += 1
        else:
            mismatch += 1
            if len(mism) < 20:
                mism.append({"path": rel, "expected": exp, "actual": got})
    res["source"].update({"match": match, "mismatch": mismatch, "mismatchSample": mism})
    if mismatch or not res["source"]["pathSetsEqual"]:
        res["errors"].append(f"source mismatch={mismatch}")

    # 2) admin dist 104
    adm_manifest = load_manifest(G / "results/admin-dist-files-final.sha256")
    adm_root = ROOT / "artifacts/dart-admin/dist/public"
    adm_actual = {p.relative_to(adm_root).as_posix(): p for p in adm_root.rglob("*") if p.is_file()}
    adm_match = sum(1 for k, v in adm_manifest.items() if k in adm_actual and digest_file(adm_actual[k]) == v)
    res["adminDist"] = {
        "files": len(adm_actual),
        "manifest": len(adm_manifest),
        "pathSetsEqual": set(adm_actual) == set(adm_manifest),
        "rawMatch": adm_match,
    }
    if adm_match != len(adm_manifest) or set(adm_actual) != set(adm_manifest):
        res["errors"].append(f"admin dist mismatch {adm_match}/{len(adm_manifest)}")

    # 3) api dist 192 — raw / 정규화(최초) / 정규화(최종)
    first_m = load_manifest(G / "results/api-dist-files-first.sha256")
    final_m = load_manifest(G / "results/api-dist-files-final.sha256")
    api_root = ROOT / "artifacts/api-server/dist"
    api_actual = {p.relative_to(api_root).as_posix(): p for p in api_root.rglob("*") if p.is_file()}

    def normalize(data: bytes, stamp_tuple, root_repl):
        v, bt = stamp_tuple
        # 실제 산출물의 스탬프는 코드 상수로 들어간다: version: true ? "20261229-1841" : "" / buildTime: true ? "..." : ""
        data = data.replace(f'"{stamp[0]}"'.encode(), f'"{v}"'.encode())
        data = data.replace(f'"{stamp[2]}"'.encode(), f'"{bt}"'.encode())
        data = data.replace(f"version={stamp[0]}".encode(), f"version={v}".encode())
        data = data.replace(f"buildTime={stamp[2]}".encode(), f"buildTime={bt}".encode())
        data = data.replace(OUR_ROOT, root_repl)
        return data

    raw_first = raw_final = norm_first = norm_final = 0
    diff_paths = []
    path_dep = []
    for rel, p in api_actual.items():
        b = p.read_bytes()
        h_raw = digest_bytes(b)
        if OUR_ROOT in b:
            path_dep.append(rel)
        if h_raw == first_m.get(rel):
            raw_first += 1
        if h_raw == final_m.get(rel):
            raw_final += 1
        nb1 = normalize(b, ("20261229-0828", "2026-12-29T08:28:40+09:00"), REF_ROOT)
        nb2 = normalize(b, ("20261229-0910", "2026-12-29T09:10:19+09:00"), REF_ROOT)
        h1 = digest_bytes(nb1)
        h2 = digest_bytes(nb2)
        if h1 == first_m.get(rel):
            norm_first += 1
        else:
            if len(diff_paths) < 20:
                diff_paths.append(rel)
        if h2 == final_m.get(rel):
            norm_final += 1
    res["apiDist"] = {
        "files": len(api_actual),
        "manifest": len(first_m),
        "pathSetsEqual": set(api_actual) == set(first_m),
        "rawMatchFirst": raw_first,
        "rawMatchFinal": raw_final,
        "normalizedMatchFirst": norm_first,
        "normalizedMatchFinal": norm_final,
        "pathDependentFiles": len(path_dep),
        "pathDependentList": sorted(path_dep),
        "normalizedMismatchSample": diff_paths,
    }
    if norm_first != 192 or norm_final != 192 or set(api_actual) != set(first_m):
        res["errors"].append(f"api dist normalized first={norm_first} final={norm_final}")

    # 4) 결합 매니페스트 재구성(정규화 후) — 1,779줄 정렬 → sha256
    src_recon = {rel: digest_file(ROOT / rel) for rel in src_manifest}
    api_recon_first = {}
    api_recon_final = {}
    for rel, p in api_actual.items():
        b = p.read_bytes()
        api_recon_first[rel] = digest_bytes(normalize(b, ("20261229-0828", "2026-12-29T08:28:40+09:00"), REF_ROOT))
        api_recon_final[rel] = digest_bytes(normalize(b, ("20261229-0910", "2026-12-29T09:10:19+09:00"), REF_ROOT))
    adm_recon = {rel: digest_file(p) for rel, p in adm_actual.items()}

    def combined(src, api, adm):
        lines = [f"{h}  {p}\n" for p, h in src.items()]
        lines += [f"{h}  api-dist/{p}\n" for p, h in api.items()]
        lines += [f"{h}  admin-dist/{p}\n" for p, h in adm.items()]
        lines = sorted(lines, key=lambda s: s.encode("utf-8"))
        data = "".join(lines).encode("utf-8")
        return digest_bytes(data), len(lines), len(data)

    c_first = combined(src_recon, api_recon_first, adm_recon)
    c_final = combined(src_recon, api_recon_final, adm_recon)
    res["combined"] = {
        "reconstructedFirst": {"sha256": c_first[0], "lines": c_first[1], "bytes": c_first[2]},
        "reconstructedFinal": {"sha256": c_final[0], "lines": c_final[1], "bytes": c_final[2]},
        "expectedFirstRaw": "b2e95fb7c8f7d42bd80b9140dd9e32b489f50a00f76c9191b7e9b521cfc193a7",
        "expectedFinalRaw": "5579b449203b4d2a6e3c85d2b642ec34119118a890064d64727d1c7f6a8623fb",
    }
    res["combined"]["reconstructedFirstMatchesExpected"] = (
        c_first[0] == res["combined"]["expectedFirstRaw"] and c_first[1] == 1779 and c_first[2] == 211348
    )
    res["combined"]["reconstructedFinalMatchesExpected"] = (
        c_final[0] == res["combined"]["expectedFinalRaw"] and c_final[1] == 1779 and c_final[2] == 211348
    )
    if not (res["combined"]["reconstructedFirstMatchesExpected"] and res["combined"]["reconstructedFinalMatchesExpected"]):
        res["errors"].append("combined reconstructed fingerprint mismatch")

    res["ok"] = not res["errors"]
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("ok", "errors", "observedStamp")}, ensure_ascii=False))
    print("source", {k: res["source"][k] for k in ("tracked", "untrackedNewFromPatch", "all", "manifest", "pathSetsEqual", "match", "mismatch")})
    print("admin", res["adminDist"])
    print("api", {k: res["apiDist"][k] for k in ("files", "rawMatchFirst", "rawMatchFinal", "normalizedMatchFirst", "normalizedMatchFinal", "pathDependentFiles")})
    print("combined", res["combined"])
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
