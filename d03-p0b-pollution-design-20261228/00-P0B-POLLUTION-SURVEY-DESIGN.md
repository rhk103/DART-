# D-03 P0-B — 기존 금융정보 오염 모집단 조사 설계

- **작업 단위**: `P0-B` — 기존 금융정보 오염 모집단 조사 설계 (비운영·읽기 전용 설계)
- **승인 근거**: `DART 외부 독립 기술감사 v8.28` §14 [4] 반영 (2026-12-28 08:31 KST, hk 승인 완료)
- **문서 성격**: **설계안**. 운영 DB 접속·조회·실행·쓰기 **0건**. 기존 오염 교정⑥ **미실행**. 제품 저장소·GitHub·CI 변경 0건.
- **기준선**:
  - 제품 저장소 `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` (2026-12-23 08:26:52 +0900) · `PARSER_VERSION = "2026-12-09.1"` (`artifacts/api-server/src/dart-bot/parser-version.ts`)
  - D-03 격리 최종 후보(제품 미반영): 감사저장소 `rhk103/DART-` `34ef2327b62e02a0cae4f10b11229155a3b33b1b` / `d03-v827-auth-s-final-20261228/` · `dart-client` dist `8b21e1b37f40cbf379078ac9e9c4dc232cbcad7bcf79c9f57189fb55fb92cd2f` · `service` dist `9549d1edcc058d858efda47c5c7d2f410b6441c02cd7263073496b27d08b0af0` · AUTH-S patch `38bbaabfd49197f36152e2b9e8631e44ee0ed3d49d4c83be7842f585c0217f57`
  - 원문 감사 문서: `/workspace/attachments/2026-12-28/Pasted text-0494977d34d64dda8d6473df84c47409.txt` §13 P0-B · §14 [4]
- **산출물(이 폴더)**: `00-P0B-POLLUTION-SURVEY-DESIGN.md` · `pollution-rules.json` · `readonly-query-plan.sql` · `SHA256SUMS.txt`

> **이 문서 전체의 한 가지 경계** — 이 설계는 "무엇을, 어떤 규칙으로, 어떤 안전장치 아래 **나중에** 조회할지"를 정한 것이다. 이 문서의 어떤 규칙·쿼리도 이번 작업에서 실행되지 않았다. 운영 DB 조회 실행은 별도 승인 사항이며, 기존 오염 교정⑥(값 수정)은 그보다 더 뒤의 별도 승인 단위다.

---

## 0. 한눈 결론

- **오염 유형 9종**(`K01`~`K09`)을 각각 **모집단 정의 · 탐지 규칙 · 상하류 영향 · 유형 중복 · 오탐 위험 · 정상 대조군**과 함께 설계했다. 규칙은 **회사명·접수번호·표 번호·특정 금액값 하드코딩 없이** 구조(병합 셀·회차 출처·배열 위치)·산술(합계·곱·비율)·의미 역할(발행가/전환가/최저가/공모희망가)·주기(병합/replace)만 사용한다.
- 조사는 3계층이다. **L1 저장값 스크리닝**(운영 DB 읽기 전용 SQL, `extracted` JSONB 내부 정합만으로 후보 추출) → **L2 원문 확증**(보존 원문 `dart_raw_documents`를 오프라인에서 재판독·대조) → **L3 판정**(독립 검토로 `CONFIRMED / LIKELY / CANDIDATE / FP / UNVERIFIED` 확정).
- 운영 DB 쿼리는 **읽기 전용 트랜잭션 + `statement_timeout 30s` + `lock_timeout 2s` + PK(id) keyset 페이징 2,000행 + 출력 상한**으로 설계했다. 모든 쿼리는 실행하지 않은 계획안이며, 사전 점검(schema·index·테이블 추정치)을 통과한 뒤에만 페이지 단위로 돈다.
- 기존 게이트가 **이미 잡는 것**과 **못 잡는 것**을 분리했다.
  - 이미 잡음(저장 시): `unit_scale_suspect`, `amount_above_ceiling`, `recipient_sum_mismatch`(일부), `funds_sum_mismatch`, `bond_share_mismatch`, `fx_amount_mismatch`, `dilution_inconsistent` 등 `gateIssues` 코드 + 저장 가드(`sanitizeRecipients` 합계 1%~300% 컷).
  - 못 잡음(구조적): **금액 소유 범위**(그룹 총액/개인 금액 혼동), **병합 셀(RowSpan) 누락**, **과거 사건·다른 회차 유입**, **전환가격 역할 혼합**, **보류·충돌 금액의 저장 후 하류 재노출**, **증분 병합 잔존**, **replace 초기화 소실**. 이 7종이 이번 조사 설계의 핵심이다.
- 기존에 이미 식별된 **오염 33 고유 코호트**(`unitPrice=10,000` 전파 6집합의 합집합, 33 접수번호)는 D-03 회귀 코호트 `cohort33`과 **동일 집합**임을 이번에 직접 대조로 확인했다(§2.7). 이 코호트는 `K01`·`K07`의 대표 부분집합이지만 P0-B 모집단 전체가 아니며, 교정⑥은 여전히 별도 승인이다. **P0-B 규칙에는 이 33건을 하드코딩하지 않는다**(기존 증거·대조군으로만 인용).

---

## 1. 범위·경계·용어

### 1.1 승인 범위 (v8.28 §14 [4]·[8])

| 구분 | 내용 |
|---|---|
| 승인된 것 | 기존 보존 원문·fixture·`/workspace/dart` 소스·비운영 증거 범위에서 **오염 모집단 및 탐지 규칙 설계** · **읽기 전용 운영 조회 쿼리안**과 부하·용량·안전 계획 작성 |
| 승인 아닌 것 | **운영 DB 접속·실행·쓰기**, 기존 오염 교정⑥ 실행, 제품 GitHub 변경·병합·배포·CI 변경, 공개 API 실적용, DB 스키마 변경, 신규 외부 수집·재처리·실발송·Gemini·Codex 호출 |
| 이번에 실제로 한 것 | `/workspace/dart`(읽기만)·`/workspace/downloads/d03-*` 기존 감사 증거·`/workspace/memory/...` 문서 읽기, 문서 작성, 로컬 정적 검증(JSON 파싱·참조 일치·해시) |
| 이번에 하지 않은 것 | 운영 DB 연결·쿼리·DDL/DML, 외부 네트워크 호출, 제품/감사 패키지 수정, 임시 DB 생성 |

### 1.2 용어

| 용어 | 정의 |
|---|---|
| **오염(pollution)** | 저장된 `dart_disclosures.extracted`(또는 그로부터 파생·전송·원장 반영된 값)이 원문의 사실과 다르거나, 내부적으로 미확정인 값이 확정처럼 노출된 상태. **회사명·접수번호별 예외 목록이 아니라 구조·산술·역할·주기 규칙으로 정의한다.** |
| **모집단(population)** | 한 오염 유형이 적용될 수 있는 저장 행·필드의 집합. 이 문서는 L1 모집단(DB에서 바로 거를 수 있는 조건)과 L2 확인 모집단(원문 재독 필요)을 구분한다. |
| **후보(candidate)** | L1 규칙을 만족해 L2 확인 대상이 된 행/필드. 후보는 오염 확정이 아니다. |
| **확정(CONFIRMED)** | L2에서 보존 원문(또는 원문 기반 재판독)으로 오염이 입증된 것. |
| **정상 대조군(normal control)** | 같은 규칙에서 **잡히면 안 되는** 정상 사례. 규칙의 오탐 검증 기준으로 함께 조회한다(§3.6). |
| **L1 / L2 / L3** | L1 = 저장값 내부 정합 스크리닝(읽기 전용 SQL) · L2 = 보존 원문 대조(오프라인 재독) · L3 = 판정·중복 정리·보고(독립 검토) |
| **U0~U4** | 모집단 우주(§3.2) — U0 전체 비픽스처 추출 행, U1 공개 피드 범위, U2 발송·노출 범위, U3 보존 원문 보유, U4 원장 파생 |
| **증거등급 A/B/C** | A = 저장값 두 필드 이상의 독립 산술로 모순이 확정되거나 원문 확인 어려움 없이 강한 것 · B = 원문 확인이 필요하지만 구조·산술 신호가 명확한 것 · C = 단일 약신호(탐색용) |

### 1.3 비하드코딩 원칙 (v8.28 §14 [8] “특정 회사·공시·표 번호·시험 전용 예외 금지”)

- 모든 규칙은 `corp_name`·`receipt_no`·`stock_code`·표 번호(`tableId`)·특정 회차/금액값을 조건에 넣지 않는다.
- 정상 대조군·기존 증거의 실제 사례(접수번호 포함)는 **문서의 근거 인용일 뿐**, 규칙·SQL 조건에는 넣지 않는다.
- 서식 구분은 제품의 **형태 분류 규칙**(`lib/disclosure-domain/src/report-taxonomy.ts` `FORM_RULES` 정규식 계열, `isIssuanceDecision` 계열)만 재사용하고, 분류 결과는 `form_guess`로만 출력해 L2에서 확정한다.
- 오탐을 줄이기 위해 특정 값(예: `10,000`)을 “의심 금액”으로 지정하지 않는다. 대신 **단위 선언·배율 관계(10^k)·역할 문맥**으로 판정한다.

---

## 2. 기준선과 데이터 자산

### 2.1 제품 소스 기준선 (`/workspace/dart`, HEAD `2d06f52`)

| 영역 | 파일 | 이 설계에 필요한 사실 |
|---|---|---|
| 파서 판 | `artifacts/api-server/src/dart-bot/parser-version.ts` | `PARSER_VERSION = "2026-12-09.1"`. 파싱 의미가 바뀐 커밋에서만 올라간다. `dart_disclosures.parser_version`에 저장. |
| 저장 컬럼(런타임 DDL) | `artifacts/api-server/src/dart-bot/disclosure-dispatch.ts:35-45` · `artifacts/api-server/src/index.ts:146-180` · `lib/db/src/schema/dart-bot.ts` | `parser_version`, `extracted_at`, `dispatch_started_at`, `dispatch_attempts`, `released_holds text[]`, `skip_reason`, `is_fixture`, `corp_code`, `category_code`, `source_gone_at/reason`, `chain_root_id`, `is_chain_latest`, `name_choseong`(생성컬럼), `extracted_updated_at`(트리거). |
| 저장 `extracted` 타입 | `artifacts/api-server/src/dart-bot/types.ts` | 금액·가격·수량·비율·배열·식별·검증(`gateIssues`) 필드 전수(§2.4). |
| 병합·교체 정책 | `artifacts/api-server/src/dart-bot/extracted-field-policy.ts` | 필드별 `merge`(예: `recipientDetails: composite`, `subscribers: only-if-empty-array`, `useOfFundsItems: only-if-empty-array`, `conversionPrice: only-if-empty-if-present`)와 `onReplace`(대부분 `document`). → **K08/K09의 구조 원인**. |
| 저장 가드 | `artifacts/api-server/src/dart-bot/extracted-store-guards.ts:52-77` | `sanitizeRecipients`: 대상자 이름 라벨 제거, 합계가 조달금액의 1% 미만·300% 초과면 표 거부(단, 원문에 “상위 N명만 기재/일부만”이 있으면 합계 검증 생략). → **K02/K03/K08의 정상 경계**. |
| 저장 직전 게이트 | `artifacts/api-server/src/dart-bot/extracted-integrity.ts` · `extracted-reconcile.ts` | 게이트 코드(§2.5). 비차입 차입조건·최저>전환·항목번호 주식수·비발행 주식수·무전환권 채무증권·과거값·단가×주식수·2배 합산 등. |
| 불변식 | `artifacts/api-server/src/dart-bot/dart-client.ts:2795-2860` · `parse/guards.ts` | `floor_above_price`, `outstanding_negative`, `outstanding_above_issued`, `bond_share_mismatch` 등. 현재는 저장 게이트가 `gateIssues`로 흡수하고 옛 `invariants` 필드는 지운다. |
| 발송 차단 코드 | `artifacts/api-server/src/dart-bot/disclosure-dispatch.ts:125-215` | `CORE_NUMBER_FIELDS`=`fundingAmount·dilutionRate·dilutionRatePostIssuance·conversionPrice·outstandingBonds`; `CORE_NUMBER_CODES`=`invariant:floor_above_price·outstanding_negative·outstanding_above_issued·bond_share_mismatch`, `funds_tranche_above_issue`, `amount_above_ceiling`. `hold` 중 이들만 발송 차단(격리), 나머지 hold는 사유만 남기고 발송. |
| 공개 노출 | `artifacts/api-server/src/lib/public-feed-scope.ts` · `routes/public.ts:340, 485-490` | 공개 목록 필터 = `not is_fixture` + `publicFeedScopeFilter()`(제목·카테고리 제외: 정기보고서·증권신고서·자본변동·자기주식·무상증자·거래정지 등) + (기본 `is_chain_latest=true`). **`status` 필터는 없다** → `quarantined`/`skipped`도 공개 피드 범위에 들면 API로 보인다. 상세 응답 `toPublicExtracted`는 `gateIssues`·`fieldSources`만 제거. |
| 요약·렌더 | `artifacts/api-server/src/dart-bot/summary.ts` · `renderers/*` · `derived-metrics.ts` | `summary` 문자열·`message_html`·텔레그램 청크가 저장값을 문장으로 확정 표현. `discountPremiumRate` = `(referencePrice/price−1)×100`, `dilutionRate` = `newShares/existingShares×100` 등 파생. |
| 원문 보관 | `artifacts/api-server/src/dart-bot/raw-documents.ts:25-37` | `dart_raw_documents(id, receipt_no, source, partial, sha256, body, body_bytes, fetched_at)`; 16MB 초과는 `body=null`·`body_bytes`만. L2 원문 대조의 원천. |
| 이슈 통합 표 | `artifacts/api-server/src/dart-bot/disclosure-issues.ts:47-65` | `dart_disclosure_issues(receipt_no, source['gate'|'invariant'|'consistency_audit'|'ledger_verify'], code, field, severity, reason, evidence, ...)` + 인덱스 `(receipt_no)`, `(severity, source)`. L1 시드 조회용. |
| 수동 보정 이력 | `lib/db/src/schema/disclosure-corrections.ts` · `routes/admin/power-map.ts:4134-4185` | `dart_disclosure_extraction_corrections(previous_extracted, corrected_extracted, reason, ...)` — 관리자 수동 보정 경로(세력지도 보정 insert). 정상 대조군·이전 값 확인용으로만 읽는다. |
| 자본 원장 | `artifacts/api-server/src/dart-bot/capital-ledger-schema-sql.ts` | `company_capital_events(receipt_no, event_type, amount_delta, shares_delta, detail…)`, `company_bond_tranches(corp_code, bond_kind, round_no, round_instance, issued_amount, outstanding_amount, initial/current_conversion_price, floor_price, potential_shares, investors, use_of_proceeds, terms_detail, verification_status, source_receipt_no…)`, `company_equity_baselines(rcept_no…)`. K07 하류 전파 확인용. |

### 2.2 D-03 격리 최종 후보 — **운영 DB에 없는 것**을 구분한다

최종 후보(AUTH-S 포함)는 아직 제품·운영에 반영되지 않았다(제품 HEAD `2d06f52`). 따라서 현재 운영 `extracted`에는 아래 키가 **일반적으로 없다**. P0-B L1 규칙은 이 키들이 **있으면 활용하고 없으면 다른 신호로 대체**하며, 없음을 전제로 하드 실패하지 않는다.

