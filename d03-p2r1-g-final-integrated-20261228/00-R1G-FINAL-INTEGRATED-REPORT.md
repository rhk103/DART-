# 🧩 D-03 P2-R1-G — 최종 단일 지문 통합 + 전체 회귀 검증 보고서

- 작성: 2026-12-28 (Asia/Seoul)
- 승인 근거: 사용자 승인 `#175469` · 외부 독립 기술감사 `v8.31` §12 `[R1-G]`
- 범위: P2-G(66) + R1-A(3) + R1-B(5) + R1-D FIND-07(3)를 제품 HEAD 깨끗한 아카이브에 순서대로 1회 적용 → 최종 단일 지문·빌드·전체 회귀(DB 비의존 + 실 PG18.7 `DB54` 51파일 + F6 51 + AUTH 관측 + RC2 + T3 + 실공시 골든63 + 렌더 골든14 + cohort33 + 변이) → `FINAL-GATE-MATRIX.json`
- 기준선: 제품 저장소 `/workspace/dart` HEAD **`2d06f5234018261301610ca72474a69fda299223`** (영구 읽기 전용, 작업 전후 무변경)
- 산출물: `/workspace/downloads/d03-p2r1-g-final-integrated-20261228/` (비순환 `SHA256SUMS.txt`)
- 샌드박스: 실 PostgreSQL **18.7** (`Debian 18.7-1.pgdg13+5`, PGDG·Debian 공식 인덱스 SHA256 대조 후 `dpkg-deb -x` 무루트 전개), `127.0.0.1:55439`, 비루프백 egress preload 차단, 임시공간 `/workspace/.tmp/d03_r1g`(완료 후 삭제)

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| 통합 트리 | 제품 HEAD 깨끗한 `git archive`(1,440파일) 위에 P2G(66) → R1-A(3) → R1-B(5) → R1-D FIND-07(3) 순서 적용. 전 단계 `git apply --check` OK, **텍스트 충돌 0 · 수동 병합 0**. 최종 **70파일 변경** |
| 최종 패치 | `cumulative-final-from-head.patch`(70파일, 1,323,139 B, sha256 `fa68613a…`) · `r1-delta-from-p2g.patch`(11파일, 78,379 B, sha256 `06eb6f24…`) — 각각 깨끗한 HEAD·P2G 아카이브에서 `apply --check` OK, 적용 후 **전체 트리 diff 0** |
| 최종 단일 지문 | **`8d0ba2d35910e05ff49ec59c12f38e85a6933492c684e42ebb4e48ee0d01b72f`** (소스 트리 1,475파일 + api dist 184 + admin dist 104 결합 매니페스트) |
| 정적·빌드 | 루트·api·admin `tsc --noEmit` **exit 0(0B)** · `node ./build.mjs` **exit 0**(dist 184파일, 스탬프 `version=20261228-2016 commit=99da6f4 buildTime=2026-12-28T20:16:00+09:00`) · admin `vite build` **exit 0**(dist/public 104파일) |
| 전체 `node --test` | **1,367 tests · 1,306 PASS · 59 FAIL · 2 SKIP** (214s) — 실패 테스트 이름 집합이 S8/RC2 기준선 59건과 **완전 동일(diff 0)**, 신규 실패 0 |
| 실 PG18.7 `DB54` 51파일 | **372 tests · 319 PASS · 52 FAIL · 1 SKIP** — P1-C 기준선(316/55/1) 대비 **신규 실패 0건**, 해소 3건: `dart-template` **72/72 PASS**(70/72→72/72), `admin-power-map` 정정 시험 1건 PASS. PG 57014 0 · deadlock 0 |
| 지정 회귀 | P2-A **18/18** · P2-C **36/36** · P1-D **14/14** · R1-B semantic **6/6** · PX-01~04 **4/4** · F6-01~16×3경로+F6-X **51/51** · T3 **84/84**+음성 **7/7** · AUTH-S01~03 **12/12** · AUTH-01~04·B05·A04c **16/16** · RC2 동결 **14/16 보존** · RC2 파생 **6/6** · 골든63 **changedDocs 0** · 렌더 골든 **14/14 diff 0** · cohort33 **33/33 동일** |
| 변이 | 신규 R1-A **4/4 KILLED** · 신규 R1-B **4/4 KILLED** · 기존 P2-C **10/10 KILLED(최종 트리 재실행)** · 기존 78건 전건 대응표 작성(30건 동일 소스 sha 연결, 38건 소스 변경 미재실행 — §6에 정직 기록) |
| 경계·정리 | `/workspace/dart` HEAD·tree·status 무변경 · 동결 증거 **40개 폴더 `sha256sum -c` FAILED 0** · PG 종료 rc 0 · 포트 **55439 FREE** · `/workspace/.tmp/d03_r1g`(671M) 삭제 확인 |
| 미통합 유지 | R1-C(별도 조사 도구 v4) · 텔레그램 B안(기존 골든 무수정) · 공개 API/OpenAPI 제안 · F2~F5·F7~F8 · FIND-07 잔여 보조 캡션 |

