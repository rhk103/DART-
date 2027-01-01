# D-03 P2-R7 최종 감사 요청서 — 외부 독립 기술감사 v8.38

- **case_id**: `D03-P2R7-FINAL-AUDIT-001`
- **선행 케이스**: `parent_case: D03-P2R6-FINAL-AUDIT-001` · `parent_d03_commit: 3637dfb0feb090f4fefaeb5ea1a10ada4133183d` (v8.37 감사 대상 패키지)
- **작성**: 2026-12-30 (Asia/Seoul)
- **상태**: **`approval_issued: false`** — 이 문서는 외부 독립 기술감사 `v8.38`에 대한 **감사 의견 요청서**이며, 어떤 승인서·합격 판정도 아닙니다.
- **격리**: `d03_only: true` · `iaas_mixed: false` — 이 감사 팩과 증거 4폴더는 **`D-03` 전용**이며 `IAAS` 자료·코드·폴더와 완전히 분리돼 있습니다(같은 커밋에 IAAS 항목 0).
- **저장소**: `rhk103/DART-` (공개) · **이 감사 팩 경로**: `d03-p2r7-audit-pack-20261230/`
- **단일 커밋**: 이 감사 팩 3파일과 증거 4폴더(합 **1,666파일**)가 **같은 단일 커밋**에 추가됩니다(총 **1,669파일**). 커밋 40-hex SHA는 `hk` 전달 메시지에 있으며, 아래 모든 경로(`<COMMIT_SHA>` 치환)에 사용합니다.

---

## 0. 자기완결 안내 — 이 요청서만으로 감사를 시작하는 방법

1. **커밋 고정 raw URL 템플릿**: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/{path}`
   - 예: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/d03-p2r7-audit-pack-20261230/00-CASE-MANIFEST.json`
   - `main` 최신은 쓰지 말고 반드시 hk 전달 메시지의 `<COMMIT_SHA>`로 고정해 주세요.
2. **기계 판독 매니페스트**: `d03-p2r7-audit-pack-20261230/00-CASE-MANIFEST.json` — 4폴더 핵심 진입 파일의 경로·바이트·SHA-256·raw 경로, 폴더별 파일 수·총 바이트, 최종 단일 지문(4계층), 기준선·격리 후보 식별자, v8.37 지적 해소 매핑, 승인 상태, 투명 고지.
3. **무결성 확인**: 각 폴더의 `SHA256SUMS.txt`(자기 자신 제외 비순환)로 폴더 전 파일을 검증합니다.
   - `cd <folder> && sha256sum -c SHA256SUMS.txt` (항목 수 **69 / 439 / 243 / 911**)
4. **감사 팩 자체 체크섬**: `d03-p2r7-audit-pack-20261230/SHA256SUMS.txt` — `00-CASE-MANIFEST.json`·`01-AUDIT-REQUEST.md` 2파일 수록, `SHA256SUMS.txt` 자신은 제외(비순환), `sha256sum -c` **2/2 OK**.

---

## 1. 최종 단일 지문과 기준선

| 항목 | 값 |
|---|---|
| **최종 단일 지문 (raw, 최초 빌드)** | **`66b7ffe8b25b99165c196940776aec6ae0efc74f37d0ae02e881fbe4afa21bee`** |
| **최종 단일 지문 (raw, 클린 재빌드)** | **`85afbd6ae00c9d9d3fe2e01ad97da80c22bb89968666c3945898d24e0403920a`** |
| **최종 단일 지문 (스탬프 정규화)** | **`66b7ffe8b25b99165c196940776aec6ae0efc74f37d0ae02e881fbe4afa21bee`** — = 최초 빌드 raw와 일치 |
| **최종 단일 지문 (경로+스탬프 정규화)** | **`c10c06d83a69e594c9febd0838b5055cbc80468699c8589d41863c8e64ece2c6`** |
| 지문 정의 | `results/final-single-fingerprint-{first,final,normalized,pathstamp-normalized}.manifest.sha256` 파일의 SHA-256. 각 매니페스트는 소스 트리 추적파일 1,491 + api dist 194 + admin dist 104 = **1,789줄**의 정렬된 `sha256  path` 목록 (212,602 B) |
| raw ↔ 스탬프 정규화 차이 | raw 최초 `66b7ffe8…` ↔ raw 클린 재빌드 `85afbd6a…`의 차이는 **api dist 3파일**(`app.mjs`·`index.mjs`·`routes/health.mjs`)의 빌드 스탬프 2토큰(`version=YYYYMMDD-HHMM`, `buildTime=ISO8601+09:00`)뿐 → 스탬프 정규화 후 **194/194 일치**, 결합 정규화 = 최초 빌드 raw. 최초 빌드 스탬프 `version=20261230-0108 commit=ee3f9f1 buildTime=2026-12-30T01:08:55+09:00` · 클린 재빌드 `version=20261230-0145 commit=ee3f9f1 buildTime=2026-12-30T01:45:46+09:00` |
| 3계층(경로+스탬프 정규화) | api dist **58파일**의 빌드 루트 절대경로 토큰(`/workspace/.tmp/d03_r7g/dart`)을 `<BUILD_ROOT>`로 치환 + 스탬프 2토큰 정규화(admin dist 경로 의존 0). `manifest-contract-check.json` **allPass true · errors []** |
| 소스 트리 지문 (1,491파일) | **`6c16437dd8468509368de9b4bdec59680ca72e60da4aa32b9ddc86b442d09eb5`** (`results/source-files-final.sha256`, 180,520 B, 최초=최종) |
| api dist 지문 (194파일) | 최초 빌드 raw `d395aba28a63651124b68a4519e36d0c2fd4eaeee77934782ff6f847bf446d04` · 클린 재빌드 raw **`8d1288fa01e7c804763f011a77c4bdb6253e8c5ff803902ad4e1bf7b3feceb27`** (`results/api-dist-files-final.sha256`, 19,348 B) — R6-G와 동일 194파일 |
| admin dist 지문 (104파일) | **`48f0ac02dd6f90942a48b5869b761fc8e473fa74d3a96ae052e4726be2c0b02a`** (`results/admin-dist-files-final.sha256`, 9,844 B, 최초=최종, R5-G/R6-G 값과 동일) |
| **최종 누적 패치 (HEAD → 최종 R7-G)** | `d03-p2r7-g-final-integrated-20261230/cumulative-r7-from-head.patch` — **96파일** · 1,934,003 B · **`3a77e8438eedd8e4c218134445d018cc44dab6d5e5b15189338a3cfef8993681`** |
| R6-G 기준 델타 패치 (R6-G → 최종 R7-G) | `d03-p2r7-g-final-integrated-20261230/r7-delta-from-r6g.patch` — **10파일** · 182,268 B · **`4bd4c8c60147e761a569305358a76a837b9fc6d33d94e79cd45f034e0f43404a`** |
| R7-A 단독 패치 (R6-G → R7-A) | `d03-p2r7-a-finance-identity-20261230/r7a-from-r6g.patch` — 5파일 · 93,021 B · `7ddaf7e7be894ec199b7c6e55aed3404a6023c448f88b6bb3a8a522e13888d4d` |
| R7-B 단독 패치 (R6-G → R7-B) | `d03-p2r7-b-admin-consistency-20261230/r7b-from-r6g.patch` — 3파일 · 52,462 B · `df950974f64d396cb0e709fdabda8e2fccb8e84739c9bc71fd879c3e395600e9` |
| R7-C 단독 패치 (R6-G → R7-C) | `d03-p2r7-c-rollback-history-20261230/r7c-from-r6g.patch` — 2파일 · 36,785 B · `efb1345c386e7716a383576f75bdd2a6e14e0b997f7822c446de8a01e70b1dbd` |
| 입력 R6-G 누적 패치 (HEAD → R6-G) | `d03-p2r6-g-final-integrated-20261229/cumulative-r6-from-head.patch` — 94파일 · 1,823,880 B · `0d0e2f056e7f463b4e5e62de429b9fa9d80c2d8302e1ec5ee39d718fd81118eb` (R6 게시물 `3637dfb0…`의 동결 입력, 무수정) |
| **제품 기준선 (읽기 전용)** | `rhk103/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` · tree `95eee996c889d0c798efe51148efaf2d13bf49b8` — **이 게시 작업으로 변경 0** (`product_baseline`) |
| **격리 통합 후보 (R7-G)** | commit `ee3f9f18bc13c681f834916504665a113c36ce97` · tree `db928b771975c41cc93cbb5dbd6dcb316d3fe471` · 추적 1,491 · HEAD 대비 96파일 (`isolatedCandidate` — `results/patch-verification.json`·`FINAL-GATE-MATRIX.json`; **EXT-R6-02 분리 기록**) |
| 승인 상태 | **`approval_issued: false`** (기술 승인·제품 반영·릴리스 승인 없음) |