| 후보 전용 키/개념 | 의미 | P0-B에서의 사용 |
|---|---|---|
| `recipientDetails[].amountStatus` (`HELD`/`CONFLICT`) | 공개 금액 지위(확정 아님) | 현재 운영에는 없음. **반영 후 전방 규칙 K07-R07**로만 사용. |
| `recipientDetails[].amountCandidates[]` (`ownership`: `INDIVIDUAL/GROUP_TOTAL/EVENT_TOTAL/UNKNOWN`, `candidateAmount`, `sourceCellId`, `reasonCodes`) | 금액 소유 범위·물리 셀 근거(내부) | 현재 운영에는 없음. 반영 후 K02/K07 직접 증거가 된다. |
| `recipientProjectionMarker`, `extractedDocumentId`, `extractedEventId`, `extractedTemporalRole` | 사건 정체성·투영 표식 | 현재 운영에는 없음. 후보 비교(L2)에서만 사용. |
| `roundProvenance` (`title/seq_no/table/body/previous_cell/price_adjustment/none`) | 회차 출처 내부 판정 | 저장 키 아님(내부 판정). L2 원문 대조의 판정 기준(AUTH-S01/S02 본문 fallback 차단, S03 정본 유지). |
| HOLD 시 문서 파생 필드 보존(D1/D2) | `replace=true` 보류 시 다른 사건 혼입·null 소실 차단 | **K09의 교정 후 동작**. 현재 운영 HEAD에는 이 보호가 없다 → K09 모집단 후보의 근거. |

### 2.3 운영 DB 스키마 — `dart_disclosures`와 인덱스

`dart_disclosures` 주요 컬럼(§2.1의 마이그레이션 반영 기준): `id(PK,serial)`, `receipt_no(unique)`, `report_date`, `title`, `category`, `category_code`, `corp_name`, `corp_code`, `stock_code`, `market_cap`, `extracted(jsonb)`, `summary`, `message_html`, `dart_url`, `status`, `impact_level`, `impact_reasons`, `sent_at`, `telegram_message_id`, `created_at`, `is_fixture`, `parser_version`, `extracted_at`, `dispatch_started_at`, `dispatch_attempts`, `released_holds`, `skip_reason`, `source_gone_at`, `source_gone_reason`, `confirmed_original_disclosure_id`, `chain_root_id`, `is_chain_latest`, `name_choseong`.

인덱스(제품 정의 기준, `lib/db/src/schema/dart-bot.ts` + `index.ts` + `disclosure-dispatch.ts`):
- `dart_disclosures_pkey (id)` — **모든 페이징의 기준**
- `dart_disclosures_receipt_no_unique (receipt_no)`
- `dart_disclosures_stock_code_report_date_idx (stock_code, report_date, id)`
- `dart_disclosures_corp_name_report_date_idx (corp_name, report_date, id)`
- `dart_disclosures_corp_code_report_date_idx (corp_code, report_date, id)`
- `dart_disclosures_chain_latest_idx (is_chain_latest, report_date, id)`
- `dart_disclosures_chain_root_idx (chain_root_id)`
- `dart_disclosures_name_choseong_idx (name_choseong)`
- `dart_disclosures_status_dispatch_idx (status, dispatch_started_at)`
- **없는 인덱스**: `report_date` 단독, `category`/`category_code`, `status` 단독, `jsonb` 내부 키. → 유형별 스크리닝은 **PK(id) keyset 페이징 스캔**으로 설계하고, 페이지당 행 수로 비용을 상한한다.

행 수에 관한 확인된 사실(추정 금지):
- 최근 공개된 운영 실측: **2026-12-23 21:51 KST 기준 DB 17,401행**(`memory/topics/dart-monitor-project/docs/structural-remediation-12-23.md` · P0-2). 그 이전 `612D048`(12-19) 17,173행, 508 코호트 시점 17,244행.
- `dart_disclosures` PK 시퀀스는 11-03 스키마 덤프 `422,339`, 12-09 마이그레이션 문서 기록 `426,659`로 **실제 행 수보다 훨씬 크다**(과거 삭제·재구축 흔적, `docs/infra-migration.md`). **시퀀스로 행 수를 추정하지 않는다.**
- 조사 실행 시점의 실제 행 수는 `Q04`(정확 `count(*)`, 승인 후 1회)와 `Q03`(`pg_class.reltuples` 추정)으로 먼저 잡고, 17,401과 10배 이상 차이가 나면 **실행을 멈추고 보고**한다.

관련 테이블: `dart_disclosure_issues`, `dart_raw_documents`, `dart_telegram_chunks`, `company_capital_events`, `company_bond_tranches`, `company_equity_baselines`, `dart_disclosure_extraction_corrections`, `dart_power_map_disclosures`(세력지도 백필 사본 — 이번 1차 조사 범위 **밖**, 별도 확인 대상).

### 2.4 저장 `extracted` 구조 — 조사 대상 필드 지도

| 그룹 | 필드 | 오염 유형 관련 |
|---|---|---|
| **금액(원)** | `fundingAmount`, `conversionAmount`, `useOfFundsItems[].amount`, `useOfFundsTranches[].items[].amount`·`total`·`issueAmount`, `recipientDetails[].investmentAmount`, `outstandingBonds[].balance`·`initialAmount`, `issuanceResult.{subscriptionAmount,paidAmount,plannedAmount,issuedAmount}`, `treasuryShare.{amount,plannedAmount,contractAmount,postAmount}`, `treasuryBondSale.{faceValue,initialBondAmount,saleAmount,acquisitionCost,buyers[].saleAmount}`, `treasuryBondAcquisition.{faceValue,acquisitionAmount,initialIssueAmount,postAcquisitionBalance,sellers[].saleAmount}`, `callOption.maxAmount`, `shareCancellation.amount`, `mergerCompletion.assetAmount`·`assetsAfter`, `withdrawalTarget.amount`, `mergerAdjustment.rows[]`, `priceAdjustments[].faceAmount`, `priceAdjustmentNotice[].unexercisedFaceAmount`, `conversionExercise.{amount,initialIssueAmount,totalExerciseAmount,rounds[].amount}`, `totalOverhang.{amount,issueAmount,priorAmount}`, `corporateAction.canceledAmount`, `foreignAmount` | K01, K02, K03, K07, K08 |
| **가격(원/주)** | `issuePrice`, `referencePrice`, `conversionPrice`, `lowestAdjustmentPrice`, `conversionPriceHistory[]`, `priceAdjustment.{before,after,adjustments[]}`, `priceAdjustments[].{before,after}`, `priceAdjustmentNotice[].{priceBefore,priceAfter}`, `mergerAdjustment.{priceBefore,priceAfter}`, `postMergerAdjustment.{priceBefore,priceAfter}`, `originalDisclosurePrice`, `currentPrice`, `treasuryShare.{averagePrice,pricePerShare}`, `callOptionDesignation.{designationPrice,conversionPrice}`, `outstandingBonds[].{conversionPrice,lowestAdjustmentPrice}`, `conversionExercise.{price,rounds[].price}`, `underlyingIssue.conversionPrice`, `exchangeTargetPrice` | K01, K05, K06, K07 |
| **수량(주)** | `newShares`, `existingShares`, `issuanceResult.{subscriptionShares,plannedShares,issuedShares}`, `outstandingBonds[].convertibleShares`, `conversionExercise.{shares,totalShares,exercisedShares,rounds[].shares}`, `priceAdjustments[].{convertibleShares,convertibleSharesBefore}`, `priceAdjustmentNotice[].{sharesBefore,sharesAfter}`, `mergerAdjustment.{sharesBefore,sharesAfter}`, `treasuryShare.{shares,postShares,acquiredShares,preHoldingShares}`, `withdrawalTarget.shares`, `shareCancellation.{shares,beforeShares,postShares}`, `treasuryBondSale.convertibleShares`, `callOptionDesignation.{convertibleShares,designationRatio,totalBondAmount,transferAmount}`, `underlyingIssue.{issuedShares,remainingShares,potentialShares}` | K01, K02, K03, K05, K06 |
| **비율(%)** | `marketCapRatio`, `conversionMarketCapRatio`, `premiumRate`, `discountPremiumRate`, `originalDiscountPremiumRate`, `disclosedDiscountRate`, `dilutionRate`, `dilutionRatePostIssuance`, `disclosedDilutionRate`, `disclosedDilutionRatePostIssuance`, `recipientDetails[].investmentRatio`, `conversionExercise.ratio` | K01, K06 |
| **식별·회차** | `issueRound`, `exactIssuanceName`, `originalDisclosureDate`, `correctionReason`, `correctionItems`, `corporateAction`, `relatedDisclosures`, `inheritedFromRceptNo`, `outstandingBondsInheritedFrom`, `outstandingBondsAsOf`, `outstandingBonds[].name`·`isCurrentIssue` | K04, K05 |
| **대상자 배열** | `recipientDetails[]`(`name`, `investmentAmount`, `investmentRatio`, `largestShareholder`, `representative`, `relationship`, `birthDate`, `corporateRegistrationNumber`, `executives`, `financials`), `subscribers[]`, `recipientTableRejected`, `corporateEntities`, `corporateOwners` | K02, K03, K08 |
| **기타 배열·객체** | `useOfFundsTranches[]`, `borrowingTerms`, `issuanceResult`, `treasuryBondSale`, `treasuryBondAcquisition`, `treasuryShare`, `callOption`, `putOption`, `refixing`, `mergerCompletion`, `mergerAdjustment`, `withdrawalTarget`, `shareCancellation`, `exchangeTarget*`, `underlyingIssue`, `companyExecutives` | 전반 |
| **검증·출처** | `gateIssues[]`(`code`,`field`,`reason`,`severity`,`checkedValue`,`checkedAt`,`source`), `fieldSources`, `invariants`(옛 잔재), `extractedAt`/`parserVersion`(컬럼) | L1 시드, K07, K08 |

### 2.5 기존 게이트·이슈 자산 (그대로 시드로 재사용)

- **`gateIssues[].code`**(`extracted-reconcile.ts`): `amount_above_ceiling`, `funds_item_above_issue`(info), `funds_sum_mismatch`, `funds_tranche_total_mismatch`, `funds_tranche_above_issue`, `bond_share_mismatch`, `recipient_sum_mismatch`, `fx_amount_mismatch`, `unit_scale_suspect`, `dilution_inconsistent`, `maturity_before_issue`, `source_mismatch`(info). 각 이슈에 `checkedValue`·`checkedAt`·`source` 스냅샷이 붙는다.
- **`invariant:*`**: `floor_above_price`, `outstanding_negative`, `outstanding_above_issued`, `bond_share_mismatch`(옛 `invariants[]`에 남은 행은 `dart_disclosure_issues`의 `invariant` source로도 보인다).
- **`dart_disclosure_issues`**: 위 사실을 접수번호 단위로 집계한 표. `source='consistency_audit'`, `'ledger_verify'` 이슈도 함께 있다(전수 감사·원장 검증 발견).
- **게이트가 못 보는 것**(중요): `gateIssues`는 **reconcile 결과만** 저장되고, `checkExtractedIntegrity`의 나머지 ①~⑦ 위반 목록은 필드 정리 외에는 `gateIssues`로 저장되지 않는다(`extracted-finalize.ts` 흐름). 또한 소유 범위(그룹 총액)·병합 셀 누락·과거 사건·회차 출처·역할 문맥은 현재 게이트에 없는 축이다. → P0-B L1이 이 공백을 메운다.

### 2.6 하류 노출 경로 지도 (K07·중복 판정에 사용)

| 경로 | 무엇이 보이나 | 필터·특징 |
|---|---|---|
| 공개 피드 API 목록/상세(`routes/public.ts`) | `extracted`(=`toPublicExtracted`: `gateIssues`·`fieldSources` 제거), `summary`, `dart_url`, `fundingAmount`(헤더), `dilutionRateDisplay`, `ledgerBonds` | `not is_fixture` + `publicFeedScopeFilter()` (+ 기본 `is_chain_latest=true`). **`status` 필터 없음** → `quarantined`·`skipped`도 범위에 들면 노출. `증권신고서`·정기보고서·자본변동·자기주식·무상증자·거래정지·유형자산·차입금 등은 피드 제외(상세 404). |
| 웹 인스펙터(`dart-admin` `inspector-model.ts`) | `recipientGroupsOf`: 금액 표시·총액·missing. 현재 HEAD는 `investmentAmount` 숫자면 그대로 표시, 키 부재 시 `shares×issuePrice` 파생. 후보 RC1 계약은 `HELD/CONFLICT` 시 파생 금지. | `gateIssues` 배지 표시(관리자). 공개 상세 API에서도 `gateIssues` 제거되므로 **웹 공개 화면은 내부 보류 사유를 모른다**(후보에서 `amountStatus` 도입 전). |
| 정형 요약(`summary` 컬럼, `buildSummaryForDisclosure`) | 조달금액·발행가·공시일 등 문장 | `summary`는 DB 컬럼에 저장. 공개 목록·상세에 그대로. |
| 텔레그램(`message_html` 컬럼, `dart_telegram_chunks.chunk_text`) | 렌더된 메시지(금액·발행가 등). `status='sent'`·`telegram_message_id`·`sent_at` 기록. | `dart_telegram_chunks(receipt_no, chunk_index, chunk_text, status, message_type, sent_at)`. `message_type='test_disclosure'` 시험 발송은 제외. |
| 파생 값(`derived-metrics.ts`) | `dilutionRate`, `dilutionRatePostIssuance`, `marketCapRatio`, `conversionMarketCapRatio`, `discountPremiumRate`, `totalOverhang` | 저장 시 계산된 값이 `extracted`에 남는다. 단위·주식수 오염이 있으면 파생값도 함께 오염. |
| 자본 원장(`company_capital_events`, `company_bond_tranches`, `company_equity_baselines`) | `amount_delta`, `shares_delta`, `issued_amount`, `outstanding_amount`, `initial/current_conversion_price`, `floor_price`, `potential_shares`, `investors`, `use_of_proceeds`, `terms_detail` | 원장은 `receipt_no`/`source_receipt_no`로 공시와 연결되고 `verification_status`(`verified`/`pending_review`…)를 따로 가진다. **오염이 원장까지 복사되는 경로**(unitPrice 33 코호트: `terms_detail` 1건)가 실측됐다. |
| 관리자 화면·이슈 목록 | `gateIssues`·`dart_disclosure_issues`·`corrections` | 관리자 전용. 공개 계약과 분리. |

### 2.7 기존 오염 증거 자산 (기준 근거, 규칙에는 미포함)

