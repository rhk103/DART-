# D-03 P2-R15 최종 감사 요청서 — 외부 독립 기술감사 v8.46

- **case_id**: `D03-P2R15-FINAL-AUDIT-001`
- **선행 케이스**: `parent_case: D03-P2R14-FINAL-AUDIT-001` · `parent_d03_commit: 5a5cfe71c056d1726b9c9f23351c74a60e9a9245` (v8.45 감사 대상 패키지)
- **이 커밋의 git 부모**: `71a143a0e9fd72f7d28b0a24a12a8162f258fb21` — `rhk103/DART-` 현 `main` HEAD(`feat(iaas): publish C1 design remediation R2.3 Pilot-025 (iaas-c1-remediation-r2-3-pilot-025/, 33 files) for Astra Round 6 review`). 직전 D-03 게시 커밋 `5a5cfe71…` 이후 이 커밋 전까지 IAAS 전용 커밋 2건(Pilot-024 `9ac5245362ec…`, 35파일 · Pilot-025 `71a143a0…`, 33파일)이 main에 추가돼 있으며, 이번 단일 커밋의 **1,348파일은 전부 `d03-p2r15-*` 경로**입니다(IAAS 항목 0).
- **작성**: 2026-12-31 (Asia/Seoul) — `generated_at_utc`·`generated_at_kst` 실측 시각은 `00-CASE-MANIFEST.json`에 있습니다(실제 시스템 시계 자동 기록).
- **감사 라운드**: **`v8.46`** (`audit_round_target: v8.46` · `audit_round_version: v8.46`)
- **상태**: **`approval_issued: false`** · **`operationalCutoverReady: false`** — 이 문서는 외부 독립 기술감사 `v8.46`에 대한 **감사 의견 요청서**이며, 어떤 승인서·합격 판정도 아닙니다.
- **격리**: `d03_only: true` · `iaas_mixed: false` — 이 감사 팩과 증거 4폴더는 **`D-03` 전용**이며 `IAAS` 자료·코드·폴더와 완전히 분리돼 있습니다(같은 커밋에 IAAS 항목 0).
- **저장소**: `rhk103/DART-` (공개) · **이 감사 팩 경로**: `d03-p2r15-audit-pack-20261231/`
- **단일 커밋**: 이 감사 팩 3파일과 증거 4폴더(합 **1,345파일**)가 **같은 단일 커밋**에 추가됩니다(총 **1,348파일**). 커밋 40-hex SHA는 `hk` 전달 메시지에 있으며, 아래 모든 경로(`<COMMIT_SHA>` 치환)에 사용합니다.
- **대응 감사 의견**: `d03-v845-audit-reply-20261231.txt` — 3,475줄 · 144,392 B · sha256 `c4ec21ff350eb9f9ea6c02588e2f203c1d71c5feb8cb650128bc6e534bd4a32c` (무수정 입력, `parent_d03_commit` `5a5cfe71…` 고정, 감사 기준 시각 2026-12-31 20:33:05 KST, `approval_issued: false`).

---

## 0. 자기완결 안내 — 이 요청서만으로 감사를 시작하는 방법

1. **커밋 고정 raw URL 템플릿**: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/{path}`
   - 예: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/d03-p2r15-audit-pack-20261231/00-CASE-MANIFEST.json`
   - `main` 최신은 쓰지 말고 반드시 hk 전달 메시지의 `<COMMIT_SHA>`로 고정해 주세요.
2. **기계 판독 매니페스트**: `d03-p2r15-audit-pack-20261231/00-CASE-MANIFEST.json` — 4폴더 핵심 진입 파일의 경로·바이트·SHA-256·raw 경로, 폴더별 파일 수·총 바이트, 최종 단일 지문(4값), 기준선·격리 후보 식별자, v8.45 지적 해소 매핑, 승인 상태, 투명 고지, 생성 시각(UTC·KST).
3. **무결성 확인**: 각 폴더의 `SHA256SUMS.txt`(자기 자신 제외 비순환)로 폴더 전 파일을 검증합니다.
   - `cd <folder> && sha256sum -c SHA256SUMS.txt` (항목 수 **77 / 106 / 29 / 1,129**)
4. **감사 팩 자체 체크섬**: `d03-p2r15-audit-pack-20261231/SHA256SUMS.txt` — `00-CASE-MANIFEST.json`·`01-AUDIT-REQUEST.md` 2파일 수록, `SHA256SUMS.txt` 자신은 제외(비순환), `sha256sum -c` **2/2 OK**.

---

## 1. 최종 단일 지문과 기준선

| 항목 | 값 |
|---|---|
| **최종 단일 지문 (raw, 최초 선동결 빌드)** | **`672fc79c8733f641502c11330aa078eeb138c1b65b717478226dd6a9fb0bbbd5`** |
| **최종 단일 지문 (raw, 클린 최종 재빌드)** | **`a4e928644d99a828221d8c4f6876b95a22c9b5a3d6621dee38d8dc30de670869`** |
| **최종 단일 지문 (스탬프 정규화)** | **`672fc79c8733f641502c11330aa078eeb138c1b65b717478226dd6a9fb0bbbd5`** — = 최초 raw와 일치(194/194) |
| **최종 단일 지문 (경로+스탬프 정규화)** | **`1cb386368156cf5248599258e8186ab6689010e8c1f965b181ef529c90a484d1`** (경로 의존 api 58 · admin 0) |
| 지문 정의 | `results/final-single-fingerprint-{first,final,normalized,pathstamp-normalized}.manifest.sha256` 파일의 SHA-256. 각 매니페스트는 소스 트리 추적파일 1,505 + api dist 194 + admin dist 104 = **1,803줄**(214,420 B)의 정렬된 `sha256  path` 목록 |
| raw ↔ 스탬프 정규화 차이 | raw 최초 `672fc79c…` ↔ raw 클린 최종 `a4e92864…`의 차이는 **api dist 3파일**(`app.mjs`·`index.mjs`·`routes/health.mjs`)의 빌드 스탬프 2토큰(`version=YYYYMMDD-HHMM`, `buildTime=ISO8601+09:00`)뿐 → 스탬프 정규화 후 **194/194 일치**, 결합 정규화 = 최초 raw. 최초 빌드 스탬프 `version=20261231-2234 commit=d3090be buildTime=2026-12-31T22:34:59+09:00` · 클린 최종 `version=20261231-2304 commit=d3090be buildTime=2026-12-31T23:04:49+09:00` |
| **first/final 정의 · EXT-R8-15 이행** | 최초 클린 빌드(22:35:00 api / 22:35:11 admin) 직후 **22:35:16** 첫 명령으로 `first` 매니페스트 4종(소스 1,505 · api dist 194 · admin dist 104 = 1,803줄, 결합 `672fc79c…`)을 **선동결**하고 22:35:22 api/admin dist를 **읽기전용 사본** `dist-first-frozen/`으로 동결했습니다. 전체 `node --test`(22:36:57 시작)·골든63·지정 회귀·DB54 3배치·PG/HTTP 회귀·Chromium 3종은 **전부 이 first 산출물**에서 실행했고, 최종 판정기·매트릭스 생성(23:16:32)은 그 뒤에만 수행했습니다. 원복 뒤 클린 재빌드(23:04:49 → 23:04:54) → `final` 매니페스트(23:04:59). 동결 사본 무결성 재확인(23:06:04): api 194/admin 104 `matchesFirstManifest: true`, 불일치 0 (`results/first-frozen-integrity.json`). |
| 3계층(경로+스탬프 정규화) | api dist 일부 파일(58파일)의 빌드 루트 절대경로 토큰(`/workspace/.tmp/d03_r15g/dart`)을 `<BUILD_ROOT>`로 치환 + 스탬프 2토큰 정규화(admin dist 경로 의존 0). `manifest-contract-check.json` **allPass true · errors []** |
| 소스 트리 지문 (1,505파일) | **`8dbe6f1c1e074ed748525a82e50662b4cae0002b5022b9bc2e67dcf8e863c65a`** (`results/source-files-final.sha256`, first=final, `results/fingerprint-separation.json` `sourceTree.fingerprintSha256`) |
| api dist 지문 (194파일) | 최초 raw `492010000ac00076a2b45d9fed8dffcf5ac7ee28d893020d3f8adefcb620c9ff` · 클린 최종 raw **`76d6fb8e60047bbb7cc4cc739f03d5545a9a0ba6d092f79a087c55a3e56cc331`** — R14-G와 동일 194파일 |
| admin dist 지문 (104파일) | **`48f0ac02dd6f90942a48b5869b761fc8e473fa74d3a96ae052e4726be2c0b02a`** (first=final, admin 소스 무변경·결정적 빌드) |
| **최종 누적 패치 (HEAD → 최종 R15 저장소)** | `d03-p2r15-g-final-integrated-20261231/cumulative-r15-from-head.patch` — **110파일** · 2,490,949 B · **`06d7e806f19b24255574464a77ec599444c1529539e3b54bd215cfffa250ccc4`** |
| R14-G 기준 델타 패치 (R14-G → 최종 R15 저장소) | `d03-p2r15-g-final-integrated-20261231/r15-delta-from-r14g.patch` — **2파일** · 102,888 B · **`52f2f1064bbfccfcc9c088b7b28c7c391db6ff6c59c8f31d4f798a39e6e930ff`** (= 입력 `r15a-from-r14g.patch`와 바이트 동일) |
| R15-A 단독 패치 (R14-G → R15-A) | `d03-p2r15-a-product-financial-20261231/r15a-from-r14g.patch` — 2파일(수정 1 + 신규 시험 1) · 102,888 B · `52f2f106…` |
| R15-B 단독 패치 (r14b-1 가드 → r15b-1 가드) | `d03-p2r15-b-guard-contracts-20261231/r15b-from-r14b.patch` — 1파일(`scripts/rollback_guard.mjs`, 저장소 밖) · 651줄 · 49,444 B · `84ca2db58552423254d54aeaff4fe2bf263595c8ac800511f2c1e952a9f116c0` |
| 입력 R14-G 누적 패치 (HEAD → R14-G) | `d03-p2r14-g-final-integrated-20261231/cumulative-r14-from-head.patch` — 109파일 · 2,426,057 B · `22a83d450d3a5e19be7547a7df6295eaf2c928935c5edb34d214d76f9b1520c9` (R14 게시물 `5a5cfe71…`의 동결 입력, 무수정) |
| 입력 외부 감사 원문 v8.45 | `d03-v845-audit-reply-20261231.txt` — 3,475줄 · 144,392 B · `c4ec21ff350eb9f9ea6c02588e2f203c1d71c5feb8cb650128bc6e534bd4a32c` (무수정) |
| 운영 도구 (제품 패치 미포함) | `d03-p2r15-b-guard-contracts-20261231/scripts/rollback_guard.mjs` — toolVersion **`r15b-1`** · **200,390 B · 3,110줄(LF)** · **`4183a2648af9495ebb57397f5468bd9c149af056d2de248233646fa22731df8d`** (기준 `r14b-1`: 180,261 B · 2,871줄 · `c2a71b79586f808c3ea63bf205e9a00e7eb2abcbe276093155c611e760b4ca00`) |
| R15-C 판정기 · 자체시험 · 빌더 | `gate_evaluator_r15.py` 161,006 B · `7ea9ebcd7b2868c5b40acab6992fce40534facd63df22b8da56e9dff8f04c76b` · `gt_self_test_r15.py` 73,844 B · `145872da633bd4b75648b87e48ce473b4c3f5c5847574f4353a5545d8c057c0b` · `make_final_gate_matrix_r15g.py`(입력 R15-C) 147,508 B · `b1626f9dc4a04742f74f8e584ba3b236f28d571b9f62d623a96fe49c050c6a7f` · `golden63_compare_r15g.py` 8,098 B · `64b68b240f14e5ddd028d0511786620af857d1a406d0bb090bf254ca99473ff7` · `cmp_full_tests_r15g.py` 16,020 B · `158a94b196b948d6497f199cd7778173b7499ec2af685a2d95391e2ea19b5443` · `allpass_scope_check_r15c.py` 5,333 B · `48559b2ad99525a01ec485d13a5a12b50e054b983030889cbb370604363a934a` · `relocation_check_r15c.py` 8,540 B · `1d34db6b319888c35f5ec89b2ec0a764a5b78b4d057b7646863d0d33ed3d84e5` · `make_final_gate_matrix_r15g.py`(R15-G 적응본) 151,630 B · `1a175414a5280294d04350958557fda858940ad25e9d222cf7160ef57cd1a113` |
| **제품 기준선 (읽기 전용)** | `rhk103/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` · tree `95eee996c889d0c798efe51148efaf2d13bf49b8` — **이 게시 작업으로 변경 0** (`product_baseline`) |
| **격리 통합 후보 (R15-G)** | commit `d3090bee8dca54a56cd564e5a3932ff462ac5c24` · tree `47270803319b5a5cdd2db4f98a2edac759aa18a8` · 추적 1,505 · HEAD 대비 110파일 · R14-G 대비 2파일 (`isolatedCandidate` — `results/patch-verification.json`·`FINAL-GATE-MATRIX.json`; **EXT-R6-02 분리 기록**) |
| 승인 상태 | **`approval_issued: false`** (기술 승인·제품 반영·릴리스 승인 없음) · **`operationalCutoverReady: false`** |

