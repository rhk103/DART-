# 🧩 D-03 P2-R4-G — 최종 단일 지문 통합 · 실 PG18.7/DB54 · 회귀 재검증 보고서

- 작성: 2026-12-29 (Asia/Seoul)
- 범위: 제품 HEAD `2d06f5234018261301610ca72474a69fda299223`(tree `95eee996…`) 깨끗한 `git archive` 위에 **R3-G 누적패치(87파일) → R4-A(7파일) → R4-B(4파일)** 무충돌 통합 → 단일 최종 트리에서 정적·빌드·전체 회귀·실 PostgreSQL 18.7(`127.0.0.1:55446`)·Chromium·지문 계약·변이 전수 재실행 → `FINAL-GATE-MATRIX.json`
- 입력(브리프 값과 sha256 일치·무수정):
  - R4-A `r4a-from-r3g.patch` — 7파일, 94,545 B, `5ccbda7470f39d37afba2d25de4f7d144c7bc8cc8ae6882d403dffe7d2c39e90`
  - R4-B `r4b-from-r3g.patch` — 4파일, 54,715 B, `3af82ef0ff14236cf3d184a8e3b66440b86db9f98c5bb61a10c40b32f4b659d0`
  - R3-G `cumulative-r3-from-head.patch` — 87파일, 1,481,114 B, `44122405f787fe047396cfcc0c7deb81c43d5f7debc6f1c233fdad625384364e`
- 산출물: `/workspace/downloads/d03-p2r4-g-final-integrated-20261229/` (자기 제외 비순환 `SHA256SUMS.txt`) · 대표 스크린샷 `/workspace/downloads/d03-r4g-admin-final.png`
- 샌드박스: 실 PostgreSQL **18.7** (`18.7-1.pgdg13+5`, PGDG/Debian 공식 인덱스 SHA256 대조 후 `dpkg-deb -x` 무루트 전개) **`127.0.0.1:55446`**, role/db `r4g_test`, 45테이블 리셋, 비루프백 egress preload 차단, 로컬 Chromium(headless shell 1148), 임시 루트 `/workspace/.tmp/d03_r4g`(완료 후 삭제·잔여 0·포트 FREE)

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| 통합 트리 | `p0`(HEAD archive, 1,440) → `r3g`(87) → `r4a`(7) → `r4b`(4). 전 단계 `git apply --check` rc 0, **텍스트 충돌 0 · 수동 병합 0**, R4-A↔R4-B 겹침 **0**. HEAD 대비 변경 **88파일**(R3 87 ∪ R4-A/B, 신규 1: `artifacts/api-server/test/d03-r4a-attribution-zc.test.mjs`) · 추적 **1,483파일** |
| 산출 패치 | **`r4-delta-from-r3g.patch`** 11파일 · 149,260 B · sha256 **`28960772716b230b6336eadb5a624e28a27d46cc760401e5e651dbb7857308be`** · **`cumulative-r4-from-head.patch`** 88파일 · 1,581,743 B · sha256 **`91e1613eb8786f1010fe2878ce71c0a69363c34608b1cad2108d8af36eb88c04`**. 깨끗한 R3-G 트리에 delta 직접 적용 → `diff -rq` **0줄** · 깨끗한 HEAD에 cumulative 적용 → **0줄** · 순차(r3→r4a→r4b) 적용 → **0줄** |
| 정적·빌드 | 루트 `tsc --build` · 루트/api/admin `tsc --noEmit` **전부 exit 0 (0B)** · api `node ./build.mjs` exit 0 (**192**파일 = 190 + R4-A `structured-align.mjs`/`.map`) · admin `vite build` exit 0 (**104**파일) |
| 결합 지문 (raw/정규화) | 소스 **1,483** `6f548b1a…`(first=final) · api dist **192** first raw `a9c2026a…` → 클린 재빌드 raw `38b7ccf7…`(스탬프 2토큰만; 정규화 192/192 일치) · admin dist **104** `c1dc047f…` · **결합 1,779파일**: first raw **`b2e95fb7c8f7d42bd80b9140dd9e32b489f50a00f76c9191b7e9b521cfc193a7`** = 정규화 **동일**, final raw **`5579b449203b4d2a6e3c85d2b642ec34119118a890064d64727d1c7f6a8623fb`** · `manifest-contract-check.json` **allPass** |
| 전체 `node --test` | 4분할 합계 **1,417 tests · 1,356 PASS · 59 FAIL · 2 SKIP** — 실패 59건 이름 집합 R3-G 기준선과 **diff 0**(신규 0 · 해소 0) |
| 실 PG18.7 `DB54` 51파일 | **372 tests · 319 PASS · 52 FAIL · 1 SKIP** · **`dart-template 72/72 PASS`** · 57014 **0** · deadlock **0** · ERROR 7(기존 fixture) — 파일별 카운트·실패 이름 multiset R3-G와 **완전 동일(diff 0)** |
| DB54 실패 시그니처 vs R3-G | 동명 52/52 중 **동일 50 · 변경 2** · 신규 0 · 해소 0. 변경 ① `admin-power-map-api` 대량 응답 시험 = R3-G가 이미 기록한 **비결정 실패 모드**(`100 vs 501`) ② **`admin-reports-api` 「원문 대조 추출값 정정은…」 = R3-G 200(deepEqual 불일치) → R4-G 400 `AMBIGUOUS_EXISTING_ITEM`** (R4-B 신원 기반 사본 병합; 기존 FAIL 시험의 실패 경로 변경 — §5.2) |
| 지정 회귀·기능 | **ZB·FB 22/22** · ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · 렌더 골든 **14/14 diff 0** · parser-root-cause 17/17 · parse-golden-corpus 3/4(기존 스냅샷 불일치 88건) · **ZC-01~18 18/18** · 골든63 **changedDocs 0 · changedFields 0** |
| 관리자·통합 | **W-01~16 16/16 (81/81)** · `r3b_verify` 22/22 (104/104) · `r2b_verify` 26/26 (111/111) · `F6` 51/51 · `F1` 76/76 · `unit-admin` **358/358** · Chromium **r4g_admin_browser 20/20** + **r3b_admin_browser 15/15** (비루프백 8건 abort · console error 0) |
| 변이 (전수 재실행) | **R4-A 15/15 KILLED + R4-B 7/7 KILLED — 22건 전부 최종 단일 트리에서 재실행**(대표 샘플 아님) · 전건 원복(소스 sha·정규화 dist) · 최종 원복 후 W 16/16 재확인 |
| 경계·정리 | `/workspace/dart` HEAD·tree·status **무변경** · 동결 증거 **54개 폴더 `sha256sum -c` FAILED 0** · PG 종료 · `postmaster.pid` 없음 · 포트 **55446 FREE** · `/workspace/.tmp/d03_r4g`(974,537,712 B ≈ 0.908 GiB) **삭제 완료** · 운영 DB·외부 수집·실발송·AI 호출·GitHub 쓰기 **0** |

