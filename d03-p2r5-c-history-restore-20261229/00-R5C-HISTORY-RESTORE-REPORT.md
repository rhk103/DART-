# 🗂️ D-03 P2-R5-C — 정정 이력 스냅샷 신뢰성·복원 범위 (`EXT-R4-10~12`, `EXT-R4-M04`) 최종 보고서

- 작성: 2026-12-29 (Asia/Seoul) · D-03 P2-R5 트랙 C
- 기준선: `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` + `downloads/d03-p2r4-g-final-integrated-20261229/cumulative-r4-from-head.patch` (`91e1613e…`)
- 작업 장소: 격리 트리 `/workspace/.tmp/d03_r5c/dart` (git tag `p0`→`r4g`→`r5c`), 전용 격리 **PostgreSQL 18.7** `127.0.0.1:55448` (db/role `r5c_test`)
- 근거 원문: `downloads/d03-v835-audit-reply-20261229.txt` §15~§19, §30.3
- 산출 패치: **`r5c-from-r4g.patch`** — 7파일, 74,366 B, SHA-256 **`480466de55c9a54ba1ae3c2696441705358a05fd2fc20a4a865f698de099601b`**

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| **EXT-R4-10 (BLOCKER)** | 추정값을 실제 스냅샷으로 표기·복원하던 경로 제거. **스키마 DDL 없이** 기존 `corrected_extracted` jsonb 에 버전 봉투(v2)를 기록해 `afterStored`(같은 트랜잭션에서 **저장 직후 재조회한 실제 저장 행**)만 `DIRECT_SNAPSHOT` 으로 노출·복원. 레거시 이력은 `afterStored=null` + `NEXT_BEFORE_INFERRED`/`CURRENT_INFERRED` 표기, 복원은 **409 `RESTORE_SNAPSHOT_UNVERIFIED`** 거부 |
| **EXT-R4-11 (MAJOR)** | 이력 조회(최근 50, createdAt DESC·id DESC)와 복원(최초 200, id ASC) 범위·정렬 불일치 해소. 복원은 요청 ID **1건을 business key로 직접 조회**(disclosureId / receiptNo) — 200건 창 미사용, 순서 기준은 목록과 동일한 `(created_at, id)` |
| **EXT-R4-12 (MAJOR)** | `restoreCorrectionId` 를 `absent`(미제공=일반 정정) / `valid`(양의 안전 정수) / `invalid`(제공됐으나 형상 오류)로 분리. `invalid` 는 **400 `INVALID_RESTORE_CORRECTION_ID`** 로 명시 거부(일반 정정으로 미해석·무변경). 없는 ID·다른 보고서 ID → 404 `RESTORE_CORRECTION_NOT_FOUND` |
| **EXT-R4-M04 (MINOR)** | 관리자 이력 카드에 **`실제 저장 스냅샷`** / **`추정 근거 · 복원 불가`** 배지·근거 문구·변경 항목 문구(`실제 저장 결과 기준` vs `제출 초안 기준 — 실제 저장 결과 아님`) 구분, 비복원 이력 버튼 비활성, 안내문 추가 |
| `H-01~14` 실측 (실 PG18.7 55448) | 교정 전 **0/14 (48/109 단언)** → 교정 후 **14/14 PASS · 113/113 단언**, HTTP 141콜, egress 0, 57014·deadlock 0 |
| Chromium 관리자 E2E | **25/25 PASS** (실 admin dist 104파일 + 실 `dist/app.mjs` + 실 PG18.7) · console error 0 · 비루프백 차단 4 · 스크린샷 3장 |
| 신규 단위 시험 | `d03-r5c-history-restore.test.mjs` **11/11 PASS** |
| 변이 시험 | **`MUT-R5C-01~10` 10/10 KILLED** · 전건 원복(`restoredShaMatches`) · 원복 후 소스·정규화 dist 지문 기준선 일치 · 원복 후 H **113/113** |
| 정적·빌드 | 루트 `tsc --build` · 루트/api/admin `tsc --noEmit` **exit 0 (0B)** · api build exit 0 **194파일** · admin build exit 0 **104파일** |
| DB 스키마 변경 | **하지 않음(DDL 0)**. 전용 열 도입은 `SCHEMA-CHANGE-PROPOSAL.md` 로 분리 |
| 경계·정리 | `/workspace/dart` HEAD·status 무변경 · 동결 R4-G 폴더 `sha256sum -c` OK · PG18.7 정지 · **55448 FREE** · `/workspace/.tmp/d03_r5c` 삭제 |

