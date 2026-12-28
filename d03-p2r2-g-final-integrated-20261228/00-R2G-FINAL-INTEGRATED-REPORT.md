# 🧩 D-03 P2-R2-G — 최종 단일 지문 통합 검증 보고서

- 작성: 2026-12-28 (Asia/Seoul)
- 승인 근거: 사용자 승인 `#175946` · 외부 독립 기술감사 **v8.32** `§7 EXT-R1-04`(R2-A) · `§5.3 EXT-R1-03` · `§9.1 EXT-R1-06` · `§9.2~9.3 EXT-R1-07~08`(R2-B) · **후속 승인(B)**: 1토큰 추가 패치 `r2g-fix-dart-template-role.patch`(2026-12-28, 본 임무 중 스티어링)
- 범위: 제품 HEAD `2d06f5234018261301610ca72474a69fda299223` 깨끗한 아카이브 위에 **R1-G(70파일) → R2-A(7파일) → R2-B(13파일)** 무충돌 통합 → 순수 통합 지문 보존 → **1토큰 교정**(`r2g-fix`, 1파일) 적용 → 최종 단일 지문·전체 회귀·실 PG18.7 통합 검증 → `FINAL-GATE-MATRIX.json`
- 기준선: 제품 저장소 `/workspace/dart` HEAD **`2d06f5234018261301610ca72474a69fda299223`** (tree `95eee996c889d0c798efe51148efaf2d13bf49b8`) — 영구 읽기 전용, 작업 전후 무변경
- 산출물: `/workspace/downloads/d03-p2r2-g-final-integrated-20261228/` (자기 제외 비순환 `SHA256SUMS.txt`)
- 샌드박스: 실 PostgreSQL **18.7** (`18.7-1.pgdg13+5`, PGDG·Debian 공식 인덱스 SHA256 대조 후 `dpkg-deb -x` 무루트 전개), **`127.0.0.1:55442`**, role/db `r2g_test`, 45테이블 리셋, 비루프백 egress preload 차단, 로컬 Chromium(headless shell 1148), 임시 루트 `/workspace/.tmp/d03_r2g`(완료 후 삭제)

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| 통합 트리 | 제품 HEAD 깨끗한 `git archive`(1,440파일) 위에 R1-G(70) → R2-A(7) → R2-B(13) → **fix(1파일 1토큰)** 순서. 전 단계 `git apply --check` OK, **텍스트 충돌 0 · 수동 병합 0**, R2-A↔R2-B 겹침 파일 0. 최종 변경 **80파일**(추적 1,479파일) |
| 순수 통합(`R1-G+R2-A+R2-B`) | 패치 무충돌 적용 OK. **DB54 51파일에서 신규 실패 1건 발견** — `dart-template` 71/72 「DART 정정표의 정정 전·후 값과 날짜·가격 필드명을 구조화한다」 FAIL (R1-G 기준선 72/72). R2-A의 증권 역할 정규식 `신주\s*발행가액`이 `신주의 발행가액`(‘의’)을 못 잡아 E4로 표 제외 → `correctionTableItems=[]`. 순수 지문·DB54 318P/53F/1S 증거를 `results/pure-r2g/`에 보존 |
| 1토큰 교정(승인 B) | `r2g-fix-dart-template-role.patch`(1파일, 1,348 B, sha256 `3158e4aa…`): `table-event-attribution.ts:140` `SHARE_STRONG_ROLE` `신주\s*발행가액` → `신주의?\s*발행가액`. 동결 입력 폴더는 수정하지 않음 |
| 최종 패치 | `cumulative-r2-from-head.patch`(**80파일**, 1,407,954 B, sha256 **`df9b8107…`**) · `r2-delta-from-r1g.patch`(**20파일**, 99,160 B, sha256 **`06adcfea…`**) — 깨끗한 HEAD·R1-G 아카이브에 `apply --check` OK → 적용 후 tracked-content diff 0 |
| 최종 단일 지문(fix) | **raw `d199b8a354bd535f3b50014f51034e6cd40efdaa87b8aea4f517825ffd62d743`**(1,767파일 = 소스 1,479 + api dist 184 + admin dist 104) · **정규화(스탬프 2토큰) `3e5fa7bc4e587bdb38af56102b7fe02266bb995ecf5d1533d1e18638559919af`** = 최초 빌드 raw와 동일. 소스 지문 `4e47edd7…` · api dist `7a732bf0…` · admin dist `2b34c597…`(R2-B 값과 동일) |
| 순수 통합 지문(보존) | raw 최초 `6a398807…` / 클린 재빌드 `fab9dbd9…` / 정규화 `6a398807…`(일치) · 소스 `6feecac9…` · api dist 최초 `efaa5b41…` / 최종 `8ef15b54…` · admin dist `2b34c597…` |
| 정적·빌드(fix) | 루트·api·admin `tsc --noEmit` **exit 0(0B)** · `node ./build.mjs` **exit 0**(dist 184파일, 스탬프 `version=20261228-2331 commit=4c09887 buildTime=2026-12-28T23:31:11+09:00` → 클린 재빌드 `20261228-2337 …23:37:47`) · admin `vite build` **exit 0**(dist/public 104파일) |
| 전체 `node --test`(fix) | **1,377 tests · 1,316 PASS · 59 FAIL · 2 SKIP** (150s) — 실패 테스트 이름 59건이 R1-G 기준선과 **완전 동일(diff 0)**, 신규 실패 0. 순수 통합도 동일 |
| 지정 회귀(fix) | `ZA-01~10` **10/10** · P2-A **18/18** · PX **4/4** · P2-C **36/36** · P1-D **14/14** · R1-B semantic **6/6** · 렌더 골든 **14/14 diff 0** · 실공시 골든 **63 changedDocs 0** · `parse-golden-corpus` 3/4(기존 스냅샷 불일치 88건 동일) · admin 단위 **352/353**(기존 1건, R2-B 신규 5건 PASS) |
| 변이 | R2-A 신규 변이 **2/2 KILLED**(MUT-01 ZA 9건 FAIL · MUT-02 PX 2 + P2-A 14건 FAIL) · 원복 소스·정규화 dist 지문 일치 |
| 실 PG18.7 `DB54` 51파일(fix) | **372 tests · 319 PASS · 52 FAIL · 1 SKIP** — R1-G 기준선(319/52/1) 대비 **신규 실패 0건**(실패 이름 집합 diff 0), **`dart-template 72/72 PASS`**. PG 57014 0 · deadlock 0 |
| `F6` 3경로(fix) | **51/51 PASS**(17/17 · 17/17 · 17/17), HTTP 61콜, egress 0 |
| `EXT-R1-03`·`EXT-R1-07`(fix) | `r2b-api` **26/26 케이스 · 111/111 단언 PASS**(EXT-R1-07 필수 7건 + 변형 1건 + EXT-R1-03 18건), HTTP 40콜, egress 0 |
| `F1` 6시나리오(fix) | **76/76 PASS** — S1 9 · S2 11 · S3 14 · S4 15 · S5 9 · S5b 6 · S6 12. `57014` 1건(=S2 의도 probe)·deadlock **0**. ERROR 라인은 S5 2·S5b 6·S6 2 모두 의도 주입 fixture |
| `R2-B` FIND-07 + Chromium 종단(fix) | **`r2b-admin-browser` 18/18 PASS** · 스크린샷 **4장** 보존 · 비루프백 8건 abort · console error 0 |
| 분리 후속(`r2b-followup-ext-r1-06.patch`) | **R2-G(순수·fix) 위 `git apply --check` OK**(7파일, 충돌 0) · **R2-G 트리 수정 전 재현 7/7**(순수·fix 양 트리) → 후속 적용 복사 트리 **해소 5/5 PASS**. **본선 cumulative 패치에 섞지 않고 분리 유지** |
| 경계·정리 | `/workspace/dart` HEAD·tree·status 무변경 · 동결 증거 **45개 폴더 `sha256sum -c` FAILED 0** · PG 종료 rc 0 · `postmaster.pid` 없음 · 포트 **55442 FREE** · `/workspace/.tmp/d03_r2g`(1.64 GB) 삭제 확인 · 운영 DB/외부 수집/실발송/AI 호출/GitHub 업로드 0 |

