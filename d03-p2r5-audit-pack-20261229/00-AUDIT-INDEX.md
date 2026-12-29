# D-03 P2-R5 최종 감사 인덱스 · 요청서 — 외부 독립 기술감사 v8.36

- **case_id**: `D03-P2R5-FINAL-AUDIT-001`
- **선행 케이스**: `parent_case: D03-P2R4-FINAL-AUDIT-001` · `parent_d03_commit: e201034f55e234be59231a491c1a14ed2a05b355` (v8.35 감사 대상 패키지)
- **작성**: 2026-12-29 (Asia/Seoul)
- **상태**: **`approval_issued: false`** — 이 문서는 외부 독립 기술감사 `v8.36`에 대한 **감사 의견 요청서**이며, 어떤 승인서·합격 판정도 아닙니다.
- **격리**: `d03_isolated: true` · `iaas_isolated: true` — 이 감사 팩과 증거 5폴더는 **`D-03` 전용**이며 `IAAS` 자료·코드·폴더와 완전히 분리돼 있습니다(같은 커밋에 IAAS 항목 0).
- **저장소**: `rhk103/DART-` (공개) · **이 감사 팩 경로**: `d03-p2r5-audit-pack-20261229/`
- **단일 커밋**: 이 감사 팩 3파일과 증거 5폴더(합 **764파일**)가 **같은 단일 커밋**에 추가됩니다. 커밋 40-hex SHA는 `hk` 전달 메시지에 있으며, 아래 모든 경로(`<COMMIT_SHA>` 치환)에 사용합니다.

---

## 0. 자기완결 안내 — 이 인덱스만으로 감사를 시작하는 방법

1. **커밋 고정 raw URL 템플릿**: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/{path}`
   - 예: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/d03-p2r5-audit-pack-20261229/01-AUDIT-SUMMARY.json`
   - `main` 최신은 쓰지 말고 반드시 hk 전달 메시지의 `<COMMIT_SHA>`로 고정해 주세요. 이 감사 팩의 모든 안내는 **커밋 고정 raw 링크 전용**입니다.
2. **기계 판독 요약(매니페스트)**: `d03-p2r5-audit-pack-20261229/01-AUDIT-SUMMARY.json` — 5폴더 핵심 진입 파일의 경로·바이트·SHA-256·raw 경로, 폴더별 파일 수·총 바이트, 최종 단일 지문(raw/정규화 3계층), 기준선, v8.35 지적 해소 매핑, 승인 상태, 투명 고지.
3. **무결성 확인**: 각 폴더의 `SHA256SUMS.txt`(자기 자신 제외 비순환)로 폴더 전 파일을 검증합니다.
   - `cd <folder> && sha256sum -c SHA256SUMS.txt` (항목 수 **38 / 180 / 50 / 44 / 447**)
4. **감사 팩 자체 체크섬**: `d03-p2r5-audit-pack-20261229/SHA256SUMS.txt` — `00-AUDIT-INDEX.md`·`01-AUDIT-SUMMARY.json` 2파일 수록, `SHA256SUMS.txt` 자신은 제외(비순환), `sha256sum -c` **2/2 OK**.

---

## 1. 최종 단일 지문과 기준선

| 항목 | 값 |
|---|---|
| **최종 단일 지문 (raw, 최초 빌드)** | **`ff87235376fdff3b6b1d6c20672a240031df6712ed9554df9860c07f45e54e2b`** |
| **최종 단일 지문 (raw, 클린 재빌드)** | **`497335ac6dca52501c4b0c4346d2042434db660e3f912e5b43ed27330138e877`** |
| **최종 단일 지문 (스탬프 정규화)** | **`ff87235376fdff3b6b1d6c20672a240031df6712ed9554df9860c07f45e54e2b`** — = 최초 빌드 raw와 일치 |
| **최종 단일 지문 (경로+스탬프 정규화)** | **`17429fc26abcd62dad26cf7e6e24dc34b82b3e22b482f2f420756a4d21f56aca`** |
| 지문 정의 | `results/final-single-fingerprint-{first,final,normalized,pathstamp-normalized}.manifest.sha256` 파일의 SHA-256. 각 매니페스트는 소스 트리 추적파일 1,486 + api dist 194 + admin dist 104 = **1,784줄**의 정렬된 `sha256  path` 목록 (211,959 B) |
| raw ↔ 스탬프 정규화 차이 | raw 최초 `ff872353…` ↔ raw 클린 재빌드 `497335ac…`의 차이는 **api dist 3파일**(`app.mjs`·`index.mjs`·`routes/health.mjs`)의 빌드 스탬프 2토큰(`version=YYYYMMDD-HHMM`, `buildTime=ISO8601+09:00`)뿐 → 스탬프 정규화 후 **194/194 일치**, 결합 정규화 = 최초 빌드 raw. 최초·재빌드 모두 `commit=bfb2ed9` |
| 3계층(경로+스탬프 정규화) | api dist **58파일**의 빌드 루트 절대경로 토큰(`/workspace/.tmp/d03_r5g/dart`)을 `<BUILD_ROOT>`로 치환 + 스탬프 2토큰 정규화(admin dist 경로 의존 0). `manifest-contract-check.json` **allPass true · errors []** |
| 소스 트리 지문 (1,486파일) | **`da6d467a4ccec3768155b9b953f183029e3af877f753fbff4a62a6835ff60ddf`** (`results/source-files-final.sha256`, 최초=최종) |
| api dist 지문 (194파일) | 최초 빌드 raw `183ea3c183b968dfd881d9bba29642eda9b7366dd72f4043e576689736a7217f` · 클린 재빌드 raw **`c90d42fea119564372d70d3ada6c230de52a7d2500faefb1d9591168371601d6`** (`results/api-dist-files-final.sha256`) — R4-G 192파일 + R5-C가 `build.mjs` 엔트리로 노출한 `correction-history-snapshot.mjs`/`.map` 2파일 |
| admin dist 지문 (104파일) | **`48f0ac02dd6f90942a48b5869b761fc8e473fa74d3a96ae052e4726be2c0b02a`** (`results/admin-dist-files-final.sha256`, 최초=최종) |
| **최종 누적 패치 (HEAD → 최종 R5-G)** | `d03-p2r5-g-final-integrated-20261229/cumulative-r5-from-head.patch` — **91파일** · 1,704,874 B · **`9dd8e96f9036fa3979b02489882457c6bfa530fc3e8685967ee6b8f17c011158`** |
| R4-G 기준 델타 패치 (R4-G → 최종 R5-G) | `d03-p2r5-g-final-integrated-20261229/r5-delta-from-r4g.patch` — **16파일** · 214,516 B · **`89930cfc88a67a18d2d8901d1a2e0edb16019bf215148494c24d7fd9e7c3d208`** |
| R5-A 단독 패치 (R4-G → R5-A) | `d03-p2r5-a-finance-auth-20261229/r5a-from-r4g.patch` — 9파일 · 120,142 B · `ae86b8a69a52f6bc7492b844de5417fe70561873fc289f8d04e096deb63426ca` |
| R5-B 단독 패치 (R4-G → R5-B) | `d03-p2r5-b-admin-array-w2-20261229/r5b-from-r4g.patch` — 1파일 · 20,257 B · `2e17df1d9361e050f8a5559f7b512c4dc3a2011ac92b491b38bebf2f06b45686` |
| R5-C 단독 패치 (R4-G → R5-C) | `d03-p2r5-c-history-restore-20261229/r5c-from-r4g.patch` — 7파일 · 74,366 B · `480466de55c9a54ba1ae3c2696441705358a05fd2fc20a4a865f698de099601b` |
| 입력 R4-G 누적 패치 (HEAD → R4-G) | `d03-p2r4-g-final-integrated-20261229/cumulative-r4-from-head.patch` — 88파일 · 1,581,743 B · `91e1613eb8786f1010fe2878ce71c0a69363c34608b1cad2108d8af36eb88c04` (R4 게시물 `e201034f…`의 동결 입력, 무수정) |
| 제품 기준선 (읽기 전용) | `rhk103/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` · tree `95eee996c889d0c798efe51148efaf2d13bf49b8` — **이 게시 작업으로 변경 0** |
| 승인 상태 | **`approval_issued: false`** (기술 승인·제품 반영·릴리스 승인 없음) |

