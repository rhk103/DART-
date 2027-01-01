# D-03 P2-R6 최종 감사 요청서 — 외부 독립 기술감사 v8.37

- **case_id**: `D03-P2R6-FINAL-AUDIT-001`
- **선행 케이스**: `parent_case: D03-P2R5-FINAL-AUDIT-001` · `parent_d03_commit: bdd530d84b324cddebd07823caf50126a14a0f9d` (v8.36 감사 대상 패키지)
- **작성**: 2026-12-29 (Asia/Seoul)
- **상태**: **`approval_issued: false`** — 이 문서는 외부 독립 기술감사 `v8.37`에 대한 **감사 의견 요청서**이며, 어떤 승인서·합격 판정도 아닙니다.
- **격리**: `d03_only: true` · `iaas_mixed: false` — 이 감사 팩과 증거 4폴더는 **`D-03` 전용**이며 `IAAS` 자료·코드·폴더와 완전히 분리돼 있습니다(같은 커밋에 IAAS 항목 0).
- **저장소**: `rhk103/DART-` (공개) · **이 감사 팩 경로**: `d03-p2r6-audit-pack-20261229/`
- **단일 커밋**: 이 감사 팩 3파일과 증거 4폴더(합 **852파일**)가 **같은 단일 커밋**에 추가됩니다. 커밋 40-hex SHA는 `hk` 전달 메시지에 있으며, 아래 모든 경로(`<COMMIT_SHA>` 치환)에 사용합니다.

---

## 0. 자기완결 안내 — 이 요청서만으로 감사를 시작하는 방법

1. **커밋 고정 raw URL 템플릿**: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/{path}`
   - 예: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/d03-p2r6-audit-pack-20261229/00-CASE-MANIFEST.json`
   - `main` 최신은 쓰지 말고 반드시 hk 전달 메시지의 `<COMMIT_SHA>`로 고정해 주세요.
2. **기계 판독 매니페스트**: `d03-p2r6-audit-pack-20261229/00-CASE-MANIFEST.json` — 4폴더 핵심 진입 파일의 경로·바이트·SHA-256·raw 경로, 폴더별 파일 수·총 바이트, 최종 단일 지문(4계층), 기준선, v8.36 지적 해소 매핑, 승인 상태, 투명 고지.
3. **무결성 확인**: 각 폴더의 `SHA256SUMS.txt`(자기 자신 제외 비순환)로 폴더 전 파일을 검증합니다.
   - `cd <folder> && sha256sum -c SHA256SUMS.txt` (항목 수 **50 / 273 / 59 / 466**)
4. **감사 팩 자체 체크섬**: `d03-p2r6-audit-pack-20261229/SHA256SUMS.txt` — `00-CASE-MANIFEST.json`·`01-AUDIT-REQUEST.md` 2파일 수록, `SHA256SUMS.txt` 자신은 제외(비순환), `sha256sum -c` **2/2 OK**.

---

## 1. 최종 단일 지문과 기준선

| 항목 | 값 |
|---|---|
| **최종 단일 지문 (raw, 최초 빌드)** | **`c34d67321d3341e68d70df37d822c8a7a78adfe5367c33af7ac31877c20ae0cc`** |
| **최종 단일 지문 (raw, 클린 재빌드)** | **`059b2c6efbd279cb82a6d8a64298e8b8033894d5630f11b32c6a6eca592f6869`** |
| **최종 단일 지문 (스탬프 정규화)** | **`c34d67321d3341e68d70df37d822c8a7a78adfe5367c33af7ac31877c20ae0cc`** — = 최초 빌드 raw와 일치 |
| **최종 단일 지문 (경로+스탬프 정규화)** | **`4cfb88ee9e1ff3b6f839aceb3f59d174fb2e29e9ee7355a9ae2f7a0da0163f85`** |
| 지문 정의 | `results/final-single-fingerprint-{first,final,normalized,pathstamp-normalized}.manifest.sha256` 파일의 SHA-256. 각 매니페스트는 소스 트리 추적파일 1,489 + api dist 194 + admin dist 104 = **1,787줄**의 정렬된 `sha256  path` 목록 (212,344 B) |
| raw ↔ 스탬프 정규화 차이 | raw 최초 `c34d6732…` ↔ raw 클린 재빌드 `059b2c6e…`의 차이는 **api dist 3파일**(`app.mjs`·`index.mjs`·`routes/health.mjs`)의 빌드 스탬프 2토큰(`version=YYYYMMDD-HHMM`, `buildTime=ISO8601+09:00`)뿐 → 스탬프 정규화 후 **194/194 일치**, 결합 정규화 = 최초 빌드 raw. 최초 빌드 스탬프 `version=20261229-2223 commit=43facb3 buildTime=2026-12-29T22:23:37+09:00` · 클린 재빌드 `version=20261229-2253 commit=43facb3 buildTime=2026-12-29T22:53:58+09:00` |
| 3계층(경로+스탬프 정규화) | api dist **58파일**의 빌드 루트 절대경로 토큰(`/workspace/.tmp/d03_r6g/dart`)을 `<BUILD_ROOT>`로 치환 + 스탬프 2토큰 정규화(admin dist 경로 의존 0). `manifest-contract-check.json` **allPass true · errors []** |
| 소스 트리 지문 (1,489파일) | **`a00f3647600869583600429eeedee440e51293db69f2ac754faac98a8e7de9fd`** (`results/source-files-final.sha256`, 180,262 B, 최초=최종) |
| api dist 지문 (194파일) | 최초 빌드 raw `bfdcdff9b451e64b1f34f3836ca229e525be2c10cbd43ba29d873bb7a20bc7df` · 클린 재빌드 raw **`02c9023970910770a2bb4d7813bc45b3de58774968750079414d2611af37c920`** (`results/api-dist-files-final.sha256`, 19,348 B) — R5-G와 동일 194파일 |
| admin dist 지문 (104파일) | **`48f0ac02dd6f90942a48b5869b761fc8e473fa74d3a96ae052e4726be2c0b02a`** (`results/admin-dist-files-final.sha256`, 9,844 B, 최초=최종, R5-G 값과 동일) |
| **최종 누적 패치 (HEAD → 최종 R6-G)** | `d03-p2r6-g-final-integrated-20261229/cumulative-r6-from-head.patch` — **94파일** · 1,823,880 B · **`0d0e2f056e7f463b4e5e62de429b9fa9d80c2d8302e1ec5ee39d718fd81118eb`** |
| R5-G 기준 델타 패치 (R5-G → 최종 R6-G) | `d03-p2r6-g-final-integrated-20261229/r6-delta-from-r5g.patch` — **17파일** · 177,258 B · **`1f737af237a24c99e94ab9262c44fa634847bff62529676041afe2a082a31815`** |
| R6-A 단독 패치 (R5-G → R6-A) | `d03-p2r6-a-finance-identity-20261229/r6a-from-r5g.patch` — 12파일 · 104,975 B · `ab18a70a963fc386db7301d83e45dcdcf4d4704a7b77fb3c7ef5935eb0006cfb` |
| R6-B 단독 패치 (R5-G → R6-B) | `d03-p2r6-b-admin-consistency-20261229/r6b-from-r5g.patch` — 3파일 · 29,465 B · `cfc051d0d22c77f08641f1ff01810dea1aef267f08b40feab799c7f2af1b31a0` |
| R6-C 단독 패치 (R5-G → R6-C) | `d03-p2r6-c-history-trust-20261229/r6c-from-r5g.patch` — 2파일 · 42,818 B · `58ed5426cacbfcc2f4e64aed2a9d39bd2374a09065ce6aba3db035e2a02073ea` |
| 입력 R5-G 누적 패치 (HEAD → R5-G) | `d03-p2r5-g-final-integrated-20261229/cumulative-r5-from-head.patch` — 91파일 · 1,704,874 B · `9dd8e96f9036fa3979b02489882457c6bfa530fc3e8685967ee6b8f17c011158` (R5 게시물 `bdd530d8…`의 동결 입력, 무수정) |
| 제품 기준선 (읽기 전용) | `rhk103/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` · tree `95eee996c889d0c798efe51148efaf2d13bf49b8` — **이 게시 작업으로 변경 0** |
| 승인 상태 | **`approval_issued: false`** (기술 승인·제품 반영·릴리스 승인 없음) |

