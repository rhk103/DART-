#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
D-03 P2-R1-C | build_v4_sql.py
readonly-query-plan-v3.sql(P2-B v3 동결 사본) → readonly-query-plan-v4.sql 생성기.

v4 변경은 EXT-P2-03 (v8.31 §5) 교정에 필요한 최소 증거 컬럼만 추가한다.
  1) 46개 페이지형 쿼리 page_meta 에 추가:
       - page_row_versions : sum(page_content_hash) 을 행별 (id:version_fingerprint) 목록으로도 반환
                             → verify_effective_population 이 재확인된 행의 최종 내용 지문으로
                               '유효 모집단'을 재구성해 최종 대조 지문과 직접 비교한다.
       - txn_backend_pid / txn_xact_start / txn_snapshot / txn_txid_snapshot / txn_isolation /
         txn_read_only : 각 페이지형 SQL 의 실제 실행 세션·트랜잭션 토큰(모든 필수 SQL 의
                         동일 트랜잭션 입증 — 같은 연결의 중간 트랜잭션 재시작·세션 교체·커밋·롤백 탐지)
     최종 SELECT 에 m.page_row_versions / txn_* 컬럼 추가(page_row_versions 는 결과 1행에만 실음).
  2) Q-CHANGE-01 · Q-CHANGE-01-FALLBACK · Q-RECON-01 · Q-RECON-02 최종 SELECT 에 txn_* 컬럼 추가.
  3) Q-SNAP-01 에 xact_start(현재 트랜잭션 시작 시각) 추가 — 같은 백엔드에서 COMMIT/BEGIN 으로
     트랜잭션이 재시작돼도 스냅샷 토큰이 같은 경우를 xact_start 로 구분한다.

v3 의 규칙 술어·페이지 계약·해시·쓰기 차단 성질은 그대로 보존한다.
실행: python3 build_v4_sql.py
출력: readonly-query-plan-v4.sql, query-inventory-v4.json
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

V3_SQL = HERE / "readonly-query-plan-v3.sql"
V3_INV = HERE / "query-inventory-v3.json"
OUT_SQL = HERE / "readonly-query-plan-v4.sql"
OUT_INV = HERE / "query-inventory-v4.json"

PAGE_META_ANCHOR = "                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,\n"
PAGE_META_ADD = (
    "         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || "
    "d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || "
    "COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || "
    "d.is_fixture::text, 0)::text, ',' ORDER BY p.id)\n"
    "                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,\n"
    "         pg_backend_pid() AS txn_backend_pid,\n"
    "         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,\n"
    "         pg_current_snapshot()::text AS txn_snapshot,\n"
    "         txid_current_snapshot()::text AS txn_txid_snapshot,\n"
    "         current_setting('transaction_isolation') AS txn_isolation,\n"
    "         current_setting('transaction_read_only') AS txn_read_only,\n"
)

FINAL_SELECT_ANCHOR = "       m.page_identity_hash, m.page_content_hash,\n"
FINAL_SELECT_ADD = (
    "       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,\n"
    "       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,\n"
)

CHANGE_SELECT_ANCHOR = "       n.id, n.receipt_no, n.change_marker, n.has_marker, n.finding_ord\n"
CHANGE_SELECT_ADD = (
    "       n.id, n.receipt_no, n.change_marker, n.has_marker, n.finding_ord,\n"
    "       pg_backend_pid() AS txn_backend_pid,\n"
    "       (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,\n"
    "       pg_current_snapshot()::text AS txn_snapshot,\n"
    "       txid_current_snapshot()::text AS txn_txid_snapshot,\n"
    "       current_setting('transaction_isolation') AS txn_isolation,\n"
    "       current_setting('transaction_read_only') AS txn_read_only\n"
)

RECON_ANCHOR = "       now() AS recon_queried_at\nFROM public.dart_disclosures\n"
RECON_REPLACE = (
    "       now() AS recon_queried_at,\n"
    "       pg_backend_pid() AS txn_backend_pid,\n"
    "       (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,\n"
    "       pg_current_snapshot()::text AS txn_snapshot,\n"
    "       txid_current_snapshot()::text AS txn_txid_snapshot,\n"
    "       current_setting('transaction_isolation') AS txn_isolation,\n"
    "       current_setting('transaction_read_only') AS txn_read_only\n"
    "FROM public.dart_disclosures\n"
)

SNAP_ANCHOR = "SELECT pg_backend_pid() AS backend_pid,\n"
SNAP_REPLACE = (
    "SELECT pg_backend_pid() AS backend_pid,\n"
    "       (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS xact_start,\n"
)

