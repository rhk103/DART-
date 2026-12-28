---
title: "D-03 P2-C 회차·금액 물리 신원·후보 근거 전달 구조 교정 보고"
work_id: "D-03 P2-C"
approval: "#175215"
audit_basis: "외부 독립 기술감사 v8.30 (EXT-P1-04~07, D03-FU-03 잔여)"
date: "2026-12-28 (KST)"
product_repo_head: "rhk103/dart @ 2d06f5234018261301610ca72474a69fda299223 (무변경)"
isolated_base: "product HEAD + cumulative-diff-from-product-head.patch(53파일) + p1d-from-auths.patch(11파일) → 로컬 커밋 344c57a"
patch: "p2c-from-p1d.patch  sha256 f9841bbdc37bf5ac1c0e68f66b7d513b7948e6926289892f74750b7685c8c937"
---

# 결론 요약

- `EXT-P1-04~07` · `D03-FU-03` 잔여를 격리 작업 사본에서 **전부 교정**하고, 반례 시험 `test/d03-p2c-identity-evidence.test.mjs` **36건**을 작성했다.
  - 수정 전(기준선 빌드): **13 통과 · 23 실패** → 수정 후: **36 통과 · 0 실패**.
  - 신규 변이 10종 전부 **KILLED(10/10)**, 변이 후 원복·dist 해시 동일 확인.
  - `tsc -p tsconfig.json --noEmit` **0 오류**, `node ./build.mjs` **0 오류**, `p2c-from-p1d.patch` 깨끗한 기준선에서 `git apply --check` **OK**.
  - P1-D 회귀 시험 14/14 통과(단, `P1D-01a` 기대값 1건을 P2-C 계약에 맞게 `null → "무기명식 이권부 전환사채"`로 갱신·사유 주석 — 아래 §2.1).
  - 공개 API·OpenAPI 코드·기존 동결 골든·`downloads/d03-p1*` 무변경. `/workspace/dart` HEAD `2d06f523…`·기존 untracked(`BLOCKED.md`, `reports/`) 외 상태 무변경.
- 정책 권고안 3건(FIND-07 A안, 텔레그램·요약 B안, OpenAPI 문서화 제안)은 **격리 시안**으로만 작성했다(골든 무수정).

---

# 1. 기준선·경계

| 항목 | 값 |
|---|---|
| 제품 저장소 | `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` — 읽기 전용, 변경 없음(`git status --short`: 기존 `?? BLOCKED.md`, `?? reports/`만) |
| 격리 사본 | `/workspace/.tmp/d03_p2c/dart` (로컬 커밋 `344c57a` = product HEAD + AUTH-S 누적 패치 + P1-D 패치) — 작업 종료 시 정리 |
| 동결 증거 | `/workspace/downloads/d03-p1d-structural-fixes-20261228/p1d-from-auths.patch` sha256 `cde28d5924e3f12419b831915fb54bbf0a2152caccc4fdc909cacd9272cc7d5a` (무변경) |
| 기준선 빌드(dist) | `dart-client.mjs 27e42a0d…` (P1-D 보고와 일치), `service.mjs 09c7939c…` |
| 수정 후 빌드(dist) | `dart-client.mjs 86003691c08babde793e3eecff8cd4019271e8b282f3fdbbe8d86620c77d1b9a`, `service.mjs b94eb2e99fb83a45fdefcb38c9039c5ae3d2476ea446b156021f2d41c6e98a0e`, `recipient-projection-authority.mjs c0aa77930b4e07a7e258407cad5a3262dd1aa618fd7b7747081964a369e6516c`, `lib/power-map-edges.mjs e8206ae679d2725716dfd6895606cba992948e55d23ecc59ef4c3f6c5688eef5` |
| 금지 경계 | 공개 API/OpenAPI 변경 없음 · 기존 골든/기대값 임의 변경 없음(1건 계약 필수 갱신은 사유 명시) · 운영 DB/외부 수집/실발송 없음 · Gemini/Codex 호출 없음 |

---

# 2. 항목별 교정 내용과 수정 전/후 결과

## 2.1 EXT-P1-04 — 회차 문자열 부분 일치로 정상 발행명칭 삭제

### 원인
`service.ts applyStructuredFields` 의 회차 보류 블록이 `exactIssuanceName.includes(roundToken)` 로 **부분 문자열**을 검사해 `1회`↔`제11회`, `1`↔`제10회` 같은 무관한 회차의 정상 발행명칭 전체를 `null` 로 삭제했다. 회차 근거와 발행명칭 근거가 분리돼 있지 않았다.

