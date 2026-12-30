# D-03 P2-R10 최종 감사 요청서 — 외부 독립 기술감사 v8.41

- **case_id**: `D03-P2R10-FINAL-AUDIT-001`
- **선행 케이스**: `parent_case: D03-P2R9-FINAL-AUDIT-001` · `parent_d03_commit: 5435a261dbe659b6b36906f6099cc83ec2727525` (v8.40 감사 대상 패키지)
- **이 커밋의 git 부모**: `1ab1a83d3ce99cc60be1da25980cbe36a8fd94a1` — `rhk103/DART-` 현 `main` HEAD(IAAS BRIDGE-01-R6 Pilot-016 게시 커밋). 두 D-03 게시 커밋(5435a261…→이 커밋) 사이의 이 커밋은 이 패키지와 무관한 IAAS 전용 폴더(`iaas-bridge-01-r6-pilot-016/`, 38파일) 추가분이며, 이번 단일 커밋의 **2,058파일은 전부 `d03-p2r10-*` 경로**입니다(IAAS 항목 0).
- **작성**: 2026-12-30 (Asia/Seoul) — `generated_at_utc`·`generated_at_kst` 실측 시각은 `00-CASE-MANIFEST.json`에 있습니다(실제 시스템 시계 자동 기록).
- **상태**: **`approval_issued: false`** — 이 문서는 외부 독립 기술감사 `v8.41`에 대한 **감사 의견 요청서**이며, 어떤 승인서·합격 판정도 아닙니다.
- **격리**: `d03_only: true` · `iaas_mixed: false` — 이 감사 팩과 증거 4폴더는 **`D-03` 전용**이며 `IAAS` 자료·코드·폴더와 완전히 분리돼 있습니다(같은 커밋에 IAAS 항목 0).
- **저장소**: `rhk103/DART-` (공개) · **이 감사 팩 경로**: `d03-p2r10-audit-pack-20261230/`
- **단일 커밋**: 이 감사 팩 3파일과 증거 4폴더(합 **2,055파일**)가 **같은 단일 커밋**에 추가됩니다(총 **2,058파일**). 커밋 40-hex SHA는 `hk` 전달 메시지에 있으며, 아래 모든 경로(`<COMMIT_SHA>` 치환)에 사용합니다.

---

## 0. 자기완결 안내 — 이 요청서만으로 감사를 시작하는 방법

1. **커밋 고정 raw URL 템플릿**: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/{path}`
   - 예: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/d03-p2r10-audit-pack-20261230/00-CASE-MANIFEST.json`
   - `main` 최신은 쓰지 말고 반드시 hk 전달 메시지의 `<COMMIT_SHA>`로 고정해 주세요.
2. **기계 판독 매니페스트**: `d03-p2r10-audit-pack-20261230/00-CASE-MANIFEST.json` — 4폴더 핵심 진입 파일의 경로·바이트·SHA-256·raw 경로, 폴더별 파일 수·총 바이트, 최종 단일 지문(4값), 기준선·격리 후보 식별자, v8.40 지적 해소 매핑, 승인 상태, 투명 고지, 생성 시각(UTC·KST).
3. **무결성 확인**: 각 폴더의 `SHA256SUMS.txt`(자기 자신 제외 비순환)로 폴더 전 파일을 검증합니다.
   - `cd <folder> && sha256sum -c SHA256SUMS.txt` (항목 수 **64 / 240 / 72 / 1,675**)
4. **감사 팩 자체 체크섬**: `d03-p2r10-audit-pack-20261230/SHA256SUMS.txt` — `00-CASE-MANIFEST.json`·`01-AUDIT-REQUEST.md` 2파일 수록, `SHA256SUMS.txt` 자신은 제외(비순환), `sha256sum -c` **2/2 OK**.

---

## 1. 최종 단일 지문과 기준선

| 항목 | 값 |
|---|---|
| **최종 단일 지문 (raw, 최초 선동결 빌드)** | **`a6f132899ff183b0c4f6ab0b3cbfc836e7d71c6b3647a3476d08bad2b824d342`** |
| **최종 단일 지문 (raw, 클린 최종 재빌드)** | **`0e43cc423cdc289d99eb90b8b868067741f2583f932e8009581fa65652203956`** |
| **최종 단일 지문 (스탬프 정규화)** | **`a6f132899ff183b0c4f6ab0b3cbfc836e7d71c6b3647a3476d08bad2b824d342`** — = 최초 raw와 일치(194/194) |
| **최종 단일 지문 (경로+스탬프 정규화)** | **`323e3d0b949b60a08ed78fa2fd9ee4483f5fd8fee03c193675e542f9ec1ebc74`** |
| 지문 정의 | `results/final-single-fingerprint-{first,final,normalized,pathstamp-normalized}.manifest.sha256` 파일의 SHA-256. 각 매니페스트는 소스 트리 추적파일 1,497 + api dist 194 + admin dist 104 = **1,795줄**(213,375 B)의 정렬된 `sha256  path` 목록 |
| raw ↔ 스탬프 정규화 차이 | raw 최초 `a6f13289…` ↔ raw 클린 최종 `0e43cc42…`의 차이는 **api dist 3파일**(`app.mjs`·`index.mjs`·`routes/health.mjs`)의 빌드 스탬프 2토큰(`version=YYYYMMDD-HHMM`, `buildTime=ISO8601+09:00`)뿐 → 스탬프 정규화 후 **194/194 일치**, 결합 정규화 = 최초 raw. 최초 빌드 스탬프 `version=20261230-1912 commit=6214bcf buildTime=2026-12-30T19:12:11+09:00` · 클린 최종 `version=20261230-1948 commit=6214bcf buildTime=2026-12-30T19:48:37+09:00` |
| **first/final 정의 · EXT-R8-15 이행** | 최초 클린 빌드(19:12:13 api / 19:12:24 admin) 직후 **19:12:29** 첫 명령으로 `first` 매니페스트 4종을 **선동결**하고 api/admin dist를 **읽기전용 사본** `dist-first-frozen/`(`chmod -R a-w`)으로 동결했습니다(19:12:36). 전체 `node --test`(19:12:50 시작)·골든63·DB54·지정/최종 회귀·F1·Chromium 3종은 **전부 이 first 산출물**에서 실행했고, 변이 44건은 그 뒤에만 실행했습니다. 원복 뒤 클린 재빌드 2회(19:48:35 → 19:48:37) → `final` 매니페스트(19:48:46). 동결 사본 무결성 재확인(19:48:59): api 194/admin 104 `unchangedFromFirstManifest: true`, 불일치 0 (`results/first-frozen-integrity.json`). |
| 3계층(경로+스탬프 정규화) | api dist 일부 파일의 빌드 루트 절대경로 토큰(`/workspace/.tmp/d03_r10g/dart`)을 `<BUILD_ROOT>`로 치환 + 스탬프 2토큰 정규화(admin dist 경로 의존 0). `manifest-contract-check.json` **allPass true · errors []** |
| 소스 트리 지문 (1,497파일) | **`0dc6c455938d68519f858dfd9115789f97b0fb6fa0ce9307628be6c9484e5e0a`** (`results/source-files-final.sha256`, 181,293 B, first=final) |
| api dist 지문 (194파일) | 최초 raw `922c8f5615be8be7999acd84322a6067a739e5e955b16e595d3903e52d35c459` · 클린 최종 raw **`1301774bb702bb58c5f9d1d0f3026b852a7cfc97acb8a79f83636d0e22cccb6a`** (`results/api-dist-files-final.sha256`) — R9-G와 동일 194파일 |
| admin dist 지문 (104파일) | **`48f0ac02dd6f90942a48b5869b761fc8e473fa74d3a96ae052e4726be2c0b02a`** (`results/admin-dist-files-final.sha256`, first=final, R5-G~R9-G 값과 동일) |
| **최종 누적 패치 (HEAD → 최종 R10-B 저장소)** | `d03-p2r10-g-final-integrated-20261230/cumulative-r10-from-head.patch` — **102파일** · 2,197,178 B · **`f8427b1846bad0c7095b9c7bf6428235fe95e0ee0b86eee18ebc8118e9e43586`** |
| R9-G 기준 델타 패치 (R9-G → 최종 R10-B 저장소) | `d03-p2r10-g-final-integrated-20261230/r10-delta-from-r9g.patch` — **7파일** · 134,305 B · **`5e66e5ef698c2b1eee98481d50ced2c97b8b71792805862680834b2c369e3e27`** (= R10-A 38,470 + R10-B 95,835 정확) |
| R10-A 단독 패치 (R9-G → R10-A) | `d03-p2r10-a-finance-overlap-20261230/r10a-from-r9g.patch` — 2파일 · 38,470 B · `7463d35e17862c0c9070dbb7c2d47593095a22d16e98086ea5c15a9d4d99f1e7` |
| R10-B 단독 패치 (R9-G → R10-B) | `d03-p2r10-b-ownership-envelope-20261230/r10b-from-r9g.patch` — 5파일 · 95,835 B · `ba18b1223190bc0f5553ef226d5b00e66a1e27f6703efd75a9da2ac0eb713c8c` |
| R10-C 단독 패치 (r9c-1 가드 → r10c-1 가드) | `d03-p2r10-c-guard-env-snapshot-20261230/r10c-from-r9c.patch` — 1파일(`scripts/rollback_guard.mjs`) · 546줄 · 30,714 B · `4e2361397164ee5ac2d59a0b8bbcead4faaa93d7c7be4347d61bed5a15dc0b9e` |
| 입력 R9-G 누적 패치 (HEAD → R9-G) | `d03-p2r9-g-final-integrated-20261230/cumulative-r9-from-head.patch` — 100파일 · 2,124,074 B · `9135b494155884db17b3944b91e39fb00965e5782b79948eb555e87845199714` (R9 게시물 `5435a261…`의 동결 입력, 무수정) |
| 입력 외부 감사 원문 v8.40 | `d03-v840-audit-reply-20261230.txt` — 3,126줄 · 127,003 B · `7ae6ea5b6e62a5c665ebb8d334e74bf6467354c17260dc48c02e95ca30d90556` (무수정) |
| 운영 도구 (제품 패치 미포함) | `d03-p2r10-c-guard-env-snapshot-20261230/scripts/rollback_guard.mjs` — toolVersion **`r10c-1`** · **88,473 B · 1,555줄(LF)** · **`5909bd0754ea697cc016ace901bda8fbc96468eb4465791430a100d82ccdcfaf`** (기준 `r9c-1`: 76,379 B · 1,370줄 · `dcbb8f84abd8310d8397d05cce0128e658bcfb2ffd11bfca3163dfaeb4fc523b`) |
| **제품 기준선 (읽기 전용)** | `rhk103/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` · tree `95eee996c889d0c798efe51148efaf2d13bf49b8` — **이 게시 작업으로 변경 0** (`product_baseline`) |
| **격리 통합 후보 (R10-G)** | commit `6214bcf597281a0507a32bf42e4d4254538d18f3` · tree `2c06dd2f75301717bdfdc902ef07a7e7404f1fee` · 추적 1,497 · HEAD 대비 102파일 · R9-G 대비 7파일 (`isolatedCandidate` — `results/patch-verification.json`·`FINAL-GATE-MATRIX.json`; **EXT-R6-02 분리 기록**) |
| 승인 상태 | **`approval_issued: false`** (기술 승인·제품 반영·릴리스 승인 없음) |

