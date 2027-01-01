#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
D-03 P1-B | sql_contract_validator.py
readonly-query-plan-v2.sql 의 공통 페이지 계약(EXT-P0B-01~05) 정적 검증기.

운영 DB 접속 0건. 텍스트 구조 검증만 수행한다.
종료코드 0 = 전 항목 통과, 1 = 실패(항목별 출력).
결과는 stdout(JSON 한 줄 요약 + 상세)로 출력한다.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
V2_SQL = HERE / "readonly-query-plan-v2.sql"
V1_SQL = Path("/workspace/downloads/d03-p0b-pollution-design-20261228/readonly-query-plan.sql")
INVENTORY = HERE / "query-inventory-v2.json"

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
    head = v2[:4000]
    rec("H-01", "NOT EXECUTED" in head and "PLAN ONLY" in head, "헤더에 NOT EXECUTED / PLAN ONLY 명시")
    rec("H-02", "교정 대상: EXT-P0B-01" in head and "EXT-P0B-05" in head, "EXT-P0B-01~05 교정 대상 명시")
    rec("H-03", "d03-p0b-page-contract-v2" in head, "계약 버전 명시")

    # Q-01 블록 집합
    expected = set(
        ["Q00", "Q01", "Q01b", "Q02", "Q03", "Q04", "Q06",
         "Q-CHANGE-01", "Q-CHANGE-01-FALLBACK", "Q-RECON-01", "Q-RECON-02", "Q-RECON-04",
         "Q-K09-03", "Q-K09-04", "Q-X01", "Q-X02", "Q-X03", "Q-X04"]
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

    passed = sum(1 for r in results if r["pass"])
    failed = [r for r in results if not r["pass"]]
    summary = {
        "schema": "d03-p1b-sql-contract-validation-v2",
        "validatedFile": str(V2_SQL),
        "checks": len(results),
        "passed": passed,
        "failed": len(failed),
        "allPassed": len(failed) == 0,
        "pageLoopQueryCount": len(B.ALL_PAGE_LOOP_IDS),
        "totalQueryBlocks": len(blocks),
        "totalStatements": len(all_stmts),
    }
    print(json.dumps(summary, ensure_ascii=False))
    for r in failed:
        print("FAIL", r["checkId"], r["detail"])
    out_path = HERE / "sql-contract-validation-v2.json"
    out_path.write_text(json.dumps({"summary": summary, "results": results}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
