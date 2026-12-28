# 🧩 D-03 P2-R3-G — 최종 단일 지문 통합 · 실 PG18.7/DB54 · 변이 계보 전수(88+17) · 실패 시그니처 3기준선 비교 보고서

- 작성: 2026-12-29 (Asia/Seoul)
- 승인 근거: 사용자 승인 `#176277` (D-03 P2-R3 병렬 보완) — 외부 독립 기술감사 **v8.33** `EXT-R2-10` · `EXT-R2-11` · `EXT-R2-12` · `EXT-R2-M02`
- 범위: 제품 HEAD `2d06f5234018261301610ca72474a69fda299223` 깨끗한 아카이브 위에 **R2-G 누적패치(80파일) → R3-A(11파일) → R3-B(13파일)** 무충돌 통합 → 단일 최종 후보 트리에서 전체 게이트 실측 → `FINAL-GATE-MATRIX.json`
- 기준선: 제품 저장소 `/workspace/dart` HEAD **`2d06f5234018261301610ca72474a69fda299223`** (tree `95eee996c889d0c798efe51148efaf2d13bf49b8`) — 영구 읽기 전용, 작업 전후 **무변경**
- 산출물: `/workspace/downloads/d03-p2r3-g-final-integrated-20261229/` (자기 제외 비순환 `SHA256SUMS.txt`) · 스크린샷 `/workspace/downloads/d03-r3g-admin-final.png`
- 샌드박스: 실 PostgreSQL **18.7** (`18.7-1.pgdg13+5`, PGDG·Debian 공식 인덱스 SHA256 대조 후 `dpkg-deb -x` 무루트 전개), **`127.0.0.1:55444`**, role/db `r3g_test`, 45테이블 리셋, 비루프백 egress preload 차단, 로컬 Chromium(headless shell 1148), 임시 루트 `/workspace/.tmp/d03_r3g`(완료 후 삭제·잔여 0·포트 FREE)

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| 통합 트리 | 제품 HEAD 깨끗한 `git archive`(1,440파일) → R2-G 누적패치(80) → R3-A(11) → R3-B(13). 전 단계 `git apply --check` rc 0, **텍스트 충돌 0 · 수동 병합 0**, R3-A↔R3-B 겹침 0. 최종 변경 **87파일**(R2-G 80 ∪ R3-A ∪ R3-B, 신규 3파일) · 추적 **1,482파일** |
| 산출 패치 | `cumulative-r3-from-head.patch`(**87파일**, 1,481,114 B, sha256 **`44122405…`**) · `r3-delta-from-r2g.patch`(**24파일**, 122,176 B, sha256 **`76980987…`**) — 깨끗한 HEAD·R2-G 아카이브 `git apply --check` OK → 적용 후 추적 파일 내용 diff 0 |
| 정적·빌드 | 루트 `tsc --build` · 루트/api/admin `tsc --noEmit` **전부 exit 0 (0B)** · api `node ./build.mjs` **exit 0**(dist **190**파일) · admin `vite build` **exit 0**(dist/public **104**파일) |
| 최종 단일 지문(raw/정규화 분리) | **raw 최초 `77e43408…`** / **raw 클린 재빌드 `d9f8c128…`** / **정규화(스탬프 2토큰) `77e43408…` = 최초 raw와 일치**(1,776파일 = 소스 1,482 + api dist 190 + admin dist 104). 소스 지문 `4ffbf7be…` · api dist 최초 `a3e9f043…` → 최종 `bb7f79c6…` · admin dist `8a77ed40…`(R3-B 값과 동일) |
| 전체 `node --test` | **1,399 tests · 1,338 PASS · 59 FAIL · 2 SKIP**(152s) — 실패 시험명 59건이 R3-A/R2-G 기준선과 **완전 동일(diff 0)**, 신규 실패 0 |
| 실 PG18.7 `DB54` 51파일 | **372 tests · 319 PASS · 52 FAIL · 1 SKIP** · **`dart-template 72/72 PASS`** · 57014 0 · deadlock 0 · ERROR 7(기존 fixture 예외). 실패 이름·파일별 카운트가 R2-G·R1-G 기준선과 **완전 동일(diff 0)** |
| `unit-admin` | `DATABASE_URL`=격리 PG18.7 → **358/358 PASS** (5.4s) |
| 지정 회귀 | **ZB-01~16 + FB-01~06 22/22** · ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · 렌더 골든 **14/14 diff 0** · 실공시 골든63 **changedDocs 0 · changedFields 0** · parser-root-cause **17/17** · parse-golden-corpus 3/4(기존 스냅샷 불일치 88건 동일) |
| `V-01~08` · `EXT-R2-08` | `r3b_verify` **22/22 케이스 · 104/104 단언 PASS** · HTTP 56콜 · egress 0 |
| `R2-B` API 회귀 | `r2b_verify` **26/26 케이스 · 111/111 단언 PASS** · HTTP 40콜 · egress 0 |
| `F6` 3경로 | **51/51 PASS** (17/17 · 17/17 · 17/17), HTTP 61콜, egress 0 |
| `F1` 7태그 | **76/76 PASS** — S1 9 · S2 11 · S3 14 · S4 15 · S5 9 · S5b 6 · S6 12. `57014` 1건(=S2 의도 probe)·deadlock **0**·ERROR 11(전부 의도 주입 fixture) |
| Chromium 관리자 종단 | **15/15 PASS** · 비루프백 요청 8건 abort · console error 0 · 스크린샷 2장(대표 1장 `downloads/d03-r3g-admin-final.png`) |
| `T3` | 합성 **84/84 PASS**(v225·v226) · 음성 **7/7 verified** · 지문 게이트 **PASS** · legacy 비교기 호환 **false**·legacy 재현 **false**(290→185, -105 문서 `20260513000874`) — 기존 분리 사실 유지 |
| 변이 계보 **105건**(기존 88 + R3-A 10 + R3-B 7) | **KILLED 102 · SURVIVED 1(`M7`) · BASELINE_FAIL 2(`M1`,`M18`)** · 원복(소스 sha·정규화 dist 지문) 전건 일치. R3-A/R3-B 신규 17건은 **17/17 KILLED**. 비정상 3건은 R2-A/R3-A 귀속 규칙 변경으로 동결 v2.2.5 픽스처의 기준선이 성립하지 않게 된 것(§5.3 실측 증거) |
| `DB54` 실패 시그니처 3기준선(HEAD / R1-G·R2-C / R3-G) | R3-G vs R1-G(날짜토큰 정규화): 신규 0 · 해소 0 · **동명 동시그니처 52/52 · 변경 0**. R3-G vs HEAD: 신규 0 · 해소 1 · 동일 51 · 변경 1(기존 R2-C 규명 건). strict 해시 차이 2건은 날짜 토큰·비결정적 실패 모드로 실측 확인(§6) |
| 경계·정리 | `/workspace/dart` HEAD·tree·status 무변경 · 동결 증거 **49개 폴더 `sha256sum -c` FAILED 0** · 입력 패치 sha256 브리프 값 일치·무수정 · PG 종료 rc 0 · `postmaster.pid` 없음 · 포트 **55444 FREE** · `/workspace/.tmp/d03_r3g`(1.06 GiB) 삭제 확인(잔여 0) · 운영 DB/외부 수집/실발송/AI 호출/GitHub 업로드 0 |

