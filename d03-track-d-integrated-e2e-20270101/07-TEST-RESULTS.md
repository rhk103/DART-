# 07 — 타입·빌드·회귀 테스트 결과 (D-03 v8.56 Track D 통합 후보)

- **환경**: Node v22.14.0 · pnpm 10.34.10 · TypeScript ~5.9.3 · esbuild 0.28.2 · 실 PostgreSQL 18.7(격리 55491)
- **작업 사본**: `/workspace/.tmp/d03_track_d_work/D` (기준 `/workspace/dart` HEAD `2d06f523` + Track A + Track C 통합; 원본 무수정)
- **DB**:
  - `dart_clean` — `tests/fixtures/local-db-schema.sql`(45테이블) + `2027-01-01-d03-v856-track-c-idempotency.sql` 적용 + `dart_bot_settings(id=1)` 행 (기준선 Track A·C 와 같은 "스키마 픽스처 DB")
  - `dart_e2e` / `dart_probe` / `dart_nosend` — 운영 덤프 복원 사본 + 마이그레이션 적용(전수 지표·탐침·무발송 시험)
  - ※ 운영 덤프 사본에서 API 테스트를 돌리면 `public-sort` 처럼 검색 총수를 고정 기대하는 기존 테스트가 실제 데이터 때문에 실패한다(픽스처 격리 문제, 패치 무관) → 회귀 스위트는 기준선처럼 스키마 픽스처 DB 에서 실행했다.

## 1. 타입·빌드 (최종 상태)

| 명령 | 결과 | 오류 |
|---|---|---:|
| `pnpm run typecheck:libs` (`tsc --build`) | **rc 0** | 0 |
| `pnpm --filter @workspace/api-server run typecheck` (`tsc -p tsconfig.json --noEmit`) | **rc 0** | **0** |
| `pnpm --filter @workspace/dart-admin run typecheck` (`tsc -p tsconfig.json --noEmit`) | **rc 0** | **0** |
| `pnpm --filter @workspace/api-server run build` (`node ./build.mjs`) | **rc 0** — `dist/dart-bot/disclosure-eligibility.mjs` · `dist/dart-bot/idempotency.mjs` 생성 | — |
| `pnpm --filter @workspace/dart-admin run build` (`vite build`) | **rc 0** — `✓ built in 5.83s` | — |

## 2. 신규 통합·회귀 테스트 (전건 PASS)

### 2.1 Track A 회귀 — 16파일 **156/156 PASS** (`logs/14-track-a-regression-summary.txt`)

| 파일 | pass | fail |
|---|---:|---:|
| `disclosure-eligibility.test.mjs` (Track A 신규 — 계약·C-04·C-05b·C-02·C-17 BigInt·C-03·logical_key·C-07·A-09·sumSettledDeltas) | 15 | 0 |
| `track-a-eligibility-api.test.mjs` (Track A 신규 — 공개 목록·상세 극단 신주 제거, `ledgerBonds` 보류 제외·`ledgerBondsHeld`) | 2 | 0 |
| `dilution-unified.test.mjs` | 7 | 0 |
| `public-sort.test.mjs` | 7 | 0 |
| `withdrawal-display.test.mjs` | 4 | 0 |
| `render-siseon-adjustment.test.mjs` | 3 | 0 |
| `d009-ui-chain.test.mjs` | 5 | 0 |
| `cumulative-funding.test.mjs` | 16 | 0 |
| `e3-d013-disposal-period.test.mjs` | 24 | 0 |
| `flow-kind-derivation.test.mjs` | 8 | 0 |
| `dart-public-transport-and-prospectus.test.mjs` | 4 | 0 |
| `derived-metrics-overhang.test.mjs` | 6 | 0 |
| `company-name-search-api.test.mjs` | 2 | 0 |
| `capital-ledger.test.mjs` | 24 | 0 |
| `ledger-batch-186.test.mjs` | 28 | 0 |
| `dart-golden.test.mjs` | 1 | 0 |