### 교정
- `recipient-projection-authority.ts` 신규 공통 함수(로직 단일화, 회사·공시·회차 하드코딩 없음):
  - `roundTokenDigits(value)` — `제 3 회`/`3회`/`1-1`/`01` → 정규화 숫자 토큰.
  - `stripWithheldRoundFromIssuanceName(name, roundToken)` — 발행명칭에서 **보류 토큰과 같은 회차 번호의 회차 표기만** 경계 인식으로 분리 제거하고 나머지 증권 성격은 보존. 다른 회차 번호·회차 표기 없는 이름은 그대로 반환(부분 일치 삭제 금지).
- `service.ts` 회차 보류 블록(`withholdNewRecordRoundIdentity`):
  - `issueRound`: 값이 토큰과 같을 때만이 아니라 **구체 회차 숫자를 주장하는 미입증 회차**는 현재 회차로 공개하지 않도록 `roundTokenDigits(...) !== null` 이면 `null`.
  - `exactIssuanceName`: `stripWithheldRoundFromIssuanceName` 결과가 달라질 때만 교체(예: `제3회 무기명식 이권부 전환사채` → `무기명식 이권부 전환사채`).
- `attachment-inheritance.ts` `[첨부정정]` 상속도 같은 함수로 회차 표기만 분리(§2.2 05m).

### 수정 전/후 (시험 ID, 수정 전 → 후)
| 시험 | 수정 전 | 수정 후 |
|---|---|---|
| `P2C-04a` `1회`↔`제11회`, `2회`↔`제12회`, `3회`↔`제23회`, `1`↔`제10회`: NEW_RECORD 보류 시 발행명칭 보존 | **FAIL**(정상 명칭 전체 `null` 삭제) | PASS(명칭 보존, eventId `unknown-round`, issueRound `null`, marker UNPROVEN) |
| `P2C-04b` 동일 회차(`3회` vs `제3회 …`) 보류 시 회차 표기만 제거·증권 성격 보존 | **FAIL**(`null`) | PASS(`"무기명식 이권부 전환사채"`) |
| `P2C-04c` 정본 제목 회차 대조군 | PASS(기준선부터) | PASS |

### P1-D 시험 기대값 1건 갱신(문서화)
`test/d03-p1d-structural-fixes.test.mjs` `P1D-01a`: `draft.exactIssuanceName` 기대값 `null` → `"무기명식 이권부 전환사채"`. P1-D의 "회차 보류" 의도는 유지하되, v8.30 EXT-P1-04(정상 증권 성격·발행명칭 임의 삭제 금지)에 따라 **회차 표기만 제거**하는 계약으로 정밀화한 것이다. 주석에 근거를 적었다. 이 1건 외 P1-D 13건은 무변경 통과(14/14).

## 2.2 EXT-P1-05 — 기존 오염 사건의 자기강화 차단

### 원인
`deriveProjectionAuthorityMode` 의 `SAME_EVENT_REFRESH` 는 두 eventId 의 **가족 일치**(`sameEventProven`)만 보았다. 저장본이 `body` 유래·출처 미상·구버전(무근거) 회차여도 새 판독이 같은 회차를 다시 읽으면 `SAME_EVENT_REFRESH` 로 교체돼 오염 회차가 독립 증거처럼 자기강화됐다. `replace` 재파싱·viewer 재적용은 정체성/marker 없는 객체를 쓰거나 문맥을 덜 넘겨 같은 구멍을 다시 열었고, `[첨부정정]` 상속은 원천 structured 의 회차 근거를 보지 않고 `issueRound`·`exactIssuanceName` 을 복사했다.

### 교정
- `recipient-projection-authority.ts`:
  - `isConcreteRoundEvidence` — `no-round`/`unknown-round`/`mixed-round` 는 구체 회차 주장이 아님.
  - `deriveStoredRoundEvidence(record, storedEventId)` — 저장 `recipientProjectionMarker.roundEvidence` → `marker.withheldRoundIdentity` → 저장 eventId 토큰 순. marker 없는 구버전의 구체 회차는 **UNPROVEN**(정본 출처 입증 없음), `no-round`/`unknown-round` 는 비구체(PROVEN 상태로 통과), `mixed-round` 는 CONFLICT.
  - `ProjectionAuthorityInput.storedRoundEvidence?: RoundEvidence | null` 추가.
  - `SAME_EVENT_REFRESH` 분기: 양쪽 중 어느 쪽도 `PROVEN` 구체 회차가 아니면서 어느 한쪽이라도 구체 회차를 주장하면(`!incomingProven && !storedProven && (incomingConcrete || storedConcrete)`) → **`UNRESOLVED_HOLD`**(`same-event-round-unproven:incoming=…:stored=…`). `no-round`·`unknown-round` 끼리의 가족 일치(회차 개념 없는 유상증자 등)는 종전대로 허용. 정본(PROVEN) 구체 회차가 한쪽에라도 있으면 갱신 허용(증거 승격·정본 재투영).
