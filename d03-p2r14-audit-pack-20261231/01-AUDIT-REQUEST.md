# D-03 P2-R14 최종 감사 요청서 — 외부 독립 기술감사 v8.45

- **case_id**: `D03-P2R14-FINAL-AUDIT-001`
- **선행 케이스**: `parent_case: D03-P2R13-FINAL-AUDIT-001` · `parent_d03_commit: 92e50ff4b1077b7efd872570ecc4d3a22030c3f5` (v8.44 감사 대상 패키지)
- **이 커밋의 git 부모**: `dd2727a04ec8ebb019f2fa4669d8a769edbb12c8` — `rhk103/DART-` 현 `main` HEAD(`feat(iaas): publish C1 design remediation R2.1 Pilot-023 (iaas-c1-remediation-r2-1-pilot-023/, 34 files) for Astra Round 4 review`). 직전 D-03 게시 커밋 `92e50ff4…` 이후 이 커밋 전까지 IAAS 전용 커밋 1건(Pilot-023 `dd2727a0…`, 34파일)이 main에 추가돼 있으며, 이번 단일 커밋의 **2,379파일은 전부 `d03-p2r14-*` 경로**입니다(IAAS 항목 0).
- **작성**: 2026-12-31 (Asia/Seoul) — `generated_at_utc`·`generated_at_kst` 실측 시각은 `00-CASE-MANIFEST.json`에 있습니다(실제 시스템 시계 자동 기록).
- **감사 라운드**: **`v8.45`** (`audit_round_target: v8.45` · `audit_round_version: v8.45`)
- **상태**: **`approval_issued: false`** · **`operationalCutoverReady: false`** — 이 문서는 외부 독립 기술감사 `v8.45`에 대한 **감사 의견 요청서**이며, 어떤 승인서·합격 판정도 아닙니다.
- **격리**: `d03_only: true` · `iaas_mixed: false` — 이 감사 팩과 증거 4폴더는 **`D-03` 전용**이며 `IAAS` 자료·코드·폴더와 완전히 분리돼 있습니다(같은 커밋에 IAAS 항목 0).
- **저장소**: `rhk103/DART-` (공개) · **이 감사 팩 경로**: `d03-p2r14-audit-pack-20261231/`
- **단일 커밋**: 이 감사 팩 3파일과 증거 4폴더(합 **2,376파일**)가 **같은 단일 커밋**에 추가됩니다(총 **2,379파일**). 커밋 40-hex SHA는 `hk` 전달 메시지에 있으며, 아래 모든 경로(`<COMMIT_SHA>` 치환)에 사용합니다.
- **대응 감사 의견**: `d03-v844-audit-reply-20261231.txt` — 3,001줄 · 124,731 B · sha256 `e9bb61902907def799a27d0aaeed7857a4438a873127a8f387d688d261e73abb` (무수정 입력, `parent_d03_commit` `92e50ff4…` 고정, 감사 기준 시각 2026-12-31 17:54:07 KST, `approval_issued: false`).

---

## 0. 자기완결 안내 — 이 요청서만으로 감사를 시작하는 방법

1. **커밋 고정 raw URL 템플릿**: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/{path}`
   - 예: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/d03-p2r14-audit-pack-20261231/00-CASE-MANIFEST.json`
   - `main` 최신은 쓰지 말고 반드시 hk 전달 메시지의 `<COMMIT_SHA>`로 고정해 주세요.
2. **기계 판독 매니페스트**: `d03-p2r14-audit-pack-20261231/00-CASE-MANIFEST.json` — 4폴더 핵심 진입 파일의 경로·바이트·SHA-256·raw 경로, 폴더별 파일 수·총 바이트, 최종 단일 지문(4값), 기준선·격리 후보 식별자, v8.44 지적 해소 매핑, 승인 상태, 투명 고지, 생성 시각(UTC·KST).
3. **무결성 확인**: 각 폴더의 `SHA256SUMS.txt`(자기 자신 제외 비순환)로 폴더 전 파일을 검증합니다.
   - `cd <folder> && sha256sum -c SHA256SUMS.txt` (항목 수 **115 / 202 / 25 / 2,030**)
4. **감사 팩 자체 체크섬**: `d03-p2r14-audit-pack-20261231/SHA256SUMS.txt` — `00-CASE-MANIFEST.json`·`01-AUDIT-REQUEST.md` 2파일 수록, `SHA256SUMS.txt` 자신은 제외(비순환), `sha256sum -c` **2/2 OK**.

---

## 1. 최종 단일 지문과 기준선

| 항목 | 값 |
|---|---|
| **최종 단일 지문 (raw, 최초 선동결 빌드)** | **`d08e23e178e13ac72920de51c9977951bf4196d0f0e85b715c4bf3779aff3143`** |
| **최종 단일 지문 (raw, 클린 최종 재빌드)** | **`1c042d71043af253e04e74cd22e61a2ff95d26eb5314c596e11d2c9326537b2b`** |
| **최종 단일 지문 (스탬프 정규화)** | **`d08e23e178e13ac72920de51c9977951bf4196d0f0e85b715c4bf3779aff3143`** — = 최초 raw와 일치(194/194) |
| **최종 단일 지문 (경로+스탬프 정규화)** | **`fe1fd30f2aed341265ddc9cb5595fea9643806cbcb0aec57ee2bd624ac39f6c3`** (경로 의존 api 58 · admin 0) |
| 지문 정의 | `results/final-single-fingerprint-{first,final,normalized,pathstamp-normalized}.manifest.sha256` 파일의 SHA-256. 각 매니페스트는 소스 트리 추적파일 1,504 + api dist 194 + admin dist 104 = **1,802줄**(214,284 B)의 정렬된 `sha256  path` 목록 |
| raw ↔ 스탬프 정규화 차이 | raw 최초 `d08e23e1…` ↔ raw 클린 최종 `1c042d71…`의 차이는 **api dist 3파일**(`app.mjs`·`index.mjs`·`routes/health.mjs`)의 빌드 스탬프 2토큰(`version=YYYYMMDD-HHMM`, `buildTime=ISO8601+09:00`)뿐 → 스탬프 정규화 후 **194/194 일치**, 결합 정규화 = 최초 raw. 최초 빌드 스탬프 `version=20261231-1855 commit=f7c4c92 buildTime=2026-12-31T18:55:44+09:00` · 클린 최종 `version=20261231-1929 commit=f7c4c92 buildTime=2026-12-31T19:29:19+09:00` |
| **first/final 정의 · EXT-R8-15 이행** | 최초 클린 빌드(18:55:46 api / 18:55:56 admin) 직후 **18:56:01** 첫 명령으로 `first` 매니페스트 4종(소스 1,504 · api dist 194 · admin dist 104 = 1,802줄, 결합 `d08e23e1…`)을 **선동결**하고 18:56:07 api/admin dist를 **읽기전용 사본** `dist-first-frozen/`으로 동결했습니다. 전체 `node --test`(18:56:11 시작)·골든63·지정 회귀·DB54 3배치·PG/HTTP 회귀·Chromium 3종은 **전부 이 first 산출물**에서 실행했고, 변이 32건(19:23:57~19:28:26)은 그 뒤에만 실행했습니다. 원복 뒤 클린 재빌드(19:29:19 → 19:29:23) → `final` 매니페스트(19:29:28). 동결 사본 무결성 재확인(19:30:12): api 194/admin 104 `matchesFirstManifest: true`, 불일치 0 (`results/first-frozen-integrity.json`). |
| 3계층(경로+스탬프 정규화) | api dist 일부 파일(58파일)의 빌드 루트 절대경로 토큰(`/workspace/.tmp/d03_r14g/dart`)을 `<BUILD_ROOT>`로 치환 + 스탬프 2토큰 정규화(admin dist 경로 의존 0). `manifest-contract-check.json` **allPass true · errors []** |
| 소스 트리 지문 (1,504파일) | **`e79ab37103e80839cf4801f28c7f2242f99009c16358846024f8060a6309cf9c`** (`results/source-files-final.sha256`, first=final) |
| api dist 지문 (194파일) | 최초 raw `9bcffdd5cafad5181038980915e98db340eac98a0783fa8c863dd01bf3b6649b` · 클린 최종 raw **`6fc53ff6aa642ffd31dd9b72b20a05c35db1769a1ed3f330469fc1bae41b30cb`** — R13-G와 동일 194파일 |
| admin dist 지문 (104파일) | **`48f0ac02dd6f90942a48b5869b761fc8e473fa74d3a96ae052e4726be2c0b02a`** (first=final, R5-G~R13-G 값과 동일 — admin 소스 무변경·결정적 빌드) |
| **최종 누적 패치 (HEAD → 최종 R14 저장소)** | `d03-p2r14-g-final-integrated-20261231/cumulative-r14-from-head.patch` — **109파일** · 2,426,057 B · **`22a83d450d3a5e19be7547a7df6295eaf2c928935c5edb34d214d76f9b1520c9`** |
| R13-G 기준 델타 패치 (R13-G → 최종 R14 저장소) | `d03-p2r14-g-final-integrated-20261231/r14-delta-from-r13g.patch` — **2파일** · 69,445 B · **`b18c827f85c66936072ba25f2ec0418fe2c70cb199bdee06d3a8227aaef6df9c`** (= 입력 `r14a-from-r13g.patch`와 바이트 동일) |
| R14-A 단독 패치 (R13-G → R14-A) | `d03-p2r14-a-product-financial-20261231/r14a-from-r13g.patch` — 2파일(수정 1 + 신규 시험 1) · 69,445 B · `b18c827f…` |
| R14-B 단독 패치 (r13b-1 가드 → r14b-1 가드) | `d03-p2r14-b-guard-isolation-20261231/r14b-from-r13b.patch` — 1파일(`scripts/rollback_guard.mjs`, 저장소 밖) · 57,766 B · `d27bc463222c9a2296d7763d2e45ed1d8381853a914521fd5bc088e2adaee90e` |
| 입력 R13-G 누적 패치 (HEAD → R13-G) | `d03-p2r13-g-final-integrated-20261231/cumulative-r13-from-head.patch` — 108파일 · 2,371,864 B · `d8b291d0b16579f644b2f639e1b9dc01ebf9dbbc243e17d9728ba334ab56783d` (R13 게시물 `92e50ff4…`의 동결 입력, 무수정) |
| 입력 외부 감사 원문 v8.44 | `d03-v844-audit-reply-20261231.txt` — 3,001줄 · 124,731 B · `e9bb61902907def799a27d0aaeed7857a4438a873127a8f387d688d261e73abb` (무수정) |
| 운영 도구 (제품 패치 미포함) | `d03-p2r14-b-guard-isolation-20261231/scripts/rollback_guard.mjs` — toolVersion **`r14b-1`** · **180,261 B · 2,871줄(LF)** · **`c2a71b79586f808c3ea63bf205e9a00e7eb2abcbe276093155c611e760b4ca00`** (기준 `r13b-1`: 144,653 B · 2,382줄 · `49eeea792a2d0e5aa8f7b50038c3ab3ff5d845adf1ffdb9787cafcb4cb031185`) |
| R14-C 판정기 · 자체시험 · 빌더 | `gate_evaluator_r14.py` 150,730 B · `d91e167e85627e7231e81bcb9ba87e29fa18d0687f05b844d7b7ae14d3ba774c` · `gt_self_test_r14.py` 64,944 B · `27d6221d5559f527c6070ac45e7ba2226788bb624eed3e89aae0fb780cf0939e` · `make_final_gate_matrix_r14g.py`(입력 R14-C) 84,702 B · `c9fb496b5932d84633e3ae0d110da81b60e34e8f01db9f3c5311ecec32c46744` · `cmp_full_tests_r14g.py` 16,020 B · `158a94b196b948d6497f199cd7778173b7499ec2af685a2d95391e2ea19b5443` · `make_final_gate_matrix_r14g.py`(R14-G 적응본) 96,041 B · `48fb3ff39d83b7bc129abb541457abc531f437a3d8dce3489076284abaebdeb9` |
| **제품 기준선 (읽기 전용)** | `rhk103/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` · tree `95eee996c889d0c798efe51148efaf2d13bf49b8` — **이 게시 작업으로 변경 0** (`product_baseline`) |
| **격리 통합 후보 (R14-G)** | commit `f7c4c92e92a48bce237f3b727231ec130bafdea4` · tree `617ef63cf2da6d909499b2fbf69972ede0333996` · 추적 1,504 · HEAD 대비 109파일 · R13-G 대비 2파일 (`isolatedCandidate` — `results/patch-verification.json`·`FINAL-GATE-MATRIX.json`; **EXT-R6-02 분리 기록**) |
| 승인 상태 | **`approval_issued: false`** (기술 승인·제품 반영·릴리스 승인 없음) · **`operationalCutoverReady: false`** |

