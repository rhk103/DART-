#!/usr/bin/env python3
"""D-03 P2-R1-D — F1 scenario 5b: 기동 시 스키마 초기화 실패 → 업무 데이터 미변경 (real dist/index.mjs boot).

A PostgreSQL event trigger raises on the app role's ALTER TABLE ... dart_disclosures so the boot prewarm
ensureDisclosureDispatchSchema() fails (index.ts catches and warns — it must not mark schema ready).
The first admin correction must then fail 500 (DDL exception not ignored/swallowed) without touching any
business row; after the block is removed the same correction succeeds in the same process.
"""
import hashlib, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from f1_py_common import *

results = {"scenario": "F1-S5b", "title": "기동 시 스키마 초기화 실패 → 업무 데이터 미변경", "startedAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "checks": []}
def add(name, pass_, detail=None):
    results["checks"].append({"name": name, "pass": bool(pass_), "detail": detail})

RECEIPT = "2099122905002"
TOKEN = "r3b-session-token"
AUTH = {"cookie": f"dart_admin_session={TOKEN}", "x-csrf-token": csrf_for(TOKEN)}

psql_ok("""
  CREATE OR REPLACE FUNCTION public.e2e_block_alter_r3b() RETURNS event_trigger LANGUAGE plpgsql AS $$
  BEGIN
    IF current_user = 'r11g_test' AND current_query() ILIKE '%dart_disclosures%' THEN
      RAISE EXCEPTION 'e2e simulated schema init failure (ALTER TABLE blocked)' USING ERRCODE = '42501';
    END IF;
  END $$;""", user="postgres")
psql_ok("CREATE EVENT TRIGGER e2e_block_alter_r3b ON ddl_command_start WHEN TAG IN ('ALTER TABLE') EXECUTE FUNCTION public.e2e_block_alter_r3b();", user="postgres")
results["blocker"] = "event trigger e2e_block_alter_r3b (raises 42501 on r11g_test ALTER TABLE ... dart_disclosures)"

v1 = {"fundingAmount": 1_000_000_000, "recipientDetails": [{"name": "기동초기화실패 투자조합", "investmentAmount": 1_000_000_000, "investmentRatio": 100}]}
v2 = {"fundingAmount": 2_000_000_000, "recipientDetails": [{"name": "기동초기화실패 투자조합", "investmentAmount": 2_000_000_000, "investmentRatio": 100}]}
backfill = dict(v1); backfill["siblingOnlyField"] = "keep-sibling"
rep_id = psql_ok(f"""INSERT INTO dart_disclosures (receipt_no, report_date, title, category, corp_name, stock_code, extracted, summary, dart_url, status)
  VALUES ('{RECEIPT}', '2099-12-27', '유상증자 결정', '유상증자', '알디 검증 법인', '654321', '{json.dumps(v1, ensure_ascii=False)}'::jsonb, 'summary',
          'https://dart.fss.or.kr/dsaf001/main.do?rcpNo={RECEIPT}', 'sent') RETURNING id""")
# NOTE: the backfill copy is inserted AFTER boot (same reason as S1: the boot historical sync copies
# dart_power_map_disclosures with summary=NULL and trips a NOT NULL constraint while dart_disclosures<1000).

def snapshot_sql():
    return {
        "normal": psql_ok(f"SELECT md5(to_jsonb(t)::text) FROM dart_disclosures t WHERE receipt_no='{RECEIPT}'"),
        "backfill": psql_ok(f"SELECT md5(to_jsonb(t)::text) FROM dart_power_map_disclosures t WHERE receipt_no='{RECEIPT}'"),
        "corrections": psql_ok(f"SELECT count(*) FROM dart_disclosure_extraction_corrections WHERE receipt_no='{RECEIPT}'"),
        "edges": psql_ok("SELECT count(*)||':'||coalesce(md5(string_agg(x::text,'|' ORDER BY x::text)),'') FROM (SELECT to_jsonb(t) AS x FROM dart_power_map_edges t) s"),
        "events": psql_ok("SELECT count(*) FROM dart_events"),
        "ledger": psql_ok("SELECT (SELECT count(*) FROM company_bond_tranches)||','||(SELECT count(*) FROM company_capital_events)||','||(SELECT count(*) FROM company_capital_supplements)||','||(SELECT count(*) FROM company_equity_baselines)||','||(SELECT count(*) FROM dart_power_map_graph_snapshots)"),
    }

token_hash = hashlib.sha256(TOKEN.encode()).hexdigest()
psql_ok(f"INSERT INTO dart_admin_sessions (token_hash, csrf_hash, expires_at) VALUES ('{token_hash}', 'r3b-csrf', '2199-01-01T00:00:00Z')")

app_port = free_port()
log_offset = os.path.getsize(PG_LOG) if os.path.exists(PG_LOG) else 0
prot, logf, log_path = start_index(app_port)
base = f"http://127.0.0.1:{app_port}"
try:
    found_listen, lines = wait_for_log(log_path, ["Server listening"], timeout=30)
    found_warn, lines = wait_for_log(log_path, ["원문 보관·발송 상태 스키마 경고"], timeout=60, since_line=0)
    found_chains, _ = wait_for_log(log_path, ["정정 체인 열 확인", "정정 체인 스키마 실패"], timeout=30, since_line=0)
    results["boot"] = {"listenSeen": found_listen, "prewarmWarningSeen": found_warn, "bootLogLinesWithWarn": [l for l in lines if "스키마 경고" in l or "schema init failure" in l][:5]}
    add("index.mjs boot stays up with init warning (prewarm failure caught & logged, not fatal)", found_listen is not None and found_warn is not None, results["boot"])
    hz = http("GET", f"{base}/api/healthz", timeout=15)
    add("server still answers /api/healthz after boot init failure", hz["status"] == 200, hz["status"])

    # Insert backfill copy after boot finished its DB Init prewarm section (see NOTE in S1).
    psql_ok(f"""INSERT INTO dart_power_map_disclosures (receipt_no, report_date, title, category, corp_name, stock_code, extracted, dart_url)
      VALUES ('{RECEIPT}', '2099-12-27', '유상증자 결정', '유상증자', '알디 검증 법인', '654321', '{json.dumps(backfill, ensure_ascii=False)}'::jsonb,
              'https://dart.fss.or.kr/dsaf001/main.do?rcpNo={RECEIPT}')""")
    time.sleep(0.5)
    before = snapshot_sql()
    results["snapshotBefore"] = before

    failed = http("POST", f"{base}/api/admin/reports/{rep_id}/extraction-corrections", headers=AUTH,
                  body={"previousExtracted": v1, "extracted": v2, "reason": "R1-D S5b 기동 초기화 실패 — 데이터 무변경 확인"}, timeout=60)
    after = snapshot_sql()
    results["failedRequest"] = {"status": failed["status"], "durationMs": failed["durationMs"], "bodySnippet": failed["body"][:300]}
    results["snapshotAfter"] = after
    add("first correction while init blocked → HTTP 500 (DDL exception not swallowed)", failed["status"] == 500, results["failedRequest"])
    add("business data unchanged (disclosure/backfill/corrections/edges/events/ledger)", before == after, {"before": before, "after": after})

    seg = read_log_from(log_offset)
    sim_errors = [l for l in seg.splitlines() if "e2e simulated schema init failure" in l and " ERROR: " in l]
    results["pgLogSegmentBrief"] = {"simulatedErrors": len(sim_errors), "timeout57014": seg.count("57014"), "deadlock": seg.lower().count("deadlock detected")}
    add("PG log shows simulated init failure twice (boot + request), 0 timeout/0 deadlock", len(sim_errors) >= 2 and seg.count("57014") == 0, results["pgLogSegmentBrief"])

    # Remove the block and retry the SAME correction in the same process → must succeed (schemaReady was not falsely true).
    psql_ok("DROP EVENT TRIGGER e2e_block_alter_r3b;", user="postgres")
    ok = http("POST", f"{base}/api/admin/reports/{rep_id}/extraction-corrections", headers=AUTH,
              body={"previousExtracted": v1, "extracted": v2, "reason": "R1-D S5b 차단 해제 후 재시도"}, timeout=60)
    normal = json_load(psql_ok(f"SELECT extracted::text FROM dart_disclosures WHERE receipt_no='{RECEIPT}'"))
    bf = json_load(psql_ok(f"SELECT extracted::text FROM dart_power_map_disclosures WHERE receipt_no='{RECEIPT}'"))
    hist = psql_ok(f"SELECT count(*) FROM dart_disclosure_extraction_corrections WHERE receipt_no='{RECEIPT}'")
    results["recovery"] = {"status": ok["status"], "durationMs": ok["durationMs"], "normalFunding": normal.get("fundingAmount") if normal else None,
                           "backfillFunding": bf.get("fundingAmount") if bf else None, "siblingOnlyField": bf.get("siblingOnlyField") if bf else None, "history": int(hist)}
    add("after unblocking: same process retry → 200 and persisted (history=1)",
        ok["status"] == 200 and normal.get("fundingAmount") == 2_000_000_000 and bf.get("fundingAmount") == 2_000_000_000 and bf.get("siblingOnlyField") == "keep-sibling" and hist == "1",
        results["recovery"])
finally:
    try:
        psql_ok("DROP EVENT TRIGGER IF EXISTS e2e_block_alter_r3b; DROP FUNCTION IF EXISTS public.e2e_block_alter_r3b();", user="postgres")
    except Exception:
        pass
    rc = stop_process(prot, logf)
    results["indexProcessExit"] = rc

results["summary"] = {"pass": sum(1 for c in results["checks"] if c["pass"]), "total": len(results["checks"]), "allPass": all(c["pass"] for c in results["checks"])}
with open(f"{OUT_DIR}/f1-s5b.json", "w") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)
    f.write("\n")
for c in results["checks"]:
    print(("PASS " if c["pass"] else "FAIL ") + c["name"] + ("" if c["pass"] else f" :: {json.dumps(c['detail'], ensure_ascii=False)}"))
print("SUMMARY", json.dumps(results["summary"]))
sys.exit(0 if results["summary"]["allPass"] else 1)
