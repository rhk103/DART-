# D-03 P2-R13 최종 감사 요청서 — 외부 독립 기술감사 v8.44

- **case_id**: `D03-P2R13-FINAL-AUDIT-001`
- **선행 케이스**: `parent_case: D03-P2R12-FINAL-AUDIT-001` · `parent_d03_commit: de42a9cb1968565fcc9ddce3344abf0ff867f9d7` (v8.43 감사 대상 패키지)
- **이 커밋의 git 부모**: `ff4d78260fed0c6e1dadcfec81c8f6629e4a0c62` — `rhk103/DART-` 현 `main` HEAD(`feat(iaas): publish C1 design remediation R1 Pilot-021 (iaas-c1-remediation-r1-pilot-021/, 26 files) for Astra Round 2 review`). 직전 D-03 게시 커밋 `de42a9cb…` 이후 이 커밋 전까지 IAAS 전용 커밋 1건(Pilot-021 `ff4d7826…`, 26파일)이 main에 추가돼 있으며, 이번 단일 커밋의 **2,593파일은 전부 `d03-p2r13-*` 경로**입니다(IAAS 항목 0).
- **작성**: 2026-12-31 (Asia/Seoul) — `generated_at_utc`·`generated_at_kst` 실측 시각은 `00-CASE-MANIFEST.json`에 있습니다(실제 시스템 시계 자동 기록).
- **감사 라운드**: **`v8.44`** (`audit_round_version: v8.44`)
- **상태**: **`approval_issued: false`** — 이 문서는 외부 독립 기술감사 `v8.44`에 대한 **감사 의견 요청서**이며, 어떤 승인서·합격 판정도 아닙니다.
- **격리**: `d03_only: true` · `iaas_mixed: false` — 이 감사 팩과 증거 4폴더는 **`D-03` 전용**이며 `IAAS` 자료·코드·폴더와 완전히 분리돼 있습니다(같은 커밋에 IAAS 항목 0).
- **저장소**: `rhk103/DART-` (공개) · **이 감사 팩 경로**: `d03-p2r13-audit-pack-20261231/`
- **단일 커밋**: 이 감사 팩 3파일과 증거 4폴더(합 **2,590파일**)가 **같은 단일 커밋**에 추가됩니다(총 **2,593파일**). 커밋 40-hex SHA는 `hk` 전달 메시지에 있으며, 아래 모든 경로(`<COMMIT_SHA>` 치환)에 사용합니다.
- **대응 감사 의견**: `d03-v843-audit-reply-20261231.txt` — 3,258줄 · 131,498 B · sha256 `d418ab1f17f1fcc690c11d03510471d088824c27f0a49c0f3461c87ae346a090` (무수정 입력, `parent_d03_commit` `de42a9cb…` 고정, 감사 기준 시각 2026-12-31 07:50:20 KST, `approval_issued: false`).

---

## 0. 자기완결 안내 — 이 요청서만으로 감사를 시작하는 방법

1. **커밋 고정 raw URL 템플릿**: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/{path}`
   - 예: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/d03-p2r13-audit-pack-20261231/00-CASE-MANIFEST.json`
   - `main` 최신은 쓰지 말고 반드시 hk 전달 메시지의 `<COMMIT_SHA>`로 고정해 주세요.
2. **기계 판독 매니페스트**: `d03-p2r13-audit-pack-20261231/00-CASE-MANIFEST.json` — 4폴더 핵심 진입 파일의 경로·바이트·SHA-256·raw 경로, 폴더별 파일 수·총 바이트, 최종 단일 지문(4값), 기준선·격리 후보 식별자, v8.43 지적 해소 매핑, 승인 상태, 투명 고지, 생성 시각(UTC·KST).
3. **무결성 확인**: 각 폴더의 `SHA256SUMS.txt`(자기 자신 제외 비순환)로 폴더 전 파일을 검증합니다.
   - `cd <folder> && sha256sum -c SHA256SUMS.txt` (항목 수 **138 / 949 / 14 / 1,485**)
4. **감사 팩 자체 체크섬**: `d03-p2r13-audit-pack-20261231/SHA256SUMS.txt` — `00-CASE-MANIFEST.json`·`01-AUDIT-REQUEST.md` 2파일 수록, `SHA256SUMS.txt` 자신은 제외(비순환), `sha256sum -c` **2/2 OK**.

---

## 1. 최종 단일 지문과 기준선