**지문 재계산 방법**: `results/final-single-fingerprint-final.manifest.sha256` 파일을 받아 `sha256sum` → `0e43cc42…`이어야 합니다. 최초 선동결 매니페스트(`…-first.manifest.sha256`)와 스탬프 정규화 매니페스트(`…-normalized.manifest.sha256`)의 `sha256sum` → `a6f13289…` (= 최초 raw). 경로+스탬프 정규화 매니페스트(`…-pathstamp-normalized.manifest.sha256`) → `323e3d0b…`. 매니페스트는 소스(무접두) + `api-dist/` + `admin-dist/` 경로의 1,795줄(213,375 B)이며 `manifest-contract-check.json` **allPass true · errors []**입니다.

**패치 적용 확인(보고서 기록)**: `cumulative-r10-from-head.patch`는 제품 HEAD `2d06f523`의 깨끗한 `git archive`에서 `git apply --check` rc 0 → 적용 후 tree `2c06dd2f…` = r10b tree(diff 0). `r10-delta-from-r9g.patch`는 깨끗한 R9-G에 같은 방식으로 `diff -rq` 0줄(바이트 134,305 = 38,470+95,835 정확히 일치). `r10c-from-r9c.patch`는 기준 가드(`r9c-1` `dcbb8f84…`)에 적용해 `5909bd07…` 바이트 동일. 통합 순서는 HEAD archive(1,440) → R9-G 누적 100 → R10-A 2 → R10-B 5 + 운영 가드 r10c-1, 텍스트 충돌 0 · 수동 병합 0 · **R10 3트랙 파일 집합 교집합 0**(R10-A `parse/financial-fact-identity.ts` + 신규 ZI 시험 · R10-B `routes/admin/{shared,power-map,reports}.ts`·`lib/correction-history-snapshot.ts` + 신규 시험 · R10-C 저장소 밖 `scripts/rollback_guard.mjs`). 최종 추적 **1,497파일**, HEAD 대비 변경 **102파일**, DDL·SQL 마이그레이션 변경 **0**. 신규 2파일: `artifacts/api-server/test/d03-r10a-finance-overlap-zi.test.mjs` · `artifacts/api-server/test/d03-r10b-ownership-envelope.test.mjs`.

---

## 2. 4폴더 구성과 핵심 결과 요약

| # | 폴더 | 트랙 | 파일 수 | 바이트 | SHA256SUMS | 판정 |
|---:|---|---|---:|---:|---|---|
| 1 | `d03-p2r10-a-finance-overlap-20261230` | **R10-A** — 부분 겹침 증권 신원·동일 단가 신원 보완 · ZI-01~10 (`EXT-R9-03·04`) | 65 | 987,388 | 64/64 OK (`695b81ab…`) | PASS |
| 2 | `d03-p2r10-b-ownership-envelope-20261230` | **R10-B** — 혼합 소유권 보수적 하한·복수 후보 충돌·봉투 v3 공시 출처 결박 · R10B-01~15 + HT-23~25 (`EXT-R9-05~09`) | 241 | 9,995,663 | 240/240 OK (`b2c51fbc…`) | PASS |
| 3 | `d03-p2r10-c-guard-env-snapshot-20261230` | **R10-C** — 롤백 가드 환경 신원 결측·단일 스냅샷·COMMIT 결과 판정 격리 · RB-56~73 (`EXT-R9-10·11`) | 73 | 929,439 | 72/72 OK (`b423341d…`) | PASS |
| 4 | `d03-p2r10-g-final-integrated-20261230` | **R10-G** — 최종 단일 지문 통합 + GT-01~16 검증기 자체시험 · 실 PG18.7 DB54 · 변이 44건 전수 · `FINAL-GATE-MATRIX.json` G01~G39 | 1,676 | 36,472,309 | 1,675/1,675 OK (`8f73ff1f…`) | COMPLETED |
| | **증거 4폴더 합계** | | **2,055** | **48,384,799** | **2,051항목** | |

폴더별 `SHA256SUMS.txt` 항목 수는 **64 / 240 / 72 / 1,675**(합 2,051, 자기 제외 비순환)이며 게시 전 `sha256sum -c` 전건 OK를 확인했습니다. 각 폴더의 자세한 내용은 첫 번째 진입 파일(`00-R10A-REPORT.md` / `00-R10B-REPORT.md` / `00-R10C-GUARD-ENV-SNAPSHOT-REPORT.md` / `00-R10G-INTEGRATED-REPORT.md`)에 있습니다.