**지문 재계산 방법**: `results/final-single-fingerprint-final.manifest.sha256` 파일을 받아 `sha256sum` → `85afbd6a…`이어야 합니다. 최초 빌드 매니페스트(`…-first.manifest.sha256`)와 스탬프 정규화 매니페스트(`…-normalized.manifest.sha256`)의 `sha256sum` → `66b7ffe8…` (= 최초 빌드 raw). 경로+스탬프 정규화 매니페스트(`…-pathstamp-normalized.manifest.sha256`) → `c10c06d8…`. 매니페스트는 소스(무접두) + `api-dist/` + `admin-dist/` 경로의 1,789줄이며 `manifest-contract-check.json` **allPass true · errors []**입니다(줄 수·바이트·정렬·재구성 일치 확인).

**패치 적용 확인(보고서 기록)**: `cumulative-r7-from-head.patch`는 제품 HEAD `2d06f523`의 깨끗한 `git archive`에서 `git apply --check` rc 0 → 적용 후 `diff -rq` 0줄. `r7-delta-from-r6g.patch`는 깨끗한 R6-G에 같은 방식으로 `diff -rq` 0줄. 통합 순서는 HEAD archive(1,440) → R6-G 누적(94) → R7-A(5) → R7-B(3) → R7-C(2), 텍스트 충돌 0 · 수동 병합 0 · R7 3패치 파일 겹침 0(R7 10파일 = 5+3+2; 그중 8파일은 R6-G 변경 파일, 2파일은 신규 시험). 최종 추적 **1,491파일**, HEAD 대비 변경 **96파일**, DDL·SQL 마이그레이션 변경 **0**. 신규 2파일: `artifacts/api-server/test/d03-r7a-finance-identity-zf.test.mjs`, `artifacts/api-server/test/d03-r7c-history-attribution.test.mjs`.

---

## 2. 4폴더 구성과 핵심 결과 요약

| # | 폴더 | 트랙 | 파일 수 | 바이트 | 판정 |
|---:|---|---|---:|---:|---|
| 1 | `d03-p2r7-a-finance-identity-20261230` | **R7-A** — 금융총액·증권/사건 신원 · ZF-01~18 (`EXT-R6-04~08`) | 70 | 1,044,898 | PASS |
| 2 | `d03-p2r7-b-admin-consistency-20261230` | **R7-B** — 관리자 비율·경고 신원 · FC-01~16 · M05-01~05 (`EXT-R6-09~11`, M01·M05) | 440 | 11,917,763 | PASS |
| 3 | `d03-p2r7-c-rollback-history-20261230` | **R7-C** — 롤백 백업 선행·원자성·귀속 · RB-01~16 · HT-01~08 (`EXT-R6-12~14`, M02) | 244 | 2,274,426 | PASS |
| 4 | `d03-p2r7-g-final-integrated-20261230` | **R7-G** — 최종 단일 지문 통합 + 실 PG18.7 DB54 · 변이 47건 전수 재실행 · `FINAL-GATE-MATRIX.json` G01~G30 | 912 | 22,461,403 | COMPLETED |
| | **증거 4폴더 합계** | | **1,666** | **37,698,490** | |

폴더별 `SHA256SUMS.txt` 항목 수는 **69 / 439 / 243 / 911**(합 1,662, 자기 제외 비순환)이며 게시 전 `sha256sum -c` 전건 OK를 확인했습니다. 각 폴더의 자세한 내용은 첫 번째 진입 파일(`00-R7A-REPORT.md` / `00-R7B-REPORT.md` / `00-R7C-REPORT.md` / `00-R7G-INTEGRATED-REPORT.md`)에 있습니다.