**지문 재계산 방법**: `results/final-single-fingerprint-final.manifest.sha256` 파일을 받아 `sha256sum` → `a4e92864…`이어야 합니다. 최초 선동결 매니페스트(`…-first.manifest.sha256`)와 스탬프 정규화 매니페스트(`…-normalized.manifest.sha256`)의 `sha256sum` → `672fc79c…` (= 최초 raw). 경로+스탬프 정규화 매니페스트(`…-pathstamp-normalized.manifest.sha256`) → `1cb38636…`. 매니페스트는 소스(무접두) + `api-dist/` + `admin-dist/` 경로의 1,803줄(214,420 B)이며 `manifest-contract-check.json` **allPass true · errors []**입니다.

**패치 적용 확인(보고서 기록)**: `cumulative-r15-from-head.patch`는 제품 HEAD `2d06f523`의 깨끗한 `git archive`에서 `git apply --check` rc 0 → 적용 후 tree `47270803…` = 후보 tree(diff 0). `r15-delta-from-r14g.patch`는 깨끗한 R14-G(tree `617ef63c…`)에 같은 방식으로 적용 → tree `47270803…`(diff 0). `cumulative-r14-from-head.patch`는 HEAD에서 적용 → tree `617ef63c…`. `r15b-from-r14b.patch`는 기준 가드(`r14b-1` `c2a71b79…`)에 적용해 `4183a264…` 바이트 동일. 통합 순서는 HEAD archive(1,440) → R14-G 누적 109(1,504) → R15-A 2(1,505) + 운영 가드 r15b-1(저장소 밖 1파일) + R15-C 스크립트 7(저장소 밖), 텍스트 충돌 0 · 수동 병합 0 · **3단위 파일 겹침 0**(R15-A 2 · R15-B guard 1(저장소 밖) · R15-C 스크립트 7(저장소 밖)). 최종 추적 **1,505파일**, HEAD 대비 변경 **110파일**(R14-G 109 + R15-A 신규 시험 1), DDL·SQL 마이그레이션 변경 **0**. 신규 1파일: `artifacts/api-server/test/d03-r15a-financial-range-exactness.test.mjs`. R15-A delta 2파일: `artifacts/api-server/src/routes/admin/shared.ts`(수정, +696/−80) + `artifacts/api-server/test/d03-r15a-financial-range-exactness.test.mjs`(신규, F14-01~18).

---

## 2. 5폴더 구성과 핵심 결과 요약

| # | 폴더 | 트랙 | 파일 수 | 바이트 | SHA256SUMS | 판정 |
|---:|---|---|---:|---:|---|---|
| 1 | `d03-p2r15-a-product-financial-20261231` | **R15-A** — 원본 금액·최대 합계·배정 불가·예산/정수 안전성 (`EXT-R14-01`~`05`·`M01`~`M02`) | 78 | 1,821,454 | 77/77 OK (`746d9c90…`) | VERIFIED |
| 2 | `d03-p2r15-b-guard-contracts-20261231` | **R15-B** — 운영 가드 `r15b-1`: RESTORE 신원·상태 계약·전달/마감시간 (`EXT-R14-06`~`09`) | 107 | 1,370,600 | 106/106 OK (`aea68340…`) | VERIFIED |
| 3 | `d03-p2r15-c-gate-assurance-20261231` | **R15-C** — 게이트 판정기·개별 단언 결박·골든63 직접 비교·canonical 경로·CG-13~26 (`EXT-R14-10`~`12`·`14`·`M03`~`M06`) | 30 | 859,150 | 29/29 OK (`d055728e…`) | EVIDENCE_CONDITIONS_MET |
| 4 | `d03-p2r15-g-final-integrated-20261231` | **R15-G** — 3단위 통합·EXT-R8-15 선동결 지문·전체 node 1,714·DB54·Chromium·RB-01~159 160/160·R15-C FULL 39/39·GT-01~66 66/66·CG-01~26 26/26·`FINAL-GATE-MATRIX.json`(3단위 분리 상태, 단일 `allPass` 키 없음) | 1,130 | 37,838,390 | 1,129/1,129 OK (`69afcfc8…`) | COMPLETED |
| | **증거 4폴더 합계** | | **1,345** | **41,889,594** | **1,341항목** | |
| 5 | `d03-p2r15-audit-pack-20261231` (신규 감사 제어 폴더 3파일) | 감사 팩 | 3 | (자기 제외 2파일 체크섬) | 2/2 OK | — |
| | **총계 (단일 커밋)** | | **1,348** | | | |

폴더별 `SHA256SUMS.txt` 항목 수는 **77 / 106 / 29 / 1,129**(합 1,341, 자기 제외 비순환)이며 게시 전 `sha256sum -c` 전건 OK를 확인했습니다. 각 폴더의 자세한 내용은 첫 번째 진입 파일(`00-R15A-REPORT.md` / `00-R15B-REPORT.md` / `00-R15C-REPORT.md` / `00-R15G-INTEGRATED-REPORT.md`)에 있습니다.

**3단위 최종 상태**: **`R15-A VERIFIED · R15-B VERIFIED · R15-C EVIDENCE_CONDITIONS_MET`** (`FINAL-GATE-MATRIX.json` `unitStates`; 단일 `allPass` 키 부재 — 평가 조건 충족과 업무 안전성·기술 준비도·승인·운영 전환 준비는 분리, `technicalReadiness=businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR`, `approvalIssued=false`, `operationalCutoverReady=false`).

### R15-A — `d03-p2r15-a-product-financial-20261231/` (`00-R15A-REPORT.md`, `r15a-from-r14g.patch`, `results/*`, `logs/*`, `scripts/*`)