---

## 1. 교정 설계

### 1.1 원인 요약(v8.35 §16~§18)

- `dart_disclosure_extraction_corrections` 에는 정정 **직후 실제 저장값** 열이 없다(`previous_extracted`, `corrected_extracted`=요청 초안, `reason`, `created_at` 뿐).
- R4-B 는 `afterStored` 를 "다음 정정 행의 `previous_extracted`(있으면) 또는 현재 저장값"으로 계산했고, 그 사이 자동 재파싱·viewer 보강 등 다른 경로 변경이 있으면 그 값은 정정 직후 저장값이 아니다. 그런데도 화면·응답은 "실제 저장 스냅샷"이라 단정하고 그 값으로 자동 쓰기 복원했다.
- 복원 조회는 접수번호·id ASC·최초 200건, 목록은 disclosureId 또는 receiptNo·createdAt DESC·id DESC·50건 → 범위·순서 불일치.
- `restoreCorrectionId` 가 number·integer 가 아니면 `null` 로 합쳐져 일반 정정 경로로 떨어졌다.

### 1.2 무DDL 방어 교정 — `artifacts/api-server/src/lib/correction-history-snapshot.ts` (신규 순수 모듈)

1. **신뢰 근거 5분류 중 실제 근거만 표기**
   - `DIRECT_SNAPSHOT` 신규 기록 봉투(v2)에 저장 직후 **실제 저장 행 재조회값** 보존
   - `NEXT_BEFORE_INFERRED` 레거시: 다음(더 나중) 정정의 `previous_extracted` 에서 추정(중간 변경 가능)
   - `CURRENT_INFERRED` 레거시: 현재 저장값에서 추정(정정 후 변경 가능)
   - `UNVERIFIED` 깨진 봉투·확인 불가
   - `CHAIN_VERIFIED` 는 현재 스키마에 연속성을 입증할 저장 근거가 없어 **단정하지 않는다**(타입·문서에 명시).
2. **기록 봉투(v2)** — 기존 `corrected_extracted` jsonb 안에 기록(DDL 아님, 이 모듈이 유일 해석자):
   ```json
   { "__d03CorrectionHistory": 2,
     "submittedDraft": { "관리자 제출 초안" },
     "afterStored":    { "같은 tx 저장 직후 재조회한 실제 저장 extracted" },
     "source": "disclosure|backfill",
     "operation": "EDIT|RESTORE",
     "restoreOfCorrectionId": null }
   ```
   - 이력 INSERT 를 저장 **뒤**로 옮겨 `afterStored` 를 실제 저장 행에서 다시 읽어 캡처(reports·power-map 공통).
   - 봉투 없는 기존 행은 **legacy**: `afterStored=null`, `restorable=false`, `restoreBlockedReason=INFERRED_BASIS`, `inferredReferenceCorrectionId`(더 나중 행 id)만 노출. 추정값을 스냅샷으로 승격하지 않는다.
   - API 호환: `correctedExtracted` 는 계속 **제출 초안**(봉투면 해제값), `previousExtracted`·`reason`·`createdAt` 유지.
3. **복원 판정** — 요청 ID 1건을 business key 로 직접 조회(reports: `id + disclosureId`, power-map: `id + receiptNo`).
   - `DIRECT_SNAPSHOT` + 원천 일치 → 그 스냅샷만 사용(초안·다음 행·현재값 미사용)
   - 레거시/깨진 봉투 → **409 `RESTORE_SNAPSHOT_UNVERIFIED`**(`afterStoredBasis`·추정 근거 문구 포함)
   - 원천 불일치(backfill 이력 ↔ disclosure 경로 등) → **409 `RESTORE_SOURCE_MISMATCH`**
   - 현재 저장본과 동일 → **400 `RESTORE_NO_CHANGE`**
   - 대상 없음/다른 보고서 → **404 `RESTORE_CORRECTION_NOT_FOUND`**
