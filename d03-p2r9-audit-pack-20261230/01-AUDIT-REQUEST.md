# D-03 P2-R9 최종 감사 요청서 — 외부 독립 기술감사 v8.40

- **case_id**: `D03-P2R9-FINAL-AUDIT-001`
- **선행 케이스**: `parent_case: D03-P2R8-FINAL-AUDIT-001` · `parent_d03_commit: f37c342b85a4f0f3902c66ce9f41900fbcc72709` (v8.39 감사 대상 패키지)
- **이 커밋의 git 부모**: `a5ca83bafc0114a5dc1514fa08c642cdf176cada` — `rhk103/DART-` 현 `main` HEAD(IAAS BRIDGE-01-R4 Pilot-014 게시 커밋). 두 D-03 게시 커밋(f37c342b…→이 커밋) 사이의 이 커밋은 이 패키지와 무관한 IAAS 전용 폴더(`iaas-bridge-01-r4-pilot-014/`, 38파일) 추가분이며, 이번 단일 커밋의 **1,904파일은 전부 `d03-p2r9-*` 경로**입니다(IAAS 항목 0).
- **작성**: 2026-12-30 (Asia/Seoul) — `generated_at_utc`·`generated_at_kst` 실측 시각은 `00-CASE-MANIFEST.json`에 있습니다(실제 시스템 시계 자동 기록).
- **상태**: **`approval_issued: false`** — 이 문서는 외부 독립 기술감사 `v8.40`에 대한 **감사 의견 요청서**이며, 어떤 승인서·합격 판정도 아닙니다.
- **격리**: `d03_only: true` · `iaas_mixed: false` — 이 감사 팩과 증거 4폴더는 **`D-03` 전용**이며 `IAAS` 자료·코드·폴더와 완전히 분리돼 있습니다(같은 커밋에 IAAS 항목 0).
- **저장소**: `rhk103/DART-` (공개) · **이 감사 팩 경로**: `d03-p2r9-audit-pack-20261230/`
- **단일 커밋**: 이 감사 팩 3파일과 증거 4폴더(합 **1,901파일**)가 **같은 단일 커밋**에 추가됩니다(총 **1,904파일**). 커밋 40-hex SHA는 `hk` 전달 메시지에 있으며, 아래 모든 경로(`<COMMIT_SHA>` 치환)에 사용합니다.

---

## 0. 자기완결 안내 — 이 요청서만으로 감사를 시작하는 방법

1. **커밋 고정 raw URL 템플릿**: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/{path}`
   - 예: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/d03-p2r9-audit-pack-20261230/00-CASE-MANIFEST.json`
   - `main` 최신은 쓰지 말고 반드시 hk 전달 메시지의 `<COMMIT_SHA>`로 고정해 주세요.
2. **기계 판독 매니페스트**: `d03-p2r9-audit-pack-20261230/00-CASE-MANIFEST.json` — 4폴더 핵심 진입 파일의 경로·바이트·SHA-256·raw 경로, 폴더별 파일 수·총 바이트, 최종 단일 지문(4값), 기준선·격리 후보 식별자, v8.39 지적 해소 매핑, 승인 상태, 투명 고지, 생성 시각(UTC·KST).
3. **무결성 확인**: 각 폴더의 `SHA256SUMS.txt`(자기 자신 제외 비순환)로 폴더 전 파일을 검증합니다.
   - `cd <folder> && sha256sum -c SHA256SUMS.txt` (항목 수 **77 / 369 / 69 / 1,382**)
4. **감사 팩 자체 체크섬**: `d03-p2r9-audit-pack-20261230/SHA256SUMS.txt` — `00-CASE-MANIFEST.json`·`01-AUDIT-REQUEST.md` 2파일 수록, `SHA256SUMS.txt` 자신은 제외(비순환), `sha256sum -c` **2/2 OK**.

---

## 1. 최종 단일 지문과 기준선

| 항목 | 값 |
|---|---|
| **최종 단일 지문 (raw, 최초 선동결 빌드)** | **`0b5a00b90c7c383f46cb706ae1ada0dbba49d54bec4cb87b99b8bca1d630d1e9`** |
| **최종 단일 지문 (raw, 클린 최종 재빌드)** | **`bcce74d50c232a2201e1916dab7282183fcbeb6f49851c7d1d74d87c26e74917`** |
| **최종 단일 지문 (스탬프 정규화)** | **`0b5a00b90c7c383f46cb706ae1ada0dbba49d54bec4cb87b99b8bca1d630d1e9`** — = 최초 raw와 일치(194/194) |
| **최종 단일 지문 (경로+스탬프 정규화)** | **`1d35c4001376e962bc96293e6ac4603db0851034f9ced2bc530a4f3a36941096`** |
| 지문 정의 | `results/final-single-fingerprint-{first,final,normalized,pathstamp-normalized}.manifest.sha256` 파일의 SHA-256. 각 매니페스트는 소스 트리 추적파일 1,495 + api dist 194 + admin dist 104 = **1,793줄**(213,117 B)의 정렬된 `sha256  path` 목록 |
| raw ↔ 스탬프 정규화 차이 | raw 최초 `0b5a00b9…` ↔ raw 클린 최종 `bcce74d5…`의 차이는 **api dist 3파일**(`app.mjs`·`index.mjs`·`routes/health.mjs`)의 빌드 스탬프 2토큰(`version=YYYYMMDD-HHMM`, `buildTime=ISO8601+09:00`)뿐 → 스탬프 정규화 후 **194/194 일치**, 결합 정규화 = 최초 raw. 최초 빌드 스탬프 `version=20261230-1342 commit=b2e3ffe buildTime=2026-12-30T13:42:17+09:00` · 클린 최종 `version=20261230-1413 commit=b2e3ffe buildTime=2026-12-30T14:13:31+09:00` |
| **first/final 정의 · EXT-R8-15 이행** | 최초 클린 빌드(13:42:17) 직후 **13:42:44** 첫 명령으로 `first` 매니페스트 4종을 **선동결**하고 api/admin dist를 **읽기전용 사본** `dist-first-frozen/`(`chmod -R a-w`)으로 동결했습니다. 전체 `node --test`·골든63·DB54·지정/PG/HTTP 회귀·Chromium 3종은 **전부 이 first 산출물**에서 실행했고, 변이 48건은 그 뒤에만 실행했습니다. 원복 뒤 클린 재빌드 2회(14:13:26 → 14:13:31) → `final` 매니페스트(14:13:40). 동결 사본 무결성 재확인(14:16:57): api 194/admin 104 `unchangedFromFirstManifest: true`, 불일치 0 (`results/first-frozen-integrity.json`). |
| 3계층(경로+스탬프 정규화) | api dist **58파일**의 빌드 루트 절대경로 토큰(`/workspace/.tmp/d03_r9g/dart`)을 `<BUILD_ROOT>`로 치환 + 스탬프 2토큰 정규화(admin dist 경로 의존 0). `manifest-contract-check.json` **allPass true · errors []** |
| 소스 트리 지문 (1,495파일) | **`42a47c0ecf0dc472d962cb995a3588759e6872bc78403d26fc17e9998935941d`** (`results/source-files-final.sha256`, 181,035 B, first=final) |
| api dist 지문 (194파일) | 최초 raw `7b727874d1a823c1506adfb77b6357df020eebc6838423324a5d479796c83c20` · 클린 최종 raw **`9c4b3de842551f75e7bcc32af09dee5d739282325254acce30c99da357bbbda3`** (`results/api-dist-files-final.sha256`) — R8-G와 동일 194파일 |
| admin dist 지문 (104파일) | **`48f0ac02dd6f90942a48b5869b761fc8e473fa74d3a96ae052e4726be2c0b02a`** (`results/admin-dist-files-final.sha256`, first=final, R5-G~R8-G 값과 동일) |
| **최종 누적 패치 (HEAD → 최종 R9-B 저장소)** | `d03-p2r9-g-final-integrated-20261230/cumulative-r9-from-head.patch` — **100파일** · 2,124,074 B · **`9135b494155884db17b3944b91e39fb00965e5782b79948eb555e87845199714`** |
| R8-G 기준 델타 패치 (R8-G → 최종 R9-B 저장소) | `d03-p2r9-g-final-integrated-20261230/r9-delta-from-r8g.patch` — **5파일** · 114,646 B · **`ba27aff82f688e3782b00f3763d7e95dd642aac1553fa82e743dc26dafa98dc7`** |
| R9-A 단독 패치 (R8-G → R9-A) | `d03-p2r9-a-finance-scope-20261230/r9a-from-r8g.patch` — 2파일 · 51,364 B · `2ce8385a04b2cda9595b79ff586a36d039fe3e4269b4fd8d364fd561cd0910d1` |
| R9-B 단독 패치 (R8-G → R9-B) | `d03-p2r9-b-powermap-restore-20261230/r9b-from-r8g.patch` — 3파일 · 63,282 B · `8a7922b73b3a33600ca48abc8726a561c7d3a7a44538ad4fa4529a733cc24d46` |
| R9-C 단독 패치 (r8c-1 가드 → r9c-1 가드) | `d03-p2r9-c-rollback-contract-20261230/r9c-from-r8g.patch` — 1파일(`scripts/rollback_guard.mjs`) · 38,699 B · `c35f46120d0369c685b8595843659af8e56b9525822a4265ade54013f89163a5` |
| 입력 R8-G 누적 패치 (HEAD → R8-G) | `d03-p2r8-g-final-integrated-20261230/cumulative-r8-from-head.patch` — 99파일 · 2,057,631 B · `4d9373b8eabf624d94f8172ca7570d3281dbc666aef9875318ef1f5e19f6f3d4` (R8 게시물 `f37c342b…`의 동결 입력, 무수정) |
| 운영 도구 (제품 패치 미포함) | `d03-p2r9-c-rollback-contract-20261230/scripts/rollback_guard.mjs` — toolVersion **`r9c-1`** · 76,379 B · 1,370줄(LF) · **`dcbb8f84abd8310d8397d05cce0128e658bcfb2ffd11bfca3163dfaeb4fc523b`** (기준 `r8c-1`: 62,137 B · 1,181줄 · `34db540ec593d2ce5b0a8a120f4d5a56bef6e4d187f091547d9f750aaa04e3a5`) |
| **제품 기준선 (읽기 전용)** | `rhk103/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` · tree `95eee996c889d0c798efe51148efaf2d13bf49b8` — **이 게시 작업으로 변경 0** (`product_baseline`) |
| **격리 통합 후보 (R9-G)** | commit `b2e3ffec8a46c6a5fd2e48170ede8b2e7e816ef6` · tree `d1cab9cdfec8e688d70c3ebf43c1f40a0a7b7454` · 추적 1,495 · HEAD 대비 100파일 · R8-G 대비 5파일 (`isolatedCandidate` — `results/patch-verification.json`·`FINAL-GATE-MATRIX.json`; **EXT-R6-02 분리 기록**) · R9-B 단독 격리 후보 `26b1f9b1…`/tree `5eb5be6f…` |
| 승인 상태 | **`approval_issued: false`** (기술 승인·제품 반영·릴리스 승인 없음) |