### 2.2 Track C 회귀 — 12파일 **71/71 PASS** (`logs/13-track-c-regression-summary.txt`)

| 파일 | pass | fail |
|---|---:|---:|
| `track-c-idempotency.test.mjs` (Track C 신규 — 10동시·DELIVERY_UNKNOWN·부적격·청크복구·CAS·유일제약) | 7 | 0 |
| `dispatch-state-machine.test.mjs` | 10 | 0 |
| `dispatch-state-series2.test.mjs` | 8 | 0 |
| `dispatch-v01-v08.test.mjs` | 6 | 0 |
| `dispatch-cp-repair.test.mjs` | 7 | 0 |
| `parallel-paths-series3.test.mjs` | 3 | 0 |
| `telegram-chunk-balance.test.mjs` | 2 | 0 |
| `batch2-collection-stability.test.mjs` | 12 | 0 |
| `disclosure-issues.test.mjs` | 6 | 0 |
| `issuance-performance.test.mjs` | 6 | 0 |
| `p0-wiring.test.mjs` | 3 | 0 |
| `admin-digests-api.test.mjs` | 1 | 0 |

### 2.3 `dart-admin` 전체 — 60파일 **356/356 PASS** (0 FAIL)
- `tsx --test --test-concurrency=1 test/*.test.ts`, `DATABASE_URL=…/dart_clean` 설정(기준선 Track A 에서 환경오류로 실패하던 `power-map-person-context-key` 포함 전건 통과).
- 신규 `track-a-ledger-hold-fallback.test.ts` 3/3 포함.

### 2.4 합계
- **583 / 583 PASS, 0 FAIL** (A 156 + C 71 + admin 356).

## 3. 최종 편집 후 재검증
통합 파일 주석 정리·`service.ts` import 병합·`tests/gate-files.txt` 1줄 추가 뒤:
- `typecheck:libs` rc 0 · api `tsc --noEmit` rc 0(오류 0) · admin `tsc --noEmit` rc 0(오류 0) · api build rc 0 · admin build rc 0
- 핵심 3스위트 재실행: `disclosure-eligibility` **15/15** · `track-a-eligibility-api` **2/2** · `track-c-idempotency` **7/7**
- 통합 탐침(`05-CONCURRENCY-PROBE-RESULT.json`) rc 0 `allPassed=true` · 무발송 사이클(`06-NOSEND-CYCLE-RESULT.json`) rc 0 `passed=true` · 지표 재검증(`04-TRACK-A-METRICS-REVALIDATION.json`) rc 0 `allPassed=true` — 모두 최종 빌드 dist 로 재실행.

## 4. 실행 명령(예)

```bash
# 타입
pnpm run typecheck:libs
(cd artifacts/api-server && pnpm run typecheck)
(cd artifacts/dart-admin && pnpm run typecheck)
# 빌드
(cd artifacts/api-server && pnpm run build)
(cd artifacts/dart-admin && pnpm run build)
# 테스트 (예: track-c-idempotency)
cd artifacts/api-server
DATABASE_URL=postgres://pguser@127.0.0.1:55491/dart_clean TEST_CLIENT_DATABASE_URL=$DATABASE_URL \
NODE_ENV=test TELEGRAM_BOT_TOKEN=123456789:dart-test-bot-token GEMINI_API_KEY=dart-test-gemini-key \
DART_API_KEY=dart-test-dart-key SESSION_SECRET=dart-test-session-secret \
node --experimental-strip-types --test --test-force-exit --test-timeout=90000 test/track-c-idempotency.test.mjs
# dart-admin 전체
cd artifacts/dart-admin && DATABASE_URL=postgres://pguser@127.0.0.1:55491/dart_clean NODE_ENV=test \
  ./node_modules/.bin/tsx --test --test-concurrency=1 test/*.test.ts
```
(모든 텔레그램 호출은 테스트 전용 모의 전송자·`fetch` 목으로만 처리 — 실발송 0.)
