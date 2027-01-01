# D-03 P2-R7-C 부록 A — 이력 봉투 ↔ 공시·이력 행 귀속 계약 (EXT-R6-12, HT-01~08)

- 작성: 2026-12-30 (Asia/Seoul) · D-03 P2-R7-C
- 적용 모듈: `artifacts/api-server/src/lib/correction-history-snapshot.ts` (순수 함수)
- 시험: `artifacts/api-server/test/d03-r7c-history-attribution.test.mjs` (HT-01~08, 8 test) · `scripts/r7c_ht_probe.mjs` (교정 전/후 프로브)
- 파일 경계: R7-C 는 `lib/correction-history-snapshot.ts`·`scripts/rollback_guard.mjs`·관련 시험/부록만 수정한다. **라우트(`routes/admin/*`)는 R7-B 영역이라 무수정**이며, 그 결과 이 계약이 요구하는 선택적 범위 사실(`expectedReceiptNo`·`expectedDisclosureId`·`scopeComplete`·`scopeRows`)은 호출부가 제공할 때 수행된다(§5 한계 참조).

## 1. 감사 지적 (v8.37 §16.3)

> 봉투의 무결성 씰은 "봉투 내용이 변조되지 않았다"만 말한다. 그 봉투가 **실제 이 공시·이 이력 행**의 것이라는 귀속(attribution)은 별도 계약이 필요하다.

자료 관계:

```text
공시 (receipt_no / disclosure_id)
  └── 원천 (disclosure | backfill)
       └── 정정 이력 행 (id, receipt_no, disclosure_id)
            └── 실제 저장 직후 스냅샷 (봉투 afterStored)
                 └── 복원 대상의 원래 업무 신원 (RESTORE: restoreOfCorrectionId)
```

## 2. 귀속 계약 (R7-C 구현)

### 2.1 행 신원(row identity)

- 행 신원 = `id`(양의 안전 정수) + `receiptNo`(비어 있지 않은 접수번호). `disclosureId` 가 있으면 함께 쓴다.
- 신원이 없으면 귀속은 **검증 불가**로 표기한다: `attributionStatus="unverified"`, `attributionIssue="ROW_IDENTITY_ABSENT"`.

### 2.2 범위 귀속(scope attribution)

- 한 번의 조회 범위(rows)는 하나의 접수번호를 공유해야 한다.
  - `context.expectedReceiptNo` 가 있으면 그 값이 기준.
  - 없으면 범위의 최빈 접수번호가 기준(동률이면 판정 보류 — 불일치 단정 안 함).
  - 기준과 다른 접수번호의 행 → `RECEIPT_SCOPE_MISMATCH`.
- `context.expectedDisclosureId` 가 있고 행의 `disclosureId` 가 있으면 다를 때 `DISCLOSURE_SCOPE_MISMATCH`.

### 2.3 RESTORE 연산 봉투의 대상 귀속

RESTORE 봉투(`operation="RESTORE"`, `restoreOfCorrectionId=T`)에 대해:

| 조건 | 판정 | 코드 |
|---|---|---|
| T 가 같은 범위(rowsById)에 없음 + `scopeComplete:true` | unverified | `RESTORE_TARGET_MISSING` (HT-04) |
| T 가 같은 범위에 없음 + 완전성 미보증 | partial | `RESTORE_TARGET_OUT_OF_VIEW` (기존 표시 계약 유지) |
| T 의 접수번호·공시가 행과 다름 | unverified | `RESTORE_TARGET_FOREIGN_SCOPE` (HT-05) |
| T 가 직접 스냅샷 봉투가 아님(레거시/깨짐) | unverified | `RESTORE_TARGET_UNVERIFIED` |
| T 의 원천(source)이 RESTORE 원천과 다름 | unverified | `RESTORE_SOURCE_ATTRIBUTION_MISMATCH` (HT-06) |
| 모두 일치 | verified | — |

### 2.4 결과 반영