**지문 재계산 방법**: `results/final-single-fingerprint-final.manifest.sha256` 파일을 받아 `sha256sum` → `1c042d71…`이어야 합니다. 최초 선동결 매니페스트(`…-first.manifest.sha256`)와 스탬프 정규화 매니페스트(`…-normalized.manifest.sha256`)의 `sha256sum` → `d08e23e1…` (= 최초 raw). 경로+스탬프 정규화 매니페스트(`…-pathstamp-normalized.manifest.sha256`) → `fe1fd30f…`. 매니페스트는 소스(무접두) + `api-dist/` + `admin-dist/` 경로의 1,802줄(214,284 B)이며 `manifest-contract-check.json` **allPass true · errors []**입니다.

**패치 적용 확인(보고서 기록)**: `cumulative-r14-from-head.patch`는 제품 HEAD `2d06f523`의 깨끗한 `git archive`에서 `git apply --check` rc 0 → 적용 후 tree `617ef63c…` = 후보 tree(diff 0). `r14-delta-from-r13g.patch`는 깨끗한 R13-G(tree `56ebff83…`)에 같은 방식으로 적용 → tree `617ef63c…`(diff 0). `r14b-from-r13b.patch`는 기준 가드(`r13b-1` `49eeea79…`)에 적용해 `c2a71b79…` 바이트 동일. 통합 순서는 HEAD archive(1,440) → R13-G 누적 108(1,503) → R14-A 2(1,504) + 운영 가드 r14b-1(저장소 밖 1파일) + R14-C 스크립트 4(저장소 밖), 텍스트 충돌 0 · 수동 병합 0 · **3단위 파일 겹침 0**(R14-A 2 · R14-B guard 1(저장소 밖) · R14-C 스크립트 4(저장소 밖)). 최종 추적 **1,504파일**, HEAD 대비 변경 **109파일**(R13-G 108 + R14-A 신규 시험 1; 수정 1파일은 R13-G에서 이미 변경된 `artifacts/api-server/src/routes/admin/shared.ts`), DDL·SQL 마이그레이션 변경 **0**. 신규 1파일: `artifacts/api-server/test/d03-r14a-ownership-cover-exactness.test.mjs`.

---

## 2. 5폴더 구성과 핵심 결과 요약

| # | 폴더 | 트랙 | 파일 수 | 바이트 | SHA256SUMS | 판정 |
|---:|---|---|---:|---:|---|---|
| 1 | `d03-p2r14-a-product-financial-20261231` | **R14-A** — 최소 합계 공동 소유권 · 탐색 예산 정확성 · 전역 버킷 용량 (`EXT-R13-02`·`03`·`04`) | 116 | 2,198,540 | 115/115 OK (`ff39b791…`) | VERIFIED |
| 2 | `d03-p2r14-b-guard-isolation-20261231` | **R14-B** — 롤백 가드 `r14b-1` 복합 격리·변경 후 신원 재대조·상태 불변식·무변경 의미 분리·결과 전달 보장 (`EXT-R13-05`~`09`) | 203 | 8,739,754 | 202/202 OK (`8bbff642…`) | VERIFIED |
| 3 | `d03-p2r14-c-gate-assurance-20261231` | **R14-C** — 게이트 평가기·매트릭스 고정값 제거·메타 정합성 (`EXT-R13-01`·`10`·`11`·`12`·`M01`~`M06`) | 26 | 666,774 | 25/25 OK (`47c8bd2c…`) | EVIDENCE_CONDITIONS_MET |
| 4 | `d03-p2r14-g-final-integrated-20261231` | **R14-G** — 3단위 통합·EXT-R8-15 선동결 지문·전체 node 1,696·DB54·Chromium·변이 32/32·R14-C FULL 39/39·GT-01~60 60/60·CG-01~12 12/12·`FINAL-GATE-MATRIX.json`(3단위 분리 상태, 단일 `allPass` 키 없음) | 2,031 | 55,036,623 | 2,030/2,030 OK (`3bfe10b4…`) | COMPLETED |
| | **증거 4폴더 합계** | | **2,376** | **66,641,691** | **2,372항목** | |
| 5 | `d03-p2r14-audit-pack-20261231` (신규 감사 제어 폴더 3파일) | 감사 팩 | 3 | (자기 제외 2파일 체크섬) | 2/2 OK | — |
| | **총계 (단일 커밋)** | | **2,379** | | | |

폴더별 `SHA256SUMS.txt` 항목 수는 **115 / 202 / 25 / 2,030**(합 2,372, 자기 제외 비순환)이며 게시 전 `sha256sum -c` 전건 OK를 확인했습니다. 각 폴더의 자세한 내용은 첫 번째 진입 파일(`00-R14A-REPORT.md` / `00-R14B-REPORT.md` / `00-R14C-REPORT.md` / `00-R14G-INTEGRATED-REPORT.md`)에 있습니다.

**3단위 최종 상태**: **`R14-A VERIFIED · R14-B VERIFIED · R14-C EVIDENCE_CONDITIONS_MET`** (`FINAL-GATE-MATRIX.json` `unitStates`; 단일 `allPass` 키 부재 — 평가 조건 충족과 업무 안전성·기술 준비도·승인·운영 전환 준비는 분리, `technicalReadiness=businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR`, `approvalIssued=false`, `operationalCutoverReady=false`).

### R14-A — `d03-p2r14-a-product-financial-20261231/` (`00-R14A-REPORT.md`, `r14a-from-r13g.patch`, `results/*`, `logs/*`, `scripts/*`)

