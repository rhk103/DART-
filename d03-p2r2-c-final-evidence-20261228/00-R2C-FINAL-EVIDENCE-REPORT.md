# 🧪 D-03 R2-C — 최종 후보 증거 공백 정밀 실측 보고서 (F1·Chromium 재실행 · 변이 78 검증 · T3 비교기 분리 · DB54 실패 시그니처 · raw/정규화 지문)

- 작성: 2026-12-28 (Asia/Seoul)
- 승인 근거: 사용자 승인 `#175946` · 외부 독립 기술감사 **v8.32** (`attachments/2026-12-28/Pasted text-514965463fe94bc6866d6d43ebb0d204.txt`) §3.2 `EXT-R1-01` · §4.2 `EXT-R1-02` · §10 `EXT-R1-09` · §11 `EXT-R1-10` · §9.1 최종 브라우저/F1 재실행
- 기준선: 제품 저장소 `/workspace/dart` HEAD **`2d06f5234018261301610ca72474a69fda299223`** · tree `95eee996c889d0c798efe51148efaf2d13bf49b8` — **읽기 전용, 작업 전후 무변경**
- 최종 후보 트리: 제품 HEAD 깨끗한 `git archive`(1,440파일) + `downloads/d03-p2r1-g-final-integrated-20261228/cumulative-final-from-head.patch`(70파일, sha256 `fa68613a…`) = **R1-G 통합 트리**. 소스 매니페스트 sha256 **`26570d3c71830f7f51472065c35aaff40cc27f5b25c8ec820d026e5cc66a4bae`**(1,475파일) — **R1-G 보고값과 바이트 동일**.
- 산출물: `/workspace/downloads/d03-p2r2-c-final-evidence-20261228/` (자기 제외 비순환 `SHA256SUMS.txt`)
- 격리 환경: 실 PostgreSQL **18.7** (`18.7-1.pgdg13+5`, PGDG·Debian 공식 인덱스 SHA256 대조 후 `dpkg-deb -x` 무루트 전개), **`127.0.0.1:55441`**, role/db `r2c_test`, 45테이블 리셋, 비루프백 egress preload 차단, 로컬 Chromium(headless shell 1148)는 비루프백 전부 `context.route` abort. 임시 루트 `/workspace/.tmp/d03_r2c/` (완료 후 삭제·포트 `55441 FREE` 확인).

---

## 0. 결론 요약

| 감사 항목 | 결과 | 증거 |
|---|---|---|
| **EXT-R1-01** 지문 분리 | 최초 시험 raw 1,763파일 지문 `a77864f4…` / 원복 후 소스 지문 `26570d3c…`(첫 빌드와 diff 0) / 클린 재빌드 raw `43969dc8…`. raw 차이는 **3파일 6스팬(각 2바이트) — 빌드 스탬프 version·buildTime 뿐**. 정규화 후 184/184 일치. R1-G 최종 단일 지문 `8d0ba2d3…`과 세션 간 정규화(스탬프+트리 절대경로) 후 **1763/1763 정확히 일치** | `results/fingerprint-separation.json`, `results/*.sha256`, `results/final-single-fingerprint-*.manifest.sha256` |
| **F1 재실행** (최종 후보 위) | **76/76 PASS** — S1 9/9 · S2 11/11 · S3 14/14 · S4 15/15 · S5 9/9 + S5b 6/6 · S6 12/12. 실 `dist/index.mjs` 첫 기동·`statement_timeout` 15초 유지 실증(15,009ms 57014 1건 의도 probe)·동시 정정 `[200,200]`/`[200,409]`·장애 주입 무변경·트랜잭션 원복 전부 확인 | `results/f1/f1-s1…f1-s6/` |
| **Chromium 관리자 종단 재실행** | **24/24 PASS** — `/reports` FIND-07 5상태 인스펙터, 정상 정정 **200**(12.5B/10.5B · 이력 1), 잘못된 정정 **400**(`amountStatusIssues` 3건 필드별 표시), 재조회 일치, 외부 16건 차단. 스크린샷 7장 | `results/f1/admin-browser/` |
| **EXT-R1-10** 기존 변이 78건 | **78/78 최종 후보에서 실실행 · 78/78 KILLED · 원복 78/78 · dist 지문 복원 78/78**. 정의 출처: 원본 보존 재실행 **58**(49 AUTH-S/RC2 중 48 + P2-C 10), 앵커 조정 의미동등 **2**(`M228-09R`, `AUTH-S-MUT-01`), **동등 신규 변이 18**(P1-D 8, P2-A 10 — `equivalent_new_mutation: true`). R1-G의 “동일 소스 연결 30건”도 전건 직접 재실행(27 원본 + 3 동등 신규) KILLED | `results/mutation-r2c-78-summary.json` 외 |
| **EXT-R1-09** T3 분리 | **T3-SYNTHETIC 84/84 PASS** · **T3-NEGATIVE 7/7** · **T3-FINGERPRINT-GATE PASS** · **T3-LEGACY-COMPARATOR-COMPATIBILITY false**(290/290 `kind:null` — 키트 `changeKind` vs 비교기 `kind/change/type`) · **T3-LEGACY-GOLDEN-REPRODUCTION false**(43문서는 같고 290→185, 차이 105는 문서 1건 `20260513000874`의 후보 드리프트). 구 후보 v226 재실행으로 290항목·43문서·경로집합 **정확 재현**. 중첩 키 변경은 `20260402002912` `treasuryBondSale.corporateEntities` 제거 5키 | `results/t3/` |
| **EXT-R1-02** DB54 52 FAIL 시그니처 | 동일 11파일을 HEAD `2d06f523`과 R2-C 최종 후보에서 각각 재실행: HEAD 99 / 46 PASS / **53 FAIL**, 후보 99 / 47 PASS / **52 FAIL**. **`newFailingTestNames: 0`** · 해소 1(admin-power-map-api 원천 정정 시험) · 동일명 52건 중 같은 시그니처 50 · **`newFailureSignatures: 2`** — `admin-reports-api` 원문 대조 정정 시험(HEAD `500 !== 200` 15,044ms → 후보 200 후 `lowestAdjustmentPrice: null` deepEqual 불일치), `admin-power-map-api` 대량 응답 시험(HEAD `assert.ok(edge)` 실패 → 후보 `evidencePreviewTitle '…100' vs '…501'` 불일치). `capital-ledger-phase2` 5·`power-map-backfill-isolation` 1 포함 나머지 50건은 동일 시그니처 | `results/db54-failure-signature-comparison.json`, `results/db54-fail11-{cand,head}/` |
| **경계·정리** | `/workspace/dart` HEAD·tree·status 무변경 · PG 종료 rc 0 · 포트 **55441 FREE** · `/workspace/.tmp/d03_r2c` 삭제 · 운영 DB/외부 수집/실발송/AI 호출/GitHub 업로드 0 | `results/resource-and-cleanup.json` |

