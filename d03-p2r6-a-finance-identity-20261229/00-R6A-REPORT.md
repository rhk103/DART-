# D-03 P2-R6-A 최종 보고서 — 금융정보 업무 신원 · 사건 동일성 · ZE-01~18 (`EXT-R5-02~05`)

- 일시: 2026-12-29 (Asia/Seoul)
- 기준선: 제품 HEAD `2d06f5234018261301610ca72474a69fda299223` + `downloads/d03-p2r5-g-final-integrated-20261229/cumulative-r5-from-head.patch`(`9dd8e96f9036fa3979b02489882457c6bfa530fc3e8685967ee6b8f17c011158`) = R5-G
- 격리 작업 트리: `/workspace/.tmp/d03_r6a/dart` (기준선 커밋 `680ffc8`) — 완료 후 삭제
- 근거 원문: `downloads/d03-v836-audit-reply-20261229.txt` §5.2~§5.5(EXT-R5-02~05)·§6(R5-A 최소 충분 구조 교정)·§6.3(ZE-01~18)
- 패치: **`r6a-from-r5g.patch`** — **12파일 +1,143/−92줄**, 104,975 B, SHA-256 **`ab18a70a963fc386db7301d83e45dcdcf4d4704a7b77fb3c7ef5935eb0006cfb`** — 깨끗한 R5-G 트리에서 `git apply --check` rc=0 → 적용 후 `diff -rq` 불일치 0

## 1. 결론 요약

| 검증 항목 | 결과 |
|---|---|
| 교정 전 재현 (`results/pre-fix-ze.json`, `logs/pre-fix-ze.tap`) | R5-G 기준선에서 ZE-01~18 **3 PASS / 15 FAIL** — 실제 실패값 기록(아래 §3) |
| 교정 후 ZE (`results/post-fix-ze.json`) | **ZE-01~18 전건 18/18 PASS** |
| 기존 회귀 — R5-A (`ZD/PA/R4-04/C1C2`) | **30/30 PASS** (C1C2-06 포함 — 같은 절 보완표 종속 규칙으로 유지) |
| 기존 회귀 — ZC | **18/18 PASS** — 단 ZC-07 두 번째 단언 1건은 사용자 승인(A)으로 새 계약(`UNATTRIBUTED`)으로 갱신(§6) |
| 기존 회귀 — ZB/FB · ZA · P2-A · PX · P2-C · P1-D · R1-B · parser-root-cause · dart-golden | ZB/FB 22/22 · ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · parser-root-cause 17/17 · dart-golden 14/14 diff 0 |
| parse-golden-corpus | 3/4 — **R5-G 기준선과 동일한 기존 실패 1건**(신규 실패 아님) |
| 골든63 (`results/golden63-compare.json`) | **changedDocs 0 · changedFields 0** (63건 필드별 해시 전건 일치) |
| 전체 `node --test` (`results/full-node-test-summary.json`) | **1,476 tests · 1,415 PASS · 59 FAIL · 2 SKIP** = R5-G(1,458/1,397/59/2) + ZE 18. 실패 59건 이름 집합 R5-G와 **차집합 0(신규 0·해소 0)**. `--test-force-exit` 미사용, egress guard(비루프백 차단 기록 0), 2그룹씩 2배치 실행 |
| 빌드·타입 | 루트 `tsc --build` rc=0 · api `tsc -p tsconfig.json --noEmit` rc=0(0B) · api `node ./build.mjs` rc=0 |
| 신규 변이 (`results/mutations-r6a.json`) | **15/15 KILLED · SURVIVED 0 · NOT_APPLIED 0**, 기대 실패 매칭 전건. 원복 검증: 소스 9파일 sha256 기준선 동일·정규화 dist 매니페스트 `df05a643…` 동일·원복 뒤 ZE/R5-A/ZC/P2-A 재통과 |
| 경계 (`results/boundary-and-fingerprints.json`) | `/workspace/dart` HEAD `2d06f52…` 무변경(status 기존 `?? BLOCKED.md`·`?? reports/` 뿐). 수정 파일은 `parse/*` 9개 + 신규 테스트 1개 + **승인된 테스트 1개**(ZC-07 두 번째 단언). `routes/admin/*`·`admin/*`·`lib/correction-history-snapshot.ts` 무수정. GitHub/CI/배포/운영 DB/IAAS 접촉 0 |