---

## 1. 통합 트리·패치 계보

### 1.1 커밋 계보 (격리 트리 `/workspace/.tmp/d03_r3g/dart`, 작업 후 삭제)

| 순서 | 태그 | 커밋 | 내용 | 파일 |
|---:|---|---|---|---:|
| 0 | `p0` | `1efbc60` | 제품 HEAD `2d06f523` 깨끗한 `git archive` | 1,440 |
| 1 | `r2g` | `3a015fe` | `cumulative-r2-from-head.patch` (sha256 `df9b8107…`) | 80 |
| 2 | `r3a` | `77f6776` | `r3a-from-r2g.patch` (sha256 `41bb0385…`) | 11 |
| 3 | `r3b` | `32c3afa` | `r3b-from-r2g.patch` (sha256 `e1274b65…`) | 13 |

- 전 단계 `git apply --check` rc 0, 텍스트 충돌 0 · 수동 병합 0. 경고 1건 = R2-G 누적패치 EOF 빈 줄(white-space, 내용 무관 — R2-G와 동일).
- 겹침: R3-A 11파일 중 9파일은 R2-G가 이미 변경한 파일(R3-A가 R2-G 위에서 작성), R3-B 13파일 중 8파일도 R2-G 변경 파일 → 무충돌 덮어 적용. **R3-A↔R3-B 겹침 0**.
- 제품 HEAD 대비 유일 변경 **87파일** = R2-G 80 ∪ R3-A ∪ R3-B, R3가 새로 넣은 파일 3개: `artifacts/api-server/test/d03-r3a-attribution-fallback.test.mjs`, `lib/api-zod/src/generated/types/{report,powerMap}ExtractionCorrectionInputPreviousVersion.ts`. 최종 추적 파일 **1,482**. 상세: `results/patch-verification.json`.

### 1.2 산출 패치

| 패치 | 기준 → 대상 | 파일 | 바이트 | sha256 | 검증 |
|---|---|---:|---:|---|---|
| **`cumulative-r3-from-head.patch`** | HEAD `2d06f523` → **최종 R3-G** | **87** | 1,481,114 | **`44122405f787fe047396cfcc0c7deb81c43d5f7debc6f1c233fdad625384364e`** | clean HEAD `apply --check` OK → apply 후 추적 파일 1,482건 내용 diff 0 |
| **`r3-delta-from-r2g.patch`** | R2-G → **최종 R3-G** | **24** | 122,176 | **`7698098748f1148a32df1e8953a89164f8d6f1e6a27d2626964bb716d85585d6`** | clean R2-G `apply --check` OK(2개 사본에서 확인) → apply 후 추적 파일 내용 diff 0 |

- 순차 적용(r2 → r3a → r3b) 검증도 동일: 깨끗한 HEAD 아카이브에 세 패치를 차례로 적용한 결과가 최종 트리와 추적 파일 내용 전건 일치.
- 빌드 산출물(dist·tsbuildinfo)은 아카이브 diff 비교에서 제외(추적 파일 content diff 0).

---

## 2. 정적·빌드·지문

### 2.1 정적·빌드