### R10-A — `d03-p2r10-a-finance-overlap-20261230/` (`00-R10A-REPORT.md`, `r10a-from-r9g.patch`, `results/*.json`, `results/repro-*.txt`)
- 대응 지적: `v8.40` **`EXT-R9-03` (BLOCKER)** · **`EXT-R9-04` (MAJOR)** — `parse/*` 1파일 + 신규 시험 1파일만 교정.
- 교정 전 반례 재현(`results/repro-before.txt`·`results/zi-on-baseline.txt`): `{1,2}=30만 / {2,3}=30만` → 교정 전 `resolved 300,000·repeatedEvidence 1`(동일 수량 축약), 제1종·제2종·우선주식 5,000 → 첫 셀만 `COMPONENT`, 나머지 `REPEATED_EVIDENCE` → 기준선 ZI **8/10 FAIL**(ZI-01~04·06·07·09·10). 교정 후 **ZI-01~10 10/10 PASS**.
- 구조 교정 `r10a-from-r9g.patch` (2파일 = `parse/financial-fact-identity.ts` +101/−8 · 신규 `test/d03-r10a-finance-overlap-zi.test.mjs` · 38,470 B · `7463d35e…` · DDL 0):
  - **EXT-R9-03 (BLOCKER)**: `resolveShareComponents()` — 범위 라벨만 있는 연결 요소의 `new Set(values).size === 1` 대표값 1회 기여 분기 제거(2개 이상이면 `held-conflict / share-granularity-overlap-unproven`). 부분 교집합 복합 라벨 2개+교집합 종류 세부 값 전부 존재 시 `deriveCompositeUnionTotal()` 포함배제 `A∪B = A+B−A∩B` 검증 후 확정({1,2}=30만/{2,3}=30만/제2종=20만 → 40만, ZI-02) · 교집합 세부 누락·모순(교집합 초과·완전 합 불일치·부분 합 초과)·3연쇄 전이 승격은 보류(ZI-01·03) · `annotateAggregationRoles()` 대표 셀을 구성요소 대표 신원 셀로 고정(입력 순서 반전 불변 ZI-10).
  - **EXT-R9-04 (MAJOR)**: `resolvePriceComponents()` 동값 축약을 `generals.length <= 1 && details.length <= 1`로 한정 — 독립 세부 증권은 같은 값이어도 각자 개별 `componentKey`·`COMPONENT`, 범위 라벨은 `UNKNOWN`, `TOTAL` 0건 유지(ZI-07·09) · 같은 증권 같은 단가 반복만 `REPEATED_EVIDENCE`(ZI-08).
- 사후: ZI 10/10 · ZH 18/18 · ZG 15/15 · ZF 18/18 · ZE 18/18 · ZC 18/18 · R5-A 30/30 · ZB/FB 22/22 · ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · parser-root-cause 17/17 · dart-golden 14/14 diff 0 · parse-golden-corpus 3/4(기존 불일치 88 동일) · R5-C 11/11 · R6-C 14/14 · R7-C 8/8 · R8-C 11/11 · 실공시 골든63 **changedDocs 0 · changedFields 0** · 전체 `node --test` **220파일 1,579 tests · 1,509 PASS · 59 FAIL · 11 SKIP**(신규 실패 0, 실패 이름 multiset r9g와 diff 0) · 신규 변이 **13/13 KILLED**(MUT-R10A-01~13, 원복 sha `2d47597a…` 동일 · 대표 3건은 dist 재빌드 종단에서도 KILLED).

### R10-B — `d03-p2r10-b-ownership-envelope-20261230/` (`00-R10B-REPORT.md`, `r10b-from-r9g.patch`, `scripts/d10b_verify.mjs`, `results/*`)
- 대응 지적: `v8.40` **`EXT-R9-05` (BLOCKER)** · **`EXT-R9-06`·`07`·`08` (MAJOR)** · **`EXT-R9-09` (BLOCKER)** — 5건 전부.
- 패치 `r10b-from-r9g.patch` (5파일 = `routes/admin/shared.ts` · `routes/admin/power-map.ts` · `routes/admin/reports.ts`(승인된 encode 2곳만) · `lib/correction-history-snapshot.ts` · 신규 `test/d03-r10b-ownership-envelope.test.mjs` · 1,534줄 · 833+/140− · 95,835 B · `ba18b122…` · DDL 0). `parse/*`·`scripts/rollback_guard.mjs`·`/workspace/dart` 무수정.
- 패치 전/후(실 PG18.7 55462 · 실 HTTP): 신규 `d10b_verify` **0/18 케이스(5/41 검사)** → **18/18 · 41/41** ×2회(post·final). 신규 단위 시험 `d03-r10b-ownership-envelope.test.mjs` **10/10**.
  - **EXT-R9-05 (BLOCKER)**: `shared.ts` — 미확인 버킷 하한은 그 금액을 주장하는 확인 단위가 없을 때만 1회분 더하고 상한은 버킷 행 수만큼 더한다. 명시 60억+미확인 60억(조달 100억) → **60~120억**·하한 60%·UNVERIFIED·POSSIBLE_EXCESS(R10B-01) · 명시 60+60+미확인 60 → 120~180억(02) · 근거 충돌 70/90+미확인 60 → CONFLICT 130~150억(07).
  - **EXT-R9-06 (MAJOR)**: `amountCandidateOwnershipEvidence` 후보 전부 보관 + `resolveConsistencyOwnershipCandidate`(ABSENT/UNIQUE/UNVERIFIED/CONFLICT) — 같은 키 다른 셀·그룹 → `CANDIDATE_OWNERSHIP_CONFLICT`(R10B-03) · 같은 셀 다른 groupId → `SAME_CELL_GROUP_CONFLICT`(05) · 이름만 → `GROUP_NAME_ONLY`(06·09) · 후보 순서 반전에도 경고 신원 동일(04).
  - **EXT-R9-07 (MAJOR)**: `ownershipEvidenceStatus`(PROVEN|UNVERIFIED|CONFLICT)와 `fundingComparison`(WITHIN|POSSIBLE_EXCESS|DEFINITE_EXCESS|UNKNOWN) 축 분리 — 조달액 이내라도 근거 충돌이면 경고 생성(R10B-08: 200억 조달·70/90억 충돌 → WITHIN+CONFLICT 400) · 충돌이 UNVERIFIED로 덮이지 않음(07).
  - **EXT-R9-08 (MAJOR)**: ① 안전 정수 실패 시 `totalInvestmentAmount` 필드 미기록·비율 미계산(R10B-11) ② 안전 정수 검사를 소유 단위 축약 뒤로(10) ③ 선언 비율 경고 신원에 `denominatorCandidateTimepoints` 결박·후보 목록 응답 포함(12) ④ `Number.isSafeInteger`+`bumpSafeRevision`(포화·`revisionLineage.saturated`)·생략 건수는 고유 해소 신원 수·다이제스트 원장(16hex·500 상한)(13·14) · 키 있는 행+레거시 중복 행 공존 시 최소 합계 제외·최대만 포함(15).
  - **EXT-R9-09 (BLOCKER)**: 봉투 **v3**(무DDL) — `encodeCorrectionHistoryEnvelope`가 `originReceiptNo`·`originDisclosureId`를 받아 v3 씰(도메인 `…/v3`) 생성(한쪽만 주면 `ORIGIN_PROVENANCE_ABSENT` 거부), `evaluateDirectAttribution`이 행 `receiptNo`·`disclosureId`와 봉투 출처 대조(`ORIGIN_PROVENANCE_MISMATCH` / `ORIGIN_PROVENANCE_ABSENT`), v2는 표시 유지·자동 쓰기 복원 차단(`UNVERIFIED_LEGACY_V2`, `restorable:false`). `reports.ts` encode 2곳·`power-map.ts` encode 1곳이 생성 시점 행 출처 전달. **HT-23~25 PASS**(복사 v3 봉투 409 은닉·무변경 / v2 행 복원 409 UNVERIFIED_LEGACY_V2 / v3 행 공시 id 부재 거부). 안 A 채택(안 B 관계형 계보는 DDL·정책 결정 대상 미채택).