**지문 재계산 방법**: `results/final-single-fingerprint-final.manifest.sha256` 파일을 받아 `sha256sum` → `bcce74d5…`이어야 합니다. 최초 선동결 매니페스트(`…-first.manifest.sha256`)와 스탬프 정규화 매니페스트(`…-normalized.manifest.sha256`)의 `sha256sum` → `0b5a00b9…` (= 최초 raw). 경로+스탬프 정규화 매니페스트(`…-pathstamp-normalized.manifest.sha256`) → `1d35c400…`. 매니페스트는 소스(무접두) + `api-dist/` + `admin-dist/` 경로의 1,793줄(213,117 B)이며 `manifest-contract-check.json` **allPass true · errors []**입니다.

**패치 적용 확인(보고서 기록)**: `cumulative-r9-from-head.patch`는 제품 HEAD `2d06f523`의 깨끗한 `git archive`에서 `git apply --check` rc 0 → 적용 후 `diff -rq` 0줄. `r9-delta-from-r8g.patch`는 깨끗한 R8-G에 같은 방식으로 `diff -rq` 0줄(바이트 114,646 = 51,364+63,282 정확히 일치). `r9c-from-r8g.patch`는 깨끗한 R8-G+기준 가드(`r8c-1`)에 적용해 `dcbb8f84…` 바이트 동일. 통합 순서는 HEAD archive(1,440) → R8-G 누적(99) → R9-A(2) → R9-B(3) + 운영 가드 r9c-1, 텍스트 충돌 0 · 수동 병합 0 · **R9 3패치 파일 집합 교집합 0**(R9-A `parse/financial-fact-identity.ts` + 신규 ZH 시험 · R9-B `routes/admin/power-map.ts`·`routes/admin/shared.ts` + R8-B 시험 · R9-C 저장소 밖 `scripts/rollback_guard.mjs`). 최종 추적 **1,495파일**, HEAD 대비 변경 **100파일**(R8-G 99 ∪ R9 저장소 5파일 중 4파일은 R8-G 기변경 파일 + 신규 1파일; 삭제 0), DDL·SQL 마이그레이션 변경 **0**. 신규 1파일: `artifacts/api-server/test/d03-r9a-finance-scope-zh.test.mjs`.

---

## 2. 4폴더 구성과 핵심 결과 요약

| # | 폴더 | 트랙 | 파일 수 | 바이트 | SHA256SUMS | 판정 |
|---:|---|---|---:|---:|---|---|
| 1 | `d03-p2r9-a-finance-scope-20261230` | **R9-A** — 신주 수 범위·복합 종류 겹침·단가 의미 교정 · ZH-01~18 (`EXT-R8-02·03·03B`) | 78 | 1,347,470 | 77/77 OK (`6c5ba28e…`) | PASS |
| 2 | `d03-p2r9-b-powermap-restore-20261230` | **R9-B** — power-map RESTORE 귀속 연결 · 관리자 금융 정합성 경계 · R9B-01~15 (`EXT-R8-08·06·04·05`) | 370 | 10,586,648 | 369/369 OK (`76273ab8…`) | PASS |
| 3 | `d03-p2r9-c-rollback-contract-20261230` | **R9-C** — 롤백 가드 COMMIT 판정·restore 의미 분리·사후 재대조 신원 결박 · RB-35~55 (`EXT-R8-09·10·11·M02`, 부록 A `EXT-R8-07`) | 70 | 875,259 | 69/69 OK (`c8eff209…`) | PASS |
| 4 | `d03-p2r9-g-final-integrated-20261230` | **R9-G** — 최종 단일 지문 통합 + 선동결 · 실 PG18.7 DB54 · 변이 48건 전수 · `FINAL-GATE-MATRIX.json` G01~G34 | 1,383 | 30,123,503 | 1,382/1,382 OK (`92c2f060…`) | COMPLETED |
| | **증거 4폴더 합계** | | **1,901** | **42,932,880** | **1,897항목** | |

폴더별 `SHA256SUMS.txt` 항목 수는 **77 / 369 / 69 / 1,382**(합 1,897, 자기 제외 비순환)이며 게시 전 `sha256sum -c` 전건 OK를 확인했습니다. 각 폴더의 자세한 내용은 첫 번째 진입 파일(`00-R9A-REPORT.md` / `00-R9B-REPORT.md` / `00-R9C-REPORT.md` / `00-R9G-INTEGRATED-REPORT.md`)에 있습니다.

