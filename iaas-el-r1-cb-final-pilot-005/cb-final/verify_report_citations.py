#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS-EXECUTION-LAYER-CB-FINAL-01 — FCB-07 report citation check.

Verifies that the CURRENT-CITATIONS block of 00-CB-FINAL-01-REPORT.md cites EXACTLY the
values present in THIS round's final raw JSON artifacts, and that those values equal the
corrections recorded in hash-citation-errata.json:

  * CB-07 ledger DB SHA-256  <- test-results.json tests[id=CB-07].detail
  * pre-fix TCLOS-F02 ledger file SHA-256 before/after
                             <- pre-fix-cb-final-repro.json results.TCLOS-F02_HASH_REMEASURE
  * hash-citation-errata.json corrected_citation_from_this_round_raw_json

Writes report-citation-check.json next to the report.  Read-only except that one output file.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BASE = Path(__file__).resolve().parent
REPORT = BASE / "00-CB-FINAL-01-REPORT.md"
RESULTS = BASE / "test-results.json"
PRE_FIX = BASE / "pre-fix-cb-final-repro.json"
ERRATA = BASE / "hash-citation-errata.json"
OUT = BASE / "report-citation-check.json"
HEX64 = re.compile(r"\b[0-9a-f]{64}\b")


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _load(p: Path) -> Any:
    return json.loads(p.read_text(encoding="utf-8"))