---

## 1. 통합 트리·패치 계보

### 1.1 커밋 계보 (격리 트리 `/workspace/.tmp/d03_r2g/dart`, 작업 후 삭제)

| 순서 | 태그 | 커밋 | 내용 | 파일 |
|---:|---|---|---|---:|
| 0 | `p0` | `090656b` | 제품 HEAD `2d06f523` `git archive` | 1,440 |
| 1 | `r1g` | `ad01f0c` | `cumulative-final-from-head.patch` (sha256 `fa68613a…`) | 70 |
| 2 | `r2a` | `ea03a9a` | `r2a-from-r1g.patch` (sha256 `ad6ac88c…`) | 7 |
| 3 | `r2g` | `2f46a87` | `r2b-from-r1g.patch` (sha256 `384e61ca…`) — **순수 R2-G** | 13 |
| 4 | `r2g-fix` | `4c09887` | **`r2g-fix-dart-template-role.patch`** (1파일 1토큰) | 1 |

- 전 단계 `git apply --check` rc 0, 텍스트 충돌 0·수동 병합 0. 경고 1건 = P2G 패치 EOF 빈 줄(white-space, 내용 무관 — R1-G와 동일).
- 겹침: R2-B 13파일 중 6파일(`routes/admin/{power-map,reports,shared}.ts`, admin 3파일)은 R1-G가 이미 변경한 파일(R2-B가 R1-G 위에서 작성) → 무충돌 덮어 적용. R2-A 7파일 중 4파일도 R1-G 변경 파일. **R2-A↔R2-B 겹침 0**.
- 제품 HEAD 대비 유일 변경 **80파일**(70 R1-G ∪ 7 R2-A ∪ 7 R2-B 신규 = 80; fix는 R2-A 신규 파일 내 1줄 수정). 최종 추적 파일 **1,479**.
- 입력 패치 4종 sha256은 브리프 값과 일치, **동결 입력 폴더는 읽기만**(§9).

### 1.2 산출 패치

