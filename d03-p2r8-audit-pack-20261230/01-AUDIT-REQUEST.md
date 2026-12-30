# D-03 P2-R8 최종 감사 요청서 — 외부 독립 기술감사 v8.39

- **case_id**: `D03-P2R8-FINAL-AUDIT-001`
- **선행 케이스**: `parent_case: D03-P2R7-FINAL-AUDIT-001` · `parent_d03_commit: 858a0578039c7975fa79f9ee184ee213e849763d` (v8.38 감사 대상 패키지)
- **이 커밋의 git 부모**: `344143b46c63f3def206c5ed190008d0cd5a9b26` — `rhk103/DART-` 현 `main` HEAD(IAAS BRIDGE-01-R2 Pilot-012 게시 커밋, 2026-12-30T00:16:37Z). 두 D-03 게시 커밋(858a0578…→이 커밋) 사이의 이 커밋은 이 패키지와 무관한 IAAS 전용 폴더(`iaas-bridge-01-r2-pilot-012/`) 추가분이며, 이번 단일 커밋의 **1,810파일은 전부 `d03-p2r8-*` 경로**입니다(IAAS 항목 0).
- **작성**: 2026-12-30 (Asia/Seoul) — `generated_at_utc`·`generated_at_kst` 실측 시각은 `00-CASE-MANIFEST.json`에 있습니다(실제 시스템 시계 자동 기록, §4.8).
- **상태**: **`approval_issued: false`** — 이 문서는 외부 독립 기술감사 `v8.39`에 대한 **감사 의견 요청서**이며, 어떤 승인서·합격 판정도 아닙니다.
- **격리**: `d03_only: true` · `iaas_mixed: false` — 이 감사 팩과 증거 4폴더는 **`D-03` 전용**이며 `IAAS` 자료·코드·폴더와 완전히 분리돼 있습니다(같은 커밋에 IAAS 항목 0).
- **저장소**: `rhk103/DART-` (공개) · **이 감사 팩 경로**: `d03-p2r8-audit-pack-20261230/`
- **단일 커밋**: 이 감사 팩 3파일과 증거 4폴더(합 **1,807파일**)가 **같은 단일 커밋**에 추가됩니다(총 **1,810파일**). 커밋 40-hex SHA는 `hk` 전달 메시지에 있으며, 아래 모든 경로(`<COMMIT_SHA>` 치환)에 사용합니다.

---

## 0. 자기완결 안내 — 이 요청서만으로 감사를 시작하는 방법

1. **커밋 고정 raw URL 템플릿**: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/{path}`
   - 예: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/d03-p2r8-audit-pack-20261230/00-CASE-MANIFEST.json`
   - `main` 최신은 쓰지 말고 반드시 hk 전달 메시지의 `<COMMIT_SHA>`로 고정해 주세요.
2. **기계 판독 매니페스트**: `d03-p2r8-audit-pack-20261230/00-CASE-MANIFEST.json` — 4폴더 핵심 진입 파일의 경로·바이트·SHA-256·raw 경로, 폴더별 파일 수·총 바이트, 최종 단일 지문(4계층), 기준선·격리 후보 식별자, v8.38 지적 해소 매핑, 승인 상태, 투명 고지, 생성 시각(UTC·KST).
3. **무결성 확인**: 각 폴더의 `SHA256SUMS.txt`(자기 자신 제외 비순환)로 폴더 전 파일을 검증합니다.
   - `cd <folder> && sha256sum -c SHA256SUMS.txt` (항목 수 **73 / 471 / 247 / 1,012**)
4. **감사 팩 자체 체크섬**: `d03-p2r8-audit-pack-20261230/SHA256SUMS.txt` — `00-CASE-MANIFEST.json`·`01-AUDIT-REQUEST.md` 2파일 수록, `SHA256SUMS.txt` 자신은 제외(비순환), `sha256sum -c` **2/2 OK**.

---

## 1. 최종 단일 지문과 기준선

| 항목 | 값 |
|---|---|
| **최종 단일 지문 (raw, 최초 = 원복 뒤 클린 1차 빌드)** | **`78101811ad845daf55085de6f7ef1d73320baa80f1832782248e7b52f84be5e2`** |
| **최종 단일 지문 (raw, 클린 최종 재빌드)** | **`4ba87d12c761b4686f1040b2e1fa248762bb46df1f48793476ccaa3c2ef6f4df`** |
| **최종 단일 지문 (스탬프 정규화)** | **`78101811ad845daf55085de6f7ef1d73320baa80f1832782248e7b52f84be5e2`** — = 최초 raw와 일치 |
| **최종 단일 지문 (경로+스탬프 정규화)** | **`bc0c0f7e6eb8f6c973999f89fd79ada355b7717c18c0188c038386da11610ffe`** |
| 지문 정의 | `results/final-single-fingerprint-{first,final,normalized,pathstamp-normalized}.manifest.sha256` 파일의 SHA-256. 각 매니페스트는 소스 트리 추적파일 1,494 + api dist 194 + admin dist 104 = **1,792줄**의 정렬된 `sha256  path` 목록 |
| raw ↔ 스탬프 정규화 차이 | raw 최초 `78101811…` ↔ raw 클린 최종 `4ba87d12…`의 차이는 **api dist 3파일**(`app.mjs`·`index.mjs`·`routes/health.mjs`)의 빌드 스탬프 2토큰(`version=YYYYMMDD-HHMM`, `buildTime=ISO8601+09:00`)뿐 → 스탬프 정규화 후 **194/194 일치**, 결합 정규화 = 최초 raw. 최초(클린 1차) 스탬프 `version=20261230-1026 commit=f7f737e buildTime=2026-12-30T10:26:05+09:00` · 클린 최종 `version=20261230-1026 commit=f7f737e buildTime=2026-12-30T10:26:22+09:00` |
| **first/final 정의 (투명 고지)** | 최초 빌드(09:38)는 지문 매니페스트를 채취하기 전에 변이 재빌드로 dist가 덮여, `first`는 **원복 뒤 클린 1차 빌드(10:26:05)**, `final`은 **클린 최종 빌드(10:26:22)** 로 산출했습니다. 두 빌드의 소스 매니페스트는 동일(`a8c0d43e…`)이며 스탬프 정규화 = first raw가 성립합니다(§4.4). |
| 3계층(경로+스탬프 정규화) | api dist **58파일**의 빌드 루트 절대경로 토큰(`/workspace/.tmp/d03_r8g/dart`)을 `<BUILD_ROOT>`로 치환 + 스탬프 2토큰 정규화(admin dist 경로 의존 0). `manifest-contract-check.json` **allPass true · errors []** |
| 소스 트리 지문 (1,494파일) | **`a8c0d43e11eeb5da890c8519de82fbded9bf9e4cc61466be571dfa57ad77b55e`** (`results/source-files-final.sha256`, 최초=최종) |
| api dist 지문 (194파일) | 최초 raw `07eaf706842ac5f4ccc00e4c45aa58e03dd7e28941bb0da05f6f3356587b6fa1` · 클린 최종 raw **`73c7407c04437cc35f26197ca0f6bea5d76a14cf196f6b975676437fe0d48b19`** (`results/api-dist-files-final.sha256`) — R7-G와 동일 194파일 |
| admin dist 지문 (104파일) | **`48f0ac02dd6f90942a48b5869b761fc8e473fa74d3a96ae052e4726be2c0b02a`** (`results/admin-dist-files-final.sha256`, 최초=최종, R5-G/R6-G/R7-G 값과 동일) |
| **최종 누적 패치 (HEAD → 최종 R8-G)** | `d03-p2r8-g-final-integrated-20261230/cumulative-r8-from-head.patch` — **99파일** · 2,057,631 B · **`4d9373b8eabf624d94f8172ca7570d3281dbc666aef9875318ef1f5e19f6f3d4`** |
| R7-G 기준 델타 패치 (R7-G → 최종 R8-G) | `d03-p2r8-g-final-integrated-20261230/r8-delta-from-r7g.patch` — **10파일** · 210,609 B · **`1bab6673f9f00f2def86618aaafe2ef84695dec79cc77fe46b0002bb861845fa`** |
| R8-A 단독 패치 (R7-G → R8-A) | `d03-p2r8-a-overlap-auth-20261230/r8a-from-r7g.patch` — 4파일 · 82,613 B · `4d447eda913c3707939a2b2970c7be6719545245b38e5698f5533fbbc4bb356d` |
| R8-B 단독 패치 (R7-G → R8-B) | `d03-p2r8-b-admin-warnings-20261230/r8b-from-r7g.patch` — 2파일 · 91,541 B · `ca4cd6a05ee5c177e432a02fbd9aef80c494f6eadc9081a4f0ee830c5f92f123` |
| R8-C 단독 패치 (R7-G → R8-C) | `d03-p2r8-c-restore-guard-20261230/r8c-from-r7g.patch` — 4파일 · 36,455 B · `5ddc4d15dce6776a8cd802c93c2388968faf9ea2cedc96233ded94dc57a08fc3` |
| 입력 R7-G 누적 패치 (HEAD → R7-G) | `d03-p2r7-g-final-integrated-20261230/cumulative-r7-from-head.patch` — 96파일 · 1,934,003 B · `3a77e8438eedd8e4c218134445d018cc44dab6d5e5b15189338a3cfef8993681` (R7 게시물 `858a0578…`의 동결 입력, 무수정) |
| 운영 도구 (제품 패치 미포함) | `d03-p2r8-c-restore-guard-20261230/scripts/rollback_guard.mjs` — toolVersion **`r8c-1`** · 1,181줄 · **`34db540ec593d2ce5b0a8a120f4d5a56bef6e4d187f091547d9f750aaa04e3a5`** |
| **제품 기준선 (읽기 전용)** | `rhk103/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` · tree `95eee996c889d0c798efe51148efaf2d13bf49b8` — **이 게시 작업으로 변경 0** (`product_baseline`) |
| **격리 통합 후보 (R8-G)** | commit `f7f737e8807e0be3eef37dd6b9f68bc017df374b` · tree `dba0010d6a40c03915967917d267696131589752` · 추적 1,494 · HEAD 대비 99파일 · R7-G 대비 10파일 (`isolatedCandidate` — `results/patch-verification.json`·`FINAL-GATE-MATRIX.json`; **EXT-R6-02 분리 기록**) |
| 승인 상태 | **`approval_issued: false`** (기술 승인·제품 반영·릴리스 승인 없음) |