### R9-A — `d03-p2r9-a-finance-scope-20261230/` (`00-R9A-REPORT.md`, `r9a-from-r8g.patch`, `results/*.json`)
- 대응 지적: `v8.39` **`EXT-R8-02` (BLOCKER)** · **`EXT-R8-03` (MAJOR)** · **`EXT-R8-03B` (MAJOR)** — `parse/*` 3건만 교정(1안 확정). `EXT-R8-04`·`EXT-R8-05`(둘 다 `shared.ts` 소재)는 `shared.ts` 단독 소유자 R9-B로 이관(부록 A에 반례 분석만 기록).
- 교정 전 반례 재현: R8-G 소스+ZH 시험 **18시험 중 14 FAIL / 4 PASS**(PASS 4건은 대조군 ZH-10·12·13·18, `logs/test-d03-r9a-zh-prefix.log`) → 교정 후 **ZH-01~18 18/18 PASS · ZG 15/15 PASS**.
- 구조 교정 `r9a-from-r8g.patch` (2파일 = `parse/financial-fact-identity.ts` +224/−30 · 신규 `test/d03-r9a-finance-scope-zh.test.mjs` 27,324 B · 51,364 B · `2ce8385a…` · DDL 0):
  - **EXT-R8-02 (BLOCKER)**: 보통주식 100,000 + 제1종 300,000 + 제2종 200,000 + 기타주식(상위 합계) 500,000 → 교정 전 `resolved` 500,000(보통주식 소실) → 교정 후 **600,000** · `crossCheck` total 500,000 = componentSum 500,000 · matched true. `resolveShareComponents()` 의 "첫 TOTAL 하나만 합산" 분기 삭제 → 연결 요소별 기여액 `contributions[]` 후 `checkedSafeIntegerSum(기여액 합)` 검사, `parentChecks[]` 전건 보존 → `crossChecks[]`, 24순열 동일, 복수 독립 상위 합계 700,000·교차검증 2건, 전체 합계만 안전 정수 초과 → `held-unsafe-integer`·`value:null`·`unsafe-integer-sum`.
  - **EXT-R8-03 (MAJOR)**: 복합 라벨 `제1종·제2종 우선주식`을 범위 라벨로 분류(`isCompositeShareClassLabel`) · `shareSecurityRelationOf()` 번호 집합 부분 교집합 → **`OVERLAP`** → `held-conflict / share-granularity-overlap-unproven`(동값 반복 1회 200,000) · 같은 번호 집합 나열 순서 차이 → `UNKNOWN` 교환 대칭 · 복합 라벨이 세부 합과 정확히 일치할 때만 `TOTAL` 교차검증(500,000), 불일치 400,000 보류.
  - **EXT-R8-03B (MAJOR)**: `ISSUE_PRICE` 를 신주 수 그룹에서 분리 → `resolvePriceComponents()` 신설 — 단가 비가산: `우선주식` 5,000 ↔ 세부 2,000·3,000에서 `TOTAL` 오표시 제거 → `UNKNOWN`·세부 `COMPONENT`·단가 그룹 TOTAL 0건, 포괄 `기타주식` 5,000도 `UNKNOWN`, 독립 증권별 `COMPONENT`·같은 신원 반복 `REPEATED_EVIDENCE`, 최종 발행가 계약 종전 경로 유지(ZH-18 종단).
- 사후: ZH 18/18 · ZG 15/15 · ZF 18/18 · ZE 18/18 · ZC 18/18 · R5-A 30/30 · ZB/FB 22/22 · ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · parser-root-cause 17/17 · dart-golden 14/14 diff 0 · parse-golden-corpus 3/4(기존 스냅샷 불일치 88 동일) · R5-C 11 · R6-C 14 · R7-C 8 · R8-C 11 · 실공시 골든63 **changedDocs 0 · changedFields 0** · 전체 `node --test` **1,569 tests · 1,499 PASS · 59 FAIL · 11 SKIP**(신규 실패 0, 실패 이름 multiset R8-G와 diff 0) · 신규 변이 **20/20 KILLED**(MUT-R9A-01~20, 원복 sha `0edfab8d…` 동일).

### R9-B — `d03-p2r9-b-powermap-restore-20261230/` (`00-R9B-REPORT.md`, `r9b-from-r8g.patch`, `results/*Json`, `results/r6b-browser/` PNG, `scripts/*`)
- 대응 지적: `v8.39` **`EXT-R8-08` (MAJOR)** · **`EXT-R8-06` (MAJOR)** · **`EXT-R8-04` (BLOCKER, 이관)** · **`EXT-R8-05` (MAJOR, 이관)** — 4건 전부.
- 패치 `r9b-from-r8g.patch` (3파일 = `routes/admin/shared.ts` (+445/−121) · `routes/admin/power-map.ts` (+56/−3) · `test/d03-r8b-admin-financial-scope.test.mjs` (+32/−4, R8B-03 기대값 갱신) · 63,282 B · `8a7922b7…` · 533+/128− · DDL 0). `parse/*`·`reports.ts`·`lib/correction-history-snapshot.ts`·`scripts/rollback_guard.mjs` 무수정.
- 패치 전/후(실 PG18.7 55459 · 실 HTTP · 실 `dist/app.mjs`): 신규 `r9b_verify` **1/15 · 11/42** → **15/15 · 42/42**(HTTP 85, egress 0; `results/r9b-post/`·`results/r9b-final/`) · 저장소 시험 `d03-r8b-admin-financial-scope.test.mjs` 실PG **9/9 PASS**.
  - **EXT-R8-08**: `power-map.ts` — POST restore 대상 `disclosureId` 선택 · 참조 대상 행을 범위 필터 없이 직접 조회 · `resolveCorrectionRestoreTarget`에 `expectedReceiptNo`·`expectedDisclosureId`·`scopeComplete:true`·`scopeRows:[참조행, 대상행]` 전달(reports와 대칭) · 409에 `attributionIssue` 동봉 · GET 목록 `disclosureId`+`dart_disclosures` id 조회+`scopeComplete: rows.length < 50`. 정상 RESTORE **200**(교정 전 409 `RESTORE_SNAPSHOT_UNVERIFIED`) / 타 공시 `RESTORE_TARGET_FOREIGN_SCOPE`·부재 `RESTORE_TARGET_MISSING`·레거시 `RESTORE_TARGET_UNVERIFIED`·원천 불일치 `RESTORE_SOURCE_ATTRIBUTION_MISMATCH`·공시 id 누락 `DISCLOSURE_IDENTITY_ABSENT` 409 무변경.
  - **EXT-R8-06**: §12.1 `denominator.timepointVerification = SINGLE_SOURCE | NUMERICALLY_EQUIVALENT` + 후보 목록 + 경고 신원 결박(후보 구성 변경 시 400), §12.2 `rowIdentityBasis: NAME_FALLBACK`·`identityNotice`·`|dr:` 토큰 · `resolvedWarningIdentities` 상한 **50** + `resolvedWarningIdentitiesOmitted`, §12.3 `revision = max(prev, baseline, carried) (+1)` + `revisionLineage`(rev8·스냅샷 rev2 ack → **rev9**), §12.4 `safeAmountSum` · 비안전·비정수 분모 `INVALID_DENOMINATOR_AMOUNT` · 합계 오버플로 `UNVERIFIED_SCOPE_UNSAFE_INTEGER_AMOUNT`.
  - **EXT-R8-04 (BLOCKER)**: `ownershipRef`(명시 그룹 참조 `group:…` / 원문 금액 셀 `cell:…`) — 같은 소유 단위 근거+같은 금액 1회 집계 / 다른 소유 단위 근거+같은 금액 각각 독립 합산(그룹 A 60억 + 그룹 B 60억 = 120억 → 400) / 근거 없는 같은 금액 범위 보류(최소 60억~최대 120억, `UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP`, `possibleTotalMin/Max`, `ownershipEvidenceStatus: UNVERIFIED`) / 같은 단위 다른 금액 CONFLICT 보류 / 행 순서 반전에도 신원 동일.
  - **EXT-R8-05 (MAJOR)**: `amountCandidateOwnershipEvidence` — 후보를 `keyed`(물리 행 키)·`unkeyedByName`(키 없는 후보만)으로 분리, 행에 `allocationRowKey`가 있으면 키 일치만으로 공동 소유 판정(이름 OR 제거), 키 없는 레거시 행끼리만 제한적 이름 호환.