| 항목 | 명령 | 결과 | 로그 |
|---|---|---|---:|
| 루트 tsc build | `tsc --build` | exit 0 (0B) | `logs/tsc-root-build.log` |
| 루트 tsc | `tsc -p tsconfig.json --noEmit` | exit 0 (0B) | `logs/tsc-root.log` |
| api tsc | `tsc -p tsconfig.json --noEmit` | exit 0 (0B) | `logs/tsc-api.log` |
| admin tsc | `tsc -p tsconfig.json --noEmit` | exit 0 (0B) | `logs/tsc-admin.log` |
| api build | `node ./build.mjs` | exit 0, dist **190**파일 · 최초 `version=20261229-0129 commit=32c3afa buildTime=2026-12-29T01:29:04+09:00` / 클린 재빌드 `20261229-0213 …02:13:02` | `logs/build-api.log`, `logs/build-api-final.log` |
| admin build | `vite build --config vite.config.ts` | exit 0, dist/public **104**파일 | `logs/build-admin.log`, `logs/build-admin-final.log` |

### 2.2 지문 — raw ↔ 정규화(스탬프 2토큰) 분리 (`results/fingerprints.json`, `results/fingerprint-separation.json`)

| 대상 | 파일 | 지문(매니페스트 sha256) | 매니페스트 |
|---|---:|---|---|
| 소스 트리 (`git ls-files`) | 1,482 | **`4ffbf7bef118711236b053cf67562e4d351bcbe70db7a7820544d540575caf16`** (최초=최종) | `results/source-files-{first,final}.sha256` |
| api dist 최초 빌드 raw | 190 | `a3e9f043873d51f42ef324e6caafc65c715b8b7d6d3edd2fdc00921ff3340eb1` | `results/api-dist-files-first.sha256` |
| api dist 클린 재빌드 raw | 190 | `bb7f79c60618421dfb63e03a96be8e3a3a9b829608d13f4d61b8815c3c960087` | `results/api-dist-files-final.sha256` |
| admin dist | 104 | `8a77ed4058f6d445d995b9609e1bce146c45b2bc62478ab5829f96a378032d79` (= R3-B 값) | `results/admin-dist-files-final.sha256` |
| **결합 raw 최초 빌드** | 1,776 | **`77e434086f9e2059f57ed18c6406754b2a1ba8d4392f6f503fdd362bed3634d5`** | `results/final-single-fingerprint-first.manifest.sha256` |
| **결합 raw 클린 재빌드** | 1,776 | **`d9f8c1289b80de6fea499683d3889847bcebc2abea0f268c604b15cc80c54d30`** | `results/final-single-fingerprint-final.manifest.sha256` |
| **결합 정규화(2토큰)** | 1,776 | **`77e434086f9e2059f57ed18c6406754b2a1ba8d4392f6f503fdd362bed3634d5`** (= 최초 raw) | `results/final-single-fingerprint-normalized.manifest.sha256` |

- raw 차이는 **api dist 3파일**(`app.mjs`·`index.mjs`·`routes/health.mjs`)의 빌드 스탬프 2토큰(`version=YYYYMMDD-HHMM`, `buildTime=ISO8601+09:00`)뿐 — 정규화 후 **190/190 파일 일치**, 결합 정규화 = 최초 raw. 최초·재빌드 `commit=32c3afa` 동일. admin dist·소스는 최초/재빌드 바이트 동일.
- 정규화 대상은 스탬프 2토큰만이며 가격·금액·수량·권한·게이트·분기·fixture·병합 로직·테스트 단언은 치환하지 않았다(`notNormalized`).
- 변경 87파일의 파일별 sha256·bytes: `results/fingerprints.json:changedSourceHashes`.

---

## 3. 전체 시험 (DB 비의존) 및 지정 회귀

### 3.1 전체 `node --test` (DATABASE_URL 미설정·egress 차단)

- **1,399 tests · 1,338 PASS · 59 FAIL · 2 SKIP** (152.1s, exit 1) — `logs/full-node-test.log` · `results/full-node-test-fail-names.txt`.
- 실패 59 시험명 집합이 R3-A 보고 기준선(`d03-p2r3-a-…/logs/final-fail-names.txt`)·R2-G 기준선과 **완전 동일(diff 0)** → 신규 실패 **0**.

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
| `parse-golden-corpus.test.mjs` | 3/4 (exit 1) — 스냅샷 불일치 **88건**(기존, R1-G/R2-G/R3-A와 동일) | `logs/test-parse-golden-corpus.log` |

### 3.3 실공시 골든 63

- 63건 `parseReportDocumentZip`→`parseReportDocumentHtml` 필드별 해시: R2-G 기준선 대비 **changedDocs 0 · changedFields 0** (`logs/golden63-post.json`, `results/golden63-compare.json`).

---

## 4. 실 PG18.7(127.0.0.1:55444) 통합 검증

### 4.1 `DB54` 51파일 전체 (단일 PG 세션, 175.9s)

| 파일 | tests | PASS | FAIL | SKIP | `dart-template` | 신규 실패 |
|---:|---:|---:|---:|---:|---|---:|
| 51/51 | 372 | **319** | **52** | 1 | **72/72 PASS** | **0** (실패 이름·파일별 카운트 R1-G·R2-G와 diff 0) |

- PG 서버 로그(단일 세션): `57014` **0** · `deadlock` **0** · `ERROR` 7(테스트가 의도적으로 발생시킨 fixture 예외, R1-G/R2-G와 동일). 증거: `results/db54-final/`(state.json·51 TAP 로그·postgres-server.log·last-run.json).

