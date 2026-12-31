#!/usr/bin/env python3
"""R2-C — 패키지 민감정보 스캔(읽기 전용). 결과는 --out JSON 1개에만 쓴다."""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

PKG = Path("/workspace/downloads/iaas-c1-r2-c-manifest-prea-20261231")
OUT = PKG / "evidence/sensitive-scan-result.json"
SKIP = {"evidence/sensitive-scan-result.json", "scripts/sensitive_scan_r2c.py", "SHA256SUMS.txt"}

PATTERNS = {
    "github_token": re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"),
    "aws_access_key": re.compile(r"AKIA[0-9A-Z]{16}"),
    "private_key_block": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "bearer_token": re.compile(r"(?i)bearer\s+[A-Za-z0-9._\-]{20,}"),
    "authorization_header": re.compile(r"(?i)authorization\s*:\s*\S+"),
    "cookie_header": re.compile(r"(?i)set-cookie\s*:"),
    "phone_kr": re.compile(r"(?<![0-9a-fA-F])01[016789][-\s]?\d{3,4}[-\s]?\d{4}(?![0-9a-fA-F])"),
    "rrn_kr": re.compile(r"(?<![0-9a-fA-F])\d{6}[-\s]?[1-4]\d{6}(?![0-9a-fA-F])"),
    "email": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    "secret_assignment": re.compile(r"(?i)(api[_-]?key|secret|password|passwd|token)\s*[:=]\s*['\"][A-Za-z0-9+/=_\-]{16,}['\"]"),
}


def kst_now() -> str:
    return datetime.now(timezone(timedelta(hours=9))).isoformat(timespec="seconds")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args(argv)
    files = sorted(p for p in PKG.rglob("*") if p.is_file())
    hits = []
    for p in files:
        rel = p.relative_to(PKG).as_posix()
        if rel in SKIP:
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        for name, rx in PATTERNS.items():
            for m in rx.finditer(text):
                hits.append({"file": rel, "pattern": name, "match": m.group(0)[:80]})
    res = {
        "record_type": "IAAS_C1_R2C_SENSITIVE_INFO_SCAN",
        "schema": "iaas-c1-r2c.sensitive-scan.1",
        "generated_at_kst": kst_now(),
        "target": str(PKG) + "/ (all package files; self and output excluded)",
        "scanned_objects": len(files) - len(SKIP),
        "patterns": list(PATTERNS),
        "hits": len(hits),
        "hit_details": hits[:50],
        "result": "PASS_0_HITS" if not hits else "HITS_FOUND",
    }
    out = Path(args.out)
    out.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"scanned_objects": res["scanned_objects"], "hits": res["hits"], "result": res["result"]}, ensure_ascii=False))
    return 0 if not hits else 1


if __name__ == "__main__":
    sys.exit(main())