### R7-A — `d03-p2r7-a-finance-identity-20261230/` (`00-R7A-REPORT.md`, `docs/ZF-01-18-contract.md`)
- 대응 지적: `v8.37` **`EXT-R6-04` (BLOCKER)** · **`EXT-R6-05` (MAJOR)** · **`EXT-R6-06` (MAJOR)** · **`EXT-R6-07` (MAJOR)** · **`EXT-R6-08` (MAJOR)**
- 패치 전 재현(R6-G 기준선): **ZF-01~18 1 PASS / 17 FAIL** (`results/pre-fix-zf.json`; PASS는 ZF-16 기존 조기 반환 방어).
- 구조 교정 `r7a-from-r6g.patch` (5파일 = `parse/financial-fact-identity.ts`·`parse/structured-align.ts`·`parse/structured-assemble.ts`·`parse/table-event-attribution.ts` + 신규 시험 `test/d03-r7a-finance-identity-zf.test.mjs` · 93,021 B · `7ddaf7e7…` · +1,048/−164 · DDL 0):
  - **EXT-R6-04**: `aggregateFunding()` 직접 총액(`FUNDING_AMOUNT`)을 라벨 무시 **값 집합**으로 판정 — 동일 값 1회(`repeatedEvidence`·`REPEATED_EVIDENCE`), 다른 값은 합산하지 않고 `held-conflict`/`direct-total-values-conflict`(근거 보존·역할 `UNKNOWN`). 직접 총액이 있으면 총액을 쓰고 구성요소 합계는 `crossCheck{matched,total,componentSum}`로만 보존(불일치 `conflicts:["direct-total-component-mismatch"]`, 총액 대체 금지). `annotateAggregationRoles` 키 `${eventGroup}|FUNDING_AMOUNT`·`componentRefOf` `FUNDING_AMOUNT|CCY` 정합화.
  - **EXT-R6-05**: `shareSecurityIdentityOf`(세부 증권 정규화 라벨)·`shareSecurityRelationOf(SAME/OVERLAP/DISTINCT)`·`canonicalShareLabelMap`·`aggregateNewShares` — 제1종·제2종 우선주 같은 독립 세부 증권은 동일 수량도 합산(300,000+300,000→600,000), 입도 겹침(OVERLAP — `기타주식`·`종류주식` 포괄 구분 등)은 합산 금지(같은 값 1회·다른 값 `held-conflict`/`share-granularity-overlap-unproven`), 같은 세부 증권 상충 `same-security-values-conflict`.
  - **EXT-R6-06**: `resolveFundingAmountValue` — KRW 지원 단위(`원·천원·백만원·억원·십억원`)만 환산, 단일 외화 `held-other-currency`/`foreign-currency-unconverted`, 미지원 단위(만원 등) `held-unsupported-unit`/`unsupported-unit`, 통화·단위 누락 `missing-unit-currency`, 안전 정수 초과 `unsafe-integer`. 통화 KRW 명시·단위 생략은 원 단위. 직접 총액·구성요소 두 경로 모두 이 함수만 사용.
  - **EXT-R6-07**: `supplementAuthorityOf` — `REPEAT_ONLY`(기준 표 사실의 진부분집합·새 가격 없음 → 같은 사건 종속) / `CONFLICT_ONLY`(정체성 부분집합·가격 충돌 → 결정 `CURRENT_EVENT`+권한 `PRICE_CONFLICT_ONLY` 가격 후보만, 금융 공급 금지) / `UNATTRIBUTED`(동일 정체성 집합·새 가격·정체성 없음 → 승격 금지). `analyzeEventGroups` `conflictOnlyMembers`·C1 `subordinatePairs` Map. 투명: C2 경로는 종전부터 `compareEventIdentity`만 사용(변경 없음).
  - **EXT-R6-08**: `FinancialFieldAuthority {fundingAmount, newShares, issuePrice: ABSENT|CONFIRMED|HELD}` + `financialFieldAuthorityOf` + 비열거 Symbol `FINANCIAL_FIELD_AUTHORITY`(+ 간선 인자 `fieldAuthority`). `alignFundingWithFundsItems` 텍스트 보정을 필드별 독립 게이트(조달액 확정이 신주 수 보정 판단을 차단하지 않음). 투명: `dart-client.ts` 무수정 — 실제 파이프라인은 `assembleStructuredFields`→`alignStructuredFields` 동일 객체 전달(Symbol 유지), 복사·재구성 호출자는 간선 인자(ZF-18).
- 사후: **ZF-01~18 18/18 PASS** · ZE 18/18 · ZC 18/18 · R5-A 30/30 · ZB/FB 22/22 · ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · parser-root-cause 17/17 · dart-golden 14/14 diff 0 · parse-golden-corpus 3/4(기존 실패 1건) · 실공시 골든63 **changedDocs 0 · changedFields 0** · 전체 `node --test` **1,508 tests · 1,447 PASS · 59 FAIL · 2 SKIP**(신규 실패 0, 실패 이름 집합 R6-G와 diff 0) · 신규 변이 **19/19 KILLED**(MUT-R7A-01~19, 원복 확인).

### R7-B — `d03-p2r7-b-admin-consistency-20261230/` (`00-R7B-REPORT.md`, `r7b-from-r6g.patch`, `results/*.json`, `screenshots`(results/r6b-browser)·`scripts/*`)
- 대응 지적: `v8.37` **`EXT-R6-09` (MAJOR)** · **`EXT-R6-10` (MAJOR)** · **`EXT-R6-11` (MAJOR)** · `EXT-R6-M01` (MINOR) · `EXT-R6-M05` (MINOR)
- 패치 `r7b-from-r6g.patch` (3파일 = `routes/admin/{shared,reports,power-map}.ts` · 52,462 B · `df950974…` · +535/−119 등 · DDL 0).
- 패치 전/후(R6-G 기준선 · 실 PG18.7 55453 · 실 HTTP · egress preload): `r7b_fc_verify` **2/16 · 20/65** → **16/16 · 65/65** (`results/fc-prefix/`·`results/fc-postfix/`) · `r7b_m05_verify` **0/5 · 7/12** → **5/5 · 12/12**.
  - **EXT-R6-09**: `assessFinancialConsistency`가 조달액 분모 유무와 무관하게 명시 `investmentRatio > 100`을 먼저 검사 → `DECLARED_INVESTMENT_RATIO_EXCEEDS_WHOLE`(`classification: INVALID_DECLARED_RATIO`, `fundingAmount: null`·`denominatorSource: null`) → 400, `acknowledgeFinancialConflict:true` 저장 시 근거 보존 (FC-01).
  - **EXT-R6-10**: 분모 우선순위 `fundingAmount → issuedAmount → paidAmount → plannedAmount` · **명시적 0원은 확인된 0원**(미기재 null과 구분, 0원 분모에서 양수 투자액은 초과 모순, 파생 비율 생략) · 시점 불일치 `UNVERIFIED_SCOPE_TIMEPOINT_MISMATCH` · 통화 `UNVERIFIED_SCOPE_CURRENCY_MISMATCH` · 공동·그룹 소유 중복 `UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP`(단순 동액 중복은 소유권 중복으로 확정 안 함) · `MISSING_DENOMINATOR` 별도 상태. 상태표: CONSISTENT / CONFLICT / INVALID_DECLARED_RATIO / UNVERIFIED_SCOPE / MISSING_DENOMINATOR.
  - **EXT-R6-11**: 경고 기계 신원 `identity`(표현 index·name·detail 제외 stable JSON) + multiset 비교 — 이름만(FC-05)·순서만(FC-06) 변경 200, 합계 동일·구성 변경(FC-07) 400. 서버 소유 `financialConsistency` 표지(`status: ACKNOWLEDGED_CONFLICT`·`basis`·`generatedBy: server_financial_consistency_guard`·`codes`·`classifications`·`warnings`·`warningIdentities`·`resolvedWarningIdentities`·`revision`·`acknowledgedAt`·`acknowledgedReason`·`evidenceSha256`) — 부분 해소 시 재구성(해소 계산 제거·resolved 보존·revision 증가, FC-08), 전체 해소 시 삭제(FC-09), 클라이언트 초안·기준선의 `financialConsistency` 키 제거(FC-15), 복원은 현재 저장본 대비 유입 판정(FC-16: 무확인 복원 400·확인 복원 200·봉투 RESTORE/restoreOfCorrectionId 보존).
  - **EXT-R6-M01**: `r7b_verify_w.mjs`에 W2-17 비대칭 금액 정상 대조군(정순 기존 8억 40% + 신규 12억 60% = 조달 20억, 역순) 15단언 추가 → `W+W2` **33/33 · 172/172**.
  - **EXT-R6-M05**: 구조화 오류 `code` — reports·power-map disclosure·backfill 3진입점 `STORED_ARRAY_SHAPE_CONFLICT`, `AMBIGUOUS_EXISTING_ITEM`, `ARRAY_CONTRACT_VIOLATION`.
