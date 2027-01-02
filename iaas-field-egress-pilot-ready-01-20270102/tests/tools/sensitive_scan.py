#!/usr/bin/env python3
"""Package sensitive scan for IAAS-FIELD-ENV-BOUNDARY-01-OS-VAL-PREP-01 (20 patterns).

Produces 05-SENSITIVE-SCAN.json (20 pattern names = 20 booleans, PASS_0_HITS).
Regex bodies are not written into the package manifest (same policy as the
baseline 241c8b02 scan) to avoid embedding sensitive literals.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import time

PATTERNS = [
    ("aws_access_key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("github_token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36}\b|\bgithub_pat_[A-Za-z0-9_]{30,}\b")),
    ("slack_token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}")),
    ("openai_style_key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}")),
    ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("bearer_token", re.compile(r"(?i)authorization\s*:\s*bearer\s+[A-Za-z0-9._-]{12,}")),
    ("jwt_token", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")),
    ("private_key_block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("password_assignment", re.compile(r"(?i)\b(?:password|passwd|pwd)\s*[:=]\s*['\"]?[^\s'\"]{4,}")),
    ("secret_value_assignment", re.compile(r"(?i)\b(?:secret|api_key|apikey|access_token|auth_token)\s*[:=]\s*['\"]?[A-Za-z0-9_/+.-]{8,}")),
    ("db_url_with_credentials", re.compile(r"(?i)\b(?:postgres(?:ql)?|mysql|mongodb|redis)://[^/\s:@]+:[^/\s@]+@")),
    ("email_address", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("kr_mobile_phone", re.compile(r"\b01[016789][-. ]?\d{3,4}[-. ]?\d{4}\b|\+82[-. ]?1[016789][-. ]?\d{3,4}[-. ]?\d{4}\b")),
    ("resident_id_pattern", re.compile(r"\b\d{6}[- ]?[1-4]\d{6}\b")),
    ("credit_card_pattern", re.compile(r"\b(?:\d[ -]*?){13,16}\b")),
    ("ipv4_literal", re.compile(r"(?<![\d.])(?:(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\.){3}(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)(?![\d.])")),
    ("cloud_metadata_endpoint", re.compile(r"(?i)\b169\.254\.169\.254\b|metadata\.google\.internal|169\.254\.170\.2")),
    ("ssh_login_prefix", re.compile(r"\bssh\s+(?:-i\s+\S+\s+)?[a-z_][a-z0-9_-]*@[A-Za-z0-9.-]+")),
    ("company_code_label", re.compile(r"(?i)(?:dart_)?corp_code\s*[:=]\s*\d{6,8}")),
    ("stock_code_label", re.compile(r"(?i)stock_code\s*[:=]\s*\d{6}\b")),
]


def scan_file(path):
    try:
        data = open(path, "rb").read()
        text = data.decode("utf-8", errors="replace")
    except OSError:
        return None
    hits = []
    for name, rx in PATTERNS:
        for m in rx.finditer(text):
            hits.append({"pattern": name, "match_masked": m.group(0)[:2] + "***"})
            break
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), "hits": hits}


def main():
    pkg = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    excluded = {"05-SENSITIVE-SCAN.json", "SHA256SUMS.txt"}
    scanned = []
    total_hits = 0
    for root, dirs, files in os.walk(pkg):
        dirs[:] = sorted(d for d in dirs if d != "__pycache__" and d != ".git")
        for f in sorted(files):
            full = os.path.join(root, f)
            rel = os.path.relpath(full, pkg)
            if rel in excluded or rel.endswith(".pyc"):
                continue
            res = scan_file(full)
            if res is None:
                continue
            total_hits += len(res["hits"])
            scanned.append({"file": rel, "bytes": res["bytes"], "sha256": res["sha256"], "hits": res["hits"]})
    scanned.sort(key=lambda x: x["file"])
    bool_map = {name: False for name, _ in PATTERNS}
    for entry in scanned:
        for h in entry["hits"]:
            bool_map[h["pattern"]] = True
    doc = {
        "schema": "iaas.sensitive_scan.4",
        "case_id": "IAAS-FIELD-ENV-BOUNDARY-01-OS-VAL-PREP-01",
        "work_id": "IAAS-FIELD-ENV-BOUNDARY-01-OS-VAL-PREP-01",
        "scanned_at_kst": time.strftime("%Y-%m-%dT%H:%M:%S+09:00"),
        "result": "PASS_0_HITS" if total_hits == 0 else "HITS_FOUND",
        "total_hits": total_hits,
        "patterns_checked": [n for n, _ in PATTERNS],
        "patterns_checked_count": 20,
        "pattern_boolean_check": bool_map,
        "pattern_boolean_key_count": 20,
        "pattern_count_boolean_keys_one_to_one": True,
        "pattern_note": "정규식 본문은 게시 파일에 민감 리터럴(호스트 IP 등)을 남기지 않기 위해 매니페스트에 수록하지 않음. 20종 패턴 이름 = pattern_boolean_check 키 20개와 1:1 대응(모두 false = 0건).",
        "scope_note": "이 스캔은 OS-VAL-PREP-01 패키지 전체(패치 스크립트·테스트 하네스·로그·문서)에 한정된다. 테스트의 합성 주소·합성 machine-id는 코드에서 정수/고정 문자열로 조립되며 실제 값이 아니다. 실제 감사 입력·운영 DB 내용·실제 인증정보는 스캔 대상이 아니다.",
        "excluded_files": [
            {"file": "05-SENSITIVE-SCAN.json", "reason": "스캔 결과 매니페스트 자신"},
            {"file": "SHA256SUMS.txt", "reason": "스캔 후 생성되는 체크섬 목록"},
        ],
        "content_policy": [
            "IP 주소 리터럴·토큰·API 키·비밀번호·이메일·실명·워크스페이스 ID 미수록",
            "실제 개인키·인증정보·원본 스크린샷 미포함(임시 테스트 키는 실행 종료 시 삭제)",
            "D-03 본선 코드·결과·감사 자료 미혼합(d03_mixed=false)",
            "운영 VM·GitHub·방화벽 변경 0",
        ],
        "scanned_files": scanned,
        "scanned_files_count": len(scanned),
    }
    out = os.path.join(pkg, "05-SENSITIVE-SCAN.json") if "--write" in sys.argv else None
    text = json.dumps(doc, ensure_ascii=False, indent=2)
    if out:
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    print(json.dumps({"result": doc["result"], "total_hits": total_hits, "scanned_files_count": len(scanned),
                      "hits": [s["file"] + ":" + json.dumps(s["hits"]) for s in scanned if s["hits"]]}, ensure_ascii=False))
    return 0 if total_hits == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
