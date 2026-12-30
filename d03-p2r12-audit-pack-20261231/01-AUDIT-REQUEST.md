# D-03 P2-R12 최종 감사 요청서 — 외부 독립 기술감사 v8.43

- **case_id**: `D03-P2R12-FINAL-AUDIT-001`
- **선행 케이스**: `parent_case: D03-P2R11-FINAL-AUDIT-001` · `parent_d03_commit: c042f4596c84daa2f94558a6fa722a8d587bede3` (v8.42 감사 대상 패키지)
- **이 커밋의 git 부모**: `d402459c994001bef6f7fd87c78e717514488c43` — `rhk103/DART-` 현 `main` HEAD(`feat(iaas): publish C1 remediation design Pilot-020 (iaas-c1-remediation-pilot-020/, 8 files) for Astra design review`). 직전 D-03 게시 커밋 `c042f459…` 이후 이 커밋 전까지 IAAS 전용 커밋 1건(Pilot-020 `d402459c…`, 8파일)이 main에 추가돼 있으며, 이번 단일 커밋의 **1,778파일은 전부 `d03-p2r12-*` 경로**입니다(IAAS 항목 0).
- **작성**: 2026-12-31 (Asia/Seoul) — `generated_at_utc`·`generated_at_kst` 실측 시각은 `00-CASE-MANIFEST.json`에 있습니다(실제 시스템 시계 자동 기록).
- **감사 라운드**: **`v8.43`** (`audit_round_version: v8.43`)
- **상태**: **`approval_issued: false`** — 이 문서는 외부 독립 기술감사 `v8.43`에 대한 **감사 의견 요청서**이며, 어떤 승인서·합격 판정도 아닙니다.
- **격리**: `d03_only: true` · `iaas_mixed: false` — 이 감사 팩과 증거 4폴더는 **`D-03` 전용**이며 `IAAS` 자료·코드·폴더와 완전히 분리돼 있습니다(같은 커밋에 IAAS 항목 0).
- **저장소**: `rhk103/DART-` (공개) · **이 감사 팩 경로**: `d03-p2r12-audit-pack-20261231/`
- **단일 커밋**: 이 감사 팩 3파일과 증거 4폴더(합 **1,775파일**)가 **같은 단일 커밋**에 추가됩니다(총 **1,778파일**). 커밋 40-hex SHA는 `hk` 전달 메시지에 있으며, 아래 모든 경로(`<COMMIT_SHA>` 치환)에 사용합니다.

---

## 0. 자기완결 안내 — 이 요청서만으로 감사를 시작하는 방법

1. **커밋 고정 raw URL 템플릿**: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/{path}`
   - 예: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/d03-p2r12-audit-pack-20261231/00-CASE-MANIFEST.json`
   - `main` 최신은 쓰지 말고 반드시 hk 전달 메시지의 `<COMMIT_SHA>`로 고정해 주세요.
2. **기계 판독 매니페스트**: `d03-p2r12-audit-pack-20261231/00-CASE-MANIFEST.json` — 4폴더 핵심 진입 파일의 경로·바이트·SHA-256·raw 경로, 폴더별 파일 수·총 바이트, 최종 단일 지문(4값), 기준선·격리 후보 식별자, v8.42 지적 해소 매핑, 승인 상태, 투명 고지, 생성 시각(UTC·KST).
3. **무결성 확인**: 각 폴더의 `SHA256SUMS.txt`(자기 자신 제외 비순환)로 폴더 전 파일을 검증합니다.
   - `cd <folder> && sha256sum -c SHA256SUMS.txt` (항목 수 **74 / 92 / 8 / 1,597**)
4. **감사 팩 자체 체크섬**: `d03-p2r12-audit-pack-20261231/SHA256SUMS.txt` — `00-CASE-MANIFEST.json`·`01-AUDIT-REQUEST.md` 2파일 수록, `SHA256SUMS.txt` 자신은 제외(비순환), `sha256sum -c` **2/2 OK**.

---

## 1. 최종 단일 지문과 기준선

