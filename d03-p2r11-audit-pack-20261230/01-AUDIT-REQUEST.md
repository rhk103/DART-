# D-03 P2-R11 최종 감사 요청서 — 외부 독립 기술감사 v8.42

- **case_id**: `D03-P2R11-FINAL-AUDIT-001`
- **선행 케이스**: `parent_case: D03-P2R10-FINAL-AUDIT-001` · `parent_d03_commit: 56fa63ac5e896029a47a148bc5fc1687ee2fe372` (v8.41 감사 대상 패키지)
- **이 커밋의 git 부모**: `5773d6b64f75a1cf2f495031ee9e2eba99127dab` — `rhk103/DART-` 현 `main` HEAD(IAAS BRIDGE-01-R8.1 Pilot-019 게시 커밋). 직전 D-03 게시 커밋 `56fa63ac…` 이후 이 커밋 전까지 IAAS 전용 커밋 3건(Pilot-017 `9860f0dbe411…` · Pilot-018 `db93b6a28c9a…` · Pilot-019 `5773d6b6…`, 각 38파일)이 main에 추가돼 있으며, 이번 단일 커밋의 **1,575파일은 전부 `d03-p2r11-*` 경로**입니다(IAAS 항목 0).
- **작성**: 2026-12-30 (Asia/Seoul) — `generated_at_utc`·`generated_at_kst` 실측 시각은 `00-CASE-MANIFEST.json`에 있습니다(실제 시스템 시계 자동 기록).
- **상태**: **`approval_issued: false`** — 이 문서는 외부 독립 기술감사 `v8.42`에 대한 **감사 의견 요청서**이며, 어떤 승인서·합격 판정도 아닙니다.
- **격리**: `d03_only: true` · `iaas_mixed: false` — 이 감사 팩과 증거 4폴더는 **`D-03` 전용**이며 `IAAS` 자료·코드·폴더와 완전히 분리돼 있습니다(같은 커밋에 IAAS 항목 0).
- **저장소**: `rhk103/DART-` (공개) · **이 감사 팩 경로**: `d03-p2r11-audit-pack-20261230/`
- **단일 커밋**: 이 감사 팩 3파일과 증거 4폴더(합 **1,572파일**)가 **같은 단일 커밋**에 추가됩니다(총 **1,575파일**). 커밋 40-hex SHA는 `hk` 전달 메시지에 있으며, 아래 모든 경로(`<COMMIT_SHA>` 치환)에 사용합니다.

---

## 0. 자기완결 안내 — 이 요청서만으로 감사를 시작하는 방법

1. **커밋 고정 raw URL 템플릿**: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/{path}`
   - 예: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/d03-p2r11-audit-pack-20261230/00-CASE-MANIFEST.json`
   - `main` 최신은 쓰지 말고 반드시 hk 전달 메시지의 `<COMMIT_SHA>`로 고정해 주세요.
2. **기계 판독 매니페스트**: `d03-p2r11-audit-pack-20261230/00-CASE-MANIFEST.json` — 4폴더 핵심 진입 파일의 경로·바이트·SHA-256·raw 경로, 폴더별 파일 수·총 바이트, 최종 단일 지문(4값), 기준선·격리 후보 식별자, v8.41 지적 해소 매핑, 승인 상태, 투명 고지, 생성 시각(UTC·KST).
3. **무결성 확인**: 각 폴더의 `SHA256SUMS.txt`(자기 자신 제외 비순환)로 폴더 전 파일을 검증합니다.
   - `cd <folder> && sha256sum -c SHA256SUMS.txt` (항목 수 **64 / 83 / 7 / 1,414**)
   - 참고: `d03-p2r11-a-product-financial-20261230/SHA256SUMS.txt` 와 `d03-p2r11-b-guard-public-durability-20261230/SHA256SUMS.txt` 는 경로를 `./<path>` 형식으로 나열합니다(`sha256sum -c` 호환). `R11-C`·`R11-G` 는 접두어 없는 `<path>` 형식입니다.
4. **감사 팩 자체 체크섬**: `d03-p2r11-audit-pack-20261230/SHA256SUMS.txt` — `00-CASE-MANIFEST.json`·`01-AUDIT-REQUEST.md` 2파일 수록, `SHA256SUMS.txt` 자신은 제외(비순환), `sha256sum -c` **2/2 OK**.

---

## 1. 최종 단일 지문과 기준선

| 항목 | 값 |
|---|---|
| **최종 단일 지문 (raw, 최초 선동결 빌드)** | **`e178a13536527f1ece037608775731efbf8cd0e3faaa14575c438897233b1bea`** |
| **최종 단일 지문 (raw, 클린 최종 재빌드)** | **`80e3089d511c219103c4b12b8469bf170311e68c8460ecfffd9178fdd6846d67`** |
| **최종 단일 지문 (스탬프 정규화)** | **`e178a13536527f1ece037608775731efbf8cd0e3faaa14575c438897233b1bea`** — = 최초 raw와 일치(194/194) |
| **최종 단일 지문 (경로+스탬프 정규화)** | **`b50efce0cca06234039db46fdff53e115060227cd5ee5f4b9c4a16396685c1b5`** |
| 지문 정의 | `results/final-single-fingerprint-{first,final,normalized,pathstamp-normalized}.manifest.sha256` 파일의 SHA-256. 각 매니페스트는 소스 트리 추적파일 1,501 + api dist 194 + admin dist 104 = **1,799줄**(213,881 B)의 정렬된 `sha256  path` 목록 |
| raw ↔ 스탬프 정규화 차이 | raw 최초 `e178a135…` ↔ raw 클린 최종 `80e3089d…`의 차이는 **api dist 3파일**(`app.mjs`·`index.mjs`·`routes/health.mjs`)의 빌드 스탬프 2토큰(`version=YYYYMMDD-HHMM`, `buildTime=ISO8601+09:00`)뿐 → 스탬프 정규화 후 **194/194 일치**, 결합 정규화 = 최초 raw. 최초 빌드 스탬프 `version=20261230-2228 commit=107cd2b buildTime=2026-12-30T22:28:59+09:00` · 클린 최종 `version=20261230-2255 commit=107cd2b buildTime=2026-12-30T22:55:56+09:00` |
| **first/final 정의 · EXT-R8-15 이행** | 최초 클린 빌드(22:29:01 api / 22:29:11 admin) 직후 **22:29:15** 첫 명령으로 `first` 매니페스트 4종을 **선동결**하고 22:29:24 api/admin dist를 **읽기전용 사본** `dist-first-frozen/`으로 동결했습니다. 전체 `node --test`(22:29:31 시작)·골든63·지정 회귀·DB54 3배치·Chromium 3종·PG/HTTP 회귀는 **전부 이 first 산출물**에서 실행했고, 변이 39건(22:54:25~22:55:50)은 그 뒤에만 실행했습니다. 원복 뒤 클린 재빌드 2회(22:55:55 → 22:55:57) → `final` 매니페스트(22:56:04). 동결 사본 무결성 재확인(22:56:37): api 194/admin 104 `unchangedFromFirstManifest: true`, 불일치 0 (`results/first-frozen-integrity.json`). |
| 3계층(경로+스탬프 정규화) | api dist 일부 파일(58파일)의 빌드 루트 절대경로 토큰(`/workspace/.tmp/d03_r11g/dart`)을 `<BUILD_ROOT>`로 치환 + 스탬프 2토큰 정규화(admin dist 경로 의존 0). `manifest-contract-check.json` **allPass true · errors []** |
| 소스 트리 지문 (1,501파일) | **`02d7c176bc02bd824bcc2614461a60f03ea536f7a0e57d3b24e5bcef0b68f61f`** (`results/source-files-final.sha256`, first=final) |
| api dist 지문 (194파일) | 최초 raw `b0f64690b6968f594fe750529e24d95badfe25091d8d6a991ac7dcce5bc678b4` · 클린 최종 raw **`ff828b56e72092883addd3afe2001d8fcf46c6405fe925551479cf99fd5ee52f`** — R10-G와 동일 194파일 |
| admin dist 지문 (104파일) | **`48f0ac02dd6f90942a48b5869b761fc8e473fa74d3a96ae052e4726be2c0b02a`** (first=final, R5-G~R10-G 값과 동일 — admin 소스 무변경·결정적 빌드) |
| **최종 누적 패치 (HEAD → 최종 R11-A 저장소)** | `d03-p2r11-g-final-integrated-20261230/cumulative-r11-from-head.patch` — **106파일** · 2,305,779 B · **`d10abc9be829d73d90511f51691c845804b7898f51597e91f2f0f7dcf138387e`** |
| R10-G 기준 델타 패치 (R10-G → 최종 R11-A 저장소) | `d03-p2r11-g-final-integrated-20261230/r11-delta-from-r10g.patch` — **10파일** · 157,009 B · **`1da80fb9de8d1d505f8830085438938b897d2e50a981f0f8af18c53581f27bbd`** (= 입력 `r11a-from-r10g.patch`와 바이트 동일) |
| R11-A 단독 패치 (R10-G → R11-A) | `d03-p2r11-a-product-financial-20261230/r11a-from-r10g.patch` — 10파일(소스 6 수정 + 신규 시험 4) · 157,009 B · `1da80fb9…` |
| R11-B 단독 패치 (r10c-1 가드 → r11b-1 가드) | `d03-p2r11-b-guard-public-durability-20261230/r11b-from-r10c.patch` — 1파일(`scripts/rollback_guard.mjs`) · 46,622 B · `c3b693ad25443ca96f7daf0acc442bf94426a5661e359de83d4770fa10de7c65` |
| 입력 R10-G 누적 패치 (HEAD → R10-G) | `d03-p2r10-g-final-integrated-20261230/cumulative-r10-from-head.patch` — 102파일 · 2,197,178 B · `f8427b1846bad0c7095b9c7bf6428235fe95e0ee0b86eee18ebc8118e9e43586` (R10 게시물 `56fa63ac…`의 동결 입력, 무수정) |
| 입력 외부 감사 원문 v8.41 | `d03-v841-audit-reply-20261230.txt` — 134,550 B · `c9ab5dc392ba1a8ba0506cb2d6633e6bb5b1d1a11c71e30562f3be034aeff1a3` (무수정) |
| 운영 도구 (제품 패치 미포함) | `d03-p2r11-b-guard-public-durability-20261230/scripts/rollback_guard.mjs` — toolVersion **`r11b-1`** · **109,855 B · 1,884줄(LF)** · **`ae1c6ffada6f7a6ad20107b581f23d8ae17f86b5e0fc245d68142e8e0199666c`** (기준 `r10c-1`: 88,473 B · 1,555줄 · `5909bd0754ea697cc016ace901bda8fbc96468eb4465791430a100d82ccdcfaf`) |
| R11-C 판정기 · 자체시험 | `scripts/gate_evaluator_r11.py` 114,382 B · `1d6fec5bc6e42a277027546e9316ee35c68926a0b6c292128d7e7f847f29aff1` · `scripts/gt_self_test_r11.py` 33,559 B · `6dc8caba93248b8c04c26e1830c5dd017c2a8b9729d4924ea0b44d6b2c1c98b6` |
| **제품 기준선 (읽기 전용)** | `rhk103/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` · tree `95eee996c889d0c798efe51148efaf2d13bf49b8` — **이 게시 작업으로 변경 0** (`product_baseline`) |
| **격리 통합 후보 (R11-G)** | commit `107cd2b31231d365421b2059b38f40862f0e7c5a` · tree `b4f224026188c2db4aaf70607e3d35cd555d9269` · 추적 1,501 · HEAD 대비 106파일 · R10-G 대비 10파일 (`isolatedCandidate` — `results/patch-verification.json`·`FINAL-GATE-MATRIX.json`; **EXT-R6-02 분리 기록**) |
| 승인 상태 | **`approval_issued: false`** (기술 승인·제품 반영·릴리스 승인 없음) |