**지문 재계산 방법**: `results/final-single-fingerprint-final.manifest.sha256` 파일을 받아 `sha256sum` → `059b2c6e…`이어야 합니다. 최초 빌드 매니페스트(`…-first.manifest.sha256`)와 스탬프 정규화 매니페스트(`…-normalized.manifest.sha256`)의 `sha256sum` → `c34d6732…` (= 최초 빌드 raw). 경로+스탬프 정규화 매니페스트(`…-pathstamp-normalized.manifest.sha256`) → `4cfb88ee…`. 매니페스트는 소스(무접두) + `api-dist/` + `admin-dist/` 경로의 1,787줄이며 `manifest-contract-check.json` **allPass true · errors []**입니다(줄 수·바이트·정렬·재구성 일치 확인).

**패치 적용 확인(보고서 기록)**: `cumulative-r6-from-head.patch`는 제품 HEAD `2d06f523`의 깨끗한 `git archive`에서 `git apply --check` rc 0 → 적용 후 `diff -rq` 0줄. `r6-delta-from-r5g.patch`는 깨끗한 R5-G에 같은 방식으로 `diff -rq` 0줄. 통합 순서는 HEAD archive(1,440) → R5-G 누적(91) → R6-A(12) → R6-B(3) → R6-C(2), 텍스트 충돌 0 · 수동 병합 0 · R6 3패치 파일 겹침 0(R6 17파일 = 12+3+2; 그중 14파일은 R5-G 변경 파일, 3파일은 신규). 최종 추적 **1,489파일**, HEAD 대비 변경 **94파일**, DDL·SQL 마이그레이션 변경 **0**. 신규 3파일: `artifacts/api-server/src/dart-bot/parse/financial-fact-identity.ts`, `artifacts/api-server/test/d03-r6a-finance-identity-ze.test.mjs`, `artifacts/api-server/test/d03-r6c-history-trust.test.mjs`.

---

## 2. 4폴더 구성과 핵심 결과 요약

| # | 폴더 | 트랙 | 파일 수 | 바이트 | 판정 |
|---:|---|---|---:|---:|---|
| 1 | `d03-p2r6-a-finance-identity-20261229` | **R6-A** — 금융정보 업무 신원 · 사건 동일성 · ZE-01~18 (`EXT-R5-02~05`) | 51 | 921,652 | PASS |
| 2 | `d03-p2r6-b-admin-consistency-20261229` | **R6-B** — 관리자 정정 금융 정합성 · 비배열 저장 원본 형상 구분 (`EXT-R5-08~09`) | 274 | 8,062,781 | PASS |
| 3 | `d03-p2r6-c-history-trust-20261229` | **R6-C** — 정정 이력 봉투 신뢰 · 롤백 호환성 (`EXT-R5-11~14`) | 60 | 1,072,065 | PASS |
| 4 | `d03-p2r6-g-final-integrated-20261229` | **R6-G** — 최종 단일 지문 통합 + 실 PG18.7 DB54 · 변이 37건 전수 재실행 · `FINAL-GATE-MATRIX.json` G01~G26 | 467 | 14,326,686 | COMPLETED |
| | **증거 4폴더 합계** | | **852** | **24,383,184** | |

폴더별 `SHA256SUMS.txt` 항목 수는 **50 / 273 / 59 / 466**(합 848, 자기 제외 비순환)이며 게시 전 `sha256sum -c` 전건 OK를 확인했습니다. 각 폴더의 자세한 내용은 첫 번째 진입 파일(`00-R6A-REPORT.md` / `00-R6C-REPORT.md` / `00-R6G-INTEGRATED-REPORT.md`; R6-B는 별도 서술형 md 없이 results JSON·스크립트·로그·스크린샷으로 증거 제출 — R6-G 보고서 §4.3·§4.5에 요약)에 있습니다.