- 회귀: `r6b_verify` **20/20 · 70/70** · `W+W2` **33/33 · 172/172**(HTTP 118) · `r3b_verify` 22/22·104/104 · `r2b_verify` 26/26·111/111 · `F6` 51/51 · `F1` 76/76 · `unit-admin` 358/358 · Chromium **15/15**(console 0, 비루프백 8차단, PNG 3) · **R7B-MUT-01~14 14/14 KILLED**(원복 확인·원복 뒤 FC 16/16·M05 5/5 재통과).

### R7-C — `d03-p2r7-c-rollback-history-20261230/` (`00-R7C-REPORT.md`, `HISTORY-ATTRIBUTION-CONTRACT-APPENDIX.md`, `ROLLBACK-GUARD-OPERATION-CONTRACT.md`, `SCHEMA-CHANGE-PROPOSAL-ADDENDUM-R7C.md`, `FINAL-GATE-MATRIX.json`)
- 대응 지적: `v8.37` **`EXT-R6-13` (BLOCKER)** · **`EXT-R6-14` (BLOCKER)** · **`EXT-R6-12` (MAJOR)** · `EXT-R6-M02` (MINOR)
- 패치 `r7c-from-r6g.patch` (2파일 = `lib/correction-history-snapshot.ts` + 신규 `test/d03-r7c-history-attribution.test.mjs` · 36,785 B · `efb1345c…` · +547/−19 · 라우트·화면·build.mjs 변경 없음). 운영 도구 `scripts/rollback_guard.mjs` (제품 패치 미포함) — toolVersion `r7c-2` · 750줄 · 37,757 B · **`fba2fbd83f2ee2a4482dc504b051f07b5c242182740183117e8bac55a8c63ea5`**.
  - **EXT-R6-13**: 처리 순서 전면 교정 — 신원 확인 → `BEGIN`·`pg_advisory_xact_lock`·`LOCK TABLE ... IN EXCLUSIVE MODE` → 트랜잭션 안 SELECT·분류 → `O_CREAT|O_EXCL(0600)` 백업 기록 → `fsync(파일)`+`fsync(디렉터리)` → 재읽기 검증(바이트·sha256·행·지문) → 백업↔DB 대상 행 대조 → 조건부 UPDATE(`rowCount=1`) → 같은 트랜잭션 잔여 봉투 0·치환값 검증 → `COMMIT` → 별도 연결 외부 재확인. 백업 실패 시 **DB 변경 0**(이번 실행이 만든 파일만 제거), 기존 동명 백업 덮어쓰기 금지(`BACKUP_EXISTS`). 장애 주입: `backup-write-enospc`·`backup-fsync-fail`·`backup-readback-corrupt`·`crash-after-backup`·`crash-mid-update`·`crash-after-commit`(실제 SIGKILL).
  - **EXT-R6-14**: 대상 조회를 트랜잭션 락 안으로 이동(신규 이력 개입 불가·INSERT `55P03` lock timeout) · `restore-backup` **전체 원자성**(불일치·삭제·접수번호 불일치 시 전체 ROLLBACK rc 4, 부분 커밋 0) · **대상 신원 대조**(database·schema·table·schemaFingerprint·`system_identifier`·environment; 불일치 rc 4 `TARGET_IDENTITY_MISMATCH`, DB 무변경) · 멱등 재실행(rc 0, 변경 0) · 삭제 이력 재생성 금지 · 종료코드 0/1/2/3/4.
  - **EXT-R6-12**: `lib/correction-history-snapshot.ts` 행 범위 귀속 계약 — `CorrectionHistoryAttributionStatus(verified/partial/unverified/not_applicable)` · 8 issue 코드(`RECEIPT_SCOPE_MISMATCH`·`DISCLOSURE_SCOPE_MISMATCH`·`RESTORE_TARGET_MISSING`·`RESTORE_TARGET_OUT_OF_VIEW`·`RESTORE_TARGET_FOREIGN_SCOPE`·`RESTORE_TARGET_UNVERIFIED`·`RESTORE_SOURCE_ATTRIBUTION_MISMATCH`·`ROW_IDENTITY_ABSENT`) · 행 신원(id+receiptNo)·범위 접수번호·기대 공시 id·RESTORE 대상 귀속(존재·외부 공시·직접 스냅샷·원천 일치). 실패 시 `restorable=false`·`ATTRIBUTION_MISMATCH`, 복원 `resolve` `unverified` → 기존 라우트 409 `RESTORE_SNAPSHOT_UNVERIFIED` (라우트 무수정). **투명 고지**: 라우트 호출부가 `expectedReceiptNo`·`expectedDisclosureId`·`scopeComplete`·`scopeRows`를 넘기지 않아 운영 조회에서 RESTORE 대상이 최근 50건 밖이면 `partial(RESTORE_TARGET_OUT_OF_VIEW)`로 표기(기존 restorable 계약 유지) — §4.4.
  - **EXT-R6-M02**: `SCHEMA-CHANGE-PROPOSAL-ADDENDUM-R7C.md` — 선택적 CHECK(연산 도메인·EDIT/RESTORE↔대상 링크·`restore_of < id` 선행·원천 도메인·원천/스냅샷 짝·객체 형상)와 읽기 우선순위 명확화. **운영 DDL 미실행**.
- 검증: **RB-01~16(+09b) 17/17**(교정 전 R6-C 가드 1/16 → 15 반례 재현) · **HT-01~08 프로브 8/8**(교정 전 0/8) · HT 단위시험 8/8 · **H-01~14 14/14 · 113/113**(실 PG 55454·실 HTTP 141콜) · **R6C-01~04 4/4 · 34/34**(HTTP 39) · R5-C+R6-C 단위 25/25 · **롤백 호환 `r7c_rollback_legacy_verify` 22/22**(HEAD `2d06f523` 실 dist·R4-G 실 dist로 오인·오염 재현 후 r7c-2 가드 왕복) · **MUT-R7C-01~14 14/14 KILLED**(원복 확인) · `FINAL-GATE-MATRIX.json` G01~G11.