---

## 1. 통합 트리·최종 지문

### 1.1 패치 계보 (격리 트리, 로컬 커밋)

| 순서 | 태그 | 내용 | 파일 | `apply --check` |
|---:|---|---|---:|---|
| 0 | `p0` | 제품 HEAD `2d06f523` `git archive` | 1,440 | — |
| 1 | `01-p2g` | `d03-p2g-integrated-20261228/cumulative-from-product-head.patch` (sha256 `517f3972…`) | 66 | OK |
| 2 | `02-r1a` | `d03-p2r1-a-f6-correction-20261228/r1a-from-p2g.patch` (sha256 `645b34b9…`) | 3 | OK |
| 3 | `03-r1b` | `d03-p2r1-b-rc2-price-20261228/r1b-from-p2g.patch` (sha256 `dda3df1e…`) | 5 | OK |
| 4 | `04-r1d-find07` | `d03-p2r1-d-e2e-browser-20261228/r1d-find07-from-r1a.patch` (sha256 `3c28e8cd…`) | 3 | OK |

- 경고 1건: P2G 패치 EOF 빈 줄(white-space 경고, 내용 무관) — P2G 보고와 동일.
- `r1d-from-p2g.patch`(sha `f1414aab…`, R1A+FIND-07 묶음)는 사용하지 않았다(R1A를 이미 별도 적용). 브리프 지정 4개 중 `r1d-find07-from-r1a.patch`만 적용.
- 파일 집합: P2G 대비 최종 델타 11파일 = R1-A 3(`routes/admin/{shared,reports,power-map}.ts`) + R1-B 3(`parse/{price-evidence,structured-align,structured-assemble}.ts`) + R1-B 신규시험 2(`d03-r1b-rc2-semantic`, `d03-r1b-price-conflict`) + FIND-07 3(`dart-admin/src/lib/inspector-model.ts`, `components/disclosure-inspector.tsx`, `pages/reports/detail.tsx`). 겹침 없음.

### 1.2 최종 패치·적용 검증

| 패치 | 기준 | 파일 | 바이트 | sha256 | 검증 |
|---|---|---:|---:|---|---|
| `cumulative-final-from-head.patch` | 제품 HEAD `2d06f523` | 70 | 1,323,139 | `fa68613a9fff5d3ffa23e364825d8e6e01cb63d984f8d9b282b0652e173a006d` | clean HEAD archive `git apply --check` OK → 적용 후 전체 트리 `diff -rq` 0 |
| `r1-delta-from-p2g.patch` | P2G 트리(`01-p2g`) | 11 | 78,379 | `06eb6f241cc82b1b224fd9a2c36d5c71d720c6fa48d49c820c47630d314c1b3a` | clean P2G archive `apply --check` OK → 적용 후 전체 트리 `diff -rq` 0 |

### 1.3 소스·dist 전체 파일별 SHA-256 및 최종 단일 지문 (`results/fingerprints.json`)

| 대상 | 파일 수 | 지문(매니페스트 sha256) | 매니페스트 |
|---|---:|---|---|
| 소스 트리 (`git ls-files`, 추적 파일 전체) | 1,475 | `26570d3c71830f7f51472065c35aaff40cc27f5b25c8ec820d026e5cc66a4bae` | `results/source-files.sha256` |
| api `dist/` | 184 | `86ecdb345af82b25e43b5cc141d49c4a471fb6f9ac7badbd27704e61d86e9a6c` | `results/api-dist-files.sha256` |
| admin `dist/public/` | 104 | `fb0853bd87c98cbf5615c377adce31c9cb1d50980eb8dc2f336d4050b5c01945` | `results/admin-dist-files.sha256` |
| **최종 단일 지문** | 1,763 | **`8d0ba2d35910e05ff49ec59c12f38e85a6933492c684e42ebb4e48ee0d01b72f`** | `results/final-single-fingerprint.manifest.sha256` |

- 최종 단일 지문 정의: `src/*` + `api-dist/*` + `admin-dist/*` 파일별 `sha256  path` 줄을 정렬한 매니페스트 파일의 sha256.
- 주요 dist 파일: `app.mjs 16e87706…` · `index.mjs 48e673c4…` · `dart-bot/dart-client.mjs f58a4533b74c251aa96210a9371add4dc2473361c1c0b6dacf9f20ab34db8c7d`(810,811 B) · `dart-bot/service.mjs 02b22762…` · `parse/recipient-projection-authority.mjs c0aa7793…`(P2G 값과 동일) · `parse/price-evidence.mjs 54e192d2…` · `disclosure-dispatch.mjs 1f11e408…`.
- 변경 70파일 각각의 sha256·bytes: `results/fingerprints.json:changedSourceHashes`.
- `dart-client.mjs`는 빌드 스탬프를 포함하지 않아 변이 전후·최종 재빌드 모두 동일 해시 `f58a4533…`이다. `app.mjs`·`service.mjs` 등은 빌드 스탬프(시각)를 포함하므로 변이 원복 후 정규화 지문(버전·시각 치환)으로 일치를 확인하고, 최종 클린 재빌드(20:16) 기준 해시를 위 표에 고정했다.