| 항목 | 값 |
|---|---|
| **최종 단일 지문 (raw, 최초 선동결 빌드)** | **`b84a4313a4ce19c9154000d32a46b811683c5916c86316ad34f6df2acd05d599`** |
| **최종 단일 지문 (raw, 클린 최종 재빌드)** | **`1edbb65820737ab3d1a7cce7bdcdd85a86f7f6339923c38a54d06b74b6e56d29`** |
| **최종 단일 지문 (스탬프 정규화)** | **`b84a4313a4ce19c9154000d32a46b811683c5916c86316ad34f6df2acd05d599`** — = 최초 raw와 일치(194/194) |
| **최종 단일 지문 (경로+스탬프 정규화)** | **`254df53f42d32028512c571bbe33a3917f20d46b9a64ea6f624f568a4383dc33`** |
| 지문 정의 | `results/final-single-fingerprint-{first,final,normalized,pathstamp-normalized}.manifest.sha256` 파일의 SHA-256. 각 매니페스트는 소스 트리 추적파일 1,502 + api dist 194 + admin dist 104 = **1,800줄**(214,009 B)의 정렬된 `sha256  path` 목록 |
| raw ↔ 스탬프 정규화 차이 | raw 최초 `b84a4313…` ↔ raw 클린 최종 `1edbb658…`의 차이는 **api dist 3파일**(`app.mjs`·`index.mjs`·`routes/health.mjs`)의 빌드 스탬프 2토큰(`version=YYYYMMDD-HHMM`, `buildTime=ISO8601+09:00`)뿐 → 스탬프 정규화 후 **194/194 일치**, 결합 정규화 = 최초 raw. 최초 빌드 스탬프 `version=20261231-0040 commit=bdd28a0 buildTime=2026-12-31T00:40:56+09:00` · 클린 최종 `version=20261231-0108 commit=bdd28a0 buildTime=2026-12-31T01:08:40+09:00` |
| **first/final 정의 · EXT-R8-15 이행** | 최초 클린 빌드(00:40:58 api / 00:41:09 admin) 직후 **00:41:14** 첫 명령으로 `first` 매니페스트 4종(소스 1,502 · api dist 194 · admin dist 104 = 1,800줄, 결합 `b84a4313…`)을 **선동결**하고 00:41:20 api/admin dist를 **읽기전용 사본** `dist-first-frozen/`으로 동결했습니다. 전체 `node --test`(00:41:25 시작)·골든63·지정 회귀·DB54 3배치·PG/HTTP 회귀·Chromium 3종은 **전부 이 first 산출물**에서 실행했고, 변이 36건(01:07:02~01:08:31)은 그 뒤에만 실행했습니다. 원복 뒤 클린 재빌드 2회(01:08:40 → 01:08:41) → `final` 매니페스트(01:08:48). 동결 사본 무결성 재확인(01:09:22): api 194/admin 104 `unchangedFromFirstManifest: true`, 불일치 0 (`results/first-frozen-integrity.json`). |
| 3계층(경로+스탬프 정규화) | api dist 일부 파일(58파일)의 빌드 루트 절대경로 토큰(`/workspace/.tmp/d03_r12g/dart`)을 `<BUILD_ROOT>`로 치환 + 스탬프 2토큰 정규화(admin dist 경로 의존 0). `manifest-contract-check.json` **allPass true · errors []** |
| 소스 트리 지문 (1,502파일) | **`ccdb620bf15ebb958635d7a80299538ed365dfd640088b86c3192fef6c4f4a02`** (`results/source-files-final.sha256`, first=final) |
| api dist 지문 (194파일) | 최초 raw `1177de281df2455a22945f4553300dfd190837bc2c051d34d1031ccd67db3328` · 클린 최종 raw **`5ce2480534ba6ed607d1c296100fd1f8d1316273231925284d32e2a15fe28de5`** — R11-G와 동일 194파일 |
| admin dist 지문 (104파일) | **`48f0ac02dd6f90942a48b5869b761fc8e473fa74d3a96ae052e4726be2c0b02a`** (first=final, R5-G~R11-G 값과 동일 — admin 소스 무변경·결정적 빌드) |
| **최종 누적 패치 (HEAD → 최종 R12-A 저장소)** | `d03-p2r12-g-final-integrated-20261231/cumulative-r12-from-head.patch` — **107파일** · 2,340,665 B · **`29c75c033a26a59ca244650b34db14c7b99eec42b0663e3627bfb08e34d98d02`** |
| R11-G 기준 델타 패치 (R11-G → 최종 R12-A 저장소) | `d03-p2r12-g-final-integrated-20261231/r12-delta-from-r11g.patch` — **4파일** · 50,950 B · **`2bda69e46fd5e892d4fc2cc65c59adb812b9bd58bebdb812d1fd9f8bfd74228c`** (= 입력 `r12a-from-r11g.patch`와 바이트 동일) |
| R12-A 단독 패치 (R11-G → R12-A) | `d03-p2r12-a-product-financial-20261231/r12a-from-r11g.patch` — 4파일(소스 3 수정 + 신규 시험 1) · 50,950 B · `2bda69e4…` |
| R12-B 단독 패치 (r11b-1 가드 → r12b-1 가드) | `d03-p2r12-b-guard-v3-compat-20261231/r12b-from-r11b.patch` — 1파일(`scripts/rollback_guard.mjs`) · 38,039 B · `553c67f50e8e5753fc51bdb973a9a03b587706c362c35180098c382d7aeef033` |
| 입력 R11-G 누적 패치 (HEAD → R11-G) | `d03-p2r11-g-final-integrated-20261230/cumulative-r11-from-head.patch` — 106파일 · 2,305,779 B · `d10abc9be829d73d90511f51691c845804b7898f51597e91f2f0f7dcf138387e` (R11 게시물 `c042f459…`의 동결 입력, 무수정) |
| 입력 외부 감사 원문 v8.42 | `d03-v842-audit-reply-20261230.txt` — 135,768 B · `77fd15d031ac6b593e45b0ad003cf67a1d50d4087b17aa61f77f99e96a08b2c6` (무수정) |
| 운영 도구 (제품 패치 미포함) | `d03-p2r12-b-guard-v3-compat-20261231/scripts/rollback_guard.mjs` — toolVersion **`r12b-1`** · **125,605 B · 2,125줄(LF)** · **`be0c70f35abe55d985c4fc94c400b29b3a7acebae7b2fdaec4aeab34a45ced78`** (기준 `r11b-1`: 109,855 B · 1,884줄 · `ae1c6ffada6f7a6ad20107b581f23d8ae17f86b5e0fc245d68142e8e0199666c`) |
| R12-C 판정기 · 자체시험 | `scripts/gate_evaluator_r12.py` 127,359 B · `fce30c6a50c5df962da352ff04245fd9767d07cc19d8104abefea083689f843b` · `scripts/gt_self_test_r12.py` 46,703 B · `a9556f8137c916385b39e5f0f638945f9ed9c6550ac93f3eea108be4e78c433e` |
| **제품 기준선 (읽기 전용)** | `rhk103/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` · tree `95eee996c889d0c798efe51148efaf2d13bf49b8` — **이 게시 작업으로 변경 0** (`product_baseline`) |
| **격리 통합 후보 (R12-G)** | commit `bdd28a0cb202ff7fc106e762332faf7c683fc61a` · tree `caaea2b1ef4da0b17ca1b2464a812e73186bf761` · 추적 1,502 · HEAD 대비 107파일 · R11-G 대비 4파일 (`isolatedCandidate` — `results/patch-verification.json`·`FINAL-GATE-MATRIX.json`; **EXT-R6-02 분리 기록**) |
| 승인 상태 | **`approval_issued: false`** (기술 승인·제품 반영·릴리스 승인 없음) · `operationalCutoverReady: false` |

**지문 재계산 방법**: `results/final-single-fingerprint-final.manifest.sha256` 파일을 받아 `sha256sum` → `1edbb658…`이어야 합니다. 최초 선동결 매니페스트(`…-first.manifest.sha256`)와 스탬프 정규화 매니페스트(`…-normalized.manifest.sha256`)의 `sha256sum` → `b84a4313…` (= 최초 raw). 경로+스탬프 정규화 매니페스트(`…-pathstamp-normalized.manifest.sha256`) → `254df53f…`. 매니페스트는 소스(무접두) + `api-dist/` + `admin-dist/` 경로의 1,800줄(214,009 B)이며 `manifest-contract-check.json` **allPass true · errors []**입니다.

**패치 적용 확인(보고서 기록)**: `cumulative-r12-from-head.patch`는 제품 HEAD `2d06f523`의 깨끗한 `git archive`에서 `git apply --check` rc 0 → 적용 후 tree `caaea2b1…` = 후보 tree(diff 0). `r12-delta-from-r11g.patch`는 깨끗한 R11-G에 같은 방식으로 적용 → tree `caaea2b1…`(diff 0). `r12b-from-r11b.patch`는 기준 가드(`r11b-1` `ae1c6ffa…`)에 적용해 `be0c70f3…` 바이트 동일. 통합 순서는 HEAD archive(1,440) → R11-G 누적 106(1,501) → R12-A 4(1,502) + 운영 가드 r12b-1(저장소 밖) + R12-C 판정기 2(저장소 밖), 텍스트 충돌 0 · 수동 병합 0 · **R12 3트랙 파일 집합 교집합 0**(R12-A 4 · R12-B guard 1 · R12-C 스크립트 2). 최종 추적 **1,502파일**, HEAD 대비 변경 **107파일**(R11-G 106 + R12-A 신규 시험 1; 수정 3파일은 R11-G에서 이미 변경된 동일 집합), DDL·SQL 마이그레이션 변경 **0**. 신규 1파일: `artifacts/api-server/test/d03-r12a-amount-binding-zk.test.mjs`.

