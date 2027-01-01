#!/usr/bin/env python3
"""D-03 R17 Option A 격리 경계 패키지 — 민감정보 사전 스캔."""
import json
import os
import re
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))
ROOT = os.path.dirname(os.path.abspath(__file__))
WHITELIST = (
    "dart-test-session-secret", "dart-test-bot-token", "dart-test-gemini-key", "dart-test-dart-key",
    "r6b-browser-token", "dart-test-", "r17fix_test.pw", "r17g_test.pw",
)
PATTERNS = {
    "pg_url_with_password": re.compile(r"postgres(?:ql)?://[A-Za-z0-9_]+:(?!\*\*\*)[^@\s]{6,}@"),
    "pgpassword_env": re.compile(r"PGPASSWORD\s*=\s*['\"]?[A-Za-z0-9]{8,}"),
    "private_key_block": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "github_token": re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}"),
    "openai_or_google_key": re.compile(r"(sk-[A-Za-z0-9]{20,}|AIza[0-9A-Za-z\-_]{30,})"),
    "slack_token": re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"),
    "bearer_jwt": re.compile(r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),
    "session_secret_assign": re.compile(r"SESSION_SECRET\s*=\s*['\"]?[A-Za-z0-9_-]{12,}"),
}
OUT_REL = "evidence/sensitive-scan.json"
hits = []
scanned = 0
scanned_files = []
for dp, dn, fn in os.walk(ROOT):
    dn[:] = sorted(d for d in dn if d != "__pycache__")
    for f in sorted(fn):
        p = os.path.join(dp, f)
        rel = os.path.relpath(p, ROOT).replace(os.sep, "/")
        if rel in (OUT_REL, "SHA256SUMS.txt"):
            continue
        try:
            data = open(p, "rb").read()
        except OSError:
            continue
        scanned += 1
        scanned_files.append(rel)
        if len(data) > 4_000_000:
            continue
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            continue
        for name, rx in PATTERNS.items():
            for m in rx.finditer(text):
                snippet = m.group(0)
                if any(w in snippet for w in WHITELIST):
                    continue
                ctx = text[m.start():m.end() + 40]
                murl = re.match(r"postgres(?:ql)?://([A-Za-z0-9_]+):([^@]+)@(127\.0\.0\.1|localhost)[:/]", ctx)
                if name == "pg_url_with_password" and murl and murl.group(1) == murl.group(2):
                    continue
                hits.append({"file": rel, "pattern": name, "snippet": snippet[:12] + "…"})
                break
os.makedirs(os.path.join(ROOT, "evidence"), exist_ok=True)
out = {
    "schema": "d03-option-a-sensitive-scan-v1",
    "scannedAt": datetime.now(KST).isoformat(timespec="seconds"),
    "filesScanned": scanned,
    "scannedFiles": scanned_files,
    "patterns": sorted(PATTERNS),
    "whitelistPublicDummyConstants": list(WHITELIST),
    "hits": hits[:50],
    "hitCount": len(hits),
    "verdict": "PASS_0_HITS" if not hits else "HITS_FOUND",
}
with open(os.path.join(ROOT, OUT_REL), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
    f.write("\n")
print(json.dumps({"filesScanned": scanned, "hitCount": len(hits), "verdict": out["verdict"], "sample": hits[:5]}, ensure_ascii=False))