---

## 1. 통합 트리·패치 계보

### 1.1 커밋 계보 (격리 트리 `/workspace/.tmp/d03_r4g/dart`, 작업 후 삭제)

| 순서 | 태그 | 커밋 | 내용 | 파일 |
|---:|---|---|---|---:|
| 0 | `p0` | `bdcda088a4acc289d778cd5a5b517af7c11f184e` | 제품 HEAD `2d06f523` 깨끗한 `git archive` | 1,440 |
| 1 | `r3g` | `8d572b91d8d3a0c6add57a41c850b83e170427e9` | `cumulative-r3-from-head.patch` (`44122405…`) | 87 |
| 2 | `r4a` | `1035fae65b7b67d33f63e5ecf1138150deb6cb9e` | `r4a-from-r3g.patch` (`5ccbda74…`) | 7 |
| 3 | `r4b` | `f0fb8a4aad143f3b15795b888a0e7f572fe6b8cd` | `r4b-from-r3g.patch` (`3af82ef0…`) | 4 |

- 전 단계 `git apply --check` rc 0 · 텍스트 충돌 0 · 수동 병합 0. 경고 1건 = R3-G 누적패치(input)의 EOF 빈 줄(white-space, 내용 무관 — R3-G와 동일).
- 겹침: R4-A 7파일 중 6파일은 R3-G가 이미 변경한 파일(R4-A는 R3-G 위에서 작성), R4-B 4파일(`routes/admin/{shared,reports,power-map}.ts`, `dart-admin/src/pages/reports/detail.tsx`) 모두 R3-G 변경 파일 → 무충돌 덮어 적용. **R4-A↔R4-B 겹침 0**.
- R4-B 4파일은 R4-B가 r3g worktree에서 작성·검증한 패치(`r4b-from-r3g.patch`)이며 통합 트리(r3g 태그 상태)에 그대로 `git apply` 됐다.
- HEAD 대비 유일 변경 **88파일** = R3 87 ∪ R4-A ∪ R4-B. R4가 새로 넣은 파일 1개: `artifacts/api-server/test/d03-r4a-attribution-zc.test.mjs`. 최종 추적 파일 **1,483**. 상세: `results/patch-verification.json`.

### 1.2 산출 패치

| 패치 | 기준 → 대상 | 파일 | 바이트 | sha256 | 검증 |
|---|---|---:|---:|---|---|
| **`r4-delta-from-r3g.patch`** | R3-G → **최종 R4-G** | **11** | 149,260 | **`28960772716b230b6336eadb5a624e28a27d46cc760401e5e651dbb7857308be`** | 깨끗한 R3-G 트리(HEAD archive + cumulative-r3)에 `git apply --check` rc 0 → 적용 → `diff -rq -x .git` **0줄** |
| **`cumulative-r4-from-head.patch`** | HEAD `2d06f523` → **최종 R4-G** | **88** | 1,581,743 | **`91e1613eb8786f1010fe2878ce71c0a69363c34608b1cad2108d8af36eb88c04`** | 깨끗한 HEAD에 `apply --check` rc 0 → 적용 → `diff -rq` **0줄** · 순차(r3→r4a→r4b) 적용 결과도 **0줄** |