---

## 2. 정적·빌드

| 항목 | 명령 | 결과 | 로그 |
|---|---|---|---:|
| 루트 tsc | `tsc -p tsconfig.json --noEmit` | exit 0 (0B) | `logs/tsc-root.log` |
| api tsc | `tsc -p tsconfig.json --noEmit` (artifacts/api-server) | exit 0 (0B), 최종 재확인 `tsc-api-final.log`도 0B | `logs/tsc-api.log`, `logs/tsc-api-final.log` |
| admin tsc | `tsc -p tsconfig.json --noEmit` (artifacts/dart-admin) | exit 0 (0B) | `logs/tsc-admin.log` |
| api build | `node ./build.mjs` | exit 0, dist 184파일 | `logs/build-api.log`, `logs/build-final.log` |
| admin build | `vite build --config vite.config.ts` | exit 0, dist/public 104파일 | `logs/build-admin.log`, `logs/build-admin-final.log` |

---

## 3. 전체 시험 결과

### 3.1 전체 `node --test` (DB 미설정·egress 차단, `test/*.test.mjs` 전수)

- **1,367 tests · 1,306 PASS · 59 FAIL · 2 SKIP** (214s, exit 1) — `logs/full-node-test.log`.
- 실패 59테스트 이름을 S8 기준선 로그(`d03-rc2-delta-final-auth-20261228/results/full-node-test-cand.log`)·RC2 로그(`d03-v228-rc2-impl-20261227/results/full-node-test-rc2.log`, 1,289·1,228·59·2)와 비교: **이름 집합 완전 동일(diff 0)**. 기준선 대비 늘어난 테스트 78건은 전부 PASS(P2-A/P2-C/P1-D/R1-B 신규 시험 등). 신규 실패 **0**.

### 3.2 DB 비의존 지정 회귀

| 시험 | 결과 | 비고 |
|---|---:|---|
| `test/d03-p2a-price-regression.test.mjs` | **18/18 PASS** | 최종 재빌드 후 재확인 포함 |
| `test/d03-p2c-identity-evidence.test.mjs` | **36/36 PASS** | 〃 |
| `test/d03-p1d-structural-fixes.test.mjs` | **14/14 PASS** | P1D-01a 변경 기대 포함 |
| `test/d03-r1b-rc2-semantic.test.mjs` | **6/6 PASS** | 〃 |
| `test/d03-r1b-price-conflict.test.mjs` (`PX-01~04`) | **4/4 PASS** | PX-01 1387 · PX-02 null · PX-03 1527 · PX-04 2025 |
| `test/dart-golden.test.mjs` (렌더 골든 12대 공시 유형) | **14/14 · diff 0** | 골든 무수정 |
| `test/parse-golden-corpus.test.mjs` | 3/4 PASS (exit 1) | 스냅샷 불일치 **88건** — P2G 로그와 동일 목록(교차 확인 완료), 기존 사항 |

### 3.3 실 격리 PG18.7 `DB54` 51파일 전체 실행

- 환경: PostgreSQL 18.7 (`18.7-1.pgdg13+5`, 공식 PGDG `Packages.gz`·Debian `Packages.xz` SHA256 대조 후 `dpkg-deb -x` 무루트 전개), `127.0.0.1:55439`, role/db `r1g_test`, `tests/fixtures/local-db-schema.sql` 45테이블 파일별 리셋, `tests/test-db-shim.mjs`, preload egress guard, 파일별 프로세스(1파일=1프로세스, 300s timeout).
- 결과: **51/51 파일 실행 · 372 tests · 319 PASS · 52 FAIL · 1 SKIP** (1배치 216s, exit 0).
- 기준선 P1-C (`d03-p1c-isolated-db-run-20261228/db51-execution-results.json`, 372·316·55·1) 대비:
  - **신규 실패 0건** (실패 테스트 이름 집합 비교: 추가된 이름 0).
  - **해소 3건**: ①·② `dart-template.test.mjs` 「정정 유상증자 원문은 현재 발행주식수·발행가·조달액·납입일을 구조화한다」·「Gemini 실패에도 유상증자 원문 핵심 숫자를 저장 메시지에 유지한다」 → **dart-template 72/72 PASS** (P2-A/R1-B 가격 근거 교정 효과) ③ `admin-power-map-api.test.mjs` 「세력지도 원천 정정은 정상·backfill 선택과 stale 충돌 및 보강 메타데이터를 보존한다」 → PASS (P2-D F1 + R1-A F6 효과).
  - 잔여 52 FAIL은 P1-C·P2-D에서 분류된 기존 실패(11개 비게이트 파일)와 동일 테스트명 집합. `admin-reports-api` 정정 시험은 POST 200으로 전환됐고 `lowestAdjustmentPrice: null` 1필드 기대 불일치만 남아 FAIL(기존, §5 대응표).
