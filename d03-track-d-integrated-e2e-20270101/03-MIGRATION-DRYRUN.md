# 03 — 실 PostgreSQL 18.7 마이그레이션 드라이런·롤백 리허설

- **서버**: PostgreSQL **18.7** (Debian 18.7-1.pgdg13+5, PGDG trixie 패키지를 로컬 sysroot 에 풀어 `initdb`; `libicu76`·`libnuma1`·`liburing2`·`libxslt1.1`·`libnss-wrapper` 동봉) — **PGlite 아님**
- **주소**: `127.0.0.1:55491` (격리, 로컬 루프백) · `fsync=off` (검증 전용)
- **대상 SQL**: `downloads/d03-track-c-idempotency-20270101/03-MIGRATION/2027-01-01-d03-v856-track-c-idempotency.sql` (무수정)
- **덤프**: `dart-prod-readonly-20270101.dump` (sha256 `01268e67e414a4f2c791703940503ed1f43879d03bd3ed4e75e6f65564e89c4a` 검증, 원본 무변경)

## 1. 덤프 복원
- `createdb dart` → `pg_restore --no-owner --no-privileges --exit-on-error -d dart <dump>` → **rc 0, 23초**
- `public` 테이블 **54개**
- 행 수: `dart_disclosures` **17,702** · `company_bond_tranches` **3,492** · `company_capital_events` **32,822** · `company_equity_baselines` **1,150** · `dart_telegram_chunks` **2,762** · `dart_digest_runs` **64**
- `dart_bot_settings` id=1 행 존재 확인(chat_id 설정돼 있음 — 무발송 시험의 강한 조건)
- 작업 사본: 원본 `dart` 는 그대로 두고 `CREATE DATABASE … TEMPLATE dart` 로 `dart_mig`(마이그레이션 리허설)·`dart_e2e`(지표 재검증)·`dart_probe`(동시성 탐침)·`dart_nosend`(무발송 사이클) 복제

## 2. 적용 전 점검 (`logs/01-migration-pre.txt`)
| 점검 | 결과 |
|---|---|
| 신규 컬럼(`dart_disclosures.dispatch_generation`, `dart_telegram_chunks.chat_id/generation/logical_key`, `dart_digest_runs.generation`) 존재 수 | 0 |
| `%logical%` 인덱스 수 | 0 |
| 기존 `(receipt_no, chunk_index)` sent 중복(마이그레이션 주석 (b) 쿼리) | **67그룹 / 여분 147행** (기존 행은 `logical_key NULL` 로 남아 새 유일 제약과 무충돌) |
| 행 수 | 17,702 / 2,762 / 64 |

## 3. 적용 → 사후 검증 (`logs/02-migration-apply.log`, `logs/03-migration-post.txt`)
- `psql -v ON_ERROR_STOP=1 -f 2027-01-01-d03-v856-track-c-idempotency.sql` → **rc 0** (ALTER 5 · CREATE INDEX 3 · COMMIT)
- 컬럼 5개(테이블 3개):
  - `dart_disclosures.dispatch_generation integer default 0 NOT NULL`
  - `dart_telegram_chunks.chat_id text`(nullable)
  - `dart_telegram_chunks.generation integer default 0 NOT NULL`
  - `dart_telegram_chunks.logical_key text`(nullable)
  - `dart_digest_runs.generation integer default 0 NOT NULL`
- 인덱스 3개:
  - `dart_telegram_chunks_logical_key_chunk_g0_unique` — **UNIQUE** `(logical_key, chunk_index) WHERE logical_key IS NOT NULL AND generation = 0`
  - `dart_telegram_chunks_logical_dest_gen_chunk_unique` — **UNIQUE** `(logical_key, chat_id, generation, chunk_index) WHERE logical_key IS NOT NULL`
  - `dart_telegram_chunks_delivery_unknown_idx` — `(status) WHERE status = 'delivery_unknown'`
- 기존 행 값: `dispatch_generation<>0` 0 · `logical_key IS NOT NULL` 0 · `generation<>0` 0 (기본값만 적용)
- 행 수 불변: 17,702 / 2,762 / 64

## 4. ROLLBACK → 재적용 (`logs/04-rollback.log` … `07-reapply-check.txt`)
| 단계 | 컬럼 수 | 인덱스 수 | 행 수(disclosures / chunks) | rc |
|---|---:|---:|---|---:|
| 적용 후 | 5 | 3 | 17,702 / 2,762 | 0 |
| **§ROLLBACK** (SQL 파일의 롤백 절 그대로: 인덱스 3 DROP → 컬럼 5 DROP, 단일 트랜잭션) | **0** | **0** | 17,702 / 2,762 | **0** |
| **재적용** | **5** | **3** | (불변) | **0** |