- 회귀: **r8b_verify 18/18·65/65**(HTTP 81, R8B-05 새 계약 갱신 사본) · **FC 16/16·65/65** · **M05 5/5·12/12** · **W+W2 33/33·172/172**(HTTP 118) · `r6b_verify` 20/20·70/70 · `r3b_verify` 22/22·104/104 · `r2b_verify` 26/26·111/111 · `F6` 51/51 · `F1` 76/76 · `unit-admin` 358/358 · `H` 14/14(113/113) · `R6C` 4/4(34/34) · Chromium **15/15**(console 0, 비루프백 8차단, 93.4s) · 추가 `r8c_route_verify` 재확인 **9/10**(유일 실패 R8C-R08은 409→200 의도된 전환 — §4.3) · **R9B-MUT-01~13 13/13 KILLED**(원복 sha `e2cca166…`/`d722c3e9…` 동일).
- 주의(투명): 전체 `node --test` 1,551건·DB54 51파일 전체 배치·이력/identity Chromium 2종은 R9-B 단독 라운드에서 재실행하지 않았고 **R9-G 통합 라운드가 실측**했습니다. R8-B·R8-C 시험 기대값 갱신(R8B-03·R8B-05)은 §4.6에 공개.

### R9-C — `d03-p2r9-c-rollback-contract-20261230/` (`00-R9C-REPORT.md`, `r9c-from-r8g.patch`, `scripts/rollback_guard.mjs`)
- 대응 지적: `v8.39` **`EXT-R8-09` (BLOCKER)** · **`EXT-R8-10` (BLOCKER)** · **`EXT-R8-11` (MAJOR)** · 부수 **`EXT-R8-M02` (MINOR)** · **`EXT-R8-07` (BLOCKER)** 부록 A 설계안만.
- 수정 파일: **`scripts/rollback_guard.mjs` 1개만**(`r8c-1` `34db540e…` → `r9c-1` `dcbb8f84…`, 38,699 B 패치). `lib/correction-history-snapshot.ts`(해시 `dd8a173d…`)·`parse/*`·`routes/admin/*`·`/workspace/dart` 무변경, **DDL 0건**.
  - **EXT-R8-09 (BLOCKER)**: `serverRejectedCommit()` 5자리 형태검사(`/^[0-9A-Z]{5}$/`) 폐기 → 공식 SQLSTATE 화이트리스트 `23000·23001·23502·23503·23505·23514·23P01·27000·44000`만 `ROLLED_BACK`. 화이트리스트 밖(`08007`·`40003`·`08006`·`EPIPE`·`57P01~03`·`XX000`·`40001`·`40P01`·무코드 오류)은 **`COMMIT_OUTCOME_UNKNOWN`**(rc 5, `databaseChanged:null`, `dbChanged:null`, `rollbackAllowed:false`, `reconciliationRequired:true`) + 별도 연결 재대조, `commitErrorCode` 기록. downgrade·restore-backup 양쪽 동일.
  - **EXT-R8-10 (BLOCKER)**: `restoreSucceeded`·`operationSucceeded`·`restorationVerified`(작업 성공)와 `legacyCompatible`·`legacyCompatibilityVerified`·`legacyCodeStartAllowed`·`rollbackAllowed`(구버전 호환) 분리. restore-backup 성공(2건 복원)·멱등 재실행 → `restoreSucceeded:true` 이되 **`rollbackAllowed:false`·`legacyCompatible:false`·`remainingV2Count>0`**, `rollbackAllowedSemantics` 문구 추가. `COMMITTED_RECHECK_FAILED`는 `restoreSucceeded:false`·`remainingV2Count:null`.
  - **EXT-R8-11 (MAJOR)**: `verifyExternalIdentity` — 별도 연결에서 `readTargetIdentity`를 다시 읽어 커밋 시점 신원과 대조(`identityChanged`, `identityStatus {verdict MATCH|MISMATCH, drift}`). 행 신원을 **(id, receipt_no, disclosure_id)** 튜플로 정규화·대조(`rowIdentityOf`/`rowIdentityMatches`/`identitySetFingerprint`/`expectedRowIdentityFingerprint`). 외부 재확인 불일치 → `COMMITTED_RECHECK_FAILED`(rc 5) / 재대조 불일치 → `TARGET_IDENTITY_MISMATCH`·`ROW_IDENTITY_MISMATCH`(COMMITTED·ROLLED_BACK 단정 거부).
  - **EXT-R8-M02 (MINOR)**: `writeBackupDurable` 정리 경로 — `backupFileRemoved`를 실제 `unlinkSync` 성공 시에만 true로, `backupFileRemoveAttempted`·`backupFileRemoveError` 추가(unlink 실패 주입 시험은 미포함 공개).
  - **EXT-R8-07 (BLOCKER)**: 코드·DDL 미변경, 부록 A에 v3 봉투 설계안 A(봉투 v3 내 출처 결박·무DDL)·B(행 계보 테이블·DDL 동반)만 정리 — §4.2.
- 검증(실 PG18.7 55460 · 실 가드 spawn): **RB-35~55 post 21/21**(pre r8c-1 21/21 결함 재현: `08007`→rc1 ROLLED_BACK·restore 성공 `rollbackAllowed:true` 등) · **HT-01~22 22/22**(knownLimitations `[HT-17]`) · **RB-01~16(+09b) 17/17** · **RB-17~34 18/18** · **H 14/14(113/113)** · **R6C 4/4(34/34)** · **롤백 호환 22/22**(HEAD·R4-G 실 dist + r9c-1 가드) · 단위 25/25(R5-C 11·R6-C 14, 추가 R7-C 8·R8-C 11) · EXT-R7-15 `IS TRUE` CHECK 10/10(기존 CHECK 9/10) · **MUT-R9C-01~15 15/15 KILLED**(원복 `dcbb8f84…` 동일).

