"""IAAS EXEC-READY-01 민감정보 스캔기 (오프라인).

패키지 내 모든 게시 파일을 20종 패턴으로 스캔해 `05-SENSITIVE-SCAN.json`을 생성한다.
R2-M02 교정: 보고하는 패턴 수(`patterns_checked`)와 JSON boolean 키 수
(`pattern_boolean_check`)를 1:1 일치시킨다.

스캔 범위는 이 공개 메타데이터/코드 패키지에 한정된다. 실제 감사 입력(1,440파일 스냅샷·
712MB DB 사본)의 민감정보 검증 완료를 의미하지 않는다(R2-M01~M03 / FIELD-PREP-M04 승계).
"""
from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime

import common as c

PATTERNS = {
    "aws_access_key": re.compile(r"AKIA[0-9A-Z]{16}"),
    "github_token": re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
    "slack_token": re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"),
    "openai_style_key": re.compile(r"sk-[A-Za-z0-9_-]{20,}"),
    "google_api_key": re.compile(r"AIza[0-9A-Za-z_-]{35}"),
    "bearer_token": re.compile(r"Bearer\s+[A-Za-z0-9._-]{16,}"),
    "jwt_token": re.compile(r"eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}"),
    "private_key_block": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "password_assignment": re.compile(r"(?i)\b(?:password|passwd|pwd)\s*[:=]\s*['\"]?[^\s'\"]{4,}"),
    "secret_value_assignment": re.compile(r"(?i)\b(?:api[_-]?key|secret|access[_-]?token)\s*[:=]\s*['\"]?[A-Za-z0-9._-]{12,}"),
    "db_url_with_credentials": re.compile(r"(?i)(?:postgres(?:ql)?|mysql|mongodb)://[^:\s/@]+:[^@\s]+@"),
    "email_address": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    "kr_mobile_phone": re.compile(r"\b01[016789][-.\s]?\d{3,4}[-.\s]?\d{4}\b"),
    "resident_id_pattern": re.compile(r"\b\d{6}-\d{7}\b"),
    "credit_card_pattern": re.compile(r"\b(?:\d[ -]?){13,19}\b"),
    "ipv4_literal": re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"),
    "cloud_metadata_endpoint": re.compile(r"169\.254\.169\.254"),
    "ssh_login_prefix": re.compile(r"\bssh\s+(?:-\S+\s+)*\S+@"),
    "company_code_label": re.compile(r"(?:회사\s*코드|corp_?code)\s*[:=]"),
    "stock_code_label": re.compile(r"(?:종목\s*코드|stock_?code)\s*[:=]"),
}

EXCLUDED_FILES = {
    "05-SENSITIVE-SCAN.json": "스캔 결과 매니페스트 자신",
    "SHA256SUMS.txt": "스캔 후 생성되는 체크섬 목록",
}

SKIP_DIRS = {".git", "__pycache__"}


def scan_text(text: str) -> list:
    hits = []
    for name, rx in PATTERNS.items():
        if rx.search(text):
            hits.append(name)
    return hits


def iter_package_files(package_dir: str):
    for root, dirs, files in os.walk(package_dir):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for fn in sorted(files):
            full = os.path.join(root, fn)
            rel = os.path.relpath(full, package_dir).replace(os.sep, "/")
            if rel in EXCLUDED_FILES:
                continue
            yield rel, full


def scan_package(package_dir: str) -> dict:
    scanned = []
    total_hits = 0
    bool_check = {name: False for name in PATTERNS}
    for rel, full in iter_package_files(package_dir):
        with open(full, "rb") as fh:
            data = fh.read()
        text = data.decode("utf-8", errors="replace")
        hits = scan_text(text)
        if hits:
            total_hits += len(hits)
            for h in hits:
                bool_check[h] = True
        scanned.append(
            {
                "file": rel,
                "bytes": len(data),
                "sha256": c.bytes_sha256(data),
                "hits": hits,
            }
        )
    return {
        "scanned_files": scanned,
        "total_hits": total_hits,
        "pattern_boolean_check": bool_check,
        "result": "PASS_0_HITS" if total_hits == 0 else "FAIL_HITS",
    }


def build_manifest(package_dir: str, case_id: str, scanned_at_kst: str) -> dict:
    scan = scan_package(package_dir)
    names = list(PATTERNS.keys())
    bool_check = scan["pattern_boolean_check"]
    return {
        "schema": "iaas.sensitive_scan.2",
        "case_id": case_id,
        "scanned_at_kst": scanned_at_kst,
        "result": scan["result"],
        "total_hits": scan["total_hits"],
        "patterns_checked": names,
        "patterns_checked_count": len(names),
        "pattern_boolean_check": bool_check,
        "pattern_boolean_key_count": len(bool_check),
        "pattern_count_boolean_keys_one_to_one": (names == list(bool_check.keys())) and len(names) == len(bool_check),
        "pattern_note": "정규식 본문은 게시 파일에 민감 리터럴(호스트 IP 등)을 남기지 않기 위해 매니페스트에 수록하지 않음. 20종 패턴 이름 = pattern_boolean_check 키 20개와 1:1 대응(모두 false = 0건).",
        "scope_note": "이 스캔은 공개 메타데이터·코드 패키지 파일에만 한정된다. 실제 감사 입력(1,440파일 스냅샷·712MB DB 사본)의 민감정보 검증 완료를 의미하지 않는다. 실제 입력 스캔은 UNVERIFIED다.",
        "excluded_files": [{"file": k, "reason": v} for k, v in EXCLUDED_FILES.items()],
        "content_policy": [
            "IP 주소·토큰·API 키·비밀번호·이메일·실명 미수록",
            "원본 회사명·회사 코드·접수 식별번호·메시지 식별자·금액 세부 내역 미수록(건수·구조 요약만)",
            "D-03 본선 코드·결과·감사 자료 미혼합(d03_mixed=false)",
            "원본 스크린샷 미포함(익명화 관측 사실만)",
        ],
        "scanned_files": scan["scanned_files"],
        "scanned_files_count": len(scan["scanned_files"]),
    }


def main(argv) -> int:
    if len(argv) < 2:
        print("usage: sensitive_scan.py <package_dir> [case_id] [scanned_at_kst]", file=sys.stderr)
        return 2
    package_dir = argv[1]
    case_id = argv[2] if len(argv) > 2 else "IAAS-CORE-FIELD-PILOT-01-EXEC-READY-20270101"
    scanned_at = argv[3] if len(argv) > 3 else datetime.now().astimezone().isoformat(timespec="seconds")
    manifest = build_manifest(package_dir, case_id, scanned_at)
    out_path = os.path.join(package_dir, "05-SENSITIVE-SCAN.json")
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    print(json.dumps({
        "result": manifest["result"],
        "total_hits": manifest["total_hits"],
        "scanned_files_count": manifest["scanned_files_count"],
        "patterns_checked_count": manifest["patterns_checked_count"],
        "pattern_boolean_key_count": manifest["pattern_boolean_key_count"],
        "one_to_one": manifest["pattern_count_boolean_keys_one_to_one"],
        "file": out_path,
    }, ensure_ascii=False))
    if manifest["total_hits"]:
        for f in manifest["scanned_files"]:
            if f["hits"]:
                print("HITS", f["file"], f["hits"])
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