**지문 재계산 방법**: `results/final-single-fingerprint-final.manifest.sha256` 파일을 받아 `sha256sum` → `497335ac…`이어야 합니다. 최초 빌드 매니페스트(`…-first.manifest.sha256`)와 스탬프 정규화 매니페스트(`…-normalized.manifest.sha256`)의 `sha256sum` → `ff872353…` (= 최초 빌드 raw). 경로+스탬프 정규화 매니페스트(`…-pathstamp-normalized.manifest.sha256`) → `17429fc2…`. 매니페스트는 소스(무접두) + `api-dist/` + `admin-dist/` 경로의 1,784줄이며 `manifest-contract-check.json` **allPass true · errors []**입니다(줄 수·바이트·정렬·재구성 일치 확인).

**패치 적용 확인(보고서 기록)**: `cumulative-r5-from-head.patch`는 제품 HEAD `2d06f523`의 깨끗한 `git archive`에서 `git apply --check` rc 0 → 적용 후 `diff -rq` 0줄. `r5-delta-from-r4g.patch`는 R4-G 아카이브에서 같은 방식으로 `diff -rq` 0줄. 통합 순서는 HEAD archive(1,440) → R4-G 누적(88) → R5-A(9) → R5-B(1) → R5-C(7), 텍스트 충돌 0 · 수동 병합 0 · `routes/admin/shared.ts`는 `git merge-file` 3-way 결과와 바이트 동일. 최종 추적 **1,486파일**, HEAD 대비 변경 **91파일**(R4 88 + R5 신규 3: `lib/correction-history-snapshot.ts`, `d03-r5a-financial-cell-authority.test.mjs`, `d03-r5c-history-restore.test.mjs`).

---

## 2. 6폴더 구성과 핵심 결과 요약

| # | 폴더 | 트랙 | 파일 수 | 바이트 | 판정 |
|---:|---|---|---:|---:|---|
| 1 | `d03-p2r5-a-finance-auth-20261229` | **R5-A** — 금융정보 물리 셀·공급 권한 분리 (`EXT-R4-02~06`, `ZD-01~12`·`PA-01~08`·`R4-04-A~C`·`C1C2-01~06`) | 39 | 940,561 | PASS |
| 2 | `d03-p2r5-b-admin-array-w2-20261229` | **R5-B** — 관리자 배열 신원 1:1 대응표·혼합 배열 계약·legacy 400 계약 (`EXT-R4-07~09`, `W2-01~16`) | 181 | 7,652,095 | PASS |
| 3 | `d03-p2r5-c-history-restore-20261229` | **R5-C** — 정정 이력 스냅샷 신뢰성·복원 범위 (`EXT-R4-10~12`·`EXT-R4-M04`, `H-01~14`) | 51 | 1,802,211 | PASS |
| 4 | `d03-p2r5-d-evidence-lineage-20261229` | **R5-D** — 증거·지문 독립 재계산 및 변이 계보 정리 (`EXT-R4-01`·`EXT-R4-13~17`·`M01~M05`) | 45 | 1,103,170 | COMPLETED |
| 5 | `d03-p2r5-g-final-integrated-20261229` | **R5-G** — 최종 단일 지문 통합 + 실 PG18.7 DB54 · 변이 33건 전수 재실행 · `FINAL-GATE-MATRIX.json` G01~G25 | 448 | 18,383,167 | COMPLETED |
| | **증거 5폴더 합계** | | **764** | **29,881,204** | |
| 6 | `d03-p2r5-audit-pack-20261229` | **감사 팩** — `00-AUDIT-INDEX.md` · `01-AUDIT-SUMMARY.json` · `SHA256SUMS.txt` | 3 | (아래 체크섬) | — |
| | **패키지 총계** | | **767** | | |

각 폴더의 자세한 내용은 첫 번째 진입 파일(`00-*-REPORT.md` / `00-R5C-HISTORY-RESTORE-REPORT.md` / `00-R5D-EVIDENCE-REPORT.md`)에 있습니다. 폴더별 `SHA256SUMS.txt` 항목 수는 **38 / 180 / 50 / 44 / 447**(합 759, 자기 제외 비순환)이며 게시 전 `sha256sum -c` 전건 OK를 확인했습니다.

