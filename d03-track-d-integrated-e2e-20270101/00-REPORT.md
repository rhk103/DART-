# 00 — D-03 v8.56 Track D 통합 후보: A+C 합병·실 PG 18 드라이런·무발송 E2E·복구 리허설 결과 보고

- **작성**: 2027-01-01 (KST) · **성격**: 로컬 전용(`LOCAL_ONLY`, 외부 게시 0)
- **브리프**: `handoffs/🧩-d-03-track-d-통합-무발송-e2e-복구-리허설/plan.md` · `hk` 승인 `#184324`
- **입력 근거**:
  - Track A: `downloads/d03-track-a-eligibility-20270101/` (`01-TRACK-A-PATCH.diff`, `00-SHARED-CONTRACT.md`)
  - Track C: `downloads/d03-track-c-idempotency-20270101/` (`02-PATCH/d03-v856-track-c-idempotency.patch`, `03-MIGRATION/2027-01-01-d03-v856-track-c-idempotency.sql`)
  - 운영 DB 읽기 전용 덤프: `downloads/d03-prod-db-readonly-dump-20270101/dart-prod-readonly-20270101.dump` (sha256 `01268e67…`, 82,195,053B, 무변경)
  - 기준 저장소: `/workspace/dart` HEAD `2d06f523` (**무수정**, 격리 사본에서만 작업)
- **안전 경계(전부 준수)**: 운영 DB 접촉 **0** · `/workspace/dart`·`rhk103/dart` 수정/push **0** · 텔레그램 실발송 **0**(모의 전송자·fetch 목만) · `rhk103/DART-` 게시 **0** · IAAS 무접촉.
- **격리 환경**: 실 **PostgreSQL 18.7 (Debian 18.7-1.pgdg13+5, 로컬 sysroot)** `127.0.0.1:55491`(PGlite 아님) · Node v22.14.0 · pnpm 10.34.10 · esbuild 0.28.2.
- **산출물 경로**: `/workspace/downloads/d03-track-d-integrated-e2e-20270101/`

---

## 1. 한눈 결론

| 게이트 | 결과 |
|---|---|
| A+C 통합 패치 (`01-INTEGRATED-PATCH.diff`, 23파일 +3,362/−224) | ✅ 클린 HEAD `git apply --check` **통과** |
| 실 PG 18.7 덤프 복원(54테이블·17,702 공시) → 마이그레이션 적용 → 검증 → **ROLLBACK → 재적용** | ✅ rc 0 × 4단계, 행 수 불변 |
| 기존 행 `logical_key` 충돌 실측 | ✅ 적용 시점 실제 충돌 **0**(기존 행 NULL) · ⚠️ 백필 가정 시 171그룹/295행 충돌(§3.4) |
| Track A 소비 지표 재검증(실데이터 전수) | ✅ 9/9 게이트 `allPassed=true` — Track A 보고 수치와 **전건 일치** |
| Track C 무발송 E2E(동시성·멱등성·게이트) | ✅ 6/6 시나리오 `allPassed=true`, fetch 호출 **0** |
| 제한 실가동(무발송 ON `suppressTelegram=true`) 전체 사이클 | ✅ 9/9 체크 통과 — 텔레그램 호출 **0**·원장/소비 기록 정상 |
| 타입·빌드 (`tsc --noEmit` api/admin, `build` api/admin) | ✅ rc 0 |
| 회귀 테스트 | ✅ **583/583 PASS** (A 16파일 156 · C 12파일 71 · dart-admin 60파일 356) |
| 익명화·민감정보 스캔 | ✅ **`PASS_0_HITS`** (`PASS_0_HITS`·`08-ANONYMIZATION-SCAN.json`) |
| PG 55491 정지·포트 해제·작업 사본 삭제 | ✅ (`09-CLEANUP.json`) |

---

## 2. 통합 충돌과 해소 (상세: `02-INTEGRATION-CONFLICT-RESOLUTION.md`)

