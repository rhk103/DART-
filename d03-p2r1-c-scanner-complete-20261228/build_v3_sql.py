#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
D-03 P2-B | build_v3_sql.py
readonly-query-plan-v2.sql(P1-B-R1 동결 사본) → readonly-query-plan-v3.sql 생성기.

v3 변경은 판정 증거 계약(EXT-P1-02/03 · v8.30 §5.4)에 필요한 최소 증거 컬럼/블록만 추가한다.
  1) 46개 페이지형 쿼리 page_meta 에 원본 행 신원/내용 버전 합산 해시 2컬럼 추가
       - page_identity_hash : sum(hashtextextended('id:'||id, 0))
       - page_content_hash  : sum(hashtextextended('ver:'||id||':'||xmin||':'||md5(extracted)||':'||
                                extracted_updated_at||':'||extracted_at||':'||is_fixture, 0))
     최종 SELECT 에 m.page_identity_hash, m.page_content_hash 추가.
  2) Q-RECON-01 에 전체 모집단(비픽스처) identity_hash / content_hash 추가.
  3) 신규 블록 2개:
       - Q-TRIGGER-01 : extracted_updated_at 갱신 보장(활성 행 수준 UPDATE 트리거) 카탈로그 실측
       - Q-SNAP-01    : 단일 스냅샷 입증(REPEATABLE READ READ ONLY 트랜잭션 스냅샷 토큰 실측)

v2 의 규칙 술어·페이지 계약·쓰기 차단 성질은 그대로 보존한다.
실행: python3 build_v3_sql.py
출력: readonly-query-plan-v3.sql, query-inventory-v3.json
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_v2_sql as B  # noqa: E402

V2_SQL = HERE / "readonly-query-plan-v2.sql"
V2_INV = HERE / "query-inventory-v2.json"
OUT_SQL = HERE / "readonly-query-plan-v3.sql"
OUT_INV = HERE / "query-inventory-v3.json"

PAGE_META_ANCHOR = "         max(extracted_updated_at) AS page_max_change_marker,\n"
PAGE_META_ADD = (
    "         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,\n"
    "         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || "
    "COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || "
    "COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))\n"
    "                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,\n"
)
FINAL_SELECT_ANCHOR = "       m.page_max_change_marker, m.page_queried_at,\n"
FINAL_SELECT_ADD = "       m.page_identity_hash, m.page_content_hash,\n"

RECON_ANCHOR = "       min(id) AS min_id, max(id) AS max_id,\n"
RECON_ADD = (
    "       COALESCE(sum(hashtextextended('id:' || id::text, 0)) FILTER (WHERE NOT is_fixture), 0) AS identity_hash,\n"
    "       COALESCE(sum(hashtextextended('ver:' || id::text || ':' || xmin::text || ':' || "
    "COALESCE(md5(extracted::text), '<null>') || ':' || COALESCE(extracted_updated_at::text, '<null>') || ':' || "
    "COALESCE(extracted_at::text, '<null>') || ':' || is_fixture::text, 0)) FILTER (WHERE NOT is_fixture), 0) AS content_hash,\n"
)

V3_HEADER_NOTE = """-- =====================================================================
-- [v3 추가 — D-03 P2-B · EXT-P1-02/03 · v8.30 §5.2~5.4]
--   위 v2 페이지 계약(d03-p0b-page-contract-v2)을 그대로 유지하고, 완전성·시점 일관성
--   '판정 증거'만 추가한다. 판정은 population_scanner.py v3 의 classify_coverage() 가 수행한다.
--     EXT-P1-02 교정: 마커 일부 존재 ≠ 전체 변경 감지 가능성 · 컬럼 존재 ≠ 트리거 갱신 보장
--     EXT-P1-03 교정: NO_CHANGE_DETECTED ≠ POINT_IN_TIME_COMPLETE
--                     단일 스냅샷 입증 시에만 POINT_IN_TIME_COMPLETE, 다중 독립 조회는 제한 판정
--   추가 증거:
--     · 46 페이지형 쿼리 page_meta.page_identity_hash / page_content_hash (원본 행 신원·버전 대조)
--     · Q-RECON-01.identity_hash / content_hash (최종 모집단 대조)
--     · Q-TRIGGER-01 (활성 UPDATE 트리거의 extracted_updated_at 대입 입증)
--     · Q-SNAP-01 (REPEATABLE READ READ ONLY 단일 트랜잭션 스냅샷 토큰 실측)
--   신규 계약 버전: d03-p0b-page-contract-v3 (페이지 계약 기반 d03-p0b-page-contract-v2 유지)
-- =====================================================================
"""