| 항목 | 값 |
|---|---|
| **최종 단일 지문 (raw, 최초 선동결 빌드)** | **`7091ccd4b805872603215db78f2dc0e448732fe643afa348ddfa20a0b385d3ff`** |
| **최종 단일 지문 (raw, 클린 최종 재빌드)** | **`44d3a1207e9451d11252c41bb01317bf304c55b80b67d65513256991a4a023a8`** |
| **최종 단일 지문 (스탬프 정규화)** | **`7091ccd4b805872603215db78f2dc0e448732fe643afa348ddfa20a0b385d3ff`** — = 최초 raw와 일치(194/194) |
| **최종 단일 지문 (경로+스탬프 정규화)** | **`0f23949343578b0cc1f38930c9162c67a623b2d1e794dbd64eaaba7bf4f3c34f`** (경로 의존 api 58 · admin 0) |
| 지문 정의 | `results/final-single-fingerprint-{first,final,normalized,pathstamp-normalized}.manifest.sha256` 파일의 SHA-256. 각 매니페스트는 소스 트리 추적파일 1,503 + api dist 194 + admin dist 104 = **1,801줄**(214,148 B)의 정렬된 `sha256  path` 목록 |
| raw ↔ 스탬프 정규화 차이 | raw 최초 `7091ccd4…` ↔ raw 클린 최종 `44d3a120…`의 차이는 **api dist 3파일**(`app.mjs`·`index.mjs`·`routes/health.mjs`)의 빌드 스탬프 2토큰(`version=YYYYMMDD-HHMM`, `buildTime=ISO8601+09:00`)뿐 → 스탬프 정규화 후 **194/194 일치**, 결합 정규화 = 최초 raw. 최초 빌드 스탬프 `version=20261231-0837 commit=ae8cac8 buildTime=2026-12-31T08:37:13+09:00` · 클린 최종 `version=20261231-0905 commit=ae8cac8 buildTime=2026-12-31T09:05:14+09:00` |
| **first/final 정의 · EXT-R8-15 이행** | 최초 클린 빌드(08:37:14 api / 08:37:23 admin) 직후 **08:37:28** 첫 명령으로 `first` 매니페스트 4종(소스 1,503 · api dist 194 · admin dist 104 = 1,801줄, 결합 `7091ccd4…`)을 **선동결**하고 08:37:34 api/admin dist를 **읽기전용 사본** `dist-first-frozen/`으로 동결했습니다. 전체 `node --test`(08:37:37 시작)·골든63·지정 회귀·DB54 3배치·PG/HTTP 회귀·Chromium 3종은 **전부 이 first 산출물**에서 실행했고, 변이 32건(09:01:46~09:05:07)은 그 뒤에만 실행했습니다. 원복 뒤 클린 재빌드 2회(09:05:11 → 09:05:14) → `final` 매니페스트(09:05:24). 동결 사본 무결성 재확인(09:06:09): api 194/admin 104 `matchesFirstManifest: true`, 불일치 0 (`results/first-frozen-integrity.json`). |
| 3계층(경로+스탬프 정규화) | api dist 일부 파일(58파일)의 빌드 루트 절대경로 토큰(`/workspace/.tmp/d03_r13g/dart`)을 `<BUILD_ROOT>`로 치환 + 스탬프 2토큰 정규화(admin dist 경로 의존 0). `manifest-contract-check.json` **allPass true · errors []** |
| 소스 트리 지문 (1,503파일) | **`433593b9381dec01ed5919c4fe71c9fe2ac60ff79d17bb5467935d5801a2cea1`** (`results/source-files-final.sha256`, first=final) |
| api dist 지문 (194파일) | 최초 raw `11645a7c3e6d2bbe421b647a8c3f26842474140dac966b54ff83df08ca103d85` · 클린 최종 raw **`9dd7f0fe5e3ca8769881b75d385304b07cb7db0eb14e5c1dc4dc9dd478ef8f49`** — R12-G와 동일 194파일 |
| admin dist 지문 (104파일) | **`48f0ac02dd6f90942a48b5869b761fc8e473fa74d3a96ae052e4726be2c0b02a`** (first=final, R5-G~R12-G 값과 동일 — admin 소스 무변경·결정적 빌드) |
| **최종 누적 패치 (HEAD → 최종 R13-A 저장소)** | `d03-p2r13-g-final-integrated-20261231/cumulative-r13-from-head.patch` — **108파일** · 2,371,864 B · **`d8b291d0b16579f644b2f639e1b9dc01ebf9dbbc243e17d9728ba334ab56783d`** |
| R12-G 기준 델타 패치 (R12-G → 최종 R13-A 저장소) | `d03-p2r13-g-final-integrated-20261231/r13-delta-from-r12g.patch` — **3파일** · 54,606 B · **`7955fc39f3e55ed2e5aac7c5b727fb65937562609549c60967fc776c07373602`** (= 입력 `r13a-from-r12g.patch`와 바이트 동일) |
| R13-A 단독 패치 (R12-G → R13-A) | `d03-p2r13-a-product-financial-20261231/r13a-from-r12g.patch` — 3파일(수정 2 + 신규 시험 1) · 54,606 B · `7955fc39…` |
| R13-B 단독 패치 (r12b-1 가드 → r13b-1 가드) | `d03-p2r13-b-guard-blockers-20261231/r13b-from-r12b.patch` — 1파일(`scripts/rollback_guard.mjs`, 저장소 밖) · 36,896 B · `5024e0b876a31fc887a6aa8441534512eb0d83436ff7aa5a051a6b1dedc433a0` |
| 입력 R12-G 누적 패치 (HEAD → R12-G) | `d03-p2r12-g-final-integrated-20261231/cumulative-r12-from-head.patch` — 107파일 · 2,340,665 B · `29c75c033a26a59ca244650b34db14c7b99eec42b0663e3627bfb08e34d98d02` (R12 게시물 `de42a9cb…`의 동결 입력, 무수정) |
| 입력 외부 감사 원문 v8.43 | `d03-v843-audit-reply-20261231.txt` — 131,498 B · `d418ab1f17f1fcc690c11d03510471d088824c27f0a49c0f3461c87ae346a090` (무수정) |
| 운영 도구 (제품 패치 미포함) | `d03-p2r13-b-guard-blockers-20261231/scripts/rollback_guard.mjs` — toolVersion **`r13b-1`** · **144,653 B · 2,382줄(LF)** · **`49eeea792a2d0e5aa8f7b50038c3ab3ff5d845adf1ffdb9787cafcb4cb031185`** (기준 `r12b-1`: 125,605 B · 2,125줄 · `be0c70f35abe55d985c4fc94c400b29b3a7acebae7b2fdaec4aeab34a45ced78`) |
| R13-C 판정기 · 자체시험 | `scripts/gate_evaluator_r13.py` 143,739 B · `6db27f5765802c7adac551f73733e42ee3df274d87181ef335d587276884bd73` · `scripts/gt_self_test_r13.py` 57,810 B · `6a72bb2b0a5a0c8dd2e3e9820fd6f2f246b0a699a612f9ada61352c3c6a8e958` |
| **제품 기준선 (읽기 전용)** | `rhk103/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` · tree `95eee996c889d0c798efe51148efaf2d13bf49b8` — **이 게시 작업으로 변경 0** (`product_baseline`) |
| **격리 통합 후보 (R13-G)** | commit `ae8cac8f78579fe957e6f7ac8a781ff16e34d138` · tree `56ebff8332fdf44d8ba112a1b6ccda9d5e851abd` · 추적 1,503 · HEAD 대비 108파일 · R12-G 대비 3파일 (`isolatedCandidate` — `results/patch-verification.json`·`FINAL-GATE-MATRIX.json`; **EXT-R6-02 분리 기록**) |
| 승인 상태 | **`approval_issued: false`** (기술 승인·제품 반영·릴리스 승인 없음) · `operationalCutoverReady: false` |

**지문 재계산 방법**: `results/final-single-fingerprint-final.manifest.sha256` 파일을 받아 `sha256sum` → `44d3a120…`이어야 합니다. 최초 선동결 매니페스트(`…-first.manifest.sha256`)와 스탬프 정규화 매니페스트(`…-normalized.manifest.sha256`)의 `sha256sum` → `7091ccd4…` (= 최초 raw). 경로+스탬프 정규화 매니페스트(`…-pathstamp-normalized.manifest.sha256`) → `0f239493…`. 매니페스트는 소스(무접두) + `api-dist/` + `admin-dist/` 경로의 1,801줄(214,148 B)이며 `manifest-contract-check.json` **allPass true · errors []**입니다.

**패치 적용 확인(보고서 기록)**: `cumulative-r13-from-head.patch`는 제품 HEAD `2d06f523`의 깨끗한 `git archive`에서 `git apply --check` rc 0 → 적용 후 tree `56ebff83…` = 후보 tree(diff 0). `r13-delta-from-r12g.patch`는 깨끗한 R12-G(tree `caaea2b1…`)에 같은 방식으로 적용 → tree `56ebff83…`(diff 0). `r13b-from-r12b.patch`는 기준 가드(`r12b-1` `be0c70f3…`)에 적용해 `49eeea79…` 바이트 동일. 통합 순서는 HEAD archive(1,440) → R12-G 누적 107(1,502) → R13-A 3(1,503) + 운영 가드 r13b-1(저장소 밖) + R13-C 판정기 2(저장소 밖), 텍스트 충돌 0 · 수동 병합 0 · **R13 3트랙 파일 집합 교집합 0**(R13-A 3 · R13-B guard 1(저장소 밖) · R13-C 스크립트 2(저장소 밖)). 최종 추적 **1,503파일**, HEAD 대비 변경 **108파일**(R12-G 107 + R13-A 신규 시험 1; 수정 2파일은 R12-G에서 이미 변경된 파일과 동일 집합), DDL·SQL 마이그레이션 변경 **0**. 신규 1파일: `artifacts/api-server/test/d03-r13a-physical-origin-feasible-min.test.mjs`.

---

## 2. 4폴더 구성과 핵심 결과 요약

