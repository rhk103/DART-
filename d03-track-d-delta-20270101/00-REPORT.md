# D-03 Track D DELTA1 — v8.60 감사 지적 8건 일괄 교정·격리 실증 보고

- 작성일: 2027-01-01 (KST)
- 대상: D-03 외부 독립 기술감사 `v8.60-TRACK-D-INTEGRATED-E2E-AUDIT` (커밋 `36514f40`)의 BLOCKER 3건 + MAJOR 5건 = 8건
- 기준 제품 소스: `rhk103/dart` HEAD `2d06f52` (원본 무수정)
- 기준 통합 패치: `01-INTEGRATED-PATCH.diff` SHA-256 `ee69e5704235acc21a9e0ab75cc202fdc2dc4a62acb770d1c740be30a2e2bf9` (64자, 원문 바이트 일치 확인)
- 이번 델타 패치: `01-DELTA-PATCH.diff` SHA-256 `47eb4af79cd7d252ec424caf63eda5a794ff6cd98d12b349a28461d8380c481b` (17파일, +840/−185; 기준 23파일 통합 패치 보존)
- 누적 통합 패치(`2d06f52`→최종): `02-FULL-INTEGRATED-PATCH.diff` SHA-256 `d885961ad9b56b3e5831e9cebfbc4006a15df3e8f9da98597b9eefaeb184c1ee` (`321,176` bytes)
- 경계: `d03_only: true`, `iaas_mixed: false`, `approval_issued: false`, `operationalCutoverReady: false`
  - 운영 반영·배포 0회, 텔레그램 실발송 0회, `/workspace/dart` 무수정, 운영 DB 무접촉, `rhk103/dart` 쓰기 0회
  - 읽기 전용 운영 덤프는 로컬 격리 PG 18.7(127.0.0.1:55492)의 폐기용 사본에만 적재(외부 업로드 0)

## 1. 결과 요약

| 구분 | 건수 | 결과 |
|---|---:|---|
| BLOCKER (`EXT-D-B01~B03`) | 3 | **교정·실측 PASS** |
| MAJOR (`EXT-D-A01~A03`, `EXT-D-C01`, `EXT-D-MIG01`) | 5 | **교정·실측 PASS** |
| 부가: §10 DB 대상 보호 | 1 | `scripts/db-target-guard.mjs` 공통 가드 적용 **PASS** |
| 부가: §1.3 패치 SHA-256 63자 오기 | 1 | 실바이트 64자로 전 문서 통일 **해소** |
| 부가: 검증 중 발견한 A03 `applied_at` 잔존 결함 | 1 | `shares_delta`·`treasury_shares_delta` 모두 NULL 인 이벤트의 잔존 `applied_at` 10건을 정리(241→213; 합계 불변) |

- 격리 실 PG 18.7 실측 스크립트 전건 `allPassed: true`
- 회귀: API 28파일 **231/231 PASS**, dart-admin **356/356 PASS**, API·admin `tsc` 및 API build **rc 0**
- 익명화: 패키지 전 파일 스캔 **PASS_0_HITS** (`08-ANONYMIZATION-SCAN.json`)
- 이번 검증은 **무발송(mock telegram sender only, 실 네트워크 0)** 으로만 수행했다.

## 2. 감사 지적 8건 교정·실측 요약

### BLOCKER