**지문 재계산 방법**: `results/final-single-fingerprint-final.manifest.sha256` 파일을 받아 `sha256sum` → `4ba87d12…`이어야 합니다. 최초 빌드 매니페스트(`…-first.manifest.sha256`)와 스탬프 정규화 매니페스트(`…-normalized.manifest.sha256`)의 `sha256sum` → `78101811…` (= 최초 raw). 경로+스탬프 정규화 매니페스트(`…-pathstamp-normalized.manifest.sha256`) → `bc0c0f7e…`. 매니페스트는 소스(무접두) + `api-dist/` + `admin-dist/` 경로의 1,792줄이며 `manifest-contract-check.json` **allPass true · errors []**입니다(줄 수·바이트·정렬·재구성 일치 확인).

**패치 적용 확인(보고서 기록)**: `cumulative-r8-from-head.patch`는 제품 HEAD `2d06f523`의 깨끗한 `git archive`에서 `git apply --check` rc 0 → 적용 후 `diff -rq` 0줄. `r8-delta-from-r7g.patch`는 깨끗한 R7-G에 같은 방식으로 `diff -rq` 0줄(바이트 210,609 = 82,613+91,541+36,455 정확히 일치). 통합 순서는 HEAD archive(1,440) → R7-G 누적(96) → R8-A(4) → R8-B(2) → R8-C(4), 텍스트 충돌 0 · 수동 병합 0 · R8 3패치 파일 집합 교집합 0(R8 10파일 = R8-A `parse/*` 3 + ZG 시험 · R8-B `routes/admin/shared.ts` + R8-B 시험 · R8-C `lib/correction-history-snapshot.ts`·`routes/admin/reports.ts` + R7-C 시험 1건(HT-04 기대값 교체) + R8-C 시험; 그중 7파일은 R7-G가 이미 변경한 파일, 3파일은 신규 시험). 최종 추적 **1,494파일**, HEAD 대비 변경 **99파일**(R7-G 96 ∪ R8 10; 삭제 0), DDL·SQL 마이그레이션 변경 **0**. 신규 3파일: `artifacts/api-server/test/d03-r8a-finance-identity-zg.test.mjs`, `artifacts/api-server/test/d03-r8b-admin-financial-scope.test.mjs`, `artifacts/api-server/test/d03-r8c-restore-attribution.test.mjs`.

---

## 2. 4폴더 구성과 핵심 결과 요약

| # | 폴더 | 트랙 | 파일 수 | 바이트 | 판정 |
|---:|---|---|---:|---:|---|
| 1 | `d03-p2r8-a-overlap-auth-20261230` | **R8-A** — OVERLAP·라벨·정수·권한 교정 · ZG-01~15 (`EXT-R7-02~05`) | 74 | 1,106,917 | PASS |
| 2 | `d03-p2r8-b-admin-warnings-20261230` | **R8-B** — 관리자 분모 시점·공동 소유·경고 신원·확인 표지 승계 · R8B-01~18 (`EXT-R7-06~08`) | 472 | 15,816,016 | PASS |
| 3 | `d03-p2r8-c-restore-guard-20261230` | **R8-C** — 이력 복원 귀속 fail-closed·롤백 가드 내구성/원자성 · R8C-R01~R10 · HT-01~22 · RB-17~34 (`EXT-R7-09~15`) | 248 | 3,024,617 | PASS |
| 4 | `d03-p2r8-g-final-integrated-20261230` | **R8-G** — 최종 단일 지문 통합 + 실 PG18.7 DB54 · 변이 43건 전수 재실행 · `FINAL-GATE-MATRIX.json` G01~G32 | 1,013 | 29,982,409 | COMPLETED |
| | **증거 4폴더 합계** | | **1,807** | **49,929,959** | |

폴더별 `SHA256SUMS.txt` 항목 수는 **73 / 471 / 247 / 1,012**(합 1,803, 자기 제외 비순환)이며 게시 전 `sha256sum -c` 전건 OK를 확인했습니다. 각 폴더의 자세한 내용은 첫 번째 진입 파일(`00-R8A-REPORT.md` / `00-R8B-REPORT.md` / `00-R8C-REPORT.md` / `00-R8G-INTEGRATED-REPORT.md`)에 있습니다.

