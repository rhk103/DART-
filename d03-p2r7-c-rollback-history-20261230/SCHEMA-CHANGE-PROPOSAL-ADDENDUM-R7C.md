# D-03 P2-R7-C 부록 C — 정정 이력 전용 열 제안 보완 (EXT-R6-M02 · **미실행**)

- 작성: 2026-12-30 (Asia/Seoul) · D-03 P2-R7-C
- 상태: **설계 제안만** — 이번 작번은 DDL 을 실행하지 않았다(브리프 “DDL 금지”). 운영 DB 무접촉.
- 선행 문서: R6-C `SCHEMA-CHANGE-PROPOSAL-ADDENDUM.md`(37줄). 이 문서는 그 §2 CHECK·§3 읽기 경로를 보완한다.

## 1. v8.37 EXT-R6-M02 지적(§21.1)

1. 제안된 선택적 CHECK 는 연산 종류와 대상 ID 의 존재 여부 수준이라 **양의 정수·자기 참조 금지·선행 이력·동일 공시·동일 업무 범위**는 별도 보완이 필요하다.
2. 읽기 경로에서 전용 열 우선을 적어 두었으나 **전용 열과 봉투가 불일치하면 보류**한다는 원칙과 순서가 모호하다 — 실제 구현은
   `양쪽 존재 여부 확인 → 양쪽 값 일치성 검증 → 불일치 → 보류 → 일치/한쪽만 → 해당 계약 해석` 순서여야 한다.

## 2. 보완한 선택적 CHECK (승인 시 별도 작번 · DDL 미실행)

```sql
-- (선택) 열 단위 : NULL(미확인) 허용 · DEFAULT 없음 원칙 유지
ALTER TABLE public.dart_disclosure_extraction_corrections
  ADD CONSTRAINT corr_op_domain
    CHECK (operation IS NULL OR operation IN ('EDIT','RESTORE')),
  ADD CONSTRAINT corr_op_restore_link
    CHECK (
      (operation IS NULL AND restore_of_correction_id IS NULL)
      OR (operation = 'EDIT' AND restore_of_correction_id IS NULL)
      OR (operation = 'RESTORE' AND restore_of_correction_id IS NOT NULL
          AND restore_of_correction_id > 0
          AND restore_of_correction_id < id)          -- 자기·미래 참조 금지(선행성)
    ),
  ADD CONSTRAINT corr_source_domain
    CHECK (after_stored_source IS NULL OR after_stored_source IN ('disclosure','backfill')),
  ADD CONSTRAINT corr_after_stored_pair
    CHECK ((after_stored IS NULL) = (after_stored_source IS NULL)),
  ADD CONSTRAINT corr_submitted_draft_object
    CHECK (submitted_draft IS NULL OR jsonb_typeof(submitted_draft) = 'object'),
  ADD CONSTRAINT corr_after_stored_object
    CHECK (after_stored IS NULL OR jsonb_typeof(after_stored) = 'object');
```

- 위 CHECK 로 강제 가능한 것: 연산 도메인, EDIT↔대상 없음, RESTORE↔양의 정수·선행(`< id`), 원천 도메인, 원천·스냅샷 짝, 객체 형상.
- CHECK 로 **강제 불가**(행 읽기/교차 행 계약으로 남음): `restore_of_correction_id` 가 실제 존재하는 **같은 접수번호·같은 원천의 직접 스냅샷 이력**인지, `submitted_draft` 와 `corrected_extracted` 초안의 일치. 이는 R7-C `lib/correction-history-snapshot.ts` 의 행 범위 귀속 계약(부록 A)과 작성 시점 라우트 범위 조회(404)가 담당한다.
- 전용 열과 봉투 v2 의 이중 기록 일치 CHECK(선택, 이행 기간에만 권장):
  ```sql
  -- 예: operation 전용 열이 있으면 봉투 연산과 같아야 한다는 표현식 CHECK(이행 기간 한정)
  -- CHECK (operation IS NULL OR corrected_extracted->>'operation' IS NULL
  --        OR corrected_extracted->>'operation' = operation)
  -- 주의: 봉투 제거(읽기 호환 기간 종료) 후에는 이 CHECK 를 함께 삭제.
  ```

## 3. 읽기 우선순위 — 불일치 보류를 먼저 (EXT-R6-M02 핵심)

```text
[1] 양쪽 값 존재 여부 확인
      전용 열(operation·after_stored·after_stored_source·restore_of_correction_id) ↔ corrected_extracted 봉투 v2
         ↓
[2] 양쪽 값이 모두 있으면 일치성 검증(연산·원천·restoreOf·afterStored·submittedDraft↔초안)
         ↓
[3] 불일치 → 보류: 어느 쪽도 우선 선택하지 않는다. 불일치 자체를 보존·표시하고
              조회는 UNVERIFIED(restorable=false · restoreBlockedReason="ATTRIBUTION_MISMATCH" 계열),
              복원 요청은 409 로 거부한다.
         ↓
[4] 일치 또는 한쪽만 존재 → 존재하는 쪽의 계약으로 해석
      · 전용 열만 있고 봉투 없음 : 봉투 씰(내용 무결성)이 없는 값이므로 DIRECT_SNAPSHOT 으로 승격하지 않는다
        (레거시/미검증 취급, 복원 거부). 전용 열을 직접 스냅샷으로 쓰려면 별도 서명·씰 계약을 먼저 정의해야 한다.
      · 봉투만 있고 전용 열 없음 : 현행 봉투 v2 해독 계약 그대로(R7-C 이전 이력과 동일).
      · 둘 다 없음(전용 열 NULL·봉투 없음) : 레거시 — 추정 근거(NEXT_BEFORE_INFERRED/CURRENT_INFERRED)·복원 거부.
         ↓
[5] 그 위에 행 범위 귀속(부록 A): 행 신원(id·receiptNo)·범위 접수번호·expectedDisclosureId·RESTORE 대상 귀속.
```

- 권장 구현 순서: 전용 열 이행 시 `decodeCorrectionHistoryRecord` 앞단에 위 [1]~[4] 를 판정하는 순수 함수를 두고, [5] 귀속 계약은 그 결과가 `direct` 인 경우에만 적용한다.
- 이번 R7-C 는 DDL 미실행으로 [1]~[4] 의 전용 열 분기는 구현하지 않았다(열이 없음). [5] 귀속 계약만 구현·시험했다.
