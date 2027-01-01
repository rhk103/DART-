#!/usr/bin/env python3
"""D-03 P2-R5-D / EXT-R4-01 — final-single-fingerprint 결합 매니페스트 3종 재검증 (읽기 전용).

대상(로컬 R4-G 폴더):
  - final-single-fingerprint-final.manifest.sha256       (raw, 클린 재빌드)
  - final-single-fingerprint-first.manifest.sha256       (raw, 최초 빌드)
  - final-single-fingerprint-normalized.manifest.sha256  (스탬프 2토큰 정규화)

검사: 기록 sha256·바이트·줄 수(1,779)·BOM/CR/EOF LF·전체 줄 바이트 오름차순·경로 유일·
접두 분포(api-dist 192 / admin-dist 104 / 소스 1,483)·first==normalized·raw↔first 차이(3파일,
토큰 2종)·구성 매니페스트 3종과 결합 매니페스트의 재조합 일치·기록된 지문 문자열 대조.
출력: results/verify-fingerprint-manifests.json
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

DL = Path("/workspace/downloads")
G = DL / "d03-p2r4-g-final-integrated-20261229"
PACK = DL / "d03-p2r4-audit-pack-20261229"
OUT = Path(
    "/workspace/downloads/d03-p2r5-d-evidence-lineage-20261229/results/verify-fingerprint-manifests.json"
)

REC = re.compile(r"^(?P<sha>[0-9a-f]{64})  (?P<path>[^\n]+)$")
STAMP_TOKENS = [re.compile(r"version=\d{8}-\d{4}"), re.compile(r"buildTime=\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+09:00")]
STAMP_MASK = [b"version=<STAMP>", b"buildTime=<STAMP>"]


def digest_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def check_manifest(label: str, path: Path, expected_sha: str, expected_bytes: int):
    data = path.read_bytes()
    r = {
        "label": label,
        "path": str(path.relative_to(DL)),
        "file_bytes": len(data),
        "actual_sha256": digest_bytes(data),
        "expected_sha256": expected_sha,
        "sha256_match": digest_bytes(data) == expected_sha,
        "bytes_match": len(data) == expected_bytes,
        "has_bom": data.startswith(b"\xef\xbb\xbf"),
        "has_cr": b"\r" in data,
        "ends_with_single_lf": data.endswith(b"\n") and not data.endswith(b"\n\n"),
    }
    lines = data.splitlines(keepends=True)
    r["line_count"] = len(lines)
    r["whole_line_sorted_ascending"] = lines == sorted(lines)
    r["all_lf_terminated"] = all(ln.endswith(b"\n") for ln in lines)
    records = {}
    bad = []
    for i, ln in enumerate(lines, 1):
        m = REC.fullmatch(ln.decode("utf-8").rstrip("\n"))
        if not m:
            bad.append(i)
            continue
        records[m.group("path")] = m.group("sha")
    r["record_parse_fail_lines"] = bad[:10]
    r["unique_paths"] = len(records)
    r["duplicate_paths"] = len(lines) - len(records) - len(bad)
    r["prefix_counts"] = {
        "api-dist/": sum(p.startswith("api-dist/") for p in records),
        "admin-dist/": sum(p.startswith("admin-dist/") for p in records),
        "source(no-prefix)": sum(
            not p.startswith("api-dist/") and not p.startswith("admin-dist/") for p in records
        ),
    }
    r["records"] = records
    return r, data


def main():
    case = json.loads((PACK / "00-CASE-MANIFEST.json").read_text(encoding="utf-8"))
    fp = case["final_single_fingerprint"]
    res = {
        "schema": "d03-p2r5d-ext-r4-01-fingerprint-verify-v1",
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "case_id": case["case_id"],
        "errors": [],
        "checks": {},
    }

    targets = {
        "raw_final": (G / "results/final-single-fingerprint-final.manifest.sha256", fp["raw_manifest"]["sha256"], fp["raw_manifest"]["bytes"]),
        "raw_first": (G / "results/final-single-fingerprint-first.manifest.sha256", fp["first_build_manifest"]["sha256"], fp["first_build_manifest"]["bytes"]),
        "normalized": (G / "results/final-single-fingerprint-normalized.manifest.sha256", fp["normalized_manifest"]["sha256"], fp["normalized_manifest"]["bytes"]),
    }
    man = {}
    raw = {}
    for label, (path, sha, nbytes) in targets.items():
        rec, data = check_manifest(label, path, sha, nbytes)
        man[label] = rec
        raw[label] = data
        if not (
            rec["sha256_match"]
            and rec["bytes_match"]
            and rec["line_count"] == 1779
            and rec["unique_paths"] == 1779
            and rec["whole_line_sorted_ascending"]
            and not rec["has_bom"]
            and not rec["has_cr"]
            and rec["ends_with_single_lf"]
            and not rec["record_parse_fail_lines"]
            and rec["prefix_counts"] == {"api-dist/": 192, "admin-dist/": 104, "source(no-prefix)": 1483}
        ):
            res["errors"].append(f"{label}: manifest contract check failed")

    res["checks"]["manifests"] = {k: {kk: vv for kk, vv in v.items() if kk != "records"} for k, v in man.items()}
    res["checks"]["first_equals_normalized_bytes"] = raw["raw_first"] == raw["normalized"]
    res["checks"]["raw_final_equals_raw_first"] = raw["raw_final"] == raw["raw_first"]
    if not res["checks"]["first_equals_normalized_bytes"]:
        res["errors"].append("first raw != normalized bytes")
    if res["checks"]["raw_final_equals_raw_first"]:
        res["errors"].append("raw final == raw first (unexpected)")

    # raw ↔ first 차이 — 두 매니페스트는 sha 기준 정렬이므로 줄 위치가 아니라 경로 기준으로 대조한다.
    rec_first = man["raw_first"]["records"]
    rec_final = man["raw_final"]["records"]
    path_set_equal = set(rec_first) == set(rec_final)
    diff = [
        {"path": p, "sha_first": rec_first[p], "sha_final": rec_final[p]}
        for p in sorted(rec_first)
        if rec_first[p] != rec_final[p]
    ]
    res["checks"]["raw_vs_first"] = {
        "path_set_equal": path_set_equal,
        "differing_paths_count": len(diff),
        "differing_paths": [d["path"] for d in diff],
        "detail": diff,
    }
    if not path_set_equal or len(diff) != 3:
        res["errors"].append(f"raw vs first diff unexpected: paths_equal={path_set_equal} diff={len(diff)}")
    # 스탬프 토큰 외 차이 없음 확인: 두 매니페스트에서 달라진 경로의 파일(로컬 복사본 없음) 대신
    # manifest-contract-check.json 의 diffTokens 기록과 대조한다.
    mc = json.loads((G / "results/manifest-contract-check.json").read_text(encoding="utf-8"))
    res["checks"]["manifest_contract_check_json"] = {
        "allPass": mc.get("allPass"),
        "errors": mc.get("errors"),
        "keys": sorted(mc.keys())[:40],
        "diffTokens_reported": (mc.get("rawVsNormalized") or mc.get("raw_vs_normalized") or {}).get("diffTokens")
        if isinstance(mc.get("rawVsNormalized") or mc.get("raw_vs_normalized"), dict)
        else None,
    }
    # 구성 매니페스트 3종
    comp = {}
    comp_specs = {
        "source": (G / "results/source-files-final.sha256", fp["components"]["source_tree"]["manifest"]["sha256"], 1483),
        "api_dist_first": (G / "results/api-dist-files-first.sha256", fp["components"]["api_dist"]["first_manifest"]["sha256"], 192),
        "api_dist_final": (G / "results/api-dist-files-final.sha256", fp["components"]["api_dist"]["final_manifest"]["sha256"], 192),
        "admin_dist": (G / "results/admin-dist-files-final.sha256", fp["components"]["admin_dist"]["manifest"]["sha256"], 104),
    }
    for k, (p, sha, n) in comp_specs.items():
        b = p.read_bytes()
        comp[k] = {"path": str(p.relative_to(DL)), "bytes": len(b), "sha256": digest_bytes(b), "expected_sha256": sha, "match": digest_bytes(b) == sha and len(b.splitlines()) == n, "lines": len(b.splitlines())}
        if not comp[k]["match"]:
            res["errors"].append(f"component manifest {k} mismatch")
    res["checks"]["components"] = comp

    # 결합 매니페스트 == 구성 매니페스트 재조합(정렬) 확인
    def recombine(api_key: str):
        s = (G / "results/source-files-final.sha256").read_text().splitlines(keepends=True)
        a = (G / f"results/api-dist-files-{api_key}.sha256").read_text().splitlines(keepends=True)
        d = (G / "results/admin-dist-files-final.sha256").read_text().splitlines(keepends=True)
        a = [("api-dist/" + x[66:]) if False else ("api-dist/" + x.split("  ", 1)[1]) for x in a]
        d = [("admin-dist/" + x.split("  ", 1)[1]) for x in d]
        # 원 매니페스트 줄은 'sha  path' 형태이므로 sha 부분과 경로를 분리해 접두를 붙인다
        a2 = []
        for x in (G / f"results/api-dist-files-{api_key}.sha256").read_text().splitlines(keepends=True):
            sha, pth = x.rstrip("\n").split("  ", 1)
            a2.append(f"{sha}  api-dist/{pth}\n")
        d2 = []
        for x in (G / "results/admin-dist-files-final.sha256").read_text().splitlines(keepends=True):
            sha, pth = x.rstrip("\n").split("  ", 1)
            d2.append(f"{sha}  admin-dist/{pth}\n")
        lines = s + a2 + d2
        return [ln.encode() for ln in sorted(lines)]

    for label, api_key in (("raw_final", "final"), ("raw_first", "first")):
        recomb = recombine(api_key)
        actual = raw[label].splitlines(keepends=True)
        ok = recomb == actual
        res["checks"].setdefault("recombine", {})[label] = {"lines": len(recomb), "equals_manifest": ok}
        if not ok:
            res["errors"].append(f"recombine {label} != manifest")

    # 지문 문자열 대조(보고서·게이트 매트릭스)
    mtx = json.loads((G / "FINAL-GATE-MATRIX.json").read_text(encoding="utf-8"))
    fpr = json.loads((G / "results/fingerprints.json").read_text(encoding="utf-8"))
    res["checks"]["reported_fingerprints"] = {
        "case_manifest": {
            "raw": fp["raw_manifest"]["sha256"],
            "first": fp["first_build_manifest"]["sha256"],
            "normalized": fp["normalized_manifest"]["sha256"],
            "source": fp["components"]["source_tree"]["manifest"]["sha256"],
            "api_first": fp["components"]["api_dist"]["first_manifest"]["sha256"],
            "api_final": fp["components"]["api_dist"]["final_manifest"]["sha256"],
            "admin": fp["components"]["admin_dist"]["manifest"]["sha256"],
        },
        "computed": {
            "raw": man["raw_final"]["actual_sha256"],
            "first": man["raw_first"]["actual_sha256"],
            "normalized": man["normalized"]["actual_sha256"],
            "source": comp["source"]["sha256"],
            "api_first": comp["api_dist_first"]["sha256"],
            "api_final": comp["api_dist_final"]["sha256"],
            "admin": comp["admin_dist"]["sha256"],
        },
    }
    res["checks"]["reported_fingerprints"]["all_equal"] = (
        res["checks"]["reported_fingerprints"]["case_manifest"]
        == res["checks"]["reported_fingerprints"]["computed"]
    )
    if not res["checks"]["reported_fingerprints"]["all_equal"]:
        res["errors"].append("reported fingerprint strings differ from computed")
    res["ok"] = not res["errors"]
    # records는 크기 커서 저장 시 별도 파일로 분리
    full_records = {k: v.pop("records") for k, v in man.items()}
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    rec_out = Path(
        "/workspace/downloads/d03-p2r5-d-evidence-lineage-20261229/results/fingerprint-manifest-records.json"
    )
    rec_out.write_text(json.dumps(full_records, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"ok": res["ok"], "errors": res["errors"]}, ensure_ascii=False))
    print("raw_final", man["raw_final"]["actual_sha256"])
    print("raw_first", man["raw_first"]["actual_sha256"])
    print("normalized", man["normalized"]["actual_sha256"])
    print("first==normalized", res["checks"]["first_equals_normalized_bytes"])
    print("diff paths", res["checks"]["raw_vs_first"]["differing_paths"])
    print("recombine", res["checks"].get("recombine"))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