### R8-A — `d03-p2r8-a-overlap-auth-20261230/` (`00-R8A-REPORT.md`, `r8a-from-r7g.patch`, `results/R8A-GATE-MATRIX.json`)
- 대응 지적: `v8.38` **`EXT-R7-02` (BLOCKER)** · **`EXT-R7-03` (MAJOR)** · **`EXT-R7-04` (MAJOR)** · **`EXT-R7-05` (MAJOR)**
- 교정 전 반례 재현: v8.38 반례 12항목 전부 그대로 재현(`results/counterexamples-pre-fix.json`), 신규 ZG 시험 교정 전 **15시험 중 11 FAIL / 4 PASS**(PASS 4건은 ZG-03·05·10·11 대조군, `logs/test-d03-r8a-zg-prefix.log`).
- 구조 교정 `r8a-from-r7g.patch` (4파일 = `parse/financial-fact-identity.ts`·`parse/structured-align.ts`·`parse/structured-assemble.ts` + 신규 시험 `test/d03-r8a-finance-identity-zg.test.mjs` · 82,613 B · `4d447eda…` · DDL 0):
  - **EXT-R7-02**: `canonicalShareLabelMap()`(OVERLAP 연결 요소 전체를 union-find로 하나의 대표 라벨로 합치던 함수) 삭제 → `resolveShareComponents(nodes)` — ① 명칭이 다르지만 동일/독립 어느 쪽도 입증되지 않은 쌍(`UNKNOWN`)이 하나라도 있으면 `held-conflict / share-identity-unproven` ② OVERLAP 요소 안에서 일반·포괄 라벨(`보통주식·우선주식·기타주식·종류주식`)과 세부 증권(detailed)을 분리해 요소 안에서만 판정(요소 간 전이 병합 없음) ③ general n·detailed ≥2 인 상위 합계 후보는 세부끼리 모두 `DISTINCT`이고 일반 라벨 값이 세부 합과 정확히 일치할 때만 상위 합계로 인정(`crossCheck: security-parent-vs-components`, 첫 상위 라벨 `TOTAL`·세부 `COMPONENT`), 불일치·모호성은 `held-conflict / share-granularity-overlap-unproven` ④ `aggregateNewShares()`·`annotateAggregationRoles()` 가 같은 리졸버 사용, AFTER_MISSING 보완에서 `shareClass` 동일 조건 제거(ZG-07), 정렬 대표 키 신원 사전순 최솟값 고정(ZG-06).
  - **EXT-R7-03**: `shareSecurityIdentityOf()` — 공백 제거 후 관용적 끝말 변형(`…주`↔`…주식`)과 종류 번호 선행 0(`제01종`→`제1종`)만 통일(회차·종류 번호·전환/상환 조건을 바꾸는 축약 금지). `shareSecurityRelationOf()` 4분류 `SAME | OVERLAP | DISTINCT | UNKNOWN` — `DISTINCT`는 명시적 구분 근거(둘 다 세부이고 종류 다름, 양쪽 종류 번호가 있고 다름 등)가 있을 때만; 그 밖의 명칭 차이(`전환우선주` vs `전환상환우선주`)는 `UNKNOWN` → 독립 합산 금지·근거 부족 보류 `share-identity-unproven`. `issuePriceSecurityKeyOf()` 도 같은 신원 정규화.
  - **EXT-R7-04**: `checkedSafeIntegerSum()` 신설 — 개별 셀 안전 정수 검사에 더해 **집계 결과(합계)의 안전 정수**를 매 단계에서 검사. `aggregateFundingComponents()`·`aggregateNewShares()`·`resolveShareComponents` 상위 합계·`structured-align.ts`(realignFundsWithFunding 항목 합·재추출 합, alignFundingWithFundsItems 항목 합·`보통주식+기타주식` 합)에 적용. 초과 시 `held-unsafe-integer / unsafe-integer-sum`(값 null·conflicts 보존), `FinancialFactAggregationStatus` 에 `held-unsafe-integer` 추가.
  - **EXT-R7-05**: `alignFundingWithFundsItems()` 첫 줄의 전체 조기 반환 제거 → `fundingRefinable`(조달금액 보정 전용)/`sharesRefinable`(신주 수 보정 전용) 필드별 독립 게이트. 텍스트 보정은 **`ABSENT`일 때만** 허용(`CONFIRMED`는 덮지 않고, **`HELD`는 독립 텍스트 대체 후보로 보류를 해제하지 않음**). `alignStructuredFields()` 가 발행가 정렬 `alignIssuePriceWithFunding()` 에도 `financialFieldAuthority` 간선 인자(5번째) 전달 — `HELD`/`CONFIRMED`면 조달금액÷신주수 산술 재생성 차단. `financialFieldAuthorityOf()` 의 `issuePrice` 판정에 같은 사건·같은 증권 정정 후 가격 값 충돌 검사 추가 + `structured-assemble.ts` 최종 `issuePrice` 산출부도 같은 신원 키로 공란 보완·값 충돌 → `null` 보류(권한 `HELD` ↔ 최종 `null` 일치, ZG-12). Symbol 유실 대비 간선 인자 `fieldAuthority` 유지(ZG-15).
- 사후: **ZG-01~15 15/15 PASS** · ZF 18/18 · ZE 18/18 · ZC 18/18 · R5-A 30/30 · ZB/FB 22/22 · ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · parser-root-cause 17/17 · dart-golden 14/14 diff 0 · parse-golden-corpus 3/4(기존 실패 1건) · 실공시 골든63 **changedDocs 0 · changedFields 0** · 전체 `node --test` **1,531 tests · 1,470 PASS · 59 FAIL · 2 SKIP**(신규 실패 0, 실패 이름 집합 R7-G와 diff 0) · 신규 변이 **17/17 KILLED**(MUT-R8A-01~17, 원복 확인) · `R8A-GATE-MATRIX.json` R8A-G01~G10 allPass true.

### R8-B — `d03-p2r8-b-admin-warnings-20261230/` (`00-R8B-REPORT.md`, `r8b-from-r7g.patch`, `results/*.json`, `results/browser-r6b-final/` PNG, `scripts/*`)
- 대응 지적: `v8.38` **`EXT-R7-06` (MAJOR)** · **`EXT-R7-07` (MAJOR)** · **`EXT-R7-08` (MAJOR 위험)**
- 패치 `r8b-from-r7g.patch` (2파일 = `routes/admin/shared.ts` (+421/−106) + 신규 `test/d03-r8b-admin-financial-scope.test.mjs` (+573) · 91,541 B · `ca4cd6a0…` · DDL 0). `routes/admin/power-map.ts`·`reports.ts`·`parse/*`·`lib/correction-history-snapshot.ts`·`scripts/rollback_guard.mjs` 무수정.
- 패치 전/후(실 PG18.7 55456 · 실 HTTP · 실 `dist/app.mjs`): `r8b_verify` **2/18 · 20/63(16 FAIL)** → **18/18 · 63/63**(HTTP 79, egress 0) (`results/r8b-prefix/` ↔ `results/r8b-final-r8b/`) · 저장소 시험 `d03-r8b-admin-financial-scope.test.mjs` **실PG 9/9 PASS** / DB 미설정 시 9 skip·fail 0.
  - **EXT-R7-06**: `consistencyDenominatorCandidates()` — `fundingAmount(decision)`·`issuedAmount(issued_result)`·`paidAmount(paid_result)`·`plannedAmount(planned)` 후보를 (출처·금액·기준 시점)으로 수집, **후보 금액 multiset 크기 > 1이면 우선순위 선택 없이** `kind:"timepoint_mismatch"` + `UNVERIFIED_SCOPE_TIMEPOINT_MISMATCH`/`scopeReason:"timepoint_amounts_disagree"`, `fundingAmount:null`·`denominatorSource:null`, 후보 3~4건을 경고에 그대로 실음. 기존 계약(실제 0원 vs 양수 계획)은 `timepoint_actual_zero_vs_positive_plan`으로 유지 + `plannedSource` 노출. **음수 후보**는 `kind:"invalid"` → `INVALID_DENOMINATOR_AMOUNT`(0원 문구 없음). **소유권 확정 → 개별 판정 → 합계 판정** 순서로 교정 — `INDIVIDUAL/GROUP_TOTAL/EVENT_TOTAL/JOINT/UNSPECIFIED`(`ownership`·`amountOwnership`·`ownershipScope` 표식, `amountStatus === GROUP_TOTAL/EVENT_TOTAL`, `amountCandidates` 그룹 참조 3원), 공동·그룹·사건 총액 행은 개별 초과 판정 제외, 동일 그룹 총액(`ownership|amount`)은 1회만 합산, 초과 시 `UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP`.
  - **EXT-R7-07**: 경고 신원 페이로드를 업무 의미 필수 요소로 재구성 — `code` · `factScope{eventRef, securityRef{category, equityStockKind, exactIssuanceName, issueRound}}` · `rowRef:"key:<allocationRowKey>"|"name:<공백제거 이름>"|null` · `ownership` · 금액·`denominatorRole`·파생/명시 비율 · `rows:["<rowRef>|amt:<금액>|own:<소유권>", …]`(정렬) · `composition` · `scopeReason`·`actualZeroSource`·`plannedSource`·`plannedAmount`·`denominatorCandidates` · `currency`·`foreignAmount`·`exchangeRate`. 표현(`target` index·`name`·`detail`)은 신원에서 제외 → 이름·순서 변경은 200(FC-05·06 유지). 키 없는 행은 배열 병합 계약 `RECIPIENT_IDENTITY` 와 같은 `name:` 대체 신원.
  - **EXT-R7-08**: 확인 표지 신뢰 수준 4분류 — `ABSENT` / `VERIFIED_SERVER`(`generatedBy=server_financial_consistency_guard` + `warningIdentities` 배열 + `warnings[].identity` 집합 일치 + 양의 정수 `revision` + `evidenceSha256 == sha256(정렬 신원 목록)`) / `UNVERIFIED_LEGACY_ACKNOWLEDGEMENT`(R6-B `status`+`basis`만) / `DAMAGED_ACKNOWLEDGEMENT`(형상 손상·경고목록 불일치·revision 이상·근거 해시 불일치). **현재 저장본(baseline) 표지가 현재 경고 신원을 모두 덮을 때만** 승계, 레거시·손상·범위 부족·현재 저장본에 없는 표지(복원 스냅샷 유입)는 승계 금지 + `acknowledgementReason` 명시(`introduced_conflict`/`unverified_legacy_acknowledgement`/`damaged_acknowledgement`/`acknowledgement_scope_mismatch`/`acknowledgement_not_in_current_baseline`). 감사 권고 5집합(`CURRENT_WARNINGS`·`PREEXISTING_WARNINGS`·`PREVIOUSLY_ACKNOWLEDGED_WARNINGS`·`NEWLY_INTRODUCED_WARNINGS`·`UNVERIFIED_LEGACY_ACKNOWLEDGEMENTS`) 분리 표현, 명시 확인 시 개정 계보 `revision` 증가(R8B-13: 스냅샷 rev1 → 복원 ack → rev2). 클라이언트 초안 `financialConsistency` 는 계속 서버 소유 필드로 제거.