### R5-A — `d03-p2r5-a-finance-auth-20261229/` (`00-R5A-REPORT.md`)
- 대응 지적: `v8.35` **`EXT-R4-02` (BLOCKER)** · **`EXT-R4-03` (BLOCKER)** · **`EXT-R4-04` (MAJOR)** · **`EXT-R4-05` (MAJOR)** · **`EXT-R4-06` (MAJOR)** — §6~§11, §20~§21, §28~§30
- 패치 전 재현(R4-G 기준선): 신규 시험 30건 중 **3 PASS / 27 FAIL** — 감사 관찰값 그대로 재현(`results/pre-fix-repro.json`).
- 구조 교정 `r5a-from-r4g.patch` (9파일 = `parse/*` 8 + 신규 시험 1 · 120,142 B · `ae86b8a6…` · +1,342/−155줄):
  - **EXT-R4-02**: `FinancialCellEvidence` 단일 증거 계약(논리 좌표·ROWSPAN/COLSPAN 소유권·정정 전/후 반전 허용·비고 열 제외·`AFTER_MISSING` 시 정정 전 승격 금지) → `issuance`·`funding`·`conversion`이 `CONFIRMED` 물리 셀 증거만 공급. ZC-07/08 → `{issuePrice:1387, newShares:1,441,961, fundingAmount:1,999,999,907}`(산술 정합), ZD-10 공란 → 전부 null.
  - **EXT-R4-03**: `financialAuthority = CONFIRMED | PRICE_CONFLICT_ONLY | UNRESOLVED | EXCLUDED`, `maySupplyFinancialFields=(=== "CONFIRMED")`. 가격 전용 후보는 `PRICE_CONFLICT_ONLY`로 공급 권한 없음, 앵커 2개 이상이면 후보 미연결, 충돌 검사 전용 근거는 `collectConflictOnlyTablePriceEvidence`로 분리(PR-Conflict 보류 유지).
  - **EXT-R4-04**: `compareEventIdentity` 수치(주식수·운영자금·총액)는 보조 근거 — 복합 교차검증 또는 `주식수×가격=조달금액` 산술 ±1% 정합일 때만 SAME, 단일 수치 일치는 `SAME_EVENT_UNPROVEN_NUMERIC`, 클러스터 내부 검증(충돌 `contradiction-inside-event-group`, 비완전 연결 `numeric-only-identity-unproven`·`unproven-bridge-member`, 그룹 2개 이상 `ambiguous-multiple-correction-event-groups`).
  - **EXT-R4-05**: 머리글 폭·셀 수 불일치 시 라벨→그룹 경로, 그룹 밖 잔여 셀(비고) 제외, AFTER 유효 숫자 없으면 `AFTER_MISSING`(null).
  - **EXT-R4-06**: `correctionSectionOf`의 `sectionId`(`heading-line:<i>`) 보존, C1도 C2와 동일하게 같은 절+같은 증권 역할 표끼리만 사건 그룹 검증, 표 내부 `정정사항` 표제는 비교 머리글 앞줄일 때만 인정, 증권 역할 미상 C1 표는 `CURRENT_EVENT`이되 `financialAuthority=UNRESOLVED`.
- 사후: **신규 30/30 PASS** · 지정 회귀 ZC 18/18 · ZB/FB 22/22 · ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · 렌더 골든 14/14 diff 0 · 실공시 골든63 **changedDocs 0 · changedFields 0** · `parser-root-cause` 17/17 · 전체 `node --test` 1,447(1,386P/59F/2S, 신규 실패 0) · 신규 변이 **15/15 KILLED**(원복 확인) · `M1·M18·M7` 동등 fixture **9/9 PASS** (동결 원본 무수정).

### R5-B — `d03-p2r5-b-admin-array-w2-20261229/` (`00-R5B-REPORT.md`)
- 대응 지적: `v8.35` **`EXT-R4-07` (BLOCKER)** · **`EXT-R4-08` (MAJOR)** · **`EXT-R4-09` (MAJOR)** — §12~§15, §28~§30
- 패치 `r5b-from-r4g.patch` (1파일 `artifacts/api-server/src/routes/admin/shared.ts` · +175/−33 · 20,257 B · `2e17df1d…`).
- 패치 전(R4-G): **17/32 케이스 · 123/157 단언** (W2-01~12 중 11 FAIL, W2-13~16 0/4) → 패치 후: **32/32 케이스 · 157/157 단언 PASS** (W-01~16 16/16 81/81 + W2-01~12 12/12 58/58 + W2-13~16 4/4 18/18).
  - **EXT-R4-07**: 초안 처리 전 `ResolvedIdentityBinding{baselineId, storedId, basis: "EXACT"|"LEGACY_UNIQUE_NAME"}` 1:1 대응표 선확정 → 이름 fallback으로 소비한 사본 행 재추가 0·삭제 미반영 0. `AMBIGUOUS_LEGACY_NAME`(동명 키 사본 2개+)·`MULTIPLE_BASELINES_FOR_STORED_ITEM`(두 기준선→한 사본)·키 채택·동명 키 사본 신규 행 `AMBIGUOUS_EXISTING_ITEM` 400.
  - **EXT-R4-08**: `identityResolverFor(path)` 업무 경로 계약 우선 → 비객체 원소 혼합 시 `MIXED_ARRAY_ELEMENT` 400(통째 대체 우회 차단), 신규 키·통째 초안 경로도 동일 신원 검사(`DUPLICATE_ARRAY_IDENTITY`·`UNRESOLVED_ARRAY_IDENTITY`·`ARRAY_CONTRACT_VIOLATION`).
  - **EXT-R4-09**: legacy `400 AMBIGUOUS_EXISTING_ITEM` 계약을 코드 주석·보고서 §2.3에 명시하고 400 안내문에 해결 경로(원천에서 기존 행 편집 / 별도 신규는 다른 `allocationRowKey`) 추가, 3개 HTTP 진입점(reports·power-map disclosure·backfill) 동등 검증(W2-12).
- 회귀: `r3b_verify` 22/22·104/104 · `r2b_verify` 26/26·111/111 · `F6` 51/51 · `F1` 76/76 · `unit-admin` 358/358 · Chromium 신규 20/20 + r4b 20/20 + r3b 15/15 · 변이 **8/8 KILLED** · 전건 원복.

### R5-C — `d03-p2r5-c-history-restore-20261229/` (`00-R5C-HISTORY-RESTORE-REPORT.md`)
- 대응 지적: `v8.35` **`EXT-R4-10` (BLOCKER)** · **`EXT-R4-11` (MAJOR)** · **`EXT-R4-12` (MAJOR)** · **`EXT-R4-M04` (MINOR)** — §15~§19, §30.3
- 패치 `r5c-from-r4g.patch` (7파일 = 신규 `lib/correction-history-snapshot.ts` + `routes/admin/{shared,reports,power-map}.ts` + `dart-admin/src/pages/reports/detail.tsx` + `build.mjs` 엔트리 + 신규 시험 · 74,366 B · `480466de…`). **DB 스키마 DDL 0건** — 전용 열 도입은 `SCHEMA-CHANGE-PROPOSAL.md`로 분리(미실행).
- 패치 전(R4-G): **H-01~14 0/14 · 48/109 단언** → 패치 후: **14/14 PASS · 113/113 단언** (실 PG18.7 55448 · HTTP 141콜 · egress 0 · 57014 0 · deadlock 0).
  - **EXT-R4-10**: 기존 `corrected_extracted` jsonb에 버전 봉투 v2(`__d03CorrectionHistory:2`, `submittedDraft`, `afterStored`, `source`, `operation`, `restoreOfCorrectionId`) 기록 — 이력 INSERT를 저장 뒤로 옮겨 같은 tx 저장 직후 재조회값을 `afterStored`에 캡처. `DIRECT_SNAPSHOT`만 복원, 레거시(`NEXT_BEFORE_INFERRED`·`CURRENT_INFERRED`)·깨진 봉투(`UNVERIFIED`)는 **409 `RESTORE_SNAPSHOT_UNVERIFIED`**. `CHAIN_VERIFIED`는 입증 근거가 없어 단정하지 않음.
  - **EXT-R4-11**: 복원은 요청 ID 1건을 business key(disclosureId / receiptNo)로 직접 조회 — 200건 창·정렬 불일치 해소, 순서 `(created_at, id)`.
  - **EXT-R4-12**: `restoreCorrectionId` absent/valid/invalid 분리 — 형상 오류(문자열·소수·null·bool·0·음수 등)는 **400 `INVALID_RESTORE_CORRECTION_ID`**, 없는 ID·다른 보고서 ID **404 `RESTORE_CORRECTION_NOT_FOUND`**, 원천 불일치 **409 `RESTORE_SOURCE_MISMATCH`**, 동일 저장본 **400 `RESTORE_NO_CHANGE`**.
  - **EXT-R4-M04**: 관리자 이력 카드에 `실제 저장 스냅샷` / `추정 근거 · 복원 불가` 배지·근거 문구·변경 항목 라벨·버튼 비활성·정책 안내문.