4. **ID 계약** — `parseRestoreCorrectionId(req.body)`: 속성 미제공 `absent` / `typeof number && Number.isSafeInteger && >0` `valid` / 그 밖의 제공값(`"1"`, `1.5`, `null`, `true`, `{}`, `[]`, `0`, 음수, 안전범위 밖) `invalid` → **400 `INVALID_RESTORE_CORRECTION_ID`**, 일반 정정으로 해석하지 않음·무변경.
5. **조회 응답 신규 필드**(기존 필드 위에 추가): `afterStored`(직접만, 아니면 null), `afterStoredBasis`, `snapshotSource`, `restorationOperation`, `restoreOfCorrectionId`, `restorable`, `restoreBlockedReason`, `inferredReferenceCorrectionId`, `beforeStored`, `submittedDraft`.
6. **관리자 화면 `detail.tsx`**: 위 근거 필드로 배지·근거 문구·변경 항목 라벨·버튼 활성/비활성·확인문을 구분, 정책 안내문 추가. power-map 이력 목록은 스냅샷 문구가 없어 무수정.

### 1.3 변경 파일 7개 (r4g → r5c)

| 파일 | 변경 |
|---|---|
| `artifacts/api-server/src/lib/correction-history-snapshot.ts` (신규) | 봉투 encode/decode, 근거 분류, 복원 판정, ID 파싱, 문구(순수 함수) |
| `artifacts/api-server/src/routes/admin/shared.ts` | R4-B 추정 헬퍼 제거 |
| `artifacts/api-server/src/routes/admin/reports.ts` | GET 근거 표시, POST ID 검증·ID 1건 조회·원천/근거 거부·저장 후 봉투 기록·오류 코드 |
| `artifacts/api-server/src/routes/admin/power-map.ts` | 동일 계약 + `sourceType` 원천 판정 + GET `sourceType` 선택 쿼리 지원 |
| `artifacts/dart-admin/src/pages/reports/detail.tsx` | 배지·근거·라벨·버튼·정책 안내문(EXT-R4-M04) |
| `artifacts/api-server/build.mjs` | 순수 모듈 엔트리 추가(단위 시험용, dist 192→194) |
| `artifacts/api-server/test/d03-r5c-history-restore.test.mjs` (신규) | 단위 시험 11건 |

---

## 2. 교정 전 재현 (`pre-fix-repro.json`)

`dart-pre`(= r4g 태그 아카이브 빌드)에 같은 `r5c_h_verify.mjs` 를 실행: **0/14 케이스 · 48/109 단언**.
(pre 단계는 R4-G 응답에 신규 필드가 없어 레거시 분류 전용 체크 4건이 평가되지 않아 체크 수 109 vs post 113.)

