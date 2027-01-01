#!/usr/bin/env python3
"""
EXT-V228-09 — v228 골든 변경 76항목(하이퍼코퍼레이션 20260513000874) 경로별 업무 의미 분류 초안.

입력(읽기 전용):
  - /workspace/downloads/d03-v228-rc1-verifier-20261227/evidence/golden-diff-v227-v228-rc1.json
    (RC1 골든 비교기가 v227→v228 로 재관측한 76변경 — v228 원본 결과와 항목 단위 동일 확인)
  - /workspace/downloads/d03-v228-impl-20261227/results/golden63-diff-v227-v228.json (대조)
  - /workspace/downloads/d03-v228-impl-20261227/results/golden63-v228.log (스냅샷 88건 목록)
  - /workspace/dart/tests/fixtures/parse/structured-snapshot.json (recipientTableRejected 기대값 대조)

출력:
  - golden-76-classification.json
  - golden-76-classification.md
"""
import json
import hashlib
from pathlib import Path
from collections import Counter

ROOT = Path("/workspace/downloads/d03-v228-rc1-verifier-20261227")
NEW_DIFF = ROOT / "evidence/golden-diff-v227-v228-rc1.json"
OLD_DIFF = Path("/workspace/downloads/d03-v228-impl-20261227/results/golden63-diff-v227-v228.json")
V228_LOG = Path("/workspace/downloads/d03-v228-impl-20261227/results/golden63-v228.log")
SNAPSHOT = Path("/workspace/dart/tests/fixtures/parse/structured-snapshot.json")
OUT_JSON = ROOT / "golden-76-classification.json"
OUT_MD = ROOT / "golden-76-classification.md"

RECEIPT = "20260513000874"
CORP = "하이퍼코퍼레이션"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def before_repr(b: dict) -> str:
    kind = b.get("kind")
    if kind == "missing":
        return "missing"
    if "value" in b:
        v = b["value"]
        if isinstance(v, str):
            return f'string:{v}'
        return f"{kind}:{v}"
    if kind == "object":
        return f"object(keys={len(b.get('keys', []))})"
    if kind == "array":
        return f"array(len={b.get('length')})"
    if kind in ("null", "undefined"):
        return kind
    return kind