- PG 서버 로그: `57014` **0** · `deadlock` **0** · lock wait 1건(테스트 자체) · ERROR 7건은 모두 테스트가 의도적으로 발생시킨 fixture 예외(`fixture db failure`, `chunk evidence insert fixture failure` 등).
- 증거: `results/db51-final/` (state.json, 51 TAP 로그, postgres-server.log, last-run.json).

### 3.4 R1-A F6 — 실 PG18.7·실 HTTP

- `F6-01~16 × {reports, power-map(disclosure), power-map(backfill)}` 48 + 병합 후 재검증 반례 `F6-X`×3 = **51/51 PASS** (경로별 17/17 · 17/17 · 17/17). HTTP 61콜, egress 차단 0건, 4.3s.
- 증거: `results/f6-final/` (`f6.json`, `f6.http.jsonl`, `f6-node.log`, `postgres-server.log`, `summary.json`).

### 3.5 AUTH-S · AUTH 관측 (동결 하네스, mock-db·dryRun, 외부 fetch 차단)

| 관측기 | 결과 | 비고 |
|---|---:|---|
| `observe-auth-s.mjs` (AUTH-S01~03) | **3/3 케이스 · 12/12 변형 PASS** | 최종 트리 `service.ts` 하네스 번들(sha `0edc7d20…`) + probe `dist-v228-rc2-internal.mjs` |
| `observe-auth.mjs` (AUTH-01~04·B05·A04c) | **6/6 케이스 · 16/16 변형 PASS** | `rep05`: original=false, A=false(사전 EXPECTATION_CONFLICT — P1-D/P2-G와 동일), B1/B2=true |

### 3.6 RC2 동결 16건 + 파생 의미 6/6

- 동결 스펙 `frozen-v228rc2-safety-spec.json` 무수정. 최종 트리 번들(probe `dc902858…`, service `e8b105fa…`, inspector `6f8184f5…`, public `ea312a7d…`, downstream `a86286e8…` — `results/rc2-bundles.sha256`)로 관측: **14/16 PASS**, 실패 `RC1-C01`·`RC1-C02`만 — P2-G/R1-B에서 규명된 동결 스펙 fixture 드리프트(합성 eventId의 비회차 서식 `rights_issue`에 구체 회차 `1` 사용)로 유지. 최종 관측값 16/16건 전부 R1-B 기준선(`rc2-frozen-p2g.json`)과 동일.
- 파생 의미 시험 `d03-r1b-rc2-semantic.test.mjs` **6/6 PASS** (본래 의미 복원).
- 증거: `results/rc2-frozen-final.json`.

### 3.7 T3 합성 84 + 게이트 음성 7

- 새 핀 사본: `results/t3/precommit-r1g.json` — P1-A precommit에서 `pins.v226` 슬롯(distPath·sha256·bytes·roleKo)만 최종 `dart-client.mjs` `f58a4533…`(810,811 B)로 교체. 실행기 사본 `scripts/t3-crosscheck-r1g.mjs`는 `PRECOMMIT_PATH`·`TAMPERED_COPY` 두 상수만 치환(그 외 diff 0, `results/t3/t3-script.diff`).
- 결과(exit 0): **assertionCount 84 · allAssertionsPassed {v225:true, v226:true}** · 양 핀 `executionGate 0 · accuracyVerdict PASS · formalAcceptance true · completeTargetCoverage true` · **음성 7종 전부 verified true**(missing·duplicate·unknown·notExecuted·missingGroup·targetFailed·collectionOnly) · `allFingerprintChecksPass true`(v225 ok, v226 핀 ok, 키트 v225 전용 상수 거부 BASELINE_SHA_MISMATCH(3)·변조 사본 거부 동일) · 골든63 vs v225 changedDocs 43·totalChanges 185 (P1-A와 동일).
- 증거: `results/t3/evidence/*.json`, `results/t3/t3-crosscheck.log`.

### 3.8 실공시 골든 63 · cohort33

- **골든63** (`parseReportDocumentHtml(parseDocumentZip(...))` 63건 필드별 해시): 최종 빌드 기준 P2G 통합 대비 **changedDocs 0 · changedFields 0** (`results/golden63-compare.json`).
- **cohort33** (33 접수번호, 84,404문서 저장소의 실제 원문 ZIP): RC2 동결 `cohort33-rc2.jsonl`과 **33/33 완전 동일(diff 0)** — structured·attribution·resolution 전체 (`results/cohort33-compare.json`).

---

## 4. 통합 매트릭스 (R1-A/B/C/D/G) — `FINAL-GATE-MATRIX.json`