| ID | 교정 전 실측 반례(핵심) |
|---|---|
| H-01 | 정정#1 `afterStoredBasis="next-before-stored"`, `afterStored.fundingAmount=15,000,000,000`(자동 재파싱 값), 복원 결과도 150억 — 실제 정정#1 직후는 100억 |
| H-02 | 최신 이력 `basis="current-stored"`, `afterStored`=viewer 보강 현재값(15억+viewerEnrichedField), 복원 400 "현재 저장본과 같아 변경 없음" |
| H-03 | backfill 이력이 reports 이력에 원천 표시 없이 `next-before-stored` 로 노출, reports 경로 복원 **200** 으로 정본에 적용, power-map(disclosure) 경로 400 |
| H-04 | 199건: target(최신) `basis="current-stored"`, `afterStored`=변경 후 현재값, 복원 400 "변경 없음" |
| H-05 | 200건: 같은 방식으로 target `current-stored`·복원 400 |
| H-06 | 201건: GET 은 `afterStored=boundary-target-direct`(next-before) 라고 표시했는데 서버 복원은 최초 200건에서 잘려 target 을 최신으로 보고 `current-stored`(boundary-post-change) → 표시와 복원 불일치, 400 |
| H-07 | 250건: target(id 810)이 최초 200건 밖 → 복원 **404** "찾을 수 없습니다" |
| H-08 | 동일 createdAt 3건: target `next-before-stored`(초안 아님 확인 불가) · 동률 레거시 `current-stored/next-before-stored`(구 문자열) · createdAt↔id 역전 시 순서 불일치 |
| H-09 | 조회 시점 `basis="current-stored"`, 정정#2 후 재조회 시 정정#1 `afterStored`=중간 재파싱값 12억, 복원 결과도 12억 |
| H-10 | 없는 ID 404(코드 없음), 다른 보고서 ID 404(코드 없음), **-7 → 404**(형상 오류를 ID 조회 실패로) |
| H-11 | 타입 오류 11종: `"1"` → **200 일반 정정으로 적용**(저장값 변경·이력 2건), 나머지는 1차 적용 후 409 등; power-map 문자열 → **200 적용** |
| H-12 | 레거시 3건 모두 `afterStored` 에 v1/v2/현재값 노출(`next-before-stored`/`current-stored`), 레거시 #1·#3 복원 **200** (추정값 적용), 깨진 봉투 400 |
| H-13 | 정정#1 `basis="current-stored"`, 3건째 이력 `current-stored`, DB `corrected_extracted` 는 봉투 아님(초안 키만) |
| H-14 | (a) 타입오류 200 적용 → 이하 연쇄 실패, (f) 코드 없는 400, (g) 원천 스코프 없음 |

전체 상세(케이스별 pre/post 단언·관측값)는 `pre-fix-repro.json`.

---

## 3. `H-01~14` 실측 결과 (실 PG18.7 `55448` · 실 `dist/app.mjs` HTTP)

- **교정 후: 14/14 PASS · 113/113 단언 · HTTP 141콜 · egress 0 · 57014 0 · deadlock 0** (`results/h-post/r5c-h.json`, `results/h-post/postgres-server.log`)
- 실행: `r5c_h_verify.mjs` (격리 runner `r5c_run_pre.py`/`r4g_run.py`, 스키마 45테이블 리셋, 포트 55448)