Track A 패치 적용 커밋 위에 Track C 패치를 `git apply --3way` 로 올렸다. **23파일 중 22파일 자동 병합**, 충돌은 신규 공용 파일 `disclosure-eligibility.ts` 1건(두 트랙이 같은 파일을 서로 다른 계약으로 새로 만듦)이었고, 여기에 `logical_key` 산식 차이·요청 코드 이름 차이가 겹쳐 있었다.

| # | 충돌/차이 | 해소 |
|---|---|---|
| 1 | `disclosure-eligibility.ts` — 두 트랙이 같은 경로에 각자 518줄/209줄 구현 | **단일 파일로 통합 재작성**(750줄). Track A 구현을 본체로 하고 Track C 저장 공시 행 판정(보류 표시·미래 사건일·안전정수 초과·C-01 과대소각·중복 사건)을 흡수 |
| 2 | 판정 계약 차이 — Track A: `ELIGIBLE`/`HOLD_*` 버킷 + `ELIGIBILITY_REASON` / Track C: `eligible`/`hold_not_eligible` + `HOLD_NOT_ELIGIBLE` 첫 코드 | **단일 계약**: 반환 `{eligible, reasonCodes, statusBucket}` 하나. `statusBucket` 은 **대문자**(`ELIGIBLE`·`HOLD_*`). `eligible !== true` 면 `reasonCodes[0]` 은 항상 `HOLD_NOT_ELIGIBLE`, 뒤에 구체 사유. 같은 규칙의 Track C 이름(`FUTURE_EVENT_DATE`·`AMOUNT_SAFE_INTEGER_OVERFLOW`·`C01_SHARE_CANCELLATION_OVERPARSE`·`DUPLICATE_EVENT`·`STATUS_BUCKET_NOT_ELIGIBLE`)은 Track A 이름과 **함께** 방출 |
| 3 | 입력 형태 차이 — 값 행(`EligibilityRow`) vs 저장 공시 행(`extracted` 포함) | `EligibilityInput = EligibilityRow \| DisclosureEligibilityRow`. `extracted` 속성 유무로 구분해 같은 진입점이 두 규칙을 수행(단일 `evaluateDisclosureEligibility`) |
| 4 | `logical_key` 산식 2벌 — A: `sha256(JSON[corp,family,date,sig])` / C: `sha256(JSON["d03-v856-logical-key-v1",corp,family,YYYYMMDD,sig])` | **정본 = `idempotency.ts`(C)**. `disclosure-eligibility.computeLogicalKey` 는 Track A 입력 이름(`rceptDtOrEventDate`·`canonicalTrancheSignature`)을 그대로 받아 정본으로 **위임만** 한다(별칭 `rceptDate`·`trancheSignature` 도 수용). 탐침에서 두 입력 이름의 해시 일치 확인(`unifiedContractKeyMatch=true`) |
| 5 | `canonicalTrancheSignature` 동명 함수 2개 — A: 회차 서명 `CB:13` / C: 일반 `key=value\|…` 서명기 | 두 모듈 각자의 export 유지(서로 다른 모듈, import 충돌 0). `disclosure-eligibility` 는 `idempotency` 의 것을 재수출하지 않는다 |
| 6 | Track C 회귀 테스트 1줄 — `statusBucket === "eligible"`(소문자) 기대 | 단일 계약(대문자)에 맞춰 **1줄만** `"ELIGIBLE"` 로 적응(그 외 A/C 테스트 무수정). `tests/gate-files.txt` 에 Track C 신규 테스트 1줄 추가(추가만 — test-protection 규칙 준수) |
| 7 | `build.mjs` 엔트리 중복(`disclosure-eligibility.ts` 2회) · `service.ts` import 중복 | 엔트리 1회로 정리 + `idempotency.ts` 유지, `service.ts` 의 두 `disclosure-eligibility` import 를 상단 1개로 병합 |
| 8 | `routes/admin/reports.ts` — A(원장 조회 `ledgerBondsHeld`)와 C(정리 대상 `sending` 제외) 동일 파일 | 자동 병합(서로 다른 영역), 두 변경 모두 존재 확인 |