| 트랙 | 범위 | 최종 통합 | 최종 트리 검증 | 판정 |
|---|---|---|---|---|
| **R1-A** | F6 관리자 정정 검증 공통 경계 `prepareCorrection` (shared/reports/power-map) | 적용(3파일, 패치 `645b34b9…`) | F6 **51/51 PASS** · 변이 **4/4 KILLED** | **PASS** |
| **R1-B** | RC2 분기 의미·가격 근거 충돌 `PX-01~04` | 적용(5파일 = 소스 3 + 시험 2, `dda3df1e…`) | semantic **6/6** · PX **4/4** · RC2 동결 **14/16 보존**(관측 동일) · 변이 **4/4 KILLED** · 골든63 변경 0 | **PASS** |
| **R1-C** | 오염 모집단 조사기 **v4** (별도 도구 — 제품 미통합) | **미통합 유지** | R1-G에서 재실행하지 않음(별도 도구·브리프 지시). 동결 산출·결과 지문 연결: `population_scanner.py 6a3d4fd9…`, `readonly-query-plan-v4.sql 83cfda1d…`, `p2r1c-scanner-from-v3.patch 6ed656f3…`, `SHA256SUMS.txt e46853cc…`; 도구 자체 결과 계약 v4 258/258 · 합성 52/52(431단언) · PG18 128/128 · 17,401행 L1~L4 PASS · 반례 재현 5/5 | 도구 PASS(운영 적용·운영 DB 실행은 별도 승인) |
| **R1-D** | FIND-07 A안(관리자 5상태)·F1 검증·텔레그램 B 시안·F2~F8 분류 | **FIND-07 A안만 적용**(3파일 `3c28e8cd…`) · F1 코드는 P2-D 패치로 이미 통합 · 텔레그램 B 미통합(골든 무수정) | FIND-07 포함 최종 빌드 tsc·vite OK, `shared/reports/power-map` 3파일은 R1-A 결과 그대로(FIND-07과 파일 집합 분리). R1-D의 F1 6시나리오 하네스·Chromium E2E **재실행 안 함**(동결 증거 연결; 최종 트리에서 DB51 정정 시험 200 전환·F6 51/51로 HTTP 경로는 재확인) | PASS(FIND-07 잔여 캡션 미정리 — §7) |
| **R1-G** | 최종 단일 지문 통합·전체 회귀 | — | 본 보고서 | **완료** |

---

## 5. 기존 기대 변경 전후 대응표

| ID | 이전 | 이후 | 사유 | 최종 트리 확인 |
|---|---|---|---|---|
| `P1D-01a` | `draft.exactIssuanceName === null` (보류 회차 3회 포함 시 발행명칭 전체 삭제) | `=== "무기명식 이권부 전환사채"` (보류 회차와 같은 회차 표기 `제3회`만 분리 제거) | P2-C/P2-G 의도된 계약 변경 — 회차 정체성 보류와 정상 증권명 분리 | `d03-p1d-structural-fixes` **14/14 PASS** |
| `parse-golden-corpus 88` | 필드 스냅샷 불일치 88건 (기존 `#862` 계열) | **88건 그대로** — 불일치 목록 P2G와 완전 동일, 신규 0 | 기대 스냅샷 미갱신 상태 유지(기존 결정 사항) | 3/4 PASS (기존 `ok 1~3` PASS 유지) |
| `lowestAdjustmentPrice:null` | admin-reports 정정 시험: F1 이전 POST 500(timeout) | POST **200** 전환. 테스트 `deepEqual`에서 `enforceValueDomain`이 추가하는 `lowestAdjustmentPrice: null` 1필드 차이로 FAIL 유지 | 기존 기대 불일치(P2-G·R1-A 보고와 동일), R1-G 유발 아님 | `admin-reports-api` 2/5 PASS(실패 테스트명 P1-C와 동일 3건) |
| `REP-05` | original/A 사전 EXPECTATION_CONFLICT, B1/B2 PASS (P1-D 기준) | 동일: `originalPass=false · rep05APass=false · rep05B1Pass=true · rep05B2Pass=true` — 16/16 변형 PASS에 미포함 | 기존 스펙 기대 충돌(P1-D/P2-G 승계) | `observe-auth` 6/6 케이스 · 16/16 변형 |

---

## 6. 변이 검증

### 6.1 신규 변이 (최종 트리에서 실실행) — `results/mutation-*.json`

**R1-A 4종 (담당 시험 = F6 51, 최종 트리 `shared.ts` sha `6c5fe2e8…` / `power-map.ts` sha `7dec034b…` = R1-A 보고값과 동일)**

| 변이 | 내용 | 결과(FAIL 수) | 판정 | 원복 |
|---|---|---:|---|---|
| M1 | `prepareCorrection` 입력 단계 `validateAmountStatusConsistency` 결과 → 빈 배열 | 24 / 51 (F6-05~10·12·13 ×3경로) | **KILLED** | 소스 sha 일치 · 정규화 dist 지문 일치 |
| M2 | 최종 저장 객체 재검증 targets → 빈 배열 | 3 / 51 (F6-X ×3경로 200 수용) | **KILLED** | 〃 |
| M3 | 조용한 수선: HELD/CONFLICT 행 `investmentAmount=null` 자동 치환 후 진행 | 24 / 51 | **KILLED** | 〃 |
| M4 | `power-map.ts`를 P2G 원본(`01-p2g`)으로 되돌림 = power-map 경로 공통 검증 미호출 | 18 / 51 (pm-disclosure·pm-backfill 각 9) | **KILLED** | 〃 |