### R6-A — `d03-p2r6-a-finance-identity-20261229/` (`00-R6A-REPORT.md`, `docs/ZE-01-18-contract.md`)
- 대응 지적: `v8.36` **`EXT-R5-02` (BLOCKER)** · **`EXT-R5-03` (BLOCKER)** · **`EXT-R5-04` (BLOCKER)** · **`EXT-R5-05` (MAJOR)**
- 패치 전 재현(R5-G 기준선): **ZE-01~18 3 PASS / 15 FAIL** (`results/pre-fix-ze.json`; PASS는 기존 방어 ZE-10·12·13).
- 구조 교정 `r6a-from-r5g.patch` (12파일 = `parse/*` 9 + 신규 `financial-fact-identity.ts` + 신규 ZE 시험 1 + 승인된 ZC 시험 1 · 104,975 B · `ab18a70a…` · +1,143/−92줄):
  - **EXT-R5-02**: `physicalCellKey(cell) = documentRef|tableRef|anchorRow|anchorColumn`, `anchor` 기준 `dedupePhysical`만 수행 — `cellRef` 단독 중복 제거 삭제. `documentRef = receiptNo ?? "document"` 전파. 서로 다른 표의 같은 `r1c3` 좌표(보통주 1,000,000·우선주 300,000)가 순서와 무관하게 1,300,000(ZE-01·02).
  - **EXT-R5-03**: `eventGroupRef`·`shareClass`·`componentRef`·`aggregationRole` 도입 · `aggregateNewShares`(확인된 NEW_SHARES 셀이 2개 이상 사건 그룹 → 문서 단위 보류; 정정 후 공란 AFTER_MISSING은 같은 주식 종류 유효값이 다른 표에 있을 때만 보완 금지; 주식 종류별 같은 값 반복 1회·다른 종류 합산·같은 종류 다른 값 충돌 보류) · 문서 단위 최종 필드 계약(`newShares`→`aggregateNewShares`, `fundingAmount`→`aggregateFunding`, `issuePrice`는 확정 ISSUE_PRICE 셀 사건 그룹 >1 → null+`issuePriceConflictHold`) · `conversion.ts` 확정 물리 셀 근거 있으면 `rightsIssueShares` 정본(보류 시 텍스트 폴백 금지).
  - **EXT-R5-04**: `compareEventIdentity` 단일 수치 일치(주식수 포함) → `COMPATIBLE_BUT_UNPROVEN`. `corroboratedShares`는 그 표 자체 신뢰 보강에만 쓰고 사건 동일성 판정에서 제거. 공통 수치만 있는 클러스터는 `numeric-only-identity-unproven`으로 차단. 같은 정정사항 절 안 보완표의 정체성 사실이 기준 표의 부분집합인 경우만 `isSubordinateSupplement` 종속 인정(C1C2-06 유지).
  - **EXT-R5-05**: `aggregateFunding`(사건 그룹 >1 보류 · 직접 총액 `FUNDING_AMOUNT` 있으면 총액만(이중 합산 금지) · 통화 집합 >1 `held-other-currency` · 단위 환산 원·천원·백만원·억원·십억원 → 원 · 업무 키 `용도|통화` 별 값 집합, 다른 값 >1 `held-conflict`) · 보류 시 텍스트 폴백 차단 · `markFinancialAggregationLock`으로 정렬 단계 텍스트 보정 차단 · `price-evidence.ts` 비고 열 가격 후보 제외(ZE-17).
- 사후: **ZE-01~18 18/18 PASS** · R5-A 30/30 · **ZC 18/18**(ZC-07 두 번째 단언 1건은 사용자 승인 A로 새 계약 갱신) · ZB/FB 22/22 · ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · parser-root-cause 17/17 · dart-golden 14/14 diff 0 · parse-golden-corpus 3/4(기존 실패 1건) · 실공시 골든63 **changedDocs 0 · changedFields 0** · 전체 `node --test` **1,476 tests · 1,415 PASS · 59 FAIL · 2 SKIP**(신규 실패 0, 실패 이름 집합 R5-G와 diff 0) · 신규 변이 **15/15 KILLED**(MUT-R6A-01~15, 원복 확인).

### R6-B — `d03-p2r6-b-admin-consistency-20261229/` (`r6b-from-r5g.patch`, `results/*.json`, `screenshots/*.png`, `scripts/*`)
- 대응 지적: `v8.36` **`EXT-R5-08` (MAJOR)** · **`EXT-R5-09` (BLOCKER)**
- 패치 `r6b-from-r5g.patch` (3파일 = `routes/admin/{shared,reports,power-map}.ts` · 29,465 B · `cfc051d0…` · DDL 0).
- 패치 전(R5-G 기준선): `r6b_verify` **9/20 · 34/70** (`results/r6b-pre/r6b-verify.json`) → 패치 후 **20/20 · 70/70 PASS** (`results/r6b-post-final2/r6b-verify.json`, HTTP 47콜).
  - **EXT-R5-09**: 관리자 정정 후 금융 정합성 가드 — 개별 투자액 > 조달액(`INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING`) · 합산 투자액 > 조달액(`TOTAL_INVESTMENT_EXCEEDS_FUNDING`) · 명시 `investmentRatio` > 100(`DECLARED_INVESTMENT_RATIO_EXCEEDS_WHOLE`) → **400 `FINANCIAL_CONSISTENCY_CONFLICT`**(금액·비율 자동 절단 0, 안내 문구에 해결 방법 포함). `acknowledgeFinancialConflict: true` 확인 저장 시 원본 유지·정본·사본에 충돌 근거 메타(`financialConsistency`) 보존 · 해소된 모순의 `ACKNOWLEDGED_CONFLICT` 표지 제거 · 새로 유입된 모순만 거절(선재 모순 경계) · reports·power-map disclosure·backfill 3개 HTTP 진입점 동등 거부.
  - **EXT-R5-08**: 저장 원본 비배열 손상 형상 구분 — 사본/정본의 `recipientDetails`·`amountCandidates`·일반 배열 키가 객체·문자열 등 비배열이면 초안 배열 공급 시 **400 `STORED_ARRAY_SHAPE_CONFLICT`**(손상 원본 보존·정본 무변경·이력 0), 정본 손상 기준선은 `ARRAY_CONTRACT_VIOLATION`, 키 없음·빈 배열·명시적 null 호환 경계 구분, 손상 원본을 건드리지 않는 비금액 정정은 200 유지. 빈 배열 치환 0.