### R9-G — `d03-p2r9-g-final-integrated-20261230/` (`00-R9G-INTEGRATED-REPORT.md`, `FINAL-GATE-MATRIX.json`)
- 통합: 제품 HEAD `2d06f523` 깨끗한 `git archive`(1,440파일) → R8-G 누적 99 → R9-A 2 → R9-B 3 → 운영 가드 r9c-1(저장소 밖 1파일). 전 단계 `git apply --check` rc 0, **텍스트 충돌 0 · 수동 병합 0 · R9 3패치 겹침 0**. HEAD 대비 변경 **100파일**(신규 1), 추적 **1,495파일**, DDL 0. 격리 후보 commit `b2e3ffec…` · tree `d1cab9cd…` — productRepo(`2d06f523…`/`95eee996…`)와 분리 기록(`results/patch-verification.json`, EXT-R6-02).
- 결합 지문 4값 + 경로 정규화: raw 최초(선동결 13:42:44) `0b5a00b9…` / raw 클린 최종(14:13:40) `bcce74d5…` / 스탬프 정규화 `0b5a00b9…`(= 최초 raw) / 경로+스탬프 정규화 `1d35c400…` · 1,793줄 · 213,117 B · `manifest-contract-check allPass true` · 동결 사본 무결(api 194/admin 104) · `fingerprint-timeline.jsonl` first 13:42:44 · final 14:13:40.
- 정적·빌드: 루트 `tsc --build`·루트/api/admin `tsc --noEmit` 전부 exit 0(0B) · api build **194파일**(최초 클린 13:42:17, 원복 뒤 클린 14:13:26 → 14:13:31, commit `b2e3ffe`) · admin build **104파일**(매니페스트 `48f0ac02…` = R8-G admin과 동일 — admin 소스 무변경·결정적 빌드).
- 전체 `node --test` (219파일 4분할): **1,569 tests · 1,499 PASS · 59 FAIL · 11 SKIP** — 실패 59건 이름 multiset R8-G와 **diff 0**(신규 0·해소 0), 추가 19명 = ZH-01~18 + `R8B-03` 1명 개명, 누락 1명 = 그 개명 전 이름. **`--test-force-exit` 미사용**, `check_force_exit_registry.py` ok=true(219=219, errors []).
- 실 PG18.7 `DB54` 51파일: **372 tests · 319 PASS · 52 FAIL · 1 SKIP** · **`dart-template 72/72 PASS`** · 57014 0 · deadlock 0 · timedOut 0 · 실패 이름 multiset 52/52 R8-G와 diff 0 · 시그니처 **strict 51/52 · 날짜정규화 51/52**(1건 `admin-power-map-api` test 6 기존 비결정 변동, §4.4) · **배치별 서버 로그 3종 보존**(EXT-R7-17) · 타이머 unref 70건(DB54분; 파일 72줄) · egress 차단 39건.
- 지정 회귀 20종: ZH 18/18 · ZG 15/15 · ZF 18/18 · ZE 18/18 · ZC 18/18 · R5-A 30/30 · ZB/FB 22/22 · ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · parser-root-cause 17/17 · dart-golden 14/14 diff 0 · parse-golden-corpus 3/4(기존 불일치 88 동일) · R5-C 11 · R6-C 14 · R7-C 8 · R8-C 11 · **골든63 changedDocs 0 · changedFields 0**.
- R9 신규·귀속·복원·가드: `r9b_verify` 15/15·42/42 · `r8b_verify` 18/18·65/65 · `r8c_route_verify` 9/10(R8C-R08 전환) · HT 22/22 · RB-35~55 21/21 · RB-01~16 17/17 · RB-17~34 18/18 · 롤백 호환 22/22 · IS TRUE CHECK 10/10 · R8-B 저장소 시험 실PG 9/9.
- 기존 회귀: FC 16/16(65/65) · M05 5/5(12/12) · W+W2 33/33(172/172) · r6b 20/20(70/70) · r3b 22/22(104/104) · r2b 26/26(111/111) · F6 51/51 · H 14/14(113/113) · R6C 4/4(34/34) · F1 76/76 · unit-admin 358/358.
- Chromium 관리자 종단(실 admin 104파일 + 실 `dist/app.mjs` + 실 PG18.7 55461): **R6-B 15/15**(console 0, 비루프백 8차단, 92.2s) · **이력 25/25**(console 0, 4차단, 91.9s) · **identity 20/20**(console 0, 12차단, 92.6s). 대표 스크린샷 `results/r6b-browser/d03-r6b-admin-02-consistent-saved.png`(`/workspace/downloads/d03-r9g-admin-final.png` 사본 `e2820074…`).
- 변이(최종 단일 트리에서 전수 재실행): **R9-A 20/20 + R9-B 13/13 + R9-C 15/15 = 48/48 KILLED · SURVIVED 0 · ANCHOR_FAIL 0** · 전건 원복(소스 `git diff` 0줄·`shared.ts e2cca166…`·`power-map.ts d722c3e9…`·`financial-fact-identity.ts 0edfab8d…`·가드 `dcbb8f84…` 동일) · 원복 뒤 클린 재빌드 2회(14:13:26 → 14:13:31) · 스탬프 정규화 = first raw `0b5a00b9…` · 최종 sanity 전건 PASS(`results/final-sanity-summary.json`).
- `FINAL-GATE-MATRIX.json` **G01~G34 34/34 PASS**(`allPass: true`, `failedGates: []`).
- 경계·정리: `/workspace/dart` HEAD·tree·status 무변경 · 동결 8폴더(총 3,229줄) `sha256sum -c` FAILED 0 · 입력 7종 sha 일치 · PG 종료 · **포트 55461 FREE** · `/workspace/.tmp/d03_r9g`(삭제 전 2,421,463,375 B = 2.255 GiB) 삭제 완료(잔여 0) · 운영 DB·외부 수집·실 발송·AI 호출·GitHub 쓰기 0.

---

## 3. v8.39 지적(`EXT-R8`) 해소 매핑