- 원복 후 최종 클린 재빌드에서 F6 51/51을 재확인(최초 실행 당시). `restored app.mjs` raw 해시는 빌드 스탬프 시각 차이만 있고 정규화 지문은 기준선과 일치.

**R1-B 4종 (담당 시험 = `d03-r1b-rc2-semantic` + 동결 RC2 관측기, 최종 트리 `recipient-projection-authority.ts` sha `babd1752…`)**

| 변이 | 내용 | 담당 시험 검출 | 동결 RC2 16건(같은 변이) | 판정 | 원복 |
|---|---|---|---:|---|---|
| MUT-01 | PARTIAL 보호만 제거 | RC2-COVERAGE·RC2-SEMANTIC-B01 FAIL | 14/16 (가려짐) | **KILLED** | source·dist 정규화 지문·bundle 일치 |
| MUT-02 | 물리 키 불일치 보호만 제거(fallback 연결) | RC2-SEMANTIC-C01 FAIL | 13/16 | **KILLED** | 〃 |
| MUT-03 | 중복 물리 키 보호만 제거 | RC2-SEMANTIC-C02 FAIL | 14/16 (가려짐) | **KILLED** | 〃 |
| MUT-04 | 미입증 구체 회차 HOLD 제거 | RC2-AUTH-NEG FAIL | **16/16 PASS(가림 실증)** | **KILLED** | 〃 |

- 4/4 KILLED · `allRestored=true` · 원복 후 semantic 6/6 PASS · 기준선 정규화 dist 지문 `36fae83c…` 일치.

**기존 P2-C 10종 — 최종 트리에서 재실행**: 실행기 사본은 `ROOT`·`PATH`·출력 경로 3곳만 치환(변이 10종 정의 원문 불변). **10/10 KILLED** · `restoreOk 10/10` · `distRestored 10/10`. 결과 상세(`pass/fail`): 01 33/3 · 02 31/5 · 03 34/2 · 04 35/1 · 05 30/6 · 06 35/1 · 07 35/1 · 08 35/1 · 09 35/1 · 10 33/3 (`results/mutation-p2c-final.json`).

### 6.2 기존 등록 변이 78건 대응표 — `results/mutation-mapping-78.json`

구성: **49**(AUTH-S/RC2 `runner29` 29 + `extra20` 20) + **1**(`AUTH-S-MUT-01`) + **8**(P1-D) + **10**(P2-A) + **10**(P2-C).

| 세트 | 총 | 최종 트리 재실행 KILLED | 동일 소스 sha 연결(미재실행) | 소스 변경 미재실행 | 사유 |
|---|---:|---:|---:|---:|---|
| 49 AUTH-S/RC2 | 49 | 0 | 27 | 22 | 22건 대상 파일(`structured-align.ts`×5·`structured-context.ts`×3·`service.ts`×7·`authority.ts`×4·`inspector-model.ts`×3)이 S8 이후 P2-C/R1-B/R1-D에서 변경됨. 49건 전건 재실행은 변이당 빌드+검수기 재실행(과거 17분)이라 시간 한도상 미실행. 동일 sha 27건은 사전 KILLED·원복 일치 증거가 최종 트리와 같은 파일 sha에 바인딩됨 |
| 1 AUTH-S-MUT-01 | 1 | 0 | 0 | 1 | `authority.ts`가 P2-C에서 변경(15beb244…→babd1752…). 기존 증거는 S8 sha 바인딩 |
| 8 P1-D | 8 | 0 | 3 (`MUT-03`,`06`,`08`) | 5 | 나머지 5건 대상 파일이 P2-C 등에서 변경됨. P1-D 실행기·정의는 동결 패키지에 보존되지 않음 |
| 10 P2-A | 10 | 0 | 0 | 10 | 대상 3파일 전부 R1-B가 수정. P2-A 변이 정의(find/replace)는 동결 패키지에 없음. 단 P2-A 계약 자체(PR-01~16·Conflict·Control)는 최종 트리 **18/18 PASS** |
| 10 P2-C | 10 | **10** | 0 | 0 | 실행기 보존 → 최종 트리 재실행 **10/10 KILLED** |
| **합계** | **78** | **10** | **30** | **38** | — |

- 정직 기록: 기존 78건 중 **10건만 최종 트리에서 재실행**했다. 30건은 대상 소스 파일 sha가 최종 트리와 동일해 기존 KILLED 증거를 직접 연결할 수 있고, 38건은 소스가 바뀌어 기존 증거가 앵커 수준에서 유효하지 않다(미실행을 완료로 위조하지 않음). 신규 8건(R1-A 4 + R1-B 4)은 최종 트리에서 전수 실행 8/8 KILLED.

### 6.3 중복 정리 — `results/mutation-dedupe.json`