### R7-G — `d03-p2r7-g-final-integrated-20261230/` (`00-R7G-INTEGRATED-REPORT.md`, `FINAL-GATE-MATRIX.json`)
- 통합: 제품 HEAD `2d06f523` 깨끗한 `git archive`(1,440파일) → R6-G 누적 94 → R7-A 5 → R7-B 3 → R7-C 2. 전 단계 `git apply --check` rc 0, **텍스트 충돌 0 · 수동 병합 0 · R7 3패치 겹침 0**. HEAD 대비 변경 **96파일**(신규 2), 추적 **1,491파일**, DDL 0. 격리 후보 commit `ee3f9f18…` · tree `db928b77…` — productRepo(`2d06f523…`/`95eee996…`)와 분리 기록(`results/patch-verification.json`, EXT-R6-02).
- 결합 지문 4값 + 경로 정규화: raw 최초 `66b7ffe8…` / raw 클린 재빌드 `85afbd6a…` / 스탬프 정규화 `66b7ffe8…`(= 최초 raw) / 경로+스탬프 정규화 `c10c06d8…` · 1,789줄 · 212,602 B · `manifest-contract-check allPass true`.
- 정적·빌드: 루트 `tsc --build`·루트/api/admin `tsc --noEmit` 전부 exit 0(0B) · api build **194파일**(commit `ee3f9f1`) · admin build **104파일**.
- 전체 `node --test` (215파일 4분할): **1,516 tests · 1,455 PASS · 59 FAIL · 2 SKIP**(= R6-G 1,490 + 신규 시험 26: ZF 18 + HT 8) — 실패 59건 이름 multiset R6-G와 **diff 0**(신규 0·해소 0). **`--test-force-exit` 미사용**, `check_force_exit_registry.py` ok=true(215=215, errors []). **투명 고지: 배치2에서 그룹 2+3 동시 실행 중 `sanity-invariant-gate` 파일 SIGKILL → 그룹 3 단독 재실행(284/273P/11F/0S, SIGKILL 0) 결과 채택(§4.1)**.
- 실 PG18.7 `DB54` 51파일: **372 tests · 319 PASS · 52 FAIL · 1 SKIP** · **`dart-template 72/72 PASS`** · 57014 0 · deadlock 0 · timedOut 0 · 실패 52건 이름 multiset R6-G와 diff 0 · 시그니처 **날짜정규화 52/52 동일**(strict 51/52 — 1건은 CSV 파일명 날짜 토큰) · 하네스 타이머 unref 70건 · egress 차단 39건 · **서버 로그는 최종 배치 12파일만 보존(§4.2)**.
- 지정 회귀: ZF 18/18 · ZE 18/18 · ZC 18/18 · R5-A 30/30 · ZB/FB 22/22 · ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · parser-root-cause 17/17 · dart-golden 14/14 diff 0 · parse-golden-corpus 3/4(기존) · R5-C 11/11 · R6-C 14/14 · R7-C HT 8/8 · **골든63 changedDocs 0 · changedFields 0**.
- 관리자·통합: `r7b_fc_verify` 16/16·65/65 · `r7b_m05_verify` 5/5·12/12 · `r7b_verify_w` 33/33·172/172(W2-17 포함) · `r6b_verify` 20/20·70/70 · `r3b` 22/22·104/104 · `r2b` 26/26·111/111 · `F6` 51/51 · `F1` 76/76(9·11·14·15·9·6·12) · `unit-admin` 358/358 · H-01~14 14/14·113/113 · R6C-01~04 4/4·34/34 · RB 17/17 · HT 8/8 · **롤백 가드 22/22**.
- Chromium 관리자 종단(실 admin 104파일 + 실 `dist/app.mjs` + 실 PG18.7 55455): **R6-B 15/15**(console 0, 비루프백 8차단) · **이력 25/25**(console 0, 4차단) · **identity 20/20**(console 0, 12차단). 대표 스크린샷 `results/r6b-browser/d03-r6b-admin-02-consistent-saved.png`.
- 변이(최종 단일 트리에서 전수 재실행): **R7-A 19/19 + R7-B 14/14 + R7-C 14/14 = 47/47 KILLED · SURVIVED 0 · ANCHOR_FAIL 0** · 전건 원복(`git diff` 0줄·가드 sha `fba2fbd8…` 동일) · 원복 뒤 클린 재빌드 raw `85afbd6a…` · 스탬프 정규화 = first raw `66b7ffe8…` · 최종 sanity 전건 PASS.
- `FINAL-GATE-MATRIX.json` **G01~G30 30/30 PASS**(`allPass: true`, summary total 30 pass 30 fail 0).
- 경계·정리: `/workspace/dart` HEAD·tree·status 무변경 · 동결 4폴더(R6-G 466 · R7-A 69 · R7-B 439 · R7-C 243) `sha256sum -c` FAILED 0 · 입력 패치 5종 sha 일치 · PG 종료 · **포트 55455 FREE** · `/workspace/.tmp/d03_r7g`(삭제 전 2,157,329,789 B) 삭제 완료 · 운영 DB·외부 수집·실 발송·AI 호출·GitHub 쓰기 0.

---

## 3. v8.37 지적(`EXT-R6`) 해소 매핑

