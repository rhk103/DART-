#!/usr/bin/env python3
"""D-03 P2-R1-D — F1 scenario 1: 최초 기동 후 첫 관리자 정정 (real dist/index.mjs boot, real PG18.7).

Simulates a genuine first boot: dispatch schema objects are dropped first, then the production entry
`dist/index.mjs` boots (its DB Init prewarm runs ensureDisclosureDispatchSchema()), and the very first
admin correction is sent via HTTP right after the prewarm completes.
"""
import hashlib, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from f1_py_common import *

results = {"scenario": "F1-S1", "title": "최초 기동 후 첫 관리자 정정", "startedAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "checks": []}
def add(name, pass_, detail=None):
    results["checks"].append({"name": name, "pass": bool(pass_), "detail": detail})

RECEIPT = "2099122901001"
TOKEN = "r3b-session-token"
AUTH = {"cookie": f"dart_admin_session={TOKEN}", "x-csrf-token": csrf_for(TOKEN)}

# 1) Pre-first-boot schema: drop dispatch columns/index that boot prewarm must (re)create.
psql_ok("""
  DROP INDEX IF EXISTS public.dart_disclosures_status_dispatch_idx;
  ALTER TABLE public.dart_disclosures
    DROP COLUMN IF EXISTS parser_version,
    DROP COLUMN IF EXISTS extracted_at,
    DROP COLUMN IF EXISTS dispatch_started_at,
    DROP COLUMN IF EXISTS dispatch_attempts,
    DROP COLUMN IF EXISTS released_holds,
    DROP COLUMN IF EXISTS skip_reason;
  ALTER TABLE public.dart_telegram_chunks DROP COLUMN IF EXISTS message_type;
""")
cols_pre = psql_ok("""SELECT count(*) FROM information_schema.columns
  WHERE table_schema='public' AND table_name='dart_disclosures'
    AND column_name IN ('parser_version','extracted_at','dispatch_started_at','dispatch_attempts','released_holds','skip_reason')""")
idx_pre = psql_ok("SELECT count(*) FROM pg_indexes WHERE schemaname='public' AND indexname='dart_disclosures_status_dispatch_idx'")
add("precondition: dispatch schema objects absent before first boot", cols_pre == "0" and idx_pre == "0", {"cols": cols_pre, "index": idx_pre})

# 2) Seed business row (normal + backfill copy) and admin session.
v1 = {"fundingAmount": 1_000_000_000, "recipientDetails": [{"name": "최초기동 투자조합", "investmentAmount": 1_000_000_000, "investmentRatio": 100}]}
v2 = {"fundingAmount": 2_000_000_000, "recipientDetails": [{"name": "최초기동 투자조합", "investmentAmount": 2_000_000_000, "investmentRatio": 100}]}
backfill = dict(v1); backfill["siblingOnlyField"] = "keep-sibling"
rep_id = psql_ok(f"""INSERT INTO dart_disclosures (receipt_no, report_date, title, category, corp_name, stock_code, extracted, summary, dart_url, status)
  VALUES ('{RECEIPT}', '2099-12-27', '유상증자 결정', '유상증자', '알디 검증 법인', '654321', '{json.dumps(v1, ensure_ascii=False)}'::jsonb, 'summary',
          'https://dart.fss.or.kr/dsaf001/main.do?rcpNo={RECEIPT}', 'sent') RETURNING id""")
# NOTE: the backfill copy is inserted AFTER boot on purpose. dist/index.mjs boot runs a historical sync
# (when dart_disclosures < 1000 rows) that copies dart_power_map_disclosures into dart_disclosures with
# summary=NULL, which violates dart_disclosures.summary NOT NULL before ON CONFLICT can skip — a
# pre-existing startup quirk unrelated to F1. Seeding the backfill row after boot keeps the F1 log clean.
token_hash = hashlib.sha256(TOKEN.encode()).hexdigest()
psql_ok(f"INSERT INTO dart_admin_sessions (token_hash, csrf_hash, expires_at) VALUES ('{token_hash}', 'r3b-csrf', '2199-01-01T00:00:00Z')")
results["fixture"] = {"reportId": int(rep_id), "receiptNo": RECEIPT}

# 3) Boot real production entrypoint dist/index.mjs.
app_port = free_port()
log_offset = os.path.getsize(PG_LOG) if os.path.exists(PG_LOG) else 0
prot, logf, log_path = start_index(app_port)
base = f"http://127.0.0.1:{app_port}"
try:
    found_listen, lines = wait_for_log(log_path, ["Server listening"], timeout=30)
    found_prewarm, lines = wait_for_log(log_path, ["원문 보관 표·발송 상태 열 확인"], timeout=60, since_line=0)
    prewarm_warn = [l for l in lines if "원문 보관·발송 상태 스키마 경고" in l]
    cols_post = psql_ok("""SELECT count(*) FROM information_schema.columns
      WHERE table_schema='public' AND table_name='dart_disclosures'
        AND column_name IN ('parser_version','extracted_at','dispatch_started_at','dispatch_attempts','released_holds','skip_reason')""")
    idx_post = psql_ok("SELECT count(*) FROM pg_indexes WHERE schemaname='public' AND indexname='dart_disclosures_status_dispatch_idx'")
    chunk_col = psql_ok("SELECT count(*) FROM information_schema.columns WHERE table_schema='public' AND table_name='dart_telegram_chunks' AND column_name='message_type'")
    results["boot"] = {
        "listenSeen": found_listen, "prewarmSuccessLineSeen": found_prewarm, "prewarmWarnings": prewarm_warn,
        "columnsAfterBoot": int(cols_post), "indexAfterBoot": int(idx_post), "telegramChunksMessageTypeColumn": int(chunk_col),
        "logPath": log_path,
    }
    add("index.mjs boot: Server listening seen", found_listen is not None, found_listen)
    add("boot prewarm completed: '원문 보관 표·발송 상태 열 확인' logged", found_prewarm is not None and not prewarm_warn, {"found": found_prewarm, "warnings": prewarm_warn})
    add("boot prewarm actually created 6 dispatch columns + index + message_type column", cols_post == "6" and idx_post == "1" and chunk_col == "1", results["boot"])

    # Health check
    hz = http("GET", f"{base}/api/healthz", timeout=15)
    results["healthz"] = {"status": hz["status"], "durationMs": hz["durationMs"]}

    # Insert the power-map backfill copy after boot (see NOTE above), then send the first correction.
    psql_ok(f"""INSERT INTO dart_power_map_disclosures (receipt_no, report_date, title, category, corp_name, stock_code, extracted, dart_url)
      VALUES ('{RECEIPT}', '2099-12-27', '유상증자 결정', '유상증자', '알디 검증 법인', '654321', '{json.dumps(backfill, ensure_ascii=False)}'::jsonb,
              'https://dart.fss.or.kr/dsaf001/main.do?rcpNo={RECEIPT}')""")

    # 4) First admin correction immediately after boot prewarm.
    post = http("POST", f"{base}/api/admin/reports/{rep_id}/extraction-corrections", headers=AUTH,
                body={"previousExtracted": v1, "extracted": v2, "reason": "R1-D S1 최초 기동 후 첫 정정 — 원문 대조"}, timeout=60)
    results["firstCorrection"] = {"status": post["status"], "durationMs": post["durationMs"], "bodySnippet": post["body"][:300]}
    add("first admin correction after first boot → 200", post["status"] == 200, results["firstCorrection"])
    add("first admin correction fast (<2s; no 15s self-deadlock timeout)", post["durationMs"] < 2000, post["durationMs"])

    # 5) Verify DB persisted both copies + history via fresh psql connection.
    normal = json_load(psql_ok(f"SELECT extracted::text FROM dart_disclosures WHERE receipt_no='{RECEIPT}'"))
    bf = json_load(psql_ok(f"SELECT extracted::text FROM dart_power_map_disclosures WHERE receipt_no='{RECEIPT}'"))
    hist = psql_ok(f"SELECT count(*) FROM dart_disclosure_extraction_corrections WHERE receipt_no='{RECEIPT}'")
    results["db"] = {"normalFunding": normal.get("fundingAmount"), "backfillFunding": bf.get("fundingAmount"), "siblingOnlyField": bf.get("siblingOnlyField"), "history": int(hist)}
    add("DB persisted normal+backfill (2B) and history=1", normal.get("fundingAmount") == 2_000_000_000 and normal.get("recipientDetails", [{}])[0].get("investmentAmount") == 2_000_000_000
        and bf.get("fundingAmount") == 2_000_000_000 and bf.get("siblingOnlyField") == "keep-sibling" and hist == "1", results["db"])

    # 6) PG log analysis for the boot+correction segment.
    seg = read_log_from(log_offset)
    ensure_count = seg.count("ADD COLUMN IF NOT EXISTS parser_version")
    timeout_57014 = seg.count("57014")
    cancel_lines = [l for l in seg.splitlines() if "canceling statement due to statement timeout" in l]
    deadlock = [l for l in seg.splitlines() if "deadlock detected" in l.lower()]
    errors = [l for l in seg.splitlines() if " ERROR: " in l]
    lock_waits = [l for l in seg.splitlines() if "still waiting for" in l]
    results["pgLogSegment"] = {
        "ensureDdlBatchCount": ensure_count, "timeout57014Count": timeout_57014, "statementCancelCount": len(cancel_lines),
        "deadlockCount": len(deadlock), "errorCount": len(errors), "errorSample": errors[:5], "lockWaitCount": len(lock_waits),
    }
    add("boot prewarm DDL ran once (no second ensure DDL after cached)", ensure_count == 1, ensure_count)
    add("PG log: 0 statement timeout (57014) / 0 deadlock / 0 ERROR during boot+first correction",
        timeout_57014 == 0 and not cancel_lines and not deadlock and not errors, results["pgLogSegment"])
finally:
    rc = stop_process(prot, logf)
    results["indexProcessExit"] = rc

results["summary"] = {"pass": sum(1 for c in results["checks"] if c["pass"]), "total": len(results["checks"]), "allPass": all(c["pass"] for c in results["checks"])}
with open(f"{OUT_DIR}/f1-s1.json", "w") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)
    f.write("\n")
for c in results["checks"]:
    print(("PASS " if c["pass"] else "FAIL ") + c["name"] + ("" if c["pass"] else f" :: {json.dumps(c['detail'], ensure_ascii=False)}"))
print("SUMMARY", json.dumps(results["summary"]))
sys.exit(0 if results["summary"]["allPass"] else 1)
