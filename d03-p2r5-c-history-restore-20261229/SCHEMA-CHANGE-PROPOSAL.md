# D-03 P2-R5-C — 정정 이력 스냅샷 전용 열 도입 제안 (분리 제안서 · 미실행)

- 작성: 2026-12-29 (Asia/Seoul), D-03 P2-R5 트랙 C
- 상태: **제안만** — 이번 작번은 브리프에 따라 DB 스키마 DDL을 변경하지 않았다. 아래는 별도 승인 사항이다.
- 근거: `downloads/d03-v835-audit-reply-20261229.txt` §16.4(중장기 — 별도 스키마 변경 검토), §17.4, §30.3.

## 1. 왜 제안하나

현재 `dart_disclosure_extraction_corrections` 표의 열은 다음뿐이다.

```text
id, disclosure_id, receipt_no, previous_extracted jsonb, corrected_extracted jsonb, reason text, created_at timestamptz
```

정정 **직후의 실제 저장값**을 담을 열이 없어, R4-G까지는 "다음 정정 행의 previous_extracted" 또는 "현재 저장값"을
실제 스냅샷으로 추정해 쓰다가 v8.35 §16의 BLOCKER(EXT-R4-10)를 낳았다.

R5-C는 DDL 없이 기존 `corrected_extracted` jsonb 안에 **버전 봉투(v2)** 를 기록해 직접 스냅샷을 보존한다.

```json
{
  "__d03CorrectionHistory": 2,
  "submittedDraft": { "...": "관리자가 제출한 표시 기반 초안" },
  "afterStored":    { "...": "같은 트랜잭션에서 저장 직후 다시 읽은 실제 저장 행의 extracted" },
  "source": "disclosure | backfill",
  "operation": "EDIT | RESTORE",
  "restoreOfCorrectionId": 12
}
```

봉투 없는 기존 행은 레거시로만 해석하며(추정 근거 표기·복원 거부) 절대 추정값으로 메우지 않는다.
이 방식은 DDL·운영 DB 접촉 없이 EXT-R4-10~12를 모두 해소하지만, 장기적으로는 아래 전용 열이 더 투명하다.

## 2. 제안 스키마 (승인 시 별도 작번)

```sql
ALTER TABLE public.dart_disclosure_extraction_corrections
  ADD COLUMN IF NOT EXISTS submitted_draft jsonb,            -- 제출 초안(현 corrected_extracted 의미)
  ADD COLUMN IF NOT EXISTS after_stored jsonb,               -- 정정 직후 실제 저장 스냅샷(직접 보존)
  ADD COLUMN IF NOT EXISTS after_stored_source text,         -- 'disclosure' | 'backfill'
  ADD COLUMN IF NOT EXISTS operation text NOT NULL DEFAULT 'EDIT',   -- 'EDIT' | 'RESTORE'
  ADD COLUMN IF NOT EXISTS restore_of_correction_id integer; -- 복원이면 대상 이력 id
```

- `corrected_extracted` 는 과거 호환을 위해 유지하되 신규 기록은 `submitted_draft` 와 같은 값(초안)으로 쓰고,
  봉투는 읽기 호환 후 제거(deprecate)한다.
- 복원 판정은 봉투 해독 대신 `after_stored IS NOT NULL` + `after_stored_source` 일치로 한다.
- **기존(레거시) 행의 `after_stored` 는 NULL 로 남긴다** — 과거 실제 저장값이 보존되지 않았으므로 추정값으로
  일괄 채우지 않는다(§16.4 "기존 이력에서 과거 실제 저장값이 보존되지 않았다면 추정값을 확정 스냅샷으로 일괄
  채워서는 안 됩니다"). 레거시 행은 계속 복원 거부·추정 근거 표기.
- 이행 기간: 읽기 경로는 `after_stored` 우선, 없으면 `corrected_extracted` 봉투(v2) 해독, 없으면 레거시.
  쓰기 경로는 두 곳에 동시 기록(봉투 + 전용 열). 안정화 후 봉투 해독 제거.

## 3. 현재 구현과의 대응

| 요구(§16.4 중장기) | R5-C 무DDL 구현 | 제안 DDL 도입 후 |
|---|---|---|
| afterStored 실제 저장 경계 결과 | `corrected_extracted.afterStored` (저장 직후 재조회) | `after_stored` |
| 제출 초안 분리 | `corrected_extracted.submittedDraft` (API `submittedDraft`) | `submitted_draft` |
| 원천 구분(정본/backfill) | `corrected_extracted.source` | `after_stored_source` |
| 복원 연산·대상 추적 | `corrected_extracted.operation/restoreOfCorrectionId` | `operation`·`restore_of_correction_id` |
| 레거시 추정 근거 | 봉투 없음 → `NEXT_BEFORE_INFERRED`/`CURRENT_INFERRED`, 복원 409 | 동일(열 NULL) |

## 4. 승인·검증 요건 (제안)

- DDL 적용은 운영 DB 변경이므로 별도 승인·점검 창이 필요하다.
- 적용 시 `tests/fixtures/local-db-schema.sql`·`lib/db/src/schema`·드리즐 스키마·생성 자료 동기화를 한 작번으로 묶는다.
- 이번 R5-C 범위에는 포함하지 않는다(브리프 "DB 스키마 변경 금지").