- 사후: 단위 시험 **11/11** · Chromium 관리자 E2E **25/25**(console error 0) · 변이 **10/10 KILLED**(원복 후 H 113/113·단위 11/11).

### R5-D — `d03-p2r5-d-evidence-lineage-20261229/` (`00-R5D-EVIDENCE-REPORT.md`)
- 대상: `v8.35` **`EXT-R4-01`** · **`EXT-R4-13`~`17`** · **`M01`~`M05`** — 읽기 전용 증거 보완(제품 코드·시험·PG·운영 DB·GitHub 변경 0).
- **`EXT-R4-01`**: R4 5폴더 **601파일 / 596체크섬 항목 / 증거 4폴더 21,748,810 B — 596/596 실제 바이트 SHA-256 일치** · 결합 매니페스트 3종 1,779줄·211,348 B 재검증 · **1,779 실파일 독립 재구성**(제품 HEAD archive + cumulative-r4 → api/admin 빌드: 소스 1,483/1,483 raw 일치 · admin 104/104 raw · api raw 134/192 + 정규화 192/192 · 경로 의존 58파일 재현 → 결합 지문 `b2e95fb7…`(최초 raw)·`5579b449…`(최종 raw) 정확히 일치).
- **`EXT-R4-13`·`16`**: 등록 변이 127건 영향도 매트릭스 — **127 = 기존 105 + R4 신규 22** · R5-G 재실행 확정 **122**(Tier1 59·Tier2 42·Tier3 21) · 동결·재설계 분리 **3**(M1·M18·M7) · 제외 근거 **2**(M228-12·M228-12S).
- **`EXT-R4-14`**: DB54 변경 시그니처 2건 업무 영향 비교표 — ① `admin-power-map-api` 비결정 모드 반복(업무 변경 없음) ② `admin-reports-api` 200→400 `AMBIGUOUS_EXISTING_ITEM`(R5-B `EXT-R4-09` 검토 대상).
- **`EXT-R4-15`**: `admin-power-map-api` 대량 응답 누락·대표 근거 비결정성 **OPEN 유지**(모드 A/B 관측 이력, 조사 8항목, 금지 해법).
- **`EXT-R4-17`**: `8b1ba61c…` = R4-A runner의 colon-format·스탬프 정규화 dist 스냅샷 지문 — 독립 재구성에서 정확히 재현(원복 실패 아님), 연결표 6시점·계약 규칙 L1~L7.
- **`M01`~`M05`**: G21 명칭 충돌 구분표 · `--test-force-exit` 등록 목록 검사 스크립트 · 3단계 지문 명칭 · 정리 직전 vs 실행 중 자원 구분(M04는 R5-C 소관).

### R5-G — `d03-p2r5-g-final-integrated-20261229/` (`00-R5G-INTEGRATED-REPORT.md`, `FINAL-GATE-MATRIX.json`)
- 통합: 제품 HEAD `2d06f523` 깨끗한 `git archive`(1,440파일) → R4-G 누적 88 → R5-A 9 → R5-B 1 → R5-C 7. 전 단계 `git apply --check` rc 0, **텍스트 충돌 0 · 수동 병합 0**, `shared.ts` 3-way 병합 바이트 동일. HEAD 대비 변경 **91파일**(R5 신규 3파일), 최종 추적 **1,486파일**, DDL 0.
- 최종 지문: raw 최초 `ff872353…` / raw 클린 재빌드 `497335ac…` / 스탬프 정규화 `ff872353…` (= 최초 raw) / 경로+스탬프 정규화 `17429fc2…` · 1,784파일 = 소스 1,486 + api dist 194 + admin dist 104 · `manifest-contract-check allPass`.
- 정적·빌드: 루트 `tsc --build`·루트/api/admin `tsc --noEmit` 전부 exit 0(0B) · api build 194파일 · admin build 104파일.
- 전체 `node --test` (4분할, **`--test-force-exit` 미사용**): **1,458 tests · 1,397 PASS · 59 FAIL · 2 SKIP** (= R4-G 1,417 + R5-A 30 + R5-C 11) — 실패 59건 이름 multiset R4-G와 **diff 0**(신규 0·해소 0). `check_force_exit_registry.py` **ok=true**(등록 시험파일 211==211, 선언 시험 누락 0).
- 실 PG18.7 `DB54` 51파일: **372 tests · 319 PASS · 52 FAIL · 1 SKIP** · **`dart-template 72/72 PASS`** · 실패 이름 52 동명·신규 0·해소 0 · 시그니처 **동일 51 · 변경 1**(§4의 `EXT-R4-15` 반복 모드). 51개 TAP 로그 전체 57014/deadlock 0, 보존된 최종 배치 서버 로그 ERROR 0(정상 종료 FATAL 1).
- 지정 회귀: **R5-A 30/30** · **ZC 18/18** · **ZB/FB 22/22** · **ZA 10/10** · **P2-A 18/18** · **PX 4/4** · **P2-C 36/36** · **P1-D 14/14** · **R1-B 6/6** · 렌더 골든 14/14 diff 0 · `parser-root-cause` 17/17 · `parse-golden-corpus` 3/4(기존 88건 불일치 동일) · R5-C 단위 11/11 · **골든63 changedDocs 0 · changedFields 0**.
- 관리자·통합: **W + W2 32/32 · 157/157** · **H-01~14 14/14 · 113/113** · `unit-admin` **358/358** · `r3b_verify` 22/22·104/104 · `r2b_verify` 26/26·111/111 · `F6` 51/51 · `F1` 76/76 · Chromium **identity 20/20 · history 25/25 · R4-B 회귀 20/20 · R3-B 회귀 15/15**(console error 0, 대표 스크린샷 `d03-r5g-admin-final.png`).
- 변이(최종 단일 트리에서 **전수 재실행**): **R5-A 15/15 + R5-B 8/8 + R5-C 10/10 = 33/33 KILLED · SURVIVED 0 · NOT_APPLIED 0** · 전건 원복(소스 sha·정규화 dist 기준선 일치) · 원복 뒤 클린 재빌드 raw `497335ac…`·정규화 `ff872353…`.
- **127건 매트릭스**: 실제 R5 통합 변경 파일(`r5-delta-from-r4g.patch` 16파일) 기준 재산출 — **RERUN_REQUIRED 122**(Tier1 59·Tier2 42·Tier3 21) + FROZEN 3 + EXCLUDED 2. **122건은 R5-G에서 재실행하지 않음(투명 표기, §4.2)**.
- `FINAL-GATE-MATRIX.json` **G01~G25 25/25 PASS** (`generatedAt 2026-12-29T20:29:27+09:00`).
- 경계·정리: `/workspace/dart` HEAD·tree·status 무변경 · 동결 5폴더 `sha256sum -c` FAILED 0 · 입력 패치 4종 sha 일치 · PG 종료·포트 55449 FREE · 임시 루트 `/workspace/.tmp/d03_r5g` 삭제 완료 · 운영 DB·외부 수집·실 텔레그램·AI 호출·GitHub 쓰기·IAAS 접촉 0.