**통합으로 넓어진 발송 게이트(명시)**: 저장 공시 행 판정이 Track A 극단값 임계를 함께 적용하므로, 발송 직전 게이트는 Track C 단독 대비 `newShares ≥ 1억주 → EXTREME_SHARES`, `fundingAmount ≥ 10조 원 → EXTREME_AMOUNT`, `C-01` 과대 소각도 차단한다(탐침에 `EXTREME_SHARES` 사례 추가 확인). 실데이터 전수 평가로 이 규칙에 걸리는 공시는 243/17,702행(§3.5)이며, **소급 격리·백필은 하지 않는다**(앞으로 자동 경로가 집는 행에만 적용).

---

## 3. 실 PG 18.7 마이그레이션 드라이런 (상세: `03-MIGRATION-DRYRUN.md`, `logs/`)

### 3.1 복원
- `pg_restore --no-owner --no-privileges --exit-on-error` rc 0(23초) → **54테이블**.
- 행 수: `dart_disclosures` 17,702 · `company_bond_tranches` 3,492 · `company_capital_events` 32,822 · `company_equity_baselines` 1,150 · `dart_telegram_chunks` 2,762 · `dart_digest_runs` 64 (메타데이터 스냅샷과 일치).

### 3.2 적용 → 사전/사후 검증 → ROLLBACK → 재적용
| 단계 | 결과 |
|---|---|
| 사전: 신규 컬럼 4종(실제 5컬럼: `dart_disclosures.dispatch_generation`, `dart_telegram_chunks.chat_id/generation/logical_key`, `dart_digest_runs.generation`) | 0개 · 인덱스 0개 |
| 사전: 기존 `(receipt_no, chunk_index)` sent 중복 | **67그룹 / 147여분행**(마이그레이션 주석 (b) 쿼리와 동일 — logical_key NULL 이라 제약과 무충돌) |
| **적용** (`2027-01-01-d03-v856-track-c-idempotency.sql`) | **rc 0** — ALTER 5 · CREATE INDEX 3 · COMMIT |
| 사후: 컬럼 | 5컬럼 존재(기본값 `0`/`NULL`, `NOT NULL` 반영) |
| 사후: 인덱스 | 3개 — `…logical_key_chunk_g0_unique`(부분 유일, `logical_key IS NOT NULL AND generation=0`), `…logical_dest_gen_chunk_unique`, `…delivery_unknown_idx` |
| 사후: 기존 행 값 | `dispatch_generation<>0` 0 · `logical_key IS NOT NULL` 0 · `generation<>0` 0 |
| 사후: 행 수 | 17,702 / 2,762 / 64 불변 |
| **§ROLLBACK 실행** | **rc 0** — 컬럼 0 · 인덱스 0 · 행 수 17,702/2,762 불변 |
| **재적용** | **rc 0** — 컬럼 5 · 인덱스 3 복원 |

### 3.3 `logical_key`·충돌 실측 (`logs/08-logical-key-collision-audit.json`)
- 공시 17,702행 전부 64자 소문자 hex 키 생성 OK.
- 계약 등가: Track A 입력명 ↔ Track C 입력명 해시 **동일**(`true`).
- 공시 논리키 중복: 전체 538그룹/1,174행(명시 사건 식별자 있는 그룹 528). `sent`/`sending` 행과 같은 키로 새 행이 들어올 때 `DUPLICATE_EVENT` 후보는 **0건**(현재 덤프 상태).
- 기존 조각 2,762행: 부모 공시 키 연결 가능 2,226 · 불가 536. 기존 `logical_key` 값은 전부 NULL.
- **적용 시점 실측 충돌 0건**(부분 유일 인덱스에 걸리는 행 0 — 기존 행 NULL이므로 인덱스 생성 성공).
- ⚠️ **백필 가정 시**: 기존 조각에 `logicalKeyForDisclosureRow(부모)` 값을 그대로 채워 넣으면 `(logical_key, chunk_index, generation=0)` 에서 **171그룹 / 295행(그룹당 최대 19행)** 이 유일 제약과 충돌한다. 이는 마이그레이션 주석 (a)의 "기존 행 백필 안 함(첫 행만 generation 0, 뒤 중복은 generation>0 또는 NULL)" 원칙이 필요한 이유이며, 이번 통합 범위는 백필을 하지 않는다.
- 전 공시 적격성 게이트(통합 규칙, today 2027-01-01) 전수 평가: **적격 17,459 / 보류 243**(`HOLD_EXTREME_VALUE` 149, `HOLD_ANOMALY_DATE` 94). 사유 코드: `EXTREME_SHARES` 125 · `C01_SHARE_CANCELLATION_OVERPARSE` 9 · `FUTURE_DATE_ANOMALY`/`FUTURE_EVENT_DATE` 각 94 · `UNSAFE_INTEGER`/`AMOUNT_SAFE_INTEGER_OVERFLOW` 각 15 · `EXTREME_AMOUNT` 1(중복 사유 복수 계수). ※ 기존 행 소급 격리 없음 — 발송 게이트 평가용 집계다.