Q_TRIGGER = """-- Q-TRIGGER-01 | [v3 신규] 변경 마커 갱신 보장 입증 — public.dart_disclosures 활성 트리거 카탈로그 실측
--   has_extracted_updated_at(컬럼 존재)와 별개로, UPDATE 시 extracted_updated_at 을 실제로 대입하는
--   행 수준 트리거가 활성(enabled O/A)인지 확인한다(컬럼 존재 ≠ 갱신 보장).
-- ---------------------------------------------------------------------
SELECT t.tgname AS trigger_name,
       t.tgenabled::text AS enabled,
       pg_get_triggerdef(t.oid) AS trigger_def,
       ((t.tgtype & 1) <> 0) AS is_row_trigger,
       ((t.tgtype & 4) <> 0) AS on_insert,
       ((t.tgtype & 16) <> 0) AS on_update,
       COALESCE(p.prosrc, '') AS function_source,
       (COALESCE(p.prosrc, '') ~* 'extracted_updated_at') AS source_mentions_column,
       (COALESCE(p.prosrc, '') ~* 'new\\s*\\.\\s*extracted_updated_at\\s*:?=') AS source_assigns_column,
       (COALESCE(p.prosrc, '') ~* 'clock_timestamp\\s*\\(') AS source_uses_clock_timestamp,
       (COALESCE(p.prosrc, '') ~* '(now\\s*\\(|current_timestamp)') AS source_uses_transaction_timestamp
FROM pg_trigger t
JOIN pg_class c ON c.oid = t.tgrelid
JOIN pg_namespace n ON n.oid = c.relnamespace
LEFT JOIN pg_proc p ON p.oid = t.tgfoid
WHERE n.nspname = 'public'
  AND c.relname = 'dart_disclosures'
  AND NOT t.tgisinternal
ORDER BY t.tgname;


"""

Q_SNAP = """-- Q-SNAP-01 | [v3 신규] 단일 스냅샷 입증 — 같은 트랜잭션·같은 스냅샷 토큰·읽기 전용·격리 수준 실측
--   REPEATABLE READ(또는 SERIALIZABLE) READ ONLY 트랜잭션 안에서 스캔 시작 전후로 호출하여
--   snapshot·txid_snapshot·backend_pid 가 동일하고 읽기 전용임을 입증한다.
-- ---------------------------------------------------------------------
SELECT pg_backend_pid() AS backend_pid,
       current_setting('transaction_isolation') AS isolation_level,
       current_setting('transaction_read_only') AS transaction_read_only,
       pg_current_snapshot()::text AS snapshot,
       txid_current_snapshot()::text AS txid_snapshot,
       pg_current_xact_id_if_assigned()::text AS current_xact_id,
       clock_timestamp()::text AS queried_at;


"""