| ID | v8.39 심각도·요지 | 이번 R9 반영 | 대표 증거 | 상태 |
|---|---|---|---|---|
| `EXT-R8-02` | BLOCKER — 부분 상위 합계를 사건 전체 신주 수로 확정 | R9-A `resolveShareComponents` — 연결 요소별 기여액 합산(모든 독립 요소 정확히 1회)·`parentChecks[]`/`crossChecks[]` 전건 보존·전체 합 안전 정수 검사 | ZH-01~05·11·15~17 · `MUT-R9A-01~06·19·20` KILLED | **해소(PASS)** |
| `EXT-R8-03` | MAJOR — 증권 번호 집합의 부분 겹침 | R9-A 복합 라벨 범위 분류 · 부분 교집합 OVERLAP → `held-conflict / share-granularity-overlap-unproven` · 같은 집합 나열 순서 차이 UNKNOWN · 복합=세부 합이면 TOTAL 교차검증 | ZH-06~08·17 · `MUT-R9A-07~13` KILLED | **해소(PASS)** |
| `EXT-R8-03B` | MAJOR — 단가의 합계 역할 오표시 | R9-A `resolvePriceComponents` 분리 — 단가 비가산, 범위 라벨 UNKNOWN·TOTAL 0건, 독립 증권 COMPONENT, 동값 반복 1회 | ZH-09·10·13·14·18 · `MUT-R9A-14~18` KILLED | **해소(PASS)** |
| `EXT-R8-04` | BLOCKER — 서로 다른 공동 투자그룹의 동일 금액 축약 | R9-B `ownershipRef`(그룹 참조·원문 금액 셀) — 다른 소유 단위 각각 합산 / 같은 단위 1회 / 근거 없음 범위 보류(`UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP`) / 순서 반전 신원 동일 | R9B-14 · `R9B-MUT-10` KILLED | **해소(PASS)** |
| `EXT-R8-05` | MAJOR — 물리 행 신원 vs 이름 대체 연결 비대칭 | R9-B 키 있는 행은 키 일치만 공동 소유(이름 OR 제거) · 키 없는 후보만 제한적 이름 호환 | R9B-15 · `R9B-MUT-11` KILLED | **해소(PASS)** |
| `EXT-R8-06` | MAJOR — 분모 시점·경고 신원·확인 표지 잔여 한계 | R9-B `NUMERICALLY_EQUIVALENT` 수준·후보 목록·신원 결박 / `NAME_FALLBACK` 명시 / resolved 상한 50 / revision 계보 하한 / 안전 정수 | R9B-09~13 · `R9B-MUT-04~09` KILLED | **해소(PASS) — 잔여 한계 공개(§4.6)** |
| `EXT-R8-07` | BLOCKER — 다른 공시 v2 봉투의 출처 미결박 | R9-C 부록 A — 코드·DDL 미변경, v3 봉투 설계안 A(무DDL·권장)/B(DDL 동반)만 정리. HT-17 `V2_CONTENT_ONLY` 유지 | `00-R9C-REPORT.md` 부록 A · HT-17 | **미교정·설계 부록만(§4.2)** |
| `EXT-R8-08` | MAJOR — power-map 정상 RESTORE 미연결 | R9-B `power-map.ts` — 참조 대상 직접 조회·reports 대칭 권위 판정·`attributionIssue` 동봉 409·목록 범위 귀속 | R9B-01~08 · `R9B-MUT-01~03·12·13` KILLED | **해소(PASS)** |
| `EXT-R8-09` | BLOCKER — 5자리 오류를 확정 COMMIT 거부로 분류 | R9-C SQLSTATE 화이트리스트(9종)만 ROLLED_BACK, 그 외 `COMMIT_OUTCOME_UNKNOWN` rc 5 + 재대조 | RB-35~44 · `MUT-R9C-01~03` KILLED | **해소(PASS)** |
| `EXT-R8-10` | BLOCKER — 복원 성공 시 `rollbackAllowed:true` 모순 | R9-C `restoreSucceeded`와 `rollbackAllowed`/`legacyCompatible` 분리 · `remainingV2Count` · `rollbackAllowedSemantics` | RB-45~47 · `MUT-R9C-04~07·15` KILLED | **해소(PASS)** |
| `EXT-R8-11` | MAJOR — COMMIT 사후 재대조 신원 연결 약화 | R9-C 대상 환경 신원 재대조(`identityStatus`) · 행 신원 `(id, receipt_no, disclosure_id)` 튜플 · `ROW_IDENTITY_MISMATCH`/`TARGET_IDENTITY_MISMATCH`/`COMMITTED_RECHECK_FAILED` | RB-48~53 · `MUT-R9C-08~13` KILLED | **해소(PASS)** |
| `EXT-R8-12` | MAJOR — DB 비결정 실패 원인·업무 영향 미확정 | 원인 확정·교정 없음(공개 유지). 실패 이름 52/52 동일 · 시그니처 51/52(1건 비결정 변동 재확인) | `results/db54-failure-signatures-vs-r8g.json` | **미교정·공개(§4.4)** |
| `EXT-R8-13` | MAJOR — 전역 타이머 unref 하네스 범위 | 하네스 변경 없음(허용목록·예상 외 경고 미구현 공개). `db54-timer-unref.jsonl` 72줄 = DB54분 70 + 재실행 2 | `logs/db54-timer-unref.jsonl` · G33 | **미교정·공개(§4.4)** |
| `EXT-R8-14` | MAJOR — 기존 변이 122건·영향도 127건 미갱신 | R9-G도 미재실행·미갱신(신규 48건만 전수) | `00-R9G-INTEGRATED-REPORT.md` §6.3 | **미해소·공개(§4.4)** |
| `EXT-R8-15` | MAJOR — 최초 시험 산출물과 최종 지문 연결 불완전 | R9-G first 13:42:44 선동결 + `dist-first-frozen` 읽기전용 사본 + 비변이 시험 전부 first 산출물 + 변이 뒤 클린 재빌드 → 스탬프 정규화 194/194 = first raw · 동결 무결성 재확인 | `fingerprint-timeline.jsonl` · `first-frozen-integrity.json` · `manifest-contract-check.json` · G34 | **해소(PASS)** |
| `EXT-R8-16` | MAJOR — 게이트 PASS·미실행·위험 공개 혼합 | G01~G34 expected·actual·evidence 병기, 공개 게이트 expected에 공개 사실 명시. 기계 상태 코드 분리·단일 `allPass` 해체는 미도입 | `FINAL-GATE-MATRIX.json` | **부분 반영·공개(§4.6)** |
| `EXT-R8-01` | MAJOR — 독립 바이트 검증·타 루트 재현 공백 | 게시 단계 커밋 고정 raw 1,904파일 전수 HTTP 200·SHA-256 검증(게시 보고) · 타 루트 교차 재현 미실시·3계층 경로 의존성 공개 | `00-R9G-INTEGRATED-REPORT.md` §10.7 · `fingerprint-separation.json` | **외부 재검증 대기(공개)** |
| `EXT-R8-M01` | MINOR — 가드 도구 줄 수 표기 차이 | R9 팩은 실제 바이트·LF 줄 수 재계수: r9c-1 76,379 B·1,370줄 / r8c-1 62,137 B·1,181줄 | `scripts/rollback_guard.mjs` | **해소(PASS)** |
| `EXT-R8-M02` | MINOR — 동기화 실패 후 삭제 결과 기록 | R9-C `backupFileRemoved` = 실제 unlink 성공 시에만 true + 시도·오류 필드 | `scripts/rollback_guard.mjs` r9c-1 | **해소(코드)·주입시험 없음 공개** |
| `EXT-R8-M03` | MINOR — DB54 타이머 70건·전체 82건 혼재 | R9-G는 72줄 = DB54분 70 + 재실행 2로 분리 기재 | `logs/db54-timer-unref.jsonl` | **해소(PASS)** |
| `EXT-R8-M04` | MINOR — G32의 skip 없음 표현 | 11 SKIP(기존)·DB54 1 SKIP·하네스 강제 생략 0 구분 표기 | `full-node-test-summary.json` | **해소(PASS)** |
| `EXT-R8-M05` | MINOR — 지정 회귀 JSON 덮어쓰기 후 재구성 | `designated-regressions-part1.json`·`designated-regressions.json` 분리 보존 + 경위 공개(실행별 불변 파일명은 미도입) | `results/designated-regressions*.json` | **부분 반영·공개** |
| `EXT-R8-M06` | MINOR — 두 빌드의 version 토큰 동일 | 정규화 규칙 N1 `version`·N2 `buildTime` 명시, 첫 빌드 `20261230-1342`/13:42:17 vs 최종 `20261230-1413`/14:13:31 실제 변화 토큰 구분 | `manifest-contract-check.json` | **해소(PASS)** |

---

## 4. 투명 공개 — 선동결 · 미교정 · 전환 · 미포함 · 필수 안내

감사가 과대평가되지 않도록, **하지 않은 것과 제한된 것을 먼저** 적습니다.

### 4.1 EXT-R8-15 선동결 지문(`first` 13:42:44 vs `final` 14:13:40) 분리 및 동결 사본 보존

- 최초 클린 빌드(`13:42:17`, `version=20261230-1342 commit=b2e3ffe buildTime=2026-12-30T13:42:17+09:00`) 직후 **13:42:44** 첫 명령으로 `first` 매니페스트 4종(소스 1,495 · api dist 194 · admin dist 104 = 1,793줄, 결합 `0b5a00b9…`)을 채취하고 api/admin dist를 **읽기전용 사본** `dist-first-frozen/`(`chmod -R a-w`)으로 동결했습니다(`results/fingerprint-timeline.jsonl` first 13:42:44).
- **변이 이전의 모든 시험**(전체 `node --test`, 골든63, DB54 배치1~3, 지정 회귀 20종, PG/HTTP 회귀 전부, Chromium R6-B·이력·identity 3종)은 이 `first` 산출물이 있는 트리에서 실행했습니다. 변이 48건은 그 뒤에만 실행됐고 동결 사본은 손대지 않았습니다.
- 변이 원복 후 클린 재빌드 2회(14:13:26 → 14:13:31, `version=20261230-1413`, `commit=b2e3ffe`) → `final` 매니페스트(14:13:40, `bcce74d5…`).
- **동결 무결성 재확인(14:16:57)**: `dist-first-frozen` api 194/admin 104 파일을 first 매니페스트와 재대조 → `unchangedFromFirstManifest: true`, 불일치 0 (`results/first-frozen-integrity.json`).
- first↔final raw 차이는 api dist 3파일(`app.mjs`·`index.mjs`·`routes/health.mjs`)의 빌드 스탬프 2토큰뿐(스탬프 정규화 194/194 일치 = first raw). 3계층 지문은 api dist 58파일의 빌드 루트 절대경로(`/workspace/.tmp/d03_r9g/dart`)를 `<BUILD_ROOT>`로 치환(경로+스탬프 정규화 `1d35c400…`); 가격·금액·권한·분기·fixture·단언은 치환하지 않았습니다(`notNormalized`). 다른 루트로의 교차 재현은 하지 않았습니다.

### 4.2 EXT-R8-07 (`HT-17` `v2` 봉투 한계) — R9-C 부록 A `v3` 설계안 A/B 정리(코드/DDL 미변경)

- `EXT-R8-07`(BLOCKER, HT-17 v2 봉투 출처 미결박)은 **코드·DDL·DB를 변경하지 않았고 미교정 상태**입니다. HT-17은 여전히 `attributionBinding:"V2_CONTENT_ONLY"`, `attributionStatus:"verified"`, `knownLimitation:true`로 공개 검증됩니다(HT 22/22, knownLimitations `["HT-17"]`).
- R9-C 부록 A에 현 v2 한계(씰은 봉투 내용만 결박, 원래 접수번호·공시 ID·이력 행 ID·생성 시점 미포함)와 v3 설계안 두 가지를 정리만 했습니다: **안 A** — 봉투 v3 내 출처 결박(무DDL, JSONB 내부 진화, 권장): `originReceiptNo`·`originDisclosureId`·`originCorrectionId`·`source`·`operation`·`restoreOfCorrectionId`·`createdAt`·`envelopeVersion:3`을 v3 씰 코어에 포함, v2 이력은 `V2_CONTENT_ONLY` 표시 유지·자동 쓰기 복원 제외. **안 B** — 행 계보 테이블/컬럼으로 외부 결박(DDL 동반): 계보 테이블(correction_id PK/FK, envelope_sha256, origin_disclosure_id, origin_receipt_no, source, operation, restore_of_correction_id, created_at) 또는 이력 테이블 계보 컬럼 + FK/UNIQUE.
- 채택·DDL 여부·마이그레이션 정책은 **HK 별도 결정 사항**이며 이번 라운드에 실행되지 않았습니다.