- 비교 기록: 임시 트리 `verify/`의 diff 출력 3종(cumulative / delta-on-r3g / sequential) 전부 **0줄**(삭제 전 확인, 요약은 `results/patch-verification.json:cleanArchiveApplyVerification`).
- 빌드 산출물(dist·tsbuildinfo)은 아카이브에 없으므로 diff 비교 대상은 추적 파일 전체다.

---

## 2. 정적·빌드·지문

### 2.1 정적·빌드

| 항목 | 명령 | 결과 | 로그 |
|---|---|---|---:|
| 루트 tsc build | `tsc --build` | exit 0 (0B) | `logs/tsc-root-build.log` |
| 루트 tsc | `tsc -p tsconfig.json --noEmit` | exit 0 (0B) | `logs/tsc-root.log` |
| api tsc | `tsc -p tsconfig.json --noEmit` | exit 0 (0B) | `logs/tsc-api.log` |
| admin tsc | `tsc -p tsconfig.json --noEmit` | exit 0 (0B) | `logs/tsc-admin.log` |
| api build | `node ./build.mjs` | exit 0, dist **192**파일. 최초 `version=20261229-0828 commit=f0fb8a4 buildTime=2026-12-29T08:28:40+09:00` → 변이·원복 후 클린 재빌드 `20261229-0910 …09:10:19+09:00` | `logs/build-api.log`, `logs/build-api-final.log` |
| admin build | `vite build --config vite.config.ts` | exit 0, dist/public **104**파일 | `logs/build-admin.log`, `logs/build-admin-final.log` |

- api dist 192파일 = R3-G 190 + R4-A가 `build.mjs` 엔트리로 노출한 `parse/structured-align.ts` 산출물 2개(`structured-align.mjs`, `.map`).

### 2.2 지문 — raw ↔ 정규화(스탬프 2토큰) (`results/fingerprint-separation.json`, `results/fingerprints.json`, `results/manifest-contract-check.json`)

| 대상 | 파일 | 지문(매니페스트 sha256) | 매니페스트 |
|---|---:|---|---|
| 소스 트리 (`git ls-files`) | 1,483 | **`6f548b1a9d31be1450adbf9759d0208437cd77d189f845b6d5ebba11805bb5c1`** (최초=최종) | `results/source-files-{first,final}.sha256` |
| api dist 최초 빌드 raw | 192 | `a9c2026a50255d3f544b02c5da7177079c05ee676676f82ea7e0287d6eb7c56c` | `results/api-dist-files-first.sha256` |
| api dist 클린 재빌드 raw | 192 | `38b7ccf7bb19b7b0bc327dcf1003d3c8929c8f547054b288867d5f9d281072c2` | `results/api-dist-files-final.sha256` |
| admin dist | 104 | `c1dc047fc09e03b46dd4f2b6164c6628ba832c5b0c82c2cfefdd5b658f631a7d` (= 최초=최종) | `results/admin-dist-files-final.sha256` |
| **결합 raw 최초 빌드** | 1,779 | **`b2e95fb7c8f7d42bd80b9140dd9e32b489f50a00f76c9191b7e9b521cfc193a7`** | `results/final-single-fingerprint-first.manifest.sha256` |
| **결합 raw 클린 재빌드** | 1,779 | **`5579b449203b4d2a6e3c85d2b642ec34119118a890064d64727d1c7f6a8623fb`** | `results/final-single-fingerprint-final.manifest.sha256` |
| **결합 정규화(2토큰)** | 1,779 | **`b2e95fb7c8f7d42bd80b9140dd9e32b489f50a00f76c9191b7e9b521cfc193a7`** (= 최초 raw) | `results/final-single-fingerprint-normalized.manifest.sha256` |

- raw 차이는 **api dist 3파일**(`app.mjs`·`index.mjs`·`routes/health.mjs`)의 빌드 스탬프 2토큰(`version=YYYYMMDD-HHMM`, `buildTime=ISO8601+09:00`)뿐 — 정규화 후 **192/192 일치**, 결합 정규화 = 최초 raw. 최초·재빌드 모두 `commit=f0fb8a4`.
- 변이 전 클린 재빌드(09:04, combined `f1cd2f57…`)도 정규화 시 `b2e95fb7…`와 일치했다(§6 변이 실행 후 최종 트리에서 다시 클린 재빌드·지문 재기록).
- **`manifest-contract-check.json` (EXT-R3-01 계약, R4-C 문서 그대로)**: 세 결합 매니페스트 각각 1,779줄·211,348 B · `64hex␠␠path␤` 문법 · BOM/CR 0 · LF only · EOF LF 정확히 1개 · 경로 1,779 유일 · **전체 줄 바이트 오름차순** · 접두어 분포 `api-dist/ 192 · admin-dist/ 104 · 소스(무접두) 1,483` · 구성 매니페스트 3종으로 재구성한 결과가 결합 매니페스트와 바이트 동일 · 트리에서 독립 재해시한 결과 = final 매니페스트 · 정규화 재계산 = first raw — **allPass true, errors []**.
- 주의(EXT-R3-01 계약 §4.3): api dist 58파일은 빌드 트리 절대경로(`/workspace/.tmp/d03_r4g/dart/artifacts/api-server/dist`)를 문자열에 포함한다. 다른 경로에서 재빌드하면 그 58파일 raw 해시가 달라지므로, 타 경로 비교 시에는 경로 토큰 치환이 필요하다(기록값은 `/workspace/.tmp/d03_r4g/dart` 빌드 기준).
- 정규화 범위는 스탬프 2토큰만이며 가격·금액·수량·권한·게이트·분기·fixture·병합 로직·테스트 단언은 치환하지 않았다(`notNormalized`).
- 변경 88파일의 파일별 sha256·bytes: `results/fingerprints.json:changedSourceHashes`.