- 대응 지적: `v8.45` **`EXT-R14-01`·`02` (BLOCKER 위험)** · **`EXT-R14-03`~`05` (MAJOR)** · **`EXT-R14-M01`~`M02` (MINOR)** — 제품 소스 수정 1파일(`artifacts/api-server/src/routes/admin/shared.ts`, +696/−80, `df9e909a79fcb247652a2d4800da25c912d0989103553e5ea0d72df3e1007e1c`) + 신규 시험 1파일(`d03-r15a-financial-range-exactness.test.mjs`, F14-01~18, `634cee27…`). DDL 0.
- 교정 전 → 교정 후(실측): 신규 단위 F14 **0/18 → 18/18 PASS**(`results/f14-prefix-unit.log` → `results/f14-post-unit.log`) · HTTP `r15a_verify`(실 PG18.7 `127.0.0.1:55477`) **0/6(2/15 checks) → 6/6(15/15 checks) PASS**(FIN-H11~H16, `results/r15a-verify-prefix/` → `results/r15a-verify/`) · 기존 회귀 단위 R14-A **20/20** · R13-A **22/22** · ZK **19/19** · OW **10/10**, HTTP `r14a_verify` default **4/4(12/12)** · budget3 **1/1(4/4)** · `r13a_verify` **14/14(26/26)** · `r12a_verify` **17/17(37/37)** · `r11a_verify` **9/9(19/19)** · `d10b_verify` **18/18(41/41)** · `tsc` 4종 rc 0(0B) · 골든63 **0/0** · 변이 **MUT-R15A-01~15 14 KILLED · `MUT-R15A-09` 생존 공개**(전건 원본 복원 동일) · `r15a-from-r14g.patch` 2파일 102,888 B `52f2f106…`.
- **EXT-R14-01 (BLOCKER 위험) — 원본 행 금액 ↔ 선택 해석 금액 증거 분리**: `FinancialFeasibleMinAssignmentRow`에 `rawRowAmount`(원래 물리 행 투자금액, 미기재·보류 null) · `selectedInterpretationAmount`(선택 해석 단위 금액) · `bucketAmount`(legacy 호환 별칭) · `amountAgreement(MATCH/DIFFERENT/UNKNOWN)` · `evidenceState(OBSERVED_AND_SELECTED/CONFLICTING_ALTERNATIVE/CANDIDATE_ASSIGNMENT/UNCONSTRAINED_ASSIGNMENT/UNIT_ASSIGNED_AMOUNT_UNOBSERVED/UNASSIGNED)` · `rowIdentityBasis` 분리 보존. `feasibleMinProof.unitAmountClaims`에 확정 단위별 원문 금액 주장 전부(`observedAmounts`)와 선택 금액(`selectedAmount`)을 함께 보존. `PROVEN_UNIT`은 행→단위 배정 근거일 뿐 원문 상충 금액의 확정을 뜻하지 않음. **F14-01·02·03·16·18** · **FIN-H16**(원본 금액 [70,90,70,90]·행 키 보존).
- **EXT-R14-02 (BLOCKER 위험) — 최대 합계에 동일 공동 소유권 배정 제약 적용**: `evaluateOwnershipInterpretationMaximum()` 신규 — 최소와 같은 해석(충돌 단위 금액 선택)과 같은 제약(한 키=한 금액, 행은 후보 키에 배정, 같은 단위·같은 금액 중복 합산 금지) 아래 실현 가능한 최대를 탐색. `feasibleMaximum` · `feasibleMaximumStatus(EXACT/RELAXED_UPPER_BOUND/UNCONFIRMED)` · `feasibleMaximumProof`(선택 단위·행 배정·`relaxedUpperBound`·사유) 추가. 기존 `possibleTotalMax`는 `possibleTotalMaxKind: "RELAXED_ROW_SUM_UPPER_BOUND"`로 명시한 **단순 행 합산 완화 상한**으로 유지하고 `relaxedUpperBound`에 같은 값을 둠. 문구는 `실현 가능한 최대 합계 X · 행 합산 상한(완화) Y`로 분리. `fundingComparison`은 실현 최소·실현 최대 기준으로만 산정하고, 최대가 EXACT가 아니면 행 합산 상한만으로 `POSSIBLE_EXCESS`를 주장하지 않음(UNKNOWN·사유 코드). **F14-05**(FIN-H06 실현 최대 270억 vs 완화 540억 분리) · **F14-06**(FIN-H08 조달 300억 → WITHIN) · **F14-07**(경계 200억 WITHIN) · **F14-08**(199억 DEFINITE_EXCESS) · **FIN-H11~H14**.
- **EXT-R14-03 (MAJOR) — 실행 가능 해석 0건에서 확정 초과·최대 금액 표현 차단**: `acceptedInterpretations === 0`·`INCONSISTENT_EVIDENCE`이면 `fundingComparison="UNKNOWN"` · `fundingComparisonBasis="INCONSISTENT_OWNERSHIP_EVIDENCE"`로 강등하고 `feasibleMaximum=null` · `feasibleMaximumStatus="UNCONFIRMED"` · `possibleMaxRatioPercent=null`. 사람 문구는 `실현 가능한 최대 합계 미확정`으로 바꾸고 **숫자 최대 합계(540억)를 표시하지 않는다**(`DEFINITE_EXCESS` 부재). `fundingComparisonBasis`로 `FEASIBLE_MINIMUM_EXCEEDS_FUNDING` · `FEASIBLE_RANGE_EXCEEDS_FUNDING` · `FEASIBLE_MAXIMUM_WITHIN_FUNDING` · `LOWER_BOUND_EXCEEDS_FUNDING` · `RELAXED_UPPER_BOUND_WITHIN_FUNDING` · `INCONSISTENT_OWNERSHIP_EVIDENCE` · `RANGE_UNCONFIRMED` 구분. **F14-09** · **FIN-H15**.
- **EXT-R14-04 (MAJOR) — 전처리·분기 비용·재귀 깊이까지 예산 상한**: `chargeOwnershipCoverWork()`로 최상위 전처리·해석별 버킷 필터링/제약 구축·제약 스캔·후보 키 분기 시도마다 `consumeOwnershipCoverStep()` 차감. `OwnershipCoverSearchBudget`에 `depthExceeded`·`maxDepthObserved`·`depthLimit=128` 추가, 최소 탐색·최대 탐색·해석 열거 3층 모두에서 재귀 깊이 제한. 예산·깊이 중단 시 `CONSERVATIVE_ONLY` 강등 + `RECURSION_DEPTH_EXCEEDED` 사유·코드(`OWNERSHIP_COVER_RECURSION_DEPTH_EXCEEDED`). `resolveOwnershipCoverSearchBudget()`은 명시 인자·환경변수 모두 **기본 상한 400,000을 넘겨 확대할 수 없도록 절감**하고 `searchBudgetCap`·`searchBudgetRequested`·`searchBudgetWasCapped` 증거 기록. **F14-11~14**.
- **EXT-R14-05 (MAJOR) — 정수 표현 한계와 소유권 불가능성 분리**: `OwnershipCoverOutcome`·`OwnershipInterpretationOutcome`에 **`ARITHMETIC_UNREPRESENTABLE`** 추가. solver 내부 `runningCost`·`extraTotal`·하한 합산은 `safeAddAmount()`로 검사하고 넘치면 `INCONSISTENT_EVIDENCE`가 아닌 `UNSAFE_INTEGER_SUM`으로 기록. `arithmeticUnrepresentableInterpretations` 수 보존, 모호 사유 코드 `OWNERSHIP_ARITHMETIC_UNREPRESENTABLE`(소유권 용량 충돌 코드 `OWNERSHIP_UNIT_CAPACITY_CONFLICT`와 분리). **F14-15**.
- **EXT-R14-M01**: `searchStepsDefinition: "CONSUME_CALLS_INCLUDING_PREPROCESSING_BRANCHING_SEARCH_AND_EXHAUSTION_DETECTION"` 추가·타입 주석 명문화. **EXT-R14-M02**: `interpretationCountsState: COMPLETE | PARTIAL_BUDGET_ABORTED | PARTIAL_RECURSION_DEPTH_ABORTED | NOT_RUN` 추가 — 예산·깊이 중단 시 부분 집계임을 명시. **추가(F14-04)**: 물리 행 키 누락 + 표시 이름 중복이면 `AMBIGUOUS_ROW_IDENTITY`·`OWNERSHIP_ASSIGNMENT_AMBIGUOUS_ROW_IDENTITY`로 `CONSERVATIVE_ONLY` 강등, 확정 배정 증거 미생성.
- **생존 변이 공개**: `MUT-R15A-09`(최소 탐색의 깊이 검사 1곳만 무력화)은 최대 탐색 층의 깊이 검사가 동일 상한을 계속 강제해 F14-14가 여전히 `RECURSION_DEPTH_EXCEEDED`로 통제됨(이중 방어로 생존). 3층 모두 무력화한 `MUT-R15A-15`는 KILLED.

### R15-B — `d03-p2r15-b-guard-contracts-20261231/` (`00-R15B-REPORT.md`, `r15b-from-r14b.patch`, `scripts/rollback_guard.mjs`(r15b-1), `scripts/rollback_guard_r14b-1-baseline.mjs`, `results/*`)