---

## 3. v8.35 지적(`EXT-R4-01`~`17` · `EXT-R4-M04` · `M01`~`M05`) 해소 매핑

| ID | v8.35 심각도·요지 | 이번 R5 반영 | 대표 증거 | 상태 |
|---|---|---|---|---|
| `EXT-R4-01` | MAJOR — 5폴더 전체 재해시·지문 매니페스트·1,779파일 독립 재구성 | R5-D 601파일/596항목 596/596 실제 바이트 일치 · 매니페스트 3종 재검증 · 1,779 실파일 독립 재구성(소스 1,483/1,483·admin 104/104·api 134/192 raw + 192/192 정규화, 58 경로 의존) → `b2e95fb7…`·`5579b449…` 재현 | R5-D `results/verify-r4-package.json`, `verify-fingerprint-manifests.json`, `reconstruction-compare.json` | **완료** |
| `EXT-R4-02` | BLOCKER — 금융정보 물리 셀 단일 증거 계약 | R5-A `FinancialCellEvidence` · 반전 정정표·ROWSPAN/COLSPAN·비고 제외·`AFTER_MISSING` | ZD-01~12 · `MUT-R5A-01~05/14` KILLED | **해소(PASS)** |
| `EXT-R4-03` | BLOCKER — 후보 역할과 금융 공급 권한 분리 | R5-A `financialAuthority` 4분류 · `maySupplyFinancialFields` · `collectConflictOnlyTablePriceEvidence` | PA-01~08 · `MUT-R5A-06~08` KILLED | **해소(PASS)** |
| `EXT-R4-04` | MAJOR — 단일 수치 정체성만으로 동일 사건 확정 금지 | R5-A `compareEventIdentity` 수치 보조 근거(복합·산술 교차검증) · `SAME_EVENT_UNPROVEN_NUMERIC` · 클러스터 내부 검증 | R4-04-A~C · `MUT-R5A-09/10` KILLED | **해소(PASS)** |
| `EXT-R4-05` | MAJOR — 폭 불일치·유일 숫자의 AFTER 자동 승격 차단 | R5-A 머리글 폭/셀 수 불일치 시 라벨→그룹 경로 · 잔여 비고 제외 · AFTER 공란 null | ZD-03/04/05/10 · `MUT-R5A-05` | **해소(PASS)** |
| `EXT-R4-06` | MAJOR — C1 절 경계와 C2 그룹 검증 비대칭 | R5-A `correctionSectionOf` sectionId · C1도 C2 규칙 · 표 내부 표제 비교 머리글 앞줄만 | C1C2-01~06+03b · `MUT-R5A-11~13` | **해소(PASS)** |
| `EXT-R4-07` | BLOCKER — 기준선↔저장 원본 1:1 신원 대응표 | R5-B `ResolvedIdentityBinding` 선확정 · 재추가 0·삭제 미반영 0 · 모호성 명시 400 | W2-01~16 32/32·157/157 · `R5B-MUT-01/02/03/07/08` | **해소(PASS)** |
| `EXT-R4-08` | MAJOR — 혼합 배열 우회 차단·업무 경로 계약 우선 | R5-B `identityResolverFor(path)` 우선 · `MIXED_ARRAY_ELEMENT` 400 · 신규 키/통째 경로 계약 | W2-13/14 · `R5B-MUT-04/05` | **해소(PASS)** |
| `EXT-R4-09` | MAJOR — legacy `400 AMBIGUOUS_EXISTING_ITEM` 호환 계약 | R5-B 400 안내문에 해결 경로 추가 · 3개 HTTP 진입점 동등 검증(200 복구 포함) | W2-12 · 보고서 §1.3 · `R5B-MUT-06` | **해소(PASS)** |
| `EXT-R4-10` | BLOCKER — 추정값 스냅샷 표기·복원 제거 | R5-C 무DDL 버전 봉투 v2 · `DIRECT_SNAPSHOT`(저장 직후 재조회)만 복원 · 레거시 409 `RESTORE_SNAPSHOT_UNVERIFIED` | H-01~14 14/14·113/113 · 단위 11/11 · `MUT-R5C-02/03/04/07/08/09` | **해소(PASS)** |
| `EXT-R4-11` | MAJOR — 이력 조회/복원 범위·정렬 불일치 | R5-C 요청 ID 1건 business key 직접 조회 · 순서 `(created_at, id)` 일치 | H-04~08 · `MUT-R5C-10` | **해소(PASS)** |
| `EXT-R4-12` | MAJOR — `restoreCorrectionId` 형상 오류 → 일반 정정 | R5-C absent/valid/invalid 분리 · `INVALID_RESTORE_CORRECTION_ID` 400 · 404/409 명시 코드 | H-10/11/14 · `MUT-R5C-01/05/06` | **해소(PASS)** |
| `EXT-R4-13` | MAJOR — 127건 변이 영향도 매트릭스 | R5-D 매트릭스 산출 → R5-G 실제 통합 변경파일(16) 기준 재산출 · 122/3/2 · 122건 미재실행 투명 표기 | `mutation-impact-matrix.json`, `mutation-impact-matrix-r5g-status.json`, `r5g-rerun-scope.json` | **완료(122 미재실행 공개)** |
| `EXT-R4-14` | MAJOR — DB54 변경 시그니처 2건 업무 영향 | R5-D 비교표 → R5-G 재실행: 동일 51·변경 1(기존 비결정 모드 A 반복) · `admin-reports-api`는 시그니처 동일 | `db54-changed-signature-impact.json`, `db54-failure-signatures-vs-r4g.json` | **완료** |
| `EXT-R4-15` | MAJOR/OPEN — `admin-power-map-api` 대량 응답 비결정 | **OPEN 유지** — R5-D 추적표 · R5-G 모드 A(`assert.ok(edge)`) 반복, 업무 변경 아님 · 원인 미확정 | `open-tracker-ext-r4-15.json`, `db54-failure-signatures-vs-r4g.json` | **OPEN** |
| `EXT-R4-16` | (매트릭스 계보) 127건 영향도 | R5-D §2 · R5-G G24 | `mutation-impact-matrix.json` | **완료** |
| `EXT-R4-17` | MAJOR — 변이 기준선·원복·최종 빌드 지문 연결 | R5-D `8b1ba61c…` = R4-A runner colon-format·스탬프 정규화 dist 스냅샷 지문 독립 재현 · 계약 L1~L7 | `fingerprint-linkage-contract.json` | **완료** |
| `EXT-R4-M04` | MINOR — 관리자 화면 스냅샷 배지·문구 | R5-C `detail.tsx` `실제 저장 스냅샷` / `추정 근거 · 복원 불가` 배지·문구·버튼 비활성·안내문 | Chromium history 25/25 · `d03-r5c-admin-01/02/03` PNG | **해소(PASS)** |
| `M01` | MINOR — G21 명칭 충돌 구분 | R5-D `gate-g21-naming-map.json` — 회차+객체명 병기 규칙 | R5-D `results/gate-g21-naming-map.json` | **완료** |
| `M02` | MINOR — `--test-force-exit` 누락 방지 검사 | R5-D 검사 스크립트 → R5-G 211파일·1,458건 `ok=true` | `force-exit-registry-check.json` | **완료** |
| `M03` | MINOR — 3단계 지문 명칭 | R5-D `fingerprint-three-level-naming.json` · 계층 이름 병기 규칙 | R5-D `results/fingerprint-three-level-naming.json` | **완료** |
| `M05` | MINOR — 정리 직전 vs 실행 중 최대 자원 구분 | R5-D `resource-peak-vs-precleanup.json` — 명칭·성격 구분 | R5-D `results/resource-peak-vs-precleanup.json` | **완료** |