| # | 폴더 | 트랙 | 파일 수 | 바이트 | SHA256SUMS | 판정 |
|---:|---|---|---:|---:|---|---|
| 1 | `d03-p2r13-a-product-financial-20261231` | **R13-A** — 물리 출처 3자 대조 · 실현 가능한 최소 합계 반례 (`EXT-R12-03`·`07`) | 139 | 2,870,865 | 138/138 OK (`742bbc14…`) | VERIFIED |
| 2 | `d03-p2r13-b-guard-blockers-20261231` | **R13-B** — 가드 BLOCKER 2건·상태 계약 교정 `r13b-1` (`EXT-R12-01`·`02`·`04`·`05`·`06`·`M04`) | 950 | 7,452,962 | 949/949 OK (`0f2292bb…`) | VERIFIED |
| 3 | `d03-p2r13-c-gate-assurance-20261231` | **R13-C** — 자기시험 형식검사·기준선 경로 바인딩 (`EXT-R12-08`·`M03`) | 15 | 403,251 | 14/14 OK (`3928bee9…`) | EVIDENCE_CONDITIONS_MET |
| 4 | `d03-p2r13-g-final-integrated-20261231` | **R13-G** — 3단위 통합·EXT-R8-15 선동결 지문·전체 node 1,676·DB54·Chromium·변이 32/32·R13-C FULL 39/39·GT-01~53 53/53·`FINAL-GATE-MATRIX.json`(3단위 분리 상태, 단일 `allPass` 키 없음) | 1,486 | 24,823,223 | 1,485/1,485 OK (`dedf3184…`) | COMPLETED |
| | **증거 4폴더 합계** | | **2,590** | **35,550,301** | **2,586항목** | |

폴더별 `SHA256SUMS.txt` 항목 수는 **138 / 949 / 14 / 1,485**(합 2,586, 자기 제외 비순환)이며 게시 전 `sha256sum -c` 전건 OK를 확인했습니다. 각 폴더의 자세한 내용은 첫 번째 진입 파일(`00-R13A-REPORT.md` / `00-R13B-REPORT.md` / `00-R13C-REPORT.md` / `00-R13G-INTEGRATED-REPORT.md`)에 있습니다.

**3단위 최종 상태**: **`R13-A VERIFIED · R13-B VERIFIED · R13-C EVIDENCE_CONDITIONS_MET`** (`FINAL-GATE-MATRIX.json` `unitStates`; 단일 `allPass` 키 부재 — 평가 조건 충족과 업무 안전성·기술 준비도·승인·운영 전환 준비는 분리, `technicalReadiness=businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR`, `approvalIssued=false`, `operationalCutoverReady=false`).

### R13-A — `d03-p2r13-a-product-financial-20261231/` (`00-R13A-REPORT.md`, `r13a-from-r12g.patch`, `results/*`, `logs/*`, `scripts/*`)

- 대응 지적: `v8.43` **`EXT-R12-03` (MAJOR)** · **`EXT-R12-07` (MAJOR 위험)** — 제품 소스 수정 2파일 + 신규 시험 1파일. DDL 0.
- 교정 전 → 교정 후(실측, `results/verification-summary.json`): 교정 전 단위 **10/22(12 실패: FIN-04a~d · PB-U02~U06B · PB-U08 · PB-U09)** · 교정 전 HTTP `r13a_verify` **3/14(11 실패: PB-X01~X07 · FIN-H01~H03)** → 교정 후 단위 **R13-A 신규 22/22**(FIN 13 · PB 9) · HTTP `r13a_verify` **14/14(26/26 checks)** · **R12-A ZK 19/19** · 기존 HTTP `r12a_verify` **17/17(37/37)** · `r11a_verify` **9/9(19/19)** · `d10b_verify` **18/18(41/41)** (최초·최종 클린 재빌드 뒤 모두 동일) · 골든63 **0/0** · 변이 **MUT-R13A-01~16 16/16 KILLED**(SURVIVED 0·ANCHOR_FAIL 0·BUILD_FAIL 0·원복 16/16·cleanRebuildRc 0) · tsc 4종 rc 0.
- **EXT-R12-03 (MAJOR)**: `bindInsertedCorrectionHistoryRowId()`의 UPDATE `RETURNING`·재읽기가 `{id, correctedExtracted}`만 읽어 봉투 내부 출처와 입력값만 대조하던 문제 — 이제 `receiptNo`·`disclosureId`를 함께 읽어 **서버 결정 원천 = 실제 DB 행 물리 출처 컬럼 = 봉투 내부 출처** 3자 대조. 불일치·누락(null/undefined/타입 불일치) 시 `CORRECTION_HISTORY_BINDING_UNVERIFIED` 예외 → **트랜잭션 전체 원복, 500**(EDIT·RESTORE·power-map 3경로 공통). HTTP `PB-X01~X07`(물리 receipt_no/disclosure_id 변조 7건 → 500 원복) · `PB-X08` 정상 3자 일치 200.
- **EXT-R12-07 (MAJOR 위험)**: 실현 가능한 최소 합계(`feasibleMin`)가 금액 일치만으로 미확인 버킷을 선택 단위에 중복 귀속하던 문제 — 상류 소유권 판정에 **`possibleUnitKeys`**(강한 그룹 `group:*`·셀 `cell:*`)를 보존해 **선택/확정 단위가 지명한 행만 중복 가능**으로 계산하고, 지명되지 않은 단위와의 동일 금액 중복 귀속 차단, 근거가 다른 미확인 행끼리는 키 집합이 겹칠 때만 한 단위로 묶음(최소 클리크 피복). 반례 FIN-04a/b/c/d `possibleTotalMin` 90억 → **160억/180억/180억/160억**, 기존 70/90/180억 계약(근거 없음·약한 이름 그룹) 유지(FIN-04e·FIN-05·FIN-H04). `conservativeLowerBound`(수학 하한)·기존 공개 필드/문구 계약 불변.

### R13-B — `d03-p2r13-b-guard-blockers-20261231/` (`00-R13B-REPORT.md`, `r13b-from-r12b.patch`, `scripts/rollback_guard.mjs`(r13b-1), `scripts/rollback_guard_r12b-1-baseline.mjs`, `results/*`)