- 롤백은 추가형 변경(DROP INDEX / DROP COLUMN)만 사용했고 데이터 손실 없음(행 수 불변)을 확인했다.

## 5. 기존 행 `logical_key` 충돌 실측 (`logs/08-logical-key-collision-audit.json`)
실제 통합 빌드 dist(`idempotency.mjs`·`disclosure-eligibility.mjs`)로 덤프 전 행을 평가했다.

```json
"disclosures": {
  "total": 17702, "hexKeyOk": 17702, "explicitEventIdentityRows": 17475,
  "duplicateLogicalKeyGroupsAll": 538, "duplicateLogicalKeyRowsAll": 1174,
  "duplicateLogicalKeyGroupsWithExplicitIdentity": 528,
  "sentSendingDuplicateEventCandidates": 0
},
"chunks": {
  "total": 2762, "resolvableParentKey": 2226, "unresolvableParentKey": 536,
  "autoGenerationZero": 2762, "existingNonNullLogicalKey": 0,
  "logicalKeyChunkIndexCollisionGroups": 171,
  "logicalKeyChunkIndexCollisionExtraRows": 295,
  "maxRowsPerLogicalChunk": 19, "collisionZero": false
},
"contractEquivalence": { "trackAInputEqualsTrackCInput": true, "keyLength": 64 },
"eligibilityScan": {
  "today": "2027-01-01", "disclosuresTotal": 17702, "eligible": 17459, "ineligible": 243,
  "ineligibleBuckets": { "HOLD_EXTREME_VALUE": 149, "HOLD_ANOMALY_DATE": 94 },
  "ineligibleReasonCodes": {
    "HOLD_NOT_ELIGIBLE": 243, "EXTREME_SHARES": 125, "C01_SHARE_CANCELLATION_OVERPARSE": 9,
    "FUTURE_DATE_ANOMALY": 94, "FUTURE_EVENT_DATE": 94,
    "UNSAFE_INTEGER": 15, "AMOUNT_SAFE_INTEGER_OVERFLOW": 15, "EXTREME_AMOUNT": 1
  }
}
```

해석:
1. **적용 시점 실제 충돌 = 0**: 마이그레이션이 기존 행에 `logical_key` 를 채우지 않으므로(전부 NULL), 두 부분 유일 인덱스는 충돌 없이 생성됐다. 향후 새 코드가 채우는 자동 세대(generation 0) 조각은 이 인덱스가 중복 삽입을 막는다(탐침 ⑤ 실증).
2. **백필 가정 시 충돌 = 171그룹 / 295여분행(최대 19행/그룹)**: 기존 조각 2,762행(부모 공시 키 연결 가능 2,226)에 부모 공시의 `logical_key` 를 그대로 채워 넣으면 유일 제약에 걸린다. 마이그레이션 주석 (a)의 "첫 행만 generation=0, 뒤 중복은 generation>0 또는 NULL(이력 보존)" 백필 규칙이 필요한 이유이며, **이번 범위는 백필하지 않는다**.
3. `sent`/`sending` 행과 같은 `logical_key` 로 새로 들어올 `DUPLICATE_EVENT` 후보는 현재 덤프 기준 **0건**.
4. 전 공시 게이트 전수 평가 집계(243행 보류)는 규칙 영향 파악용이며 **소급 격리·발송 차단 조치를 하지 않는다**(자동 경로가 새로 집는 행부터 적용).

## 6. 재현 명령 요약

```bash
# 격리 PG 18.7 (로컬 sysroot) — initdb / start
initdb -D pgdata -U pguser --auth=trust -E UTF8 --locale=C.UTF-8
pg_ctl -D pgdata -o "-p 55491 -k $PWD -h 127.0.0.1 -c listen_addresses=127.0.0.1" start
createdb dart && pg_restore --no-owner --no-privileges --exit-on-error -d dart dart-prod-readonly-20270101.dump
psql -d postgres -c "CREATE DATABASE dart_mig TEMPLATE dart"
psql -d dart_mig -v ON_ERROR_STOP=1 -f 2027-01-01-d03-v856-track-c-idempotency.sql   # 적용 rc 0
psql -d dart_mig -v ON_ERROR_STOP=1 -f rollback.sql                                  # 롤백 rc 0
psql -d dart_mig -v ON_ERROR_STOP=1 -f 2027-01-01-d03-v856-track-c-idempotency.sql   # 재적용 rc 0
DATABASE_URL=postgres://pguser@127.0.0.1:55491/dart_mig node scripts/logical-key-collision-audit.mjs
```
(실제 실행에서는 `libnss_wrapper` 로 `/etc/passwd` 부재 환경의 uid 조회를 대체하고 `LD_LIBRARY_PATH` 로 sysroot 라이브러리를 잡았다.)