---

## 4. 투명 공개 — 미재실행 · 정책 대기 · 잔여 항목

감사가 과대평가되지 않도록, **하지 않은 것과 결정되지 않은 것, 실패 경로가 바뀐 것을 먼저** 적습니다.

### 4.1 `EXT-R4-15` — `admin-power-map-api` 대량 응답 비결정 **OPEN 유지**

- 대상 시험: `test/admin-power-map-api.test.mjs` — 「세력지도 대량 응답은 근거 전문을 생략하고 선택 시 전체 근거를 복원한다」
- **OPEN 유지** — 두 모드 관측 4회째: R3-G 최초 **모드 A**(관계 자체가 조회되지 않음, `assert.ok(edge)` falsy), R3-G repeat·R4-G **모드 B**(대표 근거 제목 `'유상증자 대량 근거 100' !== '… 501'`), **R5-G 모드 A**(`assert.ok(edge)` falsy). R5-D가 모드 A/B·조사 8항목·금지 해법(업무 의미 확정 전 정렬 임의 추가로 501만 맞추지 않음)을 `results/open-tracker-ext-r4-15.json`에 등록했습니다. R5-G DB54 시그니처 비교에서도 이 1건만 R4-G와 변경(동명·기존 비결정 모드 반복, 업무 변경 아님). 원인은 아직 미확정입니다.
- R5-B는 power-map 응답의 대량 근거 생략 로직을 변경하지 않았습니다(대상 범위는 배열 신원 병합·legacy 400).
- 증거: `d03-p2r5-d-evidence-lineage-20261229/results/open-tracker-ext-r4-15.json` · `d03-p2r5-g-final-integrated-20261229/results/db54-failure-signatures-vs-r4g.json` · `results/db54-final/admin-power-map-api.test.mjs.log`

### 4.2 127건 변이 매트릭스 — **122건 미재실행** 투명 표기

- R5-G는 **이번 라운드 신규 변이 33건만 전수 재실행**했습니다(R5-A 15 + R5-B 8 + R5-C 10 = 33/33 KILLED).
- R5-D/R5-G 매트릭스 **127 = RERUN_REQUIRED 122**(Tier1 DIRECT_R4 59 · Tier2 DIRECT_R5 11 + DIRECT_R5_SCOPE 31 = 42 · Tier3 상류 11 + 하류 10 = 21) + **FROZEN_REDESIGN_SEPARATE 3**(M1·M18·M7) + **EXCLUDED_WITH_BASIS 2**(M228-12·M228-12S).
- **RERUN_REQUIRED 122건은 R5-G에서 재실행하지 않았습니다.** R3-G/R4-G 라운드 실측을 승계하며(R4-A 15·R4-B 7은 R4-G에서 전수 재실행된 값), 이번 라운드 실행분은 신규 33건뿐입니다. 브리프 gate 8이 요구한 것은 신규 33건 전수 재실행 + 매트릭스 갱신·미재실행 투명 표기였습니다.
- 동결 3건(M1·M18·M7)은 동결 픽스처·기대값 무수정 보존이며, R5-A가 동등 fixture 9종(`M1-CURRENT/OTHER/MUT`·`M18-CURRENT/REVERSED/REMARK`·`M7-REACH/DUP/POS`)을 추가해 **9/9 PASS**를 기록했습니다(기존 기대 변경 PASS 금지).
- 증거: `d03-p2r5-g-final-integrated-20261229/results/mutation-impact-matrix-r5g-status.json` · `results/mutation-impact-matrix.json` · `d03-p2r5-d-evidence-lineage-20261229/results/r5g-rerun-scope.json`

### 4.3 DB54 `--test-force-exit` **미사용**과 장수명 타이머 하네스 (`r5g_timer_unref.mjs`)

- 전체 `node --test`는 `--test-force-exit`를 **쓰지 않았고**(등록 시험파일 211==211, 선언 시험 누락 0 — `results/force-exit-registry-check.json` `ok: true`), DB54 배치 러너도 이 플래그를 제거했습니다.
- 대신 `dist/app.mjs`가 모듈 로드 시 만드는 **60초 이상 장수명 타이머**(`routes/admin/power-map.ts`의 90초 `runDailySafeEntityAutoMerge` setTimeout — setInterval 쪽은 이미 `.unref()`됨 — 및 관리자 인증코드 캐시 만료 setTimeout 약 600초)가 시험 종료 후에도 프로세스를 붙잡아 종료가 늦어지는 문제를, **테스트 하네스 전용 preload `scripts/r5g_timer_unref.mjs`로 60초 이상 타이머만 `unref()`**해 해결했습니다.
- `unref`는 이벤트 루프를 붙잡지 않게 할 뿐 타이머 취소·시험 건너뛰기가 아니며(프로세스가 60초 이상 살면 그대로 발화), 시험 등록·실행은 전수입니다. **제품 소스는 수정하지 않았습니다.** unref 기록 70건(`logs/db54-timer-unref.jsonl`: 90초 1건·600초 interval 1건·약 600초 setTimeout 68건).
- 증거: `d03-p2r5-g-final-integrated-20261229/scripts/r5g_timer_unref.mjs` · `logs/db54-timer-unref.jsonl`