- 대응 지적: `v8.43` **`EXT-R12-01` (BLOCKER)** · **`EXT-R12-02` (BLOCKER 위험)** · `EXT-R12-04`·`05`·`06` (MAJOR) · `EXT-R12-M04` (MINOR) — 저장소 밖 운영 도구 `scripts/rollback_guard.mjs` 1개 파일 전용(제품 코드 무변경).
- 결과(`r13b-1` `49eeea79…`): **최종 R13-G v3 통합 트리**에서 **RB-107~119 13/13** · **RB-88~106 19/19** · **RB-74~87 14/14** · **RB-01~73 74/74**(17+18+21+18) = **RB-01~106 107/107** · **IS TRUE CHECK 10/10**(`newAllMatch:true`·`oldAllMatch:false` — 레거시 `operation=NULL,restoreOf=7` 1건만 불일치) · 최종 클린 재빌드 뒤 13/13·107/107·10/10 재확인 · 변이 **MUT-R13B-01~16 16/16 KILLED**(survived `[]`, `restoredIdentical:true`=`49eeea79…`) · `operationalCutoverReady=false`.
- **EXT-R12-01 (BLOCKER)**: `validateRollbackModule` 시작 계약 검사 추가 — `classifyCorrectionHistoryRowForRollback`·`summarizeCorrectionHistoryRollback`·`decodeCorrectionHistoryRecord` 중 하나라도 없거나 함수가 아니면 **DB 연결·읽기·쓰기 전에 `ENV_CONTRACT_MISSING`(rc 1)·`moduleContract.missingExports/nonFunctionExports` 보고·DB 무변경**으로 fail-closed 중단. `rollbackTrustIssue`의 `typeof decodeCorrectionHistoryRecord !== "function" → null`(검사 생략) 분기를 `ENV_CONTRACT_MISSING` 차단으로 교체(다층 방어). 해독 중 예외는 `ENVELOPE_DECODE_FAILED`(강제 격리) (RB-107~109).
- **EXT-R12-02 (BLOCKER 위험)**: `classifyRowForRollback`이 `issueClass: "provenance"` 를 부여하고 **`fallbackDraft: null`(대체 초안 미보존)·`fallbackDraftWithheld:true`·`exemptibleWithAllowUntrusted:false`** 로 차단. provenance 가 하나라도 있으면 **`--allow-untrusted` 와 무관하게 rc 3 `UNTRUSTED_PROVENANCE_QUARANTINED`·DB 무변경·백업 미생성**. `--allow-untrusted` 는 형상 손상 봉투(`issueClass:"shape"`, 대체 초안 보유)에만 남음(RB-110~113).
- **EXT-R12-04 (MAJOR)**: downgrade·restore 공통 **`databaseOperationSucceeded`(서버가 DB COMMIT 확정)=true** · `externalRecheckVerified`(restore 응답에도 추가) · `operationSucceeded`/`restoreSucceeded`=전체 성공 조건(재확인+운영 증거 완성)으로 의미 통일. downgrade rc 6 완료 기록 실패에서 `operationSucceeded` false, restore 재확인 실패에서 `databaseOperationSucceeded` true, restore COMMIT 서버 거부 분기에 `databaseOperationSucceeded:false` 명시 (RB-114, 6경로 교차대조).
- **EXT-R12-05 (MAJOR)**: `applyStateContract` 단일 경계에서 **`databaseReconciliationRequired`·`evidenceRepairRequired`·`operatorInterventionRequired`(=OR)·`reconciliationRequired`(=operatorInterventionRequired)** 를 파생. downgrade rc 6(완료 기록 미완성)이 이전 `reconciliationRequired:false` 였던 분기 — 이제 rc 6·rc 5·COMMIT 후 예외에서 항상 `true`, 정상 rc 0 에서 모두 `false` (RB-115).
- **EXT-R12-06 (MAJOR)**: `out()` 이 `process.stdout.write`+즉시 `process.exit` 대신 **fd 1 에 `writeSync` 로 전체 바이트 기록 완료(부분 쓰기·EAGAIN 재시도)한 뒤에만 종료**. 쓰기 실패(EPIPE·ENOSPC) 시 같은 JSON 을 stderr 와 `ROLLBACK_GUARD_RESULT_FALLBACK` 파일에 보존하고 마커 기록. 모듈 import·pg 로드·계약·DB 연결·실행 중 예외 모두 **10개 상태 키를 갖춘 JSON(rc 1, DB 무변경·NOT_STARTED)** 으로 보고. 상태 필드는 `Boolean()` 강제 변환 대신 정확한 타입 검사(3값 true/false/null·boolean), 위반 시 fail-closed 강하 + `stateContractValid:false`·`stateContractViolations` 기록 (RB-116~118).
- **EXT-R12-M04 (MINOR)**: 상단 사용 설명 갱신 — rc 6 = **DB COMMIT 확정 · 전체 후처리 성공 미입증(외부 재확인 성공 후 완료 기록 미완성, 또는 COMMIT 확정 직후 예상 외 처리 예외) — 자동 재실행 금지 · 구버전 기동 불허 · 별도 상태 대조 필요(`reconciliationRequired=true`)**. 과거 문구 제거, `TOOL_VERSION = "r13b-1"` (RB-119).

### R13-C — `d03-p2r13-c-gate-assurance-20261231/` (`00-R13C-REPORT.md`, `scripts/gate_evaluator_r13.py`, `scripts/gt_self_test_r13.py`, `results/*`)

- 대응 지적: `v8.43` **`EXT-R12-08` (MAJOR)** · **`EXT-R12-M03` (MINOR)**.
- 결과: `results/r13-full-evaluation.json` — **FULL 39/39 통과** · `evaluationSucceeded=true` · `evaluationComplete=true` · `coverageComplete=true` · `evidenceConsistent=true` · `requiredGateCount 39` · `evaluatedGateCount 39` · `verifiedGateCount 27` · `passingGateCount 39` · `failedGates []` · `failedGatesContract.valid=true` · 상태 분포 `VERIFIED` 27 · `BASELINE_UNCHANGED` 2(G11,G12) · `CONTRACT_TRANSITION` 7(G13,G15,G16,G20,G22,G24,G39) · `KNOWN_LIMITATION_REPRODUCED` 1(G21) · `DISCLOSED` 2(G32,G33) · `overallState EVIDENCE_CONDITIONS_MET` · **`allPass` 키 없음** · `approvalIssued=false` · `technicalReadiness=businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR`.
- **EXT-R12-08 (MAJOR)**: `validate_failed_gates_list()`(JSON 배열·정확 str·`^G\d{2}$`·등록 ID·중복 금지, dict/스칼라/비문자열/빈 문자열/미등록/중복 거부) · `validate_subcase_contract()`(**`type(index) is int` 정확 정수만** — `True`·`1.0`·`"1"`·비객체 항목 거부, 집합 `1..N` 정확 일치, 순서는 자유) · `selftest_subcase_errors()` 강화. 평가기 자체 `failedGates` 출력도 같은 형식 계약으로 검사(`failedGatesContract`), 위반 시 `evidenceConsistent=false` fail-closed. 신규 자체시험 **GT-47~53 7/7 DETECTED**(감사 GT-N01~N07 대응: bool·float·str 인덱스, 비객체 항목, `observedFailedGates` dict·중복 ID·미등록 ID) + GT-N08(subcase 순서만 변경) 긍정 대조군 수락.
- **EXT-R12-M03 (MINOR)**: 기준선/후보 상대경로 기계판독 구분 — 최상위 **`evidencePathContract`**(`schema: d03-r13c-evidence-path-binding-v1`, `namespacesDistinct: true`) · **`evaluatedBaseline`**(`evidenceRootId=R10-G-FROZEN-EVIDENCE-20261230`, `baselineEvidencePath=evidence-roots/R10-G-FROZEN-EVIDENCE-20261230/results/gate-contract.json`, `evidenceCommit=6214bcf5…` = 동결 계약의 `patch.candidateCommit`, 현재 R13 후보 커밋 아님) · **`currentCandidateEvaluation`**(`evidenceRootId=R13-CURRENT-CANDIDATE`, `currentCandidateEvidencePath=evidence-roots/R13-CURRENT-CANDIDATE/NOT_ASSESSED_BY_BASELINE_EVALUATOR`, `evidenceCommit=null`, `status=NOT_ASSESSED_BY_BASELINE_EVALUATOR`) · **`currentR13CandidateVerification`**(같은 `R13-CURRENT-CANDIDATE` 네임스페이스) · 게이트 39건 각각 `evidenceRootId`·`qualifiedEvidence` 부착. G38이 두 root ID·경로·커밋·플레이스홀더·접두사 분리를 검증.
- 자체시험: **GT-01~53 53/53 DETECTED (69 subcase)** — GT-01~16 16/16(18 subcase) · GT-17~32 16/16(28) · GT-33~46 14/14(16) · GT-47~53 7/7(7) · `behaviorAssurance` 불리언 26개 전부 true · `literalPassPatternMatches 0` · 동결 원본 무수정(tree digest `bd5f115a…`, 1,676파일 전후 동일) · relocated 재실행 39게이트 상태·판정 동일(`r13-reproduction-compare.json`).

### R13-G — `d03-p2r13-g-final-integrated-20261231/` (`00-R13G-INTEGRATED-REPORT.md`, `FINAL-GATE-MATRIX.json`, `cumulative-r13-from-head.patch`, `r13-delta-from-r12g.patch`, `results/*`, `logs/*`, `scripts/*`)

