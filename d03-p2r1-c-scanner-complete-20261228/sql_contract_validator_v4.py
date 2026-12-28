#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
D-03 P2-R1-C | sql_contract_validator_v4.py
readonly-query-plan-v4.sql 정적 검증기.

  - v2 공통 페이지 계약(242) + v3 판정 증거 계약(8) 검사 250개를 v4 SQL 에 그대로 적용·유지하고,
  - v4 추가(EXT-P2-03 · v8.31 §5) 검사를 더한다:
      page_row_versions 46페이지 주입(행별 내용 버전 지문), txn_* 실행 트랜잭션 토큰
      (46 페이지형 + Q-CHANGE-01/-FALLBACK + Q-RECON-01/02), Q-SNAP-01.xact_start,
      v4 주입 조각 제거 시 v3 블록과 바이트 동일, 쓰기·부작용 0 유지.

운영 DB 접속 0건. 텍스트 구조 검증만 수행한다.
종료코드 0 = 전 항목 통과, 1 = 실패(항목별 출력).
결과는 stdout(JSON 한 줄 요약 + 상세)로 출력하고 sql-contract-validation-v4.json 에 저장한다.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
V2_SQL = HERE / "readonly-query-plan-v4.sql"   # v4 검증 대상 (변수명 유지: 기존 검사 로직 호환)
V3_BASELINE_SQL = HERE / "readonly-query-plan-v3.sql"
V2_BASELINE_SQL = HERE / "readonly-query-plan-v2.sql"
V1_SQL = Path("/workspace/downloads/d03-p0b-pollution-design-20261228/readonly-query-plan.sql")
INVENTORY = HERE / "query-inventory-v4.json"

sys.path.insert(0, str(HERE))
import build_v2_sql as B  # noqa: E402


def strip_comments(sql_text: str) -> str:
    # 라인 주석 제거 (문자열 리터럴 안의 -- 는 없다고 가정: 이 계획 파일은 리터럴에 -- 를 쓰지 않음)
    out = []
    for line in sql_text.splitlines():
        if line.lstrip().startswith("--"):
            continue
        idx = line.find("--")
        if idx >= 0:
            line = line[:idx]
        out.append(line)
    return "\n".join(out)


def check_balance(sql_text: str):
    depth = 0
    in_str = False
    i = 0
    n = len(sql_text)
    while i < n:
        c = sql_text[i]
        if in_str:
            if c == "'":
                if i + 1 < n and sql_text[i + 1] == "'":
                    i += 2
                    continue
                in_str = False
        else:
            if c == "'":
                in_str = True
            elif c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
                if depth < 0:
                    return False
        i += 1
    return depth == 0 and not in_str


def split_blocks(sql_text: str):
    header_re = re.compile(r"^-- (Q[0-9A-Za-z\-]+) \|.*$", re.M)
    ms = list(header_re.finditer(sql_text))
    blocks = {}
    for i, m in enumerate(ms):
        end = ms[i + 1].start() if i + 1 < len(ms) else len(sql_text)
        blocks[m.group(1)] = sql_text[m.start():end]
    return blocks