- 대응 지적: `v8.44` **`EXT-R13-02` (BLOCKER)** · **`EXT-R13-03` (BLOCKER)** · **`EXT-R13-04` (MAJOR)** — 제품 소스 수정 1파일(`artifacts/api-server/src/routes/admin/shared.ts`, `82da90bb…`) + 신규 시험 1파일. DDL 0.
- 교정 전 → 교정 후(실측, `results/pre-post-summary.json`): 교정 전 단위 **1/20**(F13-14만 통과) · HTTP `r14a_verify` default **0/4**(12 checks 전패) · budget3 **0/1** → 교정 후 단위 **R14-A 신규 20/20**(F13-01~18 + F13-10B·11B) · HTTP `r14a_verify` **default 4/4 (12/12 checks)** · **budget3 1/1 (4/4)** · `r13a_verify` **14/14 (26/26)** · `r12a_verify` **17/17 (37/37)** · `r11a_verify` **9/9 (19/19)** · `d10b_verify` **18/18 (41/41)** (최초·최종 클린 재빌드 뒤 모두 동일) · 골든63 **0/0** · 변이 **MUT-R14A-01~15 15/15 KILLED**(survived 0·원복 15/15 `82da90bb…` 일치·cleanRebuildRc 0) · tsc 4종 rc 0.
- **EXT-R13-02 (BLOCKER) — 쌍별 키 일치 ↔ 실제 공동 소유권 혼동**: `minimumEvidenceUnitCover()`가 쌍별 호환 그래프의 최소 클리크 피복 수(숫자)를 계산하던 구조를 폐기하고, 제약족(각 행의 후보 키 집합)에 대한 **분기한계 최소 히팅 집합 탐색**(`solveOwnershipUnitAssignment`) + **실행 가능한 배정 증거**(`feasibleMinProof`: `selectedUnitKeys`·`selectedUnitAmounts`·`assignmentByRow`·`unassignedRows`·`acceptedInterpretations`·`infeasibleInterpretations`·`searchSteps`·`searchBudget`·`exactnessProven`·`feasibilityVerified`·`searchComplete`)로 교체. **EXACT 는 실행 가능한 배정 증거가 있을 때만** 성립. 감사 반례(F13-01·FIN-H06: `{G1,G2}`·`{G2,G3}`·`{G1,G3}` 각 90억) 교정 전 **90억 EXACT · POSSIBLE_EXCESS · 75%** → 교정 후 **180억 EXACT · DEFINITE_EXCESS · 150%** + 배정 2단위(G1·G2 중 최적)·6행 배정·`unassignedRows []`·`searchSteps 5`. 기존 FIN-04c/04d 70/90/180억 계약 유지(F13-12·FIN-H10).
- **EXT-R13-03 (BLOCKER) — 내부 탐색 예산 소진 후 EXACT 승격**: 반환형을 `SOLVED | INFEASIBLE | EXHAUSTED` 유니온으로 승격하고 공유 단계 예산(`OwnershipCoverSearchBudget`, 기본 **400,000** — 기존 상수 유지)을 상위 열거(1개든 1,024개든)까지 전파. 예산 소진 시 `feasibleMinStatus=CONSERVATIVE_ONLY` · `possibleTotalMin=conservativeLowerBound`(보수 하한) · `feasibleMinRatioPercent=null` · `feasibleMinRatioKind=UNCONFIRMED_CONSERVATIVE_ONLY` · 사유 `SEARCH_BUDGET_EXCEEDED` / 코드 `OWNERSHIP_COVER_SEARCH_BUDGET_EXCEEDED` · 미확정 문구 전파. 격리 시험용 예산 seam 2경로(함수 인자 `ownershipCoverSearchBudget` · 환경변수 `DART_OWNERSHIP_COVER_SEARCH_BUDGET`, 잘못된 값은 기본 예산) — 예산을 낮추면 보수 강등뿐 **EXACT 로 승격하는 방향은 없다**(무상태, 재계산 시 회복). 교정 전 F13-10·10B·11·11B **EXACT** → 후 전부 `CONSERVATIVE_ONLY`(F13-10 `steps 4/budget 3`·`unassignedRows 6`); HTTP FIN-H09(budget3) **EXACT 90억** → **CONSERVATIVE_ONLY · 90억 하한 · 비율 null · `OWNERSHIP_COVER_SEARCH_BUDGET_EXCEEDED`**.
- **EXT-R13-04 (MAJOR) — 금액 버킷 간 소유권 용량 공동 검증 부재**: "하나의 소유 단위 키 = 한 금액"이라는 기존 업무 계약(§3.1 선행 확인: `jointUnitEvidence.explicitAmounts.length>1 → ownershipEvidenceStatus CONFLICT`, conflictUnits 는 금액 하나 선택)을 전역 배정 탐색으로 강제 — 다른 금액에 선택된 키는 그 버킷 후보에서 배제(`boundElsewhere`), 후보가 비면 그 해석 `INFEASIBLE`. 탐색 완료+해 없음 → 보수 강등 `INCONSISTENT_EVIDENCE` · 코드 `OWNERSHIP_UNIT_CAPACITY_CONFLICT` · 비율 null. 교정 전 F13-09/FIN-H07(70/90/110억·2키 → 270억 EXACT·135%) → 후 **CONSERVATIVE_ONLY · 270억 보수 하한 · 비율 null · `INCONSISTENT_EVIDENCE`**; 방어 반례 F13-08/FIN-H08(90/110억·2키) → **EXACT 200억 · 133.3% + 배정 증거 4행**(단위 2개가 서로 다른 키로 90억·110억). F13-07(실행 불가능 해석 제외→160억 EXACT), F13-13~16·F13-18 PASS.
- **변이 첫 시도 투명 고지**: 첫 시도에서 HTTP 변이 3건(MUT-R14A-13/14/15)이 하네스 파일명 불일치(`r14a_run.py` 부재)로 미실행(**12/15**) → `r13a_run.py`의 R14-G 적응본을 `r14a_run.py`로 두고 **15건 전부 재실행 15/15 KILLED**. 첫 로그 `logs/mut-r14a-attempt1.log` 보존.

### R14-B — `d03-p2r14-b-guard-isolation-20261231/` (`00-R14B-REPORT.md`, `r14b-from-r13b.patch`, `scripts/rollback_guard.mjs`(r14b-1), `scripts/rollback_guard_r13b-1-baseline.mjs`, `results/*`)

- 대응 지적: `v8.44` **`EXT-R13-05` (BLOCKER 위험)** · **`EXT-R13-06`~`09` (MAJOR)** — 저장소 밖 운영 도구 `scripts/rollback_guard.mjs` 1개 파일 전용(제품 코드 무변경).
- 결과(`r14b-1` `c2a71b79…`, 2,871줄·180,261 B): **최종 R14-G v3 통합 트리**에서 **RB-120~145 26/26** · **RB-107~119 13/13** · **RB-88~106 19/19** · **RB-74~87 14/14** · **RB-01~73 74/74** = **RB-01~145 146/146** · **IS TRUE CHECK 10/10**(`newAllMatch:true`·`oldAllMatch:false` — 레거시 `operation=NULL,restoreOf=7` 1건만 불일치) · 최종 클린 재빌드 뒤 146/146·10/10 재확인 · 변이 **요구 MUT-R14B-01~18 중 17종 17/17 KILLED**(survived `[]`, `restoredIdentical:true`=`c2a71b79…`) + **동등 변이 3종(EQ-01~03) 생존 공개** · `operationalCutoverReady=false`.
- **EXT-R13-05 (BLOCKER 위험) — 형상 손상 × 출처 불명확성 복합 경로**: 단일 배타 분류(`issueClass`)를 **형상 축·귀속 축 2축**으로 분리. 제품 분류기가 malformed/unsupported 로 판정한 행도 `independentShapeProvenance()` 로 원시 v3 출처(`originReceiptNo`·`originDisclosureId`·`originCorrectionId`)·RESTORE 계보를 씰 검증과 독립 재판정. **손상+출처 입증(proven)** 만 기존 호환 예외(`--allow-untrusted` + 대체 초안) 유지, **손상+출처 충돌(conflict)/미입증(unproven)** 은 같은 행에서 겹쳐도 **강제 격리**(`issueClass:"provenance"`·`fallbackDraft:null`·`fallbackDraftWithheld:true`·`exemptibleWithAllowUntrusted:false`·rc 3 `UNTRUSTED_PROVENANCE_QUARANTINED`). 미지원 버전(v4)·v2 미결박·링크/계보 오류를 fail-closed 기본 격리로 확장. **RB-120~127 8/8**(교정 전 전부 `rc 0 COMMITTED` 재현). RB-109 기대는 `R14B_EXPECT_TOOL_VERSION=r14b-1` 분기로 강화된 계약으로 갱신.
- **EXT-R13-06 (MAJOR) — 변경 후 트랜잭션 내부 물리 행 신원 재대조**: downgrade·restore 모두 **같은 트랜잭션** 재조회에서 `rowIdentityMatches`(id·접수번호·공시 ID) + 전체 행 신원 집합 지문(`identitySetFingerprint`) + 처리 행 수를 대조, 불일치 시 그 자리에서 전체 원복(`POST_UPDATE_IDENTITY_MISMATCH`/`POST_RESTORE_IDENTITY_MISMATCH`, rc 1 `ROLLED_BACK`·`dbChanged:0`·DB 원상 유지). **RB-128/129 2/2**(교정 전 `rc 5 COMMITTED_RECHECK_FAILED` 로 변조 커밋 재현).
- **EXT-R13-07 (MAJOR) — 상태 계약 의미 불변식**: `applyStateContract(payload, exitCode)` 를 **모든 출력의 단일 경계**로 강제 — COMMIT 불명확/확정/거부/NOT_STARTED 별 사실 불변식, `reconciliationRequired ≡ operatorInterventionRequired`(양방향), `rc 0 + 미해결 재대조` 금지, 위반 시 fail-closed 강하 + **rc 0 → 1**(`stateContractEnforcedExitCode`). **RB-130~132 3/3**(교정 전 모순 조합 rc 0 재현).
- **EXT-R13-08 (MAJOR) — 정상 무변경 DB 성공 의미 혼재**: 기존 호환 필드 유지 + **`writeRequired`**(쓰기 필요 여부)·**`commitConfirmed`**(COMMIT 확정 true/false/null=해당 없음·불명확) 파생·모순 검사. 조회·정상 무변경 = `false/null`(호환 `databaseOperationSucceeded:true` 유지), 변경 = `true/true`, COMMIT 불명확 = `true/null`, 서버 거부 = `true/false`, COMMIT 확정 후 증거 실패 = `true/true`+전체 성공 false. **RB-133 8분기**.
- **EXT-R13-09 (MAJOR) — 결과 JSON 전달 최종 보장·보조 경로 충돌**: `resultDelivery` 별 축(`runId` UUID 대응·채널별 시도/성공/오류·`delivered`·`durable`) · fallback **전용 경로 `O_CREAT|O_EXCL`**(기존 파일·이전 실행 결과 덮어쓰기 거부 `FALLBACK_EXISTS`) · 백업/완료 기록 경로 충돌 차단(`FALLBACK_PATH_CONFLICTS_BACKUP`/`…_COMMIT_RECORD`) · write→fsync(file)→fsync(dir)→재읽기 바이트 일치(실패 시 이번 호출이 만든 파일만 제거) · 출력 대기 **벽시계 마감**(`ROLLBACK_GUARD_RESULT_DELIVERY_TIMEOUT_MS`, 기본 30,000ms; 파이프 비차단 `_handle.setBlocking(false)`+EAGAIN 마감 재시도) · 전 채널 실패 시 **rc 7 `RESULT_DELIVERY_FAILED`**(원래 rc 0 → 7; rc 5·6 유지). **RB-134~145(OUT-01~10+runId) 12/12**(교정 전 덮어쓰기·rc 0 유지·무기한 블로킹 재현; post 읽지 않는 소비자 + 700ms 마감 → 883ms 종료·fallback durable). rc 계약: 0 정상 · 1 오류/확정 롤백 · 2 봉투 잔존 · 3 비신뢰 봉투 차단 · 4 신원/상태 불일치 · 5 COMMIT 불명확/재확인 실패 · 6 COMMIT 확정·전체 후처리 미입증 · **7 결과 JSON 전달 실패**.

