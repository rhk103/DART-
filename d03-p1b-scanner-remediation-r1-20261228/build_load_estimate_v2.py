#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
D-03 P1-B | build_load_estimate_v2.py
EXT-P0B-02 교정: 실제 실행 단위(페이지형 SQL 수 × 실제 페이지 스텝 + 사전점검 + 상세조회 +
변경감지·대조 + 재시도·재분할) 기준 조사 부하 재산정 → load-estimate-v2.json.

입력: query-inventory-v2.json (readonly-query-plan-v2.sql 에서 생성된 실제 쿼리 인벤토리)
운영 DB 접속 0건. 모든 수치는 공개 문서 기준 행 수 + 산식이며, 실행 전 Q04/Q-RECON-01 실측으로 확정한다.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
INV = HERE / "query-inventory-v2.json"
OUT = HERE / "load-estimate-v2.json"

# ---- 입력 가정(문서 근거) ----
BASELINE_ROWS = 17401            # 2026-12-23 21:51 KST 공개 실측(memory: structural-remediation-12-23.md)
SENSITIVITY_ROWS = 20000         # 증가 민감도 상단(임의 가정 — 실행 전 Q04 실측으로 대체)
PAGE_SIZE = 2000
FINDING_CAP = 5000
RETRY_PAGE_SIZES = [500, 100]
SINGLE_SOURCE_CAP = 50000
CANDIDATE_BATCH = 500            # Q-X01~03 후보 접수번호 배치 상한
CANDIDATE_SCENARIOS = [0, 500, 2000, 5000, 10000]
MAX_TIMEOUT_EVENTS = 10
MAX_RESPLIT_EVENTS = 20
MAX_TOTAL_STATEMENTS = 2500
MAX_WALL_SECONDS = 1800
PER_STMT_SEC_P50 = 0.05          # 가정: PK range scan + 페이지 내 JSONB 평가(17,401행 규모)
PER_STMT_SEC_P95 = 0.30
FULL_SCAN_SEC = 1.5              # 가정: 17,401행 count/change/recon 1회 스캔
STATEMENT_TIMEOUT_SEC = 30
AVG_ROW_EXTRACTED_BYTES = 8 * 1024   # 가정: extracted 평균 8KB (미실측 — 명시)