**지문 재계산 방법**: `results/final-single-fingerprint-final.manifest.sha256` 파일을 받아 `sha256sum` → `80e3089d…`이어야 합니다. 최초 선동결 매니페스트(`…-first.manifest.sha256`)와 스탬프 정규화 매니페스트(`…-normalized.manifest.sha256`)의 `sha256sum` → `e178a135…` (= 최초 raw). 경로+스탬프 정규화 매니페스트(`…-pathstamp-normalized.manifest.sha256`) → `b50efce0…`. 매니페스트는 소스(무접두) + `api-dist/` + `admin-dist/` 경로의 1,799줄(213,881 B)이며 `manifest-contract-check.json` **allPass true · errors []**입니다.

**패치 적용 확인(보고서 기록)**: `cumulative-r11-from-head.patch`는 제품 HEAD `2d06f523`의 깨끗한 `git archive`에서 `git apply --check` rc 0 → 적용 후 tree `b4f22402…` = 후보 tree(diff 0). `r11-delta-from-r10g.patch`는 깨끗한 R10-G에 같은 방식으로 적용 → tree `b4f22402…`(diff 0). `r11b-from-r10c.patch`는 기준 가드(`r10c-1` `5909bd07…`)에 적용해 `ae1c6ffa…` 바이트 동일. 통합 순서는 HEAD archive(1,440) → R10-G 누적 102(1,497) → R11-A 10(1,501) + 운영 가드 r11b-1(저장소 밖) + R11-C 판정기 2(저장소 밖), 텍스트 충돌 0 · 수동 병합 0 · **R11 3트랙 파일 집합 교집합 0**(R11-A 10 · R11-B guard 1 · R11-C 스크립트 2). 최종 추적 **1,501파일**, HEAD 대비 변경 **106파일**(R10-G 102 + R11-A 신규 시험 4; 소스 6파일은 R10-G에서 이미 변경된 동일 집합), DDL·SQL 마이그레이션 변경 **0**. 신규 4파일: `artifacts/api-server/test/d03-r11a-{finance-v3-zj,ownership-ow,history-binding-hb,v3-semantic-mapping}.test.mjs`.

---

## 2. 4폴더 구성과 핵심 결과 요약

| # | 폴더 | 트랙 | 파일 수 | 바이트 | SHA256SUMS | 판정 |
|---:|---|---|---:|---:|---|---|
| 1 | `d03-p2r11-a-product-financial-20261230` | **R11-A** — 금융/v3 대응표·포함배제 신원·역할 재집계 차단·0원 충돌·하한/최소합계·행 id 결박 (`EXT-R10-08~13`) | 65 | 1,075,868 | 64/64 OK (`376c2d9b…`) | PASS |
| 2 | `d03-p2r11-b-guard-public-durability-20261230` | **R11-B** — 가드 public 스키마 고정·check 관찰/환경 분리·스냅샷 관측·완료 기록 내구성·상태 축 분리 rc 6 (`EXT-R10-14~18`) | 84 | 1,414,306 | 83/83 OK (`bce149cb…`) | PASS |
| 3 | `d03-p2r11-c-gate-assurance-20261230` | **R11-C** — 게이트 판정기 커버리지 fail-closed·G28 불변식·원본 증거 대응·자체시험 지문 결박·외부 경로 제거·상위 상태 축 분리 (`EXT-R10-02~07·21`) | 8 | 256,047 | 7/7 OK (`7a7a45e3…`) | PASS |
| 4 | `d03-p2r11-g-final-integrated-20261230` | **R11-G** — 3단위 통합·EXT-R8-15 선동결 지문·전체 node 1,635·DB54·Chromium·변이 39/39·R11-C FULL 39/39·GT-01~32 32/32·`FINAL-GATE-MATRIX.json`(3단위 분리 상태, 단일 `allPass` 없음) | 1,415 | 25,919,917 | 1,414/1,414 OK (`2cec0cd8…`) | COMPLETED |
| | **증거 4폴더 합계** | | **1,572** | **28,666,138** | **1,568항목** | |

폴더별 `SHA256SUMS.txt` 항목 수는 **64 / 83 / 7 / 1,414**(합 1,568, 자기 제외 비순환)이며 게시 전 `sha256sum -c` 전건 OK를 확인했습니다. 각 폴더의 자세한 내용은 첫 번째 진입 파일(`00-R11A-REPORT.md` / `00-R11B-REPORT.md` / `00-R11C-REPORT.md` / `00-R11G-INTEGRATED-REPORT.md`)에 있습니다.

### R11-A — `d03-p2r11-a-product-financial-20261230/` (`00-R11A-REPORT.md`, `r11a-from-r10g.patch`, `v2-v3-permission-mapping-16.json`, `results/*.json`, `logs/*`)