| ID | 사례 | post 결과 (단언) | 실측 핵심 |
|---|---|---:|---|
| H-01 | 관리자 정정 사이 자동 재파싱 | **PASS (7/7)** | 정정#1 `DIRECT_SNAPSHOT` afterStored=S1(100억), 복원 후 저장 = S1 (재파싱 150억 아님) |
| H-02 | 마지막 정정 후 viewer 보강 | **PASS (4/4)** | 최신 이력 afterStored=S1(100억), 복원 200 → viewerEnrichedField 제거·S1 일치 |
| H-03 | 정본·backfill 교차 정정 | **PASS (11/11)** | 정정#2 `snapshotSource=backfill`·`restorable=false`·`SOURCE_MISMATCH`; reports/disclosure 경로 409·무변경; backfill 경로 200 → B2 정확 복원 |
| H-04 | 이력 199건 | **PASS (8/8)** | 최근 50건 표시, target `DIRECT_SNAPSHOT`·복원 200 → target 직후 실제값(현재값 아님), 표시 레거시 409 |
| H-05 | 이력 200건 | **PASS (8/8)** | 동일 |
| H-06 | 이력 201건 | **PASS (9/9)** | target(id 200) 복원 200 → S_t(현재 post-change 아님), 최신 레거시 `CURRENT_INFERRED`·409 |
| H-07 | 이력 250건 | **PASS (9/9)** | target(id 810, 최초 200건 밖) 복원 200 → S_t, 표시 레거시 409(404 아님) |
| H-08 | 동일 createdAt·다른 ID | **PASS (7/7)** | 목록 [id3,id2,id1] id DESC, id1 복원 → 정정#1 직후값; 동률 레거시 high=CURRENT·low=NEXT(참조=high); createdAt↔id 역전도 표시 순서 기준 |
| H-09 | 조회 후 다른 관리자 정정 | **PASS (8/8)** | 스냅샷 조회 전후 S1 불변, 스테일 버전 409 conflict·무변경, 최신 버전 복원 200 → S1(중간 12억 아님) |
| H-10 | 존재하지 않는 이력 ID | **PASS (5/5)** | 없는 ID·다른 보고서 ID → 404 `RESTORE_CORRECTION_NOT_FOUND`, -7 → 400 `INVALID_RESTORE_CORRECTION_ID`, 정본·이력·다른 보고서 무변경 |
| H-11 | 복원 ID 타입 오류 | **PASS (6/6)** | 11종 전부 400 `INVALID_RESTORE_CORRECTION_ID`, 정본·이력 무변경(일반 정정 미적용); power-map 문자열 400·무변경; 미제공은 일반 정정 200 |
| H-12 | 추정 근거만 있는 이력의 복원 거부 | **PASS (8/8)** | 레거시 3건 afterStored=null·INFERRED_BASIS·CURRENT/NEXT 표기(참조 id), #1/#3 복원 409(근거별 basis), 깨진 봉투 UNVERIFIED·409, 무변경 |
| H-13 | 정상 직접 스냅샷의 완전 복원 | **PASS (12/12)** | 정정#1 직후 S1(하한 9000·marketCapRatio 없음) 직접 보존, 복원 후 정본=S1·사본 하한 9000·siblingOnlyField 유지, 복원 이력 봉투 `RESTORE`·`restoreOfCorrectionId=#1`·afterStored=복원 직후값 |
| H-14 | 복원 실패 후 정본·사본·이력 무변경 | **PASS (11/11)** | (a)400 (b)404 (c)409 (d)409 (e)409 conflict (f)400 NO_CHANGE (g)409 — 매 실패 후 정본/사본/이력 완전 일치, (h) 정상 복원 200, (i) 재복원 400 NO_CHANGE·무변경 |

### 3.1 API 오류 계약(명시 코드)

| HTTP | `code` | 의미 |
|---:|---|---|
| 400 | `INVALID_RESTORE_CORRECTION_ID` | restoreCorrectionId 제공됐으나 형상 오류(일반 정정으로 미해석) |
| 400 | `RESTORE_NO_CHANGE` | 복구 대상 이력이 현재 저장본과 동일 |
| 404 | `RESTORE_CORRECTION_NOT_FOUND` | 대상 이력 없음/다른 보고서·접수번호 |
| 409 | `RESTORE_SNAPSHOT_UNVERIFIED` | 레거시/깨진 봉투(추정 근거) — `afterStoredBasis` 동봉 |
| 409 | `RESTORE_SOURCE_MISMATCH` | 다른 저장 원천(disclosure/backfill) 이력 |

---

## 4. 스키마 변경 필요 여부 (분리 제안)

- **이번 교정은 DB 스키마 DDL 변경 0건으로 EXT-R4-10~12 전건을 해소**했다(기존 `corrected_extracted` jsonb 버전 봉투).
  단, 봉투는 기존 열의 형식 버전이므로 원시 DB를 읽는 스크립트는 신규 행의 `corrected_extracted` 가 봉투임을 알아야 한다
  (API는 계속 해제된 초안/스냅샷 필드를 돌려준다). 이 사실은 코드 주석·본 보고서·제안서에 공개한다.
- **별도 제안서 `SCHEMA-CHANGE-PROPOSAL.md`**: 전용 열 `submitted_draft / after_stored / after_stored_source / operation / restore_of_correction_id` 도입안.
  - 기존 레거시 행의 `after_stored` 는 NULL 로 남긴다(추정값 일괄 채움 금지 — v8.35 §16.4).
  - 운영 DDL 이므로 이번 작번 미실행. 승인 시 별도 작번으로 마이그레이션·생성 스키마 동기화를 묶는다.