### 4.2 `unit-admin` 전체

- `DATABASE_URL`=격리 PG18.7 → **358/358 PASS**(5.4s, `power-map-person-context-key` 6/6 포함) — `results/f1/unit-admin-postpatch/`(f1out).

### 4.3 `EXT-R2-07`·`EXT-R2-08` — `r3b_verify` (V-01~08 · E-01~13)

- **22/22 케이스 · 104/104 단언 PASS**, HTTP 56콜, egress 0, 1.8s — `results/r3b-postpatch/r3b-verify.json`.

### 4.4 `EXT-R1-07`·`EXT-R1-03` — `r2b_verify` 회귀

- **26/26 케이스 · 111/111 단언 PASS**, HTTP 40콜, egress 0, 0.8s — `results/r2b-api-postpatch/r2b-api.json`.

### 4.5 `F6` 3경로 (R1-A)

- `F6-01~16 × {reports, power-map(disclosure), power-map(backfill)}` 48 + `F6-X`×3 = **51/51 PASS**(17/17 · 17/17 · 17/17), HTTP 61콜, egress 0, 3.8s — `results/f6-postpatch/`.

### 4.6 `F1` 7태그 (6시나리오)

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

### 4.7 Chromium 관리자 종단 (실 admin 빌드 104파일 + 실 `dist/app.mjs` + 실 PG18.7)

- **15/15 PASS**, 91.9s, 비루프백 요청 8건 abort(외부 폰트 CSS), console error 0 — `results/r3b-admin-browser/r3b-admin-browser.json`.
- 실측: 편집기 초안은 표시 정규화 객체(`lowestAdjustmentPrice: null`)로 시작 → 저장 시 `previousExtracted`(표시 기준선)·`previousVersion`(저장 원본, 키 누락)·`extracted` 분리 전송 → HTTP 200, 정본·사본에 키/파생 역유입 0, 이력 1 → 편집 중 타 경로 변경 시 HTTP 409·안내 토스트·DB 타 경로 값 유지.
- 스크린샷 2장(`results/r3b-admin-browser/`): `d03-r3b-admin-01-editor-legacy-draft.png` · `d03-r3b-admin-02-after-save-editor.png`(대표 1장은 산출물 루트 `d03-r3g-admin-final.png`, `downloads/d03-r3g-admin-final.png`).

### 4.8 `T3` (EXT-R1-09 분리 유지)

- **T3-SYNTHETIC 84/84 PASS**(양 역할 v225·v226, `executionGate 0 · accuracyVerdict PASS · formalAcceptance true · completeTargetCoverage true`) · **T3-NEGATIVE 7/7 verified** · **T3-FINGERPRINT-GATE PASS**(v225 핀 ok · v226=R3-G 핀 `9c06c3b1…` ok · 키트의 v225 전용 상수 거부 BASELINE_SHA_MISMATCH(3) · 변조 사본 거부 · 사후 지문 재확인 ok).
- **T3-LEGACY-COMPARATOR-COMPATIBILITY false**(290/290 `kind:null`, 키트 `changeKind` vs 비교기 `kind/change/type`) · **T3-LEGACY-GOLDEN-REPRODUCTION false**(43문서·290→185, -105는 문서 1건 `20260513000874` 후보 드리프트; 중첩 키 변경 `20260402002912` `treasuryBondSale.corporateEntities` 제거 5키) — R2-C의 분리 사실 그대로.
- 증거: `results/t3/evidence/` · `results/t3/t3-legacy-comparator-separation.json` · `logs/t3-crosscheck.log` · `logs/t3-legacy-analysis.log`.

---

## 5. 변이 계보 전수 — **105건** (기존 88 + R3-A 10 + R3-B 7)

전문: **`results/mutation-lineage-105-summary.json`**(건별 verdict·원복·비정상 사유) · 각 러너 원문 결과는 `results/mutations/`·`results/p2c-mutations/`·`results/r1a-mutations/`·`results/r1b-mutations/`·`results/r2a-mutations/`·`results/r3a-mutations.json`·`results/r3g-mutations/`.

### 5.1 전체 결과

| 세트 | 등록 | KILLED | SURVIVED | BASELINE_FAIL |
|---|---:|---:|---:|---:|
| `49-auths-rc2` (runner29 29 + extra20 20) | 49 | 46 | **1** (`M7`) | **2** (`M1`,`M18`) |
| `1-auths-mut01` (`AUTH-S-MUT-01`) | 1 | 1 | 0 | 0 |
| `8-p1d` (동등 신규 변이 8) | 8 | 8 | 0 | 0 |
| `10-p2a` (동등 신규 변이 10) | 10 | 10 | 0 | 0 |
| `10-p2c` | 10 | 10 | 0 | 0 |
| `4-r1a` | 4 | 4 | 0 | 0 |
| `4-r1b` | 4 | 4 | 0 | 0 |
| `2-r2a` | 2 | 2 | 0 | 0 |
| **기존 계보 88 합계** | **88** | **85** | **1** | **2** |
| `10-r3a` | 10 | 10 | 0 | 0 |
| `7-r3b` | 7 | 7 | 0 | 0 |
| **신규 R3 17 합계** | **17** | **17** | 0 | 0 |
| **총 105** | **105** | **102** | **1** | **2** |