---

## 4. Track A 소비 지표 재검증 (실 PG 18.7, 통합 빌드 dist, `04-TRACK-A-METRICS-REVALIDATION.json`)

`allPassed=true` (9/9). Track A 보고 수치와 전건 일치.

| 검증 게이트 | 패치 전(실측) | 패치 후(통합 빌드) | 판정 |
|---|---:|---:|---|
| `pending_review` 보류 유출(C-04 포함) | **181행 / 2,511,568,952,467원** | **0행** | ✅ `181→0` |
| ├ C-04 (`floor > current_conversion_price`) | **103행 / 1,321,696,003,168원** | **0행** | ✅ `103→0` |
| `C-05b` 미래 발행일(2053년 1행 + 2027-01~03 35행) | **36행** | **0행** | ✅ `36→0` |
| `C-02` 미래 사건 기준선 반영 | **19행 / 18개사** (+2,172주, 자사주 +3,219,442주) | **0행 / 0개사** | ✅ `19→0` |
| `C-03` 1억주+ 극단 주식수 기준선 반영 | **2행**(+245,287,528주) | **0행** | ✅ `2→0` |
| `C-07` 중복 그룹 이중 합산 | **21그룹 / 42행 / 과대 421,452,120,125원** | **0그룹 / 0원** | ✅ `21→0` |
| `40조` 안전정수 오류 | (BigInt 정밀 비교) | 극단 금액 트랜치 **2행** 전건 `HOLD_EXTREME_VALUE` · **오류 0**(사유 `EXTREME_AMOUNT` / `UNSAFE_INTEGER`+`EXTREME_AMOUNT`) | ✅ |
| 공개 웹 극단 신주(C-03) | 공개 범위 **109행**(10억주+ **5행**) | 노출 **0행**(게이트 보류 109, `eligibilityHold=HOLD_EXTREME_VALUE`, newShares·희석률 제거) | ✅ |
| 기준선 SQL↔JS 규칙 대조 | — | **1,150/1,150 일치, 불일치 0** | ✅ |
| 로더(`loadLedgerBondTranchesWithState`) 842개사 전수 | 2,003행 / 48,437,804,504,161원 | **1,775행 / 45,397,315,551,694원** · 오류 0 · 보류 228행/160개사 | ✅ |
| 보류 버킷 집계 | — | `HOLD_PENDING_REVIEW` 181 · `HOLD_ANOMALY_DATE` 34 · `HOLD_EXTREME_VALUE` 1 · `HOLD_DUPLICATE_GROUP` 12 = 228 · 반환행 재평가 부적격 0 | ✅ |
| 기준선 재계산 | 1,150개사 di 842,898,850 / dt 7,571,149 / pending 3 | 재계산 1,150 · changed 21(발행 4·자사주 18) · di 598,321,139 / dt 3,652,640 / pending 3 · applied_at 반영 241→223행 | ✅ |

---