- 회귀: `r8b_verify` 18/18·65/65 · FC 16/16 · M05 5/5 · r6b 20/20·70/70 · F6 51/51 · F1 76/76 · unit-admin 358/358 · 저장소 실PG r8b 9/9·r10b 10/10 · Chromium r6b-browser 15/15 · **R10B-MUT-01~14 14/14 KILLED**(원복 전건 동일).
- 의도적 v3 계약 전환으로 실패한 기존 v2 형식 고정 단언(업무 단언은 통과): r9b R9B-05·07(2) · W-11·12(2) · r3b E-01(1) · r2b R2B-07-01a(1) · H-13(1) · R6C-01~03(3) · 저장소 v2 고정 단위 4파일 16건(r5c 4·r6c 3·r7c 5·r8c 4) · HT v2 프로브 10/22(HT-01/02/07/08/09/10/18/19/20/21) · rollback v2 형식 4검사. — 새 계약은 d10b_verify 18/18·R10-B 단위 10/10이 실측합니다.
- 주의(투명): 전체 `node --test` 221파일·DB54 51파일 전체·Chromium 이력/identity 2종·기존 변이 122건은 R10-B 단독 라운드에서 재실행하지 않았고 **R10-G 통합 라운드가 실측**(또는 미실행 공개)합니다.

### R10-C — `d03-p2r10-c-guard-env-snapshot-20261230/` (`00-R10C-GUARD-ENV-SNAPSHOT-REPORT.md`, `r10c-from-r9c.patch`, `scripts/rollback_guard.mjs`, `results/*`)
- 대응 지적: `v8.40` **`EXT-R9-10` (MAJOR)** · **`EXT-R9-11` (BLOCKER)** + §14.3 권고 필드.
- 수정 파일: **`scripts/rollback_guard.mjs` 1개만**(`r9c-1` `dcbb8f84…` 1,370줄 → **`r10c-1` `5909bd07…` 1,555줄·88,473 B**, 패치 546줄 30,714 B). `parse/*`·`routes/admin/*`·`lib/*`·`/workspace/dart` 무수정, **DDL 0건**.
  - **EXT-R9-11 (BLOCKER)**: ① `readTargetIdentity()` 결측을 `""`로 대체하던 경로 폐기 → `compareRequiredIdentity` 3값 판정(양쪽 결측 포함 `ENV_IDENTITY_UNPROVEN` fail-closed, 락 전후 rc4 차단·커밋 후 외부 재확인 rc5·재대조 `apparentState=ENV_IDENTITY_UNPROVEN`) ② 외부 재확인·재대조 4곳을 `REPEATABLE READ READ ONLY` 단일 트랜잭션(단일 스냅샷)으로 묶고 서버 보고 설정을 `snapshot` 필드에 기록(종료 `ROLLBACK`) ③ §14.3 `externalRecheckVerified`·`commitRecordDurable`·`operationalEvidenceComplete`(+`commitRecordWriteError`) 분리 기록(완료 기록 fsync 실패 시 `COMMITTED`·`databaseChanged:true` 유지 + 운영 증거 미완 보고).
  - **EXT-R9-10 (MAJOR)**: `serverErrorEvidence`(severity+code+routine/file/line) 있을 때만 `serverResponse` · `serverRejectedCommit`은 serverResponse이고 SQLSTATE 허용목록(9종)일 때만 ROLLED_BACK · 클라이언트·드라이버 예외는 `COMMIT_OUTCOME_UNKNOWN` rc5 + 별도 연결 재대조 · COMMIT 응답 command 태그가 `COMMIT`이 아니면 `COMMIT_TAG_MISMATCH` → UNKNOWN · 결과에 `commitErrorEvidence` 추가.
- 검증(실 PG18.7 55463 · 실 가드 spawn): 교정 전 `r9c-1` 반례 **16건 재현**(RB-56 결측끼리 일치로 승격 rc0 COMMITTED, RB-67 클라 예외 → ROLLED_BACK 오분류 등) → `r10c-1` **RB-56~73 18/18 PASS** · **RB-01~16(+09b) 17/17** · **RB-17~34 18/18** · **RB-35~55 21/21** · **HT-01~22 22/22**(knownLimitations `[HT-17]`) · **H 14/14·113/113** · **R6C 4/4·34/34** · **롤백 호환 22/22** · **EXT-R7-15 `IS TRUE` CHECK 10/10**(기존 CHECK 9/10) · **MUT-R10C-01~17 17/17 KILLED**(원복 `5909bd07…` 동일).