| ID | v8.37 심각도·요지 | 이번 R7 반영 | 대표 증거 | 상태 |
|---|---|---|---|---|
| `EXT-R6-04` | BLOCKER — 직접 조달총액을 서로 다른 라벨의 구성요소처럼 합산 | R7-A 직접 총액 라벨 무시 값 집합 판정(동일 1회·상이 `held-conflict`) · 총액 우선·구성요소 합계는 `crossCheck`만 · 키 정합화 | ZF-01~05·11 · `MUT-R7A-01~07` KILLED · `r7a-from-r6g.patch` | **해소(PASS)** |
| `EXT-R6-05` | MAJOR — 주식 종류와 독립 발행 증권 신원 축약 | R7-A `shareSecurityIdentityOf`·`shareSecurityRelationOf(SAME/OVERLAP/DISTINCT)` · 독립 세부 증권 합산·입도 겹침 합산 금지 | ZF-09~11 · `MUT-R7A-10~12` KILLED | **해소(PASS)** |
| `EXT-R6-06` | MAJOR — 단일 외화·미지원 단위의 확정 가능성 | R7-A `resolveFundingAmountValue`(KRW 지원 5단위만 환산 · 외화 `held-other-currency` · 미지원 `held-unsupported-unit` · 누락 `missing-unit-currency`) | ZF-06~08·17·18 · `MUT-R7A-08·09` KILLED | **해소(PASS)** (함수 단위 방어, E2E 미지원 단위는 null 보류) |
| `EXT-R6-07` | MAJOR — 보완표 부분집합의 동일 사건 승격 위험 | R7-A `supplementAuthorityOf` REPEAT_ONLY(진부분집합·새 가격 없음)/CONFLICT_ONLY(`PRICE_CONFLICT_ONLY`)/UNATTRIBUTED · C1 `subordinatePairs` Map | ZF-12~14 · `MUT-R7A-13~15` KILLED | **해소(PASS)** (C2 경로 종전부터 미적용) |
| `EXT-R6-08` | MAJOR — 조달액·신주 수 집계 잠금 결합 | R7-A `FinancialFieldAuthority` 필드별 권한 · Symbol+간선 인자 · `alignFundingWithFundsItems` 필드별 독립 게이트 | ZF-15~18 · `MUT-R7A-16~19` KILLED | **해소(PASS)** |
| `EXT-R6-09` | MAJOR — 분모 없으면 명시 비율 검사 생략 | R7-B 분모 무관 `investmentRatio>100` 독립 검사(`INVALID_DECLARED_RATIO`) | FC-01 · `R7B-MUT-01` KILLED | **해소(PASS)** |
| `EXT-R6-10` | MAJOR — 금액 비교 범위·양수 분모 선택 | R7-B 분모 우선순위·명시적 0원 구분·시점/통화/소유 `UNVERIFIED_SCOPE`·`MISSING_DENOMINATOR` | FC-03·04·13·14 · `R7B-MUT-02~05` KILLED | **해소(PASS)** |
| `EXT-R6-11` | MAJOR — 선재 경고 비교·확인 저장 근거 | R7-B 경고 업무 신원+multiset 비교 · 서버 소유 확인 표지·부분 해소 재구성·복원 유입 기준선 | FC-05~12·15·16 · `R7B-MUT-06~12` KILLED | **해소(PASS)** |
| `EXT-R6-12` | MAJOR — 봉투 내용과 공시·이력 행 귀속 | R7-C 행 범위 귀속 계약(귀속 상태·8 issue·RESTORE 대상 귀속·`ATTRIBUTION_MISMATCH`) | HT-01~08 8/8 · 단위 8/8 · `MUT-R7C-07~14` KILLED | **부분 해소 — 라우트 호출부 컨텍스트 미연결(§4.4)** |
| `EXT-R6-13` | BLOCKER — 롤백 DB COMMIT 뒤 백업 기록 | R7-C `rollback_guard.mjs` r7c-2: 백업 선행(O_EXCL·fsync·재읽기·대조)→COMMIT · 장애 시 DB 변경 0 | RB-01~08 (post 17/17) · `MUT-R7C-01~06` KILLED | **해소(PASS)** |
| `EXT-R6-14` | BLOCKER — 동시 쓰기 공백·부분 복원 커밋 | R7-C 트랜잭션 락·전체 원자성 복원(rc 4)·대상 신원 대조·멱등·삭제 이력 재생성 금지 | RB-09~16 · 롤백 22/22 · `MUT-R7C-01~06` KILLED | **해소(PASS)** |
| `EXT-R6-02` | MAJOR — 제품 기준선·격리 후보 식별자 혼용 | R7-G `patch-verification.json` productRepo/isolatedCandidate 분리 · `boundary-check.json` 일치 · 본 매니페스트 분리 | `results/patch-verification.json` · G29 | **해소(PASS)** |
| `EXT-R6-03` | MAJOR — DB54 서버 로그 12/51만 보존·전역 timer unref | R7-G 보존 범위·하네스 전용 preload 70건·`--test-force-exit` 미사용 기록 · M03/M04 시각·자원 계상 | `results/db54-failure-signatures-vs-r6g.json` · `results/cleanup.json` · G30 | **고지로 보완 — 서버 로그 12파일 한계 잔존(§4.2)** |
| `EXT-R6-M01` | MINOR — W2-12 동일 금액 fixture 대조군 | R7-B W2-17 비대칭 금액 정상 대조군 15단언 추가 | `W+W2` 33/33·172/172 | **해소(PASS)** |
| `EXT-R6-M02` | MINOR — 이력 스키마 선택적 CHECK·읽기 우선순위 | R7-C `SCHEMA-CHANGE-PROPOSAL-ADDENDUM-R7C.md` (DDL 미실행) | 부록 C · `00-R7C-REPORT.md` §1.3 | **보완(외부 재확인 대기)** |
| `EXT-R6-M03` | MINOR — 정리 완료 근거 시각 순서 | R7-G `cleanup.json` timeline(측정 ≤01:51:47 → 정리 01:52:44 → 매트릭스 01:53대) | `results/cleanup.json` · G30 | **해소(PASS)** |
| `EXT-R6-M04` | MINOR — 임시 공간 상한 해석 | R7-G 삭제 전 실측 2,157,329,789 B 및 항목별 계상 | `results/resource-accounting-pre-cleanup.json` · G30 | **해소(PASS)** |
| `EXT-R6-M05` | MINOR — 비배열 오류 코드·메시지 기계 처리 경계 | R7-B 구조화 오류 `code`(`STORED_ARRAY_SHAPE_CONFLICT`·`AMBIGUOUS_EXISTING_ITEM`·`ARRAY_CONTRACT_VIOLATION`) | M05 5/5·12/12 · `R7B-MUT-13·14` KILLED | **해소(PASS)** |
| `EXT-R6-01` | MAJOR — 독립 바이트 무결성·타 루트 재현 | 외부 감사 측 재검증 항목(게시 단계 커밋 고정 raw 1,669파일 전수 HTTP 200·SHA-256 검증 기록) · 타 루트 교차 재현은 미실시·3계층 지문 경로 의존성 공개 | `00-R7G-INTEGRATED-REPORT.md` §10.6 · `results/fingerprint-separation.json` | **외부 재검증 대기(공개)** |
| `EXT-R6-15` | MAJOR — 기존 변이 122건 미재실행·영향도 미갱신 | 이번 R7-G도 미재실행(신규 47건만 전수 재실행) | `00-R7G-INTEGRATED-REPORT.md` §6.3·§10.5 | **미해소·공개(§4.3)** |

---

## 4. 투명 공개 — 재실행 · 보존 한계 · 미연결 · 필수 안내

감사가 과대평가되지 않도록, **하지 않은 것과 제한된 것을 먼저** 적습니다.

### 4.1 전체 `node --test` 그룹 3 OOM 재실행 1건

- 배치2에서 그룹 2+3을 동시 실행했을 때(4 GB RAM) `sanity-invariant-gate.test.mjs` 파일 프로세스가 95.6s 후 `SIGKILL`되어 **파일 수준 1건 실패**로 기록됐습니다.
- 그룹 3을 **단독 재실행** → **284 tests · 273 PASS · 11 FAIL · 0 SKIP · SIGKILL 0**으로 R6-G와 동일 결과를 확보했습니다. 최종 로그는 단독 재실행분이며, 실패 59건 이름 multiset diff·registry 검사는 이 최종 로그 기준입니다. 그룹 0+1 동시 실행은 영향이 없었습니다.
- 최종 합계 **1,516 tests · 1,455 PASS · 59 FAIL · 2 SKIP** (신규 시험 26건 = ZF 18 + HT 8, 전부 로그 존재·누락 0).

### 4.2 DB54 서버 로그 보존 12파일 한계 · 타이머 하네스

