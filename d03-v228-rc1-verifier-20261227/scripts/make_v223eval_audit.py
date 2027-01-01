#!/usr/bin/env python3
"""
EXT-V228-10 — v223eval 176건 중 미분류 1건 규명 + 상태 보존식 검증.

읽기 전용 입력(무수정):
  - /workspace/downloads/d03-v228-impl-20261227/results/v223eval-v228.json
  - /workspace/downloads/d03-v228-impl-20261227/results/v223eval-v228.log
  - /workspace/downloads/dart-main-d03-v223-impl-20261226/tests/v223-enhanced-eval/run-v223.mjs
  - /workspace/downloads/dart-main-d03-v223-impl-20261226/tests/v223-enhanced-eval/expected-ids.v223.json
  - (참고 비교) /workspace/downloads/d03-v227-impl-20261227/results/v223eval-v227.json

출력: /workspace/downloads/d03-v228-rc1-verifier-20261227/v223eval-adv222-audit.json
"""
import json
import hashlib
import collections
from pathlib import Path

ROOT = Path("/workspace/downloads/d03-v228-rc1-verifier-20261227")
V228_RES = Path("/workspace/downloads/d03-v228-impl-20261227/results")
V227_RES = Path("/workspace/downloads/d03-v227-impl-20261227/results")
RUNNER_DIR = Path("/workspace/downloads/dart-main-d03-v223-impl-20261226/tests/v223-enhanced-eval")
OUT = ROOT / "v223eval-adv222-audit.json"

JSON_PATH = V228_RES / "v223eval-v228.json"
LOG_PATH = V228_RES / "v223eval-v228.log"
RUNNER_PATH = RUNNER_DIR / "run-v223.mjs"
EXPECTED_PATH = RUNNER_DIR / "expected-ids.v223.json"
V227_JSON = V227_RES / "v223eval-v227.json"


def sha_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def file_meta(p: Path) -> dict:
    b = p.read_bytes()
    return {"path": str(p), "sha256": hashlib.sha256(b).hexdigest(), "bytes": len(b)}