## 5. 통합 무발송 E2E — Track C 멱등성·동시성 (`05-CONCURRENCY-PROBE-RESULT.json`)

실 PG 18.7(격리 사본) + 모의 텔레그램 전송자, `globalThis.fetch` 는 호출 즉시 실패·계수 → **fetch 호출 0**(`zeroNetwork=true`).

| 시나리오 | 실측 | 판정 |
|---|---|---|
| ① 동일 공시 **10동시** `dispatchStoredDisclosure` | 발송 성공 **1건**(blocked 9) · 모의 전송 **1회** · 조각 1행 `sent` · `dispatch_attempts=1` · `chat_id` 기록 · `logical_key` 64hex·계약값 일치 · `generation=0` | ✅ |
| ② 타임아웃/응답유실 | 1차 후 공시 `failed`+`skip_reason="발송 결과 불명 — 운영자 확인 필요 (자동 재발송 금지)"`, 조각 `delivery_unknown`. 자동 재시도 3경로(재발송·스위퍼·선점) **0회**, 조각 재시도 `delivery_unknown` 유지. 관리자 명시 재발송(`allowRedelivery`)만 새 세대(`generation=1`)로 `sent` | ✅ |
| ③ 부적격 건(6유형) | `C01_SHARE_CANCELLATION_OVERPARSE`·`AMOUNT_SAFE_INTEGER_OVERFLOW`·`FUTURE_EVENT_DATE`·`PENDING_REVIEW`·**`EXTREME_SHARES`(통합 추가)**·`DUPLICATE_EVENT` 모두 `blocked`+`HOLD_NOT_ELIGIBLE`+사유, **모의 전송 0회**, `quarantined`. 정상 행 판정 `{eligible:true, reasonCodes:[], statusBucket:"ELIGIBLE"}`, A/C 입력명 키 일치 | ✅ |
| ④ 청크 중단 복구(0=sent·1=failed·2=누락) | 모의 전송 **2회**(실패 1 + 누락 2), **이미 sent 0번 재전송 0회**, 최종 `sent`·인덱스 `[0,1,2]` | ✅ |
| ⑤ `(logical_key, chunk_index)` 유일 제약 | 같은 논리 조각 자동 세대(g0) 두 번째 삽입 `ON CONFLICT DO NOTHING` → **0행** | ✅ |
| ⑥ 선점 토큰 CAS | 1차 claim(attempts 1/generation 0) 후 2차 claim null, `attempts=99` 늦은 마감 `false`(status `sending` 유지), 정토큰 마감 `true`→`sent` | ✅ |

---

## 6. 제한 실가동(무발송 ON) 스위치 시험 (`06-NOSEND-CYCLE-RESULT.json`)

- 스위치: `runDartCycle(..., suppressTelegram=true)` — `chat_id` 가 **설정된 상태**로 두고도 발송을 막는지 강하게 확인.
- 모의 DART(`/api/list.json`·`/api/document.xml`)·시세 fetch + DART 공개뷰어 테스트 심(`setDartPublicFetchForTests`)으로 외부 호출 전건 차단·계수(실네트워크 0).
- 결과: 사이클 완주 **1,868ms**, `{found:1, sent:0, skipped:1, failed:0, deferred:0, failures:[]}`.
  - 텔레그램 호출 **0회**(모의 전송자 0 · `api.telegram.org` fetch 0) · 조각 0행.
  - 저장 공시 1행 `status=skipped`, `skip_reason="Telegram chat is not connected (실시간 수집 — 재연결 후 자동 재발송)"`, `message_html` 585자·`extracted.newShares` 존재.
  - 소비 기록: `dart_events` 1행 `skipped`(채팅 미연결 사유) · `dart_collection_runs` `success`(found 1/processed 1/skipped 1) · `dart_raw_documents` 1행.
  - 원장: 같은 공시에 `applyCapitalLedgerForDisclosure` 실행 → `events:1`(`issuance`, `planned`, `shares_delta 1,185,000`, `amount_delta 118,500,000,000`), 오류 0. (테스트 환경에서 사이클이 생략하는 원장 호출을 같은 함수로 직접 수행해 원장 반영 경로까지 확인)