- DB54 배치 러너가 tag당 `postgres-server.log` 1개를 덮어써 **최종 배치(12파일) 서버 로그만 보존**합니다. 그 로그에서 `57014` **0** · `deadlock` **0** · `ERROR` **0** · `FATAL` 1(pg_ctl fast stop 정상 종료 `57P01`). 나머지 39파일은 51개 TAP 로그 전수에서 `57014`/`deadlock` 문자열 **0건** · `timedOut` **0**으로 확인했으나 **서버 로그 원문 증거는 없습니다**.
- 전체 `node --test`·DB54 배치 모두 **`--test-force-exit` 절대 미사용**. DB54 배치 러너는 `dist/app.mjs` 모듈 로드 시 생성되는 60초 이상 장수명 타이머만 `unref()`하는 하네스 전용 preload(`scripts/r5g_timer_unref.mjs`)를 썼습니다 — unref 기록 **70건**(`setTimeout 90000ms` 28 · `setInterval 600000ms` 28 · `setTimeout 약 600000ms` 14, `logs/db54-timer-unref.jsonl`). 시험을 건너뛰지 않으며 제품 소스 무수정.
- DB54 실패 시그니처 **strict 51/52** — 1건은 `admin-events` 재처리 이력 CSV 다운로드 파일명의 날짜 토큰(`2026-12-29`→`2026-12-30`, 자정 경과)뿐이며 날짜 정규화 시 **52/52** R6-G와 동일합니다.
- 비루프백 egress 차단 기록: DB54 로그 중 `*.egress.jsonl` 합계 **39건**(실제 외부 연결 0).

### 4.3 기존 변이 미재실행 (EXT-R6-15 공개)

- 이번 R7-G에서 재실행한 변이는 **신규 47건(R7-A 19 + R7-B 14 + R7-C 14) 전부뿐**입니다. 이전 라운드 변이(R5-D/R5-G/R6-A~C — R6-G 매트릭스 RERUN_REQUIRED 122건 포함)는 각 라운드 실측을 승계하며 **재실행하지 않았고**, 127건 변이 영향도 매트릭스도 R7 변경 파일에 대해 재산출하지 않았습니다.

### 4.4 R7-C 라우트 호출부 컨텍스트 미연결 권고 (EXT-R6-12 범위 한계)

- R7-C는 파일 경계(`routes/admin/*`는 R7-B 영역)에 따라 **라우트 호출부를 수정하지 않았습니다**. 현재 라우트는 `describe(rows, { expectedSource })`만 넘기고 `expectedReceiptNo`·`expectedDisclosureId`·`scopeComplete`·`scopeRows`를 넘기지 않습니다.
- 행 신원(`id`·`receiptNo`)과 범위 접수번호 균일성은 상시 검증되지만, **운영 조회에서 RESTORE 대상이 최근 50건 밖이면 `partial(RESTORE_TARGET_OUT_OF_VIEW)`로 표기**되며 기존 계약(`restorable`)을 유지합니다. HT-04(대상 부재)·HT-05(외부 공시)·HT-06(원천 불일치)의 엄격 차단은 범위 컨텍스트가 주어진 호출(단위·프로브 시험)에서 동작합니다.
- **후속 라우트 작번 권고(호출부 2줄 연결)**: `describe(rows, { expectedSource, expectedReceiptNo: report.receiptNo, expectedDisclosureId: report.id, scopeComplete: rows.length < 50 })` 및 `resolve(targetRow, { …같은 범위 사실, scopeRows: 목록 })` — `HISTORY-ATTRIBUTION-CONTRACT-APPENDIX.md` §5.

### 4.5 롤백 가드 필수 안내 (운영 필수)

- **무DDL 봉투 v2 행이 남아 있는 동안 R5-C/R6-C/R7-C 경계를 넘어 이전 코드로 내려가면 안 됩니다.** R7-C 보고서 §1.1·`ROLLBACK-GUARD-OPERATION-CONTRACT.md`(부록 B) 기준으로 불가피한 롤백 시 **반드시** 운영 도구 `scripts/rollback_guard.mjs`(r7c-2, sha256 `fba2fbd8…`, 제품 패치 미포함)로 다음 절차를 따릅니다(실 PG18.7 롤백 호환 22/22 PASS):
  1. `node scripts/rollback_guard.mjs --dsn <DSN> --module <api>/dist/lib/correction-history-snapshot.mjs --pg-module <api>/package.json --mode check` → 봉투 잔존 시 **rc 2 차단**
  2. `--mode downgrade --backup <새 파일 경로>` → 락 안 분류·**백업 선행(O_EXCL 0600·fsync·재읽기 검증·DB 대조)** 후 조건부 UPDATE·COMMIT. 비신뢰 행은 기본 **rc 3 차단**(대체 초안 있는 행만 `--allow-untrusted`), 기존 백업 덮어쓰기 거부(`BACKUP_EXISTS`)
  3. 이전 코드 배포
  4. `--mode restore-backup --backup <파일>` → 대상 신원 대조·**전체 원자성**(불일치 시 전체 ROLLBACK rc 4) 복원, 전부 복원된 상태 재실행은 멱등 rc 0
- 가드의 락은 실행 중에만 유효하므로 커밋 후~구버전 전환 완료 전 구간의 쓰기 중지는 운영 절차가 담당합니다. R6-C v1 백업은 `UNSUPPORTED_BACKUP_VERSION` rc 4로 거부됩니다.

### 4.6 그 밖의 한계·승계