---

## 2. 4폴더 구성과 핵심 결과 요약

| # | 폴더 | 트랙 | 파일 수 | 바이트 | SHA256SUMS | 판정 |
|---:|---|---|---:|---:|---|---|
| 1 | `d03-p2r12-a-product-financial-20261231` | **R12-A** — 문구·비율·UPDATE 0행 (`EXT-R11-01`·`07`·`02`) | 75 | 2,176,686 | 74/74 OK (`ccf05ba6…`) | VERIFIED |
| 2 | `d03-p2r12-b-guard-v3-compat-20261231` | **R12-B** — v3 후보 호환·COMMIT 확정 예외·상태 필드 계약 (`EXT-R11-03`·`08`·`09`) | 93 | 1,535,164 | 92/92 OK (`4626c505…`) | VERIFIED |
| 3 | `d03-p2r12-c-gate-assurance-20261231` | **R12-C** — G28/G38 불변식·기준선 분리 (`EXT-R11-04`·`05`·`06`) | 9 | 309,292 | 8/8 OK (`09b7d599…`) | EVIDENCE_CONDITIONS_MET |
| 4 | `d03-p2r12-g-final-integrated-20261231` | **R12-G** — 3단위 통합·EXT-R8-15 선동결 지문·전체 node 1,654·DB54·Chromium·변이 36/36·R12-C FULL 39/39·GT-01~46 46/46·`FINAL-GATE-MATRIX.json`(3단위 분리 상태, 단일 `allPass` 키 없음) | 1,598 | 24,581,679 | 1,597/1,597 OK (`ec6796a4…`) | COMPLETED |
| | **증거 4폴더 합계** | | **1,775** | **28,602,821** | **1,771항목** | |

폴더별 `SHA256SUMS.txt` 항목 수는 **74 / 92 / 8 / 1,597**(합 1,771, 자기 제외 비순환)이며 게시 전 `sha256sum -c` 전건 OK를 확인했습니다. 각 폴더의 자세한 내용은 첫 번째 진입 파일(`00-R12A-REPORT.md` / `00-R12B-REPORT.md` / `00-R12C-REPORT.md` / `00-R12G-INTEGRATED-REPORT.md`)에 있습니다.

**3단위 최종 상태**: **`R12-A VERIFIED · R12-B VERIFIED · R12-C EVIDENCE_CONDITIONS_MET`** (`FINAL-GATE-MATRIX.json` `unitStates`; 단일 `allPass` 키 부재 — 평가 조건 충족과 업무 안전성·기술 준비도·승인·운영 전환 준비는 분리, `technicalReadiness=businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR`, `approvalIssued=false`, `operationalCutoverReady=false`).

### R12-A — `d03-p2r12-a-product-financial-20261231/` (`00-R12A-REPORT.md`, `r12a-from-r11g.patch`, `results/*`, `logs/*`, `scripts/*`)

- 대응 지적: `v8.42` **`EXT-R11-01` (BLOCKER)** · `EXT-R11-07`·`02` (MAJOR/BLOCKER 위험) — 제품 소스 3파일 수정 + 신규 시험 1파일. DDL 0.
- 교정 전 → 교정 후(실측, `results/verification-summary.json`): HTTP `r12a_verify` **4/17(7/37 checks) → 17/17(37/37 checks)** · 단위 **ZK 19/19**(`ZK-01~08` 8 + `HB-U01~11` 11) · 기존 HTTP `r11a_verify` **9/9(19/19)** · `d10b_verify` **18/18(41/41)** · 골든63 **0/0** · 변이 **MUT-R12A-01~22 22/22 KILLED**(SURVIVED 0·ANCHOR_FAIL 0·BUILD_FAIL 0·원복 22/22·cleanRebuildRc 0) · tsc 4종 rc 0.
- **EXT-R11-01 (BLOCKER)**: `possibleTotalMin = 9,000,000,000`인데 `detail`·400 오류 문구가 `합산 투자금액 7,000,000,000`·`최소 7,000,000,000`으로 표시되던 불일치를 교정 — `detail`·저장 표지 경고·400 오류 문구·하류 조립 문구가 모두 **`실현 가능한 최소 합계 9,000,000,000원`**을 사용하고 `7,000,000,000원`은 **`보수적 하한`** 라벨로만 표시. `totalInvestmentAmount`(70억)·`conservativeLowerBound`(70억)는 기존 공개 계약대로 보수적 수학 하한 + `UNCONFIRMED_CONSERVATIVE_LOWER_BOUND` 표지 유지.
- **EXT-R11-07 (MAJOR)**: `derivedRatioPercent = 35`(보수 하한 70억/200억)를 **`derivedRatioPercentKind: "CONSERVATIVE_LOWER_BOUND_ESTIMATE"`**(하한 추정치)로 표지하고 **`feasibleMinRatioPercent = 45`**·**`possibleMaxRatioPercent = 90`** 분리. 조달 80억 반례(가능 최소 90억 > 조달 80억) → **`DEFINITE_EXCESS`**. `CONSERVATIVE_ONLY`(>1,024 조합)는 **`실현 가능한 최소 합계/비율 미확정`** 표기 및 `feasibleMinRatioPercent: null`.
- **EXT-R11-02 (BLOCKER 위험)**: `if (insertedEdit)` 조건만 검사해 INSERT 0행·UPDATE 0행·다른 행 id·미결박 봉투·재읽기 소실에서도 200 저장 성공하던 문제 — 공통 경계 **`bindInsertedCorrectionHistoryRowId()`** 가 INSERT 1행 유효 id · UPDATE returning 1행·같은 id · v3 씰의 id·접수번호·공시 id·원천·처리 유형·초안/저장 스냅샷 일치 · 재읽기 1행·재검증을 모두 확인하고, 하나라도 실패하면 예외 → **트랜잭션 전체 원복, 500**(EDIT·RESTORE·power-map 3경로 공통). HTTP `HB-X01~X12`(0행·예외·다른 id·미결박·재읽기 소실 → 500 + 전체 원복, 정상 경로·SQL 예외 유지).

### R12-B — `d03-p2r12-b-guard-v3-compat-20261231/` (`00-R12B-REPORT.md`, `r12b-from-r11b.patch`, `scripts/rollback_guard.mjs`(r12b-1), `scripts/rollback_guard_r11b-1-baseline.mjs`, `results/*`)