---

## 1. 최종 후보 트리 재구성·정적 지문

| 항목 | 값 |
|---|---|
| 제품 HEAD | `2d06f5234018261301610ca72474a69fda299223` (tree `95eee996…`) |
| 패치 | `cumulative-final-from-head.patch` (70파일, sha256 `fa68613a9fff5d3ffa23e364825d8e6e01cb63d984f8d9b282b0652e173a006d`) — `git apply --check` OK, 백지 경고 1(EOF 빈 줄, P2-G와 동일) |
| 적용 후 추적 파일 | 1,475 (HEAD 1,440 + 35) — `changes 70 files, +17635/−856` |
| 소스 트리 매니페스트 | `26570d3c71830f7f51472065c35aaff40cc27f5b25c8ec820d026e5cc66a4bae` — **R1-G `source-files.sha256`과 diff 0** |
| 70개 변경 파일 해시 | `logs/final-changed-files.txt` 대응 — 소스 매니페스트 일치로 전 파일 동일 확인 |
| 빌드 | api `node ./build.mjs`(184파일) · admin `vite build`(104파일). 초기 시험 빌드 스탬프 `version=20261228-2220 commit=645762e buildTime=2026-12-28T22:20:58+09:00`, 클린 재빌드 스탬프 `version=20261228-2238 commit=645762e buildTime=2026-12-28T22:38:37+09:00` |
| `dart-client.mjs` | `f58a4533b74c251aa96210a9371add4dc2473361c1c0b6dacf9f20ab34db8c7d` (810,811 B) — R1-G 핀값·PB 빌드값과 동일 |

