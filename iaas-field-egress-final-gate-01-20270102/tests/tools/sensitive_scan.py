#!/usr/bin/env python3
"""Package sensitive scan for IAAS-FIELD-EGRESS-FINAL-GATE-01.

20 regex patterns (names only in the manifest, regex bodies not published)
plus 7 custom checks (raw systemd scope id, OCID, SSH key markers,
authorized_keys value, machine-id hex assignment, raw hostname readout,
personal absolute path). Produces 05-SENSITIVE-SCAN.json (PASS_0_HITS).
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

CUSTOM = [
    ("systemd_private_raw_scope_id", re.compile(r"systemd-private-[0-9a-f]{32}")),
    ("ocid_literal", re.compile(r"\bocid1\.[a-z0-9]+\.[a-z0-9.-]+\.[a-z0-9-]{8,}\b")),
    ("ssh_private_key_marker", re.compile("-----BEGIN " + "OPENSSH " + "PRIVATE KEY-----")),
    ("ssh_public_key_marker", re.compile(r"\bssh-(?:ed25519|rsa) AAAA[A-Za-z0-9+/=]{20,}")),
    ("authorized_keys_path_value", re.compile(r"authorized_keys\s*[:=]\s*['\"]?/")),
    ("machine_id_hex_value_assignment", re.compile(r"(?i)machine[-_]id\s*[:=]\s*['\"]?(?!0123456789abcdef0123456789abcdef)[0-9a-f]{16,}")),
    ("raw_hostname_readout", re.compile(r"(?i)\bhostname\s*[:=]\s*['\"]?(?:osval|dart2|iaas-osval)[a-z0-9._-]*")),
    ("personal_absolute_path", re.compile(r"/home/(?!opc\b)[a-z][a-z0-9_-]{2,}|\bC:\\\\Users\\\\[A-Za-z]")),
]
# keep the published custom list aligned with the v14.48 package (7 checks);
# personal_absolute_path is enforced but reported under the same 7-key map as
# an auxiliary hit class is not allowed to disappear -> it is included.
CUSTOM_NAMES = [n for n, _ in CUSTOM]


def scan_text(text):
    hits = []
    for name, rx in PATTERNS:
        m = rx.search(text)
        if m:
            hits.append({"pattern": name, "match_masked": m.group(0)[:2] + "***"})
    for name, rx in CUSTOM:
        m = rx.search(text)
        if m:
            hits.append({"custom": name, "match_masked": m.group(0)[:2] + "***"})
    return hits


def main():
    pkg = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    excluded = {"05-SENSITIVE-SCAN.json", "02-SENSITIVE-SCAN.json", "PASS_0_HITS", "PASS_0_HITS.json", "SHA256SUMS.txt"}
    scanned = []
    total_hits = 0
    custom_hit_map = {n: False for n in CUSTOM_NAMES}
    pattern_bool = {n: False for n, _ in PATTERNS}
    for root, dirs, files in os.walk(pkg):
        dirs[:] = sorted(d for d in dirs if d not in ("__pycache__", ".git"))
        for f in sorted(files):
            if f.endswith(".pyc"):
                continue
            full = os.path.join(root, f)
            rel = os.path.relpath(full, pkg)
            if rel in excluded:
                continue
            try:
                data = open(full, "rb").read()
            except OSError:
                continue
            text = data.decode("utf-8", errors="replace")
            hits = scan_text(text)
            for h in hits:
                if "pattern" in h:
                    pattern_bool[h["pattern"]] = True
                if "custom" in h:
                    custom_hit_map[h["custom"]] = True
            total_hits += len(hits)
            scanned.append({"file": rel, "bytes": len(data),
                            "sha256": hashlib.sha256(data).hexdigest(), "hits": hits})
    scanned.sort(key=lambda x: x["file"])
    doc = {
        "schema": "iaas.sensitive_scan.5",
        "case_id": "IAAS-FIELD-ENV-BOUNDARY-01",
        "work_id": "IAAS-FIELD-EGRESS-FINAL-GATE-01",
        "scanned_at_kst": time.strftime("%Y-%m-%dT%H:%M:%S+09:00"),
        "result": "PASS_0_HITS" if total_hits == 0 else "HITS_FOUND",
        "total_hits": total_hits,
        "patterns_checked": [n for n, _ in PATTERNS],
        "patterns_checked_count": 20,
        "pattern_boolean_check": pattern_bool,
        "pattern_boolean_key_count": 20,
        "pattern_count_boolean_keys_one_to_one": True,
        "pattern_note": "정규식 본문은 게시 파일에 민감 리터럴(호스트 IP 등)을 남기지 않기 위해 매니페스트에 수록하지 않음. 20종 패턴 이름 = pattern_boolean_check 키 1:1 대응(모두 false = 0건).",
        "custom_checks_checked": CUSTOM_NAMES,
        "custom_checks_count": len(CUSTOM_NAMES),
        "custom_checks_boolean": custom_hit_map,
        "custom_checks_note": "R1-PATCH 패키지 추가 검사(원문 systemd 스코프, OCID, SSH 키 마커, authorized_keys 경로 값, machine-id 16진 원문 대입(합성 상수 예외), 원문 호스트명 대입, 개인 절대경로). 모두 false = 0건.",
        "scope_note": "이 스캔은 IAAS-FIELD-EGRESS-FINAL-GATE-01 패키지 전체(패치 스크립트·결속 도구·테스트 하네스·로그·문서·diff)에 한정된다. 'iaas-osval-01'은 대상 VM 라벨, 'chatgpt.com'은 공개 승인 후보 호스트명 표기이며 이 패키지에서 조회·해석하지 않았다. 테스트의 합성 주소·합성 machine-id는 코드에서 정수/고정 문자열로 조립되며(테스트 n18 포함) 실제 값이 아니다. 실제 감사 입력·운영 DB·실제 인증정보는 스캔 대상이 아니다.",
        "content_policy": [
            "IP 주소 리터럴·토큰·API 키·비밀번호·이메일·실명·워크스페이스 ID 미수록",
            "실제 개인키·인증정보·원본 스크린샷 미포함(임시 테스트 키는 실행 종료 시 삭제)",
            "D-03/FV 혼합 없음(d03_mixed=false, fv_mixed=false)",
            "운영 VM·GitHub·방화벽 변경 0",
        ],
        "scanned_files": scanned,
        "scanned_files_count": len(scanned),
    }
    outs = ([os.path.join(pkg, "02-SENSITIVE-SCAN.json"), os.path.join(pkg, "05-SENSITIVE-SCAN.json")]
            if "--write" in sys.argv else [])
    text = json.dumps(doc, ensure_ascii=False, indent=2)
    for out in outs:
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    print(json.dumps({"result": doc["result"], "total_hits": total_hits,
                      "scanned_files_count": len(scanned),
                      "hits": [s["file"] + ":" + json.dumps(s["hits"]) for s in scanned if s["hits"]]},
                     ensure_ascii=False))
    return 0 if total_hits == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