- 대응 지적: `v8.42` **`EXT-R11-03` (BLOCKER — 운영 전환 한정)** · `EXT-R11-08`·`09` (MAJOR) — 저장소 밖 운영 도구 `scripts/rollback_guard.mjs` 1개 파일 전용(제품 코드 무변경).
- 결과(`r12b-1` `be0c70f3…`): **RB-88~106 19/19** · **RB-74~87 14/14** · **RB-01~73 74/74**(17+18+21+18) = **RB-01~106 107/107** — 모두 최종 R12-G v3 통합 트리에서 실행, 최종 클린 재빌드 뒤 107/107 재확인 · **IS TRUE CHECK 10/10**(`newAllMatch:true`·`oldAllMatch:false`) · 변이 **MUT-R12B-01~14 14/14 KILLED**(survived `[]`, `restoredIdentical:true`=`be0c70f3…`) · `operationalCutoverReady=false`.
- **EXT-R11-03 (BLOCKER — 운영 전환 한정)**: 가드 회귀를 R9-G v2 참조 트리가 아닌 **최종 R11-G v3 후보 트리**에서 실행(신규 RB-88~98 v3 호환 매트릭스). 과정에서 R11-G v3 봉투의 `originCorrectionId`·출처·RESTORE 계보를 가드가 검증하지 않아 타 행 복사 봉투·다른 공시 출처 봉투·대상 없는/타 공시 RESTORE 봉투를 `downgrade_to_draft`로 신뢰하던 신뢰 오판을 반례로 재현(RB-95~98) → 제품 모듈의 귀속 기준과 같은 issue 코드(`ORIGIN_ROW_ID_MISMATCH`·`ORIGIN_PROVENANCE_ABSENT/MISMATCH`·`RESTORE_TARGET_MISSING/FOREIGN_SCOPE/UNVERIFIED`·`RESTORE_SOURCE_ATTRIBUTION_MISMATCH` 등)로 **`block_untrusted` fail-closed** 처리. v2 봉투·레거시 기존 계약 유지(RB-01~87 무영향).
- **EXT-R11-08 (MAJOR 위험)**: COMMIT 응답 수신(확정) 뒤 결과 직렬화 예외 시 `ROLLED_BACK`·`databaseChanged=false`로 오분류하던 문제 → `transactionFact` 추적으로 **`COMMITTED`·`databaseChanged=true`·`dbChanged=N`·`operationalEvidenceComplete=false`·`legacyCodeStartAllowed=false`·`reconciliationRequired=true`·rc 6(`POST_COMMIT_PROCESSING_FAILED`)** 으로 보고. `COMMIT_ATTEMPTED/OUTCOME_UNKNOWN`은 rc 5·`databaseChanged=null` 계약 유지(RB-99~103).
- **EXT-R11-09 (MAJOR)**: 비변경·검증 실패·예외 28개 분기 중 25개에서 상태 키가 누락되던 문제 → 출력 래퍼 `applyStateContract` 로 **모든 결과에 10개 상태 키**(`databaseOperationSucceeded`·`dataCompatibleWithLegacyCode`·`operationalEvidenceComplete`·`operationalCutoverReady(false)`·`operationalCutoverComplete(false)`·`operationalCutoverPrerequisitesMet(false)`·`legacyCodeStartAllowed`·`databaseChanged`(3값)·`reconciliationRequired`·`commitOutcome`) 보장, 3값 도메인·불변식 전 분기 충족(RB-104~106).

### R12-C — `d03-p2r12-c-gate-assurance-20261231/` (`00-R12C-REPORT.md`, `scripts/gate_evaluator_r12.py`, `scripts/gt_self_test_r12.py`, `results/*`)

- 대응 지적: `v8.42` **`EXT-R11-04`·`05`·`06` (MAJOR)**.
- 결과: `results/r12-full-evaluation.json` — **FULL 39/39 통과** · `evaluationSucceeded=true` · `evaluationComplete=true` · `coverageComplete=true` · `evidenceConsistent=true` · `requiredGateCount 39` · `evaluatedGateCount 39` · `verifiedGateCount 27` · `passingGateCount 39` · `failedGates []` · 상태 분포 `VERIFIED` 27 · `BASELINE_UNCHANGED` 2(G11,G12) · `CONTRACT_TRANSITION` 7(G13,G15,G16,G20,G22,G24,G39) · `KNOWN_LIMITATION_REPRODUCED` 1(G21) · `DISCLOSED` 2(G32,G33) · `overallState EVIDENCE_CONDITIONS_MET` · **`allPass` 키 없음** · `approvalIssued=false` · `technicalReadiness=businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR`.
- **EXT-R11-04 (MAJOR)**: G28 `validate_unit_suite()`/`validate_summary_suite()` 강화 — 카운터 5종 음수 금지, `fail>0 → exitCode>0`/`fail==0 → exitCode==0`, `checks`/`checksPass` 부분 존재 금지, fullPass에서 `checksPass != checks` 거부, 계약 기대값 대조. 대응 변이 자체시험 **GT-33~38**.
- **EXT-R11-05 (MAJOR)**: G38 `selftest_subcase_errors()` — `tamperedCopyDigest`·`postEvaluationCopyDigest` 직접 `before != after` 동일성 비교, `copyUnchangedByEvaluate` 모순 검출, 독립 상수 `GT_EXPECTED_SUBCASE_COUNTS`로 subcase 번호 집합 `1..N` 정확 일치 검사(누락·중복·추가 금지). G38 설명 문자열 `GT-01~46` 정정. 대응 변이 자체시험 **GT-39~41**.
- **EXT-R11-06 (MAJOR)**: 기준선/후보 분리 — 최상위 `evaluationSubject="EVALUATOR_REGRESSION_ON_FROZEN_BASELINE_EVIDENCE"` · `evaluatedBaseline={baselineId:"R10-G-FROZEN-EVIDENCE-20261230", baselineKind:"HISTORICAL_FROZEN_EVIDENCE_REGRESSION", evaluatedRootTreeDigest:"bd5f115a…", evaluatedRootFiles:1676, gateContractSha256:"114f9b64…", evaluatorSha256:"fce30c6a…"}` · `currentCandidateEvaluation={status:"NOT_ASSESSED_BY_BASELINE_EVALUATOR", evaluated:false, candidateGateResultsIncluded:false, separateEvaluationRequired:true}` · 39게이트 각각 `evaluatedBaselineId`·`evaluationSubject` 부착.
- 자체시험: **GT-01~46 46/46 DETECTED (62 subcase)** — GT-01~16 16/16(18 subcase) · GT-17~32 16/16(28 subcase) · GT-33~46 14/14(16 subcase) · `behaviorAssurance` 불리언 전부 true · `literalPassPatternMatches 0` · 동결 원본 무수정(tree digest `bd5f115a…`, 1,676파일 전후 동일) · relocated 재실행 39게이트 상태·판정 동일.

### R12-G — `d03-p2r12-g-final-integrated-20261231/` (`00-R12G-INTEGRATED-REPORT.md`, `FINAL-GATE-MATRIX.json`, `cumulative-r12-from-head.patch`, `r12-delta-from-r11g.patch`, `results/*`, `logs/*`, `scripts/*`)