def main():
    inv = json.loads(INV.read_text(encoding="utf-8"))
    queries = inv["queries"]
    by_kind = {}
    for q in queries:
        k = q["kind"]
        by_kind.setdefault(k, {"queries": 0, "statements": 0, "ids": []})
        by_kind[k]["queries"] += 1
        by_kind[k]["statements"] += q["statements"]
        by_kind[k]["ids"].append(q["queryId"])

    page_loop_ids = inv["pageLoopQueryIds"]
    n_page_q = inv["pageLoopQueryCount"]                  # 46
    n_page_q_rule = n_page_q - 2                          # 44 규칙(K01~K09) + 2 census

    # ---- 사전 점검 실행 문장 ----
    preflight_ids = [q["queryId"] for q in queries if q["kind"] == "preflight"]
    preflight_statements = by_kind["preflight"]["statements"]   # Q06 = 2 statements
    # Q04 max_id/count 1회 풀스캔
    preflight_full_scans = 1

    # ---- 상세/후보 한정 실행 ----
    detail_ids = by_kind.get("detail_capped", {"ids": []})["ids"]
    candidate_scoped_ids = ["Q-X01", "Q-X02", "Q-X03"]           # 배치당 4 statements (Q-X03=2)
    candidate_scoped_stmt_per_batch = 4
    detail_oneshot_ids = ["Q-K09-03", "Q-K09-04"]                 # 스캔당 1회씩 = 2
    detail_oneshot_statements = 2
    control_sample_statements = 1                                 # Q-X04 단건 표본
    change_check_statements = 1                                   # Q-CHANGE-01 (fallback 은 조건부 0)
    recon_statements_normal = 2                                   # Q-RECON-01 + Q-RECON-02 (Q-RECON-04 는 조건부)

    def page_steps(rows: int) -> int:
        return math.ceil(rows / PAGE_SIZE) + 1                    # 데이터 페이지 + 터미널 빈 스텝 1

    def build_scenario(rows: int, candidates: int):
        steps = page_steps(rows)
        page_loop_stmts = n_page_q * steps
        batches = math.ceil(candidates / CANDIDATE_BATCH) if candidates > 0 else 0
        candidate_stmts = batches * candidate_scoped_stmt_per_batch
        total = (preflight_statements + page_loop_stmts + change_check_statements
                 + recon_statements_normal + detail_oneshot_statements
                 + control_sample_statements + candidate_stmts)
        # 행 읽기량(근사): 페이지형 각 쿼리가 데이터 페이지에서 원본 행을 읽는다(터미널 스텝 0행).
        data_steps = steps - 1
        page_loop_row_reads = n_page_q * rows
        full_scan_rows = rows * (preflight_full_scans + 1 + 1)    # Q04 + Q-CHANGE-01 + Q-RECON-01
        raw_doc_lookups = 2 * rows                                 # Q-K09-01/02 LATERAL raw index
        total_row_reads = page_loop_row_reads + full_scan_rows + raw_doc_lookups
        est_sec_low = total * PER_STMT_SEC_P50 + (preflight_full_scans + 2) * FULL_SCAN_SEC
        est_sec_high = total * PER_STMT_SEC_P95 + (preflight_full_scans + 2) * FULL_SCAN_SEC * 2
        return {
            "rows": rows,
            "pageSize": PAGE_SIZE,
            "dataPageSteps": data_steps,
            "terminalPageSteps": 1,
            "pageSteps": steps,
            "pageLoopQueries": n_page_q,
            "pageLoopStatements": page_loop_stmts,
            "preflightStatements": preflight_statements,
            "changeCheckStatements": change_check_statements,
            "reconStatements": recon_statements_normal,
            "detailOneShotStatements": detail_oneshot_statements,
            "controlSampleStatements": control_sample_statements,
            "candidateCount": candidates,
            "candidateBatches": batches,
            "candidateScopedStatements": candidate_stmts,
            "totalStatements": total,
            "rowsRead": {
                "pageLoopRowReads": page_loop_row_reads,
                "fullScanRowReads": full_scan_rows,
                "rawDocumentIndexLookups": raw_doc_lookups,
                "totalRowReads": total_row_reads,
                "approxExtractedBytesTouched": total_row_reads * AVG_ROW_EXTRACTED_BYTES,
            },
            "estimatedWallSeconds": {"low": round(est_sec_low, 1), "high": round(est_sec_high, 1)},
            "withinAbortCap": total <= MAX_TOTAL_STATEMENTS and est_sec_high <= MAX_WALL_SECONDS,
        }

    base = build_scenario(BASELINE_ROWS, 0)
    scenarios = [build_scenario(BASELINE_ROWS, c) for c in CANDIDATE_SCENARIOS]
    sensitivity = build_scenario(SENSITIVITY_ROWS, 5000)

    # ---- 재시도·재분할 예산 (worst-case 공식) ----
    per_failed_timeout_event = {
        "discardedAttemptMax": n_page_q,            # 페이지 스텝 시도(폐기)
        "retryAttemptMax2": 2 * n_page_q,           # page_size 500 → 100 (2회)
        "extraFollowUpPageStep": n_page_q,          # 축소 페이지가 덮은 만큼 다음 스텝 보충(최대 1스텝)
        "maxStatementsPerTimeoutEvent": 4 * n_page_q,
    }
    resplit_levels = 0
    ps = PAGE_SIZE
    while ps > 1:
        ps //= 2
        resplit_levels += 1
    per_resplit_event = {
        "maxHalvings": resplit_levels,              # 2000 → 1000 → … → 1 (11회)
        "statementsPerDiscardedLevel": n_page_q,
        "maxDiscardedStatements": resplit_levels * n_page_q,
        "extraPageStepsAfterSplit": resplit_levels,
        "maxExtraFollowUpStatements": resplit_levels * n_page_q,
        "maxStatementsPerResplitEvent": 2 * resplit_levels * n_page_q,
        "singleSourceElevation": {
            "findingCap": SINGLE_SOURCE_CAP,
            "statements": 1,
            "note": "page_size=1 에서도 초과한 쿼리만 승격 상한으로 1회 재실행; 그래도 초과면 SINGLE_SOURCE_OVER_CAP 중단",
        },
    }
    budget = {
        "abortThresholds": {
            "maxTimeoutEvents": MAX_TIMEOUT_EVENTS,
            "maxResplitEvents": MAX_RESPLIT_EVENTS,
            "maxTotalStatements": MAX_TOTAL_STATEMENTS,
            "maxWallClockSeconds": MAX_WALL_SECONDS,
            "statementTimeoutSeconds": STATEMENT_TIMEOUT_SEC,
        },
        "perTimeoutEvent": per_failed_timeout_event,
        "perResplitEvent": per_resplit_event,
        "timeoutEventsAtAbort": {
            "extraStatements": MAX_TIMEOUT_EVENTS * per_failed_timeout_event["maxStatementsPerTimeoutEvent"],
            "worstWallSecondsIfAllRetriesTimeout": MAX_TIMEOUT_EVENTS * 2 * STATEMENT_TIMEOUT_SEC,
        },
        "resplitEventsAtAbort": {
            "extraStatementsWorst": MAX_RESPLIT_EVENTS * per_resplit_event["maxStatementsPerResplitEvent"],
            "note": "예산 상한(2500 문장) 도달 시 조기 중단 — 상한은 총 문장 수로 강제",
        },
        "expectedZeroRetryScenario": {"timeoutEvents": 0, "resplitEvents": 0,
                                       "singleSourceEvents": 0, "statements": base["totalStatements"]},
    }

    # ---- v1 대비 ----
    v1_claim = {"pagesAssumed": 9, "typesAssumed": 9, "pageStatementsClaim": 81}
    v1_actual_page_type_queries = 46   # v1 Q05 + Q-K* 44 + (Q-X04 제외) ; v1 도 페이지형 46
    v1_actual_page_statements_terminal = v1_actual_page_type_queries * page_steps(BASELINE_ROWS)
    comparison = {
        "v1DesignClaim": v1_claim,
        "v1ActualIfSameInventory": {
            "pageTypeStatements": v1_actual_page_type_queries,
            "pageStepsPerQuery": page_steps(BASELINE_ROWS),
            "pageLoopStatements": v1_actual_page_statements_terminal,
            "note": "v1 도 페이지형 SQL 이 46개였으므로 '9유형×9페이지=81' 은 5.68배 과소",
        },
        "v2PageLoopStatements": base["pageLoopStatements"],
        "v2TotalStatementsBase": base["totalStatements"],
        "ratioVsV1Claim": round(base["pageLoopStatements"] / v1_claim["pageStatementsClaim"], 2),
    }

    output = {
        "schema": "d03-p1b-load-estimate-v2",
        "generatedAt": "2026-12-28 KST",
        "approvalBasis": "DART 외부 독립 기술감사 v8.29 §3 EXT-P0B-02 · §11 [2]",
        "boundary": {
            "operatingDbAccess": "NONE (계획 수치만; 운영 DB 접속·조회·실행 0건)",
            "notExecuted": True,
            "note": "모든 수치는 공개 실측 행수(17,401)와 설계 산식이다. 실행 전 Q04(정확 행수)·Q-RECON-01(대조) 실측으로 확정·중단 판정한다.",
        },
        "inputs": {
            "baselineRows": BASELINE_ROWS,
            "baselineRowsSource": "2026-12-23 21:51 KST 공개 실측(memory: structural-remediation-12-23.md · P0-2)",
            "sensitivityRows": SENSITIVITY_ROWS,
            "pageSize": PAGE_SIZE,
            "findingCap": FINDING_CAP,
            "retryPageSizes": RETRY_PAGE_SIZES,
            "singleSourceFindingCap": SINGLE_SOURCE_CAP,
            "candidateBatchCap": CANDIDATE_BATCH,
            "statementTimeoutSeconds": STATEMENT_TIMEOUT_SEC,
            "assumptions": {
                "perStatementSeconds": {"p50": PER_STMT_SEC_P50, "p95": PER_STMT_SEC_P95},
                "fullTableScanSeconds": FULL_SCAN_SEC,
                "avgRowExtractedBytes": AVG_ROW_EXTRACTED_BYTES,
                "flag": "ASSUMPTION — 실측 아님(운영 DB 비접속). 실행 시 실측으로 대체",
            },
        },
        "queryInventory": {
            "source": str(INV),
            "totalQueryBlocks": len(queries),
            "totalStatements": by_kind and sum(v["statements"] for v in by_kind.values()),
            "byKind": {k: {"queries": v["queries"], "statements": v["statements"], "ids": v["ids"]}
                       for k, v in by_kind.items()},
            "pageLoopQueryCount": n_page_q,
            "pageLoopRuleQueryCount": n_page_q_rule,
            "pageLoopCensusQueryCount": 2,
            "pageLoopIds": page_loop_ids,
            "pageQueryExecutionUnits": [
                {"queryId": qid, "executionsPerFullPass": page_steps(BASELINE_ROWS),
                 "role": "census" if qid.startswith("Q-K00") else "rule"}
                for qid in page_loop_ids
            ],
        },
        "executionUnitModel": {
            "formula": (
                "total_statements = preflight(8) + pageLoopQueries(46) × pageSteps(ceil(rows/pageSize)+1) "
                "+ changeCheck(1) + recon(2) + detailOneShot(2) + controlSample(1) "
                "+ ceil(candidates/500) × candidateScoped(4) + retries/resplits"
            ),
            "preflightStatements": preflight_statements,
            "preflightQueryIds": preflight_ids,
            "pageLoopStatementsBaseline": base["pageLoopStatements"],
            "pageStepsBaseline": base["pageSteps"],
            "changeCheckStatements": change_check_statements,
            "reconStatements": recon_statements_normal,
            "detailOneShotStatements": detail_oneshot_statements,
            "detailOneShotIds": detail_oneshot_ids,
            "candidateScopedIds": candidate_scoped_ids,
            "candidateScopedStatementsPerBatch": candidate_scoped_stmt_per_batch,
            "controlSampleStatements": control_sample_statements,
            "conditionalZeroNormal": ["Q-CHANGE-01-FALLBACK", "Q-RECON-04"],
        },
        "baselineScenario": base,
        "candidateCountScenarios": scenarios,
        "rowGrowthSensitivity": sensitivity,
        "retryAndResplitBudget": budget,
        "v1Comparison": comparison,
        "stopCriteria": {
            "preflight": [
                "Q04 total_rows·scan_universe_rows 가 17,401 과 10배 이상/절반 이하 차이 → 중단·보고",
                "Q01/Q01b 필수 컬럼 누락(extracted_updated_at 포함) → 페이지 루프 실행 금지·중단",
            ],
            "runtime": [
                f"단일 문장 statement_timeout {STATEMENT_TIMEOUT_SEC}s",
                f"타임아웃 이벤트 > {MAX_TIMEOUT_EVENTS} → 중단",
                f"재분할 이벤트 > {MAX_RESPLIT_EVENTS} → 중단",
                f"누적 실행 문장 > {MAX_TOTAL_STATEMENTS} → 중단",
                f"누적 경과 > {MAX_WALL_SECONDS}s → 중단",
                "PAGE_META_MISMATCH / INVALID_SCAN_CURSOR / SINGLE_SOURCE_OVER_CAP / TRUNCATION_CONTRACT_VIOLATION → 즉시 중단",
                "RECONCILIATION_MISMATCH → COMPLETE 금지·중단 보고",
                "POINT_IN_TIME_UNVERIFIED / RESIDUAL_DRIFT → COMPLETE 금지·보고",
            ],
        },
        "outputVolume": {
            "findingCapPerPagePerQuery": FINDING_CAP,
            "theoreticalMaxFindings": base["pageSteps"] * n_page_q * FINDING_CAP,
            "practicalNote": "후보는 상한+1 절단 시 재분할로 전건 보존된다. 보고는 유형별 finding 목록 + 고유 접수번호 집합 분리(합산 금지).",
            "jsonlRowBytesEstimate": "300~800 bytes/finding (요약 컬럼만, extracted 전체 반환 금지)",
        },
    }
    OUT.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "wrote": str(OUT),
        "baselineStatements": base["totalStatements"],
        "pageLoopStatements": base["pageLoopStatements"],
        "pageSteps": base["pageSteps"],
        "pageLoopQueries": n_page_q,
        "scenarios": [(s["candidateCount"], s["totalStatements"]) for s in scenarios],
        "sensitivityRows20000Statements": sensitivity["totalStatements"],
        "ratioVsV1Claim": comparison["ratioVsV1Claim"],
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