> 격리 트리의 의존성은 `/workspace/dart/node_modules`(루트·api-server·dart-admin·lib/*)를 **심볼릭 링크**로 사용했다(제품 소스`lib/` 변경 0 — 패치 70파일에 `lib/` 없음). 이로 인해 esbuild-plugin-pino가 pino transport worker 위치를 빌드 트리 절대경로로 인라인하며 이는 EXT-R1-01 정규화 대상(N4, 세션 간 비교 한정)으로 별도 기록했다.

---

## 2. EXT-R1-01 — raw 지문과 정규화(재현) 지문 분리

전문: **`results/fingerprint-separation.json`**

### 2.1 세 층의 지문

| 지문 | 정의 | 값 |
|---|---|---|
| 소스 트리 (git 추적 1,475파일) | 파일별 sha256 1475줄 매니페스트의 sha256 | **최초 시험 빌드 시 `26570d3c…` / 전체 변이 종료·원복 후 `26570d3c…` / 클린 재빌드 후 `26570d3c…`** — 차이 0, R1-G와 동일 |
| **최초 시험 빌드 raw 1,763파일** | source 1,475 + api dist 184 + admin dist 104 결합 매니페스트 sha256 (R1-G 정의 형식: `{scope}/{hash}  {path}` 정렬) | **`a77864f4e28fc9d3fefe245f2bf7ac68fe82f35b6f6475891a74f1207368ea63`** (api dist `6ebd3628…`, admin dist `fb0853bd…`, 스탬프 22:20:58) — **F1 7시나리오·admin Chromium 종단에 사용한 빌드** |
| **클린 재빌드 raw 1,763파일** | 변이 78건 전부 원복·소스 `git status` 0 확인 후 `node build.mjs` + `vite build` 재빌드 | **`43969dc87e10f4544e842c6d9b2e14732e046002726204f9fff52b6cf9836dc2`** (api dist `e4224a1c…`, admin dist `fb0853bd…`, 스탬프 22:38:37) |
| 정규화(재현) 지문 — 동일 세션 | 스탬프 2토큰만 치환 | **`a77864f4…`** (최초 raw와 동일) |

- 부속 매니페스트: `results/source-files-{first,final}.sha256` · `results/api-dist-files-{first,final}.sha256` · `results/admin-dist-files-{first,final}.sha256` · `results/final-single-fingerprint-{first,final}.manifest.sha256`
- 참고: 22:19:04에 빌드 확인용 중간 빌드 1회가 있었고 시험에는 사용하지 않았다(첫 시험 빌드는 22:20:58 빌드).

### 2.2 최초 raw → 클린 재빌드 raw 차이 파일·바이트 차이

차이는 **api dist 3파일뿐**(admin dist 104/104 동일, 소스 0):

| 파일 | 크기 | 최초 sha256 | 최종 sha256 | 바이트 차이 (offset·길이·최초→최종) |
|---|---:|---|---|---|
| `api-dist/app.mjs` | 6,039,572 B | `9a2df9e1fba02a4601fb71f76784de0482c3965fc92ab42867cc9de7cc45fc48` | `6450aca3bb8219afaace8df6131996dd121979afc7f5f3f257288717f3009745` | `4924939`·2B `"20"→"38"`, `4925017`·2B `"20"→"38"`, `4925020`·2B `"58"→"37"` |
| `api-dist/index.mjs` | 6,352,943 B | `e313bfcc04a7883af9cddbdd804fc45f2222a94ca9d86a2d0e34a8fcf8b9abf3` | `13c74bd6176ac4330299ec43b9299322ba2fcbd73a79951340b222e6a21a648b` | `6236409`·2B `"20"→"38"`, `6236487`·2B `"20"→"38"`, `6236490`·2B `"58"→"37"` |
| `api-dist/routes/health.mjs` | 1,682,104 B | `0a45098f54c7731f26c2f01de5c19efc44e6e932a1eb4798142f5eaf028e00df` | `91922160db50cf2e6c2d315cbca4ce406447df7d9e9bfa6137f7ecf72eae6351` | `1674037`·2B `"20"→"38"`, `1674115`·2B `"20"→"38"`, `1674118`·2B `"58"→"37"` |

- 정확한 3스팬: ① 빌드 스탬프 `version=20261228-2220→2238`의 분(分) 2자리, ② `buildTime=…T22:20:58→22:38:37`의 분 2자리, ③ 같은 시각의 초 2자리. 두 빌드의 `commit=645762e`는 동일(로컬 git HEAD 변동 없음).
- 최초 파일 바이트 재구성 검증: 최종 raw 파일에서 스탬프 2토큰만 되돌린 결과의 sha256이 기록된 최초 매니페스트 해시와 **3/3 일치**(`reconstructedFirstMatchesRecordedFirst: true`).

### 2.3 정규화 항목·위치·허용 사유

| ID | 토큰 | 위치 | 허용 사유 | 정규화 전→후 |
|---|---|---|---|---|
| N1 | 빌드 스탬프 `version=YYYYMMDD-HHMM` | `app.mjs`·`index.mjs`·`routes/health.mjs` 각 1곳 | 빌드 시각 메타데이터(`/api/healthz` 표시용) — 가격·권한·업무 분기 아님 | 2220→2238 치환 후 184/184 파일 hash 일치 |
| N2 | 빌드 스탬프 `buildTime=ISO8601+09:00` | 〃 | 빌드 시각 메타데이터 | 22:20:58→22:38:37 치환 후 일치 |
| N3 | 빌드 스탬프 `commit=<short HEAD>` | 〃 | 빌드 git 메타데이터. 이번 세션 내 두 빌드 간 동일(`645762e`)이라 실제 치환 0. **세션 간 비교에서만** R1-G 값 `99da6f4`로 치환 | 세션 간에만 사용 |
| N4 | 빌드 트리 절대경로 | api dist **58파일**(29 entry `.mjs` + 29 `.map`) | esbuild-plugin-pino가 pino worker 위치를 절대경로로 인라인 — 빌드 위치 메타데이터 | **세션 간 비교에서만** `/workspace/.tmp/d03_r2c/dart` → `/workspace/.tmp/d03_r1g/dart` |

- **동일 세션 정규화 결과**: api dist **184/184 일치, 불일치 0**; 결합 매니페스트 = `a77864f4…` (최초 raw와 동일). 정규화는 위 2토큰(세션 간엔 4토큰)만 치환했고 **가격·금액·수량, 권한·게이트·분기, fixture, 병합 로직, 테스트 단언은 정규화 대상에 넣지 않았다**(`notNormalized` 필드).
- **세션 간(R1-G) 대조**: N1~N4 정규화 후 api dist 184/184가 R1-G `api-dist-files.sha256`과 일치, 결합 매니페스트 sha256 **`8d0ba2d35910e05ff49ec59c12f38e85a6933492c684e42ebb4e48ee0d01b72f` — R1-G 최종 단일 지문과 정확히 일치**. 소스·admin dist는 정규화 없이도 R1-G 매니페스트와 동일.

---

## 3. 최종 후보(R1-G 통합 트리)에서 F1 6시나리오 + Chromium 관리자 종단 재실행

- 실행 환경: R1-D 하네스 사본(`scripts/f1/`, `scripts/r2c_f1_pg.py`)을 R2-C 트리·포트 55441·role/db `r2c_test`로 경로·계정만 치환해 그대로 재실행. 스크립트 로직·단언·fixture 변화 0(치환: 경로·role/db·세션 토큰명·스크린샷 파일명 `d03-p2r2-c-admin-e2e-*`).
- PG 설정: R1-D 러너와 동일하게 `log_statement='ddl'` 포함(초기 1회 미포함으로 DDL 계수 단언 3건이 “0건”으로 실패 → R1-D와 동일 설정 적용 후 전건 재실행). admin Chromium 실행은 `--ld /workspace/.tools/pw-libs`(SHA/로그와 동일한 libnss3 등)로 1회 재시도.

### 3.1 F1 — **76/76 PASS**

| 시나리오 | 태그 | 결과 | 핵심 관측 |
|---|---|---:|---|
| S1 최초 기동 후 첫 정정 | `f1-s1-startup-first` | **9/9** | 실 `dist/index.mjs` 첫 기동(dispatch 열 6·인덱스 1·`message_type` 1 prewarm 생성), prewarm 직후 첫 POST **200 / 67ms**, 정본·사본 반영·이력 1. PG 로그 ensure DDL 1회·57014 0·deadlock 0·ERROR 0 |
| S2 사전 초기화 완료 후 정정 | `f1-s2-preinit` | **11/11** | 새 프로세스 첫 정정 200 → 두 번째 정정 200·신규 DDL 0·이력 2. `statement_timeout` 실증: 15,009ms에 57014 취소(HTTP 500) — **15초 타임아웃 스탠스 유지**(증가·비활성 아님) |
| S3 초기화 함수 멱등성 | `f1-s3-idempotency` | **14/14** | 순차 3회 1회 6ms(DDL 1)→2·3회 0ms·신규 DDL 0; 새 모듈 인스턴스 동시 4회 fulfilled(19ms)·열 6·인덱스 1 완성 |
| S4 두 관리자 정정 동시 | `f1-s4-concurrency` | **15/15** | S4a 콜드스타트 서로 다른 보고서 `[200,200]`(66/63ms) · S4b 같은 보고서 `[200,409]`(23/19ms) · S4c reports+power-map 다른 보고서 `[200,200]` · S4d 같은 접수번호 `[200,409]`(16/15ms), 이력 1. PG ERROR 0·57014 0 |
| S5 초기화 실패 시 업무데이터 무변경 | `f1-s5-initfail` + `f1-s5b-startup-initfail` | **9/9 + 6/6** | 이벤트 트리거 42501로 `ALTER TABLE` 차단 → 500·전 테이블 해시 동일·차단 중 재시도 500·해제 후 같은 프로세스 200. 기동 경로(`dist/index.mjs`)도 경고 후 서버 유지·첫 정정 500·해제 후 200/43ms·이력 1 |
| S6 정정 트랜잭션 실패 원복 | `f1-s6-rollback` | **12/12** | BEFORE UPDATE 트리거로 backfill UPDATE 예외 → S6a reports·S6b power-map 모두 500, 정본·사본·이력·edges·events·ledger 전부 원복 일치. 트리거 제거 후 같은 정정 200/25ms·이력 1 |

- PG 로그 요약: 57014는 S2 의도 probe 1건(로그상 `canceling statement` 라인)뿐이며 deadlock 전 시나리오 0. ERROR 라인은 S5 2·S5b 6·S6 2로 모두 하네스가 의도 주입한 fixture 예외(42501/트리거 예외). S1·S3·S4·admin-browser ERROR 0.
- 모든 실행 `pg_ctl -m fast stop` rc 0 · `postmaster.pid` 없음 · `portFree true`.
- 증거: `results/f1/f1-s1-startup-first/` … `f1-s6-rollback/` (JSON·http.jsonl·postgres-server.log·summary.json·node/python 로그)

### 3.2 관리자 화면 실제 로컬 브라우저 종단(Playwright Chromium) — **24/24 PASS**

- 환경: 실 admin 빌드(`artifacts/dart-admin/dist/public`, FIND-07 포함 104파일) + 실 `dist/app.mjs` + 실 PG18.7 + 로컬 Chromium headless shell 1148(viewport 1440×1000), 실 세션 쿠키 주입, 비루프백 요청 전부 abort(16건 기록), console error 0.
- 결과 요약:
  - **A** `/reports` 5상태: `정상투자조합A 100억` · `명시영투자조합 0원 (명시)` · `미기재투자조합 미기재` · `보류투자조합 금액 보류` · `충돌투자조합 금액 충돌`, 합계 `확인된 금액 100억 (금액 보류 1건·금액 충돌 1건 제외), 1곳 미기재`, 색조 HELD amber·CONFLICT red·미기재 muted. 잔여 관찰(패치 범위 밖) 하단 캡션 `3곳 금액 미기재` 유지 확인.
  - **B** 정상 정정: DART 원문 불러오기(로컬 document.xml mock) → 12.5B/10.5B 저장 **HTTP 200**, 성공 토스트·편집기 닫힘, 새 DB 연결 재조회 정본·사본 일치·0원 보존·HELD null·사본 siblingOnlyField 보존·이력 1.
  - **C** 잘못된 정정: HELD 행 금액 100 + amountCandidates 제거 → **HTTP 400**, `amountStatusIssues` 3건(입력 단계)이 나란히 편집기 `role=alert` 목록으로 표시, DB 무변경.
  - **D** 새로고침·재조회: 이력 카드 1건·사유 표시, `GET /admin/reports/:id.extracted` == 새 DB 연결 저장본(깊은 일치), 이력 API 1건 일치, `/reports` 5상태 유지(확인된 금액 105억).
  - **E** 외부 차단: Chromium 비루프백 16건 abort(모두 비-127.0.0.1), Node fetch 외부 차단 2건, console error 0.
- 스크린샷(7장, `results/f1/admin-browser/`):
  `d03-p2r2-c-admin-e2e-01-reports-five-states.png` · `…-01b-inspector-five-states.png` · `…-02-normal-correction-200.png` · `…-03-invalid-400-field-errors.png` · `…-04-detail-reload-history.png` · `…-05-reports-after-reload.png` · `…-05b-inspector-after-reload.png`
- 한계(승계): 내장 앱 원격 브라우저는 샌드박스 127.0.0.1에 접근할 수 없어, 실제 로컬 브라우저 종단은 **샌드박스 내 Playwright Chromium headless shell 1148** 로 수행(실 빌드·실 HTTP·실 PG·실 DOM·실 렌더·실 스크린샷).

---

## 4. EXT-R1-10 — 기존 등록 변이 78건 최종 후보 정밀 검증

전문: **`results/mutation-r2c-78-summary.json`** (건별 결과·정의 출처·원복·실패 단언·앵커 조정 포함)

### 4.1 전체 결과

| 세트 | 등록 | R2-C 최종 후보 재실행 | KILLED | 원본 정의 재실행 | 앵커 조정(의미 동등) | 동등 신규 변이 |
|---|---:|---:|---:|---:|---:|---:|
| AUTH-S/RC2 (`49-auths-rc2`) | 49 | **49** | **49** | 48 | 1 (`M228-09R`) | 0 |
| AUTH-S-MUT-01 | 1 | **1** | **1** | 0 | 1 | 0 |
| P1-D (`8-p1d`) | 8 | **8** | **8** | 0 | 0 | **8** |
| P2-A (`10-p2a`) | 10 | **10** | **10** | 0 | 0 | **10** |
| P2-C (`10-p2c`) | 10 | **10** | **10** | 10 | 0 | 0 |
| **합계** | **78** | **78** | **78** | **58** | **2** | **18** |

- **원복 78/78 OK · 빌드 dist 지문 복원 78/78 OK**(기준 `dart-client.mjs f58a4533…`, aux 번들 포함) · 생존(SURVIVED) 0 · **R1-G의 “동일 소스 연결 30건”도 전건 직접 재실행(30/30 KILLED)** — 이제 “연결만 한 변이”는 0건이다.
- 실행기: `scripts/mut/runner29/`(R1-G 보존 실행기 사본, CLI 인자만 변경) · `scripts/mut/run-extra20-r2c.mjs`(tmpRoot 경로만 변경 + M228-09R 앵커 조정) · `scripts/mut/auths-mut01/` · `scripts/mut/run_equiv_mutations.mjs`(P1-D/P2-A 동등 신규) · `scripts/mut/run_mutations_p2c_r2c.py`(ROOT만 변경).

### 4.2 AUTH-S/RC2 49건 (원본 정의 보존)

- `runner29` 29건(M1~M18·M9C·M228-01~08·M228-12·M228-12S): 3배치(A 10·B 10·C 9)로 실행 → **29/29 KILLED** · `restoreOk 29/29` · `M228-12S` 검수기 의미 변이 KILLED 포함. 각 배치 기준선 단언 전건 PASS.
- `extra20` 20건(M228-09R·10R·11R, MRC-01~05·07~12, MRC2-01~06): **20/20 KILLED** · `restoreAllOk true` · `restoredFingerprintMatch true` · `auxRestoreAllOk true`(needsAux 6건: M228-10R·MRC-07·08·09·MRC2-05·06).
- **앵커 조정 1건 — `M228-09R`**: 원본 `file: src/dart-bot/service.ts`, `find: "      row.investmentAmount = null;"`. 최종 트리에서 **P2-C가 `projectRecipientAmountStatus`를 `parse/recipient-projection-authority.ts`로 이동**(service.ts:5265 호출만 잔존) → 같은 find 문자열·같은 replace·같은 check 단언을 그대로 **`src/dart-bot/parse/recipient-projection-authority.ts:824`**(해당 파일 내 정확히 1회 일치)로 대상 파일만 이동. 의미 동등: 같은 가드(`projectRecipientAmountStatus`의 보류 금액 null 투영) 무력화. 실행 결과 KILLED·원복 OK.
- 변경 소스 22건(M5·M8·M9·M9C·M10·M15·M16·M228-05·M228-09R·M228-10R·M228-11R·MRC-01·02·03·09·10·11·MRC2-01~05): 이 중 21건은 원본 앵커가 최종 트리에서도 정확히 1회 일치 → 조정 없이 원본 정의 그대로 KILLED.
- 동일 소스 27건: 최종 트리에서 원본 정의로 직접 재실행 KILLED.

### 4.3 AUTH-S-MUT-01 (앵커 조정 의미 동등)

- 원본 앵커 `if (roundProvenance === "body") {`는 최종 트리에 없다 — **P1-D가 본문 fallback(body) 회차 차단을 `deriveRoundEvidence`의 정본 출처 게이트(`AUTHORITATIVE_ROUND_PROVENANCES`)로 통합**했기 때문(`incomingPrimaryEventEvidence`는 `evidence.confidence !== "PROVEN"`에서 미입증 처리).
- 동등 조정: `if (rawProvenance !== null && AUTHORITATIVE_ROUND_PROVENANCES.has(rawProvenance)) {` → `... || rawProvenance === "body") { // MUTATION AUTH-S-MUT-01 (R2-C anchor-adjusted)`.
- 결과: 기준선 AUTH-S01 `authS01Pass=true`(정상투자조합A 유지·eventId 1회 유지·180억·전환가 1000) → 변이 후 `false`(투자자B·3회·200억·2,000원 대체) → **KILLED** · 원복 OK · `restoredDistFingerprintMatch true`. 증거 `results/mutation-auths-mut01.json`.

### 4.4 P1-D 8건 — 원본 정의 미보존 → **동등 신규 변이**(`equivalent_new_mutation: true`)

동결 패키지에 P1-D 실행기·find/replace 정의가 없다 → 원 의도와 같은 의미의 변이를 R2-C에서 새로 작성(원본 동일 재실행으로 표현하지 않음). 각 변이는 `test/d03-p1d-structural-fixes.test.mjs`(기준선 14/14 PASS)로 검출:

| ID | 대상 파일 | 동등 변이 요지 | 결과 | 검출 단언 |
|---|---|---|---|---:|
| P1D-MUT-01 | `parse/recipient-projection-authority.ts` | `deriveRoundAuthority`의 `PROVEN` 조건→`true`(미입증에도 권한) | **KILLED** | P1D-01a·01b (2) |
| P1D-MUT-02 | `parse/structured-context.ts` | 제목 같은 줄 경계 `[ \t]*`→`\s*` | **KILLED** | P1D-FU02 (1) |
| P1D-MUT-03 *(동일소스)* | `renderers/index.ts` | `heldAmountSingle`→`false`(보류 상태 가드 무력화) | **KILLED** | P1D-FIND02a (1) |
| P1D-MUT-04 | `attachment-inheritance.ts` | 상속 recipientDetails 재투영 블록 비활성 | **KILLED** | P1D-FIND03 (1) |
| P1D-MUT-05 | `power-map-backfill.ts` | 백필 병합 보류 금액 보호 분기 비활성 | **KILLED** | P1D-FIND04a (1) |
| P1D-MUT-06 *(동일소스)* | `correction-comparison.ts` | 정정 비교 정규화에서 `amountStatus` 키 제거 | **KILLED** | P1D-FIND05 (1) |
| P1D-MUT-07 | `parse/recipient-projection-authority.ts` | `validateAmountStatusConsistency` 즉시 `[]` 반환 | **KILLED** | P1D-FIND06 (1) |
| P1D-MUT-08 *(동일소스)* | `power-map-graph.ts` | `heldAmount`→`false`(보류 대상자 관계 유지 제거) | **KILLED** | P1D-FIND04b (1) |

- 8/8 KILLED · 원복 8/8 · dist 복원 8/8. 증거: `results/mutation-equiv-p1d-p2a.json`(01·02·04·05·07), `results/mutation-equiv-p1d-samesource.json`(03·06·08).

### 4.5 P2-A 10건 — 원본 정의 미보존 → **동등 신규 변이**(`equivalent_new_mutation: true`)

각 변이는 `test/d03-p2a-price-regression.test.mjs`(기준선 18/18 PASS)로 검출:

| ID | 대상 파일 | 동등 변이 요지 | 결과(FAIL 수) | 검출 단언 |
|---|---|---|---:|---|
| P2A-MUT-01 | `parse/price-evidence.ts` | 유상증자 정정표 주식종류 `(원)` 행 → issue-price 판정 분기 비활성 | **KILLED** (13) | PR-01·02·03·… |
| P2A-MUT-02 | `parse/price-evidence.ts` | `revisionSideOfCell`에서 BEFORE→AFTER 반환 | **KILLED** (13) | PR-01·… |
| P2A-MUT-03 | `parse/price-evidence.ts` | `issuePriceSupportCandidates`의 `revisionSide !== "BEFORE"` 필터 제거 | **KILLED** (14) | PR-01·… |
| P2A-MUT-04 | `parse/price-evidence.ts` | 보통주 우선 분리 제거(적격 후보 전부 반환) | **KILLED** (1) | PR-06 |
| P2A-MUT-05 | `parse/price-evidence.ts` | tableTitle에서 역할 어휘 머리글 칸 제외 필터 비활성 | **KILLED** (1) | PR-11 |
| P2A-MUT-06 | `parse/structured-align.ts` | `supportedByConversionTerms`의 유상증자 차단 조건 제거 | **KILLED** (2) | PR-08·PR-15 |
| P2A-MUT-07 | `parse/structured-assemble.ts` | 정정 전 raw 가격을 정정 후 표 값으로 바로잡는 분기 제거 | **KILLED** (1) | PR-11 |
| P2A-MUT-08 | `parse/structured-assemble.ts` | 문장형 `(?:1\s*)?주당\s*발행\s*가액 … 원` 정규식 제거 | **KILLED** (1) | PR-13 |
| P2A-MUT-09 | `parse/price-evidence.ts` | `values.length > 1` conflict → 첫 값 resolved 승격 | **KILLED** (1) | PR-Conflict |
| P2A-MUT-10 | `parse/structured-assemble.ts` | `issuePriceScopeHtml = state.currentMainDoc ?? state.mainDoc` → `state.mainDoc` | **KILLED** (2) | PR-09·PR-16 |

- 10/10 KILLED · 원복 10/10 · dist 복원 10/10. 증거: `results/mutation-equiv-p1d-p2a.json`.

### 4.6 P2-C 10건 (원본 정의 보존 재실행)

`results/mutation-p2c-final.json`: 기준선 36/36 PASS → **10/10 KILLED** · restoreOk 10/10 · distRestored 10/10. PASS/FAIL: 01 33/3 · 02 31/5 · 03 34/2 · 04 35/1 · 05 30/6 · 06 35/1 · 07 35/1 · 08 35/1 · 09 35/1 · 10 33/3.

### 4.7 동일 소스 연결 30건 도달성 확인

`sameSourceLinked30InR1G`로 표기: 27건(AUTH-S/RC2) + 3건(P1D-MUT-03·06·08). 30건 전부 ① 대상 파일 sha가 매핑 기록의 evidence sha와 최종 트리에서 동일, ② 실행기·시험 하네스가 최종 트리 빌드 dist(`dart-client f58a4533…`, service·aux 동일 소스 재빌드)를 실제 import, ③ 변이 전 기준선 단언 PASS(실제 대상 분기 도달), ④ 변이 후 업무 단언 FAIL(검출) · 원복·dist 복원 OK — **연결 추정이 아니라 직접 재실행 증거**로 대체됐다.

---

## 5. EXT-R1-09 — T3 구 비교기(290) vs 현행(185) 분리 분석

전문: **`results/t3/t3-legacy-comparator-separation.json`** · 재실행 원문: `results/t3/t3-crosscheck.log`, `results/t3/evidence/*.json`, `results/t3/precommit-r2c.json`

### 5.1 4개 지표 분리 보고

| 지표 | 값 | 근거 |
|---|---|---|
| **T3-SYNTHETIC** | **84/84 PASS** | 합성 6픽스처 84단언, v225·v226 모두 `executionGate 0 · accuracyVerdict PASS · formalAcceptance true · completeTargetCoverage true` |
| **T3-NEGATIVE** | **7/7 verified** | missing·duplicate·unknown·notExecuted·missingGroup·targetFailed·collectionOnly |
| **T3-FINGERPRINT-GATE** | **PASS** | v225 핀 `fdcbc73c…`(662,382B) ok · v226 핀 `f58a4533…`(810,811B) ok · 키트 v225 전용 상수 거부 BASELINE_SHA_MISMATCH(3) · 변조 사본 거부 · 사후 지문 재확인 ok |
| **T3-LEGACY-COMPARATOR-COMPATIBILITY** | **false** | `fieldCompatible=false` · `savedOutputStats: entries 290, kindNullEntries 290, kindNonNull 0` |
| **T3-LEGACY-GOLDEN-REPRODUCTION** | **false** | `changedDocs 43 == 43` 이나 `changeEntries 185 != 290` → `reproduces=false` |

- 실행기 종료 코드(exit 0)는 지문 게이트·합성 84단언·형식 검증·음성 7에만 의존하며 legacy 호환성·재현 결과는 출력만 된다(`scripts/t3-crosscheck-r2c.mjs` L745-755, R1-G와 동일 실행기 — 변경은 `PRECOMMIT_PATH`·`TAMPERED_COPY` 두 상수뿐: `results/t3/t3-script-r2c.diff`).

### 5.2 `fieldCompatible=false`의 정확한 원인 — 필드명 불일치

- 키트 `diffSnapshots()` 변경 항목 키: **`["path","changeKind","before","after"]`** (`changeKind` 방출; v226·v227 키트 full/diff-snapshot 동일).
- 동결 비교기 `t3-diff-golden.mjs`(2026-12-27 13:52)의 저장 줄:
  `kind: c.kind ?? c.change ?? c.type ?? null` — **`changeKind`를 읽지 않는다**.
- 그래서 동결 비교기 저장 JSON `t3-diff-golden.json`의 43문서 290항목 전부 `kind:null`(290/290). `sampleComparatorReadingOfKitEntry = null`. v227 키트는 `serializeChange()`로 `changeKind→kind` 명시 변환을 추가했지만, 이미 저장된 동결 비교기 산출물은 `kind:null`이라 필드 단위 호환은 false다. → **업무 값·변경 건수 오류가 아니라 비교기 레코드 필드명 불일치**다.

### 5.3 `reproduces=false`의 정확한 원인 — 후보 드리프트 105항목(문서 1건)

- 동결 비교기 산출: **43문서·290항목** (v225 → **v226 구 후보**).
- R2-C 최종 후보(동일 키트 `diffSnapshots`, v225 → `f58a4533`): **43문서·185항목** (`modified 162 · removed 23 · added 0`).
- **구 후보 `dist-v226.mjs`로 같은 키트 diffSnapshots를 다시 실행하면 43문서·290항목이 정확히 재현되고, 43문서 전건의 변경 경로 집합이 동결 비교기 저장 JSON과 정확히 일치**한다(43/43). 즉 290은 실제 구 후보 기준 변경 항목 수다.
- 문서별 대조에서 항목 수가 달라진 문서는 **1건뿐: `20260513000874`** (구 후보 109 → 최종 4, delta −105).
  - 구 후보(v225→v226): `added 103 · modified 6` — v226 구 후보가 이 문서 recipientDetails 0~6행에 `financials·investmentAmount·investmentRatio·largestShareholder·name·relationship·representative·shares` 등 하위 항목을 추가.
  - 최종(v225→final): `modified 4` (거래 기본 필드) — v226-old→final 사이 105항목(added 0 · removed 103 · modified 2)이 제거되어 **recipientDetails가 v225 수준으로 돌아감**(P1-D/P2-C 이후 후보 변경의 결과).
  - 그 외 42문서는 항목 수·경로 동일(합계 181 + 4 = 185).
- 따라서 **185항목을 신규 회귀라고 판단할 근거가 없다**: 서로 다른 비교 기준(v225↔v226구후보 vs v225↔최종)이며, P2-G 대비 R1-G 골든63 변경 0(별도 기준)과도 양립한다. T3 합성 PASS 수치(84/84)는 유지하되 “기존 비교기까지 정상 재현”으로 확대 해석하지 않는다(4지표 분리 표기).

### 5.4 중첩 객체 키 집합 변경 — `20260402002912`

- 골든63 전체 스냅샷 계약: 최상위 키 집합·타입 PASS, 배열 길이/원소 위반 0, 중첩 객체 키 집합 변경 문서는 **`20260402002912` 1건**.
- 상세: `treasuryBondSale.corporateEntities` 객체 — v225 키 **5개** → 최종 키 **0개**(제거 5·추가 0, 순서 변경 false). 키 이름은 개인·법인 명칭이므로 해시만 기록(`removedKeyHashes`: `be4e4673eae0`, `6e95b36c5348`, `22377f84908d`, `247e1faea129`, `46c32956577a`).
- 이 문서의 변경 항목 수는 구 후보 29 = 최종 29로 동일: `treasuryBondAcquisition.bondName·issueRound` modified 1+1, `treasuryBondSale.bondName·issueRound·maturityDate` modified 1+1+1, `treasuryBondSale.corporateEntities` modified 1, 그 하위 `<redacted-key>` removed 23.
- 원인 분류: **CAUSE-A-FIELD-NAME**(호환성 false) · **CAUSE-B-CANDIDATE-DRIFT**(재현 false, 290→185, 문서 `20260513000874`) · **CAUSE-C-NESTED-KEY**(`20260402002912` corporateEntities 키 집합 변경).

---

## 6. EXT-R1-02 — DB54 52 FAIL 실패 시그니처 비교 (HEAD `2d06f523` 대비)

전문: **`results/db54-failure-signature-comparison.json`** · 원문 로그: `results/db54-fail11-cand/`, `results/db54-fail11-head/` (각 `state.json`·11 TAP 로그·`postgres-server.log`·`last-run.json`)

- 범위: R1-G DB54 51파일 중 실패가 있던 **11개 파일**을 ① HEAD `2d06f523` 깨끗한 아카이브 빌드(`dart-head`, api dist 164파일)와 ② R2-C 최종 후보에서 동일 격리 PG18.7·45테이블 리셋·`test-db-shim`으로 각각 재실행.
- 시그니처 정의: TAP 진단의 **error 블록 + code + operator** 정규화 텍스트의 sha256(스택·파일 경로·라인번호·duration 제외).

### 6.1 파일별 재집계

| 시험 파일 | 후보 전체/PASS/FAIL | HEAD 전체/PASS/FAIL | 비고 |
|---|---:|---:|---|
| admin-company-profile-api | 6 / 1 / 5 | 6 / 1 / 5 | 동일 |
| admin-dashboard-api | 4 / 2 / 2 | 4 / 2 / 2 | 동일 |
| admin-disclosure-search-api | 1 / 0 / 1 | 1 / 0 / 1 | 동일 |
| admin-events-api | 16 / 13 / 3 | 16 / 13 / 3 | 동일 |
| **admin-power-map-api** | 36 / 8 / **28** | 36 / 7 / **29** | 해소 1 · 시그니처 변경 1 · 동일 27 |
| **admin-reports-api** | 5 / 2 / **3** | 5 / 2 / **3** | 시그니처 변경 1 · 동일 2 (HEAD duration 15.6s → 후보 0.6s) |
| admin-sessions-api | 4 / 3 / 1 | 4 / 3 / 1 | 동일 |
| **capital-ledger-phase2** | 15 / 10 / **5** | 15 / 10 / **5** | 5건 모두 **동일 시그니처** |
| collection-runs-api | 5 / 3 / 2 | 5 / 3 / 2 | 동일 |
| company-name-history-display | 1 / 0 / 1 | 1 / 0 / 1 | 동일 |
| **power-map-backfill-isolation** | 6 / 5 / **1** | 6 / 5 / **1** | **동일 시그니처** |
| **합계** | **99 / 47 / 52** | **99 / 46 / 53** | 후보 FAIL 52 = R1-G DB54 집계와 동일 |

### 6.2 newFailingTestNames vs newFailureSignatures 분리

| 구분 | 값 | 내용 |
|---|---:|---|
| **`newFailingTestNames`** | **0** | HEAD에서 PASS였는데 후보에서 FAIL이 된 시험명 없음. 후보의 52 FAIL 시험명은 전부 HEAD에서도 FAIL(52/52 이름 일치) |
| **해소 시험명** | **1** | `admin-power-map-api` 「세력지도 원천 정정은 정상·backfill 선택과 stale 충돌 및 보강 메타데이터를 보존한다」 — HEAD 15,040ms FAIL → 후보 PASS(R1-A/F1 정정 경로 교정 효과) |
| **`newFailureSignatures`** | **2** | 같은 이름이지만 실패 시그니처(원인)가 바뀐 건 — 아래 상세 |
| 동일명·동일 시그니처 | 50 | `capital-ledger-phase2` 5건·`power-map-backfill-isolation` 1건·`admin-power-map-api` 27건·`admin-reports-api` 2건 포함 |

**변경 시그니처 2건 상세**

1. `admin-reports-api` — **「원문 대조 추출값 정정은 이전·수정값과 사유를 기록하고 세력지도 중복 자료에도 반영된다」**
   - HEAD: `Expected values to be strictly equal: 500 !== 200` — duration **15,044.9ms**(POST가 statement_timeout 15초에 걸려 500). 동결/타임아웃 계열.
   - 후보: HTTP **200**(54.9ms, 정정 저장 성공) 뒤 `Expected values to be strictly deep-equal` 불일치 — 응답 extracted에 `lowestAdjustmentPrice: null` 1필드가 추가되어 기대 객체와 다름(동일 실패는 아니며, 실패 지점이 “저장 실패(500)”에서 “저장 성공 후 응답 형태 기대 차이”로 이동).
2. `admin-power-map-api` — **「세력지도 대량 응답은 근거 전문을 생략하고 선택 시 전체 근거를 복원한다」**
   - HEAD: `assert.ok(edge)` — 응답 `/api/admin/power-map`의 edges에서 `evidenceSearchText`에 `대량 근거 투자자`를 포함하는 edge를 찾지 못해 실패(113.1ms).
   - 후보: 해당 edge를 찾고 앞 단언(reportCount=501·evidence=[] 등)을 통과한 뒤 `strictEqual` — `evidencePreviewTitle` 실제 `'유상증자 대량 근거 100'` vs 기대 `'유상증자 대량 근거 501'`(167.4ms). 실패가 더 뒤 단언으로 이동했고 이름은 동일.

- 해석(주의): `newFailingTestNames: 0`은 **비교한 시험명 집합에서 새로 추가된 실패가 없다**는 제한적 의미만 갖는다. 실패 원인 기준으로는 위 2건이 바뀌었고(그중 1건은 HTTP 500→200 전환에 따른 기대 형태 불일치), **`newBusinessRegressions`는 시그니처 비교만으로 미완료**다 — 금액·정정·원장 연관 변경 시그니처 2건은 “실패 지점 이동”으로서 실패가 아니라 동작 개선/기존 기대 충돌일 수 있으나, 제품 결함 여부는 개별 판정이 필요하다. `capital-ledger-phase2` 5건·`power-map-backfill-isolation` 1건은 HEAD와 오류 본문·code·operator가 바이트 동일(신규 회귀 아님).

---

## 7. 무결성·경계·정리

- **제품 저장소 `/workspace/dart`**: HEAD `2d06f523…`, tree `95eee996…`, `git status --porcelain` = `?? BLOCKED.md`, `?? reports/` — 작업 전후 동일. 쓰기·커밋·푸시·PR 0.
- **PG18.7**: 모든 실행 `pg_ctl -m fast stop` rc 0 · `postmaster.pid` 없음 · 샌드박스 postgres 프로세스 0 · **포트 127.0.0.1:55441 FREE**.
- **임시 폴더**: `/workspace/.tmp/d03_r2c`(삭제 전 723,726,104 B ≈ 690 MiB, 1 GiB 이내) **삭제 완료**. 자원 샘플 24건 최대: PGDATA 77.9MB · sysroot 75.7MB · 빌드 트리 263.8MB, MemAvailable 최저 2.31 GiB, 디스크 여유 최저 239.9 GiB.
- **외부·운영 경계**: 운영 DB 접속 0 · 외부 수집 0 · 실 텔레그램 발송 0 · AI 호출 0 · GitHub 업로드 0. Node egress guard로 비루프백 차단(admin-browser에서 외부 fetch 2건 차단 기록), Chromium 비루프백 16건 abort.
- **동결 증거 무변경**: 기존 `d03-*` 폴더는 읽기 전용으로만 사용(수정 0). 유일하게 생성·변경된 곳은 R2-C 산출물 폴더와 임시 루트(삭제됨).
- `results/resource-and-cleanup.json` · `results/f1/resource-samples.jsonl` 참조.

---

## 8. 산출물 목록 (자기 제외 비순환 `SHA256SUMS.txt`)

```
downloads/d03-p2r2-c-final-evidence-20261228/
  00-R2C-FINAL-EVIDENCE-REPORT.md            (본 보고서)
  results/
    fingerprint-separation.json              (EXT-R1-01: raw/정규화/세션간 정규화·바이트 차이·허용 사유)
    source-files-{first,final}.sha256        (1,475파일)
    api-dist-files-{first,final}.sha256      (184파일)
    admin-dist-files-{first,final}.sha256    (104파일)
    final-single-fingerprint-{first,final}.manifest.sha256 (1,763파일 결합, R1-G 정의 형식)
    mut-anchor-check.json                    (49+registry 52개 앵커 1회 일치 검사)
    mutation-r2c-78-summary.json             (EXT-R1-10: 78건 통합 — 결과·정의출처·원복·앵커조정)
    mutation-auths49-runner29.json           (29건 결합)
    mutation-auths49-extra20.json            (20건)
    mutation-auths-mut01.json                (AUTH-S-MUT-01, 앵커 조정)
    mutation-equiv-p1d-p2a.json              (P1-D 5 + P2-A 10 동등 신규)
    mutation-equiv-p1d-samesource.json       (P1-D 동일소스 3 동등 신규)
    mutation-p2c-final.json                  (P2-C 10)
    f1/                                      (F1 7시나리오 + admin-browser: JSON·http.jsonl·PG로그·summary·스크린샷 7장)
    t3/                                      (precommit-r2c.json·evidence 3종·t3-crosscheck.log·t3-script-r2c.diff·t3-legacy-comparator-separation.json)
    db54-fail11-cand/ · db54-fail11-head/    (11파일 state.json·TAP 로그·postgres-server.log·last-run.json)
    db54-failure-signature-comparison.json   (EXT-R1-02: 파일별 집계·newFailingTestNames/newFailureSignatures·focus 4파일)
    resource-and-cleanup.json
  logs/                                      (build-*.log, setup_pg.log, initdb.log, mut-*.log, t3-legacy-analysis.log)
  scripts/                                   (fp_util.py·make_fp_separation.py·pg_r2c*.py·r2c_egress_guard.mjs·r2c_f1_pg.py·f1/·t3-crosscheck-r2c.mjs·t3-legacy-analysis.mjs·compare_fail_signatures.py·build_mut78_summary.py·mut/…)
  SHA256SUMS.txt                             (자기 제외 비순환)
```

---

## 9. 한계·남은 결정

1. **F1·Chromium은 샌드박스 내 로컬 Chromium headless shell**로 재실행했다(내장 앱 원격 브라우저는 127.0.0.1 접근 불가). DART 원문 불러오기는 로컬 `document.xml` ZIP mock 응답이다.
2. **동등 신규 변이 18건(P1-D 8·P2-A 10)**은 원본 정의가 동결 패키지에 없어 새로 작성한 의미 동등 변이다 — `equivalent_new_mutation: true`로 표기했고 “원본 변이의 동일 재실행”으로 표현하지 않는다. 원본과의 완전한 어구 단위 동일성은 입증할 수 없다(의도·검출 단언은 원 기록과 대응).
3. **앵커 조정 2건**(`M228-09R` 파일 이동, `AUTH-S-MUT-01` P1-D 재구조화)은 코드 문맥 이동에 따른 의미 동등 조정으로, 사유·원문·조정문을 JSON에 남겼다.
4. **T3**: legacy 비교기 호환성 false·재현 false는 유지된다 — 합성 84/84 PASS를 legacy 재현 성공으로 확대 해석하지 않는다. v226 구 후보 산출 290의 재현과 185와의 105 차이(문서 1건)는 분석 완료했으나, 비교기 자체를 고쳐 재실행하는 것은 이번 범위 밖(감사 권고는 “분리 기록·이유 명시”).
5. **DB54**: `newFailureSignatures: 2`는 실패 시그니처 기준이며 제품 결함/기존 기대 충돌의 최종 판정(`newBusinessRegressions`)은 별도 판단이 필요하다. `admin-reports-api` `lowestAdjustmentPrice:null` 기대 불일치, `admin-power-map-api` 대량 응답 preview title 순서 불일치는 기존 기록 승계 사항이다.
6. 운영 반영(PR·커밋·배포)은 하지 않았다 — 사용자 최종 승인 사항.

---

*문서 끝 — 모든 수치·경로는 본 폴더의 결과 JSON·매니페스트·로그 원문에서 재확인 가능하며, `SHA256SUMS.txt`는 자기 자신을 제외한 비순환 목록이다.*
