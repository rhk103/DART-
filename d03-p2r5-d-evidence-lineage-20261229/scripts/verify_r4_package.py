#!/usr/bin/env python3
"""D-03 P2-R5-D / EXT-R4-01 — R4 5폴더 601파일 독립 재해시 검증기 (읽기 전용).

v8.35 §31.3 참조 검증 로직의 경로 규칙(선행 './' 접두 정규화 허용, canonical 상대경로)
을 그대로 적용해 5개 폴더의 실제 바이트 SHA-256을 다시 계산한다.

검사:
  1) 폴더별 파일 집합 == SHA256SUMS.txt 항목 ∪ {SHA256SUMS.txt}
  2) 항목 수(38/193/18/345/2), 중복 정규화 경로 0, '../'·절대경로·역슬래시 금지
  3) 각 파일 실제 바이트 sha256 == 기록값
  4) 폴더 바이트 합계 (증거 4폴더 21,748,810 B)
  5) 전체 합계 601파일 / 596체크섬
  6) 각 SHA256SUMS.txt 자체의 sha256 기록(자기 제외라 목록에는 없음 — 별도 기록)
출력: results/verify-r4-package.json
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

ROOT = Path("/workspace/downloads")

FOLDERS = [
    ("d03-p2r4-a-attribution-zc-20261229", 38, 1054956),
    ("d03-p2r4-b-admin-array-w-20261229", 193, 5988299),
    ("d03-p2r4-c-evidence-addendum-20261229", 18, 338279),
    ("d03-p2r4-g-final-integrated-20261229", 345, 14367276),
    ("d03-p2r4-audit-pack-20261229", 2, None),
]

RECORD = re.compile(r"^([0-9a-f]{64}) [ *](.+)$")


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def canonical(raw: str) -> str:
    name = raw[2:] if raw.startswith("./") else raw
    if not name:
        raise ValueError("empty path")
    if "\\" in name:
        raise ValueError(f"invalid separator: {raw}")
    p = PurePosixPath(name)
    if p.is_absolute():
        raise ValueError(f"absolute path: {raw}")
    if ".." in p.parts:
        raise ValueError(f"path traversal: {raw}")
    if str(p) != name:
        raise ValueError(f"noncanonical path: {raw}")
    return name


def parse_records(path: Path):
    entries = {}
    prefixes = {"dot_slash": 0, "plain": 0}
    raw_lines = path.read_text(encoding="utf-8").splitlines()
    for i, line in enumerate(raw_lines, start=1):
        m = RECORD.fullmatch(line)
        if not m:
            raise ValueError(f"invalid checksum line {path.name}:{i}: {line!r}")
        expected, raw = m.groups()
        name = canonical(raw)
        if name in entries:
            raise ValueError(f"duplicate normalized path: {name}")
        entries[name] = expected
        prefixes["dot_slash" if raw.startswith("./") else "plain"] += 1
    return entries, prefixes, len(raw_lines)


def main():
    out = {
        "schema": "d03-p2r5d-ext-r4-01-package-verify-v1",
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "method": "실제 파일 바이트 SHA-256 재계산(1MiB 스트림) + v8.35 §31.3 경로 정규화 규칙(선행 './' 허용)",
        "root": str(ROOT),
        "folders": [],
        "totals": {},
        "errors": [],
        "ok": False,
    }
    total_files = total_entries = total_evidence_bytes = 0
    evidence_folders = 0
    try:
        for name, exp_count, exp_bytes in FOLDERS:
            folder = ROOT / name
            rec = {
                "folder": name,
                "expected_entries": exp_count,
                "expected_bytes": exp_bytes,
            }
            if not folder.is_dir() or folder.is_symlink():
                raise ValueError(f"missing or symlink folder: {name}")
            actual = {}
            for f in folder.rglob("*"):
                if f.is_symlink():
                    raise ValueError(f"symlink present: {f}")
                if f.is_file():
                    actual[f.relative_to(folder).as_posix()] = f
            entries, prefixes, nlines = parse_records(folder / "SHA256SUMS.txt")
            if len(entries) != exp_count:
                raise ValueError(f"{name}: entry count {len(entries)} != {exp_count}")
            if "SHA256SUMS.txt" in entries:
                raise ValueError(f"{name}: self reference")
            expected_names = set(entries) | {"SHA256SUMS.txt"}
            if set(actual) != expected_names:
                diff = sorted(set(actual) ^ expected_names)
                raise ValueError(f"{name}: file set mismatch: {diff[:10]}")
            mismatches = []
            for rel, expected in entries.items():
                got = digest(actual[rel])
                if got != expected:
                    mismatches.append({"path": rel, "expected": expected, "actual": got})
            size = sum(f.stat().st_size for f in actual.values())
            if exp_bytes is not None and size != exp_bytes:
                raise ValueError(f"{name}: size {size} != {exp_bytes}")
            rec.update(
                {
                    "files": len(actual),
                    "checksum_entries": len(entries),
                    "checksum_list_lines": nlines,
                    "path_prefix": prefixes,
                    "bytes": size,
                    "all_entries_match": len(mismatches) == 0,
                    "mismatches": mismatches,
                    "checksum_list_sha256": digest(folder / "SHA256SUMS.txt"),
                    "checksum_list_bytes": (folder / "SHA256SUMS.txt").stat().st_size,
                    "self_excluded_file": "SHA256SUMS.txt",
                    "names_digest_sha256": hashlib.sha256(
                        ("\n".join(sorted(actual)) + "\n").encode()
                    ).hexdigest(),
                }
            )
            total_files += len(actual)
            total_entries += len(entries)
            if name != "d03-p2r4-audit-pack-20261229":
                total_evidence_bytes += size
                evidence_folders += 1
            out["folders"].append(rec)

        out["totals"] = {
            "package_files": total_files,
            "checksum_entries": total_entries,
            "evidence_folders": evidence_folders,
            "evidence_bytes": total_evidence_bytes,
            "self_excluded_checksum_lists": len(FOLDERS),
            "file_minus_entries": total_files - total_entries,
        }
        if total_files != 601:
            out["errors"].append(f"package_files {total_files} != 601")
        if total_entries != 596:
            out["errors"].append(f"checksum_entries {total_entries} != 596")
        if total_evidence_bytes != 21748810:
            out["errors"].append(f"evidence_bytes {total_evidence_bytes} != 21748810")
        out["ok"] = not out["errors"] and all(
            f["all_entries_match"] for f in out["folders"]
        )
    except Exception as e:  # noqa: BLE001
        out["errors"].append(f"{type(e).__name__}: {e}")
        out["ok"] = False

    dest = Path(
        "/workspace/downloads/d03-p2r5-d-evidence-lineage-20261229/results/verify-r4-package.json"
    )
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"ok": out["ok"], "totals": out["totals"], "errors": out["errors"]}, ensure_ascii=False))
    for f in out["folders"]:
        print(
            f"{f['folder']}: files={f.get('files')} entries={f.get('checksum_entries')} "
            f"bytes={f.get('bytes')} match={f.get('all_entries_match')} prefix={f.get('path_prefix')}"
        )
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