---

## 5. Chromium 관리자 E2E (EXT-R4-M04)

- `r5c_admin_browser.mjs` — 실 admin dist(104파일) + 실 `dist/app.mjs` + 실 PG18.7 55448 + headless Chromium, 비루프백 route abort.
- **결과: 25/25 PASS · console error 0 · 비루프백 차단 4 · 92.6s**
- 스크린샷(`results/browser-post/`):
  - `d03-r5c-admin-01-history-basis-distinction.png` — 카드 4건: C2/C1 `실제 저장 스냅샷`(초록) / 레거시 L2(최신) `추정 근거 · 복원 불가`·`현재 저장값에서 추정… 실제 저장 스냅샷 아님`, L1 `다음 정정 직전 값에서 추정… 참조 이력 #2`, 레거시 버튼 비활성, 정책 안내문 표시
  - `d03-r5c-admin-02-after-direct-snapshot-restore.png` — C1 복원 200 후 5건, 새 카드 `실제 저장 스냅샷`+`이력 복원 (#2)` 배지
  - `d03-r5c-admin-03-restore-refused-no-change.png` — 같은 C1 재복원 400 `RESTORE_NO_CHANGE` 안내문 화면 표시·DB 무변경
- 실측 단언 요지: 배지/근거 문구 구분, `변경 항목(실제 저장 결과 기준)` vs `변경 항목(제출 초안 기준 — 실제 저장 결과 아님)`, 버튼 활성/비활성, UI 복원 요청 `restoreCorrectionId=2·extracted.lowestAdjustmentPrice=9000(null 아님)·previousVersion 3000`, 복원 후 DB 정본 하한 9000·`legacyNote 1차`·이력 5건, 사본 하한 9000·`siblingOnlyField` 유지, 복원 이력 봉투(`__d03CorrectionHistory:2`, `RESTORE`, `restoreOfCorrectionId:2`, `afterStored.lowestAdjustmentPrice:9000`), 레거시 복원 요청 409 `RESTORE_SNAPSHOT_UNVERIFIED`(`CURRENT_INFERRED`)·무변경.

---

## 6. 변이 시험 10건 및 원복 지문

- `run_r5c_mutations.py`: 각 변이 적용 → api 재빌드 → 단위 시험 + H-01~14 재실행 → 원복·sha 대조 → 최종 재빌드·재검증.
- **결과: 10/10 KILLED · survived 0 · allRestored true** (`results/mutations-r5c.json`, 콜별 상세 `results/mut-<ID>/`).

| 변이 | 대상 | 내용 | 검출(H 실패 케이스 / 단위) |
|---|---|---|---|
| MUT-R5C-01 | EXT-R4-12 | invalid ID → absent 로 합침 | H-10,H-11,H-14 / unit rc1 |
| MUT-R5C-02 | EXT-R4-10 | 레거시를 DIRECT·초안을 스냅샷으로 승격 | H-04~08,H-12,H-14 / unit rc1 |
| MUT-R5C-03 | EXT-R4-10 | 원천 불일치 검사 비활성 | H-03,H-14 / unit rc1 |
| MUT-R5C-04 | EXT-R4-10 | 봉투 버전 검사 비활성 | — / unit rc1 |
| MUT-R5C-05 | EXT-R4-12 | reports 복원 조회에서 disclosureId 스코프 제거 | H-10 / unit rc0 |
| MUT-R5C-06 | EXT-R4-10 | reports no-change 검사 제거 | H-14 / unit rc0 |
| MUT-R5C-07 | EXT-R4-10 | 봉투 afterStored 에 제출 초안 기록 | H-01,02,04~09,13,14 |
| MUT-R5C-08 | EXT-R4-10 | 추정 근거를 항상 CURRENT_INFERRED 로 표기 | H-08,H-12 / unit rc1 |
| MUT-R5C-09 | EXT-R4-10 | 직접 스냅샷 대신 제출 초안을 복원 | H-01,02,04~09,13,14 / unit rc1 |
| MUT-R5C-10 | EXT-R4-11 | '더 나중 이력 존재' 조건 반전 | H-12 |

