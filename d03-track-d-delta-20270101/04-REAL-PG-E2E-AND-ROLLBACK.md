# 실 PG 18.7 검증·롤백 실증 (04-REAL-PG-E2E-AND-ROLLBACK)

- 격리 환경: `127.0.0.1:55492`, PostgreSQL 18.7(Debian 18.7-1.pgdg13+5), `fsync=off`, `synchronous_commit=on`
- 대상 DB(전부 폐기용 사본): `dart_e2e`, `dart_probe`, `dart_nosend`, `dart_mig`, `dart_mig_lossy`, `dart_clean`
- 공통 가드: `scripts/db-target-guard.mjs` — host/port/허용 DB명/PG 버전/실접속 DB명 불일치 시 즉시 throw, 실행별 `d03_delta_run_marker` 기록, 합성 대역(`99…`)만 정리.
- 실측 요약(상세는 `04-REAL-PG-E2E-AND-ROLLBACK.json`):

| 시험 묶음 | 스크립트 | 결과 |
|---|---|---|
| 기존 6 시나리오(TD-16) | `integrated-e2e-probe.mjs` → `15-INTEGRATED-E2E-PROBE.json` | 6/6 PASS, fetch 0(실네트워크 0) |
| 발송 안전·전달 신원(TD-10~12) | `delivery-safety-probe.mjs` | 11/11 PASS (모의 전송자만) |
| 무발송 지속·사유 분리(TD-13~15,17) | `nosend-cycle-durability-probe.mjs` | 10/10 PASS (모의 DART·시세 fetch, 실네트워크 0) |
| 롤백 증거 보존(TD-18~19) | `migration-rollback-evidence.mjs` | 4/4 체크 PASS |
| B01 형제 원장(TD-01~04) | `b01-sibling-ledger-parity.mjs` | 842개사 불일치 0 |
| A01 경제 신원(TD-05) | `a01-economic-identity.mjs` | 21그룹 분류 PASS |
| A02 공개 노출(TD-06~07) | `public-exposure-measured.mjs` | 실제 HTTP 195회, 노출 0 |
| A03 SQL↔JS(TD-08~09) | `sql-js-equivalence.mjs` | 1,150/1,150, 미설명 차액 0 |
| Track A 지표 재검증 | `track-a-metrics-revalidate.mjs` | 11/11 체크 PASS |

## MIG01 롤백 실증 상세
1. 증거 쓰기: 합성 공시 `dispatch_generation=2`, 조각 4행(gen0 sent / gen1 sent / gen1 delivery_unknown / chat B failed), 다이제스트 세대 1, 정책 `suppress_telegram=true`.
2. 호환 롤백(스키마 유지): 구 컬럼만 쓰는 이전 앱 INSERT·SELECT 성공, 증거 불변, 자동 재전송 0.
3. 증거 보존 롤백 SQL(`migration/2027-01-01-d03-v856-track-d-evidence-preserving-rollback.sql`):
   - 아카이브 7행(조각 4·공시 1·다이제스트 1·정책 1)을 `d03_track_d_evidence_archive`에 payload+SHA-256으로 보관, 해시 불일치 0.
   - 컬럼 5·인덱스 2·정책 테이블 제거 후에도 기본 행 수(공시/청크) 보존.
4. 재적용(`migration/2027-01-01-d03-v856-track-c-idempotency.sql`) + 복원(`migration/2027-01-01-d03-v856-track-d-evidence-preserving-restore.sql`):
   - 복원 후 증거 지문 전후 동일(`05d2b9b3b9349a60`), gen1 sent·delivery_unknown·목적지 B·세대·정책 모두 복원.
5. 파괴적 DROP 롤백(`dart_mig_lossy` 별도 사본): 전달 신원·세대 필드값 12 + 공시 세대 1 + 다이제스트 세대 1 + 정책 1행 = **값 15개 손실, 복구 불가**. 아카이브 없음.
6. 한계: `fsync=off` 격리 PG이므로 논리적 트랜잭션 롤백·복원 증명이며 전원 장애 내구성 시험 아님.
