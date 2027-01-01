# 🗂️ D-03 P2-R6-C — 정정 이력 봉투 신뢰 · 롤백 호환성 최종 보고서

- 작성: 2026-12-29 (Asia/Seoul) · D-03 P2-R6-C
- 기준선: 제품 HEAD `2d06f5234018261301610ca72474a69fda299223` + `cumulative-r5-from-head.patch` (`9dd8e96f9036fa3979b02489882457c6bfa530fc3e8685967ee6b8f17c011158`, 91파일) = R5-G
- 작업 장소: 격리 트리 `/workspace/.tmp/d03_r6c/dart` (git tag `r5g` → `r6c`), 전용 격리 **PostgreSQL 18.7** `127.0.0.1:55451` (db/role `r6c_test`)
- 근거 원문: `downloads/d03-v836-audit-reply-20261229.txt` §10.4~§11.2, §21 우선순위 3 (`EXT-R5-11~14`)
- 산출 패치: **`r6c-from-r5g.patch`** — **2파일**, 659+ / 33- (`lib/correction-history-snapshot.ts` 302+/33-, 신규 시험 `d03-r6c-history-trust.test.mjs` 357+), SHA-256 **`58ed5426cacbfcc2f4e64aed2a9d39bd2374a09065ce6aba3db035e2a02073ea`** (794줄)
- 파일 경계: 제품 저장소 쓰기 0, `parse/*`(R6-A)·`routes/admin/shared.ts`(R6-B) 무접촉. 변경 파일은 `artifacts/api-server/src/lib/correction-history-snapshot.ts` 와 전용 단위 시험 1개뿐이다. 라우트·화면·build.mjs 변경 없음.

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| **EXT-R5-11** 연산(EDIT/RESTORE)↔복원 대상 ID 일관성 | `validCorrectionHistoryOperationLink()` 신설. `EDIT ⇔ restoreOfCorrectionId === null`, `RESTORE ⇔ 양의 안전 정수`, 행 id 가 알려지면 대상은 반드시 선행(`restoreOf < row.id`). 인코딩(`encodeCorrectionHistoryEnvelope`)도 모순 쌍을 거부(throw). 디코더는 모순 봉투를 `malformed`(`OPERATION_TARGET_LINK_MISMATCH` / `RESTORE_TARGET_NOT_PRECEDING`)로 격리 → 목록 `UNVERIFIED·afterStored=null·restorable=false·UNVERIFIED_BASIS`, 복원은 기존 라우트 경로로 **409 `RESTORE_SNAPSHOT_UNVERIFIED`** |
| **EXT-R5-12** 레거시 봉투 형상 충돌·비신뢰 봉투 격리 | 봉투 v2 에 **무결성 씰 `integrity`**(정규화 JSON SHA-256, `sha256:<64hex>`) 추가. 허용 키는 정확히 7개, 필수 코어 키 확인, 씰 일치만 `DIRECT_SNAPSHOT`. 예약 키 `__d03CorrectionHistory` 가 있으면 **버전 값과 무관하게 봉투 네임스페이스로만 해석**(레거시 초안으로 되돌려 읽지 않음). 씰 없음·불일치·허용 외 키·형상 오류는 모두 `malformed`(코드별 issue) → 격리·복원 거부. **도달 가능성 실측**: 구 R4-G API 가 예약 키 포함 자유 형식 초안을 HTTP 200 으로 그대로 저장함을 확인했고, 구 R5-C 디코더는 그 모양을 `direct` 로 인정했으나 R6-C 디코더는 `ENVELOPE_INTEGRITY_MISSING` 으로 격리 |
| **EXT-R5-13** 저장 원천 신뢰 조건·동반 사본 독립 보강 보존 | 씰로 보호된 `source` 만 신뢰하고 조회·복원 기대 원천과 다르면 `SOURCE_MISMATCH`(조회 restorable=false, 복원 409). `afterStored` 는 대상 원천 저장 스냅샷만 담고(정본→세력지도, 보강→정본 양방향 실측) 사본 전용 독립 보강 필드는 복원 병합에서 보존됨을 실 PG·실 HTTP 로 확인(`R6C-03`·`R6C-04`). 소스 변조 봉투는 씰 불일치로 `UNVERIFIED`(원천 신뢰 조건이 봉투 내부 자기신고가 아님) |
| **EXT-R5-14** 스키마 제안의 레거시 연산 기본값 | 별도 제안 부록 `SCHEMA-CHANGE-PROPOSAL-ADDENDUM.md`: `operation` **nullable, DEFAULT 없음**. v2 정상 EDIT/RESTORE 만 확정, 레거시는 `UNKNOWN`/NULL, 레거시 `after_stored` NULL 유지, 이중 기록 불일치는 한쪽 우선 선택 없이 불일치 보존·복원 보류. 운영 DDL 미실행 |
| **롤백 호환성 실측** | **위험 확인됨**. 무DDL 봉투 v2 행이 저장된 DB 에서 구 코드를 실측: **HEAD `2d06f523`** 은 GET 이력에서 `correctedExtracted`=봉투 객체(7키)를 그대로 돌려주고, 구 관리자 UI 복구 경로 그대로 POST 하면 **200 응답 후 `dart_disclosures.extracted`(및 세력지도 사본)가 봉투 객체로 덮여 오염**됨(이력 2→3). **R4-G** 는 `submittedDraft`·`correctedExtracted` 가 봉투 객체로 오인되고 `afterStoredBasis` 가 추정값(`next-before-stored`/`current-stored`)으로 돌아가며, 이력#1 복원이 **직후 실제값 S1 100억이 아니라 추정값 150억**을 저장함(EXT-R4-10 회귀). 상세는 `ROLLBACK-COMPATIBILITY-REPORT.md` |
| **롤백 안전 가드 구현** | 제품 모듈에 `classifyCorrectionHistoryRowForRollback()`·`summarizeCorrectionHistoryRollback()` 추가(레거시=유지, 정상 direct 봉투=`downgrade_to_draft`, 비신뢰 봉투=`block_untrusted`). 운영 CLI `scripts/rollback_guard.mjs` — `check`(rc 2 차단) / `downgrade --backup`(비신뢰 있으면 기본 rc 3 차단, `--allow-untrusted` 시 `submittedDraft` 대체, 원 봉투 아카이브+sha256) / `restore-backup`(왕복 복원). 실 PG 실측 22/22 PASS |
| **기존 H-01~14** | **14/14 PASS · 113/113 단언** (실 PG18.7 55451 · 실 `dist/app.mjs` HTTP 141콜 · egress 0) — 기존 시험 수정 없이 그대로 통과(봉투 `integrity` 추가와 무관하게 `__d03CorrectionHistory:2`·필드 의미 유지) |
| **R5-C 단위 11/11** | **11/11 PASS** (`d03-r5c-history-restore.test.mjs`, 수정 없음) |
| **R6-C 신규 단위 14/14** | **14/14 PASS** (`d03-r6c-history-trust.test.mjs`) |
| **EXT-R5-11~13 HTTP/DB 실측** | `R6C-01~04` **4/4 PASS · 34/34 단언** (실 PG18.7 55451 · 실 `dist/app.mjs`, HTTP 39콜) |
| **EXT-R5-12 도달 가능성 실측** | `r6c_legacy_reach_verify.mjs` **5/5 PASS** (구 R4-G 실 HTTP 200 저장 · 구 R5-C 디코더 direct · R6-C 격리 · 복원 409 무변경) |
| **롤백 실측+가드** | `r6c_rollback_verify.mjs` **22/22 PASS** (HEAD/R4-G 실 dist·실 PG · 가드 check/downgrade/restore-backup 왕복) |
| **신규 변이** | **`MUT-R6C-01~12` 12/12 KILLED** · 전건 원복(`restoredShaMatches` true) · 원복 후 소스 sha 동일 · 최종 단위 **25/25 PASS** |
| **정적 검사** | 루트 `tsc --build` rc 0(0B) · api-server `tsc -p tsconfig.json --noEmit` rc 0(0B) · api build rc 0 |
| **경계·정리** | `/workspace/dart` HEAD `2d06f523`·status 무변경 · PG18.7 정지 · **55451 FREE** · `/workspace/.tmp/d03_r6c` 삭제(완료 후) · 외부 통신 0(IAAS·GitHub·운영 DB·CI·배포 접촉 없음) |

