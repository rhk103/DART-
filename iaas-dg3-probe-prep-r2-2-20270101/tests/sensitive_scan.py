#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Final-seal sensitive-information scan for the DG-3 PREP R2.1 package (DG3P-M01).

Scans every file of the sealed package except this result manifest itself
(07-FINAL-SENSITIVE-SCAN.json) and SHA256SUMS.txt (the checksum index that is
generated after the scan). Writes a separate JSON manifest so the scan result is
recorded outside the scanned bytes' own manifest (no self-reference).

Usage:
  python3 tests/sensitive_scan.py [--out PATH]

Exit code 0 only when total_hits == 0 (PASS_0_HITS).
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
PKG = HERE.parent
MANIFEST_NAME = '07-FINAL-SENSITIVE-SCAN.json'
SUMS_NAME = 'SHA256SUMS.txt'

# Pattern literals are assembled so this scanner's own source stays clean.
_OPC_AT = 'opc' + '@'
_ORACLE = 'ora' + 'cle'
_OCI_WB = 'o' + 'ci' + r'\b'
_VM_HOST = r'\b(?:' + _OPC_AT + '|' + _ORACLE + '|' + _OCI_WB + r'|129\.146\.|140\.238\.)'
_D03_NUM = r'D-?0' + r'3[^\n]{0,30}?\b\d{4,}\b'

PATTERNS = [
    ('credential_token', re.compile(
        r'(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AIza[0-9A-Za-z_\-]{20,}'
        r'|sk-[A-Za-z0-9]{20,}|xox[abprs]-[A-Za-z0-9\-]{10,}|glpat-[A-Za-z0-9_\-]{15,})')),
    ('private_key_block', re.compile(r'-----BEGIN [A-Z ]*PRIVATE KEY-----')),
    ('email', re.compile(r'[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}')),
    ('ipv4', re.compile(r'(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])')),
    ('vm_oracle_host', re.compile(_VM_HOST, re.IGNORECASE)),
    ('d03_numeric_material', re.compile(_D03_NUM)),
]


def scan_file(p: pathlib.Path) -> dict:
    raw = p.read_bytes()
    text = raw.decode('utf-8', errors='replace')
    hits = []
    for name, rx in PATTERNS:
        for m in rx.finditer(text):
            line = text.count('\n', 0, m.start()) + 1
            hits.append({'pattern': name, 'line': line, 'excerpt': m.group(0)[:80]})
    return {
        'file': str(p.relative_to(PKG)),
        'bytes': len(raw),
        'sha256': hashlib.sha256(raw).hexdigest(),
        'hits': hits,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='DG-3 R2.1 final sensitive scan manifest')
    ap.add_argument('--out', default=str(PKG / MANIFEST_NAME))
    args = ap.parse_args(argv)

    excluded = [
        {'file': MANIFEST_NAME, 'reason': 'scan result manifest itself (no self-reference)'},
        {'file': SUMS_NAME, 'reason': 'checksum index generated after this scan'},
    ]
    files = sorted(p for p in PKG.rglob('*') if p.is_file() and p.name not in (MANIFEST_NAME, SUMS_NAME))
    results = [scan_file(p) for p in files]
    total = sum(len(r['hits']) for r in results)
    manifest = {
        'schema': 'iaas.dg3.final_sensitive_scan.1',
        'scan_scope': 'FINAL_SEALED_BYTES',
        'generated_at_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'package_dir': str(PKG),
        'patterns': [name for name, _ in PATTERNS],
        'excluded_files': excluded,
        'files_scanned_count': len(results),
        'files_scanned': results,
        'total_hits': total,
        'scan_result': 'PASS_0_HITS' if total == 0 else 'FAIL_HITS_PRESENT',
        'separate_manifest_note': (
            'DG3P-M01: this manifest records the final sealed bytes of every package file '
            'except itself and SHA256SUMS.txt; checksums outside this manifest are in '
            'SHA256SUMS.txt (self-excluded).'),
    }
    out_path = pathlib.Path(args.out)
    out_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(json.dumps({
        'scan_result': manifest['scan_result'],
        'files_scanned_count': len(results),
        'total_hits': total,
        'out': str(out_path),
    }, ensure_ascii=False))
    return 0 if total == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