- 통합: 제품 HEAD `2d06f523` 깨끗한 `git archive`(1,440파일) → R11-G 누적 106(1,501) → R12-A 4(1,502) + 운영 가드 r12b-1(저장소 밖 1파일) + R12-C 판정기·자체시험(저장소 밖 2파일). 전 단계 `git apply --check` rc 0, **텍스트 충돌 0 · 수동 병합 0 · 3단위 겹침 0**, HEAD 대비 변경 **107파일**, 추적 **1,502파일**, DDL 0. 격리 후보 commit `bdd28a0c…` · tree `caaea2b1…`.
- 결합 지문 4값 + 경로 정규화: raw 최초(선동결 00:41:14) `b84a4313…` / raw 클린 최종(01:08:48) `1edbb658…` / 스탬프 정규화 `b84a4313…`(= 최초 raw) / 경로+스탬프 정규화 `254df53f…` · 1,800줄 · 214,009 B · `manifest-contract-check allPass true` · 동결 사본 무결(api 194/admin 104) · `fingerprint-timeline.jsonl` first 00:41:14 · final 01:08:48.
- 정적·빌드: 루트 `tsc --build`·루트/api/admin `tsc --noEmit` 전부 rc 0(0B) · api build **194파일**(최초 클린 00:40:56, 원복 뒤 01:08:40, commit `bdd28a0`) · admin build **104파일**(`48f0ac02…` = R11-G admin과 동일).
- 전체 `node --test` (4분할 **226파일**): **1,654 tests · 1,568 PASS · 75 FAIL · 11 SKIP** (그룹 326·612·397·319). R11-G(1,635/1,549/75/11) 대비 **추가 19건**(R12-A 신규 시험 ZK 8 + HB-U 11, 전부 PASS) · **신규 실패 0건** · 해소 0 · 누락 0. **`--test-force-exit` 미사용**, registry ok=true(226=226).
- **골든63**: R11-G 대비 `changedDocs 0 · changedFields 0`.
- 지정 회귀(단위 27종): **ZK 19/19** · ZJ 9/9 · OW 10/10 · HB 7/7 · 매핑 20/20 · ZI 10/10 · R10-B 단위 10/10 · ZH 18/18 · ZG 15/15 · ZF 18/18 · ZE 18/18 · ZC 18/18 · R5-A 30/30 · ZB/FB 22/22 · ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · parser 17/17 · dart-golden 1/1(14단언 diff 0) · parse-golden 3/4(기존 불일치 88) · r5c 7/11·r6c 11/14·r7c 3/8·r8c 7/11(기존 의도적 v3 전환 16건 그대로).
- 실 PG18.7(`127.0.0.1:55470`) **DB54 51파일**(3배치 18/24/9): **372 tests · 319 PASS · 52 FAIL · 1 SKIP** · **`dart-template 72/72`** · timedOut 0 · `57014` 0 · `deadlock` 0 · 실패 이름 **52/52 R11-G와 동일**(신규 0·해소 0, **날짜정규화 52/52** · strict 51/52 — 차이 1건은 `admin-events-api` CSV 파일명의 날짜 토큰뿐) · 배치별 서버 로그 3종 보존(00:53:49 / 00:57:58 / 01:00:13) · 타이머 unref **70줄**(setTimeout 42 · setInterval 28) · **`D-045(security-chokepoints)` 첫 시도 `6/6 PASS`(재시도 없음, state.json 기록)**.
- R12-A/B 표적 최종 재확인(클린 재빌드 뒤): `r12a-fs` 17/17(37/37) · `r11a-fs` 9/9(19/19) · `d10b-fs` 18/18(41/41) · `rb-r12b-fs` 19/19 · `rb-r11b-fs` 14/14 · `r7c-fs` 17/17 · `r8c-fs` 18/18 · `r9c-fs` 21/21 · `r10c-fs` 18/18 = **RB-01~106 107/107** · IS TRUE CHECK 10/10.
- Chromium 관리자 종단: **R6-B 15/15** · **이력 25/25** · **identity 20/20** · console error 0 · 대표 `d03-r12g-admin-final.png` (`c91601e6…`, = `results/r6b-browser/d03-r6b-admin-02-consistent-saved.png`).
- 신규 변이 **36/36 KILLED**: R12-A **22/22**(survived 0·anchorFail 0·buildFail 0·원복 22/22·cleanRebuildRc 0) + R12-B **14/14**(survived `[]`·`restoredIdentical:true`=`be0c70f3…`) — 전건 원복.
- R12-C FULL(동결 R10-G 루트, G01~G39): **39/39 통과** · `evaluationSucceeded=true` · `evidenceConsistent=true` · `evaluationComplete=true` · `coverageComplete=true` · **`allPass` 키 없음** · `approvalIssued=false` · `technicalReadiness=businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR` · `GT-01~46 46/46 DETECTED(62 subcase)` 재실행·G38 VERIFIED · `evaluatedBaseline`=`R10-G-FROZEN-EVIDENCE-20261230` / `currentCandidateEvaluation.status`=`NOT_ASSESSED_BY_BASELINE_EVALUATOR`.
- **`FINAL-GATE-MATRIX.json`** (`5b628a08…`): 3단위 분리 상태 **`R12-A VERIFIED · R12-B VERIFIED · R12-C EVIDENCE_CONDITIONS_MET`** + 최상위 `evaluatedBaseline` · `currentCandidateEvaluation` · `currentR12CandidateVerification`(R12-G 별도 통합 검증) 분리 기재 + 게이트 평가 G01~G39 · `allPass` 키 부재 · `approvalIssued=false` · `operationalCutoverReady=false`.
- 경계·정리: `/workspace/dart` HEAD·tree·status 무변경 · 입력 12종 sha 일치 · 동결 20폴더 **8,404줄** `sha256sum -c` FAILED 0 · PG 종료 · **55470 FREE** · `postmaster.pid` 없음 · `/workspace/.tmp/d03_r12g` 삭제 완료 · 정리 전 자원 1,135,052,644 B(1.06 GiB)·48,465파일(1회 실측).

---

## 3. v8.42 지적(`EXT-R11-01~09`) 해소 매핑

