# 회귀 시험 결과 (최종 빌드)

- 실행일: 2027-01-01 (KST)
- DB: 격리 PG 18.7 `127.0.0.1:55493`, `dart_d2_clean`(빈 스키마 55테이블), `NODE_ENV=test`
- 명령: API 각 파일 `node --experimental-strip-types --test --test-force-exit test/<file>.test.mjs` / Admin `tsx --test test/*.test.ts`
- 빌드·타입검사: root libs `tsc -b` 0, api-server `tsc --noEmit` 0, dart-admin `tsc --noEmit` 0, api `build.mjs` 0, admin `vite build` 0

## API — 28파일 233 pass / 0 fail
| 파일 | pass | fail |
|---|---:|---:|
| disclosure-eligibility | 21 | 0 |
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

## Admin — 60파일 356 pass / 0 fail

- 신규/변경 테스트: `disclosure-eligibility.test.mjs` 에 EXT-DD1-M02 (detail 효력일 무시) 및 EXT-DD1-M01 (금액만 다른 교차 인스턴스 보류) 추가 → 19건에서 21건으로 증가.
- `dispatch-state-machine.test.mjs` 9·10번은 `TELEGRAM_BOT_TOKEN` 더미 환경과 모의 fetch 하에서만 통과(실네트워크 없음 — 테스트가 `api.telegram.org` fetch를 가로챈다).
