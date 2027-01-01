# EXPECTATION_CONFLICT — D-03 v2.2.8 선동결 시험 기대 충돌 이력

- 작성: 2026-12-27 KST · 승인 `#173228` (`D-03 v8.22 §16`)
- 원칙: **기존 45시험(`frozen-spec.json`·`frozen-spec-v2.json`)과 `frozen-v821-spec.json` 34시험, 기존 실행 결과, R3 원본은 한 글자도 수정·삭제·완화하지 않는다.** 아래 충돌은 원본을 그대로 둔 채 이 문서에 이력으로 남기고, 보완 시험을 `frozen-v228-spec.json` · `bluemtec-v228-spec.json` 에 **새로 선동결**한다.
- 지문: `frozen-v821-spec.json` `39951e67a4c6534d7a0e9c994306fd61b33bce65e44ba1f9e5f71c102f68fc4c` (50,151 B, 무수정)
  · `frozen-spec.json` `642ca691…a199c` · `frozen-spec-v2.json` `21a22f64…8d28f6` (무수정)
  · R3 fixture `r3-blueemtech-ipo-floor.xml` `8877232839bebfc83fb56f23704db3cb12a9e45610bc66b61cc3d3d745d5516c` (795 B, 무수정)
  · baseline 실행 결과: `pre-v228-baseline.json`

---

## 1. PRF-05 — `7행·3항목` 을 현재 공모 정답으로 고정한 충돌 (EXT-V821-01 · BLOCKER)

| 항목 | 내용 |
|---|---|
| 원본 시험 | `frozen-v821-spec.json` `PRF-05` (`downstreamMerge`, `PRECOMMITTED`, `required:true`) |
| 원본 기대 | `normalPreserved: {recipientRows: 7, subscribers: 3}`, `contaminationResidual: 0`, `mergeResultExplicit: true` |
| 충돌 근거 | Track A 원문 조사(`02-hypercorp-table222-full-audit.md`): v227 의 7행·3명은 하이퍼코퍼레이션 표222(**[제3자배정 유상증자 신주배정 대상자 변동내역]**, 2025-06-27 결정의 **과거 사건**)의 과거 이력에서 유입된 결과다. idx0~2 의 370·370·350억은 5명·5명·4명 공유 **GROUP_TOTAL**(개인 금액 아님), TR2~5 등 **11행은 v227 리더가 누락**했다. 즉 7행·3항목은 기존 오염 필터를 거친 **입력 특성**일 뿐, 현재 공모(보통주 7,700,000주 × 2,655원 = 20,443,500,000원)의 정답이 아니다. |
| v227 실측 | 기존 오염 객체(v226 출력 저장 모사: 10행·6항목, 오염 3행+3항목)에 v227 교정 출력(7행·3항목)을 증분 병합 → **10행·6항목·오염 잔존 6**(3행+3항목) 유지, 옛 미환산 금액 유지, `guard.applied []`·`clearedRecipients false` → `normalPreserved.recipientRows 10`, `subscribers 6`, `contaminationResidual 6` **FAIL**. |
| 처리(원본 보존) | `PRF-05` 는 원본 그대로 보존(사후 수정·폐기 없음). 아래 두 시험으로 **분리 선동결**. |

### 분리 시험 (frozen-v228-spec.json)

| ID | 목적 | 기대 요지 | v227 |
|---|---|---|---|
| **PRF-05A** | 기존 v227 출력으로 **병합 입력 정책만** 검증 — 7행·3항목은 입력 특성(정답 아님) | 병합 결과 7행·3항목·오염 잔존 0·정상 보존·옛 금액 교체·병합 결과 명시(`mergeResultExplicit`) | FAIL (10행·6항목·잔존 6·미명시) |
| **PRF-05B** | **실제 원문 업무 계약 종단 검증**(보존 zip `20260513000874.zip` `58a26fae…8a90`) | 표222의 현재 사건 기여 0(현재 대상자·subscribers 0), 표222 **18행 이력 별도 보존**(고유 7명·물리 금액 셀 7·GROUP_TOTAL 3/INDIVIDUAL 4·그룹 370/370/350억·개별 296/296/150/150억), 현재 공모 20,443,500,000·2,655원·7,700,000주 유지, 현재 회차 NOT_APPLICABLE(no-round, eventId `15회` 금지), 1,982억 대사 금지 | FAIL (7행 전부 표222 유입, eventId `EQUITY:15회`, 이력 구조 없음) |