- 회귀: **FC 16/16·65/65** · **M05 5/5·12/12** · **W+W2 33/33·172/172**(HTTP 118) · `r6b_verify` **20/20·70/70** · `r3b_verify` 22/22·104/104 · `r2b_verify` 26/26·111/111 · `F6` 51/51 · `F1` 76/76(9·11·14·15·9·6·12) · `unit-admin` 358/358 · Chromium **15/15**(console 0, 비루프백 8차단, 92.2s) · 전체 `node --test` 216파일 4분할 **1,525 · 1,455P · 59F · 11S**(신규 9건은 DB 미설정 skip, 실패 이름 multiset diff 0) · **R8B-MUT-01~12 12/12 KILLED**(원복 확인·원복 뒤 FC 16/16·M05 5/5·`r8b_verify` 18/18 재통과) · `R8B-G01~G20` 전건 PASS.

### R8-C — `d03-p2r8-c-restore-guard-20261230/` (`00-R8C-REPORT.md`, `ROLLBACK-GUARD-OPERATIONAL-CUTOVER-CONTRACT-R8C.md`, `EXT-R7-15-CHECK-NULL-LOGIC-PROPOSAL-R8C.md`, `r8c-from-r7g.patch`, `scripts/rollback_guard.mjs`)
- 대응 지적: `v8.38` **`EXT-R7-09` (BLOCKER)** · **`EXT-R7-10` (MAJOR)** · **`EXT-R7-11` (BLOCKER)** · **`EXT-R7-12` (BLOCKER)** · **`EXT-R7-13` (MAJOR)** · **`EXT-R7-14` (MAJOR)** · **`EXT-R7-15` (MAJOR)**
- 패치 `r8c-from-r7g.patch` (4파일 = `lib/correction-history-snapshot.ts`(+101) · `routes/admin/reports.ts`(+56) · `test/d03-r7c-history-attribution.test.mjs`(HT-04 기대값 1건 교체) · **신규** `test/d03-r8c-restore-attribution.test.mjs`(206줄) · 36,455 B · `5ddc4d15…` · +354/−18). 운영 도구 `scripts/rollback_guard.mjs`(제품 패치 미포함) — toolVersion **`r8c-1`** · 1,181줄 · **`34db540e…`**.
  - **EXT-R7-09**: `routes/admin/reports.ts` 이력 목록 SELECT에 `disclosureId` 추가 + `describe`에 `expectedReceiptNo: report[0].receiptNo`·`expectedDisclosureId: report[0].id`·`scopeComplete: rows.length < 50` 전달. 복원 트랜잭션 안에서 RESTORE 봉투의 참조 대상 이력을 **범위 필터 없이 직접 조회**해 `scopeRows=[참조 대상, 복원 대상]`·`scopeComplete:true` 로 판정, `kind:"unverified"` → **409 `RESTORE_SNAPSHOT_UNVERIFIED`** + `attributionIssue`, `isCorrectionRestoreAuthorized(decision)` 로 쓰기 권한 재확인. 실 HTTP: 교정 전 **1/10(9/25)** → 교정 후 **10/10(25/25)**(R8C-R01~R10, HTTP 51; 거부 경로는 공시 정본·사본·이력 지문 전후 동일 단언). power-map 경로는 무수정 — lib fail-closed로 409 차단(R8C-R08).
  - **EXT-R7-10**: `lib/correction-history-snapshot.ts` — `DISCLOSURE_IDENTITY_ABSENT`·`RECEIPT_SCOPE_AMBIGUOUS`(최빈값 동률 시 대표 임의 확정 금지)·`SCOPE_ROWS_DUPLICATE`(같은 id 중복 시 마지막 값 자동 선택 금지) 추가, 부분 검증 `partial` 행 `afterStored` 은닉(`afterStoredBasis:"UNVERIFIED"`·`restorable:false`·`ATTRIBUTION_MISMATCH`), `resolve` fail-closed(`partial` 도 `kind:"unverified"`), `isCorrectionRestoreAuthorized()`(`kind==="direct" && attributionStatus==="verified"`), `attributionBinding`(`V2_CONTENT_ONLY`/`NONE`) 노출, 행 신원 없는 합성 호출 `authorized=false` 고정. HT 프로브 교정 전 **9/22** → **22/22**(knownLimitations `["HT-17"]`).
  - **EXT-R7-11**: `rollback_guard.mjs` r8c-1 — `fsyncDirectory(dir)` 신설(open 실패 `BACKUP_DIR_OPEN_FAILED`, fsync 실패 `BACKUP_DIR_FSYNC_FAILED`, EINVAL/ENOTSUP/EOPNOTSUPP/ENOSYS `BACKUP_DIR_FSYNC_UNSUPPORTED`, 모두 rc 1 · DB 변경 0 · 이번 실행이 만든 파일만 제거). 백업 조건 = 생성 + 파일 내용 내구성 + 디렉터리 등록 내구성 + 재읽기 일치 + DB 실제 대상 대조.
  - **EXT-R7-12**: COMMIT을 분리된 try로 실행하고 4분기 — `COMMITTED` / `ROLLED_BACK`(rc 1, 서버 SQLSTATE 거부) / **`COMMIT_OUTCOME_UNKNOWN`**(rc 5: `databaseChanged:null`·`dbChanged:null`·`rollbackAllowed:false`·`reconciliationRequired:true` + 별도 연결 재대조 `apparentState`·`rowStates`·`envelopesAfter`) / `COMMITTED_RECHECK_FAILED`(rc 5). pg `Client` `error` 이벤트 소비. 투명 TCP 프록시(drop-after/drop-before)로 응답 유실 실제 재현 — RB-20~23·31.
  - **EXT-R7-13**: `identityAssessment()` — 속성별 `MATCH/MISMATCH/UNVERIFIED`, 양쪽에 없으면 `UNVERIFIED`로 차단(`TARGET_IDENTITY_UNVERIFIED` rc 4), 환경 라벨은 한쪽이라도 제시되면 양쪽 일치 요구, 락 획득 후 같은 연결에서 신원 재확인(`TARGET_IDENTITY_CHANGED` rc 4), check 모드도 `identityStatus` 포함.
  - **EXT-R7-14**: 결과 JSON 에 `atomicity.database`(`atomic:true`·`singleTransaction:true`·`lockScope:"transaction-only (released at COMMIT/ROLLBACK)"`)와 `atomicity.operationalCutover`(`atomic:false`·`guaranteed:false`·`requiresOperatorProcedure:true`·`requiredControls[5]`) 분리, `rollbackAllowedScope` 고정 문구 `CHECK_TIME_ONLY — …(운영 전환 원자성 보장 아님)`. 계약 문서 `ROLLBACK-GUARD-OPERATIONAL-CUTOVER-CONTRACT-R8C.md`.
  - **EXT-R7-15**: 실 PG18.7 격리 DB 임시 시험 테이블(`scratch_*`, 측정 후 삭제·잔여 0)로 10행 진리표 실측 — R7-C 제안 CHECK **9/10**(`NULL`/`7` 조합 허용 = 감사 지적 재현), `(...) IS TRUE` 래핑안 **10/10**(레거시 NULL/NULL 허용, NULL/7·EDIT/7·RESTORE/NULL·RESTORE/0·자기 ID·미래 ID·`PATCH` 전부 거부, 유효 선행 ID 허용). **DDL 미실행**(제품·운영 스키마 무변경, 채택은 별도 승인).