### R10-G — `d03-p2r10-g-final-integrated-20261230/` (`00-R10G-INTEGRATED-REPORT.md`, `FINAL-GATE-MATRIX.json`, `results/*`)
- 통합: 제품 HEAD `2d06f523` 깨끗한 `git archive`(1,440파일) → R9-G 누적 100 → R10-A 2 → R10-B 5 → 운영 가드 r10c-1(저장소 밖 1파일). 전 단계 `git apply --check` rc 0, **텍스트 충돌 0 · 수동 병합 0 · R10 3패치 겹침 0**. HEAD 대비 변경 **102파일**(신규 2), 추적 **1,497파일**, DDL 0. 격리 후보 commit `6214bcf5…` · tree `2c06dd2f…` — productRepo(`2d06f523…`/`95eee996…`)와 분리 기록(`results/patch-verification.json`, EXT-R6-02).
- 결합 지문 4값 + 경로 정규화: raw 최초(선동결 19:12:29) `a6f13289…` / raw 클린 최종(19:48:46) `0e43cc42…` / 스탬프 정규화 `a6f13289…`(= 최초 raw) / 경로+스탬프 정규화 `323e3d0b…` · 1,795줄 · 213,375 B · `manifest-contract-check allPass true` · 동결 사본 무결(api 194/admin 104) · `fingerprint-timeline.jsonl` first 19:12:29 · final 19:48:46.
- 정적·빌드: 루트 `tsc --build`·루트/api/admin `tsc --noEmit` 전부 exit 0(0B) · api build **194파일**(최초 클린 19:12:13, 원복 뒤 클린 19:48:35 → 19:48:37, commit `6214bcf`) · admin build **104파일**(매니페스트 `48f0ac02…` = R9-G admin과 동일).
- 전체 `node --test` (221파일 4분할): **1,589 tests · 1,503 PASS · 75 FAIL · 11 SKIP** — R9-G(1,569/1,499/59/11) 대비 추가 20(ZI 10 + R10-B 단위 10), **신규 실패 16건 = 전부 의도적 v3 계약 전환**(`newFailNames` 16개: EXT-R5-11/12/13, H-03×2, H-13×2, HT-01/02/05/07/08/09·10/18/20/21 — 모두 v2 봉투 형식 고정 단언) · 비전환 신규 0 · 기존 해소 0. **`--test-force-exit` 미사용**, `check_force_exit_registry` ok=true(221=221).
- 실 PG18.7 `DB54` 51파일: **372 tests · 319 PASS · 52 FAIL · 1 SKIP** · **`dart-template 72/72 PASS`** · 57014 0 · deadlock 0 · timedOut 0 · 실패 이름 multiset 52/52 R9-G와 diff 0 · 시그니처 **strict 51/52 · 날짜정규화 51/52**(1건 `admin-power-map-api` test 6 기존 비결정 변동, §4.4) · **배치별 서버 로그 3종 보존**(EXT-R7-17) · 타이머 unref 74건.
- 지정 회귀·최종 sanity: **ZI 10/10 · R10-B 단위 10/10** · ZH 18/18 · ZG 15/15 · ZF 18/18 · ZE 18/18 · ZC 18/18 · R5-A 30/30 · ZB/FB 22/22 · ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · parser-root-cause 17/17 · dart-golden 14/14 diff 0 · parse-golden-corpus 3/4(기존 불일치 88 동일) · R5-C 7/11 · R6-C 11/14 · R7-C 3/8 · R8-C 7/11(v3 전환 16건) · **골든63 changedDocs 0 · changedFields 0**.
- R10 신규·기존 PG 회귀: `d10b_verify` 18/18(41/41) · `r10c_rb_verify` RB-56~73 18/18 · r8b 18/18(65/65) · FC 16/16(65/65) · M05 5/5(12/12) · r6b 20/20(70/70) · f6 51/51 · H 13/14(H-13 v3 전환) · R6C 1/4(v3 전환) · RB-01~16(+09b) 17/17 · RB-17~34 18/18 · RB-35~55 21/21 · 롤백 호환 18/22(v3 형식 4검사) · HT v2 프로브 12/22(knownLimitations `[HT-17]`) · **HT-23~25 PASS** · repo 실PG 9/9·10/10 · **IS TRUE CHECK 10/10**(기존 9/10) · F1 **76/76**(false 0) · unit-admin **358/358**(fail 0).
- Chromium 관리자 종단(실 admin 104파일 + 실 `dist/app.mjs` + 실 PG18.7 55464): **R6-B 15/15** · **이력 25/25** · **identity 20/20** · console error 0 · 대표 스크린샷 `/workspace/downloads/d03-r10g-admin-final.png`(`f7f20abf…`). 이력 하네스의 v2 envelope version literal 2→3 1곳만 하네스에서 갱신(제품 무수정 — §4.6).
- 변이(최종 단일 트리에서 전수 재실행): **R10-A 13/13 + R10-B 14/14 + R10-C 17/17 = 44/44 KILLED · SURVIVED 0 · ANCHOR_FAIL 0** · 전건 원복(소스 `git diff` 0줄·`shared.ts 2c00e196…`·`correction-history-snapshot.ts 921d2c15…`·`reports.ts 04ef7746…`·`financial-fact-identity.ts 2d47597a…`·가드 `5909bd07…` 동일) · 원복 뒤 클린 재빌드 2회 · 스탬프 정규화 = first raw `a6f13289…` · 최종 sanity 전건 PASS(`results/final-sanity-summary.json`).
- **EXT-R9-01 대응 — 게이트 판정기 전면 교정**: `scripts/gate_evaluator_r10g.py`가 G01~G39 전 게이트를 `results/gate-contract.json` 기대값과 실제 증거 파일 파싱으로 판정(**무조건 True 게이트 0건**). `scripts/gt_self_test_r10g.py`가 실제 증거를 건드리지 않고 사본 입력만 변조해 **GT-01~16 16/16 DETECTED**(FAIL 검출) · clean control PASS · `realEvidenceDigestBefore == After`. 세부: G11은 51파일 각 TAP 파싱 합계 372/319/52/1·dart-template 72/72·실패 이름 multiset·57014/deadlock 0·배치 로그 3종·unref 74건까지, G18은 F1 76 체크 `pass===true`·unit-admin `# pass 358 # fail 0` 파싱, G28은 최종 sanity 20키 정확 일치·`fail` 필드 누락을 0으로 간주하지 않음, G02·G06·G26·G27·G29·G34도 실제 판정식 포함.
- `FINAL-GATE-MATRIX.json` **G01~G39 39/39 PASS**(`allPass: true`, `failedGates: []`, `overallState: VERIFIED_WITH_TRANSITIONS_AND_DISCLOSURES` — VERIFIED 27 · BASELINE_UNCHANGED 2(G11·G12) · CONTRACT_TRANSITION 7(G13·G15·G16·G20·G22·G24·G39) · KNOWN_LIMITATION_REPRODUCED 1(G21) · DISCLOSED 2(G32·G33)).
- 경계·정리: `/workspace/dart` HEAD·tree·status 무변경 · 동결 12폴더(총 4,987줄) `sha256sum -c` FAILED 0 · 입력 7종 sha 일치 · PG 종료 · **포트 55464 FREE** · `/workspace/.tmp/d03_r10g`(삭제 전 2,438,272,389 B = 2.27 GiB · 131,774파일) 삭제 완료(잔여 0) · 운영 DB·외부 수집·실 발송·AI 호출·GitHub 쓰기 0.

---

## 3. v8.40 지적(`EXT-R9`) 해소 매핑

