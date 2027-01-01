#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Local sensitive-information scan for the DG-3 prep package.

Scans every text file in the package directory for credential-like tokens, e-mail
addresses, IPv4 addresses, private-key blocks, and D-03 numeric material.
Prints a deterministic report; exits 0 only when 0 hits.

Usage:
  python3 tests/sensitive_scan.py            # prints report
  python3 tests/sensitive_scan.py --append   # also appends the report to 04 log (once)
"""
from __future__ import annotations

import datetime
import hashlib
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
PKG = HERE.parent

PATTERNS = [
    ('credential_token', re.compile(
        r'(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AIza[0-9A-Za-z_\-]{20,}'
        r'|sk-[A-Za-z0-9]{20,}|xox[abprs]-[A-Za-z0-9\-]{10,}|glpat-[A-Za-z0-9_\-]{15,})')),
    ('private_key_block', re.compile(r'-----BEGIN [A-Z ]*PRIVATE KEY-----')),
    ('email', re.compile(r'[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}')),
    ('ipv4', re.compile(r'(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])')),
    ('vm_oracle_host', re.compile(r'\b(?:opc@|oracle|oci\b|129\.146\.|140\.238\.)', re.I)),
    ('d03_numeric_material', re.compile(r'D-?03[^\n]{0,30}?\b\d{4,}\b')),
]
# 'D-03' used only as an isolation label (d03_mixed=false / D-03 분리) is expected; it
# never carries a following numeric data figure, so the numeric pattern above stays 0.


def scan_file(p: pathlib.Path) -> dict:
    text = p.read_text(errors='replace')
    hits = []
    for name, rx in PATTERNS:
        for m in rx.finditer(text):
            line = text.count('\n', 0, m.start()) + 1
            hits.append({'pattern': name, 'line': line, 'excerpt': m.group(0)[:80]})
    return {'file': str(p.relative_to(PKG)), 'bytes': p.stat().st_size,
            'sha256': hashlib.sha256(p.read_bytes()).hexdigest(), 'hits': hits}


def main() -> int:
    files = sorted(p for p in PKG.rglob('*')
                   if p.is_file() and p.name not in ('SHA256SUMS.txt', 'sensitive_scan.py'))
    results = [scan_file(p) for p in files]
    total = sum(len(r['hits']) for r in results)
    lines = []
    lines.append('')
    lines.append('=' * 96)
    lines.append('SECTION E — SENSITIVE INFORMATION SCAN (tokens / e-mail / IPv4 / private key / D-03 numeric)')
    lines.append('=' * 96)
    lines.append(f'scan_utc={datetime.datetime.now(datetime.timezone.utc).isoformat()}')
    lines.append(f'files_scanned={len(results)}')
    for r in results:
        lines.append(f"  {r['file']}  bytes={r['bytes']}  sha256={r['sha256']}  hits={len(r['hits'])}")
    for r in results:
        for h in r['hits']:
            lines.append(f"  HIT {r['file']}:{h['line']} pattern={h['pattern']} excerpt={h['excerpt']!r}")
    lines.append(f'total_hits={total}')
    lines.append('scan_result=' + ('PASS_0_HITS' if total == 0 else 'FAIL_HITS_PRESENT'))
    report = '\n'.join(lines) + '\n'
    sys.stdout.write(report)
    if '--append' in sys.argv:
        logp = PKG / '04-SYNTHETIC-SAFETY-TEST-LOG.txt'
        cur = logp.read_text()
        if 'SECTION E — SENSITIVE INFORMATION SCAN' not in cur:
            logp.write_text(cur + report)
    return 0 if total == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