### R14-C — `d03-p2r14-c-gate-assurance-20261231/` (`00-R14C-REPORT.md`, `scripts/gate_evaluator_r14.py`, `scripts/gt_self_test_r14.py`, `scripts/make_final_gate_matrix_r14g.py`, `scripts/cmp_full_tests_r14g.py`, `results/*`)

- 대응 지적: `v8.44` **`EXT-R13-01`·`10`·`11`·`12` (MAJOR)** · **`EXT-R13-M01`~`M06` (MINOR)**.
- 결과: `results/r14-full-evaluation.json` — **FULL 39/39 통과**(동결 R10-G 증거 루트, G01~G39) · `evaluationSucceeded=true` · `evaluationComplete=true` · `coverageComplete=true` · `evidenceConsistent=true` · `verifiedGateCount 27` · `passingGateCount 39` · `failedGates []` · `failedGatesContract.valid=true` · 상태 분포 `VERIFIED` 27 · `BASELINE_UNCHANGED` 2(G11,G12) · `CONTRACT_TRANSITION` 7(G13,G15,G16,G20,G22,G24,G39) · `KNOWN_LIMITATION_REPRODUCED` 1(G21) · `DISCLOSED` 2(G32,G33) · `overallState EVIDENCE_CONDITIONS_MET` · **`allPass` 키 없음**(11개 결과 파일 중첩 전수 0건, `results/allpass-absence-check.json`) · `approvalIssued=false` · `technicalReadiness=businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR`.
- **EXT-R13-10 (MAJOR) — 자기시험 지문·카운터 원래 자료형 엄격 검증**: `valid_digest`(`type(value) is str` + `^[0-9a-f]{64}$` — 64자리 JSON 숫자 int·float·bool·None·대문자 거부) · `valid_counter`(`type(value) is int and >= 0` — `True/False`·`0.0/16.0`·`"0"`·음수 거부) · `literal_pass_errors`(정확 int 0만). **신규 GT-54~60 7/7 DETECTED** · `behaviorAssurance` 불리언 **30개 전부 true**(기존 26 + `digestOriginalTypeStrict`·`counterOriginalTypeStrict`·`literalPassPatternStrict`·`evidencePathPrefixRootValidated`) · `literalPassPatternMatches 0` · **GT-01~60 60/60 DETECTED (76 subcase)** — GT-01~16 16/16(18) · GT-17~32 16/16(28) · GT-33~46 14/14(16) · GT-47~53 7/7(7) · GT-54~60 7/7(7) · 동결 원본 무수정(tree digest `bd5f115a…`, 1,676파일 전후 동일).
- **EXT-R13-11 (MAJOR) — DB54 실측값 고정 숫자 삽입 제거**: `make_final_gate_matrix_r14g.py` 가 `logs/db54-batch1..3.out` 원문을 생성 시점에 100% 동적 파싱·합산(행·배치 불변식 검증) → 관측 `files 51 · tests 372 · pass 319 · fail 52 · skipped 1 · dart-template 72/72 · 실패파일 11(99/47/52)`; 기대 계약(`EXPECTED_DB54`)은 검증 규칙으로만 별도 블록, 출력은 `observed`·`expectedContract`·`comparison`·`batchComparison` 분리(관측값 리터럴 0건). 로그 누락·손상 시 `EVIDENCE_INCOMPLETE`(fail-closed). **CG-01~04** 검출.
- **EXT-R13-12 (MAJOR) — 현재 후보 VERIFIED 전수 강제**: 표시 항목 전수를 `checksAllPass`에 포함하고 하나라도 어긋나면 `EVIDENCE_INCOMPLETE` 로 강하. **CG-01~12 12/12 DETECTED**(깨끗한 입력 `failClosed.rejected=false`, `baselineCleanAccepted=true`).
- **EXT-R13-01 (MAJOR) — node 비교 기준선 메타 동적 산출·비교 계약**: `cmp_full_tests_r14g.py`(기존 R12-G? → 이번 실행은 `--baseline-root` R13-G·`--candidate-root` R14-G) — `baselineId=R13-G`·`candidateId=R14-G`·`comparisonTarget=vs-r13g` 를 디렉터리명에서 파생, 기준선·후보 로그 8개 SHA-256 기록·대조, `failNameNew 0`·`failCauseNew 0` 분리, added 20(`F13-` 20건 전부, `addedClassification {FIN 0, PB 0, OTHER 20}` — F13 계열은 OTHER로 집계되고 매트릭스가 `addedNames` 전원 `F13-` 접두임을 별도 강제). R14-C 패키지 자체 비교는 `results/full-node-test-compare-vs-r12g.json`(R12-G 기준, `added 22 = FIN 12 · PB 10`).
- **EXT-R13-M01**: 신규 단위 22 = **FIN 12 + PB 10**(R13-G 보고서의 "FIN 13+PB 9" 표기 정정), HTTP 14 = **PB 9 + FIN 5**.
- **EXT-R13-M02**: DB54 배치 식별자 정규화(파일명 `db54-batch<N>.out` 기준, 서버 로그 3종·`finishedAt` 3종 distinct·단조 증가); R13-G 원본 로그 tag 중복은 투명 기록(`duplicateRawTags`)하고 병합 키로 미사용. R14-G 실행은 `--tag db54-batch1/2/3` 고유.
- **EXT-R13-M03**: `qualify_evidence_path_errors` — 절대경로·다른 루트 접두·빈 나머지 거부, 게이트 39건 `evidencePathErrors=[]`, `cleanControl.qualifiedEvidenceContract` G38 강제, GT-59, `evidencePathPrefixRootValidated=true`.
- **EXT-R13-M05**: `resourceAccounting.measurementCount=SINGLE_OBSERVATION`·`scope`·`oneGiBReference`·`limitInterpretation` 분리.
- **EXT-R13-M06**: `evidenceConfirmation` — `matrixGeneratedAt`·`candidateBoundaryCheckedAt`·`candidateCleanupCompletedAt`·`candidateResourceAccountingMeasuredAt` 분리, `matrixGeneratedAfterCandidateCleanup=true`.
- **EXT-R13-M04**: identity 정상 대조군 금액 변경은 제품 시험/Chromium 하네스 자산 사안으로 **미해소 인계**(§4).
- 이동 경로 재현: 패키지·R10-G 루트를 `/workspace/tmp_r14c/relocated/`로 복사해 FULL 재실행 → 요약·게이트 diff 0(`generatedAt` 제외), 루트 digest 동일 (`results/r14-reproduction-compare.json`).