| 패치 | 기준 → 대상 | 파일 | 바이트 | sha256 | 검증 |
|---|---|---:|---:|---|---|
| **`cumulative-r2-from-head.patch`** | HEAD `2d06f523` → **최종(fix)** | **80** | 1,407,954 | **`df9b8107ea591994037be00970a7a074d53f2c1497d15093a486f8da9e97a3c9`** | clean HEAD `apply --check` OK → 적용 후 tracked-content diff 0 |
| **`r2-delta-from-r1g.patch`** | R1-G → **최종(fix)** | **20** | 99,160 | **`06adcfea35ff81e6b22e7fbd984ccc1e1f8bc79785dc63313a0dc20330edddce`** | clean R1-G `apply --check` OK → 적용 후 tracked-content diff 0 |
| `r2g-fix-dart-template-role.patch` | 순수 R2-G → fix | 1 | 1,348 | `3158e4aa68c219e0b34567c2af2962b5ddedffa63ac00d0cc75b0cfb546ceecd` | 순수 R2-G 위 1파일 1줄 diff |
| `pure-r2g/cumulative-r2-from-head.patch` | HEAD → 순수 R2-G | 80 | 1,407,950 | `e2fa0b2abc39e9d7754237be034d2b75dd3b89e7d4bdc03302560179f4446546` | 보존(교정 전) |
| `pure-r2g/r2-delta-from-r1g.patch` | R1-G → 순수 R2-G | 20 | 99,156 | `a495806c3d9cc3dc803fe43f9d87506715a334c79f291191c9129d666bbdae4b` | 보존(교정 전) |

- 상세: `results/patch-verification.json`. 정규화 빌드 산출물(dist·tsbuildinfo)은 아카이브 diff 비교에서 제외(추적 파일 content diff 0).

### 1.3 1토큰 교정 — 발견·원인·결정

1. **현상(순수 R2-G)**: `DB54` 51파일 중 `test/dart-template.test.mjs`가 **71/72** — R1-G 기준선 72/72 대비 신규 실패 1건.
   - 실패 시험: 「DART 정정표의 정정 전·후 값과 날짜·가격 필드명을 구조화한다」(dart-template.test.mjs:2656).
   - 픽스처: `<table><tr><th>정정사항</th><th>정정 전</th><th>정정 후</th></tr><tr><td>1. 납입일</td><td>2026. 09. 30</td><td>2026. 10. 15</td></tr><tr><td>신주의 발행가액</td><td>1,400원</td><td>1,250원</td></tr></table>` 단독(문서 표제 없음).
   - 기대 `correctionTableItems` 2건, 실제 `[]`.
2. **직접 원인**: R2-A 신규 `parse/table-event-attribution.ts`의 `tableSecurityRole()` — `SHARE_STRONG_ROLE` 정규식이 `신주\s*발행가액`(‘의’ 불허)이라 픽스처 문구 **`신주의 발행가액`**을 증권 어휘로 인식하지 못함 → `securityRole:"unknown"` → E4 `insufficient-event-identity-evidence`(`UNATTRIBUTED`, `excluded:true`) → `extractCorrectionTable(skipRanges)`가 표를 건너뛰어 `correctionTableItems=[]`.
   - probe(실 `analyzeDocumentSemantics`): `decision:"UNATTRIBUTED" · reasonCodes:["insufficient-event-identity-evidence"] · evidence: document-form:other · document-event:unknown · table-role:unknown · correction-report:false · other-current-structure:false · in-correction-section:true`.
   - R2-B는 parse 파일 무변경이므로 **R2-A 단독 유발**. R2-A 보고는 DB54(dart-template)를 실행하지 않아 미발견. R2-A 지정 회귀·전체 DB 비의존 test(이 시험은 DB 의존 파일)로는 잡히지 않음.
3. **교정 검증(실험 후 원복)**: `SHARE_STRONG_ROLE`의 `신주\s*발행가액` → `신주의?\s*발행가액` 1토큰 변경만으로 — `dart-template` **72/72 PASS**, ZA 10/10, PX 4/4, P2-A 18/18, P2-C 36/36, P1-D 14/14, R1-B semantic 6/6, 골든63 changedDocs 0. ZA-08(b)(증권 어휘 없는 `항목|정정 전|정정 후` 표)는 여전히 `UNATTRIBUTED/insufficient-event-identity-evidence` 유지.
4. **결정**: 사용자 승인(B)에 따라 **동결 입력 패치 무수정**, R2-G 위 별도 추가 패치 `r2g-fix-dart-template-role.patch`(1파일)로 분리 기록. 순수 R2-G 지문·DB54 318P/53F/1S·dart-template 71/72 증거는 `results/pure-r2g/`에 그대로 보존하고, 최종 지문은 **R1-G+R2-A+R2-B+fix** 기준으로 산출.

---

## 2. 정적·빌드·지문

### 2.1 정적·빌드 (최종 fix 트리)