- 통합: 제품 HEAD `2d06f523` 깨끗한 `git archive`(1,440파일) → R12-G 누적 107(1,502) → R13-A 3(1,503) + 운영 가드 r13b-1(저장소 밖 1파일) + R13-C 판정기·자체시험(저장소 밖 2파일). 전 단계 `git apply --check` rc 0, **텍스트 충돌 0 · 수동 병합 0 · 3단위 겹침 0**, HEAD 대비 변경 **108파일**, 추적 **1,503파일**, DDL 0. 격리 후보 commit `ae8cac8f…` · tree `56ebff83…`.
- 결합 지문 4값 + 경로 정규화: raw 최초(선동결 08:37:28) `7091ccd4…` / raw 클린 최종(09:05:24) `44d3a120…` / 스탬프 정규화 `7091ccd4…`(= 최초 raw) / 경로+스탬프 정규화 `0f239493…` · 1,801줄 · 214,148 B · `manifest-contract-check allPass true` · 동결 사본 무결(api 194/admin 104) · `fingerprint-timeline.jsonl` first 08:37:28 · final 09:05:24.
- 정적·빌드: 루트 `tsc --build`·루트/api/admin `tsc --noEmit` 전부 rc 0(0B) · api build **194파일**(최초 클린 08:37:13, 원복 뒤 09:05:14, commit `ae8cac8`) · admin build **104파일**(`48f0ac02…` = R12-G admin과 동일).
- 전체 `node --test` (4분할 **227파일**): **1,676 tests · 1,590 PASS · 75 FAIL · 11 SKIP** (그룹 326·632·399·319). R12-G(226파일 1,654/1,568/75/11) 대비 **추가 22건**(R13-A 신규 시험 FIN 13 + PB 9, 전부 PASS) · **신규 실패 0건** · 해소 0 · 누락 0. **`--test-force-exit` 미사용**, registry ok=true(227=227).
- **골든63**: R12-G 대비 `changedDocs 0 · changedFields 0`.
- 지정 회귀(단위 28종): **R13-A 신규 22/22** · ZK 19/19 · ZJ 9/9 · OW 10/10 · HB 7/7 · 매핑 20/20 · ZI 10/10 · R10-B 단위 10/10 · ZH 18/18 · ZG 15/15 · ZF 18/18 · ZE 18/18 · ZC 18/18 · R5-A 30/30 · ZB/FB 22/22 · ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · parser 17/17 · dart-golden 1/1(14단언 diff 0) · parse-golden 3/4(기존 불일치 88) · r5c 7/11·r6c 11/14·r7c 3/8·r8c 7/11(기존 의도적 v3 전환 16건 그대로).
- 실 PG18.7(`127.0.0.1:55473`) **DB54 51파일**(3배치 20/23/8): **372 tests · 319 PASS · 52 FAIL · 1 SKIP** · **`dart-template 72/72`** · timedOut 0 · `57014` 0 · `deadlock` 0 · 실패 이름 **52/52 R12-G와 동일**(신규 0·해소 0, **날짜정규화 52/52** · **strict 52/52** — 변경 서명 0) · 배치별 서버 로그 3종 보존(08:48:39 / 08:53:02 / 08:54:59) · 타이머 unref **70줄**(setTimeout 42 · setInterval 28) · **`D-045(security-chokepoints)` 첫 시도 `6/6 PASS`(재시도 없음)**.
- R13-A/B 표적 최종 재확인(클린 재빌드 뒤): `r13a-fs` 14/14(26/26) · `r12a-fs` 17/17(37/37) · `r11a-fs` 9/9(19/19) · `d10b-fs` 18/18(41/41) · `rb-r13b-fs` 13/13 · `rb-r12b-fs` 19/19 · `rb-r11b-fs` 14/14 · `r7c-fs` 17/17 · `r8c-fs` 18/18 · `r9c-fs` 21/21 · `r10c-fs` 18/18 = **RB-01~106 107/107** · IS TRUE CHECK 10/10.
- Chromium 관리자 종단: **R6-B 15/15** · **이력 25/25** · **identity 20/20** · console error 0 · 대표 `d03-r13g-admin-final.png` (`53c26713…`, = `results/r6b-browser/d03-r6b-admin-02-consistent-saved.png`).
- 신규 변이 **32/32 KILLED**: R13-A **16/16**(survived 0·anchorFail 0·buildFail 0·원복 16/16·cleanRebuildRc 0) + R13-B **16/16**(survived `[]`·`restoredIdentical:true`=`49eeea79…`) — 전건 원복.
- R13-C FULL(동결 R10-G 루트, G01~G39): **39/39 통과** · `evaluationSucceeded=true` · `evidenceConsistent=true` · `evaluationComplete=true` · `coverageComplete=true` · **`allPass` 키 없음** · `approvalIssued=false` · `technicalReadiness=businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR` · `failedGatesContract.valid=true` · **`GT-01~53 53/53 DETECTED(69 subcase)`** 재실행·G38 VERIFIED. 기준선/후보 분리: `evaluatedBaseline`=`R10-G-FROZEN-EVIDENCE-20261230`(tree digest `bd5f115a…`, 1,676파일) / `currentCandidateEvaluation.status`=`NOT_ASSESSED_BY_BASELINE_EVALUATOR` / `currentR13CandidateVerification`(R13-G 별도 통합 검증 실측, `evaluated:true`·`approvalIssued:false`·`operationalCutoverReady:false`) / `evidencePathContract.namespacesDistinct=true`.
- **`FINAL-GATE-MATRIX.json`** (`0f09a606…`): 3단위 분리 상태 **`R13-A VERIFIED · R13-B VERIFIED · R13-C EVIDENCE_CONDITIONS_MET`** + 최상위 `evaluatedBaseline` · `currentCandidateEvaluation` · `currentR13CandidateVerification`(R13-G 별도 통합 검증) 분리 기재 + `evidencePathContract` + 게이트 평가 G01~G39 · `allPass` 키 부재(중첩 포함) · `approvalIssued=false` · `operationalCutoverReady=false`.
- 경계·정리: `/workspace/dart` HEAD·tree·status 무변경 · 입력 12종 sha 일치 · 동결 24폴더 **11,102줄** `sha256sum -c` FAILED 0 · PG 종료 · **55473 FREE** · `postmaster.pid` 없음 · `/workspace/.tmp/d03_r13g` 삭제 완료 · 정리 전 자원 1,137,981,699 B(1.06 GiB)·48,359파일(1회 실측).

---

## 3. v8.43 지적(`EXT-R12-01~08` · `EXT-R12-M03`·`M04`) 해소 매핑