- 대응 지적: `v8.41` **`EXT-R10-13` (BLOCKER)** · **`EXT-R10-08`·`09`·`10`·`11`·`12` (MAJOR)** — 제품 소스 6파일 + 신규 시험 4파일.
- 교정 전 → 교정 후(실측, `results/test-summary.json`): ZJ **1/9 → 9/9** · OW **0/10 → 10/10** · HB **0/7 → 7/7** · v2→v3 매핑 **15/20 → 20/20** · HTTP `r11a_verify` **3/9(4/19 checks) → 9/9(19/19 checks)** · `d10b_verify` **18/18(41/41)**.
- 구조 교정 `r11a-from-r10g.patch` (10파일 · 157,009 B · `1da80fb9…` · DDL 0):
  - **EXT-R10-13 (BLOCKER)**: 동결 16건 실패를 **`FROZEN-V2`**(4파일 16건, 삭제·기대 교체 없이 그대로 동결 — 교정 전후 실패 이름 16/16 동일: r5c 4·r6c 3·r7c 5·r8c 4) / **`LEGACY-V2`**(LV2-01~04 — 과거 v2 봉투는 내용 표시만, 자동 쓰기 복원 `UNVERIFIED_LEGACY_V2` 차단, 원천 분기·대상 분기 앞을 v2 게이트가 가리는 경계 고정) / **`SEMANTIC-V3`**(SV3-01~16 — v3 출처 + 개별 행 id 결박에서 원래 업무 분기 `SOURCE_MISMATCH`·`RESTORE_TARGET_FOREIGN_SCOPE`·`RECEIPT_SCOPE_MISMATCH`·`ROW_IDENTITY_ABSENT`·`RESTORE_TARGET_OUT_OF_VIEW`·`RESTORE_TARGET_MISSING` 등에 도달함을 단언) 3분류 + 1:1 대응표 `v2-v3-permission-mapping-16.json`(`fd96da18…`, 16건 `oldTestFile/oldTestName/businessMeaning/v2FailureCause/semanticV3Test/branchReached/legacyV2`).
  - **EXT-R10-08 (MAJOR)**: `resolveCompositeUnionTotal()` — 종류 번호 키를 `Map<number, {identity, value}>`로. 같은 번호의 다른 신원·다른 수량은 덮어쓰지 않고 `null` 보류, 같은 신원·같은 수량 반복만 1회 계산(ZJ-01~06).
  - **EXT-R10-09 (MAJOR)**: `FinancialFactAggregation.breakdown`에 `resultKind`·`confirmedTotal`·`contributions[]`·`compositeUnion{confirmedUnionTotal, rangeSubtotals, intersectionDeduction, detailComponents}`·`roleReaggregationSafe=false`; 셀 주석 `aggregationContribution`(`PARTIAL_RANGE_SUBTOTAL`·`INTERSECTION_DEDUCTION`·`PARENT_TOTAL`·`COMPONENT`·`DIRECT_TOTAL`·`REPEATED_EVIDENCE`·`UNKNOWN`); 단일 통로 `reaggregateShareEvidenceByRole()`가 부분 범위 TOTAL·교집합 차감·상위 TOTAL이 있으면 `COMPOSITE_UNION_REQUIRES_CONFIRMED_TOTAL`/`PARTIAL_TOTAL_REQUIRES_CONFIRMED_TOTAL`로 재합산 거부(R11-09A~C).
  - **EXT-R10-10 (MAJOR)**: `shared.ts` — 행마다 `explicitAmount`(0 포함, null=미기재)와 `amountHeld` 분리, 소유 단위별 `explicitAmounts`/`positiveAmounts`/`zeroRows`/`missingRows`/`heldRows` 분리. 0원 vs 양수는 `CONFLICT`·`EXPLICIT_ZERO_VS_POSITIVE_CONFLICT`, 0원끼리는 정상 0, null은 충돌 아님, HELD는 `JOINT_UNIT_AMOUNT_HELD`로 UNVERIFIED 보존. HTTP OW-H01 200→**400 CONFLICT**, OW-H04 200→UNVERIFIED·`JOINT_UNIT_AMOUNT_HELD`(OW-01~06·OW-H01~H05).
  - **EXT-R10-11 (MAJOR)**: `conservativeLowerBound`(보수 하한) vs `possibleTotalMin`(실현 가능 최소 합계) 분리 — 충돌 단위 주장값 조합 전수 비교(≤1024 `EXACT`, 초과 `CONSERVATIVE_ONLY`), `totalInvestmentAmount`는 보수 하한 유지 + `totalInvestmentAmountKind="UNCONFIRMED_CONSERVATIVE_LOWER_BOUND"` 표지. 감사 반례 `{70억,90억}`+미확인 90억 → 하한 70억·**possibleTotalMin 90억**·최대 180억(R11-11A~D·HTTP R11-11H).
  - **EXT-R10-12 (MAJOR)**: 공시 출처 결박(v3)과 개별 정정 이력 행 id 결박 분리 — `eventRowBinding`(`EXACT_ROW_ID_BOUND`|`DISCLOSURE_SCOPE_ONLY`|`NOT_APPLICABLE`)·`originCorrectionId`(선택 키, v3 씰 대상, 없으면 종전 v3 호환), 불일치 `ORIGIN_ROW_ID_MISMATCH` 409·은닉, 형상 오류 `INVALID_ENVELOPE_SHAPE`. 라우트 `reports·power-map` INSERT `returning({id})` 직후 같은 트랜잭션 재씰 UPDATE(HB-01~06·HB-S1·HTTP HB-R1~R3).
- 회귀: ZI 10/10 · R10-B 단위 10/10 · ZH 18/18 · ZG 15/15 · ZF 18/18 · ZE 18/18 · ZC 18/18 · R5-A 30/30 · ZB/FB 22/22 · ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · parser-root-cause 17/17 · dart-golden 1/1(14단언 diff 0) · parse-golden 3/4(기존 불일치 88 동일) · r5c 7/11·r6c 11/14·r7c 3/8·r8c 7/11(동결 16건) · **골든63 changedDocs 0·changedFields 0** · **신규 변이 MUT-R11A-01~20 20/20 KILLED**(SURVIVED 0·ANCHOR_FAIL 0·BUILD_FAIL 0·원복 20/20·클린 재빌드 rc 0) · PG 18.7 `127.0.0.1:55465` 종료·FREE.
- 투명 고지: `routes/admin/reports.ts` INSERT 2곳(EDIT·RESTORE)에 `returning(id)` 후 같은 트랜잭션 재씰 UPDATE 2훅 — 브리프 소유 파일 목록(`shared·power-map`) 밖 1건(EXT-R10-12를 실제 관리자 쓰기 경로에서 작동시키기 위함, 패치·시험·고지 포함, R11-B/R11-C와 겹침 0). 기존 v3 봉투(`originCorrectionId` 없음)는 `DISCLOSURE_SCOPE_ONLY`로 명시(소급 결박 불가).

### R11-B — `d03-p2r11-b-guard-public-durability-20261230/` (`00-R11B-REPORT.md`, `r11b-from-r10c.patch`, `scripts/rollback_guard.mjs`(r11b-1), `scripts/rollback_guard_r10c-1-baseline.mjs`, `results/*`)

- 대응 지적: `v8.41` **`EXT-R10-14` (BLOCKER)** · `EXT-R10-15`·`16`·`17`·`18` (MAJOR) — 저장소 밖 운영 도구 `scripts/rollback_guard.mjs` 1개 파일 전용(제품 코드 무변경).
- 교정 전 반례(`r10c-1`, `results/rb-r11b-pre/r11b-rb.json`): **RB-74~87 14/14 결함 재현** — `search_path=audit_fixture` 오염 시 `current_schema()` 기반 신원이 `audit_fixture` 동명 테이블을 MATCH로 통과(실제로는 public 변경, advisory lock 키 `:audit_fixture`), check `legacyCodeStartAllowed=true`·`identityStatus.verdict="NOT_APPLICABLE"`, 서버 관측 격리수준 `read committed`/읽기전용 `off`에서도 `externalRecheck.ok=true`·rc 0, 완료 기록 디렉터리 fsync·재읽기 부재, 완료 기록 실패 무시 `rc 0`, 증거 미완료 COMMITTED `rc 0`·`legacyCodeStartAllowed=true`.
- 교정 후 표적(`r11b-1`, `results/rb-r11b-post/r11b-rb.json`): **RB-74~87 14/14 PASS**.
  - **EXT-R10-14 (BLOCKER)**: `TARGET = {schema:"public", table:"dart_disclosure_extraction_corrections"}` 단일 상수에서 DML·OID/열 조회(`WHERE n.nspname=$1 AND c.relname=$2`·`table_schema=$1 AND table_name=$2`)·`schemaFingerprint`·백업/재확인·advisory lock 키(`hashtext(db || ':' || $1::text)`, `[TARGET.schema]`) 파생. `current_schema()`·`search_path`는 관측 진단 필드(`currentSchemaObserved`·`searchPathObserved`)로만 기록. 대상 부재는 `TARGET_TABLE_ABSENT` rc 4로 DB 변경·백업·`BEGIN` 전 차단. RB-75에서 `pg_locks` 관측 advisory lock `public_key=true`·`fixture_key=false`, fixture 무접촉.
  - **EXT-R10-15**: check 결과 `observedEnvelopeCount`/`dataCompatibleWithLegacyCode`(관찰) vs `deploymentTargetIdentityMatch="UNVERIFIED"`·`deploymentTargetIdentityVerified=false`·`legacyCompatibilityVerified=false`·`legacyCodeStartAllowed=false`(항상)·`operationalCutoverComplete/Ready=false`·`identityStatus.verdict="UNVERIFIED"`(`CHECK_MODE_NO_APPROVED_REFERENCE_IDENTITY`) 분리. 종료코드 0/2 유지(단순 조회).
  - **EXT-R10-16**: `snapshotRequested`·`snapshotBeginAccepted`·`snapshotServerSettingsVerified`(서버 관측 `repeatable read`+`read only`일 때만)·`snapshotConsistencyConfirmed`·`serverIsolation`/`serverReadOnly` 분리. 미확정 시 `externalRecheckVerified=false` → `COMMITTED_RECHECK_FAILED` rc 5, 재대조 `apparentState="SNAPSHOT_NOT_CONFIRMED"`.
  - **EXT-R10-17**: `writeCommitRecordDurable()` — `O_EXCL` 생성(기존 `COMMIT_RECORD_EXISTS` 거부·원본 보존) → 쓰기 → 파일 fsync → 부모 디렉터리 fsync → 재읽기 바이트/sha256/JSON/필수 필드 대조. 실패 시 이번 호출이 만든 파일만 제거, `commitRecordStage`·`commitRecordVerification`·`commitRecordSha256`·`commitRecordBytes` 기록. `ROLLBACK_GUARD_TEST_FAULT` 6토큰.
  - **EXT-R10-18**: `databaseOperationSucceeded`·`dataCompatibleWithLegacyCode`(관측)·`operationalEvidenceComplete`·`operationalCutoverReady`(항상 false)·`operationalCutoverPrerequisitesMet`·`legacyCodeStartAllowed`·`exitCodeMeaning` 분리. 운영 증거 미완성 `COMMITTED`는 **rc 0이 아니라 신규 rc 6**(`COMMITTED_OPERATIONAL_EVIDENCE_INCOMPLETE`). RB-72 기대값 rc 0→rc 6 갱신(사본 스크립트만).