- `service.ts`:
  - `StructuredProjectionContext.storedRoundEvidence?: RoundEvidence | null` 추가. `applyStructuredFields` 에서 문맥 값 또는 `deriveStoredRoundEvidence(storedRecordView, storedEventId)` 를 `deriveProjectionAuthorityMode` 로 전달.
  - REPLACE marker 생성: 새 판독이 `UNPROVEN` 이고 저장본이 `PROVEN` 이면 저장본 정본 근거를 유지(**증거 격하 금지**).
  - `refreshStoredDisclosureFromSource`: 원래 저장 레코드에서 `storedRoundEvidence` 를 파생해 첫 적용과 **viewer 보강 재적용**(`service.ts:7432`) 모두에 `storedIdentity` 와 함께 넘긴다(이전 viewer 호출은 `storedIdentity` 없이 불려 첫 적용 결과를 저장 정본처럼 봤다).
- `attachment-inheritance.ts`: 원천 structured 의 internal decisions 로 `deriveRoundEvidence(eventId, roundProvenance)` → `isConcreteRoundEvidence && confidence !== "PROVEN"` 이면 `issueRound` 상속 금지, `exactIssuanceName` 은 보류 회차 표기만 분리해 상속. 정본 회차·회차 개념 없는 서식(유상증자 등)·decisions 없는 레거시 fixture 는 종전대로 상속.

### 수정 전/후
| 경로·시험 | 수정 전 | 수정 후 |
|---|---|---|
| `P2C-05a` SAME_EVENT_REFRESH: 저장본 body 3회(출처 미표기) + 같은 본문 3회 재추출 | **FAIL**(교체·자기강화) | PASS(`UNRESOLVED_HOLD`, 저장 대상자·eventId 보존) |
| `P2C-05b` marker body/출처 미상(`null`/`legacy-unknown`) UNPROVEN 3회 + 같은 회차 | **FAIL** | PASS(3종 모두 보류·저장본 보존) |
| `P2C-05c` 저장본 unknown-round + 보류 근거(withheldRoundIdentity 3회) + 같은 unknown-round | **FAIL**(갱신) | PASS(보류) |
| `P2C-05d` 오염 3회 + 정본 제목 3회 → 증거 승격 | PASS | PASS(`SAME_EVENT_REFRESH`, marker PROVEN·title) |
| `P2C-05e` 오염 3회 + 정본 제목 2회 → 정상 교정 | PASS | PASS(`PRIMARY_EVENT_REPROJECTION`) |
| `P2C-05f` 오염 3회 + 미입증 본문 4회 | PASS(기존 FU-01) | PASS(보류) |
| `P2C-05g` 정본 제목 3회 저장본 + 미입증 본문 3회 → 증거 격하 금지 | **FAIL**(marker UNPROVEN 으로 격하) | PASS(marker PROVEN·title 유지) |
| `P2C-05h` 정본 출처 충돌: 저장 제목 3회 vs 유입 표 4회 | PASS | PASS(유입 정본 4회로 재투영, 근거 table PROVEN) |
| `P2C-05i` ANONYMOUS_RECORD_FILL: 정체성 없는 오염 저장본 (1) 본문 3회 (2) 정본 제목 2회 | **FAIL**(정상 증권 성격 삭제) | PASS(본문 3회 보류·`무기명식 이권부 전환사채`, 정본 2회는 확립) |
| `P2C-05j` SEPARATE_RECORD: 다른 문서 같은 가족(미입증/정본) | PASS | PASS(별개 레코드 이벤트 토큰 unknown-round/3회, 기존 레코드 보존) |
| `P2C-05k` replace 재파싱 등가: `storedIdentity` 만 넘김 → 미입증 재수집 차단 / `storedRoundEvidence` PROVEN 문맥 → 갱신·PROVEN 유지 | **FAIL**(빈 객체에서 교체) | PASS |
| `P2C-05l` viewer 보강 등가: 보류된 저장본에 viewer 재적용 | **FAIL** | PASS(재적용도 `UNRESOLVED_HOLD`, 저장본 보존) |
| `P2C-05m` `[첨부정정]` 상속: 미입증 원천 회차·명칭 / 정본 회차 대조군 | **FAIL**(`3회`·`제3회 …` 그대로 상속) | PASS(회차 미상속·`무기명식 이권부 전환사채`, 정본은 `3회`·`제3회 전환사채`) |
| `P2C-05n` 정정 문서 경로(같은 가족 `REVISION_HOLD`) | PASS(REVISION_HOLD 자체는 종전) | PASS(미입증·정본 모두 자동 교체 없이 보존) |

## 2.3 EXT-P1-06 — 물리 행 키 불일치의 index·이름 fallback