| ID | 심각도 | 지적 요약 | 교정 (실측 증거) | 상태 |
|---|---|---|---|---|
| **EXT-R12-01** | BLOCKER | 롤백 가드가 필수 v3 해독 함수 부재 시 신뢰 검사를 생략할 수 있음 | R13-B `r13b-1` — `validateRollbackModule` 시작 계약 검사, DB 연결 전 `ENV_CONTRACT_MISSING`(rc 1)·`missingExports/nonFunctionExports`·DB 무변경. `rollbackTrustIssue`의 검사 생략 분기 제거(다층 방어). 교정 전 check/downgrade 정상·COMMITTED 재현 → 후 **RB-107~109 3/3**(check·downgrade 모두 rc 1, DB 무변경) · MUT-R13B-01~04 4/4 KILLED (`scripts/rollback_guard.mjs` `49eeea79…`) | **RESOLVED_PASS** |
| **EXT-R12-02** | BLOCKER 위험 | 신규 비신뢰 귀속 차단 대상이 기존 예외 옵션(`--allow-untrusted`)을 통해 다시 초안으로 다운그레이드될 수 있음 | R13-B `r13b-1` — `issueClass:"provenance"`·`fallbackDraft:null`·`fallbackDraftWithheld:true`·`exemptibleWithAllowUntrusted:false`, provenance 존재 시 `--allow-untrusted` 와 무관하게 rc 3 `UNTRUSTED_PROVENANCE_QUARANTINED`·DB 무변경·백업 미생성. 형상 손상 봉투(`shape`)만 기존 호환 유지. **RB-110~113 4/4** · MUT-R13B-05·06 2/2 KILLED | **RESOLVED_PASS** |
| **EXT-R12-03** | MAJOR | 이력 행 재결박에서 실제 DB 행의 접수번호·공시 ID를 반환 및 재읽기 대조하지 않음 | R13-A — `bindInsertedCorrectionHistoryRowId()` UPDATE `RETURNING`·재읽기 모두 `receiptNo`·`disclosureId` 를 읽어 **서버 결정 원천 = 실제 DB 행 물리 출처 = 봉투 내부 출처** 3자 대조, 불일치·누락 시 `CORRECTION_HISTORY_BINDING_UNVERIFIED` → 트랜잭션 전체 원복·500(3경로 공통). 교정 전 HTTP 3/14 → 후 **r13a_verify 14/14(26/26)** · PB-U01~U09 9/9 · MUT-R13A 16/16 KILLED (`r13a-from-r12g.patch`, `results/r13a-prefix`·`r13a-post`) | **RESOLVED_PASS** |
| **EXT-R12-04** | MAJOR | 확정 COMMIT 이후 상태 필드가 downgrade와 restore에서 서로 다른 의미로 기록됨 | R13-B `r13b-1` — `databaseOperationSucceeded`(COMMIT 확정=true)·`externalRecheckVerified`(restore 추가)·`operationSucceeded`/`restoreSucceeded`(전체 성공) 의미 통일, restore 서버 거부 분기 `false`·OUTCOME_UNKNOWN `null` 명시. **RB-114 6경로 교차대조** · MUT-R13B-07·08 2/2 KILLED | **RESOLVED_PASS** |
| **EXT-R12-05** | MAJOR | rc 6의 일부 경로에서 재대조 필요 여부와 운영 증거 상태가 일치하지 않음 | R13-B `r13b-1` — `applyStateContract` 단일 경계에서 `databaseReconciliationRequired`·`evidenceRepairRequired`·`operatorInterventionRequired`·`reconciliationRequired`(=OR) 파생, rc 6·rc 5·COMMIT 후 예외 항상 true·정상 rc 0 false. **RB-115** · MUT-R13B-09~11 3/3 KILLED | **RESOLVED_PASS** |
| **EXT-R12-06** | MAJOR | 결과 출력 직후 강제 프로세스 종료로 기계판독 JSON의 완전한 전달이 보장되지 않음 | R13-B `r13b-1` — fd 1 `writeSync` 전체 바이트 기록 완료(EAGAIN 재시도) 뒤 종료, 쓰기 실패 시 stderr+`ROLLBACK_GUARD_RESULT_FALLBACK` 파일 보존·마커, 초기화·본문 예외 전부 10키 상태 계약 JSON(rc 1·DB 무변경). **RB-116~118** · MUT-R13B-12~14 3/3 KILLED | **RESOLVED_PASS** |
| **EXT-R12-07** | MAJOR 위험 | 실현 가능한 최소 합계의 EXACT 판정이 금액 일치에 기반한 소유권 결합 가정에 의존 | R13-A — `possibleUnitKeys` 기반 근거 있는 중복 귀속 판정(지명된 행만 중복 가능, 서로소 근거 별도 단위 합산, 키 겹침만 최소 클리크 피복, 근거 없음·약한 이름은 기존 계약 유지). 반례 FIN-04a~d 90억→160/180/180/160억, FIN-04e·05 기존 유지. **R13-A 신규 22/22** · `r13a_verify` FIN-H01~H05 14/14 · MUT-R13A 16/16 KILLED (`routes/admin/shared.ts`) | **RESOLVED_PASS** |
| **EXT-R12-08** | MAJOR | R12-C의 일부 자기시험 증거 형식 검증에 추가 공백 존재 | R13-C `gate_evaluator_r13.py` — `validate_failed_gates_list`·`validate_subcase_contract`(정확 int 타입·집합 1..N·순서 자유)·`selftest_subcase_errors` 강화, 평가기 자체 `failedGatesContract` 형식 검증(fail-closed). **GT-47~53 7/7 DETECTED**(GT-N01~N07) · GT-N08 순서 변경 수락 · **GT-01~53 53/53(69 subcase)** · `behaviorAssurance` 26개 true · FULL **39/39** | **RESOLVED_PASS** |
| **EXT-R12-M03** | MINOR | 현재 제품 상태와 과거 기준선 경로의 구분(동일 상대경로 혼용 위험) | R13-C `gate_evaluator_r13.py` — `evidencePathContract`(`namespacesDistinct:true`) · `evaluatedBaseline`·`currentCandidateEvaluation`·`currentR13CandidateVerification` 분리 · 게이트 39건 `evidenceRootId`·`qualifiedEvidence` 부착 · G38 `evidenceRootIdsDistinct` 검증 · `behaviorAssurance.evidencePathNamespaceSeparated=true` | **RESOLVED_PASS** |
| **EXT-R12-M04** | MINOR | 롤백 가드 상단 사용 설명과 실제 rc 6 의미 불일치 | R13-B `r13b-1` — 상단 사용 설명 갱신(DB COMMIT 확정·전체 후처리 성공 미입증·자동 재실행 금지·기동 불허·별도 상태 대조 필요), `TOOL_VERSION="r13b-1"`. **RB-119** · MUT-R13B-15·16 2/2 KILLED | **RESOLVED_PASS** |

**v8.43 그 밖의 항목(이번 라운드 범위 밖 · 공개 유지)**

| ID | 심각도 | 처리 |
|---|---|---|
| EXT-R12-09 | MAJOR | 기존 변이 122건·127건 영향도 원장 미갱신 — **NOT_REMEDIATED_DISCLOSED** (신규 32건만 전수) |
| EXT-R12-10 | MAJOR | 전체 1,778파일 독립 무결성 검증·최종 후보 독립 제품 재구성 미완료 — 이번 패키지 `SHA256SUMS` 전수·raw 전수 검증으로 부분 대응, 독립 재구성은 **공개 유지** |
| EXT-R12-M01·M02·M05 | MINOR | 이번 라운드 별도 대응 없음(공개 유지) |

---

## 4. 투명 고지 4건 (필수 공개)

감사가 과대평가되지 않도록, **하지 않은 것과 제한된 것을 먼저** 적습니다.