- 회귀: `r6b_verify_w` **32/32 · 157/157**(W-01~16 · W2-01~16, HTTP 106; **W2-12 픽스처 갱신 투명** — 갱신 전 `w-r5g-orig-post` 31/32·147/157 W2-12 실패) · `r3b_verify` 22/22·104/104 · `r2b_verify` 26/26·111/111 · `F6` 51/51 · `F1` 76/76(7태그) · `unit-admin` 358/358 · Chromium **r6b 15/15**(console 0, 비루프백 8차단, PNG 3: `screenshots/d03-r6b-admin-01-consistent-editor.png`·`-02-consistent-saved.png`·`-03-financial-conflict-400.png`).
- 변이: **R6B-MUT-01~10 10/10 KILLED** · 전건 `restoreOk` · 최종 원복 뒤 `r6b_verify` 20/20·70/70 재확인.

### R6-C — `d03-p2r6-c-history-trust-20261229/` (`00-R6C-REPORT.md`, `ROLLBACK-COMPATIBILITY-REPORT.md`, `SCHEMA-CHANGE-PROPOSAL-ADDENDUM.md`, `FINAL-GATE-MATRIX.json`)
- 대응 지적: `v8.36` **`EXT-R5-11` (MAJOR)** · **`EXT-R5-12` (MAJOR)** · **`EXT-R5-13` (MAJOR)** · **`EXT-R5-14` (MAJOR)**
- 패치 `r6c-from-r5g.patch` (2파일 = `lib/correction-history-snapshot.ts` + 신규 단위 시험 1 · 42,818 B · `58ed5426…` · 659+/33− · 라우트·화면·build.mjs 변경 없음). 파일 경계: `parse/*`(R6-A)·`routes/admin/*`(R6-B) 무접촉.
  - **EXT-R5-11**: `validCorrectionHistoryOperationLink()` — `EDIT ⇔ restoreOfCorrectionId === null`, `RESTORE ⇔ 양의 안전 정수`, 행 id 알려지면 대상은 선행(`restoreOf < row.id`). 인코더도 모순 쌍 거부(throw). 디코더는 모순 봉투를 `malformed`(`OPERATION_TARGET_LINK_MISMATCH` / `RESTORE_TARGET_NOT_PRECEDING`)로 격리 → 목록 `UNVERIFIED·afterStored=null·restorable=false·UNVERIFIED_BASIS`, 복원 409 `RESTORE_SNAPSHOT_UNVERIFIED`.
  - **EXT-R5-12**: 봉투 v2에 무결성 씰 `integrity`(코어 6필드 정규화 JSON SHA-256, `sha256:<64hex>`) · 허용 키 정확히 7개 · 예약 키 `__d03CorrectionHistory` 있으면 버전 무관 봉투 네임스페이스로만 해석 · 씰 없음/불일치/허용 외 키/형상 오류 → `malformed` 격리. **도달 가능성 실측 5/5**: 구 R4-G API가 예약 키 포함 자유 형식 초안을 HTTP 200으로 저장, 구 R5-C 디코더는 `direct`로 인정, R6-C는 `ENVELOPE_INTEGRITY_MISSING`으로 격리.
  - **EXT-R5-13**: 씰로 보호된 `source`만 신뢰, 조회·복원 기대 원천과 다르면 `SOURCE_MISMATCH`(조회 restorable=false, 복원 409 `RESTORE_SOURCE_MISMATCH`). `afterStored`는 대상 원천 저장 스냅샷만(정본↔보강 양방향 실측), 사본 전용 독립 보강 필드는 복원 병합에서 보존. UI 복원 안내 문구 개정은 파일 경계 밖 권고로 남김.
  - **EXT-R5-14**: `SCHEMA-CHANGE-PROPOSAL-ADDENDUM.md` — `operation` **nullable, DEFAULT 없음**, v2 정상 EDIT/RESTORE만 확정, 레거시는 `UNKNOWN`/NULL, 레거시 `after_stored` NULL 유지, 이중 기록 불일치는 한쪽 우선 없이 불일치 보존·복원 보류. 운영 DDL 미실행.
- 검증: **H-01~14 14/14 · 113/113**(실 PG18.7 55451·실 HTTP 141콜·egress 0, 기존 시험 무수정) · 단위 **25/25**(R5-C 11 + R6-C 14) · **R6C-01~04 4/4 · 34/34**(HTTP 39, egress 0) · 레거시 도달성 **5/5** · **롤백 호환성 실측 + `rollback_guard.mjs` 통합 실행 22/22**(HEAD·R4-G 실 dist·실 PG, 가드 check/downgrade/restore-backup 왕복) · **MUT-R6C-01~12 12/12 KILLED** · 원복 뒤 단위 25/25 · `FINAL-GATE-MATRIX.json` G01~G11 전건 PASS.
- 롤백 위험 실측(투명): 무DDL 봉투 v2 행이 있는 DB에서 **HEAD `2d06f523`** 관리자 UI 복구 경로는 봉투를 보고서 `extracted`로 저장해 오염(실측 HTTP 200, 이력 2→3) · **R4-G**는 이력#1 복원 시 직접 스냅샷 S1 **100억**이 아니라 추정값 **150억**을 저장(EXT-R4-10 회귀). → 아래 §4.4의 가드 절차 필수.