- 회귀(최종 `r11b-1` sha, R9-G 통합 참조 트리): **RB-01~16+09b 17/17 · RB-17~34 18/18 · RB-35~55 21/21 · RB-56~73 18/18(합 74/74)** · H-01~14 14/14(113/113) · R6C-01~04 4/4(34/34) · 롤백 호환 22/22 · HT-01~22 22/22(knownLimitations `["HT-17"]`) · `IS TRUE` CHECK **10/10**(기존 9/10, newAllMatch true·oldAllMatch false=레거시 1건만 불일치) · **신규 변이 MUT-R11B-01~19 19/19 KILLED**(`restoredIdentical:true`, `ae1c6ffa…`=최종) · PG 18.7 `127.0.0.1:55466` 종료·FREE.

### R11-C — `d03-p2r11-c-gate-assurance-20261230/` (`00-R11C-REPORT.md`, `scripts/gate_evaluator_r11.py`, `scripts/gt_self_test_r11.py`, `results/*`)

- 대응 지적: `v8.41` **`EXT-R10-02` (BLOCKER)** · **`EXT-R10-04` (BLOCKER)** · `EXT-R10-03`·`05`·`06`·`07`·`21` (MAJOR).
- 결과: `results/r11-full-evaluation.json`(및 R11-G 재실행 `results/r11c-full-evaluation.json`) — **FULL 39/39 통과** · `evaluationSucceeded=true` · `evaluationComplete=true` · `coverageComplete=true` · `evidenceConsistent=true` · `requiredGateCount 39` · `evaluatedGateCount 39` · `verifiedGateCount 27` · `passingGateCount 39` · `failedGates []` · 상태 분포 `VERIFIED` 27 · `BASELINE_UNCHANGED` 2(G11,G12) · `CONTRACT_TRANSITION` 7(G13,G15,G16,G20,G22,G24,G39) · `KNOWN_LIMITATION_REPRODUCED` 1(G21) · `DISCLOSED` 2(G32,G33) · `overallState EVIDENCE_CONDITIONS_MET` · **`allPass` 키 없음** · `approvalIssued=false` · `technicalReadiness=businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR`.
- **EXT-R10-02**: `REQUIRED_GATE_IDS = G01..G39` 고정 계약, `registry_check()`(39개 일치·중복 0·callable, 불완전 시 `REGISTRY_INVALID_FAIL_CLOSED`), `coverage_check()`(`missingGateIds`·`duplicateGateIds`·`unexpectedGateIds`·`evaluatedSetMatchesExpected`·`coverageComplete`). FULL에서 제외 0이 아니면 `evaluationSucceeded=false`·`evaluationComplete=false`·`coverageComplete=false`·`missingGateIds` 명시; SELF_TEST는 `subsetChecksPassed`/`fullEvaluationComplete=false`로 분리.
- **EXT-R10-04**: G28을 `validate_unit_suite()`/`validate_summary_suite()`로 교체 — 필수 정수 키 6종 `type(x) is int`·`tests>0`·`pass+fail+skipped+cancelled==tests`·fullPass `fail=0,pass=tests,skipped=0,cancelled=0,exitCode=0`·`failedCases`/`failedCheckNames` 목록 존재·길이==`fail`. 반례 A/B/C 및 GT-17~20(3 subcase) 검출.
- **EXT-R10-03**: `hardcodedTrueGateCount` → `literalPassPatternMatches` 개칭 + `literalPassPatternMeaning`으로 "정적 정규식 일치 수일 뿐 증거 판정 유효성 증명 아님" 명시. 유효성은 GT-01~32 행동 시험과 G02/G06/G07/G11/G17/G25/G27/G29/G36 원본 재구성으로 뒷받침.
- **EXT-R10-05**: G02(패치 바이트·파일 수·`delta-diff.txt`/`cum-diff.txt` 적용 트리 해시 == `candidateTree`), G06(4개 원본 TAP 직접 파싱·로그 SHA·파일 수 합 221), G07(golden63 원본 63문서·4,035필드 재구성), G11(DB54 51개 원본 TAP 개별 파싱·배치 로그 3종 대조·57014/deadlock 0), G17(F6 51케이스 재구성), G25(`IS TRUE` 10케이스 재계산), G27(변이 ID 집합·중복 0·복원 검증), G29(고정 입력 목록 집합 일치·동결 증거 rc0), G36(d10b_verify 전 18케이스·41checks) — GT-24~32 검출.
- **EXT-R10-06**: G38이 독립 표적 계약 `GT_EXPECTED_TARGETS`·판정기 `__file__` SHA·자체시험 러너 SHA·`gate-contract.json` SHA·각 subcase `tamperedCopyDigest`/`postEvaluationCopyDigest`·`copyUnchangedByEvaluate`·`realEvidenceDigestAfter`(실제 동결 루트 tree digest 1,676파일) 재검증. GT-22(3 subcase)·GT-23(5 subcase) 검출.
- **EXT-R10-07**: 소스의 절대경로 리터럴 제거, `DEFAULT_ROOT`는 `__file__` 기준 상대/환경변수 `D03_EVIDENCE_ROOT`, G26 필수 증거는 패키지 내 커밋 PNG(`results/r6b-browser/d03-r6b-admin-02-consistent-saved.png`) 한 곳, 외부 PNG는 선택 `--delivery-screenshot`, `--tmp-root`. 패키지·증거 루트를 `/workspace/tmp_r11c/relocated/`로 복사해 무수정 재실행 → 39개 게이트 상태·판정 전부 동일(`results/r11-relocated-evaluation.json`).
- **EXT-R10-21**: 최상위 단일 `allPass` 제거, `evaluationComplete`·`coverageComplete`·`evidenceConsistent`·`evaluationSucceeded`·`baselineExceptions`·`contractTransitions`·`knownLimitations`·`disclosures`·`disclosedLimitations`·`unresolvedRisks`·`technicalReadiness`·`businessSafetyStatus`·`approvalIssued` 축 분리.
- 자체시험: **GT-01~16 16/16 DETECTED**(18 subcase) + **GT-17~32 16/16 DETECTED**(28 subcase) = **32/32 DETECTED(46 subcase)** · `behaviorAssurance` 11개 불리언 전부 true · `literalPassPatternMatches=0` · `realEvidenceUnchanged=true`(동결 R10-G 루트 digest `bd5f115a2c04959c94d77bc090de855ad8007764e508bf79011753795d1f4393`, 1,676파일 전후 동일) · `externalPathIndependence=true`.

### R11-G — `d03-p2r11-g-final-integrated-20261230/` (`00-R11G-INTEGRATED-REPORT.md`, `FINAL-GATE-MATRIX.json`, `cumulative-r11-from-head.patch`, `r11-delta-from-r10g.patch`, `results/*`, `logs/*`, `scripts/*`)