---

## 1. 교정 설계 (`lib/correction-history-snapshot.ts`)

### 1.1 봉투 v2 형식 (기존 jsonb 열 형식 버전 — DDL 0)

```json
{
  "__d03CorrectionHistory": 2,
  "submittedDraft": { "관리자 제출 표시 기반 초안" },
  "afterStored":    { "같은 트랜잭션 저장 직후 재조회한 대상 원천 저장 extracted" },
  "source": "disclosure | backfill",
  "operation": "EDIT | RESTORE",
  "restoreOfCorrectionId": null,
  "integrity": "sha256:<64hex>"
}
```

- `integrity` 는 코어 6필드(마커·초안·직후값·원천·연산·복원대상)를 도메인 문자열과 함께 **키 정렬 정규화 JSON** 으로 직렬화한 SHA-256 (`node:crypto`). jsonb 왕복·JS 키 순서 차이에 불변.
- 허용 키는 정확히 위 7개. 추가 키·필수 키 누락·버전 불일치·비객체 필드는 즉시 `malformed`.
- 이 씰은 **출처 구분·변조 탐지용 비밀키 없는 무결성 해시**다. 저장 프로그램이 생성한 봉투와 과거 자유 형식 초안의 우연한 형상 충돌을 배제하지만, 운영자 권한의 악의적 위조를 막는 인증 코드는 아니다(롤백 보호는 §4 가드가 담당). 이 한계는 모듈 주석·보고서에 공개한다.