def main() -> int:
    v2 = V2_SQL.read_text(encoding="utf-8")
    inv2 = json.loads(V2_INV.read_text(encoding="utf-8"))

    # 블록 경계 분할 (순서 보존)
    hdr = re.compile(r"^-- (Q[0-9A-Za-z\-]+) \|.*$", re.M)
    matches = list(hdr.finditer(v2))
    blocks = []  # (qid, start, end)
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(v2)
        blocks.append((m.group(1), m.start(), end))

    page_ids = set(B.ALL_PAGE_LOOP_IDS)
    out_parts = []
    first_block_start = blocks[0][1]
    # 헤더(첫 블록 이전) + v3 안내
    prefix = v2[:first_block_start]
    # v2 헤더 유지 + v3 안내를 첫 블록 직전에 삽입
    out_parts.append(prefix.rstrip("\n") + "\n\n\n" + V3_HEADER_NOTE + "\n")

    changed_meta = 0
    changed_final = 0
    changed_recon = 0
    for idx, (qid, s, e) in enumerate(blocks):
        body = v2[s:e]
        if qid in page_ids:
            if PAGE_META_ANCHOR in body:
                body = body.replace(PAGE_META_ANCHOR, PAGE_META_ANCHOR + PAGE_META_ADD, 1)
                changed_meta += 1
            if FINAL_SELECT_ANCHOR in body:
                body = body.replace(FINAL_SELECT_ANCHOR, FINAL_SELECT_ANCHOR + FINAL_SELECT_ADD, 1)
                changed_final += 1
        if qid == "Q-RECON-01":
            if RECON_ANCHOR in body:
                body = body.replace(RECON_ANCHOR, RECON_ADD + RECON_ANCHOR, 1)
                changed_recon += 1
        out_parts.append(body)

    assert changed_meta == len(page_ids), f"page_meta injection {changed_meta}/{len(page_ids)}"
    assert changed_final == len(page_ids), f"final select injection {changed_final}/{len(page_ids)}"
    assert changed_recon == 1, "Q-RECON-01 hash injection failed"

    v3 = "".join(out_parts).rstrip("\n") + "\n\n\n" + Q_TRIGGER + Q_SNAP
    OUT_SQL.write_text(v3, encoding="utf-8")

    # 인벤토리 v3
    inv3 = dict(inv2)
    inv3["contractVersion"] = "d03-p0b-page-contract-v3"
    inv3["sourceV2Sql"] = str(V2_SQL)
    inv3["sourceV2SqlSha256"] = hashlib.sha256(v2.encode("utf-8")).hexdigest()
    inv3["outputSql"] = str(OUT_SQL)
    inv3["outputSqlSha256"] = hashlib.sha256(v3.encode("utf-8")).hexdigest()
    qlist = [dict(q) for q in inv2["queries"]]
    qlist.append({"queryId": "Q-TRIGGER-01", "kind": "catalog_proof", "statements": 1,
                  "linkedRules": [], "note": "v3 신규 — 활성 UPDATE 트리거 extracted_updated_at 대입 입증"})
    qlist.append({"queryId": "Q-SNAP-01", "kind": "snapshot_proof", "statements": 1,
                  "linkedRules": [], "note": "v3 신규 — 단일 스냅샷 토큰·격리 수준·읽기 전용 실측"})
    inv3["queries"] = qlist
    inv3["totalQueryBlocks"] = len(qlist)
    inv3["pageLoopQueryIds"] = list(inv2["pageLoopQueryIds"])
    inv3["pageLoopQueryCount"] = len(inv2["pageLoopQueryIds"])
    inv3["v3Additions"] = {
        "pageMetaHashColumns": ["page_identity_hash", "page_content_hash"],
        "reconHashColumns": ["identity_hash", "content_hash"],
        "newQueryIds": ["Q-TRIGGER-01", "Q-SNAP-01"],
        "pageBlockInjections": {"page_meta": changed_meta, "final_select": changed_final},
    }
    OUT_INV.write_text(json.dumps(inv3, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(json.dumps({
        "outputSql": str(OUT_SQL),
        "sha256": inv3["outputSqlSha256"],
        "pageBlocksInjectedMeta": changed_meta,
        "pageBlocksInjectedSelect": changed_final,
        "reconInjected": changed_recon,
        "blocksV3": len(qlist),
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