| 증거 자산(경로) | 확인된 사실(이 설계에 필요한 만큼) |
|---|---|
| `downloads/d03-v821-abc-investigation-20261227/01-ext01-total-amount-correction.md` | 하이퍼코퍼레이션 보고서의 `198.2억`은 **보고서 1줄의 단위 변환 오기**일 뿐, 제품 내부 `totalAmount=198,200,000,000`·표시 `formatBillionWon`은 정확. 7행 합은 GROUP_TOTAL·INDIVIDUAL 혼합값. → K01(단위)과 K02(소유 범위)를 분리해야 한다는 근거. |
| `downloads/d03-v821-abc-investigation-20261227/02-hypercorp-table222-full-audit.md` | 표는 `ROWSPAN=5/5/4/1` 병합. 금액 셀 1개가 대상자 5명/4명을 덮는 **GROUP_TOTAL**, 단일 대상자 블록만 INDIVIDUAL. 금액 셀 1개가 여러 이름에 상속되는 구조. `EQUITY:15회`는 재무주석의 **과거 제15회 CB** 회차. → K02·K03·K04·K05의 실증 원형. |
| `downloads/d03-v821-abc-investigation-20261227/03-rowspan-colspan-audit.md` | 공통 논리 그리드 `parse/tables.ts:47-95 expandTableRows`는 있으나 물리 셀 신원·상속 여부·소유 범위 메타가 없다. 대상자 리더 `structured-readers.ts:1008-1065`는 물리 `<TR>` 셀을 그대로 읽어 `r.length <= contract.nameCol`(L1217)인 행(2셀 행)을 `continue` → 11명 누락. |
| `downloads/d03-v821-abc-investigation-20261227/04-bluemtec-projection-contract.md` | `10,692`=제2회 CB 최초 전환가, `15,000`=공모희망가액 하단, `10,500`=그 하단×70% 리픽싱 반영 **조건부** 전환가(문서 유일 문단). `최저 조정가액` 용어 0회. 공개 `conversionPrice` 계약상 주식 공모에서는 null이 정합. → K06·K05 원형. |
| `downloads/d03-v821-cde-verification-20261227/01-counterexamples-ext05-07.md` | `identityProof` 미제공 → `VALID`+`identity-proven` 기본 승격(오염 이름 `13,335,216주`·`대표이사(대표조합원)`도 통과). 미확정 두 표 `same-fact` 제거. |
| `downloads/d03-v821-cde-verification-20261227/04-downstream-roundtrip-audit.md` | 합성 5억 **CONFLICT/HELD**가 저장 예정 객체→JSON 왕복→API 예정 객체→웹 표시 예정 객체까지 확정 금액으로 재노출(`gateIssues` 제거, 금액 상태 필드 0). 기존 오염 객체(10행·6항목, 오염 3행+3항목, 옛 370/350… 금액)와 v227 교정 출력 **증분 병합 시 오염 잔존**(recipientDetails composite·subscribers only-if-empty-array). `sanitizeRecipients` 단독은 오염 이름 0건 제거. → K07·K08 원형. |
| `downloads/d03-v228-rc1-impl-20261227/01-V228-RC1-AMOUNTSTATUS-CONTRACT-IMPACT.md` · `downloads/d03-v228-rc2-impl-20261227/01-V228-RC2-CONTRACT-ERRATA.md` | 공개 `amountStatus: "HELD"|"CONFLICT"` 계약(키 부재 ≠ 확정), 네 상태(0원·명시 null·키 부재·보류/충돌), 구 `GROUP_TOTAL/EVENT_TOTAL` → 공개 `HELD` 호환 투영, 내부 `amountCandidates` 비노출. 소비자: `routes/public.ts`, `inspector-model.ts`, `renderers/index.ts`, 저장 게이트. |
| `downloads/d03-rc2-final-gate-ab-20261227/00-FINAL-AB-REPORT.md` | `EXT-RC2-02`: `replace=true`+보류에서 **다른 사건 금융 스칼라 5종 혼입**(B01·B04)·**null 소실**(B01·B02·B03)·B05 2차 viewer 재적용. 델타 D1(보류 시 병합 동결)·D2(교체 권한 없으면 문서 파생 필드 전체 스냅샷 복원)로 해소. `separateRecord`는 상위 소비 0(진단용). → K09 원형. |
| `downloads/d03-rc2-delta-final-auth-20261228/00-FINAL-AUTH-REPORT.md` | AUTH-01~04·B05·A04c·REP-05A/B. RC2↔델타 `compare_failures_v2`: new 0·resolved 0·changedCause 0·unchanged 59(`ENVIRONMENT_BLOCKED 54`·`ASSERTION_MISMATCH 4`·`SNAPSHOT_DRIFT 1`). |
| `downloads/d03-v827-auth-s-final-20261228/00-AUTH-S-FINAL-REPORT.md` | 동결 후보는 AUTH-S01/S02에서 본문 서술 fallback 회차가 기존 정상 사건을 교체(REPLACE) → 최소 델타가 `roundProvenance` 내부 판정으로 **`body` 출처 회차만** 재투영 권한에서 제외. AUTH-S03 정본 회차 교정 유지. 12/12 변형 통과. 골든63 변경 0·코호트33 33/33 동일. |
| `downloads/dart-constitution-audit-20261221/track-163003-a/03-unitprice-upstream-semantic-audit.md` + `evidence/unitprice-33-dedupe-20261223.tsv` | `unitPrice`=`"…10,000원을 수량의 1단위"`(전자등록 단위, 가격 아님)을 6곳에서 소비. 6집합 합 42 → 중복 9 제거 **고유 33 접수번호**(`issuePrice=10000` 저장 11·현행 파서 5·발송 18·요약 2·ddr 5·원장 1). 12-23 21:51 현재 17,401행·12-07 이후 신규 0(휴면). |
| `downloads/d03-v228-rc2-impl-20261227/results/cohort33-rc2.jsonl` | D-03 회귀 `cohort33`의 33 접수번호가 위 `unitprice-33-dedupe`의 33 접수번호와 **완전 동일**(이번에 직접 대조: 33/33 집합 일치). 12-23 문서의 “오염 데이터 33 고유 코호트 교정⑥”과 같은 집합. D-03 후보는 공개 출력을 그대로 유지(33/33 동일) → 이 33건의 값 교정은 D-03이 아니라 ⑥의 몫. |
| `memory/topics/dart-monitor-project/docs/defect-rounds-12-19.md` (`612D048`) | 12-19 운영 17,173행 전수 유형: 224개 제목 계열 vs FORM_RULES 26종, 레거시 오염 `exchangeRate=3` **6,002행**, `EQ`에 `callOption`/`refixing` **100+건**, `unitPrice=10,000` 11건. → P0-B 9유형 밖의 알려진 레거시 오염으로 **참고**(조사 중 K01/K05/K06 신호로 함께 잡히면 분류; 별도 유형으로 세지 않음). |
| `memory/topics/dart-monitor-project/docs/structural-remediation-12-23.md` | 6개 승인 단위 중 ⑥ “오염 데이터 33 고유 코호트 교정”은 대기. P0-2: 현행 운영에서 신규 오염·발송 0(결함 휴면). |

---

## 3. 공통 조사 설계

### 3.1 3계층 조사 흐름

```text
[승인 후] 실행 0단계: Preflight (Q00~Q06)
   세션 read-only 확인 · 컬럼/테이블/인덱스 존재 · 추정 행수 · 이슈 시드 집계
        │  (예상과 10배 차이·필수 컬럼 누락 → 중단 보고)
        ▼
실행 1단계: L1 저장값 스크리닝 (Q-K01-01 ~ Q-K09-02, PK keyset 페이지 2,000행)
   산출: 후보 finding 목록 (receipt_no, rule_id, field_path, metric JSON, severity A/B/C)
   → finding key = (receipt_no, rule_id, field_path)
   → 고유 접수번호 집합으로 중복 제거 집계 (유형별 합산 금지)
        ▼
실행 2단계(별도 반출 승인): L2 원문 확증 — 후보 접수번호에 한정해
   - `dart_raw_documents` 메타(sha256, body_bytes, partial, source) 확인 (Q-X01)
   - 필요 시 본문을 오프라인으로만 읽어 P0-A 재구성 최종 후보 파서·공통 그리드로 재판독
   - 저장값 ↔ 원문 대조: 셀 신원·상속·소유 범위·회차 출처·역할 문맥·병합 전후·replace 전후
        ▼
실행 3단계: L3 판정 (독립 검토)
   CONFIRMED / LIKELY(L1 독립 신호 2+) / CANDIDATE / FP / UNVERIFIED
   → 유형별·규칙별·증거등급별 표 + 고유 접수번호 수 + 정상 대조군 오탐률
```

- **L1은 후보를 만들 뿐이다.** L1 단독으로 “오염 확정”이라고 보고하지 않는다.
- **`UNVERIFIED`는 정상이 아니다**: 원문 미보유(`dart_raw_documents.body is null` 또는 행 부재) 또는 `partial=true`로 확인 불가한 후보는 `UNVERIFIED`로 남긴다. 0으로 세지 않는다.

### 3.2 모집단 우주 정의

| 우주 | 정의(개념) | L1 SQL 표현(§SQL) |
|---|---|---|
| **U0** 전체 추출 행 | `dart_disclosures` 중 `is_fixture=false` 이고 `jsonb_typeof(extracted)='object'` 이고 `extracted <> '{}'` | 페이지 CTE 공통 조건 |
| **U1** 공개 피드 범위 | U0 중 `publicFeedScopeFilter()` 상당(제외 카테고리 5종·제외 제목 정규식) | `form_scope` 플래그(별칭, 필터 적용 아님 — **전체 U0를 조사하되 노출 여부를 라벨링**) |
| **U2** 하류 노출 | U0 중 `status='sent'` 또는 `sent_at IS NOT NULL` 또는 `telegram_message_id IS NOT NULL` 또는 `message_html IS NOT NULL` 또는 공개 피드 범위(API 노출) | `exposure_flags` 컬럼 |
| **U3** 원문 보유 | U0 중 `EXISTS (SELECT 1 FROM dart_raw_documents r WHERE r.receipt_no=d.receipt_no AND r.body IS NOT NULL)` | `Q-X01` 조인(후보 한정) |
| **U4** 원장 파생 | `company_capital_events.receipt_no = d.receipt_no` 또는 `company_bond_tranches.source_receipt_no = d.receipt_no` | `Q-X03`(후보 한정) |

> L1 스크리닝은 **U0 전체**를 돈다(오염은 노출되지 않은 `skipped`/`quarantined` 행에도 남을 수 있다). 노출 여부(`U1`·`U2`)는 후보별 속성으로 붙여 K07의 심각도를 가른다. 단 **P0-B 결과 보고의 주 지표**는 “유형별 후보 수”와 “노출 중 후보 수(U2)”를 분리한다.

### 3.3 공통 수치 헬퍼·임계값 (제품 게이트와 정합)

| 헬퍼 | 정의 |
|---|---|
| `num(x)` | `jsonb_typeof(x)='number'` 일 때만 numeric으로 읽는다. 문자열·null·키 부재는 NULL(0으로 대체 금지). |
| `POW10_NON1` | `{10, 100, 1000, 10000, 1000000, 100000000, 1000000000000}` 및 각 역수. 배율 `r`이 `10^k`의 **±2% 이내**(`abs(r/10^k − 1) ≤ 0.02`)이고 `r` 자체는 1±5% 밖일 때 “단위 배율”로 본다. |
| `SUM_TOL` | 합계 vs 총액 허용오차 **2%**(`abs(sum−funding)/funding > 0.02` = 불일치; 제품 `reconcile` ⑧⑩과 동일). |
| `PER_SHARE_TOL` | `issuePrice×newShares` vs `fundingAmount` 허용오차 **1%**(제품 ⑦과 동일). |
| `MAX_MEANINGFUL_AMOUNT` | 100,000,000,000,000원(100조) 초과 → 단위 오독 후보(제품 `isPlausibleAmount`와 동일). |
| `MIN_MEANINGFUL_AMOUNT` | 1,000,000원 미만 + `isIssuanceDecision` 서식 → 제품 게이트 ⑤와 동일. |
| `FORM_ISSUANCE` | `isIssuanceDecision`과 같은 계열: 제목에 `/발행\s*결정|유상증자\s*결정|사채\s*발행|자기\s*전환사채\s*매도|증권\s*신고서/` (SQL에서는 `form_guess='issuance'`) — **L2에서 `classifyReportForm`으로 확정**. |
| `EXPLAINED_REASON` | `gateIssues[].reason`이 차액을 설명하는 문구: `발행제비용`, `상장주선인 의무인수분`, `순조달`, `대표 대상자만 기재`, `공모 서식` — 이 문구가 있는 불일치는 단위·합계 오염이 아니다. |
| `PARTIAL_LIST_PHRASE` | `상위 N명만 기재`, `전체 대상자는 기재하지 않`, `일부만 기재` 등 원문 설명(제품 `sanitizeRecipients`·`recipient_sum_mismatch`와 동일 정규식 계열). L2에서만 원문으로 확인. |

### 3.4 보고 단위·중복 규칙

- **finding key** = `(receipt_no, rule_id, field_path)`. 같은 행의 같은 규칙·같은 필드는 한 번만.
- 한 행이 여러 유형에 걸릴 수 있다(§5). 보고는 “유형별 finding 목록”과 “**고유 접수번호 집합**”을 **분리**한다. 유형별 건수를 더해 전체 오염 건수라고 하지 않는다(v8.28의 “단순 합산 금지” 원칙).
- 대표(primary) 유형은 §5.2 우선순위 규칙으로 정하고, 모든 secondary 히트는 별도 표시한다.

### 3.5 조사 실행 절차(승인 후) — 부하·안전의 단계

1. **Preflight**: `Q00`~`Q06`만 실행. 컬럼·관련 테이블 존재, 인덱스, 추정 행수, 이슈 시드 분포 확인. `dart_disclosures` 실제 행수가 17,401의 10배 이상/절반 이하이면 **멈춤**.
2. **L1 페이지 실행**: `Q-Kxx`를 PK id keyset으로 `WHERE d.id > :page_start AND d.id <= :page_end ORDER BY d.id LIMIT 2000`씩(`:page_end`는 Q04의 `max_id` 이상, 예: 1000000000). 한 페이지가 2000행을 반환하면 반환 최대 id를 다음 `:page_start`로 삼아 이어 조회하고, 2000행 미만이면 종료. **각 페이지는 개별 `BEGIN TRANSACTION READ ONLY … ROLLBACK`**.
3. **실패 처리**: `statement_timeout` 초과 시 그 페이지를 중단하고 **페이지 크기를 500으로 줄여 재시도**(같은 조회를 반복 실행하며 부하를 키우지 않는다). 그래도 실패하면 중단·보고.
4. **L1 산출 고정**: 후보 finding 목록을 로컬 파일로 저장하고 해시 고정.
5. **L2 반출(별도 승인)**: 후보 접수번호에 한정해 `dart_raw_documents` 본문을 오프라인으로 읽어 대조. **본문은 채팅·보고에 원문 그대로 싣지 않는다**(해시·범위·수치만).
6. **L3 판정**: 정상 대조군 오탐 검증 포함해 유형별·규칙별 표 확정·보고.

### 3.6 정상 대조군 설계(오탐 검증 기준)

| 대조군 | 정의 | 기대 |
|---|---|---|
| NC-01 정상 골든 | `tests/golden` 63문서의 D-03 기준 공개 출력(변경 0) | K01·K02·K03·K05·K06·K08 신호 0 (기존 정상값 보존) |
| NC-02 회귀 코호트 33 | `cohort33` 33접수번호(D-03 후보 33/33 동일) | K01·K07 **알려진 양성** — 오탐 검증이 아니라 “규칙이 실제로 잡는지” 양성 대조로 사용 |
| NC-03 게이트 설명 불일치 | `gateIssues`에 `funds_sum_mismatch`·`recipient_sum_mismatch`(info)로 `EXPLAINED_REASON`·`공모`·`부분 기재`가 붙은 행 | K01·K07로 잡히지 않아야 함 |
| NC-04 다회차 정상 문서 | `priceAdjustments`·`mergerAdjustment`·`outstandingBonds`에 회차가 복수인 정상 행(가액조정 안내 등) | K05 신호 0(다회차 자체는 오염 아님) |
| NC-05 정정 공시 | `originalDisclosureDate`·`correctionItems`·`correctionReason` 보유 정상 정정 | K04 신호 0(과거 참조는 정상) |
| NC-06 공모·부분 기재 | `issuanceMethod` 공모 또는 원문 부분 기재 문구가 있는 정상 행 | K02·K03·K07의 합계 부족 신호 0 |
| NC-07 단일 대상자 | `recipientDetails.length=1`·금액=조달금액 | K02 신호 0(개인 금액=총액은 정상) |
| NC-08 0원·null·키 부재 | 실제 0원 / 명시 null / 키 부재(후보 계약) | 0원을 누락·오염으로 잡지 않음; 키 부재를 0으로 만들지 않음 |
| NC-09 제품 게이트 통과 정상 | `gateIssues IS NULL` + 대표 서식(유상증자·CB·증권신고서·발행결과) 무작위 대표 표본(`Q-X04`, id 순 표본 500) | 규칙별 후보 비율이 비정상적으로 높지 않음(오탐률 측정) |
| NC-10 수동 보정 후 정상 | `dart_disclosure_extraction_corrections`의 `corrected_extracted`와 현재 `extracted`가 일치하는 행 | 정상(보정 완료)으로 분류, 오염 아님 |

### 3.7 증거 등급·판정 라벨

| 라벨 | 조건 |
|---|---|
| `CONFIRMED` | L2 원문(또는 원문 재판독)으로 오염이 직접 입증. 증거에 `raw sha256`·`source`·`position(offset/row/col)` 기재 |
| `LIKELY` | L1의 서로 독립된 신호 2개 이상이 같은 필드·경로를 지목하고 L2가 불가/별도 확인 대기 |
| `CANDIDATE` | L1 신호 1개. L2 대기 |
| `FP` | L2에서 원문상 정상임을 확인(예: 발행제비용 설명, 부분 기재, 공모 제외, 다회차 정상) |
| `UNVERIFIED` | 원문 미보유·`partial=true`·`body is null`·16MB 초과 등으로 확인 불가. **0으로 세지 않는다** |

---

## 4. 오염 유형별 설계