### 1.2 디코더 판정 순서(`decodeCorrectionHistoryRecord`)

1. 예약 키 `__d03CorrectionHistory` 없음 → `legacy`(기존 그대로: `submittedDraft = raw`, `afterStored=null`).
2. 예약 키 있음 → 봉투 네임스페이스로만 해석(레거시로 되돌리지 않음):
   - 버전 !== 2 → `UNSUPPORTED_ENVELOPE_VERSION`
   - 허용 외 키 존재 → `UNEXPECTED_ENVELOPE_KEY`
   - 필수 키(마커·submittedDraft·afterStored·source·operation) 누락 또는 형상 오류 → `INVALID_ENVELOPE_SHAPE`
   - **연산-대상 링크 모순** → `OPERATION_TARGET_LINK_MISMATCH` (EXT-R5-11)
   - 행 id 가 주어졌고 `RESTORE` 대상이 자기 자신·미래 행(`restoreOf >= row.id`) → `RESTORE_TARGET_NOT_PRECEDING` (EXT-R5-11)
   - `integrity` 비어 있음 → `ENVELOPE_INTEGRITY_MISSING` (EXT-R5-12)
   - 씰 불일치 → `ENVELOPE_INTEGRITY_MISMATCH` (EXT-R5-12)
   - 전부 통과 → `direct`(`DIRECT_SNAPSHOT`)

- `malformed` 는 `afterStored=null·source=null·operation=null·restoreOfCorrectionId=null` 로 격리되어 `describeExtractionCorrectionHistory` 에서 `afterStoredBasis="UNVERIFIED"`, `restorable=false`, `restoreBlockedReason="UNVERIFIED_BASIS"`; `resolveCorrectionRestoreTarget` 는 `{kind:"unverified", basis:"UNVERIFIED"}` → 기존 라우트가 409 `RESTORE_SNAPSHOT_UNVERIFIED` 로 응답한다(라우트 무변경).
- 행 id 전달: 라우트가 이미 `id` 를 포함한 행을 넘기므로 `decode(row)`·`resolve(restoreTargetRow)` 에서 자동 적용된다. `describe` 도 행 id 를 그대로 전달한다.
- 행 id 가 없는 단위 호출은 형상·링크만 검증한다(기존 R5-C 단위 시험 `H-13/판정` 호출 호환).

### 1.3 저장 원천 신뢰 조건·사본 독립 보강(EXT-R5-13)