- 통합: 제품 HEAD `2d06f523` 깨끗한 `git archive`(1,440파일) → R10-G 누적 102(1,497) → R11-A 10(1,501) + 운영 가드 r11b-1(저장소 밖 1파일) + R11-C 판정기·자체시험(저장소 밖 2파일). 전 단계 `git apply --check` rc 0, **텍스트 충돌 0 · 수동 병합 0 · 3단위 겹침 0**, HEAD 대비 변경 **106파일**, 추적 **1,501파일**, DDL 0. 격리 후보 commit `107cd2b3…` · tree `b4f22402…`.
- 결합 지문 4값 + 경로 정규화: raw 최초(선동결 22:29:15) `e178a135…` / raw 클린 최종(22:56:04) `80e3089d…` / 스탬프 정규화 `e178a135…`(= 최초 raw) / 경로+스탬프 정규화 `b50efce0…` · 1,799줄 · 213,881 B · `manifest-contract-check allPass true` · 동결 사본 무결(api 194/admin 104) · `fingerprint-timeline.jsonl` first 22:29:15 · final 22:56:04.
- 정적·빌드: 루트 `tsc --build`·루트/api/admin `tsc --noEmit` 전부 rc 0(0B) · api build **194파일**(최초 클린 22:28:59, 원복 뒤 22:55:54 → 22:55:56, commit `107cd2b`) · admin build **104파일**(`48f0ac02…` = R10-G admin과 동일).
- 전체 `node --test` (4분할 **225파일**): **1,635 tests · 1,549 PASS · 75 FAIL · 11 SKIP** (그룹 326·593·397·319). R10-G(1,589/1,503/75/11) 대비 **추가 46건**(R11-A 신규 4파일 ZJ 9 + OW 10 + HB 7 + 매핑 20, 전부 PASS) · **신규 실패 0건**(비전환·전환 모두) · 해소 0 · 누락 0. **`--test-force-exit` 미사용**, `check_force_exit_registry` ok=true(225=225).
- **골든63**: R10-G 대비 `changedDocs 0 · changedFields 0`.
- 지정 회귀(단위, 26파일): **ZJ 9/9 · OW 10/10 · HB 7/7 · 매핑 20/20** · ZI 10/10 · R10-B 단위 10/10 · ZH 18/18 · ZG 15/15 · ZF 18/18 · ZE 18/18 · ZC 18/18 · R5-A 30/30 · ZB/FB 22/22 · ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · parser 17/17 · dart-golden 1/1 · parse-golden 3/4(기존 불일치 88) · r5c 7/11·r6c 11/14·r7c 3/8·r8c 7/11(기존 의도적 v3 전환 16건 그대로).
- 실 PG18.7(`127.0.0.1:55467`) **DB54 51파일**(3배치 18/24/9): **372 tests · 319 PASS · 52 FAIL · 1 SKIP** · **`dart-template 72/72`** · timedOut 0 · `57014` 0 · `deadlock` 0 · 실패 이름 **52/52 R10-G와 동일**(신규 0·해소 0, **strict 52/52 · 날짜정규화 52/52**) · 배치별 서버 로그 3종 보존(22:41:01 / 22:45:09 / 22:47:20) · 타이머 unref **70줄**(setTimeout 42 · setInterval 28).
- R11-A/B 표적 최종 재확인(클린 재빌드 뒤): `r11a_verify` 9/9(19/19) post·fs · `d10b_verify` 18/18(41/41) post·fs · `rb-r11b` 14/14 post·fs · RB-01~73 / H / R6C / 롤백 / HT 재실행 PASS.
- Chromium 관리자 종단(실 admin 104 + 실 `dist/app.mjs` + 실 PG18.7): **R6-B 15/15 · 이력 25/25 · identity 20/20** · console error 0 · 대표 스크린샷 `/workspace/downloads/d03-r11g-admin-final.png`(`091d78a7…` = `results/r6b-browser/d03-r6b-admin-02-consistent-saved.png`).
- 변이(최종 단일 트리 전수): **R11-A 20/20 KILLED + R11-B 19/19 KILLED = 39/39 KILLED** · SURVIVED 0 · ANCHOR_FAIL 0 · BUILD_FAIL 0 · 전건 원복(R11-A 원복 20/20·클린 재빌드 rc 0, R11-B `ae1c6ffa…`=최종 `restoredIdentical:true`).
- **R11-C 게이트 평가 FULL**(R11-G 패키지에서 `gate_evaluator_r11.py --root <동결 R10-G> --mode FULL` 재실행, `results/r11c-full-evaluation.json`·`logs/r11c-gate-evaluation.log`): **39/39 통과** · `allPass` 키 없음 · `GT-01~32 32/32 DETECTED`(GT-01~16 16/16`d97bbf22…` + GT-17~32 16/16`2d3f9cc7…`, 46 subcase).
- **`FINAL-GATE-MATRIX.json`**: 3단위 분리 상태 — **R11-A `VERIFIED` · R11-B `VERIFIED` · R11-C `EVIDENCE_CONDITIONS_MET`** + 게이트 평가 G01~G39. 최상위 `approvalIssued=false` · `technicalReadiness`/`businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR` · `evaluationSucceeded=true` · `evidenceConsistent=true` · **단일 `allPass` 키 부재**(빌더 assert).
- 경계·정리: `/workspace/dart` HEAD `2d06f523…`·tree `95eee996…`·status `?? BLOCKED.md`, `?? reports/` 무변경 · 입력 9종 sha 일치 · 동결 16폴더 **6,816줄** `sha256sum -c` FAILED 0 · PG 종료 · **55467 FREE** · `/workspace/.tmp/d03_r11g` 삭제 완료 · 정리 전 자원 1,797,517,226 B(1.67 GiB)·89,963파일 · 운영 DB·실 텔레그램·AI 호출·GitHub push/PR·CI/배포·IAAS 접촉 0.

---

## 3. v8.41 지적(`EXT-R10`) 해소 매핑