### R6-G — `d03-p2r6-g-final-integrated-20261229/` (`00-R6G-INTEGRATED-REPORT.md`, `FINAL-GATE-MATRIX.json`)
- 통합: 제품 HEAD `2d06f523` 깨끗한 `git archive`(1,440파일) → R5-G 누적 91 → R6-A 12 → R6-B 3 → R6-C 2. 전 단계 `git apply --check` rc 0, **텍스트 충돌 0 · 수동 병합 0 · R6 3패치 겹침 0**. HEAD 대비 변경 **94파일**(신규 3), 추적 **1,489파일**, DDL 0.
- 결합 지문 3단계 + 경로 정규화: raw 최초 `c34d6732…` / raw 클린 재빌드 `059b2c6e…` / 스탬프 정규화 `c34d6732…`(= 최초 raw) / 경로+스탬프 정규화 `4cfb88ee…` · 1,787줄 · 212,344 B · `manifest-contract-check allPass true`.
- 정적·빌드: 루트 `tsc --build`·루트/api/admin `tsc --noEmit` 전부 exit 0(0B) · api build **194파일**(commit `43facb3`) · admin build **104파일**.
- 전체 `node --test` (213파일 4분할 2배치): **1,490 tests · 1,429 PASS · 59 FAIL · 2 SKIP** — 실패 59건 이름 multiset R5-G 기준선(1,458)과 **diff 0**(신규 0·해소 0). **`--test-force-exit` 미사용**, `check_force_exit_registry.py` ok=true(등록 213=213, 취약 파일 선언 시험 누락 0).
- 실 PG18.7 `DB54` 51파일: **372 tests · 319 PASS · 52 FAIL · 1 SKIP** · **`dart-template 72/72 PASS`** · 57014 0 · deadlock 0 · timedOut 0 · 실패 52건 이름 multiset·시그니처 **52/52 R5-G와 동일(strict 52)** · 실패 파일 11개(비게이트 기존). 하네스 타이머 unref 70건(투명 고지 §4.3).
- 지정 회귀: ZE 18/18 · R5-A 30/30 · ZC 18/18 · ZB/FB 22/22 · ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · parser-root-cause 17/17 · dart-golden 14/14 diff 0 · parse-golden-corpus 3/4(기존) · **골든63 changedDocs 0 · changedFields 0**.
- 관리자·통합: `r6b_verify` 20/20·70/70 · `r6b_verify_w` 32/32·157/157 · `r3b` 22/22·104/104 · `r2b` 26/26·111/111 · `F6` 51/51 · `F1` 76/76 · `unit-admin` 358/358 · H-01~14 14/14·113/113 · R6C-01~04 4/4·34/34 · 단위 25/25 · **롤백 가드 22/22**.
- Chromium 관리자 종단(실 admin 104파일 + 실 `dist/app.mjs` + 실 PG18.7 55452): **R6-B 15/15**(console 0, 비루프백 차단 8) · **R6-C/R5-C 이력 25/25**(console 0, 4차단) · **R5-B identity 20/20**(③ 픽스처 갱신, console 0, 12차단). 대표 스크린샷 `results/r6b-browser/d03-r6b-admin-02-consistent-saved.png`.
- 변이(최종 단일 트리에서 전수 재실행): **R6-A 15/15 + R6-B 10/10 + R6-C 12/12 = 37/37 KILLED · SURVIVED 0 · NOT_APPLIED 0 · ANCHOR_FAIL 0** · 전건 원복 · 클린 재빌드 raw `059b2c6e…` · 스탬프 정규화 = 최초 raw `c34d6732…`.
- `FINAL-GATE-MATRIX.json` **G01~G26 26/26 PASS** (`allPass: true`).
- 경계·정리: `/workspace/dart` HEAD·tree·status 무변경 · 동결 4폴더(R5-G 447 · R6-A 50 · R6-B 273 · R6-C 59) `sha256sum -c` FAILED 0 · 입력 패치 5종 sha 일치 · PG 종료 · 포트 55452/55501/55502 FREE · `/workspace/.tmp/d03_r6g`(삭제 전 2,257,116,874 B) 삭제 완료 · 운영 DB·외부 수집·실 발송·AI 호출·GitHub 쓰기 0.

---

## 3. v8.36 지적(`EXT-R5-02~05` · `08~09` · `11~14`) 해소 매핑