### 원인
`validateAmountStatusConsistency` 는 후보의 `allocationRowKey` 로 행을 찾다가 없으면(`findIndex < 0`) 곧바로 `c.index` 자리 행의 이름이 같으면 연결했다. 강한 물리 신원의 **충돌**(키 불일치·중복 키·키-이름 불일치)을 약한 신원(index·이름·상태 일치)으로 덮었다.

### 교정 (`validateAmountStatusConsistency` 재작성, L847~)
- 후보에 키가 있고 **행에 물리 키가 하나라도 있으면**(`anyRowKeyed`) 키가 유일한 연결 근거:
  - 일치 행 0개 → 위반(`물리 행 키(allocationRowKey=…)와 일치하는 recipientDetails 행이 없습니다 — 키 불일치를 index·이름으로 대체 연결하지 않습니다`), 반환(대체 연결 안 함).
  - 일치 행 2개 이상 → 위반(중복 키, 임의 선택 안 함).
  - 키 일치 1개라도 이름이 둘 다 있고 정규화 이름이 다르면 위반(키·이름 독립 근거 충돌).
- 행에 키가 하나도 없는 저장본(공통 투영기 산출물 포함)·키 없는 과거 후보 → **레거시 호환** index+이름 보조 연결(종전 동작 유지).
- 키 없는 후보가 키 있는 행에 index·이름으로 닿으면 위반(약한 신원으로 강한 신원 행 연결 금지).
- 소유권 방향: `ownership === GROUP_TOTAL | EVENT_TOTAL` 후보의 공개 상태는 `HELD` 여야 한다(개인 확정·충돌 금지).
- 다중 후보: 같은 행에 같은 공개 상태의 후보 여러 개는 허용, 상태가 다른 후보 중복은 위반.
- 기존 ①②③ 검사(상태 값·보류 행 숫자 금액 금지·후보 상태 일치·누락 후보)는 유지.

### 수정 전/후
| 시험 | 수정 전 | 수정 후 |
|---|---|---|
| `P2C-06a` 대조군: 키 미보유 레거시/저장 투영 모양(행 키 없음·후보 키 있음) | PASS | PASS |
| `P2C-06b` v8.30 반례: 키 `CURRENT-ROW-001` 행 vs 과거 키 `HISTORICAL-ROW-999` 후보(index·이름·상태 일치) | **FAIL**(통과로 오판) | PASS(키 불일치 위반) |
| `P2C-06c` 키 일치·순서 변경(index 달라도 키로 연결) | PASS | PASS |
| `P2C-06d` 중복 물리 키(같은 키 행 2개) | **FAIL**(첫 행 임의 선택) | PASS(중복 키 위반) |
| `P2C-06e` 동일 이름·다른 키(키로만 연결, 같은 이름의 다른 키 후보는 거부) | **FAIL** | PASS |
| `P2C-06f` 과거 행 후보 혼입(현재 후보+과거 키 후보) | **FAIL** | PASS(과거 후보만 위반, 현재 후보 통과) |
| `P2C-06g` 다중 후보: 동일 상태 허용 / 상태 상이 거부 | PASS(기준선부터) | PASS |
| `P2C-06h` 그룹·개인 소유권 양방향(GROUP/EVENT→HELD, INDIVIDUAL→HELD|CONFLICT, GROUP+CONFLICT 거부) | **FAIL**(소유권 검사 없음) | PASS |
| `P2C-06i` 키 일치는 이름 충돌 거부 | **FAIL** | PASS |
| `P2C-06j` 키 없는 후보를 키 있는 행에 연결 금지 | **FAIL** | PASS |

## 2.4 EXT-P1-07 — 파생 경로 근거 전달 대비칭

### 교정 (3부류 계약을 코드·시험에 명시)
- **① 내부 저장·재저장 가능 객체 — 상태+후보 쌍 보존**
  - `recipient-projection-authority.ts` 신규: `recipientRowsHaveDisputedAmountStatus`, `preserveInternalAmountEvidence(source, target)`(후보 깊은 복사·행 상태/null 보존), `reconcileInternalAmountEvidence(record)`(보류 행이 없으면 잔존 후보 제거, 보류 행이 있으면 대응 후보만 유지 — 단 남는 후보 0이면 원본 후보 보존).
  - `power-map-corporate-refresh.ts`: 두 `persistExtracted` 경로에서 `preserveInternalAmountEvidence`+`reconcileInternalAmountEvidence` 적용.
  - `power-map-backfill.ts`: `powerMapExtractedMerge` 끝에 reconcile, `reparseStoredPowerMapCorporateOwners` 병합에 preserve, 저장 시 reconcile.
  - `routes/admin/shared.ts` `updatePowerMapExtraction`: 정정이 `amountCandidates` 키를 지워도 결과 행에 보류·충돌 상태가 남으면 세력지도 사본의 기존 후보를 유지·reconcile; 보류 행이 확정 숫자만 남기게 정정되면(`amountStatus` 키 없음 + 숫자) 이전 `amountStatus` 스프레드 잔존을 삭제.