1. **EXT-D-B01 — 형제 원장 소비 경로의 입력 필드명 불일치·미래/극단 검사 누락**
   - `capital-ledger-store.ts`에 DB행→판정 입력 공통 어댑터 `toTrancheEligibilityInput`을 두고, `readLedgerOutstandingForCorp`·`readVerifiedOverhangByCorp`가 `issueDate`·`issuedAmount`·`outstandingAmount`·`potentialShares`·`verificationStatus`를 실제로 채우도록 통일(미검증 NULL→`verified` 승격 금지). 만기 회차 필터를 그룹 판정보다 먼저 적용하고, 세 경로의 후보 범위(`outstanding_amount IS NULL OR > 0`, 만기 제외)를 일치시켰다.
   - 실측(`11-B01-SIBLING-LEDGER-PARITY.json`): 842개사 **불일치 0/842** — 로더 행 집합·보류 수·잔액(45,490,325,551,694원, 1,783행/보류 220행), 두 형제 함수의 건수·잔액·보류 수·보류 표현(`balanceConfirmed:false`) 일치. 합성 반례 8종(미래 발행일·극단 발행금액 40조·극단 미상환액 34.77조·극단 잠재주식수·안전정수 초과·NULL 검증상태·만기/유효 혼재·정상)에서 세 경로 모두 일관 차단, 유효 행 소거 0. 전부 보류 회사는 형제 함수가 `null` 대신 `heldCount>0, balanceConfirmed:false` 요약을 돌려주어 0원으로 오표기하지 않는다.

2. **EXT-D-B02 — 발송 의도 저장 실패 시에도 실제 전송으로 진행되던 결함**
   - `service.ts`의 `sendTrackedTelegramMessage`에 선저장 차단을 구현: 업무 전송(`messageType !== test_disclosure`)은 `logicalKey` 필수, 의도 행(`status='dispatching'`) INSERT가 **네트워크 호출 전에** 성공해야만 전송한다. DB 오류·충돌 증거 미확인·정책 억제는 `TelegramPreSendPersistenceError`(`code: PRE_SEND_PERSISTENCE_FAILED`, `deliveryUnknown:false`)로 fail-closed throw. 누락 조각 복구(`sendMissingTelegramChunks`)도 `persistence_failed`로 차단.
   - 실측(`04` 내 `deliverySafetyProbe_B02_C01`, 11/11 PASS): 의도 INSERT 트리거 실패 시 직접 경로/공시 경로 모두 **모의 전송 0회**, 공시는 `failed`로 남고 청크 행 0. 누락 조각 복구 경로도 `chunk_persistence_failed` 차단·전송 0. 필수 `logicalKey` 누락/빈 값 0회. 충돌 뒤 증거 식별 불가(BEFORE INSERT NULL 반환)도 전송 0.

3. **EXT-D-B03 — 무발송 수집 사유와 재연결 자동 재발송 대상 사유 혼용·지속성 미증명**
   - 사유 코드 `SKIP_REASON_POLICY_SUPPRESSED = "SUPPRESSED_BY_POLICY"` 신설(채팅 미연결 사유와 분리). 지속 정책은 DB 싱글턴 `dart_delivery_policy.suppress_telegram` + env `DART_TELEGRAM_DELIVERY_POLICY=suppress` OR, 조회 실패 시 fail-closed. 정책 ON이면 사이클·스위퍼·청크 재시도·다이제스트·기존 queued·`sendTracked` 모두 차단, 정책 OFF 뒤에도 과거 억제분은 `allowRedelivery`(운영자 명시) 아니면 차단.
   - 실측(`04` 내 `nosendDurabilityProbe_B03`, 10/10 PASS): 인자 무발송 사이클 — 저장·원문 1건·이벤트 skipped 사유 `SUPPRESSED_BY_POLICY`(채팅 문자열 아님)·수집 run success·전송 0·청크 0. 같은 공시 재수집 중복 0. DB 정책만 켜고 인자 없이 새 사이클(재시작 동치)도 무발송. 정책 중 기존 queued 공시 blocked·실패 청크 재시도 0회·다이제스트 `policy-suppressed`. 정책 OFF 뒤 같은 공시 재수집해도 상태 `skipped` 유지(재수집이 queued로 되살리던 결함을 `storeDisclosureForDispatch`에서 차단)·자동 발송 0·억제 이력 `policy_suppressed_history` 차단. 원장 계약 정확값 확인(`issuance`/`planned`/`shares_delta 1185000`/`amount_delta 118500000000`).

### MAJOR