def main() -> int:
    report_text = REPORT.read_text(encoding="utf-8")
    results = _load(RESULTS)
    pre_fix = _load(PRE_FIX)
    errata = _load(ERRATA)

    cb07 = next((t for t in results.get("tests", []) if t.get("id") == "CB-07"), None)
    d = (cb07 or {}).get("detail") or {}
    cb07_fields = {
        "detail.ledger_db_sha256": d.get("ledger_db_sha256"),
        "detail.read_binding.db_sha256_before": (d.get("read_binding") or {}).get("db_sha256_before"),
        "detail.read_binding.db_sha256_after": (d.get("read_binding") or {}).get("db_sha256_after"),
        "detail.consumer.ledger_db_sha256_before": (d.get("consumer") or {}).get("ledger_db_sha256_before"),
        "detail.consumer.ledger_db_sha256_after": (d.get("consumer") or {}).get("ledger_db_sha256_after"),
    }
    cb07_vals = set(cb07_fields.values())
    cb07_ok = (len(cb07_vals) == 1 and None not in cb07_vals
               and all(isinstance(v, str) and len(v) == 64 for v in cb07_vals))
    cb07_sha = next(iter(cb07_vals)) if cb07_ok else None

    tc = (((pre_fix.get("results") or {}).get("TCLOS-F02_HASH_REMEASURE") or {}).get("missing_trigger") or {})
    tc_before, tc_after = tc.get("file_sha_before"), tc.get("file_sha_after")
    tc_ok = (isinstance(tc_before, str) and isinstance(tc_after, str)
             and len(tc_before) == 64 and len(tc_after) == 64 and tc_before != tc_after)

    items = errata.get("items") or []
    er_cb = (items[0].get("corrected_citation_from_this_round_raw_json") if len(items) > 0 else {}) or {}
    er_tc = (items[1].get("corrected_citation_from_this_round_raw_json") if len(items) > 1 else {}) or {}
    errata_matches_raw = bool(
        er_cb.get("sha256_before") == cb07_sha and er_cb.get("sha256_after") == cb07_sha
        and er_tc.get("sha256_before") == tc_before and er_tc.get("sha256_after") == tc_after
    )

    # extract the CURRENT-CITATIONS block
    begin = "<!-- CURRENT-CITATIONS:BEGIN -->"
    end = "<!-- CURRENT-CITATIONS:END -->"
    block_present = (begin in report_text and end in report_text
                     and report_text.index(begin) < report_text.index(end))
    block = ""
    if block_present:
        block = report_text.split(begin, 1)[1].split(end, 1)[0]
    block_hex = HEX64.findall(block)
    block_set = set(block_hex)
    expected_set = {v for v in (cb07_sha, tc_before, tc_after) if isinstance(v, str)}
    block_exact = bool(block_present and len(block_hex) == 3 and block_set == expected_set)
    block_labeled = bool(
        block_exact
        and any(("CB-07" in ln and cb07_sha and cb07_sha in ln) for ln in block.splitlines())
        and any(("before" in ln and tc_before and tc_before in ln) for ln in block.splitlines())
        and any(("after" in ln and tc_after and tc_after in ln) for ln in block.splitlines())
    )
    outside = report_text.replace(block, "") if block_present else report_text
    outside_clean = bool(
        all(v not in outside for v in expected_set if isinstance(v, str))
        and "0d4e7f00\u2026e8fd" not in block and "10a8ce\u2026" not in block and "315827\u2026" not in block
    )
    # the corrected values appear exactly once each in the report (inside the block)
    unique_in_report = bool(
        all(isinstance(v, str) and report_text.count(v) == 1 for v in expected_set)
    )
    frozen_stale_only_in_history = bool(
        "0d4e7f00\u2026e8fd" in report_text and "10a8ce\u2026" in report_text and "315827\u2026" in report_text
        and "DIFFERENT_EXECUTION_CITATION" in report_text
    )
    errata_classified = bool(
        all(i.get("classification") == "DIFFERENT_EXECUTION_CITATION" for i in items)
        and len(items) == 2
        and ((errata.get("dynamic_hash_evidence") or {}).get("same_procedure_different_execution_different_sha") is True)
    )

    checks = {
        "cb07_raw_fields_consistent": cb07_ok,
        "tclos_f02_raw_before_after_valid": tc_ok,
        "errata_corrected_equals_raw_json": errata_matches_raw,
        "report_citations_block_present": block_present,
        "report_citations_match_raw_json_exactly": block_exact,
        "report_citations_labeled_correctly": block_labeled,
        "corrected_values_absent_outside_citation_block": outside_clean,
        "corrected_values_appear_once_each": unique_in_report,
        "frozen_stale_values_only_in_errata_history": frozen_stale_only_in_history,
        "errata_items_classified_different_execution": errata_classified,
    }
    all_match = all(checks.values())
    out = {
        "record_type": "IAAS_EXECUTION_LAYER_CB_FINAL_REPORT_CITATION_CHECK",
        "generated_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "finding": "CBOUND-F03",
        "fcb_id": "FCB-07",
        "report": "00-CB-FINAL-01-REPORT.md",
        "report_sha256": _sha(REPORT),
        "raw_artifacts": {
            "test-results.json": _sha(RESULTS),
            "pre-fix-cb-final-repro.json": _sha(PRE_FIX),
            "hash-citation-errata.json": _sha(ERRATA),
        },
        "citations": {
            "CB-07_ledger_db_sha256": {"raw_artifact": "test-results.json", "fields": cb07_fields, "value": cb07_sha},
            "pre_fix_TCLOS_F02_file_sha256": {
                "raw_artifact": "pre-fix-cb-final-repro.json",
                "field": "results.TCLOS-F02_HASH_REMEASURE.missing_trigger.file_sha_before|after",
                "sha256_before": tc_before, "sha256_after": tc_after},
        },
        "report_block_values": block_hex,
        "checks": checks,
        "all_match": all_match,
        "conclusion": ("최종 보고서 00-CB-FINAL-01-REPORT.md 의 현재 인용값은 이번 라운드 최종 원시 JSON"
                       "(test-results.json CB-07, pre-fix-cb-final-repro.json TCLOS-F02) 및 "
                       "hash-citation-errata.json 정정값과 완전 일치한다."
                       if all_match else "보고서 인용값과 원시 JSON이 불일치한다."),
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"wrote": str(OUT), "all_match": all_match, "checks": checks,
                      "block_values": block_hex}, ensure_ascii=False, indent=2))
    return 0 if all_match else 1


if __name__ == "__main__":
    raise SystemExit(main())