- 검증: **RB-17~34 18/18**(교정 전 12/18) · **RB-01~16(+09b) 17/17**(r8c 가드) · **롤백 호환 22/22** · **HT 22/22** · **R8C-R01~R10 10/10·25/25** · **R8-C 단위 11/11** · R7-C 단위 8/8 · H-01~14 14/14·113/113 · R6C-01~04 4/4·34/34 · R5-C+R6-C 단위 25/25 · Chromium 이력 25/25(console 0, 비루프백 4차단, 93.1s, PNG 3) · 지정 회귀 17파일 전건 PASS(`parse-golden-corpus` 3/4 기존) · **MUT-R8C-01~14 14/14 KILLED**(원복 후 3파일 sha·바이트 동일).

### R8-G — `d03-p2r8-g-final-integrated-20261230/` (`00-R8G-INTEGRATED-REPORT.md`, `FINAL-GATE-MATRIX.json`)
- 통합: 제품 HEAD `2d06f523` 깨끗한 `git archive`(1,440파일) → R7-G 누적 96 → R8-A 4 → R8-B 2 → R8-C 4. 전 단계 `git apply --check` rc 0, **텍스트 충돌 0 · 수동 병합 0 · R8 3패치 겹침 0**. HEAD 대비 변경 **99파일**(신규 3), 추적 **1,494파일**, DDL 0. 격리 후보 commit `f7f737e8…` · tree `dba0010d…` — productRepo(`2d06f523…`/`95eee996…`)와 분리 기록(`results/patch-verification.json`, EXT-R6-02).
- 결합 지문 4값 + 경로 정규화: raw 최초(원복 뒤 클린 1차) `78101811…` / raw 클린 최종 `4ba87d12…` / 스탬프 정규화 `78101811…`(= 최초 raw) / 경로+스탬프 정규화 `bc0c0f7e…` · 1,792줄 · `manifest-contract-check allPass true`.
- 정적·빌드: 루트 `tsc --build`·루트/api/admin `tsc --noEmit` 전부 exit 0(0B) · api build **194파일**(commit `f7f737e`) · admin build **104파일**(매니페스트 `48f0ac02…` = R7-G admin과 동일 — admin 소스 무변경·결정적 빌드).
- 전체 `node --test` (218파일 4분할): **1,551 tests · 1,481 PASS · 59 FAIL · 11 SKIP**(= R7-G 1,516/1,455/59/2 + ZG 15 + R8-B 9[DB 미설정 skip] + R8-C 11) — 실패 59건 이름 multiset R7-G와 **diff 0**(신규 0·해소 0), 추가 시험 35·누락 0. **`--test-force-exit` 미사용**, `check_force_exit_registry.py` ok=true(218=218, errors []). 그룹 0+1 동시 → 그룹 2 → 그룹 3 순차(OOM 회피, SIGKILL 0).
- 실 PG18.7 `DB54` 51파일: **372 tests · 319 PASS · 52 FAIL · 1 SKIP** · **`dart-template 72/72 PASS`** · 57014 0 · deadlock 0 · timedOut 0 · 실패 52건 이름 multiset R7-G와 diff 0 · 시그니처 **strict 51/52 · 날짜정규화 51/52**(1건 `admin-power-map-api` test 6 기존 비결정 변동 — 같은 R7-G 트리 2회 실행으로 두 서명 모두 재현, §4.3) · **배치별 서버 로그 3종 보존**(EXT-R7-17) · 타이머 unref 70건(DB54분) · egress 차단 39건.
- R8 신규·귀속·복원·가드: `r8b_verify` 18/18·63/63 · HTTP 귀속 R8C-R01~R10 10/10·25/25 · HT-01~22 22/22 · `r7c_rb_verify`(RB-01~16) 17/17 · `r8c_rb_verify`(RB-17~34) 18/18 · 롤백 호환 22/22 · IS TRUE CHECK 10/10(기존 CHECK 9/10) · R8-B 저장소 시험 실PG 9/9.
- R7-G 회귀: FC 16/16(65/65) · M05 5/5(12/12) · W+W2 33/33(172/172) · r6b 20/20(70/70) · r3b 22/22(104/104) · r2b 26/26(111/111) · F6 51/51 · H-01~14 14/14(113/113) · R6C 4/4(34/34) · F1 76/76 · unit-admin 358/358 · 지정 회귀 19종(ZG 15/15·ZF 18/18·ZE 18/18·ZC 18/18·R5-A 30/30·ZB/FB 22/22·ZA 10/10·P2-A 18/18·PX 4/4·P2-C 36/36·P1-D 14/14·R1-B 6/6·parser-root-cause 17/17·dart-golden 14/14 diff 0·parse-golden-corpus 3/4 기존·R5-C 11/11·R6-C 14/14·R7-C 8/8·R8-C 11/11) · **골든63 changedDocs 0·changedFields 0**.
- Chromium 관리자 종단(실 admin 104파일 + 실 `dist/app.mjs` + 실 PG18.7 55458): **R6-B 15/15**(console 0, 비루프백 8차단, 92.4s) · **이력 25/25**(console 0, 4차단, 92.6s) · **identity 20/20**(console 0, 12차단, 92.5s). 대표 스크린샷 `results/r6b-browser/d03-r6b-admin-02-consistent-saved.png`.
- 변이(최종 단일 트리에서 전수 재실행): **R8-A 17/17 + R8-B 12/12 + R8-C 14/14 = 43/43 KILLED · SURVIVED 0 · ANCHOR_FAIL 0** · 전건 원복(소스 `git diff` 0줄·가드 sha `34db540e…` 동일) · 원복 뒤 클린 재빌드 2회(10:26:05 → 10:26:22) · 스탬프 정규화 = first raw `78101811…` · 최종 sanity 전건 PASS(`results/final-sanity-summary.json`).
- `FINAL-GATE-MATRIX.json` **G01~G32 32/32 PASS**(`allPass: true`).
- 경계·정리: `/workspace/dart` HEAD·tree·status 무변경 · 동결 8폴더(총 2,919줄) `sha256sum -c` FAILED 0 · 입력 7종 sha 일치 · PG 종료 · **포트 55458 FREE** · `/workspace/.tmp/d03_r8g`(삭제 전 2,954,579,229 B) 삭제 완료 · 운영 DB·외부 수집·실 발송·AI 호출·GitHub 쓰기 0.

---

## 3. v8.38 지적(`EXT-R7`) 해소 매핑