4. **EXT-D-A01 — C-07 중복 그룹 대표 선정·경제 신원 미확정 처리**
   - 중복 그룹 키에 `round_instance`를 포함(v2)해 회차번호 재사용을 별개 경제 의무로 각각 소비. 같은 인스턴스 다중행은 접수번호·발행일·발행총액이 모두 같을 때만 대표 1건, 상충하면 전원 `HOLD_ECONOMIC_IDENTITY`(사유 `ECONOMIC_IDENTITY_UNRESOLVED`). **다른 인스턴스라도 근거가 완전히 같으면 전원 미확정 보류**.
   - 실측(`09-A01-ECONOMIC-IDENTITY.json`): 기존 후보 21그룹/42행 → **별개 경제 의무 19그룹**(각각 소비, 임의 소거 **0**) + **경제 신원 미확정 2그룹**(다른 인스턴스·동일 접수번호·발행일 없음·동일 발행총액) → 4행 전원 보류(합계 미확정, 0으로 단정하지 않음). 종전 산식의 "가정 과대액" 421,452,120,125원과 종전 규칙이 **실제로 제외했던 12행·93,010,000,000원**을 분리 기록.

5. **EXT-D-A02 — 공개 웹 극단값 노출 `109→0` 상수 덧셈 측정 오류·부분합/중첩 노출**
   - 공개 판정을 저장 공시 행 판정 진입점(`evaluateDisclosureEligibility(저장 행 메타 + extracted)`)으로 통일하고, 사유별로 주식 파생 키와 금액 키를 구분해 제거. **중첩 extracted**의 파생 키·보류 값과 같은 중첩 주식수/금액(1억주↑/10조↑/안전정수 초과)도 깊이 제한 없이 정화. 요약 문장에 남은 극단 수치는 `[검토 중]` 마스킹(연도 등 우연 일치는 건드리지 않음). 공개 상세에 `eligibilityReasons`·`ledgerBalanceStatus`·`ledgerBalanceConfirmed`를 추가하고 admin에는 `ledgerNotice`(전부 보류/부분합)를 표시.
   - 실측(`05-PUBLIC-EXPOSURE-MEASURED.json`, **실제 HTTP 응답 계수** — 상수 0 덧셈 제거): 공개 피드 14,690건 중 게이트 보류 112건(종전 극단 신주 보류 109건 포함)의 상세 **112건 전수** + 목록 카드 79건 실제 응답 검사, 금지 키·값·중첩·요약 노출 **0건**, HTTP 호출 195회. 정상 형제 필드 보존 40/40. 부분합(3건 `partial`/`confirmed:false`), 전부 보류(3건 `held`/본드 0), 완전(3건 `complete`/`confirmed:true`) 실측 PASS.

6. **EXT-D-A03 — SQL↔JS 기준선 동등성 시험 입력 누락·기여 계약 차이**
   - JS `sumSettledDeltas`를 SQL과 같은 계약으로 통일: 실제 `amount_delta`·`treasury_shares_delta`·`effective_date` 컬럼 우선(없으면 `rcept_dt`), 자기주식만 있는 사건 포함, 실제 금액 기준 극단/안전정수 판정, 기준선 반영 상한은 오늘(KST) `baselineFutureCutoff`로 분리(적격성 이상 탐지의 +1일 시차 허용과 별개). `applied_at` 정리도 합계 후보 조건(`shares` 또는 `treasury` 중 하나 비NULL)과 일치시켜 잔존 10건을 정리.
   - 실측(`06-SQL-JS-EQUIVALENCE.json`): 기준선 **1,150/1,150** SQL↔JS 불일치 **0**, 적용 이벤트 집합 일치(241→213, 합계 842,898,850→598,321,139 / 7,571,149→3,652,640, Track A 보고 합계와 일치). 오늘/내일/모레 경계 반례(합성 법인): 오늘 포함·내일/모레 제외·자기주식만 포함·극단 `amount_delta` 10조 제외·정상 포함 → JS=SQL=발행 210/자기주식 500. 변경 기준선 **21개사** 전원 이벤트 제거/추가 지문·사유별 델타로 설명, **설명 불가능한 차액 0**.