- 대응 지적: `v8.45` **`EXT-R14-06`~`09` (MAJOR)** — 저장소 밖 운영 도구 `scripts/rollback_guard.mjs` 1개 파일 전용(제품 코드 무변경).
- 결과(`r15b-1` `4183a264…`, 3,110줄·200,390 B): **최종 R15-G v3 통합 트리**에서 **RB-146~159 14/14**(post 반복 2회 14/14 · r14b-1 기준선 pre 대조 14/14 결함 재현) · **RB-120~145 26/26** · **RB-107~119 13/13** · **RB-88~106 19/19** · **RB-74~87 14/14** · **RB-01~73 74/74** = **RB-01~159 160/160** · **IS TRUE CHECK 10/10**(`newAllMatch:true`·`oldAllMatch:false` — 레거시 `operation=NULL,restoreOf=7` 1건만 불일치, `tablesAfterReset 45`, `leftoverScratchTables []`) · 최종 클린 재빌드 뒤 160/160·10/10 재확인 · 변이 **MUT-R15B-01~17 16 KILLED · `MUT-R15B-12` 생존 공개**(`restoredIdentical:true`=`4183a264…`) · `operationalCutoverReady=false`.
- **EXT-R14-06 (MAJOR) — 손상 v3 RESTORE 대상 신원·원본 귀속**: `restoreTargetIdentityIssue`·`restoreTargetAttributionIssue` 신설 — 대상 접수번호 부재 `RESTORE_TARGET_RECEIPT_IDENTITY_ABSENT`(unproven), 대상 공시 ID 형상 오류 `RESTORE_TARGET_DISCLOSURE_IDENTITY_INVALID`(unproven), 대상 봉투의 `originReceiptNo/originDisclosureId` 불일치 `RESTORE_TARGET_ATTRIBUTION_SCOPE_MISMATCH`(conflict), `originCorrectionId`≠대상 행 id `RESTORE_TARGET_ATTRIBUTION_ROW_MISMATCH`(conflict). 손상 경로(`independentShapeProvenance`)와 정상 direct 경로(`rollbackTrustIssue`)에 동일 적용, 강제 격리 목록 등록 → rc 3 `UNTRUSTED_PROVENANCE_QUARANTINED`·대체 초안 미보존·DB 무변경. **RB-146·147·148** · MUT-R15B-01~04·17 KILLED. (RB-146 접수번호 부재는 실 스키마 `receipt_no NOT NULL`이라 샌드박스에서만 제약을 잠시 해제해 도달, RB-147 공시 ID NULL은 실 스키마에서도 자연 도달.)
- **EXT-R14-07 (MAJOR) — 상태 계약**: `commitOutcome` 닫힌 허용목록(`COMMITTED`·`COMMITTED_RECHECK_FAILED`·`COMMIT_OUTCOME_UNKNOWN`·`ROLLED_BACK`·`NOT_STARTED`) 밖의 문자열은 `commitOutcome:unregistered:<값>` 위반(`stateContractValid=false`, NOT_STARTED 강등 금지, rc 0 → 1 강제). 상태 계약 위반 fail-closed에서 `rollbackAllowed` 포함 행동 권한 전부 false. 최종 파생 `reconciliationRequired`/`operatorInterventionRequired`/`databaseReconciliationRequired`/`evidenceRepairRequired`가 true인데 `legacyCodeStartAllowed=true`인 조합을 최종 불변식으로 차단. **RB-149~151**(r14b-1 결함은 `probe-r14b-1.json` 추출 단위 시험으로 증명) · MUT-R15B-05~07 KILLED.
- **EXT-R14-08 (MAJOR) — fallback 선기록·내구성**: 2단계 수명주기 — ① 작성 시점에 아직 모르는 값은 `PENDING`/null(임시 스냅샷) → ② fallback 쓰기·file fsync·dir fsync·재읽기·stderr 시도가 끝난 뒤 실제 관찰값으로 같은 파일을 inode 확인 후 갱신(`snapshotPhase:"FINAL_AFTER_DELIVERY"`). `contentWritten`·`fileSynced`·`directorySynced`·`readbackVerified`·`delivered`·`durable`·`stderrDelivery` 분리 — `durable = written && directorySynced`(부모 fsync 실패 시 false). **RB-152·153** · MUT-R15B-08·09 KILLED.
- **EXT-R14-09 (MAJOR) — 전체 출력 마감시간**: 하나의 절대 벽시계 예산(`deliveryStartedAt + ROLLBACK_GUARD_RESULT_DELIVERY_TIMEOUT_MS`)을 stdout·fallback·stderr·fallback 갱신·stderr 마커가 공유. 채널별 하위 마감 분배(stdout=남은 예산 50%, stderr=남은 예산 50%, 전체 마감 절대 불변). `writeAllSyncFd`가 EAGAIN뿐 아니라 **성공한 부분 쓰기 뒤에도** 경과 검사. `resultDelivery`에 `deliveryBudgetMs`·`deliveryElapsedMs`·`stdoutDeadlineMs`·`stderrDeadlineMs`·`deliveryDeadlineExceeded` 기록. rc 7 DB 재대조 정책: 백업·완료 기록에 `runId` 기록 + 헤더에 "rc 7은 DB 무변경을 뜻하지 않는다… runId로 DB 변경과 운영 증거를 재대조" 명시. **RB-154~157** · MUT-R15B-10·11·13·14 KILLED. **RB-158·159**는 기존 보호(전체 행 신원 집합 지문·백업 행별 재대조)의 적용 범위 확인 시험(r14b-1에서도 PASS, MUT-R15B-15·16으로 검출력 확인).

### R15-C — `d03-p2r15-c-gate-assurance-20261231/` (`00-R15C-REPORT.md`, `scripts/gate_evaluator_r15.py`, `scripts/gt_self_test_r15.py`, `scripts/make_final_gate_matrix_r15g.py`, `scripts/golden63_compare_r15g.py`, `scripts/cmp_full_tests_r15g.py`, `results/*`)

- 대응 지적: `v8.45` **`EXT-R14-10`·`11`·`12`·`14` (MAJOR)** · **`EXT-R14-M03`~`M06` (MINOR)**.
- 결과: `results/r15-full-evaluation.json` (`7ea9ebcd…` 평가기) — **FULL 39/39 통과**(동결 R10-G 증거 루트, G01~G39) · `evaluationSucceeded=true` · `evaluationComplete=true` · `coverageComplete=true` · `evidenceConsistent=true` · `verifiedGateCount 27` · `passingGateCount 39` · `failedGates []` · 상태 분포 `VERIFIED` 27 · `BASELINE_UNCHANGED` 2(G11,G12) · `CONTRACT_TRANSITION` 7(G13,G15,G16,G20,G22,G24,G39) · `KNOWN_LIMITATION_REPRODUCED` 1(G21) · `DISCLOSED` 2(G32,G33) · `overallState EVIDENCE_CONDITIONS_MET` · **`allPass` 키 없음** · `approvalIssued=false` · `technicalReadiness=businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR`.
- **EXT-R14-10 (MAJOR) — 요약값과 개별 단언의 직접 결박**: 판정기(빌더 1a175414·b1626f9d)는 요약을 신뢰하지 않고 개별 자료에서 재계산해 대조한다. HTTP 6종×post/fs 12파일의 `cases[].checks[]`·`caseId` 중복·`passedCases`/`failedCases` 재계산, RB 16파일 292 체크·ID 집합 재계산, Chromium 3종 `checks[]`, DB54 **51파일 정확 등록 집합**, 변이 15+17 개별 결과, 골든63 원본 문서, 전체 node TAP footer 재계산 — 전부 요약과 대조. 실패는 `failClosed.violations` `{code, unit, message}`와 `errorCodes`로 코드화(`HTTP_CHECK_FAILED`·`HTTP_CHECK_COUNT_MISMATCH`·`RB_ID_SET_MISMATCH`·`DB54_FILE_SET_MISMATCH`·`DB54_NEGATIVE_COUNTER`·`FULL_NODE_FOOTER_MISMATCH`·`MUTATION_SUMMARY_MISMATCH` 등). **CG-13~19·26**.
- **EXT-R14-11 (MAJOR) — 골든63 직접 비교 기준선·지문 검증**: `golden63_compare_r15g.py` → `results/golden63-compare-r13g-to-r14g.json` — 양쪽 입력 파일 SHA-256(`7de6baac…`·`0fc4e14d…`)·문서 ID 집합 지문(`ae4aa1df…` 양쪽 동일)·필드 계약 지문(`bb64d3c7…` 양쪽 동일)·`changedDocs 0·changedFields 0`, 원본 문서에서 재계산. R14-G 라벨 오기(`R12-G`) 정정 기록(원문 보존). **CG-20·21·22** 및 R15-G의 `golden63DirectCompare`(R14-G→R15-G `0fc4e14d…` → `08ac5c3c…`, `bindingOk true`).
- **EXT-R14-12 (MAJOR) — CG 예상 코드 정확 일치**: 각 CG에 `expectedOutcome`·`expectedCode`·`expectedUnit` 선언. `CONTROLLED_REJECTION`(기대 단위·기대 코드 정확 존재)만 `detected=true`; 일반 예외는 `EVALUATOR_ERROR`(CG-23), 목표 외 코드만 있는 거부는 `WRONG_TARGET_NOT_COUNTED`(CG-24)로 검출 계상 제외. **CG-01~26 26/26 계약 충족** — DETECTED 24 + EVALUATOR_ERROR 1 + WRONG_TARGET 1, `casesPassed 26`, `baselineCleanAccepted true`, `candidateEvidenceUnchanged true`, `originalInputUnchanged true`.
- **EXT-R14-14 (MAJOR) — canonical 경로 결박**: `qualify_evidence_path_errors`가 canonical POSIX 상대경로 강제(`.`/`..`/빈 세그먼트/역슬래시/물결/중복·후행 `/` 거부, `posixpath.normpath` 불변), `canonical_evidence_path_errors`가 `os.path.realpath` 루트 내부 + 존재 확인. 게이트 39건 `evidencePathErrors=[]`·`canonicalEvidencePathErrors=[]`, 공격 12종 전건 거부, **GT-61~66** 검출, `behaviorAssurance` 33개 불변식 전부 true(`canonicalPathNormalizationEnforced`·`realpathEscapeRejected`·`dynamicCandidateRootIdDerived` 신규 3).
- **GT 자체시험**: **GT-01~66 66/66 DETECTED · 82 subcase**(GT-01~16 16/16·18 · GT-17~32 16/16·28 · GT-33~46 14/14·16 · GT-47~53 7/7·7 · GT-54~60 7/7·7 · GT-61~66 6/6·6) · `realEvidenceUnchanged true`(동결 R10-G 루트 tree digest `bd5f115a…` 전후 동일, 1,676파일) · `literalPassPatternMatches 0`.
- **EXT-R14-M03**: `allPassScope` — 결정 JSON 10종 + 후보 평가결과에서 `allPass` 키 0건(중첩 포함), 후보 하위 검사 2건(`patch-verification.json summary.allPass`, `manifest-contract-check.json allPass`)은 check-scoped로 별도 열거. **EXT-R14-M04**: `candidate_root_id(stage) = <stage>-CURRENT-CANDIDATE`(기본 `R15-CURRENT-CANDIDATE`, `--candidate-stage`/`D03_CANDIDATE_STAGE`), evaluator 소스에 `R13-CURRENT-CANDIDATE` 리터럴 0건(G38 강제), GT-62·CG-25 검출. **EXT-R14-M05**: 실제 delta 패치 목록 = 1 수정(`shared.ts`)+1 신규 시험, 누적 110 = 109 + 신규 1 — 모순 문구 스캔 `verdict CONSISTENT`. **EXT-R14-M06**: `executionLineage` — 선동결 dist(298파일) vs R15-A 신규 단위시험의 별도 임시 esbuild 번들(`.r15a-shared-<pid>.mjs`, `usesFrozenDist=false`, delta 패치 L1217·1223·1230·1232) 분리 기록.
- 경로 이전 재현: 패키지+세 증거 루트(R10-G·R13-G·R14-G)를 `/workspace/tmp_r15c/relocated/`로 동일 이름 복사 → FULL 평가·매트릭스 재실행 → `gateDiff []`·`matrixTopLevelDiffKeys []`(`r15-reproduction-compare.json`).