---

## 3. 전체 시험 (DB 비의존) 및 지정 회귀

### 3.1 전체 `node --test` — 4분할 (`logs/full-node-test-group_00..03.log`, `results/full-node-test-summary.json`)

- 정렬된 `test/*.test.mjs` 209파일을 연속 4분할(53/52/52/52), `DATABASE_URL` 미설정 + egress guard preload.
- **합계 1,417 tests · 1,356 PASS · 59 FAIL · 2 SKIP** (분할 합 297/476/369/275).
- 실패 59 시험명 집합이 R3-G 기준선(`d03-p2r3-g-final-integrated-20261229/results/full-node-test-fail-names.txt`)과 **완전 동일(diff 0)** → 신규 실패 **0**, 해소 0. R4-A 기준선(1,417/1,356/59/2)과도 동일.
- **특기 — `--test-force-exit` 금지**: 이 플래그를 주면 node v22.14.0이 `test/seq8500-improvements.test.mjs` 파일 중간의 **top-level `await import(...)` 가 끝나기 전에 프로세스를 종료**해 그 파일의 뒤쪽 5시험이 등록되지 않는다(19 → 14, 합계 1,412). 플래그 제거 후 19/19·1,417 복구. 증거: `logs/full-node-test-group_03.presplit-forceexit.log`(270 tests, 5 누락) vs `logs/full-node-test-group_03.log`(275). R3-G 보고의 1,399 역시 같은 이유로 이 파일의 19건이 모두 반영된 값이다.

### 3.2 지정 회귀 (`logs/designated-regressions.json`)

| 시험 | 결과 | 로그 |
|---|---:|---|
| `d03-r3a-attribution-fallback.test.mjs` (`ZB-01~16` + `FB-01~06`) | **22/22 PASS** | `logs/test-d03-r3a-attribution-fallback.log` |
| `d03-r2a-event-attribution.test.mjs` (`ZA-01~10`) | **10/10 PASS** | `logs/test-d03-r2a-event-attribution.log` |
| `d03-p2a-price-regression.test.mjs` (P2-A) | **18/18 PASS** | `logs/test-d03-p2a-price-regression.log` |
| `d03-r1b-price-conflict.test.mjs` (`PX-01~04`) | **4/4 PASS** | `logs/test-d03-r1b-price-conflict.log` |
| `d03-p2c-identity-evidence.test.mjs` (P2-C) | **36/36 PASS** | `logs/test-d03-p2c-identity-evidence.log` |
| `d03-p1d-structural-fixes.test.mjs` (P1-D) | **14/14 PASS** | `logs/test-d03-p1d-structural-fixes.log` |
| `d03-r1b-rc2-semantic.test.mjs` (R1-B) | **6/6 PASS** | `logs/test-d03-r1b-rc2-semantic.log` |
| `dart-golden.test.mjs` (렌더 골든) | **14/14 · diff 0** | `logs/test-dart-golden.log` |
| `parser-root-cause.test.mjs` | **17/17 PASS** | `logs/test-parser-root-cause.log` |
| `parse-golden-corpus.test.mjs` | 3/4 (exit 1) — 스냅샷 불일치 **88건**(기존, R1-G/R2-G/R3-A/R4-A와 동일) | `logs/test-parse-golden-corpus.log` |
| `d03-r4a-attribution-zc.test.mjs` (`ZC-01~18`) | **18/18 PASS** | `logs/zc-post.log`, `results/post-fix-zc.json` |

### 3.3 실공시 골든 63

- 63건 `parseDocumentZip`→`parseReportDocumentHtml` 필드별 해시: R3-G 기준선 대비 **changedDocs 0 · changedFields 0** (`logs/golden63.log`, `results/golden63-post.json`, `results/golden63-compare.json`).

---

## 4. 실 PG18.7(127.0.0.1:55446) 통합 검증

### 4.1 `DB54` 51파일 전체 (단일 PG 세션, 196.3s)

| 파일 | tests | PASS | FAIL | SKIP | `dart-template` | 신규 실패 |
|---:|---:|---:|---:|---:|---|---:|
| 51/51 | 372 | **319** | **52** | 1 | **72/72 PASS** | **0** (파일별 카운트·실패 이름 multiset R3-G와 diff 0) |

- PG 서버 로그(단일 세션): `57014` **0** · `deadlock` **0** · `ERROR` 7(테스트가 의도적으로 발생시킨 fixture 예외, R3-G와 동일).
- 증거: `results/db54-final/`(state.json·51 TAP 로그·postgres-server.log·last-run.json).

