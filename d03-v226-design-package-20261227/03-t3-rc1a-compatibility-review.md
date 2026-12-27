# 03 — T3 RC1-A 관측 초안 인터페이스 호환성 검토 · `EXT-AUDIT-004` B+ 부록 설계

- 작성: 2026-12-27 KST · 트랙 B · **읽기 전용 인터페이스 점검** (정식 T3 실행·패키지 동결·기대값 확정 아님)
- 대상: 외부 감사 v8.16 §13 `RC1-A` 3블록(`adapters/public-observer.mjs`, `observation/snapshot.mjs`, §13.3 자체시험 초안) · §14 `EXT-AUDIT-004`
- 기준선: 동결 `dist-v225.mjs` — 662,382 B · SHA256 `fdcbc73cdb48eb62ec021b933982b394ac370c51611912304d10f2f4d6d0595f` · Node v22.14.0(`/workspace/.tools/node22/bin/node`) · 236 R2(`t3-inputs/`) · 파서 계약(`product-parser-interface-contract.md`)
- 방법: v8.16 첨부 원문의 코드 펜스를 **한 글자 그대로** 임시 폴더(`/workspace/.tmp/d03_v226_t3check/rc1a/`)에 추출 → `node --check` → 자체시험 실행 → 동결 dist를 **읽기 전용 동적 import**해 합성 문서 8종(가상 법인·가상 금액)으로 공개 스키마·관측 경계 대조. 제품·시험 원본·기존 증거 수정 0. 임시 폴더는 종료 시 삭제.

---

## 1. 한눈 판정

| 항목 | 판정 | 근거 |
|---|---|---|
| `public-observer.mjs` — 로딩·지문·파서 export | **호환(MINOR 보완)** | 지문 일치·`parseReportDocumentHtml` 동작·`structured` 루트 확인 ✓. 오류 코드 없는 경로(ENOENT·`STRUCTURED_ROOT_MISSING`·`INVALID_HTML_FIXTURE`)의 러너 매핑 필요, 시험 후 지문 재확인 함수 없음 |
| `snapshot.mjs` — 공개 필드 스냅샷 | **부분 호환(보완 필요)** | 236 §3.5.3이 요구한 관측 필드 19경로는 **전부 덮음**. 그러나 `structured` 64키 중 **14키만**(첨부 문서 66키 중 14) 덮고 50키 미포함, `recipientDetails[]` 8키 중 4키, `treasuryBondAcquisition/Sale` 17/19키 중 각 2키, 배열 9개 중 2개만 추적 |
| §13.3 자체시험 초안 | **구문 정상·형식 미충족** | `node --check` 3/3 OK, **잘림 없음**(닫는 펜스 정상). 파일이 `observation/`에 있을 때만 exit 0(루트에 두면 `ERR_MODULE_NOT_FOUND`). 236 §3.7의 ≥10케이스·종료 코드·케이스별 집계 형식 아님(단언 6개, 첫 실패에서 중단) |
| `EXT-AUDIT-004` | **부록 설계 완료** | §4에 `ReviewGateSummary`와 결정 규칙·236 매핑·`--no-gate` 차단 규칙 제시 |
| T3 정식 패키지 동결·실행 | **미수행(범위 밖)** | RC1-A는 미완성 참조 코드(전체 패키지 아님). 362 회신 없음 |

---

## 2. RC1-A 추출본 지문·구문 검사 (기록)

| 블록(v8.16 §) | 추출 파일(임시) | 줄/바이트 | SHA256 | `node --check` |
|---|---|---:|---|---|
| §13.1 | `rc1a/adapters/public-observer.mjs` | 62줄 / 1,560 B | `9f31345e980e154226357db978d34efb6e692c1f7d53f9e75577c0fbf2d1940c` | OK |
| §13.2 | `rc1a/observation/snapshot.mjs` | 198줄 / 3,859 B | `8fb30bb656281808e2d461e7b383a815038f85720adbadf7c1d5e8830123a64a` | OK |
| §13.3 | `rc1a/selftest.mjs` | 87줄 / 1,532 B | `eabbbdf39c369dd553497cfe5fdaedc372c859635ef76c5e2860d351eaba5305` | OK |