- **② 내부 읽기 전용 파생 — 상태만, 원본 참조**
  - `lib/power-map-edges.ts` `projectPowerMapExtract`: 코드 변경 없음(이미 `recipientDetails[].amountStatus`·`investmentAmount:null` 보존, `amountCandidates`/`candidateAmount`/`allocationRowKey` 미포함). 계약 주석으로 "내부 읽기 전용 파생(원본은 `receipt_no`/`disclosure_id` 참조), 후보금액 배열을 넓게 복사하지 않음, 재저장 이관 시 `preserveInternalAmountEvidence` 사용" 명시.
- **③ 공개 UI·텔레그램 — 공개 상태만, 내부 후보금액 비노출**
  - `routes/public.ts` `toPublicExtracted`/`toPublicRecipientRow` 는 이미 `amountCandidates`·`candidateAmount`·`ownership`·`allocationRowKey`·`sourceCellId` 등을 제거하고 `amountStatus` 를 `HELD|CONFLICT` 로 강제한다. 코드 변경 없음.
  - 시험으로 텔레그램 `renderDisclosure` 출력에 `candidateAmount`(7,654,321,000)·`GROUP_TOTAL`·`allocationRowKey` 문자열이 없음을 확인.

### 수정 전/후
| 시험 | 수정 전 | 수정 후 |
|---|---|---|
| `P2C-07a` corporate-refresh/backfill 병합: 상태·후보 쌍 보존(`preserveInternalAmountEvidence` 계약 포함) | **FAIL**(헬퍼 부재, 계약 미정) | PASS |
| `P2C-07b` 읽기 전용 파생(`projectPowerMapExtract`): 상태 보존, 후보금액·키 미포함 | PASS(대조군) | PASS |
| `P2C-07c` 텔레그램 최종 문자열: 보류 이름 공개, 내부 후보금액·소유 범위·키 미노출 | PASS(대조군) | PASS |
| `P2C-07d` 상태·후보 쌍 정합: 확정 행만 남으면 잔존 후보 제거 / 보류 행 남으면 후보 보존 / backfill 병합 | **FAIL**(`reconcile` 부재) | PASS |
| `P2C-07e` preserve 헬퍼: 후보·행 상태 빠진 사본에 원본 상태·후보를 쌍으로 채움(깊은 복사) | **FAIL**(헬퍼 부재) | PASS |

## 2.5 D03-FU-03 잔여 — 명시 인용 없는 재무주석·과거 사건·타 증권 조건 표

### 조사·교정
- `structured-context.ts` 의 회차 출처 판정(`table`·`previous_cell`·`price_adjustment`)은 P1-D에서 Z90-2·U·C 구역(명시 인용 표시)만 검사했다. 명시 인용 표시 없이 본문 뒤에 붙는 **재무주석 표**·**과거 미상환/발행실적 표**·**타 증권 조건 표**의 `사채의 종류/회차` 행이 현재 사건 정본(`table`) 출처로 승격됐다.
- 새 로직을 복제하지 않고, 표 구조 SSOT `tables.ts` `tableGrids().context`(표 앞 400자 정규화 문맥)를 재사용했다:
  - `termsContextIsCurrent(context, kind)`: ① `NON_CURRENT_TERMS_CONTEXT`(재무제표 주석·재무 주석·연결/별도 재무제표·주석 N. 사채·미상환/기발행 …사채·발행 실적·과거 발행·종전 발행·상환 완료) 이면 비현재, ② 문서 선언 증권(`attribution.declaredForm`: cb/bw/eb)과 표의 종류 칸이 다른 증권이면 비현재, ③ 문맥에 "조건"과 타 증권명만 있고 선언 증권명이 없으면 비현재.
  - `scanBondTermsTable` 이 일치 행을 찾으면 `tableGrids(html)` 의 같은 표 `context` 를 반환, `tableValueAfterLabel` fallback 도 해당 표의 `context`·종류를 읽는다.
  - `readReversedRoundCellMatch` 로 역순 표지의 표 문맥을 함께 반환(기존 `readReversedRoundCell` 은 값만 반환해 호출부 유지).
  - `priceAdjustmentRoundInCurrentScope`: 가액조정 표(`조정 전 가액`/`조정 후`)의 `context` 가 비현재면 false.
  - `tableRoundInCurrentScope`/`reversedRoundCellInCurrentScope` 에 `termsContextIsCurrent` 결합.