### 4.2 `W-01~16` (R4-B 관리자 신원 병합·이력 의미 분리) — **16/16 · 81/81** (`results/r4g-post-fix/`)

- 실 PG18.7 + 실 HTTP(`dist/app.mjs`) 동일 스크립트로 최종 트리에서 실행: 16/16 PASS · 81/81 단언 PASS · HTTP 54콜 · egress 0 · 2.2s.

### 4.3 `ZC-01~18` (R4-A 사건 귀속) — **18/18 PASS** (`results/post-fix-zc.json`, `logs/zc-post.log`)

### 4.4 `unit-admin` 전체 — **358/358 PASS** (`results/f1/unit-admin-postpatch/run_tsx_test.py.log`)

### 4.5 `r3b_verify` (V-01~08 · E-01~13) — **22/22 케이스 · 104/104 단언**, HTTP 56콜, egress 0 (`results/r3b-verify-postpatch/`)

### 4.6 `r2b_verify` (EXT-R1-07·03) — **26/26 케이스 · 111/111 단언**, HTTP 40콜, egress 0 (`results/r2b-api-postpatch/`)

### 4.7 `F6` 3경로 — **51/51 PASS** (reports 17 · pm-disclosure 17 · pm-backfill 17), HTTP 61콜, egress 0 (`results/f6-postpatch/`)

### 4.8 `F1` 7태그 — **76/76 PASS**

| 시나리오 | 태그 | 결과 | PG 57014 / deadlock / ERROR |
|---|---|---:|---|
| S1 최초 기동 후 첫 정정 | `f1-s1-startup-first` | **9/9** | 0 / 0 / 0 |
| S2 사전 초기화 완료 후 정정 | `f1-s2-preinit` | **11/11** | 1(의도 probe) / 0 / 1(의도) |
| S3 초기화 함수 멱등성 | `f1-s3-idempotency` | **14/14** | 0 / 0 / 0 |
| S4 두 관리자 정정 동시 | `f1-s4-concurrency` | **15/15** | 0 / 0 / 0 |
| S5 초기화 실패 시 업무데이터 무변경 | `f1-s5-initfail` | **9/9** | 0 / 0 / 2(의도 fixture 42501) |
| S5b 기동 경로 초기화 실패 | `f1-s5b-startup-initfail` | **6/6** | 0 / 0 / 6(의도 fixture 42501) |
| S6 정정 트랜잭션 실패 원복 | `f1-s6-rollback` | **12/12** | 0 / 0 / 2(의도 fixture 트리거) |
| **합계** | | **76/76 PASS** | **deadlock 0** |

- 증거: `results/f1/f1-s*/`(JSON·http.jsonl·postgres-server.log·summary.json).

### 4.9 Chromium 관리자 종단 (실 admin 빌드 104파일 + 실 `dist/app.mjs` + 실 PG18.7)

| 시험 | 결과 | 비루프백 abort | console error | 시간 | 증거 |
|---|---:|---:|---:|---:|---|
| `r4g_admin_browser` (R4-B: 이력 스냅샷 복원 W-11/12 + 백그라운드 재조회 409 W-10) | **20/20** | 8 | 0 | 92.3s | `results/r4g-admin-browser/` (png 4장) |
| `r3b_admin_browser` (R3-B: 구 클라이언트 초안·저장·409) | **15/15** | 8 | 0 | 92.2s | `results/r3b-admin-browser/` (png 2장) |

- 대표 스크린샷: 산출물 루트 `d03-r4g-admin-final.png` = `d03-r4b-admin-02-after-snapshot-restore.png`(복원 후 3건 이력 카드) — `downloads/d03-r4g-admin-final.png` 사본.

---

## 5. `DB54` 실패 시그니처 — R3-G 기준선 대비 (`results/db54-failure-signatures-vs-r3g.json`)

- 시그니처 정의: TAP 진단의 **error 블록 + code + operator** 정규화 텍스트의 sha256(R3-G 3way 스크립트와 같은 파서). 날짜 토큰(CSV 파일명)만 `<DATE>` 치환한 해시를 비교에 사용.

| 비교 (R4-G vs R3-G) | 신규 실패명 | 해소 | 동명·동일 시그니처 | 동명·시그니처 변경 | strict 동일 |
|---|---:|---:|---:|---:|---:|
| DB54 실패 11파일 · 52건 | **0** | 0 | **50 / 52** | **2** | 50 / 52 |

### 5.1 변경 ① `admin-power-map-api` 「세력지도 대량 응답은 근거 전문을 생략하고 선택 시 전체 근거를 복원한다」

- R4-G: `'유상증자 대량 근거 100' !== '유상증자 대량 근거 501'` (strictEqual).
- R3-G 최초 실행은 `assert.ok(edge)` 실패였으나, R3-G 보고서가 **같은 빌드 재실행에서 이 시험의 실패 모드가 두 가지로 오감**함을 이미 기록했다(`5fd1dcdb…(assert.ok(edge))` ↔ `3c813bee…(evidencePreviewTitle 100 vs 501)`, `EXT-R3-13` OPEN). R4-G는 후자의 모드가 나왔다 — **비결정 실패 모드(기존 기록과 동일 모드)**.