- `PRF-05A` 의 7행·3항목은 "기존 v227 병합 입력의 특성"으로만 쓰이며 현재 공모의 정답으로 승격하지 않는다.

---

## 2. CONT-01 — 모양만 같은 표의 무조건 CONTINUE 기대 충돌 (EXT-V821-03 · MAJOR)

| 항목 | 내용 |
|---|---|
| 원본 시험 | `frozen-v821-spec.json` `CONT-01` (`recipientDoc`, `PRECOMMITTED`) |
| 원본 기대 | 두 번째 표(머리글 없음) `secondTableDecision: "CONTINUE"`, `secondTableContinuationEvidenceIncludes: ["column-role-shape-matches","same-column-count"]`, 2행 `[1,000,000,000, 2,000,000,000]` |
| 충돌 근거 | v8.22 §5 EXT-V821-03: 입력 두 표에는 페이지 연속·동일 구획·원문 연결 신호가 전혀 없고, **열 수 동일 + 이름처럼 보이는 문자열 + 숫자 두 개 + `구분` 같은 금지 라벨 아님** 만으로 CONTINUE 를 확정한다. 이 구현은 정상 연속표·다른 투자자의 별도 사건·관계회사 현황 등 업무 의미를 구분하지 못한다 — 명시적 연속성 근거가 없으면 미확정 처리 방향이 안전하다. |
| v227 실측 | `CONT-01` 입력: `CONTINUE`·2행 — `continuationEvidence` 가 `["column-role-shape-matches","same-column-count"]` 뿐(연속 근거 토큰 0, `sameSection` 불가). v8.21 Track C 사전 관찰과 동일. |
| 처리(원본 보존) | `CONT-01` 원본 무수정 보존. 보강 시험 5건을 아래와 같이 선동결. |

### 보강 시험 (frozen-v228-spec.json)

| ID | 입력 신호 | 기대 | v227 |
|---|---|---|---|
| **CONT-01R** | 동일 각괄호 구획 제목 `[제3자배정 대상자 배정 내역]` + 둘째 표 `[제3자배정 대상자 배정 내역] (계속)` | CONTINUE·2행 `[1e9, 2e9]` · 근거에 `same-section` 류 명시 연속 토큰 포함 | PASS (same-section 기록) |
| **CONT-01R2** | 같은 구획의 **페이지 연속 표제** `제3자배정 대상자 배정 내역 (계속)` (각괄호 없음) | CONTINUE·2행 `[1e9, 2e9]` · 근거에 `page-continuation` 류 명시 연속 토큰 포함 | FAIL (SEPARATE·1행) |
| **CONT-01N** | **감사 원문 예시**: 명시 연속 신호 전무, 동일 물리 모양(3열·이름형 `가상파트너스`·숫자 2개) | `UNRESOLVED`/`SEPARATE`·1행·승격 금지 | FAIL (CONTINUE·2행) |
| **CONT-01D** | 동일 모양이지만 **다른 사건 표제** `[제1회 …]` vs `[제2회 …]` | `SEPARATE`/`UNRESOLVED`·1행·eventId 상이 | PASS (SEPARATE) |
| **CONT-08B** | 원본 `CONT-08` 의 둘째 표 첫 칸 `구분` 을 데이터처럼 보이는 `가상파트너스` 로 교체 | `UNRESOLVED`/`SEPARATE`·1행·승격 금지 (역할 라벨 필터 의존 금지) | FAIL (CONTINUE·2행) |

---

## 3. PRF-10 — 산술 검증 유지 · 업무 대사 분리 (EXT-V821-02 · MAJOR)

| 항목 | 내용 |
|---|---|
| 원본 시험 | `frozen-v821-spec.json` `PRF-10` (`amountDisplayConsistency`) — **원본 그대로 유지**(변경 없음) |
| 원본 기대 | 7행 합 `198,200,000,000원` = 표시 `1,982억원`(≠ `198.2억`), `ratioToFunding: "969.5%"` (≈ 204.435억 대비) |
| 계층 구분 | 산술/표시 시험은 PASS 유지하되, 이 비율을 **업무 대사 결과로 반환하면 안 된다**(다른 사건·범위 금액의 대사는 `NOT_COMPARABLE`). |
| v227 실측 | 산술 PASS(198,200,000,000원 · `1,982억원` · `969.5%`). `resolveTargetAllocation` 에 과거 7행(표222·eventId 과거) vs 현재 fundingAmount 20,443,500,000 입력 → `reconciliation:"mismatch"`·`conflictKind:"aggregate-sum"`·7행 전원 `valid`/`CONFIRMED` → **PRF-10B FAIL**. |
| 추가 시험 | **PRF-10B** (`reconciliationNegative`): `reconciliation` 은 `NOT_COMPARABLE`(또는 동등 토큰) 이어야 하고 `match`/`mismatch` 금지, 비교 불가 원인 코드 필수, 비율 확정 금지. |