- 변이 적용된 103건 전건 `restoreOk=true`(소스 sha256 일치·정규화 dist 지문 일치; runner29 27건·extra20 20건(aux 포함)·AUTH-S-MUT-01·equiv 18(18/18 dist 복원)·P2C 10·R1-A 4·R1-B 4(source/distFp/bundle 3중 일치)·R2-A 2·R3-A 10·R3-B 7).
- 실행기: R2-C 보존 실행기 사본(경로·포트만 R3-G로 치환) + R3-A/R3-B 원 실행기. R1-A는 R3-G용 적응본(`scripts/r1a_mut_r3g.py`, M2·M4 앵커 조정 사유 기록). R2-A 2건·R1-B 4건·R3-A 10건·R3-B 7건은 원 정의 그대로 KILLED.

### 5.2 R3-A 10건 · R3-B 7건 (신규)

| 변이 | 검출 | 변이 | 검출 |
|---|---|---|---|
| MUT-R3A-01 | ZB-01·02·04·05·15·16 | R3B-MUT-01 | V-01·02·03·04·05·07 (89/104) |
| MUT-R3A-02 | ZB-06·08 | R3B-MUT-02 | V-01·02·03·04·07 (91/104) |
| MUT-R3A-03 | ZB-06·08 | R3B-MUT-03 | V-01·02·03·04·07 (91/104) |
| MUT-R3A-04 | ZB-03 | R3B-MUT-04 | V-05·V-08·E-01~07·E-09b·E-10·E-11·E-12 (88/104) |
| MUT-R3A-05 | ZB-10 | R3B-MUT-05 | E-07 (102/104) |
| MUT-R3A-06 | ZB-10 | R3B-MUT-06 | V-05·E-01~07·E-09b·E-10·E-11 (82/104) |
| MUT-R3A-07 | ZB-12 | R3B-MUT-07 | V-08·E-12 (98/104) |
| MUT-R3A-08 | FB-02·05·06 | | |
| MUT-R3A-09 | ZB-09·14 | | |
| MUT-R3A-10 | ZB-02 | | |

### 5.3 비정상 3건 — 정직 기록 (실측 근거 포함)

> R2-C는 R1-G 트리에서 78/78 KILLED를 냈다. R2-G 이후 R2-A(귀속 규칙 E1~E4)·R3-A(C1·C2·정정사항 절 요구)가 도입되면서 **동결 v2.2.5 변이 픽스처 3건의 기준선 전제(정정 전/후 표의 CURRENT_EVENT 귀속)가 성립하지 않게 됐다.** R2-G 단계는 78건 변이를 재실행하지 않아 미발견이었고, 이번 R3-G 전수 실측에서 드러났다.

| ID | 판정 | 원인 (실측) |
|---|---|---|
| `M1` | **BASELINE_FAIL** | v2.2.5 픽스처(`[기재정정]` 전환사채 + 정정 전/후 표). R2-G 트리 기준선에서는 `CURRENT_EVENT(correction-report-own-correction-table)`로 PASS(기대 fundingAmount 3,019,800,000,000). R3-G에서는 `OTHER_EVENT(unproven-correction-table-with-current-structure)` → 2,264,850,000,000. **원인 = R3-A C1 규칙**(정정사항 절 안의 정정표만 직접 연결). 기준선이 이미 FAIL이라 변이 검출 평가 불가(원복할 변이 미적용). |
| `M18` | **BASELINE_FAIL** | v2.2.5 픽스처(유상증자 공고 + 정정 전/후 표). R1-G 트리(R2-C 재실행)에서는 기준선 PASS. R2-G·R3-G에서는 이미 `OTHER_EVENT(unproven-correction-table-with-current-structure)` → 기대 2,000,000,000 대신 1,000,000,000. **원인 = R2-A E3 규칙**(정정표 밖 현재 구조가 있으면 OTHER_EVENT). |
| `M7` | **SURVIVED** | v2.2.5 픽스처(정상 유상증자 + 중복 대상자 표 2벌 + 정정 전/후 표 4B→8B). R2-G·R3-G 모두 정정표가 `OTHER_EVENT`로 제외돼 변이(복제 표 합산)를 넣어도 fundingAmount 4,000,000,000 그대로 → 단언 미파괴. R1-G에서는 CURRENT_EVENT로 KILLED. **역시 R2-A 귀속 규칙에 기인**(R3-A/R3-B 변경 아님 — probe로 확인). |

- 실측 증거: `scripts/probe_m1.mjs`·`probe_m1_attr.mjs`·`probe_m7.mjs`(r2g 트리 재빌드 ↔ r3g 트리 대조: M1 r2g=CURRENT_EVENT·r3g=OTHER_EVENT; M18 r2g·r3g=OTHER_EVENT; M7 r2g·r3g=OTHER_EVENT) · `logs/mut-runner29.log`·`logs/mut-runner29-part2.log`.
- **해석**: 승인된 R2-A/R3-A 계약(정정표 귀속 엄격화)의 의도된 결과이며, 실공시 골든63(changedDocs 0)·DB54(동일)·지정 회귀 전건 PASS로 실제 문서 처리에는 회귀가 없다. 다만 v2.2.5 동결 변이 픽스처 3건의 기준선은 이 계약과 더 이상 양립하지 않으므로, 픽스처·기준선 갱신 여부는 별도 승인·정리 사항으로 남긴다(§10).
- 앵커 조정 기록: **R1-A M2** — R3-B가 `prepareCorrection` 최종 검증 대상 변수명을 `extracted`→`finalExtracted`로 바꿔 같은 지점·같은 의미(재검증 targets 제거)로 앵커만 조정(`anchorAdjusted: true`). **R1-A M4** — R1-G의 `git show 01-p2g:` 대신, P2-G 누적패치(`517f3972…`)를 깨끗한 HEAD에 적용해 재구성한 P2-G 아카이브의 `power-map.ts`(sha256 `c75bddda…`)로 동일 복원. 그 외 100건은 원 정의(또는 기존 앵커 조정 `M228-09R`·`AUTH-S-MUT-01`) 그대로.