| ID | v8.36 심각도·요지 | 이번 R6 반영 | 대표 증거 | 상태 |
|---|---|---|---|---|
| `EXT-R5-02` | BLOCKER — 서로 다른 물리 표의 동일 좌표가 같은 셀로 처리 | R6-A `physicalCellKey = documentRef\|tableRef\|anchorRow\|anchorColumn` · `cellRef` 단독 중복 제거 삭제 · `documentRef` 전파 | ZE-01·02·05·18 · `MUT-R6A-01/14` KILLED · `r6a-from-r5g.patch` | **해소(PASS)** |
| `EXT-R5-03` | BLOCKER — 신주 수가 사건·증권·업무 사실 단위가 아니라 물리 셀 위치에 따라 합산 | R6-A `eventGroupRef`·`shareClass`·`componentRef`·`aggregationRole` · `aggregateNewShares` 사건 그룹·주식 종류·공란 보완 금지 · 문서 단위 최종 필드 게이트 | ZE-01~08·16 · `MUT-R6A-02/03/04/05/14/15` KILLED · `docs/ZE-01-18-contract.md` | **해소(PASS)** |
| `EXT-R5-04` | BLOCKER — 산술 정합성이 별도 표의 사건 동일성 근거로 확대 | R6-A 단일 수치 일치 → `COMPATIBLE_BUT_UNPROVEN` · 표 자체 산술은 사건 동일성에서 제거 · 공통 숫자 1개 클러스터 `numeric-only-identity-unproven` 차단 · 같은 절 보완표 종속만 인정 | ZE-09 · ZC-07 두 번째 단언 계약 갱신(승인 A) · C1C2-06 유지 · `MUT-R6A-06/07/08` KILLED | **해소(PASS)** |
| `EXT-R5-05` | MAJOR — 조달금액을 용도 라벨별 최초 값으로 선택 | R6-A `aggregateFunding`(사건 그룹·직접 총액 우선·통화 집합·단위 환산·`용도\|통화` 업무 키·충돌 보류) · 텍스트 폴백 차단 · 정렬 덮어쓰기 잠금 · 비고 열 제외(ZE-17) | ZE-11~15·17·18 · `MUT-R6A-09~13` KILLED | **해소(PASS)** |
| `EXT-R5-08` | MAJOR — 기존 저장값이 배열이 아니면 빈 배열로 치환하는 경계 | R6-B 비배열 손상 형상 구분 → 400 `STORED_ARRAY_SHAPE_CONFLICT`(손상 원본 보존·정본 무변경·이력 0) · 정본 `ARRAY_CONTRACT_VIOLATION` · 키 없음/빈 배열/null 경계 | R6B-11~20 · `MUT-R6B-08/09/10` KILLED | **해소(PASS)** |
| `EXT-R5-09` | BLOCKER — legacy 400 복구 과정에서 금융정보 내부 모순이 출력 | R6-B 금융 정합성 가드(개별·합산 > 조달액, 명시 ratio > 100 → 400 `FINANCIAL_CONSISTENCY_CONFLICT`, 금액 절단 0) · `acknowledgeFinancialConflict` 확인 저장·충돌 근거 보존 · 3개 HTTP 진입점 | R6B-01~10 · `r6b_verify` 20/20·70/70 · `r6b_verify_w` 32/32·157/157 · Chromium 15/15 · `MUT-R6B-01~07` KILLED | **해소(PASS)** |
| `EXT-R5-11` | MAJOR — 이력 봉투의 연산 종류와 복원 대상 ID 간 일관성 검증 누락 | R6-C `validCorrectionHistoryOperationLink` · 선행성(`restoreOf < row.id`) · 인코더 거부 · 디코더 `OPERATION_TARGET_LINK_MISMATCH`/`RESTORE_TARGET_NOT_PRECEDING` 격리 → 409 | R6C-01 · 단위 14/14 · `MUT-R6C-01~04` KILLED | **해소(PASS)** |
| `EXT-R5-12` | MAJOR — 버전 봉투 형상만으로 직접 저장 근거를 확정 | R6-C 봉투 v2 무결성 씰(허용 키 7개) · 예약 키 네임스페이스 고정 · 씰 없음/불일치/외부 키/형상 오류 격리 · 도달 가능성 실측(구 API 200 저장) | R6C-02 · reach 5/5 · `MUT-R6C-05~08/12` KILLED | **해소(PASS)** |
| `EXT-R5-13` | MAJOR — 대상 원천 복원과 정정 당시 전체 저장 상태 복원의 차이 | R6-C 씰 보호 `source` 신뢰 · `SOURCE_MISMATCH`(조회 false·복원 409) · `afterStored` 원천별 분리 · 동반 사본 독립 보강 보존 · UI 문구는 권고로 남김 | R6C-03·04 · H-01~14 14/14·113/113 · `MUT-R6C-09/10` KILLED | **해소(PASS)** |
| `EXT-R5-14` | MAJOR — 스키마 제안의 레거시 연산 기본값 문제 | R6-C `SCHEMA-CHANGE-PROPOSAL-ADDENDUM.md` — `operation` nullable·DEFAULT 없음 · 레거시 UNKNOWN/NULL · 이중 기록 불일치 보존 · 운영 DDL 미실행 | `SCHEMA-CHANGE-PROPOSAL-ADDENDUM.md` · `00-R6C-REPORT.md` §1.1·§5 | **보완(외부 재확인 대기)** |

**범위 밖(해소 주장 없음)**: `EXT-R5-06`·`07`·`10` 및 우선순위 4(`EXT-R5-01`·`15~19`)는 이번 R6의 교정 범위가 아니며 다루지 않았습니다.

---

## 4. 투명 공개 — 계약 갱신 · 미재실행 · 한계 · 필수 안내

감사가 과대평가되지 않도록, **계약이 바뀐 것과 하지 않은 것, 실패 경로가 제한된 것을 먼저** 적습니다.

### 4.1 계약 갱신 2건 (정직 공개)

1. **ZC-07 두 번째 단언** — R6-A 패치가 `artifacts/api-server/test/d03-r4a-attribution-zc.test.mjs` ZC-07의 두 번째 블록을 구 계약(`CURRENT_EVENT` / `excluded=false`)에서 새 계약(`UNATTRIBUTED` · `excluded=true` · `financialAuthority=EXCLUDED` · 사유 `numeric-only-identity-unproven`)으로 갱신했습니다(**사용자 승인 A, 2026-12-29**; `00-R6A-REPORT.md` §6). 사유: 그 블록은 절 머리글·표제·참조 근거 없이 표 A 내부 산술 정합 + 공통 주식수 1개만으로 "같은 사건 그룹" 확정을 기대했고, 이는 `EXT-R5-04` 반례와 구조적으로 동일합니다. 같은 절 보완표 종속 규칙으로 `C1C2-06`은 유지. 그 외 ZC-07 첫 번째 단언과 ZC 01~06·08~18은 무수정입니다. → 구버전 ZC 시험 파일로는 이 1건이 실패합니다(의도된 계약 변경).
2. **W2-12 / 브라우저 ③ 픽스처 변경** — R6-B `EXT-R5-09` 금융 정합 가드 도입으로 R5-B 원안의 W2-12 픽스처(조달 2,000,000,000원에 기존 이름 행 2,000,000,000원(100%) + 신규 ROW-NEW-1 3,000,000,000원(100%) → 개별 3e9 > 조달 2e9·합산 5e9 > 2e9 모순)가 이제 400 `FINANCIAL_CONSISTENCY_CONFLICT`로 거절됩니다(`w-r5g-orig-post/r5b-w.json`: 31/32·147/157, W2-12 실패). 신원 복구(레거시 400 → 명시 키 200) 의미를 유지하도록 **금액만 정합 숫자**(기존 1,000,000,000원(50%) + 신규 1,000,000,000원(50%) = 합산 2,000,000,000원 = 조달)로 산출물 스크립트 사본 `r6b_verify_w.mjs`(W2-12)와 `r6g_admin_identity_browser.mjs`(③)에서 갱신했습니다(`w-post-final2/r5b-w.json`: 32/32·157/157, identity 20/20). 단언 수 유지, **제품 코드·제품 시험 파일 무수정**.