### R14-G — `d03-p2r14-g-final-integrated-20261231/` (`00-R14G-INTEGRATED-REPORT.md`, `FINAL-GATE-MATRIX.json`, `cumulative-r14-from-head.patch`, `r14-delta-from-r13g.patch`, `results/*`, `logs/*`, `scripts/*`)

- 통합: 제품 HEAD `2d06f523` 깨끗한 `git archive`(1,440파일) → R13-G 누적 108(1,503) → R14-A 2(1,504) + 운영 가드 r14b-1(저장소 밖 1파일) + R14-C 스크립트 4(저장소 밖). 전 단계 `git apply --check` rc 0, **텍스트 충돌 0 · 수동 병합 0 · 3단위 겹침 0**, HEAD 대비 변경 **109파일**, 추적 **1,504파일**, DDL 0. 격리 후보 commit `f7c4c92e…` · tree `617ef63c…`.
- 결합 지문 4값 + 경로 정규화: raw 최초(선동결 18:56:01) `d08e23e1…` / raw 클린 최종(19:29:28) `1c042d71…` / 스탬프 정규화 `d08e23e1…`(= 최초 raw) / 경로+스탬프 정규화 `fe1fd30f…` · 1,802줄 · 214,284 B · `manifest-contract-check allPass true` · 동결 사본 무결(api 194/admin 104) · `fingerprint-timeline.jsonl` first 18:56:01 · final 19:29:28.
- 정적·빌드: 루트 `tsc --build`·루트/api/admin `tsc --noEmit` 전부 rc 0(0B) · api build **194파일**(최초 클린 18:55:46, 원복 뒤 19:29:19, commit `f7c4c92`) · admin build **104파일**(`48f0ac02…` = R13-G admin과 동일).
- 전체 `node --test` (4분할 **228파일**): **1,696 tests · 1,610 PASS · 75 FAIL · 11 SKIP** (그룹 326: 306/20/0 · 651: 609/33/9 · 389: 376/11/2 · 330: 319/11/0). R13-G(227파일 1,676/1,590/75/11) 대비 **추가 20건**(R14-A 신규 시험 F13 20건 전부 PASS) · **신규 실패 0건** · 해소 0 · 누락 0. **`--test-force-exit` 미사용**, registry ok=true(228=228).
- **골든63**: R13-G 대비 `changedDocs 0 · changedFields 0`.
- 지정 회귀(단위 29종): **R14-A 신규 20/20** · R13-A 신규 22/22 · ZK 19/19 · ZJ 9/9 · OW 10/10 · HB 7/7 · 매핑 20/20 · ZI 10/10 · R10-B 단위 10/10 · ZH 18/18 · ZG 15/15 · ZF 18/18 · ZE 18/18 · ZC 18/18 · R5-A 30/30 · ZB/FB 22/22 · ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · parser 17/17 · dart-golden 1/1(14단언 diff 0) · parse-golden 3/4(기존 불일치 88) · r5c 7/11·r6c 11/14·r7c 3/8·r8c 7/11(기존 의도적 v3 전환 16건 그대로).
- 실 PG18.7(`127.0.0.1:55476`) **DB54 51파일**(3배치 20/23/8 · `--tag db54-batch1/2/3` 고유, `tagMismatch []`·`duplicateRawTags []`): **372 tests · 319 PASS · 52 FAIL · 1 SKIP** · **`dart-template 72/72`** · timedOut 0 · `57014` 0 · `deadlock` 0 · 실패 이름 **52/52 R13-G와 동일**(신규 0·해소 0) · 날짜정규화·strict 서명 **51/52** 동일 + 1건은 기존 실패(`세력지도 대량 응답은 근거 전문을 생략하고 선택 시 전체 근거를 복원한다`, `admin-power-map-api.test.mjs`)의 **비결정적 단언 상세 차이**로 단독 재실행에서 baseline 상세 재현(`results/db54-signature-transient-confirmation.json`, `isolatedRerunMatchesBaseline true`) · 배치별 서버 로그 3종 보존 · 타이머 unref **70줄**(setTimeout 42 · setInterval 28) · **`D-045(security-chokepoints)` 첫 시도 `6/6 PASS`(재시도 없음)**.
- R14-A/B 표적 최종 재확인(클린 재빌드 뒤): `r14a-fs` 4/4(12/12) · `r14a-budget3-fs` 1/1(4/4) · `r13a-fs` 14/14(26/26) · `r12a-fs` 17/17(37/37) · `r11a-fs` 9/9(19/19) · `d10b-fs` 18/18(41/41) · `rb-r14b-fs` 26/26 · `rb-r13b-fs` 13/13 · `rb-r12b-fs` 19/19 · `rb-r11b-fs` 14/14 · `r7c-fs` 17/17 · `r8c-fs` 18/18 · `r9c-fs` 21/21 · `r10c-fs` 18/18 = **RB-01~145 146/146** · IS TRUE CHECK 10/10.
- Chromium 관리자 종단: **R6-B 15/15** · **이력 25/25** · **identity 20/20** · console error 0 · 대표 `d03-r14g-admin-final.png` (`3fe76dd2…`, = `results/r6b-browser/d03-r6b-admin-02-consistent-saved.png`; identity 하네스는 R11-G 금액 조정 사본 — §4).
- 신규 변이 **32/32 KILLED**: R14-A **15/15**(survived 0·원복 15/15·`shared.ts` `82da90bb…`·cleanRebuildRc 0; 첫 시도 12/15 로그 보존) + R14-B **17/17**(survived `[]`·`restoredIdentical:true`=`c2a71b79…`; 동등 변이 3종 생존 공개). 전건 원복.
- R14-C FULL(동결 R10-G 루트, G01~G39): **39/39 통과** · `evaluationSucceeded=true` · `evidenceConsistent=true` · `evaluationComplete=true` · `coverageComplete=true` · **`allPass` 키 없음** · `approvalIssued=false` · `technicalReadiness=businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR` · `failedGatesContract.valid=true` · **`GT-01~60 60/60 DETECTED(76 subcase)`** R14-G 패키지에서 재실행·G38 SHA 결박·VERIFIED. 기준선/후보 분리: `evaluatedBaseline`=`R10-G-FROZEN-EVIDENCE-20261230`(tree digest `bd5f115a…`, 1,676파일, `evidenceCommit 6214bcf5…` = 동결 계약 `patch.candidateCommit`) / `currentCandidateEvaluation.status=NOT_ASSESSED_BY_BASELINE_EVALUATOR`(`evidenceRootId` 상수 `R13-CURRENT-CANDIDATE`, `evidenceCommit null`) / `currentR14CandidateVerification`(R14-G 별도 통합 검증 실측, `verificationState VERIFIED`·`evidenceRootId R14-CURRENT-CANDIDATE`·`evaluated true`·`approvalIssued false`·`operationalCutoverReady false`) / `evidencePathContract.namespacesDistinct=true`.
- **`FINAL-GATE-MATRIX.json`** (`67fec57b…`, 99,957 B; = `results/final-gate-matrix-r14g.json`): 3단위 분리 상태 **`R14-A VERIFIED · R14-B VERIFIED · R14-C EVIDENCE_CONDITIONS_MET`** + `currentR14CandidateVerification` + `evaluatedBaseline`/`currentCandidateEvaluation` 분리 + 게이트 평가 G01~G39 · `allPass` 키 부재(중첩 포함) · `approvalIssued=false` · `operationalCutoverReady=false` · `evidenceConfirmation.matrixGeneratedAfterCandidateCleanup=true`(매트릭스 19:43:53 > cleanup 19:42:28) · `failClosed.errors []` · `evidenceInputs` 73건.
- 경계·정리: `/workspace/dart` HEAD·tree·status 무변경 · 입력 14종 sha 일치 · 동결 28폴더 **12,929줄** `sha256sum -c` FAILED 0 · PG 종료 · **55476 FREE** · `postmaster.pid` 없음 · `/workspace/.tmp/d03_r14g` 삭제 완료 · 정리 전 자원 1,180,230,382 B(1.10 GiB)·48,906파일(1회 실측, 연속 표본 아님).

---

## 3. v8.44 지적(`EXT-R13-01`~`15` · `EXT-R13-M01`~`M06`) 해소 매핑