7. **EXT-D-C01 — 발송 목적지·종류·세대·청크 신원 결합 약화**
   - 전달 신원을 `(logical_key, chat_id, message_type, generation, chunk_index)`로 정의하고 마이그레이션 유일 인덱스(gen0 부분 + 전세대), 런타임 DDL, 충돌 증거 조회, 누락 조각 복구, `deliveredTelegramChunkState`, `retryTelegramChunk` 모두 같은 기준 사용. `chat_id` NULL 레거시 행은 현재 설정으로 추정하지 않고 차단.
   - 실측(`04` 내 `deliverySafetyProbe_B02_C01`): 목적지 A sent 증거를 목적지 B가 재사용 0(각각 전송·별 행), 같은 논리키의 다른 메시지 종류 혼용 0, 동일 전달 신원 10동시 → **모의 전송 1회**·성공 1·거부 9·행 1, chat_id NULL 레거시 재시도 0회(`TelegramSendRejectedError`), 새 세대 발송이 이전 세대 조각 상태를 변경 0·이전 세대 복구 호출이 새 세대 유지.

8. **EXT-D-MIG01 — 운영 데이터 발생(쓰기) 이후 롤백 증거 보존 시험**
   - 마이그레이션 SQL `migration/2027-01-01-d03-v856-track-c-idempotency.sql` (SHA-256 `df02b23727a6da8369add7dfd7c922d2bf8348dc51882f2f74555be615e8ca32`), 증거 보존 롤백 SQL `...-evidence-preserving-rollback.sql` (`3dcb4515c24f0980adc8943a1edadfaf6d7d0efa1a4a7a8717a4523c2ff9594d`), 복원 SQL `...-restore.sql` (`a8c48fe62f25a8b308d123416dafdeeb724293eb7a6e0f0d352175e148f747d0`)을 패키지에 첨부하고 바이트 해시를 기록.
   - 실측(`04` 내 `migrationRollbackEvidence_MIG01`): 합성 공시 gen0/gen1 sent·`delivery_unknown`·실패 조각 4행, `dispatch_generation=2`, 다이제스트 세대 1, 정책 `suppress_telegram=true`를 쓴 뒤 —
     (a) **호환 롤백**(스키마 유지, 구 컬럼만 쓰는 이전 앱 INSERT/SELECT 동작, 증거 불변, 자동 재전송 0) PASS;
     (b) **증거 보존 롤백**: 전 조각 4·공시 1·다이제스트 1·정책 1을 `d03_track_d_evidence_archive`에 SHA-256과 함께 보관 후 컬럼·인덱스·정책 테이블 제거 → 아카이브 해시 불일치 0, 기본 행 수 보존; 재적용+복원 후 증거 지문 **전후 동일**(`c70600e9afd51f95`), gen1 sent·`delivery_unknown`·목적지 B 조각·세대·정책 모두 복원 PASS;
     (c) **파괴적 DROP 롤백**(별도 `dart_mig_lossy` 사본): 전달 신원·세대 값 12개(4행×3필드) + 공시 세대 1 + 다이제스트 세대 1 + 정책 1행 = **값 15개 손실, 복구 불가** 정량 기록 — 파괴적 롤백을 쓰지 않는 이유.
   - 한계: 이 격리 PG는 `fsync=off`로 기동했다. 시험은 **논리적 트랜잭션 롤백·복원**의 증명이며 전원 장애 내구성 시험은 아니다.