### R15-G — `d03-p2r15-g-final-integrated-20261231/` (`00-R15G-INTEGRATED-REPORT.md`, `FINAL-GATE-MATRIX.json`, `cumulative-r15-from-head.patch`, `r15-delta-from-r14g.patch`, `results/*`, `logs/*`, `scripts/*`)

- 통합: 제품 HEAD `2d06f523` 깨끗한 `git archive`(1,440파일) → R14-G 누적 109(1,504) → R15-A 2(1,505) + 운영 가드 r15b-1(저장소 밖 1파일) + R15-C 스크립트 7(저장소 밖). 전 단계 `git apply --check` rc 0, **텍스트 충돌 0 · 수동 병합 0 · 3단위 겹침 0**, HEAD 대비 변경 **110파일**, 추적 **1,505파일**, DDL 0. 격리 후보 commit `d3090bee…` · tree `47270803…` (`results/patch-verification.json` `72c93c08…` allPass true).
- 결합 지문 4값 + 경로 정규화: raw 최초(선동결 22:35:16) `672fc79c…` / raw 클린 최종(23:04:59) `a4e92864…` / 스탬프 정규화 `672fc79c…`(= 최초 raw) / 경로+스탬프 정규화 `1cb38636…` · 1,803줄 · 214,420 B · `manifest-contract-check allPass true` · 동결 사본 무결(api 194/admin 104) · `execution-timeline.jsonl` first 22:35:16 · final 23:04:59.
- 정적·빌드: 루트 `tsc --build`·루트/api/admin `tsc --noEmit` 전부 rc 0(0B) · api build **194파일**(최초 클린 22:35:00, 원복 뒤 23:04:49, commit `d3090be`) · admin build **104파일**(`48f0ac02…`).
- 전체 `node --test` (4분할 **229파일**): **1,714 tests · 1,628 PASS · 75 FAIL · 11 SKIP** (그룹 332: 312/20/0 · 663: 621/33/9 · 389: 376/11/2 · 330: 319/11/0). R14-G(228파일 1,696/1,610/75/11) 대비 **추가 18건**(R15-A 신규 시험 F14 18건 전부 PASS) · **신규 실패 0건** · 해소 0 · 누락 0. **`--test-force-exit` 미사용**, registry ok=true(229=229).
- **골든63**: R14-G 직접 비교 `changedDocs 0 · changedFields 0` (`results/golden63-compare-r14g-to-r15g.json` `4badcc0d…`).
- 지정 회귀(단위 30종): **R15-A 신규 F14 18/18** · R14-A 20/20 · R13-A 22/22 · ZK 19/19 · ZJ 9/9 · OW 10/10 · HB 7/7 · 매핑 20/20 · ZI 10/10 · R10-B 단위 10/10 · ZH 18/18 · ZG 15/15 · ZF 18/18 · ZE 18/18 · ZC 18/18 · R5-A 30/30 · ZB/FB 22/22 · ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · parser 17/17 · dart-golden 1/1 · parse-golden 3/4(기존 불일치 88) · r5c 7/11·r6c 11/14·r7c 3/8·r8c 7/11(기존 의도적 v3 전환 16건 그대로). 최종 클린 빌드 뒤 unit sanity 29시험(`results/final-unit-sanity.json`, parse-golden-corpus 제외) 재확인.
- 실 PG18.7(`127.0.0.1:55479`) **DB54 51파일**(3배치 20/23/8 · `--tag db54-batch1/2/3` 고유, `tagMismatch []`·`duplicateRawTags []`): **372 tests · 319 PASS · 52 FAIL · 1 SKIP** · **`dart-template 72/72`** · timedOut 0 · `57014` 0 · `deadlock` 0 · 실패 이름 **52/52 R14-G와 동일**(신규 0·해소 0) · 날짜정규화·strict 서명 **51/52** 동일 + 1건은 기존 실패(`세력지도 대량 응답은 근거 전문을 생략하고 선택 시 전체 근거를 복원한다`, `admin-power-map-api.test.mjs`)의 **비결정적 단언 상세 차이** — 같은 R15-G 트리 단독 재실행이 배치 상세를 재현하고 그 상세가 R13-G 배치 기록과도 같음(양방향 비결정, `results/db54-signature-transient-confirmation.json` `06c56b6d…`) · 배치별 서버 로그 3종 보존 · 타이머 unref **70줄**(setTimeout 42 · setInterval 28; 로그 전체 72줄 중 2줄은 단독 재실행 몫으로 집계 밖) · **`D-045(security-chokepoints)` 첫 시도 `6/6 PASS`(재시도 없음)**.
- R15-A/B 표적 최종 재확인(클린 재빌드 뒤 `*-fs`): `r15a-fs` **6/6(15/15)** · `r14a-fs` default 4/4(12/12) · `r14a-budget3-fs` 1/1(4/4) · `r13a-fs` 14/14(26/26) · `r12a-fs` 17/17(37/37) · `r11a-fs` 9/9(19/19) · `d10b-fs` 18/18(41/41) · `rb-r15b-fs` 14/14 · `rb-r14b-fs` 26/26 · `rb-r13b-fs` 13/13 · `rb-r12b-fs` 19/19 · `rb-r11b-fs` 14/14 · `r7c-fs` 17/17 · `r8c-fs` 18/18 · `r9c-fs` 21/21 · `r10c-fs` 18/18 = **RB-01~159 160/160** · IS TRUE CHECK 10/10.
- Chromium 관리자 종단: **R6-B 15/15** · **이력 25/25** · **identity 20/20** · console error 0 · 대표 `d03-r15g-admin-final.png` (`0d167c40…`, = `results/r6b-browser/d03-r6b-admin-02-consistent-saved.png`; identity 하네스는 R11-G 금액 조정 사본 — §4).
- 변이 (투명 고지): R15-G 통합 라운드에서 변이 신규 실행 없음. 단위 패키지 증거 인용 — **R15-A 15건 중 14 KILLED · `MUT-R15A-09` 생존 공개** + **R15-B 17건 중 16 KILLED · `MUT-R15B-12` 생존 공개** = **30/32 KILLED · 2 생존 공개**. 전건 원본 복원 동일(`shared.ts` `df9e909a…` · guard `4183a264…`).
- R15-C FULL(동결 R10-G 루트, G01~G39): **39/39 통과** · `evaluationSucceeded=true` · `evidenceConsistent=true` · **`allPass` 키 없음** · `approvalIssued=false` · `failedGatesContract.valid=true` · **`GT-01~66 66/66 DETECTED(82 subcase)`** R15-G 패키지에서 재실행 · `behaviorAssurance` 33 true · 기준선/후보 분리: `evaluatedBaseline`=`R10-G-FROZEN-EVIDENCE-20261230`(tree digest `bd5f115a…`, 1,676파일, `evidenceCommit 6214bcf5…`) / `currentCandidateEvaluation.status=NOT_ASSESSED_BY_BASELINE_EVALUATOR`(`evidenceRootId R15-CURRENT-CANDIDATE`, `evidenceCommit null`) / `evidencePathContract.namespacesDistinct=true`.
- **`FINAL-GATE-MATRIX.json`** (`8f683e91…`, 141,757 B; = `results/final-gate-matrix-r15g.json`): 3단위 분리 상태 **`R15-A VERIFIED · R15-B VERIFIED · R15-C EVIDENCE_CONDITIONS_MET`** + `currentCandidateVerification.verificationState=VERIFIED`(candidate commit/tree `d3090bee…`/`47270803…`) + `evaluatedBaseline`/`currentCandidateEvaluation` 분리 + 게이트 평가 G01~G39 · `allPass` 키 부재(중첩 포함) · `approvalIssued=false` · `operationalCutoverReady=false` · `evidenceConfirmation.matrixGeneratedAfterCandidateCleanup=true`(매트릭스 23:16:32 > cleanup 23:14:00) · `failClosed.errors []` · `evidenceInputs` 85건 · `golden63DirectCompare.bindingOk=true` · `db54Aggregate.fileRegistry {exactMatch:true, expectedCount:51, observedCount:51}` · `CG-01~26 26/26`.
- 경계·정리: `/workspace/dart` HEAD·tree·status 무변경 · 입력 21종 sha 일치 · 동결 32폴더 **15,171줄** `sha256sum -c` FAILED 0 · PG 종료 · **55479 FREE** · `postmaster.pid` 없음 · `/workspace/.tmp/d03_r15g` 삭제 완료 · 정리 전 자원 1,143,431,024 B(1.065 GiB)·47,993파일(총계만 복원 — §4).