## 2. 필수 교정 항목별 구현 (`artifacts/api-server/src/dart-bot/parse/*`)

### 2.1 `EXT-R5-02` (BLOCKER) — 물리 셀 신원을 `documentRef + tableRef + anchorRow + anchorColumn` 으로 확정
- `table-event-attribution.ts`: `FinancialCellEvidence`에 `documentRef`·`anchorRow`·`anchorColumn` 추가(L341~348). `correctionEventFacts(…, documentRef)`가 모든 셀(값·AFTER_MISSING)에 기록. `ctx.documentRef`는 `structured-context.ts`가 `receiptNo ?? "document"` 로 전달하고 `document-attribution.ts` 옵션으로 내려준다.
- `financial-fact-identity.ts`: `physicalCellKey(cell)` = `documentRef|tableRef|anchorRow|anchorColumn`(L42). 물리 중복 제거는 `anchor` 기준 `dedupePhysical` 로만 수행 — **`cellRef` 단독 중복 제거 삭제**(종전 `issuance.ts`의 `seenRefs.has(cell.cellRef)` 경로 제거).
- 효과: 서로 다른 표의 같은 `r1c3` 좌표(보통주 1,000,000·우선주 300,000)가 모두 보존되고 순서와 무관하게 1,300,000(ZE-01·02).

### 2.2 `EXT-R5-03` (BLOCKER) — 사건 그룹 · 주식 종류 · 업무 사실 단위 신주 수 합산 + 문서 단위 최종 필드 계약
- `TableEventAttribution`·`FinancialCellEvidence`에 `eventGroupRef`(L319·350), `shareClass`(L352), `componentRef`(L354), `aggregationRole`(L356) 추가. `annotateAggregationRoles`(L267)가 같은 업무 키 안 같은 값의 대표 셀을 `COMPONENT`, 반복 셀을 `REPEATED_EVIDENCE`, 상충은 `UNKNOWN`, 직접 총액은 `TOTAL` 로 표시한다.
- 사건 그룹 참조: C1은 `c1:<sectionId>|<role>#<cluster>`(절·클러스터), C2는 `c2:<role>#<cluster>`, 가격 후보는 붙은 기준 클러스터 id.
- `aggregateNewShares`(L147):
  ① 확인된 NEW_SHARES 셀이 **2개 이상 사건 그룹**에서 오면 문서 단위 단일 필드 보류(값이 같아도 보류 — ZE-06 추가 반례).
  ② 정정 후 공란(AFTER_MISSING)은 **같은 주식 종류**의 유효값이 다른 표에 있을 때만 보완 금지 보류(ZE-16). 한쪽 종류만 `-`이고 다른 종류만 발행되면 수치가 있는 종류만 합산(PR-06 등 정상 서식 보존), 전부 공란일 때만 null(ZD-10).
  ③ 주식 종류(보통주식/우선주식/기타주식/종류주식)별로 같은 값 반복은 1회(ZE-03·04), 다른 주식 종류는 독립 구성요소로 합산(ZE-01·02·05), 같은 종류의 다른 값은 충돌 보류.
- 복수 확정 사건의 문서 단위 최종 필드 계약(ZE-08): `newShares`는 `aggregateNewShares`, `fundingAmount`는 `aggregateFunding`, `issuePrice`는 `structured-assemble.ts` L120~139 게이트가 각각 **확정 ISSUE_PRICE 셀의 사건 그룹 >1 → 보류(null) + `issuePriceConflictHold`** 로 처리한다. 사건별 귀속·셀 근거는 records/`financialCells`에 그대로 보존한다.
- `conversion.ts` L494~496: 확정 물리 셀 근거가 있으면 `rightsIssueShares`를 정본으로 쓰고(보류 null일 때 텍스트 `firstIssueShares` 폴백 금지).

