#!/usr/bin/env python3
"""Package sensitive scan for IAAS-FIELD-ENV-BOUNDARY-01-OS-VAL-R1R5-01.

Produces 02-SENSITIVE-SCAN.json (20 pattern names = 20 booleans, plus custom
host/credential checks; PASS_0_HITS). Regex bodies are not written into the
scan manifest (same policy as the OS-VAL-PREP-01 package) to avoid embedding
sensitive literals.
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

# Extra checks (OS-VAL R1~R5 package): host-scope identifiers / key markers.
# Marker literals are assembled from parts so this scanner file does not match
# itself.
CUSTOM_PATTERNS = [
    ("systemd_private_raw_scope_id", re.compile(r"systemd-private-[0-9a-f]{32}-")),
    ("ocid_literal", re.compile(r"\bocid1\.[a-z0-9_]+\.[a-z0-9_.-]{10,}")),
    ("ssh_private_key_marker", re.compile(r"-----BEGIN " + r"OPENSSH PRIVATE KEY-----")),
    ("ssh_public_key_marker", re.compile(r"\bssh" + r"-(?:rsa|ed25519|dss) [A-Za-z0-9+/=]{20,}")),
    ("authorized_keys_path_value", re.compile(r"/home/[a-z0-9_-]+/\.ssh/authorized_keys")),
    ("machine_id_hex_value_assignment", re.compile(r"(?i)machine[_-]?id\s*[:=]\s*['\"]?[0-9a-f]{32}")),
    ("raw_hostname_readout", re.compile(r"(?i)\bhostname\s*[:=]\s*['\"]?(?:iaas|dart|oracle)[a-z0-9-]*\.[a-z0-9.-]+")),
]


def scan_file(path):
    try:
        data = open(path, "rb").read()
        text = data.decode("utf-8", errors="replace")
    except OSError:
        return None
    hits = []
    for name, rx in PATTERNS + CUSTOM_PATTERNS:
        for m in rx.finditer(text):
            # The offline test harness builds its machine-id fixture from the
            # repeated synthetic pattern below (not a host value). Exempt only
            # that exact synthetic literal from the machine-id raw check.
            if name == "machine_id_hex_value_assignment" and m.group(0).endswith("0123456789abcdef0123456789abcdef"):
                continue
            hits.append({"pattern": name, "match_masked": m.group(0)[:2] + "***"})
            break
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), "hits": hits}


def main():
    pkg = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    excluded = {"02-SENSITIVE-SCAN.json", "SHA256SUMS.txt"}
    scanned = []
    total_hits = 0
    for root, dirs, files in os.walk(pkg):
        dirs[:] = sorted(d for d in dirs if d not in ("__pycache__", ".git"))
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
    all_names = [n for n, _ in PATTERNS]
    bool_map = {name: False for name in all_names}
    custom_map = {name: False for name, _ in CUSTOM_PATTERNS}
    for entry in scanned:
        for h in entry["hits"]:
            if h["pattern"] in bool_map:
                bool_map[h["pattern"]] = True
            elif h["pattern"] in custom_map:
                custom_map[h["pattern"]] = True
    doc = {
        "schema": "iaas.sensitive_scan.4",
        "case_id": "IAAS-FIELD-ENV-BOUNDARY-01-OS-VAL-R1R5-01",
        "work_id": "IAAS-FIELD-ENV-BOUNDARY-01-OS-VAL-R1R5-01",
        "scanned_at_kst": time.strftime("%Y-%m-%dT%H:%M:%S+09:00"),
        "result": "PASS_0_HITS" if total_hits == 0 else "HITS_FOUND",
        "total_hits": total_hits,
        "patterns_checked": all_names,
        "patterns_checked_count": 20,
        "pattern_boolean_check": bool_map,
        "pattern_boolean_key_count": 20,
        "pattern_count_boolean_keys_one_to_one": True,
        "pattern_note": "정규식 본문은 게시 파일에 민감 리터럴(호스트 IP 등)을 남기지 않기 위해 매니페스트에 수록하지 않음. 20종 패턴 이름 = pattern_boolean_check 키 20개와 1:1 대응(모두 false = 0건).",
        "custom_checks_checked": [n for n, _ in CUSTOM_PATTERNS],
        "custom_checks_count": len(CUSTOM_PATTERNS),
        "custom_checks_boolean": custom_map,
        "custom_checks_note": "OS-VAL R1~R5 패키지 추가 검사: 원문 systemd-private 스코프 32-hex, OCID, SSH 키 마커, authorized_keys 경로 값, machine-id 16진 원문 대입, 원문 호스트명 리터럴. 모두 false = 0건. machine_id_hex_value_assignment는 테스트 하네스의 합성 상수(0123456789abcdef 반복)만 면제한다.",
        "scope_note": "이 스캔은 OS-VAL-R1R5-01 패키지 전체(패치 스크립트·테스트 하네스·결과 JSON 사본·로그·문서·diff)에 한정된다. 'iaas-osval-01'은 브리프의 대상 VM 라벨(파일명·문서 표기)이며 호스트명 원문 판독값이 아니다. 테스트의 합성 주소·합성 machine-id는 코드에서 정수/고정 문자열로 조립되며 실제 값이 아니다. 실제 감사 입력·운영 DB·실제 인증정보는 스캔 대상이 아니다.",
        "redactions_in_this_package": [
            {
                "file": "iaas-osval-01-r1r2-result-20270102.json",
                "redaction": "systemd-private-<32hex>-<unit> scope id (4 occurrences) -> systemd-private-<id-redacted>-<unit> (same form as the R3~R5 result)",
                "original_sha256": "8852012e4af252ed2810717821afda777fcb37862cb68661b9be8cd4a027e5ad",
                "original_bytes": 49040,
                "redacted_sha256": "0c4a5e03ca35d34d0e8b3537637e91a888c9eda3cca14098013dc4b4ec5e60cd",
                "redacted_bytes": 48964,
                "note": "the value's sha256 matches neither recorded machine-id digest prefix (0bfbf50d2951185f / c699e65ef302b69d); masked anyway to leave no host-scope identifier. All other bytes identical."
            }
        ],
        "excluded_files": [
            {"file": "02-SENSITIVE-SCAN.json", "reason": "스캔 결과 매니페스트 자신"},
            {"file": "SHA256SUMS.txt", "reason": "스캔 후 생성되는 체크섬 목록"},
        ],
        "content_policy": [
            "IP 주소 리터럴·토큰·API 키·비밀번호·이메일·실명·계정 ID·OCID·원문 machine-id·호스트명 미수록",
            "실제 개인키·인증정보·원본 스크린샷 미포함(임시 테스트 키는 실행 종료 시 삭제)",
            "D-03 본선 코드·결과·감사 자료 미혼합(d03_mixed=false)",
            "제품 저장소 rhk103/dart 쓰기 0회(감사자료 전용 rhk103/DART-만 게시)",
        ],
        "scanned_files": scanned,
        "scanned_files_count": len(scanned),
    }
    out = os.path.join(pkg, "02-SENSITIVE-SCAN.json") if "--write" in sys.argv else None
    text = json.dumps(doc, ensure_ascii=False, indent=2)
    if out:
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    print(json.dumps({"result": doc["result"], "total_hits": total_hits, "scanned_files_count": len(scanned),
                      "hits": [s["file"] + ":" + json.dumps(s["hits"]) for s in scanned if s["hits"]]}, ensure_ascii=False))
    return 0 if total_hits == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