### 4.2 기존 변이 122건 미재실행 (정직 공개)

- R5-G 산출 `mutation-impact-matrix.json` 기준 등록 127건 = RERUN_REQUIRED **122** + FROZEN_REDESIGN_SEPARATE 3(M1·M18·M7) + EXCLUDED_WITH_BASIS 2(M228-12·M228-12S).
- R6-G에서 재실행한 변이는 **신규 37건(R6-A 15 + R6-B 10 + R6-C 12)뿐**이며 **기존 122건은 재실행하지 않았습니다**(R3-G/R4-G/R5-G 라운드 실측 승계). 127건 매트릭스는 R6-G 변경 파일에 대해 재산출하지 않았습니다.

### 4.3 DB54 서버 로그 보존 범위 · `--test-force-exit` 미사용

- DB54 배치 러너가 tag당 `postgres-server.log` 1개를 덮어써 **최종 배치(12파일) 서버 로그만 보존**합니다. 그 로그에서 57014 0 · deadlock 0 · ERROR 0 · FATAL 1(pg_ctl fast stop 정상 종료). 나머지 39파일은 51개 TAP 로그 전수에서 `57014`/`deadlock` 문자열 0 · `timedOut` 0으로 확인했으나 **서버 로그 원문 증거는 없습니다**.
- 전체 `node --test`는 **`--test-force-exit` 절대 미사용**(`check_force_exit_registry.py` ok=true, 213=213, 취약 파일 선언 시험 누락 0). DB54 배치 러너도 플래그를 제거하고, `dist/app.mjs` 모듈 로드 시 생성되는 60초 이상 타이머만 `unref()`하는 하네스 전용 preload(`scripts/r5g_timer_unref.mjs`)를 썼습니다(unref 기록 70건: 90000ms setTimeout 28 · 600000ms setInterval 28 · 약 600000ms setTimeout 14; `logs/db54-timer-unref.jsonl`). 시험을 건너뛰지 않으며 제품 소스 무수정.

### 4.4 롤백 가드 필수 안내 (운영 필수)

- **무DDL 봉투 v2 행이 남아 있는 동안 R5-C/R6-C 경계를 넘어 이전 코드로 내려가면 안 됩니다.** 실측: 구 HEAD `2d06f523` 관리자 UI 복구 경로는 봉투를 보고서 `extracted`로 저장해 오염(HTTP 200, 이력 2→3) · R4-G는 이력#1 복원 시 직접 스냅샷 S1 **100억**이 아니라 추정값 **150억**을 저장(EXT-R4-10 회귀). 상세 `d03-p2r6-c-history-trust-20261229/ROLLBACK-COMPATIBILITY-REPORT.md`.
- 불가피한 롤백 시 **반드시** 아래 순서를 따릅니다(실 PG 실측 22/22 PASS):
  1. `node scripts/rollback_guard.mjs --dsn <DSN> --module <api>/dist/lib/correction-history-snapshot.mjs --pg-module <api>/package.json --mode check` → 봉투 잔존 시 **rc 2 차단**(`directEnvelopeRows`/`untrustedEnvelopeRows`/`blockedRowIds` 출력)
  2. `--mode downgrade --backup <파일>` → 정상 direct 봉투는 `submittedDraft`로 치환, 비신뢰 행이 있으면 기본 **rc 3 차단**(대체 초안 있는 행은 `--allow-untrusted`로 치환 가능, 없는 행은 항상 차단). 원 봉투+치환 초안을 아카이브 JSON(sha256)에 저장 후 낙관적 `WHERE corrected_extracted = 원봉투` 트랜잭션 갱신·봉투 0행 검증(rc 0)
  3. 이전 코드 배포
  4. `--mode restore-backup --backup <파일>` → 재전진 시 원 봉투 왕복 복원(불일치 행 보고)
- `scripts/rollback_guard.mjs` sha256 `2862d4b2fc8bca7cb75640fd733892e02ba8a44733ba5881b40c89e7f893f62f` (`results/rollback/r6c-rollback.json` 22/22 PASS).

### 4.5 그 밖의 한계·승계

- **R6-B는 별도 서술형 보고서 md가 없습니다** — 결과 JSON·스크립트·로그·스크린샷 274파일로 증거를 제출했고, 요약은 R6-G 통합 보고서 §4.3·§4.5와 R6-B `results/` JSON을 참조합니다.
- **무결성 씰은 비밀키 없는 SHA-256 해시**입니다 — 우연한 형상 충돌·사후 변조 탐지·출처 구분용이며 운영자 권한 악의 위조를 막는 인증(HMAC/서명)은 아닙니다(`00-R6C-REPORT.md` §5.1).
- **EXT-R5-13 UI 복원 안내 문구 개정 미반영** — 파일 경계(`lib/correction-history-snapshot.ts` 전용) 밖이어서 코드 수정 없이 권고로 남겼습니다.
- **기존 상태 승계** — `parse-golden-corpus` 3/4(기존 스냅샷 불일치 1건) · 전체 59 FAIL · DB54 52 FAIL(비게이트 11파일)은 R5-G와 동일하며 변경하지 않았습니다. DB54 52건은 이름·시그니처 모두 R5-G와 동일(strict 52, 날짜정규화 52).
- **지문의 경로 의존성** — api dist 58파일이 빌드 루트 절대경로(`/workspace/.tmp/d03_r6g/dart`)를 포함합니다. 다른 루트 교차 재현은 이번 라운드에서 하지 않았고 3계층 정규화 값(`4cfb88ee…`)을 기록했습니다. `fingerprint-separation.json`의 `firstEqualsFinalInSameRootSession:false` 필드는 R5-G와 같은 산식 특성(경로 정규화가 스탬프 토큰을 치환하지 않음)이고, 권위 값은 2계층 스탬프 정규화 = 최초 raw(`c34d6732…`)입니다.
- **운영 반영 없음** — 제품 저장소·GitHub·CI·배포·운영 DB는 건드리지 않았습니다(제품 쓰기 0, 운영 반영은 별도 승인 사항).