| ID | 심각도 | 지적 요약 | 교정 (실측 증거) | 상태 |
|---|---|---|---|---|
| **EXT-R11-01** | BLOCKER | 실현 가능한 최소 합계 90억인데 실제 관리자 오류 문구는 최소 70억으로 표시 | R12-A 금액 서술기 — `detail`·저장 표지·400 오류·하류 문구가 모두 `실현 가능한 최소 합계 9,000,000,000원` 사용, 70억은 `보수적 하한` 라벨로만. 교정 전 4/17(7/37) → 후 **17/17(37/37)** · ZK 19/19 · MUT-R12A-01~22 22/22 KILLED (`r12a-from-r11g.patch`, `results/r12a-prefix`·`r12a-post`) | **RESOLVED_PASS** |
| **EXT-R11-02** | BLOCKER 위험 | 이력 행 ID 재결박 UPDATE가 0행이어도 저장 성공 반환 가능 | R12-A 공통 경계 `bindInsertedCorrectionHistoryRowId()` — INSERT 1행·UPDATE returning 1행/같은 id·v3 씰 필드 일치·재읽기 1행 재검증, 실패 시 트랜잭션 전체 원복·500(EDIT·RESTORE·power-map). HB-X01~X12·HB-U01~11·MUT-R12A 22/22 KILLED | **RESOLVED_PASS** |
| **EXT-R11-03** | BLOCKER — 운영 전환 한정 | 롤백 가드 전체 회귀가 최종 R11-G v3 후보가 아닌 R9-G v2 참조 트리에서 실행 | R12-B `r12b-1` — **최종 R12-G v3 통합 트리**에서 RB-01~106 **107/107**·최종 클린 재빌드 뒤 107/107 재확인·신규 RB-88~98·v3 신뢰 판정 `block_untrusted` fail-closed(RB-95~98)·IS TRUE CHECK 10/10·MUT-R12B 14/14 KILLED (`scripts/rollback_guard.mjs` `be0c70f3…`) | **RESOLVED_PASS** |
| **EXT-R11-04** | MAJOR | G28 전환 단언 음수 카운터·모순 결과 거부 공백 | R12-C `validate_unit_suite()`/`validate_summary_suite()` — 음수 금지·exitCode 정합·checks/checksPass 부분 존재 금지·fullPass `checksPass==checks`·기대값 대조. GT-33~38 검출 | **RESOLVED_PASS** |
| **EXT-R11-05** | MAJOR | G38 자체시험 사본 전후 지문 직접 비교 누락 | R12-C `selftest_subcase_errors()` — `before != after` 직접 비교·flag 모순 검출·`GT_EXPECTED_SUBCASE_COUNTS`로 subcase 1..N 정확 일치. GT-39~41 검출, GT 46/46(62 subcase) | **RESOLVED_PASS** |
| **EXT-R11-06** | MAJOR | 최종 매트릭스 G01~G39가 R11 후보가 아닌 R10 동결 증거를 평가 | R12-C 최상위 `evaluatedBaseline` / `currentCandidateEvaluation`(`NOT_ASSESSED_BY_BASELINE_EVALUATOR`) / `FINAL-GATE-MATRIX.json`의 `currentR12CandidateVerification` 분리, 39게이트 `evaluatedBaselineId` 부착, `evaluationSubject=EVALUATOR_REGRESSION_ON_FROZEN_BASELINE_EVIDENCE` | **RESOLVED_PASS_WITH_DISCLOSED_SCOPE** |
| **EXT-R11-07** | MAJOR | 파생 비율이 실현 가능 최소가 아닌 보수적 하한 기반 | R12-A `derivedRatioPercentKind: CONSERVATIVE_LOWER_BOUND_ESTIMATE` · `feasibleMinRatioPercent 45` · `possibleMaxRatioPercent 90` 분리 · 조달 80억 → `DEFINITE_EXCESS` · CONSERVATIVE_ONLY는 `feasibleMinRatioPercent: null`. ZK-01~08 · MUT-R12A 22/22 KILLED | **RESOLVED_PASS** |
| **EXT-R11-08** | MAJOR 위험 | COMMIT 성공 후 예상 외 예외가 ROLLED_BACK으로 오기록 가능 | R12-B `transactionFact` — `COMMITTED_CONFIRMED` 뒤 예외는 `COMMITTED`·`databaseChanged=true`·`dbChanged=N`·`reconciliationRequired=true`·rc 6(`POST_COMMIT_PROCESSING_FAILED`), UNKNOWN은 rc 5·`databaseChanged=null` 유지. RB-99~103 · MUT-R12B 14/14 KILLED | **RESOLVED_PASS** |
| **EXT-R11-09** | MAJOR | 비변경·예외 분기에서 가드 상태 필드 계약 불일치 | R12-B `applyStateContract` — 모든 결과에 10개 상태 키 필수 채움, 3값 도메인·불변식 전 분기 충족. RB-104~106 | **RESOLVED_PASS** |

**v8.42 그 밖의 항목(이번 라운드 범위 밖 · 공개 유지)**

| ID | 심각도 | 처리 |
|---|---|---|
| EXT-R11-10 | MAJOR | 기존 변이 122건·127건 영향도 원장 미갱신 — **NOT_REMEDIATED_DISCLOSED** (신규 36건만 전수) |
| EXT-R11-11 | MAJOR | D-045 최초 실패→재실행 대체 문제 — 이번 DB54는 **첫 시도 6/6 PASS**(재시도 없음, state.json 기록). 재현 자체를 제거하지는 못했고, 최초 시도 결과를 그대로 기록한 점만 공개 |
| EXT-R11-12 | MAJOR | 전역 타이머 unref 업무 영향 미확정 — **NOT_REMEDIATED_DISCLOSED** (70줄 실측) |
| EXT-R11-13 | MAJOR | 독립 바이트 무결성·최종 제품 재구성 — 이번 패키지 `SHA256SUMS` 전수·raw 전수 검증으로 부분 대응, 제품 재구성은 **공개 유지** |
| EXT-R11-M01~M08 | MINOR | 이번 라운드 별도 대응 없음(공개 유지). 단 M06(G38 설명 문자열 GT-01~16→GT-01~46)은 R12-C에서 정정됨 |

---

## 4. 투명 고지 5건 (필수 공개)

감사가 과대평가되지 않도록, **하지 않은 것과 제한된 것을 먼저** 적습니다.