### 4.4 DB54 배치 러너 **서버 로그 최종 10파일 보존 한계**

- 배치 러너가 tag당 `postgres-server.log` 1개를 덮어써 **최종 배치(3배치째, 10파일)의 `postgres-server.log` 1개만 보존**됩니다. 그 로그에서 57014 **0** · `deadlock` **0** · `ERROR` **0** · `FATAL` 1(pg_ctl fast stop에 의한 `57P01 terminating connection`, 정상 종료).
- 나머지 41파일은 서버 로그 원문 증거가 없으며, **51개 TAP 로그 전체에서 `57014`/`deadlock` 문자열 0건**과 `timedOut` 0으로 확인했습니다.
- 증거: `d03-p2r5-g-final-integrated-20261229/results/db54-final/postgres-server.log` · `results/db54-final/state.json`

### 4.5 스크립트 복사본 계약 갱신 — **단언 7개 블록(4개 스크립트)** · 보고서 표기 "6건" 불일치 공개

- R5-C의 DB `corrected_extracted` 버전 봉투(v2)·`afterStoredBasis` enum 변경에 따라, **산출물 복사본 스크립트에서만** 구 계약 단언을 새 계약으로 바꿨습니다(제품·시험 파일 무수정). 갱신 지점은 실제 grep 기준 **4개 스크립트 7개 단언 블록**입니다:
  - `scripts/r5g_verify_w.mjs` **3개** — W-11 이력 GET `afterStoredBasis === "DIRECT_SNAPSHOT"` · W-11 복원 이력 3건째 DB 봉투 v2(`__d03CorrectionHistory:2`, `operation:"RESTORE"`, `restoreOfCorrectionId`, `submittedDraft=S1`, `afterStored=S1`) · W-12 동일 봉투 확인. API 응답 `correctedExtracted`/`submittedDraft`가 종전 동일하게 S1임을 함께 확인.
  - `scripts/r3b_verify.mjs` **1개** — E-01 DB `corrected_extracted` 봉투 계약(`operation:"EDIT"`, `source:"disclosure"`, `submittedDraft=요청 초안`, `afterStored=저장 직후 정본`).
  - `scripts/r2b_verify.mjs` **1개** — R2B-07-01a DB 봉투 계약 확인.
  - `scripts/r4g_admin_browser.mjs` **2개** — W-11/W-12 GET 이력 `DIRECT_SNAPSHOT`·`submittedDraft` 확인 · 복원 이력 3건째 DB 봉투 v2 확인.
- **투명 고지**: R5-G 보고서 §10.1은 이 내역을 "**6건**"으로 표기하지만 나열된 산식(3+1+1+2)과 실제 grep은 **7개 단언 블록**입니다. 산식 불일치는 보고서 표기 오류이며, 실제 갱신 범위는 위 7개 블록입니다. 각 단언은 DB 봉투와 API 응답의 종전 동일성을 함께 확인하도록 바꿨고, 구 계약 단언 외 다른 회귀는 0입니다. 단언 수는 W+W2 157, r3b 104, r2b 111 그대로 유지.
- 증거: `d03-p2r5-g-final-integrated-20261229/scripts/{r5g_verify_w,r3b_verify,r2b_verify,r4g_admin_browser}.mjs` · `00-R5G-INTEGRATED-REPORT.md` §4.3·§4.6·§4.7·§5·§10.1

### 4.6 그 밖의 잔여·기존 상태 (R4-G 승계)

1. **기존 59 FAIL(전체 `node --test`)·52 FAIL(DB54)** — R4-G와 실패 이름·시그니처 diff 0(신규 실패 0). 기존 비게이트 실패의 업무 계약 판정은 확정하지 않았고 기대 갱신·게이트 편입 결정 대기입니다.
2. **`admin-reports-api` 「원문 대조 추출값 정정은…」 400 동작** — R5-B가 400 안내문에 해결 경로를 추가했지만 시험의 실패 지점은 상태코드 비교라 시그니처 동일(`400 !== 200`). 거부 자체는 유지됩니다.
3. **`parse-golden-corpus` 3/4(기존 88건 스냅샷 불일치)** — R4-G와 동일한 기존 상태, 변경 없음.
4. **R5-C 봉투 형상은 DDL이 아닌 기존 `corrected_extracted` jsonb의 버전 변경** — 봉투는 `lib/correction-history-snapshot.ts`가 유일 해석자이며 API 소비자는 변화 없음. 원시 DB 조회 스크립트·감사 도구가 `corrected_extracted`를 직접 읽을 때 신규 행은 봉투임을 알아야 합니다. 전용 열 도입은 `SCHEMA-CHANGE-PROPOSAL.md`로 분리(미실행, 운영 DDL 별도 승인).
5. **레거시 이력(봉투 없는 기존 행)은 복원 불가** — 과거 실제 저장값이 저장되지 않았으므로 추정값으로 복원하지 않는 의도된 보수적 계약(H-12). `CHAIN_VERIFIED`는 현재 스키마에 연속성 입증 근거가 없어 산출하지 않습니다.
6. **R5-A 한계 승계** — ① 동결본 M1·M18 계약 미복원(동결 무수정 보존, 동등 fixture 9종으로 검증) ② C1C2-01 문서 단위 복수 정상 사건의 최종 필드 선택 규칙은 범위 밖 ③ M7-DUP 복제 배정표의 `recipientDetails` 목록 중복 제거는 범위 밖 ④ 물리 셀 증거 우선 규칙은 정정표가 있는 문서에만 작동(기존 63건 골든 diff 0).
7. **R5-B 한계 승계** — 저장본의 손상 혼합 배열은 그 배열을 편집할 때만 400(`MIXED_ARRAY_ELEMENT`); 편집 외 경로의 손상 배열 정리는 범위 밖. 기존 사본 행과 새 초안 행의 자동 연결은 하지 않으며(명시적 `allocationRowKey` 또는 세력지도 원천 편집) 새 API 필드·UI 연결 절차 신설은 하지 않았습니다(정책 결정 사항).
8. **3계층 지문의 경로 의존성** — api dist 58파일이 빌드 루트 절대경로(`/workspace/.tmp/d03_r5g/dart`)를 포함합니다. 기록값은 해당 루트 빌드 기준이며 계층 3(경로+스탬프 정규화)으로 다른 경로 비교가 가능합니다. 다른 루트로의 R5-G 재빌드 교차 재현은 이번 라운드에서 하지 않았습니다(동일 세션 first/final 간 정규화 일치만 확인).
9. **R5-D의 독립 재구성은 R4-G 소스·빌드·지문 재현**이지 PG 실행·업무 의미 검증·운영 환경 무변경 증명이 아닙니다.
10. **운영 반영 없음** — 제품 저장소·GitHub·CI·배포·운영 DB 무접촉. 채택·업로드는 완료 보고 후 별도 단계입니다.