> 각 유형의 “모집단”은 **L1 후보 모집단**이고, 확정 모집단은 L2 대조를 통과한 집합이다. 규칙 ID는 `pollution-rules.json`·`readonly-query-plan.sql`과 1:1로 연결된다.

---

### K01 — 금액 단위 미환산

**정의** — 금액 필드가 원문 단위(천원·백만원·억원 등)의 숫자 그대로 저장되거나, 가격 자리에 단위·비가격 수치가 들어가, 실제 원화 금액과 `10^k`(1,000배·100만배·1억배 등) 배율로 어긋난 상태.

**상류 발생 구조**
- 제품 `2d06f52`: 표 단위 선언을 읽지 못한 값, `structured-assemble.ts`의 `issuePrice`·`fundingAmount` 후보 선택, `structured-context.ts`의 `unitPrice`(=`"…10,000원을 수량의 1단위"` — 전자등록 단위) 소비 6곳(U1 `issuance.ts:327` 할인율 폴백·U2 `structured-assemble.ts:92` 초기 발행가·U3 `conversion.ts:243`·U4 `funding.ts:362`·U5 `recipients.ts:38`·U6 debug), 구버전 파서의 단위 미환산.
- 제품 게이트는 `unit_scale_suspect`(조달총액 <1억 & 발행가 <100원 동시)·`amount_above_ceiling`(100조 초과)·`fx_amount_mismatch`만 잡는다. **‘정확히 10^k 배’라는 구조적 검사는 없다.**
- D-03 후보에서도 완전 제거되지 않은 별개 결함(`unitPrice` 유래)은 ⑥ 오염 33 고유 코호트로 남아 있다(§2.7).

**모집단 M-K01** — U0 중 금액·가격·수량 필드 중 하나 이상이 `num()`으로 읽히는 행. (단위 선언·환산 대상이 있는 서식: 유상증자·CB/BW/EB/RCPS·증권신고서·발행결과·가액조정·전환청구 포함.)

**탐지 규칙**

| rule_id | layer | 등급 | 조건(개념) | SQL |
|---|---|---|---|---|
| K01-R01 | L1 | B | `gateIssues`에 `unit_scale_suspect` 또는 `amount_above_ceiling` 존재 | `Q-K01-01` |
| K01-R02 | L1 | A | `funding`>0·`issue_price`>0·`new_shares`>0 이고 `r = funding/(issue_price×new_shares)`가 `POW10_NON1`(±2%) | `Q-K01-02` |
| K01-R03 | L1 | B | `funding`>0, `sum(useOfFundsItems.amount)` 또는 `sum(useOfFundsTranches.items.amount)`>0, 비율 `funding/sum` 또는 `sum/funding`이 `POW10_NON1` | `Q-K01-03` |
| K01-R04 | L1 | B | `funding`>0, `sum(recipientDetails.investmentAmount)`>0(전건 숫자) 비율이 `POW10_NON1` | `Q-K01-04` |
| K01-R05 | L1 | B | `conv_amount`>0·`conv_price`>0, 주식수(`conversionExercise.shares` 또는 `sum(outstandingBonds.convertibleShares)`)과 `conv_amount/conv_price`의 비율이 `POW10_NON1`(10^k면 K01, 그 외 1% 초과 불일치는 K06-R10) | `Q-K01-05` |
| K01-R06 | L1 | C | `funding`>0 & `funding`<1,000,000 이며 `form_guess='issuance'`; 또는 `funding`>100조; 또는 `funding`<1억 & `issue_price`<100 (게이트와 동일 조건) | `Q-K01-01` |
| K01-R07 | L1 | B | `currency`가 KRW 아님 & `foreignAmount`>0 & `exchangeRate`>0 & `funding`>0: `expected=round(foreign×rate)`, `abs(funding−expected)/funding>0.01` 이고 비율이 `POW10_NON1` | `Q-K01-06` |
| K01-R08 | L1 | C | `disclosedDiscountRate`>0 또는 <0, `referencePrice`·`issuePrice`>0: `disclosed` vs `round((issuePrice−referencePrice)/referencePrice×100,1)` 차이 >5%p (역할·배율 혼동 후보; L2 문맥 확인) | `Q-K01-07` |
| K01-R09 | L2 | A | 원문 대조: 해당 필드 라벨/표 인근 단위 선언(`단위: 천원/백만원/억원`)과 저장값 배율이 `10^k`만큼 어긋남, 또는 원문 숫자(단위 환산 후)와 저장값 불일치 | L2(오프라인) |

**상하류 영향 경로**
- 상류: 파서 단위 판정 → `structured` 후보 → `applyStructuredFields` → `fundingAmount`/`issuePrice`/`recipientDetails[].investmentAmount`/`useOfFundsItems`.
- 하류: `summary`(“조달 규모 N억 원”·“발행가액 N원”) → `message_html`·텔레그램 청크 → 공개 API `fundingAmount`·`extracted` → 웹 인스펙터·피드 → 파생 `marketCapRatio`·`conversionMarketCapRatio`·`dilutionRate`·`discountPremiumRate` → 원장 `company_capital_events.amount_delta`·`company_bond_tranches.issued_amount`·`terms_detail`.

**유형 중복** — K06(가격 역할)·K07(보류 금액 재노출)·K08(옛 미환산 금액이 배열에 잔존)·K02(억원 단위 값이 ‘개인 금액’처럼 보임). 단 `POW10_NON1` 배율이 확인되면 **K01이 primary**이고 K02/K06은 secondary.

**오탐(False Positive) 위험**
- 소액공모·실제 소액(정상): `funding<1억`이라도 발행가가 정상(≥100)이고 서식이 발행결정이 아니면 정상.
- 외화 표기: `currency` ≠ KRW에서 `foreignAmount×exchangeRate`가 `funding`과 일치하면 정상.
- 발행제비용·의무인수분·순조달 차액(합계 불일치를 설명): 배율이 10^k가 아니고 `EXPLAINED_REASON`이 있으면 제외.
- 라운딩(억원 표시 소수 1자리): ±2% 허용오차로 흡수. 10배·1000배·1e6·1e8만 본다.
- `10,000` 같은 특정 값을 “의심”으로 지정하지 않는다(전자등록 단위 같은 비가격 숫자는 **역할 문맥(K06-R09)**과 배율로만 잡는다).

**정상 대조군** — NC-01, NC-03(설명 불일치), NC-08(0원·null·키 부재), 외화 일치 행, 소액공개 정상 행, `issuePrice×newShares == fundingAmount`(비율 1).

**기존 증거** — `03-unitprice-upstream-semantic-audit.md`(unitPrice 6소비·33 고유 코호트), `01-ext01-total-amount-correction.md`(제품 내부 값은 정확·보고서만 오기 → L1 산출과 보고서를 혼동 금지), `extracted-reconcile.ts` 게이트 코드.

**L2 확증 기준** — 원문(보존 `dart_raw_documents`) 해당 표/라벨의 단위 선언과 숫자 셀이 저장값×10^k와 일치하면 `CONFIRMED`; 원문이 없으면 `UNVERIFIED`. 원문을 봐도 단위 선언이 없고 다른 독립 신호(2개 이상)만 있으면 `LIKELY`.

---

### K02 — 그룹 총액의 개인 투자금액 오귀속

**정의** — 병합 셀(ROWSPAN 등)이 여러 대상자 행을 덮는 **블록 총액(GROUP_TOTAL)** 또는 사건 전체 총액(EVENT_TOTAL)이 특정 개인의 `recipientDetails[].investmentAmount`(또는 `subscribers` 대응 금액)으로 저장돼, 개인 금액이 실제보다 과대 표시된 상태.

**상류 발생 구조**
- `parse/structured-readers.ts extractTargetRecipients`(L1008-1065 부근)가 표를 물리 `<TR>` 셀로 토큰화하고 ROWSPAN을 전개하지 않는다(§2.7 03 문서). 금액 셀 1개(ROWSPAN=5 등)의 값이 첫 대상자 행에만 붙거나, 증분 병합으로 이전 행에 남는다.
- 공통 논리 그리드 `parse/tables.ts expandTableRows`(L47-95)는 텍스트 전개만 하고 **물리 셀 신원·상속 여부·소유 범위**가 없다. D-03 후보(v228·RC1·RC2)가 `amountOwnership`·`sourceCellId`·`amountStatus`로 분리(제품 미반영).
- 기존 가드 `sanitizeRecipients`는 합계가 `funding`의 1% 미만/300% 초과면 표를 비우지만, **원문에 “상위 N명만 기재/일부만” 문구가 있으면 합계 검증을 생략**하므로 그런 문서에선 그룹 총액이 남을 수 있다.

**모집단 M-K02** — U0 중 `recipientDetails` 배열 길이 ≥1이고 `investmentAmount`가 숫자인 행. 우선순위: `form_guess='issuance'`(유상증자결정·CB/BW/EB/RCPS·증권신고서·발행결과) 및 `fundingAmount`>0.

**탐지 규칙**

| rule_id | layer | 등급 | 조건(개념) | SQL |
|---|---|---|---|---|
| K02-R01 | L1 | A | 임의 대상자 `investmentAmount > funding×1.005` 또는 `investmentRatio > 100` (개인 금액이 총액 초과 — 불가능) | `Q-K02-01` |
| K02-R02 | L1 | B | 같은 `investmentAmount`(>0)를 **서로 다른 이름 ≥2명**이 공유하고, (그 금액 ≥ funding×0.5) 또는 (서로 다른 이름 행 합 > funding×1.02) → 공유 총액 후보 | `Q-K02-02` |
| K02-R03 | L1 | C | `recipientDetails.len ≥2` & 금액 전건 숫자 & `sum > funding×3` (저장 가드 상한과 동일한 초과 — 가드 우회·부분 기재 문구 문서) | `Q-K02-03` |
| K02-R04 | L1 | B | `gateIssues`에 `recipient_sum_mismatch` severity=hold & `checkedValue > funding×1.02` | `Q-K02-04` |
| K02-R05 | L1 | C | `subscribers`에 없는 이름이 `recipientDetails`에 있거나 그 역(집합 불일치) | `Q-K08-01`(공용) |
| K02-R06 | L2 | A | 원문 논리 그리드 대조: 금액 셀의 `rowSpan>1`(또는 같은 `sourceCellId`가 덮는 대상자 행 ≥2)인데 저장 대상자 행마다 같은 금액을 가짐 → **GROUP_TOTAL 셀 확인** | L2 |
| K02-R07 | L1(후보 반영 후) | A | `amountStatus`/`amountCandidates[].ownership ∈ {GROUP_TOTAL, EVENT_TOTAL}` 인데 공개·저장 `investmentAmount`가 숫자 | 전방 규칙(현재 키 부재 시 무시) |

**상하류 영향 경로**
- 상류: 대상자 표 리더(물리 셀) → `recipientDetails[].investmentAmount` → `subscribers` → `investmentRatio`·`fundingAmount` 대사.
- 하류: 요약·텔레그램의 대상자 금액·비중(“전체 조달규모의 N%”), 웹 인스펙터 `recipientGroupsOf`의 이름별 합산(같은 이름 반복 행 합 → 533.2% 사례), 공개 API `extracted`, 원장 `investors`·`use_of_proceeds`.

**유형 중복** — K03(같은 병합 표에서 행 누락이 동시에 발생), K04(과거 변동내역 표의 블록 총액), K01(억원 미환산 값이 그룹 총액처럼 보임), K07(그룹 총액의 확정 노출), K08(병합 잔존).

**오탐 위험**
- **같은 이름의 반복 행**은 정상(같은 투자자가 여러 회차·변경 블록에 등장) → 반드시 `count(distinct name)`으로 본다.
- 서로 다른 이름이 같은 금액을 각자 투자한 정상 사례: 합계 ≤ funding이고 (원문에서) 단가 일치면 정상. L1 단독으론 후보(C/B)에 그치고 L2에서 확인.
- 단일 대상자(개인 금액 = 조달총액)는 정상(100%) — R01은 `>1.005`만.
- `fundingAmount`가 `issuance` 외 의미(매도대금·전환 등)인 서식에서의 비교 → 형식 스코프로 제외.

**정상 대조군** — NC-07, NC-06, NC-01; 같은 이름 반복 행; 정상 동일 금액·총액 이하 행.

**기존 증거** — `02-hypercorp-table222-full-audit.md`(ROWSPAN 5/5/4, GROUP_TOTAL vs INDIVIDUAL), `04-downstream-roundtrip-audit.md`(“금액 귀속·이력 혼합” 표시 경로), `d03-v228-rc1` amountStatus 계약(GROUP_TOTAL → HELD).

**L2 확증 기준** — 원문 논리 그리드에서 금액 셀이 여러 대상자 행을 덮고 같은 셀에서 왔음이 확인되면 `CONFIRMED`; 원문이 없으면 `UNVERIFIED`.

---

### K03 — ROWSPAN 병합 누락으로 인한 투자자 소실

**정의** — 병합 셀이 있는 대상자 표에서 물리 행 셀 수가 부족한 행이 건너뛰어져, 원문에는 있는 투자자(이름·주식수)가 `recipientDetails`/`subscribers`에서 **누락**된 상태.

**상류 발생 구조**
- `structured-readers.ts extractTargetRecipients`의 `if (!r || r.length <= contract.nameCol) continue`(L1217 부근) — TR0 머리글 계약(nameCol·sharesCol·amtCol)을 물리 셀에 적용 → 물리 2셀 행(ROWSPAN 뒤 행) 통째로 건너뜀. 02·03 문서에서 11행 누락(TR2~5·7~10·12~14) 실측.
- 공통 그리드(`expandTableRows`)는 물리 셀 신원·상속 메타가 없어 “상속 행”을 대상자 이름으로 재사용할지 구분 불가.

**모집단 M-K03** — U0 중 `recipientDetails` 길이 ≥1 또는 `gateIssues`에 `recipient_sum_mismatch`가 있는 U1(공개 피드) 우선 행. 원문 대조는 후보 한정.

**탐지 규칙**

| rule_id | layer | 등급 | 조건(개념) | SQL |
|---|---|---|---|---|
| K03-R01 | L1 | B | `gateIssues`에 `recipient_sum_mismatch` severity=hold(부분 기재·공모 설명 아님) 이고 `checkedValue < funding×0.98` | `Q-K03-01` |
| K03-R02 | L1 | C | `recipientDetails.len ≥1`, 금액 전건 숫자, `sum < funding×0.98`, `form_guess='issuance'`, `issuanceMethod`에 `공모` 없음, 제목에 `공모|주주배정|주주우선공모` 없음 | `Q-K03-02` |
| K03-R03 | L2 | A | 원문 논리 그리드: 대상자 표의 논리 행(상속 `inherited=true` 이름 칸 제외) 이름 집합 - 저장 `recipientDetails` 이름 집합 ≠ ∅ (누락 ≥1) 이고, 누락 행이 물리 셀 수 부족(≤ 머리글 이름열)으로 `continue`되는 모양 | L2 |
| K03-R04 | L1 | C | `subscribers`에 있으나 `recipientDetails`에 없는 이름 ≥1 (또는 역) — 행 단위 소실 신호(형식상 정상 차이 가능) | `Q-K08-01`(공용) |
| K03-R05 | L2 | B | 원문 대상자 표에 `ROWSPAN>1` 셀이 있고, 그 셀이 덮는 블록의 대상자 수 > 저장 행 수 | L2 |
| K03-R06 | L1 | C | `recipientTableRejected IS TRUE` (표 거부로 비워진 행 — 소실이 아니라 거부. 오탐 방지용 분류 컬럼) | `Q-K03-02` |

**상하류 영향 경로**
- 상류: 대상자 표 물리 행 토크나이저 → 건너뜀 → `recipientDetails`/`subscribers` 부분 집합.
- 하류: 대상자 금액 합·비중 왜곡, 요약·텔레그램 “투자자 N명” 누락, 공개 API·웹 인스펙터, 원장 `investors` 누락(원장이 `recipientDetails` 기반인 경우), `recipient_sum_mismatch` hold(있으면 발송 차단·격리).

**유형 중복** — K02(같은 병합 표의 다른 증상), K04(과거 변동내역 표에서 누락), K08(병합 잔존), K07(합계 불일치 보류가 노출).