### 5.2 변경 ② `admin-reports-api` 「원문 대조 추출값 정정은 이전·수정값과 사유를 기록하고 세력지도 중복 자료에도 반영된다」 — **200 → 400 (원인 실측)**

- R3-G: HTTP **200** 후 `assert.deepEqual(correctedReport.extracted, correctedExtracted)` 실패(`lowestAdjustmentPrice: null` 추가).
- R4-G: HTTP **400**, 응답 본문(실측, `results/probe-admin-reports/response-body.txt`):
  `{"error":"업무 신원 기반 배열 병합 불가(AMBIGUOUS_EXISTING_ITEM): 세력지도 사본(dart_power_map_disclosures): recipientDetails: 편집 기준선에 없던 항목(name:테스트인수인)이 저장 원본에 이미 있어 신규 항목인지 변경인지 확정할 수 없습니다","amountStatusIssues":[]}`
- 경로: 이 시험은 **구 클라이언트 경로**(`previousVersion` 없음). 보고서 저장 원본 `{fundingAmount:"2000000000"}`에는 `recipientDetails`가 없다 → 표시 기준선에도 없다. 그런데 시험이 넣은 세력지도 **사본**에는 `recipientDetails:[{name:"테스트 인수인",…}]` 가 이미 존재. 초안이 같은 이름의 대상자 행을 추가하자 **R4-B의 신원 기반 사본 병합(`updatePowerMapExtraction` → `mergeIdentifiedArray`)** 이 "기준선에 없던 신원이 저장 사본에 이미 있다"로 보고 **AMBIGUOUS_EXISTING_ITEM → 400** 으로 거절했다.
- 의미: R3-G까지는 이름 사전 병합으로 200을 돌려주며 사본의 `identityEvidence`를 초안 행에 섞어 넣었다(구 시험은 그 보존을 단언). R4-B가 W-05/W-06에서 의도한 "같은 이름·다른 물리 키 혼합 금지"의 결과로 이 레거시 시나리오는 **명시적 거부**로 바뀐 것이다. 시험 자체는 HEAD부터 계속 FAIL인 **비게이트 기존 11파일** 소속이며, **실패 이름은 동일(신규 실패 0)**, 실패 시그니처만 바뀌었다.
- 판단: 승인된 R4-B 계약(EXT-R3-06·08)의 의도된 결과로 보이나, **구 클라이언트가 "보고서에 없던 recipientDetails를 추가하는" 경우 세력지도 사본에 같은 이름 행이 있으면 400** 이 된다는 점은 R4-B 보고서 §2.1의 일반 서술(“기준선에 없으면 신규 항목”)과 다른 경계다. 외부 감사(v8.35)가 이 legacy 호환 경계를 재검토할 수 있도록 사실과 응답 본문을 그대로 남긴다. (제품·시험·픽스처는 수정하지 않았다.)

---

## 6. 변이 — 최종 단일 트리에서 **전수 재실행** (R4-A 15 + R4-B 7 = 22건)

> 브리프의 선택지(대표 샘플 각 2건 / 동일 소스 SHA 연결) 중 **어느 쪽도 아닌 전수 22건 재실행**을 택했다 — 최종 통합 트리에서 실제로 • R4-A 15건(약 98s) • R4-B 7건(약 74s) 모두를 돌릴 수 있었다.

| 세트 | 등록 | KILLED | SURVIVED | 비적용 | 원복 |
|---|---:|---:|---:|---:|---|
| R4-A (`MUT-R4A-01~15`) | 15 | **15** | 0 | 0 | sourceRestored true · distRestored true (정규화 192파일) |
| R4-B (`R4B-MUT-01~07`) | 7 | **7** | 0 | 0 | 7/7 restoreOk · allRestored true · 최종 원복 후 W 16/16 (81/81) · sourceMatchesBaseline true |

- R4-A 검출: MUT-R4A-01 ZC-01·02·03(외 14 ZC-01…) · 02 ZC-01 · 03 ZC-04 · 04 ZC-09 · 05 ZC-06 · 06 ZC-07 · 07 ZC-08 · 08 ZC-11 · 09 ZC-12 · 10 ZC-13 · 11 ZC-14 · 12 ZC-15 · 13 ZC-16 · 14 ZC-17 · 15 PR-Conflict(P2-A). 앵커 15/15 `count==1` 그대로 성립.
- R4-B 검출: R4B-MUT-01 W-01·02·04·06 · 02 W-07 · 03 W-08 · 04 W-11·12 · 05 W-11·12 · 06 W-15 · 07 W-05. 앵커 7/7 성립.
- 증거: `results/mutations-r4a.json` · `results/mutations-r4b.json` · `results/mutations-r4b/` · `results/mut-R4B-MUT-0*/` · `results/mut-baseline/` · `results/mut-final-restored/` · `logs/mut-r4a-r4g.log` · `logs/mut-r4b-r4g.log` · `logs/mut-*.log`.
- 변이 후 api dist 재빌드 → 최종 트리에서 다시 클린 재빌드(`build-api-final.log` 09:10)하고 지문을 재기록했다(정규화 = first raw `b2e95fb7…`).