| 항목 | 명령 | 결과 | 로그 |
|---|---|---|---:|
| 루트 tsc | `tsc -p tsconfig.json --noEmit` | exit 0 (0B) | `logs/tsc-root.log` |
| api tsc | `tsc -p tsconfig.json --noEmit` (artifacts/api-server) | exit 0 (0B) | `logs/tsc-api.log` |
| admin tsc | `tsc -p tsconfig.json --noEmit` (artifacts/dart-admin) | exit 0 (0B) | `logs/tsc-admin.log` |
| api build | `node ./build.mjs` | exit 0, dist **184**파일 · 스탬프 `version=20261228-2331 commit=4c09887 buildTime=2026-12-28T23:31:11+09:00`(최초) / `20261228-2337 …23:37:47`(클린 재빌드) | `logs/build-api.log`, `logs/build-api-final.log` |
| admin build | `vite build --config vite.config.ts` | exit 0, dist/public **104**파일 | `logs/build-admin.log`, `logs/build-admin-final.log` |
| libs | 루트 `tsc --build` | exit 0 (0B) | `logs/tsc-root-build.log` |

### 2.2 지문 — raw ↔ 정규화(스탬프 2토큰) 분리 (`results/fingerprints.json`, `results/fingerprint-separation.json`)

**최종(fix)**

| 대상 | 파일 | 지문(매니페스트 sha256) | 매니페스트 |
|---|---:|---|---|
| 소스 트리 (`git ls-files`) | 1,479 | **`4e47edd742a3fa03913bc94f68f498d6aecdadaed949bb435f11d51d3dad01f1`** | `results/source-files-final.sha256` |
| api dist 최초 빌드 raw | 184 | `6ac654edfb99d660032a1bc827472fc764eb2df9c716a7094328b4ba3737ceba` | `results/api-dist-files-first.sha256` |
| api dist 클린 재빌드 raw | 184 | `7a732bf0ac3288ccd5ab957bf177c8b33dfc49947400b3eab7205c4539665d0d` | `results/api-dist-files-final.sha256` |
| admin dist | 104 | `2b34c59741a7e9d96f4f79e5da8b0f8851d51ea501b687d8f6008588b55871b4` | `results/admin-dist-files-final.sha256` |
| **결합 raw 최초 빌드** | 1,767 | **`3e5fa7bc4e587bdb38af56102b7fe02266bb995ecf5d1533d1e18638559919af`** | `results/final-single-fingerprint-first.manifest.sha256` |
| **결합 raw 클린 재빌드** | 1,767 | **`d199b8a354bd535f3b50014f51034e6cd40efdaa87b8aea4f517825ffd62d743`** | `results/final-single-fingerprint-final.manifest.sha256` |
| **결합 정규화(2토큰)** | 1,767 | **`3e5fa7bc4e587bdb38af56102b7fe02266bb995ecf5d1533d1e18638559919af`** (= 최초 raw) | `results/final-single-fingerprint-normalized.manifest.sha256` |

- raw 차이는 **api dist 3파일**(`app.mjs`·`index.mjs`·`routes/health.mjs`)의 빌드 스탬프 2토큰(`version=YYYYMMDD-HHMM`, `buildTime=ISO8601+09:00`)뿐 — 정규화 후 **184/184 파일 일치**, 결합 정규화 = 최초 raw. 첫 빌드와 재빌드의 `commit=4c09887`은 동일. admin dist·소스는 최초/재빌드 바이트 동일.
- 정규화 대상은 스탬프 2토큰만이며 가격·금액·수량·권한·게이트·분기·fixture·병합 로직은 치환하지 않았다(`notNormalized`).
- 변경 80파일의 파일별 sha256·bytes: `results/fingerprints.json:changedSourceHashes`.

**순수 R2-G (교정 전, `results/pure-r2g/`)**

| 대상 | 파일 | 지문 |
|---|---:|---|
| 소스 트리 | 1,479 | `6feecac9b2b0d4901787f51c58ac06ff61d799d850a385a19999fb36d4ebb318` |
| api dist 최초 → 최종 raw | 184 | `efaa5b41…` → `8ef15b54…` (스탬프 2토큰 3파일 차이, 정규화 184/184 일치) |
| admin dist | 104 | `2b34c597…` (fix 트리와 동일 — admin 소스 무변경) |
| 결합 raw 최초 / 최종 / 정규화 | 1,767 | `6a398807d21856b4324713239dc998f468ba0c155ae62cfb7e721cfad9a7314a` / `fab9dbd9bdc0549ff12884c6ab8a4d5f0e75479ea464518ae07974b07896ad03` / `6a398807…`(일치) |

- 빌드 스탬프(순수): 최초 `version=20261228-2311 commit=2f46a87 buildTime=2026-12-28T23:11:41+09:00`, 최종 `20261228-2329 …23:29:37`.

---

## 3. 전체 시험 결과 (DB 비의존, 최종 fix 트리)

### 3.1 전체 `node --test` (DB 미설정·egress 차단, `test/*.test.mjs` 전수)

- **1,377 tests · 1,316 PASS · 59 FAIL · 2 SKIP** (150s, exit 1) — `logs/full-node-test.log` · `results/full-node-test-fail-names.txt`.
- 실패 59 테스트 이름 집합을 R1-G 기준선(`d03-p2r1-g-final-integrated-20261228/logs/full-node-fail-names.txt`)·R2-A 기준선과 비교: **완전 동일(diff 0)** → 신규 실패 **0**. 순수 통합에서도 동일(148s).
- `Nota bene`: dart-template.test.mjs는 DB 의존 파일이어 본 전체 `node --test`의 해당 파일 실패 목록(기존 DATABASE_URL 미설정 계열) 안에 있으므로 이 회귀는 §4 DB54에서만 드러난다.