### 4.3 `r8c_route_verify` 9/10 — `R8C-R08` 구 기대 `409` → `EXT-R8-08` 교정으로 `200` 정상 전환

- `r8c_route_verify.mjs`(R8-C 원본 스크립트 무수정, 재실행만)는 10건 중 **9건 PASS(23/25 검사)**입니다. 유일 실패 `R8C-R08`은 구 기대값 "power-map 정상 RESTORE 409(`RESTORE_SNAPSHOT_UNVERIFIED`)"에 대해 실제 **200**(정본 스냅샷 복원)이 나온 것으로, R9-B의 `EXT-R8-08` 교정이 해소한 정상 기능 차단 해제 그 자체입니다(`results/route-final/r8c-route.json`, `results/route-fs/`).
- 새 계약은 신규 `r9b_verify` R9B-01~07(15/15·42/42)이 실측합니다. 이 전환은 의도된 계약 변경이며 구 스크립트를 고쳐 PASS로 만들지 않았습니다.

### 4.4 DB54 `51/52` 비결정 변동 1건 · `EXT-R7-16/17` · `EXT-R8-12/13/14` 공개

- **DB54 시그니처 — 정직한 값은 strict 51/52 · 날짜정규화 51/52**(실패 이름 multiset은 **52/52 R8-G와 동일**, 신규 0·해소 0). 1건은 `admin-power-map-api.test.mjs` test 6(`세력지도 대량 응답은 근거 전문을 생략하고 선택 시 전체 근거를 복원한다`) — 이번 R9-G 실행 서명 `assert.ok(edge)` falsy, R8-G 기준선 서명 `strictEqual '유상증자 대량 근거 100' vs '유상증자 대량 근거 501'`. R8-G §4.2에서 같은 코드 트리 2회 실행으로 두 서명이 모두 재현된 **기존 비결정 실패시험**(R9 변경과 무관, 두 버전 모두 실패)이며 이번에도 실패 지점만 번갈아 나왔습니다. 원인 규명·업무 영향 확정(`EXT-R8-12`)은 이번 라운드에서도 하지 않았습니다.
- **`EXT-R7-16` · `EXT-R8-14` (미해소·공개)**: 기존 변이 재실행 필요 122건은 이번에도 재실행하지 않았고(신규 48건만 전수 KILLED), 기존 127건 영향도 매트릭스도 갱신하지 않았습니다.
- **`EXT-R7-17` · `EXT-R8-13` (부분 반영·잔여 공개)**: DB54 PostgreSQL 서버 로그를 배치별 3개 파일로 분리 보존(`postgres-server-batch-20261230-135153.log`·`135541.log`·`135824.log` + `postgres-server.log`; 보존 로그·TAP 51개 전수에서 `57014` 0·`deadlock` 0·`timedOut` 0). 전역 타이머 `unref` 하네스(`r5g_timer_unref.mjs`, 60초 이상 모든 `setTimeout`/`setInterval`, 호출 위치 제한 없음)는 R8-G와 동일하며 호출 위치 허용목록·예상 외 호출 경고는 미구현입니다. `logs/db54-timer-unref.jsonl`은 **72줄 = DB54 실행분 70건(13:48~13:58 KST) + 이후 재실행 2건(14:03 KST)** — 보고서 §0·§4.1의 "70건"은 DB54분입니다. `--test-force-exit` 미사용, 제품 소스 무수정, egress 차단 39건.
- **`EXT-R8-16` (부분 반영·공개)**: `FINAL-GATE-MATRIX.json` G01~G34는 각 항목에 `expected`·`actual`·`evidence`를 병기하고 공개 성격 게이트(G20 전환·G32·G33)도 expected에 공개 사실을 적었습니다. 다만 단일 `allPass:true` 필드와 기계 판독 상태 코드 분리(`VERIFIED`/`BASELINE_UNCHANGED`/`EXPECTED_NEGATIVE`/`KNOWN_LIMITATION_REPRODUCED`/`EXPLAINED_VARIANCE`/`NOT_EXECUTED`/`EVIDENCE_INCOMPLETE`/`DISCLOSED`/`FAILED`)는 도입하지 않았습니다.

### 4.5 R9-C 가드 패치 미포함 — 산출 `scripts/rollback_guard.mjs` + `r9c-from-r8g.patch` 별도

- `scripts/rollback_guard.mjs`는 제품 저장소(`rhk103/dart`) 추적 파일이 **아닌 저장소 밖 운영 도구**입니다. 따라서 `r9-delta-from-r8g.patch`(5파일)·`cumulative-r9-from-head.patch`(100파일)에 포함되지 않으며, 산출물 `d03-p2r9-c-rollback-contract-20261230/scripts/rollback_guard.mjs`(`r9c-1`, `dcbb8f84…`)와 입력 `r9c-from-r8g.patch`(기준 `r8c-1` `34db540e…`에 적용)로 대표합니다. 깨끗한 R8-G+기준 가드에 적용해 바이트 동일을 확인했습니다. R8-G 라운드도 같은 방식(가드 미포함)이었습니다.
- **롤백 가드 필수 안내(운영 필수)**: 무DDL 봉투 v2 행이 남아 있는 동안 R5-C/R6-C/R7-C/R8-C 경계를 넘어 이전 코드로 내려가면 안 됩니다. 불가피하면 `node scripts/rollback_guard.mjs --dsn <DSN> --module <api>/dist/lib/correction-history-snapshot.mjs --pg-module <api>/package.json --mode check`(rc 2 차단) → `--mode downgrade --backup <새 파일>`(COMMIT 불명확은 rc 5 `COMMIT_OUTCOME_UNKNOWN`·재대조) → 이전 코드 배포 → `--mode restore-backup --backup <파일>`(`restoreSucceeded:true` 이지만 v2 봉투가 되살아나면 `rollbackAllowed:false`·`legacyCompatible:false`·`remainingV2Count>0`·`legacyCodeStartAllowed:false`). 운영 전환 원자성은 보장되지 않습니다(`operationalCutover.guaranteed:false`).

### 4.6 그 밖의 한계·승계·변경 공개