---

## 3. v8.45 지적(`EXT-R14-01`~`14` · `EXT-R14-M01`~`M06`) 해소 매핑

| ID | 심각도 | 지적 요약 | 교정 (실측 증거) | 상태 |
|---|---|---|---|---|
| **EXT-R14-01** | BLOCKER 위험 | 원본 행 금액과 선택 해석 금액의 증거 분리 부족 | R15-A — `rawRowAmount`·`selectedInterpretationAmount`·`bucketAmount`(별칭)·`amountAgreement`·`evidenceState`·`rowIdentityBasis` 분리, `unitAmountClaims.observedAmounts`/`selectedAmount` 보존. **F14-01·02·03·16·18** · FIN-H16 · MUT-R15A-01·02 KILLED (`routes/admin/shared.ts` `df9e909a…`) | **RESOLVED_PASS** |
| **EXT-R14-02** | BLOCKER 위험 | 실현 가능한 최대 합계와 단순 행 합산 상한의 혼동 | R15-A — `evaluateOwnershipInterpretationMaximum()`(동일 공동 소유권 제약), `feasibleMaximum`·`feasibleMaximumStatus(EXACT/RELAXED_UPPER_BOUND/UNCONFIRMED)`·`feasibleMaximumProof`, `possibleTotalMaxKind=RELAXED_ROW_SUM_UPPER_BOUND`·`relaxedUpperBound`, 문구 분리, 완화 상한만으로 `POSSIBLE_EXCESS` 금지. **F14-05~08** · **FIN-H11~H14** · MUT-R15A-03~06 KILLED | **RESOLVED_PASS** |
| **EXT-R14-03** | MAJOR | 실행 가능 해석 0건에서 확정 초과·최대 금액 표현 | R15-A — `fundingComparison UNKNOWN`·`INCONSISTENT_OWNERSHIP_EVIDENCE`, `feasibleMaximum null`·`UNCONFIRMED`·비율 null·숫자 최대 문구 차단, `fundingComparisonBasis` 7종. **F14-09** · **FIN-H15** | **RESOLVED_PASS** |
| **EXT-R14-04** | MAJOR | 계산량·재귀 깊이·예산 상한 미관리 | R15-A — `chargeOwnershipCoverWork()` 전처리·분기 비용 차감, `depthLimit 128` 3층 재귀 제한, `CONSERVATIVE_ONLY`+`RECURSION_DEPTH_EXCEEDED`/`OWNERSHIP_COVER_RECURSION_DEPTH_EXCEEDED`, 기본 상한 400,000 초과 확대 금지(`searchBudgetWasCapped`). **F14-11~14** · MUT-R15A-07·08·10~15 KILLED | **RESOLVED_PASS** |
| **EXT-R14-05** | MAJOR | 정수 표현 한계와 소유권 불가능성 분류 혼재 | R15-A — `ARITHMETIC_UNREPRESENTABLE`·`UNSAFE_INTEGER_SUM`·`safeAddAmount`·`arithmeticUnrepresentableInterpretations`·`OWNERSHIP_ARITHMETIC_UNREPRESENTABLE` 분리. **F14-15** | **RESOLVED_PASS** |
| **EXT-R14-06** | MAJOR | 손상 RESTORE 대상의 일부 신원 미입증 처리 | R15-B `r15b-1` — `restoreTargetIdentityIssue`·`restoreTargetAttributionIssue`(unproven 3종·conflict 2종), 손상·direct 양 경로 적용, rc 3 강제 격리·대체 초안 미보존·DB 무변경. **RB-146·147·148** · MUT-R15B-01~04·17 KILLED (`4183a264…`) | **RESOLVED_PASS** |
| **EXT-R14-07** | MAJOR | 미등록 COMMIT 상태 및 행동 권한 동시성 | R15-B — `commitOutcome` 닫힌 허용목록(`commitOutcome:unregistered:<값>`), 위반 시 rc 0→1·행동 권한 전부 false, `legacyCodeStartAllowed` vs 재대조·개입 요구 동시 성립 차단. **RB-149~151** · MUT-R15B-05~07 KILLED | **RESOLVED_PASS** |
| **EXT-R14-08** | MAJOR | fallback 전달 사실·내구성 선기록 | R15-B — 2단계 수명주기(PENDING → FINAL_AFTER_DELIVERY), `durable = contentWritten && fileSynced && directorySynced && readbackVerified`, `stderrDelivery`. **RB-152·153** · MUT-R15B-08·09 KILLED | **RESOLVED_PASS** |
| **EXT-R14-09** | MAJOR | 출력 마감시간의 실제 보장 범위 | R15-B — 단일 절대 예산 공유·채널별 하위 마감 분배·부분 쓰기 성공 뒤 경과 검사·`resultDelivery` 시간 필드·백업/완료 기록 `runId`·rc 7 재대조 정책. **RB-154~157** · MUT-R15B-10·11·13·14 KILLED (`MUT-R15B-12` 생존 공개) | **RESOLVED_PASS** |
| **EXT-R14-10** | MAJOR | 현재 후보 판정기의 개별 단언·요약 결박 | R15-C/G — HTTP 6종×post/fs·RB 16파일·Chromium 3종·DB54 51파일 정확 집합·변이 15+17·골든63·TAP footer 재계산 대조, `failClosed.violations`·`errorCodes` 코드화. **CG-13~19·26** · `httpAssertionBinding`·`db54Aggregate.fileRegistry exactMatch true` | **RESOLVED_PASS** |
| **EXT-R14-11** | MAJOR | 골든63 실제 비교 기준선 R12-G | R15-C `golden63_compare_r15g.py` — R13-G→R14-G 직접 비교(`7de6baac…`→`0fc4e14d…`, 지문 `ae4aa1df…`·`bb64d3c7…`, 0/0) + R14-G→R15-G 직접 비교(`0fc4e14d…`→`08ac5c3c…`, 0/0, `bindingOk true`), 라벨 오기 정정 기록. **CG-20~22** | **RESOLVED_PASS** |
| **EXT-R14-12** | MAJOR | CG 일반 예외의 검출 성공 분류 | R15-C — `expectedOutcome`·`expectedCode`·`expectedUnit` 선언, `CONTROLLED_REJECTION`만 DETECTED, `EVALUATOR_ERROR`(CG-23)·`WRONG_TARGET_NOT_COUNTED`(CG-24) 검출 계상 제외. **CG-01~26 26/26 계약 충족**(DETECTED 24) | **RESOLVED_PASS** |
| **EXT-R14-13** | MAJOR | 전체 독립 바이트 검증·제품 재현 미완료 (EXT-R13-15 승계) | 생산자 측 `SHA256SUMS`·커밋 고정 raw 1,348파일 HTTP 200·SHA-256 검증까지만 수행. 외부 환경 독립 재구성은 **감사자 몫으로 미해소 승계** — R15 산출물에 해소 주장 없음 | **NOT_REMEDIATED_DISCLOSED** |
| **EXT-R14-14** | MAJOR | 증거 경로 접두 및 정규 경로 결박 | R15-C/G — canonical POSIX 상대경로 강제 + `os.path.realpath` 루트 내부·존재 확인, 게이트 39건 오류 0, 공격 12종 거부, **GT-61~66**·`behaviorAssurance` 33 true. **CG-25** | **RESOLVED_PASS** |
| **EXT-R14-M01** | MINOR | `searchSteps`가 소진 감지 호출 포함 | R15-A — `searchStepsDefinition` 필드·타입 주석 명문화. **F14-11**(`searchSteps 5`=예산+1) | **RESOLVED_PASS** |
| **EXT-R14-M02** | MINOR | `acceptedInterpretations` 중단 시 부분 집계 | R15-A — `interpretationCountsState(COMPLETE/PARTIAL_BUDGET_ABORTED/PARTIAL_RECURSION_DEPTH_ABORTED/NOT_RUN)`. **F14-11** | **RESOLVED_PASS** |
| **EXT-R14-M03** | MINOR | `allPass` 키 부재의 대상 범위 혼재 | R15-C/G — `allPassScope` — 결정 JSON `allPass` 키 0건, 후보 하위 검사 2건 check-scoped로 별도 열거(`allpass-absence-r15c.json`) | **RESOLVED_PASS** |
| **EXT-R14-M04** | MINOR | R13 후보 플레이스홀더 상수 잔존 | R15-C — `<stage>-CURRENT-CANDIDATE` 동적 파생(`R15-CURRENT-CANDIDATE`), evaluator 소스 `R13-CURRENT-CANDIDATE` 리터럴 0건. **GT-62·CG-25** | **RESOLVED_PASS** |
| **EXT-R14-M05** | MINOR | `patch-verification.json` 수정 파일 수 설명 흔적 | R15-C/G — `wordingConsistency` — 실제 1수정+1신규·누적 110=109+1, 모순 문구 0건 `verdict CONSISTENT`(R14-G 원문 무수정) | **RESOLVED_PASS** |
| **EXT-R14-M06** | MINOR | 신규 단위시험의 별도 임시 번들과 동결 dist 관계 | R15-C/G — `executionLineage` — 선동결 dist(298파일) vs R15-A 단위시험 별도 임시 esbuild 번들(`usesFrozenDist=false`) 분리 기록 | **RESOLVED_PASS** |