### 3.2 지정 회귀

| 시험 | 결과 | 비고 |
|---|---:|---|
| `d03-p2a-price-regression.test.mjs` | **18/18 PASS** | |
| `d03-r1b-price-conflict.test.mjs` (`PX-01~04`) | **4/4 PASS** | |
| `d03-p2c-identity-evidence.test.mjs` | **36/36 PASS** | |
| `d03-p1d-structural-fixes.test.mjs` | **14/14 PASS** | |
| `d03-r1b-rc2-semantic.test.mjs` | **6/6 PASS** | |
| `d03-r2a-event-attribution.test.mjs` (`ZA-01~10`) | **10/10 PASS** | 신규 |
| `dart-golden.test.mjs` | **14/14 · diff 0** | `# 골든 14/14 · diff 0` |
| `parse-golden-corpus.test.mjs` | 3/4 PASS (exit 1) | 스냅샷 불일치 **88건** — R1-G/R2-A와 동일 목록, 기존 |
| `dart-admin` 단위 `tsx --test test/*.test.ts` | **352/353 PASS** | 실패 1 `power-map-person-context-key.test.ts`(`DATABASE_URL must be set`, 기존) · R2-B 신규 `r2b-amount-state-caption` 5건 PASS |

### 3.3 실공시 골든 63

- 63건 `parseReportDocumentZip`→`parseReportDocumentHtml` 필드별 해시: R1-G·R2-A 대비 **changedDocs 0 · changedFields 0** (`results/golden63-final.json` · `results/golden63-compare.json`).

---

## 4. 실 PG18.7(127.0.0.1:55442) 통합 검증

### 4.1 `DB54` 51파일 전체

| 트리 | 파일 | tests | PASS | FAIL | SKIP | `dart-template` | 신규 실패 |
|---|---:|---:|---:|---:|---:|---|---:|
| **최종(fix)** | 51/51 | 372 | **319** | **52** | 1 | **72/72 PASS** | **0** (실패 이름 집합 R1-G와 diff 0) |
| 순수 R2-G (보존) | 51/51 | 372 | 318 | 53 | 1 | 71/72 | 1 — 「DART 정정표의 정정 전·후 값과 날짜·가격 필드명을 구조화한다」 |

- R1-G 기준선(`d03-p2r1-g-final-integrated-20261228/results/db51-final/state.json`): 372 · 319 PASS · 52 FAIL · 1 SKIP, `dart-template 72/72`.
- 최종 fix: 실패 52건은 11개 비게이트 파일의 기존 실패와 동일 이름·동일 파일별 개수(`admin-company-profile-api` 5 · `admin-dashboard-api` 2 · `admin-disclosure-search-api` 1 · `admin-events-api` 3 · `admin-power-map-api` 28 · `admin-reports-api` 3 · `admin-sessions-api` 1 · `capital-ledger-phase2` 5 · `collection-runs-api` 2 · `company-name-history-display` 1 · `power-map-backfill-isolation` 1). `dart-template 72/72 PASS` 확인.
- PG 서버 로그(최종): `57014` **0** · `deadlock` **0** · `ERROR` 7건(테스트가 의도적으로 발생시킨 fixture 예외, R1-G와 동일) · lock wait 0.
- 증거: `results/db54-final/`(state.json·51 TAP 로그·postgres-server.log·last-run.json), 순수: `results/pure-r2g/db54-final/`.

### 4.2 `F6` 3경로 (R1-A)

- `F6-01~16 × {reports, power-map(disclosure), power-map(backfill)}` 48 + `F6-X`×3 = **51/51 PASS**(17/17 · 17/17 · 17/17). HTTP 61콜, egress 0, 4.1s.
- 증거: `results/f6-final/` (`f6.json`·`f6.http.jsonl`·`f6-node.log`·`postgres-server.log`·`summary.json`).

### 4.3 `EXT-R1-07` 레거시 409 · `EXT-R1-03` 비객체 동반 사본 (R2-B)

- `r2b-api`(실 PG18.7·실 HTTP `dist/app.mjs`): **26/26 케이스 · 111/111 단언 PASS**, HTTP 40콜, egress 0 (1.3s).
  - `EXT-R1-07` 필수 7건 대응: R2B-07-01a/01b(키 누락 레거시 비금액 수정 → 200, 호환 경로 200) · 02(명시 null 200) · 03(숫자 200) · 04(타 사용자 수정 후 409) · 05(다른 경로 금액 상태 변경 후 409) · 06(동일 요청 재시도 409) · 07(reports↔power-map 3상황×2경로 200/200/409).
  - `EXT-R1-03` 비객체 사본 3경로 × 6케이스 = **18/18 PASS**: `F6-L01`(SQL NULL 도달 불가 23502/스키마 NOT NULL) · `F6-L01b`(`{}` → 정정본 전체 사본) · `F6-L02`(JSON null 400) · `F6-L03`(배열 400) · `F6-L04`(문자열 400) · `F6-L05`(정상 객체 200 델타 병합·siblingOnlyField 보존).
- 증거: `results/r2b-api/r2b-api.json` · `http.jsonl` · `summary.json`.