### 2.3 `EXT-R5-04` (BLOCKER) — 한 표 내부 산술 정합을 다른 표와의 사건 동일성 증거로 확대 금지
- `compareEventIdentity` L897~900: 단일 수치 정체성 일치(주식수 포함)는 **`COMPATIBLE_BUT_UNPROVEN`** 반환. 종전 `a.corroboratedShares.has(value) || b.corroboratedShares.has(value)` → `SAME_EVENT_PROVEN` 규칙 삭제. `corroboratedShares` 계산은 **그 표 자체의 신뢰 보강 정보로만** 보존하고 어디에서도 사건 동일성 판정에 쓰지 않는다.
- `analyzeEventGroups`: 공통 수치만 있는 `COMPATIBLE_BUT_UNPROVEN` 쌍은 클러스터에 포함해 잔여 충돌·미입증을 검사하되(입증은 `SAME_EVENT_PROVEN` 쌍만 인정) 사유 `numeric-only-identity-unproven` 로 차단한다(가격만 겹친 후보 표는 종전처럼 클러스터에 합치지 않아 PA-05 계약 유지).
- 보완표 종속 규칙(구역 근거): 같은 정정사항 절 안에서 보완표의 정체성 사실이 기준 표 사실의 **부분집합(같은 값)** 인 경우만 `isSubordinateSupplement`(L926)·`subordinatePairs`(L1413)로 같은 사건 종속을 인정한다. 새 사실을 더한 표(C1C2-04·R4-04-A)나 동일 사실 둘뿐인 무근거 표(R4-04-B)는 승격하지 않는다 → C1C2-06은 유지된다.

### 2.4 `EXT-R5-05` (MAJOR) — 조달금액 업무 신원(용도 라벨 최초 값 자동 선택 제거)
- `aggregateFunding`(L197): 확인된 `USE_OF_FUNDS_AMOUNT`/`FUNDING_AMOUNT` 셀을 ① 사건 그룹(>1 → 보류) ② 직접 총액(`FUNDING_AMOUNT`)이 있으면 총액만(세부와 이중 합산 금지, ZE-13) ③ 통화 집합(>1 → `held-other-currency`, ZE-14) ④ 단위 환산 `fundingUnitFactor`(원·천원·백만원·억원·십억원 → 원, ZE-15; 원문 `rawValue`·`unit` 보존) ⑤ 업무 키 `용도|통화` 별 값 집합(같은 값 반복 1회, 다른 값 >1 → `held-conflict`, ZE-11; 다른 용도·통화는 독립 구성요소 합산, ZE-12)으로 구성한다. 공란(AFTER_MISSING)은 종전과 같이 보류.
- `funding.ts` L224~236·L309~310·L321: `fundingAggregation` 결과만 사용. 보류(상충·통화 혼합·공란·복수 사건)면 `rightsIssuePurpose`·`rightsIssueFunding` 텍스트 폴백을 타지 않는다(첫 값·텍스트 재선택으로 해소 금지). 집계 상태가 `absent`(물리 셀 근거 없음 — 비정정 문서)일 때만 기존 텍스트 경로를 그대로 쓴다.
- `structured-assemble.ts` L879 + `structured-align.ts` L439~444: 확정 물리 셀 집계로 조달금액을 확정한 경우 비열거 Symbol 잠금(`markFinancialAggregationLock`)을 붙여, 정렬 단계의 텍스트 항목 합·텍스트 주식수 보정이 단위 환산된 집계값을 덮지 않게 했다(ZE-15·ZE-18).

### 2.5 ZE-17 (가격 충돌 전용 표의 비고 숫자)
- `price-evidence.ts` L256·L352·L377~393: 정정 비교표 머리글의 `비고|참고|주석|비고란|정정사유|사유` 열을 `remarkCols` 로 잡아 데이터 행의 비고 숫자를 가격 후보에서 제외한다(귀속 계층 `correctionEventFacts` 와 같은 제외 규칙). 가격 전용 후보(PRICE_CONFLICT_ONLY) 표의 비고 9,999 가 앵커 정상 가격 2,000 을 부당 보류시키지 않는다.

## 3. 교정 전 재현 (R5-G 기준선 확정 관찰값 — `results/pre-fix-ze.json`)

