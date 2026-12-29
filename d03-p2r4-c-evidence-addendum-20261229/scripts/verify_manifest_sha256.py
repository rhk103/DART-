#!/usr/bin/env python3
"""D-03 P2-R4-C — final-single-fingerprint 매니페스트 계약 검증 · 독립 체크섬 재측정.

재현 대상: `d03-p2r3-g-final-integrated-20261229/results/final-single-fingerprint-*.manifest.sha256`
계약 문서: `docs/fingerprint-manifest-contract.md`

기능(전부 선택, 조합 가능):
  1) --manifest PATH --role {final,first,normalized}
       · 형식 계약(줄 수 1,776 · `64hex␠␠path␠␤` · LF만 · BOM/CR 없음 · EOF 개행 ·
         경로 유일 · 전체 줄 바이트 오름차순 · sha 그룹 내 경로 순 · 접두 매핑 1482/190/104) 검증
       · 파일 sha256 을 role 기대값(final=d9f8c128… / first·normalized=77e43408…)과 대조
  2) --components-dir DIR --tag {final,first}
       · source-files-{tag}.sha256 + api-dist-files-{tag}.sha256 + admin-dist-files-{tag}.sha256
         세 구성 매니페스트로 전체 매니페스트 집합을 정확히 재구성해 대조
  3) --tree TREE [정규화 인자]
       · 재구성한 R3-G 트리의 실제 1,776파일을 매니페스트와 대조
       · api dist 는 빌드 시 절대경로(esbuild/pino worker)와 빌드 스탬프 2토큰이
         빌드 위치·시각에 따라 달라지므로 아래 정규화 토큰만 치환 허용:
           --norm-from-path / --norm-to-path
           --stamp-from "version=...,buildTime=..." / --stamp-to "version=...,buildTime=..."
       · 정규화 후 1,776줄을 다시 정렬·결합해 sha256 == 기대 role 값인지 재구성 검증
  4) --package-root DOWNLOADS
       · R3 3증거폴더 + 감사팩 4폴더 = 552파일 자체 재측정
         (파일 수 34/166/349/3 · SHA256SUMS 항목 33/165/348/2 = 548 + 자기제외 4 ·
          각 SHA256SUMS 전 항목을 파이썬 hashlib 으로 직접 재계산)
  5) --json-out PATH 로 전체 결과 JSON 저장. 전부 통과면 exit 0, 하나라도 실패면 exit 1.

표준 라이브러리만 사용.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
EXPECTED = {
    "final": "d9f8c1289b80de6fea499683d3889847bcebc2abea0f268c604b15cc80c54d30",
    "first": "77e434086f9e2059f57ed18c6406754b2a1ba8d4392f6f503fdd362bed3634d5",
    "normalized": "77e434086f9e2059f57ed18c6406754b2a1ba8d4392f6f503fdd362bed3634d5",
}
EXPECTED_LINES = 1776
EXPECTED_BYTES = 210998
EXPECTED_PREFIX_COUNTS = {"api-dist/": 190, "admin-dist/": 104, "source(no-prefix)": 1482}
LINE_RE = re.compile(rb"^([0-9a-f]{64})  (.+)$")
SUMS_LINE_RE = re.compile(r"^([0-9a-f]{64}) [ *](.+)$")

R3_PACKAGE_FOLDERS = [
    # (folder, actual files, SHA256SUMS entries, note)
    ("d03-p2r3-a-attribution-fix-20261228", 34, 33, "R3-A 증거"),
    ("d03-p2r3-b-admin-integrity-20261228", 166, 165, "R3-B 증거"),
    ("d03-p2r3-g-final-integrated-20261229", 349, 348, "R3-G 증거"),
    ("d03-p2r3-audit-pack-20261229", 3, 2, "감사 요청 팩(00-CASE-MANIFEST·01-AUDIT-REQUEST·SHA256SUMS)"),
]


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_manifest_bytes(data: bytes):
    """형식 계약을 검사하며 줄 목록을 반환한다."""
    errors = []
    info = {
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "has_bom": data.startswith(b"\xef\xbb\xbf"),
        "cr_count": data.count(b"\r"),
        "lf_count": data.count(b"\n"),
        "ends_with_lf": data.endswith(b"\n"),
        "ends_with_single_lf": data.endswith(b"\n") and not data.endswith(b"\n\n"),
    }
    if info["has_bom"]:
        errors.append("BOM present")
    if info["cr_count"]:
        errors.append("CR present (contract requires LF only)")
    if not info["ends_with_lf"]:
        errors.append("missing EOF newline")
    try:
        text = data.decode("utf-8")
        info["utf8"] = True
    except UnicodeDecodeError as e:
        info["utf8"] = False
        errors.append(f"not UTF-8: {e}")
        text = ""
    lines = text.split("\n")
    trailing = lines and lines[-1] == ""
    if trailing:
        lines = lines[:-1]
    info["line_count"] = len(lines)
    bad = [i + 1 for i, l in enumerate(lines) if not LINE_RE.match(l.encode("utf-8", "replace"))]
    info["malformed_lines"] = len(bad)
    if bad:
        errors.append(f"malformed lines: {bad[:5]}")
    entries = []
    for l in lines:
        b = l.encode("utf-8")
        m = LINE_RE.match(b)
        if m:
            entries.append((m.group(1).decode(), m.group(2).decode()))
    paths = [p for _, p in entries]
    hashes = [h for h, _ in entries]
    info["unique_paths"] = len(set(paths))
    info["duplicate_path_count"] = len(paths) - len(set(paths))
    if info["duplicate_path_count"]:
        errors.append("duplicate paths")
    line_bytes = [l.encode("utf-8") for l in lines]
    info["sorted_by_full_line_bytes"] = line_bytes == sorted(line_bytes)
    if not info["sorted_by_full_line_bytes"]:
        errors.append("lines are not sorted by full-line bytes ascending")
    info["sha_nondecreasing"] = hashes == sorted(hashes)
    # full-line byte sort == (sha hex, then path) sort; verify sha group path order
    from collections import defaultdict
    groups = defaultdict(list)
    for h, p in entries:
        groups[h].append(p)
    info["sha_groups_total"] = len(groups)
    info["sha_groups_with_duplicate_sha"] = sum(1 for v in groups.values() if len(v) > 1)
    info["duplicate_sha_lines"] = sum(len(v) for v in groups.values() if len(v) > 1)
    info["sha_group_path_order_ok"] = all(v == sorted(v, key=lambda s: s.encode()) for v in groups.values())
    if not info["sha_group_path_order_ok"]:
        errors.append("same-sha group not in path byte order")
    pref = {"api-dist/": 0, "admin-dist/": 0, "source(no-prefix)": 0}
    unsafe = []
    for p in paths:
        if p.startswith("api-dist/"):
            pref["api-dist/"] += 1
        elif p.startswith("admin-dist/"):
            pref["admin-dist/"] += 1
        else:
            pref["source(no-prefix)"] += 1
        if p.startswith("/") or ".." in p.split("/") or "\\" in p:
            unsafe.append(p)
    info["prefix_counts"] = pref
    info["unsafe_paths"] = len(unsafe)
    if pref != EXPECTED_PREFIX_COUNTS:
        errors.append(f"prefix counts differ: {pref}")
    if unsafe:
        errors.append(f"unsafe paths: {unsafe[:3]}")
    info["non_ascii_paths"] = sum(1 for p in paths if any(ord(c) > 127 for c in p))
    return entries, info, errors


def verify_components(entries, components_dir: str, tag: str):
    src_p = os.path.join(components_dir, f"source-files-{tag}.sha256")
    api_p = os.path.join(components_dir, f"api-dist-files-{tag}.sha256")
    adm_p = os.path.join(components_dir, f"admin-dist-files-{tag}.sha256")
    out = {"tag": tag, "errors": []}
    expected = set()
    counts = {}
    for label, p, prefix in (("source", src_p, ""), ("api_dist", api_p, "api-dist/"), ("admin_dist", adm_p, "admin-dist/")):
        if not os.path.exists(p):
            out["errors"].append(f"missing {p}")
            continue
        lines = open(p, "rb").read().decode("utf-8").splitlines()
        counts[label] = len(lines)
        parsed = 0
        for l in lines:
            m = LINE_RE.match(l.encode())
            if not m:
                out["errors"].append(f"malformed component line in {os.path.basename(p)}: {l[:80]}")
                continue
            parsed += 1
            expected.add((m.group(1).decode(), prefix + m.group(2).decode()))
        out[f"{label}_lines"] = parsed
    got = set(entries)
    out["manifest_lines"] = len(entries)
    out["expected_lines"] = len(expected)
    out["set_equal"] = got == expected
    out["missing_from_manifest"] = len(expected - got)
    out["extra_in_manifest"] = len(got - expected)
    if not out["set_equal"]:
        out["errors"].append("manifest line set differs from source+api+admin component manifests")
    return out


def verify_tree(entries, tree: str, norm: dict | None):
    """재구성 트리의 실제 파일 1,776개와 매니페스트를 대조한다. api dist 는 정규화 허용."""
    norm = norm or {}
    api_norm = None
    if norm:
        api_norm = {
            "path_from": (norm.get("norm_from_path") or "").encode(),
            "path_to": (norm.get("norm_to_path") or "").encode(),
            # 파일 안에서는 `version: "20261229-0733"` 처럼 값 토큰만 들어간다 → 값 토큰만 치환
            "ver_from": (norm.get("stamp_from_version") or "").encode(),
            "ver_to": (norm.get("stamp_to_version") or "").encode(),
            "bt_from": (norm.get("stamp_from_buildtime") or "").encode(),
            "bt_to": (norm.get("stamp_to_buildtime") or "").encode(),
        }
    res = {
        "tree": tree,
        "normalization": {
            "pathFrom": norm.get("norm_from_path"),
            "pathTo": norm.get("norm_to_path"),
            "stampFrom": f"version={norm.get('stamp_from_version')},buildTime={norm.get('stamp_from_buildtime')}",
            "stampTo": f"version={norm.get('stamp_to_version')},buildTime={norm.get('stamp_to_buildtime')}",
        } if norm else None,
        "errors": [],
        "source": {"total": 0, "match": 0, "mismatch": []},
        "apiDist": {"total": 0, "match": 0, "matchAfterNormalization": 0, "mismatch": [], "normalizationAppliedCount": 0},
        "adminDist": {"total": 0, "match": 0, "mismatch": []},
    }
    src_root = tree
    api_root = os.path.join(tree, "artifacts/api-server/dist")
    adm_root = os.path.join(tree, "artifacts/dart-admin/dist/public")
    rebuilt = []
    for h, p in entries:
        if p.startswith("api-dist/"):
            rel = p[len("api-dist/"):]
            fp = os.path.join(api_root, rel)
            bucket = res["apiDist"]
            raw_ok = False
            norm_ok = False
            normalized_bytes = None
            if os.path.isfile(fp):
                data = open(fp, "rb").read()
                raw_ok = hashlib.sha256(data).hexdigest() == h
                if raw_ok:
                    bucket["match"] += 1
                    norm_ok = True
                elif api_norm:
                    b = data
                    if api_norm["path_from"]:
                        b = b.replace(api_norm["path_from"], api_norm["path_to"])
                    b = b.replace(api_norm["ver_from"], api_norm["ver_to"]).replace(api_norm["bt_from"], api_norm["bt_to"])
                    norm_ok = hashlib.sha256(b).hexdigest() == h
                    if norm_ok:
                        bucket["matchAfterNormalization"] += 1
                        bucket["normalizationAppliedCount"] += 1
                        normalized_bytes = b
                if not norm_ok:
                    bucket["mismatch"].append(p)
            else:
                bucket["mismatch"].append(p + " (missing file)")
            bucket["total"] += 1
            if norm_ok:
                rebuilt.append(f"{h}  {p}\n")
        elif p.startswith("admin-dist/"):
            rel = p[len("admin-dist/"):]
            fp = os.path.join(adm_root, rel)
            bucket = res["adminDist"]
            bucket["total"] += 1
            if os.path.isfile(fp) and sha256_file(fp) == h:
                bucket["match"] += 1
            else:
                bucket["mismatch"].append(p)
            if os.path.isfile(fp) and sha256_file(fp) == h:
                rebuilt.append(f"{h}  {p}\n")
        else:
            fp = os.path.join(src_root, p)
            bucket = res["source"]
            bucket["total"] += 1
            if os.path.isfile(fp) and sha256_file(fp) == h:
                bucket["match"] += 1
            else:
                bucket["mismatch"].append(p)
            if os.path.isfile(fp) and sha256_file(fp) == h:
                rebuilt.append(f"{h}  {p}\n")
    # cap mismatch lists
    for b in ("source", "apiDist", "adminDist"):
        if len(res[b]["mismatch"]) > 20:
            res[b]["mismatchTotal"] = len(res[b]["mismatch"])
            res[b]["mismatch"] = res[b]["mismatch"][:20]
    all_ok = (
        res["source"]["match"] == res["source"]["total"]
        and res["adminDist"]["match"] == res["adminDist"]["total"]
        and res["apiDist"]["match"] + res["apiDist"]["matchAfterNormalization"] == res["apiDist"]["total"]
    )
    res["allFilesMatch"] = all_ok
    if not all_ok:
        res["errors"].append("some files do not match manifest")
    if all_ok and len(rebuilt) == len(entries):
        lines = [l.encode("utf-8") for l in rebuilt]
        lines.sort()
        combined = b"".join(lines)
        res["reconstructedManifestBytes"] = len(combined)
        res["reconstructedManifestLines"] = len(lines)
        res["reconstructedManifestSha256"] = hashlib.sha256(combined).hexdigest()
    return res


def verify_package(downloads_root: str):
    out = {
        "downloadsRoot": downloads_root,
        "folders": [],
        "errors": [],
        "totals": {"files": 0, "bytes": 0, "checksumEntries": 0, "checksumOk": 0, "checksumFailed": 0,
                   "selfExcludedSha256sumsFiles": 0},
    }
    for folder, exp_files, exp_entries, note in R3_PACKAGE_FOLDERS:
        root = os.path.join(downloads_root, folder)
        rec = {"folder": folder, "note": note, "expectedFiles": exp_files, "expectedChecksumEntries": exp_entries}
        if not os.path.isdir(root):
            rec["error"] = "missing folder"
            out["errors"].append(f"missing folder {folder}")
            out["folders"].append(rec)
            continue
        files = []
        total_bytes = 0
        for dp, _dn, fn in os.walk(root):
            for f in fn:
                fp = os.path.join(dp, f)
                rel = os.path.relpath(fp, root).replace(os.sep, "/")
                files.append(rel)
                total_bytes += os.path.getsize(fp)
        files.sort()
        rec["actualFiles"] = len(files)
        rec["actualBytes"] = total_bytes
        sums_p = os.path.join(root, "SHA256SUMS.txt")
        entries = []
        if os.path.exists(sums_p):
            for i, line in enumerate(open(sums_p, "r", encoding="utf-8").read().splitlines()):
                m = SUMS_LINE_RE.match(line)
                if not m:
                    out["errors"].append(f"{folder}/SHA256SUMS.txt:{i+1} malformed")
                    continue
                entries.append((m.group(1), m.group(2)))
        rec["checksumEntries"] = len(entries)
        bad = []
        for h, rel in entries:
            fp = os.path.join(root, rel)
            if not os.path.isfile(fp):
                bad.append({"path": rel, "reason": "missing"})
                continue
            if sha256_file(fp) != h:
                bad.append({"path": rel, "reason": "sha256-mismatch"})
        rec["checksumOk"] = len(entries) - len(bad)
        rec["checksumFailed"] = len(bad)
        rec["badEntries"] = bad[:10]
        expected_set = set(rel for _, rel in entries)
        actual_set = set(files) - {"SHA256SUMS.txt"}
        rec["setMatchesChecksumEntries"] = expected_set == actual_set
        rec["filesNotListed"] = sorted(actual_set - expected_set)[:10]
        rec["listedButAbsent"] = sorted(expected_set - actual_set)[:10]
        if bad:
            out["errors"].append(f"{folder}: {len(bad)} checksum failures")
        if len(files) != exp_files:
            out["errors"].append(f"{folder}: files {len(files)} != expected {exp_files}")
        if len(entries) != exp_entries:
            out["errors"].append(f"{folder}: entries {len(entries)} != expected {exp_entries}")
        if not rec["setMatchesChecksumEntries"]:
            out["errors"].append(f"{folder}: file set != checksum entry set")
        out["folders"].append(rec)
        out["totals"]["files"] += len(files)
        out["totals"]["bytes"] += total_bytes
        out["totals"]["checksumEntries"] += len(entries)
        out["totals"]["checksumOk"] += rec["checksumOk"]
        out["totals"]["checksumFailed"] += rec["checksumFailed"]
        out["totals"]["selfExcludedSha256sumsFiles"] += 1
    out["totals"]["evidenceFiles"] = sum(r.get("actualFiles", 0) for r in out["folders"][:3])
    out["totals"]["auditPackFiles"] = out["folders"][3].get("actualFiles", 0) if len(out["folders"]) > 3 else 0
    out["totals"]["expectedTotalFiles"] = 552
    out["totals"]["expectedEvidenceFiles"] = 549
    out["totals"]["expectedAuditPackFiles"] = 3
    out["totals"]["expectedChecksumEntries"] = 548
    out["totals"]["reconciliation"] = (
        "증거 3폴더 34+166+349=549파일 + 감사팩 3파일 = 552파일. "
        "내부 SHA256SUMS 항목은 33+165+348+2=548개(각 폴더의 SHA256SUMS.txt 자기 자신 제외 4파일). "
        "548+4=552."
    )
    out["allChecksPass"] = (len(out["errors"]) == 0 and out["totals"]["files"] == 552
                            and out["totals"]["checksumEntries"] == 548
                            and out["totals"]["checksumFailed"] == 0)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest")
    ap.add_argument("--role", choices=["final", "first", "normalized"])
    ap.add_argument("--components-dir")
    ap.add_argument("--tag", choices=["final", "first"])
    ap.add_argument("--tree")
    ap.add_argument("--norm-from-path")
    ap.add_argument("--norm-to-path")
    ap.add_argument("--stamp-from", help="version=YYYYMMDD-HHMM,buildTime=ISO8601+09:00")
    ap.add_argument("--stamp-to", help="version=YYYYMMDD-HHMM,buildTime=ISO8601+09:00")
    ap.add_argument("--package-root")
    ap.add_argument("--reconstruct-out", help="재구성한 매니페스트를 이 경로에 기록(선택)")
    ap.add_argument("--json-out")
    args = ap.parse_args()

    result = {
        "schema": "d03-r4c-verify-manifest-sha256-v1",
        "generatedAt": datetime.now(KST).isoformat(timespec="seconds"),
        "checks": {},
        "allPass": True,
    }

    if args.manifest:
        data = open(args.manifest, "rb").read()
        entries, info, errors = parse_manifest_bytes(data)
        result["checks"]["manifest"] = {
            "path": args.manifest,
            "role": args.role,
            "expectedSha256": EXPECTED.get(args.role) if args.role else None,
            "info": info,
            "errors": errors,
        }
        if args.role:
            ok = info["sha256"] == EXPECTED[args.role]
            result["checks"]["manifest"]["sha256MatchesRole"] = ok
            if not ok:
                result["checks"]["manifest"]["errors"].append(
                    f"sha256 {info['sha256']} != expected {EXPECTED[args.role]}")
        if info["line_count"] != EXPECTED_LINES:
            result["checks"]["manifest"]["errors"].append(f"line count {info['line_count']} != {EXPECTED_LINES}")
        if info["bytes"] != EXPECTED_BYTES:
            result["checks"]["manifest"]["errors"].append(f"bytes {info['bytes']} != {EXPECTED_BYTES}")
        if result["checks"]["manifest"]["errors"]:
            result["allPass"] = False

        if args.components_dir and args.tag:
            comp = verify_components(entries, args.components_dir, args.tag)
            result["checks"]["components"] = comp
            if comp["errors"]:
                result["allPass"] = False

        if args.tree:
            norm = None
            if args.stamp_from and args.stamp_to:
                sf, st = args.stamp_from, args.stamp_to
                if sf.startswith("version=") and "," in st and "buildTime=" in st:
                    sv, sbt = sf[len("version="):].split(",buildTime=")
                    tv, tbt = st[len("version="):].split(",buildTime=")
                    norm = {
                        "norm_from_path": args.norm_from_path or "",
                        "norm_to_path": args.norm_to_path or "",
                        "stamp_from_version": sv,
                        "stamp_from_buildtime": sbt,
                        "stamp_to_version": tv,
                        "stamp_to_buildtime": tbt,
                    }
            tree_res = verify_tree(entries, args.tree, norm)
            result["checks"]["tree"] = tree_res
            if not tree_res.get("allFilesMatch"):
                result["allPass"] = False
            if result["checks"]["manifest"].get("role") and tree_res.get("reconstructedManifestSha256"):
                exp = EXPECTED[args.role]
                match = tree_res["reconstructedManifestSha256"] == exp
                tree_res["reconstructedMatchesExpectedRoleSha256"] = match
                if not match:
                    result["allPass"] = False

    if args.package_root:
        pkg = verify_package(args.package_root)
        result["checks"]["package552"] = pkg
        if not pkg["allChecksPass"]:
            result["allPass"] = False

    out_text = json.dumps(result, ensure_ascii=False, indent=1)
    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as f:
            f.write(out_text + "\n")
    print(out_text)
    sys.exit(0 if result["allPass"] else 1)


if __name__ == "__main__":
    main()