- **R9-B 한계(00-R9B-REPORT.md §8)**: `TIMEPOINT_VERIFIED` 미도입(`NUMERICALLY_EQUIVALENT`까지), `factScope.eventRef` null 가능(reports.ts 무수정 경계), `ownershipRef`는 관리자 정정 입력 대상(실제 파서 GROUP_TOTAL 행은 HELD·금액 null이라 합산 대상 아님), 물리 키 없는 레거시 행끼리는 이름 호환 유지, `scopeRowsDuplicate`(correction-history-snapshot.ts) 미교정.
- **R9-C 한계(00-R9C-REPORT.md §7)**: v2 봉투 출처 미결박(HT-17 `V2_CONTENT_ONLY`), 운영 전환 원자성 미보장, 실제 네트워크 단절에서 드라이버 오류코드 표면화 미측정(`08007`·`EPIPE`는 공식 코드 대조·mock pg 예외 주입으로 검증), `EXT-R8-M02` unlink 실패 경로 주입시험 없음.
- **R9-A 한계(00-R9A-REPORT.md §4)**: `crossChecks`·`parentIdentity`·`price-identity-unproven`은 `parse` 내부 집계 계약(공개 `structured` 계약 필드 불변), `resolvePriceComponents`는 가격 셀의 역할 표시만 분리(최종 `issuePrice` 가산 경로 없음 확인).
- **기존 상태 승계** — 전체 `node --test` 59 FAIL · 11 SKIP · DB54 52 FAIL(비게이트 11파일) · `parse-golden-corpus` 3/4(스냅샷 불일치 88건)는 R8-G 기준선과 동일하며 변경하지 않았습니다.
- **기존 시험 기대값 갱신(R9-B)** — EXT-R8-04(BLOCKER) 교정에 따라 `test/d03-r8b-admin-financial-scope.test.mjs` R8B-03과 `scripts/r8b_verify.mjs`(사본) R8B-05 단언을 새 정합 계약(같은 소유 단위 셀 1회 집계 200 / 근거 없는 같은 금액은 범위 보류 400)으로 교체했습니다. R8-G 원본 스크립트는 무수정, 변경 사유는 `00-R9B-REPORT.md` §4.1.
- **R9B-MUT-03 변이 재정의** — 초기 변이(`scopeComplete:false`)가 no-op으로 SURVIVED가 되어 변이를 `scopeComplete:true`로 교정하고 목록 `expectedDisclosureId` 누락 변이(R9B-MUT-13)를 추가해 13건 전수 KILLED로 마감했습니다(초기 실행 11 KILLED·1 SURVIVED 공개).
- **지정 회귀 JSON 재구성** — 최종 재빌드 뒤 재실행이 덮어쓴 부분을 `designated-regressions-part1.json`(최초 20종) + `designated-regressions.json`(재구성)으로 분리 보존했습니다(실행별 불변 파일명은 미도입).
- **하네스 수정 범위(제품 코드 무수정)** — `r6b_run.py`(R9C_GUARD/R9C_PHASE/R5C_PHASE 환경변수), `run_r9c_mutations.py`(가드 경로 1곳), `fp_separation_r9g.py`·`manifest_contract_check_r9g.py`(태그·1,793줄·소스 1,495), `run_final_pg_sanity.sh`·`capture_fp.py`·`make_gate_matrix_r9g.py` 신규, `db54_signature_compare_vs_r8g.py`. 제품 코드·제품 시험 파일은 R9 입력 패치 3종 그대로이며 추가 수정 0.
- **증거 폴더 내 `scripts/__pycache__/*.pyc` 2파일** — 동결 증거 무수정 원칙에 따라 산출물 그대로 포함되어 `SHA256SUMS.txt`에 등재되어 있습니다.
- **운영 반영 없음** — 제품 저장소·GitHub·CI·배포·운영 DB는 건드리지 않았습니다(제품 쓰기 0, 운영 반영은 별도 승인 사항).

---

## 5. 감사 요청 사항 (v8.40)

아래 관점에서 독립 검토 의견을 부탁드립니다. (권고·지적·질문 전부 환영)

1. **무결성**: §1의 해시가 실제 파일과 일치하는지, `SHA256SUMS.txt` 비순환 검증(77/369/69/1,382)이 통과하는지, 최종 단일 지문 raw 최초 `0b5a00b9…`·raw 클린 최종 `bcce74d5…`·스탬프 정규화 `0b5a00b9…`·경로+스탬프 `1d35c400…`를 매니페스트에서 재계산해 일치하는지, 1,793줄 매니페스트 계약(`manifest-contract-check.json`)이 재현되는지, `first-frozen-integrity.json`의 동결 사본 주장이 타당한지.
2. **게이트 주장 대비 증거**: `FINAL-GATE-MATRIX.json`의 G01~G34 각 수치(100파일·추적 1,495·api dist 194·admin dist 104·전체 1,569건 1,499P/59F/11S·DB54 319P/52F/1S·dart-template 72/72·ZH 18/18·ZG 15/15·r9b_verify 15/15·r8b_verify 18/18·FC 16/16·M05 5/5·W+W2 33/33·H 14/14·113/113·R6C 4/4·34/34·HT 22/22·RB-35~55 21/21·RB-17~34 18/18·RB-01~16 17/17·rollback 22/22·IS TRUE CHECK 10/10·unit-admin 358/358·F1 76/76·F6 51/51·변이 48/48 KILLED)가 같은 폴더 `results/`·`logs/` 증거 파일과 대응하는지, 과장·누락이 없는지.
3. **R9-A·R9-B·R9-C 각 트랙의 교정이 v8.39 지적(`EXT-R8-02·03·03B·04·05·06·08·09·10·11`)을 실제로 닫는지.** 특히 R9-A의 기여액 합산·복합 라벨 OVERLAP·단가 비가산, R9-B의 소유 단위 분리·키 우선 공동 소유·표지 계보/안전 정수·power-map RESTORE 귀속, R9-C의 SQLSTATE 화이트리스트·restore 의미 분리·사후 재대조 행/대상 신원이 타당한지, `§4.2`의 `EXT-R8-07` 미교정(HT-17)과 `§4.5` 가드 저장소 외부 위치가 남긴 실질 위험이 무엇인지.
4. **§4의 투명 공개(EXT-R8-15 선동결·동결 사본, EXT-R8-07 부록 A, r8c_route_verify 9/10과 R8C-R08 전환, DB54 시그니처 51/52 비결정 변동, EXT-R7-16/17·EXT-R8-12/13/14/16 미해소·부분 반영, R9-C 가드 패치 미포함, 기대값 갱신·변이 재정의·하네스 수정, `approval_issued=false`)의 분류가 정직하고 타당한지**, 누락된 잔여 결함·위험이 있는지.
5. **통합 패치(100파일)의 적용 결과·최종 지문이 재현 가능한지**, 운영 반영 전 추가로 필요한 검증이 무엇인지. (참고: `EXT-R8-01`·`EXT-R8-12`·`EXT-R8-14`·`EXT-R7-16/17` 은 외부 재검증·미재실행 공개 항목이며, 후속 우선순위 제안을 환영합니다.)

**보고서 형식 (요청)**: 기존처럼 **상세한 기술 감사 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성**해 주시고, **맨 마지막에 기계 검증용 요약 JSON 블록 하나(`approval_issued: false`)를 붙여** 주세요.

예시(마지막 블록):

```json
{
  "case_id": "D03-P2R9-FINAL-AUDIT-001",
  "audit_round": "v8.40",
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
- **이 감사 팩** (`d03-p2r9-audit-pack-20261230/`):
  - `00-CASE-MANIFEST.json`
  - `01-AUDIT-REQUEST.md` (이 문서)
  - `SHA256SUMS.txt` (위 2파일 비순환 체크섬)
- **증거 4폴더**: `d03-p2r9-a-finance-scope-20261230/` · `d03-p2r9-b-powermap-restore-20261230/` · `d03-p2r9-c-rollback-contract-20261230/` · `d03-p2r9-g-final-integrated-20261230/`
- 커밋 고정 예: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/d03-p2r9-audit-pack-20261230/00-CASE-MANIFEST.json`
- `d03-p2r9-audit-pack-20261230/00-CASE-MANIFEST.json` 의 `folders[].entry_files[].raw`에는 모든 핵심 진입 파일의 커밋 고정 raw 링크(`<COMMIT_SHA>` 자리표시자)가 들어 있습니다. `tree` 링크가 아니라 raw 링크를 사용해 주세요.

`<COMMIT_SHA>`에는 `hk` 전달 메시지의 40-hex 커밋 SHA를 사용해 주세요(증거 4폴더 + 감사 팩이 모두 같은 커밋). 커밋은 자기 자신의 SHA를 담을 수 없으므로 이 문서와 매니페스트에는 자리표시자만 있습니다.

---

## 8. 체크섬

- `SHA256SUMS.txt`는 `00-CASE-MANIFEST.json`과 `01-AUDIT-REQUEST.md` 2파일을 나열하며 자기 자신은 제외합니다.
- 검증: `cd d03-p2r9-audit-pack-20261230 && sha256sum -c SHA256SUMS.txt` → **2/2 OK**
- 각 증거 폴더도 같은 방식으로 검증합니다 (`cd <folder> && sha256sum -c SHA256SUMS.txt`; **77 / 369 / 69 / 1,382** 항목).
- 감사 팩 3파일: `00-CASE-MANIFEST.json` · `01-AUDIT-REQUEST.md` · `SHA256SUMS.txt`.