### 부가 항목
- **§10 DB 대상 보호**: `scripts/db-target-guard.mjs`가 모든 스크립트에서 `127.0.0.1:55492`·허용 DB명(`dart_e2e`, `dart_probe`, `dart_nosend`, `dart_mig`, `dart_mig_lossy`, `dart_clean`)·서버 버전 `PostgreSQL 18.7`·실제 접속 DB명을 확인하고 위반 시 즉시 종료한다. 실행별 마커(`d03_delta_run_marker`)를 남기고, 정리는 실행이 만든 합성 접수번호(`2999…`)·합성 corp 대역(`99…`)으로만 수행하며 충돌 시 정리하지 않고 거부한다(`assertSyntheticCorpUnused`).
- **§1.3 SHA-256 표기**: 기준 패치 64자 실바이트 `ee69e570…`(종전 63자 오기 해소), 델타/누적/마이그레이션 모두 실바이트 64자 기록.
- **`hk` 메모(비차단 참고)**: `01-AUDIT-REQUEST.md`에만 짧게 기재(단독 수신이므로 추후 제한 실가동 배포 옵션에서 텔레그램 실발송 ON을 검토할 수 있음. 이번 Delta 검증은 무발송 유지).

## 3. 감사 §12.3 TD-01~20 대응

| TD | 시험 | 증거 | 결과 |
|---|---|---|---|
| TD-01 | 세 원장 소비 함수 입력 매핑 | `11-B01…` adapterMapping·842개사 | PASS |
| TD-02 | 미래·극단 금액·잠재주식·미검증 반례 | `11-B01…` synthetic 8종 | PASS |
| TD-03 | 활성·만기 회차 혼재 | `11-B01…` matured_row_not_consumed·active_dup_new_survived | PASS |
| TD-04 | 842개사 재검증(행 집합·금액·보류 사유) | `11-B01…` corpus mismatches 0/842 | PASS |
| TD-05 | 중복 후보 21그룹 경제 신원 | `09-A01…` 19 별개+2 미확정, 임의 소거 0 | PASS |
| TD-06 | 실제 공개 API 109건 보류 수치 노출 0 | `05-A02…` 상세 112 전수·목록 79, 노출 0 | PASS |
| TD-07 | 전부 보류·일부 보류·조회 실패 표시 | `05-A02…` partial/held/complete HTTP 실측(+admin 모델 시험) | PASS(조회 실패 분기는 단위·코드 범위) |
| TD-08 | 기준선 1,150건 실제 필드 SQL↔JS | `06-A03…` 1,150/1,150 불일치 0 | PASS |
| TD-09 | 변경 기준선 21개사 기여 대조 | `06-A03…` 변경 21, 미설명 차액 0 | PASS |
| TD-10 | 의도 insert 실패 → 모의 전송 0 | `04` delivery probe 4항목 | PASS |
| TD-11 | 충돌 증거 미확인·필수 키 누락 → 0 | `04` delivery probe 3항목 | PASS |
| TD-12 | 목적지·종류·세대 혼재 재사용 0 | `04` delivery probe 5항목 | PASS |
| TD-13 | 명시 무발송 후 재시작·재수집 자동 발송 0 | `04` nosend probe 2항목 | PASS |
| TD-14 | 스위퍼·청크·다이제스트·기존 대기열 정책 중 0 | `04` nosend probe 4항목 | PASS |
| TD-15 | 무발송 해제 뒤 과거 수집분 무승인 소급 발송 0 | `04` nosend probe 2항목 | PASS |
| TD-16 | 기존 동시성·결과 불명 6 시나리오 유지 | `15-INTEGRATED-E2E-PROBE.json` 6/6 + `track-c-idempotency` 7/7 | PASS |
| TD-17 | 무발송 사이클 원장 연결 정확값 | `04` nosend probe ledger 항목 | PASS |
| TD-18 | 쓰기 후 복구 증거 보존·자동 재전송 0 | `04` MIG01 compatible/evidence-preserving/restore | PASS |
| TD-19 | 실제 마이그레이션 SQL·후보 지문 일치 | `04` files sha256·`migration/*.sql` | PASS |
| TD-20 | 최종 통합 후보 기준선 회귀 | `07-TEST-RESULTS.md` API 231/admin 356 | PASS |