- 조회 `describeExtractionCorrectionHistory`:
  - `attributionStatus`/`attributionIssue` 필드 추가(기존 필드·의미 불변).
  - `unverified` → `afterStored=null`, `afterStoredBasis="UNVERIFIED"`, `snapshotSource=null`, `restorationOperation=null`, `restoreOfCorrectionId=null`, `restorable=false`, `restoreBlockedReason="ATTRIBUTION_MISMATCH"`.
  - `partial` → 기존 `DIRECT_SNAPSHOT`·`restorable` 판단 유지 + `attributionStatus="partial"`·`attributionIssue="RESTORE_TARGET_OUT_OF_VIEW"` 로 표기.
  - 레거시·비신뢰 행 → `attributionStatus="not_applicable"`.
- 복원 판정 `resolveCorrectionRestoreTarget`:
  - 귀속 실패(`RECEIPT_SCOPE_MISMATCH`·`DISCLOSURE_SCOPE_MISMATCH`·`RESTORE_TARGET_MISSING`·`RESTORE_TARGET_FOREIGN_SCOPE`·`RESTORE_TARGET_UNVERIFIED`·`RESTORE_SOURCE_ATTRIBUTION_MISMATCH`) → `kind="unverified"`, `issue=<코드>`, `attributionIssue=<코드>` (기존 라우트가 409 `RESTORE_SNAPSHOT_UNVERIFIED` 로 응답; 라우트 무수정).
  - 행 신원이 없는 호출(기존 H-13 단위 호출 호환): `kind="direct"`(내용·씰 판정)은 유지하되 `attributionStatus="unverified"`·`attributionIssue="ROW_IDENTITY_ABSENT"` 를 **반드시** 반환한다 — 호출부는 이 플래그로 귀속 미검증을 판별해야 한다.

## 3. HT-01~08 대응 (실측)

| ID | 시나리오 | 교정 전(R6-G) 관측 | 교정 후(R7-C) |
|---|---|---|---|
| HT-01 | 동일 공시·동일 원천 정상 직접 스냅샷 | DIRECT_SNAPSHOT·restorable=true (귀속 개념 없음) | `verified`·DIRECT_SNAPSHOT·restorable=true·복원 direct |
| HT-02 | 동일 공시·다른 원천 | restorable=false·SOURCE_MISMATCH | `verified` + restorable=false·SOURCE_MISMATCH (유지) |
| HT-03 | 다른 공시의 이력과 데이터가 잘못 연결 | **restorable=true 로 통과** | `RECEIPT_SCOPE_MISMATCH`/`DISCLOSURE_SCOPE_MISMATCH` → unverified·afterStored=null·ATTRIBUTION_MISMATCH·복원 unverified |
| HT-04 | 선행 ID지만 실제 대상 이력 부재(scopeComplete) | **restorable=true·복원 direct 로 통과** | `RESTORE_TARGET_MISSING` → unverified·복원 unverified |
| HT-05 | 선행 ID지만 다른 공시의 이력 참조 | **restorable=true·복원 direct 로 통과** | `RESTORE_TARGET_FOREIGN_SCOPE` → unverified·복원 unverified |
| HT-06 | 이전 저장 이력과 실제 복원 결과의 출처 불일치 | **restorable=true·복원 direct 로 통과** | `RESTORE_SOURCE_ATTRIBUTION_MISMATCH` → unverified·복원 unverified (대상이 레거시면 `RESTORE_TARGET_UNVERIFIED`) |
| HT-07 | 이력 ID를 전달하지 않는 호출부 | describe 무신원 행도 **restorable=true** | describe 는 fail-closed(`ROW_IDENTITY_ABSENT`·restorable=false); resolve 는 direct + `attributionStatus="unverified"` 플래그; decode 는 내용·씰만 |
| HT-08 | 레거시·신규 혼재 조회 | 분류는 정상, 귀속 필드 없음 | 신규 verified(DIRECT_SNAPSHOT·RESTORE 대상 일치), 레거시 not_applicable(추정 근거·restorable=false) |