| ID | 심각도 | 지적 요약 | 교정 (실측 증거) | 상태 |
|---|---|---|---|---|
| **EXT-R13-02** | BLOCKER | 후보 소유권의 쌍별 겹침(호환 그래프)을 전체 공동 귀속으로 인정 → 90억 EXACT 오산 | R14-A — 제약족 **최소 히팅 집합 탐색**(`solveOwnershipUnitAssignment`) + 실행 가능한 **배정 증거**(`feasibleMinProof.assignmentByRow`·`selectedUnitKeys`·`selectedUnitAmounts`), EXACT 는 배정 증거 있을 때만. 반례 F13-01/FIN-H06 **90억→180억 EXACT·DEFINITE_EXCESS·150%**·6행 배정·`searchSteps 5`; FIN-H08(방어) 200억 EXACT·4행 배정. **R14-A 신규 20/20** · `r14a_verify` 4/4(12/12) · MUT-R14A-01·10·13 KILLED (`routes/admin/shared.ts`) | **RESOLVED_PASS** |
| **EXT-R13-03** | BLOCKER | 내부 400,000단계 탐색 소진 후 `EXACT` 유지 가능 | R14-A — 결과 유니온 `SOLVED\|INFEASIBLE\|EXHAUSTED`, 공유 단계 예산 상위 전파, 소진 시 `CONSERVATIVE_ONLY`·보수 하한·비율 null·`UNCONFIRMED_CONSERVATIVE_ONLY`·`SEARCH_BUDGET_EXCEEDED`/`OWNERSHIP_COVER_SEARCH_BUDGET_EXCEEDED`. **F13-10·10B·11·11B·17** · HTTP **FIN-H09(budget3)** · env seam `DART_OWNERSHIP_COVER_SEARCH_BUDGET`(잘못된 값 무시). MUT-R14A-02·03·07·08·12·14 KILLED | **RESOLVED_PASS** |
| **EXT-R13-04** | MAJOR | 서로 다른 금액 버킷 간 소유권 용량 공동 검증 부재 | R14-A — 전역 배정 탐색(키=금액 하나, 타 금액 선택 키 배제 `boundElsewhere`), 상충 해석 `INFEASIBLE`→`CONSERVATIVE_ONLY`·`INCONSISTENT_EVIDENCE`·`OWNERSHIP_UNIT_CAPACITY_CONFLICT`·비율 null. F13-09/FIN-H07 3버킷·2키 → CONSERVATIVE_ONLY(270억 보수 하한)·F13-08/FIN-H08 2버킷·2키 → EXACT 200억 + 배정 증거. MUT-R14A-04·05·15 KILLED | **RESOLVED_PASS** |
| **EXT-R13-05** | BLOCKER 위험 | 동일 행 형상 손상·출처 불명확성 복합 분류 | R14-B `r14b-1` — 2축 분리 + `independentShapeProvenance`(씰과 독립으로 원시 v3 출처·RESTORE 계보 재판정), 손상+conflict/unproven 강제 격리(`provenance`, `fallbackDraft:null`, `--allow-untrusted` 무효, rc 3 `UNTRUSTED_PROVENANCE_QUARANTINED`), 손상+proven 만 기존 호환. **RB-120~127 8/8**(pre 8/8 결함 재현)·MUT-R14B-01~05 KILLED (`rollback_guard.mjs` `c2a71b79…`) | **RESOLVED_PASS** |
| **EXT-R13-06** | MAJOR | 가드의 변경 후 트랜잭션 내부 물리 신원 재대조 부족 | R14-B — downgrade·restore 트랜잭션 내부 재조회에서 `rowIdentityMatches`·`identitySetFingerprint`·처리 행 수 대조, 불일치 시 같은 트랜잭션 전체 원복(`POST_UPDATE/RESTORE_IDENTITY_MISMATCH`, rc 1 `ROLLED_BACK`, `dbChanged 0`). **RB-128/129 2/2**(pre `rc 5 COMMITTED_RECHECK_FAILED` 재현)·MUT-R14B-06·07 KILLED·EQ-01·02 생존 공개 | **RESOLVED_PASS** |
| **EXT-R13-07** | MAJOR | 상태 계약이 정상 분기에서만 일치, 불변식 미강제 | R14-B — `applyStateContract(payload, exitCode)` 모든 출력의 단일 경계, COMMIT 상태별 사실 불변식·`reconciliationRequired ≡ operatorInterventionRequired`·rc 0+미해결 재대조 금지, 위반 시 fail-closed + rc 0→1. **RB-130~132 3/3**·MUT-R14B-09~12 KILLED | **RESOLVED_PASS** |
| **EXT-R13-08** | MAJOR | 정상 무변경 작업에서 DB 성공 필드 의미 혼재 | R14-B — `writeRequired`·`commitConfirmed` 새 축 파생·모순 검사, 기존 `databaseOperationSucceeded` 호환 유지. **RB-133 8분기**(pre 필드 부재)·MUT-R14B-13 KILLED | **RESOLVED_PASS** |
| **EXT-R13-09** | MAJOR | 결과 JSON 전달 최종 보장·보조 경로 충돌 | R14-B — `resultDelivery` 축·`runId` 대응, fallback `O_EXCL` 신규 생성·경로 충돌 차단·fsync+재읽기·벽시계 마감(기본 30s)·전 채널 실패 시 **rc 7**(원래 rc 0→7). **RB-134~145 12/12**(pre 덮어쓰기·rc 0 유지·무기한 블로킹 재현)·MUT-R14B-14~18 KILLED | **RESOLVED_PASS** |
| **EXT-R13-10** | MAJOR | 자기시험 지문·카운터 원래 자료형 엄격 검증 잔여 | R14-C `gate_evaluator_r14.py` — `valid_digest`·`valid_counter`·`literal_pass_errors`(정확 int 0만), **GT-54~60 7/7**·`behaviorAssurance` 30 true·`literalPassPatternMatches 0`·GT-01~60 60/60 DETECTED(76 subcase)·FULL 39/39 | **RESOLVED_PASS** |
| **EXT-R13-11** | MAJOR | 현재 후보 DB54 실측값 고정 숫자 대체 | R14-C/G `make_final_gate_matrix_r14g.py` — DB54 3배치 로그 100% 동적 합산, `observed`·`expectedContract`·`comparison` 분리(관측값 리터럴 0), 로그 누락 시 `EVIDENCE_INCOMPLETE`. **CG-01~04 4/4 DETECTED**·`db54Aggregate.observed` 실측 일치 | **RESOLVED_PASS** |
| **EXT-R13-12** | MAJOR | 현재 후보 VERIFIED 판정 조건 불완전 | R14-C/G — 표시 항목 전수 `checksAllPass` 강제, 위반 시 `EVIDENCE_INCOMPLETE`. **CG-01~12 12/12 DETECTED**·`baselineCleanAccepted true`·`failClosed.rejected false` | **RESOLVED_PASS** |
| **EXT-R13-01** | MAJOR | node 비교 기준선 메타데이터 R11 오기 | R14-C `cmp_full_tests_r14g.py` — 디렉터리명 파생 `baselineId R13-G`·`candidateId R14-G`·`vs-r13g`, 로그 8개 SHA-256 대조, `failNameNew 0`·`failCauseNew 0`, added 20(F13 전부) / R14-C 자체 비교(R12-G 기준) added 22 = FIN 12·PB 10 | **RESOLVED_PASS** |
| **EXT-R13-13** | MAJOR | 기존 변이 122건 재실행·127건 영향도 원장 미갱신 | 신규 32건만 전수(15+17) — 기존 122건 미실행 유지 | **NOT_REMEDIATED_DISCLOSED** |
| **EXT-R13-14** | MAJOR | 전역 timer unref 하네스 범위 미제한 | 유지(허용목록 미구현), DB54 3배치 범위 unref 70줄 실측 기록 | **NOT_REMEDIATED_DISCLOSED** |
| **EXT-R13-15** | MAJOR | 전체 독립 무결성·제품 재구성 미완료 | 생산자 체크섬·raw 전수 검증 확대, 외부 독립 재구성 미완료 유지 | **NOT_REMEDIATED_DISCLOSED** |
| **EXT-R13-M01** | MINOR | FIN/PB 분류 수량 불일치 | R14-C — FIN 12 + PB 10(단위 22), HTTP 14 = PB 9 + FIN 5, 동적 분류 강제 | **RESOLVED_PASS** |
| **EXT-R13-M02** | MINOR | DB54 배치 식별자 중복 | R14-C 정규화(파일명 기준·서버로그/시각 상호 대조·원본 중복 투명 기록), R14-G `--tag db54-batch1/2/3` 고유 | **RESOLVED_PASS** |
| **EXT-R13-M03** | MINOR | 접두 경로 실제 루트 일치 추가 검사 | R14-C `qualify_evidence_path_errors`·G38 `qualifiedEvidenceContract`·**GT-59**·`evidencePathPrefixRootValidated true` | **RESOLVED_PASS** |
| **EXT-R13-M04** | MINOR | identity 정상 대조군 금액 변경 | R13-A 제품 시험/Chromium 하네스 자산 사안 — 제품·시험 무수정 경계 준수, **미해소 인계**(교정 완료로 주장하지 않음) | **NOT_REMEDIATED_DISCLOSED** |
| **EXT-R13-M05** | MINOR | 자원 1회 관측 및 전체 상한 해석 | R14-C — `SINGLE_OBSERVATION`·`scope`·`oneGiBReference`·`deltaVsOneGiB`·`limitInterpretation` 분리 | **RESOLVED_PASS** |
| **EXT-R13-M06** | MINOR | 매트릭스 생성 이후 정리 결과 생성 | R14-C/G — `evidenceConfirmation` 시각 분리·`matrixGeneratedAfterCandidateCleanup true`(19:43:53 > 19:42:28) | **RESOLVED_PASS** |

**v8.44 이전부터 이월된 항목(공개 유지)**: `EXT-R12-09`·`EXT-R12-10`·`EXT-R12-M01`·`EXT-R12-M02`·`EXT-R12-M05` — 별도 대응 없음(미교정 공개 유지).

---

## 4. 투명 고지 (필수 공개)

감사가 과대평가되지 않도록, **하지 않은 것과 제한된 것을 먼저** 적습니다.