정의 원문(49 정의 모듈 4종 + P2-C old/new + R1-A/R1-B 정의)의 `(파일, 정규화 find)` 교차 대조 결과:

| 항목 | 파일 | 분류 | 판단 |
|---|---|---|---|
| `M228-08` vs `MRC-04` | `structured-readers.ts`/`table-role-boundary.ts` 동일 앵커(`if (!next.continuationEvidence.some(…EXPLICIT_CONTINUITY_TOKENS…))`) | **의미상 근중복(같은 가드)** | 둘 다 명시 연속 게이트 무력화 — 향후 원장에서 `MRC-04`(EXT-V228-05 대응)를 대표로 두고 `M228-08`을 대체 처리 권고(유효 고유 수 −1). 동결 증거는 삭제하지 않음 |
| `P2C-MUT-02` vs `R1B-MUT-04` | `recipient-projection-authority.ts` 동일 가드(`!incomingProven && !storedProven && (incomingConcrete || storedConcrete)`) | **세트 간 동일 가드 중복** | P2-C는 조건 무력화, R1-B는 블록 삭제. 둘 다 최종 트리에서 KILLED — 원장 대표 1건(예: R1B-MUT-04)으로 묶을 수 있음 |
| `M9` vs `M9C` | `structured-context.ts` 같은 앵커 | **의도된 쌍(중복 아님)** | replace 본문과 입력 fixture(괄호 회차)가 달라 2개 단언으로 유지 |
| `M228-10R` vs `MRC-09` | `inspector-model.ts` 같은 줄 | **의도 다름(중복 아님)** | 10R=보류 금액 재산출 복원, MRC-09=0원을 누락으로 처리 |
| `P2C-MUT-05` vs `R1B-MUT-02` | `authority.ts` 인접 지점 | 관련 규칙(다른 코드 지점) | 물리 키 불일치 fallback 차단 계열, 별개 유지 |
| `P1D-MUT-07` vs `R1A-M1` | `validateAmountStatusConsistency` 본체 vs `prepareCorrection` 호출부 | 호출부 변형 | 별개 이력 유지(R1A-M1만 최종 트리 재실행) |

- 동결 증거·체크섬 무변경 원칙에 따라 중복 항목을 삭제하지 않고 대응표에만 기록.

---

## 7. 잔여 결함·정책 결정 목록

| # | 항목 | 상태 |
|---:|---|---|
| 1 | **FIND-07 잔여 보조 캡션** — A안 패치는 격리 통합됐으나 하단 캡션 `확인 합계 … 3곳 금액 미기재`(`inspector-model.ts:2210`)가 HELD/CONFLICT를 여전히 미기재로 셈 | **OPEN** — 제품 채택 전 같은 규칙으로 정리 필요 |
| 2 | **F2** 후보 스냅샷 캐시 미저장 (`async` 래핑으로 `inFlight.promise===calculation` 불일치) | OPEN(성능·OOM 위험, 정확성 영향 없음) |
| 3 | **F3** `subject-search` 과거 사명 누락 | OPEN(신원 완전성) |
| 4 | **F4** `ACODE="CB_"` 닫는 따옴표 정규식 | OPEN(조건부 파서 위험) |
| 5 | **F5** `memoizeGet` 커스텀 헤더 유실 | OPEN(계측) |
| 6 | **F7** 수동관계 개요 미노출 | OPEN(표시) |
| 7 | **F8** `만기전사채취득` 라벨 특례 소실 | OPEN(표시) |
| 8 | **F6** power-map 정정 검증 공백 | **R1-A로 해소** (51/51 · M4 KILLED) |
| 9 | **텔레그램 B안**(상태 라벨·조건부 부분합) | **미통합** — 기존 골든 14/14 무수정 유지. 채택 시 S1~S5 표본 골든 갱신 별도 승인 |
| 10 | **공개 API/OpenAPI 문서화** 제안(`amountStatus`·`amountStatusIssues`) | 미반영(제안만) |
| 11 | **PX-03 미표제 Z90-2** — 표제 없는 타 사건 정정표가 현재 사건 표로 귀속되는 관찰(기준선·최종 동일, PX-03 계약은 PASS) | OPEN(귀속 계층 별도 사안) |
| 12 | **RC2 동결 스펙 C01/C02 드리프트** (`rights_issue`에 구체 회차 `1` 합성 eventId) | 결정 대기 — 동결 스펙 무수정·14/16 보존·파생 시험으로 의미 검증. fixture 갱신 여부 별도 결정 |
| 13 | **DB54 잔여 52 FAIL** (11 비게이트 파일) | 기준선 동일 실패 집합 — 게이트 편입·기대 갱신 결정(P2-D 분류표) 대기 |
| 14 | 레거시 행 `lowestAdjustmentPrice` 누락 시 관리자 UI 409 관찰 | 기존 동작·기록만(패치 범위 밖) |
| 15 | S4 `dart_disclosure_issues` 동시 DDL 레이스(픽스처 격차, 운영 기존재) | R1-D 기록 승계(수정 안 함) |
| 16 | **R1-C** v4 조사기 운영 DB 실행(17,401행 합성 부하 측정까지 완료) | 별도 승인 대기 |
| 17 | 운영 반영 PR·커밋·배포 | 사용자 최종 승인 필요(R1-G는 지문·검증만) |