- 첨부 원문 줄 범위: §13.1 = 973–1036행, §13.2 = 1044–1243행, §13.3 = 1267–1355행. **세 블록 모두 닫는 펜스 정상** — §13.3은 `assert.equal(subscribers.fieldPresent, true);` 뒤 ` ``` `로 끝남(파일 끝 잘림 없음).
- 자체시험 실행 결과: `rc1a/selftest.mjs` 그대로 → `ERR_MODULE_NOT_FOUND …/rc1a/snapshot.mjs`(exit 1). `snapshot.mjs`와 같은 `observation/`에 두고 실행 → **exit 0(PASS)**. 원인은 import `./snapshot.mjs`가 파일 위치 상대이기 때문(§13.3은 배치 경로를 명시하지 않음).

---

## 3. 동결 dist-v225 실측 대조 (합성 문서 8종)

합성 문서: minimal(`<DOCUMENT><P>안내</P></DOCUMENT>`) · cb(전환사채 결정) · debtProspectus(채무증권 신고서) · rightsWithShares(대상자표+배정주식수 열) · rightsNoSharesCol(열 없음) · rightsEmptySharesCell(빈 셀) · attachmentOnly(`<!-- ATTACHMENT_ONLY -->`) · treasuryAcquire(자기사채 취득 결정). 실제 회사명·접수번호 없음.

### 3.1 확인된 사실(실측)
- `loadFrozenParser(dist)`: `distSha256` 일치, `distBytes=662382`. `parser.parse(html,null)` → `parsed`에 own `structured` 객체(비배열) 존재. 빈 문자열 → `TypeError: INVALID_HTML_FIXTURE`(`gateExitCode` 없음). 숫자 `receiptNo`(123) → throw 없음.
- 지문 불일치 파일 → `Error: BASELINE_SHA_MISMATCH`, `gateExitCode=3`, `actualSha256` 부착(확인). 없는 파일 → `ENOENT`(`gateExitCode` 없음, 확인). `PARSER_EXPORT_MISSING`(2)·`STRUCTURED_ROOT_MISSING`는 소스 정독으로만 확인(지문 게이트 때문에 합성 모듈로 실행 불가 — 미실행).
- `structured` 키 수: minimal·cb·debtProspectus·rights 3종·treasuryAcquire **64개**(minimal과 cb의 키 순서 동일). attachmentOnly **66개**(추가 `attachmentOnly`·`attachmentNames`).
- `recipientDetails[0]` own 키:
  - shares 열 있음: `name, investmentAmount, investmentRatio, largestShareholder, representative, relationship, shares, financials` (8키, `shares` number)
  - shares 열 없음/빈 셀: `shares` **own property 없음**(7키, `Object.hasOwn=false`) — 파서 계약 §4.2와 일치
  - 위 3종 모두 `fundLabel` 없음(선택 키).
- `treasuryBondAcquisition` own 키 17개(`issueRound, bondName, issueDate, issuanceMethod, faceValue, acquisitionAmount, postAcquisitionBalance, initialIssueAmount, acquisitionReason, futurePlan, fundingSource, acquisitionMethod, acquisitionDate, paymentDate, conversionPrice, maturityDate, sellers`), `treasuryBondSale` own 키 19개(`…, faceValueFromTargetRow, initialBondAmount, saleAmount, salePurpose, receiptDate, lowestAdjustmentPrice, convertibleShares, sharesRatio, acquisitionCost, corporateEntities, buyers`).
- 최상위 배열 9개: `priceAdjustmentNotice, correctionTableItems, outstandingBonds, corporateOwners, subscribers, recipientDetails, useOfFundsItems, useOfFundsTranches, invariants`. 최상위 객체 6개: `priceAdjustment, conversionExercise, issuanceResult, treasuryBondAcquisition, treasuryBondSale, corporateEntities`.
- `snapshotPublicFields(parsed)` 출력: 일반 문서 `fields` **14개**(스칼라 10 + 취득·매도 신원 4), 대상자 1명 문서 `fields` 19개(+ `recipientDetails[0].name/shares/investmentAmount/investmentRatio`·`subscribers[0]`), `arrayStates` 2개. **최상위 커버 14/64** → 미커버 **50키**(attachmentOnly 52키).
- `inspectField` 경계: 0 보존(`actualKind:"value", actual:0`) ✓ · null → `{actualKind:"null", fieldPresent:true, rawKind:"null"}` ✓ · own `undefined` → `{actualKind:"missing", actual:null, fieldPresent:true, rawKind:"undefined"}` ✓ · 중첩 경로 부재 → `missingAt:1` ✓.
- 예외 경로(확인): 객체 말단 → `NON_ATOMIC_OBSERVATION`; `NaN` → `NON_FINITE_OBSERVATION`; 희소 배열 → `SPARSE_ARRAY:recipientDetails:0`; `snapshotPublicFields({})`(structured 없음) → **코드 없는 `TypeError`**(`Cannot convert undefined or null to object`).

### 3.2 호환성 결함·누락 목록

| ID | 위치 | 내용(실측) | 영향 | 보완 제안 |
|---|---|---|---|---|
| **B-1** | `snapshot.mjs` `scalarKeys`·`treasuryKeys`·recipient 필드 | 최상위 64키 중 14키만 관측. 미커버 50키에 `invariants`, `outstandingBonds`, `correctionTableItems`, `useOfFundsItems/Tranches`, `corporateOwners`, `issuanceResult`, `conversionExercise`, `priceAdjustment`, `corporateEntities`, `lowestAdjustmentPrice`, `maturityDate`, `couponRate` 외 다수. `attachmentOnly/attachmentNames`(66키 문서) 미커버 | T3 그룹 1~8 중 이 필드를 단언하는 시험은 관측 경로 부재(INVALID/미관측) | 236 §3.2 항목 형태 전수 + 236 §5 시험별 fieldPath를 레지스트리로 선언(아래 B-1a/b/c) |
| **B-1a** | `recipientDetails` 필드 4개 | `largestShareholder`·`representative`·`relationship`·`financials`·(선택)`fundLabel` 미관측. `financials`는 null 또는 객체 | EXT-V225-11A·ADV 계열에서 대상자 관계·재무를 단언 시 누락 | 4키 추가 + `financials`는 하위 경로(`financials.equity` 등) 또는 원자 예외 처리(객체 말단 → 명시적 `object` kind). `fundLabel`은 `Object.hasOwn`로 존재 여부만 |
| **B-1b** | `treasuryBondAcquisition/Sale` | 각 2키(`issueRound`,`bondName`)만 관측. 17/19키 중 나머지 미관측(사건 존재 판정 근거인 `faceValue`·`acquisitionAmount`·`acquisitionDate`·`saleAmount`·`buyers.length` 등) | R1·EXT-ADV-14/15 시험의 사건 존재·금액 단언 불가 | 사건 필드(최소 `faceValue`,`acquisitionAmount`,`acquisitionDate`,`saleAmount`,`buyers` 길이) 경로 추가. `sellers/buyers/corporateEntities`는 배열/객체 → 배열 길이·존재만 별도 기록 |
| **B-2** | `arrayStates` | 2배열만 추적, 엔트리에 `actual`·배열 원소 값 없음(`{fieldPath,actualKind,fieldPresent,rawKind,length}`). 빈 배열(`subscribers:[]`)이면 원소 fieldPath 자체가 없어 "길이 0" 단언은 `arrayStates.length`로만 가능 | 배열 「빈 상태 vs 누락 vs null」 단언은 가능하나, 길이 비교 단언은 평가기 규약 필요 | 평가기 규약에 배열 길이 비교(`arrayStates.length`, 236 필수 키 불변)를 명시. `arrayStates` 엔트리에 `length:null` vs `0` 구분 유지 |
| **B-3** | `public-observer.mjs` | 러너가 시험 후 지문을 재확인하는 함수 없음(§13.1 문구는 요구하지만 코드 부재) | 동결 무결성 사후 확인 불가 | `verifyFingerprint()` 추가(같은 `V225_DIST_SHA256` 비교, 불일치 `gateExitCode=3`) + runner가 finally에서 호출 |
| **B-4** | `public-observer.mjs` 오류 경로 | `ENOENT`(파일 없음)·`STRUCTURED_ROOT_MISSING`·`INVALID_HTML_FIXTURE`에 `gateExitCode` 없음; `PARSER_EXPORT_MISSING`만 2 | 236 §3.4 종료 코드(2/3)로 매핑하지 않으면 러너가 비정규 종료 | 러너 매핑표(§3.3) 또는 오류에 `gateExitCode` 부여 |
| **B-5** | `snapshot.mjs` 루트 검증·예외 코드 | `parsed.structured` 미존재 시 원시 `TypeError`(코드 없음). `inspectField`는 비원자 말단·NaN·희소 배열에서 throw(설계 의도) — 다만 `financials`처럼 실제 객체 말단을 관측에 추가하면 throw | 평가기 INVALID 코드로 분류 안 됨 | `snapshotPublicFields` 첫머리에서 `STRUCTURED_ROOT_MISSING` 보호 + 객체 말단은 `inspectField`의 `NON_ATOMIC_OBSERVATION`을 러너가 `INVALID(NON_ATOMIC_OBSERVATION:<path>)`로 기록 |
| **B-6** | `selftest.mjs` | 아래 §5 참조(형식·경로·커버리지) | 236 §3.7 미충족 | `runner/selftest-t3.mjs` 형식으로 재작성(10케이스 이상) — 단 RC1-A는 초안이므로 외부 감사자 몫, 피클 호환 기록만 |

### 3.3 오류 → 러너 종료 코드 매핑(제안, 236 §3.4 준거)
| 상황 | 236 | 제안 |
|---|---|---|
| 기준선 SHA 불일치(`BASELINE_SHA_MISMATCH`, `gateExitCode=3`) | exit 3 | 그대로 3 + `INVALID(BASELINE_SHA_MISMATCH)` |
| dist 파일 없음(`ENOENT`) | exit 3(사용법/설정) | 3 |
| 파서 export 없음(`PARSER_EXPORT_MISSING`, 2) | exit 2 | 2 + `INVALID(PARSER_EXPORT_MISSING)` |
| `parsed.structured` 루트 이상 | exit 2 | 2 + `INVALID(STRUCTURED_ROOT_MISSING)` |
| 잘못된 HTML 픽스처·관측 비원자/비유한/희소 | exit 2 | 2 + `INVALID(<code>:<path>)` (픽스처 자체 결함은 패키지 INVALID) |
| 시험 후 지문 불일치 | exit 2/3 | 3(기준선 무결성) 또는 2 — Codex R3 확정 필요 |

---

## 4. `EXT-AUDIT-004` B+ 부록 설계 초안 — 실행 게이트와 정확성 판정 분리

236 R2는 수정하지 않고 **B+ 부록**으로 얹는다(파일명 예: `contracts/review-gate-appendix.md`). 러너 결과 JSON 최상위에 `reviewGate` 객체를 **추가**한다(기존 키 불변·추가 필드).

### 4.1 타입(v8.16 원문 유지 + 부록 보조 필드)
```ts
interface ReviewGateSummary {
  executionGate: 0 | 1 | 2 | 3;               // 236 §3.4 gateExitCode와 동일 규칙 (process 종료 코드 아님)
  accuracyVerdict: "PASS" | "BLOCK" | "INCOMPLETE";