**오탐 위험**
- 원문이 **대표 대상자만 기재**한 서식(예: “상위 5명만 기재”)은 누락이 정상 → L2에서 `PARTIAL_LIST_PHRASE` 확인 시 FP.
- 공모 서식(주주배정·일반공모)은 제3자배정분만 대상자로 적는 것이 정상 → `공모` 문구 확인 시 FP.
- `recipientTableRejected=true`는 표 거부(비어 있음)로 소실이 아님.
- 원문이 `partial=true`(뷰어 첫 섹션·첨부 목록 등)면 표가 일부만 온 것 → `UNVERIFIED`, CONFIRMED 금지.

**정상 대조군** — NC-06, NC-04, NC-01; 부분 기재 문구 행; 공모 서식.

**기존 증거** — `02-hypercorp-table222-full-audit.md`(TR2~5·7~10·12~14 누락), `03-rowspan-colspan-audit.md`(`extractTargetRecipients` 물리 행·L1217), `extracted-store-guards.ts`(부분 기재·표 거부).

**L2 확증 기준** — 원문 논리 그리드에서 누락 이름·주식수·금액 셀이 확인되고 물리 셀 수 부족 조건과 일치하면 `CONFIRMED`; `partial`이면 `UNVERIFIED`.

---

### K04 — 과거 발행 이력/사건 혼입

**정의** — 현재 공시의 주된 사건이 아닌 **과거 발행 이력·재무주석·이전 사건의 수치/대상자/조건**이 현재 사건의 저장 필드로 들어온 상태.

**상류 발생 구조**
- 현행 파서의 문맥·귀속 분리: `structured-context.ts`는 `documentText` 전체 부분일치(`신주의 종류와 수`·`증권신고서(지분증권)` 등)로 서식/사건을 오분류할 수 있고, 인용 절(과거 유상증자·과거 CB·재무주석)을 현재 사건과 구분하지 못하는 경로가 있었다. `extracted-integrity.ts` ⑦-4/⑦-5·③-5가 일부(주식 공시 사채명칭·다회차 불일치·무전환권 채무증권) 정리하지만 **과거 표의 수치 자체를 현재 사건 수치로 읽는 것**은 못 잡는다.
- D-03 격리 후보가 `temporalRole`(CURRENT/HISTORICAL…)·사건 정체성·`roundProvenance`·scope 계약으로 분리(제품 미반영).
- 실증 원형: 하이퍼코퍼레이션(표222=과거 변동내역, `EQUITY:15회`=재무주석 과거 제15회 CB), 블루엠텍(주식 공모에 과거 제2회 CB 조건부 전환가 10,500), AUTH-S01/S02(본문 서술 fallback 회차가 과거 CB 사건 회차).

**모집단 M-K04** — U0 중 발행·자금조달 관련 서식(`form_guess in ('issuance','rights_issue','prospectus')` 또는 제목에 `증권신고서|유상증자|전환사채|신주인수권|교환사채|제3자배정|유상증자 결정`)이고 금융 필드 하나 이상 존재.

**탐지 규칙**

| rule_id | layer | 등급 | 조건(개념) | SQL |
|---|---|---|---|---|
| K04-R01 | L1 | B | 지분증권·주식 발행 서식(제목/카테고리에 `증권신고서(지분증권)`, `유상증자`, `주주배정`, `주주우선공모`이고 사채 단어 없음)인데 사채 조건(`couponRate`,`maturityRate`,`lowestAdjustmentPrice`,`conversionPeriod`,`conversionAmount` 중 비-null, `callOption`,`refixing` 존재, `exactIssuanceName`에 사채/전환사채/신주인수권) | `Q-K04-01` |
| K04-R02 | L1 | B | `issueRound` 비-null 인데 서식이 `equity_prospectus`(지분증권 신고서) 또는 `rights_issue`(유상증자결정·제3자배정·주주배정) → 회차 개념 없는 서식에 회차 | `Q-K04-02` |
| K04-R03 | L1 | B | `issueRound` 숫자와 `exactIssuanceName` 숫자 불일치, 또는 `issueRound`가 같은 행의 `priceAdjustments[].issueRound`·`mergerAdjustment.rows[].round`·`outstandingBonds[].name` 숫자 집합에 없음 | `Q-K05-01`(공용) |
| K04-R04 | L1 | C | `convertibleBondRights === false` 인데 `conversionPrice`·`lowestAdjustmentPrice`·`newShares`·`dilutionRate`·`conversionPeriod` 중 비-null(제품 게이트 ③-5가 지우지 못한 옛 저장분) | `Q-K04-03` |
| K04-R05 | L1 | C | `outstandingBondsInheritedFrom` 비-null (상속 자체는 정책상 정상 — 검토 앵커) | `Q-K04-04` |
| K04-R06 | L1 | C | `originalDisclosureDate` 비-null & `correctionItems` 비어 있지 않음(정정 문서 정상 — 검토 앵커, 값이 제목·날짜와 모순될 때만 승격) | `Q-K04-04` |
| K04-R07 | L2 | A | P0-A 재구성 후보 파서로 원문 재판독: 후보가 다른 사건/회차(`HOLD`·`null`·`다른 round`)로 판정하거나, 현재 사건을 주식 공모로 분류(평문 주식 신고서)했는데 저장값에 사채·과거 조건이 있음 → 과거 사건 혼입 확인 | L2 |
| K04-R08 | L2 | B | 원문에서 저장 `recipientDetails` 이름·금액이 나온 절이 과거 이력·변동내역·재무주석·관련공시 인용 구역이고 현재 사건 절이 아님이 확인 | L2 |

**상하류 영향 경로**
- 상류: 문서 전체 문맥/섹션 귀속 → `structured-context`·`structured-align`·`structured-assemble` → `issueRound`·조건·대상자·금액.
- 하류: `summary`·텔레그램(현재 공모 규모·조건으로 표시), 공개 API·웹, 원장(과거 회차의 잔액·전환가·투자자로 덮임 → `company_bond_tranches`), 파생 `totalOverhang`·`dilutionRate`.

**유형 중복** — K05(회차 유입은 사건 혼입의 하위·형제 — §5.2 우선순위), K06(과거 CB 전환가의 역할), K01(과거 금액의 단위), K07(과거 값 확정 노출), K08(이전 사건 배열 잔존).

**오탐 위험**
- **정정 공시**(`originalDisclosureDate`·`correctionReason`·`correctionItems`): 과거 원공시 참조는 정상.
- `relatedDisclosures`의 과거 공시 나열은 정상.
- `outstandingBonds`는 과거 회차 잔액 표로 **정상적으로 과거 회차 포함**(`isCurrentIssue=false` 구분).
- 지분증권 공모에 RCPS(전환우선주) 조건은 정상(`preferredStockTerms`·`equityStockKind='RCPS'`).
- 복합 증권(CB+BW 등) 문서의 복수 조건은 정상.
- 같은 투자자가 과거·현재 양 사건에 모두 등장 가능.

**정상 대조군** — NC-05(정정), NC-04(다회차 정상), NC-01; 지분 공모의 RCPS 정상; `convertibleBondRights='false'` 없는 행.

**기존 증거** — `02-hypercorp-table222-full-audit.md`(표222 과거 변동내역·`EQUITY:15회` 재무주석), `04-bluemtec-projection-contract.md`(주식 공모 vs 과거 제2회 CB), `d03-v827-auth-s-final` AUTH-S01/S02(과거 CB 회차 fallback), `extracted-integrity.ts` ⑦-4/③-5.

**L2 확증 기준** — 원문에서 해당 값의 소속 절·절 제목·날짜가 현재 사건이 아님을 확인하면 `CONFIRMED`. 원문 미보유는 `UNVERIFIED`.

---

### K05 — 다른 CB/증권 회차 유입 (본문 fallback 회차 포함)

**정의** — 현재 사건·증권의 회차가 아닌 **다른 회차(과거·다른 증권·본문 서술 fallback 회차)**의 회차·조건이 현재 `issueRound`/`exactIssuanceName`/전환 조건으로 저장·전파된 상태.

**상류 발생 구조**
- `structured-context.ts` `resolveIssueRound`·`fallbackRound`·`detailedRoundKey` 등(접힌 공개 회차 `resolvedRoundDigits`), `structured-assemble.ts` 정리 단계, `structured-align.ts`의 커버리지 회차 덮어쓰기.
- AUTH-S 실증: 제목/SEQ_NO/발행조건 표 같은 정본 근거 없이 **본문 서술의 회차**(과거 제3회 CB 설명·재무주석)가 `issueRound`로 채택됨. 동결 후보(RC2+Δ+AUTH)는 본문 fallback 회차로 기존 정상 사건을 교체(REPLACE)할 수 있었고, AUTH-S 델타가 `roundProvenance='body'`를 재투영 권한에서 제외.
- `extracted-store-guards.ts enforceRoundScope`: 가액조정 공시의 사채 조건(이자율·콜옵션·만기·전환기간)을 비운다 — 회차 조건 스코핑의 기존 방어.

**모집단 M-K05** — U0 중 `issueRound`·`exactIssuanceName`·`conversionPrice`·`priceAdjustments`·`outstandingBonds`·`conversionExercise` 중 하나 이상 존재하는 행(사채·전환 조건 관련 서식 중심).

**탐지 규칙**

| rule_id | layer | 등급 | 조건(개념) | SQL |
|---|---|---|---|---|
| K05-R01 | L1 | B | 회차 토큰 집합(issueRound·exactIssuanceName·outstandingBonds.name·priceAdjustments.issueRound·priceAdjustmentNotice.round·conversionExercise.rounds.round·mergerAdjustment.rows.round)에 서로 다른 숫자 ≥2개가 있고 `issueRound` 숫자와 `exactIssuanceName` 숫자가 다름 | `Q-K05-01` |
| K05-R02 | L1 | B | 제목에 회차 숫자(`제N회`)가 있고 `issueRound` 숫자와 불일치 | `Q-K05-02` |
| K05-R03 | L1 | B | `issueRound` 숫자 ≠ `exactIssuanceName`의 `제N회` 숫자(둘 다 존재) | `Q-K05-01` |
| K05-R04 | L1 | B | `priceAdjustment.issueRound`(단수 객체) ≠ `issueRound` 또는 `priceAdjustments[].issueRound`에 `issueRound`와 다른 값이 다수 | `Q-K05-01` |
| K05-R05 | L1 | C | `outstandingBonds` 다수 행 중 `conversionPrice`가 `issueRound` 회차가 아닌 행의 `conversionPrice`와 정확히 같음(교차 회차 조건 의심) | `Q-K05-03` |
| K05-R06 | L1 | B | `lowestAdjustmentPrice > conversionPrice` (둘 다 숫자) — 회차·역할 혼동의 잔존 신호(게이트 ②가 지우지 못한 옛 행) | `Q-K06-01`(공용) |
| K05-R07 | L1 | C | `conversionExercise.rounds`가 다수이고 단수 `conversionExercise.{amount,price,shares}`가 어느 한 회차 값과도 일치하지 않음(혼합 집계 의심) | `Q-K05-04` |
| K05-R08 | L1 | C | `priceAdjustments[].issueRound`와 그 항목의 `before/after`가 다른 회차의 `priceAdjustments`와 중복·역행 | `Q-K05-05` |
| K05-R09 | L2 | A | 원문 회차 출처 판정: 저장 `issueRound`가 본문 서술(재무주석·과거 설명)에만 있고 제목·SEQ_NO·발행조건 표 등 정본에 없음(=body fallback) → 다른 회차 유입 후보/확정; 또는 제목·표의 정본 회차와 저장 회차가 다름 → 확정 | L2(round provenance) |
| K05-R10 | L2 | B | 대상 조건(전환가·주식수·기간)이 원문에서 저장 회차가 아닌 다른 회차 표/문장에만 존재 | L2 |

**상하류 영향 경로**
- 상류: 회차 결정(`issueRound`)·정확명(`exactIssuanceName`) → scopeIdentity/사건 정체성(후보) → 조건 필드 매칭(`lastConsistentBondRowTerms` 등).
- 하류: 공개 `issueRound`·`exactIssuanceName`, 대상자·전환 조건, `summary`·텔레그램, 원장 `company_bond_tranches.round_no`·`initial/current_conversion_price`·`floor_price`·`potential_shares`.

**유형 중복** — K04(사건 혼입과 강하게 겹침: 과거 사건 회차면 K04 primary, 같은 사건 내 다른 회차·본문 fallback이면 K05 primary), K06(역할 혼합), K01(단위), K07(유입 값 노출).

**오탐 위험**
- **다회차 정상 문서**(`priceAdjustments` 3개 회차의 가액조정 안내, `outstandingBonds` 전 회차 현황 표, 합병 조정 2회차) — 회차가 여럿인 것 자체는 정상. `issueRound`가 null인 다회차 안내 공시는 정상(NC-04).
- 표 행의 회차(`priceAdjustmentNotice[].round` 등)와 공개 `issueRound`가 원래 다른 의미(예: 전 회차 잔액 표)일 수 있음 → “현재 사건 조건”과 연결된 필드만 본다.
- 제목의 `제155-1회` 같은 하이픈 회차·연도 숫자(2024 등)를 회차로 오인하지 않도록 `제\s*(\d+(?:-\d+)?)\s*회` 계열만 회차 토큰으로 뽑는다.
- 정정 문서의 정본 회차는 정상(AUTH-S03 긍정 대조).

**정상 대조군** — NC-04, NC-05, NC-01; `issueRound=null`인 다회차 조정 공시; AUTH-S03형(제목 정본 회차 + 과거 회차 공존 → 정본 선택).

**기존 증거** — `d03-v827-auth-s-final-20261228/00-AUTH-S-FINAL-REPORT.md`(AUTH-S01~03 12/12, `roundProvenance`), `02-hypercorp-table222-full-audit.md`(`EQUITY:15회`), `03-rowspan-colspan-audit.md`(`사채의 종류/회차` 스캔 오염원), `extracted-integrity.ts` ②⑦-4⑦-5.

**L2 확증 기준** — 원문 정본(제목·SEQ_NO·발행조건 표)과 저장 회차 불일치, 또는 저장 회차의 출처가 본문 서술뿐임을 확인하면 `CONFIRMED`/`LIKELY`(후자는 원문 XML 없이 평문만 있을 때).

---

### K06 — 전환가격 역할 혼합 (최초·최저조정·공모희망가·조건부)

**정의** — `conversionPrice`·`lowestAdjustmentPrice`·`issuePrice`·`referencePrice`·`disclosedDiscountRate` 등 가격 필드에 **다른 역할의 값**(최초 전환가/조정 후 전환가/리픽싱 하한/공모희망가 밴드/조건부 시나리오 가격)이 들어가거나 역할이 뒤바뀐 상태.

**상류 발생 구조**
- `structured-context.ts` `plainStockProspectus`·`isRightsIssueDocument` 등 전문 부분일치 오분류, `structured-fields/conversion.ts`의 후보 선택(ACODE·정정 후·본문 문장·표), `structured-context.ts` `unitPrice` 소비(U3 `conversion.ts:243`), `structured-align.ts` 정리.
- 블루엠텍 실증: 공모희망가 하단 15,000원의 70% 리픽싱 반영 **조건부** 전환가 10,500원(문서 유일 문단)이 공개 `conversionPrice` 후보가 됨(견적 계약상 주식 공모는 null이 정합). `lowestAdjustmentPrice`는 문서에 용어 0회.
- D-03 후보가 `scope \"security\"` 강제·`stripBondTermsOfStockProspectus`·역할 분리로 개선(제품 미반영).

**모집단 M-K06** — U0 중 `conversionPrice`·`lowestAdjustmentPrice`·`issuePrice`·`referencePrice`·`disclosedDiscountRate`·`priceAdjustments`·`conversionPriceHistory`·`conversionExercise` 중 하나 이상이 존재하고 값이 숫자인 행.

**탐지 규칙**