| ZE | 교정 전 관찰값 | 판정 |
|---|---|---|
| ZE-01/02 | `newShares=1,000,000` (우선주 300,000 소실, 표 순서 의존) + 물리 신원 필드 없음 | FAIL |
| ZE-03 | `newShares=2,000,000` (같은 사실 다른 좌표 중복 합산) | FAIL |
| ZE-04 | 빈 행 추가 복제표에서 결과 불변 위반(2,000,000) | FAIL |
| ZE-05 | 합산 1,300,000 자체는 같으나 `eventGroupRef`·`aggregationRole` 근거 없음 | FAIL |
| ZE-06/07/08 | ZE-06 `newShares=1,000,000`(B 소실)·`fundingAmount=2,000,000,000`(A만) ; ZE-07 `newShares=3,000,000`·`fundingAmount=8,000,000,000`(전역 합산) ; ZE-08(C1C2-01) `newShares=1,000,000`·`fundingAmount=2,000,000,000`(첫 표만)·`issuePrice=null` | FAIL |
| ZE-09 | 두 표 모두 `CURRENT_EVENT`·CONFIRMED, `newShares=1,000,000` (한쪽 산술 정합 + 주식수 일치로 확정) | FAIL |
| ZE-10 | 두 표 `UNATTRIBUTED`·`contradiction-inside-event-group`, 값 전부 null | **PASS(기존 방어)** |
| ZE-11 | `fundingAmount=2,000,000,000` (동일 용도 상충 2B·6B 중 첫 값 선택) | FAIL |
| ZE-12 | `fundingAmount=2,000,000,000` (다른 용도 같은 금액 1B+1B 정상 합산) | **PASS(기존 방어)** |
| ZE-13 | `fundingAmount=3,000,000,000` (총액만 1회, 이중 합산 없음) | **PASS(기존 방어)** |
| ZE-14 | `fundingAmount=1,000,000,000` (KRW·USD 동일 숫자 중 첫 통화만 선택) | FAIL |
| ZE-15 | `fundingAmount=1,002,000` (백만원·천원 미환산 원시값 합, 정렬 단계 덮어쓰기) | FAIL |
| ZE-16 | `newShares=1,000,000`·`issuePrice=2,000` (공란 표 A를 표 B 값으로 보완) | FAIL |
| ZE-17 | `issuePrice=null` (비고 9,999 가 가격 후보로 경합) | FAIL |
| ZE-18 | 정정 후 `newShares=900,000` (정렬 단계 텍스트 보정이 합산값 1,300,000 을 덮음) | FAIL |

재현되지 않은 ZE-10·12·13은 예방 코드를 추가하지 않고 기존 방어선(충돌 우선 판정·서로 다른 용도 키·직접 총액 우선)을 그대로 유지했으며 근거를 `docs/ZE-01-18-contract.md` 에 연결했다. ZE-01~18 각 항목의 입력·전후 실측·방어 코드 위치는 같은 문서에 표로 정리했다.

## 4. 변경 파일 목록 (패치 12파일)

1. `artifacts/api-server/src/dart-bot/parse/financial-fact-identity.ts` (신규) — 물리 신원·업무 신원·`aggregateNewShares`·`aggregateFunding`·`annotateAggregationRoles`·집계 잠금 Symbol
2. `.../parse/table-event-attribution.ts` — 신원 필드·documentRef·eventGroupRef·shareClass·componentRef·aggregationRole, `compareEventIdentity` EXT-R5-04, `isSubordinateSupplement`·`subordinatePairs`·`groupOf`, C1/C2 사건 그룹 참조
3. `.../parse/document-attribution.ts` — `documentRef` 옵션 전달
4. `.../parse/structured-context.ts` — `documentRef: receiptNo ?? "document"`
5. `.../parse/structured-fields/issuance.ts` — `aggregateNewShares` 소비(셀 cellRef 중복 제거 제거)
6. `.../parse/structured-fields/funding.ts` — `aggregateFunding` 소비·보류 시 텍스트 폴백 차단
7. `.../parse/structured-fields/conversion.ts` — 확정 셀 있으면 `rightsIssueShares` 정본(보류 시 `firstIssueShares` 폴백 금지)
8. `.../parse/structured-assemble.ts` — ISSUE_PRICE 사건 그룹 다중/같은 종류 공란 게이트, 집계 잠금 표식
9. `.../parse/price-evidence.ts` — 비고 열 가격 후보 제외(ZE-17)
10. `.../parse/structured-align.ts` — 집계 잠금 시 텍스트 항목 합·주식수 보정 금지
11. `artifacts/api-server/test/d03-r6a-finance-identity-ze.test.mjs` (신규) — ZE-01~18
12. `artifacts/api-server/test/d03-r4a-attribution-zc.test.mjs` — **ZC-07 두 번째 단언만 갱신(사용자 승인 A)**