- `source` 는 씰 대상이므로 봉투 내부 자기신고를 변조하면 `ENVELOPE_INTEGRITY_MISMATCH` 로 격리된다.
- 조회: `expectedSource` 와 다르면 `restorable=false`·`restoreBlockedReason="SOURCE_MISMATCH"`; 원천 무관 조회(`expectedSource=null`, power-map 선택 쿼리 없음)는 표시상 restorable=true 이되 `snapshotSource` 로 원천을 그대로 노출.
- 복원: `resolveCorrectionRestoreTarget` 이 `source_mismatch` 반환 → 409 `RESTORE_SOURCE_MISMATCH`.
- `afterStored` 는 대상 원천 저장 행의 스냅샷 그 자체(정본 스냅샷에 사본 전용 필드 없음, 보강 스냅샷에 정본 전용 필드 없음)이며, 동반 사본의 독립 보강 데이터는 복원 병합(`prepareCorrection` 의 `siblingBaseline`+사본 병합)에서 보존됨을 정본→보강·보강→정본 양방향으로 실측했다(`R6C-03`·`R6C-04`).
- 참고(파일 경계 밖, 문구 권고): EXT-R5-13 이 제안한 복원 안내 문구는 `artifacts/dart-admin/src/pages/reports/detail.tsx` 에 반영 대상이나 이번 작번 파일 경계가 `lib/correction-history-snapshot.ts` 전용이어서 **코드 수정하지 않았다**. 권고 문구: “선택한 원천의 정정 직후 저장값을 복원합니다. 연결 사본은 현재 정정 병합 규칙에 따라 갱신되며, 사본 고유 정보는 유지될 수 있습니다.” 후속 UI 작번에서 반영 권고.

### 1.4 롤백 안전 판정 API (제품 모듈 내)

- `classifyCorrectionHistoryRowForRollback({id, correctedExtracted})`
  - 봉투 키 없음 → `keep_legacy` (이전 코드가 그대로 초안으로 읽어도 안전)
  - 정상 direct 봉투 → `downgrade_to_draft` (`draft=submittedDraft`, 원 봉투·연산·원천 반환)
  - 비신뢰·깨진 봉투 → `block_untrusted` (`issue`, `fallbackDraft=submittedDraft 객체 또는 null`)
- `summarizeCorrectionHistoryRollback(records)` → `{total, legacyRows, directEnvelopeRows, untrustedEnvelopeRows, envelopeRows, blockedRowIds, rollbackSafeWithoutDowngrade, rollbackSafeAfterDowngrade}`
  - `rollbackSafeWithoutDowngrade` 는 봉투 0행일 때만 true
  - `rollbackSafeAfterDowngrade` 는 비신뢰 봉투 0일 때만 true

---

## 2. 검증 결과

### 2.1 H-01~14 (기존 시험, 수정 없음) — 14/14 · 113/113

- 명령: `python3 scripts/r6c_iso_runner.py script --tag h-post --file r5c_h_verify.mjs --timeout 220`
- 결과 `results/h-post/r5c-h.json`: `total 14, pass 14, fail 0, checks 113, checksPass 113`, HTTP 141콜, egress 0, PG stop rc 0, portFree true.

### 2.2 단위 시험 — R6-C 14/14 + R5-C 11/11 = 25/25

- `logs/test-r6c-unit.log`: `tests 14, pass 14, fail 0` (148.4ms)
- `logs/test-r5c-unit.log`: `tests 11, pass 11, fail 0` (44.1ms)
- R6-C 단위 시험 14건 요지:
  1. encode 씰 형식·JSON 왕복·키 순서 무관 direct
  2. encode 모순 쌍 7종 거부(throw)
  3. 디코딩 링크 모순 8종(삭제 키 포함) → `OPERATION_TARGET_LINK_MISMATCH` + 조회 UNVERIFIED + 복원 unverified
  4. RESTORE 자기·미래 참조 3종 → `RESTORE_TARGET_NOT_PRECEDING`, 선행 정상 direct
  5. 정상 RESTORE 봉투 direct·restorationOperation·restoreOf·복원 결정
  6. 레거시 동형 초안(씰 없음) → `ENVELOPE_INTEGRITY_MISSING` 격리
  7. 가짜 씰 → `ENVELOPE_INTEGRITY_MISMATCH`
  8. 씰 봉투 변조(초안·직후값·원천·마커·대상 ID) → 모두 비direct
  9. 허용 외 키·필수 키 누락·버전 1/3/"2"/null·비객체·빈 씰 → 코드별 격리
  10. 예약 키 자유 형식 → 버전 불일치 격리(레거시 초안 비노출), 보통 레거시는 legacy 유지
  11. 원천 불일치 조회·복원 거부, 원천 무관 조회
  12. 초안/직후값 분리 보존
  13. 롤백 분류 4종(레거시·direct·unsealed·fallback 없음·자기참조)
  14. 롤백 요약 안전 플래그 3조합