- 9/9 체크 통과(`passed=true`).

---

## 7. 타입·빌드·회귀 테스트 (`07-TEST-RESULTS.md`)

| 항목 | 결과 |
|---|---|
| `pnpm run typecheck:libs` (`tsc --build`) | rc 0 |
| `artifacts/api-server` `tsc -p tsconfig.json --noEmit` | **rc 0** (오류 0) |
| `artifacts/dart-admin` `tsc -p tsconfig.json --noEmit` | **rc 0** (오류 0) |
| `artifacts/api-server` build (esbuild, `disclosure-eligibility.mjs`·`idempotency.mjs` 생성) | **rc 0** |
| `artifacts/dart-admin` build (vite) | **rc 0** |
| Track A 관련 회귀 16파일 | **156/156 PASS** (`disclosure-eligibility` 15 · `track-a-eligibility-api` 2 · `dilution-unified` 7 · `public-sort` 7 · `withdrawal-display` 4 · `render-siseon-adjustment` 3 · `d009-ui-chain` 5 · `cumulative-funding` 16 · `e3-d013-disposal-period` 24 · `flow-kind-derivation` 8 · `dart-public-transport-and-prospectus` 4 · `derived-metrics-overhang` 6 · `company-name-search-api` 2 · `capital-ledger` 24 · `ledger-batch-186` 28 · `dart-golden` 1) |
| Track C 회귀 12파일 | **71/71 PASS** (`track-c-idempotency` 7 · `dispatch-state-machine` 10 · `dispatch-state-series2` 8 · `dispatch-v01-v08` 6 · `dispatch-cp-repair` 7 · `parallel-paths-series3` 3 · `telegram-chunk-balance` 2 · `batch2-collection-stability` 12 · `disclosure-issues` 6 · `issuance-performance` 6 · `p0-wiring` 3 · `admin-digests-api` 1) |
| `dart-admin` 전체(60파일) | **356/356 PASS** |

- API 회귀·Track C 테스트는 `tests/fixtures/local-db-schema.sql` 로 만든 빈 스키마 DB(`dart_clean`, 마이그레이션 적용)에서 실행했다(운영 덤프 사본에서 돌리면 `public-sort` 처럼 검색 총수를 고정 기대하는 기존 테스트가 실패 — 픽스처 격리 문제로 판단해 기준선처럼 스키마 픽스처 DB로 실행).
- 최종 편집(주석·import 병합·gate 1줄) 후 **재빌드 + 핵심 3스위트 재실행**(15/15 · 2/2 · 7/7) 및 탐침·무발송·지표 스크립트 재실행(전건 rc 0)을 확인했다.

---

## 8. 익명화·민감정보 스캔 — `PASS_0_HITS`

- 대상: 이 산출물 폴더 전체(패치·보고서·JSON·로그·스크립트, `SHA256SUMS.txt` 제외).
- 검사: ① 비밀값 패턴(봇 토큰 `digits:AA…`, `sk-`·`AIza`·`ghp_`·`github_pat_`·Bearer·pickle-forward 토큰·PEM) ② 덤프의 실제 식별정보(회사명 4,034개·`corp_code` 4,034개·`receipt_no` 19,416개) 문자열/숫자 토큰 매칭 ③ 실제 `chat_id`(덤프 `dart_bot_settings.chat_id`) ④ DB 행 ID·메시지 ID 패턴. 회사명은 2~3자 일반 어휘 오탐(예: `DB`·`대상`·`갱신한다` 속 `신한`)을 확인해 **4자 이상만** 검사했고, 2~3자 일치 후보는 전부 일반 어휘 부분문자열임을 수동 확인했다.
- 결과: **0 hits** → `PASS_0_HITS`·`08-ANONYMIZATION-SCAN.json`.
- 산출물에 남는 식별자는 전부 **합성 픽스처**(`00987999` 등 실제 디렉터리에 없는 코드)·해시·집계 수치뿐이다.