1. **EXT-R13-13 / EXT-R13-14 / EXT-R13-15 (기존 미해소 유지)** — 기존 변이 재실행 필요 **122건** 미실행, 기존 127건 영향도 매트릭스 미갱신(이번 라운드는 신규 **32건**(R14-A 15 + R14-B 17)만 전수 실행). 전역 타이머 unref 하네스 유지(호출 위치 허용목록·예상 외 경고 미구현; DB54 3배치 범위 **70줄** 실측, 로그 전체 72줄 중 2줄은 배치3 이후 단독 재실행 몫으로 집계 밖). 전체 독립 무결성·제품 독립 재구성은 외부 감사 몫으로 남아 있으며 이 패키지는 생산자 측 `SHA256SUMS`·raw 전수 검증까지만 수행했습니다(`results/disclosures.json`: `existingMutationsRequiredRerun 122`, `existingMutationsRerun 0`, `impactMatrixUpdated false`, `newMutationsExecuted 32`).
2. **EXT-R13-M04 미해소 인계** — Chromium identity 하네스는 R11-G에서 시나리오 ③ 금액을 조달금액 2,000,000,000 이내(**1,000,000,000/50%**)로 조정한 사본(`r5g_admin_identity_browser_r11g.mjs`)을 그대로 사용(제품 무수정). 30억/100% 음성 입력의 별도 회귀 자산 보존은 R13-A 후속 트랙 사안으로 **미해소 인계** — 이번 라운드에서 해소했다고 주장하지 않습니다.
3. **DB54 파워맵 1건 비결정적 상세 차이 재현 확인** — 실패 이름 집합은 **52/52 R13-G와 동일**(신규 0·해소 0), 날짜정규화·strict 서명은 **51/52** 동일. 다른 1건은 기존 실패 `세력지도 대량 응답은 근거 전문을 생략하고 선택 시 전체 근거를 복원한다`(`admin-power-map-api.test.mjs`)의 단언 상세 차이(배치 실행 `assert.ok(edge)` vs baseline `'100' vs '501'`)이며, 같은 R14-G 트리에서 같은 파일을 단독 재실행하면 baseline 상세가 그대로 재현됩니다(`results/db54-signature-transient-confirmation.json`, `isolatedRerunMatchesBaseline true`). power-map 라우트는 R14-A 변경 함수를 호출하지 않으며, 매트릭스 계약은 이 확인 파일이 있을 때만 이 1건 차이를 허용합니다.
4. **R14-B 동등 변이 3종 생존 공개** — `MUT-R14B-EQ-01`(downgrade 행별 신원 대조만 제거)·`EQ-02`(신원 집합 지문 비교만 제거)는 같은 변조를 다른 겹이 계속 검출해 결함이 재현되지 않았고(이중 방어), `EQ-03`(처리 행 수 검사 제거)은 UPDATE 루프가 `rowCount!==1` 이면 즉시 예외로 전체 원복하므로 `updated≠대상 수` 상태에 구조적으로 도달할 수 없습니다. 요구 변이 **17종은 17/17 KILLED**, 3종의 생존은 시험 공백이 아니라 중복·도달 불가 방어의 증거로 그대로 보고합니다.
5. **R14-B `r14b-1` 별도 운영 도구 — 패치 미포함 · `operationalCutoverReady: false` · rc 7 계약** — `scripts/rollback_guard.mjs`는 제품 저장소(`rhk103/dart`) 추적 파일이 **아닌 저장소 밖 운영 도구**입니다. 따라서 `r14-delta-from-r13g.patch`(2파일)·`cumulative-r14-from-head.patch`(109파일)에 포함되지 않으며, 산출물 `d03-p2r14-b-guard-isolation-20261231/scripts/rollback_guard.mjs`(`r14b-1`, `c2a71b79…`, 180,261 B·2,871줄)와 입력 `r14b-from-r13b.patch`(기준 `r13b-1` `49eeea79…`에 적용)로 대표합니다. **`operationalCutoverReady`는 항상 false** 이며 **rc 7**은 "결과 JSON 이 어느 채널로도 도달하지 못했다"(원래 rc 0 → 7)는 뜻이고 rc 6 은 `COMMITTED`(DB 변경 확정)이되 운영 증거 미완성 — 재실행 금지·재대조 계약입니다.
6. **R14-A 변이 첫 시도 → 재실행 로그 보존** — 첫 시도에서 HTTP 변이 3건(MUT-R14A-13/14/15)이 하네스 파일명 불일치(`r14a_run.py` 부재)로 미실행(**12/15**)되어, `r13a_run.py`의 R14-G 적응본을 `r14a_run.py`로 두고 15건 전부 재실행해 **15/15 KILLED**를 확인했습니다. 첫 로그 `logs/mut-r14a-attempt1.log`를 보존합니다.
7. **`currentCandidateEvaluation.evidenceRootId` 상수** — 판정기 내부 `currentCandidateEvaluation.evidenceRootId`(및 평가기 출력의 `currentR13CandidateVerification` 플레이스홀더)는 판정기 입력 원본 무수정 경계에 따라 `R13-CURRENT-CANDIDATE` 상수를 그대로 씁니다(상태 `NOT_ASSESSED_BY_BASELINE_EVALUATOR`, `evidenceCommit null`, `evaluated false`). R14-G 매트릭스는 별도로 `currentR14CandidateVerification`(evidenceRootId `R14-CURRENT-CANDIDATE`)을 분리 기재합니다.
8. **`allPass` 0건** — `FINAL-GATE-MATRIX.json`·`results/r14g-full-evaluation.json`·`results/cg-selftest-r14g.json` 등 어디에도 `allPass` 키가 없습니다(중첩 포함 전수 0건, `results/allpass-absence-check.json`·빌더 assert 보장). 3단위 상태(`R14-A VERIFIED`·`R14-B VERIFIED`·`R14-C EVIDENCE_CONDITIONS_MET`)와 평가 축(`evaluationSucceeded`·`evidenceConsistent`)을 분리하고 `technicalReadiness`·`businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR`, `approvalIssued=false`, `operationalCutoverReady=false`입니다.
9. **회신 형식** — 기존처럼 **상세한 기술 감사 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성**해 주시고, **맨 마지막에 기계 검증용 요약 JSON 블록 하나(`approval_issued: false`)를 붙여** 주세요.

### 4.1 그 밖의 한계·승계·변경 공개