| ID | v8.40 심각도·요지 | 이번 R10 반영 | 대표 증거 | 상태 |
|---|---|---|---|---|
| `EXT-R9-01` | BLOCKER — 게이트 프로그램의 상수 PASS·불완전 판정 | R10-G `gate_evaluator_r10g.py` 전면 교체(무조건 True 0건) + `gt_self_test_r10g.py` **GT-01~16 16/16 DETECTED** · 상태 코드 분리 | `FINAL-GATE-MATRIX.json` G38 · `results/gt-01-16-selftest.json` | **해소(PASS)** |
| `EXT-R9-02` | MAJOR — DB54 기존 비결정 실패 원인·업무 영향 미확정 | 원인 확정·교정 없음(공개 유지). 실패 이름 52/52 동일 · 시그니처 51/52 | `results/db54-failure-signatures-vs-r9g.json` · G12 | **미교정·공개(§4.4)** |
| `EXT-R9-03` | BLOCKER — 부분 교집합 복합 증권의 동일 수량 축약 | R10-A `resolveShareComponents` — 범위 라벨 동값 축약 제거(보류)·포함배제 확정 경로·대표 셀 순서 불변 | ZI-01~06·10 · `MUT-R10A-01~07·12` KILLED | **해소(PASS)** |
| `EXT-R9-04` | MAJOR — 동일 단가 독립 증권의 근거 역할 축약 | R10-A `resolvePriceComponents` — 동값 축약 최소 한정·독립 세부 각자 COMPONENT·범위 라벨 UNKNOWN·TOTAL 0 | ZI-07~10 · `MUT-R10A-08~11·13` KILLED | **해소(PASS)** |
| `EXT-R9-05` | BLOCKER — 명시 그룹+미확인 동일액의 하한 과대 추정 | R10-B `shared.ts` — 미확인 하한 1회분 규칙·상한 행 수·보수적 하한 유지 | R10B-01·02·07 · `MUT-R10B-01·02·06` KILLED | **해소(PASS)** |
| `EXT-R9-06` | MAJOR — 동일 물리 행 키 복수 후보 첫 값 선택 | R10-B 후보 전부 보관 + `resolveConsistencyOwnershipCandidate` 4상태·후보 순서 독립 | R10B-03~06·09 · `MUT-R10B-02` KILLED | **해소(PASS) — 도달성 공개(§4.6)** |
| `EXT-R9-07` | MAJOR — 공동 소유 금액 충돌 상태의 약화·경고 누락 | R10-B 근거 일관성·조달 대비 합계 축 분리 — 조달 이내 충돌도 경고 400 | R10B-07·08 · `MUT-R10B-03·04` KILLED | **해소(PASS)** |
| `EXT-R9-08` | MAJOR — 안전 정수·표지·시점 후보 신원 잔여 공백 | R10-B ①안전 합계 필드 미기록 ②축약 뒤 검사 ③분모 후보 신원 결박 ④안전 정수 revision·생략 신원 다이제스트 | R10B-10~15 · `MUT-R10B-05~10` KILLED | **해소(PASS)** |
| `EXT-R9-09` | BLOCKER — v2 봉투 출처 미결박 | R10-B 봉투 v3(무DDL) 출처 결박·행 신원 대조·v2 자동복원 차단 | HT-23~25 · `MUT-R10B-11~14` KILLED · G21·G39 | **해소(PASS) — v2 잔여 한계 공개(§4.3)** |
| `EXT-R9-10` | MAJOR — COMMIT 허용목록과 실제 서버 거부 응답 구분 | R10-C 서버 ErrorResponse 증거 요구·허용목록+serverResponse일 때만 ROLLED_BACK·COMMIT 태그 확인 | RB-62~68·70·71 · `MUT-R10C-07~10·15` KILLED | **해소(PASS)** |
| `EXT-R9-11` | BLOCKER — 사후 환경 신원 미확인 및 조회 시점 불일치 | R10-C `ENV_IDENTITY_UNPROVEN` fail-closed + 단일 스냅샷(`REPEATABLE READ READ ONLY`) + §14.3 내구성 분리 | RB-56~61·69·72·73 · `MUT-R10C-01~06·11~14·16·17` KILLED | **해소(PASS)** |
| `EXT-R9-12` | MAJOR — 저장소 밖 롤백 가드의 독립 버전·전환 관리 | 가드는 이번에도 저장소 밖 운영 도구 — 산출 `scripts/rollback_guard.mjs`(r10c-1) + `r10c-from-r9c.patch` 별도 전환 단위(제품 패치 미포함)·전환 관리 체계화 미이행 | `00-R10C-REPORT.md` §8 | **미교정·공개(§4.5)** |
| `EXT-R9-13` | MAJOR — 기존 변이 122건 및 영향도 127건 미갱신 | R10-G도 미재실행·미갱신(신규 44건만 전수) | `results/disclosures.json` · G32 | **미해소·공개(§4.4)** |
| `EXT-R9-14` | MAJOR — 전역 타이머 unref 하네스의 적용 범위 | 하네스 변경 없음(허용목록·경고 미구현 공개). unref 74줄 · 배치 로그 3종 | `logs/db54-timer-unref.jsonl` · G33 | **미교정·공개(§4.4)** |
| `EXT-R9-15` | MAJOR — 외부 바이트 재현·타 루트 및 운영 전제 미확인 | 게시 단계 커밋 고정 raw 2,058파일 전수 HTTP 200·SHA-256 대조(게시 보고) · 타 루트 교차 재현 미실시·운영 전제 미실행 공개 | `fingerprint-separation.json` · G29 | **외부 재검증 대기(공개)** |
| `EXT-R9-M01` | MINOR — HT 결과 파일의 게이트 증거 경로 불일치 | R10-G G21 증거를 실제 존재 경로(`results/ht-final/r8c-ht.json`·`results/ht-fs/r8c-ht.json`)로 일치 · GT-11이 경로 오류 자체시험 | `FINAL-GATE-MATRIX.json` G21 · `gt-01-16-selftest.json` GT-11 | **해소(PASS)** |
| `EXT-R9-M02` | MINOR — 운영 가드의 실제 LF 줄 수 확인 필요 | 실제 파일 기준 기재: r10c-1 88,473 B·1,555 LF줄·`5909bd07…` / r9c-1 76,379 B·1,370 LF줄·`dcbb8f84…` | `scripts/rollback_guard.mjs` 계열 | **해소(PASS)** |
| `EXT-R9-M03` | MINOR — 백업 삭제 실패 예외 주입 미실행 | 이번 라운드에도 unlink 실패 예외 주입 시험 없음(공개) | `00-R10C-REPORT.md` §7 | **미교정·공개** |
| `EXT-R9-M04` | MINOR — 지정 회귀 결과의 실행별 불변 저장 필요 | `designated-regressions-first-run.json`(최초 원본) + `designated-regressions.json`(최종 재구성) 분리 보존 · 실행별 run-id 구조 미도입 | `results/designated-regressions*.json` | **부분 반영·공개** |
| `EXT-R9-M05` | MINOR — 계약 전환·한계 재현·정상 PASS의 기계 상태 혼합 | R10-G 게이트별 `state`(VERIFIED/BASELINE_UNCHANGED/CONTRACT_TRANSITION/KNOWN_LIMITATION_REPRODUCED/DISCLOSED)·`stateCounts`·`overallState` 분리 | `FINAL-GATE-MATRIX.json` | **해소(PASS)** |

---

## 4. 투명 공개 — 선동결 · 전환 · 미교정 · 미포함 · 필수 안내

감사가 과대평가되지 않도록, **하지 않은 것과 제한된 것을 먼저** 적습니다.

### 4.1 EXT-R8-15 선동결 지문(`first` 19:12:29 vs `final` 19:48:46) 분리 및 동결 사본 보존

- 최초 클린 빌드(`19:12:13` api / `19:12:24` admin, `version=20261230-1912 commit=6214bcf buildTime=2026-12-30T19:12:11+09:00`) 직후 **19:12:29** 첫 명령으로 `first` 매니페스트 4종(소스 1,497 · api dist 194 · admin dist 104 = 1,795줄, 결합 `a6f13289…`)을 채취하고 19:12:36 api/admin dist를 **읽기전용 사본** `dist-first-frozen/`(`chmod -R a-w`)으로 동결했습니다(`results/fingerprint-timeline.jsonl` first 19:12:29).
- **변이 이전의 모든 시험**(전체 `node --test` 19:12:50 시작, 골든63, DB54 배치1~3, 지정 회귀, PG/HTTP 회귀 전부, F1, Chromium R6-B·이력·identity 3종)은 이 `first` 산출물이 있는 트리에서 실행했습니다. 변이 44건은 그 뒤에만 실행됐고 동결 사본은 손대지 않았습니다.
- 변이 원복 후 클린 재빌드 2회(19:48:35 → 19:48:37, `version=20261230-1948`, `commit=6214bcf`) → `final` 매니페스트(19:48:46, `0e43cc42…`).
- **동결 무결성 재확인(19:48:59)**: `dist-first-frozen` api 194/admin 104 파일을 first 매니페스트와 재대조 → `unchangedFromFirstManifest: true`, 불일치 0 (`results/first-frozen-integrity.json`).
- first↔final raw 차이는 api dist 3파일(`app.mjs`·`index.mjs`·`routes/health.mjs`)의 빌드 스탬프 2토큰뿐(스탬프 정규화 194/194 일치 = first raw). 3계층 지문은 api dist 일부 파일의 빌드 루트 절대경로(`/workspace/.tmp/d03_r10g/dart`)를 `<BUILD_ROOT>`로 치환(경로+스탬프 정규화 `323e3d0b…`); 가격·금액·권한·분기·fixture·단언은 치환하지 않았습니다(`notNormalized`). 다른 루트로의 교차 재현은 하지 않았습니다.

### 4.2 R10-B v3 계약 전환으로 인한 v2 고정 단언 실패 목록(비전환 신규 실패 0)

- R10-B `EXT-R9-09` 교정은 봉투 계약을 v2 → v3(출처 결박)로 의도적으로 전환했습니다. 그래서 **v2 봉투 형식을 고정한 과거 단언은 실패**합니다. 전체 `node --test` 신규 실패 **16건 = 전부 v2 봉투 형식 고정 단언**(r5c 4·r6c 3·r7c 5·r8c 4, `newFailNames` 16명)이며 **비전환 신규 실패 0건·기존 실패 해소 0건**입니다(`results/full-node-test-compare-vs-r9g.json`).
- 지정·최종 sanity에서도 같은 이유로 다음이 실패로 남습니다: `r9b_verify` 13/15(R9B-05·07 — 스크립트가 수동 v2 봉투 복원) · `r8c_route_verify` 7/10(R8C-R01 v3 라벨 `V3_ROW_BOUND`, R8C-R07 수동 v2 봉투 자동복원 차단, R8C-R08 409→200) · `w+W2` 31/33(W-11·12 — DB 봉투 `__d03CorrectionHistory === 2`·키 7개 단언) · `r3b` 21/22(E-01) · `r2b` 25/26(R2B-07-01a) · `h` 13/14(H-13) · `r6c` 1/4(R6C-01~03) · 롤백 호환 18/22(v2 version/7키/HEAD 오인 서술 4검사) · HT v2 프로브 12/22(HT-01/02/07/08/09/10/18/19/20/21 — 프로브가 `encode…()`를 출처 없이 호출해 v2 → 자동복원 차단).
- **업무 단언**(값·거부 코드·복원 권한)은 통과하며, **v3 복사 봉투 거부는 HT-23~25·R10-B 단위 10/10·`d10b_verify` 18/18이 실측**합니다. 구 스크립트를 PASS로 고치지 않았고 제품 코드 추가 수정도 없습니다.