---

## 9. 한계·미검증(정직하게)

1. **범위**: 이번 턴은 로컬 완성본이다 — 운영 DB 적용·백필·배포·`rhk103/dart` 반영·`rhk103/DART-` 게시는 하지 않았다(지시대로).
2. **기존 행 백필 충돌**: §3.3 의 171그룹은 기존 조각에 `logical_key` 를 소급 기입할 때의 충돌이다. 마이그레이션은 백필하지 않으며, 소급 백필이 필요하면 세대 분리 계획(주석 (a))이 선행되어야 한다.
3. **통합 게이트의 실데이터 영향**: 전 공시 게이트 평가에서 243/17,702행이 보류 사유를 갖는다(소급 격리 없음 — 자동 경로가 새로 집는 행부터 적용). Track C 단독 대비 `EXTREME_SHARES`(125행)·`C01`(9행)도 발송 차단 사유가 된다.
4. **무발송 사이클 시험 환경**: 이 샌드박스는 외부 네트워크가 막혀 있어 ① DART 공개뷰어(`node:https` 직접 소켓)는 `setDartPublicFetchForTests` 테스트 심으로, ② DART OpenAPI·시세 소스는 `fetch` 목으로 차단했다(실네트워크 0). 또한 `NODE_ENV=test` 에서 사이클이 생략하는 자본 원장 반영 호출은 같은 함수(`applyCapitalLedgerForDisclosure`)를 저장된 공시에 직접 실행해 확인했다(원장 이벤트 1건 생성). 운영 `NODE_ENV` 로 사이클 전체를 한 번에 돌리는 실가동은 외부 DART·시세 응답이 필요한 별도 단계다.
5. **PGlite 아님**: 이번 드라이런은 실 PostgreSQL 18.7 서버에서 수행했다. 단, 덤프는 PostgreSQL 18.6 원본을 18.7 로 복원했다(마이너 차이).
6. **R27(전송-정리 공통 잠금)** 은 Track C 설계대로 `DEFERRED` 유지(이번 통합에서 변경 없음).
7. 덤프 기준일 2027-01-01 스냅샷이며 DART 원문 추가 조회는 하지 않았다.

---

## 10. 산출물 목록

| 파일 | 내용 |
|---|---|
| `01-INTEGRATED-PATCH.diff` | **A+C 통합 패치** (23파일 +3,362/−224, sha256 `ee69e570…`; 클린 HEAD `git apply --check` 통과) |
| `00-REPORT.md` | 이 보고서 |
| `02-INTEGRATION-CONFLICT-RESOLUTION.md` | 충돌 파일·계약 차이·해소 내역(통합 계약 표·변경 파일 목록) |
| `03-MIGRATION-DRYRUN.md` | 실 PG 18.7 마이그레이션 적용·검증·롤백·재적용·충돌 감사 상세 |
| `04-TRACK-A-METRICS-REVALIDATION.json` | Track A 소비 지표 전/후 재검증 전수 결과 |
| `05-CONCURRENCY-PROBE-RESULT.json` | Track C 통합 무발송 E2E(동시성·멱등성·게이트) 결과 |
| `06-NOSEND-CYCLE-RESULT.json` | 무발송 ON 전체 사이클 시험 결과 |
| `07-TEST-RESULTS.md` | 타입·빌드·회귀 테스트 결과 요약 |
| `08-ANONYMIZATION-SCAN.json` · `PASS_0_HITS` | 익명화·민감정보 스캔 결과 |
| `09-CLEANUP.json` | PG 정지·포트 해제·작업 사본 정리·원본 무변경 증명 |
| `logs/` | 마이그레이션 사전/사후·롤백·재적용 원문 출력, 충돌 감사 JSON, 회귀 요약 |
| `scripts/` | 재현용 검증 스크립트 4종(지표 재검증·통합 탐침·무발송 사이클·논리키 충돌 감사) |
| `SHA256SUMS.txt` | 위 모든 산출물 해시(자체 검증 완료) |