| rule_id | layer | 등급 | 조건(개념) | SQL |
|---|---|---|---|---|
| K06-R01 | L1 | B | `lowestAdjustmentPrice > conversionPrice` (둘 다 숫자) — 제품 게이트 ②가 저장 시 지우지만 옛 저장분 잔존 | `Q-K06-01` |
| K06-R02 | L1 | C | `lowestAdjustmentPrice`가 `issuePrice` 또는 `referencePrice`와 ±0.5% 이내로 같음 — 하한 자리에 발행가/기준주가 의심 | `Q-K06-02` |
| K06-R03 | L1 | B | `conversionPrice / referencePrice`가 0.70·0.80·0.85·0.90(또는 1.0·1.3 등 역할 배율) ±0.5%이고 `hasPriceDeclineRefixing=true` 또는 `conversionPriceHistory`에 다른 값 존재 — 조건부·조정 후 가격 승격 의심 | `Q-K06-03` |
| K06-R04 | L1 | B | 가액조정 안내 공시(`제목`에 `전환|행사|교환가액 … 조정`)의 `conversionPrice`가 `priceAdjustments[].after`(또는 `priceAdjustment.after`)·`conversionPriceHistory` 마지막 값과 다름(전/후 역할 혼동) | `Q-K06-04` |
| K06-R05 | L1 | C | `conversionPriceHistory` 비어있지 않고 `conversionPrice`가 그 안에 없음(이력=조정분만 일 수 있어 약신호) | `Q-K06-05` |
| K06-R06 | L1 | B | `referencePrice`·`issuePrice`>0: `disclosedDiscountRate`가 `(issuePrice−referencePrice)/referencePrice×100`(±5%p)과 다름; 또는 `premiumRate`·`discountPremiumRate`가 `(referencePrice/currentPrice−1)×100`(±5%p)와 다름(가격 쌍 오용) | `Q-K06-06` |
| K06-R07 | L1 | B | 지분증권·주식 공모 서식인데 `conversionPrice`·`lowestAdjustmentPrice`·`conversionPeriod`·`conversionAmount`·`couponRate`·`maturityRate` 중 비-null (K04-R01과 교차 — 사건 원인이 과거면 K04, 현재 문서 내 다른 증권·역할이면 K06) | `Q-K04-01` |
| K06-R08 | L1 | B | `conversionAmount`>0 & `conversionPrice`>0 & ( `conversionExercise.shares` 또는 `convertibleShares` )>0: `conversionAmount/conversionPrice`와 주식수 비율이 1±1% 밖 — **10^k면 K01-R05**, 그 외 불일치는 K06 | `Q-K06-07` |
| K06-R09 | L2 | A | 원문 역할 문맥 대조: 저장 `conversionPrice`/`lowestAdjustmentPrice` 숫자가 원문에서 `공모희망가액` 밴드·`희망 공모가액 하단 기준 리픽싱 반영` 같은 **조건부 문장**이나 `최초 전환가격`/`조정 후 전환가액`/`최저 조정가액` 중 다른 라벨 문맥에만 위치 → 역할 혼합 확인 | L2 |
| K06-R10 | L1 | C | `lowestAdjustmentPrice` 비-null 인데 `refixing` null & `hasPriceDeclineRefixing`이 true가 아님(하한만 있고 리픽싱 근거 부재 — 약신호) | `Q-K06-08` |

**상하류 영향 경로**
- 상류: 가격 후보 수집(`issuance.ts`·`conversion.ts`·`structured-assemble.ts`·`structured-align.ts`) → `structured` → 저장 `extracted` → 파생 `discountPremiumRate`·`conversionShares`·`dilutionRate`·`totalOverhang`.
- 하류: `summary`·`message_html`(“전환가액 N원”), 공개 API `extracted.conversionPrice`·`lowestAdjustmentPrice`, 웹 인스펙터, 원장 `initial_conversion_price`·`current_conversion_price`·`floor_price`·`potential_shares`, 희석률.

**유형 중복** — K05(같은 회차 문제의 가격 축), K04(과거 CB 조건), K01(단위 배율은 K01 우선), K07(보류·충돌 금액 노출), K08(옛 가격 이력 잔존).

**오탐 위험**
- 정상 가액조정 공시(`conversionPrice` = 조정 후, `priceAdjustments.after`와 일치) → R04가 잘못 잡지 않도록 이력·after와 비교.
- 우연히 `conversionPrice ≈ referencePrice` 또는 배율 0.7 등과 일치하는 정상 계약(리픽싱 하한=최초가의 70%는 흔함) → L1은 C/B, L2 문맥 확인 없이 CONFIRMED 금지.
- RCPS(전환우선주) 전환 조건은 정상(`preferredStockTerms`, `equityStockKind='RCPS'`).
- `disclosedDiscountRate`는 원문 표기(기준주가 기준 할인율)일 수 있어 재계산과 다를 수 있음 → `fieldSources`가 `xml`인지 확인, 차이만으로 확정 금지.
- `conversionPriceHistory`는 조정 이력만 담을 수 있어 `conversionPrice` 미포함이 정상일 수 있음 → C.

**정상 대조군** — NC-01, NC-04(다회차 정상), RCPS 정상; 게이트가 null로 정리한 정상 행.

**기존 증거** — `04-bluemtec-projection-contract.md`(10,692/15,000/10,500 역할, `최저 조정가액` 0회), `d03-v228-rc1` 계약(역할 분리), `extracted-integrity.ts` ②·⑦-4·③-5, `extracted-reconcile.ts` `bond_share_mismatch`.

**L2 확증 기준** — 원문 라벨·문장 문맥으로 역할이 다름을 확인하면 `CONFIRMED`; 원문 평문만 있고 표 구조가 없으면 `LIKELY`.

---

### K07 — 내부 충돌·보류 금액의 하류 확정 재노출

**정의** — 파서·게이트가 내부적으로 **충돌/보류**로 판정한 금액(또는 보류 금액)이 저장 `extracted`→공개 API→웹→요약→텔레그램→원장으로 **확정 숫자**처럼 재노출된 상태.

**상류 발생 구조**
- 제품 `2d06f52`: 게이트 `gateIssues`는 저장되지만 `gateIssues`에 `amountStatus` 같은 공개 상태가 없다. `toPublicExtracted`는 `gateIssues`·`fieldSources`만 제거 → 금액은 그대로 공개. 웹 `recipientGroupsOf`는 `investmentAmount`가 숫자면 표시하고, 키 부재 시 `shares×issuePrice` 파생. 텔레그램 렌더러는 금액을 확정 표현.
- `disclosure-dispatch.ts`는 `CORE_NUMBER_FIELDS`·`CORE_NUMBER_CODES`의 `hold`만 발송 차단(격리)하고, 나머지 `hold`(recipient_sum_mismatch·funds_sum_mismatch 등)는 **사유만 남기고 발송**. 발송된 메시지엔 금액이 그대로 보인다.
- D-03 후보가 `amountStatus: HELD|CONFLICT`·`amountCandidates`·공개 변환 강제 null·웹 파생 차단으로 해소(제품 미반영).

**모집단 M-K07** — U0 중 `gateIssues`/`invariants`에 hold 이슈가 있거나 금액 산술 모순이 있는 행 전체. 노출 등급: `feed_visible`(공개 API) / `telegram_sent` / `admin_only`.

**탐지 규칙**

| rule_id | layer | 등급 | 조건(개념) | SQL |
|---|---|---|---|---|
| K07-R01 | L1 | A/B | `gateIssues`에 `severity='hold'` & `code ∈ {funds_sum_mismatch, funds_tranche_total_mismatch, funds_tranche_above_issue, bond_share_mismatch, recipient_sum_mismatch, fx_amount_mismatch, amount_above_ceiling, dilution_inconsistent, unit_scale_suspect, maturity_before_issue}` 인데 해당 필드의 저장값이 **여전히 숫자**(지워지지 않음) — 충돌 기록과 노출 값 공존 | `Q-K07-01` |
| K07-R02 | L1 | A | 저장값 재계산 모순(게이트 누락 포함): (a) 대상자 금액 > funding×1.005; (b) 대상자 합 vs funding 2% 초과(부분/공모/설명 제외); (c) 자금사용 합 vs funding 2% 초과; (d) issuePrice×newShares vs funding 1% 초과; (e) conversionAmount vs conversionPrice×shares 1% 초과; (f) `amount_above_ceiling` 조건 | `Q-K07-02` |
| K07-R03 | L1 | B | `gateIssues[].checkedValue`가 현재 저장값/재계산값과 다름(스냅샷 불일치 = 값 변경·병합 잔존 신호) | `Q-K07-03` |
| K07-R04 | L1 | B | 위 R01/R02 후보가 **노출 범위**: `public_feed_visible=true`(API 노출) 또는 `status='sent'`·`sent_at`·`telegram_message_id`·`message_html` 존재(텔레그램 노출) | `Q-K07-04` |
| K07-R05 | L1 | B | `dart_telegram_chunks`(같은 receipt, `status='sent'`, `message_type`이 `'test_disclosure'` 아님)에 충돌 금액 숫자가 텍스트로 등장 | `Q-X02` |
| K07-R06 | L1 | B | 원장 전파: `company_capital_events.receipt_no` 또는 `company_bond_tranches.source_receipt_no`가 후보 행이고 `amount_delta`·`issued_amount`·`outstanding_amount`·`terms_detail`이 존재(특히 `verification_status='verified'`) | `Q-X03` |
| K07-R07 | L1(전방) | A | 후보 반영 후: 행 `amountStatus ∈ {HELD, CONFLICT}` 또는 `amountCandidates` 비어있지 않은데 저장·공개 `investmentAmount`가 숫자 → 직접 위반(현재는 키 부재 시 무시) | `Q-K07-05` |
| K07-R08 | L1 | B | 옛 `invariants[]`(hold:true) 잔재가 있고 관련 필드가 숫자 | `Q-K07-01` |
| K07-R09 | L1 | C | `released_holds` 비어있지 않은데 같은 코드의 hold 사유가 여전히 존재(미해결 해제) | `Q-K07-06` |

**상하류 영향 경로**
- 상류: 내부 판정(`internalDecisions`·`gateIssues`) → 저장 시 지위 미보존 → 공개 필드로 평탄화.
- 하류: **공개 API(`extracted`·`fundingAmount`) → 웹 인스펙터·피드 → 정형 요약(`summary`) → 텔레그램(`message_html`·`dart_telegram_chunks`) → 원장(`amount_delta`·`issued_amount`·`terms_detail`)**. API는 `status` 필터가 없어 `quarantined` 행도 범위에 들면 노출된다.

**유형 중복** — K01·K02·K06의 “노출 단계” 공통 증폭기. 루트 유형이 있는 행에 K07은 **노출 finding**으로 별도 보고(루트 원인과 합산하지 않음). K08(병합 잔존이 만든 스냅샷 불일치), K09(소실 후 재노출).

**오탐 위험**
- `gateIssues`의 `severity='info'`(`source_mismatch`, `funds_item_above_issue`, 설명 붙은 `recipient_sum_mismatch`)는 충돌이 아니다 → 제외.
- hold지만 게이트가 값을 비운 경우(필드 null·빈 배열)는 정상 해소 → R01은 “저장값 숫자” 조건으로 제외.
- `EXPLAINED_REASON`(발행제비용·의무인수분·순조달)이 reason에 있는 합계 불일치는 FP.
- 실제 0원·정상 라운딩(≤임계)은 충돌 아님.
- `amount_above_ceiling`은 값이 지워졌으면 해소(정상).
- 공개 노출은 **`publicFeedScopeFilter`를 그대로 재현**해 판단(증권신고서·정기보고서 등은 피드 404이므로 API 노출 아님).

**정상 대조군** — NC-03(설명 불일치), NC-08(0원·null), 게이트가 지운 hold 행, `quarantined`이면서 feed 비노출·미발송인 행(내부 보류만 있고 노출 없음 → K07-R04 미해당).

**기존 증거** — `04-downstream-roundtrip-audit.md`(5억 CONFLICT/HELD → 저장→JSON→API→웹→요약 재노출 재현), `d03-v228-rc1` 계약(amountStatus·HELD/CONFLICT), `disclosure-dispatch.ts`(발송 차단 코드), `routes/public.ts`(status 필터 없음·INTERNAL keys).

**L2 확증 기준** — 표본 텍스트(`summary`·`message_html`·chunk) 또는 공개 범위 확인으로 노출을 확인하면 `CONFIRMED`; `gateIssues`만 있고 노출 범위 밖(비공개·미발송)이면 `LIKELY`.

---

### K08 — 기존 배열 증분 병합으로 인한 오염 잔존

**정의** — 파서 교정 후 새 출력은 정상이어도, 저장 고유 정책(`recipientDetails: composite`, `subscribers: only-if-empty-array`, `useOfFundsItems: only-if-empty-array`, `conversionPriceHistory/ composite` 등) 때문에 **기존 오염 배열·이전 값이 증분 병합에서 남아** 계속 노출·전파되는 상태.

**상류 발생 구조**
- `extracted-field-policy.ts`: `recipientDetails`는 composite(같은 이름 행에 대표자·최대주주·관계만 보강; 행 교체·제거 없음, 금액 갱신 없음), `subscribers`·`useOfFundsItems`·`correctionItems`는 `only-if-empty-array`(저장 배열이 비어 있을 때만 채움).
- 실증(EXT-V227-08): 기존 오염 객체(10행·6항목, 오염 3행+3항목, 옛 미환산 금액 370/350/…) + v227 교정 출력 → 증분 병합 후 **10행·6항목·오염 3+3·옛 금액 그대로**. 고립 변형도 잔존. `sanitizeRecipients` 단독 0건 제거.
- 다른 사건 기존 배열 + 새 사건 금액 병합 시 “옛 사건 recipients + 새 fundingAmount” 혼합.
- replace 경로(`onReplace='document'`)는 배열을 원문에서 다시 만들지만 K09 위험이 별도.

**모집단 M-K08** — U0 중 배열 필드(`recipientDetails`, `subscribers`, `useOfFundsItems`, `conversionPriceHistory`, `priceAdjustments`, `outstandingBonds`)가 비어있지 않은 행. `parser_version`이 현재(`2026-12-09.1`)가 아닌 구버전 행과 `gateIssues` 스냅샷 불일치 행 우선.

**탐지 규칙**

| rule_id | layer | 등급 | 조건(개념) | SQL |
|---|---|---|---|---|
| K08-R01 | L1 | B | `gateIssues[].checkedValue`(숫자)와 현재 저장값·재계산값 불일치(오래된 배열·값 잔존) | `Q-K07-03`(공용) |
| K08-R02 | L1 | B | `subscribers`·`recipientDetails` 이름 집합 불일치(양쪽 비어있지 않음, 차집합 ≥1) | `Q-K08-01` |
| K08-R03 | L1 | B | `useOfFundsItems` 합계 vs `fundingAmount` 2% 초과 불일치인데 `useOfFundsTranches`(다수) 합계는 funding과 일치(옛 items 잔존·새 tranches 미반영) | `Q-K08-02` |
| K08-R04 | L1 | B | `recipientDetails`에 **같은 이름·같은 금액** 정확 중복 행 ≥2 (병합 중복; 같은 이름 다른 금액은 정상일 수 있음) | `Q-K08-03` |
| K08-R05 | L1 | B | `recipientDetails[].name`·`subscribers[]`에 라벨·숫자만·주식수·역할 표기(`^[\d,.\s-]+$`, `\d[\d,]*\s*주`, `대표이사|대표조합원|감사|사내이사|대표자` 정확/괄호형) — 저장 가드가 못 거른 오염 이름 잔존 | `Q-K08-04` |
| K08-R06 | L1 | C | `useOfFundsItems`와 `useOfFundsTranches`가 둘 다 존재하고 총합·항목이 2% 초과 불일치 | `Q-K08-02` |
| K08-R07 | L1 | C | `conversionPriceHistory`에 중복·비단조 값이 있고 `priceAdjustments`의 `before/after`와 연결 불일치 | `Q-K08-05` |
| K08-R08 | L1 | C | `parser_version`이 구버전(≠`2026-12-09.1` 또는 NULL) & 배열 존재 & `gateIssues` NULL | `Q-K08-06` |
| K08-R09 | L2 | A | P0-A 재구성 후보 파서로 원문을 새로 파싱한 결과와 저장 배열 비교: **저장 배열에만 있는 원소(이름·금액·항목)** 가 있고 그 원소가 오염 신호(라벨·옛 단위·과거 값)를 보이면 → 증분 병합 잔존 `CONFIRMED` | L2 |

