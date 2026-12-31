#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Sensitive-information scan of the R2-A package (read-only)."""
import os, re, json
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
ROOT = "/workspace/downloads/iaas-c1-r2-a-sequence-ledger-20261231"
patterns = {
    "github_token": re.compile(r"\b(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b"),
    "aws_access_key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "private_key_block": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "bearer_token": re.compile(r"Bearer\s+[A-Za-z0-9\-_\.=]{20,}"),
    "authorization_header": re.compile(r"(?i)authorization\s*:\s*(basic|token|bearer)\s+\S{10,}"),
    "cookie_header": re.compile(r"(?i)set-cookie\s*:\s*\S{10,}"),
    "phone_kr": re.compile(r"\b01[016789]-?\d{3,4}-?\d{4}\b"),
    "rrn_kr": re.compile(r"\b\d{6}-[1-4]\d{6}\b"),
    "email": re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b"),
    "secret_assignment": re.compile(r"(?i)(api[_-]?key|secret[_-]?key|password|passwd|access[_-]?token)\s*[:=]\s*['\"]?[A-Za-z0-9/+_\-]{12,}"),
}
SKIP = {"evidence/sensitive-scan-result.json", "evidence/selfcheck-result.json", "SHA256SUMS.txt"}
hits = []
scanned = 0
for root, dirs, files in os.walk(ROOT):
    dirs.sort(); files.sort()
    for fn in files:
        p = os.path.join(root, fn)
        rel = os.path.relpath(p, ROOT)
        if rel in SKIP:
            continue
        try:
            data = open(p, encoding="utf-8").read()
        except Exception:
            continue
        scanned += 1
        for k, rx in patterns.items():
            for m in rx.finditer(data):
                hits.append({"file": rel, "pattern": k, "sample": m.group(0)[:6] + "…"})
res = {"record_type": "IAAS_C1_R2A_SENSITIVE_INFO_SCAN", "schema": "iaas-c1-r2a.sensitive-scan.1",
       "generated_at_kst": datetime.now(KST).isoformat(timespec="seconds"),
       "target": ROOT + "/ (all text files, self-excluded)",
       "scanned_objects": scanned, "patterns": list(patterns), "hits": len(hits), "hit_details": hits[:50],
       "result": "PASS_0_HITS" if not hits else "HITS_FOUND"}
open(os.path.join(ROOT, "evidence", "sensitive-scan-result.json"), "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=1))
print(json.dumps({"scanned": scanned, "hits": len(hits), "result": res["result"]}, ensure_ascii=False))
for h in hits[:20]:
    print(h)