def main() -> None:
    data = json.loads(JSON_PATH.read_text(encoding="utf-8"))
    log_lines = LOG_PATH.read_text(encoding="utf-8").splitlines()
    log_summary = json.loads(log_lines[0])
    log_fail_lines = [l for l in log_lines[1:] if l.strip()]
    expected = json.loads(EXPECTED_PATH.read_text(encoding="utf-8"))
    runner_src = RUNNER_PATH.read_text(encoding="utf-8")
    v227 = json.loads(V227_JSON.read_text(encoding="utf-8")) if V227_JSON.exists() else None

    suites = data["suites"]
    suite_names = ["v223", "enhanced222", "adv222", "legacy38"]

    # ── 1. 기대 ID 매니페스트 대조 (전수) ────────────────────────────────
    expected_total = sum(len(expected[s]) for s in suite_names)
    observed_ids = []
    per_suite = {}
    totals = collections.Counter()
    duplicates = []
    unknown_ids = []
    missing_from_results = []
    manifest_mismatch = {}

    for s in suite_names:
        results = suites[s]["results"]
        ids = [r["id"] for r in results]
        observed_ids.extend(ids)
        cnt = collections.Counter(r["status"] for r in results)
        deferred = [r for r in results if r["status"] == "fail" and r.get("deferred")]
        counted_fail = [r for r in results if r["status"] == "fail" and not r.get("deferred")]
        dup_here = sorted([k for k, v in collections.Counter(ids).items() if v > 1])
        duplicates.extend([{"suite": s, "id": i} for i in dup_here])
        exp_set = set(expected[s])
        unk = [i for i in ids if i not in exp_set]
        missing = [i for i in expected[s] if i not in set(ids)]
        unknown_ids.extend([{"suite": s, "id": i} for i in unk])
        missing_from_results.extend([{"suite": s, "id": i} for i in missing])
        manifest_mismatch[s] = {"sameSet": exp_set == set(ids) and len(ids) == len(expected[s]),
                                "sameOrder": ids == expected[s],
                                "expected": len(expected[s]), "observed": len(ids)}
        per_suite[s] = {
            "total": suites[s]["total"],
            "resultsCount": len(results),
            "pass": suites[s]["pass"],
            "fail": suites[s]["fail"],
            "invalid": suites[s]["invalid"],
            "observation": suites[s]["observation"],
            "deferredFail": len(deferred),
            "deferredFailIds": [r["id"] for r in deferred],
            "resultsStatusCounts": dict(cnt),
            "countedFailIds": [r["id"] for r in counted_fail],
            "sumOfReportedBuckets": suites[s]["pass"] + suites[s]["fail"] + suites[s]["invalid"] + suites[s]["observation"],
            "sumIncludingDeferred": suites[s]["pass"] + suites[s]["fail"] + suites[s]["invalid"] + suites[s]["observation"] + len(deferred),
            "preservationHolds": (suites[s]["pass"] + suites[s]["fail"] + suites[s]["invalid"] + suites[s]["observation"] + len(deferred)) == suites[s]["total"] == len(results),
            "idsMatchManifest": exp_set == set(ids),
            "duplicateIds": dup_here,
            "deferredFailsList": suites[s].get("deferredFails", []),
            "invalidReasons": suites[s].get("invalidReasons", []),
        }
        totals.update({"total": suites[s]["total"], "results": len(results), "pass": suites[s]["pass"],
                       "fail": suites[s]["fail"], "invalid": suites[s]["invalid"],
                       "observation": suites[s]["observation"], "deferredFail": len(deferred)})

    all_ids_unique = len(observed_ids) == len(set(observed_ids))

    # ── 2. adv222 41건 ID별 전수 대조 ──────────────────────────────────
    adv_results = suites["adv222"]["results"]
    adv_ids = [r["id"] for r in adv_results]
    adv_by_result = []
    for idx, r in enumerate(adv_results):
        is_deferred = r["status"] == "fail" and bool(r.get("deferred"))
        adv_by_result.append({
            "seq": idx + 1,
            "id": r["id"],
            "area": r.get("area"),
            "kind": r.get("kind"),
            "rawStatus": r["status"],
            "countedAs": ("DEFERRED_FAIL" if is_deferred else r["status"].upper()),
            "deferredFail": bool(is_deferred or r.get("deferredFail")),
            "effectiveAssertions": r.get("effectiveAssertions"),
            "checks": r.get("checks"),
            "fails": r.get("fails", []),
            "deferred": r.get("deferred"),
            "inExpectedManifest": r["id"] in set(expected["adv222"]),
        })
    # expected manifest 항목별 결과 유무 (전수)
    adv_manifest_check = []
    result_by_id = {r["id"]: r for r in adv_results}
    for idx, eid in enumerate(expected["adv222"]):
        r = result_by_id.get(eid)
        adv_manifest_check.append({
            "seq": idx + 1,
            "id": eid,
            "presentInResults": r is not None,
            "rawStatus": r["status"] if r else None,
            "countedAs": ("DEFERRED_FAIL" if (r and r["status"] == "fail" and r.get("deferred")) else (r["status"].upper() if r else "MISSING")),
        })
    adv_status_counts = collections.Counter(x["countedAs"] for x in adv_by_result)
    # adv222 의 미집계 항목
    adv_deferred = [r for r in adv_results if r["status"] == "fail" and r.get("deferred")]
    missing_item = None
    if len(adv_deferred) == 1:
        r = adv_deferred[0]
        raw_index = adv_ids.index(r["id"])
        missing_item = {
            "id": r["id"],
            "suite": "adv222",
            "seqInSuite": raw_index + 1,
            "area": r.get("area"),
            "kind": r.get("kind"),
            "goal": r.get("goal"),
            "rawStatusInResults": r["status"],
            "deferred": True,
            "deferredFail": True,
            "effectiveStatus": "DEFERRED_FAIL",
            "deferredReason": r.get("deferred"),
            "fails": r.get("fails", []),
            "checks": r.get("checks"),
            "effectiveAssertions": r.get("effectiveAssertions"),
            "presentIn": [
                "suites.adv222.results[%d] (status=\"fail\", deferred=\"…\", deferredFail=true)" % raw_index,
                "suites.adv222.deferredFails[0]",
            ],
            "recordedInLog": False,
            "recordedInTopLevelSummary": False,
            "countedInPassFailObservation": False,
            "isProductDefect": False,
            "isAggregationPresentationGap": True,
            "explanation": (
                "제품 결함이 아니라 집계 표기 누락이다. run-v223.mjs 는 `deferred` 로 명시 선언된 FAIL 을 "
                "countedFails(fail 집계)와 분리해 deferredFails/deferredFail 목록에만 남긴다(L135-137). "
                "그러나 요약 JSON 콘솔 줄(L170·L177)과 suites 요약(L179)은 total·pass·fail·invalid·observation 만 "
                "출력하고 deferredFail 수를 출력하지 않는다. 그래서 176 ≠ 167+3+0+5(=175)로 보이며, "
                "차이 1건이 정확히 이 DEFERRED_FAIL(IND222-41)이다. 항목 자체는 results[] 에 status=fail·"
                "deferredFail=true 로 보존되어 있고 adv222 deferredFails[] 에도 기록되어 있다(실종 아님)."
            ),
        }

    # ── 3. 로그 요약 줄과 JSON 대조 ─────────────────────────────────────
    log_bucket_sum = (log_summary.get("pass", 0) + log_summary.get("fail", 0)
                      + log_summary.get("invalid", 0) + log_summary.get("observation", 0))
    log_suite_sum = sum(v.get("pass", 0) + v.get("fail", 0) + v.get("invalid", 0) + v.get("observation", 0)
                        for v in log_summary.get("suites", {}).values())

    # ── 4. 런너 원인 코드 위치 확인 ────────────────────────────────────
    runner_lines = runner_src.splitlines()
    def line_no(substr: str) -> int:
        for i, l in enumerate(runner_lines, 1):
            if substr in l:
                return i
        return -1

    cause = {
        "runnerPath": str(RUNNER_PATH),
        "runnerSha256": sha_file(RUNNER_PATH),
        "lineDeferredFilter": line_no("const deferredFails = results.filter"),
        "lineCountedFails": line_no("const countedFails = results.filter"),
        "lineSuiteFailField": line_no("fail: countedFails.length"),
        "lineConsoleSummary": line_no("console.log(JSON.stringify({"),
        "lineSuiteSummaryOut": line_no("suites: Object.fromEntries"),
        "snippet": [
            "L%d: %s" % (line_no("const deferredFails = results.filter"), "const deferredFails = results.filter((r) => r.status === \"fail\" && r.deferred);"),
            "L%d: %s" % (line_no("const countedFails = results.filter"), "const countedFails = results.filter((r) => r.status === \"fail\" && !r.deferred);"),
            "L%d: fail: countedFails.length ← deferred FAIL 제외" % line_no("fail: countedFails.length"),
            "L%d: console.log({ total, pass, fail, invalid, observation, ... }) ← deferredFail 부재" % line_no("console.log(JSON.stringify({"),
            "L%d: suites: { total, pass, fail, invalid, observation } ← deferredFail 부재" % line_no("suites: Object.fromEntries"),
        ],
        "note": "러너는 deferredFails 를 suites[s].deferredFails 에 보존하지만, 최상위/로그 요약의 명시 지위 버킷으로 세지 않는다.",
    }

    # ── 5. 상태 보존식 ────────────────────────────────────────────────
    explicit_positions = {
        "PASS": totals["pass"],
        "FAIL": totals["fail"],
        "INVALID": totals["invalid"],
        "HELD": 0,
        "OBSERVATION": totals["observation"],
        "SKIPPED": 0,
        "DEFERRED_FAIL": totals["deferredFail"],
        "OTHER_EXPLICIT": 0,
    }
    preservation_sum = sum(explicit_positions.values())
    preservation = {
        "rule": "전체 등록 건수 = PASS + FAIL + INVALID + HELD + OBSERVATION + SKIPPED + 기타 명시적 지위(DEFERRED_FAIL), 중복 0",
        "totalRegistered": totals["total"],
        "explicitPositions": explicit_positions,
        "sum": preservation_sum,
        "holds": preservation_sum == totals["total"] == totals["results"] == expected_total,
        "duplicateCount": len(duplicates),
        "allIdsUnique": all_ids_unique,
        "expectedManifestTotal": expected_total,
        "observedResultsTotal": totals["results"],
        "printedSummarySum": log_bucket_sum,
        "printedSummaryGap": totals["total"] - log_bucket_sum,
        "gapExplanation": "printed summary(pass+fail+invalid+observation) 합 175 vs total 176 — 차이 1 = DEFERRED_FAIL(IND222-41). deferredFail 을 명시 버킷으로 더하면 176 으로 보존식이 성립한다.",
    }

    # ── 6. v227 비교 (동일 현상이 v227 에도 있었는지) ────────────────────
    v227_compare = None
    if v227:
        v227_adv_def = v227["suites"]["adv222"].get("deferredFails", [])
        v227_compare = {
            "path": str(V227_JSON),
            "sha256": sha_file(V227_JSON),
            "total": v227["total"], "pass": v227["pass"], "fail": v227["fail"],
            "invalid": v227["invalid"], "observation": v227["observation"],
            "printedSum": v227["pass"] + v227["fail"] + v227["invalid"] + v227["observation"],
            "adv222DeferredFails": v227_adv_def,
            "sameAsV228": (v227["total"] == data["total"] and v227["pass"] == data["pass"] and v227["fail"] == data["fail"]
                           and v227["observation"] == data["observation"]
                           and [d["id"] for d in v227_adv_def] == [d["id"] for d in suites["adv222"].get("deferredFails", [])]),
            "note": "v227 에서도 동일하게 175 합·IND222-41 deferred — v228 신규 회귀가 아닌 기존 집계 표기 특성.",
        }

    checks = [
        {"id": "V10-01", "desc": "기대 ID 매니페스트 176건 = results 176건 (중복 0)", "pass": expected_total == 176 and totals["results"] == 176 and all_ids_unique and len(duplicates) == 0},
        {"id": "V10-02", "desc": "스위트별 ID 집합 = 매니페스트 집합 (v223/enhanced222/adv222/legacy38)", "pass": all(manifest_mismatch[s]["sameSet"] for s in suite_names)},
        {"id": "V10-03", "desc": "adv222 41건 전수(results 41, unique 41, manifest 41 일치)", "pass": len(adv_results) == 41 and len(set(adv_ids)) == 41 and set(adv_ids) == set(expected["adv222"])},
        {"id": "V10-04", "desc": "미분류 1건 = IND222-41 (deferredFail, adv222)", "pass": missing_item is not None and missing_item["id"] == "IND222-41" and missing_item["suite"] == "adv222"},
        {"id": "V10-05", "desc": "상태 보존식 성립: 176 = 167P + 3F + 0I + 5obs + 1 DEFERRED_FAIL + 0", "pass": preservation["holds"]},
        {"id": "V10-06", "desc": "중복 계산 0 (모든 status 버킷 합 = 전체, ID 중복 0)", "pass": len(duplicates) == 0 and preservation_sum == 176},
        {"id": "V10-07", "desc": "로그 요약 줄 합 175, JSON total 176 — 차이 1 의 원인 = deferredFail 미출력", "pass": log_bucket_sum == 175 and log_summary["total"] == 176 and totals["deferredFail"] == 1},
        {"id": "V10-08", "desc": "제품 결함 아님: IND222-41 은 v2.2.3 범위 밖 L4 공개 계약 지연 항목", "pass": "v2.2.3 범위 밖" in (missing_item or {}).get("deferredReason", "")},
    ]

    out = {
        "schema": "d03-v228rc1-v223eval-adv222-audit-v1",
        "generatedAt": "2026-12-27T20:30:00+09:00",
        "task": "EXT-V228-10 — v223eval 176건 중 1건 미분류 규명(adv222 41건 ID별 전수 대조) + 상태 집계 보존식 검증",
        "sourceAudit": "D-03 외부 독립 기술감사 v8.23 §14 · §20 [8]",
        "inputs": {
            "v228ResultsJson": file_meta(JSON_PATH),
            "v228ResultsLog": file_meta(LOG_PATH),
            "runner": file_meta(RUNNER_PATH),
            "expectedIdsManifest": {**file_meta(EXPECTED_PATH), "total": expected_total, "perSuite": {s: len(expected[s]) for s in suite_names}},
        },
        "logSummaryLine": log_summary,
        "logFailLines": log_fail_lines,
        "jsonTopLevel": {k: data[k] for k in ["label", "distSha256", "exitCode", "verdict", "executionOk", "validationOk", "allPass", "total", "pass", "fail", "invalid", "observation", "kindBreakdown"]},
        "observed": {
            "total": 176,
            "pass": totals["pass"],
            "fail": totals["fail"],
            "invalid": totals["invalid"],
            "observation": totals["observation"],
            "deferredFail": totals["deferredFail"],
            "printedSummarySum": log_bucket_sum,
            "printedSuiteSum": log_suite_sum,
            "missingFromPrintedSummary": 176 - log_bucket_sum,
        },
        "perSuite": per_suite,
        "manifestIdComparison": manifest_mismatch,
        "adv222": {
            "total": 41,
            "expectedManifestCount": len(expected["adv222"]),
            "resultsCount": len(adv_results),
            "uniqueIdCount": len(set(adv_ids)),
            "statusCountsByEffective": dict(adv_status_counts),
            "byResult": adv_by_result,
            "manifestOrderReconciliation": adv_manifest_check,
            "note": "adv222 41건 전수 — 40 PASS + 1 DEFERRED_FAIL(IND222-41). 미분류·실종·중복 0.",
        },
        "missingItem": missing_item,
        "rootCause": cause,
        "statusPreservation": preservation,
        "v227Comparison": v227_compare,
        "checks": checks,
        "checksSummary": {"total": len(checks), "pass": sum(1 for c in checks if c["pass"]), "fail": sum(1 for c in checks if not c["pass"])},
        "findings": [
            "176건 = PASS 167 + FAIL 3 + INVALID 0 + OBSERVATION 5 + DEFERRED_FAIL 1(IND222-41) + 기타 0 — 중복 0, 실종 0. ID 집합은 기대 매니페스트 176건과 4개 스위트 모두 완전 일치.",
            "누락 1건의 정체: adv222 41번째(seq 41) IND222-41 — area K4-consistency, kind positive, raw status fail + deferred=true(그리고 deferredFail=true). 사유: 'L4 공개 계약 — 미적용 합병보정 행이 공개 mergerAdjustment.rows 에 남는다. 공개 필드 의미 변경은 별도 승인 후보(v2.2.3 범위 밖)'.",
            "원인: run-v223.mjs L135-137 이 deferred 선언 FAIL 을 countedFails(fail)에서 분리해 deferredFails[] 에만 보존하고, L170·L177·L179 요약/로그가 deferredFail 버킷을 출력하지 않아 167+3+0+5=175 와 total 176 이 벌어졌다. 제품 결함·수집 오류·ID 중복이 아니다.",
            "v227 결과(v223eval-v227.json)에도 동일하게 175 합·IND222-41 deferred — v228 신규 회귀 아님(기존 집계 표기 특성).",
            "보존식은 DEFERRED_FAIL 을 명시 지위로 세면 성립: 176 = 167 + 3 + 0 + 0 + 5 + 0 + 1(DEFERRED_FAIL) + 0.",
        ],
        "recommendations": [
            "요약 JSON 최상위와 로그 요약 줄·suites 요약에 `deferredFail` 수(및 deferredFailIds)를 명시 필드로 출력한다(상태 보존식: total = pass + fail + invalid + observation + deferredFail + 기타 명시 지위).",
            "평가기 집계 테스트에 보존식 단언(합 == total, 중복 0, deferred 포함)을 추가한다 — run-v223.mjs 는 이번 트랙에서 수정하지 않았다(원본 보존).",
            "IND222-41 은 L4 공개 계약 별도 승인 후보로 추적하고, v223eval 집계에서는 DEFERRED_FAIL(정책 미결) 로 명시한다.",
        ],
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(OUT), "checks": out["checksSummary"], "missingItem": (missing_item or {}).get("id"),
                      "preservation": preservation["explicitPositions"], "holds": preservation["holds"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