| ID | v8.38 심각도·요지 | 이번 R8 반영 | 대표 증거 | 상태 |
|---|---|---|---|---|
| `EXT-R7-02` | BLOCKER — 증권 OVERLAP 관계의 전이적 병합 | R8-A `resolveShareComponents` — OVERLAP 요소 안에서만 판정(전이 병합 없음)·상위 합계 교차검증·불일치/모호성 보류 | ZG-01·02·03·06·07 · `MUT-R8A-01·02·03·17` KILLED | **해소(PASS)** |
| `EXT-R7-03` | MAJOR — 라벨 문자열 차이를 독립 증권 증거로 확대할 위험 | R8-A 4분류 `SAME/OVERLAP/DISTINCT/UNKNOWN` — 명시적 구분 근거 있을 때만 DISTINCT, 그 밖의 차이는 UNKNOWN 보류 | ZG-04·05·07 · `MUT-R8A-04~07` KILLED | **해소(PASS)** |
| `EXT-R7-04` | MAJOR — 개별 셀과 집계 결과의 안전 정수 구분 | R8-A `checkedSafeIntegerSum` — 개별 셀·합계 안전 정수 분리, 초과 `held-unsafe-integer/unsafe-integer-sum` | ZG-08·09 · `MUT-R8A-08·09·10` KILLED | **해소(PASS)** |
| `EXT-R7-05` | MAJOR — 금융 필드별 권한 비대칭·HELD 의미 | R8-A 필드별 독립 게이트 · 텍스트 보정은 ABSENT만 · HELD 보류 해제 금지 · 발행가 권한/값 충돌 일치 · 간선 권한 | ZG-12~15 · `MUT-R8A-11~16` KILLED | **해소(PASS)** |
| `EXT-R7-06` | MAJOR — 분모 시점 선택·공동 소유 범위 비대칭 | R8-B 후보 금액 불일치 시 선택 없이 시점 불일치 · 음수 `INVALID_DENOMINATOR_AMOUNT` · 소유권 확정 선행 · 그룹 총액 1회 합산 | R8B-01~07·15·16·17 · `R8B-MUT-01~04` KILLED | **해소(PASS)** |
| `EXT-R7-07` | MAJOR — 경고 업무 신원의 불완전한 연결 | R8-B 신원 페이로드 재구성(factScope·rowRef·ownership·rows 토큰·composition·시점 후보 등) · 표현 제외 · `name:` 호환 신원 | R8B-07~10 · `R8B-MUT-05·06·12` KILLED | **해소(PASS)** |
| `EXT-R7-08` | MAJOR — 기존 확인 표지의 신뢰 수준과 승계 | R8-B 신뢰 수준 4분류 · 현재 저장본 표지가 현재 경고를 덮을 때만 승계 · 승계 불가 사유 명시 · 5집합 분리 · revision 계보 | R8B-11~14 · `R8B-MUT-07~11` KILLED | **해소(PASS)** |
| `EXT-R7-09` | BLOCKER — 실제 관리자 복원 라우트에서 귀속 검증 미호출 | R8-C `reports.ts` 범위 사실 전달 + 참조 대상 직접 조회 · `unverified` 409 · 쓰기 권한 술어 · power-map은 lib fail-closed로 409 차단 | R8C-R01~R10 10/10 (pre 1/10) · `MUT-R8C-06·07` KILLED | **부분 해소 — power-map 라우트 무수정(§4.5)** |
| `EXT-R7-10` | MAJOR — 귀속 판정 자체의 미확인 허용 | R8-C `DISCLOSURE_IDENTITY_ABSENT`·`RECEIPT_SCOPE_AMBIGUOUS`·`SCOPE_ROWS_DUPLICATE` · partial 은닉·unverified 거부 · `attributionBinding` 노출 | HT-01~22 22/22 (pre 9/22, knownLimitations [HT-17]) · `MUT-R8C-01~05` KILLED | **해소(PASS) — HT-17 한계 공개** |
| `EXT-R7-11` | BLOCKER — 백업 디렉터리 동기화 실패 무시 | R8-C `rollback_guard.mjs` r8c-1 `fsyncDirectory` 실패 rc 1·DB 변경 0·파일 제거 | RB-17·18·19 (17/17) · `MUT-R8C-08` KILLED | **해소(PASS)** |
| `EXT-R7-12` | BLOCKER — COMMIT 불명확 시 `dbChanged: 0` 오보 | R8-C `COMMIT_OUTCOME_UNKNOWN` rc 5·databaseChanged null·재대조·`COMMITTED_RECHECK_FAILED` · 4분기·error 이벤트 소비 | RB-20~23·31 18/18 (pre 12/18) · `MUT-R8C-09·13·14` KILLED | **해소(PASS)** |
| `EXT-R7-13` | MAJOR — 대상 환경 신원 미확인 시 관대한 비교 | R8-C `identityAssessment` MATCH/MISMATCH/UNVERIFIED · fail-closed rc 4 · 락 후 재확인 rc 4 | RB-24~26·33 · `MUT-R8C-10·11` KILLED | **해소(PASS)** |
| `EXT-R7-14` | MAJOR — DB 원자성과 운영 전환 원자성 미구분 | R8-C `atomicity.database` vs `atomicity.operationalCutover(guaranteed:false)` 분리 · `CHECK_TIME_ONLY` · 계약 문서 | RB-27·32·34 · 결과 구조 · 계약 문서 | **보완 공개 — 운영 전환 원자성은 미보장(운영 절차 의존)** |
| `EXT-R7-15` | MAJOR — 선택적 CHECK의 SQL NULL 삼값 논리 공백 | R8-C 실 PG18.7 임시 테이블 10행 진리표 — 기존 CHECK 9/10 · `(...) IS TRUE` 10/10 · **DDL 미실행** | `results/ext-r7-15-check-truth.json` · G24 | **보완(외부 재확인 대기, DDL 미적용)** |
| `EXT-R7-16` | MAJOR — 기존 122건 변이 미실행·127건 영향도 미갱신 | 이번 R8-G도 미재실행(신규 43건만 전수 재실행) · 영향도 매트릭스 미산출 | `00-R8G-INTEGRATED-REPORT.md` §6.3·§10.1 | **미해소·공개(§4.1)** |
| `EXT-R7-17` | MAJOR — DB54 로그 12파일 한계·전역 타이머 하네스 | R8-G **배치별 서버 로그 3종 보존**(51파일 전부) · 전역 타이머 unref 하네스 유지·70건 기록(호출 위치 허용목록 미구현 공개) | `results/db54-failure-signatures-vs-r7g.json` · `logs/db54-timer-unref.jsonl` · G32 | **부분 반영·잔여 공개(§4.2)** |
| `EXT-R7-01` | MAJOR — 독립 바이트 검증·타 루트 재현 공백 | 외부 감사 측 재검증 항목(게시 단계 커밋 고정 raw 1,810파일 전수 HTTP 200·SHA-256 검증) · 타 루트 교차 재현 미실시·3계층 지문 경로 의존성 공개 | `00-R8G-INTEGRATED-REPORT.md` §10.11 · `results/fingerprint-separation.json` | **외부 재검증 대기(공개)** |
| `EXT-R7-M01` | MINOR — 감사 팩 생성 시각의 미래 표기 | 이번 R8 팩은 실제 `date -u` 시각 자동 기록 + `generated_at_kst` 병기 · R7 팩 오기는 고정 증거 무수정, §4.8 정정 공개 | `00-CASE-MANIFEST.json` `generated_at_utc`·`generated_at_kst` | **해소(PASS)** |

---

## 4. 투명 공개 — 재실행 · 보존 한계 · 미연결 · 정정 · 필수 안내

감사가 과대평가되지 않도록, **하지 않은 것과 제한된 것을 먼저** 적습니다.

### 4.1 기존 변이 미재실행 (EXT-R7-16 공개)

- 이번 R8-G에서 재실행한 변이는 **신규 43건(R8-A 17 + R8-B 12 + R8-C 14) 전부뿐**입니다. 이전 라운드 변이(R5-D/R5-G/R6-A~C/R7-A~C — v8.38 §15.2 `EXT-R7-16`이 지적한 기존 재실행 필요 122건 포함)는 각 라운드 실측을 승계하며 **재실행하지 않았고**, 127건 변이 영향도 매트릭스도 R8 변경 파일(`parse` 3·`shared.ts`·`reports.ts`·`correction-history-snapshot.ts`)에 대해 재산출하지 않았습니다.
- R8-G 변이 검출: R8-A 17건은 `scripts/run_r8a_mutations.py`로 재구성한 러너로 실행(§4.4), R8-B 12건 `results/mutations-r8b/`, R8-C 14건 `results/mutations-r8c-dirs/` — 전건 원복 확인.

### 4.2 DB54 배치별 서버 로그 3종 보존 · 전역 타이머 unref 하네스 (EXT-R7-17)

- **권고 반영**: DB54 배치 러너(`r5g_pg.py`)를 1곳 확장해 배치 종료마다 `postgres-server-batch-<YYYYMMDD-HHMMSS>.log` 를 남기고 `last-run.json` 에 `batchServerLog`·`finishedAt`·`stop` 을 기록합니다. 보존 로그 3개: `postgres-server-batch-20261230-095450.log`(배치1 17파일) · `…095840.log`(배치2 22파일) · `…100134.log`(배치3 12파일) + 최종본 `postgres-server.log`. **51파일 전부의 배치 서버 로그가 보존**되며 보존 로그 3개 + TAP 51개 전수에서 `57014` 0 · `deadlock` 0 · `timedOut` 0입니다.
- **잔여 공개**: 전역 타이머 `unref` 하네스(`scripts/r5g_timer_unref.mjs`)는 R7-G와 동일하게 60초 이상 모든 `setTimeout`/`setInterval` 을 `unref()` 하며(호출 위치 제한 없음), DB54 51파일 실행분 **70건**을 기록했습니다(`logs/db54-timer-unref.jsonl`; 이후 db-r8b·재현 실행분 12건 포함 총 82건). 각 기록에 callsite 스택이 남지만 **호출 위치 허용목록·예상 외 호출 경고는 미구현**이며, "unref는 취소가 아니라 이벤트 루프를 붙잡지 않음"이라는 한계도 그대로입니다. 시험을 건너뛰지 않으며 제품 소스 무수정, **`--test-force-exit` 미사용**. egress 차단 39건.

### 4.3 DB54 시그니처 1건 변동 — strict 51/52 · 날짜정규화 51/52