**v8.45 이전부터 이월된 항목(공개 유지)**: `EXT-R13-13`·`EXT-R13-14`·`EXT-R13-15`·`EXT-R13-M04` — 별도 대응 없음(미교정 공개 유지).

---

## 4. 투명 고지 (필수 공개)

감사가 과대평가되지 않도록, **하지 않은 것과 제한된 것을 먼저** 적습니다.

1. **기존 미해소 유지(`EXT-R13-13`·`14`·`15`·`M04`, `EXT-R14-13`)** — 기존 변이 재실행 필요 **122건** 미실행, 기존 127건 영향도 매트릭스 미갱신(R15-G 통합 라운드에서 신규 변이 실행 0; R15-A 15건·R15-B 17건은 단위 패키지 산출물을 읽기 전용 증거로 인용). 전역 타이머 unref 하네스 유지(호출 위치 허용목록 미구현; DB54 3배치 범위 **70줄** 실측, 로그 전체 72줄 중 2줄은 배치3 이후 단독 재실행 몫으로 집계 밖). 전체 독립 무결성·제품 독립 재구성은 외부 감사 몫으로 남아 있으며 이 패키지는 생산자 측 `SHA256SUMS`·커밋 고정 raw 전수 검증까지만 수행했습니다. **EXT-R13-M04**(identity 정상 대조군 금액 변경)는 Chromium identity 하네스 R11-G 금액 조정본(`r5g_admin_identity_browser_r11g.mjs`)을 그대로 사용(제품 무수정) — 별도 보존은 제품 시험 자산 사안으로 **미해소 인계**.
2. **생존 변이 2건 공개** — `MUT-R15A-09`(최소 탐색 깊이 검사 1곳 무력화 — 최대 탐색 층이 동일 상한을 계속 강제, 이중 방어) · `MUT-R15B-12`(부분 쓰기 성공 직후 경과 검사 제거 — EAGAIN 경로 마감 검사가 같은 절대 마감으로 잡음, 분류 `SURVIVED_REDUNDANT_DEFENSE_CANDIDATE`, 전역 동등성 미증명). 요구 32건 중 **30 KILLED · 2 생존 공개**.
3. **DB54 파워맵 1건 비결정적 상세 차이** — 실패 이름 집합은 **52/52 R14-G와 동일**(신규 0·해소 0), 날짜정규화·strict 서명은 **51/52** 동일. 다른 1건은 기존 실패 `세력지도 대량 응답은 근거 전문을 생략하고 선택 시 전체 근거를 복원한다`(`admin-power-map-api.test.mjs`)의 단언 상세 차이(R14-G 배치 `assert.ok(edge)` vs R15-G 배치 `'유상증자 대량 근거 100' vs '501'`)이며, 같은 R15-G 트리 단독 재실행이 배치 상세를 재현하고 그 상세는 R13-G 배치 기록과도 같습니다(`results/db54-signature-transient-confirmation.json`). power-map 라우트는 R15-A 변경 함수(`assessFinancialConsistency` 계열)를 호출하지 않으며, 매트릭스 계약은 이 확인 파일이 있을 때만 이 1건 차이를 허용합니다.
4. **R15-B `r15b-1` 별도 운영 도구 — 패치 미포함 · `operationalCutoverReady: false`** — `scripts/rollback_guard.mjs`는 제품 저장소(`rhk103/dart`) 추적 파일이 **아닌 저장소 밖 운영 도구**입니다. 따라서 `r15-delta-from-r14g.patch`(2파일)·`cumulative-r15-from-head.patch`(110파일)에 포함되지 않으며, 산출물 `d03-p2r15-b-guard-contracts-20261231/scripts/rollback_guard.mjs`(`r15b-1`, `4183a264…`, 200,390 B·3,110줄)와 입력 `r15b-from-r14b.patch`(기준 `r14b-1` `c2a71b79…`에 적용)로 대표합니다. **`operationalCutoverReady`는 항상 false**입니다.
5. **산출물 3파일 재생성(투명 고지)** — R15-G에서 `build-summary.json`·`disclosures.json`·`resource-accounting-pre-cleanup.json`이 패키지 동기화(`rm -rf OUT/results` 후 복사)로 유실되어 정리 전에 재생성했습니다. `build-summary`·`disclosures`는 패키지 내 원본 로그·지문 매니페스트·patch-verification·DB54 증거에서 동일 내용으로 재생성했고, `resource-accounting-pre-cleanup.json`은 **측정 당시 stdout 총계(totalBytes 1,143,431,024 · filesTotal 47,993 · measuredAt 2026-12-31T23:10:58+09:00)만 복원**하고 하위 디렉터리별 내역은 유실되어 기록하지 않았습니다(`recovery: RECOVERED_TOTALS_ONLY`).
6. **CG 자기시험 첫 시도 로그 위치** — 첫 실행에서 stdout 로그를 패키지 `logs/`로 직접 받아 후보 루트 digest가 변해 `candidateEvidenceUnchanged false`·`allPassed false`가 됐고, 로그를 루트 밖에서 받아 재실행해 26/26 `allPassed true`를 확인했습니다(최종 `logs/cg-selftest-r15g.log`는 성공 실행 로그).
7. **R15-B 시험 조건 한계** — RB-146(대상 접수번호 부재)은 실 스키마 `receipt_no NOT NULL`이라 샌드박스에서만 제약을 잠시 해제해 도달했고 복원했습니다(`schemaAlteredForReachability` 기록). RB-149~151·RB-153의 pre 결함은 r14b-1이 새 주입 토큰을 인식하지 못해 `r15b_contract_probe.mjs`로 양쪽 `applyStateContract`를 추출해 직접 호출해 증명했습니다. `r14b`·`r13b` 하네스는 `TOOL_VERSION` 기대값만 환경변수로 읽도록 최소 수정한 적응 사본(4줄·2줄 치환)으로 실행했습니다.
8. **R15-A 한계** — `possibleTotalMax`(legacy)·`bucketAmount`(legacy 별칭)는 기존 회귀 계약을 위해 유지하되 의미를 분리 표지했습니다. 재귀 깊이 상한 128 초과 입력은 `RECURSION_DEPTH_EXCEEDED`로 보수 강등됩니다. F14-14·15는 400행·200고유 제약 합성 입력과 4.5e15~5e15 안전 정수 경계 입력으로 재현했고 HTTP 512KB 본문 상한 전체를 채운 최대 입력 실측은 하지 않았습니다. 관리자 UI 소스는 무변경(`vite build`는 R15-G 통합에서 수행).
9. **`allPass` 0건** — `FINAL-GATE-MATRIX.json`·`results/r15g-full-evaluation.json`·`results/cg-selftest-r15g.json` 등 결정 JSON 어디에도 `allPass` 키가 없습니다(중첩 포함 전수 0건, `allPassScope`·빌더 assert 보장; 후보 하위 검사 2건은 check-scoped로 별도 열거). 3단위 상태(`R15-A VERIFIED`·`R15-B VERIFIED`·`R15-C EVIDENCE_CONDITIONS_MET`)와 평가 축(`evaluationSucceeded`·`evidenceConsistent`)을 분리하고 `technicalReadiness`·`businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR`, `approvalIssued=false`, `operationalCutoverReady=false`입니다.
10. **회신 형식** — 기존처럼 **상세한 기술 감사 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성**해 주시고, **맨 마지막에 기계 검증용 요약 JSON 블록 하나(`approval_issued: false`)를 붙여** 주세요.

### 4.1 그 밖의 한계·승계·변경 공개