### 4.3 HT-17 `v2` 한계(`V2_CONTENT_ONLY`, `KNOWN_LIMITATION_REPRODUCED`) — v2 레거시 행

- `EXT-R9-09`로 v3 봉투 경로(복사 봉투 거부)는 열렸고 **HT-23~25 PASS**입니다. 다만 **과거 v2 행**은 여전히 내용 기준 표시만 가능(`V2_CONTENT_ONLY`)하며 자동 쓰기 복원이 `UNVERIFIED_LEGACY_V2`로 차단됩니다(조회만 가능). HT-17은 `attributionBinding:"V2_CONTENT_ONLY"`, `knownLimitation:true`로 공개 검증되며 G21은 `KNOWN_LIMITATION_REPRODUCED` 상태입니다 — 결함 해결이 아니라 알려진 한계의 재현입니다.
- 운영에서 v2 행을 복원해야 하는 절차가 있다면 v3 재기록(새 정정) 또는 수동 확인 절차가 필요합니다(정책 결정 대상). **안 B(관계형 계보·DDL 동반)는 채택하지 않았습니다.**

### 4.4 DB54 `51/52` 비결정 변동 1건 · `EXT-R7-16/17` · `EXT-R9-02/13/14` 공개

- **DB54 시그니처 — 정직한 값은 strict 51/52 · 날짜정규화 51/52**(실패 이름 multiset은 **52/52 R9-G와 동일**, 신규 0·해소 0). 1건은 `admin-power-map-api.test.mjs` test 6(`세력지도 대량 응답은 근거 전문을 생략하고 선택 시 전체 근거를 복원한다`) — R8-G/R9-G에서 두 서명이 모두 재현된 **기존 비결정 실패시험**(R10 변경과 무관, 두 버전 모두 실패). 원인 규명·업무 영향 확정(`EXT-R9-02`)은 이번 라운드에서도 하지 않았습니다.
- **`EXT-R7-16` · `EXT-R9-13` (미해소·공개)**: 기존 변이 재실행 필요 122건은 이번에도 재실행하지 않았고(신규 44건만 전수 KILLED), 기존 127건 영향도 매트릭스도 갱신하지 않았습니다(`results/disclosures.json`).
- **`EXT-R7-17` · `EXT-R9-14` (부분 반영·잔여 공개)**: DB54 PostgreSQL 서버 로그를 배치별 3개 파일로 분리 보존(`postgres-server-batch-20261230-192506.log`·`192907.log`·`193157.log` + `postgres-server.log`; 보존 로그·TAP 51개 전수에서 `57014` 0·`deadlock` 0·`timedOut` 0). 전역 타이머 `unref` 하네스(`r5g_timer_unref.mjs`, 60초 이상 모든 `setTimeout`/`setInterval`, 호출 위치 제한 없음)는 R9-G와 동일하며 호출 위치 허용목록·예상 외 호출 경고는 미구현입니다. `logs/db54-timer-unref.jsonl` **74줄**. `--test-force-exit` 미사용, 제품 소스 무수정.

### 4.5 R10-C 가드 패치 미포함 — 산출 `scripts/rollback_guard.mjs` + `r10c-from-r9c.patch` 별도

- `scripts/rollback_guard.mjs`는 제품 저장소(`rhk103/dart`) 추적 파일이 **아닌 저장소 밖 운영 도구**입니다. 따라서 `r10-delta-from-r9g.patch`(7파일)·`cumulative-r10-from-head.patch`(102파일)에 포함되지 않으며, 산출물 `d03-p2r10-c-guard-env-snapshot-20261230/scripts/rollback_guard.mjs`(`r10c-1`, `5909bd07…`)와 입력 `r10c-from-r9c.patch`(기준 `r9c-1` `dcbb8f84…`에 적용)로 대표합니다. `EXT-R9-12`의 독립 버전·전환 관리 요구는 이번에도 저장소 밖 별도 전환 단위 운용으로만 대응했고 체계화는 미이행입니다(공개).
- **롤백 가드 필수 안내(운영 필수)**: 무DDL 봉투 행이 남아 있는 동안 이전 코드로 내려가면 안 됩니다. 불가피하면 `node scripts/rollback_guard.mjs --dsn <DSN> --module <api>/dist/lib/correction-history-snapshot.mjs --pg-module <api>/package.json --mode check`(rc 2 차단) → `--mode downgrade --backup <새 파일>`(COMMIT 불명확은 rc 5 `COMMIT_OUTCOME_UNKNOWN`·재대조) → 이전 코드 배포 → `--mode restore-backup --backup <파일>`(v2 봉투가 되살아나면 `rollbackAllowed:false`·`legacyCompatible:false`·`remainingV2Count>0`). 운영 전환 원자성은 보장되지 않습니다(`operationalCutover.guaranteed:false`). v2 레거시 행은 자동 쓰기 복원이 차단됩니다(`UNVERIFIED_LEGACY_V2`).

### 4.6 그 밖의 한계·승계·변경 공개

- **R10-A 한계(00-R10A-REPORT.md §8)**: 부분 교집합 확정은 교집합 세부 값이 전부 있을 때만 포함배제로 확정(그 외 보류 — 확정 보류, 보수 방향) · 확정 시 두 복합 라벨 `TOTAL`·세부 `COMPONENT` 표시(공개 `structured` 계약 필드 불변) · DB54·Chromium·PG 종단은 R10-A 단독 라운드에서 미실행(R10-G가 실측).
- **R10-B 한계(00-R10B-REPORT.md §6)**: `EXT-R9-06` 같은 키 상충 후보는 관리자 입력 검증(병합 신원 계약)에서 이미 거부되어 HTTP 정상 경로로는 만들어지지 않음(실측은 저장본 상충 후보 R10B-03/04·같은 셀 충돌 R10B-05) · v2 이력 자동복원 차단(조회만) · 과거 v2 행 `V2_CONTENT_ONLY` 표시 유지 · 생략 신원 다이제스트 16hex(64bit — 암호학적 유일성 아님, 상한 500) · 안 B 미채택 · 소유 단위 집계 O(n²) 구간 잔여 · R10-B 단독 라운드에서 전체 `node --test`·DB54 전체·Chromium 이력/identity·기존 변이 122건 미실행(R10-G가 전체 node·DB54·Chromium 실측).
- **R10-C 한계(00-R10C-REPORT.md §7)**: 운영 전환 비원자성 유지 · §14.3 완료 기록 필드는 downgrade에만 적용(restore-backup은 `restoreSucceeded`·`restorationVerified`·`externalRecheck`로 구분) · `identityAssessment()`(restore-backup 사전 대조)는 기존 `UNVERIFIED` 계약 유지(`ENV_IDENTITY_UNPROVEN`은 락 전후·외부 연결·재대조 경로 전용) · HT-17 한계 유지 · 40001/40P01은 실서버 응답이 확인돼도 허용목록 밖으로 UNKNOWN 유지 · 하네스 위생: 롤백 호환 시험을 같은 출력 폴더에서 재실행하면 이전 백업 파일로 `BACKUP_EXISTS`(rc 1) 7건 실패(폴더를 비우고 재실행해 22/22 확인) · `R10C_SQL_LOG`는 시험 전용 mock pg 산출.
- **R10-G 하네스 수정·재구성(제품 코드 무수정)** — `r5g_history_browser.mjs` v2 envelope version literal 2→3 1곳 · R10-G용 경로·포트·태그·기대 수치 갱신(`gate_evaluator_r10g.py`·`gt_self_test_r10g.py`·`make_patch_verification_r10g.py`·`boundary_check_r10g.py`·`fp_separation_r10g.py`·`manifest_contract_check_r10g.py`·`db54_signature_compare_vs_r9g.py`·`run_r10a_mutations.py`) · **R10-A 패키지에 변이 러너가 없어 R10-A 보고서 §5 변이 13건 정의를 R10-G가 재구성·전수 재실행**.
- **지정 회귀 JSON 보존**: `results/designated-regressions-first-run.json`(최초 원본) + `results/designated-regressions.json`(재구성) 분리 보존 — 실행별 불변 파일명 구조는 미도입(`EXT-R9-M04` 부분 반영).
- **기존 상태 승계** — 전체 `node --test` 75 FAIL 중 기존 59·11 SKIP · DB54 52 FAIL(기존) · `parse-golden-corpus` 3/4(스냅샷 불일치 88)는 R9-G 기준선과 동일(신규 16은 v3 전환).
- **초기 변이 실행 투명 고지(R10-B)** — MUT-07 앵커 불일치·MUT-10 SURVIVED(재발 제거 루프가 먼저 다이제스트를 지워 no-op)를 앵커 교정으로 해소해 14/14 KILLED로 마감.
- **자원 계정** — `results/resource-accounting-pre-cleanup.json`: 삭제 전 2,438,272,389 B(2.27 GiB)·131,774파일. `maxObserved`는 `resource-samples.jsonl` 22표본 기준(연속 표본 아님).
- **운영 반영 없음** — 제품 저장소·GitHub·CI·배포·운영 DB는 건드리지 않았습니다(제품 쓰기 0, 운영 반영은 별도 승인 사항).