### 2.3 EXT-R5-11~13 HTTP/DB 실측 — `R6C-01~04` 4/4 · 34/34

`results/r6c/r6c-verify.json` · HTTP 39콜

| 케이스 | 내용 | 핵심 관측 |
|---|---|---|
| `R6C-01` (EXT-R5-11) | 자기 참조 RESTORE(씰 유효) · 미래 참조 RESTORE(씰 유효) · EDIT+대상 ID 27 · RESTORE 대상 누락 · 정상 선행 RESTORE 대조군 | 모순 4건 모두 조회 `UNVERIFIED·afterStored=null·restorable=false·UNVERIFIED_BASIS`, 복원 4건 모두 **409 `RESTORE_SNAPSHOT_UNVERIFIED`**, 정본·이력 무변경. 대조군은 `DIRECT_SNAPSHOT·RESTORE·restoreOfCorrectionId=대상·restorable=true` |
| `R6C-02` (EXT-R5-12) | 레거시 동형 초안(씰 없음) · afterStored 변조 · 허용 외 키 · source 변조 · 예약 키 자유 형식 | 5건 모두 `UNVERIFIED·afterStored=null·snapshotSource=null·UNVERIFIED_BASIS`, 복원 5건 모두 **409 `RESTORE_SNAPSHOT_UNVERIFIED`·afterStoredBasis=UNVERIFIED**, 정본·이력 무변경. 실제 씰 봉투는 `DIRECT_SNAPSHOT·restorable=true` 유지 |
| `R6C-03` (EXT-R5-13 정본) | 정본 정정#1(정본 전용 `normalOnlyField`·`normalReinforcement`, 사본 전용 `backfillOnlyField`·`backfillReinforcement`), 외부 재파싱 19억 후 복원 | 봉투 `source=disclosure·EDIT·restoreOf=null·integrity=sha256:64hex`. afterStored=정본 저장본 그대로(사본 전용 키 없음). 복원 후 정본=S1(12억·외부 재파싱 19억 아님), 사본은 정본 변경 반영 + `backfillOnlyField:"backfill-keep"`·`backfillReinforcement:{seed:"backfill",rows:2}` 보존. 복원 이력 봉투 `RESTORE·restoreOf=#1·afterStored=복원 직후 정본(사본 전용 키 없음)`. power-map(sourceType=disclosure) 이력도 restorable=true |
| `R6C-04` (EXT-R5-13 보강) | 보강 정정#1(보강 사본에 정본 전용 필드 없음, 정본에 `normalOnlyField`·`normalReinforcement`), 외부 변경 18억 후 보강 복원 + 원천 불일치 거부 | 봉투 `source=backfill·EDIT·afterStored=보강 저장본 그대로(정본 전용 키 없음)`. reports GET `restorable=false·SOURCE_MISMATCH`. reports 복원·power-map(disclosure) 복원 모두 **409 `RESTORE_SOURCE_MISMATCH`**·무변경. power-map(backfill) 복원 200 → 보강=S1(14억), 정본은 변경 반영 + `normalOnlyField:"normal-keep"`·`normalReinforcement:{seed:"normal",rows:3}` 보존. 복원 이력 봉투 `source=backfill·RESTORE·restoreOf=#1·afterStored=복원 직후 보강(정본 전용 키 없음)` |

### 2.4 EXT-R5-12 도달 가능성 실측 — 5/5 (`results/reach/r6c-legacy-reach.json`)

| 확인 | 결과 |
|---|---|
| 구 R5-C 디코더에 씰 없는 동형 초안 | `kind="direct"` (EXT-R5-12 지적의 실체 재현) |
| R6-C 디코더에 같은 객체 | `kind="malformed"`, `issue="ENVELOPE_INTEGRITY_MISSING"` |
| 구 R4-G 관리자 정정 API 로 동형 초안 POST | **HTTP 200** · `corrected_extracted` 에 예약 키 포함 객체가 그대로 저장됨(스키마 `zod.record(string, unknown)` 통과 — 도달 가능) |
| 새 코드 이력 GET | `UNVERIFIED·afterStored=null·restorable=false·UNVERIFIED_BASIS` |
| 새 코드 복원 시도 | **409 `RESTORE_SNAPSHOT_UNVERIFIED`** · 보고서 extracted·이력 행 수 무변경 |