### 4.4 `F1` 6시나리오 (7태그)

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

- 증거: `results/f1/f1-s1…f1-s6/`(JSON·http.jsonl·postgres-server.log·index-server 로그·summary.json) · `logs/run-f1-*.log`.

### 4.5 `R2-B` FIND-07 하단 보조 캡션 + Chromium 관리자 종단

- `r2b-admin-browser`(실 admin 빌드 104파일 + 실 `dist/app.mjs` + 실 PG18.7 + 로컬 Chromium headless shell 1148): **18/18 PASS**, 5.4s, 비루프백 요청 8건 abort, console error 0.
- 확인된 실측: 5상태 행 라벨(`정상투자조합A 100억`·`명시영투자조합 0원 (명시)`·`미기재투자조합 미기재`·`보류투자조합 금액 보류`·`충돌투자조합 근거 충돌`) · 목록 요약 `확인 금액 100억 · 금액 보류 1곳 · 근거 충돌 1곳 · 미기재 1곳` · 하단 보조 캡션 `확인 금액 100억 / 총 120억 · 금액 보류 1곳 · 근거 충돌 1곳 · 미기재 1곳`(금지 문구 `3곳 금액 미기재`·`확인 합계` 없음) · 레거시 행 편집 저장 HTTP 200·토스트·편집기 닫힘·DB 정본/사본 갱신·이력 1.
- 스크린샷 **4장** 보존(루트 및 `results/r2b-admin-browser/`): `d03-r2b-admin-caption-01-reports-five-states.png` · `d03-r2b-admin-caption-01b-inspector-caption.png` · `d03-r2b-admin-caption-01c-inspector-caption-visible.png` · `d03-r2b-admin-legacy-edit-02-save-200.png`.

### 4.6 순수 R2-G에서의 동일 게이트(보존 증거)

F6 51/51 · r2b-api 26/26(111/111) · r2b-admin-browser 18/18(스크린샷 4장) · F1 76/76 · ext106 7/7 · 지정 회귀 전건 · 전체 `node --test` 1,377/1,316/59/2 diff 0 · 골든63 changedDocs 0 · R2-A 변이 2/2 KILLED — 최종 fix 트리와 동일하게 통과(DB54만 318P/53F/1S·dart-template 71/72). 증거 `results/pure-r2g/` · `logs/pure-r2g/`.

---

## 5. 변이 검증 (R2-A 신규 2종)

실행기 `scripts/run-r2a-mutations.mjs`(TREE/OUT만 치환, 정의·치환·시험 동일) · 결과 `results/r2a-mutations/mutation-verification.json` · 로그 `logs/mut-r2a-run.log`.

| 변이 | 내용 | 담당 시험 | 검출 실패 | 판정 | 원복 |
|---|---|---|---|---:|---|
| `R2A-MUT-01` | 미표제 타 사건 정정표 제외 해제(`excluded=false`) | `d03-r2a-event-attribution.test.mjs` | **9건**(ZA-01·02·03·04·05·07·08·09·10; ZA-06은 정정표 없음) | **KILLED** | 소스 sha 일치 · 정규화 dist 지문 일치 |
| `R2A-MUT-02` | 제목 없는 정상 현재 정정표 긍정 귀속 제거(과잉 차단) | `d03-r1b-price-conflict.test.mjs` · `d03-p2a-price-regression.test.mjs` | **16건**(PX-01·02 2 + P2-A 14) | **KILLED** | 소스 sha 일치 · 정규화 dist 지문 일치 |

- 최종 트리(fix)·순수 트리 모두 **2/2 KILLED · allRestored=true**. 변이 종료 후 `git status` 0 확인 → 클린 재빌드로 지문 확정.

---

## 6. 분리 후속 검증 — `r2b-followup-ext-r1-06.patch` (EXT-R1-06)

- 입력: `/workspace/downloads/d03-p2r2-b-admin-legacy-caption-20261228/r2b-followup-ext-r1-06.patch` (7파일, 8,473 B, sha256 `94fbdf7bcb1cfd240be32f2c9c44847cbe57bde0394a6ca7955228cfd2873d02`, 무수정 참조).
- **적용 가능성**: 순수 R2-G 트리·최종 fix 트리 모두 `git apply --check` **OK**(충돌 0). 별도 복사 트리(`dart` 통째 복사)에 적용 → 7파일(`index.ts` + `dart-bot/{disclosure-issues,disclosure-dispatch,raw-documents,recovery-queue,extraction-overrides,correction-chain}.ts`) 변경, api `tsc --noEmit` exit 0, `node ./build.mjs` exit 0(스탬프 `version=20261228-2327 commit=1a91426 buildTime=2026-12-28T23:27:35+09:00`), 소스 매니페스트 `6ec5f750947bc85437c2b34ca707b7e1e3ecaf4f51c2a60c2fd60f12a899bf6d`(1,479파일).
- **수정 전 재현(R2-G 트리)**: `r2b-ext106` **7/7 PASS** — S1 최초 기동 history 동기화 `23502`(0행 소실) · S2 1,000행 분기 · S3b 동시 최초 ensure rejected 3/4(`23505`) · S3a 콜드스타트 동시 정정 `disclosure issues projection failed` 2건. 순수 트리·fix 트리 양쪽에서 7/7 재현.
- **후속 적용 트리 해소**: `r2b-ext106-after` **5/5 PASS** — S1 최초 기동 동기화 1행 복사·요약 생성·`23502` 0 · S3b 단일 인스턴스 동시 4회 fulfilled 4/4·`23505` 0 · S3a 콜드스타트 동시 정정 3회 반복 DDL 오류 0·투영 4/4 영속.
- **결정: 분리 유지.** 본선 `cumulative-r2-from-head.patch`에는 섞지 않는다(브리프 "본선은 R1-G + R2-A + R2-B 주선 유지" 및 승인 B 준수). 증거: `results/followup-verification.json` · `results/r2b-ext106/` · `results/r2b-ext106-after/` · `logs/build-api-followup.log` · `logs/tsc-api-followup.log`.
- 승계 한계: 후속 패치는 프로세스 내 single-flight만 보장 — 다중 프로세스 동시 최초 기동 DDL은 스키마 선행 조건/워밍업 순서로 다뤄야 함(R2-B §5.3 그대로).