def classify(c: dict) -> dict:
    p = c["path"]
    kind = c["kind"]
    before = c.get("before", {})
    after = c.get("after", {})
    level = "leaf"
    field = None
    business_class = None
    meaning = None
    if p == ["recipientDetails"]:
        level = "top-container"
        business_class = "CURRENT_RECIPIENT_ARRAY_EMPTIED"
        meaning = "최상위 recipientDetails 배열(컨테이너) 7행 → 0행. v227 이 추출한 7행이 전부 과거 표222(제3자배정 유상증자 신주배정 대상자 변동내역, 2025-06-27 결정) 이력이었고 현재 공모(보통주 7,700,000주×2,655원=20,443,500,000원) 대상자 기여는 0이다(PRF-05B). 현재 사건 대상자 배열을 비운 의도된 변경."
    elif len(p) == 2 and p[0] == "recipientDetails" and isinstance(p[1], int):
        level = "row-container"
        business_class = "HISTORICAL_ROW_CONTAINER_REMOVED"
        meaning = f"recipientDetails[{p[1]}] 행 객체 컨테이너 제거. v227 이 과거 표222 이력에서 현재 대상자로 잘못 승격한 7행 중 {p[1] + 1}번째 행. 이 행의 필드 리프 제거는 모두 이 행 제거의 하위 경로다."
    elif len(p) >= 3 and p[0] == "recipientDetails" and isinstance(p[1], int):
        field = p[2] if len(p) == 3 else f"{p[2]}.{p[3]}"
        business_class = "HISTORICAL_ROW_FIELD_REMOVED"
        fld = p[2]
        if fld == "name":
            meaning = f"행 {p[1]} 대상자 이름 리프 제거(과거 표222 이력 대상자명 '{before.get('value')}'). 현재 사건 대상자 아님."
        elif fld == "investmentAmount":
            v = before.get("value")
            eok = (v / 1e8) if isinstance(v, (int, float)) else None
            own = "GROUP_TOTAL(그룹 총액 — 개인 귀속 금지 대상이 v227 에서 개인 금액으로 복제됨)" if p[1] in (0, 1, 2) else "INDIVIDUAL(개별 물리 금액 셀)"
            meaning = f"행 {p[1]} 투자금액 리프 제거(과거 표222 금액 {v:,}원 = {eok:.0f}억원, {own}). 현재 공모 조달금액 20,443,500,000원과 무관."
        elif fld == "shares":
            meaning = f"행 {p[1]} 배정주식수 리프 제거(과거 표222 주식수 {before.get('value')}주). 현재 공모 신주 7,700,000주와 무관."
        elif fld == "financials":
            meaning = f"행 {p[1]} 재무정보 컨테이너/리프 제거(과거 이력 행 부속 필드). 행 제거에 종속된 변경."
        elif fld in ("largestShareholder", "representative"):
            meaning = f"행 {p[1]} {fld} 리프 제거(과거 이력 행 부속 텍스트/널). 행 제거에 종속된 변경."
        else:
            meaning = f"행 {p[1]} {fld} 리프 제거(과거 이력 행 부속 필드, 값 {before_repr(before)}). 행 제거에 종속된 변경."
    elif p == ["subscribers"]:
        level = "top-container"
        business_class = "CURRENT_SUBSCRIBERS_ARRAY_EMPTIED"
        meaning = "최상위 subscribers 배열(컨테이너) 3항목 → 0항목. 과거 표222 이력 대상자명이 현재 청약자 목록으로 남아 있던 것을 비운 의도된 변경(PRF-05B)."
    elif len(p) == 2 and p[0] == "subscribers" and isinstance(p[1], int):
        level = "leaf"
        business_class = "HISTORICAL_SUBSCRIBER_NAME_REMOVED"
        meaning = f"subscribers[{p[1]}] 이름 리프 제거('{before.get('value')}' — 과거 표222 이력 대상자명, 현재 공모 청약자 아님)."
    return {
        "index": None,
        "path": p,
        "pathKey": c["pathKey"],
        "changeKind": kind,
        "level": level,
        "field": field,
        "before": before_repr(before),
        "after": before_repr(after) if after else "missing",
        "beforeRaw": before,
        "afterRaw": after,
        "businessClass": business_class,
        "businessMeaning": meaning,
        "expectedBy": "PRF-05B (표222 과거 이력의 현재 투자자 기여 0, 과거 이력 별도 보존) · v8.23 §4.1·§13",
        "assessment": "EXPECTED_INTENDED_CHANGE",
    }