- **원복 지문**: 변이 전 소스 매니페스트 `50b257287c3d7ea66af71d31cef3c0f09631504c2f347105acad2d0869e969dc`(변경 7파일) = 최종 원복 후 동일 · 변이 전 정규화 api dist 매니페스트 `11676102cc6da33343204287dc2becb088f8ceb93534332c6399863f5a084422`(194파일) = 최종 원복 후 동일 · 원복 후 H **113/113** · 단위 **11/11**.
- 정규화 토큰은 빌드 스탬프 3개(`version`·`commit`·`buildTime`)뿐이며 그 외 코드·데이터는 치환하지 않았다.

---

## 7. 회귀 영향 (투명 기재)

1. **기존 R4-B 관리자 검증 스크립트 `r4g_verify.mjs`(W-01~16) 재실행**: **14/16 케이스 · 78/81 단언** (`results/w-post-r5c/r4b-w.json`).
   - 실패는 W-11·W-12의 **구 계약 문자열/DB 형상 단언 3건뿐**이며 기능 단언(복원 200·저장값 일치·사본 보존)은 전부 통과:
     - `이력 GET: … afterStoredBasis === "next-before-stored"` → 이제 **`"DIRECT_SNAPSHOT"`**(신규 정정은 직접 스냅샷 봉투를 남기므로).
     - `복원 이력 3건째 … corrected_extracted deepEqual S1` (W-11·W-12 각 1건) → DB `corrected_extracted` 는 이제 **봉투**(`{__d03CorrectionHistory:2, submittedDraft:S1, afterStored:…, source, operation:"RESTORE", restoreOfCorrectionId}`); API 응답 `correctedExtracted`/`submittedDraft` 는 계속 S1.
   - R5-G 통합 시 W-11/W-12 두 단언을 새 계약(basis enum, 봉투 해제 비교)으로 갱신해야 한다. 그 외 W 회귀 0.
2. **`unit-admin` (`tsx --test test/*.test.ts`)**: 353 테스트 중 **352 PASS · 1 FAIL** — 실패 1건은
   `test/power-map-person-context-key.test.ts` 파일이 `DATABASE_URL` 미설정으로 `lib/db` import 시 throw 한 환경 의존 실패(우리 변경 파일 무관, DB 붙인 R4-G 실행에서는 358/358). 이번 트랙 변경 파일은 `detail.tsx` 뿐이며 admin tsc·vite build exit 0.
3. `DB54` 51파일 전체(실 PG)는 이번 브리프 필수 검증이 아니어서 재실행하지 않았다 — R5-G 통합 게이트에서 실행 대상.
4. **API 계약 추가 필드**(기존 필드 유지, 제거 0): `afterStoredBasis` 값 집합이 `"next-before-stored"|"current-stored"` → `"DIRECT_SNAPSHOT"|"NEXT_BEFORE_INFERRED"|"CURRENT_INFERRED"|"UNVERIFIED"` 로 바뀌었다. 오류 응답에 `code` 추가. power-map GET 이력은 선택 쿼리 `sourceType` 을 받으면 그 원천 기준으로 `restorable` 판정(없으면 원천 무관).

---

## 8. 경계·정리·자원

- **`/workspace/dart`**: HEAD `2d06f523…` 무변경 · `git status --porcelain` = `?? BLOCKED.md`, `?? reports/` (작업 전과 동일).
- **동결 증거**: `downloads/d03-p2r4-g-final-integrated-20261229/SHA256SUMS.txt` `sha256sum -c --quiet` rc 0.
- **격리 PG18.7**: `127.0.0.1:55448`, role/db `r5c_test`, 45테이블 리셋. 모든 실행이 끝에 `pg_ctl -m fast stop` rc 0, `postmaster.pid` 없음, **55448 FREE**.
- **임시 삭제**: `/workspace/.tmp/d03_r5c` (dart·dart-pre·pgdata·pgsetup·verify-r4g·results·out 포함) 삭제 완료(보고서 작성 시점 삭제 직전 → 완료 후 잔여 0).
- 외부 통신 0(운영 DB·GitHub·CI·배포·IAAS 접촉 없음), Node HTTP 시험 egress guard non-loopback 차단 0건(호출 시도 0)·Chromium 비루프백 4건 abort.