1. **EXT-R7-16 / EXT-R7-19 (및 EXT-R12-09) — 기존 변이 122건·영향도 127건 미실행·미갱신**: 이번 R13-G에서 재실행한 변이는 **신규 32건(R13-A 16 + R13-B 16) 전부**뿐입니다. 기존 변이 재실행 필요 **122건**과 기존 **127건** 영향도 매트릭스는 미갱신입니다(`results/disclosures.json`: `existingMutationsRequiredRerun 122`, `existingMutationsRerun 0`, `impactMatrixUpdated false`). 신규 변이 32/32 KILLED는 전체 기존 안전성 검증을 대체하지 않습니다.
2. **EXT-R7-17 / EXT-R7-20 — 전역 타이머 unref 하네스 유지**: 전역 타이머 unref 하네스(60초 이상 모든 `setTimeout`/`setInterval`)는 R7-G~R12-G와 동일하며 **호출 위치 허용목록·예상 외 호출 경고는 미구현**입니다. `logs/db54-timer-unref.jsonl` **70줄**(setTimeout 42 · setInterval 28) 실측. `--test-force-exit` 미사용, 제품 소스 무수정. 배치별 PostgreSQL 서버 로그 3종 보존(TAP 51개 전수에서 `57014` 0·`deadlock` 0·`timedOut` 0).
3. **R13-B `r13b-1` 별도 운영 도구 — 패치 미포함 · `operationalCutoverReady: false` · rc 6 계약**: `scripts/rollback_guard.mjs`는 제품 저장소(`rhk103/dart`) 추적 파일이 **아닌 저장소 밖 운영 도구**입니다. 따라서 `r13-delta-from-r12g.patch`(3파일)·`cumulative-r13-from-head.patch`(108파일)에 포함되지 않으며, 산출물 `d03-p2r13-b-guard-blockers-20261231/scripts/rollback_guard.mjs`(`r13b-1`, `49eeea79…`, 144,653 B·2,382줄)와 입력 `r13b-from-r12b.patch`(기준 `r12b-1` `be0c70f3…`에 적용)로 대표합니다. **`operationalCutoverReady`는 항상 false** 이며 **rc 6**은 `COMMITTED`(DB 변경 확정)이되 운영 증거 미완성/후처리 실패 — **재실행 금지, 재대조·기동 불허** 계약입니다(성공 0 아님).
4. **Chromium identity 하네스 금액 조정(제품 무수정)**: Chromium identity 시나리오 ③의 금액을 조달금액 2,000,000,000 이내(**1,000,000,000/50%**)로 조정한 R11-G 사본(`r5g_admin_identity_browser_r11g.mjs`)을 그대로 사용했습니다. 원래 3,000,000,000/100%는 R10-G·R11-G·R12-G 제품에서 동일하게 `FINANCIAL_CONSISTENCY_CONFLICT` 400이므로 제품 회귀가 아닙니다. identity 20/20·R6-B 15/15·이력 25/25, console error 0.

### 4.1 그 밖의 한계·승계·변경 공개

- **단일 `allPass` 키 부재**: `FINAL-GATE-MATRIX.json`·`results/r13g-full-evaluation.json` 어디에도 `allPass` 키가 없습니다(중첩 포함, 빌더 assert 보장). 3단위 상태(`R13-A VERIFIED`·`R13-B VERIFIED`·`R13-C EVIDENCE_CONDITIONS_MET`)와 평가 축(`evaluationSucceeded`·`evidenceConsistent`)을 분리하고 `technicalReadiness`·`businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR`, `approvalIssued=false`, `operationalCutoverReady=false`입니다.
- **기준선 분리(EXT-R11-06·EXT-R12-M03)**: R13-C FULL 39/39는 동결 **R10-G 증거 기준선**에 대한 평가기 회귀(`evaluatedBaseline=R10-G-FROZEN-EVIDENCE-20261230`, tree digest `bd5f115a…`, 1,676파일, `evaluationSubject=EVALUATOR_REGRESSION_ON_FROZEN_BASELINE_EVIDENCE`)이며 현재 R13 후보를 평가하지 않습니다(`currentCandidateEvaluation.status=NOT_ASSESSED_BY_BASELINE_EVALUATOR`, `evidenceCommit=null`). R13 후보 검증 실측은 `currentR13CandidateVerification`·`unitStates`에 분리 기재했습니다. `evidencePathContract.namespacesDistinct=true`. `evidenceCommit=6214bcf…`는 동결 게이트 계약의 `patch.candidateCommit`(R10-G 기준선이 증명하는 커밋)이며 현재 R13 후보 커밋이 아닙니다. 39게이트 계약·고정 입력 목록은 R10-G 동결 시점 기준입니다.
- **R13-C 자체시험 재실행**: GT-01~53을 R13-G 패키지에서 동결 R10-G 루트에 재실행해 산출물을 새로 만들었고(원본 R13-C 패키지 산출물과 `generatedAt`만 다름), G38이 SHA 결박으로 검증하도록 FULL 평가를 재실행했습니다(39/39, G38 VERIFIED). 동결 R10-G 루트는 무수정(digest `bd5f115a…` 전후 동일).
- **EXT-R8-15 선동결 지문**: 최초 클린 빌드 직후 **08:37:28** 첫 명령으로 `first` 매니페스트 4종(1,801줄, 결합 `7091ccd4…`)을 선동결, 08:37:34 `dist-first-frozen/` 읽기전용 사본 고정. 비변이 시험 전부가 이 first 산출물에서 실행됐고, 변이 32건은 그 뒤(09:01:46~09:05:07)에만 실행. 원복 뒤 클린 재빌드 2회(09:05:11 → 09:05:14) → `final`(09:05:24, `44d3a120…`). 스탬프 정규화 194/194 = first raw `7091ccd4…`. 동결 사본 무결성 재확인(09:06:09) 불일치 0.
- **R13-A 범위·한계**: `routes/admin/shared.ts` 수정 + `d03-r12a-amount-binding-zk.test.mjs`(HB-U 픽스처에 물리 출처 필드 추가 — 시험 19개·이름 유지) + 신규 시험 `d03-r13a-physical-origin-feasible-min.test.mjs` 1파일(DDL 0). `possibleUnitKeys`가 `null`인 행(근거 없음·약한 그룹 이름뿐·이름 연결 모호)은 기존 모델대로 같은 금액의 선택 단위와 중복 귀속될 수 있다고 봅니다(FIN-04e·FIN-05로 고정) — "명시된 관측 근거 모델 내의 실현 가능한 최소"라는 `EXACT` 의미의 한계이며, 강한 그룹 참조·금액 셀 같은 근거가 다른 단위를 지명하는 경우의 과소 계산만 차단했습니다. `CONSERVATIVE_ONLY`(>1,024 조합) 경로는 종전과 같이 보수 하한값을 반환하고 실현 최소를 미확정으로 표시합니다. `conservativeLowerBound`·`totalInvestmentAmount` 불변. 물리 출처 변조는 격리 PG 전용 트리거(`r13a_fault_gate`·`r13a_trg_*`)로 주입했고 제품 패치·DDL에 포함되지 않습니다.
- **R13-B v3 신뢰 판정 방식**: 제품 모듈 `classifyCorrectionHistoryRowForRollback`은 봉투 형상·봉인만 해독해 `direct`를 반환하므로, 가드가 `decodeCorrectionHistoryRecord` + 귀속 기준을 내부에서 재확인해 `block_untrusted`/provenance 로 fail-closed 처리합니다(제품 모듈 구조는 그대로). v2 봉투·레거시(비봉투) 기존 동작은 변경하지 않았습니다. R13-B 결함 재현(pre `r12b-1`)은 입력 R13-B 패키지의 실측을 인용했고, R13-G는 최종 통합 트리에서 post `r13b-1` 표적·회귀·변이만 실행했습니다. 가드 회귀(`RB-107~119` 13/13 · `RB-01~106` 107/107 · IS TRUE CHECK 10/10)은 최종 R13-G v3 통합 트리(`/workspace/.tmp/d03_r13g/dart`, api dist 194파일)에서 실행했고, 최종 클린 재빌드 뒤 120/120·13/13·10/10으로 재확인했습니다. rc 계약: 0=정상(증거 완성) · 1=오류(무변경/확정 롤백) · 2=봉투 잔존 관찰 · 3=비신뢰 봉투 차단 · 4=신원/상태 불일치 · 5=COMMIT 불명확 또는 재확인 실패 · 6=COMMITTED(확정)이되 운영 증거 미완성/후처리 실패.
- **DB54 서명·D-045**: 이번 실행은 실패 이름 52/52 · 날짜정규화 서명 52/52 · strict 서명 52/52 모두 R12-G와 동일(변경 0 — R12의 strict 51/52 날짜 토큰 차이는 이번에는 발생하지 않았습니다). `D-045(security-chokepoints)` 이번 실행 **첫 시도 6/6 PASS**(재시도 없음).
- **전체 node 신규 실패 0**: R12-G와 동일한 기존 실패 75건(의도적 v3 전환 16건 포함) 유지, R13-A 신규 22건 추가 전부 PASS.
- **운영 반영 없음**: 제품 저장소·GitHub 게시(R13-G 단계까지)·CI/배포·운영 DB·실 텔레그램·AI 호출 무접촉, `IAAS` 무접촉(`iaasTouched:false`). 모든 Node/HTTP 시험 비루프백 egress guard 차단(차단 외 연결 0), Chromium 비루프백 abort.
- **R13-G 자원·정리**: 정리 전 1,137,981,699 B(1.06 GiB)·48,359파일(1회 실측, 연속 표본 아님) · 실행마다 `pg_ctl -m fast stop` rc 0 · 55473 FREE · `postmaster.pid` 없음 · 임시 루트 `/workspace/.tmp/d03_r13g` 삭제 완료(`results/cleanup.json`).