  scoredTargetCount: number;                  // scored=true && isTargetAssertion=true
  failedTargetCount: number;                  // 위 중 passed=false
  heldTargetCount: number;                    // expectationType∈{POLICY_PENDING, INSUFFICIENT_EVIDENCE} → scored=false
  missingRequiredGroups: string[];            // assertion-map.coverage/필수 그룹 대비 실행·채점 누락 그룹
  collectionOnly: boolean;                    // --no-gate로 실행됨

  // 부록 보조(안정화용, 선택)
  totalTargetCount: number;                   // 전역 유니크 목표 단언 수
  invalidCount: number;
  ancillaryFailCount: number;
  reasons: string[];                          // 기계 판독 사유 코드
  formalAcceptance: boolean;                  // 아래 합격 술어
}
```

### 4.2 결정 규칙(우선순위 — 위에서 먼저 맞는 것)
| 순 | 조건 | `executionGate` | `accuracyVerdict` | `reasons`(예) |
|---:|---|---|---|---|
| 1 | 기준선 해시 불일치·dist 파일 없음 | 3 | **INCOMPLETE** | `NOT_EXECUTED`, `BASELINE_SHA_MISMATCH` |
| 2 | INVALID ≥ 1 (패키지·평가기·관측 경로 오류) | 2 | **BLOCK** | `INVALID_PRESENT` |
| 3 | `failedTargetCount > 0` | 1 | **BLOCK** | `TARGET_FAILED` |
| 4 | `--no-gate`(`collectionOnly=true`) | 0/1/2(계산값) | **INCOMPLETE** | `COLLECTION_ONLY` |
| 5 | `totalTargetCount === 0` 또는 `scoredTargetCount === 0` | 0/1 | **INCOMPLETE** | `NO_SCORED_TARGETS` |
| 6 | `missingRequiredGroups.length > 0` | 0/1 | **INCOMPLETE** | `MISSING_REQUIRED_GROUPS` |
| 7 | `heldTargetCount > 0` (모든 시험 HELD 포함) | 0/1 | **INCOMPLETE** | `HELD_TARGETS_PENDING` |
| 8 | `ancillaryFailCount > 0` && `failedTargetCount === 0` | 1 | **INCOMPLETE**(PASS 아님) | `ANCILLARY_FAILED_ONLY` |
| 9 | 그 외(0 FAIL·0 INVALID·0 HELD·필수 그룹 완전·채점 목표 > 0·gate 모드) | 0 | **PASS** | — |

- `executionGate`는 **236 `summary.gateExitCode`와 항상 같다**(별도 계산 금지). `--no-gate`에서는 프로세스 exit 0이어도 `executionGate`는 계산값(1/2)을 보존하고 `collectionOnly=true`를 세운다.
- **`formalAcceptance`**: `executionGate === 0 && accuracyVerdict === "PASS" && collectionOnly === false && missingRequiredGroups.length === 0 && heldTargetCount === 0 && scoredTargetCount > 0 && failedTargetCount === 0`. 이 값이 `true`일 때만 「정식 합격 근거」로 쓴다. 단독 `--no-gate` 실행은 값과 무관하게 `collectionOnly=true`라 불허(정식 판정이 필요하면 `--no-gate` 없이 재실행).
- **필수 그룹**: `assertion-map.json.coverage`의 요구 ID(§5 그룹 1~10) → 매핑 그룹. `--only=<GROUP>` 실행 시 누락 그룹이 `missingRequiredGroups`에 채워지고 verdict는 `INCOMPLETE`(부분 실행은 합격 근거가 아니다).
- **HELD**: `expectationType ∈ {POLICY_PENDING, INSUFFICIENT_EVIDENCE}`(236 §4) → `scored:false`, `passed:null`, `heldTargetCount`에 포함. **HELD 100%**(`scoredTargetCount===0 && heldTargetCount===totalTargetCount`)는 규칙 5로 INCOMPLETE.
- **부가 단언 실패**: 236 §3.4 exit 1(FAIL)이므로 `executionGate=1`; `accuracyVerdict`는 PASS로 두지 않는다(규칙 8). 목표 실패가 없으면 BLOCK은 아니므로 INCOMPLETE로 표기(정책 확인 대상 — Codex R3 확정). 변이 검출 판정(§3.5.4)은 종전대로 목표 단언만.
- 예시: (a) PASS 0·FAIL 0·INVALID 0·HELD 20 → `executionGate 0 · accuracyVerdict INCOMPLETE(HELD_TARGETS_PENDING) · formalAcceptance false` (v8.16의 핵심 반례). (b) FAIL 3·INVALID 0 → `1 · BLOCK`. (c) INVALID 2 → `2 · BLOCK`. (d) 전부 PASS·HELD 0 → `0 · PASS · formalAcceptance true`. (e) `--no-gate` 전부 PASS → `0 · PASS?` → 규칙 4 우선으로 `INCOMPLETE(COLLECTION_ONLY)`.

### 4.3 236 R2와의 접합(수정 없음)
- `summary.gateExitCode` 그대로 `executionGate`로 복사.
- `assertion-map.json`에 부록 필드 `requiredGroups`(그룹 ID 배열)와 각 `assertions[].scored`(§4 태그에서 파생)를 추가 — 236 필수 키 불변.
- `runner/selftest-t3.mjs`에 §4.2 표 케이스 추가(HELD 100%·`--no-gate`·필수 그룹 누락·부가 실패만) — 236 §3.7의 (g)(i)와 겹치지 않게.

---

## 5. §13.3 자체시험 초안 — 구문·누락 기록

| 항목 | 결과 |
|---|---|
| 구문 | `node --check` OK (3파일) |
| 파일 끝 잘림 | **없음** — 닫는 펜스 정상, 마지막 단언 `assert.equal(subscribers.fieldPresent, true);` |
| 실행 경로 | `observation/`에 함께 둘 때만 PASS(exit 0). 루트 배치 시 `ERR_MODULE_NOT_FOUND ./snapshot.mjs` |
| 단언 수·범위 | 6단언: `fundingAmount=0` value · `foreignAmount` null kind · `conversionPrice` missing(fieldPresent false) · `issuePrice` rawKind undefined · `recipientDetails[0].shares` 0·fieldPresent true · `recipientDetails[1].shares` missing·fieldPresent false · `subscribers` arrayStates length 0·fieldPresent true |
| `subscribers` 단언 | `snapshot.arrayStates.find(x => x.fieldPath==="structured.subscribers")` — 샘플에 `subscribers:[]`가 own array로 있을 때만 성립(없으면 `undefined.length` TypeError). `actualKind`·`rawKind:"array"`·비어 있지 않은 배열은 단언하지 않음 |
| 누락 | ① 236 §3.7 형식(≥10케이스, (a)~(j), PASS/FAIL/INVALID 종료 코드, 케이스별 요약) 아님 — `node:assert` 직접 호출로 첫 실패 시 즉시 중단 ② treasury 객체 경로(실제로는 항상 own null로 존재 — 샘플엔 없음) 미검증 ③ `NON_ATOMIC_OBSERVATION`·`NON_FINITE_OBSERVATION`·`SPARSE_ARRAY`·`INVALID_FIELD_PATH`·`loadFrozenParser` 지문 불일치(3) 미검증 ④ `rawKind` boolean/string·null 구분 미검증 ⑤ `arrayStates`의 `recipientDetails` 엔트리 미검증 ⑥ 배열 길이>0 원소 경로(`subscribers[0]`) 미검증 |

---

## 6. 미확인·비범위·정리

- 정식 T3 실행·패키지 동결·기대값 고정·Codex 362 회신 대조는 이 작업 범위 밖(미수행).
- `PARSER_EXPORT_MISSING`(gateExitCode 2)·`STRUCTURED_ROOT_MISSING` 경로는 소스 정독만(지문 게이트로 합성 모듈 실행 불가).
- 실제 공시 코퍼스 성능·메모리·21개 실제 문서의 `snapshotPublicFields` 커버리지는 미측정(합성 8종만).
- 임시 폴더 `/workspace/.tmp/d03_v226_t3check/`는 작업 종료 시 삭제하고, 동결 dist·`/workspace/dart` HEAD 불변은 최종 보고에 기록한다.
- 이 문서는 외부 감사자·Codex가 아니라 **피클의 호환성 검토 기록**이며, RC1-A 코드를 수정·동결하지 않았다. 보완(B-1~B-6)은 다음 T3 개정(R3) 요청 재료다.
