#!/usr/bin/env python3
"""IAAS-FV-PILOT-01 — 민감정보 스캔 (패키지 산출물 대상).

토큰/키/비밀번호/이메일/전화번호/개인 홈 경로/사용자 핸들/경계 플래그(approval_issued=true) 패턴을
검사해 0건이면 PASS_0_HITS. 결과: results/sensitive_scan.json (또는 지정 경로).
"""
from __future__ import annotations

import json
import os
import re
import sys

SKIP_FILES = {"sensitive_scan.json"}
SKIP_SELF = "tools/check_sensitive.py"

PATTERNS = [
    ("private_key_block", r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    ("aws_access_key", r"AKIA[0-9A-Z]{16}"),
    ("github_token", r"gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{20,}"),
    ("openai_style_key", r"sk-[A-Za-z0-9_-]{20,}"),
    ("google_api_key", r"AIza[0-9A-Za-z_\-]{35}"),
    ("slack_token", r"xox[baprs]-[A-Za-z0-9-]{10,}"),
    ("bearer_token", r"Bearer\s+[A-Za-z0-9._\-]{20,}"),
    ("email_address", r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    # 16진수 해시 내부의 우연한 숫자열을 전화번호로 오인하지 않도록 양쪽 경계를 요구한다.
    ("kr_mobile_number", r"(?<![0-9A-Za-z])01[016789][-.\s]?\d{3,4}[-.\s]?\d{4}(?![0-9A-Za-z])"),
    ("personal_home_path", r"/home/(?!opc\b)[A-Za-z0-9_.\-]+|/Users/[A-Za-z0-9_.\-]+"),
    ("secret_assignment", r"(?i)(api[_-]?key|api[_-]?secret|access[_-]?token|password|passwd|client[_-]?secret)\s*[:=]\s*[\"'][^\"']{6,}[\"']"),
    ("approval_issued_true", r'"approval_issued"\s*:\s*true'),
    ("user_handle_rhk", r"rhk103|\brhk\b"),
]


def scan(root: str) -> dict:
    hits = []
    files_scanned = 0
    for dp, dn, fns in os.walk(root):
        dn[:] = [d for d in dn if d not in ("__pycache__", ".pytest_cache", ".hypothesis", ".mypy_cache", ".ruff_cache")]
        for fn in sorted(fns):
            full = os.path.join(dp, fn)
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            if os.path.basename(rel) in SKIP_FILES or rel == SKIP_SELF:
                continue
            try:
                text = open(full, encoding="utf-8").read()
            except (UnicodeDecodeError, OSError):
                continue
            files_scanned += 1
            for name, pat in PATTERNS:
                for m in re.finditer(pat, text):
                    line_no = text.count("\n", 0, m.start()) + 1
                    hits.append({"file": rel, "line": line_no, "pattern": name, "match": m.group(0)[:60]})
    return {
        "record_type": "IAAS_FV_PILOT_01_SENSITIVE_SCAN",
        "root": root,
        "patterns_checked": [p[0] for p in PATTERNS],
        "files_scanned": files_scanned,
        "hits": hits,
        "hit_count": len(hits),
        "verdict": "PASS_0_HITS" if not hits else "HITS_FOUND",
    }


def main() -> int:
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(root, "results", "sensitive_scan.json")
    res = scan(root)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print(f"sensitive scan: files={res['files_scanned']} hits={res['hit_count']} verdict={res['verdict']}")
    if res["hits"]:
        for h in res["hits"][:20]:
            print("  HIT", h)
    return 0 if not res["hits"] else 1


if __name__ == "__main__":
    sys.exit(main())