---

## 5. 감사 요청 사항 (v8.41)

아래 관점에서 독립 검토 의견을 부탁드립니다. (권고·지적·질문 전부 환영)

1. **무결성**: §1의 해시가 실제 파일과 일치하는지, `SHA256SUMS.txt` 비순환 검증(64/240/72/1,675)이 통과하는지, 최종 단일 지문 raw 최초 `a6f13289…`·raw 클린 최종 `0e43cc42…`·스탬프 정규화 `a6f13289…`·경로+스탬프 `323e3d0b…`를 매니페스트에서 재계산해 일치하는지, 1,795줄 매니페스트 계약(`manifest-contract-check.json`)이 재현되는지, `first-frozen-integrity.json`의 동결 사본 주장이 타당한지.
2. **게이트 주장 대비 증거**: `FINAL-GATE-MATRIX.json`의 G01~G39 각 수치(102파일·추적 1,497·api dist 194·admin dist 104·전체 1,589건 1,503P/75F/11S·신규 실패 16=v3 전환·DB54 319P/52F/1S·dart-template 72/72·ZI 10/10·R10-B 단위 10/10·d10b_verify 18/18·RB-56~73 18/18·r8b 18/18·FC 16/16·M05 5/5·r6b 20/20·W+W2 31/33·r3b 21/22·r2b 25/26·H 13/14·R6C 1/4·HT 12/22·RB 56/56·rollback 18/22·IS TRUE CHECK 10/10·unit-admin 358/358·F1 76/76·F6 51/51·변이 44/44 KILLED·GT-01~16 16/16·`hardcodedTrueGateCount` 0)가 같은 폴더 `results/`·`logs/` 증거 파일과 대응하는지, 과장·누락이 없는지.
3. **EXT-R9-01 대응의 충분성**: `gate_evaluator_r10g.py`의 각 게이트 판정식이 실제 증거를 파싱하는지, 무조건 True 게이트 0건·GT-01~16이 각 표적 게이트를 실제 FAIL로 잡는지, 상태 코드 분리(`VERIFIED`/`BASELINE_UNCHANGED`/`CONTRACT_TRANSITION`/`KNOWN_LIMITATION_REPRODUCED`/`DISCLOSED`)가 v8.40 §6.6 권고 기계 상태에 맞는지.
4. **R10-A·R10-B·R10-C 각 트랙의 교정이 v8.40 지적(`EXT-R9-03·04·05·06·07·08·09·10·11`)을 실제로 닫는지.** 특히 R10-A의 부분 겹침 포함배제 확정·동일 단가 신원 분리, R10-B의 혼합 소유권 하한·복수 후보 CONFLICT·축 분리·안전 정수·v3 봉투 출처 결박, R10-C의 `ENV_IDENTITY_UNPROVEN` fail-closed·단일 스냅샷·실제 서버 응답 증거·COMMIT 태그 확인이 타당한지, `§4.2`의 v3 전환으로 인한 v2 고정 단언 실패 분류와 `§4.3` HT-17(v2 레거시)·`§4.5` 가드 저장소 외부 위치가 남긴 실질 위험이 무엇인지.
5. **§4의 투명 공개**(EXT-R8-15 선동결·동결 사본, v3 전환 실패 분리, HT-17 `KNOWN_LIMITATION_REPRODUCED`, DB54 시그니처 51/52 비결정 변동, EXT-R7-16/17·EXT-R9-02/12/13/14/15 미해소·부분 반영, R10-C 가드 패치 미포함, 하네스 수정·변이 재구성, `approval_issued=false`)의 분류가 정직하고 타당한지, 누락된 잔여 결함·위험이 있는지.
6. **통합 패치(102파일)의 적용 결과·최종 지문이 재현 가능한지**, 운영 반영 전 추가로 필요한 검증이 무엇인지. (참고: `EXT-R9-02`·`EXT-R9-12`·`EXT-R9-13`·`EXT-R9-14`·`EXT-R9-15`·`EXT-R9-M03` 은 미해소·공개 항목이며, 후속 우선순위 제안을 환영합니다.)

**보고서 형식 (요청)**: 기존처럼 **상세한 기술 감사 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성**해 주시고, **맨 마지막에 기계 검증용 요약 JSON 블록 하나(`approval_issued: false`)를 붙여** 주세요.

예시(마지막 블록):

```json
{
  "case_id": "D03-P2R10-FINAL-AUDIT-001",
  "audit_round": "v8.41",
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
- **이 감사 팩** (`d03-p2r10-audit-pack-20261230/`):
  - `00-CASE-MANIFEST.json`
  - `01-AUDIT-REQUEST.md` (이 문서)
  - `SHA256SUMS.txt` (위 2파일 비순환 체크섬)
- **증거 4폴더**: `d03-p2r10-a-finance-overlap-20261230/` · `d03-p2r10-b-ownership-envelope-20261230/` · `d03-p2r10-c-guard-env-snapshot-20261230/` · `d03-p2r10-g-final-integrated-20261230/`
- 커밋 고정 예: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/d03-p2r10-audit-pack-20261230/00-CASE-MANIFEST.json`
- `d03-p2r10-audit-pack-20261230/00-CASE-MANIFEST.json` 의 `folders[].entry_files[].raw`에는 모든 핵심 진입 파일의 커밋 고정 raw 링크(`<COMMIT_SHA>` 자리표시자)가 들어 있습니다. `tree` 링크가 아니라 raw 링크를 사용해 주세요.

`<COMMIT_SHA>`에는 `hk` 전달 메시지의 40-hex 커밋 SHA를 사용해 주세요(증거 4폴더 + 감사 팩이 모두 같은 커밋). 커밋은 자기 자신의 SHA를 담을 수 없으므로 이 문서와 매니페스트에는 자리표시자만 있습니다.

---

## 8. 체크섬

- `SHA256SUMS.txt`는 `00-CASE-MANIFEST.json`과 `01-AUDIT-REQUEST.md` 2파일을 나열하며 자기 자신은 제외합니다.
- 검증: `cd d03-p2r10-audit-pack-20261230 && sha256sum -c SHA256SUMS.txt` → **2/2 OK**
- 각 증거 폴더도 같은 방식으로 검증합니다 (`cd <folder> && sha256sum -c SHA256SUMS.txt`; **64 / 240 / 72 / 1,675** 항목).
- 감사 팩 3파일: `00-CASE-MANIFEST.json` · `01-AUDIT-REQUEST.md` · `SHA256SUMS.txt`.