**상하류 영향 경로**
- 상류: `applyStructuredFields`(증분 병합) ← `EXTRACTED_FIELD_POLICY`. 파서 교정·재파싱만으로는 저장 오염이 사라지지 않는다.
- 하류: 공개 API `extracted`·웹 인스펙터·`summary`·텔레그램·원장 `investors`/`use_of_proceeds`.

**유형 중복** — K09(병합↔replace 초기화는 저장 주기의 양쪽 문제; K08은 잔존, K09는 소실), K02/K03/K01(잔존 원소의 내용 유형), K07(잔존값 확정 노출).

**오탐 위험**
- 같은 이름 반복 행(다른 금액·다른 회차)은 정상 → “같은 이름 **그리고** 같은 금액”만 R04.
- `subscribers`와 `recipientDetails`는 서식상 다를 수 있음(예: CB 대상자 표 없이 인수인만) → 양쪽 다 있을 때만 비교.
- `useOfFundsItems`·`useOfFundsTranches` 공존은 정상(회차별 표) → 합 비교는 둘 다 완전할 때만.
- 라벨 패턴은 제품 `RECIPIENT_LABEL_PATTERN`과 동일 계열(보증금액·합계·구분 등)로 보수적으로. 정상 회사명(“대표이사” 정확일치 등 비현실적)은 FP 아님.
- 구버전 `parser_version` 자체는 오염이 아니다(단지 우선순위).

**정상 대조군** — NC-01(정상 골든: 잔존 0 기대), NC-10(수동 보정 후), NC-07(단일 대상자), 정상 다회차 documents.

**기존 증거** — `04-downstream-roundtrip-audit.md`(증분 병합 10행·6항목·오염 3+3 잔존, subscribers only-if-empty-array), `extracted-field-policy.ts` 정책표, `extracted-store-guards.ts`(`sanitizeRecipients` 오염 이름 0건 제거).

**L2 확증 기준** — 저장 배열에만 있고 후보 파서 출력에 없는 원소가 오염 신호와 함께 확인되면 `CONFIRMED`. 후보 파서 출력이 없으면 `CANDIDATE`/`UNVERIFIED`.

---

### K09 — `replace` 초기화로 인한 정상 금융정보 소실

**정의** — `replace=true` 재파싱에서 `buildReplacedExtracted`가 문서 파생 필드를 초기화한 뒤, 유입 파싱이 보류(HOLD)/부분/미확정이면 복원이 제한돼 **기존의 정상 금융정보가 null·빈 값으로 소실**된 상태. (또는 보류인데 다른 사건 금융 스칼라가 혼입된 상태 — 소실/혼입 쌍.)

**상류 발생 구조**
- 제품 `2d06f52`: `refreshStoredDisclosureFromSource` replace 경로. RC2 실측(`EXT-RC2-02` FINAL-B01~B05):
  - `replace=true` + 다른 사건 B(CURRENT) + coverage `UNRESOLVED` → HOLD인데 대상자 A 보존·**조달 200억/발행가 2,000/신주 2,000,000/전환가 2,000/기간 B 혼입**.
  - `replace=true` + 같은 사건 + coverage `PARTIAL`(유입 금융 스칼라 null) → **조달·발행가·신주·전환가·기간 null 소실**.
  - `replace=true` + 다른 문서·다른 사건 `SEPARATE_RECORD` → 대상자·구독자·amountCandidates·정체성·marker 보존, **금융 스칼라 5종 null 소실**.
  - `REVISION_HOLD`(정정) → 금융 스칼라 5종 null 소실. `B05` 보류 후 viewer 2차 적용으로 타 사건 REPLACE.
  - 델타 D1/D2(후보): 보류 시 문서 파생 병합 동결 + replace 보류 시 문서 파생 필드 전체 스냅샷 복원. **제품 미반영.**
- `separateRecord`는 상위 소비 0(진단용).

**모집단 M-K09** — U0 중 `extracted_at`이 존재(재파싱/교체 이력)하고 `form_guess='issuance'`이며 핵심 금융 스칼라(§2.4 금액·가격·수량) 중 다수가 null/빈 값인 행; 또는 `gateIssues` hold·원문 부분 문서(`dart_raw_documents.partial=true`)와 겹치는 행. `parser_version` 최신·`extracted_at`이 오래된 행 우선.

**탐지 규칙**

| rule_id | layer | 등급 | 조건(개념) | SQL |
|---|---|---|---|---|
| K09-R01 | L1 | B | `form_guess='issuance'` & 핵심 금융 스칼라 6종 중 ≥4종 null/부재(`fundingAmount`,`issuePrice`,`newShares`,`conversionPrice`,`recipientDetails`, `subscribers`) & 원문 있음(`dart_raw_documents.body IS NOT NULL`) & `dart_raw_documents.partial=true` (또는 gate/본문 부분 문서 신호) | `Q-K09-01` |
| K09-R02 | L1 | C | 위와 같은 결측인데 `gateIssues`에 hold 이슈 존재 & `extracted_at` > `raw.fetched_at`(원문 확보 후 교체 실행) | `Q-K09-02` |
| K09-R03 | L1 | C | `dart_disclosure_issues`에 `severity='hold'` & `field`가 핵심 필드인데 저장값이 null(게이트가 지운 정상일 수도 있음 — L2 필요) | `Q-K09-03` |
| K09-R04 | L1 | C | `dart_disclosure_extraction_corrections` 이력에서 `previous_extracted`에 핵심 값이 있고 `corrected_extracted`·현재값은 null(수동 보정·교체로 소실) | `Q-K09-04` |
| K09-R05 | L2 | A | P0-A 재구성 최종 후보 파서(또는 원문)로 같은 원문을 재독: 후보가 핵심 금융값을 산출하는데 현재 저장값이 null/빈 값이고 게이트가 “정당하게 지운” 사유가 없음 → 소실 확인. 또는 소실 전 값(정정 이력·보존 원문 이전 파싱 결과)이 존재 | L2 |
| K09-R06 | L2 | A | 같은 행에서 `recipientDetails` 등 일부는 보존됐는데 금융 스칼라 5종(조달·발행가·신주·전환가·청약기간)만 null이고 `gateIssues` hold·`extracted_at` 교체 흔적 → RC2 B01~B03형 소실/혼입 확인 | L2 |

**상하류 영향 경로**
- 상류: `refreshStoredDisclosureFromSource` replace → `buildReplacedExtracted` → `applyStructuredFields` 병합/복원 → `persistExtracted`.
- 하류: 소실/null은 공개 API·웹·요약·원장에 “확인 불가/빈 값”으로; **혼입**은 다른 사건 금액·발행가·전환가가 현재 행으로 노출·원장 반영.

**유형 중복** — K08(같은 저장 주기 반대편), K04/K05(혼입의 원인이 다른 사건이면), K07(혼입 값의 확정 노출), K01(소실 후 다른 단위 값이 남은 경우).

**오탐 위험**
- **원래 원문에 없는 필드**가 null인 것(유상증자에 `conversionPrice` null, 증권발행실적에 `fundingAmount` null 등)은 정상 → 핵심 필드 “다수 결측 + 원문에 존재 확인(L2) + 게이트 정당 정리 아님”을 요구.
- 게이트가 모순값을 정당하게 지운 경우(③·⑦ 등)는 소실이 아님 — `gateIssues`·L2 후보 파서로 구분.
- 신규 레코드(NEW_RECORD)가 처음부터 불완전하게 저장된 경우(이전 값 자체가 없음)는 “소실”이 아님 → `created_at ≈ extracted_at`·이전 보정 이력 부재로 구분.
- 정정 공시가 다른 필드를 정당하게 null로 두는 경우.
- 원문 `source_gone`(013) 행.

**정상 대조군** — NC-01, NC-08; 정상 서식별 결측(예: 주식 공모 conversion 관련 null); NEW_RECORD 정상 수집; 게이트 정리 정상 행.

**기존 증거** — `d03-rc2-final-gate-ab-20261227/00-FINAL-AB-REPORT.md`(B01~B05 재현·D1/D2 델타), `00-FINAL-AUTH-REPORT.md`(AUTH-01~04), `d03-v827-auth-s-final`(HOLD 시 기존 A 13필드 보존).

**L2 확증 기준** — 원문/후보 파서가 값을 산출하는데 저장이 null·게이트 사유 없음 → `CONFIRMED`; 원문 미보유·`partial` → `UNVERIFIED`.

---

## 5. 유형 간 중복·교차 매트릭스

### 5.1 중복 강도 매트릭스 (행=원인 유형, 열=관련 유형)

| | K01 | K02 | K03 | K04 | K05 | K06 | K07 | K08 | K09 |
|---|---|---|---|---|---|---|---|---|---|
| **K01** | — | 중 | 약 | 무 | 약 | 중 | **강** | 중 | 약 |
| **K02** | 중 | — | **강** | 중 | 약 | 무 | **강** | 중 | 약 |
| **K03** | 약 | **강** | — | 중 | 약 | 무 | 중 | 중 | 약 |
| **K04** | 무 | 중 | 중 | — | **강** | 중 | 중 | 중 | 약 |
| **K05** | 약 | 약 | 약 | **강** | — | **강** | 중 | 약 | 약 |
| **K06** | 중 | 무 | 무 | 중 | **강** | — | **강** | 약 | 약 |
| **K07** | **강** | **강** | 중 | 중 | 중 | **강** | — | **강** | 중 |
| **K08** | 중 | 중 | 중 | 중 | 약 | 약 | **강** | — | 중 |
| **K09** | 약 | 약 | 약 | 약 | 약 | 약 | 중 | 중 | — |

- **강(强)**: 같은 상류 원인이 두 증상을 함께 낼 수 있음(예: 하이퍼코퍼레이션 표222 → K02+K03+ K04). **별도 finding으로 보고하되 “동일 상류 원인 후보”로 묶는다.**
- **K07은 모든 금액 유형의 노출 증폭기**다: 루트 유형 1개 + K07 노출 1개로 보고(합산 금지).

### 5.2 대표(primary) 유형 우선순위 규칙

1. **값이 null/빈 값으로 사라진 것이 핵심** → **K09**. (값이 틀렸지만 있으면 K09 아님.)
2. **단위 배율 `10^k`가 저장값과 독립 참조 사이에서 확인** → **K01** 우선(같은 행의 K02/K06은 secondary).
3. **같은 금액이 서로 다른 이름에게 공유되었거나 개인 금액 > 총액** → **K02**; 행 자체가 누락(원문 이름 집합 차집합)이면 **K03** 함께.
4. **현재 사건이 아닌 과거 사건·과거 조건의 값** → **K04**; 같은 사건인데 다른 회차·본문 fallback 회차이면 **K05**.
5. **현재 사건·증권의 조건인데 역할(최초/조정/하한/공모희망가/조건부)이 바뀜** → **K06**.
6. **저장 배열에만 남은 옛 원소** → **K08**; 새 파싱과 저장이 같고 값 자체가 오염이면 루트 유형(K01/K02/…).
7. **내부 충돌·보류 판정이 있는데 노출** → **K07**(노출 finding). 루트 유형은 별도 표기.
8. 규칙이 두 유형에 걸려 설명이 갈리면 **증거가 직접 지목한 쪽**(원문 셀 신원·단위 선언·정본 회차·문맥 라벨)을 primary로 하고, 나머지는 `secondary`로 남긴다. 어느 쪽도 입증 불가면 `CANDIDATE`/`UNVERIFIED`로 둘 다 후보 유지.

### 5.3 대표 복합 사례 매핑(증거 인용 — 규칙 조건 아님)

| 사례(기존 감사 증거) | primary | secondary | 확인 포인트 |
|---|---|---|---|
| 하이퍼코퍼레이션 표222 (변동내역·ROWSPAN) | K02(그룹 총액 오귀속) | K03(11명 누락), K04(과거 변동내역), K05(`EQUITY:15회` 재무주석), K06(과거 조건) | 금액 셀 하나가 5명/4명 덮음; 현재 공모와 다른 과거 사건. |
| 블루엠텍 주식 공모 + 과거 2회 CB | K06(조건부 10,500의 역할) | K04(과거 CB), K05(2회차) | 원문 역할 문맥 `공모희망가액 하단 기준 리픽싱 반영`; `최저 조정가액` 0회. |
| 합성 5억 CONFLICT/HELD 재노출 | K07(노출) | K01/K06 가능(원인에 따라) | 내부 판정 vs 저장·API·웹·요약 확정 표현. |
| 기존 오염 객체 + v227 교정 출력 증분 병합 | K08(잔존) | K02·K03·K01(잔존 원소의 내용) | 저장 배열 10행·6항목·오염 3+3 그대로. |
| RC2 B01~B05 replace 보류 | K09(소실/혼입) | K04/K05(혼입의 원천), K07(혼입 노출) | 보류+HOLD인데 B 금융 스칼라 혼입 / A 스칼라 null 소실. |
| unitPrice 33 고유 코호트 | K01(단위·비가격 `10,000` 사용) | K07(요약 2·발송 18·원장 1 전파) | `issuePrice=10000` 11·현행 파서 5·발송 18·요약 2·ddr 5·원장 1의 합집합 33. ⑥ 교정 대상(별도 승인). |

---

## 6. 읽기 전용 운영 DB 조회 계획 (SQL 파일 요약)

`readonly-query-plan.sql`는 **실행하지 않은 계획안**이며 헤더에 그 사실을 명시한다.

### 6.1 안전장치 (모든 세션 공통)

- `BEGIN TRANSACTION READ ONLY`(또는 읽기 전용 role). `SET LOCAL statement_timeout='30s'`, `SET LOCAL lock_timeout='2s'`, `SET LOCAL idle_in_transaction_session_timeout='60s'`, `SET LOCAL work_mem='32MB'`, `SET LOCAL max_parallel_workers_per_gather=0`(또는 1; 운영 부하 제한), `application_name='d03_p0b_readonly_survey'`.
- **쓰기 구문 0**: INSERT/UPDATE/DELETE/DDL/CREATE TEMP/SELECT INTO/EXPLAIN ANALYZE/함수 부작용 없음. 마지막에 `ROLLBACK`.
- **PAGING**: 모든 대량 조회는 `WHERE d.id > :page_start AND d.id <= :page_end ORDER BY d.id LIMIT 2000` — PK index range scan. `:page_end`는 Q04 `max_id` 이상(예: 1000000000). 페이지가 2000행을 반환하면 최대 id를 다음 `:page_start`로, 2000행 미만이면 종료. **id 밀도 가정 금지**(시퀀스 426,659 vs 행 17,401).
- **행 상한**: 후보 출력은 `LIMIT 5000` 이하. L1 쿼리는 `extracted` 전체를 반환하지 않고 후보 요약 컬럼(id·receipt_no·rule_id·field·metric JSON)만.
- **타임아웃 실패 처리**: 해당 페이지 중단 후 페이지 크기 500으로 축소·1회 재시도, 재실패 시 중단·보고(반복 재시도 금지).
- **사전 점검**: `Q01`(컬럼)·`Q02`(테이블/인덱스)·`Q03`(추정 행수)·`Q04`(정확 행수, 승인 후 1회)·`Q06`(이슈 시드) 통과 후에만 유형별 쿼리 실행. 필수 컬럼·테이블 누락 시 해당 쿼리 실행 금지·보고.
- **L2 본문 반출**: `dart_raw_documents.body`는 L1에서 조회하지 않는다(메타만). 후보 접수번호에 한정해 **별도 승인 후** 오프라인으로 읽는다(1회 1접수번호, `body_bytes` 한도, 채팅·보고에 원문 비노출).

### 6.2 부하·용량 추정 (추정치이며 실행 전 Q03·Q04로 확인)