---

## 7. 최종 게이트 매트릭스 — `FINAL-GATE-MATRIX.json`

`G01`~`G21` 전 항목 PASS(RECORDED 1건 = G13 순수 R2-G 보존 증거). 요약:

| 게이트 | 기대 | 실제 | 판정 |
|---|---|---|---:|
| G01 패치 적용 순서 | 무충돌·텍스트 충돌 0 | 충돌 0·수동 병합 0 | PASS |
| G02 최종 패치 | 80/20파일 · sha256 · clean 아카이브 diff 0 | `df9b8107…` / `06adcfea…` | PASS |
| G03 tsc ×3 | exit 0 (0B) | 0B | PASS |
| G04 build api/admin | exit 0 | 184/104파일 | PASS |
| G05 지문 분리 | raw ↔ 정규화(2토큰) | 정규화 184/184 일치·결합 = 최초 raw | PASS |
| G06 전체 node --test | ≥1,377 · 신규 실패 0 | 1,377/1,316/59/2 · 이름 diff 0 | PASS |
| G07 ZA | 10/10 | 10/10 | PASS |
| G08 지정 회귀 | 18·4·36·14·6 | 18/4/36/14/6 | PASS |
| G09 렌더 골든 | 14/14 diff 0 | 14/14 diff 0 | PASS |
| G10 골든63 | changedDocs 0 | 0/0 | PASS |
| G11 R2-A 변이 | 2/2 KILLED | 2/2 KILLED·원복 일치 | PASS |
| G12 DB54 (fix) | 319P/52F/1S · 신규 실패 0 · dart-template 72/72 | 그대로 | PASS |
| G13 순수 R2-G 증거 | 318P/53F/1S · dart-template 71/72 보존 | 보존 | RECORDED |
| G14 F6 | 51/51 | 51/51 | PASS |
| G15 EXT-R1-03 | 18/18 | 18/18 | PASS |
| G16 EXT-R1-07 | 7건 + 26/26 | 26/26·111/111 | PASS |
| G17 F1 | 76/76 · deadlock 0 | 76/76 · 57014=의도 probe 1 · deadlock 0 | PASS |
| G18 r2b-admin-browser | 18/18 · 스크린샷 ≥1 | 18/18 · 4장 | PASS |
| G19 EXT-R1-06 분리 | apply OK · 해소 5/5 | 7/7 재현 → 5/5 해소 · 분리 유지 | PASS |
| G20 1토큰 fix | 1파일·동결 무수정 | 1,348 B · 동결 45폴더 OK | PASS |
| G21 경계·정리 | 무변경·cleanup | HEAD/status 무변경 · 55442 FREE · 임시 삭제 | PASS |

---

## 8. 경계·정리·자원 (`results/resource-and-cleanup.json`)

- **제품 저장소 `/workspace/dart`**: HEAD `2d06f5234018261301610ca72474a69fda299223` · tree `95eee996c889d0c798efe51148efaf2d13bf49b8` · `git status --porcelain` = `?? BLOCKED.md`, `?? reports/` — 작업 전후 동일. 쓰기·커밋·푸시·PR 0.
- **동결 증거**: `downloads/d03-*` 중 `SHA256SUMS.txt` 보유 **45개 폴더** 전수 `sha256sum -c` → **rc 0 · FAILED 0** (`logs/frozen-evidence-verify.txt`). 입력 패치 4종 sha256은 브리프 값과 동일, 수정 0.
- **외부·운영**: 운영 DB 접속 0 · 외부 수집 0 · 실 텔레그램 발송 0 · AI 호출 0 · GitHub 업로드 0. 모든 Node 시험/HTTP는 preload egress guard(비루프백 `ENETUNREACH`), Chromium은 `context.route`로 비루프백 abort. 외부 통신은 PG18.7 공식 PGDG/Debian 패키지 인덱스·`.deb` 다운로드(SHA256 대조, `logs/setup_pg.log`)뿐.
- **자원**: 임시 루트 삭제 전 **1,635,199,623 B**(PGDATA 111.6 MB · sysroot 75.7 MB · 빌드 트리 666.2 MB · 후속 복사 트리 666.3 MB), MemAvailable 2.98 GiB, 디스크 여유 239.75 GiB.
- **정리**: 모든 PG 실행 `pg_ctl -m fast stop` rc 0 · `postmaster.pid` 없음 · 최종 포트 **55442 FREE** · `/workspace/.tmp/d03_r2g` **삭제 완료**.