---

## 9. 산출물 목록 (`/workspace/downloads/d03-p2r5-c-history-restore-20261229/`)

```text
00-R5C-HISTORY-RESTORE-REPORT.md   (본 보고서)
SCHEMA-CHANGE-PROPOSAL.md          (전용 열 도입 분리 제안서 — 미실행)
pre-fix-repro.json                 (H-01~14 교정 전/후 대조·반례 관측값)
FINAL-GATE-MATRIX.json             (G01~G13)
r5c-from-r4g.patch                 (7파일 74,366 B, 480466de…)
results/
  h-pre/r5c-h.json · h-pre/summary.json · h-pre/postgres-server.log
  h-post/r5c-h.json · h-post/summary.json · h-post/postgres-server.log
  browser-post/r5c-admin-browser.json · 3 PNG · summary.json · postgres-server.log
  mutations-r5c.json · mut-<ID>-r5c-h.json (10건) · mut-final-restored-r5c-h.json
  w-post-r5c/r4b-w.json
  fingerprints.json (본 산출물 루트에도 사본)
logs/
  tsc-root-build.log · tsc-root.log · tsc-api.log · tsc-admin.log
  build-api-pre.log · build-api-final.log · build-admin-final.log
  test-r5c-unit.log · unit-admin-post.log · h-post-run.log
scripts/
  r5c_h_verify.mjs · r5c_admin_browser.mjs · run_r5c_mutations.py
  r5c_iso_runner.py · r5c_iso_pg.py(r4g_run/r4g_pg 포크: 포트 55448·r5c_test) · r5c_run_pre.py · setup_pg.py · r1g_egress_guard.mjs · r4g_verify.mjs
SHA256SUMS.txt                     (자기 제외 비순환, sha256sum -c 전건 OK)
```

### 9.1 SHA256SUMS 수치

- `SHA256SUMS.txt`: **50줄** (자기 제외 · 보고서 포함 50파일 전부) · 대상 총 **1,797,388 B** · `sha256sum -c` **50/50 OK** · 순환 참조 0(자기 자신 미포함, 상대경로만).
- 산출 패치 `r5c-from-r4g.patch`: 7파일 · 74,366 B · `480466de55c9a54ba1ae3c2696441705358a05fd2fc20a4a865f698de099601b` (clean r4g 트리 `git apply --check` rc 0 → 적용 후 `diff -rq` 0줄).

---

## 10. 한계·잔여

1. **봉투 형상은 기존 jsonb 열의 버전 변경**이다(DDL 아님). 봉투는 이 모듈이 유일 해석자이며 API 소비자는 변화 없음. 원시 DB 조회 스크립트·감사 도구가 `corrected_extracted` 를 직접 읽을 때 신규 행은 봉투임을 알아야 한다(제안서의 전용 열 도입 승인 시 해소).
2. **레거시 이력(봉투 없는 기존 행)은 복원 불가**로 남는다 — 과거 실제 저장값이 저장되지 않았으므로 추정값으로 복원하지 않는 것이 의도된 보수적 계약이다(H-12). 과거 값의 소급 복원은 원문·감사 기록 대조 등 별도 절차가 필요하다.
3. `CHAIN_VERIFIED` 수준은 현재 스키마에서 연속성 입증 근거가 없어 산출하지 않는다(타입·문서에 미사용 사유 명시).
4. **W-11/W-12 구 단언 3건 갱신**은 R5-G 통합 담당 범위(§7).
5. `DB54` 전체·전체 `node --test` 4분할은 이번 트랙 필수 검증이 아니어서 미실행 — R5-G에서 수행 필요.
6. 운영 반영 없음(제품 저장소·GitHub·CI·배포·운영 DB 무접촉).