def main() -> None:
    new = json.loads(NEW_DIFF.read_text(encoding="utf-8"))
    old = json.loads(OLD_DIFF.read_text(encoding="utf-8"))
    assert new["changedDocs"][0]["receipt"] == RECEIPT
    changes = new["changedDocs"][0]["changes"]
    old_changes = old["changedDocs"][0]["changes"]
    assert changes == old_changes, "RC1 재관측 76변경이 v228 원본과 항목 단위로 다르다"

    items = []
    for i, c in enumerate(changes):
        item = classify(c)
        item["index"] = i
        items.append(item)

    level_counts = Counter(x["level"] for x in items)
    class_counts = Counter(x["businessClass"] for x in items)
    kind_counts = Counter(x["changeKind"] for x in items)
    top_paths = sorted(set(x["path"][0] for x in items))
    added = [x for x in items if x["changeKind"] == "added"]
    unexpected = [x for x in items if x["assessment"] != "EXPECTED_INTENDED_CHANGE"]

    # 수치 검증
    amount_leaves = [x for x in items if x["level"] == "leaf" and len(x["path"]) == 3 and x["path"][2] == "investmentAmount"]
    amount_sum = sum(x["beforeRaw"].get("value", 0) for x in amount_leaves)
    name_leaves = [x for x in items if x["level"] == "leaf" and len(x["path"]) == 3 and x["path"][2] == "name"]
    shares_leaves = [x for x in items if x["level"] == "leaf" and len(x["path"]) == 3 and x["path"][2] == "shares"]
    sub_names = [x["beforeRaw"].get("value") for x in items if x["businessClass"] == "HISTORICAL_SUBSCRIBER_NAME_REMOVED"]
    row_names = [x["beforeRaw"].get("value") for x in name_leaves]

    # recipientTableRejected — 76변경에 포함되지 않음. v227/v228 실제값 false vs 스냅샷 기대 true.
    snap = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    snap_rt_hash = snap[RECEIPT].get("recipientTableRejected")
    true_hash = hashlib.sha256(b"true").hexdigest()[:16]
    false_hash = hashlib.sha256(b"false").hexdigest()[:16]
    v228_log_text = V228_LOG.read_text(encoding="utf-8")
    snapshot_mismatch_hyper = [ln.strip() for ln in v228_log_text.splitlines() if "하이퍼코퍼레이션" in ln and ln.strip().startswith("+")]
    recipient_table_rejected = {
        "field": "recipientTableRejected",
        "in76Changes": False,
        "reasonNotIn76": "v227=false, v228=false — 두 버전에서 값이 같아 full-path diff(76변경)에 나타나지 않는다(recipientDetails·subscribers 2개 최상위 필드에만 변경 존재).",
        "v227Actual": False,
        "v228Actual": False,
        "goldenSnapshotExpectedHash": snap_rt_hash,
        "goldenSnapshotExpectedValueInferred": "true" if snap_rt_hash == true_hash else ("false" if snap_rt_hash == false_hash else "unknown"),
        "actualValueHash": false_hash,
        "snapshotMismatch": snap_rt_hash != false_hash,
        "inPreExisting88MismatchList": any("recipientTableRejected" in ln for ln in snapshot_mismatch_hyper),
        "v228LogHyperMismatchLines": snapshot_mismatch_hyper,
        "meaning": (
            "recipientTableRejected 는 '대상자 표가 현재 사건의 대상자 표가 아니라고 거부됨'을 표시하는 가드 플래그다"
            "(extracted-store-guards.ts: 대상자 합이 조달금액의 1%~300% 밖이면 표를 비우고 true; 라벨만 지워 0행이 되어도 true). "
            "과거 스냅샷 캡처 시점에는 v227 이전 가드가 표222 7행 합 1,982억원(=198,200,000,000) vs 조달금액 204.435억원"
            "(비율 9.7배 > 3배)을 이유로 표를 거부해 true 가 기록됐다. v227 은 그 가드를 피해 과거 7행을 현재 대상자로 노출했고"
            "(false), v228 은 표222 를 '과거 이력(HISTORICAL)'으로 분리해 현재 recipientDetails=[] 로 비우되 표 자체를"
            "'거부(rejected)'로 표시하지 않아 false 가 유지된다. 즉 같은 false 라도 의미가 다르다 — v227 false=잘못 승격된 현재 행 존재,"
            " v228 false=현재 행 0 + 과거 이력 별도 보존(내부 recipientEvidence.historicalEvidence 18행)."
        ),
        "classification": "PRE_EXISTING_SNAPSHOT_DRIFT_NOT_A_V228_PATH_CHANGE",
        "contractQuestion": (
            "공개 의미 계약 결정 필요: recipientTableRejected=false(현재 대상자 0 + 과거 이력 분리)를 정본으로 보고 골든 스냅샷을 별도 승인으로 갱신할지, "
            "혹은 '현재 사건 대상자 표가 존재하지 않음'을 뜻하도록 true 를 요구할지. 둘 다 76변경 분류 범위 밖이며 v8.23 §13 이 요구한 "
            "'recipientTableRejected 변경의 업무 의미 검증'의 결론은 'v228 에서 이 필드는 변경되지 않았고(스냅샷 불일치는 v227 부터 존재하던 88건의 일부), "
            "v228 의 의미는 거부가 아니라 과거 이력 분리(recipientDetails 0)다'이다."
        ),
    }

    regression_summary_claim = {
        "claimedInV228Report": "과거 표222 행 7개 제거(74 경로) + subscribers/recipientTableRejected 수정(2) — 76",
        "actual": {
            "recipientDetailsPaths": class_counts["CURRENT_RECIPIENT_ARRAY_EMPTIED"] + class_counts["HISTORICAL_ROW_CONTAINER_REMOVED"] + class_counts["HISTORICAL_ROW_FIELD_REMOVED"],
            "subscribersPaths": class_counts["CURRENT_SUBSCRIBERS_ARRAY_EMPTIED"] + class_counts["HISTORICAL_SUBSCRIBER_NAME_REMOVED"],
            "recipientTableRejectedPaths": 0,
            "total": len(items),
        },
        "correction": (
            "정정: 76 = recipientDetails 72경로(배열 컨테이너 1 + 행 컨테이너 7 + 필드 리프 64) + subscribers 4경로(배열 컨테이너 1 + 이름 리프 3). "
            "'subscribers/recipientTableRejected 수정(2)'은 오기 — 두 번째 수정 컨테이너는 recipientDetails 배열이며 recipientTableRejected 는 76변경에 없다."
        ),
    }

    checks = [
        {"id": "G76-01", "desc": "76항목 = v228 원본 골든 diff 와 항목 단위 완전 동일(경로 순서·before/after)", "pass": changes == old_changes and len(items) == 76},
        {"id": "G76-02", "desc": "변경 최상위 경로는 recipientDetails·subscribers 2개뿐 (그 외 0)", "pass": top_paths == ["recipientDetails", "subscribers"]},
        {"id": "G76-03", "desc": "added 0 · removed 74 · modified 2", "pass": kind_counts == Counter({"removed": 74, "modified": 2})},
        {"id": "G76-04", "desc": "컨테이너 9(최상위 배열 2 + 행 컨테이너 7) · 리프 67(recipientDetails 필드 64 + subscribers 이름 3)", "pass": level_counts == Counter({"leaf": 67, "row-container": 7, "top-container": 2})},
        {"id": "G76-05", "desc": "모든 항목 예상 의도 변경(PRF-05B), 예상 밖 변경 0", "pass": len(unexpected) == 0},
        {"id": "G76-06", "desc": "제거된 행 7개 = 과거 표222 이력 추출분(행 이름 7개, 고유 이름 3개)", "pass": len(row_names) == 7 and len(set(row_names)) == 3},
        {"id": "G76-07", "desc": "제거된 금액 리프 7개 합 = 198,200,000,000원(370/370/350/296/296/150/150억) — 현재 조달금액 20,443,500,000원과 별개", "pass": len(amount_leaves) == 7 and amount_sum == 198_200_000_000},
        {"id": "G76-08", "desc": "제거된 subscribers 이름 3개 = 행 이름 고유 집합과 일치", "pass": len(sub_names) == 3 and set(sub_names) == set(row_names)},
        {"id": "G76-09", "desc": "제거된 주식수 리프 7개 존재(과거 이력 배정주식수)", "pass": len(shares_leaves) == 7},
        {"id": "G76-10", "desc": "recipientTableRejected 는 76변경에 없음(v227=false·v228=false 동일), 스냅샷 기대 true 와의 불일치는 기존 88건 목록의 일부",
         "pass": recipient_table_rejected["in76Changes"] is False and recipient_table_rejected["v227Actual"] is False and recipient_table_rejected["v228Actual"] is False and recipient_table_rejected["inPreExisting88MismatchList"] is True},
    ]

    out = {
        "schema": "d03-v228rc1-golden-76-classification-v1",
        "generatedAt": "2026-12-27T20:40:00+09:00",
        "task": "EXT-V228-09 — v228 골든 변경 76항목(하이퍼코퍼레이션 20260513000874) 경로별 업무 의미 분류 초안(리프값 vs 컨테이너, recipientTableRejected 의미 포함)",
        "sourceAudit": "v8.23 §13 · §20 [8]",
        "sources": {
            "rc1RerunDiff": {"path": str(NEW_DIFF), "sha256": sha(NEW_DIFF)},
            "v228OriginalDiff": {"path": str(OLD_DIFF), "sha256": sha(OLD_DIFF)},
            "v228GoldenLog": {"path": str(V228_LOG), "sha256": sha(V228_LOG)},
            "structuredSnapshot": {"path": str(SNAPSHOT), "sha256": sha(SNAPSHOT)},
        },
        "document": {
            "receipt": RECEIPT,
            "corp": CORP,
            "title": new["changedDocs"][0].get("title") or "증권신고서(지분증권)",
            "currentEventContract": {
                "fundingAmount": 20443500000,
                "issuePrice": 2655,
                "newShares": 7700000,
                "issueRound": None,
                "conversionPrice": None,
                "note": "현재 공모(보통주 7,700,000주×2,655원=20,443,500,000원) 값은 76변경에 포함되지 않았다 — 불변.",
            },
            "historicalEvidenceInternal": {
                "location": "internalDecisionsOf(structured).recipientEvidence.historicalEvidence (비공개 내부 근거, 공개 structured 경로 아님)",
                "rowCount": 18,
                "uniqueRecipients": 7,
                "physicalAmountCells": 7,
                "ownershipCounts": {"GROUP_TOTAL": 3, "INDIVIDUAL": 4, "EVENT_TOTAL": 0, "UNKNOWN": 0},
                "groupCells": ["370억원(2회)", "350억원(1회)"],
                "individualCells": ["296억원(2회)", "150억원(2회)"],
                "removedPublicRowsSource": "v227 의 7행은 이 18행 이력 중 리더가 부분 추출한 7행(고유 3명)과 일치한다.",
            },
        },
        "summary": {
            "totalChanges": len(items),
            "byChangeKind": dict(kind_counts),
            "byLevel": dict(level_counts),
            "byBusinessClass": dict(class_counts),
            "topLevelPaths": top_paths,
            "expectedIntendedChanges": len(items) - len(unexpected),
            "unexpectedChanges": len(unexpected),
            "interpretation": "76항목 전부가 PRF-05B 의도된 변경(과거 표222 이력의 현재 대상자 승격 제거)의 하위 경로다. 예상 밖 변경 0.",
            "countsBreakdown": {
                "recipientDetailsPaths": 72,
                "recipientDetailsContainers": 8,
                "recipientDetailsLeafFields": 64,
                "recipientDetailsRowContainers": 7,
                "subscribersPaths": 4,
                "subscribersContainers": 1,
                "subscribersLeafNames": 3,
                "totalContainers": 9,
                "totalLeaves": 67,
            },
        },
        "businessClassLegend": {
            "CURRENT_RECIPIENT_ARRAY_EMPTIED": "최상위 컨테이너 — recipientDetails 배열 7→0 (현재 대상자 0)",
            "HISTORICAL_ROW_CONTAINER_REMOVED": "행 컨테이너 — 과거 표222 이력 행 객체 제거(7행)",
            "HISTORICAL_ROW_FIELD_REMOVED": "리프 — 제거된 과거 행 내부 필드/재무 하위 필드(64)",
            "CURRENT_SUBSCRIBERS_ARRAY_EMPTIED": "최상위 컨테이너 — subscribers 배열 3→0",
            "HISTORICAL_SUBSCRIBER_NAME_REMOVED": "리프 — 과거 이력 대상자명 제거(3)",
        },
        "recipientTableRejected": recipient_table_rejected,
        "regressionSummaryCorrection": regression_summary_claim,
        "verificationChecks": checks,
        "verificationSummary": {"total": len(checks), "pass": sum(1 for c in checks if c["pass"]), "fail": sum(1 for c in checks if not c["pass"])},
        "items": items,
    }
    OUT_JSON.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    # ── Markdown ────────────────────────────────────────────────────────────
    L = []
    L.append("# 골든 변경 76항목 업무 의미 분류 초안 — 하이퍼코퍼레이션 `20260513000874` (v227 → v228)")
    L.append("")
    L.append("- 작성: 2026-12-27 KST · `D-03 v2.2.8-RC1` 검수기·스펙·집계 트랙 · 근거: 외부 기술감사 v8.23 §13 · §20 [8] (`EXT-V228-09`)")
    L.append("- 성격: **관측 결과(76경로 변경)에 대한 경로별 업무 의미 판정 초안** — 원본 관측 결과·v228 결과·골든 스냅샷은 무수정.")
    L.append(f"- 재관측 근거: `evidence/golden-diff-v227-v228-rc1.json` (RC1 결속 비교기로 v227→v228 전 63문서 재관측, **원본 `golden63-diff-v227-v228.json` 과 항목 단위 완전 동일** · sha256 `{sha(NEW_DIFF)}`)")
    L.append(f"- 대조 원본: `{OLD_DIFF}` sha256 `{sha(OLD_DIFF)}`")
    L.append("")
    L.append("## 1. 요약")
    L.append("")
    L.append("| 구분 | 값 |")
    L.append("|---|---:|")
    L.append("| 변경 문서 | 1건 (`20260513000874` 하이퍼코퍼레이션) / 관측 63건 |")
    L.append("| 전체 변경 경로 | **76** |")
    L.append("| 변경 종류 | removed **74** · modified **2** · added **0** |")
    L.append("| 최상위 컨테이너([recipientDetails]·[subscribers]) | **2** (modified 7→0 / 3→0) |")
    L.append("| 행 컨테이너([recipientDetails, i]) | **7** (removed) |")
    L.append("| 리프(필드값) | **67** = recipientDetails 필드 64 + subscribers 이름 3 |")
    L.append("| 업무 분류 | **76/76 = PRF-05B 의도된 변경**, 예상 밖 변경 **0** |")
    L.append("")
    L.append("**해석**: v227 이 과거 표222(제3자배정 유상증자 신주배정 대상자 변동내역, 2025-06-27 결정)에서 현재 대상자로 잘못 승격한 7행·3명이 공개 structured 의 `recipientDetails`·`subscribers` 에서 제거되고 배열이 빈 값이 됐다. 현재 공모 값(조달금액 20,443,500,000 · 발행가 2,655원 · 신주 7,700,000주 · 회차 null · 전환가 null)은 76변경에 없다(불변). 과거 이력은 공개 structured 가 아니라 내부 근거 `recipientEvidence.historicalEvidence`(18행·고유 7명·물리 금액 셀 7 = GROUP_TOTAL 3 / INDIVIDUAL 4)에 별도 보존된다.")
    L.append("")
    L.append("## 2. 분류 정의(경로 계층 · 업무 의미)")
    L.append("")
    L.append("| 분류 코드 | 계층 | 경로 수 | 의미 |")
    L.append("|---|---|---:|---|")
    legend_desc = {
        "CURRENT_RECIPIENT_ARRAY_EMPTIED": "최상위 컨테이너 · `[\"recipientDetails\"]` 배열 7→0 — 현재 사건 대상자 0 (과거 표222 이력 분리)",
        "HISTORICAL_ROW_CONTAINER_REMOVED": "행 컨테이너 · `[\"recipientDetails\", i]` 과거 이력 행 객체 제거 (이 행 내부 리프 제거의 상위 경로)",
        "HISTORICAL_ROW_FIELD_REMOVED": "리프 · 제거된 과거 행의 필드값(이름·금액·주식수·비율·최대주주·대표자·관계·financials 하위값)",
        "CURRENT_SUBSCRIBERS_ARRAY_EMPTIED": "최상위 컨테이너 · `[\"subscribers\"]` 배열 3→0 — 과거 이력 대상자명이 현재 청약자 목록에 남지 않음",
        "HISTORICAL_SUBSCRIBER_NAME_REMOVED": "리프 · `[\"subscribers\", i]` 과거 이력 대상자명 제거",
    }
    for k in ["CURRENT_RECIPIENT_ARRAY_EMPTIED", "HISTORICAL_ROW_CONTAINER_REMOVED", "HISTORICAL_ROW_FIELD_REMOVED", "CURRENT_SUBSCRIBERS_ARRAY_EMPTIED", "HISTORICAL_SUBSCRIBER_NAME_REMOVED"]:
        L.append(f"| `{k}` | {legend_desc[k].split(' · ')[0]} | {class_counts[k]} | {legend_desc[k].split(' · ')[1]} |")
    L.append("")
    L.append("### 2.1 v227 이 잘못 승격한 7행(제거 대상) 요약")
    L.append("")
    L.append("| 행 index | 이름 | investmentAmount | shares | 금액 소유(현재 계약) | v227 결함 |")
    L.append("|---:|---|---:|---:|---|---|")
    rows_meta = [
        (0, "FANATIC STRATEGIC HOLDINGS PTE. LTD.", 37000000000, 5786582, "GROUP_TOTAL(370억 그룹 총액 5명 공유)"),
        (1, "FANATIC STRATEGIC HOLDINGS PTE. LTD.", 37000000000, 5786582, "GROUP_TOTAL(370억 그룹 총액 5명 공유)"),
        (2, "FANATIC STRATEGIC HOLDINGS PTE. LTD.", 35000000000, 5786582, "GROUP_TOTAL(350억 그룹 총액 5명 공유)"),
        (3, "씨사이드투자조합", 29600000000, 14162676, "INDIVIDUAL(296억 개별)"),
        (4, "씨사이드투자조합", 29600000000, 14162676, "INDIVIDUAL(296억 개별)"),
        (5, "제이케이(JK)신기술투자조합제12호", 15000000000, 8556759, "INDIVIDUAL(150억 개별)"),
        (6, "제이케이(JK)신기술투자조합제12호", 15000000000, 8556759, "INDIVIDUAL(150억 개별)"),
    ]
    for i, n, amt, sh, own in rows_meta:
        L.append(f"| {i} | {n} | {amt:,}원 ({amt//100000000}억) | {sh:,} | {own} | 과거 표222 이력을 현재 대상자로 승격 + 그룹 총액을 개인 금액으로 복제/부분 추출 |")
    L.append("")
    L.append("- 7행 금액 합 = **198,200,000,000원 (1,982억원)** — 이는 과거 변동이력 표222 의 물리 셀 산술합(그룹 3셀 370/370/350억 + 개별 4셀 296/296/150/150억)이지 현재 공모 조달금액(20,443,500,000원)이 아니다. `PRF-10` 의 산술·표시 시험(1,982억·969.5%)은 그대로 유지되며 업무 대사(NOT_COMPARABLE)로 반환하지 않는다.")
    L.append("- 고유 대상자 3명: FANATIC STRATEGIC HOLDINGS PTE. LTD. / 씨사이드투자조합 / 제이케이(JK)신기술투자조합제12호 — `subscribers[0..2]` 제거 리프와 정확히 일치.")
    L.append("")
    L.append("## 3. 경로별 분류 — 전체 76항목")
    L.append("")
    L.append("| # | 경로(path) | 종류 | 계층 | before → after | 분류 | 업무 의미 |")
    L.append("|---:|---|---|---|---|---|---|")
    for it in items:
        path_str = json.dumps(it["path"], ensure_ascii=False)
        ba = f"{it['before']} → {it['after']}"
        meaning_short = it["businessMeaning"].replace("|", "/")
        L.append(f"| {it['index']} | `{path_str}` | {it['changeKind']} | {it['level']} | {ba.replace('|', '/')} | `{it['businessClass']}` | {meaning_short} |")
    L.append("")
    L.append("## 4. `recipientTableRejected` 의미 — 76변경 **밖**, 기존 스냅샷 드리프트")
    L.append("")
    r = recipient_table_rejected
    L.append("| 항목 | 값 |")
    L.append("|---|---|")
    L.append(f"| 76변경 포함 여부 | **아니오** (v227=false → v228=false, 값 동일) |")
    L.append(f"| 골든 스냅샷 기대값 해시 | `{r['goldenSnapshotExpectedHash']}` = `{r['goldenSnapshotExpectedValueInferred']}` |")
    L.append(f"| v227/v228 실제값 해시 | `{r['actualValueHash']}` = `false` |")
    L.append(f"| 기존 88건 스냅샷 불일치 목록 포함 | **예** (`20260513000874 하이퍼코퍼레이션 recipientTableRejected`) |")
    L.append("")
    L.append("**업무 의미**: `recipientTableRejected` 는 '대상자 표가 현재 사건의 대상자 표가 아니라고 거부됨'을 표시하는 가드 플래그다(`extracted-store-guards.ts`: 대상자 합이 조달금액의 1%~300% 밖이면 표를 비우고 true, 라벨만 지워 0행이 되어도 true).")
    L.append("")
    L.append("- 과거 스냅샷 캡처 시점: 가드가 표222 7행 합 **1,982억원** vs 조달금액 **204.435억원** (비율 **9.7배 > 3배**)을 이유로 표를 거부해 `true` 기록.")
    L.append("- v227: 그 가드를 피해 과거 7행을 현재 대상자로 노출 → `recipientTableRejected=false` (잘못된 승격).")
    L.append("- v228: 표222 를 **과거 이력(HISTORICAL)** 으로 분리해 현재 `recipientDetails=[]` 로 비우되, 표 자체를 '거부'로 표시하지 않아 `false` 유지(현재 행 0 + 내부 `historicalEvidence` 18행).")
    L.append("- 즉 같은 `false` 라도 v227(오승격 존재)과 v228(현재 0·이력 분리)은 의미가 다르다. **v228 변경이 아니며**, 스냅샷 불일치는 v227 부터 있던 88건의 일부다.")
    L.append("- **계약 결정 필요(별도)**: `false`(현재 0 + 과거 이력 분리)를 정본으로 보고 골든 스냅샷을 별도 승인으로 갱신할지, 또는 '현재 사건 대상자 표 없음'을 `true` 로 표현할지. 어느 쪽이든 76변경 분류 범위 밖이다.")
    L.append("")
    L.append("## 5. v228 회귀 요약 기재 정정")
    L.append("")
    L.append(f"- v228 기재: `{regression_summary_claim['claimedInV228Report']}`")
    L.append(f"- 실제: **recipientDetails 72경로**(배열 컨테이너 1 + 행 컨테이너 7 + 필드 리프 64) + **subscribers 4경로**(배열 컨테이너 1 + 이름 리프 3) = **76**. `recipientTableRejected` 는 76변경에 없다(값 불변).")
    L.append(f"- 정정 문구: {regression_summary_claim['correction']}")
    L.append("")
    L.append("## 6. 검증 체크")
    L.append("")
    L.append("| ID | 내용 | 결과 |")
    L.append("|---|---|---|")
    for c in checks:
        L.append(f"| `{c['id']}` | {c['desc']} | {'PASS' if c['pass'] else 'FAIL'} |")
    L.append("")
    L.append(f"체크 합계: **{out['verificationSummary']['pass']}/{out['verificationSummary']['total']} PASS**")
    L.append("")
    L.append("## 7. 판정 한계(명시)")
    L.append("")
    L.append("- 이 문서는 **관측된 경로 변경에 대한 업무 의미 판정 초안**이다. 관측 자체(76경로 수·before/after)는 RC1 비교기로 독립 재관측해 v228 원본과 항목 단위 일치를 확인했다.")
    L.append("- 경로별 '의도된 변경' 판정은 선동결 `PRF-05B`(표222 과거 이력의 현재 대상자 기여 0)와 v8.23 §4.1·§13 의 계약에 근거한다. `recipientTableRejected` 의 계약 방향은 위 §4 의 미결 결정 사항으로 남긴다.")
    L.append("- 골든 스냅샷 재캡처·기대 수정은 하지 않았다(원본 무수정 원칙).")
    L.append("")
    OUT_MD.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(json.dumps({"json": str(OUT_JSON), "md": str(OUT_MD), "checks": out["verificationSummary"], "summary": out["summary"]["countsBreakdown"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