### 4.7 OPEN · 미확인

1. **`EXT-R4-15` OPEN** — `admin-power-map-api` 대량 응답 비결정(모드 A/B) 원인 확정·업무 영향 판정.
2. **R5-C 전용 열 도입(`SCHEMA-CHANGE-PROPOSAL.md`)** — 운영 DDL은 별도 승인·별도 작번.
3. **기존 52 FAIL(DB54)·59 FAIL(전체)·골든 88건 스냅샷 불일치** — 기존 상태 유지·판정 대기.
4. **임시 자원 상한 정책 범위** — R4-G 정리 직전 974,537,712 B 등 항목별 계측만 제출, 상한 적용 대상은 미확정(승인 사항).
5. **R5-G 보고서 §10.1 "6건" 표기와 실제 7개 단언 블록 불일치** — §4.5에 실측으로 공개.

---

## 5. 감사 요청 사항 (v8.36)

아래 관점에서 독립 검토 의견을 부탁드립니다. (권고·지적·질문 전부 환영)

1. **무결성**: §1·§3의 해시가 실제 파일과 일치하는지, `SHA256SUMS.txt` 비순환 검증(38/180/50/44/447)이 통과하는지, 최종 단일 지문 raw 최초 `ff872353…`·raw 클린 재빌드 `497335ac…`·스탬프 정규화 `ff872353…`·경로+스탬프 정규화 `17429fc2…`를 매니페스트에서 재계산해 일치하는지, 1,784줄 매니페스트 계약(`manifest-contract-check.json`)이 재현되는지.
2. **게이트 주장 대비 증거**: `FINAL-GATE-MATRIX.json` G01~G25 각 수치(91파일·api dist 194·admin dist 104·전체 1,458건 1,397P/59F/2S·DB54 319P/52F/1S·dart-template 72/72·R5-A 30/30·ZC 18/18·W+W2 32/32·157/157·H 14/14·113/113·unit-admin 358/358·r3b_verify 22/22·104/104·r2b_verify 26/26·111/111·F6 51/51·F1 76/76·Chromium 20/20+25/25+20/20+15/15·변이 33/33 KILLED)가 같은 폴더 `results/`·`logs/` 증거 파일과 대응하는지, 과장·누락이 없는지.
3. **R5-A·R5-B·R5-C·R5-D·R5-G 각 트랙의 교정이 v8.35 지적(`EXT-R4-01`~`17`·`EXT-R4-M04`·`M01`~`M05`)을 실제로 닫는지.** 특히 R5-A의 물리 셀 증거 계약(`FinancialCellEvidence`)·공급 권한 4분류 경계, R5-B의 1:1 신원 대응표와 legacy 400 계약(§4.5·R5-B §1.3), R5-C의 무DDL 봉투 v2·레거시 보수적 거부·`SCHEMA-CHANGE-PROPOSAL` 분리 판단이 타당한지.
4. **§4의 투명 공개(`EXT-R4-15` OPEN, 122건 미재실행, `--test-force-exit` 미사용과 하네스, DB54 서버 로그 10파일 보존 한계, 스크립트 계약 갱신 7개 블록·"6건" 표기 불일치, 잔여·정책 대기·OPEN 항목)의 분류가 정직하고 타당한지**, 누락된 잔여 결함·위험이 있는지.
5. **통합 패치(91파일)의 적용 결과·최종 지문이 재현 가능한지**, 운영 반영 전 추가로 필요한 검증이 무엇인지.

**보고서 형식 (요청)**: 기존처럼 **상세한 기술 감사 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성**해 주시고, **맨 마지막에 기계 검증용 요약 JSON 블록 하나(`approval_issued: false`)를 붙여** 주세요.

예시(마지막 블록):

```json
{
  "case_id": "D03-P2R5-FINAL-AUDIT-001",
  "audit_round": "v8.36",
  "approval_issued": false,
  "opinion": "…",
  "blockers": [],
  "majors": [],
  "minors": [],
  "infos": []
}
```

---

## 6. 회신 안내 — 의견 전용 (`approval_issued: false`)

- 이 감사 요청의 회신은 **감사 의견(opinion)**으로만 부탁드립니다. **승인·합격 판정은 요청하지 않았으며, AI는 승인 권한이 없습니다.** 승인 권한은 사용자 `HK` 단독이며, 제품 반영·운영 배포는 별도 승인 절차로 결정됩니다.
- 권장 회신 형식(자유롭게 조정 가능): 항목별로 **ID**, **심각도**(BLOCKER/MAJOR/MINOR/INFO 또는 해당 체계), **근거**(파일 경로·줄·해시), **재현 방법**, **질문·권고**. 맨 마지막 기계 검증용 요약 JSON 블록의 `approval_issued` 필드는 반드시 `false`로 두어 주세요.
- 이 문서 또는 `01-AUDIT-SUMMARY.json`의 어떤 필드도 승인을 뜻하지 않습니다.

---

## 7. 경로 · 커밋 고정 raw URL 안내

- **raw URL 템플릿**: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/<path>`
- **이 감사 팩** (`d03-p2r5-audit-pack-20261229/`):
  - `00-AUDIT-INDEX.md` (이 문서)
  - `01-AUDIT-SUMMARY.json`
  - `SHA256SUMS.txt` (위 2파일 비순환 체크섬)
- **증거 5폴더**: `d03-p2r5-a-finance-auth-20261229/` · `d03-p2r5-b-admin-array-w2-20261229/` · `d03-p2r5-c-history-restore-20261229/` · `d03-p2r5-d-evidence-lineage-20261229/` · `d03-p2r5-g-final-integrated-20261229/`
- 커밋 고정 예: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/d03-p2r5-audit-pack-20261229/01-AUDIT-SUMMARY.json`
- `01-AUDIT-SUMMARY.json`의 `key_files[].raw`와 `folders[].entry_raw`에 모든 핵심 진입 파일의 커밋 고정 raw 경로가 기록돼 있습니다(`<COMMIT_SHA>` 치환).

`<COMMIT_SHA>`에는 `hk` 전달 메시지의 40-hex 커밋 SHA를 사용해 주세요(증거 5폴더 + 감사 팩이 모두 같은 커밋). 커밋은 자기 자신의 SHA를 담을 수 없으므로 이 문서와 요약 JSON에는 자리표시자만 있습니다.

---

## 8. 체크섬

- `SHA256SUMS.txt`는 `00-AUDIT-INDEX.md`와 `01-AUDIT-SUMMARY.json` 2파일을 나열하며 자기 자신은 제외합니다.
- 검증: `cd d03-p2r5-audit-pack-20261229 && sha256sum -c SHA256SUMS.txt` → **2/2 OK**
- 각 증거 폴더도 같은 방식으로 검증합니다 (`cd <folder> && sha256sum -c SHA256SUMS.txt`; 38/180/50/44/447 항목).