### 2.5 신규 변이 12/12 KILLED (`results/mutations-r6c.json`)

| ID | EXT | 변이 | 단위 검출 |
|---|---|---|---:|
| MUT-R6C-01 | R5-11 | 연산-대상 링크 검증 무조건 통과 | 3 fail |
| MUT-R6C-02 | R5-11 | EDIT 에서 restoreOf 무시 | 3 |
| MUT-R6C-03 | R5-11 | RESTORE 대상 ID 검증 통과(null 허용) | 2 |
| MUT-R6C-04 | R5-11 | RESTORE 자기·미래 참조 검사 제거 | 2 |
| MUT-R6C-05 | R5-12 | 씰 불일치 검사 제거 | 2 |
| MUT-R6C-06 | R5-12 | 씰 누락 검사 제거 | 3 |
| MUT-R6C-07 | R5-12 | 허용 외 키 검사 제거 | 1 |
| MUT-R6C-08 | R5-12 | 버전≠2 예약 키를 레거시로 되돌림 | 4 |
| MUT-R6C-09 | R5-13 | describe 원천 불일치 restorable=false 무력화 | 2 |
| MUT-R6C-10 | R5-13 | resolve 원천 불일치 거부 제거 | 2 |
| MUT-R6C-11 | R5-12·롤백 | 비신뢰 봉투를 rollback 차단 대신 유지로 분류 | 2 |
| MUT-R6C-12 | R5-12 | encode 가 고정 가짜 integrity 기록 | 12 |

- 전건 원복 후 `sourceShaBefore == sourceShaAfter == a78a91878ac9dbeb1ee00a63dcaa6c95afdd8988bfa2d43547b042c2ecd24484` · `allRestored=true` · 최종 빌드 rc 0 · 최종 단위 25/25.

---

## 3. 롤백 호환성 (요약 — 상세는 `ROLLBACK-COMPATIBILITY-REPORT.md`)

- **실측 결론**: 봉투 v2 가 저장된 DB 에서 구 코드로 내려가면
  1. **HEAD `2d06f523`**: GET 이력이 봉투를 `correctedExtracted` 로 그대로 노출(해독 없음)하고, HEAD 관리자 UI 복구 핸들러(`detail.tsx` L722~744)가 그 `correctedExtracted` 를 POST `extracted` 로 보내므로 **HTTP 200 으로 보고서 `extracted` 와 세력지도 사본이 봉투 객체로 오염**된다(실측: 정본 키 7개 = `source, integrity, operation, afterStored, submittedDraft, restoreOfCorrectionId, __d03CorrectionHistory`, 사본은 여기에 `bfKeep·bfReinforce` 가 섞인 채 봉투 키, 이력 2→3).
  2. **R4-G**: GET 이력 `submittedDraft`·`correctedExtracted` 가 봉투 객체(관리자 제출 초안으로 오인), `afterStoredBasis` 가 `next-before-stored`/`current-stored` 추정값으로 돌아감. 이력#1 복원 200 후 저장값이 직접 스냅샷 S1(**100억**)이 아니라 추정값 **150억**(`legacyNote:"RB-A 자동 재파싱"`)으로 되돌아감 — EXT-R4-10 회귀 재발.
- **대응 계약**: 봉투가 남아 있는 동안 R5-C/R6-C 경계를 넘는 롤백 금지. 불가피하면 먼저 가드로 다운그레이드:
  1. `node scripts/rollback_guard.mjs --dsn <DSN> --module <api>/dist/lib/correction-history-snapshot.mjs --pg-module <api>/package.json --mode check`
     → 봉투 잔존 시 **rc 2** 차단, `directEnvelopeRows`/`untrustedEnvelopeRows`/`blockedRowIds` 출력
  2. `--mode downgrade --backup <파일>` → 정상 direct 4행은 `submittedDraft` 로 치환, 비신뢰 행이 있으면 기본 **rc 3** 차단(대체 초안 있는 행은 `--allow-untrusted` 로 치환 가능, 없는 행은 항상 차단). 원 봉투+치환 초안을 아카이브 JSON(sha256)에 저장하고 낙관적 `WHERE corrected_extracted = 원봉투` 로 트랜잭션 갱신 후 봉투 0행 검증(rc 0)
  3. 이전 코드 배포 → `--mode restore-backup --backup <파일>` 로 재전진 시 원 봉투 왕복 복원 가능(불일치 행은 보고)