V4_HEADER_NOTE = """-- =====================================================================
-- [v4 추가 — D-03 P2-R1-C · EXT-P2-03 · v8.31 §5]
--   위 v3 판정 증거 계약(d03-p0b-page-contract-v3)을 그대로 유지하고,
--   '동일 스냅샷 내부 내용 불일치'와 '스냅샷 이후 외부 데이터 변경'을 분리 판정하며
--   재확인된 행의 최종 내용 지문으로 재구성한 유효 모집단을 최종 대조 지문과 직접 비교하기
--   위한 최소 증거 컬럼만 추가한다. 판정은 population_scanner.py v4 의 classify_coverage() 가 수행한다.
--     EXT-P2-03 A: 재확인 수행 ≠ 모든 내용 차이 설명 완료 → verify_effective_population
--     EXT-P2-03 B: 내용 지문 미입증/내부 불일치 시 공유 스냅샷이어도 POINT_IN_TIME_COMPLETE 금지
--     EXT-P2-03 C: 모든 필수 SQL 의 실제 실행 세션·트랜잭션(xact_start) 일치 입증
--   추가 증거:
--     · 46 페이지형 쿼리 page_meta.page_row_versions (행별 내용 버전 지문 — 유효 모집단 재구성)
--     · 46 페이지형 쿼리 + Q-CHANGE-01/-FALLBACK + Q-RECON-01/02 의 txn_* 컬럼
--     · Q-SNAP-01.xact_start (트랜잭션 시작 시각 — 같은 연결의 중간 트랜잭션 재시작 탐지)
--   신규 계약 버전: d03-p0b-page-contract-v4 (v3 기반)
-- =====================================================================
"""


def main() -> int:
    v3 = V3_SQL.read_text(encoding="utf-8")
    inv3 = json.loads(V3_INV.read_text(encoding="utf-8"))

    hdr = re.compile(r"^-- (Q[0-9A-Za-z\-]+) \|.*$", re.M)
    matches = list(hdr.finditer(v3))
    blocks = []
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(v3)
        blocks.append((m.group(1), m.start(), end))

    page_ids = set(B.ALL_PAGE_LOOP_IDS)
    out_parts = []
    first_block_start = blocks[0][1]
    prefix = v3[:first_block_start]
    out_parts.append(prefix.rstrip("\n") + "\n\n\n" + V4_HEADER_NOTE + "\n")

    c_meta = c_final = c_change = c_recon = c_snap = 0
    for qid, s, e in blocks:
        body = v3[s:e]
        if qid in page_ids:
            if PAGE_META_ANCHOR in body:
                body = body.replace(PAGE_META_ANCHOR, PAGE_META_ANCHOR + PAGE_META_ADD, 1)
                c_meta += 1
            if FINAL_SELECT_ANCHOR in body:
                body = body.replace(FINAL_SELECT_ANCHOR, FINAL_SELECT_ANCHOR + FINAL_SELECT_ADD, 1)
                c_final += 1
        if qid in ("Q-CHANGE-01", "Q-CHANGE-01-FALLBACK"):
            if CHANGE_SELECT_ANCHOR in body:
                body = body.replace(CHANGE_SELECT_ANCHOR, CHANGE_SELECT_ADD, 1)
                c_change += 1
        if qid in ("Q-RECON-01", "Q-RECON-02"):
            if RECON_ANCHOR in body:
                body = body.replace(RECON_ANCHOR, RECON_REPLACE, 1)
                c_recon += 1
        if qid == "Q-SNAP-01":
            if SNAP_ANCHOR in body:
                body = body.replace(SNAP_ANCHOR, SNAP_REPLACE, 1)
                c_snap += 1
        out_parts.append(body)

    assert c_meta == len(page_ids), f"page_meta injection {c_meta}/{len(page_ids)}"
    assert c_final == len(page_ids), f"final select injection {c_final}/{len(page_ids)}"
    assert c_change == 2, f"change select injection {c_change}/2"
    assert c_recon == 2, f"recon select injection {c_recon}/2"
    assert c_snap == 1, f"snap injection {c_snap}/1"

    v4 = "".join(out_parts).rstrip("\n") + "\n"
    OUT_SQL.write_text(v4, encoding="utf-8")

    inv4 = dict(inv3)
    inv4["contractVersion"] = "d03-p0b-page-contract-v4"
    inv4["sourceV3Sql"] = str(V3_SQL)
    inv4["sourceV3SqlSha256"] = hashlib.sha256(v3.encode("utf-8")).hexdigest()
    inv4["outputSql"] = str(OUT_SQL)
    inv4["outputSqlSha256"] = hashlib.sha256(v4.encode("utf-8")).hexdigest()
    inv4["queries"] = [dict(q) for q in inv3["queries"]]
    inv4["totalQueryBlocks"] = len(inv4["queries"])
    inv4["pageLoopQueryIds"] = list(inv3["pageLoopQueryIds"])
    inv4["pageLoopQueryCount"] = len(inv3["pageLoopQueryIds"])
    inv4["v4Additions"] = {
        "pageMetaColumns": ["page_row_versions", "txn_backend_pid", "txn_xact_start", "txn_snapshot",
                            "txn_txid_snapshot", "txn_isolation", "txn_read_only"],
        "reconTxnColumns": ["txn_backend_pid", "txn_xact_start", "txn_snapshot", "txn_txid_snapshot",
                            "txn_isolation", "txn_read_only"],
        "snapColumns": ["xact_start"],
        "pageBlockInjections": {"page_meta": c_meta, "final_select": c_final},
        "changeInjections": c_change,
        "reconInjections": c_recon,
        "snapInjections": c_snap,
    }
    OUT_INV.write_text(json.dumps(inv4, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(json.dumps({
        "outputSql": str(OUT_SQL),
        "sha256": inv4["outputSqlSha256"],
        "pageBlocksInjectedMeta": c_meta,
        "pageBlocksInjectedSelect": c_final,
        "changeInjected": c_change,
        "reconInjected": c_recon,
        "snapInjected": c_snap,
        "blocksV4": len(inv4["queries"]),
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