## 4. 변경 범위(기준 23파일 보존 + 델타 17파일)
- 델타 수정 17파일: `capital-ledger-extract.ts`, `capital-ledger-seed.ts`, `capital-ledger-store.ts`, `disclosure-dispatch.ts`, `disclosure-eligibility.ts`, `service.ts`, `telegram.ts`, `routes/public.ts`, `disclosure-eligibility.test.mjs`, `dispatch-cp-repair.test.mjs`, `dispatch-state-machine.test.mjs`, `dispatch-state-series2.test.mjs`, `dispatch-v01-v08.test.mjs`, `parallel-paths-series3.test.mjs`, `track-a-eligibility-api.test.mjs`, `dart-admin/src/lib/inspector-model.ts`, `dart-admin/src/components/disclosure-inspector.tsx`
- 기준 통합 패치의 나머지 6파일은 무수정 보존. `R17-G`·`Option A` 재개 없음, `P2-R18`·`FV-03` 미착수.
- 신규 테스트 계약: 의도 선저장 fail-closed에 맞춰 D-048 계열 3개 시험을 새 계약(전송 0·`PRE_SEND_PERSISTENCE_FAILED`)으로 대체, 기존 목적지·chat_id 미상 시험 픽스처에 전달 신원 컬럼 추가, `disclosure-eligibility` 19건(교차 인스턴스 미확정 포함).

## 5. 미완·한계 (정직 기록)
- 운영 반영·실가동 배포·텔레그램 실발송은 수행하지 않았다(경계 준수). 실발송 ON 옵션은 추후 제한 실가동 배포에서 검토 사항.
- 격리 PG는 `fsync=off` — 논리적 롤백 검증이며 전원 장애 내구성 검증 아님.
- TD-07 "조회 실패" 상태는 정상 HTTP 경로에서 강제하기 어려워 실측 표본은 partial/held/complete로 수행했고, `unavailable` 분기는 코드 경로·단위 시험 범위로 남겼다.
- 읽기 전용 운영 덤프는 로컬 격리에만 사용했고 외부 업로드하지 않았다.
- 격리 PG 55492는 정지하고 임시 사본(`/workspace/.tmp/d03_track_d_delta_work`)은 삭제했다(패키지·스크립트·증거 JSON만 보존).

## 6. 안전 경계 문구
"안전 경계(금액·데이터 손상·보안/격리 위반)는 절대 낮추지 않되, 비차단 항목은 별도로 분리하고 추가 설계 라운드를 늘리지 않는 실가동 최단 경로로 정리"

## 7. 요약 JSON

```json
{
  "schema": "d03-track-d-delta-case-summary-v1",
  "case": "D-03 Track D DELTA1 — v8.60 BLOCKER 3 + MAJOR 5 교정",
  "d03_only": true,
  "iaas_mixed": false,
  "approval_issued": false,
  "operationalCutoverReady": false,
  "baseline_source_head": "2d06f52",
  "baseline_integrated_patch_sha256": "ee69e5704235acc21a9e0ab75cc202fdc2dc4a62acb770d1c740be30a2e2bf9",
  "delta_patch_sha256": "47eb4af79cd7d252ec424caf63eda5a794ff6cd98d12b349a28461d8380c481b",
  "full_integrated_patch_sha256": "d885961ad9b56b3e5831e9cebfbc4006a15df3e8f9da98597b9eefaeb184c1ee",
  "items": {
    "EXT-D-B01": "PASS", "EXT-D-B02": "PASS", "EXT-D-B03": "PASS",
    "EXT-D-A01": "PASS", "EXT-D-A02": "PASS", "EXT-D-A03": "PASS",
    "EXT-D-C01": "PASS", "EXT-D-MIG01": "PASS"
  },
  "regression": {"api_files": 28, "api_pass": 231, "api_fail": 0, "admin_tests": 356, "admin_pass": 356, "tsc_api": 0, "tsc_admin": 0, "api_build": 0},
  "real_pg": {"version": "PostgreSQL 18.7", "host": "127.0.0.1", "port": 55492, "fsync": "off", "probes_all_passed": true},
  "anonymization": "PASS_0_HITS",
  "telegram_real_send": 0,
  "operational_changes": 0
}
```