---

## 7. 최종 게이트 매트릭스 — `FINAL-GATE-MATRIX.json` (`G01`~`G24` 전 항목 PASS)

| 게이트 | 기대 | 판정 |
|---|---|---:|
| G01 패치 적용 순서 | 무충돌·텍스트 충돌 0 | PASS |
| G02 산출 패치 | delta 11 · cumulative 88 · clean apply diff 0 | PASS |
| G03 tsc ×4 | exit 0 (0B) | PASS |
| G04 build api/admin | exit 0 · 192/104 | PASS |
| G05 지문 raw/정규화 + 계약 | first raw=정규화 `b2e95fb7…` · final `5579b449…` · contract allPass | PASS |
| G06 전체 node --test | 1,417 · 신규 실패 0 · 이름 diff 0 | PASS |
| G07 ZB+FB | 22/22 | PASS |
| G08 ZA | 10/10 | PASS |
| G09 지정 회귀 | 18·4·36·14·6 | PASS |
| G10 렌더 골든 | 14/14 diff 0 | PASS |
| G11 골든63 | changedDocs 0 | PASS |
| G12 parser-root-cause | 17/17 | PASS |
| G13 DB54 (실 PG18.7) | 319P/52F/1S · dart-template 72/72 · 신규 0 · 57014 0 · deadlock 0 | PASS |
| G14 unit-admin | 358/358 | PASS |
| G15 W-01~16 | 16/16 · 81/81 | PASS |
| G16 ZC-01~18 | 18/18 | PASS |
| G17 r3b_verify | 22/22 · 104/104 | PASS |
| G18 r2b_verify | 26/26 · 111/111 | PASS |
| G19 F6 | 51/51 | PASS |
| G20 F1 | 76/76 · deadlock 0 | PASS |
| G21 Chromium 관리자 | r4g 20/20 + r3b 15/15 · 대표 스크린샷 | PASS |
| G22 변이 전수 재실행 | R4-A 15/15 + R4-B 7/7 · 원복 | PASS |
| G23 DB54 실패 시그니처 vs R3-G | 신규 0 · 동일 50 · 변경 2(§5 투명 기재) | PASS |
| G24 경계·정리 | repo 무변경 · 동결 54폴더 OK · PG stop · 포트 FREE · tmp 삭제 | PASS |

---

## 8. 경계·정리·자원 (`results/boundary-check.json`, `results/resource-accounting-pre-cleanup.json`, `results/resource-and-cleanup.json`)

- **제품 저장소 `/workspace/dart`**: HEAD `2d06f523…` · tree `95eee996…` · `git status --porcelain` = `?? BLOCKED.md`, `?? reports/` — 작업 전후 동일, 쓰기·커밋·푸시·PR 0.
- **동결 증거**: `downloads/d03-*` 중 `SHA256SUMS.txt` 보유 **54개 폴더** 전수 `sha256sum -c` → **전부 rc 0 · FAILED 0** (`logs/frozen-evidence-verify.txt`). R3/R4-A/B/C 폴더 바이트 무수정.
- **입력 패치 3종 sha256**: 브리프 값과 일치, 수정 0 (`logs/input-patch-sha256.txt`).
- **외부·운영**: 운영 DB 접속 0 · 외부 수집 0 · 실 텔레그램 발송 0 · AI 호출 0 · GitHub push/PR 0. 모든 Node 시험/HTTP preload egress guard(비루프백 ENETUNREACH), Chromium 비루프백 8건 abort. 외부 통신은 PG18.7 공식 PGDG/Debian 패키지 인덱스·.deb 다운로드(SHA256 대조)뿐. **IAAS 자료·코드 혼합 0**.
- **자원(삭제 전 실측)**: 임시 루트 총 **974,537,712 B (≈ 0.908 GiB)** — dart 사본 트리 669,350,978 B(node_modules 복사 포함) · pgsetup(sysroot+.deb) 104,464,161 B · pgdata 97,143,951 B · verify 아카이브 사본 82,300,925 B · results 12,020,367 B · run 7,164,209 B · f1out 987,542 B · logs 625,921 B · scripts 474,236 B · tmp 5,422 B. 삭제 후 MemAvailable 2.95 GB · 디스크 여유 241.5 GB.
- **정리**: 모든 PG 실행 `pg_ctl -m fast stop` rc 0 · 삭제 전 `postmaster.pid` 없음 · 최종 포트 **55446 FREE** · `/workspace/.tmp/d03_r4g` **삭제 완료**(잔여 0).

---

## 9. 산출물 목록 (자기 제외 비순환 `SHA256SUMS.txt`)