def main():
    v2 = V2_SQL.read_text(encoding="utf-8")
    v1 = V1_SQL.read_text(encoding="utf-8")
    inv = json.loads(INVENTORY.read_text(encoding="utf-8"))
    blocks = split_blocks(v2)
    v1_blocks = dict(B.split_v1_blocks(v1))

    results = []

    def rec(check_id, ok, detail=""):
        results.append({"checkId": check_id, "pass": bool(ok), "detail": detail})

    # H-01 헤더 NOT EXECUTED
    head = v2[:12000]   # v3: v2 헤더 + v3 안내 블록 포함
    rec("H-01", "NOT EXECUTED" in head and "PLAN ONLY" in head, "헤더에 NOT EXECUTED / PLAN ONLY 명시")
    rec("H-02", "교정 대상: EXT-P0B-01" in head and "EXT-P0B-05" in head, "EXT-P0B-01~05 교정 대상 명시")
    rec("H-03", "d03-p0b-page-contract-v2" in head and "d03-p0b-page-contract-v3" in head,
        "계약 버전 명시(v2 기반 + v3 판정 증거 계약)")
    rec("B-00-v3-header", all(t in v2 for t in ("EXT-P1-02", "EXT-P1-03", "classify_coverage", "Q-TRIGGER-01", "Q-SNAP-01")),
        "v3 헤더에 EXT-P1-02/03·classify_coverage·신규 블록 명시")

    # Q-01 블록 집합
    expected = set(
        ["Q00", "Q01", "Q01b", "Q02", "Q03", "Q04", "Q06",
         "Q-CHANGE-01", "Q-CHANGE-01-FALLBACK", "Q-RECON-01", "Q-RECON-02", "Q-RECON-04",
         "Q-K09-03", "Q-K09-04", "Q-X01", "Q-X02", "Q-X03", "Q-X04",
         "Q-TRIGGER-01", "Q-SNAP-01"]
        + B.ALL_PAGE_LOOP_IDS
    )
    rec("Q-01", expected == set(blocks.keys()),
        f"기대 {len(expected)} · 실제 {len(blocks)} · 누락 {sorted(expected - set(blocks))[:5]} · 잉여 {sorted(set(blocks) - expected)[:5]}")

    inv_ids = {q["queryId"] for q in inv["queries"]}
    rec("Q-02", inv_ids == set(blocks.keys()), f"inventory({len(inv_ids)}) == blocks({len(blocks)})")

    # P-01 페이지 루프 46개 공통 계약
    required_tokens = [
        "WITH page AS MATERIALIZED (", "page_meta AS (", "u0 AS (", "findings AS (",
        "bounded_findings AS (", "capped_findings AS (", "LEFT JOIN capped_findings cf ON true",
        "ORDER BY cf.finding_ord;", ":cursor_id", ":fixed_upper_id", ":page_size",
        ":finding_cap + 1", ":recheck_ids", "scanned_count", "scanned_min_id", "scanned_max_id",
        "finding_total", "truncated", "page_max_change_marker", "page_queried_at",
        "row_number() OVER (ORDER BY f.id",
        "page_identity_hash", "page_content_hash", "hashtextextended('ver:'", "d.xmin::text",
        "m.page_identity_hash, m.page_content_hash,",
    ]
    forbidden_tokens = [":page_start", ":page_end", "LIMIT 5000", "LIMIT 2000",
                        "jsonb_typeof(d.extracted) = 'object'"]
    for qid in B.ALL_PAGE_LOOP_IDS:
        body = blocks.get(qid, "")
        stmts = B.extract_sql_statements(body)
        ok = len(stmts) == 1
        miss = [t for t in required_tokens if t not in body]
        forb = [t for t in forbidden_tokens if t in body]
        bal = check_balance(stmts[0]) if stmts else False
        rec(f"P-{qid}", ok and not miss and not forb and bal,
            "" if (ok and not miss and not forb and bal) else f"stmts={len(stmts)} miss={miss} forbidden={forb} balanced={bal}")

    # P-02 CTE 명칭 충돌/중복 (bounded_findings 안 f.* 컬럼과 finding_ord·finding_total·truncated)
    #      및 page_meta 가 page 를 참조하는지
    for qid in B.ALL_PAGE_LOOP_IDS:
        body = blocks[qid]
        sel_meta_count = len(re.findall(r"FROM page\s*\n?\)", body))
        rec(f"P-{qid}-meta", "FROM page\n)" in body, "page_meta 가 FROM page 참조")
        rec(f"P-{qid}-u0", "FROM u0 p" in body or qid.startswith("Q-K00-01"), "규칙 CTE 가 u0 참조")

    # P-03 규칙 술어 원문 보존 (44개 재작성 쿼리)
    for qid in B.PAGE_QUERY_IDS:
        v1_stmt = B.extract_sql_statements(v1_blocks[qid])[0]
        page_select, cte_part, final_no_limit = B.strip_page_header_from_v1(v1_stmt)
        v2_stmt = B.extract_sql_statements(blocks[qid])[0]
        norm = lambda s: re.sub(r"\s+", " ", s).strip()
        exp_cte = norm(re.sub(r"\bFROM\s+page\s+p\b", "FROM u0 p", cte_part, flags=re.I))
        exp_final = norm(re.sub(r"\bFROM\s+page\s+p\b", "FROM u0 p", final_no_limit, flags=re.I))
        v2n = norm(v2_stmt)
        ok = (exp_cte in v2n if exp_cte else True) and exp_final in v2n
        rec(f"P-{qid}-pred", ok, "v1 규칙 CTE·최종 SELECT 원문 보존(공백 정규화)" if ok else "술어 불일치")
        # page select 컬럼 보존 + 변경감지 컬럼 추가
        exp_sel_parts = [norm(x) for x in page_select.split(",")]
        ok_sel = all(p in v2n for p in exp_sel_parts) and "d.extracted_updated_at" in v2n and "d.created_at" in v2n
        rec(f"P-{qid}-sel", ok_sel, "page 컬럼 + extracted_updated_at/created_at")

    # D-01 상세 조회 5종 상한+1
    for qid in B.DETAIL_CAPPED_IDS:
        body = blocks[qid]
        ok = ("finding_total" in body and "truncated" in body and ":finding_cap + 1" in body
              and "LIMIT 5000" not in body and "LIMIT 2500" not in body)
        rec(f"D-{qid}", ok, "비페이지형 finding_cap+1 · finding_total/truncated · LIMIT 5000 제거")

    # C-01 대조군 표본
    x04 = blocks["Q-X04"]
    rec("C-01", ":control_cap + 1" in x04 and "truncated" in x04 and ":page_start" not in x04,
        "Q-X04 단건 표본 · control_cap+1 · truncated")

    # W-01 쓰기·부작용 구문 0 (주석 제거 후)
    sql_only = strip_comments(v2)
    write_patterns = [
        r"\bINSERT\b", r"\bUPDATE\b", r"\bDELETE\b", r"\bMERGE\b", r"\bTRUNCATE\b",
        r"\bCREATE\b", r"\bALTER\b", r"\bDROP\b", r"\bCOPY\b", r"\bGRANT\b", r"\bREVOKE\b",
        r"\bVACUUM\b", r"\bEXPLAIN\s+ANALYZE\b", r"\bSELECT\b[\s\S]{0,200}?\bINTO\b",
        r"\bpg_sleep\b", r"\bdblink\b", r"\bnextval\b", r"\bsetval\b",
    ]
    found = []
    for pat in write_patterns:
        for m in re.finditer(pat, sql_only, flags=re.I):
            # SELECT ... INTO 는 다음 INTO 가 FROM 앞에 오는 경우만(CTE 별칭 오탐 방지)
            ctx = sql_only[max(0, m.start() - 40):m.start() + 60].replace("\n", " ")
            found.append({"pattern": pat, "ctx": ctx})
    rec("W-01", len(found) == 0, f"쓰기·부작용 구문 0 (발견 {len(found)})" if not found else json.dumps(found[:5], ensure_ascii=False))

    # W-02 모든 문장 괄호 균형
    all_stmts = []
    for qid in blocks:
        all_stmts.extend(B.extract_sql_statements(blocks[qid]))
    bad_bal = [i for i, s in enumerate(all_stmts) if not check_balance(s)]
    rec("W-02", not bad_bal, f"문장 {len(all_stmts)}개 괄호·문자열 균형 (불균형 {len(bad_bal)})")

    # W-03 필수 정합 검증: Q-CHANGE-01/ FALLBACK / RECON 에 필요한 토큰
    rec("W-03", ":scan_started_at" in blocks["Q-CHANGE-01"] and ":fixed_upper_id" in blocks["Q-CHANGE-01"]
        and "finding_total" in blocks["Q-CHANGE-01"] and "truncated" in blocks["Q-CHANGE-01"],
        "Q-CHANGE-01 필수 토큰")
    rec("W-04", "scan_universe_rows" in blocks["Q-RECON-01"] and "post_upper_rows" in blocks["Q-RECON-02"]
        and ":gap_ranges" in blocks["Q-RECON-04"], "Q-RECON 필수 토큰")
    rec("W-05", "has_extracted_updated_at" in blocks["Q01b"], "Q01b 변경감지 컬럼 판정")

    v2_base = V2_BASELINE_SQL.read_text(encoding="utf-8")
    v2_blocks = split_blocks(v2_base)

    def strip_v4_page(body: str) -> str:
        import build_v4_sql as B4x
        out = body.replace(B4x.PAGE_META_ANCHOR + B4x.PAGE_META_ADD, B4x.PAGE_META_ANCHOR, 1)
        out = out.replace(B4x.FINAL_SELECT_ANCHOR + B4x.FINAL_SELECT_ADD, B4x.FINAL_SELECT_ANCHOR, 1)
        return out

    # ---- v3 추가 검사 (EXT-P1-02/03 증거 계약) ----
    # B-01: 46 페이지형 쿼리 전부에 신원/내용 버전 해시 집계·최종 SELECT 주입
    b01_bad = []
    for qid in B.ALL_PAGE_LOOP_IDS:
        body = blocks.get(qid, "")
        ok = (body.count("AS page_identity_hash") == 1 and body.count("AS page_content_hash") == 1
              and body.count("m.page_identity_hash, m.page_content_hash,") == 1)
        if not ok:
            b01_bad.append(qid)
    rec("B-01-page-hashes", not b01_bad, f"46 페이지형 해시 컬럼 주입 (누락 {len(b01_bad)}: {b01_bad[:3]})")
    # B-02: Q-RECON-01 해시 컬럼
    r01 = blocks.get("Q-RECON-01", "")
    rec("B-02-recon-hashes",
        all(t in r01 for t in ("AS identity_hash", "AS content_hash", "hashtextextended('ver:'", "FILTER (WHERE NOT is_fixture)")),
        "Q-RECON-01 identity_hash / content_hash (비픽스처 필터)")
    # B-03: Q-TRIGGER-01 카탈로그 실측
    trig = blocks.get("Q-TRIGGER-01", "")
    rec("B-03-trigger-query",
        all(t in trig for t in ("pg_trigger", "pg_get_triggerdef", "tgenabled", "tgtype & 16", "function_source",
                                "source_assigns_column", "dart_disclosures")),
        "Q-TRIGGER-01 활성 UPDATE 트리거 extracted_updated_at 대입 입증")
    # B-04: Q-SNAP-01 단일 스냅샷 토큰
    snap = blocks.get("Q-SNAP-01", "")
    rec("B-04-snapshot-query",
        all(t in snap for t in ("pg_backend_pid()", "transaction_isolation", "transaction_read_only",
                                "pg_current_snapshot()", "txid_current_snapshot()", "clock_timestamp()")),
        "Q-SNAP-01 스냅샷 토큰·격리 수준·읽기 전용 실측")
    # B-05: v4 SQL 이 v2 규칙 술어를 그대로 보존(추가 주입만) — v4 조각 제거 → v3 조각 제거 → v2 대조
    import build_v3_sql as B3
    import build_v4_sql as B4
    v3_base = V3_BASELINE_SQL.read_text(encoding="utf-8")
    v3_blocks = split_blocks(v3_base)
    b05_bad = []
    for qid in B.ALL_PAGE_LOOP_IDS:
        r4 = strip_v4_page(blocks[qid])
        r3 = r4.replace(B3.PAGE_META_ADD, "", 1)
        r3 = r3.replace(B3.FINAL_SELECT_ANCHOR + B3.FINAL_SELECT_ADD, B3.FINAL_SELECT_ANCHOR, 1)
        if r3 != v2_blocks[qid]:
            b05_bad.append(qid)
    rec("B-05-v2-predicate-preserved", not b05_bad,
        f"v4·v3 주입 조각 제거 시 v2 블록과 바이트 동일 (불일치 {len(b05_bad)}: {b05_bad[:3]})")
    # B-06: Q-RECON-01 주입 제거 시 v2 와 동일
    r01_r4 = r01.replace(B4.RECON_REPLACE, B4.RECON_ANCHOR, 1)
    r01_restored = r01_r4.replace(B3.RECON_ADD + B3.RECON_ANCHOR, B3.RECON_ANCHOR, 1)
    rec("B-06-recon-v2-preserved", r01_restored == v2_blocks["Q-RECON-01"],
        "Q-RECON-01 v4·v3 주입 조각 제거 시 v2 블록과 바이트 동일")
    # B-07: v3 신규 블록 전부 읽기 전용 SELECT (W-01 이 전체 대상으로 이미 검사) + 문장 수 1
    rec("B-07-new-blocks-select",
        len(B.extract_sql_statements(trig)) == 1 and len(B.extract_sql_statements(snap)) == 1
        and strip_comments(trig).lstrip().startswith("SELECT") and strip_comments(snap).lstrip().startswith("SELECT"),
        "Q-TRIGGER-01 / Q-SNAP-01 단일 SELECT 문")

    # ---- v4 추가 검사 (EXT-P2-03 · v8.31 §5) ----
    import build_v4_sql as B4
    # C-01: v4 헤더 명시
    rec("C-01-v4-header",
        all(t in v2 for t in ("EXT-P2-03", "verify_effective_population", "page_row_versions",
                              "xact_start", "d03-p0b-page-contract-v4")),
        "v4 헤더에 EXT-P2-03·verify_effective_population·page_row_versions·xact_start 명시")
    # C-02: 46 페이지형 쿼리에 page_row_versions + txn_* 6컬럼 주입(메타 + 최종 SELECT)
    c02_bad = []
    for qid in B.ALL_PAGE_LOOP_IDS:
        body = blocks.get(qid, "")
        ok = (body.count("AS page_row_versions") == 2
              and body.count("AS txn_backend_pid") == 1
              and body.count("AS txn_xact_start") == 1
              and body.count("AS txn_snapshot") == 1
              and body.count("AS txn_txid_snapshot") == 1
              and body.count("AS txn_isolation") == 1
              and body.count("AS txn_read_only") == 1
              and body.count("m.page_row_versions") == 1
              and body.count("m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,") == 1
              and body.count("pg_stat_activity WHERE pid = pg_backend_pid()") == 1)
        if not ok:
            c02_bad.append(qid)
    rec("C-02-page-txn-columns", not c02_bad,
        f"46 페이지형 page_row_versions·txn_* 6컬럼 주입 (누락 {len(c02_bad)}: {c02_bad[:3]})")
    # C-03: 변경 감지·대조 쿼리 txn 컬럼
    c03 = {}
    for qid in ("Q-CHANGE-01", "Q-CHANGE-01-FALLBACK", "Q-RECON-01", "Q-RECON-02"):
        b = blocks.get(qid, "")
        c03[qid] = all(t in b for t in ("AS txn_backend_pid", "AS txn_xact_start", "AS txn_snapshot",
                                        "AS txn_txid_snapshot", "AS txn_isolation", "AS txn_read_only"))
    rec("C-03-change-recon-txn-columns", all(c03.values()),
        f"Q-CHANGE-01/-FALLBACK · Q-RECON-01/02 txn_* 컬럼: {c03}")
    # C-04: Q-SNAP-01.xact_start
    rec("C-04-snap-xact-start", "AS xact_start" in blocks.get("Q-SNAP-01", "")
        and "pg_stat_activity WHERE pid = pg_backend_pid()" in blocks.get("Q-SNAP-01", ""),
        "Q-SNAP-01 에 xact_start 실측 추가")
    # C-05: v4 주입 조각 제거 → v3 블록과 바이트 동일(46 페이지 + 변경 2 + 대조 2 + 스냅 1)
    c05_bad = []
    for qid in B.ALL_PAGE_LOOP_IDS:
        if strip_v4_page(blocks[qid]) != v3_blocks[qid]:
            c05_bad.append(qid)
    rec("C-05-v4-page-restores-v3", not c05_bad,
        f"v4 페이지 주입 제거 시 v3 블록과 바이트 동일 (불일치 {len(c05_bad)}: {c05_bad[:3]})")
    c05b_bad = []
    for qid in ("Q-CHANGE-01", "Q-CHANGE-01-FALLBACK"):
        if blocks[qid].replace(B4.CHANGE_SELECT_ADD, B4.CHANGE_SELECT_ANCHOR, 1) != v3_blocks[qid]:
            c05b_bad.append(qid)
    for qid in ("Q-RECON-01", "Q-RECON-02"):
        if blocks[qid].replace(B4.RECON_REPLACE, B4.RECON_ANCHOR, 1) != v3_blocks[qid]:
            c05b_bad.append(qid)
    if blocks["Q-SNAP-01"].replace(B4.SNAP_REPLACE, B4.SNAP_ANCHOR, 1).rstrip("\n") != v3_blocks["Q-SNAP-01"].rstrip("\n"):
        c05b_bad.append("Q-SNAP-01")
    rec("C-05b-v4-other-restores-v3", not c05b_bad,
        f"v4 변경·대조·스냅 주입 제거 시 v3 블록과 바이트 동일 (불일치 {c05b_bad})")
    # C-06: page_row_versions 가 page_content_hash 와 같은 'ver:' 지문 식을 사용(행별)
    c06_bad = []
    for qid in B.ALL_PAGE_LOOP_IDS:
        body = blocks.get(qid, "")
        ok = ("page_row_versions" in body and "string_agg(p.id::text || ':' || hashtextextended('ver:'" in body
              and "AS page_content_hash" in body and "ORDER BY p.id" in body)
        if not ok:
            c06_bad.append(qid)
    rec("C-06-page-row-versions-expr", not c06_bad,
        f"page_row_versions = page_content_hash 와 동일한 ver: 지문식의 행별 집계 (누락 {len(c06_bad)})")
    # C-07: v4 신규 컬럼은 전부 읽기 전용 SELECT 문 안 (W-01 전체 검사 유지) + Q-SNAP-01 단일 SELECT
    rec("C-07-v4-readonly", len(B.extract_sql_statements(blocks["Q-SNAP-01"])) == 1
        and "txn_backend_pid" not in strip_comments(blocks["Q-SNAP-01"]).replace(
            "(SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid())", ""),
        "Q-SNAP-01 단일 SELECT · v4 컬럼 읽기 전용")

    passed = sum(1 for r in results if r["pass"])
    failed = [r for r in results if not r["pass"]]
    summary = {
        "schema": "d03-p2r1c-sql-contract-validation-v4",
        "validatedFile": str(V2_SQL),
        "checks": len(results),
        "passed": passed,
        "failed": len(failed),
        "allPassed": len(failed) == 0,
        "pageLoopQueryCount": len(B.ALL_PAGE_LOOP_IDS),
        "totalQueryBlocks": len(blocks),
        "totalStatements": len(all_stmts),
        "baselineV2Checks": 242,
        "v3AddedChecks": 8,
        "v4AddedChecks": len(results) - 250,
    }
    print(json.dumps(summary, ensure_ascii=False))
    for r in failed:
        print("FAIL", r["checkId"], r["detail"])
    out_path = HERE / "sql-contract-validation-v4.json"
    out_path.write_text(json.dumps({"summary": summary, "results": results}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