| ID | v8.41 심각도·요지 | 이번 R11 반영 | 대표 증거 | 상태 |
|---|---|---|---|---|
| `EXT-R10-01` | MAJOR — 세력지도 대표 근거 비결정성 원인·업무 영향 미확정 | 교정 없음(공개 유지). 이번 DB54 실행은 실패 이름 52/52 동일·strict 52/52 일치 — `admin-power-map-api` test 6 은 R10-G와 동일 서명. `security-chokepoints` D-045 1회 실패 → 동일 코드·DB 재실행 6/6 PASS(공유 DB 시험 비결정, §4.7) | `db54-failure-signatures-vs-r10g.json` · `disclosures.json` | **미교정·공개(§4.7)** |
| `EXT-R10-02` | BLOCKER — 필수 게이트 제외 상태에서도 전체 성공 반환 가능 | R11-C `REQUIRED_GATE_IDS`·`registry_check`·`coverage_check` — FULL에서 제외·누락 시 `evaluationSucceeded=false`·`coverageComplete=false`·`missingGateIds` 명시, SELF_TEST 분리 | `gate_evaluator_r11.py` · `r11c-full-evaluation.json` · `behaviorAssurance.fullModeExclusionRejected` | **해소(PASS)** |
| `EXT-R10-03` | MAJOR — `hardcodedTrueGateCount=0` 검증 의미 과대 해석 | `literalPassPatternMatches` 개칭 + 의미 명시(정적 정규식 일치 수 한정 — 증거 판정 유효성 증명 아님). 유효성은 GT-01~32 행동 시험·원본 재구성으로 평가 | `gt-01-16/17-32-selftest.json` · `r11c-full-evaluation.json` | **해소(PASS)** |
| `EXT-R10-04` | BLOCKER — G28 0/0·누락 필드·타입/합 불변식 차단 | R11-C G28 `validate_unit_suite`/`validate_summary_suite` — 정수 타입 6키·`tests>0`·합 불변식·`failedCases` 목록 존재·길이==`fail` | GT-17~20 · `gt-17-32-selftest.json` · `gate_evaluator_r11.py` | **해소(PASS)** |
| `EXT-R10-05` | MAJOR — 게이트별 원본 증거 대응 검증 불균형 | G02·G06·G07·G11·G17·G25·G27·G29·G36 원본 재구성·파싱 강화 (출처 로그 SHA·적용 트리 해시·개별 TAP·케이스 재계산·고정 목록 집합) | GT-24~32 · `r11c-full-evaluation.json` | **해소(PASS)** |
| `EXT-R10-06` | MAJOR — 자체시험 판정기 지문 결박·사후 지문 공백 | G38 — 독립 표적 계약 `GT_EXPECTED_TARGETS`·판정기 `__file__` SHA·러너 SHA·계약 SHA·subcase 변조/사후 지문·실증거 tree digest(1,676파일) 재검증 | GT-22(3)·GT-23(5) · `gt-17-32-selftest.json` | **해소(PASS)** |
| `EXT-R10-07` | MAJOR — G26·자체시험 외부 절대경로 의존 | 절대경로 리터럴 제거 · `DEFAULT_ROOT` 상대/환경변수 · G26 패키지 PNG 고정 · `--delivery-screenshot` 선택 · `--tmp-root` · relocated 재실행 39/39 동일 | `r11-relocated-evaluation.json` · GT-21 · `externalPathIndependence=true` | **해소(PASS)** |
| `EXT-R10-08` | MAJOR — 포함배제 종류 번호 키 vs 전체 증권 신원 | R11-A `resolveCompositeUnionTotal` — `Map<number,{identity,value}>`, 같은 번호 다른 신원·수량은 `null` 보류 | ZJ-01~06 · `MUT-R11A-01·02` KILLED | **해소(PASS)** |
| `EXT-R10-09` | MAJOR — 확정 합집합과 부분 TOTAL 역할 하류 재집계 위험 | R11-A `breakdown`(contributions·compositeUnion·`roleReaggregationSafe=false`) + `reaggregateShareEvidenceByRole()` 재합산 거부 | R11-09A~C · `MUT-R11A-03~06` KILLED | **해소(PASS)** |
| `EXT-R10-10` | MAJOR — 동일 공동 소유 단위 명시적 0원 vs 양수 충돌 누락 | R11-A `explicitAmounts`/`positiveAmounts` 분리 — 0원 vs 양수 CONFLICT·`EXPLICIT_ZERO_VS_POSITIVE_CONFLICT`, null/HELD 구분 | OW-01~06 · HTTP OW-H01~H05 · `MUT-R11A-07~10` KILLED | **해소(PASS)** |
| `EXT-R10-11` | MAJOR — 충돌 금액 존재 시 최소 가능 합계 의미 미확정 | R11-A `conservativeLowerBound` vs `possibleTotalMin` 분리(≤1024 `EXACT`/초과 `CONSERVATIVE_ONLY`) + `totalInvestmentAmountKind` 표지 | R11-11A~D · HTTP R11-11H · `MUT-R11A-11·12` KILLED | **해소(PASS)** |
| `EXT-R10-12` | MAJOR — 공시 신원 결박과 개별 정정 이력 행 신원 범위 차이 | R11-A `originCorrectionId`(v3 씰 대상)·`eventRowBinding`·`ORIGIN_ROW_ID_MISMATCH` 409 · 라우트 재씰 2훅(§4.2) | HB-01~06·HB-S1 · HTTP HB-R1~R3 · `MUT-R11A-13~20` KILLED | **해소(PASS) — 기존 v3 `DISCLOSURE_SCOPE_ONLY` 공개** |
| `EXT-R10-13` | BLOCKER — v2 전환으로 기존 업무 검증 능력 가려짐 위험 | R11-A 3분류 `FROZEN-V2`(16건 동결 유지) / `LEGACY-V2`(4건) / `SEMANTIC-V3`(16건) + 1:1 대응표 · 분기 도달 단언 | `v2-v3-permission-mapping-16.json` · 매핑 20/20 · `MUT-R11A-13~20` KILLED | **해소(PASS)** |
| `EXT-R10-14` | BLOCKER — 실제 변경 테이블(public)과 `current_schema()` 기반 신원 조회 불일치 | R11-B `TARGET` 상수 단일 기준 — OID/열/락 키/schemaFingerprint/백업 전부 대상 파생, `current_schema()`는 관측 진단만 · `TARGET_TABLE_ABSENT` rc 4 | RB-74~79 · `pg_locks` 관측 · `MUT-R11B-01~04·18` KILLED | **해소(PASS)** |
| `EXT-R10-15` | MAJOR — check 모드 환경 신원 미입증과 구버전 기동 상태 | R11-B check 관찰 vs 환경 동일성 분리 — `deploymentTargetIdentityMatch="UNVERIFIED"`·`legacyCompatibilityVerified=false`·`legacyCodeStartAllowed=false`(항상)·`identityStatus.verdict="UNVERIFIED"` | RB-80·81 · `MUT-R11B-05~07` KILLED | **해소(PASS)** |
| `EXT-R10-16` | MAJOR — 요청 스냅샷 설정과 서버 관측 확인값 분리 | R11-B `snapshotRequested` vs `serverIsolation`/`serverReadOnly`·`snapshotServerSettingsVerified`·`snapshotConsistencyConfirmed` · 미확정 `SNAPSHOT_NOT_CONFIRMED` rc 5 | RB-82·83 · `MUT-R11B-08~11` KILLED | **해소(PASS)** |
| `EXT-R10-17` | MAJOR — 완료 기록 내구성 과대 표현 | R11-B `writeCommitRecordDurable` — `O_EXCL`·파일+디렉터리 fsync·재읽기 대조·실패 시 생성 파일만 제거·`commitRecordVerification` | RB-84·85 · `MUT-R11B-12~15` KILLED | **해소(PASS)** |
| `EXT-R10-18` | MAJOR — 운영 증거 미완료 시 rc 0·기동 가능 상태 해석 | R11-B `databaseOperationSucceeded`·`dataCompatibleWithLegacyCode`·`operationalEvidenceComplete`·`operationalCutoverReady`(항상 false)·`legacyCodeStartAllowed` 분리 + 증거 미완성 COMMITTED **rc 6** | RB-86·87 · RB-72 rc 6 계약 · `MUT-R11B-16·17·19` KILLED | **해소(PASS) — `operationalCutoverReady:false` 공개(§4.5)** |
| `EXT-R10-19` | MAJOR — 기존 변이 122건·영향도 127건 미갱신 | 이번에도 미재실행·미갱신 — 신규 39건(R11-A 20 + R11-B 19)만 전수 KILLED | `disclosures.json` · `00-R11G-INTEGRATED-REPORT.md` §10 | **미교정·공개(§4.3)** |
| `EXT-R10-20` | MAJOR — 전역 장시간 타이머 unref 업무 영향 미확정 | 하네스 변경 없음(호출 위치 허용목록·경고 미구현 공개). DB54 unref 70줄 실측(setTimeout 42·setInterval 28) | `logs/db54-timer-unref.jsonl` · `db54-server-log-scan.json` | **미교정·공개(§4.4)** |
| `EXT-R10-21` | MAJOR — 증거 평가 성공과 업무 안전성 충족의 상위 상태 혼합 | R11-C 최상위에서 단일 `allPass` 제거, 축 분리(`evaluationSucceeded`/`evidenceConsistent`/`verifiedGateCount`/`baselineExceptions`/`contractTransitions`/`knownLimitations`/`disclosures`/`unresolvedRisks`/`technicalReadiness`/`businessSafetyStatus`/`approvalIssued`) · R11-G `FINAL-GATE-MATRIX` 3단위 상태 분리 | `r11c-full-evaluation.json` · `FINAL-GATE-MATRIX.json` · `behaviorAssurance.noSingleAllPass` | **해소(PASS)** |
| `EXT-R10-M01` | MINOR — DB54 배치2 중복 실행 이벤트·최초 시도 증거 계보 | 이번 R11 범위 밖 — 교정·추가 기록 없음(공개 유지) | `00-R11G-INTEGRATED-REPORT.md` §4 | **미반영·공개** |
| `EXT-R10-M02` | MINOR — 체크섬 경로 `./` 접두어와 외부 검증기 호환성 | R11-A·R11-B `SHA256SUMS.txt` 는 `./<path>` 접두어 형식, R11-C·R11-G 는 무접두어 형식 — 전 폴더 `sha256sum -c` OK. 형식 통일은 미이행(공개) | 각 폴더 `SHA256SUMS.txt` | **부분(형식 유지)·공개** |
| `EXT-R10-M03` | MINOR — 변이 러너 재구성·앵커 조정 전후 의미 동등성 기록 | 이번 R11 범위 밖 — 별도 동등성 기록 없음(공개 유지) | — | **미반영·공개** |
| `EXT-R10-M04` | MINOR — 실행별 불변 run-id·재시도 결과 보존 미완료 | 이번 R11 범위 밖 — 실행별 파일명 구조 미도입(공개 유지) | `designated-regressions*.json` | **미반영·공개** |
| `EXT-R10-M05` | MINOR — 백업 삭제 실패 예외 주입 시험 미수행 승계 | 이번 R11 범위 밖 — unlink 실패 예외 주입 시험 없음(공개 유지) | — | **미반영·공개** |

---

## 4. 투명 공개 — 선동결 · 전환 · 미교정 · 미포함 · 필수 안내

감사가 과대평가되지 않도록, **하지 않은 것과 제한된 것을 먼저** 적습니다.

### 4.1 EXT-R8-15 선동결 지문(`first` 22:29:15 vs `final` 22:56:04) 분리 및 동결 사본 보존

- 최초 클린 빌드(`22:29:01` api / `22:29:11` admin, `version=20261230-2228 commit=107cd2b buildTime=2026-12-30T22:28:59+09:00`) 직후 **22:29:15** 첫 명령으로 `first` 매니페스트 4종(소스 1,501 · api dist 194 · admin dist 104 = 1,799줄, 결합 `e178a135…`)을 채취하고 **22:29:24** api/admin dist를 **읽기전용 사본** `dist-first-frozen/`으로 동결했습니다(`results/fingerprint-timeline.jsonl` first 22:29:15).
- **변이 이전의 모든 시험**(전체 `node --test` 22:29:31 시작, 골든63, 지정 회귀, DB54 배치 3종, Chromium R6-B·이력·identity 3종, PG/HTTP 회귀, 최종 sanity)은 이 `first` 산출물이 있는 트리에서 실행했습니다. 변이 39건은 그 뒤(22:54:25~22:55:50)에만 실행됐고 동결 사본은 손대지 않았습니다.
- 변이 원복 후 클린 재빌드 2회(22:55:55 → 22:55:57, `version=20261230-2255`, `commit=107cd2b`) → `final` 매니페스트(22:56:04, `80e3089d…`).
- **동결 무결성 재확인(22:56:37)**: `dist-first-frozen` api 194/admin 104 파일을 first 매니페스트와 재대조 → `unchangedFromFirstManifest: true`, 불일치 0 (`results/first-frozen-integrity.json`).
- first↔final raw 차이는 api dist 3파일(`app.mjs`·`index.mjs`·`routes/health.mjs`)의 빌드 스탬프 2토큰뿐(스탬프 정규화 194/194 일치 = first raw). 3계층 지문은 api dist 58파일의 빌드 루트 절대경로(`/workspace/.tmp/d03_r11g/dart`)를 `<BUILD_ROOT>`로 치환(경로+스탬프 정규화 `b50efce0…`); 가격·금액·권한·분기·fixture·단언은 치환하지 않았습니다(`notNormalized`). 다른 루트로의 전체 교차 재빌드는 하지 않았습니다.

### 4.2 `reports.ts` 훅 2곳 — R11-A 소유 범위 이탈 1건 (투명 고지)