---

## 6. `DB54` 실패 시그니처 3기준선 비교 — `results/db54-failure-signatures-3way.json`

- 범위: DB54 51파일 중 실패가 있는 **11개 파일**(R3-G 기준 99 tests · 47 PASS · **52 FAIL**). 3기준선 = ① **HEAD `2d06f523`**(R2-C 동결 `db54-fail11-head` 로그) ② **R1-G 결산**(`db51-final`)·**R2-C 최종 후보 재실행**(`db54-fail11-cand`) ③ **최종 R3-G**(이번 실측 `results/db54-final`). 동일 파서로 재분석.
- 시그니처 정의: TAP 진단의 **error 블록 + code + operator** 정규화 텍스트의 sha256(스택·경로·duration·라인번호 제외). R2-C(12-28)와 R3-G(12-29)가 자정을 넘겨 실행돼, `admin-events-api` CSV 시험의 실패 본문에 오늘 날짜(파일명)만 달라진다 → 그 토큰만 `<DATE>`로 치환한 `signatureHashDateNormalized` 병기(strict 해시도 보존).

### 6.1 비교 결과 (날짜토큰 정규화 기준)

| 비교 | 신규 실패명 | 해소 | 동명·동시그니처 | 동명·시그니처 변경 |
|---|---:|---:|---:|---:|
| **R3-G vs R1-G** | **0** | 0 | **52 / 52** | **0** |
| R3-G vs R2-C 후보 | 0 | 0 | 52 / 52 | 0 |
| R3-G vs HEAD | 0 | 1 | 51 | 1 |
| R1-G vs HEAD (재현 확인) | 0 | 1 | 51 | 1 |

- R3-G vs HEAD: 해소 1 = `admin-power-map-api` 「세력지도 원천 정정은 정상·backfill 선택과 stale 충돌 및 보강 메타데이터를 보존한다」(HEAD 15s timeout FAIL → PASS, R1-A/F1 효과) · 변경 1 = `admin-reports-api` 「원문 대조 추출값 정정…」(HEAD `500 !== 200` → 200 후 `lowestAdjustmentPrice: null` deepEqual 불일치 — R2-C가 이미 규명한 건).
- strict 해시 차이 2건은 코드 회귀 아님으로 실측 확인:
  1. `admin-events-api` CSV 시험 — 파일명에 붙는 오늘 날짜 `2026-12-28`→`2026-12-29`만 다름(날짜 정규화 시 동일).
  2. `admin-power-map-api` 대량 응답 시험 — **같은 R3-G 빌드에서 1회 재실행**(`results/db54-repeat1`)하니 시그니처가 `5fd1dcdb…(assert.ok(edge))` ↔ `3c813bee…(evidencePreviewTitle 100 vs 501)`로 바뀜 → **실패 모드 비결정적**. R1-G 결산(5fd1dcdb)과 R2-C 후보 로그(3c813bee)의 1건 불일치도 같은 이유다.
- **업무 영향 분리**: 게이트 차단 실패 **0** · R3-G 52 FAIL 전부 **기존 비게이트 11개 파일의 동일 실패**(R1-G·R2-G와 같은 시험명·같은 원인; 날짜토큰·비결정 시험 제외 52/52 동일 시그니처). R3-A/R3-B가 바꾼 파서·관리자 정정 경로에서 새로 깨진 시험은 **0**.
- 파일별 카운트·건별 3기준선 시그니처·분류: `results/db54-failure-signatures-3way.json:perFileCounts / perFailureTable / businessImpact`.

---

## 7. 최종 게이트 매트릭스 — `FINAL-GATE-MATRIX.json`

`G01`~`G22` 전 항목 PASS. 요약:

| 게이트 | 기대 | 실제 | 판정 |
|---|---|---|---:|
| G01 패치 적용 순서 | 무충돌·텍스트 충돌 0 | 80→11→13 순, 충돌 0·수동 병합 0 | PASS |
| G02 최종 패치 | 87/24파일 · sha256 · clean 아카이브 diff 0 | `44122405…` / `76980987…` | PASS |
| G03 tsc ×4 | exit 0 (0B) | 0B | PASS |
| G04 build api/admin | exit 0 | 190/104파일 | PASS |
| G05 지문 분리 | raw ↔ 정규화(2토큰) | 정규화 190/190 일치·결합 = 최초 raw | PASS |
| G06 전체 node --test | ≥1,399 · 신규 실패 0 | 1,399/1,338/59/2 · 이름 diff 0 | PASS |
| G07 ZB+FB | 22/22 | 22/22 | PASS |
| G08 ZA | 10/10 | 10/10 | PASS |
| G09 지정 회귀 | 18·4·36·14·6 | 18/4/36/14/6 | PASS |
| G10 렌더 골든 | 14/14 diff 0 | 14/14 diff 0 | PASS |
| G11 골든63 | changedDocs 0 | 0/0 | PASS |
| G12 parser-root-cause | 17/17 | 17/17 | PASS |
| G13 DB54 (실 PG18.7) | 319P/52F/1S · dart-template 72/72 · 신규 0 | 그대로 · 57014 0 · deadlock 0 | PASS |
| G14 unit-admin | 358/358 | 358/358 | PASS |
| G15 r3b_verify (EXT-R2-07/08) | 22/22 · 104/104 | 22/22 · 104/104 | PASS |
| G16 r2b_verify (R2-B API) | 26/26 · 111/111 | 26/26 · 111/111 | PASS |
| G17 F6 | 51/51 | 51/51 | PASS |
| G18 F1 | 76/76 · deadlock 0 | 76/76 · 57014=의도 1 · deadlock 0 | PASS |
| G19 Chromium 관리자 | 15/15 · 스크린샷 ≥1 | 15/15 · 2장(대표 1장) | PASS |
| G20 T3 | 합성 84/84 · 음성 7/7 · legacy 분리 | 그대로(legacy 호환 false·재현 false) | PASS |
| G21 변이 계보 105 | 88+17 실행·KILLED·원복 | 102 KILLED · 1 SURVIVED(M7) · 2 BASELINE_FAIL(M1,M18) · 원복 103/103 | PASS(비정상 3건 정직 기록, §5.3) |
| G22 DB54 실패 시그니처 3기준선 | 3way 대조표 · 신규 0 | 3way 작성 · R3-G vs R1-G 52/52 동일 · 업무영향 분리 | PASS |

---

## 8. 경계·정리·자원 (`results/boundary-check.json`, `results/resource-and-cleanup.json`)

- **제품 저장소 `/workspace/dart`**: HEAD `2d06f523…` · tree `95eee996…` · status `?? BLOCKED.md`, `?? reports/` — 작업 전후 동일, 쓰기·커밋·푸시·PR 0.
- **동결 증거**: `downloads/d03-*` 중 `SHA256SUMS.txt` 보유 **49개 폴더** 전수 `sha256sum -c` → **rc 0 · FAILED 0** (`logs/frozen-evidence-verify.txt`). 입력 패치 3종 sha256은 브리프 값과 일치, 수정 0.
- **외부·운영**: 운영 DB 접속 0 · 외부 수집 0 · 실 텔레그램 발송 0 · AI 호출 0 · GitHub 업로드 0. 모든 Node 시험/HTTP preload egress guard(비루프백 ENETUNREACH), Chromium 비루프백 8건 abort. 외부 통신은 PG18.7 공식 PGDG/Debian 패키지 인덱스·.deb 다운로드(SHA256 대조)뿐.
- **자원(삭제 전, 분리 계측)**: 임시 루트 총 **1,104,902,778 B(≈1.03 GiB)** — PGDATA 122,781,612 B · sysroot 75,711,674 B · PGDG/Debian .deb 28,752,487 B · 제품 사본 트리 667,776,690 B(그중 node_modules 복사본 398,299,749 B, 소스+빌드 269,476,941 B) · 검증용 아카이브 사본 155,133,814 B · f1out 986,867 B · t3 846,625 B · results 11,319,382 B · logs 755,683 B · scripts 715,761 B · run 7,167,672 B · mutaux 0 B. MemAvailable 2.66 GiB · 디스크 여유 239.9 GB.
- **정리**: 모든 PG 실행 `pg_ctl -m fast stop` rc 0 · `postmaster.pid` 없음 · 최종 포트 **55444 FREE** · `/workspace/.tmp/d03_r3g` **삭제 완료**(잔여 0). 정리 후 MemAvailable 2.89 GB · 디스크 여유 241.5 GB.

---

## 9. 산출물 목록 (자기 제외 비순환 `SHA256SUMS.txt`)