- **기준선 분리(EXT-R11-06·EXT-R12-M03·EXT-R13-M03)** — R15-C FULL 39/39는 동결 **R10-G 증거 기준선**에 대한 평가기 회귀(`evaluatedBaseline=R10-G-FROZEN-EVIDENCE-20261230`, tree digest `bd5f115a…`, 1,676파일, `evaluationSubject=EVALUATOR_REGRESSION_ON_FROZEN_BASELINE_EVIDENCE`)이며 현재 R15 후보를 평가하지 않습니다(`currentCandidateEvaluation.status=NOT_ASSESSED_BY_BASELINE_EVALUATOR`, `evidenceCommit=null`). R15 후보 검증 실측은 `currentCandidateVerification`·`unitStates`에 분리 기재했습니다. `evidenceCommit=6214bcf5…`는 동결 게이트 계약의 `patch.candidateCommit`이며 현재 R15 후보 커밋이 아닙니다. 39게이트 계약·고정 입력 목록은 R10-G 동결 시점 기준입니다.
- **R15-C 자체시험 재실행** — GT-01~66을 R15-G 패키지에서 동결 R10-G 루트에 재실행해 산출물 6묶음을 새로 만들었고(`generatedAt`만 다름), G38이 SHA 결박으로 검증하도록 FULL 평가를 재실행했습니다(39/39, G38 VERIFIED). 동결 R10-G 루트는 무수정(digest `bd5f115a…` 전후 동일).
- **EXT-R8-15 선동결 지문** — 최초 클린 빌드 직후 **22:35:16** 첫 명령으로 `first` 매니페스트 4종(1,803줄, 결합 `672fc79c…`)을 선동결, 22:35:22 `dist-first-frozen/` 읽기전용 사본 고정. 비시험 변이 없음(이번 라운드 변이 신규 실행 0)·전 비변이 시험이 이 first 산출물에서 실행됐고, 원복 뒤 클린 재빌드(23:04:49 → 23:04:54) → `final`(23:04:59, `a4e92864…`). 스탬프 정규화 194/194 = first raw `672fc79c…`. 동결 사본 무결성 재확인(23:06:04) 불일치 0.
- **실행 계보(EXT-R14-M06)** — R15-A 신규 단위시험 `d03-r15a-financial-range-exactness.test.mjs`는 esbuild로 `shared.ts`를 별도 임시 번들(`./r15a-shared-<pid>.mjs`)로 만들어 실행합니다. 선동결 dist(298파일 = api 194 + admin 104)는 통합 HTTP·Chromium·DB54 실행의 대상입니다. 두 계보는 `executionLineage`에 분리 기록했습니다.
- **R15-G 매트릭스 빌더 적응** — `scripts/make_final_gate_matrix_r15g.py`(R15-G 패키지, 151,630 B, `1a175414…`)는 R15-C 입력 빌더(`b1626f9d…`, 원본 무수정)를 R15-G 증거 계약(단위 R15-A/B/C, R14-G→R15-G 골든 직접 비교, RB-01~159 160/160, R15-A/B 변이 생존 공개, R15-G 지문 1,803줄, 입력 21/동결 32)에 맞춰 적응한 R15-G 패키지 자체 스크립트입니다(표준 라이브러리만 사용, 외부 실행 없음).
- **운영 반영 없음** — 제품 저장소·GitHub 게시(R15-G 단계까지)·CI/배포·운영 DB·실 텔레그램·AI 호출 무접촉, `IAAS` 무접촉(`iaasTouched:false`). 모든 Node/HTTP 시험 비루프백 egress guard 차단(차단 외 연결 0), Chromium 비루프백 abort.
- **R15-G 자원·정리** — 정리 전 1,143,431,024 B(1.065 GiB)·47,993파일(총계만 복원, 1회 실측·연속 표본 아님) · 실행마다 `pg_ctl -m fast stop` rc 0 · **55479 FREE** · `postmaster.pid` 없음 · 임시 루트 `/workspace/.tmp/d03_r15g` 삭제 완료(`results/cleanup.json` `0538f32c…`).

---

## 5. 감사 요청 사항 (v8.46)

아래 관점에서 독립 검토 의견을 부탁드립니다. (권고·지적·질문 전부 환영)

1. **무결성**: §1의 해시가 실제 파일과 일치하는지, `SHA256SUMS.txt` 비순환 검증(77/106/29/1,129 + 감사 팩 2/2)이 통과하는지, 최종 단일 지문 raw 최초 `672fc79c…`·raw 클린 최종 `a4e92864…`·스탬프 정규화 `672fc79c…`·경로+스탬프 `1cb38636…`를 매니페스트에서 재계산해 일치하는지, 1,803줄 매니페스트 계약(`manifest-contract-check.json`)·`first-frozen-integrity.json`이 재현되는지.
2. **게이트 주장 대비 증거**: `FINAL-GATE-MATRIX.json`의 각 수치(110파일·추적 1,505·api dist 194·admin dist 104·전체 229파일 1,714건 1,628P/75F/11S·신규 실패 0·추가 18·골든63 0/0·DB54 319P/52F/1S·dart-template 72/72·날짜정규화 51/52·strict 51/52·unref 70줄·D-045 첫 시도 6/6·R15-A 신규 18/18·r15a_verify 6/6(15/15)·RB-146~159 14/14·RB-01~159 160/160·IS TRUE CHECK 10/10·변이 30/32 KILLED(생존 2 공개)·GT-01~66 66/66 DETECTED(82 subcase)·CG-01~26 26/26 계약 충족(DETECTED 24)·`allPass` 키 부재)가 같은 폴더 `results/`·`logs/` 증거 파일과 대응하는지, 과장·누락이 없는지.
3. **v8.45 BLOCKER 위험 2건(`EXT-R14-01`·`02`)과 MAJOR `EXT-R14-03`~`05`가 실제로 닫혔는지**: 원본 금액·선택 해석 금액 분리 증거(`rawRowAmount`/`selectedInterpretationAmount`/`unitAmountClaims`), 실현 가능한 최대와 완화 상한 분리(`feasibleMaximum` vs `relaxedUpperBound`)·완화 상한만으로 초과 판정 금지, 배정 0건 강등·숫자 문구 차단, 전처리·분기·깊이까지 차감되는 예산과 400,000 상한 절감, 정수 표현 불가와 소유권 불가능성 분리. F14-01~18·FIN-H11~H16·MUT-R15A 14/15.
4. **R15-B·R15-C 각 트랙의 교정이 v8.45 지적(`EXT-R14-06`~`12`·`14`·`M01`~`M06`)을 실제로 닫는지.** 특히 RESTORE 대상 신원·원본 귀속 fail-closed(RB-146~148), `commitOutcome` 닫힌 허용목록·행동 권한 불변식(RB-149~151), fallback 2단계 수명주기·내구성(RB-152~153), 단일 절대 예산 공유·부분 쓰기 뒤 마감 검사·rc 7 runId 재대조(RB-154~157), 개별 단언↔요약 재계산 결박·골든63 직접 비교·CG 예상 코드 정확 일치·canonical 경로 결박·`allPassScope`·동적 후보 스테이지·문구 일관성·실행 계보 분리가 타당한지, §4의 투명 고지와 §4.1이 정직하고 타당한지, 누락된 잔여 결함·위험이 있는지.
5. **미교정·미반영 공개 항목(`EXT-R13-13`·`14`·`15`·`M04`, `EXT-R14-13`, §3 하단·§4)** 의 분류와 잔여 위험 평가, 후속 우선순위 제안.
6. **통합 패치(110파일)의 적용 결과·최종 지문이 재현 가능한지**, 운영 반영 전 추가로 필요한 검증이 무엇인지.

**보고서 형식 (요청)**: 기존처럼 **상세한 기술 감사 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성**해 주시고, **맨 마지막에 기계 검증용 요약 JSON 블록 하나(`approval_issued: false`)를 붙여** 주세요.

예시(마지막 블록):

```json
{
  "case_id": "D03-P2R15-FINAL-AUDIT-001",
  "audit_round": "v8.46",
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
- **이 감사 팩** (`d03-p2r15-audit-pack-20261231/`):
  - `00-CASE-MANIFEST.json`
  - `01-AUDIT-REQUEST.md` (이 문서)
  - `SHA256SUMS.txt` (위 2파일 비순환 체크섬)
- **증거 4폴더**: `d03-p2r15-a-product-financial-20261231/` · `d03-p2r15-b-guard-contracts-20261231/` · `d03-p2r15-c-gate-assurance-20261231/` · `d03-p2r15-g-final-integrated-20261231/`
- 커밋 고정 예: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/d03-p2r15-audit-pack-20261231/00-CASE-MANIFEST.json`
- `d03-p2r15-audit-pack-20261231/00-CASE-MANIFEST.json`의 `folders[].entry_files[].raw`에는 모든 핵심 진입 파일의 커밋 고정 raw 링크(`<COMMIT_SHA>` 자리표시자)가 들어 있습니다. `tree` 링크가 아니라 raw 링크를 사용해 주세요.

`<COMMIT_SHA>`에는 `hk` 전달 메시지의 40-hex 커밋 SHA를 사용해 주세요(증거 4폴더 + 감사 팩이 모두 같은 커밋). 커밋은 자기 자신의 SHA를 담을 수 없으므로 이 문서와 매니페스트에는 자리표시자만 있습니다.

---

## 8. 체크섬

- `SHA256SUMS.txt`는 `00-CASE-MANIFEST.json`과 `01-AUDIT-REQUEST.md` 2파일을 나열하며 자기 자신은 제외합니다.
- 검증: `cd d03-p2r15-audit-pack-20261231 && sha256sum -c SHA256SUMS.txt` → **2/2 OK**
- 각 증거 폴더도 같은 방식으로 검증합니다 (`cd <folder> && sha256sum -c SHA256SUMS.txt`; **77 / 106 / 29 / 1,129** 항목).
- 감사 팩 3파일: `00-CASE-MANIFEST.json` · `01-AUDIT-REQUEST.md` · `SHA256SUMS.txt`.