| 항목 | 내용 |
|---|---|
| `dart_disclosures` 행수 | 12-23 21:51 기준 **17,401행**(문서 근거). 12-28 실행 시점 재측정 필요. |
| 페이지 수 | `LIMIT 2000` → 약 9페이지. id가 희소하므로 `:page_start`와 `:page_end` 사이에 행이 없을 수 있음 → 0행 페이지는 종료 신호(반환 2000행일 때만 다음 페이지로). |
| 페이지 비용 | PK range scan + 페이지 내 JSONB 함수 평가(행당 배열 전개 소수). `statement_timeout 30s` 내 예상. 행당 `extracted` 크기가 커도 TOAST detoast는 접근 필드 한정. |
| 전체 스캔 | 유형별 쿼리 9종 × 9페이지 = 최대 81페이지. **한 유형씩 순차** 실행(동시 세션 금지). |
| 관련 테이블 | `dart_disclosure_issues`는 `(severity, source)`·`(receipt_no)` 인덱스 사용. `dart_raw_documents`·`dart_telegram_chunks`는 후보 접수번호에 한정 조인(인덱스 `(receipt_no, fetched_at)`·`receipt_no` 계열). 원장 표는 `company_capital_events_receipt_event_tranche_unique`·`company_capital_events_corp_rcept_dt_idx`·`company_bond_tranches_corp_status_idx`로 후보 한정. |
| 출력 | 후보 finding 목록 JSON/CSV는 수천 행 이내. 대용량 복사 금지. |

### 6.3 쿼리 목록 (SQL 파일과 1:1)

| Query | 목적 | 대상(인덱스) | 상한 |
|---|---|---|---|
| Q00 | 세션 read-only·버전·시각 확인 | 없음 | 1행 |
| Q01 | 관련 테이블 컬럼 존재 확인(필수/선택 컬럼; `message_type`·`partial` 등 포함) | information_schema | ~200행 |
| Q02 | 관련 테이블 존재·인덱스 목록 | `pg_indexes`/`to_regclass` | 수십 행 |
| Q03 | 테이블 크기·추정 행수(`pg_class`) | pg_class | 수십 행 |
| Q04 | `dart_disclosures` 정확 행수·`is_fixture` 분포(승인 후 1회; 예상과 10배 차이 시 중단) | seq scan 1회 | 3행 |
| Q05 | 페이지 범위 상태·카테고리·parser_version 분포 | PK keyset | 2000행 내 집계 |
| Q06 | `dart_disclosure_issues` 코드·심각도·출처 분포 + hold 상위 | `(severity, source)` | 500 |
| Q-K01-01 | K01 게이트 시드(`unit_scale_suspect`·`amount_above_ceiling`) + 소액/과대·게이트 미기록 조건 | PK keyset + gateIssues | 5000 |
| Q-K01-02 | K01 issuePrice×newShares 배율(10^k) | PK keyset | 5000 |
| Q-K01-03 | K01 자금사용 합 vs funding 배율 | PK keyset | 5000 |
| Q-K01-04 | K01 대상자 합 vs funding 배율 | PK keyset | 5000 |
| Q-K01-05 | K01 conversionAmount/conversionPrice vs 주식수 배율 | PK keyset | 5000 |
| Q-K01-06 | K01 외화 환산 불일치 | PK keyset | 5000 |
| Q-K01-07 | K01 disclosedDiscountRate vs 재계산 괴리 | PK keyset | 5000 |
| Q-K02-01 | K02 개인 금액 > funding / ratio>100 | PK keyset | 5000 |
| Q-K02-02 | K02 동일 금액 다중 이름 공유 | PK keyset | 5000 |
| Q-K02-03 | K02 대상자 합 > 3×funding | PK keyset | 5000 |
| Q-K02-04 | K02 `recipient_sum_mismatch` hold & sum>funding | PK keyset + issues | 5000 |
| Q-K03-01 | K03 `recipient_sum_mismatch` hold & sum<funding | PK keyset | 5000 |
| Q-K03-02 | K03 합계 부족(부분/공모 제외)+표거부 라벨 | PK keyset | 5000 |
| Q-K04-01 | K04 지분 공모 서식 + 사채 조건/명칭 | PK keyset | 5000 |
| Q-K04-02 | K04 회차 없는 서식 + issueRound | PK keyset | 5000 |
| Q-K04-03 | K04 convertibleBondRights=false + 과거 전환값 | PK keyset | 5000 |
| Q-K04-04 | K04 상속/정정 앵커 | PK keyset | 5000 |
| Q-K05-01 | K05 회차 토큰 불일치(issueRound vs 정확명/조정/미상환) | PK keyset | 5000 |
| Q-K05-02 | K05 제목 회차 vs issueRound 불일치 | PK keyset | 5000 |
| Q-K05-03 | K05 미상환 표 행과 conversionPrice 교차 | PK keyset | 5000 |
| Q-K05-04 | K05 conversionExercise.rounds 혼합 | PK keyset | 5000 |
| Q-K05-05 | K05 priceAdjustments 회차 이상 | PK keyset | 5000 |
| Q-K06-01 | K06 lowest > conversion | PK keyset | 5000 |
| Q-K06-02 | K06 lowest ≈ issuePrice/referencePrice | PK keyset | 5000 |
| Q-K06-03 | K06 conversion/reference 배율(역할) | PK keyset | 5000 |
| Q-K06-04 | K06 가액조정 공시 전/후 역할 | PK keyset | 5000 |
| Q-K06-05 | K06 history 미포함 | PK keyset | 5000 |
| Q-K06-06 | K06 할인·할증률 재계산 괴리 | PK keyset | 5000 |
| Q-K06-07 | K06 conversionAmount vs price×shares(비10^k) | PK keyset | 5000 |
| Q-K06-08 | K06 lowest만 있고 refixing 근거 부재 | PK keyset | 5000 |
| Q-K07-01 | K07 hold 코드 + 저장값 숫자 / 옛 invariants | PK keyset | 5000 |
| Q-K07-02 | K07 저장값 재계산 모순(게이트 누락) | PK keyset | 5000 |
| Q-K07-03 | K07/K08 게이트 checkedValue 스냅샷 불일치 | PK keyset | 5000 |
| Q-K07-04 | K07 노출 플래그(feed_visible/sent/message_html) | PK keyset | 5000 |
| Q-K07-05 | K07 후보 반영 후 amountStatus 위반(전방) | PK keyset | 5000 |
| Q-K07-06 | K07 released_holds 미해결 | PK keyset | 5000 |
| Q-K08-01 | K08 subscribers vs recipientDetails 이름 집합(K02-R05·K03-R04 공용) | PK keyset | 5000 |
| Q-K08-02 | K08 자금사용·회차 합 불일치 | PK keyset | 5000 |
| Q-K08-03 | K08 같은 이름·같은 금액 중복 행 | PK keyset | 5000 |
| Q-K08-04 | K08 오염 이름(라벨·숫자·주식수·역할) | PK keyset | 5000 |
| Q-K08-05 | K08 conversionPriceHistory 이상 | PK keyset | 5000 |
| Q-K08-06 | K08 구 parser_version + 배열 + gateIssues 없음 | PK keyset | 5000 |
| Q-K09-01 | K09 핵심 스칼라 결측 + 원문(부분) 있음 | PK keyset + raw join | 5000 |
| Q-K09-02 | K09 결측 + hold + extracted_at > raw.fetched_at | PK keyset | 5000 |
| Q-K09-03 | K09 dart_disclosure_issues hold + 필드 null | issues join | 5000 |
| Q-K09-04 | K09 보정 이력 previous 값 vs 현재 null | corrections | 5000 |
| Q-X01 | 후보 접수번호의 원문 메타(본문 제외: sha256/body_bytes/partial/source/fetched_at) | (receipt_no, fetched_at) | 5000 |
| Q-X02 | 후보 접수번호의 telegram sent 조각(충돌 숫자 노출 확인) | (receipt_no) | 5000 |
| Q-X03 | 후보 접수번호의 원장 연결·금액(전파 확인) | ledger indexes | 5000 |
| Q-X04 | 정상 대조군 표본(NC-09: gateIssues null·대표 서식·id 순 500) | PK keyset | 500 |

---

## 7. 승인 경계·후속 단계

### 7.1 이번 설계로 승인되지 않은 것 (별도 승인)

1. **운영 DB 읽기 전용 조회 실행** — 이 문서의 SQL을 실제로 돌리는 것. 사전 점검·페이지·타임아웃·행 상한 계획을 그대로 지킨다는 조건으로 별도 승인.
2. **L2 본문 반출** — 후보 접수번호의 `dart_raw_documents.body` 오프라인 읽기(원문 비노출 조건).
3. **P0-A 재구성 후보 파서·공통 그리드의 L2 재판독 실행** — P0-A 산출(동결 후보)을 읽기 전용으로 재사용하는 것. P0-A 결과를 기다리거나 P0-A와 연계.
4. **기존 오염 교정⑥** — 값 수정·재파싱. **이 설계는 교정을 승인하지 않는다.** 33 고유 코호트 ⑥도 별도 승인.
5. 제품 반영·공개 `amountStatus` 실적용·스키마 변경·GitHub/CI·발송·Gemini/Codex.

### 7.2 연계 트랙

- **P0-A(제품 적용성·재현 감사)**: 최종 후보 파서·공통 그리드·`roundProvenance`를 L2 확증에서 재사용. P0-A가 복원한 빌드·지문이 L2 증거의 기준선.
- **P0-C(격리 DB 검증 계획)**: L1 쿼리를 격리 DB에서 먼저 시험할지 결정(운영 부하 0으로 검증). "실행 전 격리 DB 리허설"이 권고.
- **P0-D(잔여 계약·소비 경로 원장)**: K07의 소비자 지도(`amountStatus` 소비 경로)·59실패·골든88 등과 교차 참조.
- **⑥ 33 고유 코호트 교정**: K01·K07의 알려진 부분집합. 이번 설계의 조사로 새로 찾은 K01/K07과 **중복 집계 금지** — 33 접수번호는 별도 집합으로 분리 보고.

### 7.3 조사 완료의 정의(다음 단계의 합격 기준)

- 9유형 각각에 대해: 후보 수(규칙·등급별), `CONFIRMED`/`LIKELY`/`CANDIDATE`/`FP`/`UNVERIFIED` 수, 고유 접수번호 집합, 정상 대조군에서의 오탐 검증 결과(규칙별), 조회 실행 로그(페이지 수·행수·타임아웃·쓰기 0 증거) 보고.
- **기존 33 코호트와의 관계** 명시(중복 제외·별도 집합).
- 조사로도 확정 불가한 항목(`UNVERIFIED`)과 원인(원문 미보유 등) 목록.
- 후속 교정은 이 조사 결과를 근거로 **별도 승인 단위**로 설계한다(값 수정·재파싱·원장 정합 포함).

---

## 8. 참조 (경로·지문)

- 승인 감사문: `/workspace/attachments/2026-12-28/Pasted text-0494977d34d64dda8d6473df84c47409.txt` (§13 P0-B·§14 [4], §10 금액 표시 정정, §12 미결 원장)
- 제품 저장소: `/workspace/dart` @ `2d06f5234018261301610ca72474a69fda299223`
  - `artifacts/api-server/src/dart-bot/types.ts`, `extracted-field-policy.ts`, `extracted-store-guards.ts`, `extracted-integrity.ts`, `extracted-reconcile.ts`, `extracted-finalize.ts`, `dart-client.ts`, `disclosure-dispatch.ts`, `disclosure-issues.ts`, `raw-documents.ts`, `capital-ledger-schema-sql.ts`, `parser-version.ts`, `derived-metrics.ts`
  - `artifacts/api-server/src/lib/schema-sql.ts`, `public-feed-scope.ts`, `disclosure-filters.ts`, `routes/public.ts`, `routes/admin/power-map.ts`
  - `lib/db/src/schema/dart-bot.ts`, `lib/db/src/schema/disclosure-corrections.ts`, `lib/disclosure-domain/src/report-taxonomy.ts`
  - `artifacts/api-server/src/dart-bot/parse/structured-readers.ts`, `parse/tables.ts`
- D-03 격리 증거(읽기 전용 참조):
  - `downloads/d03-v821-abc-investigation-20261227/` (`01-ext01-total-amount-correction.md`, `02-hypercorp-table222-full-audit.md`, `03-rowspan-colspan-audit.md`, `04-bluemtec-projection-contract.md`)
  - `downloads/d03-v821-cde-verification-20261227/01-counterexamples-ext05-07.md`, `04-downstream-roundtrip-audit.md`
  - `downloads/d03-v228-rc1-impl-20261227/01-V228-RC1-AMOUNTSTATUS-CONTRACT-IMPACT.md`
  - `downloads/d03-v228-rc2-impl-20261227/00-V228-RC2-IMPLEMENTATION-REPORT.md`, `01-V228-RC2-CONTRACT-ERRATA.md`, `results/cohort33-rc2.jsonl`
  - `downloads/d03-rc2-final-gate-ab-20261227/00-FINAL-AB-REPORT.md`
  - `downloads/d03-rc2-delta-final-auth-20261228/00-FINAL-AUTH-REPORT.md`
  - `downloads/d03-v827-auth-s-final-20261228/00-AUTH-S-FINAL-REPORT.md`
  - `downloads/dart-constitution-audit-20261221/track-163003-a/03-unitprice-upstream-semantic-audit.md`, `evidence/unitprice-33-dedupe-20261223.tsv`
- 토픽 메모리: `memory/topics/dart-monitor-project/TOPIC.md`, `docs/structural-remediation-12-23.md`, `docs/defect-rounds-12-19.md`, `docs/d03-v2-chain-12-27.md`, `docs/infra-migration.md`
- 스키마·행수 근거: 12-23 21:51 P0-2 `17,401행`; 12-19 `17,173행`; 508 코호트 `17,244행`; `dart_disclosures` 시퀀스 `422,339`(11-03 덤프)·`426,659`(12-09 문서).

---

## 9. 브리프 대조·자체 점검

| 브리프 요구 | 이 문서·산출물에서 |
|---|---|
| 9개 오염 유형별 모집단 정의·탐지 규칙 | §4 K01~K09 (규칙 ID Kxx-Rxx, `pollution-rules.json` 1:1) |
| 상하류 영향 경로 | 각 유형 “상하류 영향 경로” + §2.6 노출 지도 |
| 유형 간 중복 관계 | §5.1 매트릭스, §5.2 우선순위, §5.3 복합 사례 |
| 오탐(False Positive) 위험 | 각 유형 “오탐 위험” + §3.6 정상 대조군 NC-01~10 |
| 정상 대조군 | 각 유형 “정상 대조군” + §3.6 |
| 회사·접수번호 전용 탐지 로직 금지 | §1.3 원칙, 규칙에 회사·접수번호·표번호·특정값 조건 0 |
| 읽기 전용 운영 DB 조회 SQL 쿼리안(인덱스·부하·타임아웃·페이징·행 상한·안전장치) | §6 + `readonly-query-plan.sql` 헤더·세션 설정·Q00~Q-X04 |
| 운영 DB 접속·실행·쓰기 금지 / 교정⑥ 금지 | 이번 작업 실제 DB 접속 0·실행 0. SQL 헤더에 미실행 명시. 교정 0 |
| 산출물 4종 + SHA256SUMS 비순환 전항목 OK | 이 폴더 4파일(자기참조 제외) · `sha256sum -c SHA256SUMS.txt` 전항목 OK |

**알려진 한계**
- L1 규칙의 임계값(±2%, 1%, 5%p)은 제품 게이트와 같은 계열로 맞췄지만, 실제 운영 데이터 분포로 튜닝되지 않았다(실행은 승인 후). 실행 후 오탐률을 정상 대조군으로 측정해 임계 조정은 별도 변경 기록으로 남긴다.
- D-03 후보 전용 키(`amountStatus`·`amountCandidates`·`roundProvenance`)는 현재 운영에 없으므로, K02-R07/K07-R07 등 전방 규칙은 키 부재 시 자동으로 0건이다.
- `dart_raw_documents.body` 보유율·`partial` 비율은 현재 시점 실측하지 않았다(접속 금지). L2 `UNVERIFIED` 규모는 L1 후보 집합과 `Q-X01` 메타로 처음 확인된다.
- `dart_power_map_disclosures`(세력지도 백필 사본)와 `company_equity_baselines`의 파생 경로는 1차 범위 밖이며, §2.6의 “하류” 중 원장 경로는 `Q-X03`(후보 한정)로만 확인한다.