## 5. 신규 변이 시험 15/15 KILLED (`results/mutations-r6a.json`)

| 변이 | 방어선 | 검출 시험(요지) |
|---|---|---|
| MUT-R6A-01 | 물리 셀 신원(documentRef+tableRef+anchorRow+anchorColumn), cellRef 단독 제거 | ZE-01·02·18 |
| MUT-R6A-02 | 업무 사실 단위 합산(물리 위치별 합산 금지) | ZE-03·04 |
| MUT-R6A-03 | 복수 확정 사건 그룹 문서 단위 보류 | ZE-06(같은 값 반례 포함) |
| MUT-R6A-04 | 정정 후 공란 보완 금지 | ZE-16 |
| MUT-R6A-05 | 주식 종류(보통주/우선주) 구성요소 구분 | ZE-01·02·05·18 |
| MUT-R6A-06 | 한 표 내부 산술 정합을 타 표 사건 동일성 근거로 금지 | ZE-09·ZC-07 |
| MUT-R6A-07 | 공통 숫자 1개 클러스터 미입증 차단 | ZE-09·R4-04-A·B·C1C2-04 |
| MUT-R6A-08 | 같은 절 보완표 종속 규칙 | C1C2-06 |
| MUT-R6A-09 | 용도 상충 시 첫 값 선택 금지·보류 | ZE-11 |
| MUT-R6A-10 | 통화 혼합 금지 | ZE-14 |
| MUT-R6A-11 | 원·천원·백만원 단위 환산 | ZE-15 |
| MUT-R6A-12 | 집계 잠금(정렬 텍스트 보정 차단) | ZE-15·18 |
| MUT-R6A-13 | 가격 후보 비고 열 제외 | ZE-17 |
| MUT-R6A-14 | eventGroupRef 물리 셀 전파 | ZE-01~04 |
| MUT-R6A-15 | ISSUE_PRICE 같은 종류 공란 게이트 | ZE-16 |

원복 검증: `sourceRestored=true`(소스 9파일 sha256 기준선 동일), `distRestored=true`(정규화 dist 매니페스트 sha256 `df05a643e1214dcfe55555e8b3a89d3ea018b87582e6c957153662a665bec9ee` 동일), 원복 뒤 ZE/R5-A/ZC/P2-A 재통과.

## 6. 기존 시험 단언 갱신 — ZC-07 두 번째 단언 (사용자 승인 A, 2026-12-29)

- **사유**: `d03-r4a-attribution-zc.test.mjs` ZC-07의 두 번째 블록은 `TITLE` 문맥(정정사항 절 없음)에서
  표 A(주식수 1,441,961·발행가 1,387·운영자금 1,999,999,907, 1,441,961×1,387=1,999,999,907 산술 정합) +
  표 B(주식수 1,441,961만 반복)를 "같은 사건 그룹"으로 확정하라고 기대했다. 이는 외부 감사 v8.36 `EXT-R5-04`의
  반례(한쪽 표 내부 산술 정합 + 공통 숫자 1개 → 별도 사건일 수 있음, `COMPATIBLE_BUT_UNPROVEN`)와 구조적으로 동일하다.
  같은 구조의 C1C2-06은 같은 정정사항 절 안 "보완표 종속" 구역 근거로 유지되지만, ZC-07은 절 머리글·표제·참조 근거가 없다.
- **변경 전**:
  ```js
  for (const record of recordsOf(attr)) {
    assert.equal(record.decision, "CURRENT_EVENT", `ZC-07: 정정 후 열 기준 같은 사건 그룹 — ${record.reasonCodes.join(",")}`);
    assert.equal(record.excluded, false, "ZC-07: 제외 없음");
  }
  ```