---

## 5. 감사 요청 사항 (v8.37)

아래 관점에서 독립 검토 의견을 부탁드립니다. (권고·지적·질문 전부 환영)

1. **무결성**: §1의 해시가 실제 파일과 일치하는지, `SHA256SUMS.txt` 비순환 검증(50/273/59/466)이 통과하는지, 최종 단일 지문 raw 최초 `c34d6732…`·raw 클린 재빌드 `059b2c6e…`·스탬프 정규화 `c34d6732…`·경로+스탬프 `4cfb88ee…`를 매니페스트에서 재계산해 일치하는지, 1,787줄 매니페스트 계약(`manifest-contract-check.json`)이 재현되는지.
2. **게이트 주장 대비 증거**: `FINAL-GATE-MATRIX.json`의 G01~G26 각 수치(94파일·추적 1,489·api dist 194·admin dist 104·전체 1,490건 1,429P/59F/2S·DB54 319P/52F/1S·dart-template 72/72·ZE 18/18·R5-A 30/30·ZC 18/18·r6b_verify 20/20·70/70·r6b_verify_w 32/32·157/157·H 14/14·113/113·R6C 4/4·34/34·rollback 22/22·unit-admin 358/358·F1 76/76·F6 51/51·변이 37/37 KILLED)가 같은 폴더 `results/`·`logs/` 증거 파일과 대응하는지, 과장·누락이 없는지.
3. **R6-A·R6-B·R6-C 각 트랙의 교정이 v8.36 지적(`EXT-R5-02~05`·`08~09`·`11~14`)을 실제로 닫는지.** 특히 R6-A의 `aggregateNewShares`/`aggregateFunding` 업무 신원과 보완표 종속 규칙·ZC-07 계약 갱신(§4.1)이 타당한지, R6-B의 금융 정합 가드·`acknowledgeFinancialConflict`·비배열 손상 형상 경계와 W2-12/브라우저 ③ 픽스처 갱신(§4.1)이 승인된 계약과 정합적인지, R6-C의 무결성 씰(비밀키 없는 SHA-256)과 롤백 가드 절차(§4.4)가 충분한지.
4. **§4의 투명 공개(계약 갱신 2건, 기존 변이 122건 미재실행, DB54 서버 로그 최종 12파일 한계·timer unref, `--test-force-exit` 미사용, 롤백 가드 필수, 범위 밖 EXT-R5-06·07·10, 기존 상태 승계)의 분류가 정직하고 타당한지**, 누락된 잔여 결함·위험이 있는지.
5. **통합 패치(94파일)의 적용 결과·최종 지문이 재현 가능한지**, 운영 반영 전 추가로 필요한 검증이 무엇인지. (참고: 우선순위 4 항목 — 기존 변이 122건 재실행·다른 작업 루트 독립 재현·배치별 서버 로그 보존 등 — 은 이번 R6 범위 밖이며 감사 의견으로 후속 우선순위를 제안해 주시면 반영하겠습니다.)

**보고서 형식 (요청)**: 기존처럼 **상세한 기술 감사 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성**해 주시고, **맨 마지막에 기계 검증용 요약 JSON 블록 하나(`approval_issued: false`)를 붙여** 주세요.

예시(마지막 블록):

```json
{
  "case_id": "D03-P2R6-FINAL-AUDIT-001",
  "audit_round": "v8.37",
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
- **이 감사 팩** (`d03-p2r6-audit-pack-20261229/`):
  - `00-CASE-MANIFEST.json`
  - `01-AUDIT-REQUEST.md` (이 문서)
  - `SHA256SUMS.txt` (위 2파일 비순환 체크섬)
- **증거 4폴더**: `d03-p2r6-a-finance-identity-20261229/` · `d03-p2r6-b-admin-consistency-20261229/` · `d03-p2r6-c-history-trust-20261229/` · `d03-p2r6-g-final-integrated-20261229/`
- 커밋 고정 예: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/d03-p2r6-audit-pack-20261229/00-CASE-MANIFEST.json`
- `d03-p2r6-audit-pack-20261229/00-CASE-MANIFEST.json` 의 `entry_files[].raw`에는 모든 핵심 진입 파일의 커밋 고정 raw 링크(`<COMMIT_SHA>` 자리표시자)가 들어 있습니다. `tree` 링크가 아니라 raw 링크를 사용해 주세요.

`<COMMIT_SHA>`에는 `hk` 전달 메시지의 40-hex 커밋 SHA를 사용해 주세요(증거 4폴더 + 감사 팩이 모두 같은 커밋). 커밋은 자기 자신의 SHA를 담을 수 없으므로 이 문서와 매니페스트에는 자리표시자만 있습니다.

---

## 8. 체크섬

- `SHA256SUMS.txt`는 `00-CASE-MANIFEST.json`과 `01-AUDIT-REQUEST.md` 2파일을 나열하며 자기 자신은 제외합니다.
- 검증: `cd d03-p2r6-audit-pack-20261229 && sha256sum -c SHA256SUMS.txt` → **2/2 OK**
- 각 증거 폴더도 같은 방식으로 검증합니다 (`cd <folder> && sha256sum -c SHA256SUMS.txt`; **50 / 273 / 59 / 466** 항목).
- 감사 팩 3파일: `00-CASE-MANIFEST.json` · `01-AUDIT-REQUEST.md` · `SHA256SUMS.txt`.