- R11-A 브리프의 소유 파일 목록에는 `routes/admin/{shared,power-map}.ts`만 적혀 있었으나, **EXT-R10-12(개별 정정 이력 행 id 결박)**를 실제 관리자 정정 라우트(주 경로인 `reports` 포함)에 적용하기 위해 `routes/admin/reports.ts`의 **INSERT 2곳(EDIT·RESTORE)** 에 `returning(id)` 후 같은 트랜잭션에서 `originCorrectionId=새 행 id`로 재씰하는 UPDATE 2훅을 추가했습니다.
- 이 수정이 없으면 실제 보고서 정정 쓰기가 `DISCLOSURE_SCOPE_ONLY`(공시 출처만)로 남아 행 간 교환 차단이 운영 경로에서 작동하지 않습니다. 패치(`r11a-from-r10g.patch`)·시험(HTTP HB-R1·HB-R2)·고지(00-R11A-REPORT.md §1·§4, `results/disclosures.json`)에 포함되어 있으며, 되돌리려면 `reports.ts` 훅과 HTTP HB-R1·R2 기대만 제외하면 됩니다. R11-B/R11-C와 파일 겹침은 0입니다.
- 형제 한계: `originCorrectionId`가 없는 **기존 v3 봉투**는 소급 결박 불가 — `DISCLOSURE_SCOPE_ONLY`로 명시하고 개별 행 결박을 주장하지 않습니다(신규 라우트 쓰기만 `EXACT_ROW_ID_BOUND`).

### 4.3 EXT-R7-16 / EXT-R7-19 — 기존 변이 122건·영향도 127건 미실행·미갱신

- 이번 R11-G에서 재실행한 변이는 **신규 39건(R11-A 20 + R11-B 19) 전부**뿐입니다. 기존 변이 재실행 필요 **122건**과 기존 **127건** 영향도 매트릭스는 미갱신입니다(`results/disclosures.json`: `existingMutationsRequiredRerun 122`, `existingMutationsRerun 0`, `impactMatrixUpdated false`). 신규 변이 39/39 KILLED는 전체 기존 안전성 검증을 대체하지 않습니다.

### 4.4 EXT-R7-17 / EXT-R7-20 — 전역 타이머 unref 70줄 · 배치별 서버 로그 3종

- DB54 배치별 PostgreSQL 서버 로그 3종 보존(`postgres-server-batch-20261230-224101.log`·`224509.log`·`224720.log`, TAP 51개 전수에서 `57014` 0·`deadlock` 0·`timedOut` 0).
- 전역 타이머 unref 하네스(60초 이상 모든 `setTimeout`/`setInterval`)는 R7-G~R10-G와 동일하며 **호출 위치 허용목록·예상 외 호출 경고는 미구현**입니다(공개 유지). `logs/db54-timer-unref.jsonl` **70줄**(setTimeout 42 · setInterval 28, 지연 90000/600000 등). `--test-force-exit` 미사용, 제품 소스 무수정.

### 4.5 R11-B `r11b-1` 별도 운영 도구 — `operationalCutoverReady: false` · rc 6 계약

- `scripts/rollback_guard.mjs`는 제품 저장소(`rhk103/dart`) 추적 파일이 **아닌 저장소 밖 운영 도구**입니다. 따라서 `r11-delta-from-r10g.patch`(10파일)·`cumulative-r11-from-head.patch`(106파일)에 포함되지 않으며, 산출물 `d03-p2r11-b-guard-public-durability-20261230/scripts/rollback_guard.mjs`(`r11b-1`, `ae1c6ffa…`, 109,855 B·1,884줄)와 입력 `r11b-from-r10c.patch`(기준 `r10c-1` `5909bd07…`에 적용)로 대표합니다.
- **`operationalCutoverReady`는 항상 false** 입니다(RB-74 정상 경로 포함). 가드는 관찰 조건 충족 여부(`operationalCutoverPrerequisitesMet`)만 보고하며, 운영 전환 완료·구버전 기동 최종 결정은 별도 통제·승인 절차의 몫입니다.
- **rc 6 계약**: `COMMITTED`(DB 변경 존재·외부 재확인 성공)이되 운영 증거(완료 기록) 미완성 → **rc 0이 아니라 rc 6** (`COMMITTED_OPERATIONAL_EVIDENCE_INCOMPLETE`, `legacyCodeStartAllowed=false`). 상위 절차는 rc 0만 성공으로 소비해야 합니다. `r10c_rb_verify.mjs` 사본의 RB-72 기대값을 rc 0→rc 6으로 갱신했고 기존 패키지 원본·기준선은 무수정입니다.
- **check 모드 종료코드는 기존 0/2 유지**(단순 조회: 0 관찰 여유, 2 봉투 잔존). `legacyCodeStartAllowed`는 항상 false이므로 rc 0만으로 기동을 허가하지 않습니다. `restore-backup`은 `operationalEvidenceComplete = recheckOk`(외부 재확인·재검증)로 정의하고 종료코드 0/5 계약 유지. `r10c-1`이 search_path 오염 상태에서 만든 잘못된 백업(`target.schema="audit_fixture"`)은 이제 신원 대조 `MISMATCH`로 차단됩니다(의도).

### 4.6 R11-B 가드 회귀 기준 트리 — R9-G 통합 참조 트리(`dart-r9`)

- R11-B의 가드 회귀(RB-74~87·RB-01~73·HT-01~22·H·R6C·롤백 호환)는 R11-B 라운드와 동일하게 **R9-G 통합 참조 트리(`dart-r9`, 스냅샷 모듈 v2 봉투 계약)** 에서 실행했습니다. R10-G/R11-G 통합 트리(v3 봉투 전환 포함)를 기준으로 하면 H-13·R6C-01~03 등 v2 형식 시험이 신규 실패하는데, 이는 가드 단독 라운드(제품 무관 운영 도구 검증) 범위 밖이라 분리했습니다.
- 제품 쪽 전체 `node --test`(225파일 1,635건)는 R10-G와 동일한 기존 실패 75건(의도적 v3 전환 16건 포함)을 유지하며 신규 실패는 0건입니다. v2 고정 단언 16건은 `FROZEN-V2`로 그대로 남겨 두고, 그 업무 의미는 R11-A `SEMANTIC-V3` 16건 + 대응표가 검증합니다.

### 4.7 EXT-R10-01 비결정 test 6 및 `D-045` 1회→6/6 재실행

- **EXT-R10-01 미교정·공개 유지**: 이전 라운드에서 서명 변동이 확인된 `admin-power-map-api.test.mjs` test 6(`세력지도 대량 응답은 근거 전문을 생략하고 선택 시 전체 근거를 복원한다`)은 이번 DB54 실행에서 **R10-G와 동일한 서명**으로 실패했고, 실패 이름 multiset 52/52·strict 52/52·날짜정규화 52/52가 R10-G와 일치합니다. 원인 규명·업무 영향 확정은 이번 라운드에서도 하지 않았습니다.
- 참고: 1차 DB54 실행에서 `security-chokepoints` **D-045가 1회 실패**했으나, 동일 코드·동일 DB에서 **재실행 6/6 PASS**로 공유 DB 시험의 비결정 실패임을 확인했고 최종 state는 재실행 결과입니다(`results/disclosures.json`).

### 4.8 Chromium identity 하네스 금액 조정(제품 무수정)

- Chromium identity 시나리오 ③(`r5g_admin_identity_browser.mjs`)의 `R3_COPY`·`d3ok` 금액을 3,000,000,000/100% → **1,000,000,000/50%** (조달금액 2,000,000,000 이내)로 조정했습니다. 원래 값은 조달 초과로 `FINANCIAL_CONSISTENCY_CONFLICT` 400이 나오며, R10-G 코드(r10g)와 R11-A 코드(r11a)의 순수 함수가 **동일하게 CONFLICT**를 반환함을 대조 확인했으므로 제품 회귀가 아닙니다. 조정 diff: `logs/harness-identity-amounts-diff.patch`. identity 20/20·R6-B 15/15·이력 25/25, console error 0.
- 그 밖의 하네스 조정(제품 무수정): `r8c_rb_verify.mjs` RB-25의 별도 격리 DB 클러스터 경로/포트를 이번 라운드 값(`/workspace/.tmp/d03_r11b/run:55466`, `r11b_test`)으로 사본에서 치환 · RB-75 `pg_locks` 관측은 `ROLLBACK_GUARD_TEST_HOLD_MS=1400` 보유 창 안 40ms 폴링.

### 4.9 R11-C 동결 `R10-G` 기준선 — 39게이트 계약·고정 입력 목록은 R10-G 동결 시점 기준

- R11-C 판정기(`gate_evaluator_r11.py`)의 39게이트 계약(G01~G39)은 **동결 R10-G 증거 루트**(`d03-p2r10-g-final-integrated-20261230`, 1,676파일, tree digest `bd5f115a2c04959c94d77bc090de855ad8007764e508bf79011753795d1f4393`)를 대상으로 합니다. `GT-01~16`·`GT-17~32` 자체시험 산출물은 R11-C 패키지 원본을 SHA 결박(G38)으로 검증하고, R11-G 패키지에서 FULL 재실행(39/39·32/32 검출)으로 재확인했습니다.
- 판정기의 고정 입력 목록(`PINNED_INPUT_PATCHES` 7키, `PINNED_FROZEN_EVIDENCE` 12키)은 R10-G 동결 시점 기준입니다. G38은 `__file__` 기준 상대 위치(`<패키지>/results/gt-01-16-selftest.json`·`gt-17-32-selftest.json`)에서 자체시험 산출물을 읽으므로 R11 패키지와 함께 있어야 하며, 동결 R10-G 루트 단독 실행에서는 G38이 `EVIDENCE_INCOMPLETE`가 됩니다(설계상 의도). 외부 전달용 대표 PNG는 `--delivery-screenshot` 인자가 있을 때만 검증합니다(선택, G26 필수 아님).
- 초기 탐색 중 동결 원본 `scripts/`에 파이썬 `__pycache__`가 잠깐 생성됐으나 즉시 삭제하고 `sha256sum -c SHA256SUMS.txt` rc=0·tree digest 일치로 원본 무수정을 재확인했으며, 이후 자체시험은 `-B`/`sys.dont_write_bytecode=True`로 원본을 쓰지 않습니다.
- `GT-22`/`GT-23`은 임시 패키지 사본의 자체시험 번들에서 1개 필드를 변조해 FULL 서브프로세스의 G38 FAIL을 실측했습니다. 시드용 번들은 같은 실행에서 이미 검출된 나머지 케이스와 GT-22/23 자리표시자로 만들었고, 최종 산출물에는 실제 GT-22/23 실행 결과가 기록되어 G38이 재검증했습니다.