- **회차 값 자체는 종전과 동일하게 읽고 출처만 `body` 로 강등**한다 → 공개 structured 불변, 신규 레코드에서는 미입증 회차로 보류(§2.1). 기존 제품·기대값·골든 무변경.

### 수정 전/후
| 시험 | 수정 전 | 수정 후 |
|---|---|---|
| `P2C-FU03a` 재무주석(`재무제표 주석`/`주석 12. 사채`) 표 회차 7회 | **FAIL**(provenance `table` → 기존 1회 레코드 교체) | PASS(값 `7회` 유지, provenance `body`, `UNRESOLVED_HOLD`) |
| `P2C-FU03b` 과거 `미상환 전환사채 현황` 표 회차 6회 | **FAIL** | PASS(값 유지, `body`, 보류) |
| `P2C-FU03c` CB 발행결정 문서 안 `신주인수권부사채 발행 조건` 표 회차 4회 | **FAIL** | PASS(값 유지, `body`, 보류) |
| `P2C-FU03d` 대조군: 현재 사건 구역 발행조건 표 회차 2회(`table`) | PASS | PASS(`PRIMARY_EVENT_REPROJECTION` 교체) |

---

# 3. P2-A와 겹칠 수 있는 인터페이스·변경 파일 기록

P2-A(가격 회귀 관련: `dart-template.test.mjs:3057,3258` `issuePrice 1387→null` 등)와 파일 영역이 겹칠 수 있는 곳을 표시한다.

| 파일 | 변경 내용 | 인터페이스(외부 계약) 변화 |
|---|---|---|
| `artifacts/api-server/src/dart-bot/parse/recipient-projection-authority.ts` | `validateAmountStatusConsistency` 재작성; 신규 export `isConcreteRoundEvidence`, `roundTokenDigits`, `stripWithheldRoundFromIssuanceName`, `deriveStoredRoundEvidence`, `recipientRowsHaveDisputedAmountStatus`, `preserveInternalAmountEvidence`, `reconcileInternalAmountEvidence`; `ProjectionAuthorityInput.storedRoundEvidence?` 선택 필드 | **추가만**: 기존 함수 시그니처 유지, 입력 필드 선택적. 선택 필드 미전달 시 `SAME_EVENT_REFRESH` 구체 미입증 회차도 보류(호출부는 `service.ts` 뿐). |
| `artifacts/api-server/src/dart-bot/service.ts` | `StructuredProjectionContext.storedRoundEvidence?`; `applyStructuredFields` stored 근거 전달·marker 정본 유지·보류 블록 명칭 분리; `refreshStoredDisclosureFromSource` 문맥 전달, viewer 재적용에 `storedIdentity`·`storedRoundEvidence` 추가 | 추가 선택 필드 1개. 공개 함수 시그니처 불변. **(P2-A 주의: 같은 파일의 가격·`issuePrice` 병합 영역과 인접 — 우리 hunk는 회차/정체성·viewer 호출 문맥만)** |
| `artifacts/api-server/src/dart-bot/parse/structured-context.ts` | `termsContextIsCurrent` 도입·표 문맥 검사·`scanBondTermsTable` 반환에 `context` 추가(내부 함수)·`readReversedRoundCellMatch` 내부·`priceAdjustmentRoundInCurrentScope` 문맥 검사 | **export 시그니처 불변**(`buildStructuredContext` 반환 형태 동일, provenance 문자열 값만 `body` 강등 가능). **(P2-A 주의: 가액조정 출처 판정 라인 458~466 을 수정 — P2-A가 `priceAdjustment`/`issuePrice` 문맥을 만지면 충돌 가능)** |
| `artifacts/api-server/src/dart-bot/attachment-inheritance.ts` | 상속 시 원천 회차 근거 확인 | 시그니처 불변(동작만) |
| `artifacts/api-server/src/dart-bot/power-map-backfill.ts` | 병합·법인표 재파싱에 preserve/reconcile | 시그니처 불변 |
| `artifacts/api-server/src/dart-bot/power-map-corporate-refresh.ts` | 저장 객체에 preserve/reconcile | 시그니처 불변 |
| `artifacts/api-server/src/lib/power-map-edges.ts` | **주석만**(계약 문서화) | 코드·키 목록 무변경 |
| `artifacts/api-server/src/routes/admin/shared.ts` | `updatePowerMapExtraction` 상태 잔존 삭제·candidates 삭제 방지·reconcile | 시그니처·응답 변경 없음(내부 반환 객체 필드 정합만) |
| `artifacts/api-server/test/d03-p1d-structural-fixes.test.mjs` | P1D-01a 기대값 1건 갱신(§2.1) | 시험만 |
| `artifacts/api-server/test/d03-p2c-identity-evidence.test.mjs` | 신규 반례·회귀 36건 | 시험만 |