1. **EXT-R7-16 / EXT-R7-19 — 기존 변이 122건·영향도 127건 미실행·미갱신**: 이번 R12-G에서 재실행한 변이는 **신규 36건(R12-A 22 + R12-B 14) 전부**뿐입니다. 기존 변이 재실행 필요 **122건**과 기존 **127건** 영향도 매트릭스는 미갱신입니다(`results/disclosures.json`: `existingMutationsRequiredRerun 122`, `existingMutationsRerun 0`, `impactMatrixUpdated false`). 신규 변이 36/36 KILLED는 전체 기존 안전성 검증을 대체하지 않습니다.
2. **EXT-R7-17 / EXT-R7-20 — 전역 타이머 unref 하네스 유지**: 전역 타이머 unref 하네스(60초 이상 모든 `setTimeout`/`setInterval`)는 R7-G~R11-G와 동일하며 **호출 위치 허용목록·예상 외 호출 경고는 미구현**입니다. `logs/db54-timer-unref.jsonl` **70줄**(setTimeout 42 · setInterval 28) 실측. `--test-force-exit` 미사용, 제품 소스 무수정. 배치별 PostgreSQL 서버 로그 3종 보존(TAP 51개 전수에서 `57014` 0·`deadlock` 0·`timedOut` 0).
3. **R12-B `r12b-1` 별도 운영 도구 — 패치 미포함 · `operationalCutoverReady: false` · rc 6 계약**: `scripts/rollback_guard.mjs`는 제품 저장소(`rhk103/dart`) 추적 파일이 **아닌 저장소 밖 운영 도구**입니다. 따라서 `r12-delta-from-r11g.patch`(4파일)·`cumulative-r12-from-head.patch`(107파일)에 포함되지 않으며, 산출물 `d03-p2r12-b-guard-v3-compat-20261231/scripts/rollback_guard.mjs`(`r12b-1`, `be0c70f3…`, 125,605 B·2,125줄)와 입력 `r12b-from-r11b.patch`(기준 `r11b-1` `ae1c6ffa…`에 적용)로 대표합니다. **`operationalCutoverReady`는 항상 false** 이며 **rc 6**은 `COMMITTED`(DB 변경 확정)이되 운영 증거 미완성/후처리 실패 — **재실행 금지, 재대조·기동 불허** 계약입니다(성공 0 아님).
4. **Chromium identity 하네스 금액 조정(제품 무수정)**: Chromium identity 시나리오 ③의 금액을 조달금액 2,000,000,000 이내(**1,000,000,000/50%**)로 조정한 R11-G 사본(`r5g_admin_identity_browser_r11g.mjs`)을 그대로 사용했습니다. 원래 3,000,000,000/100%는 R10-G·R11-G·R12-G 제품에서 동일하게 `FINANCIAL_CONSISTENCY_CONFLICT` 400이므로 제품 회귀가 아닙니다. identity 20/20·R6-B 15/15·이력 25/25, console error 0.
5. **DB54 strict 서명 51/52 — 날짜 토큰 1건 차이**: 실패 이름은 R11-G와 **52/52 동일**(신규 0·해소 0)하고 **날짜정규화 서명도 52/52 동일**하나, strict 서명 1건은 `admin-events-api` CSV 다운로드 파일명의 날짜 토큰(`2026-12-31` vs R11-G `2026-12-30`)이 달라 다릅니다 — 제품 회귀 아님(`results/db54-failure-signatures-vs-r11g.json`).

### 4.1 그 밖의 한계·승계·변경 공개

- **단일 `allPass` 키 부재**: `FINAL-GATE-MATRIX.json`·`results/r12c-full-evaluation.json` 어디에도 `allPass` 키가 없습니다(중첩 포함, 빌더 assert 보장). 3단위 상태(`R12-A VERIFIED`·`R12-B VERIFIED`·`R12-C EVIDENCE_CONDITIONS_MET`)와 평가 축(`evaluationSucceeded`·`evidenceConsistent`)을 분리하고 `technicalReadiness`·`businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR`, `approvalIssued=false`, `operationalCutoverReady=false`입니다.
- **EXT-R11-06 기준선 분리**: R12-C FULL 39/39는 동결 **R10-G 증거 기준선**에 대한 평가기 회귀(`evaluatedBaseline=R10-G-FROZEN-EVIDENCE-20261230`, tree digest `bd5f115a…`, 1,676파일)이며 현재 R12 후보를 평가하지 않습니다(`currentCandidateEvaluation.status=NOT_ASSESSED_BY_BASELINE_EVALUATOR`). R12 후보 검증 실측은 `currentR12CandidateVerification`·`unitStates`에 분리 기재했습니다. 39게이트 계약·고정 입력 목록은 R10-G 동결 시점 기준입니다.
- **R12-C 자체시험 재실행**: GT-01~46을 R12-G 패키지에서 동결 R10-G 루트에 재실행해 산출물을 새로 만들었고(원본 R12-C 패키지 산출물과 `generatedAt`만 다름), G38이 SHA 결박으로 검증하도록 FULL 평가를 재실행했습니다(39/39, G38 VERIFIED). 동결 R10-G 루트는 무수정(digest `bd5f115a…` 전후 동일).
- **EXT-R8-15 선동결 지문**: 최초 클린 빌드 직후 **00:41:14** 첫 명령으로 `first` 매니페스트 4종(1,800줄, 결합 `b84a4313…`)을 선동결, 00:41:20 `dist-first-frozen/` 읽기전용 사본 고정. 비변이 시험 전부가 이 first 산출물에서 실행됐고, 변이 36건은 그 뒤(01:07:02~01:08:31)에만 실행. 원복 뒤 클린 재빌드 2회(01:08:40 → 01:08:41) → `final`(01:08:48, `1edbb658…`). 스탬프 정규화 194/194 = first raw `b84a4313…`. 동결 사본 무결성 재확인(01:09:22) 불일치 0.
- **R12-A 범위·한계**: `routes/admin/{shared,reports,power-map}.ts` 3파일 수정 + 신규 시험 1파일(DDL 0). `totalInvestmentAmount`(70억)·`conservativeLowerBound`(70억)는 기존 공개 계약대로 보수적 수학 하한을 유지하고 `UNCONFIRMED_CONSERVATIVE_LOWER_BOUND` 표지로 확정 금액 재사용을 금지. `CONSERVATIVE_ONLY`(>1,024 조합)에서는 `possibleTotalMin`에 보수 하한값이 들어가며 `feasibleMinStatus:"CONSERVATIVE_ONLY"`·`feasibleMinRatioPercent:null`·`실현 가능한 최소 합계 미확정` 문구로 확정 최소가 아님을 표시.
- **R12-B v3 신뢰 판정 방식**: 제품 모듈 `classifyCorrectionHistoryRowForRollback`은 봉투 형상·봉인만 해독해 `direct`를 반환하므로, 가드가 `decodeCorrectionHistoryRecord` + 귀속 기준을 내부에서 재확인해 `block_untrusted`로 fail-closed 처리합니다(제품 모듈 구조는 그대로). v2 봉투·레거시(비봉투) 기존 동작은 변경하지 않았습니다.
- **R12-B rc 계약·하네스 조정(투명 고지)**: 0=정상(증거 완성) · 1=오류(무변경/확정 롤백) · 2=봉투 잔존 관찰 · 3=비신뢰 봉투 차단 · 4=신원/상태 불일치 · 5=COMMIT 불명확 또는 재확인 실패 · **6=COMMITTED(확정)이되 운영 증거 미완성/후처리 실패**. 하네스 조정: 경로·포트·role 치환, `build_ref_trees.sh` 기준 트리 R9-G→R11-G 후보, `r11b_rb_verify.mjs` 완료기록 `toolVersion` 기대 1곳 환경값, `r7c_rollback_legacy_verify.mjs` 봉투 버전 확인 4곳 v2/v3 허용 — 그 외 RB-01~87 단언 미수정.
- **D-045(security-chokepoints)**: 이번 DB54 실행에서 **첫 시도 6/6 PASS**(재시도 없음). R11-G 당시 1차 실행 1회 실패 후 재시도 6/6 PASS로 기록된 비결정 실패가 이번에는 발생하지 않았고, 최초 시도 결과를 state.json에 그대로 기록했습니다.
- **운영 반영 없음**: 제품 저장소·GitHub 게시(R12-G 단계까지)·CI/배포·운영 DB·실 텔레그램·AI 호출 무접촉, `IAAS` 무접촉(`iaasTouched:false`). 모든 Node/HTTP 시험 비루프백 egress guard 차단(차단 외 연결 0), Chromium 비루프백 abort.
- **R12-G 자원·정리**: 정리 전 1,135,052,644 B(1.06 GiB)·48,465파일(1회 실측, 연속 표본 아님) · 실행마다 `pg_ctl -m fast stop` rc 0 · 55470 FREE · `postmaster.pid` 없음 · 임시 루트 `/workspace/.tmp/d03_r12g` 삭제 완료(`results/cleanup.json`).