---

## 9. 산출물 목록 (자기 제외 비순환 `SHA256SUMS.txt`)

```
downloads/d03-p2r2-g-final-integrated-20261228/
  00-R2G-FINAL-INTEGRATED-REPORT.md        (본 보고서)
  FINAL-GATE-MATRIX.json
  cumulative-r2-from-head.patch             (최종 fix: 80파일, 1,407,954 B, df9b8107…)
  r2-delta-from-r1g.patch                   (최종 fix: 20파일, 99,160 B, 06adcfea…)
  r2g-fix-dart-template-role.patch          (1파일, 1,348 B, 3158e4aa…)
  pure-r2g/
    cumulative-r2-from-head.patch           (순수 R2-G: 80파일, 1,407,950 B, e2fa0b2a…)
    r2-delta-from-r1g.patch                 (순수 R2-G: 20파일, 99,156 B, a495806c…)
  d03-r2b-admin-*.png                       (실 렌더 스크린샷 4장 사본)
  results/
    fingerprints.json · fingerprint-separation.json · patch-verification.json · followup-verification.json
    source-files-{first,final}.sha256 · api-dist-files-{first,final}.sha256 · admin-dist-files-{first,final}.sha256
    final-single-fingerprint-{first,final,normalized}.manifest.sha256
    db54-final/ (51파일 state.json·TAP 로그·postgres-server.log·last-run.json)
    f6-final/ · r2b-api/ · r2b-admin-browser/(+png 4장) · f1/ · r2b-ext106/ · r2b-ext106-after/ · r2a-mutations/
    golden63-final.json · golden63-compare.json · full-node-test-fail-names.txt · followup-source-files.sha256
    resource-and-cleanup.json
    pure-r2g/                               (순수 R2-G 지문·DB54 318P/53F/1S·기타 게이트 증거 일체)
    experiment-1token-fix/                  (교정 실험: exp-dart-template 72/72·golden63 실험)
  logs/
    tsc-root/api/admin · tsc-root-build · build-api(-final,-followup) · build-admin(-final)
    after-d03-* · dart-golden · parse-golden-corpus · full-node-test.log · golden63.log · unit-admin.log
    db54-run.log · f6-run.log · r2b-api-run.log · r2b-browser-run.log · r2b-ext106(-after)-run.log · run-f1-*.log
    setup_pg.log · initdb.log · pg-init.log · apply-*.stderr · input-patch-sha256.txt · frozen-evidence-verify.txt · mut-r2a-run.log
    pure-r2g/ (순수 단계 로그) · experiment-1token-fix/ (교정 실험 로그)
  scripts/
    pg_r2g.py · r2g_run.py · r2g_followup_run.py · r2g_f1_pg.py · setup_pg.py · fp_util.py
    make_fp_separation_r2g.py · build_meta_r2g.py · golden63_hashes.mjs · run-r2a-mutations.mjs
    r2b_verify.mjs · r2b_admin_browser.mjs · r2b_ext106.mjs · r2b_ext106_after.mjs · r2b_race_worker.mjs
    f6_verify.mjs · f6_http_probe.mjs · f6_egress_guard.mjs · r2g_egress_guard.mjs · r1g_egress_guard.mjs
    f1/ (F1 7태그 스크립트) · db54-files.txt
  SHA256SUMS.txt                            (자기 제외 비순환, 전건 OK)
```

---

## 10. 한계·잔여

1. **1토큰 교정은 동결 입력(R2-A) 밖 별도 패치**다 — R2-A 자체를 고치지 않았고 `r2g-fix-dart-template-role.patch`로 분리 기록했다. 제품 채택 시 이 패치를 R2-A에 흡수할지 여부는 별도 정리 사항.
2. `EXT-R1-06` 후속 패치는 **분리 유지**다. 다중 프로세스 동시 최초 기동 DDL은 여전히 스키마 선행 조건 문서화가 필요하다(R2-B §5.3).
3. `DB54` 잔여 52 FAIL은 R1-G 기준선과 동일한 기존 실패(11개 비게이트 파일)이며, R2-C가 분류한 `newFailureSignatures 2`(`admin-reports-api` `lowestAdjustmentPrice:null` 기대 불일치 · `admin-power-map-api` 대량 응답 preview title)는 이번 fix와 무관하게 변동 없다.
4. `parse-golden-corpus` 스냅샷 불일치 88건은 기존 상태(R1-G·R2-A와 동일 목록).
5. R2-A 변이는 신규 2종만 재실행했다. R2-C에서 78/78 재검증된 기존 78건은 이번 트리에서 재실행하지 않았으나, fix는 `table-event-attribution.ts` 정규식 1토큰뿐이고 기존 지정 회귀·전체 시험·골든63이 모두 동일하게 통과했다.
6. 운영 DB·실 DART 수집·실 텔레그램·AI 호출·GitHub 업로드·제품 저장소 반영은 수행하지 않았다(최종 승인·업로드는 별도 단계).
