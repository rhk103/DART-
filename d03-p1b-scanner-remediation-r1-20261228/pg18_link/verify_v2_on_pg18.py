#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
D-03 P1-B | pg18_link/verify_v2_on_pg18.py
격리 PostgreSQL 18 (P1-C 샌드박스) + pg18_fixture_v2.sql 에서
readonly-query-plan-v2.sql 전 쿼리(SQL 실기 실행)와 공통 페이지 실행기(population_scanner.py)를 검증한다.

안전:
  · 로컬 host(127.0.0.1/localhost/::1) DSN 만 허용
  · 호출자(run_pg18_verify.sh)가 PGOPTIONS=-c default_transaction_read_only=on 을 건다 → SELECT 외 쓰기 불가
  · 운영 DB·다른 포트 접속 없음

실행(단독): python3 verify_v2_on_pg18.py --dsn postgresql://postgres@127.0.0.1:55432/d03_p1b_verify
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for p in (str(HERE), str(ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

import population_scanner as PS  # noqa: E402
import psql_source as PGS  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dsn", default="postgresql://postgres@127.0.0.1:55432/d03_p1b_verify")
    ap.add_argument("--sql", default=str(ROOT / "readonly-query-plan-v2.sql"))
    ap.add_argument("--out", default=str(HERE / "pg18-verify-result.json"))
    ap.add_argument("--page-size", type=int, default=2000)
    ap.add_argument("--finding-cap", type=int, default=5000)
    args = ap.parse_args()

    m = re.search(r"@([^/:?]+)", args.dsn)
    if not m or m.group(1) not in PGS.ALLOWED_HOSTS:
        raise SystemExit("refusing non-local DSN (isolated sandbox PG18 only)")

    t0 = time.time()
    src = PGS.PsqlSource(args.dsn, Path(args.sql), finding_cap=args.finding_cap)
    checks = []

    def rec(cid, ok, detail=""):
        checks.append({"checkId": cid, "pass": bool(ok), "detail": detail})

    # ---------------- A. 전 64 블록 실기 실행 ----------------
    block_results = {}
    pre = src.preflight()
    upper = int(pre.fixed_upper_id or 0)
    inv = json.loads((ROOT / "query-inventory-v2.json").read_text(encoding="utf-8"))
    page_ids = set(inv["pageLoopQueryIds"])
    detail_ids = {"Q-K09-03", "Q-K09-04", "Q-X01", "Q-X02", "Q-X03"}
    receipts = ",".join(f"FIX{i:06d}" for i in range(1, 21))

    for qid, stmts in src.blocks.items():
        entry = {"queryId": qid, "statements": len(stmts), "ok": True, "error": None}
        try:
            if qid in page_ids:
                spec = PS.PageQuerySpec(query_id=qid, sql=stmts[0])
                res = src.execute_page_query(spec, PS.PageParams(
                    cursor_id=0, fixed_upper_id=upper, page_size=args.page_size,
                    finding_cap=args.finding_cap, recheck_ids=None,
                ))
                entry["scanned_count"] = res.meta.scanned_count
                entry["finding_total"] = res.finding_total
                entry["truncated"] = res.truncated
                entry["u0_rows"] = res.meta.u0_rows
                entry["non_object_rows"] = res.meta.non_object_rows
                rec(f"A-{qid}-meta",
                    res.meta.scanned_count == min(args.page_size, pre.scan_universe_rows or 0),
                    f"scanned_count {res.meta.scanned_count} == min(page_size, scan_universe)")
            elif qid in detail_ids:
                rows = src.run_detail_query(qid, candidate_receipts=receipts, finding_cap=args.finding_cap)
                entry["rows"] = len(rows)
                entry["finding_total"] = rows[0].get("finding_total") if rows else None
                rec(f"A-{qid}-summary", len(rows) >= 1 and "finding_total" in rows[0] and "truncated" in rows[0],
                    f"rows={len(rows)} finding_total={entry['finding_total']}")
            elif qid == "Q-X04":
                rows = src.run_detail_query(qid, control_cap=500, finding_cap=args.finding_cap)
                entry["rows"] = len(rows)
                rec(f"A-{qid}-run", all("truncated" in r for r in rows), f"rows={len(rows)} (0행 허용)")
            elif qid in ("Q-CHANGE-01", "Q-CHANGE-01-FALLBACK"):
                rows = src._run_json(stmts[0], {
                    "fixed_upper_id": upper, "finding_cap": args.finding_cap,
                    "scan_started_at": PGS._sql_literal(pre.db_now),
                })
                entry["rows"] = len(rows)
                rec(f"A-{qid}-summary", len(rows) == 1 and "marker_present_rows" in rows[0],
                    f"rows={len(rows)}")
            elif qid == "Q-RECON-01":
                rows = src._run_json(stmts[0], {"fixed_upper_id": upper})
                entry["rows"] = len(rows)
                entry["scan_universe_rows"] = rows[0].get("scan_universe_rows") if rows else None
                rec(f"A-{qid}-row", len(rows) == 1, f"rows={len(rows)}")
            elif qid == "Q-RECON-02":
                rows = src._run_json(stmts[0], {"fixed_upper_id": upper})
                entry["rows"] = len(rows)
                rec(f"A-{qid}-row", len(rows) == 1 and rows[0].get("post_upper_rows") == 0,
                    f"post_upper_rows={rows[0].get('post_upper_rows') if rows else None}")
            elif qid == "Q-RECON-04":
                rows = src._run_json(stmts[0], {
                    "fixed_upper_id": upper, "finding_cap": args.finding_cap,
                    "gap_ranges": "''",
                })
                entry["rows"] = len(rows)
                rec(f"A-{qid}-empty", rows == [], f"rows={len(rows)} (빈 구간 없음)")
            else:  # preflight Q00..Q06, Q01b
                allrows = []
                for s in stmts:
                    allrows.extend(src._run_json(s))
                entry["rows"] = len(allrows)
                rec(f"A-{qid}-rows", len(allrows) >= 1, f"rows={len(allrows)}")
        except Exception as e:  # noqa: BLE001
            entry["ok"] = False
            entry["error"] = f"{type(e).__name__}: {e}"
            rec(f"A-{qid}", False, entry["error"])
        block_results[qid] = entry

    # ---------------- B. 공통 페이지 실행기 전체 스캔 ----------------
    scan_summary = None
    try:
        specs = PGS.make_page_specs(Path(args.sql))
        scanner = PS.PopulationScanner(
            specs, src, page_size=args.page_size, finding_cap=args.finding_cap,
        )
        result = scanner.run()
        mf = result.manifest
        scan_summary = {
            "verdict": result.verdict,
            "totals": mf["totals"],
            "fixedUpperId": mf["fixedUpperId"],
            "pageSteps": len(mf["pages"]),
            "dataPages": mf["totals"]["dataPages"],
            "resplitEvents": mf["resplitEvents"],
            "retryEvents": mf["retryEvents"],
            "singleSourceEvents": mf["singleSourceEvents"],
            "reconciliation": mf["reconciliation"],
            "recon": mf.get("recon"),
            "changeCheck": mf.get("changeCheck"),
            "aborted": mf.get("aborted"),
        }
        rec("B-01-verdict", result.verdict["verdict"] == PS.VERDICT_COMPLETE,
            f"verdict={result.verdict['verdict']} reasons={result.verdict['reasons']}")
        rec("B-02-recon", mf["reconciliation"]["ok"], str(mf["reconciliation"].get("failures")))
        rec("B-03-scanned", mf["totals"]["scannedCountTotal"] == pre.scan_universe_rows,
            f"scanned {mf['totals']['scannedCountTotal']} == universe {pre.scan_universe_rows}")
        rec("B-04-upper", mf["fixedUpperId"] == upper, f"fixedUpperId={mf['fixedUpperId']} == {upper}")

        # 형상 분류 기대값 (fixture: 1201..1208 각 1 + known 1201(1200+1209))
        recon = mf.get("recon") or {}
        sc = recon.get("shapeCounts", {})
        expected_shapes = {
            "sql_null_rows": 1, "json_null_rows": 1, "json_array_rows": 1, "json_string_rows": 1,
            "json_number_rows": 1, "json_boolean_rows": 1, "object_empty_rows": 1,
            "object_unknown_keys_rows": 1, "object_known_rows": 1201,
        }
        rec("B-05-shapes", all(sc.get(k) == v for k, v in expected_shapes.items()),
            f"shapes={sc}")

        # Q-K07-06 기대 = 1200행 × 6 hold = 7200 (절단·재분할로 전건 보존)
        k0706 = [f for f in result.findings if f.query_id == "Q-K07-06"]
        rec("B-06-k0706-recovered", len(k0706) == 7200, f"Q-K07-06 findings={len(k0706)} (expected 7200)")
        rec("B-07-resplit", len(mf["resplitEvents"]) >= 1,
            f"resplitEvents={len(mf['resplitEvents'])}")
        census = [f for f in result.findings if f.query_id == "Q-K00-01"]
        anomaly = [f for f in result.findings if f.query_id == "Q-K00-02"]
        rec("B-08-census", len(census) == 8, f"Q-K00-01 findings={len(census)} (expected 8)")
        rec("B-09-anomaly", len(anomaly) == 2, f"Q-K00-02 findings={len(anomaly)} (expected 2)")
        rec("B-10-unique-uid",
            len({f.uid for f in result.findings}) == len(result.findings),
            f"findings={len(result.findings)}")
    except Exception:  # noqa: BLE001
        rec("B-SCAN", False, traceback.format_exc()[-1200:])

    passed = sum(1 for c in checks if c["pass"])
    failed = [c for c in checks if not c["pass"]]
    out = {
        "schema": "d03-p1b-pg18-verify-result-v1",
        "generatedAt": time.strftime("%Y-%m-%d %H:%M:%S%z"),
        "dsnHost": m.group(1) if m else None,
        "sqlPath": str(args.sql),
        "blockExecution": {
            "totalBlocks": len(src.blocks),
            "okBlocks": sum(1 for v in block_results.values() if v["ok"]),
            "failedBlocks": [q for q, v in block_results.items() if not v["ok"]],
            "results": block_results,
        },
        "fullScan": scan_summary,
        "checks": len(checks),
        "passed": passed,
        "failed": len(failed),
        "allPassed": len(failed) == 0,
        "failedChecks": failed,
        "elapsedSec": round(time.time() - t0, 1),
    }
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2, default=str) + "\n",
                              encoding="utf-8")
    print(json.dumps({
        "allPassed": out["allPassed"], "checks": out["checks"], "passed": passed,
        "failed": len(failed), "blocksOk": out["blockExecution"]["okBlocks"],
        "blocksTotal": out["blockExecution"]["totalBlocks"],
        "failedBlocks": out["blockExecution"]["failedBlocks"],
        "verdict": (scan_summary or {}).get("verdict"),
        "elapsedSec": out["elapsedSec"],
    }, ensure_ascii=False))
    for c in failed[:20]:
        print("FAIL", c["checkId"], str(c["detail"])[:400])
    return 0 if out["allPassed"] else 1


if __name__ == "__main__":
    sys.exit(main())