---

## 5. 감사 요청 사항 (v8.43)

아래 관점에서 독립 검토 의견을 부탁드립니다. (권고·지적·질문 전부 환영)

1. **무결성**: §1의 해시가 실제 파일과 일치하는지, `SHA256SUMS.txt` 비순환 검증(74/92/8/1,597 + 감사 팩 2/2)이 통과하는지, 최종 단일 지문 raw 최초 `b84a4313…`·raw 클린 최종 `1edbb658…`·스탬프 정규화 `b84a4313…`·경로+스탬프 `254df53f…`를 매니페스트에서 재계산해 일치하는지, 1,800줄 매니페스트 계약(`manifest-contract-check.json`)이 재현되는지, `first-frozen-integrity.json`의 동결 사본 주장이 타당한지.
2. **게이트 주장 대비 증거**: `FINAL-GATE-MATRIX.json`의 G01~G39 각 수치(107파일·추적 1,502·api dist 194·admin dist 104·전체 226파일 1,654건 1,568P/75F/11S·신규 실패 0·추가 19·골든63 0/0·DB54 319P/52F/1S·dart-template 72/72·날짜정규화 52/52·strict 51/52·unref 70줄·D-045 첫 시도 6/6·ZK 19/19·ZJ 9/9·OW 10/10·HB 7/7·매핑 20/20·r12a_verify 17/17(37/37)·r11a_verify 9/9(19/19)·d10b_verify 18/18(41/41)·RB-01~106 107/107·IS TRUE CHECK 10/10·변이 36/36 KILLED·GT-01~46 46/46 DETECTED(62 subcase)·`allPass` 키 부재)가 같은 폴더 `results/`·`logs/` 증거 파일과 대응하는지, 과장·누락이 없는지.
3. **v8.42 BLOCKER 3건(`EXT-R11-01`·`02`·`03`)의 교정이 실제로 닫혔는지**: 실현 가능한 최소 합계 90억 문구 정합, 이력 행 id 재결박 fail-closed 공통 경계(3경로 트랜잭션 원복·500), `r12b-1` 최종 R12-G v3 트리 호환(RB-01~106 107/107·v3 신뢰 판정 `block_untrusted`).
4. **R12-A·R12-B·R12-C 각 트랙의 교정이 v8.42 지적(`EXT-R11-04`~`09`)을 실제로 닫는지.** 특히 비율 의미 필드 분리와 조달 80억 `DEFINITE_EXCESS`, COMMIT 확정 뒤 예외의 rc 6 계약과 `transactionFact`, 상태 필드 10키 전 분기 계약, G28 음수·단언 수량 불변식, G38 사본 전후 지문 직접 비교·subcase 집합 계약, 기준선/후보 분리(`evaluatedBaseline`·`currentCandidateEvaluation`·`currentR12CandidateVerification`)가 타당한지, §4의 투명 고지 5건과 §4.1이 정직하고 타당한지, 누락된 잔여 결함·위험이 있는지.
5. **미교정·미반영 공개 항목(`EXT-R11-10`~`13`·M01~M08, §3 하단·§4)** 의 분류와 잔여 위험 평가, 후속 우선순위 제안.
6. **통합 패치(107파일)의 적용 결과·최종 지문이 재현 가능한지**, 운영 반영 전 추가로 필요한 검증이 무엇인지.

**보고서 형식 (요청)**: 기존처럼 **상세한 기술 감사 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성**해 주시고, **맨 마지막에 기계 검증용 요약 JSON 블록 하나(`approval_issued: false`)를 붙여** 주세요.

예시(마지막 블록):

```json
{
  "case_id": "D03-P2R12-FINAL-AUDIT-001",
  "audit_round": "v8.43",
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
- 이 문서 또는 `00-CASE-MANIFEST.json`의 어떤 필드도 승인을 뜻하지 않습니다.

---

## 7. 경로 · 커밋 고정 URL 안내

- **raw URL 템플릿**: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/<path>`
- **이 감사 팩** (`d03-p2r12-audit-pack-20261231/`):
  - `00-CASE-MANIFEST.json`
  - `01-AUDIT-REQUEST.md` (이 문서)
  - `SHA256SUMS.txt` (위 2파일 비순환 체크섬)
- **증거 4폴더**: `d03-p2r12-a-product-financial-20261231/` · `d03-p2r12-b-guard-v3-compat-20261231/` · `d03-p2r12-c-gate-assurance-20261231/` · `d03-p2r12-g-final-integrated-20261231/`
- 커밋 고정 예: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/d03-p2r12-audit-pack-20261231/00-CASE-MANIFEST.json`
- `d03-p2r12-audit-pack-20261231/00-CASE-MANIFEST.json`의 `folders[].entry_files[].raw`에는 모든 핵심 진입 파일의 커밋 고정 raw 링크(`<COMMIT_SHA>` 자리표시자)가 들어 있습니다. `tree` 링크가 아니라 raw 링크를 사용해 주세요.

`<COMMIT_SHA>`에는 `hk` 전달 메시지의 40-hex 커밋 SHA를 사용해 주세요(증거 4폴더 + 감사 팩이 모두 같은 커밋). 커밋은 자기 자신의 SHA를 담을 수 없으므로 이 문서와 매니페스트에는 자리표시자만 있습니다.

---

## 8. 체크섬

- `SHA256SUMS.txt`는 `00-CASE-MANIFEST.json`과 `01-AUDIT-REQUEST.md` 2파일을 나열하며 자기 자신은 제외합니다.
- 검증: `cd d03-p2r12-audit-pack-20261231 && sha256sum -c SHA256SUMS.txt` → **2/2 OK**
- 각 증거 폴더도 같은 방식으로 검증합니다 (`cd <folder> && sha256sum -c SHA256SUMS.txt`; **74 / 92 / 8 / 1,597** 항목).
- 감사 팩 3파일: `00-CASE-MANIFEST.json` · `01-AUDIT-REQUEST.md` · `SHA256SUMS.txt`.