- 이번 라운드의 정직한 값은 **strict 51/52 · 날짜정규화 51/52** 이며(브리프 기대 52/52와 다름), 1건은 `admin-power-map-api.test.mjs` test 6 입니다.
- R7-G 기준선 서명 `assert.ok(edge)` falsy(테스트 595행) ↔ R8-G 서명 `strictEqual '유상증자 대량 근거 100' vs '유상증자 대량 근거 501'`(598행). **같은 R7-G 소스 트리를 두 번 실행**해 1회차 `assert.ok(edge)`·2회차 `100 vs 501` 을 모두 재현했고(R8-A·R8-B·R8-G 재실행은 모두 `100 vs 501`), 두 버전 모두에서 이미 실패하는 기존 실패이며 실패 지점이 실행마다 번갈아 나오는 **비결정 변동**임을 실측 확인했습니다. 신규 실패명 0 · 해소 0 · 실패 이름 52건 multiset 동일. 증거: `results/db54-flakiness-evidence/`(db54-r7check·db54-r7check2·db54-r8acheck·db54-r8bcheck·db54-recheck) 및 `logs/db54-{r7check,r7check2,r8acheck,r8bcheck,recheck}.log`.

### 4.4 지문 first/final 정의 · R8-A 변이 러너 재구성

- **지문 first/final**: 최초 빌드(09:38)는 지문 매니페스트를 채취하기 전에 변이 재빌드로 dist가 덮여, `first`는 **원복 뒤 클린 1차 빌드(10:26:05)**, `final`은 **클린 최종 빌드(10:26:22)** 로 산출했습니다. 두 빌드 모두 같은 소스(`commit=f7f737e`, 소스 매니페스트 `a8c0d43e…`)이며 스탬프 정규화 = first raw `78101811…`가 성립합니다.
- **R8-A 변이 러너 재구성**: R8-A 산출물에 변이 실행 스크립트가 없어 R8-A 보고서 §3.5의 17개 방어선(무력화 대상·기대 검출 케이스)을 그대로 옮겨 `scripts/run_r8a_mutations.py` 를 이번에 재구성했습니다(앵커 17/17 고유 `count==1`, 기대 검출 케이스 17/17 명중). 변이의 의미는 R8-A 보고서 기재와 동일하나 R8-A가 실제로 쓴 변이 코드와 바이트 단위로 같지는 않을 수 있습니다.

### 4.5 R8-C §10 승계 공개

1. **`routes/admin/power-map.ts` 무수정**: 브리프 파일 경계로 수정하지 않았습니다. 그 결과 power-map 경로의 RESTORE 봉투 복원은 lib의 fail-closed 판정으로 **409(`RESTORE_SNAPSHOT_UNVERIFIED`)** 가 되어 정상 복원도 막히며(R8C-R08 실측; 일반 편집 복원은 정상 200), 응답에 `attributionIssue` 를 싣지 않는 차이도 남습니다(후속 과제).
2. **HT-17 — v2 봉투 씰 한계**: v2 씰은 봉투 **내용**만 보호하고 "이 봉투가 어느 공시·행에서 생성됐는지"를 결박하지 않습니다. `attributionBinding="V2_CONTENT_ONLY"` 로 한계를 표시하고, 근본 해결(봉투 v3 설계)은 후속 과제입니다.
3. **기존 단위시험 기대값 1건 교체(HT-04)**: R7-C 단위시험의 "완전성 미보증 조회는 partial 표시 + 기존 restorable 유지" 단언을 새 계약(partial 은닉: `afterStoredBasis:"UNVERIFIED"`·`afterStored:null`·`restorable:false`·`restoreBlockedReason:"ATTRIBUTION_MISMATCH"`)으로 교체했습니다. 다른 7건 단언은 손대지 않았습니다.
4. **`IS TRUE` CHECK는 실측만**: `EXT-R7-15` 는 실 PG18.7 임시 테이블로 측정 후 삭제(`leftoverScratchTables []`)했으며 제품·운영 DDL은 변경하지 않았습니다(채택은 별도 승인 대상).
5. **운영 전환 원자성 미보장**: 롤백 가드의 `atomicity.operationalCutover.guaranteed=false` — 커밋 후 구버전 전환 완료 전 구간의 쓰기 중지는 운영 절차가 담당합니다.
6. **롤백 호환 첫 실행 15/22**: 결과 폴더의 이전 백업 파일(`rollback-backup-1.json`) 때문에 `BACKUP_EXISTS` 로 15/22가 났고, 이는 도구 계약(덮어쓰기 금지)의 정상 작동이었습니다. 결과 폴더를 비운 뒤 재실행해 22/22를 확인했습니다(기록 왜곡 방지 목적으로 공개).

### 4.6 R8-B §7 승계 공개

1. **시점 전용 필드 부재 보수 계약**: 저장 스키마에 "분자·분모 기준 시점"을 선언하는 전용 필드가 없어, "후보 금액이 같으면 같은 시점, 다르면 미확인"의 보수 계약으로 구현했습니다.
2. **`name:` 대체 신원**: 물리 행 키가 없는 행은 배열 병합 계약과 같은 `name:` 대체 신원을 쓰며, 이름이 같고 금액까지 같은 다른 대상자는 구분할 수 없습니다(키가 없는 원문의 한계).
3. **`resolvedWarningIdentities` 무한 보존**: 현재 계약대로 무한 보존(개정 번호별 이력 분리는 범위 밖).
4. **경로 구분**: 기존 계약(실제 0원 vs 양수 계획)과 신규 시점 불일치 경로는 `scopeReason` 으로 구분합니다.

### 4.7 롤백 가드 필수 안내 (운영 필수)

- **무DDL 봉투 v2 행이 남아 있는 동안 R5-C/R6-C/R7-C/R8-C 경계를 넘어 이전 코드로 내려가면 안 됩니다.** 불가피하면 운영 도구 `scripts/rollback_guard.mjs`(r8c-1, sha256 `34db540e…`, 제품 패치 미포함)로 다음 절차를 따릅니다(실 PG18.7 롤백 호환 22/22 PASS):
  1. `node scripts/rollback_guard.mjs --dsn <DSN> --module <api>/dist/lib/correction-history-snapshot.mjs --pg-module <api>/package.json --mode check` → 봉투 잔존 시 **rc 2 차단**
  2. `--mode downgrade --backup <새 파일 경로>` → 락 안 분류·백업 선행(O_EXCL 0600·파일 fsync·**디렉터리 fsync**·재읽기 검증·DB 대조) 후 조건부 UPDATE·COMMIT. 비신뢰 행은 기본 **rc 3 차단**(대체 초안 있는 행만 `--allow-untrusted`), 기존 백업 덮어쓰기 거부(`BACKUP_EXISTS`). 디렉터리 내구성 실패는 `BACKUP_DIR_OPEN_FAILED`/`BACKUP_DIR_FSYNC_FAILED`/`BACKUP_DIR_FSYNC_UNSUPPORTED` **rc 1·DB 변경 0**. COMMIT 불명확은 **rc 5 `COMMIT_OUTCOME_UNKNOWN`**(`databaseChanged:null`, 별도 연결 재대조)
  3. 이전 코드 배포
  4. `--mode restore-backup --backup <파일>` → 대상 신원 fail-closed(`TARGET_IDENTITY_UNVERIFIED/CHANGED` rc 4)·**전체 원자성**(불일치 시 전체 ROLLBACK rc 4) 복원, 전부 복원된 상태 재실행은 멱등 rc 0
- 가드의 락은 실행 중에만 유효하므로 커밋 후~구버전 전환 완료 전 구간의 쓰기 중지는 운영 절차가 담당합니다. 운영 전환 원자성 계약 문서는 `ROLLBACK-GUARD-OPERATIONAL-CUTOVER-CONTRACT-R8C.md` 참조.

### 4.8 정정 공개 — R7 감사 팩 `generated_at_utc` 미래 표기 (EXT-R7-M01)

- R7 감사 팩(`858a0578…`)의 `00-CASE-MANIFEST.json` `generated_at_utc: "2026-12-30T02:30:00Z"` 는 실제 작성 시각(2026-12-29T17:09Z = 12-30 02:09 KST)보다 미래(KST 11:30)로 기재된 오기였습니다(v8.38 `EXT-R7-M01` 지적 수용).
- 기존 고정 증거는 수정하지 않고(강제 푸시·이력 재작성 금지) 그대로 두며, **이번 R8 감사 팩부터 `generated_at_utc` 를 생성 시점의 실제 시스템 시계(`date -u`)로 자동 기록하고 `generated_at_kst` 를 병기**합니다. `pii_secret_scan.scanned_at_utc` 도 실제 스캔 시각입니다.