- **기존 상태 승계** — 전체 `node --test` 59 FAIL · DB54 52 FAIL(비게이트 11파일) · `parse-golden-corpus` 3/4(스냅샷 불일치 88건)는 R6-G 기준선과 동일하며 변경하지 않았습니다.
- **3계층 지문의 경로 의존성** — api dist 58파일이 빌드 루트 절대경로(`/workspace/.tmp/d03_r7g/dart`)를 포함합니다. 권위 값은 2계층 스탬프 정규화 = 최초 raw(`66b7ffe8…`), 3계층 경로+스탬프 정규화 = `c10c06d8…`(contract allPass true). 다른 루트로의 교차 재현은 하지 않았습니다.
- **스크립트 사본 조정** — R6-G 산출 스크립트를 경로(`/workspace/.tmp/d03_r7g`)·포트(`55455`)·role/db(`r7g_test`)로 치환해 사용했고, `fp_separation_r6g.py` 태그 참조(p0→r7c)·`manifest_contract_check_r6g.py` 기대 줄 수(1,787→1,789)·소스 수(1,489→1,491)·schema를 R7-G 기준으로 갱신했습니다. `r6b_run.py`는 R7C/R7B/R6C 환경변수(`R7C_GUARD` 등) 전달 1곳 확장. 제품 코드·제품 시험 파일은 무수정.
- **R7-A 범위 메모** — ZF-08의 통화 KRW·미지원 단위와 ZF-17·18은 함수 단위 재현(E2E는 미지원 단위 라벨이 `OTHER`로 분류되어 `fundingAmount=null` 보류). ZF-01/02 등 13건은 실제 판독기 종단으로 재현. 보완표 종속 규칙(EXT-R6-07)은 C1 경로에만 존재(C2는 종전부터 `compareEventIdentity`만 사용). R7-A 단독 라운드에서는 admin 빌드·시험을 별도 실행하지 않음(R7-G 통합 라운드가 실측).
- **R7-B 범위 메모** — `routes/admin/*` 3파일만 수정. 선재 모순 정책(R6B-10: 새로 유입한 모순만 기본 거부) 유지. 외화·공동 소유 양수 투자액의 확정 비교는 보수적으로 `UNVERIFIED_SCOPE`(400·ack 필요). 복원 기준선은 현재 저장본 대비 유입 판정(FC-16). R6-B 레거시 확인 표지(status+basis)는 호환 인정 후 다음 저장 때 새 계약으로 재구성.
- **R7-C 범위 메모** — 무결성 씰·귀속 계약은 비밀키 없는 SHA-256 해시(운영자 권한 악의 위조 방어는 HMAC/서명 등 별도 통제 대상). R7-C 단독 게이트는 전체 `node --test`·DB54 전체·admin Chromium을 재실행하지 않았고(순수 함수 추가), R7-G 통합 라운드가 실측했습니다. UI 복원 안내 문구 개정은 파일 경계 밖이라 권고 유지(`artifacts/dart-admin/src/pages/reports/detail.tsx`). `EXT-R6-M02`는 제안 보완만(DDL 미실행).
- **운영 반영 없음** — 제품 저장소·GitHub·CI·배포·운영 DB는 건드리지 않았습니다(제품 쓰기 0, 운영 반영은 별도 승인 사항).

---

## 5. 감사 요청 사항 (v8.38)

아래 관점에서 독립 검토 의견을 부탁드립니다. (권고·지적·질문 전부 환영)

1. **무결성**: §1의 해시가 실제 파일과 일치하는지, `SHA256SUMS.txt` 비순환 검증(69/439/243/911)이 통과하는지, 최종 단일 지문 raw 최초 `66b7ffe8…`·raw 클린 재빌드 `85afbd6a…`·스탬프 정규화 `66b7ffe8…`·경로+스탬프 `c10c06d8…`를 매니페스트에서 재계산해 일치하는지, 1,789줄 매니페스트 계약(`manifest-contract-check.json`)이 재현되는지.
2. **게이트 주장 대비 증거**: `FINAL-GATE-MATRIX.json`의 G01~G30 각 수치(96파일·추적 1,491·api dist 194·admin dist 104·전체 1,516건 1,455P/59F/2S·DB54 319P/52F/1S·dart-template 72/72·ZF 18/18·ZE 18/18·ZC 18/18·R5-A 30/30·FC 16/16·M05 5/5·W+W2 33/33·H 14/14·113/113·R6C 4/4·34/34·RB 17/17·HT 8/8·rollback 22/22·unit-admin 358/358·F1 76/76·F6 51/51·변이 47/47 KILLED)가 같은 폴더 `results/`·`logs/` 증거 파일과 대응하는지, 과장·누락이 없는지.
3. **R7-A·R7-B·R7-C 각 트랙의 교정이 v8.37 지적(`EXT-R6-04~14`·M01·M02·M05)을 실제로 닫는지.** 특히 R7-A의 직접 총액 값 집합·증권 신원·통화·보완표 권한·필드별 권한, R7-B의 분모·범위 상태·경고 신원·서버 소유 확인 표지, R7-C의 백업 선행·동시 쓰기 락·전체 원자성 복원·귀속 계약이 타당한지, `§4.4`의 라우트 호출부 미연결이 남긴 실질 위험이 무엇인지.
4. **§4의 투명 공개(그룹 3 OOM 재실행 1건, DB54 서버 로그 최종 12파일 한계·타이머 unref, 기존 변이 미재실행·EXT-R6-15, R7-C 라우트 2줄 컨텍스트 미연결 권고, 롤백 가드 필수, 기존 상태 승계, `approval_issued=false`)의 분류가 정직하고 타당한지**, 누락된 잔여 결함·위험이 있는지.
5. **통합 패치(96파일)의 적용 결과·최종 지문이 재현 가능한지**, 운영 반영 전 추가로 필요한 검증이 무엇인지. (참고: `EXT-R6-01`·`EXT-R6-15` 는 외부 재검증·미재실행 공개 항목이며, 후속 우선순위 제안을 환영합니다.)

**보고서 형식 (요청)**: 기존처럼 **상세한 기술 감사 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성**해 주시고, **맨 마지막에 기계 검증용 요약 JSON 블록 하나(`approval_issued: false`)를 붙여** 주세요.

예시(마지막 블록):

```json
{
  "case_id": "D03-P2R7-FINAL-AUDIT-001",
  "audit_round": "v8.38",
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
- **이 감사 팩** (`d03-p2r7-audit-pack-20261230/`):
  - `00-CASE-MANIFEST.json`
  - `01-AUDIT-REQUEST.md` (이 문서)
  - `SHA256SUMS.txt` (위 2파일 비순환 체크섬)
- **증거 4폴더**: `d03-p2r7-a-finance-identity-20261230/` · `d03-p2r7-b-admin-consistency-20261230/` · `d03-p2r7-c-rollback-history-20261230/` · `d03-p2r7-g-final-integrated-20261230/`
- 커밋 고정 예: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/d03-p2r7-audit-pack-20261230/00-CASE-MANIFEST.json`
- `d03-p2r7-audit-pack-20261230/00-CASE-MANIFEST.json` 의 `entry_files[].raw`에는 모든 핵심 진입 파일의 커밋 고정 raw 링크(`<COMMIT_SHA>` 자리표시자)가 들어 있습니다. `tree` 링크가 아니라 raw 링크를 사용해 주세요.

`<COMMIT_SHA>`에는 `hk` 전달 메시지의 40-hex 커밋 SHA를 사용해 주세요(증거 4폴더 + 감사 팩이 모두 같은 커밋). 커밋은 자기 자신의 SHA를 담을 수 없으므로 이 문서와 매니페스트에는 자리표시자만 있습니다.

---

## 8. 체크섬

- `SHA256SUMS.txt`는 `00-CASE-MANIFEST.json`과 `01-AUDIT-REQUEST.md` 2파일을 나열하며 자기 자신은 제외합니다.
- 검증: `cd d03-p2r7-audit-pack-20261230 && sha256sum -c SHA256SUMS.txt` → **2/2 OK**
- 각 증거 폴더도 같은 방식으로 검증합니다 (`cd <folder> && sha256sum -c SHA256SUMS.txt`; **69 / 439 / 243 / 911** 항목).
- 감사 팩 3파일: `00-CASE-MANIFEST.json` · `01-AUDIT-REQUEST.md` · `SHA256SUMS.txt`.
