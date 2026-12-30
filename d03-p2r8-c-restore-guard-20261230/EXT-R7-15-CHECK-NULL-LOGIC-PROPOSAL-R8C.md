# D-03 P2-R8-C 부록 — 선택적 CHECK 의 SQL NULL 삼값 논리 보완 (EXT-R7-15, v8.38 §13)

- 작성: 2026-12-30 (Asia/Seoul) · D-03 P2-R8-C
- 상태: **설계 제안 + 격리 실측만**. 제품·운영 DB DDL 은 실행하지 않았다(브리프 “DDL/운영 스키마 변경 금지”).
- 선행 문서: R7-C `SCHEMA-CHANGE-PROPOSAL-ADDENDUM-R7C.md` §2.

## 1. 감사 지적 확정

R7-C 제안 CHECK 는 다음 구조였다.

```sql
CHECK (
  (operation IS NULL AND restore_of_correction_id IS NULL)
  OR (operation = 'EDIT' AND restore_of_correction_id IS NULL)
  OR (operation = 'RESTORE' AND restore_of_correction_id IS NOT NULL
      AND restore_of_correction_id > 0
      AND restore_of_correction_id < id)
)
```

PostgreSQL CHECK 는 식이 **FALSE 일 때만** 거부하고 `NULL`(UNKNOWN)은 통과시킨다.
`operation IS NULL` + `restore_of_correction_id = 7` 조합은

| 분기 | 결과 |
|---|---|
| NULL 연산 + 대상 없음 | FALSE |
| EDIT + 대상 없음 | FALSE |
| RESTORE + 유효 선행 대상 | UNKNOWN |
| 전체 OR | **UNKNOWN → 행 허용** |

즉 "연산 미확인인데 복원 대상만 있는" 모순 행이 들어갈 수 있다.

## 2. R8-C 실측 (PostgreSQL 18.7, 격리 55457)

스크립트: `scripts/r8c_check_truth.py` · 결과: `results/ext-r7-15-check-truth.json`
서버: `PostgreSQL 18.7 (Debian 18.7-1.pgdg13+5) x86_64-pc-linux-gnu`
임시 시험 테이블(`public.scratch_*`, 측정 후 삭제 · 잔여 0)에 두 제약을 각각 걸고 10행 진리표를 실제 INSERT 로 측정했다.

| operation | restore ID | 기대 | R7-C 제안 CHECK | v8.38 권고안 `(...) IS TRUE` |
|---|---|---:|---|---|
| NULL | NULL | 레거시 허용 | 허용 ✅ | 허용 ✅ |
| **NULL** | **7** | **거부** | **허용 ❌ (결함 재현)** | **거부 ✅** |
| EDIT | NULL | 허용 | 허용 ✅ | 허용 ✅ |
| EDIT | 7 | 거부 | 거부 ✅ | 거부 ✅ |
| RESTORE | NULL | 거부 | 거부 ✅ | 거부 ✅ |
| RESTORE | 0 | 거부 | 거부 ✅ | 거부 ✅ |
| RESTORE | 자기 ID(100) | 거부 | 거부 ✅ | 거부 ✅ |
| RESTORE | 미래 ID(200) | 거부 | 거부 ✅ | 거부 ✅ |
| RESTORE | 유효 선행 ID(97) | 허용 | 허용 ✅ | 허용 ✅ |
| PATCH | 7 | 거부 | 거부 ✅ | 거부 ✅ |

- R7-C 제안: **9/10 일치 · `NULL/7` 1건 허용(결함 재현)**
- v8.38 권고안: **10/10 일치**

## 3. 채택 제안 (승인 시 별도 작번 · DDL 미실행)

```sql
ALTER TABLE public.dart_disclosure_extraction_corrections
  ADD CONSTRAINT corr_op_restore_link
    CHECK (
      (
        (operation IS NULL AND restore_of_correction_id IS NULL)
        OR (operation IS NOT DISTINCT FROM 'EDIT' AND restore_of_correction_id IS NULL)
        OR (operation IS NOT DISTINCT FROM 'RESTORE' AND restore_of_correction_id IS NOT NULL
            AND restore_of_correction_id > 0
            AND restore_of_correction_id < id)
      ) IS TRUE
    );
```

- `IS NOT DISTINCT FROM` 는 NULL-safe 동등 비교, `(...) IS TRUE` 는 UNKNOWN 을 거부로 바꾼다.
- 실측에 쓴 형태는 감사 권고안(`operation = 'EDIT'`)이었고 10/10 통과했다. 위 제안은 같은 의미를 NULL-safe 로 적은 등가형이며, 채택 시 동일 진리표 재측정을 함께 수행할 것.
- CHECK 로 강제할 수 없는 항목(같은 접수번호·같은 원천·직접 스냅샷 여부, 초안 일치)은 계속 `lib/correction-history-snapshot.ts` 귀속 계약과 쓰기 경로 검증이 담당한다(R8-C HT-01~22).

## 4. 경계

- 이 문서는 DDL 승인 요청이 아니라 **감사 지적에 대한 설계 응답**이다. 운영 DB·제품 저장소에는 어떤 스키마 변경도 적용하지 않았다.
- 실측은 격리 시험 DB 의 임시 테이블에서만 했고, 측정 후 `scratch_*` 테이블 잔여 0 을 확인했다.
