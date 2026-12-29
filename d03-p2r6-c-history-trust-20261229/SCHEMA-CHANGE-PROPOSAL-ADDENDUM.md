# D-03 P2-R6-C — 정정 이력 전용 열 도입 제안 부록 (EXT-R5-14 교정 · 미실행)

- 작성: 2026-12-29 (Asia/Seoul) · D-03 P2-R6-C
- 상태: **제안만** — 이번 작번은 DDL 을 실행하지 않았다(브리프 “DDL 금지”).
- 선행 문서: R5-C `SCHEMA-CHANGE-PROPOSAL.md` (이 부록이 §2 의 `operation text NOT NULL DEFAULT 'EDIT'` 부분을 대체한다).

## 1. v8.36 EXT-R5-14 지적

선행 제안서의 `ADD COLUMN ... operation text NOT NULL DEFAULT 'EDIT'` 는 기존(레거시) 이력 행을 일괄 `EDIT` 로 해석하게 만든다. 과거에는 복원 연산으로 생성된 행이 실제로 존재할 수 있고(어느 시점부터 복원 기능이 있었음), 근거 없이 `EDIT` 로 채우면 과거 업무 이력의 의미가 바뀐다. 이는 추정 스냅샷 자동 복원을 피한 R5-C 의 설계 원칙(추정값을 확정 근거로 승격하지 않는다)과 충돌한다.

## 2. 수정 제안 스키마 (승인 시 별도 작번)

```sql
ALTER TABLE public.dart_disclosure_extraction_corrections
  ADD COLUMN IF NOT EXISTS submitted_draft jsonb,                 -- 제출 초안(현 corrected_extracted 의미)
  ADD COLUMN IF NOT EXISTS after_stored jsonb,                    -- 정정 직후 실제 저장 스냅샷(직접 보존)
  ADD COLUMN IF NOT EXISTS after_stored_source text,              -- 'disclosure' | 'backfill'
  ADD COLUMN IF NOT EXISTS operation text,                        -- NULL 허용 · DEFAULT 없음: 'EDIT' | 'RESTORE' | NULL(미확인)
  ADD COLUMN IF NOT EXISTS restore_of_correction_id integer;      -- 복원이면 대상 이력 id(선행·같은 업무 범위만)
```

- `operation` 에 **NOT NULL·DEFAULT 'EDIT' 를 두지 않는다**.
- CHECK 제약(선택): `operation IS NULL OR operation IN ('EDIT','RESTORE')`, `(operation IS NULL OR (operation='EDIT' AND restore_of_correction_id IS NULL) OR (operation='RESTORE' AND restore_of_correction_id IS NOT NULL))` — 봉투 v2 연산-대상 링크 계약(EXT-R5-11)과 같은 의미.
- `corrected_extracted` 는 과거 호환을 위해 유지하고 신규 기록은 `submitted_draft` 와 같은 초안으로 쓴다. 봉투 v2 는 읽기 호환 기간 후 제거.

## 3. 레거시·이행 원칙

| 기존 자료 | `operation` | `after_stored` | `after_stored_source` | `restore_of_correction_id` |
|---|---|---|---|---|
| 신규 v2 정상 EDIT (씰·링크 통과) | `'EDIT'` | 봉투 `afterStored` | 봉투 `source` | `NULL` |
| 신규 v2 정상 RESTORE (씰·링크 통과) | `'RESTORE'` | 봉투 `afterStored` | 봉투 `source` | 봉투 `restoreOfCorrectionId` |
| 레거시 봉투 없음(연산 미확인) | **`NULL` (미확인)** | **`NULL` 유지** | `NULL` | `NULL` |
| 레거시 깨진/비신뢰 봉투 | `NULL` | `NULL` | `NULL` | `NULL` |
| 레거시 실제 저장 직후 값 | — | **미확인 유지(추정값 일괄 채움 금지)** | — | — |
| 복원 대상 불명 | — | — | — | **임의 참조 생성 금지** |

- 이행 중 전용 열과 봉투를 이중 기록한다. 둘이 함께 존재해 **서로 다른 값**이면 어느 한쪽을 우선 선택하지 않고 불일치 자체를 보존하며 해당 이력의 **복원을 보류**한다(조회는 불일치 표시).
- 봉투 v2 에서 이행할 때도 씰·연산-대상 링크 검증을 통과한 `direct` 행만 열을 채운다. `malformed` 행은 채우지 않는다.
- 읽기 경로: `operation`/`after_stored` 우선 → 없으면 `corrected_extracted` 봉투 v2 해독 → 없으면 레거시(추정 근거 표기·복원 거부).

## 4. 승인·검증 요건

- 운영 DB DDL 이므로 별도 승인·점검 창이 필요하다.
- 적용 시 `tests/fixtures/local-db-schema.sql`·`lib/db/src/schema`·드리즐 스키마·생성 자료를 한 작번으로 동기화하고, EXT-R5-14 대응 시험(레거시 `operation IS NULL`·DEFAULT 미존재·이중 기록 불일치 복원 보류)을 추가한다.
- 이번 R6-C 범위에는 포함하지 않는다.