---

## 8. 경계·운영·동결 무변경 증거

- **제품 저장소 `/workspace/dart`**: HEAD `2d06f5234018261301610ca72474a69fda299223` · tree `95eee996c889d0c798efe51148efaf2d13bf49b8` · `git status --porcelain` = `?? BLOCKED.md`, `?? reports/` — 작업 전후 완전 동일, 쓰기·커밋·푸시·PR 0.
- **동결 증거 폴더**: `d03-*` 중 `SHA256SUMS.txt` 보유 40개 폴더 전수 `sha256sum -c` → **FAILED 0** (`logs/frozen-evidence-verify.txt`). 핵심: `d03-p2g` 44/44 · `d03-p2r1-a` 66/66 · `d03-p2r1-b` 105/105 · `d03-p2r1-c` 49/49 · `d03-p2r1-d` 104/104 · `d03-p1c` 65/65 · `d03-p1a` 25/25 · `d03-p2c` 26/26 · `d03-p2d` 139/139. 원본 패치 4종 sha256도 적용 시점 값과 동일.
- **운영 DB 접속 0 · 외부 수집 0 · 실 텔레그램 발송 0 · AI 호출 0.** PG 설치용 PGDG·Debian 패키지 인덱스/.deb 공식 다운로드(sha256 대조) 외 외부 통신 0; 모든 테스트/HTTP 실행은 preload egress guard로 비루프백 `ENETUNREACH`.
- **자원**: PGDATA 최대 120.3 MiB + sysroot 72.2 MiB + 빌드 트리 252.2 MiB = **444.7 MiB** · `.tmp/d03_r1g` `du` 최대 **671M** (1.0 GiB 이내) · MemAvailable 최저 2.676 GiB · 디스크 여유 최저 224.35 GiB.
- **정리**: 모든 PG 실행 `pg_ctl -m fast stop` rc 0 · `postmaster.pid` 없음 · 최종 포트 **55439 FREE** · `/workspace/.tmp/d03_r1g` **삭제 완료** (`results/resource-and-cleanup.json`).

---

## 9. 산출물 목록 (자기 제외 비순환 `SHA256SUMS.txt`)

```
downloads/d03-p2r1-g-final-integrated-20261228/
  00-R1G-FINAL-INTEGRATED-REPORT.md      (본 보고서)
  FINAL-GATE-MATRIX.json                  (최종 게이트 매트릭스)
  cumulative-final-from-head.patch        (제품 HEAD 기준 70파일, 1,323,139 B, fa68613a…)
  r1-delta-from-p2g.patch                 (P2G 기준 11파일, 78,379 B, 06eb6f24…)
  results/
    fingerprints.json · patch-verification.json
    source-files.sha256 · api-dist-files.sha256 · admin-dist-files.sha256
    final-single-fingerprint.manifest.sha256
    db51-final/                           (51파일 state.json·TAP 로그·postgres-server.log·last-run.json)
    f6-final/                             (f6.json·f6.http.jsonl·f6-node.log·postgres-server.log·summary.json)
    auth-s-final.json · auth-0104-final.json
    rc2-frozen-final.json · rc2-bundles.sha256
    t3/                                   (precommit-r1g.json·evidence 3종·t3-crosscheck.log·t3-script.diff·pin-info.json)
    golden63-final.json · golden63-compare.json
    cohort33-final.jsonl · cohort33-compare.json
    mutation-r1a-final.json · mutation-r1b-final.json · mutation-p2c-final.json
    mutation-mapping-78.json · mutation-dedupe.json
    resource-and-cleanup.json
  logs/                                   (tsc·build·vite·unit·full-node-test·mutations·frozen-evidence-verify 등)
  scripts/                                (pg_r1g.py·setup_pg.py·r1a_mut.py·cohort33_observe.mjs·t3-crosscheck-r1g.mjs·r1g_egress_guard.mjs·run-mutations-r1g.mjs·run_mutations_r1g.py)
  SHA256SUMS.txt                          (자기 제외 비순환)
```

## 10. 한계

- 기존 등록 변이 78건 중 10건(P2-C)만 최종 트리에서 재실행했다. 30건은 동일 소스 sha 연결, 38건은 소스 변경으로 미재실행(§6.2). 신규 8건은 전수 실행 KILLED.
- R1-C 조사 도구 v4는 제품 미통합 도구이므로 R1-G에서 재실행하지 않고 동결 결과·지문만 연결했다.
- R1-D의 F1 6시나리오 하네스·Chromium E2E는 재실행하지 않았고 동결 증거를 연결했다(최종 트리에서 DB51·F6 HTTP 경로로 정정 200/400 동작 재확인).
- 실 운영 DB·실 DART 수집·실 텔레그램 발송·AI 호출은 수행하지 않았다.