---

# 4. 검증

| 검증 | 결과 | 로그/파일 |
|---|---|---|
| `tsc -p tsconfig.json --noEmit` (루트 lib `tsc --build` 선행) | **exit 0, 0 오류** | `logs/tsc-after.log` |
| `node ./build.mjs` | **exit 0** (`20261228-1624 commit=344c57a`) | `logs/build-after.log` |
| 신규 반례 `d03-p2c-identity-evidence.test.mjs` | 수정 전 **13P/23F**(36) → 수정 후 **36P/0F** | `logs/p2c-before-test.log`, `logs/p2c-after-test.log` |
| P1-D 회귀 `d03-p1d-structural-fixes.test.mjs` | **14P/0F** (기대값 1건 계약 갱신·주석) | `logs/p1d-after-test.log` |
| 신규 변이 10종(EXT-P1-04~07·FU-03 각 1~2종) | **10/10 KILLED**, 매 변이 원본 복원·dist 해시 동일 | `results/p2c-mutations.json` (실행기 `tools/run_mutations.py`) |
| `p2c-from-p1d.patch` `git apply --check` | **OK** (깨끗한 HEAD 아카이브 + `git init`) | `results/hashes.json` |
| 관련 시험 배터리 38파일(전/후 비교) | 전·후 동일 실패 집합. `onlyAfter` 2건은 기준선 파일 타임아웃으로 가려졌던 **기존** v227 하이퍼코퍼레이션 fixture 실패(단독 실행 시 전·후 모두 7/9 통과·2실패로 동일) | `logs/related-before.log`, `logs/related-after.log`, `results/regression-summary.json` |
| 실공시 골든 63건 | 파싱 기대값 시험 **통과**; 필드별 해시 스냅샷 불일치는 전·후 **동일 88건**(기존 #862 계열, `onlyAfter`/`onlyBefore` 0) | `logs/golden63-snapshot-before.log`, `logs/golden63-snapshot-after.log` |
| 12대 공시 유형 렌더 골든 | 전·후 **14/14 · diff 0** | `results/regression-summary.json` |
| 공개 API 계약 | 변경 없음(`routes/public.ts` 무수정) | — |
| 제품 저장소 | HEAD `2d06f5234018261301610ca72474a69fda299223` 무변경, 기존 untracked만 | `results/hashes.json` |

### 변이 결과 상세 (`results/p2c-mutations.json`)
| ID | 대상 | 변이 | 결과(fail 시험 수) |
|---|---|---|---|
| P2C-MUT-01 | EXT-P1-04 | 보류 회차 포함 시 발행명칭 전체 삭제로 되돌림 | KILLED (3) |
| P2C-MUT-02 | EXT-P1-05 | SAME_EVENT 미입증 자기강화 차단 무력화 | KILLED (5) |
| P2C-MUT-03 | EXT-P1-05 | 새 미입증 판독이 저장 정본 근거를 격하 | KILLED (2) |
| P2C-MUT-04 | EXT-P1-05 | `[첨부정정]` 상속 미입증 회차 가드 제거 | KILLED (1) |
| P2C-MUT-05 | EXT-P1-06 | 물리 키 불일치를 index·이름 fallback으로 되살림 | KILLED (6) |
| P2C-MUT-06 | EXT-P1-06 | GROUP/EVENT 소유권 상태 검사 제거 | KILLED (1) |
| P2C-MUT-07 | EXT-P1-06 | 키 일치 시 이름 충돌 검사 제거 | KILLED (1) |
| P2C-MUT-08 | EXT-P1-07 | backfill 병합 reconcile 제거 | KILLED (1) |
| P2C-MUT-09 | EXT-P1-07 | preserve 헬퍼 후보 보존 무력화 | KILLED (1) |
| P2C-MUT-10 | D03-FU-03 | 표 문맥 증거 검사 무력화 | KILLED (3) |

---

# 5. 정책 권고안 격리 시안 (제품·골든 무수정)

| 산출물 | 내용 |
|---|---|
| `policy/policy-recommendations.md` | FIND-07 A안(관리자 5상태: 정상 금액·0원(명시)·미기재·금액 보류·금액 충돌, 합계 `확인된 금액 … 제외`) + 필드별 오류 안내(400 `amountStatusIssues` 편집기 내 목록) + 텔레그램·요약 B안 규칙·시나리오별 전/후 |
| `policy/p2c-policy-find07-admin-isolated.patch` | dart-admin 3파일(`inspector-model.ts`, `disclosure-inspector.tsx`, `detail.tsx`) 격리 패치. 격리 사본에서 관리자 `tsc --noEmit` **0 오류**, 관리자 단위시험 **347/348**(기준선과 같은 기존 1건 `power-map-person-context-key.test.ts` 실패) |
| `policy/find07-admin-preview.png`, `policy/find07-preview.html` | 5상태 인스펙터 + 필드별 오류 편집기 시안 이미지/HTML (PIL 렌더 스크립트 `policy/render_find07_preview.py` — 로컬 Chromium 은 libnss3 부재로 사용 불가) |
| `policy/p2c-policy-telegram-b-isolated.patch` | `renderers/index.ts`·`renderers/shared.ts` 격리 패치(B안). 격리 `tsc --noEmit` 0 오류, 격리 렌더 골든 14/14 diff 0 |
| `policy/telegram-summary-b-current.json` / `…-proposed.json` | `svc.renderDisclosure`·`svc.formatInvestorSummary` 실제 출력 캡처(현행 vs B안, 6시나리오: S1 부분합 입증 가능 → `확인된 금액 120.0억 원 (보류 1건 제외)`, S2 충돌, S3 GROUP_TOTAL 미입증 → 금액 미표시, S4 이름 중복 미입증, S5 보류 단독, S6 정상만 **전체 메시지 동일**). 캡처 실행기 `tools/b-policy-capture.mjs` |
| `policy/openapi-amount-status-proposal.md` | 공개 `PublicDisclosureRecipient`(`amountStatus: HELD|CONFLICT`, 있으면 `investmentAmount:null`, 0은 명시 0원), 관리자 400 `amountStatusIssues` 문서화 + 선택 추가 `amountStatusIssueDetails` 제안, 호환성 분석(파괴 없음) — **문서만, 코드/OpenAPI 수정 없음** |

---

# 6. 산출물·해시·검증 체크

- `p2c-from-p1d.patch`: 10파일(+1,328/−44), sha256 `f9841bbdc37bf5ac1c0e68f66b7d513b7948e6926289892f74750b7685c8c937`, `git apply --check` OK.
- 변경 파일 sha256·dist 해시·경계 확인: `results/hashes.json`.
- 회귀·골든·변이 요약: `results/regression-summary.json`, `results/p2c-mutations.json`.
- 로그: `logs/`.
- `SHA256SUMS.txt`: `SHA256SUMS.txt` 자신을 제외한 이 폴더의 모든 파일 해시(비순환). 검증 명령:
  ```bash
  cd /workspace/downloads/d03-p2c-identity-evidence-20261228
  grep -v '  SHA256SUMS.txt$' SHA256SUMS.txt | sha256sum -c -
  # 또는 전 파일 대조:
  sha256sum -c SHA256SUMS.txt
  ```

---

# 7. 한계·남은 사항 (정직 기록)

1. **실 DB 시험 미실행**: 이 작업 샌드박스에 PostgreSQL 이 없어 DB 의존 시험(기준선 전체 `node --test`: 1,625건 중 1,367P/226F/31취소 — 대부분 `ECONNREFUSED 127.0.0.1:5497`·20초 타임아웃)은 전·후 비교에 쓸 수 없었다. 대신 DB 비의존 관련 38파일 배터리·골든·P1-D·신규 36건으로 회귀를 확인했다. `updatePowerMapExtraction` 등 DB 경로는 컴파일·공용 헬퍼 단위시험으로만 검증되었고 실제 DB 왕복 시험은 P2-D/P2-G에서 확인 필요.
2. **P1-D 관측 하네스 재실행 없음**: P1-D가 쓰던 AUTH-S01~03·AUTH-01~04·RC2 safety·T3 관측 하네스는 P1-D 격리 사본 정리와 함께 삭제되어 이 트리에 없다. 이번 변경은 `SAME_EVENT_REFRESH` 미입증 구체 회차·보류 명칭 분리·표 문맥 출처·검증기 fallback 에 국한되며, P1-D 시험 14/14·골든 63 파싱 기대값 통과·골든 14/14 diff 0 으로 영향 없음을 확인했다. 최종 관측 재실행은 P2-G(전체 회귀) 범위로 남긴다.
3. **B안 채택 시 골든 갱신 필요**: 보류·충돌 행이 있는 표본의 메시지 골든은 B안 승인과 함께 별도 갱신해야 한다(이번엔 격리 캡처만, 동결 골든 무수정).
4. **`profile`/`reference` 관찰**: `validateAmountStatusConsistency` 오류 메시지는 여전히 사람이 읽는 한국어 문자열이다(현재 관리자 UI 토스트·목록). 구조화 오류(`amountStatusIssueDetails`)는 제안 문서에만 있다.
5. **P2-A 충돌 가능 지점**: `structured-context.ts` 가액조정 출처 판정부와 `service.ts` 가격·회차 영역. 위 §3 표 참조.