- **가드 실측** (`results/rollback/r6c-rollback.json` 22/22):
  - check rc 2: total 6 · legacy 1 · direct 4 · untrusted 1(행 6, `ENVELOPE_INTEGRITY_MISSING`, fallbackDraft 있음) · `rollbackSafeWithoutDowngrade=false`
  - downgrade 기본 rc 3 · DB 무변경(봉투 5행 유지)
  - downgrade `--allow-untrusted` rc 0: 5행 치환(정본 정정#1 초안 `RB-A 정정#1 직후`·비신뢰 대체 초안 `RB-D 격리 초안`·레거시 행 불변), remainingEnvelopeRows 0, backupSha256 `c85eef6cb5333d828c94b651d7ac7a986d3de6462f9dd9625f3dee43e48e135b`
  - restore-backup rc 0: 5행 원 봉투 복원·값 일치(mismatches 0)
  - 다운그레이드 후 HEAD GET: 이력#1 `correctedExtracted`=평문 초안(봉투 키 없음, `RB-A 정정#1 직후`) → 구 UI 복구 POST 재실행 **200**, 저장 extracted 평문 초안(봉투 오염 없음)
  - 다운그레이드 후 R4-G GET: `submittedDraft`·`correctedExtracted`=평문 초안(봉투 키 없음)

---

## 4. 변경 파일·계약 영향

| 파일 | 변경 |
|---|---|
| `artifacts/api-server/src/lib/correction-history-snapshot.ts` | 302+ / 33- — 씰·링크 검증·격리 코드·롤백 분류/요약, 헤더 문서 갱신(EXT-R5-11~14·롤백 계약) |
| `artifacts/api-server/test/d03-r6c-history-trust.test.mjs` (신규) | 357줄 · 14 test |

- API 응답 필드 추가/제거 없음(기존 `afterStoredBasis` enum 그대로: `DIRECT_SNAPSHOT | NEXT_BEFORE_INFERRED | CURRENT_INFERRED | UNVERIFIED`). DB 봉투 행의 `correctedExtracted`(API 호환)는 계속 `submittedDraft`.
- **동작 변화(의도)**: (1) 연산-대상 모순·씰 누락/불일치·허용 외 키 봉투는 이전에 `direct` 로 보일 수 있던 것이 `UNVERIFIED` 로 격리된다. (2) `encodeCorrectionHistoryEnvelope` 는 모순 쌍을 throw 한다(정상 라우트는 항상 `EDIT+null`·`RESTORE+양의 정수` 로 호출). (3) `decodeCorrectionHistoryRecord`·`resolveCorrectionRestoreTarget` 의 선택적 `id` 로 자기·미래 참조 RESTORE 를 거부한다.
- **구 R5-C 봉투(씰 없는 v2)**: R5 는 제품 저장소에 병합·배포되지 않아 운영 DB 에 해당 행이 없다는 전제이며, 만약 R5-C 후보가 먼저 적재된 환경이 있다면 그 행들은 `ENVELOPE_INTEGRITY_MISSING` 으로 격리되어 복원 불가가 된다(자동 변환하지 않음 — 추정·재서명 금지 원칙). 운영 DB 직접 조회는 별도 승인 범위로 하지 않았다.
- 라우트의 교차 행 범위 검사(같은 `disclosureId`/`receiptNo` 스코프, 원천 일치)는 기존 R5-C 쿼리 스코프를 그대로 신뢰한다(파일 경계 밖 변경 없음). `restoreOfCorrectionId` 의 같은 공시·원천 귀속은 라우트 조회 스코프(정본: `id + disclosureId`, power-map: `id + receiptNo`)와 이 모듈의 연산·선행성·원천 검증의 조합으로 확보된다.

## 5. 한계·잔여

1. 무결성 씰은 비밀키 없는 SHA-256 이다 — 우연한 형상 충돌·사후 변조 탐지·출처 구분용이며, 운영자 권한 악의 위조에 대한 인증(HMAC/서명)은 아니다. 진정한 인증이 필요하면 전용 열·서버 비밀키 기반 서명이 후속 설계 대상이다.
2. 롤백 안전은 **가드 실행 절차에 의존**한다. 이전 코드는 이 저장소 밖(제품 HEAD)이므로 구 코드 자체를 수정할 수 없다. 운영 롤백 체크리스트에 `rollback_guard.mjs --mode check` 를 필수 선행 단계로 넣어야 한다.
3. 운영 DB 의 실제 `__d03CorrectionHistory` 예약 키 사용 여부 전수 조회는 하지 않았다(격리·외부 접촉 0 원칙). 코드·시험 픽스처 범위에서는 R5-C 모듈 외 사용처 0(`grep` 확인).
4. EXT-R5-13 의 관리자 화면 복원 안내 문구 개정은 파일 경계(`lib` 전용) 밖이어서 권고로 남겼다.
5. DDL 제안(`SCHEMA-CHANGE-PROPOSAL`)의 수정 내용은 `SCHEMA-CHANGE-PROPOSAL-ADDENDUM.md` 로 분리했고 운영 DDL 은 실행하지 않았다.
6. `DB54` 전체·전체 node 4분할·전체 변이 122건 재실행은 이번 트랙 브리프 범위가 아니어서 재실행하지 않았다(기존 H·R5-C 단위·신규 EXT 시험·신규 변이만 실행).

---

## 6. 산출물 (`/workspace/downloads/d03-p2r6-c-history-trust-20261229/`)

```text
00-R6C-REPORT.md                      (본 보고서)
ROLLBACK-COMPATIBILITY-REPORT.md      (롤백 실측·계약·가드 운용 명세)
SCHEMA-CHANGE-PROPOSAL-ADDENDUM.md    (EXT-R5-14: 전용 열 제안 수정 부록 — 미실행)
FINAL-GATE-MATRIX.json                (G01~G11 전건 PASS)
r6c-from-r5g.patch                    (2파일 659+/33-, 58ed5426…)
results/
  h-post/    r5c-h.json (14/14·113/113) · summary.json · node.log · postgres-server.log · http.jsonl
  r6c/       r6c-verify.json (4/4·34/34) · summary.json · node.log · postgres-server.log · http.jsonl
  reach/     r6c-legacy-reach.json (5/5) · summary.json · node.log · postgres-server.log · http.jsonl
  rollback/  r6c-rollback.json (22/22) · rollback-backup-1.json · rollback-backup-2.json
             head-server.log · head-server-after-downgrade.log · r4g-server.log · summary.json · node.log · postgres-server.log · http.jsonl
  mutations-r6c.json · mut-MUT-R6C-01..12.log
logs/
  build-api-final.log · test-r6c-unit.log · test-r5c-unit.log
  tsc-root-build.log (0B, rc0) · tsc-api.log (0B, rc0)
scripts/
  r6c_iso_runner.py · r6c_iso_pg.py · setup_pg.py · r1g_egress_guard.mjs
  r6c_verify.mjs · r6c_rollback_verify.mjs · r6c_legacy_reach_verify.mjs
  rollback_guard.mjs · serve_tree.mjs · run_r6c_mutations.py · r5c_h_verify.mjs
SHA256SUMS.txt                        (자기 제외 비순환 · sha256sum -c 전건 OK)
```

## 7. 경계·정리 확인

- `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223`, `git status --porcelain` = 작업 전과 동일(`?? BLOCKED.md`, `?? reports/`) — 쓰기 0.
- 격리 PG18.7 `r6c_test` @ `127.0.0.1:55451`: 마지막 실행 후 `pg_ctl -m fast stop` rc 0, `postmaster.pid` 없음, **55451 FREE**.
- 임시 트리 `/workspace/.tmp/d03_r6c`(dart·dart-head·dart-r4g·dart-r5g·dart-patchcheck·pgdata·pgsetup 등)와 PG 프로세스 삭제·종료 완료(보고서 작성 후 최종 삭제).
- 외부 통신 0(Node egress guard `egressBlocked=0`, 운영 DB·GitHub·CI·deploy·IAAS 접촉 없음).