```
downloads/d03-p2r4-g-final-integrated-20261229/
  00-R4G-INTEGRATED-REPORT.md            (본 보고서)
  FINAL-GATE-MATRIX.json                  (G01~G24)
  r4-delta-from-r3g.patch                 (11파일, 149,260 B, 28960772…)
  cumulative-r4-from-head.patch           (88파일, 1,581,743 B, 91e1613e…)
  d03-r4g-admin-final.png                 (Chromium 실 렌더 대표 스크린샷, downloads/ 루트에도 사본)
  results/
    patch-verification.json · fingerprints.json · fingerprint-separation.json · manifest-contract-check.json
    boundary-check.json · resource-accounting-pre-cleanup.json · resource-and-cleanup.json · resource-samples.jsonl
    source-files-{first,final}.sha256 · api-dist-files-{first,final}.sha256 · admin-dist-files-{first,final}.sha256
    final-single-fingerprint-{first,final,normalized}.manifest.sha256
    full-node-test-summary.json · full-node-test-fail-names.txt
    post-fix-zc.json · golden63-post.json · golden63-compare.json
    mutations-r4a.json · mutations-r4b.json · mutations-r4b/ · mut-baseline/ · mut-final-restored/ · mut-R4B-MUT-01…07/
    db54-final/ (51 TAP 로그·state.json·postgres-server.log·last-run.json)
    db54-failure-signatures-vs-r3g.json · probe-admin-reports/ (response-body.txt + 로그)
    r4g-post-fix/ · r4g-admin-browser/ (png 4장) · r3b-admin-browser/ (png 2장) · r3b-verify-postpatch/ · r2b-api-postpatch/ · f6-postpatch/
    f1/ (f1-s1…s6·s5b·unit-admin-postpatch + resource-samples.jsonl)
  logs/
    tsc-root-build/root/api/admin · build-api(-final) · build-admin(-final) · designated-regressions.json
    test-d03-r3a-attribution-fallback … test-parser-root-cause · test-parse-golden-corpus · zc-post.log · golden63.log
    full-node-test-group_00..03(.log/.meta.txt) · full-node-test-group_03.presplit-forceexit.log(--test-force-exit 누락 증거)
    apply-check-{r3,r4a,r4b}.log · input-patch-sha256.txt · output-patch-sha256.txt · p0/r3g/r4a/r4b-commit.txt
    frozen-evidence-verify.txt · fp-first.json · fp-final.json · fp-separation.out · setup_pg.log · initdb.log
    f1-*-run.log · r4g-*-run.log (각 runner stdout) · mut-r4a-r4g.log · mut-r4b-r4g.log · mut-*.log
  scripts/
    s1_apply.sh · s2_patches.sh · setup_pg.py · fp_util_r3g.py · make_fp_separation_r3g.py · manifest_contract_check_r4g.py
    build_meta_r4g.py · mk_matrix_r4g.py · db54_signature_compare_r4g.py · run_full_tests.sh · run_f1_all.sh
    r4g_pg.py · r4g_run.py · r4g_f1_pg.py · r4g_verify.mjs · r4g_admin_browser.mjs · run_r4g_mutations.py · run_r4a_mutations.py · r4a_repro.mjs
    r3b_verify.mjs · r2b_verify.mjs · f6_*.mjs · r3b_admin_browser.mjs · golden63_hashes.mjs · run_designated_r3g.py · f1/ · db54-files.txt 외
  SHA256SUMS.txt                           (자기 제외 비순환, sha256sum -c 전원 OK)
```

---

## 10. 한계·잔여·특기사항

1. **DB54 실패 시그니처 변경 1건이 R4-B의 행동 변경이다(§5.2)** — `admin-reports-api` 구 클라이언트 경로에서 "보고서 저장 원본에 없던 recipientDetails를 추가하고 세력지도 사본에 같은 이름 행이 있을 때" 400 `AMBIGUOUS_EXISTING_ITEM`. 기존 FAIL 시험이 더 이른 지점에서 400으로 실패한다. 외부 감사 재검토 대상으로 남긴다(제품·시험·픽스처 수정 없음).
2. **`--test-force-exit` 사용 금지(§3.1)** — node v22.14.0에서 파일 중간 top-level await import가 있는 시험 파일의 뒷부분을 누락시킨다(1,412 → 1,417). 이번 실행은 플래그 없이 4분할.
3. **지문의 경로 의존성** — api dist 58파일에 빌드 트리 절대경로가 들어간다(EXT-R3-01 §4.3). 기록값은 `/workspace/.tmp/d03_r4g/dart` 빌드 기준이며, 타 경로 대조 시 경로 토큰 치환이 필요하다.
4. **기존 상태 승계**: `parse-golden-corpus` 스냅샷 불일치 88건·3/4, T3 legacy 호환/재현 false 등은 R3-G와 같은 기존 상태이며 변경하지 않았다(T3는 이번 라운드의 브리프 항목이 아니다).
5. **R4-A가 관찰한 범위 밖 기존 동작**(structured.newShares/fundingAmount 리더가 정정 열 반전·비고 열 표에서 다른 값을 쓰는 건), **R4-B 한계**(구 클라이언트 경로 등)는 각 보고서 §4·§9 그대로 남는다.
6. **운영 반영 없음** — 제품 저장소·GitHub·CI·배포·운영 DB는 건드리지 않았다. 채택·업로드는 완료 보고 후 별도 단계.