- **변경 후**:
  ```js
  for (const record of recordsOf(attr)) {
    assert.equal(record.decision, "UNATTRIBUTED", `ZC-07: 공통 숫자 1개 — 독립 사건 근거 없이 확정 금지 (${record.reasonCodes.join(",")})`);
    assert.equal(record.excluded, true, "ZC-07: 제외");
    assert.equal(record.financialAuthority, "EXCLUDED", "ZC-07: 금융정보 공급 권한 없음");
    assert.ok(record.reasonCodes.includes("numeric-only-identity-unproven"), `ZC-07: 사유 numeric-only-identity-unproven — ${record.reasonCodes.join(",")}`);
  }
  ```
- 그 외 ZC-07 첫 번째 단언(반전 정정 후 물리 열·발행가 1,387·주식수 1,441,961)과 ZC 01~06·08~18은 무수정. 변경 파일은 이 1개 테스트 파일뿐이며 파일 경계 예외는 사용자 승인(A)에 따랐다.

## 7. 잔여 한계·주의 (투명 고지)

1. **ZC-07 기대값 변경**: 위 §6. 구버전 ZC 시험 파일로는 이 1건이 실패한다(의도된 계약 변경).
2. **C2 문맥 보완표**: 같은 절(C1) 안 보완표만 종속 규칙을 적용한다. 정정사항 절이 없는 C2 문맥에서 기준 표 사실의 부분집합만 반복하는 표는 같은 사건으로 승격하지 않는다(EXT-R5-04 반례 차단 우선).
3. **collectTablePriceEvidence 의 비고 제외**: 머리글에 `비고` 등 열이 명시된 정정 비교표를 대상으로 한다. 머리글 없는 반복 라벨 행의 잔여 셀은 기존 `revisionSideOfCell`(UNKNOWN 처리) 방어를 유지한다.
4. **단위 환산 범위**: `원·천원·백만원·억원·십억원` 만 원 단위로 환산한다. 그 외 단위·비원화 통화는 환산 계수 1이며, 통화가 섞이면 보류한다. 외화 단일 통화 조달금액의 기존 환율 결합 경로(통화 선언·기준환율)는 변경하지 않았다.
5. **기존 실패 59건·parse-golden-corpus 3/4** 는 R5-G 기준선과 동일한 기존 실패이며 신규 실패는 0건이다.
6. **전체 시험 실행**: 4분할을 2그룹씩 2배치로 실행했다(첫 시도 4동시 실행에서 `sanity-invariant-gate.test.mjs` 가 SIGKILL 로 잘려 단독/2배치 재실행으로 완료 — 실패 이름 집합은 R5-G 기준선과 동일). 최종 로그는 2배치 실행본이다.
7. **동결 원본 무수정**: `downloads/dart-main-d03-v225-impl-20261226/tests/v225-mutation/fixtures.mjs` 등 기존 동결 fixture 는 읽지도 수정하지도 않았다(범위 외).

## 8. 산출물 목록 (`/workspace/downloads/d03-p2r6-a-finance-identity-20261229/`)

- `00-R6A-REPORT.md`(본 보고서), `r6a-from-r5g.patch`
- `docs/ZE-01-18-contract.md` — ZE 전건 매핑·방어 근거
- `scripts/`: `ze_repro.mjs`, `run_full_tests.sh`, `ze_egress_guard.mjs`, `run_r6a_mutations.py`, `golden63_hashes.mjs`
- `results/`: `pre-fix-ze.json`, `post-fix-ze.json`, `designated-regressions.json`, `golden63-post.json`, `golden63-compare.json`, `full-node-test-summary.json`, `mutations-r6a.json`, `boundary-and-fingerprints.json`
- `logs/`: `pre-fix-ze.tap`, `post-fix-ze.tap`, 지정 회귀 13개 TAP 로그, 전체 시험 4분할 로그·meta·실패 이름 목록, `golden63.log`, `tsc-build.log`, `tsc-api.log`, `build-api.log`
- `SHA256SUMS.txt` (비순환 — 자기 자신 제외, `sha256sum -c` 전건 OK)