---

## 5. 감사 요청 사항 (v8.44)

아래 관점에서 독립 검토 의견을 부탁드립니다. (권고·지적·질문 전부 환영)

1. **무결성**: §1의 해시가 실제 파일과 일치하는지, `SHA256SUMS.txt` 비순환 검증(138/949/14/1,485 + 감사 팩 2/2)이 통과하는지, 최종 단일 지문 raw 최초 `7091ccd4…`·raw 클린 최종 `44d3a120…`·스탬프 정규화 `7091ccd4…`·경로+스탬프 `0f239493…`를 매니페스트에서 재계산해 일치하는지, 1,801줄 매니페스트 계약(`manifest-contract-check.json`)이 재현되는지, `first-frozen-integrity.json`의 동결 사본 주장이 타당한지.
2. **게이트 주장 대비 증거**: `FINAL-GATE-MATRIX.json`의 G01~G39 각 수치(108파일·추적 1,503·api dist 194·admin dist 104·전체 227파일 1,676건 1,590P/75F/11S·신규 실패 0·추가 22·골든63 0/0·DB54 319P/52F/1S·dart-template 72/72·날짜정규화 52/52·strict 52/52·unref 70줄·D-045 첫 시도 6/6·R13-A 신규 22/22·ZK 19/19·r13a_verify 14/14(26/26)·r12a_verify 17/17(37/37)·r11a_verify 9/9(19/19)·d10b_verify 18/18(41/41)·RB-107~119 13/13·RB-01~106 107/107·IS TRUE CHECK 10/10·변이 32/32 KILLED·GT-01~53 53/53 DETECTED(69 subcase)·`allPass` 키 부재)가 같은 폴더 `results/`·`logs/` 증거 파일과 대응하는지, 과장·누락이 없는지.
3. **v8.43 BLOCKER 2건(`EXT-R12-01`·`02`)의 교정이 실제로 닫혔는지**: 해독 함수 부재·비함수·예외 시 fail-closed(`ENV_CONTRACT_MISSING`)와 provenance 강제 격리(`--allow-untrusted` 로도 불가)의 다층 방어, RB-107~113.
4. **R13-A·R13-B·R13-C 각 트랙의 교정이 v8.43 지적(`EXT-R12-03`~`08`·`M03`·`M04`)을 실제로 닫는지.** 특히 물리 출처 3자 대조와 트랜잭션 원복(EXT-R12-03), `possibleUnitKeys` 기반 최소 합계와 기존 70/90/180억 계약 유지(EXT-R12-07), 확정 COMMIT 후 상태 필드 의미·rc 6 파생 계약(EXT-R12-04·05), 결과 JSON 완전 출력·초기 예외 상태 계약(EXT-R12-06), G38 형식 계약·failedGatesContract·GT-47~53(EXT-R12-08), 기준선/후보 경로 분리(`evaluatedBaseline`·`currentCandidateEvaluation`·`currentR13CandidateVerification`·`evidencePathContract.namespacesDistinct`)가 타당한지, §4의 투명 고지 4건과 §4.1이 정직하고 타당한지, 누락된 잔여 결함·위험이 있는지.
5. **미교정·미반영 공개 항목(`EXT-R12-09`·`10`·M01·M02·M05, §3 하단·§4)** 의 분류와 잔여 위험 평가, 후속 우선순위 제안.
6. **통합 패치(108파일)의 적용 결과·최종 지문이 재현 가능한지**, 운영 반영 전 추가로 필요한 검증이 무엇인지.

**보고서 형식 (요청)**: 기존처럼 **상세한 기술 감사 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성**해 주시고, **맨 마지막에 기계 검증용 요약 JSON 블록 하나(`approval_issued: false`)를 붙여** 주세요.

예시(마지막 블록):

```json
{
  "case_id": "D03-P2R13-FINAL-AUDIT-001",
  "audit_round": "v8.44",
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
- **이 감사 팩** (`d03-p2r13-audit-pack-20261231/`):
  - `00-CASE-MANIFEST.json`
  - `01-AUDIT-REQUEST.md` (이 문서)
  - `SHA256SUMS.txt` (위 2파일 비순환 체크섬)
- **증거 4폴더**: `d03-p2r13-a-product-financial-20261231/` · `d03-p2r13-b-guard-blockers-20261231/` · `d03-p2r13-c-gate-assurance-20261231/` · `d03-p2r13-g-final-integrated-20261231/`
- 커밋 고정 예: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/d03-p2r13-audit-pack-20261231/00-CASE-MANIFEST.json`
- `d03-p2r13-audit-pack-20261231/00-CASE-MANIFEST.json`의 `folders[].entry_files[].raw`에는 모든 핵심 진입 파일의 커밋 고정 raw 링크(`<COMMIT_SHA>` 자리표시자)가 들어 있습니다. `tree` 링크가 아니라 raw 링크를 사용해 주세요.

`<COMMIT_SHA>`에는 `hk` 전달 메시지의 40-hex 커밋 SHA를 사용해 주세요(증거 4폴더 + 감사 팩이 모두 같은 커밋). 커밋은 자기 자신의 SHA를 담을 수 없으므로 이 문서와 매니페스트에는 자리표시자만 있습니다.

---

## 8. 체크섬

- `SHA256SUMS.txt`는 `00-CASE-MANIFEST.json`과 `01-AUDIT-REQUEST.md` 2파일을 나열하며 자기 자신은 제외합니다.
- 검증: `cd d03-p2r13-audit-pack-20261231 && sha256sum -c SHA256SUMS.txt` → **2/2 OK**
- 각 증거 폴더도 같은 방식으로 검증합니다 (`cd <folder> && sha256sum -c SHA256SUMS.txt`; **138 / 949 / 14 / 1,485** 항목).
- 감사 팩 3파일: `00-CASE-MANIFEST.json` · `01-AUDIT-REQUEST.md` · `SHA256SUMS.txt`.