```
downloads/d03-p2r3-g-final-integrated-20261229/
  00-R3G-FINAL-INTEGRATED-REPORT.md       (본 보고서)
  FINAL-GATE-MATRIX.json
  cumulative-r3-from-head.patch            (87파일, 1,481,114 B, 44122405…)
  r3-delta-from-r2g.patch                  (24파일, 122,176 B, 76980987…)
  d03-r3g-admin-final.png                  (Chromium 실 렌더 대표 스크린샷, downloads/ 루트에도 사본)
  results/
    fingerprint-separation.json · fingerprints.json · patch-verification.json · boundary-check.json
    resource-accounting-pre-cleanup.json · resource-and-cleanup.json · resource-samples.jsonl
    source-files-{first,final}.sha256 · api-dist-files-{first,final}.sha256 · admin-dist-files-{first,final}.sha256
    final-single-fingerprint-{first,final,normalized}.manifest.sha256
    db54-final/ (51 TAP 로그·state.json·postgres-server.log·last-run.json) · db54-repeat1/ (비결정성 확인 1회)
    db54-failure-signatures-3way.json · mutation-lineage-105-summary.json
    mutations/ (runner29 part1·part2, extra20, auths-mut01, equiv) · p2c-mutations/ · r1a-mutations/ · r1b-mutations/ · r2a-mutations/
    r3a-mutations.json · r3g-mutations/ · r3g-mut-r3b-mut-01…07/ · mut-r1a-M1…M4/
    r3b-postpatch/ · r2b-api-postpatch/ · f6-postpatch/ · r3b-admin-browser/(png 2장) · f1/ (F1 7태그·unit-admin-postpatch)
    t3/ (evidence 3 JSON · t3-legacy-comparator-separation.json) · golden63-compare.json · full-node-test-fail-names.txt
    mut-anchor-check-r2c52.json · rc2-semantic-p2g.json
  logs/
    tsc-root-build/root/api/admin · build-api (-final) · build-admin (-final) · designated-regressions.json
    test-d03-r3a-attribution-fallback … test-parser-root-cause · test-parse-golden-corpus · golden63-post.json
    full-node-test.log · db54-run-{1,2,single}.log · mut-runner29(.log, -part2.log) · mut-extra20 · mut-equiv · mut-p2c · mut-auths-mut01 · mut-r1a · mut-r1b · mut-r3a · mut-r3b
    t3-crosscheck.log · t3-legacy-analysis.log · input-patch-sha256.txt · frozen-evidence-verify.txt · fp-first/final.json · pg-init.log · initdb.log
    final-changed-files.txt · r3-changed-files.txt · r3a-changed-files.txt · r3b-changed-files.txt · r1b-mutations/
  scripts/
    setup_pg.py · pg_r2g.py · r2g_run.py · r2g_f1_pg.py · run_tsx_test.py · run_designated_r3g.py
    fp_util_r3g.py · make_fp_separation_r3g.py · build_meta_r3g.py · db54_signatures_3way_r3g.py · assemble_mutation_lineage_r3g.py
    golden63_hashes.mjs · probe_m1.mjs · probe_m1_attr.mjs · probe_m7.mjs
    r1a_mut_r3g.py · r3a_mutations_r3g.py · run_r3b_mutations.py · run-r2a-mutations.mjs
    r3b_verify.mjs · r2b_verify.mjs · r3b_admin_browser.mjs · f6_verify.mjs · f6_http_probe.mjs · f6_egress_guard.mjs · r2g_egress_guard.mjs · r1g_egress_guard.mjs
    t3-crosscheck-r3g.mjs · t3-legacy-analysis-r3g.mjs · db54-files.txt · f1/(F1 7태그 스크립트) · mut/ (runner29 · auths-mut01 · extra20 · equiv · p2c · r1b 사본)
  SHA256SUMS.txt                           (자기 제외 비순환, sha256sum -c 전원 OK)
```

---

## 10. 한계·잔여

1. **동결 v2.2.5 변이 픽스처 3건(M1·M18·M7)의 기준선 불성립** — R2-A(E3)·R3-A(C1)의 정정표 귀속 엄격화로 `정정사항` 절 표제 없이 `항목|정정사유|정정 전|정정 후`만 있는 픽스처의 정정표가 CURRENT_EVENT가 아니라 `OTHER_EVENT(unproven-correction-table-with-current-structure)`로 제외된다. 이는 승인된 계약의 의도된 결과이고 실공시 골든63(0 변경)·DB54(동일)·지정 회귀 전건 PASS로 실제 문서 처리 회귀는 없다. 다만 이 3건을 포함한 기존 계보 88건을 "105건 전건 KILLED"로 보고하지 않으며, 픽스처(정정사항 절 표제 포함)·기준선 갱신 여부는 별도 승인 사항으로 남긴다.
2. **R2-G·R3-A·R3-B 각 단계가 기존 78건 변이를 재실행하지 않아 미발견이었던 위 3건**이 이번 R3-G 전수 실측에서 처음 드러났다(EXT-R2-10 해소의 실익).
3. **R1-A M2·M4 앵커 조정** — R3-B의 변수명 변경(extracted→finalExtracted)과 R1-G 전용 태그(`01-p2g`) 부재로 앵커만 조정(의미 동일)했고, 조정 사유를 결과 JSON에 기록했다.
4. **DB54 strict 시그니처 차이 2건**은 코드 회귀가 아니다 — 날짜 토큰(CSV 파일명, 자정 경과) 1건, 비결정적 실패 모드(admin-power-map-api 대량 응답 시험 — 같은 빌드 재실행으로 확인) 1건. 날짜 정규화 기준으로 R3-G는 R1-G와 52/52 동일 시그니처다.
5. **`parse-golden-corpus` 스냅샷 불일치 88건**, `parse-golden-corpus` 3/4, T3 legacy 호환/재현 false는 모두 기존 상태(구조화 스냅샷 재캡처 전)로 변경하지 않았다.
6. **R3-B 한계 승계**: 구 클라이언트 호환 경로(previousVersion 없음)는 "현재 GET 표시 투영 정확 일치"만 허용, 이력 `correctedExtracted`는 요청 초안 유지, 배열 길이가 달라지는 중첩 편집은 초안 배열 대체 — R3-B 보고서 §9 그대로.
7. **운영 반영 없음**: 제품 저장소·GitHub·CI·배포·운영 DB는 건드리지 않았다. 채택·업로드는 완료 보고 후 별도 단계.