### 4.10 그 밖의 한계·승계·변경 공개

- **단일 `allPass` 없음**: `FINAL-GATE-MATRIX.json`은 3단위 상태(`R11-A VERIFIED`·`R11-B VERIFIED`·`R11-C EVIDENCE_CONDITIONS_MET`)와 평가 축(`evaluationSucceeded`·`evidenceConsistent`)을 분리하고 `technicalReadiness`·`businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR`, `approvalIssued=false`입니다.
- **R11-A 한계(00-R11A-REPORT.md §4)**: 기존 v3 봉투(`originCorrectionId` 없음) 소급 결박 불가(`DISCLOSURE_SCOPE_ONLY`) · 라우트 쓰기는 INSERT `returning(id)` 후 같은 트랜잭션 UPDATE 재씰(2문, DDL 0, 실패 시 롤백) · `possibleTotalMin`은 충돌 단위 조합 ≤1024 전수 비교, 초과 시 `CONSERVATIVE_ONLY`(합집합 전체 최적화·단위 간 상호 배제 해석 미다룸) · 동결 16건은 삭제·기대 교체 없이 유지 · 응답 계약 추가 필드는 전부 additive · OW 시험은 `shared.ts` 순수 함수를 esbuild 단일 번들로 직접 호출(동작은 실 HTTP+PG OW-H01~05로도 실측).
- **R11-B 한계(00-R11B-REPORT.md §7)**: `operationalCutoverReady` 항상 false · check rc 0/2 유지 · restore-backup 완료 기록 파일 없음(`operationalEvidenceComplete = recheckOk`) · `schemaFingerprint` 형식 `{table, columns}` 유지·오염 백업은 `MISMATCH` 차단 · advisory lock 키는 정상 환경에서 기존과 동일 문자열(`db:public`), 오염 시에만 public 기준 교정 · 서버 관측 설정 조회 실패는 실 PG에서 tx abort→`UNREACHABLE`, 어댑터 수준 오류는 시험 전용 mock pg로 확인(RB-83).
- **R11-G 자원·정리**: 정리 전 1,797,517,226 B(1.67 GiB)·89,963파일(1회 실측, 연속 표본 아님) · 실행마다 `pg_ctl -m fast stop` rc 0 · 55467 FREE · 임시 루트 삭제 완료(`results/cleanup.json`).
- **운영 반영 없음**: 제품 저장소·GitHub·CI·배포·운영 DB·실 텔레그램·AI 호출 무접촉. `IAAS` 무접촉. 모든 Node/HTTP 시험은 비루프백 egress guard 차단(차단 외 연결 0), Chromium 비루프백 abort.

---

## 5. 감사 요청 사항 (v8.42)

아래 관점에서 독립 검토 의견을 부탁드립니다. (권고·지적·질문 전부 환영)

1. **무결성**: §1의 해시가 실제 파일과 일치하는지, `SHA256SUMS.txt` 비순환 검증(64/83/7/1,414 + 감사 팩 2/2)이 통과하는지, 최종 단일 지문 raw 최초 `e178a135…`·raw 클린 최종 `80e3089d…`·스탬프 정규화 `e178a135…`·경로+스탬프 `b50efce0…`를 매니페스트에서 재계산해 일치하는지, 1,799줄 매니페스트 계약(`manifest-contract-check.json`)이 재현되는지, `first-frozen-integrity.json`의 동결 사본 주장이 타당한지.
2. **게이트 주장 대비 증거**: `FINAL-GATE-MATRIX.json`의 G01~G39 각 수치(106파일·추적 1,501·api dist 194·admin dist 104·전체 225파일 1,635건 1,549P/75F/11S·신규 실패 0·추가 46·골든63 0/0·DB54 319P/52F/1S·dart-template 72/72·strict 52/52·unref 70줄·ZJ 9/9·OW 10/10·HB 7/7·매핑 20/20·r11a_verify 9/9(19/19)·d10b_verify 18/18(41/41)·RB-74~87 14/14·RB-01~73 74/74·IS TRUE CHECK 10/10·변이 39/39 KILLED·GT-01~32 32/32 DETECTED·`allPass` 키 부재)가 같은 폴더 `results/`·`logs/` 증거 파일과 대응하는지, 과장·누락이 없는지.
3. **v8.41 BLOCKER 4건(`EXT-R10-02`·`04`·`13`·`14`)의 교정이 실제로 닫혔는지**: 필수 게이트 제외 fail-closed·커버리지 검사, G28 정수 타입·합 불변식·`failedCases` 목록, v2 16건의 3분류 대응표와 `SEMANTIC-V3` 분기 도달, 가드 `TARGET=public` 단일 기준과 `current_schema()` 관측 분리·`pg_locks` 실측.
4. **R11-A·R11-B·R11-C 각 트랙의 교정이 v8.41 지적(`EXT-R10-03~12`·`15~18`·`21`)을 실제로 닫는지.** 특히 포함배제 신원 Map·역할 재집계 차단·0원 충돌·`possibleTotalMin` 분리·행 id 결박(`reports.ts` 2훅 포함), 가드 check 분리·스냅샷 관측·완료 기록 fsync·rc 6 계약·`operationalCutoverReady:false`, 판정기 원본 재구성(G02/G06/G07/G11/G17/G25/G27/G29/G36)·G38 자체시험 지문 결박·외부 경로 제거·상위 상태 축 분리가 타당한지, §4의 투명 고지(§4.1~4.10)가 정직하고 타당한지, 누락된 잔여 결함·위험이 있는지.
5. **미교정·미반영 공개 항목(`EXT-R10-01`·`19`·`20`·M01~M05, §4.3·§4.4·§4.6·§4.7·§4.10)** 의 분류와 잔여 위험 평가, 후속 우선순위 제안.
6. **통합 패치(106파일)의 적용 결과·최종 지문이 재현 가능한지**, 운영 반영 전 추가로 필요한 검증이 무엇인지.

**보고서 형식 (요청)**: 기존처럼 **상세한 기술 감사 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성**해 주시고, **맨 마지막에 기계 검증용 요약 JSON 블록 하나(`approval_issued: false`)를 붙여** 주세요.

예시(마지막 블록):

```json
{
  "case_id": "D03-P2R11-FINAL-AUDIT-001",
  "audit_round": "v8.42",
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
- **이 감사 팩** (`d03-p2r11-audit-pack-20261230/`):
  - `00-CASE-MANIFEST.json`
  - `01-AUDIT-REQUEST.md` (이 문서)
  - `SHA256SUMS.txt` (위 2파일 비순환 체크섬)
- **증거 4폴더**: `d03-p2r11-a-product-financial-20261230/` · `d03-p2r11-b-guard-public-durability-20261230/` · `d03-p2r11-c-gate-assurance-20261230/` · `d03-p2r11-g-final-integrated-20261230/`
- 커밋 고정 예: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/d03-p2r11-audit-pack-20261230/00-CASE-MANIFEST.json`
- `d03-p2r11-audit-pack-20261230/00-CASE-MANIFEST.json`의 `folders[].entry_files[].raw`에는 모든 핵심 진입 파일의 커밋 고정 raw 링크(`<COMMIT_SHA>` 자리표시자)가 들어 있습니다. `tree` 링크가 아니라 raw 링크를 사용해 주세요.

`<COMMIT_SHA>`에는 `hk` 전달 메시지의 40-hex 커밋 SHA를 사용해 주세요(증거 4폴더 + 감사 팩이 모두 같은 커밋). 커밋은 자기 자신의 SHA를 담을 수 없으므로 이 문서와 매니페스트에는 자리표시자만 있습니다.

---

## 8. 체크섬

- `SHA256SUMS.txt`는 `00-CASE-MANIFEST.json`과 `01-AUDIT-REQUEST.md` 2파일을 나열하며 자기 자신은 제외합니다.
- 검증: `cd d03-p2r11-audit-pack-20261230 && sha256sum -c SHA256SUMS.txt` → **2/2 OK**
- 각 증거 폴더도 같은 방식으로 검증합니다 (`cd <folder> && sha256sum -c SHA256SUMS.txt`; **64 / 83 / 7 / 1,414** 항목).
- 감사 팩 3파일: `00-CASE-MANIFEST.json` · `01-AUDIT-REQUEST.md` · `SHA256SUMS.txt`.