---

## 4. CONT-03 · CONT-04 — 기존 불일치 보존 (기대 변경 없음)

| ID | 원본 기대 | v227 실측 | 처리 |
|---|---|---|---|
| `CONT-03` | 2행 `[1,000,000,000, 20,000,000]`, secondTableDecision `CONTINUE` (둘째 표 자체 `(단위: 백만원)` 선언) | **1행** `[1,000,000,000]` (둘째 표의 단위 행에서 `pushRecipientFromRow` break), 경계 로그 `CONTINUE` → **FAIL** | 불일치 그대로 보존(원본 기대 무수정, v8.22 §16 [1] "CONT-03·04 기존 불일치 결과 유지"). v2.2.8 구현 합격 시 해소된다. |
| `CONT-04` | `firstRowAmount 1,000,000,000`, `thirdTableDecision` `UNRESOLVED`/`SEPARATE`, `thirdTableRowsPromoted false` | **2행** `[1,000,000,000, 2,000,000,000]` (미확정 표 경유 뒤 첫 표의 `previousEvidence` 로 셋째 표 `CONTINUE`·승격) → **FAIL** | 동상 보존. |

---

## 5. R3-original — 블루엠텍 기존 기대 10,500원 충돌 (v8.22 §14 · §16 [9])

| 항목 | 내용 |
|---|---|
| 원본 | `manifest.json` `R3-blueemtech-ipo-floor.expected`: `{fundingAmount: 15000000000, conversionPrice: 10500, lowestAdjustmentPrice: null}` · 795 B fixture · `repro-corpus.test.mjs` L115–120 — **무수정 보존** |
| 충돌 근거 | Track F 원문 조사: `10,500원`은 **과거 제2회 사모 CB의 조건부 리픽싱 반영 전환가액**(15,000×70%, 원문 4335행 유일), 현재 보통주 일반공모(기명식보통주 1,400,000주·15,000원 기준 21,000,000,000원)의 전환가격이 아니다. `15,000원`은 공모희망가액 하단, `10,692원`은 과거 제2회 CB 최초 전환가격, 원문에 `최저 조정가액` 용어 0회. 공개 `conversionPrice` 는 현재 사건·대상 증권 스코프(scope "security") 이므로 주식 공모에서 과거 CB 가격 투영은 계약 위반. |
| v227 실측 | 795 B fixture `conversionPrice: null`(내부 `undetermined / scope-unproven:event+security`, trace 에 `10500 eligible` 후보 보존), `lowestAdjustmentPrice: null` → 기존 R3 기대 `10500` 과 불일치 → **기존 실패 이력 유지**. |
| 처리(원본 보존) | `R3-original` 로 실패 이력 보존 기록(수정·완화 금지). 아래 분리 시험 5건 신규 동결(`bluemtec-v228-spec.json`): `R3-current-projection`(현재 보통주 공모 `conversionPrice: null`), `R3-historical-cb`(10,692·과거 2회 CB), `R3-conditional-refixing`(10,500 조건부·최저조정가액 승격 금지), `R3-offering-price`(15,000 공모희망가 하단), `R3-positive-control`(현재 증권이 전환권 있는 제3회 CB — `conversionPrice 8,500`·`lowestAdjustmentPrice 7,650` 정상 추출). |

- 기존 R3 시험 기대 변경·CI 수락 지위 변경은 **별도 정책 승인 전 금지**(v8.22 §16 [9]).

---

## 6. 변경하지 않은 것 (확인)

- `frozen-spec.json`·`frozen-spec-v2.json`(45시험) · `frozen-v821-spec.json`(34시험): SHA 전후 동일.
- `manifest.json` R3 기대 · 795 B fixture · `repro-corpus.test.mjs`: SHA 전후 동일.
- `dist-v227.mjs`(`aadce063…1d3608`) · `dist-v227-internal.mjs` · v227 하류/서비스/프로브 번들 · `dist-v226.mjs` · `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223`: 전후 동일 (`pre-v228-baseline.json` `protectedArtifactsUnchanged`).
