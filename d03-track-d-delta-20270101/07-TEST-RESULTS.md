# 회귀·검증 시험 결과 (07-TEST-RESULTS)

- 작성일: 2027-01-01 (KST)
- 빌드: API `pnpm run typecheck` rc 0, `pnpm run build` rc 0 / dart-admin `pnpm run typecheck` rc 0
- API 회귀: 28파일 **231/231 PASS, fail 0**
- dart-admin 회귀: 60파일 **356/356 PASS, fail 0**

## API 회귀 28파일 (최종 빌드 기준)

| 파일 | pass | fail |
|---|---:|---:|
| disclosure-eligibility | 19 | 0 |
| track-a-eligibility-api | 2 | 0 |
| dilution-unified | 7 | 0 |
| public-sort | 7 | 0 |
| withdrawal-display | 4 | 0 |
| render-siseon-adjustment | 3 | 0 |
| d009-ui-chain | 5 | 0 |
| cumulative-funding | 16 | 0 |
| e3-d013-disposal-period | 24 | 0 |
| flow-kind-derivation | 8 | 0 |
| dart-public-transport-and-prospectus | 4 | 0 |
| derived-metrics-overhang | 6 | 0 |
| company-name-search-api | 2 | 0 |
| capital-ledger | 24 | 0 |
| ledger-batch-186 | 28 | 0 |
| dart-golden | 1 | 0 |
| track-c-idempotency | 7 | 0 |
| dispatch-state-machine | 10 | 0 |
| dispatch-state-series2 | 8 | 0 |
| dispatch-v01-v08 | 6 | 0 |
| dispatch-cp-repair | 7 | 0 |
| parallel-paths-series3 | 3 | 0 |
| telegram-chunk-balance | 2 | 0 |
| batch2-collection-stability | 12 | 0 |
| disclosure-issues | 6 | 0 |
| issuance-performance | 6 | 0 |
| p0-wiring | 3 | 0 |
| admin-digests-api | 1 | 0 |

## 실측 스크립트(격리 PG 18.7 55492)
| 스크립트 | 결과 |
|---|---|
| `track-a-metrics-revalidate.mjs` | 11/11 체크 PASS (`10-TRACK-A-METRICS-REVALIDATE.json`) |
| `b01-sibling-ledger-parity.mjs` | 842개사 불일치 0, 합성 14체크 PASS (`11-B01-SIBLING-LEDGER-PARITY.json`) |
| `a01-economic-identity.mjs` | 8체크 PASS (`09-A01-ECONOMIC-IDENTITY.json`) |
| `public-exposure-measured.mjs` | 9체크 PASS, HTTP 195회, 노출 0 (`05-PUBLIC-EXPOSURE-MEASURED.json`) |
| `sql-js-equivalence.mjs` | 10체크 PASS, 1,150/1,150 (`06-SQL-JS-EQUIVALENCE.json`) |
| `integrated-e2e-probe.mjs` | 기존 6/6 시나리오 PASS, 실네트워크 0 (`15-INTEGRATED-E2E-PROBE.json`) |
| `delivery-safety-probe.mjs` | 11/11 PASS (`04` 내) |
| `nosend-cycle-durability-probe.mjs` | 10/10 PASS (`04` 내) |
| `migration-rollback-evidence.mjs` | 호환/증거보존/복원/손실측정 4체크 PASS (`04` 내) |

## 테스트 계약 갱신
- `dispatch-state-machine.test.mjs`: D-048 계열 3건을 새 EXT-D-B02 계약(의도 선저장 실패 시 전송 0·`PRE_SEND_PERSISTENCE_FAILED`·공시 `failed`)으로 대체, D-047 복구 픽스처에 chat_id 추가.
- `dispatch-state-series2`·`dispatch-v01-v08`·`dispatch-cp-repair`·`parallel-paths-series3`: 기존 sent/failed 조각 픽스처에 전달 신원(chat_id·message_type) 명시(EXT-D-C01).
- `disclosure-eligibility.test.mjs`: 19건 — 교차 인스턴스 동일 근거 미확정 보류 포함.
- `track-a-eligibility-api.test.mjs`: 상세 원장 기대값을 새 계약([1,4,4], roundInstance [1,2], partial·confirmed false)으로 갱신.

## 익명화
- `08-ANONYMIZATION-SCAN.json`: 실 회사명·corp_code·receipt_no·chat_id·비밀값 패턴·이메일·휴대폰·공인 IP 스캔 결과 **PASS_0_HITS** (루프백 127.0.0.1은 사설 주소로 별도 기록).