### 4.9 그 밖의 한계·승계

- **기존 상태 승계** — 전체 `node --test` 59 FAIL · DB54 52 FAIL(비게이트 11파일) · `parse-golden-corpus` 3/4(스냅샷 불일치 88건)는 R7-G 기준선과 동일하며 변경하지 않았습니다. 11 SKIP = 기존 2 + R8-B 저장소 시험 9(DB 미설정 시; 실PG 배치는 9/9 PASS).
- **지정 회귀 JSON 재구성** — 최종 재빌드 뒤 핵심 7종 재실행(`final-unit-sanity.json`)이 `designated-regressions.json` 을 덮어써, part1(18종) + `logs/test-parse-golden-corpus.log` 에서 재구성한 항목으로 19종 JSON을 복원했습니다(원문 로그 보존).
- **3계층 지문의 경로 의존성** — api dist 58파일이 빌드 루트 절대경로(`/workspace/.tmp/d03_r8g/dart`)를 포함합니다. 권위 값은 2계층 스탬프 정규화 = 최초 raw(`78101811…`), 3계층 경로+스탬프 정규화 = `bc0c0f7e…`(contract allPass true). 다른 루트로의 교차 재현은 하지 않았습니다.
- **하네스 수정 범위(제품 코드 무수정)** — ① `r5g_pg.py`: 배치별 `postgres-server-batch-<ts>.log`·`finishedAt` 기록 ② `r6b_run.py`·`r8c_iso_runner.py`: `R8B_PHASE`·`R8C_PHASE` 전달 ③ `fp_separation_r8g.py` 태그·schema, `manifest_contract_check_r8g.py` 1,792줄·소스 1,494 ④ `run_designated_r8c.py` ZG 추가 ⑤ `db54_signature_compare_vs_r7g.py` ⑥ `run_r8a_mutations.py` 신규(재구성). 제품 코드·제품 시험 파일은 R8 입력 패치 3종 그대로이며 추가 수정 0.
- **트랙 범위 메모** — R8-A는 `parse/*` 3파일만, R8-B는 `routes/admin/shared.ts` 1파일만, R8-C는 lib 1·라우트 1·시험 2파일만 수정. 각 단독 라운드가 실행하지 않은 전역 게이트(전체 `node --test`·DB54 전체·Chromium)는 R8-G 통합 라운드가 실측했습니다.
- **운영 반영 없음** — 제품 저장소·GitHub·CI·배포·운영 DB는 건드리지 않았습니다(제품 쓰기 0, 운영 반영은 별도 승인 사항).

---

## 5. 감사 요청 사항 (v8.39)

아래 관점에서 독립 검토 의견을 부탁드립니다. (권고·지적·질문 전부 환영)

1. **무결성**: §1의 해시가 실제 파일과 일치하는지, `SHA256SUMS.txt` 비순환 검증(73/471/247/1,012)이 통과하는지, 최종 단일 지문 raw 최초 `78101811…`·raw 클린 최종 `4ba87d12…`·스탬프 정규화 `78101811…`·경로+스탬프 `bc0c0f7e…`를 매니페스트에서 재계산해 일치하는지, 1,792줄 매니페스트 계약(`manifest-contract-check.json`)이 재현되는지.
2. **게이트 주장 대비 증거**: `FINAL-GATE-MATRIX.json`의 G01~G32 각 수치(99파일·추적 1,494·api dist 194·admin dist 104·전체 1,551건 1,481P/59F/11S·DB54 319P/52F/1S·dart-template 72/72·ZG 15/15·ZF/ZE/ZC 18/18·R5-A 30/30·R8B 18/18·FC 16/16·M05 5/5·W+W2 33/33·H 14/14·113/113·R6C 4/4·34/34·HT 22/22·RB-17~34 18/18·RB-01~16 17/17·rollback 22/22·IS TRUE CHECK 10/10·unit-admin 358/358·F1 76/76·F6 51/51·변이 43/43 KILLED)가 같은 폴더 `results/`·`logs/` 증거 파일과 대응하는지, 과장·누락이 없는지.
3. **R8-A·R8-B·R8-C 각 트랙의 교정이 v8.38 지적(`EXT-R7-02~15`)을 실제로 닫는지.** 특히 R8-A의 OVERLAP 리졸버·신원 4분류·안전 정수 합계·필드별 권한/HELD, R8-B의 시점 불일치·소유권 선행·경고 신원 재구성·확인 표지 신뢰 수준/승계, R8-C의 라우트 귀속 연결·`partial` 은닉/`unverified` 거부·디렉터리 fsync 중단·COMMIT 불명확 보고·신원 fail-closed·원자성 분리·`IS TRUE` CHECK가 타당한지, `§4.5`의 power-map 경로 무수정과 `HT-17` v2 씰 한계가 남긴 실질 위험이 무엇인지.
4. **§4의 투명 공개(기존 변이 미재실행·EXT-R7-16, 배치별 서버 로그 3종 보존·전역 타이머 unref 하네스, DB54 시그니처 51/52 변동·비결정 실패시험 규명, 지문 first/final 재정의, R8-A 변이 러너 재구성, R8-C §10·R8-B §7 승계 공개, R7 팩 생성 시각 정정, `approval_issued=false`)의 분류가 정직하고 타당한지**, 누락된 잔여 결함·위험이 있는지.
5. **통합 패치(99파일)의 적용 결과·최종 지문이 재현 가능한지**, 운영 반영 전 추가로 필요한 검증이 무엇인지. (참고: `EXT-R7-01`·`EXT-R7-16` 은 외부 재검증·미재실행 공개 항목이며, 후속 우선순위 제안을 환영합니다.)

**보고서 형식 (요청)**: 기존처럼 **상세한 기술 감사 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성**해 주시고, **맨 마지막에 기계 검증용 요약 JSON 블록 하나(`approval_issued: false`)를 붙여** 주세요.

예시(마지막 블록):

```json
{
  "case_id": "D03-P2R8-FINAL-AUDIT-001",
  "audit_round": "v8.39",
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
- **이 감사 팩** (`d03-p2r8-audit-pack-20261230/`):
  - `00-CASE-MANIFEST.json`
  - `01-AUDIT-REQUEST.md` (이 문서)
  - `SHA256SUMS.txt` (위 2파일 비순환 체크섬)
- **증거 4폴더**: `d03-p2r8-a-overlap-auth-20261230/` · `d03-p2r8-b-admin-warnings-20261230/` · `d03-p2r8-c-restore-guard-20261230/` · `d03-p2r8-g-final-integrated-20261230/`
- 커밋 고정 예: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/d03-p2r8-audit-pack-20261230/00-CASE-MANIFEST.json`
- `d03-p2r8-audit-pack-20261230/00-CASE-MANIFEST.json` 의 `entry_files[].raw`에는 모든 핵심 진입 파일의 커밋 고정 raw 링크(`<COMMIT_SHA>` 자리표시자)가 들어 있습니다. `tree` 링크가 아니라 raw 링크를 사용해 주세요.

`<COMMIT_SHA>`에는 `hk` 전달 메시지의 40-hex 커밋 SHA를 사용해 주세요(증거 4폴더 + 감사 팩이 모두 같은 커밋). 커밋은 자기 자신의 SHA를 담을 수 없으므로 이 문서와 매니페스트에는 자리표시자만 있습니다.

---

## 8. 체크섬

- `SHA256SUMS.txt`는 `00-CASE-MANIFEST.json`과 `01-AUDIT-REQUEST.md` 2파일을 나열하며 자기 자신은 제외합니다.
- 검증: `cd d03-p2r8-audit-pack-20261230 && sha256sum -c SHA256SUMS.txt` → **2/2 OK**
- 각 증거 폴더도 같은 방식으로 검증합니다 (`cd <folder> && sha256sum -c SHA256SUMS.txt`; **73 / 471 / 247 / 1,012** 항목).
- 감사 팩 3파일: `00-CASE-MANIFEST.json` · `01-AUDIT-REQUEST.md` · `SHA256SUMS.txt`.