- 교정 전 프로브: `results/ht-pre/r7c-ht-pre.json` — **0/8** (새 계약 필드 부재 + HT-03~07 의 과허용 restorable=true/ direct 결정이 그대로 재현됨).
- 교정 후 프로브: `results/ht-post/r7c-ht-post.json` — **8/8 PASS**.
- 단위 시험 `d03-r7c-history-attribution.test.mjs`: 교정 전 dist 로 **0/8**(`logs/test-r7c-ht-prefix.log`), 교정 후 **8/8**(`logs/test-r7c-ht-unit-final.log`).
- 기존 단위 시험 R5-C 11 + R6-C 14 = **25/25 PASS** (수정 없음), H-01~14 **14/14·113/113**, R6C-01~04 **4/4·34/34**.

## 4. 변이 검출 (MUT-R7C-07~14)

| 변이 | 무력화한 검사 | 검출 |
|---|---|---:|
| MUT-R7C-07 | 범위 접수번호 불일치 | HT-03·HT-05 KILLED |
| MUT-R7C-08 | scopeComplete 대상 부재 | HT-04 KILLED |
| MUT-R7C-09 | RESTORE 대상 외부 접수번호 | HT-05 KILLED |
| MUT-R7C-10 | RESTORE 대상 원천 불일치 | HT-06 KILLED |
| MUT-R7C-11 | 기대 공시 id 불일치 | HT-03 KILLED |
| MUT-R7C-12 | 행 id 부재 → verified 통과 | HT-07 KILLED |
| MUT-R7C-13 | describe 귀속 실패 격리 제거 | HT-03~07 KILLED |
| MUT-R7C-14 | RESTORE 대상 직접 스냅샷 검사 | HT-06 KILLED |

## 5. 한계와 후속 권고 (정직 공개)

1. **라우트 호출부 무수정(파일 경계)** — 현재 운영 라우트(`reports.ts`·`power-map.ts`)는 `describeExtractionCorrectionHistory(rows, { expectedSource })` 만 넘긴다. rows 에는 `id`·`receiptNo` 가 있어 행 신원과 **범위 내 접수번호 균일성** 검사는 상시 동작하지만,
   - `expectedReceiptNo`(보고서의 접수번호) · `expectedDisclosureId` · `scopeComplete` · `scopeRows` 는 라우트가 넘기지 않으므로 수행되지 않는다.
   - 따라서 운영 조회에서 RESTORE 대상이 최근 목록(limit 50) 밖이면 `partial`(`RESTORE_TARGET_OUT_OF_VIEW`)로 표기되며 기존 계약(restorable)을 유지한다. 대상 존재·소속은 **쓰기 경로의 범위 한정 조회**(보고서: `WHERE id AND disclosure_id=row.id`; power-map: `WHERE id AND receipt_no=접수번호`, 없으면 404 `RESTORE_CORRECTION_NOT_FOUND`, H-12 실측)와 선행성 검사가 작성 시점에 강제한다.
   - 후속 라우트 작번 권고: `describe(rows, { expectedSource, expectedReceiptNo: report.receiptNo, expectedDisclosureId: report.id, scopeComplete: rows.length < 50 })`, `resolve(targetRow, { expectedSource, expectedReceiptNo, expectedDisclosureId, scopeComplete, scopeRows: ... })` 로 범위 사실을 넘기면 된다(함수 시그니처는 이미 수용).
2. 이 계약은 인증(HMAC/서명)이 아니다. 운영자 권한의 악의적 위조 방어는 별도 통제다(무결성 씰과 같은 한계).
3. UI 복원 안내 문구(R6-C §1.3 권고: “선택한 정정 이력의 대상 공시 저장값을 복원합니다. 연결된 사본에 독립적으로 추가된 정보는 유지될 수 있습니다.”)는 `artifacts/dart-admin/src/pages/reports/detail.tsx` 소관으로 R7-C 파일 경계 밖이라 코드 수정하지 않았다(권고 유지).