- **기준선 분리(EXT-R11-06·EXT-R12-M03·EXT-R13-M03)** — R14-C FULL 39/39는 동결 **R10-G 증거 기준선**에 대한 평가기 회귀(`evaluatedBaseline=R10-G-FROZEN-EVIDENCE-20261230`, tree digest `bd5f115a…`, 1,676파일, `evaluationSubject=EVALUATOR_REGRESSION_ON_FROZEN_BASELINE_EVIDENCE`)이며 현재 R14 후보를 평가하지 않습니다(`currentCandidateEvaluation.status=NOT_ASSESSED_BY_BASELINE_EVALUATOR`, `evidenceCommit=null`). R14 후보 검증 실측은 `currentR14CandidateVerification`·`unitStates`에 분리 기재했습니다. `evidenceCommit=6214bcf5…`는 동결 게이트 계약의 `patch.candidateCommit`(R10-G 기준선이 증명하는 커밋)이며 현재 R14 후보 커밋이 아닙니다. 39게이트 계약·고정 입력 목록은 R10-G 동결 시점 기준입니다.
- **R14-C 자체시험 재실행** — GT-01~60을 R14-G 패키지에서 동결 R10-G 루트에 재실행해 산출물을 새로 만들었고(원본 R14-C 패키지 산출물과 `generatedAt`만 다름), G38이 SHA 결박으로 검증하도록 FULL 평가를 재실행했습니다(39/39, G38 VERIFIED). 동결 R10-G 루트는 무수정(digest `bd5f115a…` 전후 동일).
- **EXT-R8-15 선동결 지문** — 최초 클린 빌드 직후 **18:56:01** 첫 명령으로 `first` 매니페스트 4종(1,802줄, 결합 `d08e23e1…`)을 선동결, 18:56:07 `dist-first-frozen/` 읽기전용 사본 고정. 비변이 시험 전부가 이 first 산출물에서 실행됐고, 변이 32건은 그 뒤(19:23:57~19:28:26)에만 실행. 원복 뒤 클린 재빌드(19:29:19 → 19:29:23) → `final`(19:29:28, `1c042d71…`). 스탬프 정규화 194/194 = first raw `d08e23e1…`. 동결 사본 무결성 재확인(19:30:12) 불일치 0.
- **R14-A 범위·한계** — `routes/admin/shared.ts` 수정 + 신규 시험 `d03-r14a-ownership-cover-exactness.test.mjs` 1파일(DDL 0). `CONSERVATIVE_ONLY` 경로(예산 소진·해석 상충·조합 >1,024)는 보수 하한값을 반환하고 실현 최소를 미확정으로 표시합니다(비율 null·미확정 문구). `possibleTotalMin` 은 보수 하한(`conservativeLowerBound`)으로 유지되나 실현 가능한 최소의 확정값이 아닙니다. 환경변수 `DART_OWNERSHIP_COVER_SEARCH_BUDGET` 는 기본 400,000을 바꾸지 않는 선택 seam이며 값을 낮추면 보수 강등뿐 EXACT 로 승격되지 않습니다. `CONSERVATIVE_ONLY` 의 `acceptedInterpretations` 는 중단 시점 부분 집계(EXACT 판정 미사용). 관리자 UI 소스는 `feasibleMin*` 를 직접 소비하지 않으며(전수 grep 0건) 미확정 문구 전파는 HTTP 응답(경고·오류 문구)으로 실측했습니다(브라우저 화면 실측 미수행). `financialConsistency` 확인 표지 신원 계산 필드는 바꾸지 않았습니다(EXACT→CONSERVATIVE_ONLY 강등 시에만 신원 변화 — 기존 계약).
- **R14-B v3 신뢰 판정 방식** — 제품 모듈 `classifyCorrectionHistoryRowForRollback`은 봉투 형상·봉인만 해독해 `direct`를 반환하므로, 가드가 `decodeCorrectionHistoryRecord` + 귀속 기준을 내부에서 재확인해 `block_untrusted`/provenance 로 fail-closed 처리합니다(제품 모듈 구조는 그대로). v2 봉투·레거시(비봉투) 기존 동작은 변경하지 않았습니다. RB-109 기대는 `R14B_EXPECT_TOOL_VERSION=r14b-1` 분기로 강화(미지원 봉투 버전은 출처 미입증 → 강제 격리), RB-119 는 버전 문자열을 환경값으로 일반화. 그 밖의 RB-01~108·110~118 assertion 은 수정하지 않았습니다. fallback 파일 내용은 "stderr 전달 성공"을 전제로 `delivered:true` 를 적으므로(stderr 까지 실패한 경우 실측 진실은 stderr 마커) fallback 파일은 증거 보존용이며 1차 판정 근거는 마커·rc 입니다. 시험 전용 주입 토큰(`ROLLBACK_GUARD_TEST_FAULT=state-contract-corrupt:*`·`result-fallback-enospc`)과 DB BEFORE UPDATE 트리거·`pg` mock 은 시험 전용이며 제품 코드·패치에 포함되지 않습니다.
- **DB54·전체 node** — 실패 이름 52/52 R13-G와 동일(신규 0·해소 0), 서명 51/52 + transient 확인 1건(§4-3). `D-045(security-chokepoints)` 첫 시도 6/6 PASS(재시도 없음). 전체 node 신규 실패 0, R14-A 신규 20건 추가 전부 PASS(그룹 경계 이동으로 기존 실패 1건 `document-source` 가 group1→group2 이동, 총계·이름 집합 불변). `--test-force-exit` 미사용.
- **운영 반영 없음** — 제품 저장소·GitHub 게시(R14-G 단계까지)·CI/배포·운영 DB·실 텔레그램·AI 호출 무접촉, `IAAS` 무접촉(`iaasTouched:false`). 모든 Node/HTTP 시험 비루프백 egress guard 차단(차단 외 연결 0), Chromium 비루프백 abort.
- **R14-G 매트릭스 빌더 적응** — `scripts/make_final_gate_matrix_r14g.py`(R14-G 패키지, 96,041 B, `48fb3ff3…`)는 R14-C 입력 빌더(`c9fb496b…`, 원본 무수정)를 R14-G 증거 계약(단위 R14-A/B/C, 입력 목록, 기대값, CG 변조, `--candidate-root`)에 맞춰 적응한 R14-G 패키지 자체 스크립트입니다(표준 라이브러리만 사용, 외부 실행 없음).
- **R14-G 자원·정리** — 정리 전 1,180,230,382 B(1.10 GiB)·48,906파일(1회 실측, 연속 표본 아님) · 실행마다 `pg_ctl -m fast stop` rc 0 · 55476 FREE · `postmaster.pid` 없음 · 임시 루트 `/workspace/.tmp/d03_r14g` 삭제 완료(`results/cleanup.json`).

---

## 5. 감사 요청 사항 (v8.45)

아래 관점에서 독립 검토 의견을 부탁드립니다. (권고·지적·질문 전부 환영)

1. **무결성**: §1의 해시가 실제 파일과 일치하는지, `SHA256SUMS.txt` 비순환 검증(115/202/25/2,030 + 감사 팩 2/2)이 통과하는지, 최종 단일 지문 raw 최초 `d08e23e1…`·raw 클린 최종 `1c042d71…`·스탬프 정규화 `d08e23e1…`·경로+스탬프 `fe1fd30f…`를 매니페스트에서 재계산해 일치하는지, 1,802줄 매니페스트 계약(`manifest-contract-check.json`)이 재현되는지, `first-frozen-integrity.json`의 동결 사본 주장이 타당한지.
2. **게이트 주장 대비 증거**: `FINAL-GATE-MATRIX.json`의 G01~G39 각 수치(109파일·추적 1,504·api dist 194·admin dist 104·전체 228파일 1,696건 1,610P/75F/11S·신규 실패 0·추가 20·골든63 0/0·DB54 319P/52F/1S·dart-template 72/72·날짜정규화 51/52·strict 51/52·unref 70줄·D-045 첫 시도 6/6·R14-A 신규 20/20·r14a_verify default 4/4(12/12)·budget3 1/1(4/4)·RB-120~145 26/26·RB-01~145 146/146·IS TRUE CHECK 10/10·변이 32/32 KILLED·GT-01~60 60/60 DETECTED(76 subcase)·CG-01~12 12/12·`allPass` 키 부재)가 같은 폴더 `results/`·`logs/` 증거 파일과 대응하는지, 과장·누락이 없는지.
3. **v8.44 BLOCKER 2건(`EXT-R13-02`·`03`)과 MAJOR `EXT-R13-04` 의 교정이 실제로 닫혔는지**: 최소 히팅 집합+배정 증거(`assignmentByRow`·`exactnessProven`), 예산 소진의 보수 강등·비율 null·미확정 문구 전파, 전역 버킷 용량 상충의 `CONSERVATIVE_ONLY` 강등과 방어 반례(FIN-H08)의 EXACT+배정 증거, F13-01~18·FIN-H06~H10·MUT-R14A 15/15.
4. **R14-B·R14-C 각 트랙의 교정이 v8.44 지적(`EXT-R13-05`~`12`·`M01`~`M03`·`M05`·`M06`)을 실제로 닫는지.** 특히 형상·귀속 2축 분리와 강제 격리(RB-120~127), 트랜잭션 내부 신원 재대조(RB-128/129), 상태 불변식과 rc 0 누출 차단(RB-130~132), `writeRequired`/`commitConfirmed` 축(RB-133), `resultDelivery` 축·O_EXCL·경로 충돌·마감시간·rc 7(RB-134~145), 지문·카운터 원래 타입(GT-54~60), DB54 동적 합산·CG-01~12, 기준선 메타 동적 산출(`cmp_full_tests_r14g.py`), 경로 접두 루트 검사(GT-59)가 타당한지, §4의 투명 고지와 §4.1이 정직하고 타당한지, 누락된 잔여 결함·위험이 있는지.
5. **미교정·미반영 공개 항목(`EXT-R13-13`·`14`·`15`·`M04`, §3 하단·§4)** 의 분류와 잔여 위험 평가, 후속 우선순위 제안.
6. **통합 패치(109파일)의 적용 결과·최종 지문이 재현 가능한지**, 운영 반영 전 추가로 필요한 검증이 무엇인지.

**보고서 형식 (요청)**: 기존처럼 **상세한 기술 감사 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성**해 주시고, **맨 마지막에 기계 검증용 요약 JSON 블록 하나(`approval_issued: false`)를 붙여** 주세요.

예시(마지막 블록):

```json
{
  "case_id": "D03-P2R14-FINAL-AUDIT-001",
  "audit_round": "v8.45",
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
- **이 감사 팩** (`d03-p2r14-audit-pack-20261231/`):
  - `00-CASE-MANIFEST.json`
  - `01-AUDIT-REQUEST.md` (이 문서)
  - `SHA256SUMS.txt` (위 2파일 비순환 체크섬)
- **증거 4폴더**: `d03-p2r14-a-product-financial-20261231/` · `d03-p2r14-b-guard-isolation-20261231/` · `d03-p2r14-c-gate-assurance-20261231/` · `d03-p2r14-g-final-integrated-20261231/`
- 커밋 고정 예: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/d03-p2r14-audit-pack-20261231/00-CASE-MANIFEST.json`
- `d03-p2r14-audit-pack-20261231/00-CASE-MANIFEST.json`의 `folders[].entry_files[].raw`에는 모든 핵심 진입 파일의 커밋 고정 raw 링크(`<COMMIT_SHA>` 자리표시자)가 들어 있습니다. `tree` 링크가 아니라 raw 링크를 사용해 주세요.

`<COMMIT_SHA>`에는 `hk` 전달 메시지의 40-hex 커밋 SHA를 사용해 주세요(증거 4폴더 + 감사 팩이 모두 같은 커밋). 커밋은 자기 자신의 SHA를 담을 수 없으므로 이 문서와 매니페스트에는 자리표시자만 있습니다.

---

## 8. 체크섬

- `SHA256SUMS.txt`는 `00-CASE-MANIFEST.json`과 `01-AUDIT-REQUEST.md` 2파일을 나열하며 자기 자신은 제외합니다.
- 검증: `cd d03-p2r14-audit-pack-20261231 && sha256sum -c SHA256SUMS.txt` → **2/2 OK**
- 각 증거 폴더도 같은 방식으로 검증합니다 (`cd <folder> && sha256sum -c SHA256SUMS.txt`; **115 / 202 / 25 / 2,030** 항목).
- 감사 팩 3파일: `00-CASE-MANIFEST.json` · `01-AUDIT-REQUEST.md` · `SHA256SUMS.txt`.
